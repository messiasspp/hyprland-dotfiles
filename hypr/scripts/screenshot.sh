#!/usr/bin/env bash
set -euo pipefail

DIR="${HOME}/Pictures/Screenshots"
mkdir -p "$DIR"
TS="$(date +%Y%m%d-%H%M%S)"
FILE="${DIR}/screenshot-${TS}.png"
MODE="${1:-region}"

case "$MODE" in
  region)
    geom="$(slurp -d)" || exit 0
    grim -g "$geom" - | wl-copy
    notify-send -e "Screenshot" "Region copied to clipboard"
    ;;
  annotate)
    geom="$(slurp -d)" || exit 0
    if command -v satty >/dev/null 2>&1; then
      grim -g "$geom" -t ppm - | satty \
        --filename - \
        --output-filename "$FILE" \
        --copy-command wl-copy \
        --early-exit
    else
      grim -g "$geom" "$FILE"
      wl-copy < "$FILE"
      notify-send -e "Screenshot" "Saved & copied (install satty for annotation)"
    fi
    ;;
  full)
    grim "$FILE"
    wl-copy < "$FILE"
    notify-send -e "Screenshot" "Full screen saved & copied"
    ;;
  ocr)
    if ! command -v tesseract >/dev/null 2>&1; then
      notify-send -u normal "Screen OCR" "Install tesseract: sudo pacman -S tesseract tesseract-data-eng tesseract-data-por"
      exit 1
    fi
    langs="eng"
    if tesseract --list-langs 2>/dev/null | grep -qx "por"; then
      langs="eng+por"
    fi
    geom="$(slurp -d)" || exit 0
    text="$(grim -g "$geom" - | tesseract stdin stdout -l "$langs" --psm 6 2>/dev/null | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//')"
    if [[ -n "$text" ]]; then
      printf '%s' "$text" | wl-copy
      preview="${text:0:120}"
      if (( ${#text} > 120 )); then
        preview="${preview}..."
      fi
      notify-send -e "OCR Copied" "$preview"
    else
      notify-send -e "Screen OCR" "No text detected"
    fi
    ;;
  *)
    echo "Usage: $0 {region|annotate|full|ocr}" >&2
    exit 1
    ;;
esac
