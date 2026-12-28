#!/usr/bin/env bash
# Resolves, caches, and center-crops current MPRIS album art to 256x256 PNG.
set -euo pipefail

CACHE_DIR="/tmp/mpris-art-cache"
mkdir -p "$CACHE_DIR"

status="$(playerctl status 2>/dev/null || true)"
case "$status" in
  Playing|Paused) ;;
  *) exit 0 ;;
esac

url="$(playerctl metadata mpris:artUrl 2>/dev/null || true)"
[ -z "$url" ] && exit 0

out="$(python3 - "$url" "$CACHE_DIR" <<'PY'
import hashlib, os, shutil, subprocess, sys, tempfile, urllib.parse

url = sys.argv[1].strip()
cache_dir = sys.argv[2]
digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
target = os.path.join(cache_dir, f"{digest}-256.png")

if os.path.exists(target) and os.path.getsize(target) > 0:
    print(target)
    raise SystemExit(0)

tmp_raw = None
try:
    if url.startswith("file://"):
        local = urllib.parse.unquote(urllib.parse.urlparse(url).path)
        if not os.path.isfile(local):
            raise SystemExit(0)
        src = local
    elif url.startswith("http://") or url.startswith("https://"):
        fd, tmp_raw = tempfile.mkstemp(prefix="mpris-raw-", dir=cache_dir)
        os.close(fd)
        r = subprocess.run(
            ["curl", "-sfL", "--max-time", "4", "-o", tmp_raw, url],
            check=False,
        )
        if r.returncode != 0 or os.path.getsize(tmp_raw) == 0:
            raise SystemExit(0)
        src = tmp_raw
    else:
        raise SystemExit(0)

    if shutil.which("magick"):
        r = subprocess.run(
            ["magick", src, "-resize", "256x256^", "-gravity", "center", "-extent", "256x256", target],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if r.returncode != 0 or not os.path.exists(target) or os.path.getsize(target) == 0:
            shutil.copy2(src, target)
    else:
        shutil.copy2(src, target)

    if os.path.exists(target) and os.path.getsize(target) > 0:
        print(target)
finally:
    if tmp_raw and os.path.exists(tmp_raw):
        try:
            os.remove(tmp_raw)
        except OSError:
            pass
PY
)" || exit 0

[ -n "$out" ] && printf '%s\n' "$out"
