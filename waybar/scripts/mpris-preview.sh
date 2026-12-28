#!/usr/bin/env bash
# Sends a rich media preview notification with large cover art and progress bar.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
status="$(playerctl status 2>/dev/null || true)"
case "$status" in
  Playing|Paused) ;;
  *) exit 0 ;;
esac

art="$("$SCRIPT_DIR/mpris-art.sh" 2>/dev/null || true)"
title="$(playerctl metadata xesam:title 2>/dev/null || echo "Unknown title")"
artist="$(playerctl metadata xesam:artist 2>/dev/null || echo "Unknown artist")"
album="$(playerctl metadata xesam:album 2>/dev/null || true)"
pos="$(playerctl position 2>/dev/null || echo 0)"
len_us="$(playerctl metadata mpris:length 2>/dev/null || echo 0)"

body="$(python3 - "$artist" "$album" "$status" "$pos" "$len_us" <<'PY'
import sys

artist, album, status, pos_s, len_us_s = sys.argv[1:6]
try:
    pos = max(0, int(float(pos_s)))
except ValueError:
    pos = 0
try:
    length = max(0, int(int(len_us_s) / 1_000_000))
except ValueError:
    length = 0

def fmt(sec):
    return f"{sec // 60}:{sec % 60:02d}"

lines = [artist]
if album:
    lines.append(album)

if length > 0:
    width = 14
    ratio = min(1.0, max(0.0, pos / length))
    idx = min(width - 1, int(ratio * width))
    bar = "━" * idx + "●" + "─" * (width - idx - 1)
    lines.append(f"{bar}  {fmt(pos)} / {fmt(length)}")
else:
    lines.append(status)

print("\n".join(lines))
PY
)"

if [ -n "$art" ] && [ -f "$art" ]; then
  notify-send -e -t 5000 -h string:x-canonical-private-synchronous:mpris-preview -i "$art" "$title" "$body"
else
  notify-send -e -t 5000 -h string:x-canonical-private-synchronous:mpris-preview "$title" "$body"
fi
