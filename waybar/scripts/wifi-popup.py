#!/usr/bin/env python3
"""Interactive Wayland layer-shell Network (Wi-Fi / Ethernet) popup synced with Waybar theme."""

import ctypes
import os
import signal
import subprocess
import sys
import threading
import traceback

PID_FILE = "/tmp/waybar-wifi-popup.pid"
LOG_FILE = "/tmp/waybar-wifi-popup.log"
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

#wifi-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 22px;
    padding: 14px 16px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
}}

#wifi-title {{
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

#active-box {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-top-color: rgba(255, 255, 255, 0.36);
    border-radius: 14px;
    padding: 8px 12px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.26);
}}

#active-name {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
}}

#active-sub {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
}}

#pw-box {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.18) 0%, alpha(@surface_container, 0.48) 100%);
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-top-color: rgba(255, 255, 255, 0.48);
    border-radius: 16px;
    padding: 10px 12px;
}}

#pw-label {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
}}

entry {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.16) 0%, alpha(@background, 0.50) 100%);
    border: 1px solid rgba(255, 255, 255, 0.26);
    border-radius: 999px;
    padding: 4px 12px;
    min-height: 28px;
}}

entry:focus {{
    border-color: rgba(255, 255, 255, 0.58);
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

#item-meta {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
}}

button.action-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.16) 0%, alpha(@surface_container, 0.46) 100%);
    border: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: 999px;
    padding: 3px 10px;
    transition: all 160ms ease;
}}

button.action-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.28) 100%);
    border-color: rgba(255, 255, 255, 0.54);
    color: @on_surface;
}}

button.action-primary {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.38) 100%);
    border-color: rgba(255, 255, 255, 0.52);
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


def split_nmcli_line(line: str) -> list[str]:
    """Split an nmcli `-t` line on unescaped colons while unescaping `\\:` and `\\\\`."""
    fields: list[str] = []
    buf: list[str] = []
    escaped = False
    for ch in line:
        if escaped:
            buf.append(ch)
            escaped = False
        elif ch == "\\":
            escaped = True
        elif ch == ":":
            fields.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
    if escaped:
        buf.append("\\")
    fields.append("".join(buf))
    return fields


def signal_icon(strength: int) -> str:
    if strength >= 80:
        return "󰤨"
    if strength >= 60:
        return "󰤥"
    if strength >= 40:
        return "󰤢"
    if strength >= 20:
        return "󰤟"
    return "󰤯"


def is_open_security(security: str) -> bool:
    sec = security.strip().upper()
    return not sec or sec in ("--", "NONE", "OPEN")


def parse_devices(text: str) -> tuple[list[dict], str | None]:
    """Parse `nmcli -t -f DEVICE,TYPE,STATE,CONNECTION device` output."""
    active: list[dict] = []
    wifi_dev: str | None = None
    for line in text.splitlines():
        parts = split_nmcli_line(line)
        if len(parts) < 4:
            continue
        dev, dtype, state, conn = parts[0], parts[1], parts[2], parts[3]
        if dtype == "wifi" and wifi_dev is None:
            wifi_dev = dev
        if dtype in ("wifi", "ethernet") and state == "connected":
            active.append({"device": dev, "type": dtype, "connection": conn, "ip": ""})
    return active, wifi_dev


def parse_saved_wifi(text: str) -> set[str]:
    """Parse `nmcli -t -f NAME,TYPE connection show` output for wireless profiles."""
    saved: set[str] = set()
    for line in text.splitlines():
        parts = split_nmcli_line(line)
        if len(parts) >= 2 and parts[1] == "802-11-wireless":
            saved.add(parts[0])
    return saved


def parse_wifi_list(text: str) -> list[dict]:
    """Parse `nmcli -t -f IN-USE,SSID,SIGNAL,SECURITY device wifi list` output."""
    by_ssid: dict[str, dict] = {}
    for line in text.splitlines():
        parts = split_nmcli_line(line)
        if len(parts) < 4:
            continue
        in_use = parts[0].strip() == "*"
        ssid = parts[1].strip()
        if not ssid:
            continue
        try:
            strength = int(parts[2].strip())
        except ValueError:
            strength = 0
        security = parts[3].strip()
        existing = by_ssid.get(ssid)
        if existing is None or (in_use and not existing["in_use"]) or (
            in_use == existing["in_use"] and strength > existing["signal"]
        ):
            by_ssid[ssid] = {
                "ssid": ssid,
                "in_use": in_use,
                "signal": strength,
                "security": security,
            }
    return sorted(by_ssid.values(), key=lambda x: (not x["in_use"], -x["signal"], x["ssid"].lower()))


def fetch_state() -> dict:
    rc_dev, out_dev, _ = run_cmd(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"])
    active, wifi_dev = parse_devices(out_dev) if rc_dev == 0 else ([], None)

    for item in active:
        rc_ip, out_ip, _ = run_cmd(["nmcli", "-g", "IP4.ADDRESS", "device", "show", item["device"]])
        if rc_ip == 0 and out_ip.strip():
            item["ip"] = out_ip.splitlines()[0].strip()

    rc_radio, out_radio, _ = run_cmd(["nmcli", "radio", "wifi"])
    wifi_enabled = rc_radio == 0 and out_radio.strip().lower() == "enabled"

    saved: set[str] = set()
    rc_conn, out_conn, _ = run_cmd(["nmcli", "-t", "-f", "NAME,TYPE", "connection", "show"])
    if rc_conn == 0:
        saved = parse_saved_wifi(out_conn)

    networks: list[dict] = []
    if wifi_dev and wifi_enabled:
        rc_wifi, out_wifi, _ = run_cmd(
            ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list"]
        )
        if rc_wifi == 0:
            networks = parse_wifi_list(out_wifi)

    return {
        "active": active,
        "wifi_dev": wifi_dev,
        "wifi_enabled": wifi_enabled,
        "saved": saved,
        "networks": networks,
    }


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
    GtkLayerShell.set_namespace(win, "waybar-wifi-popup")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.RIGHT, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 6)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.RIGHT, 12)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.set_name("wifi-card")
    card.set_size_request(350, -1)
    win.add(card)

    # Header
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_lbl = Gtk.Label(label="󰤨  Network")
    title_lbl.set_name("wifi-title")
    title_lbl.set_xalign(0)

    wifi_toggle_btn = Gtk.Button(label="Wi-Fi")
    wifi_toggle_btn.get_style_context().add_class("toggle-btn")
    wifi_toggle_btn.set_tooltip_text("Toggle Wi-Fi radio")

    rescan_btn = Gtk.Button(label="󰑐")
    rescan_btn.get_style_context().add_class("icon-btn")
    rescan_btn.set_tooltip_text("Rescan Wi-Fi networks")

    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")

    header.pack_start(title_lbl, True, True, 0)
    header.pack_start(wifi_toggle_btn, False, False, 0)
    header.pack_start(rescan_btn, False, False, 0)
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

    # Active connections summary
    active_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    active_box.set_no_show_all(True)
    card.pack_start(active_box, False, False, 0)

    # Password prompt (hidden until needed)
    pw_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    pw_box.set_name("pw-box")
    pw_box.set_no_show_all(True)

    pw_label = Gtk.Label(label="")
    pw_label.set_name("pw-label")
    pw_label.set_xalign(0)
    pw_label.set_ellipsize(Pango.EllipsizeMode.END)
    pw_label.set_max_width_chars(34)

    pw_entry_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    pw_entry = Gtk.Entry()
    pw_entry.set_visibility(False)
    pw_entry.set_placeholder_text("Wi-Fi password")
    pw_eye_btn = Gtk.Button(label="󰈈")
    pw_eye_btn.get_style_context().add_class("icon-btn")
    pw_eye_btn.set_tooltip_text("Show / hide password")
    pw_entry_row.pack_start(pw_entry, True, True, 0)
    pw_entry_row.pack_end(pw_eye_btn, False, False, 0)

    pw_btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    pw_connect_btn = Gtk.Button(label="Connect")
    pw_connect_btn.get_style_context().add_class("action-btn")
    pw_connect_btn.get_style_context().add_class("action-primary")
    pw_cancel_btn = Gtk.Button(label="Cancel")
    pw_cancel_btn.get_style_context().add_class("action-btn")
    pw_btn_row.pack_end(pw_connect_btn, False, False, 0)
    pw_btn_row.pack_end(pw_cancel_btn, False, False, 0)

    pw_box.pack_start(pw_label, False, False, 0)
    pw_box.pack_start(pw_entry_row, False, False, 0)
    pw_box.pack_start(pw_btn_row, False, False, 0)
    pw_label.show()
    pw_entry.show()
    pw_eye_btn.show()
    pw_entry_row.show()
    pw_connect_btn.show()
    pw_cancel_btn.show()
    pw_btn_row.show()
    card.pack_start(pw_box, False, False, 0)

    # Wi-Fi section header
    sec_lbl = Gtk.Label(label="Wi-Fi Networks")
    sec_lbl.set_name("section-title")
    sec_lbl.set_xalign(0)
    sec_lbl.set_margin_top(2)
    card.pack_start(sec_lbl, False, False, 0)

    # Scrollable Wi-Fi list
    scroller = Gtk.ScrolledWindow()
    scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    scroller.set_overlay_scrolling(False)
    scroller.set_propagate_natural_height(True)
    scroller.set_max_content_height(260)
    list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    list_box.set_margin_end(4)
    scroller.add(list_box)
    card.pack_start(scroller, True, True, 0)

    # Footer
    editor_btn = Gtk.Button(label="󰒓  Network Editor")
    editor_btn.get_style_context().add_class("footer-btn")
    editor_btn.set_margin_top(2)
    card.pack_start(editor_btn, False, False, 0)

    state: dict = {
        "busy": False,
        "wifi_dev": None,
        "wifi_enabled": False,
        "saved": set(),
        "pending_ssid": None,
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

    def hide_pw_prompt() -> None:
        state["pending_ssid"] = None
        pw_entry.set_text("")
        pw_box.hide()

    def show_pw_prompt(ssid: str) -> None:
        state["pending_ssid"] = ssid
        pw_label.set_text(f"Password for {ssid}")
        pw_entry.set_text("")
        pw_entry.set_visibility(False)
        pw_eye_btn.set_label("󰈈")
        pw_box.show()
        pw_entry.grab_focus()

    def run_bg(worker, on_done=None) -> None:
        def _target():
            res = worker()
            if on_done is not None:
                GLib.idle_add(lambda: (on_done(res), False)[1])
        threading.Thread(target=_target, daemon=True).start()

    def disconnect_device(dev: str, label: str) -> None:
        set_status(f"Disconnecting {label}...")
        def _work():
            return run_cmd(["nmcli", "device", "disconnect", dev], timeout=12)
        def _done(res):
            rc, _out, err = res
            if rc == 0:
                set_status(f"Disconnected from {label}", auto_clear_ms=3000)
            else:
                set_status(err.strip() or f"Failed to disconnect {label}", is_error=True, auto_clear_ms=5000)
            refresh_async()
        run_bg(_work, _done)

    def connect_wifi(ssid: str, password: str | None = None) -> None:
        hide_pw_prompt()
        set_status(f"Connecting to {ssid}...")
        saved = ssid in state["saved"]
        def _work():
            if password is not None:
                return run_cmd(["nmcli", "device", "wifi", "connect", ssid, "password", password], timeout=25)
            if saved:
                rc, out, err = run_cmd(["nmcli", "connection", "up", ssid], timeout=20)
                if rc == 0:
                    return rc, out, err
            return run_cmd(["nmcli", "device", "wifi", "connect", ssid], timeout=25)
        def _done(res):
            rc, _out, err = res
            if rc == 0:
                set_status(f"Connected to {ssid}", auto_clear_ms=3000)
            else:
                msg = (err.strip() or "Connection failed").splitlines()[-1]
                set_status(msg, is_error=True, auto_clear_ms=6000)
            refresh_async()
        run_bg(_work, _done)

    def render_state(data: dict) -> None:
        state["wifi_dev"] = data["wifi_dev"]
        state["wifi_enabled"] = data["wifi_enabled"]
        state["saved"] = data["saved"]

        # Header toggle
        t_ctx = wifi_toggle_btn.get_style_context()
        if data["wifi_dev"] is None:
            wifi_toggle_btn.set_sensitive(False)
            wifi_toggle_btn.set_label("No Wi-Fi")
            t_ctx.remove_class("toggle-active")
            rescan_btn.set_sensitive(False)
        else:
            wifi_toggle_btn.set_sensitive(True)
            wifi_toggle_btn.set_label("ON" if data["wifi_enabled"] else "OFF")
            if data["wifi_enabled"]:
                t_ctx.add_class("toggle-active")
                rescan_btn.set_sensitive(True)
            else:
                t_ctx.remove_class("toggle-active")
                rescan_btn.set_sensitive(False)

        # Active connections box
        for child in active_box.get_children():
            active_box.remove(child)
        if data["active"]:
            for conn in data["active"]:
                box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                box.set_name("active-box")
                icon = "󰤨" if conn["type"] == "wifi" else "󰈀"
                info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                name_lbl = Gtk.Label(label=f"{icon}  {conn['connection'] or conn['device']}")
                name_lbl.set_name("active-name")
                name_lbl.set_xalign(0)
                name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
                name_lbl.set_max_width_chars(24)
                sub_parts = [conn["device"]]
                if conn["ip"]:
                    sub_parts.append(conn["ip"])
                sub_lbl = Gtk.Label(label="  •  ".join(sub_parts))
                sub_lbl.set_name("active-sub")
                sub_lbl.set_xalign(0)
                info.pack_start(name_lbl, False, False, 0)
                info.pack_start(sub_lbl, False, False, 0)
                box.pack_start(info, True, True, 0)
                if conn["type"] == "wifi":
                    disc_btn = Gtk.Button(label="Disconnect")
                    disc_btn.get_style_context().add_class("action-btn")
                    disc_btn.set_valign(Gtk.Align.CENTER)
                    disc_btn.connect(
                        "clicked",
                        lambda _b, d=conn["device"], c=conn["connection"]: disconnect_device(d, c or d),
                    )
                    box.pack_end(disc_btn, False, False, 0)
                active_box.pack_start(box, False, False, 0)
            active_box.show_all()
            active_box.show()
        else:
            active_box.hide()

        # Wi-Fi networks list
        for child in list_box.get_children():
            list_box.remove(child)

        if data["wifi_dev"] is None:
            empty = Gtk.Label(label="No Wi-Fi adapter detected")
            empty.set_name("empty-label")
            list_box.pack_start(empty, False, False, 0)
        elif not data["wifi_enabled"]:
            empty = Gtk.Label(label="Wi-Fi is turned off")
            empty.set_name("empty-label")
            list_box.pack_start(empty, False, False, 0)
        elif not data["networks"]:
            empty = Gtk.Label(label="No networks found — click 󰑐 to scan")
            empty.set_name("empty-label")
            list_box.pack_start(empty, False, False, 0)
        else:
            for net in data["networks"]:
                ssid = net["ssid"]
                in_use = net["in_use"]
                strength = net["signal"]
                secured = not is_open_security(net["security"])
                saved = ssid in data["saved"]

                btn = Gtk.Button()
                ctx = btn.get_style_context()
                ctx.add_class("item-btn")
                if in_use:
                    ctx.add_class("item-active")

                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                sig_lbl = Gtk.Label(label=signal_icon(strength))
                name_lbl = Gtk.Label(label=ssid)
                name_lbl.set_xalign(0)
                name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
                name_lbl.set_max_width_chars(21)

                meta_parts = []
                if in_use:
                    meta_parts.append("󰄬")
                elif saved:
                    meta_parts.append("󰍀")
                if secured:
                    meta_parts.append("󰌾")
                meta_parts.append(f"{strength}%")
                meta_lbl = Gtk.Label(label=" ".join(meta_parts))
                meta_lbl.set_name("item-meta")

                row.pack_start(sig_lbl, False, False, 0)
                row.pack_start(name_lbl, True, True, 0)
                row.pack_end(meta_lbl, False, False, 0)
                btn.add(row)

                def _on_click(_b, n=net, is_saved=saved):
                    if n["in_use"] and state["wifi_dev"]:
                        disconnect_device(state["wifi_dev"], n["ssid"])
                    elif is_saved or is_open_security(n["security"]):
                        connect_wifi(n["ssid"])
                    else:
                        show_pw_prompt(n["ssid"])

                btn.connect("clicked", _on_click)
                list_box.pack_start(btn, False, False, 0)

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

    def on_toggle_wifi(_b) -> None:
        if state["wifi_dev"] is None:
            return
        target = "off" if state["wifi_enabled"] else "on"
        hide_pw_prompt()
        set_status(f"Turning Wi-Fi {target}...")
        def _work():
            return run_cmd(["nmcli", "radio", "wifi", target], timeout=10)
        def _done(res):
            rc, _out, err = res
            if rc == 0:
                set_status(f"Wi-Fi {target}", auto_clear_ms=2500)
            else:
                set_status(err.strip() or f"Failed to turn Wi-Fi {target}", is_error=True, auto_clear_ms=5000)
            GLib.timeout_add(400, lambda: (refresh_async(), False)[1])
        run_bg(_work, _done)

    def on_rescan(_b) -> None:
        if state["wifi_dev"] is None or not state["wifi_enabled"]:
            return
        rescan_btn.set_sensitive(False)
        set_status("Scanning for networks...")
        def _work():
            return run_cmd(["nmcli", "device", "wifi", "rescan"], timeout=15)
        def _done(res):
            rc, _out, err = res
            rescan_btn.set_sensitive(True)
            if rc == 0:
                set_status("Scan complete", auto_clear_ms=2500)
            else:
                set_status(err.strip() or "Scan failed", is_error=True, auto_clear_ms=4000)
            refresh_async()
        run_bg(_work, _done)

    def on_pw_submit(_widget) -> None:
        ssid = state["pending_ssid"]
        pw = pw_entry.get_text()
        if ssid and pw:
            connect_wifi(ssid, password=pw)

    def on_pw_eye(_b) -> None:
        vis = not pw_entry.get_visibility()
        pw_entry.set_visibility(vis)
        pw_eye_btn.set_label("󰈉" if vis else "󰈈")

    def on_key(_w, e) -> bool:
        if e.keyval == Gdk.KEY_Escape:
            if state["pending_ssid"] is not None:
                hide_pw_prompt()
                return True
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
        if state["pending_ssid"] is not None:
            return False
        cancel_auto_close()

        def _do_close() -> bool:
            close_timer["id"] = None
            cleanup_pid()
            Gtk.main_quit()
            return False

        close_timer["id"] = GLib.timeout_add(LEAVE_CLOSE_MS, _do_close)
        return False

    wifi_toggle_btn.connect("clicked", on_toggle_wifi)
    rescan_btn.connect("clicked", on_rescan)
    pw_entry.connect("activate", on_pw_submit)
    pw_connect_btn.connect("clicked", on_pw_submit)
    pw_cancel_btn.connect("clicked", lambda _b: hide_pw_prompt())
    pw_eye_btn.connect("clicked", on_pw_eye)
    editor_btn.connect("clicked", lambda _b: (subprocess.Popen(["nm-connection-editor"]), cleanup_pid(), Gtk.main_quit()))
    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("enter-notify-event", on_enter)
    win.connect("leave-notify-event", on_leave)
    win.connect("key-press-event", on_key)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    refresh_async()
    GLib.timeout_add(5000, refresh_async)
    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
