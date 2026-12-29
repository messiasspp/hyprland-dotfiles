#!/usr/bin/env python3
"""Interactive Wayland layer-shell Weather Forecast popup synced with Waybar theme."""

import ctypes
import datetime
import json
import os
import signal
import subprocess
import sys
import threading
import time
import traceback

PID_FILE = "/tmp/waybar-weather-popup.pid"
LOG_FILE = "/tmp/waybar-weather-popup.log"
CACHE_FILE = "/tmp/waybar-weather-cache.json"
CACHE_MAX_AGE_SECS = 900  # 15 minutes
LEAVE_CLOSE_MS = 1200

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(SCRIPT_DIR), "colors.css"),
]

WEATHER_ICONS = {
    "113": "󰖙",  # Clear/Sunny
    "116": "󰖕",  # Partly cloudy
    "119": "󰖐",  # Cloudy
    "122": "󰖐",  # Overcast
    "143": "󰖑",  # Mist
    "248": "󰖑",  # Fog
    "260": "󰖑",  # Freezing fog
    "176": "󰖗",  # Patchy rain
    "263": "󰖗",  # Patchy light drizzle
    "266": "󰖗",  # Light drizzle
    "293": "󰖗",  # Patchy light rain
    "296": "󰖗",  # Light rain
    "299": "󰖖",  # Moderate rain at times
    "302": "󰖖",  # Moderate rain
    "305": "󰖖",  # Heavy rain at times
    "308": "󰖖",  # Heavy rain
    "353": "󰖗",  # Light rain shower
    "356": "󰖖",  # Moderate/heavy rain shower
    "359": "󰖖",  # Torrential rain shower
    "200": "󰖓",  # Thundery outbreaks
    "386": "󰖓",  # Light rain with thunder
    "389": "󰖓",  # Heavy rain with thunder
    "179": "󰖘",  # Patchy snow
    "227": "󰖘",  # Blowing snow
    "230": "󰖘",  # Blizzard
    "323": "󰖘",  # Patchy light snow
    "326": "󰖘",  # Light snow
    "329": "󰖘",  # Patchy moderate snow
    "332": "󰖘",  # Moderate snow
    "335": "󰖘",  # Patchy heavy snow
    "338": "󰖘",  # Heavy snow
    "368": "󰖘",  # Light snow shower
    "371": "󰖘",  # Heavy snow shower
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

#weather-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 22px;
    padding: 14px 16px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
}}

#weather-title {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
}}

#section-title {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface_variant;
}}

#hero-box {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.16) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-top-color: rgba(255, 255, 255, 0.40);
    border-radius: 16px;
    padding: 10px 14px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28);
}}

#hero-icon {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 36px;
    color: @primary;
    min-width: 48px;
}}

#hero-temp {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 26px;
    font-weight: 700;
    color: @on_surface;
}}

#hero-desc {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#stat-lbl {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#hour-card {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.42) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-top-color: rgba(255, 255, 255, 0.36);
    border-radius: 14px;
    padding: 7px 4px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.24);
}}

#hour-time {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#hour-icon {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 17px;
    color: @primary;
}}

#hour-temp {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
}}

#hour-rain {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 9px;
    color: @tertiary;
}}

#day-row {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.12) 0%, alpha(@surface_container, 0.38) 100%);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 14px;
    padding: 6px 12px;
}}

#day-name {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
    min-width: 72px;
}}

#day-icon {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 15px;
    color: @primary;
    min-width: 22px;
}}

#day-desc {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
}}

#day-rain {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @tertiary;
    min-width: 38px;
}}

#day-temps {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
    min-width: 66px;
}}

#status-label {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
    padding: 10px 4px;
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
"""


def _format_hour(raw_time: str) -> str:
    try:
        mins = int(raw_time)
        hour = mins // 100
        return f"{hour:02d}:00"
    except (TypeError, ValueError):
        return str(raw_time)


def _day_label(date_str: str, idx: int) -> str:
    if idx == 0:
        return "Today"
    if idx == 1:
        return "Tomorrow"
    try:
        dt = datetime.date.fromisoformat(date_str)
        return dt.strftime("%A")
    except ValueError:
        return date_str or f"Day {idx + 1}"


def parse_weather_payload(payload: dict, current_hour: int | None = None) -> dict:
    """Parse wttr.in `?format=j1` JSON into structured view data."""
    if current_hour is None:
        current_hour = datetime.datetime.now().hour

    cur = payload["current_condition"][0]
    area = payload.get("nearest_area", [{}])[0].get("areaName", [{}])[0].get("value", "Local")
    code = str(cur.get("weatherCode", ""))
    desc = cur.get("weatherDesc", [{}])[0].get("value", "").strip()

    weather_days = payload.get("weather", [])
    astro = weather_days[0].get("astronomy", [{}])[0] if weather_days else {}

    # Collect upcoming 3-hour slots (from today + tomorrow so late evening still has 5 slots)
    all_slots: list[tuple[int, dict]] = []
    for d_idx, day in enumerate(weather_days[:2]):
        for slot in day.get("hourly", []):
            try:
                slot_hour = int(slot.get("time", "0")) // 100
            except ValueError:
                slot_hour = 0
            abs_hour = d_idx * 24 + slot_hour
            all_slots.append((abs_hour, slot))

    upcoming = [s for h, s in all_slots if h >= current_hour - 1][:5]
    if not upcoming:
        upcoming = [s for _, s in all_slots[:5]]

    hourly = []
    for slot in upcoming:
        s_code = str(slot.get("weatherCode", ""))
        hourly.append({
            "time": _format_hour(slot.get("time", "0")),
            "icon": WEATHER_ICONS.get(s_code, "󰖐"),
            "temp": str(slot.get("tempC", "?")),
            "rain": str(slot.get("chanceofrain", "0")),
        })

    days = []
    for idx, day in enumerate(weather_days[:3]):
        slots = day.get("hourly", [])
        mid = slots[len(slots) // 2] if slots else {}
        d_code = str(mid.get("weatherCode", ""))
        d_desc = mid.get("weatherDesc", [{}])[0].get("value", "").strip() if mid else ""
        try:
            max_rain = max(int(s.get("chanceofrain", 0)) for s in slots) if slots else 0
        except ValueError:
            max_rain = 0
        days.append({
            "label": _day_label(str(day.get("date", "")), idx),
            "icon": WEATHER_ICONS.get(d_code, "󰖐"),
            "desc": d_desc,
            "min_c": str(day.get("mintempC", "?")),
            "max_c": str(day.get("maxtempC", "?")),
            "rain": str(max_rain),
        })

    return {
        "area": str(area),
        "icon": WEATHER_ICONS.get(code, "󰖐"),
        "temp": str(cur.get("temp_C", "?")),
        "feels": str(cur.get("FeelsLikeC", "?")),
        "desc": desc,
        "humidity": str(cur.get("humidity", "?")),
        "wind": str(cur.get("windspeedKmph", "?")),
        "uv": str(cur.get("uvIndex", "?")),
        "visibility": str(cur.get("visibility", "?")),
        "sunrise": str(astro.get("sunrise", "")).strip(),
        "sunset": str(astro.get("sunset", "")).strip(),
        "hourly": hourly,
        "days": days,
    }


def load_cache() -> tuple[dict | None, float]:
    try:
        mtime = os.path.getmtime(CACHE_FILE)
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            payload = json.load(f)
        return payload, time.time() - mtime
    except (OSError, ValueError):
        return None, float("inf")


def fetch_weather() -> dict | None:
    try:
        out = subprocess.check_output(
            ["curl", "-sf", "--max-time", "8", "https://wttr.in/?format=j1"],
            text=True,
            timeout=10,
        )
        payload = json.loads(out)
        tmp = CACHE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        os.replace(tmp, CACHE_FILE)
        return payload
    except Exception:
        return None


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
    GtkLayerShell.set_namespace(win, "waybar-weather-popup")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 6)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    card.set_name("weather-card")
    card.set_size_request(370, -1)
    win.add(card)

    # Header
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_lbl = Gtk.Label(label="󰖕  Weather")
    title_lbl.set_name("weather-title")
    title_lbl.set_xalign(0)
    title_lbl.set_ellipsize(Pango.EllipsizeMode.END)
    refresh_btn = Gtk.Button(label="󰑐")
    refresh_btn.get_style_context().add_class("icon-btn")
    refresh_btn.set_tooltip_text("Refresh forecast")
    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    header.pack_start(title_lbl, True, True, 0)
    header.pack_start(refresh_btn, False, False, 0)
    header.pack_end(close_btn, False, False, 0)
    card.pack_start(header, False, False, 0)

    # Content container
    content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    card.pack_start(content, True, True, 0)

    def show_message(msg: str) -> None:
        for ch in content.get_children():
            content.remove(ch)
        lbl = Gtk.Label(label=msg)
        lbl.set_name("status-label")
        content.pack_start(lbl, False, False, 0)
        content.show_all()

    def render(payload: dict) -> None:
        try:
            data = parse_weather_payload(payload)
        except Exception:
            show_message("Failed to parse weather data")
            return

        title_lbl.set_text(f"󰖕  {data['area']}")

        for ch in content.get_children():
            content.remove(ch)

        # Hero box
        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        hero.set_name("hero-box")

        hero_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        h_icon = Gtk.Label(label=data["icon"])
        h_icon.set_name("hero-icon")
        h_temp = Gtk.Label(label=f"{data['temp']}°C")
        h_temp.set_name("hero-temp")
        h_temp.set_xalign(0)
        h_meta = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        h_meta.set_valign(Gtk.Align.CENTER)
        h_desc = Gtk.Label(label=data["desc"] or "—")
        h_desc.set_name("hero-desc")
        h_desc.set_xalign(0)
        h_desc.set_ellipsize(Pango.EllipsizeMode.END)
        h_desc.set_max_width_chars(24)
        h_feels = Gtk.Label(label=f"Feels like {data['feels']}°C")
        h_feels.set_name("stat-lbl")
        h_feels.set_xalign(0)
        h_meta.pack_start(h_desc, False, False, 0)
        h_meta.pack_start(h_feels, False, False, 0)
        hero_top.pack_start(h_icon, False, False, 0)
        hero_top.pack_start(h_temp, False, False, 0)
        hero_top.pack_start(h_meta, True, True, 0)
        hero.pack_start(hero_top, False, False, 0)

        # Stats row
        stats = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for text in (
            f"󰖎 {data['humidity']}%",
            f"󰖝 {data['wind']} km/h",
            f"󰖙 UV {data['uv']}",
            f"󰈈 {data['visibility']} km",
        ):
            sl = Gtk.Label(label=text)
            sl.set_name("stat-lbl")
            stats.pack_start(sl, True, True, 0)
        hero.pack_start(stats, False, False, 0)

        if data["sunrise"] or data["sunset"]:
            astro_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            if data["sunrise"]:
                sr = Gtk.Label(label=f"󰖜 {data['sunrise']}")
                sr.set_name("stat-lbl")
                sr.set_xalign(0)
                astro_row.pack_start(sr, True, True, 0)
            if data["sunset"]:
                ss = Gtk.Label(label=f"󰖛 {data['sunset']}")
                ss.set_name("stat-lbl")
                ss.set_xalign(1)
                astro_row.pack_end(ss, True, True, 0)
            hero.pack_start(astro_row, False, False, 0)

        content.pack_start(hero, False, False, 0)

        # Hourly forecast
        if data["hourly"]:
            h_lbl = Gtk.Label(label="Today")
            h_lbl.set_name("section-title")
            h_lbl.set_xalign(0)
            content.pack_start(h_lbl, False, False, 0)

            h_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            h_row.set_homogeneous(True)
            for slot in data["hourly"]:
                sc = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                sc.set_name("hour-card")
                t_l = Gtk.Label(label=slot["time"])
                t_l.set_name("hour-time")
                i_l = Gtk.Label(label=slot["icon"])
                i_l.set_name("hour-icon")
                v_l = Gtk.Label(label=f"{slot['temp']}°")
                v_l.set_name("hour-temp")
                r_l = Gtk.Label(label=f"󰖗 {slot['rain']}%")
                r_l.set_name("hour-rain")
                sc.pack_start(t_l, False, False, 0)
                sc.pack_start(i_l, False, False, 0)
                sc.pack_start(v_l, False, False, 0)
                sc.pack_start(r_l, False, False, 0)
                h_row.pack_start(sc, True, True, 0)
            content.pack_start(h_row, False, False, 0)

        # 3-day forecast
        if data["days"]:
            d_lbl = Gtk.Label(label="3-Day Forecast")
            d_lbl.set_name("section-title")
            d_lbl.set_xalign(0)
            content.pack_start(d_lbl, False, False, 0)

            d_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
            for day in data["days"]:
                dr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                dr.set_name("day-row")
                dn = Gtk.Label(label=day["label"])
                dn.set_name("day-name")
                dn.set_xalign(0)
                di = Gtk.Label(label=day["icon"])
                di.set_name("day-icon")
                dd = Gtk.Label(label=day["desc"])
                dd.set_name("day-desc")
                dd.set_xalign(0)
                dd.set_ellipsize(Pango.EllipsizeMode.END)
                dd.set_max_width_chars(14)
                drn = Gtk.Label(label=f"󰖗 {day['rain']}%")
                drn.set_name("day-rain")
                drn.set_xalign(1)
                dt = Gtk.Label(label=f"{day['min_c']}° / {day['max_c']}°")
                dt.set_name("day-temps")
                dt.set_xalign(1)
                dr.pack_start(dn, False, False, 0)
                dr.pack_start(di, False, False, 0)
                dr.pack_start(dd, True, True, 0)
                dr.pack_start(drn, False, False, 0)
                dr.pack_end(dt, False, False, 0)
                d_box.pack_start(dr, False, False, 0)
            content.pack_start(d_box, False, False, 0)

        content.show_all()

    state: dict = {"fetching": False}

    def refresh_async(show_loading: bool = False) -> None:
        if state["fetching"]:
            return
        state["fetching"] = True
        refresh_btn.set_sensitive(False)
        if show_loading:
            show_message("Loading forecast...")

        def _work():
            res = fetch_weather()
            def _done():
                state["fetching"] = False
                refresh_btn.set_sensitive(True)
                if res is not None:
                    render(res)
                elif show_loading:
                    show_message("Unable to reach wttr.in")
                return False
            GLib.idle_add(_done)

        threading.Thread(target=_work, daemon=True).start()

    # Mouse-leave auto-close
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

    refresh_btn.connect("clicked", lambda _b: refresh_async(show_loading=False))
    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("enter-notify-event", on_enter)
    win.connect("leave-notify-event", on_leave)
    win.connect("key-press-event", lambda _w, e: (cleanup_pid(), Gtk.main_quit()) if e.keyval == Gdk.KEY_Escape else False)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    cached, age = load_cache()
    if cached is not None:
        render(cached)
        if age > CACHE_MAX_AGE_SECS:
            refresh_async(show_loading=False)
    else:
        refresh_async(show_loading=True)

    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
