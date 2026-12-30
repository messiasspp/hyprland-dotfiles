#!/usr/bin/env python3
"""Wayland desktop Cava visualizer overlay (bottom 66% gradient + themed bars at 66% opacity).

Activates smoothly only when media is Playing via playerctl, stays 100% click-through,
and live-reloads colors from matugen's generated colors.css.
"""

import ctypes
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import threading

PID_FILE = "/tmp/desktop-cava.pid"
CAVA_CONF = "/tmp/desktop-cava.ini"
NUM_BARS = 64
FPS = 60

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
MPRIS_ART_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/scripts/mpris-art.sh"),
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "waybar", "scripts", "mpris-art.sh"),
]
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "waybar", "colors.css"),
]

DEFAULT_COLORS = {
    "background": (0.08, 0.08, 0.10),
    "primary": (0.80, 0.65, 0.97),
    "secondary": (0.54, 0.71, 0.98),
    "tertiary": (0.65, 0.89, 0.63),
    "on_surface": (0.90, 0.88, 0.91),
    "on_surface_variant": (0.79, 0.77, 0.81),
    "on_primary": (0.10, 0.08, 0.14),
    "surface_container": (0.13, 0.12, 0.14),
    "outline_variant": (0.28, 0.27, 0.31),
}


def hex_to_rgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    if len(h) == 6:
        return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)
    return DEFAULT_COLORS["primary"]


def parse_colors_css(path: str) -> dict[str, tuple[float, float, float]]:
    colors = dict(DEFAULT_COLORS)
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        for key in DEFAULT_COLORS:
            m = re.search(rf"@define-color\s+{key}\s+(#[0-9a-fA-F]{{6}})\s*;", text)
            if m:
                colors[key] = hex_to_rgb(m.group(1))
    except OSError:
        pass
    return colors


def find_colors_path() -> str:
    return next((p for p in COLORS_CANDIDATES if os.path.exists(p)), COLORS_CANDIDATES[0])


def find_mpris_art_script() -> str | None:
    return next((p for p in MPRIS_ART_CANDIDATES if os.path.isfile(p)), None)


def write_cava_config() -> None:
    cfg = f"""[general]
bars = {NUM_BARS}
framerate = {FPS}
autosens = 1

[output]
method = raw
raw_target = /dev/stdout
data_format = binary
bit_format = 8bit

[smoothing]
monstercat = 1
waves = 0
noise_reduction = 77
"""
    with open(CAVA_CONF, "w", encoding="utf-8") as f:
        f.write(cfg)


def rounded_rect(ctx, x: float, y: float, w: float, h: float, r: float) -> None:
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_soft_shadow(ctx, x: float, y: float, w: float, h: float, r: float, vis: float) -> None:
    steps = 8
    for i in range(steps, 0, -1):
        spread = i * 2.5
        alpha = (0.085 * (1.0 - i / (steps + 1.5))) * vis
        rounded_rect(ctx, x - spread, y - spread + 4.0, w + spread * 2.0, h + spread * 2.0, r + spread * 0.6)
        ctx.set_source_rgba(0.0, 0.0, 0.0, alpha)
        ctx.fill()


def compute_layout(width: int, height: int, has_art: bool) -> dict:
    max_bar_h = height * 0.42
    pad = 14.0
    card_x = 20.0
    art_size = min(188.0, height * 0.38) if has_art else 0.0
    ctrl_w = 244.0  # 68 + 10 + 88 + 10 + 68
    card_h = (art_size + pad * 2.0) if has_art else 148.0
    card_w = (pad + art_size + 18.0 + ctrl_w + pad) if has_art else (pad * 2.0 + ctrl_w)
    card_y = height - card_h - 20.0
    art_x = card_x + pad
    art_y = card_y + pad
    ctrl_x = (art_x + art_size + 18.0) if has_art else (card_x + pad)
    btn_h = 40.0
    btn_y = card_y + card_h - pad - btn_h - 6.0
    title_y = btn_y - 68.0
    artist_y = btn_y - 36.0
    spacing = 10.0
    buttons = [
        ("previous", "󰒮", ctrl_x, btn_y, 68.0, btn_h),
        ("play-pause", "󰏤", ctrl_x + 68.0 + spacing, btn_y, 88.0, btn_h),
        ("next", "󰒭", ctrl_x + 68.0 + spacing + 88.0 + spacing, btn_y, 68.0, btn_h),
    ]
    return {
        "card_x": card_x,
        "card_y": card_y,
        "card_w": card_w,
        "card_h": card_h,
        "art_x": art_x,
        "art_y": art_y,
        "art_size": art_size,
        "ctrl_x": ctrl_x,
        "ctrl_w": ctrl_w,
        "title_y": title_y,
        "artist_y": artist_y,
        "btn_y": btn_y,
        "btn_h": btn_h,
        "buttons": buttons,
        "bars_x": 0.0,
        "right_pad": 0.0,
        "max_bar_h": max_bar_h,
    }


def draw_text(ctx, x: float, y: float, max_w: float, text: str, font_desc_str: str, rgb: tuple[float, float, float], alpha: float) -> None:
    import gi

    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo

    layout = PangoCairo.create_layout(ctx)
    layout.set_font_description(Pango.FontDescription(font_desc_str))
    layout.set_text(text, -1)
    layout.set_width(int(max_w * Pango.SCALE))
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)
    ctx.move_to(x, y)
    PangoCairo.show_layout(ctx, layout)


def render_bars(ctx, width: int, height: int, levels: list[float], max_bar_h: float, colors: dict[str, tuple[float, float, float]], alpha: float) -> None:
    import cairo

    pri = colors["primary"]
    sec = colors["secondary"]
    ter = colors["tertiary"]

    gap = max(2.0, width / (NUM_BARS * 5.0))
    bar_w = (width - gap * (NUM_BARS - 1)) / NUM_BARS
    if bar_w < 1.0:
        bar_w = max(1.0, width / NUM_BARS)
        gap = 0.0
    radius = min(bar_w / 2.0, 8.0)

    for i in range(NUM_BARS):
        val = levels[i] if i < len(levels) else 0.0
        bh = max(0.0, min(max_bar_h, val * max_bar_h))
        if bh < 2.0:
            continue
        x = i * (bar_w + gap)
        y = height - bh
        r = min(radius, bh / 2.0)

        # Rounded-top capsule bar path
        ctx.new_sub_path()
        ctx.arc(x + bar_w - r, y + r, r, -math.pi / 2, 0)
        ctx.line_to(x + bar_w, height)
        ctx.line_to(x, height)
        ctx.line_to(x, y + r)
        ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        ctx.close_path()

        # Translucent Liquid Glass body fill
        bar_grad = cairo.LinearGradient(x, y, x, height)
        bar_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.42 * alpha)
        bar_grad.add_color_stop_rgba(0.22, pri[0], pri[1], pri[2], 0.44 * alpha)
        bar_grad.add_color_stop_rgba(0.65, sec[0], sec[1], sec[2], 0.32 * alpha)
        bar_grad.add_color_stop_rgba(1.0, ter[0], ter[1], ter[2], 0.18 * alpha)
        ctx.set_source(bar_grad)
        ctx.fill_preserve()

        # 1.0px luminous specular rim
        rim_grad = cairo.LinearGradient(x, y, x, height)
        rim_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.68 * alpha)
        rim_grad.add_color_stop_rgba(0.45, 1.0, 1.0, 1.0, 0.22 * alpha)
        rim_grad.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.08 * alpha)
        ctx.set_source(rim_grad)
        ctx.set_line_width(1.0)
        ctx.stroke()

        # Top-left glass glint highlight
        if bh > r * 2.5 and bar_w >= 6.0:
            glint_end = y + min(bh * 0.45, 42.0)
            glint_grad = cairo.LinearGradient(x + 2.0, y + r, x + 2.0, glint_end)
            glint_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.38 * alpha)
            glint_grad.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.0)
            ctx.set_source(glint_grad)
            ctx.set_line_width(1.2)
            ctx.move_to(x + 2.0, y + r)
            ctx.line_to(x + 2.0, glint_end)
            ctx.stroke()


def render_frame(
    ctx,
    width: int,
    height: int,
    levels: list[float],
    vis: float,
    colors: dict[str, tuple[float, float, float]],
    art_surface=None,
    title: str = "",
    artist: str = "",
    hover_btn: str | None = None,
    bass: float = 0.0,
) -> None:
    import cairo

    ctx.set_operator(cairo.OPERATOR_SOURCE)
    ctx.set_source_rgba(0, 0, 0, 0)
    ctx.paint()

    if vis <= 0.002 or width <= 0 or height <= 0:
        return

    ctx.set_operator(cairo.OPERATOR_OVER)

    # Layer 1: Smooth gradient to pure black across the bottom 66% surface
    bg_grad = cairo.LinearGradient(0, 0, 0, height)
    bg_grad.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
    bg_grad.add_color_stop_rgba(0.35, 0.0, 0.0, 0.0, 0.55 * vis)
    bg_grad.add_color_stop_rgba(0.70, 0.0, 0.0, 0.0, 0.92 * vis)
    bg_grad.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 1.0 * vis)
    ctx.rectangle(0, 0, width, height)
    ctx.set_source(bg_grad)
    ctx.fill()

    # Layer 2: Full-width Cava bars (100% edge-to-edge, 0px left/right padding) at 66% opacity
    pri = colors["primary"]
    sec = colors["secondary"]
    ter = colors["tertiary"]
    on_surf = colors["on_surface"]
    on_surf_var = colors["on_surface_variant"]
    on_pri = colors["on_primary"]
    surf_c = colors["surface_container"]
    outline_v = colors["outline_variant"]

    has_art = art_surface is not None and art_surface.get_width() > 0 and art_surface.get_height() > 0
    lay = compute_layout(width, height, has_art)

    render_bars(ctx, width, height, levels, lay["max_bar_h"], colors, 0.88 * vis)

    # Layer 3: Apple Liquid Glass card IN FRONT of Cava (bottom-left)
    bg = colors["background"]
    cx, cy, cw, ch = lay["card_x"], lay["card_y"], lay["card_w"], lay["card_h"]
    card_r = 22.0

    # Soft multi-pass drop shadow so the card floats over the Cava bars
    draw_soft_shadow(ctx, cx, cy, cw, ch, card_r, vis)

    # Diagonal Liquid Glass specular fill
    card_grad = cairo.LinearGradient(cx, cy, cx + cw, cy + ch)
    card_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.24 * vis)
    card_grad.add_color_stop_rgba(0.38, bg[0], bg[1], bg[2], 0.62 * vis)
    card_grad.add_color_stop_rgba(1.0, bg[0], bg[1], bg[2], 0.74 * vis)
    rounded_rect(ctx, cx, cy, cw, ch, card_r)
    ctx.set_source(card_grad)
    ctx.fill_preserve()

    # 1.2px diagonal white specular rim
    rim_grad = cairo.LinearGradient(cx, cy, cx + cw, cy + ch)
    rim_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.56 * vis)
    rim_grad.add_color_stop_rgba(0.5, 1.0, 1.0, 1.0, 0.26 * vis)
    rim_grad.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.14 * vis)
    ctx.set_source(rim_grad)
    ctx.set_line_width(1.2)
    ctx.stroke()

    # Inner top specular highlight
    inner_grad = cairo.LinearGradient(cx, cy + 1.5, cx, cy + ch * 0.45)
    inner_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.24 * vis)
    inner_grad.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.0)
    rounded_rect(ctx, cx + 1.5, cy + 1.5, cw - 3.0, ch - 3.0, card_r - 1.5)
    ctx.set_source(inner_grad)
    ctx.set_line_width(1.0)
    ctx.stroke()

    if has_art:
        art_size = lay["art_size"]
        art_x = lay["art_x"]
        art_y = lay["art_y"]
        art_r = 16.0
        sw = art_surface.get_width()
        sh = art_surface.get_height()
        # Subtle bass-reactive @primary glow halo around the cover art
        if bass > 0.02:
            glow_steps = 5
            for gi in range(glow_steps, 0, -1):
                spread = gi * (2.0 + bass * 3.0)
                ga = (0.14 * bass * (1.0 - gi / (glow_steps + 1.2))) * vis
                rounded_rect(ctx, art_x - spread, art_y - spread, art_size + spread * 2.0, art_size + spread * 2.0, art_r + spread * 0.5)
                ctx.set_source_rgba(pri[0], pri[1], pri[2], ga)
                ctx.fill()

        # Subtle shadow under cover art
        rounded_rect(ctx, art_x - 1.0, art_y + 3.0, art_size + 2.0, art_size + 2.0, art_r)
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.35 * vis)
        ctx.fill()

        ctx.save()
        rounded_rect(ctx, art_x, art_y, art_size, art_size, art_r)
        ctx.clip()
        ctx.translate(art_x, art_y)
        ctx.scale(art_size / sw, art_size / sh)
        ctx.set_source_surface(art_surface, 0, 0)
        ctx.paint_with_alpha(0.96 * vis)
        ctx.restore()

        ctx.save()
        rounded_rect(ctx, art_x, art_y, art_size, art_size, art_r)
        border_alpha = min(0.75, 0.42 + bass * 0.30) * vis
        ctx.set_source_rgba(1.0, 1.0, 1.0, border_alpha)
        ctx.set_line_width(1.2)
        ctx.stroke()
        ctx.restore()

    # Title & artist with subtle shadow for crisp contrast over Cava bars
    ctrl_x = lay["ctrl_x"]
    ctrl_w = lay["ctrl_w"]
    if title:
        draw_text(ctx, ctrl_x + 1.0, lay["title_y"] + 1.0, ctrl_w, title, "JetBrains Mono Bold 13", (0.0, 0.0, 0.0), 0.75 * vis)
        draw_text(ctx, ctrl_x, lay["title_y"], ctrl_w, title, "JetBrains Mono Bold 13", on_surf, 0.98 * vis)
    if artist:
        draw_text(ctx, ctrl_x + 1.0, lay["artist_y"] + 1.0, ctrl_w, artist, "JetBrains Mono 10", (0.0, 0.0, 0.0), 0.75 * vis)
        draw_text(ctx, ctrl_x, lay["artist_y"], ctrl_w, artist, "JetBrains Mono 10", on_surf_var, 0.92 * vis)

    # Control buttons (Prev / Play-Pause / Next) — Liquid Glass pills
    for action, icon, bx, by, bw, bh in lay["buttons"]:
        is_primary = action == "play-pause"
        is_hover = hover_btn == action
        r_btn = bh / 2.0
        rounded_rect(ctx, bx, by, bw, bh, r_btn)
        btn_grad = cairo.LinearGradient(bx, by, bx + bw, by + bh)
        if is_primary:
            btn_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, (0.44 if is_hover else 0.36) * vis)
            btn_grad.add_color_stop_rgba(1.0, pri[0], pri[1], pri[2], (0.94 if is_hover else 0.85) * vis)
            ctx.set_source(btn_grad)
            ctx.fill_preserve()
            ctx.set_source_rgba(1.0, 1.0, 1.0, (0.62 if is_hover else 0.46) * vis)
            ctx.set_line_width(1.0)
            ctx.stroke()
            fg = on_pri
        else:
            if is_hover:
                btn_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.32 * vis)
                btn_grad.add_color_stop_rgba(1.0, pri[0], pri[1], pri[2], 0.34 * vis)
            else:
                btn_grad.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.20 * vis)
                btn_grad.add_color_stop_rgba(1.0, surf_c[0], surf_c[1], surf_c[2], 0.50 * vis)
            ctx.set_source(btn_grad)
            ctx.fill_preserve()
            ctx.set_source_rgba(1.0, 1.0, 1.0, (0.54 if is_hover else 0.28) * vis)
            ctx.set_line_width(1.0)
            ctx.stroke()
            fg = on_surf

        draw_text(ctx, bx + bw / 2.0 - 8.0, by + 7.0, 24.0, icon, "JetBrainsMono Nerd Font 14", fg, vis)


def kill_existing() -> bool:
    if not os.path.exists(PID_FILE):
        return False
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        if pid != os.getpid():
            os.kill(pid, signal.SIGTERM)
            return True
    except (ValueError, ProcessLookupError, PermissionError, OSError):
        pass
    return False


def main() -> None:
    if "--toggle" in sys.argv:
        if kill_existing():
            try:
                os.remove(PID_FILE)
            except OSError:
                pass
            sys.exit(0)
    else:
        kill_existing()

    if not shutil.which("cava"):
        sys.stderr.write("desktop-cava: cava is not installed (sudo pacman -S --needed cava)\n")
        sys.exit(1)

    # Preload libgtk-layer-shell before libwayland-client (via Gtk/gi)
    ctypes.CDLL("libgtk-layer-shell.so")

    import cairo
    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GLib, Gtk, GtkLayerShell

    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    write_cava_config()

    state = {
        "levels": [0.0] * NUM_BARS,
        "target_levels": [0.0] * NUM_BARS,
        "bass": 0.0,
        "vis": 0.0,
        "target_vis": 0.0,
        "art_path": "",
        "art_surface": None,
        "title": "",
        "artist": "",
        "hover_btn": None,
        "input_active": False,
        "colors": parse_colors_css(find_colors_path()),
        "colors_mtime": 0.0,
        "cava_proc": None,
        "reader_stop": threading.Event(),
        "running": True,
    }
    lock = threading.Lock()

    def stop_cava():
        state["reader_stop"].set()
        proc = state["cava_proc"]
        state["cava_proc"] = None
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                proc.kill()

    def cava_reader(proc, stop_evt):
        stdout = proc.stdout
        while not stop_evt.is_set() and state["running"]:
            chunk = stdout.read(NUM_BARS)
            if not chunk or len(chunk) < NUM_BARS:
                break
            vals = [b / 255.0 for b in chunk]
            with lock:
                state["target_levels"] = vals

    def start_cava():
        if state["cava_proc"] is not None and state["cava_proc"].poll() is None:
            return
        state["reader_stop"] = threading.Event()
        try:
            proc = subprocess.Popen(
                ["cava", "-p", CAVA_CONF],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
            state["cava_proc"] = proc
            t = threading.Thread(target=cava_reader, args=(proc, state["reader_stop"]), daemon=True)
            t.start()
        except OSError:
            state["cava_proc"] = None

    def cleanup(*_args):
        state["running"] = False
        stop_cava()
        try:
            if os.path.exists(PID_FILE):
                with open(PID_FILE, "r", encoding="utf-8") as f:
                    if f.read().strip() == str(os.getpid()):
                        os.remove(PID_FILE)
        except OSError:
            pass
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, cleanup)
    signal.signal(signal.SIGINT, cleanup)

    def poll_media() -> bool:
        try:
            r = subprocess.run(["playerctl", "status"], capture_output=True, text=True, timeout=1.5, check=False)
            playing = r.stdout.strip() == "Playing"
        except Exception:
            playing = False

        state["target_vis"] = 1.0 if playing else 0.0
        if playing:
            start_cava()
            try:
                tr = subprocess.run(["playerctl", "metadata", "xesam:title"], capture_output=True, text=True, timeout=1.5, check=False)
                state["title"] = tr.stdout.strip()
                arr = subprocess.run(["playerctl", "metadata", "xesam:artist"], capture_output=True, text=True, timeout=1.5, check=False)
                state["artist"] = arr.stdout.strip()
            except Exception:
                pass
            art_script = find_mpris_art_script()
            new_art = ""
            if art_script:
                try:
                    ar = subprocess.run([art_script], capture_output=True, text=True, timeout=3.0, check=False)
                    new_art = ar.stdout.strip()
                except Exception:
                    new_art = ""
            if new_art and os.path.isfile(new_art):
                if new_art != state["art_path"]:
                    try:
                        state["art_surface"] = cairo.ImageSurface.create_from_png(new_art)
                        state["art_path"] = new_art
                    except Exception:
                        state["art_surface"] = None
                        state["art_path"] = ""
            else:
                state["art_surface"] = None
                state["art_path"] = ""
        else:
            state["art_surface"] = None
            state["art_path"] = ""

        # Live reload matugen colors when colors.css changes
        cpath = find_colors_path()
        try:
            mtime = os.path.getmtime(cpath)
            if mtime != state["colors_mtime"]:
                state["colors_mtime"] = mtime
                state["colors"] = parse_colors_css(cpath)
        except OSError:
            pass
        return True

    provider = Gtk.CssProvider()
    provider.load_from_data(b"window { background: transparent; }")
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

    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    geo = monitor.get_geometry()
    height_66 = int(geo.height * 0.66)
    win.set_default_size(geo.width, height_66)

    GtkLayerShell.init_for_window(win)
    GtkLayerShell.set_layer(win, GtkLayerShell.Layer.BOTTOM)
    GtkLayerShell.set_namespace(win, "desktop-cava")
    GtkLayerShell.set_exclusive_zone(win, -1)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.BOTTOM, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.LEFT, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.RIGHT, True)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.NONE)
    if monitor:
        GtkLayerShell.set_monitor(win, monitor)

    area = Gtk.DrawingArea()
    area.set_size_request(geo.width, height_66)
    area.add_events(
        Gdk.EventMask.BUTTON_PRESS_MASK
        | Gdk.EventMask.POINTER_MOTION_MASK
        | Gdk.EventMask.LEAVE_NOTIFY_MASK
    )
    win.add(area)

    def update_input_region(*_args):
        alloc = area.get_allocation()
        if state["vis"] > 0.2 and alloc.width > 0 and alloc.height > 0:
            has_art = state["art_surface"] is not None
            lay = compute_layout(alloc.width, alloc.height, has_art)
            rect = cairo.RectangleInt(
                int(lay["ctrl_x"]),
                int(lay["btn_y"]),
                int(lay["ctrl_w"]),
                int(lay["btn_h"]),
            )
            win.input_shape_combine_region(cairo.Region(rect))
            state["input_active"] = True
        else:
            win.input_shape_combine_region(cairo.Region())
            state["input_active"] = False

    def hit_button(x: float, y: float) -> str | None:
        alloc = area.get_allocation()
        has_art = state["art_surface"] is not None
        lay = compute_layout(alloc.width, alloc.height, has_art)
        for action, _icon, bx, by, bw, bh in lay["buttons"]:
            if bx <= x <= bx + bw and by <= y <= by + bh:
                return action
        return None

    def on_motion(_widget, event):
        state["hover_btn"] = hit_button(event.x, event.y)
        return False

    def on_leave(_widget, _event):
        state["hover_btn"] = None
        return False

    def on_click(_widget, event):
        if event.button != 1:
            return False
        action = hit_button(event.x, event.y)
        if action:
            subprocess.Popen(["playerctl", action])
            GLib.timeout_add(150, lambda: (poll_media(), False)[1])
            return True
        return False

    area.connect("motion-notify-event", on_motion)
    area.connect("leave-notify-event", on_leave)
    area.connect("button-press-event", on_click)
    win.connect("realize", update_input_region)
    win.connect("size-allocate", update_input_region)

    def on_draw(widget, ctx):
        alloc = widget.get_allocation()
        with lock:
            levels = list(state["levels"])
        render_frame(
            ctx,
            alloc.width,
            alloc.height,
            levels,
            state["vis"],
            state["colors"],
            state["art_surface"],
            state["title"],
            state["artist"],
            state["hover_btn"],
            state["bass"],
        )
        return False

    area.connect("draw", on_draw)

    def tick() -> bool:
        target_v = state["target_vis"]
        prev_v = state["vis"]
        step = 0.08 if target_v > prev_v else 0.05
        if abs(target_v - prev_v) < 0.01:
            state["vis"] = target_v
        else:
            state["vis"] += (target_v - prev_v) * step

        want_input = state["vis"] > 0.2
        if want_input != state["input_active"]:
            update_input_region()

        with lock:
            targets = state["target_levels"] if target_v > 0 else [0.0] * NUM_BARS
            levels = state["levels"]
            for i in range(NUM_BARS):
                levels[i] += (targets[i] - levels[i]) * 0.35
            raw_bass = sum(levels[:6]) / 6.0 if target_v > 0 else 0.0
            state["bass"] += (raw_bass - state["bass"]) * 0.25

        if state["vis"] == 0.0 and prev_v > 0.0:
            stop_cava()
            state["hover_btn"] = None
            area.queue_draw()
        elif state["vis"] > 0.0:
            area.queue_draw()
        return True

    win.show_all()
    poll_media()
    GLib.timeout_add(400, poll_media)
    GLib.timeout_add(16, tick)
    Gtk.main()


if __name__ == "__main__":
    main()
