#!/usr/bin/env python3
"""Interactive Wayland layer-shell System Monitor popup synced with Waybar theme."""

import ctypes
import glob
import os
import shutil
import signal
import subprocess
import sys
import traceback

PID_FILE = "/tmp/waybar-system-popup.pid"
LOG_FILE = "/tmp/waybar-system-popup.log"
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

#sys-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.56) 38%, alpha(@background, 0.68) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 22px;
    padding: 14px 16px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
}}

#sys-title {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
}}

#sys-uptime {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
}}

#metric-box {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-top-color: rgba(255, 255, 255, 0.36);
    border-radius: 14px;
    padding: 8px 12px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.26);
}}

#metric-label {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 700;
    color: @on_surface;
}}

#metric-val {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface_variant;
}}

progressbar trough {{
    background-color: @surface_container_high;
    border-radius: 4px;
    min-height: 7px;
}}

progressbar progress {{
    background-image: none;
    background-color: @primary;
    border-radius: 4px;
    min-height: 7px;
}}

#proc-row {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.12) 0%, alpha(@surface_container, 0.38) 100%);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 12px;
    padding: 5px 10px;
}}

#proc-name {{
    font-family: "JetBrains Mono", sans-serif;
    font-size: 11px;
    font-weight: 600;
    color: @on_surface;
}}

#proc-stat {{
    font-family: "JetBrains Mono", sans-serif;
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
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.32) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.sort-active label {{
    color: @on_surface;
}}

button.kill-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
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
"""


def read_cpu_sample() -> tuple[int, int]:
    try:
        with open("/proc/stat", "r", encoding="utf-8") as f:
            parts = f.readline().split()[1:]
        vals = [int(x) for x in parts]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
        return idle, total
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
    """Read live AMD GPU telemetry from sysfs, with nvidia-smi fallback."""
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
        used_path = os.path.join(dev_dir, "mem_info_vram_used")
        total_path = os.path.join(dev_dir, "mem_info_vram_total")
        try:
            with open(used_path, "r", encoding="utf-8") as f:
                used_b = int(f.read().strip())
            with open(total_path, "r", encoding="utf-8") as f:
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
                busy = max(0, min(100, int(float(parts[0]))))
                temp = int(float(parts[1]))
                vram_str = _fmt_vram(float(parts[2]), float(parts[3]))
                return {"busy": busy, "temp": temp, "vram_str": vram_str}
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
    pct = used_kb / total_kb
    return used_kb / (1024 * 1024), total_kb / (1024 * 1024), pct


def read_disk() -> tuple[str, str, float]:
    try:
        out = subprocess.check_output(["df", "-hP", "/"], text=True, timeout=2).splitlines()[1].split()
        used, total = out[2], out[1]
        pct = int(out[4].rstrip("%")) / 100.0 if out[4].endswith("%") else 0.0
        return used, total, max(0.0, min(1.0, pct))
    except Exception:
        return "?", "?", 0.0


def read_uptime() -> str:
    try:
        with open("/proc/uptime", "r", encoding="utf-8") as f:
            sec = int(float(f.read().split()[0]))
        days, rem = divmod(sec, 86400)
        hours, rem = divmod(rem, 3600)
        mins = rem // 60
        if days > 0:
            return f"up {days}d {hours}h {mins}m"
        return f"up {hours}h {mins}m"
    except OSError:
        return ""


def read_top_procs(sort_by: str = "cpu", limit: int = 5) -> list[tuple[int, str, float, float]]:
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
            pid = int(parts[0])
            comm = parts[1]
            pcpu = float(parts[2])
            pmem = float(parts[3])
            rows.append((pid, comm, pcpu, pmem))
        except ValueError:
            continue
        if len(rows) >= limit:
            break
    return rows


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
    GtkLayerShell.set_namespace(win, "waybar-system-popup")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.RIGHT, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 6)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.RIGHT, 260)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.set_name("sys-card")
    card.set_size_request(350, -1)
    win.add(card)

    # Header
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    title_lbl = Gtk.Label(label="  System")
    title_lbl.set_name("sys-title")
    title_lbl.set_xalign(0)
    uptime_lbl = Gtk.Label(label="")
    uptime_lbl.set_name("sys-uptime")
    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    header.pack_start(title_lbl, False, False, 0)
    header.pack_start(uptime_lbl, True, True, 0)
    header.pack_end(close_btn, False, False, 0)
    card.pack_start(header, False, False, 0)

    def make_metric(icon_title: str):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.set_name("metric-box")
        top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        lbl = Gtk.Label(label=icon_title)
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
        card.pack_start(box, False, False, 0)
        return box, val, bar

    _cpu_box, cpu_val, cpu_bar = make_metric("  CPU")
    gpu_box, gpu_val, gpu_bar = make_metric("󰢮  GPU")
    _ram_box, ram_val, ram_bar = make_metric("  RAM")
    _disk_box, disk_val, disk_bar = make_metric("󰋊  Disk (/)")

    # Top processes header + sort toggles
    proc_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    proc_hdr.set_margin_top(2)
    proc_title = Gtk.Label(label="Top Processes")
    proc_title.set_name("metric-label")
    proc_title.set_xalign(0)
    sort_cpu_btn = Gtk.Button(label="CPU")
    sort_cpu_btn.get_style_context().add_class("sort-btn")
    sort_cpu_btn.get_style_context().add_class("sort-active")
    sort_ram_btn = Gtk.Button(label="RAM")
    sort_ram_btn.get_style_context().add_class("sort-btn")
    proc_hdr.pack_start(proc_title, True, True, 0)
    proc_hdr.pack_start(sort_cpu_btn, False, False, 0)
    proc_hdr.pack_start(sort_ram_btn, False, False, 0)
    card.pack_start(proc_hdr, False, False, 0)

    procs_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    card.pack_start(procs_box, False, False, 0)

    mon_cmd = "btop" if shutil.which("btop") else "top"
    footer_btn = Gtk.Button(label=f"󰄨  Open {mon_cmd}")
    footer_btn.get_style_context().add_class("footer-btn")
    footer_btn.set_margin_top(2)
    card.pack_start(footer_btn, False, False, 0)

    state = {"prev_cpu": read_cpu_sample(), "sort": "cpu"}

    def kill_pid(pid: int):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        GLib.timeout_add(300, lambda: (refresh(), False)[1])

    def set_sort(mode: str):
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
        uptime_lbl.set_text(read_uptime())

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

        # Top 5 processes
        for child in procs_box.get_children():
            procs_box.remove(child)
        for pid, comm, pcpu, pmem in read_top_procs(state["sort"], 5):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            row.set_name("proc-row")
            name_lbl = Gtk.Label(label=comm)
            name_lbl.set_name("proc-name")
            name_lbl.set_xalign(0)
            name_lbl.set_ellipsize(Pango.EllipsizeMode.END)
            name_lbl.set_max_width_chars(18)
            stat_lbl = Gtk.Label(label=f"{pcpu:4.1f}%  {pmem:4.1f}%")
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

    sort_cpu_btn.connect("clicked", lambda _b: set_sort("cpu"))
    sort_ram_btn.connect("clicked", lambda _b: set_sort("ram"))
    footer_btn.connect("clicked", lambda _b: (subprocess.Popen(["kitty", "-e", mon_cmd]), cleanup_pid(), Gtk.main_quit()))
    close_btn.connect("clicked", lambda _b: (cleanup_pid(), Gtk.main_quit()))
    win.connect("enter-notify-event", on_enter)
    win.connect("leave-notify-event", on_leave)
    win.connect("key-press-event", lambda _w, e: (cleanup_pid(), Gtk.main_quit()) if e.keyval == Gdk.KEY_Escape else False)
    win.connect("destroy", lambda _w: (cleanup_pid(), Gtk.main_quit()))

    win.show_all()
    refresh()
    GLib.timeout_add(2000, refresh)
    Gtk.main()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
