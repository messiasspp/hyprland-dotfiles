#!/usr/bin/env python3
"""Interactive Wayland layer-shell Bluetooth popup synced with Waybar theme."""

import ctypes
import os
import re
import signal
import subprocess
import sys
import threading
import traceback

PID_FILE = "/tmp/waybar-bluetooth-popup.pid"
LOG_FILE = "/tmp/waybar-bluetooth-popup.log"
LEAVE_CLOSE_MS = 1200
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(SCRIPT_DIR), "colors.css"),
]

ICON_MAP = {
    "audio-headset": "󰋋",
    "audio-headphones": "󰋋",
    "audio-card": "󰓃",
    "audio-speaker": "󰓃",
    "input-keyboard": "󰌌",
    "input-mouse": "󰍽",
    "input-gaming": "󰊗",
    "phone": "󰏲",
    "computer": "󰍹",
    "tablet": "󰓶",
    "multimedia-player": "󰦚",
}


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

#bt-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 22px;
    padding: 14px 16px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
}}

#bt-title {{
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

#status-label {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @primary;
    padding: 2px 4px;
}}

#status-error {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @error;
    padding: 2px 4px;
}}

#empty-label {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface_variant;
    padding: 16px 8px;
}}

#dev-icon {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 15px;
    color: @on_surface;
    min-width: 22px;
}}

#dev-sub {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
}}

button.toggle-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-top-color: rgba(255, 255, 255, 0.40);
    border-radius: 999px;
    padding: 2px 10px;
    min-height: 24px;
    transition: all 160ms ease;
}}

button.toggle-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.28) 0%, alpha(@primary, 0.26) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.toggle-active {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.32) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.toggle-active label {{
    color: @on_surface;
}}

button.icon-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.16) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 999px;
    padding: 0px 6px;
    min-width: 26px;
    min-height: 26px;
    transition: all 160ms ease;
}}

button.icon-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.28) 100%);
    border-color: rgba(255, 255, 255, 0.54);
    color: @on_surface;
}}

button.item-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-top-color: rgba(255, 255, 255, 0.38);
    border-radius: 14px;
    padding: 7px 12px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.26);
    transition: all 160ms ease;
}}

button.item-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.28) 0%, alpha(@primary, 0.26) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.item-active {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.28) 0%, alpha(@primary, 0.32) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.item-active label {{
    color: @on_surface;
    font-weight: 700;
}}

button.item-active:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.36) 0%, alpha(@primary, 0.40) 100%);
    color: @on_surface;
}}

button.forget-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 12px;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.42) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-radius: 14px;
    padding: 0px 8px;
    min-width: 30px;
    transition: all 160ms ease;
}}

button.forget-btn:hover {{
    background-image: none;
    background-color: alpha(@error, 0.28);
    border-color: alpha(@error, 0.7);
    color: @error;
}}

button.footer-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.18) 0%, alpha(@surface_container, 0.46) 100%);
    border: 1px solid rgba(255, 255, 255, 0.24);
    border-top-color: rgba(255, 255, 255, 0.44);
    border-radius: 999px;
    padding: 6px 12px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30);
    transition: all 160ms ease;
}}

button.footer-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.28) 100%);
    border-color: rgba(255, 255, 255, 0.56);
    color: @on_surface;
}}

button.close-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @on_surface_variant;
    background-image: none;
    background-color: transparent;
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

scrolledwindow scrollbar slider {{
    background-color: alpha(@primary, 0.45);
    border-radius: 4px;
    min-width: 4px;
}}

scrolledwindow scrollbar trough {{
    background-color: transparent;
}}
"""


def run_cmd(args: list[str], timeout: float = 8.0) -> tuple[int, str, str]:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        return r.returncode, r.stdout, r.stderr
    except Exception as exc:
        return 1, "", str(exc)


def parse_controller_show(text: str) -> tuple[bool, bool]:
    """Return (has_controller, is_powered) from `bluetoothctl show` output."""
    if not text.strip() or "No default controller available" in text:
        return False, False
    m = re.search(r"^\s*Powered:\s*(yes|no)", text, re.MULTILINE | re.IGNORECASE)
    if not m:
        return False, False
    return True, m.group(1).lower() == "yes"


def parse_devices_list(text: str) -> list[tuple[str, str]]:
    """Parse `bluetoothctl devices` lines into (mac, name) tuples."""
    devices: list[tuple[str, str]] = []
    for line in text.splitlines():
        m = re.match(r"^Device\s+([0-9A-Fa-f:]{17})\s*(.*)$", line.strip())
        if m:
            mac = m.group(1)
            name = m.group(2).strip() or mac
            devices.append((mac, name))
    return devices


def parse_device_info(text: str, mac: str, fallback_name: str) -> dict:
    """Parse `bluetoothctl info <MAC>` output."""
    alias_m = re.search(r"^\s*Alias:\s*(.+)$", text, re.MULTILINE)
    conn_m = re.search(r"^\s*Connected:\s*(yes|no)", text, re.MULTILINE | re.IGNORECASE)
    pair_m = re.search(r"^\s*Paired:\s*(yes|no)", text, re.MULTILINE | re.IGNORECASE)
    icon_m = re.search(r"^\s*Icon:\s*(\S+)", text, re.MULTILINE)
    batt_m = re.search(r"^\s*Battery Percentage:.*\((\d+)\)", text, re.MULTILINE)

    icon_name = icon_m.group(1).lower() if icon_m else ""
    glyph = ICON_MAP.get(icon_name, "󰂯")
    connected = bool(conn_m and conn_m.group(1).lower() == "yes")
    paired = bool(pair_m and pair_m.group(1).lower() == "yes")
    battery = int(batt_m.group(1)) if batt_m else None
    name = alias_m.group(1).strip() if alias_m else fallback_name

    return {
        "mac": mac,
        "name": name,
        "connected": connected,
        "paired": paired,
        "icon": glyph,
        "battery": battery,
    }


def fetch_state() -> dict:
    _rc_show, out_show, _ = run_cmd(["bluetoothctl", "show"], timeout=4)
    has_ctrl, powered = parse_controller_show(out_show)
    if not has_ctrl or not powered:
        return {"has_controller": has_ctrl, "powered": powered, "devices": []}

    rc_dev, out_dev, _ = run_cmd(["bluetoothctl", "devices"], timeout=4)
    devices: list[dict] = []
    if rc_dev == 0:
        for mac, name in parse_devices_list(out_dev):
            _rc_i, out_i, _ = run_cmd(["bluetoothctl", "info", mac], timeout=3)
            devices.append(parse_device_info(out_i, mac, name))

    devices.sort(key=lambda d: (not d["connected"], not d["paired"], d["name"].lower()))
    return {"has_controller": True, "powered": True, "devices": devices}


def main() -> None:
    if toggle_existing():
        sys.exit(0)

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
    GtkLayerShell.set_namespace(win, "waybar-bluetooth-popup")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.RIGHT, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 6)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.RIGHT, 40)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.set_name("bt-card")
    card.set_size_request(350, -1)
    win.add(card)

    # Header
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_lbl = Gtk.Label(label="󰂯  Bluetooth")
    title_lbl.set_name("bt-title")
    title_lbl.set_xalign(0)

    power_btn = Gtk.Button(label="OFF")
    power_btn.get_style_context().add_class("toggle-btn")
    power_btn.set_tooltip_text("Toggle Bluetooth power")

    scan_btn = Gtk.Button(label="󰑐")
    scan_btn.get_style_context().add_class("icon-btn")
    scan_btn.set_tooltip_text("Scan for devices (10s)")

    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")

    header.pack_start(title_lbl, True, True, 0)
    header.pack_start(power_btn, False, False, 0)
    header.pack_start(scan_btn, False, False, 0)
    header.pack_end(close_btn, False, False, 0)
    card.pack_start(header, False, False, 0)

    # Status label (hidden when empty)
    status_lbl = Gtk.Label(label="")
    status_lbl.set_name("status-label")
    status_lbl.set_xalign(0)
    status_lbl.set_line_wrap(True)
    status_lbl.set_max_width_chars(42)
    status_lbl.set_no_show_all(True)
    card.pack_start(status_lbl, False, False, 0)

    sec_lbl = Gtk.Label(label="Devices")
    sec_lbl.set_name("section-title")
    sec_lbl.set_xalign(0)
    sec_lbl.set_margin_top(2)
    card.pack_start(sec_lbl, False, False, 0)

    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroller.set_overlay_scrolling(False)
    scroller.set_propagate_natural_height(True)
    scroller.set_max_content_height(280)
    list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    list_box.set_margin_end(4)
    scroller.add(list_box)
    card.pack_start(scroller, True, True, 0)

    footer_btn = Gtk.Button(label="󰂯  Open blueman")
    footer_btn.get_style_context().add_class("footer-btn")
    footer_btn.set_margin_top(2)
    card.pack_start(footer_btn, False, False, 0)

    state: dict = {
        "busy": False,
        "scanning": False,
        "has_controller": False,
        "powered": False,
        "status_timer": None,
    }

    def set_status(msg: str, is_error: bool = False, auto_clear_ms: int = 0) -> None:
        if state["status_timer"] is not None:
            GLib.source_remove(state["status_timer"])
            state["status_timer"] = None
        if not msg:
            status_lbl.hide()
            return
        status_lbl.set_name("status-error" if is_error else "status-label")
        status_lbl.set_text(msg)
        status_lbl.show()
        if auto_clear_ms > 0:
            def _clear():
                state["status_timer"] = None
                status_lbl.hide()
                return False
            state["status_timer"] = GLib.timeout_add(auto_clear_ms, _clear)

    def run_bg(worker, on_done=None) -> None:
        def _target():
            res = worker()
            if on_done is not None:
                GLib.idle_add(lambda: (on_done(res), False)[1])
        threading.Thread(target=_target, daemon=True).start()

    def toggle_device(dev: dict) -> None:
        mac, name = dev["mac"], dev["name"]
        if dev["connected"]:
            set_status(f"Disconnecting {name}...")
            def _work():
                return run_cmd(["bluetoothctl", "disconnect", mac], timeout=12)
            def _done(res):
                rc, out, err = res
                if rc == 0 and "Failed" not in out:
                    set_status(f"Disconnected from {name}", auto_clear_ms=3000)
                else:
                    set_status((err or out).strip() or "Disconnect failed", is_error=True, auto_clear_ms=5000)
                refresh_async()
            run_bg(_work, _done)
        elif dev["paired"]:
            set_status(f"Connecting to {name}...")
            def _work():
                return run_cmd(["bluetoothctl", "connect", mac], timeout=18)
            def _done(res):
                rc, out, err = res
                if rc == 0 and "Failed" not in out and "not available" not in out.lower():
                    set_status(f"Connected to {name}", auto_clear_ms=3000)
                else:
                    msg = (err or out).strip().splitlines()[-1] if (err or out).strip() else "Connection failed"
                    set_status(msg, is_error=True, auto_clear_ms=5000)
                refresh_async()
            run_bg(_work, _done)
        else:
            set_status(f"Pairing with {name}...")
            def _work():
                rc1, out1, err1 = run_cmd(["bluetoothctl", "pair", mac], timeout=25)
                if rc1 != 0 or "Failed" in out1:
                    return rc1 or 1, out1, err1
                run_cmd(["bluetoothctl", "trust", mac], timeout=6)
                return run_cmd(["bluetoothctl", "connect", mac], timeout=18)
            def _done(res):
                rc, out, err = res
                if rc == 0 and "Failed" not in out:
                    set_status(f"Connected to {name}", auto_clear_ms=3000)
                else:
                    msg = (err or out).strip().splitlines()[-1] if (err or out).strip() else "Pairing failed"
                    set_status(msg, is_error=True, auto_clear_ms=6000)
                refresh_async()
            run_bg(_work, _done)

    def forget_device(dev: dict) -> None:
        mac, name = dev["mac"], dev["name"]
        set_status(f"Removing {name}...")
        def _work():
            return run_cmd(["bluetoothctl", "remove", mac], timeout=8)
        def _done(res):
            rc, _out, err = res
            if rc == 0:
                set_status(f"Removed {name}", auto_clear_ms=2500)
            else:
                set_status(err.strip() or "Failed to remove device", is_error=True, auto_clear_ms=5000)
            refresh_async()
        run_bg(_work, _done)

    def render_state(data: dict) -> None:
        state["has_controller"] = data["has_controller"]
        state["powered"] = data["powered"]

        p_ctx = power_btn.get_style_context()
        if not data["has_controller"]:
            power_btn.set_sensitive(False)
            power_btn.set_label("None")
            p_ctx.remove_class("toggle-active")
            scan_btn.set_sensitive(False)
        else:
            power_btn.set_sensitive(True)
            power_btn.set_label("ON" if data["powered"] else "OFF")
            if data["powered"]:
                p_ctx.add_class("toggle-active")
                scan_btn.set_sensitive(not state["scanning"])
            else:
                p_ctx.remove_class("toggle-active")
                scan_btn.set_sensitive(False)

        for child in list_box.get_children():
            list_box.remove(child)

        if not data["has_controller"]:
            empty = Gtk.Label(label="No Bluetooth controller found")
            empty.set_name("empty-label")
            list_box.pack_start(empty, False, False, 0)
        elif not data["powered"]:
            empty = Gtk.Label(label="Bluetooth is turned off")
            empty.set_name("empty-label")
            list_box.pack_start(empty, False, False, 0)
        elif not data["devices"]:
            empty = Gtk.Label(label="No devices found — click 󰑐 to scan")
            empty.set_name("empty-label")
            list_box.pack_start(empty, False, False, 0)
        else:
            for dev in data["devices"]:
                row_wrap = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

                btn = Gtk.Button()
                ctx = btn.get_style_context()
                ctx.add_class("item-btn")
                if dev["connected"]:
                    ctx.add_class("item-active")

                inner = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                icon_lbl = Gtk.Label(label=dev["icon"])
                icon_lbl.set_name("dev-icon")

                text_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
                name_lbl = Gtk.Label(label=dev["name"])
                name_lbl.set_xalign(0)
                name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
                name_lbl.set_max_width_chars(24)

                if dev["connected"]:
                    sub = "Connected"
                elif dev["paired"]:
                    sub = "Paired"
                else:
                    sub = "Available"
                if dev["battery"] is not None:
                    sub = f"{sub}  •  {dev['battery']}%"

                sub_lbl = Gtk.Label(label=sub)
                sub_lbl.set_name("dev-sub")
                sub_lbl.set_xalign(0)

                text_box.pack_start(name_lbl, False, False, 0)
                text_box.pack_start(sub_lbl, False, False, 0)
                inner.pack_start(icon_lbl, False, False, 0)
                inner.pack_start(text_box, True, True, 0)
                btn.add(inner)
                btn.connect("clicked", lambda _b, d=dev: toggle_device(d))
                row_wrap.pack_start(btn, True, True, 0)

                if dev["paired"]:
                    f_btn = Gtk.Button(label="󰆴")
                    f_btn.get_style_context().add_class("forget-btn")
                    f_btn.set_tooltip_text(f"Forget {dev['name']}")
                    f_btn.connect("clicked", lambda _b, d=dev: forget_device(d))
                    row_wrap.pack_end(f_btn, False, False, 0)

                list_box.pack_start(row_wrap, False, False, 0)

        list_box.show_all()

    def refresh_async() -> bool:
        if state["busy"]:
            return True
        state["busy"] = True
        def _done(data):
            state["busy"] = False
            render_state(data)
        run_bg(fetch_state, _done)
        return True

    def on_toggle_power(_b) -> None:
        if not state["has_controller"]:
            return
        target = "off" if state["powered"] else "on"
        set_status(f"Turning Bluetooth {target}...")
        def _work():
            if target == "on":
                run_cmd(["rfkill", "unblock", "bluetooth"], timeout=4)
            return run_cmd(["bluetoothctl", "power", target], timeout=8)
        def _done(res):
            rc, out, err = res
            if rc == 0 and "Failed" not in out:
                set_status(f"Bluetooth {target}", auto_clear_ms=2500)
            else:
                set_status((err or out).strip() or f"Failed to turn Bluetooth {target}", is_error=True, auto_clear_ms=5000)
            GLib.timeout_add(400, lambda: (refresh_async(), False)[1])
        run_bg(_work, _done)

    def on_scan(_b) -> None:
        if not state["has_controller"] or not state["powered"] or state["scanning"]:
            return
        state["scanning"] = True
        scan_btn.set_sensitive(False)
        set_status("Scanning for devices (10s)...")
        def _work():
            return run_cmd(["bluetoothctl", "--timeout", "10", "scan", "on"], timeout=14)
        def _done(_res):
            state["scanning"] = False
            scan_btn.set_sensitive(state["powered"])
            set_status("Scan complete", auto_clear_ms=2500)
            refresh_async()
        run_bg(_work, _done)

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

    power_btn.connect("clicked", on_toggle_power)
    scan_btn.connect("clicked", on_scan)
    footer_btn.connect("clicked", lambda _b: (subprocess.Popen(["blueman-manager"]), cleanup_pid(), Gtk.main_quit()))
    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("enter-notify-event", on_enter)
    win.connect("leave-notify-event", on_leave)
    win.connect("key-press-event", lambda _w, e: (cleanup_pid(), Gtk.main_quit()) if e.keyval == Gdk.KEY_Escape else False)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    refresh_async()
    GLib.timeout_add(4000, refresh_async)
    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
