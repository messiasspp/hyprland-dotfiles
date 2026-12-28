#!/usr/bin/env bash
# Outputs Waybar JSON with official + AUR update counts and rich Pango preview tooltip.

off_list=$(checkupdates 2>/dev/null || true)
aur_list=$(yay -Qua 2>/dev/null || true)

python3 - "$off_list" "$aur_list" <<'PY'
import html, json, sys

off_lines = [l.strip() for l in sys.argv[1].splitlines() if l.strip()]
aur_lines = [l.strip() for l in sys.argv[2].splitlines() if l.strip()]
off_count = len(off_lines)
aur_count = len(aur_lines)
total = off_count + aur_count

if total > 0:
    combined = off_lines + aur_lines
    preview = "\n".join(html.escape(l) for l in combined[:10])
    extra = f"\n<i>...and {total - 10} more</i>" if total > 10 else ""
    tooltip = (
        f"<b>󰏔  System Updates ({total})</b>\n"
        f"Official: <b>{off_count}</b>  •  AUR: <b>{aur_count}</b>\n"
        f"<tt><small>{preview}</small></tt>{extra}\n"
        f"<i>Click to run yay -Syu</i>"
    )
    print(json.dumps({
        "text": f"󰏔 {total}",
        "tooltip": tooltip,
        "class": "has-updates",
    }))
else:
    print(json.dumps({
        "text": "",
        "tooltip": "<b>󰏔  System Updates</b>\nEverything is up to date",
        "class": "updated",
    }))
PY
