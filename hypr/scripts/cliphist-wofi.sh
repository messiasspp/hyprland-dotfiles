#!/usr/bin/env bash
set -euo pipefail

THUMB_DIR="/tmp/cliphist-thumbs"
mkdir -p "$THUMB_DIR"

selected="$(
  python3 - "$THUMB_DIR" <<'PY' | wofi \
    --dmenu \
    --allow-images \
    --parse-search \
    --prompt "Clipboard..." \
    --cache-file /dev/null \
    --width 600 \
    --height 480 \
    -D image_size=72
import os, re, subprocess, sys

thumb_dir = sys.argv[1]
pattern = re.compile(r"^\[\[ binary data .* (png|jpg|jpeg|webp|bmp|gif) ([^\]]+) \]\]$", re.IGNORECASE)

proc = subprocess.run(["cliphist", "list"], capture_output=True, text=True, check=False)
for line in proc.stdout.splitlines():
    if "\t" not in line:
        continue
    item_id, preview = line.split("\t", 1)
    m = pattern.match(preview.strip())
    if m:
        ext, dims = m.group(1).lower(), m.group(2)
        thumb_path = os.path.join(thumb_dir, f"{item_id}.{ext}")
        if not os.path.exists(thumb_path):
            with open(thumb_path, "wb") as out:
                subprocess.run(
                    ["cliphist", "decode"],
                    input=f"{item_id}\t".encode(),
                    stdout=out,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
        if os.path.exists(thumb_path) and os.path.getsize(thumb_path) > 0:
            print(f"img:{thumb_path}:text:{item_id}  Image ({dims})")
            continue
    print(line)
PY
)" || exit 0

[ -z "$selected" ] && exit 0

if [[ "$selected" == img:* ]]; then
  path="${selected#img:}"
  path="${path%%:text:*}"
  base="$(basename "$path")"
  item_id="${base%%.*}"
  printf '%s\t\n' "$item_id" | cliphist decode | wl-copy
else
  printf '%s\n' "$selected" | cliphist decode | wl-copy
fi
