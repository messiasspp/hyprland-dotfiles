#!/usr/bin/env python3
"""Interactive Wayland layer-shell Audio Switcher popup synced with Waybar theme."""

import ctypes
import os
import re
import signal
import subprocess
import sys
import traceback

PID_FILE = "/tmp/waybar-audio-popup.pid"
LOG_FILE = "/tmp/waybar-audio-popup.log"
LEAVE_CLOSE_MS = 1200
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(SCRIPT_DIR), "colors.css"),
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

#audio-card {{
    background-image: linear-gradient(12deg, alpha(@primary, 0.16), alpha(@background, 0.92));
    border: 2px solid alpha(@primary, 0.75);
    border-radius: 8px;
    padding: 12px 14px;
    box-shadow: 0 10px 28px rgba(0, 0, 0, 0.55);
}}

#audio-title {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
}}

#section-title {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface_variant;
}}

#vol-pct {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
    min-width: 36px;
}}

scale trough {{
    background-color: @surface_container_high;
    border-radius: 4px;
    min-height: 6px;
}}

scale highlight {{
    background-color: @primary;
    border-radius: 4px;
}}

scale slider {{
    background-color: @primary;
    border-radius: 999px;
    min-width: 12px;
    min-height: 12px;
    margin: -3px;
}}

button.mute-btn {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 16px;
    color: @on_surface;
    background-image: none;
    background-color: alpha(@surface_container, 0.85);
    border: 1px solid alpha(@outline_variant, 0.65);
    border-radius: 8px;
    padding: 2px 6px;
    min-width: 30px;
    min-height: 28px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    transition: all 160ms ease;
}}

button.mute-btn:hover {{
    background-image: none;
    background-color: alpha(@primary_container, 0.85);
    border-color: @primary;
    color: @on_primary_container;
}}

button.sink-btn {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface;
    background-image: none;
    background-color: alpha(@surface_container, 0.82);
    border: 2px solid alpha(@outline_variant, 0.6);
    border-radius: 8px;
    padding: 6px 10px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
    transition: all 160ms ease;
}}

button.sink-btn:hover {{
    background-image: none;
    background-color: alpha(@primary_container, 0.85);
    border-color: @primary;
    color: @on_primary_container;
}}

button.sink-active {{
    background-image: none;
    background-color: alpha(@primary, 0.28);
    border-color: @primary;
    color: @on_surface;
}}

button.sink-active label {{
    color: @on_surface;
    font-weight: 700;
}}

button.sink-active:hover {{
    background-image: none;
    background-color: alpha(@primary, 0.38);
    color: @on_surface;
}}

button.footer-btn {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface_variant;
    background-image: none;
    background-color: alpha(@surface_container, 0.7);
    border: 1px solid alpha(@outline_variant, 0.6);
    border-radius: 8px;
    padding: 5px 10px;
    transition: all 160ms ease;
}}

button.footer-btn:hover {{
    background-color: alpha(@primary_container, 0.85);
    border-color: @primary;
    color: @on_primary_container;
}}

button.close-btn {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @on_surface_variant;
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 0px 4px;
    min-width: 22px;
    min-height: 22px;
}}

button.close-btn:hover {{
    background-color: alpha(@error, 0.25);
    color: @error;
}}
"""


def run_cmd(args: list[str]) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=2, check=False)
        return r.stdout
    except Exception:
        return ""


def parse_sinks(wpctl_text: str) -> list[tuple[str, str, bool]]:
    """Parse Audio -> Sinks entries from `wpctl status` output."""
    sinks: list[tuple[str, str, bool]] = []
    in_audio = False
    in_sinks = False
    for line in wpctl_text.splitlines():
        if re.match(r"^Audio\s*$", line):
            in_audio = True
            in_sinks = False
            continue
        if in_audio and re.match(r"^(Video|Settings)\s*$", line):
            break
        if in_audio and "Sinks:" in line:
            in_sinks = True
            continue
        if in_sinks:
            if any(sec in line for sec in ("Sources:", "Filters:", "Streams:")):
                break
            m = re.search(r"(\*)?\s*(\d+)\.\s+(.+?)(?:\s+\[vol:[^\]]+\])?\s*$", line)
            if m:
                is_default = bool(m.group(1))
                sink_id = m.group(2)
                name = m.group(3).strip()
                sinks.append((sink_id, name, is_default))
    return sinks


def get_volume_info(target: str) -> tuple[int, bool]:
    out = run_cmd(["wpctl", "get-volume", target]).strip()
    muted = "[MUTED]" in out
    m = re.search(r"Volume:\s+([0-9.]+)", out)
    pct = int(round(float(m.group(1)) * 100)) if m else 0
    return pct, muted


def main() -> None:
    if toggle_existing():
        sys.exit(0)

    # gtk-layer-shell must be preloaded before libwayland-client (via Gtk/gi)
    ctypes.CDLL("libgtk-layer-shell.so")

    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GLib, Gtk, GtkLayerShell, Pango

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

    win = Gtk.Window()
    win.set_decorated(False)
    win.set_app_paintable(True)
    visual = win.get_screen().get_rgba_visual()
    if visual:
        win.set_visual(visual)

    GtkLayerShell.init_for_window(win)
    GtkLayerShell.set_layer(win, GtkLayerShell.Layer.OVERLAY)
    GtkLayerShell.set_namespace(win, "waybar-audio-popup")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.RIGHT, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 4)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.RIGHT, 80)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    card.set_name("audio-card")
    card.set_size_request(330, -1)
    win.add(card)

    # Header
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_lbl = Gtk.Label(label="󰕾  Audio")
    title_lbl.set_name("audio-title")
    title_lbl.set_xalign(0)
    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    header.pack_start(title_lbl, True, True, 0)
    header.pack_end(close_btn, False, False, 0)
    card.pack_start(header, False, False, 0)

    # Output row
    out_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    out_mute = Gtk.Button(label="󰕾")
    out_mute.get_style_context().add_class("mute-btn")
    out_adj = Gtk.Adjustment(value=50, lower=0, upper=100, step_increment=2, page_increment=5)
    out_scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=out_adj)
    out_scale.set_draw_value(False)
    out_pct = Gtk.Label(label="50%")
    out_pct.set_name("vol-pct")
    out_pct.set_xalign(1)
    out_row.pack_start(out_mute, False, False, 0)
    out_row.pack_start(out_scale, True, True, 0)
    out_row.pack_start(out_pct, False, False, 0)
    card.pack_start(out_row, False, False, 0)

    # Mic row
    mic_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    mic_mute = Gtk.Button(label="󰍬")
    mic_mute.get_style_context().add_class("mute-btn")
    mic_adj = Gtk.Adjustment(value=50, lower=0, upper=100, step_increment=2, page_increment=5)
    mic_scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=mic_adj)
    mic_scale.set_draw_value(False)
    mic_pct = Gtk.Label(label="50%")
    mic_pct.set_name("vol-pct")
    mic_pct.set_xalign(1)
    mic_row.pack_start(mic_mute, False, False, 0)
    mic_row.pack_start(mic_scale, True, True, 0)
    mic_row.pack_start(mic_pct, False, False, 0)
    card.pack_start(mic_row, False, False, 0)

    # Output devices list
    sec_lbl = Gtk.Label(label="Output Devices")
    sec_lbl.set_name("section-title")
    sec_lbl.set_xalign(0)
    sec_lbl.set_margin_top(4)
    card.pack_start(sec_lbl, False, False, 0)

    sinks_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    card.pack_start(sinks_box, False, False, 0)

    # Footer
    pavu_btn = Gtk.Button(label="󰓃  Open pavucontrol")
    pavu_btn.get_style_context().add_class("footer-btn")
    pavu_btn.set_margin_top(4)
    card.pack_start(pavu_btn, False, False, 0)

    state = {"updating": False, "last_sinks": None}

    def set_sink(sink_id: str):
        subprocess.Popen(["wpctl", "set-default", sink_id])
        GLib.timeout_add(120, lambda: (refresh(), False)[1])

    def refresh() -> bool:
        state["updating"] = True
        o_vol, o_muted = get_volume_info("@DEFAULT_AUDIO_SINK@")
        out_adj.set_value(min(100, o_vol))
        out_pct.set_text(f"{o_vol}%")
        out_mute.set_label("󰖁" if o_muted else "󰕾")

        m_vol, m_muted = get_volume_info("@DEFAULT_AUDIO_SOURCE@")
        mic_adj.set_value(min(100, m_vol))
        mic_pct.set_text(f"{m_vol}%")
        mic_mute.set_label("󰍭" if m_muted else "󰍬")
        state["updating"] = False

        sinks = parse_sinks(run_cmd(["wpctl", "status"]))
        if sinks != state["last_sinks"]:
            state["last_sinks"] = sinks
            for child in sinks_box.get_children():
                sinks_box.remove(child)
            for sink_id, name, is_def in sinks:
                btn = Gtk.Button()
                lbl = Gtk.Label(label=f"{'󰄬  ' if is_def else ''}{name}")
                lbl.set_xalign(0)
                lbl.set_ellipsize(Pango.EllipsizeMode.END)
                lbl.set_max_width_chars(34)
                btn.add(lbl)
                ctx = btn.get_style_context()
                ctx.add_class("sink-btn")
                if is_def:
                    ctx.add_class("sink-active")
                btn.connect("clicked", lambda _b, sid=sink_id: set_sink(sid))
                sinks_box.pack_start(btn, False, False, 0)
            sinks_box.show_all()
        return True

    def on_out_change(_s, _scroll, value):
        if not state["updating"]:
            pct = max(0, min(100, int(round(value))))
            out_pct.set_text(f"{pct}%")
            subprocess.Popen(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"{pct}%"])
        return False

    def on_mic_change(_s, _scroll, value):
        if not state["updating"]:
            pct = max(0, min(100, int(round(value))))
            mic_pct.set_text(f"{pct}%")
            subprocess.Popen(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SOURCE@", f"{pct}%"])
        return False

    win.add_events(Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK)
    close_timer: dict = {"id": None}

    def cancel_auto_close() -> None:
        if close_timer["id"] is not None:
            GLib.source_remove(close_timer["id"])
            close_timer["id"] = None

    def on_enter(_w, _e) -> bool:
        cancel_auto_close()
        return False

    def on_leave(_w, e) -> bool:
        if e.detail == Gdk.NotifyType.INFERIOR or e.mode != Gdk.CrossingMode.NORMAL:
            return False
        cancel_auto_close()

        def _do_close() -> bool:
            close_timer["id"] = None
            cleanup_pid()
            Gtk.main_quit()
            return False

        close_timer["id"] = GLib.timeout_add(LEAVE_CLOSE_MS, _do_close)
        return False

    out_scale.connect("change-value", on_out_change)
    mic_scale.connect("change-value", on_mic_change)
    out_mute.connect("clicked", lambda _b: (subprocess.Popen(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]), GLib.timeout_add(100, lambda: (refresh(), False)[1])))
    mic_mute.connect("clicked", lambda _b: (subprocess.Popen(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"]), GLib.timeout_add(100, lambda: (refresh(), False)[1])))
    pavu_btn.connect("clicked", lambda _b: (subprocess.Popen(["pavucontrol"]), cleanup_pid(), Gtk.main_quit()))
    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("enter-notify-event", on_enter)
    win.connect("leave-notify-event", on_leave)
    win.connect("key-press-event", lambda _w, e: (cleanup_pid(), Gtk.main_quit()) if e.keyval == Gdk.KEY_Escape else False)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    refresh()
    GLib.timeout_add(1500, refresh)
    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
