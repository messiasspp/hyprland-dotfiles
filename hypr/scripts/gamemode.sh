#!/usr/bin/env bash
set -euo pipefail

STATE_FILE="/tmp/hypr-gamemode.state"
CAVA_FLAG="/tmp/hypr-gamemode.cava"
IDLE_FLAG="/tmp/hypr-gamemode.idle"
OSD="${HOME}/.config/hypr/scripts/osd.py"
CAVA="${HOME}/.config/hypr/scripts/desktop-cava.py"
MODE="${1:-toggle}"

signal_waybar() {
  pkill -RTMIN+10 waybar 2>/dev/null || true
}

get_state() {
  cat "$STATE_FILE" 2>/dev/null || echo "off"
}

osd_msg() {
  if [[ -x "$OSD" ]]; then
    "$OSD" show "$1" "$2" >/dev/null 2>&1 &
  fi
}

enable_gamemode() {
  hyprctl --batch "\
    keyword animations:enabled 0; \
    keyword decoration:shadow:enabled 0; \
    keyword decoration:blur:enabled 0; \
    keyword decoration:active_opacity 1; \
    keyword decoration:inactive_opacity 1; \
    keyword decoration:fullscreen_opacity 1; \
    keyword general:gaps_in 0; \
    keyword general:gaps_out 0; \
    keyword general:border_size 1; \
    keyword decoration:rounding 0" >/dev/null 2>&1 || true

  if pgrep -f "desktop-cava.py" >/dev/null 2>&1; then
    touch "$CAVA_FLAG"
    pkill -f "desktop-cava.py" 2>/dev/null || true
  fi

  if pgrep -x hypridle >/dev/null 2>&1; then
    touch "$IDLE_FLAG"
    pkill -x hypridle 2>/dev/null || true
  fi

  printf 'on' > "$STATE_FILE"
  osd_msg "󰊗" "Game Mode ON"
  signal_waybar
}

disable_gamemode() {
  hyprctl reload >/dev/null 2>&1 || true

  if [[ -f "$CAVA_FLAG" ]]; then
    rm -f "$CAVA_FLAG"
    if [[ -x "$CAVA" ]] && ! pgrep -f "desktop-cava.py" >/dev/null 2>&1; then
      "$CAVA" >/dev/null 2>&1 &
    fi
  fi

  if [[ -f "$IDLE_FLAG" ]]; then
    rm -f "$IDLE_FLAG"
    if command -v hypridle >/dev/null 2>&1 && ! pgrep -x hypridle >/dev/null 2>&1; then
      hypridle >/dev/null 2>&1 &
    fi
  fi

  printf 'off' > "$STATE_FILE"
  osd_msg "󰊗" "Game Mode OFF"
  signal_waybar
}

case "$MODE" in
  toggle)
    if [[ "$(get_state)" == "on" ]]; then
      disable_gamemode
    else
      enable_gamemode
    fi
    ;;
  on)
    enable_gamemode
    ;;
  off)
    disable_gamemode
    ;;
  status)
    if [[ "$(get_state)" == "on" ]]; then
      printf '{"text": "󰊗 GAME", "class": "on", "tooltip": "<b>󰊗  Game Mode (ON)</b>\\nBlur, shadows, animations &amp; idle disabled\\n<i>Click or SUPER+F1 to disable</i>"}\n'
    else
      printf '{"text": "", "class": "off"}\n'
    fi
    ;;
  *)
    echo "Usage: $0 {toggle|on|off|status}" >&2
    exit 1
    ;;
esac
