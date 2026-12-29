# ❄️ Hyprland Dotfiles

[![Arch Linux](https://img.shields.io/badge/OS-Arch%20Linux-blue?logo=arch-linux&logoColor=white)](https://archlinux.org/)
[![Hyprland](https://img.shields.io/badge/WM-Hyprland-brightgreen?logo=hyprland&logoColor=white)](https://hyprland.org/)
[![Zsh](https://img.shields.io/badge/Shell-Zsh-orange?logo=zsh&logoColor=white)](https://www.zsh.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A sleek, modern, and dynamically themed Hyprland configuration for Arch Linux, featuring Material You wallpaper theming, native Wayland popups, a desktop Cava media deck, and a focus on productivity.

---

## 📸 Screenshots

![Desktop Screenshot 1](./assets/screenshot-1.png)
![Desktop Screenshot 2](./assets/screenshot-2.png)

---

## 📑 Table of Contents

- [🚀 Features](#-features)
- [📋 Prerequisites](#-prerequisites)
- [📦 Installation](#-installation)
- [⌨️ Keybindings](#-keybindings)
- [⚙️ Configuration & Customization](#-configuration--customization)
- [📂 Repository Structure](#-repository-structure)
- [🙏 Credits](#-credits)

---

## 🚀 Features

- **Window Manager**: [Hyprland](https://hyprland.org/) 0.57+ Lua configuration (`hyprland.lua`) with 100Hz spring/bezier animations, smart gaps, focus dimming, soft shadows, and consistent 95% glass opacity.
- **Dynamic Theming**: [`matugen`](https://github.com/InioX/matugen) v4 + [`waypaper`](https://github.com/anufrievroman/waypaper) automatically generate and live-reload Material You palettes across Hyprland, Hyprlock, Waybar, Wofi, Wleave, SwayNC, Kitty, GTK 3/4, Qt5ct, OSD, Sticky Notes, and Desktop Cava (with Catppuccin Mocha fallback).
- **Light/Dark & Scheme Switcher**: `theme-switcher.sh` (`SUPER + SHIFT + N` menu / `SUPER + ALT + N` instant toggle) switches between Dark/Light mode and all 9 Material You schemes, syncing `gsettings` `color-scheme`, Kitty dynamic opacity/contrast (`theme-mode.conf`), and running Neovim instances.
- **Desktop Cava Media Deck**: Native `LAYER_BOTTOM` overlay (`desktop-cava.py`) that activates only while media is playing — 66% bottom gradient to black, 100% edge-to-edge Cava bars, bass-reactive `216px`/`188px` cover art in a shadowed glass card, and selective click-through Prev / Play-Pause / Next controls.
- **Desktop Sticky Notes**: Native `LAYER_BOTTOM` overlay (`sticky-notes.py`, `SUPER + O`) with a Markdown checklist (`Tasks`) and freeform scratchpad (`Pad`) auto-saved under `~/.local/share/hypr-notes/`.
- **Custom Glassmorphic OSD**: Resident click-through `GtkLayerShell` overlay (`osd.py`) for Volume (capped at 100%), Brightness, Mic Mute, Caps Lock, and status alerts with instant Unix-socket updates.
- **Status Bar & Popups**: [Waybar](https://github.com/Alexays/Waybar) (`28px` slim glassmorphic bar) with blurred tooltips (`blur_popups`), interactive calendar, weather (`wttr.in`), official + AUR updates, live SwayNC badge, Night Light (`hyprsunset`), Caffeine (`idle_inhibitor`), live Recording indicator, Game Mode badge, Pomodoro focus timer, and 5 native `GtkLayerShell` popups (all with mouse-leave auto-close):
  - **Media Player Popup** — cover art, seekable progress bar, `● LIVE` stream detection, and playback controls.
  - **Audio Switcher Popup** — output/mic sliders, mute toggles, and one-click PipeWire sink switching.
  - **System Monitor Popup** — live uptime, CPU/GPU/RAM/Disk progress bars (AMD sysfs + `nvidia-smi` fallback), and Top 5 processes (sortable by CPU/RAM with quick kill).
  - **Network Popup** — active Ethernet/Wi-Fi card, radio toggle, rescan, deduplicated Wi-Fi list, and inline password prompt (`nmcli`).
  - **Bluetooth Popup** — power toggle, 10s scan, device icons, battery %, one-click pair/connect/disconnect, and forget (`bluetoothctl`).
- **Launcher & Workflow**: [Wofi](https://hg.sr.ht/~scoopta/wofi) centered launcher, `cliphist` clipboard picker with inline image thumbnails, Emoji & Nerd Font picker (`SUPER + .`), Workspace Overview (`SUPER + Tab`), and a searchable Keybind Cheat Sheet (`SUPER + /`).
- **Game / Performance Mode**: `gamemode.sh` (`SUPER + F1`) disables blur, shadows, animations, opacity, and gaps while pausing `desktop-cava.py` and `hypridle` — cleanly restores everything on toggle-off.
- **Notifications**: [SwayNC](https://github.com/ErikReider/SwayNotificationCenter) with glassmorphic cards, per-app volume mixer, 6-button quick-action grid wired to the native popups, and crisp Light/Dark MPRIS styling.
- **Terminal**: [Kitty](https://sw.kovidgoyal.net/kitty/) with live-reloaded `matugen` colors, dynamic Light/Dark opacity & contrast (`theme-mode.conf`), and a custom transparent pill tab bar (`tab_bar.py`).
- **Lockscreen & Idle**: Redesigned `hyprlock` (hero clock, synced wallpaper, media/battery/Caps Lock indicators) + smart `hypridle` (dim → lock → DPMS off).
- **Screenshots, OCR & Screen Recording**: `grim` + `slurp` + [`satty`](https://github.com/gabm/satty) + `tesseract` OCR (`SUPER + SHIFT + O`) + `wf-recorder` (`record.sh`) for region/full MP4 with desktop audio and palette-optimized GIF export.
- **Shell**: Zsh with [Oh My Zsh](https://ohmyz.sh/), [Powerlevel10k](https://github.com/romkatv/powerlevel10k), and syntax highlighting.

---

## 📋 Prerequisites

Before installation, ensure you have:

1. **Arch Linux** installed and updated.
2. **Pipewire** as your audio server.
3. **GDM** (recommended) or another display manager.
4. **Multilib** repository enabled in `/etc/pacman.conf`.
5. A working **AUR helper** (the script will install `yay` if missing).

---

## 📦 Installation

1. **Clone the repository**:

   ```bash
   git clone https://github.com/soaresmessiasg130/hyprland-dotfiles.git ~/hyprland-dotfiles
   cd ~/hyprland-dotfiles
   ```

2. **Install dependencies**:

   ```bash
   ./1-install-dependencies.sh
   ```

   _Note: This script will prompt for your password and may require confirmation for some AUR packages._

3. **Setup configuration links**:

   ```bash
   ./2-setup-links.sh
   ```

   _This script skips already-linked targets and offers to backup existing configs before creating symlinks._

4. **Generate your initial dynamic theme**:

   ```bash
   matugen image ~/hyprland-dotfiles/wallpapers/Sunset-room.png -m dark --source-color-index 0
   ```

5. **Reboot your system**:
   ```bash
   ./3-reboot-system.sh
   ```

---

## ⌨️ Keybindings

The default modifier key is `SUPER` (Windows key). Press **`SUPER + /`** anytime for the live searchable cheat sheet.

| Shortcut                              | Action                                     |
| :------------------------------------ | :----------------------------------------- |
| `SUPER + A`                           | Open Terminal (Kitty)                      |
| `SUPER + S`                           | Open Browser (Chrome)                      |
| `SUPER + E`                           | Open File Manager (Nautilus)               |
| `SUPER + Z`                           | Application Launcher (Wofi)                |
| `SUPER + /`                           | Searchable Keybind Cheat Sheet             |
| `SUPER + Tab`                         | Workspace Overview Grid                    |
| `SUPER + O`                           | Toggle Desktop Sticky Notes                |
| `SUPER + .`                           | Emoji & Nerd Font Picker                   |
| `SUPER + N`                           | Toggle Night Light (`hyprsunset`)          |
| `SUPER + SHIFT + N`                   | Theme & Palette Scheme Switcher            |
| `SUPER + ALT + N`                     | Toggle Dark / Light Mode                   |
| `SUPER + F1`                          | Toggle Game / Performance Mode             |
| `SUPER + Q`                           | Close Active Window                        |
| `SUPER + C`                           | Toggle Fullscreen                          |
| `SUPER + SHIFT + C`                   | Toggle Desktop Cava Visualizer             |
| `SUPER + F`                           | Toggle Floating Mode                       |
| `SUPER + R`                           | Toggle Pseudotile                          |
| `SUPER + V`                           | Clipboard History (with image thumbnails)  |
| `SUPER + W`                           | Open Notification Center (SwayNC)          |
| `SUPER + SHIFT + W`                   | Open Webcam Window (`ffplay`)              |
| `SUPER + SHIFT + B`                   | Wallpaper Picker (`waypaper`)              |
| `SUPER + P`                           | Color Picker (`hyprpicker`)                |
| `SUPER + Escape`                      | Power Menu (`wleave`)                      |
| ``SUPER + `  ``                       | Toggle Drop-down Terminal (`special:term`) |
| `SUPER + M`                           | Toggle Music Scratchpad (`special:music`)  |
| `SUPER + SHIFT + M`                   | Move Window to Music Scratchpad            |
| `SUPER + T`                           | Toggle Special Workspace (`magic`)         |
| `SUPER + SHIFT + T`                   | Move Window to Special Workspace           |
| `SUPER + SHIFT + S`                   | Screenshot Region to Clipboard             |
| `SUPER + SHIFT + A`                   | Screenshot Region to Annotate (`satty`)    |
| `SUPER + SHIFT + O`                   | Screen OCR (Region → Clipboard)            |
| `SUPER + CTRL + SHIFT + S`            | Screenshot Full Screen (Save & Copy)       |
| `SUPER + SHIFT + R`                   | Record Region (Toggle MP4 + Audio)         |
| `SUPER + CTRL + SHIFT + R`            | Record Full Screen (Toggle MP4 + Audio)    |
| `SUPER + SHIFT + ALT + R`             | Record Region + Mic (Toggle MP4)           |
| `SUPER + CTRL + ALT + R`              | Record Full Screen + Mic (Toggle MP4)      |
| `SUPER + ALT + R`                     | Record Region → GIF                        |
| `SUPER + 1-0`                         | Switch Workspaces                          |
| `SUPER + SHIFT + 1-0`                 | Move Window to Workspace                   |
| `SUPER + CTRL + Arrows`               | Switch Workspaces                          |
| `SUPER + ALT + H/L`                   | Switch Workspaces                          |
| `SUPER + CTRL + H/J/K/L`              | Move Window Focus                          |
| `SUPER + SHIFT + H/J/K/L`             | Move Window                                |
| `XF86AudioPlay / Pause / Next / Prev` | Media Playback Controls (`playerctl`)      |
| `XF86AudioRaise / Lower / Mute`       | Volume Controls (`wpctl`, OSD)             |
| `XF86AudioMicMute`                    | Toggle Microphone Mute (OSD)               |
| `XF86MonBrightnessUp / Down`          | Brightness Controls (`brightnessctl`, OSD) |

---

## ⚙️ Configuration & Customization

### Monitors

Edit `hypr/hyprland.lua` to set your monitor resolution and refresh rate:

```lua
local monitor_main = "HDMI-A-1"
hl.monitor({
    output   = monitor_main,
    mode     = "1920x1080@100",
    position = "0x0",
    scale    = 1,
})
```

### Dynamic Theming (`matugen` + `waypaper`)

Pick any wallpaper with `SUPER + SHIFT + B` (or right-click the Waybar theme icon) and `waypaper` automatically runs `matugen` to update colors across every app, template, and running popup.

Templates live in `matugen/templates/` and are configured in `matugen/config.toml`.

### Waybar CPU Temperature & Restart

If your CPU temperature is not showing:

1. Find your sensor file: `find /sys/class/hwmon/ -name "temp*_input"`
2. Update `hwmon-path` in `waybar/config.jsonc` under `"temperature"` (and `waybar/scripts/system-popup.py` if needed).
3. Restart Waybar:
   ```bash
   pkill waybar; nohup waybar >/dev/null 2>&1 & disown
   ```

### User Logo

To change the avatar shown in Waybar and Hyprlock:

- Save your image as `user.png` in the `assets/` directory.
- Reload Waybar (assets are copied to `/tmp/hyprland-dotfiles/assets` on startup).

---

## 📂 Repository Structure

- `hypr/`: Hyprland Lua config, `hyprlock.conf`, `hypridle.conf`, `hyprpaper.conf`, and `colors.lua`/`mocha.lua`.
- `hypr/scripts/`: `desktop-cava.py`, `sticky-notes.py`, `osd.py`, `keybinds.py`, `workspace-overview.py`, `workspace-snap.sh`, `screenshot.sh`, `record.sh`, `nightlight.sh`, `gamemode.sh`, `theme-switcher.sh`, `emoji-picker.sh`, `cliphist-wofi.sh`, `hyprlock-status.sh`.
- `matugen/`: `config.toml` and `templates/` for dynamic Material You theming.
- `waybar/`: Bar configuration, glassmorphic CSS, and `colors.css`.
- `waybar/scripts/`: `media-popup.py`, `audio-popup.py`, `system-popup.py`, `wifi-popup.py`, `bluetooth-popup.py`, `pomodoro.sh`, `mpris-widget.sh`, `mpris-art.sh`, `mpris-preview.sh`, `weather.sh`, `updates.sh`.
- `waypaper/`: Wallpaper manager config with `theme-switcher.sh` post-command hook.
- `wofi/`: Launcher config and styles.
- `swaync/`: Notification center config (per-app mixer, quick-action grid, transient OSD rules) and styles.
- `kitty/`: Terminal configuration, `colors.conf`, `theme-mode.conf`, and custom pill `tab_bar.py`.
- `wleave/`: Power menu configuration and styling.
- `gtk-3.0/` & `gtk-4.0/`: GTK theme settings and dynamic color/tooltip overrides.
- `qt5ct/`: Qt5 configuration and generated `colors/matugen.conf`.
- `zsh/`: Zsh configuration files (`.zshrc`, `.p10k.zsh`).
- `assets/`, `fonts/`, `wallpapers/`: UI assets, fonts, and wallpapers.
- `1-install-dependencies.sh`, `2-setup-links.sh`, `3-reboot-system.sh`: Installation, symlinking, and reboot scripts.

---

## 🙏 Credits

- [Hyprland](https://hyprland.org/)
- [matugen](https://github.com/InioX/matugen)
- [waypaper](https://github.com/anufrievroman/waypaper)
- [Catppuccin](https://github.com/catppuccin/catppuccin) for the fallback color palette.
- [Waybar](https://github.com/Alexays/Waybar)
- [SwayNC](https://github.com/ErikReider/SwayNotificationCenter)
- [cava](https://github.com/karlstav/cava)
- [satty](https://github.com/gabm/satty)
- [wf-recorder](https://github.com/ammen99/wf-recorder)
- [hyprsunset](https://github.com/hyprwm/hyprsunset)
- [tesseract](https://github.com/tesseract-ocr/tesseract)
- [Powerlevel10k](https://github.com/romkatv/powerlevel10k)
