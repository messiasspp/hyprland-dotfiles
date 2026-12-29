#!/usr/bin/env python3
"""Searchable Waybar-themed keybind cheat sheet parsed directly from hyprland.lua."""

import os
import re
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_CANDIDATES = [
    os.path.expanduser("~/.config/hypr/hyprland.lua"),
    os.path.join(os.path.dirname(SCRIPT_DIR), "hyprland.lua"),
]

FRIENDLY_ACTIONS = {
    "terminal": "Open terminal (kitty)",
    "browser": "Open browser (Chrome)",
    "file_manager": "Open file manager (Nautilus)",
    "apps": "App launcher (Wofi)",
    "notification_center": "Toggle notifications (SwayNC)",
    "cliphist_show": "Clipboard history (with thumbnails)",
    "color_picker": "Color picker (hex)",
    "wleave": "Power menu (Wleave)",
    "keybinds_help": "Keybind cheat sheet",
    "workspace_overview": "Workspace preview grid",
    "wallpaper_picker": "Wallpaper picker (Waypaper)",
    "screenshot": "Screenshot (full screen)",
    "screenshot_to_clipboard": "Screenshot (region → clipboard)",
    "screenshot_annotate": "Screenshot (region → annotate)",
    "screenshot_ocr": "Screen OCR (region → clipboard)",
    "emoji_picker": "Emoji & Nerd Font picker",
    "record_region": "Record screen (region)",
    "record_full": "Record screen (full screen)",
    "record_region_mic": "Record screen (region + mic)",
    "record_full_mic": "Record screen (full + mic)",
    "record_gif": "Record screen (region → GIF)",
    "start_webcam_window": "Open webcam window",
    "desktop_cava": "Desktop Cava visualizer",
    "sticky_notes": "Desktop Sticky Notes",
    "nightlight": "Toggle Night Light (hyprsunset)",
    "gamemode": "Toggle Game / Performance Mode",
}

FRIENDLY_KEYS = {
    "grave": "`",
    "slash": "/",
    "Escape": "ESC",
    "right": "→",
    "left": "←",
    "period": ".",
}


def describe_action(raw: str) -> str:
    raw = raw.strip()
    m = re.search(r"hl\.dsp\.exec_cmd\(\s*([A-Za-z_][A-Za-z0-9_]*)", raw)
    if m:
        var = m.group(1)
        if var == "osd":
            if "volume-up" in raw:
                return "Volume +5% (OSD)"
            if "volume-down" in raw:
                return "Volume -5% (OSD)"
            if "volume-mute" in raw:
                return "Mute / Unmute audio (OSD)"
            if "mic-mute" in raw:
                return "Mute / Unmute mic (OSD)"
            if "brightness-up" in raw:
                return "Brightness +5% (OSD)"
            if "brightness-down" in raw:
                return "Brightness -5% (OSD)"
        if var == "theme_switcher":
            if "toggle-mode" in raw:
                return "Toggle Dark / Light mode"
            if "menu" in raw:
                return "Theme & palette switcher (Wofi)"
        label = FRIENDLY_ACTIONS.get(var, var.replace("_", " ").title())
        if "--toggle" in raw:
            label = f"Toggle {label}"
        return label
    if 'exec_cmd("playerctl play-pause")' in raw:
        return "Media: Play / Pause"
    if 'exec_cmd("playerctl next")' in raw:
        return "Media: Next track"
    if 'exec_cmd("playerctl previous")' in raw:
        return "Media: Previous track"
    if "wpctl set-volume" in raw and "5%+" in raw:
        return "Volume +5%"
    if "wpctl set-volume" in raw and "5%-" in raw:
        return "Volume -5%"
    if "wpctl set-mute" in raw:
        return "Mute / Unmute audio"
    if "brightnessctl set 5%+" in raw:
        return "Brightness +5%"
    if "brightnessctl set 5%-" in raw:
        return "Brightness -5%"
    if "window.close" in raw:
        return "Close active window"
    if "window.pseudo" in raw:
        return "Toggle pseudotile"
    if "window.float" in raw:
        return "Toggle floating window"
    if "window.fullscreen" in raw:
        return "Toggle fullscreen"
    if "window.drag" in raw:
        return "Drag window (mouse)"
    if "window.resize" in raw:
        return "Resize window (mouse)"
    if "toggle_special(\"magic\")" in raw:
        return "Toggle scratchpad (magic)"
    if "toggle_special(\"term\")" in raw:
        return "Toggle drop-down terminal"
    if "toggle_special(\"music\")" in raw:
        return "Toggle scratchpad (music)"
    if "workspace = \"special:magic\"" in raw:
        return "Send window to scratchpad (magic)"
    if "workspace = \"special:music\"" in raw:
        return "Send window to scratchpad (music)"
    m = re.search(r'focus\(\{\s*workspace\s*=\s*"([^"]+)"', raw)
    if m:
        return f"Switch workspace ({m.group(1)})"
    m = re.search(r'focus\(\{\s*direction\s*=\s*"([^"]+)"', raw)
    if m:
        return f"Focus window {m.group(1)}"
    m = re.search(r'window\.move\(\{\s*direction\s*=\s*"([^"]+)"', raw)
    if m:
        return f"Move window {m.group(1)}"
    if raw.startswith("function("):
        return "Workspace overview (hyprexpo)"
    return raw


def parse_keybinds(path: str) -> list[tuple[str, str]]:
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()

    main_mod = "SUPER"
    m_mod = re.search(r'local\s+mainMod\s*=\s*"([^"]+)"', text)
    if m_mod:
        main_mod = m_mod.group(1)

    entries: list[tuple[str, str]] = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("hl.bind("):
            continue
        inner = s[len("hl.bind("):].rstrip(")")
        m = re.match(r'^([^,]+),\s*(.+)$', inner)
        if not m:
            continue
        key_expr, action_expr = m.group(1).strip(), m.group(2).strip()
        if "key" in key_expr and "mainMod" in key_expr:
            continue
        key = key_expr.replace('mainMod .. "', main_mod).replace('"', "").strip()
        for k, sym in FRIENDLY_KEYS.items():
            key = re.sub(rf"\b{re.escape(k)}\b", sym, key)
        key = re.sub(r"\s+", " ", key)
        action = describe_action(action_expr)
        entries.append((key, action))

    entries.append((f"{main_mod} + 1..0", "Switch to workspace 1–10"))
    entries.append((f"{main_mod} + SHIFT + 1..0", "Move window to workspace 1–10"))
    return entries


def main() -> None:
    path = next((p for p in CONFIG_CANDIDATES if os.path.isfile(p)), None)
    if not path:
        sys.stderr.write("keybinds.py: hyprland.lua not found\n")
        sys.exit(1)

    entries = parse_keybinds(path)
    lines = [f"{k:<26}  {a}" for k, a in entries]
    if "--print" in sys.argv:
        print("\n".join(lines))
        return

    subprocess.run(
        [
            "wofi",
            "--dmenu",
            "--prompt", "Keybinds...",
            "--cache-file", "/dev/null",
            "--width", "640",
            "--height", "480",
            "--insensitive",
        ],
        input="\n".join(lines) + "\n",
        text=True,
        check=False,
    )


if __name__ == "__main__":
    main()
