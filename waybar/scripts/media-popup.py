#!/usr/bin/env python3
"""Interactive Wayland layer-shell media player popup synced with matugen colors."""

import ctypes
import os
import signal
import subprocess
import sys
import traceback

PID_FILE = "/tmp/waybar-media-popup.pid"
LEAVE_CLOSE_MS = 1200
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MPRIS_ART = os.path.join(SCRIPT_DIR, "mpris-art.sh")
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

#media-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 22px;
    padding: 14px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
}}

#art-frame {{
    border-radius: 14px;
    background-color: alpha(@surface_container, 0.52);
    min-width: 112px;
    min-height: 112px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28);
}}

#art-placeholder {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 36px;
    color: @on_surface_variant;
}}

#media-title {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 14px;
    font-weight: 700;
    color: @on_surface;
}}

#media-artist {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 12px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#media-album {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: alpha(@on_surface_variant, 0.8);
}}

#media-time {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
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

button.ctrl-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 16px;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.18) 0%, alpha(@surface_container, 0.46) 100%);
    border: 1px solid rgba(255, 255, 255, 0.26);
    border-top-color: rgba(255, 255, 255, 0.48);
    border-radius: 999px;
    padding: 4px 12px;
    min-width: 38px;
    min-height: 32px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.34);
    transition: all 160ms ease;
}}

button.ctrl-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.32) 0%, alpha(@primary, 0.30) 100%);
    border-color: rgba(255, 255, 255, 0.58);
    color: @on_surface;
}}

button.play-btn {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.36) 0%, alpha(@primary, 0.85) 100%);
    border-color: rgba(255, 255, 255, 0.56);
    color: @on_primary;
    min-width: 48px;
}}

button.play-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.44) 0%, alpha(@primary, 0.92) 100%);
    color: @on_primary;
}}

button.close-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @on_surface_variant;
    background: transparent;
    border: none;
    border-radius: 999px;
    padding: 0px 4px;
    min-width: 24px;
    min-height: 24px;
}}

button.close-btn:hover {{
    background-color: alpha(@error, 0.25);
    color: @error;
}}
"""


def run_cmd(args: list[str]) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=2, check=False)
        return r.stdout.strip()
    except Exception:
        return ""


def fmt_time(sec: int) -> str:
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def main() -> None:
    if toggle_existing():
        sys.exit(0)

    # gtk-layer-shell must be preloaded before libwayland-client (via Gtk/gi)
    ctypes.CDLL("libgtk-layer-shell.so")

    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, GtkLayerShell, Pango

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
    GtkLayerShell.set_namespace(win, "waybar-media-popup")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 6)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
    card.set_name("media-card")
    win.add(card)

    # Cover art frame
    art_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    art_box.set_name("art-frame")
    art_box.set_size_request(112, 112)
    art_image = Gtk.Image()
    art_placeholder = Gtk.Label(label="󰎆")
    art_placeholder.set_name("art-placeholder")
    art_box.pack_start(art_image, True, True, 0)
    art_box.pack_start(art_placeholder, True, True, 0)
    card.pack_start(art_box, False, False, 0)

    # Right column
    info_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    info_box.set_size_request(250, -1)
    card.pack_start(info_box, True, True, 0)

    header_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_lbl = Gtk.Label(label="Nothing playing")
    title_lbl.set_name("media-title")
    title_lbl.set_xalign(0)
    title_lbl.set_ellipsize(Pango.EllipsizeMode.END)
    title_lbl.set_max_width_chars(24)
    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    header_box.pack_start(title_lbl, True, True, 0)
    header_box.pack_end(close_btn, False, False, 0)
    info_box.pack_start(header_box, False, False, 0)

    artist_lbl = Gtk.Label(label="")
    artist_lbl.set_name("media-artist")
    artist_lbl.set_xalign(0)
    artist_lbl.set_ellipsize(Pango.EllipsizeMode.END)
    artist_lbl.set_max_width_chars(28)
    info_box.pack_start(artist_lbl, False, False, 0)

    album_lbl = Gtk.Label(label="")
    album_lbl.set_name("media-album")
    album_lbl.set_xalign(0)
    album_lbl.set_ellipsize(Pango.EllipsizeMode.END)
    album_lbl.set_max_width_chars(30)
    info_box.pack_start(album_lbl, False, False, 0)

    # Seekbar
    adj = Gtk.Adjustment(value=0, lower=0, upper=100, step_increment=1, page_increment=5)
    scale = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL, adjustment=adj)
    scale.set_draw_value(False)
    scale.set_margin_top(6)
    info_box.pack_start(scale, False, False, 0)

    time_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    pos_lbl = Gtk.Label(label="0:00")
    pos_lbl.set_name("media-time")
    len_lbl = Gtk.Label(label="0:00")
    len_lbl.set_name("media-time")
    time_box.pack_start(pos_lbl, False, False, 0)
    time_box.pack_end(len_lbl, False, False, 0)
    info_box.pack_start(time_box, False, False, 0)

    # Controls
    ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    ctrl_box.set_halign(Gtk.Align.CENTER)
    ctrl_box.set_margin_top(4)
    prev_btn = Gtk.Button(label="󰒮")
    prev_btn.get_style_context().add_class("ctrl-btn")
    play_btn = Gtk.Button(label="󰐊")
    play_btn.get_style_context().add_class("ctrl-btn")
    play_btn.get_style_context().add_class("play-btn")
    next_btn = Gtk.Button(label="󰒭")
    next_btn.get_style_context().add_class("ctrl-btn")
    ctrl_box.pack_start(prev_btn, False, False, 0)
    ctrl_box.pack_start(play_btn, False, False, 0)
    ctrl_box.pack_start(next_btn, False, False, 0)
    info_box.pack_start(ctrl_box, False, False, 0)

    state = {"art_path": "", "updating": False, "length": 0}

    def refresh() -> bool:
        status = run_cmd(["playerctl", "status"])
        if status not in ("Playing", "Paused"):
            title_lbl.set_text("Nothing playing")
            artist_lbl.set_text("")
            album_lbl.set_text("")
            play_btn.set_label("󰐊")
            art_image.hide()
            art_placeholder.show()
            scale.set_sensitive(False)
            pos_lbl.set_text("0:00")
            len_lbl.set_text("0:00")
            return True

        title = run_cmd(["playerctl", "metadata", "xesam:title"]) or "Unknown title"
        artist = run_cmd(["playerctl", "metadata", "xesam:artist"])
        album = run_cmd(["playerctl", "metadata", "xesam:album"])
        title_lbl.set_text(title)
        artist_lbl.set_text(artist)
        album_lbl.set_text(album)
        album_lbl.set_visible(bool(album))
        play_btn.set_label("󰏤" if status == "Playing" else "󰐊")

        art_path = run_cmd([MPRIS_ART]) if os.path.exists(MPRIS_ART) else ""
        if art_path and os.path.isfile(art_path):
            if art_path != state["art_path"]:
                try:
                    pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(art_path, 112, 112, False)
                    art_image.set_from_pixbuf(pix)
                    state["art_path"] = art_path
                except Exception:
                    state["art_path"] = ""
            if state["art_path"]:
                art_placeholder.hide()
                art_image.show()
            else:
                art_image.hide()
                art_placeholder.show()
        else:
            state["art_path"] = ""
            art_image.hide()
            art_placeholder.show()

        pos_s = run_cmd(["playerctl", "position"])
        len_s = run_cmd(["playerctl", "metadata", "mpris:length"])
        try:
            pos = max(0.0, float(pos_s))
        except ValueError:
            pos = 0.0
        try:
            length = max(0.0, int(len_s) / 1_000_000.0)
        except ValueError:
            length = 0.0
        is_live = length > 86400.0
        if is_live:
            length = 0.0

        state["length"] = length
        state["updating"] = True
        if length > 0:
            scale.set_sensitive(True)
            adj.set_upper(length)
            adj.set_value(min(pos, length))
            pos_lbl.set_text(fmt_time(int(pos)))
            len_lbl.set_text(fmt_time(int(length)))
        else:
            scale.set_sensitive(False)
            adj.set_upper(1)
            adj.set_value(0)
            pos_lbl.set_text(fmt_time(int(pos)) if is_live else status)
            len_lbl.set_text("● LIVE" if is_live else "")
        state["updating"] = False
        return True

    def on_seek(_scale, _scroll, value):
        if not state["updating"] and state["length"] > 0:
            target = max(0.0, min(state["length"], value))
            subprocess.Popen(["playerctl", "position", f"{target:.1f}"])
        return False

    def on_action(cmd: str):
        subprocess.Popen(["playerctl", cmd])
        GLib.timeout_add(150, lambda: (refresh(), False)[1])

    scale.connect("change-value", on_seek)
    prev_btn.connect("clicked", lambda _b: on_action("previous"))
    play_btn.connect("clicked", lambda _b: on_action("play-pause"))
    next_btn.connect("clicked", lambda _b: on_action("next"))

    def on_key(_win, event):
        if event.keyval == Gdk.KEY_Escape:
            cleanup_pid()
            Gtk.main_quit()
            return True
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

    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("enter-notify-event", on_enter)
    win.connect("leave-notify-event", on_leave)
    win.connect("key-press-event", on_key)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    refresh()
    GLib.timeout_add(1000, refresh)
    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open("/tmp/waybar-media-popup.log", "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
