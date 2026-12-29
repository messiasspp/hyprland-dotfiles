#!/usr/bin/env python3
"""Apple Liquid Glass Power & System Dashboard (replaces wleave).

Shows PC state, live CPU/GPU/RAM/Disk telemetry, top 10 running processes
(sortable by CPU/RAM with quick kill), an Open btop action, and all 6 power
controls with keybinds (l/e/u/h/r/s, b for btop, Escape to close).
"""

import ctypes
import datetime
import getpass
import glob
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import traceback

PID_FILE = "/tmp/hypr-power-menu.pid"
LOG_FILE = "/tmp/hypr-power-menu.log"

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "waybar", "colors.css"),
]
AVATAR_CANDIDATES = [
    "/tmp/hyprland-dotfiles/assets/user.png",
    os.path.expanduser("~/hyprland-dotfiles/assets/user.png"),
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
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
}}

#power-backdrop {{
    background-color: rgba(0, 0, 0, 0.06);
}}

#hero-card,
#panel-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 24px;
    padding: 16px 20px;
    box-shadow: 0 18px 44px rgba(0, 0, 0, 0.48), inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
}}

#avatar-frame {{
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.45);
    background-color: alpha(@surface_container, 0.5);
    padding: 2px;
}}

#user-host {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 16px;
    font-weight: 700;
    color: @on_surface;
}}

#pc-meta {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#hero-clock {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 26px;
    font-weight: 700;
    color: @on_surface;
}}

#hero-date {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#panel-title {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
}}

#metric-box {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-top-color: rgba(255, 255, 255, 0.36);
    border-radius: 14px;
    padding: 9px 12px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.26);
}}

#metric-label {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
}}

#metric-val {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
}}

progressbar trough {{
    background-color: rgba(255, 255, 255, 0.16);
    border-radius: 999px;
    min-height: 7px;
}}

progressbar progress {{
    background-image: none;
    background-color: @primary;
    border-radius: 999px;
    min-height: 7px;
}}

#proc-row {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.12) 0%, alpha(@surface_container, 0.38) 100%);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 12px;
    padding: 4px 10px;
}}

#proc-name {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface;
}}

#proc-stat {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @on_surface_variant;
}}

button.sort-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 999px;
    padding: 2px 10px;
    transition: all 160ms ease;
}}

button.sort-active {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.34) 100%);
    border-color: rgba(255, 255, 255, 0.54);
    color: @on_surface;
}}

button.sort-active label {{
    color: @on_surface;
}}

button.kill-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    color: @on_surface_variant;
    background-image: none;
    background-color: transparent;
    border: none;
    border-radius: 999px;
    padding: 0px 4px;
    min-width: 18px;
    min-height: 18px;
}}

button.kill-btn:hover {{
    background-color: alpha(@error, 0.28);
    color: @error;
}}

button.pill-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.20) 0%, alpha(@surface_container, 0.48) 100%);
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-top-color: rgba(255, 255, 255, 0.48);
    border-radius: 999px;
    padding: 6px 14px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.34);
    transition: all 160ms ease;
}}

button.pill-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.34) 0%, alpha(@primary, 0.34) 100%);
    border-color: rgba(255, 255, 255, 0.62);
    color: @on_surface;
}}

button.close-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 14px;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.16) 0%, alpha(@surface_container, 0.42) 100%);
    border: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: 999px;
    padding: 4px;
    min-width: 30px;
    min-height: 30px;
    transition: all 160ms ease;
}}

button.close-btn:hover {{
    background-image: none;
    background-color: alpha(@error, 0.32);
    border-color: alpha(@error, 0.7);
    color: @error;
}}

button.power-btn {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@surface_container, 0.48) 45%, alpha(@background, 0.60) 100%);
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-top-color: rgba(255, 255, 255, 0.54);
    border-bottom-color: rgba(255, 255, 255, 0.14);
    border-radius: 22px;
    padding: 16px 10px;
    box-shadow: 0 14px 32px rgba(0, 0, 0, 0.42), inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.10);
    transition: all 180ms ease;
}}

button.power-btn:hover,
button.power-btn:focus {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.36) 0%, alpha(@primary, 0.36) 100%);
    border-color: rgba(255, 255, 255, 0.66);
    box-shadow: inset 0 1px 2px rgba(255, 255, 255, 0.58);
}}

button.power-danger:hover,
button.power-danger:focus {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.32) 0%, alpha(@error, 0.42) 100%);
    border-color: rgba(255, 255, 255, 0.62);
}}

#power-icon {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 28px;
    color: @on_surface;
}}

#power-icon-danger {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 28px;
    color: @error;
}}

#power-label {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 12px;
    font-weight: 700;
    color: @on_surface;
}}

#key-badge {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: @on_surface_variant;
    background-color: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.24);
    border-radius: 999px;
    padding: 1px 7px;
}}
"""


def read_uptime() -> str:
    try:
        with open("/proc/uptime", "r", encoding="utf-8") as f:
            sec = int(float(f.read().split()[0]))
        days, rem = divmod(sec, 86400)
        hours, rem = divmod(rem, 3600)
        mins = rem // 60
        if days > 0:
            return f"{days}d {hours}h {mins}m"
        return f"{hours}h {mins}m"
    except OSError:
        return "?"


def read_pc_state() -> dict:
    try:
        load1, load5, _ = os.getloadavg()
        load_str = f"{load1:.2f} / {load5:.2f}"
    except OSError:
        load_str = "?"
    now = datetime.datetime.now()
    return {
        "user": getpass.getuser(),
        "host": socket.gethostname(),
        "kernel": platform.release().split("-")[0],
        "uptime": read_uptime(),
        "load": load_str,
        "time": now.strftime("%H:%M"),
        "date": now.strftime("%A, %d %b"),
    }


def read_cpu_sample() -> tuple[int, int]:
    try:
        with open("/proc/stat", "r", encoding="utf-8") as f:
            parts = f.readline().split()[1:]
        vals = [int(x) for x in parts]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        return idle, sum(vals)
    except OSError:
        return 0, 0


def read_cpu_temp() -> int | None:
    for path in ("/sys/class/hwmon/hwmon2/temp1_input", "/sys/class/thermal/thermal_zone0/temp"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return int(f.read().strip()) // 1000
        except (OSError, ValueError):
            continue
    return None


def _fmt_vram(used_mib: float, total_mib: float) -> str:
    if total_mib <= 0:
        return ""
    if total_mib < 1024:
        return f"{int(round(used_mib))}/{int(round(total_mib))} MiB"
    return f"{used_mib / 1024:.1f}/{total_mib / 1024:.1f} GiB"


def read_gpu() -> dict | None:
    for dev_dir in sorted(glob.glob("/sys/class/drm/card[0-9]*/device")):
        busy_path = os.path.join(dev_dir, "gpu_busy_percent")
        if not os.path.isfile(busy_path):
            continue
        try:
            with open(busy_path, "r", encoding="utf-8") as f:
                busy = max(0, min(100, int(f.read().strip())))
        except (OSError, ValueError):
            continue

        temp: int | None = None
        for t_path in sorted(glob.glob(os.path.join(dev_dir, "hwmon", "hwmon*", "temp1_input"))):
            try:
                with open(t_path, "r", encoding="utf-8") as f:
                    temp = int(f.read().strip()) // 1000
                break
            except (OSError, ValueError):
                continue

        vram_str = ""
        try:
            with open(os.path.join(dev_dir, "mem_info_vram_used"), "r", encoding="utf-8") as f:
                used_b = int(f.read().strip())
            with open(os.path.join(dev_dir, "mem_info_vram_total"), "r", encoding="utf-8") as f:
                total_b = int(f.read().strip())
            vram_str = _fmt_vram(used_b / (1024 * 1024), total_b / (1024 * 1024))
        except (OSError, ValueError):
            pass

        return {"busy": busy, "temp": temp, "vram_str": vram_str}

    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.check_output(
                [
                    "nvidia-smi",
                    "--query-gpu=utilization.gpu,temperature.gpu,memory.used,memory.total",
                    "--format=csv,noheader,nounits",
                ],
                text=True,
                timeout=2,
            ).splitlines()[0]
            parts = [p.strip() for p in out.split(",")]
            if len(parts) >= 4:
                return {
                    "busy": max(0, min(100, int(float(parts[0])))),
                    "temp": int(float(parts[1])),
                    "vram_str": _fmt_vram(float(parts[2]), float(parts[3])),
                }
        except Exception:
            pass

    return None


def read_mem() -> tuple[float, float, float]:
    info: dict[str, int] = {}
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) >= 2:
                    info[parts[0].rstrip(":")] = int(parts[1])
    except OSError:
        return 0.0, 0.0, 0.0
    total_kb = info.get("MemTotal", 1)
    avail_kb = info.get("MemAvailable", 0)
    used_kb = max(0, total_kb - avail_kb)
    return used_kb / (1024 * 1024), total_kb / (1024 * 1024), used_kb / total_kb


def read_disk() -> tuple[str, str, float]:
    try:
        out = subprocess.check_output(["df", "-hP", "/"], text=True, timeout=2).splitlines()[1].split()
        pct = int(out[4].rstrip("%")) / 100.0 if out[4].endswith("%") else 0.0
        return out[2], out[1], max(0.0, min(1.0, pct))
    except Exception:
        return "?", "?", 0.0


def read_top_procs(sort_by: str = "cpu", limit: int = 10) -> list[tuple[int, str, float, float]]:
    flag = "-pcpu" if sort_by == "cpu" else "-pmem"
    try:
        out = subprocess.check_output(
            ["ps", "-eo", "pid,comm,pcpu,pmem", "--no-headers", f"--sort={flag}"],
            text=True,
            timeout=2,
        )
    except Exception:
        return []
    rows: list[tuple[int, str, float, float]] = []
    for line in out.splitlines():
        parts = line.split(None, 3)
        if len(parts) < 4:
            continue
        try:
            rows.append((int(parts[0]), parts[1], float(parts[2]), float(parts[3])))
        except ValueError:
            continue
        if len(rows) >= limit:
            break
    return rows


def main() -> None:
    if toggle_existing():
        sys.exit(0)

    ctypes.CDLL("libgtk-layer-shell.so")

    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("GdkPixbuf", "2.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, GtkLayerShell, Pango

    write_pid()

    def close_app(*_args) -> None:
        cleanup_pid()
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, close_app)
    signal.signal(signal.SIGINT, close_app)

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
    GtkLayerShell.set_namespace(win, "hypr-power-menu")
    for edge in (
        GtkLayerShell.Edge.TOP,
        GtkLayerShell.Edge.BOTTOM,
        GtkLayerShell.Edge.LEFT,
        GtkLayerShell.Edge.RIGHT,
    ):
        GtkLayerShell.set_anchor(win, edge, True)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.EXCLUSIVE)

    # Fullscreen EventBox so clicking outside the dashboard closes it
    backdrop = Gtk.EventBox()
    backdrop.set_name("power-backdrop")
    backdrop.set_visible_window(True)
    win.add(backdrop)

    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    root.set_halign(Gtk.Align.CENTER)
    root.set_valign(Gtk.Align.CENTER)
    root.set_size_request(900, -1)

    # Stop clicks inside the dashboard from closing the overlay
    dashboard_ev = Gtk.EventBox()
    dashboard_ev.set_visible_window(False)
    dashboard_ev.add(root)
    dashboard_ev.connect("button-press-event", lambda _w, _e: True)
    backdrop.add(dashboard_ev)
    backdrop.connect("button-press-event", lambda _w, _e: (close_app(), True)[1])

    user_name = getpass.getuser()
    mon_cmd = "btop" if shutil.which("btop") else "top"

    def run_and_close(cmd: list[str]) -> None:
        subprocess.Popen(cmd, start_new_session=True)
        close_app()

    # ── 1. Hero Card (PC State) ────────────────────────────────────────────────
    hero = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
    hero.set_name("hero-card")

    avatar_path = next((p for p in AVATAR_CANDIDATES if os.path.isfile(p)), None)
    if avatar_path:
        try:
            frame = Gtk.Box()
            frame.set_name("avatar-frame")
            frame.set_valign(Gtk.Align.CENTER)
            pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(avatar_path, 48, 48, True)
            img = Gtk.Image.new_from_pixbuf(pix)
            frame.add(img)
            hero.pack_start(frame, False, False, 0)
        except Exception:
            pass

    pc_info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    pc_info.set_valign(Gtk.Align.CENTER)
    user_host_lbl = Gtk.Label(label="")
    user_host_lbl.set_name("user-host")
    user_host_lbl.set_xalign(0)
    pc_meta_lbl = Gtk.Label(label="")
    pc_meta_lbl.set_name("pc-meta")
    pc_meta_lbl.set_xalign(0)
    pc_info.pack_start(user_host_lbl, False, False, 0)
    pc_info.pack_start(pc_meta_lbl, False, False, 0)
    hero.pack_start(pc_info, True, True, 0)

    clock_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    clock_box.set_valign(Gtk.Align.CENTER)
    clock_lbl = Gtk.Label(label="")
    clock_lbl.set_name("hero-clock")
    clock_lbl.set_xalign(1)
    date_lbl = Gtk.Label(label="")
    date_lbl.set_name("hero-date")
    date_lbl.set_xalign(1)
    clock_box.pack_start(clock_lbl, False, False, 0)
    clock_box.pack_start(date_lbl, False, False, 0)
    hero.pack_start(clock_box, False, False, 8)

    btop_hero_btn = Gtk.Button(label=f"󰄨  Open {mon_cmd}  [B]")
    btop_hero_btn.get_style_context().add_class("pill-btn")
    btop_hero_btn.set_valign(Gtk.Align.CENTER)
    btop_hero_btn.connect("clicked", lambda _b: run_and_close(["kitty", "-e", mon_cmd]))
    hero.pack_start(btop_hero_btn, False, False, 4)

    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    close_btn.set_valign(Gtk.Align.CENTER)
    close_btn.connect("clicked", close_app)
    hero.pack_end(close_btn, False, False, 0)

    root.pack_start(hero, False, False, 0)

    # ── 2. Middle Split Row (Telemetry | Top 10 Running Apps) ──────────────────
    mid_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
    mid_row.set_homogeneous(True)

    # Left: System Telemetry
    sys_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    sys_card.set_name("panel-card")
    sys_title = Gtk.Label(label="  System Telemetry")
    sys_title.set_name("panel-title")
    sys_title.set_xalign(0)
    sys_card.pack_start(sys_title, False, False, 0)

    def make_metric(label_text: str):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        box.set_name("metric-box")
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        lbl = Gtk.Label(label=label_text)
        lbl.set_name("metric-label")
        lbl.set_xalign(0)
        val = Gtk.Label(label="—")
        val.set_name("metric-val")
        val.set_xalign(1)
        top.pack_start(lbl, True, True, 0)
        top.pack_end(val, False, False, 0)
        bar = Gtk.ProgressBar()
        box.pack_start(top, False, False, 0)
        box.pack_start(bar, False, False, 0)
        sys_card.pack_start(box, False, False, 0)
        return box, val, bar

    _cpu_box, cpu_val, cpu_bar = make_metric("  CPU")
    gpu_box, gpu_val, gpu_bar = make_metric("󰢮  GPU")
    _ram_box, ram_val, ram_bar = make_metric("  RAM")
    _disk_box, disk_val, disk_bar = make_metric("󰋊  Disk (/)")

    spacer = Gtk.Box()
    sys_card.pack_start(spacer, True, True, 0)

    btop_btn = Gtk.Button(label=f"󰄨  Launch {mon_cmd} Monitor")
    btop_btn.get_style_context().add_class("pill-btn")
    btop_btn.connect("clicked", lambda _b: run_and_close(["kitty", "-e", mon_cmd]))
    sys_card.pack_start(btop_btn, False, False, 0)

    # Right: Top 10 Running Apps
    apps_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    apps_card.set_name("panel-card")
    apps_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    apps_title = Gtk.Label(label="󰀻  Top 10 Running Apps")
    apps_title.set_name("panel-title")
    apps_title.set_xalign(0)
    sort_cpu_btn = Gtk.Button(label="CPU")
    sort_cpu_btn.get_style_context().add_class("sort-btn")
    sort_cpu_btn.get_style_context().add_class("sort-active")
    sort_ram_btn = Gtk.Button(label="RAM")
    sort_ram_btn.get_style_context().add_class("sort-btn")
    apps_hdr.pack_start(apps_title, True, True, 0)
    apps_hdr.pack_start(sort_cpu_btn, False, False, 0)
    apps_hdr.pack_start(sort_ram_btn, False, False, 0)
    apps_card.pack_start(apps_hdr, False, False, 0)

    procs_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    apps_card.pack_start(procs_box, True, True, 0)

    mid_row.pack_start(sys_card, True, True, 0)
    mid_row.pack_start(apps_card, True, True, 0)
    root.pack_start(mid_row, False, False, 0)

    # ── 3. Bottom Power Actions (6 Liquid Glass Tiles) ─────────────────────────
    power_actions = [
        ("󰌾", "Lock", "L", ["hyprlock"], False),
        ("󰍃", "Logout", "E", ["loginctl", "terminate-user", user_name], False),
        ("󰤄", "Suspend", "U", ["systemctl", "suspend"], False),
        ("󰒲", "Hibernate", "H", ["systemctl", "hibernate"], False),
        ("󰜉", "Reboot", "R", ["systemctl", "reboot"], True),
        ("⏻", "Shutdown", "S", ["systemctl", "poweroff"], True),
    ]
    key_map: dict[int, list[str]] = {
        Gdk.KEY_l: ["hyprlock"],
        Gdk.KEY_e: ["loginctl", "terminate-user", user_name],
        Gdk.KEY_u: ["systemctl", "suspend"],
        Gdk.KEY_h: ["systemctl", "hibernate"],
        Gdk.KEY_r: ["systemctl", "reboot"],
        Gdk.KEY_s: ["systemctl", "poweroff"],
        Gdk.KEY_b: ["kitty", "-e", mon_cmd],
    }

    power_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
    power_row.set_homogeneous(True)
    for icon, label, key_ch, cmd, is_danger in power_actions:
        btn = Gtk.Button()
        ctx = btn.get_style_context()
        ctx.add_class("power-btn")
        if is_danger:
            ctx.add_class("power-danger")
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        inner.set_halign(Gtk.Align.CENTER)
        i_lbl = Gtk.Label(label=icon)
        i_lbl.set_name("power-icon-danger" if is_danger else "power-icon")
        t_lbl = Gtk.Label(label=label)
        t_lbl.set_name("power-label")
        k_lbl = Gtk.Label(label=key_ch)
        k_lbl.set_name("key-badge")
        k_lbl.set_halign(Gtk.Align.CENTER)
        inner.pack_start(i_lbl, False, False, 0)
        inner.pack_start(t_lbl, False, False, 0)
        inner.pack_start(k_lbl, False, False, 0)
        btn.add(inner)
        btn.connect("clicked", lambda _b, c=cmd: run_and_close(c))
        power_row.pack_start(btn, True, True, 0)

    root.pack_start(power_row, False, False, 0)

    state = {"prev_cpu": read_cpu_sample(), "sort": "cpu"}

    def kill_pid(pid: int) -> None:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        GLib.timeout_add(300, lambda: (refresh(), False)[1])

    def set_sort(mode: str) -> None:
        state["sort"] = mode
        c_ctx = sort_cpu_btn.get_style_context()
        r_ctx = sort_ram_btn.get_style_context()
        if mode == "cpu":
            c_ctx.add_class("sort-active")
            r_ctx.remove_class("sort-active")
        else:
            r_ctx.add_class("sort-active")
            c_ctx.remove_class("sort-active")
        refresh()

    def refresh() -> bool:
        pc = read_pc_state()
        user_host_lbl.set_text(f"{pc['user']}@{pc['host']}")
        pc_meta_lbl.set_text(
            f"Kernel {pc['kernel']}  •  Up {pc['uptime']}  •  Load {pc['load']}"
        )
        clock_lbl.set_text(pc["time"])
        date_lbl.set_text(pc["date"])

        # CPU
        prev_idle, prev_total = state["prev_cpu"]
        cur_idle, cur_total = read_cpu_sample()
        state["prev_cpu"] = (cur_idle, cur_total)
        d_total = max(1, cur_total - prev_total)
        d_idle = max(0, cur_idle - prev_idle)
        cpu_pct = max(0.0, min(1.0, 1.0 - (d_idle / d_total)))
        temp = read_cpu_temp()
        temp_s = f"  •  {temp}°C" if temp is not None else ""
        cpu_val.set_text(f"{int(round(cpu_pct * 100))}%{temp_s}")
        cpu_bar.set_fraction(cpu_pct)

        # GPU
        gpu = read_gpu()
        if gpu is not None:
            parts = [f"{gpu['busy']}%"]
            if gpu["temp"] is not None:
                parts.append(f"{gpu['temp']}°C")
            if gpu["vram_str"]:
                parts.append(gpu["vram_str"])
            gpu_val.set_text("  •  ".join(parts))
            gpu_bar.set_fraction(max(0.0, min(1.0, gpu["busy"] / 100.0)))
            gpu_box.show()
        else:
            gpu_box.hide()

        # RAM
        used_g, total_g, ram_pct = read_mem()
        ram_val.set_text(f"{used_g:.1f} / {total_g:.1f} GiB")
        ram_bar.set_fraction(ram_pct)

        # Disk
        d_used, d_total_s, d_pct = read_disk()
        disk_val.set_text(f"{d_used} / {d_total_s} ({int(round(d_pct * 100))}%)")
        disk_bar.set_fraction(d_pct)

        # Top 10 apps/processes
        for child in procs_box.get_children():
            procs_box.remove(child)
        for pid, comm, pcpu, pmem in read_top_procs(state["sort"], 10):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            row.set_name("proc-row")
            name_lbl = Gtk.Label(label=comm)
            name_lbl.set_name("proc-name")
            name_lbl.set_xalign(0)
            name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            name_lbl.set_max_width_chars(20)
            stat_lbl = Gtk.Label(label=f"C {pcpu:4.1f}%  M {pmem:4.1f}%")
            stat_lbl.set_name("proc-stat")
            k_btn = Gtk.Button(label="󰅖")
            k_btn.get_style_context().add_class("kill-btn")
            k_btn.set_tooltip_text(f"Send SIGTERM to {comm} ({pid})")
            k_btn.connect("clicked", lambda _b, p=pid: kill_pid(p))
            row.pack_start(name_lbl, True, True, 0)
            row.pack_start(stat_lbl, False, False, 0)
            row.pack_end(k_btn, False, False, 0)
            procs_box.pack_start(row, False, False, 0)
        procs_box.show_all()
        return True

    def on_key(_w, e) -> bool:
        if e.keyval == Gdk.KEY_Escape:
            close_app()
            return True
        kv = Gdk.keyval_to_lower(e.keyval)
        if kv in key_map:
            run_and_close(key_map[kv])
            return True
        return False

    sort_cpu_btn.connect("clicked", lambda _b: set_sort("cpu"))
    sort_ram_btn.connect("clicked", lambda _b: set_sort("ram"))
    win.connect("key-press-event", on_key)
    win.connect("destroy", close_app)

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
