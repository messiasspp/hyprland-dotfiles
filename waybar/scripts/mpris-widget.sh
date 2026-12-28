#!/usr/bin/env bash
# Waybar custom/mpris JSON output (click opens live media-popup.py).
set -euo pipefail

status="$(playerctl status 2>/dev/null || true)"
case "$status" in
  Playing|Paused) ;;
  *)
    printf '{"text": ""}\n'
    exit 0
    ;;
esac

title="$(playerctl metadata xesam:title 2>/dev/null || true)"
artist="$(playerctl metadata xesam:artist 2>/dev/null || true)"
album="$(playerctl metadata xesam:album 2>/dev/null || true)"
player="$(playerctl metadata --format '{{playerName}}' 2>/dev/null || true)"
pos="$(playerctl position 2>/dev/null || echo 0)"
len_us="$(playerctl metadata mpris:length 2>/dev/null || echo 0)"

python3 - "$status" "$title" "$artist" "$album" "$player" "$pos" "$len_us" <<'PY'
import html, json, sys

status, title, artist, album, player, pos_s, len_us_s = sys.argv[1:8]

title = title.strip() or "Unknown title"
artist = artist.strip()
album = album.strip()
player_l = player.lower()

if "spotify" in player_l:
    p_icon = ""
elif "firefox" in player_l:
    p_icon = ""
elif "chrome" in player_l or "chromium" in player_l:
    p_icon = ""
else:
    p_icon = "󰎆"

short_title = title if len(title) <= 28 else title[:25] + "..."
esc_short = html.escape(short_title)
text = f"󰏤 <i>{esc_short}</i>" if status == "Paused" else f"{p_icon} {esc_short}"

try:
    pos = max(0, int(float(pos_s)))
except ValueError:
    pos = 0
try:
    length = max(0, int(int(len_us_s) / 1_000_000))
except ValueError:
    length = 0
is_live = length > 86400
if is_live:
    length = 0

def fmt(sec):
    return f"{sec // 60}:{sec % 60:02d}"

lines = [f"<b>{p_icon}  {html.escape(title)}</b>"]
if artist:
    lines.append(f"Artist: <b>{html.escape(artist)}</b>")
if album:
    lines.append(f"Album: {html.escape(album)}")
if length > 0:
    width = 14
    ratio = min(1.0, max(0.0, pos / length))
    idx = min(width - 1, int(ratio * width))
    bar = "━" * idx + "●" + "─" * (width - idx - 1)
    lines.append(f"{bar}  {fmt(pos)} / {fmt(length)}")
elif is_live:
    lines.append(f"<b>● LIVE</b>  •  {fmt(pos)}")
else:
    lines.append(f"Status: {html.escape(player or 'Media')} ({status})")
lines.append("<i>Click: open media player  •  Scroll: prev/next</i>")

print(json.dumps({
    "text": text,
    "tooltip": "\n".join(lines),
    "class": status.lower(),
}))
PY
