#!/usr/bin/env python3
"""Glassmorphic Wayland layer-shell OSD (Volume, Brightness, Mic, Caps Lock).

Runs in two modes:
  - Client mode (default, stdlib-only for fast key repeats):
      osd.py volume-up | volume-down | volume-mute | mic-mute
      osd.py brightness-up | brightness-down
      osd.py show <icon> <text> [percent]
  - Daemon mode:
      osd.py --daemon
"""

import ctypes
import glob
import json
import os
import re
import signal
import socket
import subprocess
import sys
import time
import traceback

SOCK_PATH = "/tmp/hypr-osd.sock"
PID_FILE = "/tmp/hypr-osd.pid"
LOG_FILE = "/tmp/hypr-osd.log"
HIDE_MS = 1400
CAPSLOCK_POLL_MS = 250

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "waybar", "colors.css"),
]


def volume_icon(pct: int, muted: bool) -> str:
    if muted:
        return "󰖁"
    if pct <= 33:
        return "󰕿"
    if pct <= 66:
        return "󰖀"
    return "󰕾"


def brightness_icon(pct: int) -> str:
    if pct <= 33:
        return "󰃞"
    if pct <= 66:
        return "󰃟"
    return "󰃠"


def mic_icon(muted: bool) -> str:
    return "󰍭" if muted else "󰍬"


def parse_wpctl_volume(output: str) -> tuple[int, bool]:
    muted = "[MUTED]" in output
    m = re.search(r"Volume:\s+([0-9.]+)", output)
    pct = int(round(float(m.group(1)) * 100)) if m else 0
    return max(0, min(100, pct)), muted


def parse_brightness_m(output: str) -> int:
    # brightnessctl -m format: device,class,current,percent%,max
    parts = output.strip().split(",")
    if len(parts) >= 4:
        val = parts[3].strip().rstrip("%")
        try:
            return max(0, min(100, int(val)))
        except ValueError:
            pass
    return 0


def run_cmd(args: list[str]) -> str:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=2, check=False)
        return r.stdout
    except Exception:
        return ""


def get_colors_path() -> str:
    return next((p for p in COLORS_CANDIDATES if os.path.exists(p)), COLORS_CANDIDATES[-1])


def build_css(colors_path: str) -> str:
    return f"""
@import url("file://{colors_path}");

window {{
    background: transparent;
}}

#osd-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.24) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.34);
    border-top-color: rgba(255, 255, 255, 0.60);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 999px;
    padding: 10px 18px;
    min-width: 260px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.46), inset 0 -1px 1px rgba(255, 255, 255, 0.14);
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
}}

#osd-icon {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 20px;
    color: @primary;
    min-width: 26px;
}}

#osd-icon.muted {{
    color: @error;
}}

#osd-title {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
}}

#osd-value {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: @on_surface;
    min-width: 48px;
}}

#osd-value.muted {{
    color: @error;
}}

progressbar trough {{
    background-color: alpha(@surface_container_high, 0.9);
    border-radius: 6px;
    min-height: 8px;
    min-width: 140px;
}}

progressbar progress {{
    background-image: none;
    background-color: @primary;
    border-radius: 6px;
    min-height: 8px;
}}

progressbar.muted progress {{
    background-color: @outline_variant;
}}
"""


def _try_send(data: bytes) -> bool:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(0.3)
    try:
        sock.connect(SOCK_PATH)
        sock.sendall(data)
        return True
    except OSError:
        return False
    finally:
        sock.close()


def send_payload(payload: dict) -> None:
    raw = (json.dumps(payload) + "\n").encode("utf-8")
    if _try_send(raw):
        return

    # Spawn daemon detached and retry briefly
    subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--daemon"],
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )
    for _ in range(20):
        time.sleep(0.04)
        if _try_send(raw):
            return


def handle_client(args: list[str]) -> None:
    if not args:
        return
    cmd = args[0]

    if cmd == "volume-up":
        run_cmd(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "5%+"])
        pct, muted = parse_wpctl_volume(run_cmd(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]))
        send_payload({"icon": volume_icon(pct, muted), "percent": pct, "text": f"{pct}%", "muted": muted})
    elif cmd == "volume-down":
        run_cmd(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "5%-"])
        pct, muted = parse_wpctl_volume(run_cmd(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]))
        send_payload({"icon": volume_icon(pct, muted), "percent": pct, "text": f"{pct}%", "muted": muted})
    elif cmd == "volume-mute":
        run_cmd(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"])
        pct, muted = parse_wpctl_volume(run_cmd(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"]))
        send_payload({
            "icon": volume_icon(pct, muted),
            "percent": pct,
            "text": "Muted" if muted else f"{pct}%",
            "muted": muted,
        })
    elif cmd == "mic-mute":
        run_cmd(["wpctl", "set-mute", "@DEFAULT_AUDIO_SOURCE@", "toggle"])
        pct, muted = parse_wpctl_volume(run_cmd(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"]))
        send_payload({
            "icon": mic_icon(muted),
            "percent": None,
            "title": "Microphone",
            "text": "Muted" if muted else "ON",
            "muted": muted,
        })
    elif cmd == "brightness-up":
        run_cmd(["brightnessctl", "set", "5%+"])
        pct = parse_brightness_m(run_cmd(["brightnessctl", "-m"]))
        send_payload({"icon": brightness_icon(pct), "percent": pct, "text": f"{pct}%", "muted": False})
    elif cmd == "brightness-down":
        run_cmd(["brightnessctl", "set", "5%-"])
        pct = parse_brightness_m(run_cmd(["brightnessctl", "-m"]))
        send_payload({"icon": brightness_icon(pct), "percent": pct, "text": f"{pct}%", "muted": False})
    elif cmd == "show" and len(args) >= 3:
        icon = args[1]
        text = args[2]
        percent = None
        if len(args) >= 4:
            try:
                percent = max(0, min(100, int(args[3])))
            except ValueError:
                percent = None
        payload: dict = {"icon": icon, "percent": percent, "text": f"{percent}%" if percent is not None else text, "muted": False}
        if percent is None:
            payload["title"] = text
            payload["text"] = ""
        send_payload(payload)


def is_daemon_running() -> bool:
    if not os.path.exists(PID_FILE):
        return False
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        if pid != os.getpid():
            os.kill(pid, 0)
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


def cleanup_files() -> None:
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r", encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except OSError:
        pass
    try:
        if os.path.exists(SOCK_PATH):
            os.remove(SOCK_PATH)
    except OSError:
        pass


def read_capslock() -> bool | None:
    paths = sorted(glob.glob("/sys/class/leds/*::capslock/brightness"))
    if not paths:
        return None
    try:
        with open(paths[0], "r", encoding="utf-8") as f:
            return f.read().strip() != "0"
    except OSError:
        return None


def run_daemon() -> None:
    if is_daemon_running():
        return

    # gtk-layer-shell must be preloaded before libwayland-client (via Gtk/gi)
    ctypes.CDLL("libgtk-layer-shell.so")

    import cairo
    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GLib, Gtk, GtkLayerShell

    write_pid()

    if os.path.exists(SOCK_PATH):
        try:
            os.remove(SOCK_PATH)
        except OSError:
            pass

    server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    server.bind(SOCK_PATH)
    server.listen(16)
    server.setblocking(False)

    provider = Gtk.CssProvider()
    colors_state = {"path": "", "mtime": -1.0}

    def reload_css_if_needed() -> None:
        path = get_colors_path()
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = 0.0
        if path != colors_state["path"] or mtime != colors_state["mtime"]:
            try:
                provider.load_from_data(build_css(path).encode("utf-8"))
                colors_state["path"] = path
                colors_state["mtime"] = mtime
            except Exception:
                pass

    reload_css_if_needed()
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
    GtkLayerShell.set_namespace(win, "hypr-osd")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.BOTTOM, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.BOTTOM, 48)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.NONE)

    def make_clickthrough(widget, *_args) -> None:
        if widget.get_window() is not None:
            widget.input_shape_combine_region(cairo.Region())

    win.connect("realize", make_clickthrough)
    win.connect("size-allocate", make_clickthrough)

    card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    card.set_name("osd-card")
    win.add(card)

    icon_lbl = Gtk.Label(label="󰕾")
    icon_lbl.set_name("osd-icon")
    icon_lbl.set_xalign(0.5)

    bar = Gtk.ProgressBar()
    bar.set_valign(Gtk.Align.CENTER)
    bar.set_no_show_all(True)

    title_lbl = Gtk.Label(label="")
    title_lbl.set_name("osd-title")
    title_lbl.set_xalign(0)
    title_lbl.set_no_show_all(True)

    val_lbl = Gtk.Label(label="")
    val_lbl.set_name("osd-value")
    val_lbl.set_xalign(1)

    card.pack_start(icon_lbl, False, False, 0)
    card.pack_start(bar, True, True, 0)
    card.pack_start(title_lbl, True, True, 0)
    card.pack_end(val_lbl, False, False, 0)

    state: dict = {"hide_timer": None, "capslock": read_capslock()}

    def show_osd(payload: dict) -> None:
        reload_css_if_needed()

        icon = str(payload.get("icon", ""))
        text = str(payload.get("text", ""))
        title = str(payload.get("title", ""))
        muted = bool(payload.get("muted", False))
        percent = payload.get("percent")

        icon_lbl.set_text(icon)
        val_lbl.set_text(text)

        i_ctx = icon_lbl.get_style_context()
        v_ctx = val_lbl.get_style_context()
        b_ctx = bar.get_style_context()
        if muted:
            i_ctx.add_class("muted")
            v_ctx.add_class("muted")
            b_ctx.add_class("muted")
        else:
            i_ctx.remove_class("muted")
            v_ctx.remove_class("muted")
            b_ctx.remove_class("muted")

        if percent is not None:
            try:
                frac = max(0.0, min(1.0, float(percent) / 100.0))
            except (TypeError, ValueError):
                frac = 0.0
            bar.set_fraction(frac)
            title_lbl.hide()
            bar.show()
        else:
            title_lbl.set_text(title)
            bar.hide()
            title_lbl.show()

        card.show()
        icon_lbl.show()
        val_lbl.show()
        win.show()

        if state["hide_timer"] is not None:
            GLib.source_remove(state["hide_timer"])

        def _hide() -> bool:
            state["hide_timer"] = None
            win.hide()
            return False

        state["hide_timer"] = GLib.timeout_add(HIDE_MS, _hide)

    def on_accept(_fd, _cond) -> bool:
        try:
            conn, _ = server.accept()
        except OSError:
            return True
        try:
            conn.settimeout(0.2)
            chunks = []
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                chunks.append(data)
                if b"\n" in data:
                    break
            raw = b"".join(chunks).decode("utf-8", errors="ignore").strip()
            for line in raw.splitlines():
                if line:
                    payload = json.loads(line)
                    if isinstance(payload, dict):
                        show_osd(payload)
        except Exception:
            pass
        finally:
            conn.close()
        return True

    def poll_capslock() -> bool:
        cur = read_capslock()
        if cur is not None and state["capslock"] is not None and cur != state["capslock"]:
            state["capslock"] = cur
            show_osd({
                "icon": "󰪛",
                "percent": None,
                "title": "Caps Lock",
                "text": "ON" if cur else "OFF",
                "muted": not cur,
            })
        elif cur is not None:
            state["capslock"] = cur
        return True

    def on_shutdown(*_args) -> None:
        try:
            server.close()
        except OSError:
            pass
        cleanup_files()
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, on_shutdown)
    signal.signal(signal.SIGINT, on_shutdown)

    GLib.io_add_watch(server.fileno(), GLib.IO_IN, on_accept)
    GLib.timeout_add(CAPSLOCK_POLL_MS, poll_capslock)

    try:
        Gtk.main()
    finally:
        try:
            server.close()
        except OSError:
            pass
        cleanup_files()


def main() -> None:
    if len(sys.argv) >= 2 and sys.argv[1] == "--daemon":
        run_daemon()
    else:
        handle_client(sys.argv[1:])


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
