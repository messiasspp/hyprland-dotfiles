#!/usr/bin/env bash
set -euo pipefail

MODE="${1:-}"

case "$MODE" in
  media)
    status="$(playerctl status 2>/dev/null || true)"
    case "$status" in
      Playing) icon="󰎆" ;;
      Paused)  icon="󰏤" ;;
      *)       exit 0 ;;
    esac
    meta="$(playerctl metadata --format '{{title}} — {{artist}}' 2>/dev/null || true)"
    [ -z "$meta" ] && exit 0
    if [ "${#meta}" -gt 48 ]; then
      meta="${meta:0:45}..."
    fi
    printf '%s  %s\n' "$icon" "$meta"
    ;;
  battery)
    bat_dir=""
    for d in /sys/class/power_supply/BAT*; do
      if [ -d "$d" ]; then
        bat_dir="$d"
        break
      fi
    done
    [ -z "$bat_dir" ] && exit 0
    cap="$(cat "${bat_dir}/capacity" 2>/dev/null || echo 0)"
    state="$(cat "${bat_dir}/status" 2>/dev/null || echo Unknown)"
    if [ "$state" = "Charging" ]; then
      icon="󰂄"
    elif [ "$cap" -ge 90 ]; then icon="󰁹"
    elif [ "$cap" -ge 75 ]; then icon="󰂁"
    elif [ "$cap" -ge 55 ]; then icon="󰁿"
    elif [ "$cap" -ge 35 ]; then icon="󰁽"
    elif [ "$cap" -ge 15 ]; then icon="󰁻"
    else icon="󰁺"
    fi
    printf '%s  %s%%\n' "$icon" "$cap"
    ;;
  caps)
    for led in /sys/class/leds/*capslock*/brightness; do
      if [ -r "$led" ] && [ "$(cat "$led" 2>/dev/null)" = "1" ]; then
        printf '󰪛  CAPS LOCK ON\n'
        exit 0
      fi
    done
    ;;
  *)
    echo "Usage: $0 {media|battery|caps}" >&2
    exit 1
    ;;
esac
