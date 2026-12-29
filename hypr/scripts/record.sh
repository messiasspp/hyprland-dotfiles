#!/usr/bin/env bash
set -euo pipefail

DIR="${HOME}/Videos/Recordings"

PID_FILE="/tmp/hypr-record.pid"
START_FILE="/tmp/hypr-record.start"
FILE_TRACK="/tmp/hypr-record.file"
MODE_TRACK="/tmp/hypr-record.mode"
MODS_FILE="/tmp/hypr-record.mods"
MODE="${1:-region}"

signal_waybar() {
  pkill -RTMIN+8 waybar 2>/dev/null || true
}

is_recording() {
  if [[ -f "$PID_FILE" ]]; then
    local pid
    pid="$(cat "$PID_FILE" 2>/dev/null || true)"
    if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
      return 0
    fi
  fi
  return 1
}

cleanup_audio_mix() {
  if [[ -f "$MODS_FILE" ]]; then
    tac "$MODS_FILE" 2>/dev/null | while read -r id; do
      if [[ -n "$id" ]]; then
        pactl unload-module "$id" 2>/dev/null || true
      fi
    done
    rm -f "$MODS_FILE"
  fi
}

setup_audio_mix() {
  cleanup_audio_mix
  local mod_null mod_sink mod_mic sink source
  mod_null="$(pactl load-module module-null-sink sink_name=hypr_rec_mix sink_properties=device.description=HyprRecordMix 2>/dev/null || true)"
  if [[ -z "$mod_null" ]]; then
    return 1
  fi
  printf '%s\n' "$mod_null" >> "$MODS_FILE"

  sink="$(pactl get-default-sink 2>/dev/null || true)"
  if [[ -n "$sink" ]]; then
    mod_sink="$(pactl load-module module-loopback source="${sink}.monitor" sink=hypr_rec_mix latency_msec=20 2>/dev/null || true)"
    if [[ -n "$mod_sink" ]]; then
      printf '%s\n' "$mod_sink" >> "$MODS_FILE"
    fi
  fi

  source="$(pactl get-default-source 2>/dev/null || true)"
  if [[ -n "$source" ]]; then
    mod_mic="$(pactl load-module module-loopback source="$source" sink=hypr_rec_mix latency_msec=20 2>/dev/null || true)"
    if [[ -n "$mod_mic" ]]; then
      printf '%s\n' "$mod_mic" >> "$MODS_FILE"
    fi
  fi

  printf 'hypr_rec_mix.monitor'
}

cleanup_state() {
  cleanup_audio_mix
  rm -f "$PID_FILE" "$START_FILE" "$FILE_TRACK" "$MODE_TRACK"
}

stop_recording() {
  if ! is_recording; then
    cleanup_state
    signal_waybar
    exit 0
  fi

  local pid file mode final_file
  pid="$(cat "$PID_FILE" 2>/dev/null || true)"
  file="$(cat "$FILE_TRACK" 2>/dev/null || true)"
  mode="$(cat "$MODE_TRACK" 2>/dev/null || echo "region")"

  if [[ -n "$pid" ]]; then
    kill -INT "$pid" 2>/dev/null || true
    for _ in $(seq 1 50); do
      if ! kill -0 "$pid" 2>/dev/null; then
        break
      fi
      sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
      kill -TERM "$pid" 2>/dev/null || true
    fi
  fi

  cleanup_state
  signal_waybar

  final_file="$file"
  if [[ "$mode" == "gif" && -n "$file" && -f "$file" ]]; then
    local gif_file="${file%.mp4}.gif"
    notify-send -e "Screen Recorder" "Converting to GIF..."
    if ffmpeg -y -loglevel error -i "$file" \
      -vf "fps=15,scale=min(960\,iw):-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse" \
      "$gif_file"; then
      rm -f "$file"
      final_file="$gif_file"
    fi
  fi

  if [[ -n "$final_file" && -f "$final_file" ]]; then
    printf 'file://%s\n' "$final_file" | wl-copy -t text/uri-list 2>/dev/null || true
    notify-send -e "Screen Recorder" "Saved & copied: $(basename "$final_file")"
  else
    notify-send -e "Screen Recorder" "Recording stopped"
  fi
}

start_recording() {
  local rec_mode="$1"

  if ! command -v wf-recorder >/dev/null 2>&1; then
    notify-send -u normal "Screen Recorder" "Install wf-recorder: sudo pacman -S wf-recorder"
    exit 1
  fi

  local ts file
  mkdir -p "$DIR"
  ts="$(date +%Y%m%d-%H%M%S)"
  file="${DIR}/recording-${ts}.mp4"

  local -a args=()
  if [[ "$rec_mode" == "region" || "$rec_mode" == "region-mic" || "$rec_mode" == "gif" ]]; then
    local geom
    geom="$(slurp -d)" || exit 0
    args+=(-g "$geom")
  fi

  if [[ "$rec_mode" == "region-mic" || "$rec_mode" == "full-mic" ]]; then
    local mix_src
    mix_src="$(setup_audio_mix || true)"
    if [[ -n "$mix_src" ]]; then
      args+=("--audio=${mix_src}")
    else
      local sink
      sink="$(pactl get-default-sink 2>/dev/null || true)"
      if [[ -n "$sink" ]]; then
        args+=("--audio=${sink}.monitor")
      fi
    fi
  elif [[ "$rec_mode" != "gif" ]]; then
    local sink
    sink="$(pactl get-default-sink 2>/dev/null || true)"
    if [[ -n "$sink" ]]; then
      args+=("--audio=${sink}.monitor")
    fi
  fi

  wf-recorder "${args[@]}" -f "$file" >/dev/null 2>&1 &
  local pid=$!

  printf '%s' "$pid" > "$PID_FILE"
  date +%s > "$START_FILE"
  printf '%s' "$file" > "$FILE_TRACK"
  printf '%s' "$rec_mode" > "$MODE_TRACK"

  signal_waybar
  notify-send -e "Screen Recorder" "Recording started (${rec_mode})"
}

case "$MODE" in
  region|full|region-mic|full-mic|gif)
    if is_recording; then
      stop_recording
    else
      start_recording "$MODE"
    fi
    ;;
  stop)
    stop_recording
    ;;
  status)
    if is_recording; then
      start_ts="$(cat "$START_FILE" 2>/dev/null || date +%s)"
      now_ts="$(date +%s)"
      elapsed=$(( now_ts - start_ts ))
      if (( elapsed < 0 )); then elapsed=0; fi
      rec_mode="$(cat "$MODE_TRACK" 2>/dev/null || echo "region")"
      mmss="$(printf '%02d:%02d' $(( elapsed / 60 )) $(( elapsed % 60 )))"
      if [[ "$rec_mode" == *-mic ]]; then
        printf '{"text": "● %s 󰍬", "class": "recording", "tooltip": "<b>󰑋  Recording (%s)</b>\\nElapsed: <b>%s</b>\\nDesktop audio + microphone\\n<i>Click to stop &amp; save</i>"}\n' "$mmss" "$rec_mode" "$mmss"
      else
        printf '{"text": "● %s", "class": "recording", "tooltip": "<b>󰑋  Recording (%s)</b>\\nElapsed: <b>%s</b>\\n<i>Click to stop &amp; save</i>"}\n' "$mmss" "$rec_mode" "$mmss"
      fi
    else
      printf '{"text": "", "class": "idle"}\n'
    fi
    ;;
  *)
    echo "Usage: $0 {region|full|region-mic|full-mic|gif|stop|status}" >&2
    exit 1
    ;;
esac
