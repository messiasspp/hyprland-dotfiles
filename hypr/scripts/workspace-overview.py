#!/usr/bin/env python3
"""Native Wayland layer-shell Workspace Preview Grid (zero plugins, Waybar-themed)."""

import ctypes
import json
import os
import signal
import subprocess
import sys
import traceback

PID_FILE = "/tmp/hypr-workspace-overview.pid"
LOG_FILE = "/tmp/hypr-workspace-overview.log"
THUMB_DIR = "/tmp/hypr-ws-thumbs"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SNAP_SCRIPT = os.path.join(SCRIPT_DIR, "workspace-snap.sh")
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "waybar", "colors.css"),
]


def toggle_existing() -> bool:
    if os.path.exists(PID_FILE):
        try:
            with open(PID_FILE, "r", encoding="utf-8") as f:
                pid = int(f.read().strip())
            if pid != os.getpid():
                os.kill(pid, signal.SIGTERM)
                return True
        except (ValueError, ProcessLookupError, PermissionError, OSError):
            pass
    return False


def write_pid() -> None:
    try:
        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except OSError:
        pass


def cleanup_pid(*_args) -> None:
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r", encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except OSError:
        pass


def build_css() -> str:
    colors_path = next((p for p in COLORS_CANDIDATES if os.path.exists(p)), COLORS_CANDIDATES[-1])
    return f"""
@import url("file://{colors_path}");

window {{
    background: transparent;
}}

#overview-card {{
    background-image: linear-gradient(12deg, alpha(@primary, 0.16), alpha(@background, 0.92));
    border: 2px solid alpha(@primary, 0.75);
    border-radius: 8px;
    padding: 16px;
    box-shadow: 0 12px 34px rgba(0, 0, 0, 0.6);
}}

#overview-title {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 14px;
    font-weight: 700;
    color: @on_surface;
}}

#overview-hint {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface_variant;
}}

button.ws-card {{
    background-image: none;
    background-color: alpha(@surface_container, 0.85);
    border: 2px solid alpha(@outline_variant, 0.65);
    border-radius: 8px;
    padding: 8px;
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.35);
    transition: all 160ms ease;
}}

button.ws-card:hover {{
    background-image: none;
    background-color: alpha(@primary_container, 0.65);
    border-color: @primary;
}}

button.ws-active {{
    background-image: none;
    background-color: alpha(@primary, 0.24);
    border-color: @primary;
}}

#ws-name {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: @on_surface;
}}

#ws-count {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#ws-win-title {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
}}

#thumb-placeholder {{
    background-color: alpha(@background, 0.7);
    border-radius: 6px;
    font-family: "JetBrains Mono", sans-serif;
    font-size: 28px;
    font-weight: 700;
    color: @on_surface_variant;
}}

button.close-btn {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @on_surface_variant;
    background-image: none;
    background-color: transparent;
    border: none;
    border-radius: 6px;
    padding: 0px 4px;
    min-width: 24px;
    min-height: 24px;
}}

button.close-btn:hover {{
    background-color: alpha(@error, 0.25);
    color: @error;
}}
"""


def hypr_json(args: list[str]):
    try:
        r = subprocess.run(["hyprctl"] + args + ["-j"], capture_output=True, text=True, timeout=2, check=False)
        if r.returncode == 0 and r.stdout.strip():
            return json.loads(r.stdout)
    except Exception:
        pass
    return None


def main() -> None:
    if toggle_existing():
        sys.exit(0)

    # Refresh the current workspace thumbnail before opening the grid
    if os.path.isfile(SNAP_SCRIPT):
        subprocess.run([SNAP_SCRIPT], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # gtk-layer-shell must be preloaded before libwayland-client (via Gtk/gi)
    ctypes.CDLL("libgtk-layer-shell.so")

    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GdkPixbuf, Gtk, GtkLayerShell, Pango

    write_pid()

    def on_sigterm(*_args):
        cleanup_pid()
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, on_sigterm)
    signal.signal(signal.SIGINT, on_sigterm)

    provider = Gtk.CssProvider()
    provider.load_from_data(build_css().encode("utf-8"))
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(),
        provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )

    active_ws = (hypr_json(["activeworkspace"]) or {}).get("id")
    raw_ws = hypr_json(["workspaces"]) or []
    clients = hypr_json(["clients"]) or []

    ws_windows: dict[int, list[str]] = {}
    for c in clients:
        if not c.get("mapped", True):
            continue
        wid = (c.get("workspace") or {}).get("id")
        if isinstance(wid, int) and wid > 0:
            ws_windows.setdefault(wid, []).append((c.get("title") or c.get("class") or "Window").strip())

    ws_ids = sorted({w.get("id") for w in raw_ws if isinstance(w.get("id"), int) and w.get("id") > 0})
    if not ws_ids:
        ws_ids = [1]

    win = Gtk.Window()
    win.set_decorated(False)
    win.set_app_paintable(True)
    visual = win.get_screen().get_rgba_visual()
    if visual:
        win.set_visual(visual)

    GtkLayerShell.init_for_window(win)
    GtkLayerShell.set_layer(win, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_namespace(win, "hypr-workspace-overview")
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    card.set_name("overview-card")
    win.add(card)

    # Header
    hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
    t_lbl = Gtk.Label(label="󰍹  Workspaces")
    t_lbl.set_name("overview-title")
    t_lbl.set_xalign(0)
    h_lbl = Gtk.Label(label="Click or press 1–9  •  Esc to close")
    h_lbl.set_name("overview-hint")
    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    hdr.pack_start(t_lbl, False, False, 0)
    hdr.pack_start(h_lbl, True, True, 0)
    hdr.pack_end(close_btn, False, False, 0)
    card.pack_start(hdr, False, False, 0)

    def switch_ws(wid: int):
        cleanup_pid()
        subprocess.Popen(["hyprctl", "dispatch", f"hl.dsp.focus({{ workspace = {wid} }})"])
        Gtk.main_quit()

    grid = Gtk.Grid()
    grid.set_column_spacing(12)
    grid.set_row_spacing(12)
    card.pack_start(grid, True, True, 0)

    cols = 3
    tw, th = 300, 168
    for idx, wid in enumerate(ws_ids):
        titles = ws_windows.get(wid, [])
        btn = Gtk.Button()
        bctx = btn.get_style_context()
        bctx.add_class("ws-card")
        if wid == active_ws:
            bctx.add_class("ws-active")

        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        name_lbl = Gtk.Label(label=f"Workspace {wid}")
        name_lbl.set_name("ws-name")
        name_lbl.set_xalign(0)
        count_lbl = Gtk.Label(label=f"{len(titles)} win" if len(titles) == 1 else f"{len(titles)} wins")
        count_lbl.set_name("ws-count")
        top.pack_start(name_lbl, True, True, 0)
        top.pack_end(count_lbl, False, False, 0)
        inner.pack_start(top, False, False, 0)

        thumb_path = os.path.join(THUMB_DIR, f"ws-{wid}.png")
        if os.path.isfile(thumb_path) and os.path.getsize(thumb_path) > 0:
            try:
                pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(thumb_path, tw, th, False)
                img = Gtk.Image.new_from_pixbuf(pix)
                img.set_size_request(tw, th)
                inner.pack_start(img, False, False, 0)
            except Exception:
                ph = Gtk.Label(label=str(wid))
                ph.set_name("thumb-placeholder")
                ph.set_size_request(tw, th)
                inner.pack_start(ph, False, False, 0)
        else:
            ph = Gtk.Label(label=str(wid))
            ph.set_name("thumb-placeholder")
            ph.set_size_request(tw, th)
            inner.pack_start(ph, False, False, 0)

        sub_text = titles[0] if titles else "Empty workspace"
        sub = Gtk.Label(label=sub_text)
        sub.set_name("ws-win-title")
        sub.set_xalign(0)
        sub.set_ellipsize(Pango.EllipsizeMode.END)
        sub.set_max_width_chars(34)
        inner.pack_start(sub, False, False, 0)

        btn.add(inner)
        btn.connect("clicked", lambda _b, w=wid: switch_ws(w))
        grid.attach(btn, idx % cols, idx // cols, 1, 1)

    def on_key(_win, event):
        if event.keyval == Gdk.KEY_Escape:
            cleanup_pid()
            Gtk.main_quit()
            return True
        if Gdk.KEY_1 <= event.keyval <= Gdk.KEY_9:
            num = event.keyval - Gdk.KEY_0
            switch_ws(num)
            return True
        return False

    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("key-press-event", on_key)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
