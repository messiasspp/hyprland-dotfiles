#!/usr/bin/env bash
# Outputs Waybar JSON with official + AUR update counts.

off=$(checkupdates 2>/dev/null | wc -l)
aur=$(yay -Qua 2>/dev/null | wc -l)

python3 - "$off" "$aur" <<'PY'
import json, sys

off = int(sys.argv[1]) if sys.argv[1].isdigit() else 0
aur = int(sys.argv[2]) if sys.argv[2].isdigit() else 0
total = off + aur

if total > 0:
    print(json.dumps({
        "text": f"󰏔 {total}",
        "tooltip": f"Official: {off}\nAUR: {aur}\nClick to update",
        "class": "has-updates",
    }))
else:
    print(json.dumps({
        "text": "",
        "tooltip": "System is up to date",
        "class": "updated",
    }))
PY
