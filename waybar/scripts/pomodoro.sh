#!/usr/bin/env bash
set -euo pipefail

STATE_FILE="/tmp/waybar-pomodoro.state"
OSD="${HOME}/.config/hypr/scripts/osd.py"
ACTION="${1:-status}"

WORK_SECS=1500
BREAK_SECS=300
MIN_SECS=300
MAX_SECS=3600
STEP_SECS=300

PHASE="work"
RUNNING=0
END_TS=0
REMAINING="$WORK_SECS"
CYCLES=0

signal_waybar() {
  pkill -RTMIN+11 waybar 2>/dev/null || true
}

load_state() {
  if [[ -f "$STATE_FILE" ]]; then
    # shellcheck source=/dev/null
    source "$STATE_FILE" 2>/dev/null || true
  fi
}

save_state() {
  cat > "$STATE_FILE" << EOF
PHASE=${PHASE}
RUNNING=${RUNNING}
END_TS=${END_TS}
REMAINING=${REMAINING}
CYCLES=${CYCLES}
EOF
}

fmt_mmss() {
  local s="$1"
  if (( s < 0 )); then s=0; fi
  printf '%02d:%02d' $(( s / 60 )) $(( s % 60 ))
}

alert() {
  local icon="$1"
  local title="$2"
  local body="$3"
  notify-send -u normal "$title" "$body" 2>/dev/null || true
  if [[ -x "$OSD" ]]; then
    "$OSD" show "$icon" "$body" >/dev/null 2>&1 &
  fi
}

load_state
now="$(date +%s)"

case "$ACTION" in
  toggle)
    if (( RUNNING == 1 )); then
      REMAINING=$(( END_TS - now ))
      if (( REMAINING < 0 )); then REMAINING=0; fi
      RUNNING=0
      END_TS=0
    else
      if (( REMAINING <= 0 )); then
        if [[ "$PHASE" == "work" ]]; then
          REMAINING="$WORK_SECS"
        else
          REMAINING="$BREAK_SECS"
        fi
      fi
      RUNNING=1
      END_TS=$(( now + REMAINING ))
    fi
    save_state
    signal_waybar
    ;;
  reset)
    PHASE="work"
    RUNNING=0
    END_TS=0
    REMAINING="$WORK_SECS"
    CYCLES=0
    save_state
    signal_waybar
    ;;
  skip)
    if [[ "$PHASE" == "work" ]]; then
      PHASE="break"
      REMAINING="$BREAK_SECS"
    else
      PHASE="work"
      REMAINING="$WORK_SECS"
    fi
    RUNNING=0
    END_TS=0
    save_state
    signal_waybar
    ;;
  plus)
    if (( RUNNING == 1 )); then
      REMAINING=$(( END_TS - now + STEP_SECS ))
      if (( REMAINING > MAX_SECS )); then REMAINING="$MAX_SECS"; fi
      END_TS=$(( now + REMAINING ))
    else
      REMAINING=$(( REMAINING + STEP_SECS ))
      if (( REMAINING > MAX_SECS )); then REMAINING="$MAX_SECS"; fi
    fi
    save_state
    signal_waybar
    ;;
  minus)
    if (( RUNNING == 1 )); then
      REMAINING=$(( END_TS - now - STEP_SECS ))
      if (( REMAINING < MIN_SECS )); then REMAINING="$MIN_SECS"; fi
      END_TS=$(( now + REMAINING ))
    else
      REMAINING=$(( REMAINING - STEP_SECS ))
      if (( REMAINING < MIN_SECS )); then REMAINING="$MIN_SECS"; fi
    fi
    save_state
    signal_waybar
    ;;
  status)
    if (( RUNNING == 1 )); then
      rem=$(( END_TS - now ))
      if (( rem <= 0 )); then
        if [[ "$PHASE" == "work" ]]; then
          CYCLES=$(( CYCLES + 1 ))
          PHASE="break"
          REMAINING="$BREAK_SECS"
          alert "󰅶" "Pomodoro" "Focus done! Take a 5m break."
        else
          PHASE="work"
          REMAINING="$WORK_SECS"
          alert "󱎫" "Pomodoro" "Break over! Ready to focus."
        fi
        RUNNING=0
        END_TS=0
        save_state
      else
        REMAINING="$rem"
      fi
    fi

    mmss="$(fmt_mmss "$REMAINING")"
    if (( RUNNING == 0 )) && [[ "$PHASE" == "work" ]] && (( REMAINING == WORK_SECS && CYCLES == 0 )); then
      printf '{"text": "󱎫", "class": "idle", "tooltip": "<b>󱎫  Pomodoro</b>\\nLeft: Start 25m focus\\nRight: Reset  •  Middle: Skip  •  Scroll: ±5m"}\n'
    elif (( RUNNING == 1 )) && [[ "$PHASE" == "work" ]]; then
      printf '{"text": "󱎫 %s", "class": "work", "tooltip": "<b>󱎫  Focus (%s)</b>\\nCycles completed: <b>%s</b>\\n<i>Left: Pause  •  Right: Reset  •  Middle: Skip</i>"}\n' "$mmss" "$mmss" "$CYCLES"
    elif (( RUNNING == 1 )) && [[ "$PHASE" == "break" ]]; then
      printf '{"text": "󰅶 %s", "class": "break", "tooltip": "<b>󰅶  Break (%s)</b>\\nCycles completed: <b>%s</b>\\n<i>Left: Pause  •  Right: Reset  •  Middle: Skip</i>"}\n' "$mmss" "$mmss" "$CYCLES"
    else
      printf '{"text": "󰏤 %s", "class": "paused", "tooltip": "<b>󰏤  Paused (%s)</b>\\nPhase: <b>%s</b>  •  Cycles: <b>%s</b>\\n<i>Left: Resume  •  Right: Reset  •  Middle: Skip</i>"}\n' "$mmss" "$mmss" "$PHASE" "$CYCLES"
    fi
    ;;
  *)
    echo "Usage: $0 {status|toggle|reset|skip|plus|minus}" >&2
    exit 1
    ;;
esac
