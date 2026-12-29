#!/usr/bin/env bash
set -euo pipefail

STATE_FILE="/tmp/hypr-nightlight.state"
TEMP_FILE="/tmp/hypr-nightlight.temp"
OSD="${HOME}/.config/hypr/scripts/osd.py"
MODE="${1:-status}"

DEFAULT_TEMP=4000
MIN_TEMP=2500
MAX_TEMP=6500
STEP=300

signal_waybar() {
  pkill -RTMIN+9 waybar 2>/dev/null || true
}

get_state() {
  cat "$STATE_FILE" 2>/dev/null || echo "off"
}

get_temp() {
  local t
  t="$(cat "$TEMP_FILE" 2>/dev/null || echo "$DEFAULT_TEMP")"
  if ! [[ "$t" =~ ^[0-9]+$ ]]; then
    t="$DEFAULT_TEMP"
  fi
  echo "$t"
}

osd_msg() {
  if [[ -x "$OSD" ]]; then
    "$OSD" show "$1" "$2" >/dev/null 2>&1 &
  fi
}

ensure_daemon() {
  if ! command -v hyprsunset >/dev/null 2>&1; then
    notify-send -u normal "Night Light" "Install hyprsunset: sudo pacman -S hyprsunset"
    exit 1
  fi
  if ! pgrep -x hyprsunset >/dev/null 2>&1; then
    hyprsunset >/dev/null 2>&1 &
    sleep 0.25
  fi
}

apply_temp() {
  local temp="$1"
  ensure_daemon
  hyprctl hyprsunset temperature "$temp" >/dev/null 2>&1 || true
  printf 'on' > "$STATE_FILE"
  printf '%s' "$temp" > "$TEMP_FILE"
  osd_msg "󰖔" "Night Light ${temp}K"
  signal_waybar
}

turn_off() {
  hyprctl hyprsunset identity >/dev/null 2>&1 || true
  printf 'off' > "$STATE_FILE"
  osd_msg "󰖨" "Night Light OFF"
  signal_waybar
}

case "$MODE" in
  toggle)
    if [[ "$(get_state)" == "on" ]]; then
      turn_off
    else
      apply_temp "$(get_temp)"
    fi
    ;;
  warmer)
    cur="$(get_temp)"
    new_temp=$(( cur - STEP ))
    if (( new_temp < MIN_TEMP )); then new_temp=$MIN_TEMP; fi
    apply_temp "$new_temp"
    ;;
  cooler)
    if [[ "$(get_state)" != "on" ]]; then
      exit 0
    fi
    cur="$(get_temp)"
    new_temp=$(( cur + STEP ))
    if (( new_temp >= MAX_TEMP )); then
      turn_off
    else
      apply_temp "$new_temp"
    fi
    ;;
  status)
    state="$(get_state)"
    temp="$(get_temp)"
    if [[ "$state" == "on" ]]; then
      printf '{"text": "󰖔", "class": "on", "tooltip": "<b>󰖔  Night Light (ON)</b>\\nTemperature: <b>%sK</b>\\n<i>Click: toggle (SUPER+N)  •  Scroll: warmer/cooler</i>"}\n' "$temp"
    else
      printf '{"text": "󰖨", "class": "off", "tooltip": "<b>󰖨  Night Light (OFF)</b>\\n<i>Click: toggle (%sK, SUPER+N)  •  Scroll: warmer</i>"}\n' "$temp"
    fi
    ;;
  *)
    echo "Usage: $0 {toggle|warmer|cooler|status}" >&2
    exit 1
    ;;
esac
