#!/usr/bin/env bash
set -euo pipefail

STATE_DIR="${HOME}/.cache/hypr-theme"
MODE_FILE="${STATE_DIR}/mode"
SCHEME_FILE="${STATE_DIR}/scheme"
WAYPAPER_CFG="${HOME}/.config/waypaper/config.ini"
WALLPAPER_DIR="${HOME}/hyprland-dotfiles/wallpapers"
OSD="${HOME}/.config/hypr/scripts/osd.py"
ACTION="${1:-menu}"

SCHEMES=(
  "scheme-tonal-spot:Tonal Spot"
  "scheme-vibrant:Vibrant"
  "scheme-expressive:Expressive"
  "scheme-fidelity:Fidelity"
  "scheme-monochrome:Monochrome"
  "scheme-neutral:Neutral"
  "scheme-rainbow:Rainbow"
  "scheme-fruit-salad:Fruit Salad"
  "scheme-content:Content"
)

get_mode() {
  local m
  m="$(cat "$MODE_FILE" 2>/dev/null || echo "dark")"
  if [[ "$m" != "dark" && "$m" != "light" ]]; then
    m="dark"
  fi
  echo "$m"
}

get_scheme() {
  cat "$SCHEME_FILE" 2>/dev/null || echo "scheme-tonal-spot"
}

scheme_label() {
  local target="$1"
  local entry key label
  for entry in "${SCHEMES[@]}"; do
    key="${entry%%:*}"
    label="${entry#*:}"
    if [[ "$key" == "$target" ]]; then
      echo "$label"
      return 0
    fi
  done
  echo "$target"
}

expand_tilde() {
  local p="$1"
  if [[ "$p" == "~/"* ]]; then
    echo "${HOME}/${p#~/}"
  else
    echo "$p"
  fi
}

get_current_wallpaper() {
  local wp=""
  if [[ -f "$WAYPAPER_CFG" ]]; then
    wp="$(awk -F'=' '/^[[:space:]]*wallpaper[[:space:]]*=/ {sub(/^[[:space:]]+/, "", $2); sub(/[[:space:]]+$/, "", $2); print $2; exit}' "$WAYPAPER_CFG")"
    wp="$(expand_tilde "$wp")"
  fi
  if [[ -z "$wp" || ! -f "$wp" ]]; then
    wp="$(find "$WALLPAPER_DIR" -maxdepth 1 -type f \( -iname '*.png' -o -iname '*.jpg' -o -iname '*.jpeg' \) | sort | head -n 1 || true)"
  fi
  echo "$wp"
}

notify_theme() {
  local mode="$1"
  local scheme="$2"
  local label
  label="$(scheme_label "$scheme")"
  local mode_cap="Dark"
  if [[ "$mode" == "light" ]]; then
    mode_cap="Light"
  fi
  if [[ -x "$OSD" ]]; then
    "$OSD" show "󰸉" "${mode_cap} • ${label}" >/dev/null 2>&1 &
  else
    notify-send -e "Theme Updated" "${mode_cap} • ${label}" 2>/dev/null || true
  fi
}

apply_theme() {
  local wp="${1:-}"
  if [[ -z "$wp" ]]; then
    wp="$(get_current_wallpaper)"
  else
    wp="$(expand_tilde "$wp")"
  fi

  if [[ -z "$wp" || ! -f "$wp" ]]; then
    notify-send -u normal "Theme Switcher" "No wallpaper found to generate palette" 2>/dev/null || true
    exit 1
  fi

  local mode scheme
  mode="$(get_mode)"
  scheme="$(get_scheme)"

  local kitty_mode_cfg="${HOME}/.config/kitty/theme-mode.conf"
  if [[ "$mode" == "light" ]]; then
    cat > "$kitty_mode_cfg" << 'EOF'
# Auto-updated by theme-switcher.sh
background_opacity 0.94
text_fg_override_threshold 4.5 ratio
EOF
  else
    cat > "$kitty_mode_cfg" << 'EOF'
# Auto-updated by theme-switcher.sh
background_opacity 0.75
text_fg_override_threshold 0
EOF
  fi

  matugen image "$wp" --source-color-index 0 -m "$mode" -t "$scheme"
  pkill -SIGUSR1 kitty 2>/dev/null || true
  if command -v nvim >/dev/null 2>&1; then
    local sock
    for sock in "${XDG_RUNTIME_DIR:-/tmp}"/nvim.*.0; do
      if [[ -S "$sock" ]]; then
        nvim --server "$sock" --remote-send "<Cmd>set background=${mode}<CR>" >/dev/null 2>&1 &
      fi
    done
  fi
  gsettings set org.gnome.desktop.interface color-scheme "prefer-${mode}" 2>/dev/null || true
  notify_theme "$mode" "$scheme"
}

save_mode() {
  mkdir -p "$STATE_DIR"
  printf '%s' "$1" > "$MODE_FILE"
}

save_scheme() {
  mkdir -p "$STATE_DIR"
  printf '%s' "$1" > "$SCHEME_FILE"
}

open_menu() {
  local mode scheme other_mode lines choice
  mode="$(get_mode)"
  scheme="$(get_scheme)"
  if [[ "$mode" == "dark" ]]; then
    other_mode="Light"
    lines="󰖨  Switch to Light Mode (current: Dark)\n"
  else
    other_mode="Dark"
    lines="󰖔  Switch to Dark Mode (current: Light)\n"
  fi
  lines+="󰸉  Random Wallpaper\n"
  lines+="󰉏  Open Waypaper\n"

  local entry key label marker
  for entry in "${SCHEMES[@]}"; do
    key="${entry%%:*}"
    label="${entry#*:}"
    if [[ "$key" == "$scheme" ]]; then
      marker="✓"
    else
      marker="•"
    fi
    lines+="${marker}  ${label} (${key})\n"
  done

  choice="$(printf '%b' "$lines" | wofi --dmenu --insensitive --prompt "Theme & Palette" --lines 12 --width 380 || true)"
  if [[ -z "$choice" ]]; then
    exit 0
  fi

  case "$choice" in
    *"Switch to Light Mode"*)
      save_mode "light"
      apply_theme
      ;;
    *"Switch to Dark Mode"*)
      save_mode "dark"
      apply_theme
      ;;
    *"Random Wallpaper"*)
      waypaper --backend hyprpaper --folder "$WALLPAPER_DIR" --monitor All --random &
      ;;
    *"Open Waypaper"*)
      waypaper &
      ;;
    *"("scheme-*")")
      local picked
      picked="$(sed -E 's/.*\((scheme-[a-z-]+)\).*/\1/' <<< "$choice")"
      if [[ -n "$picked" ]]; then
        save_scheme "$picked"
        apply_theme
      fi
      ;;
  esac
}

case "$ACTION" in
  apply)
    apply_theme "${2:-}"
    ;;
  toggle-mode)
    if [[ "$(get_mode)" == "dark" ]]; then
      save_mode "light"
    else
      save_mode "dark"
    fi
    apply_theme
    ;;
  set-mode)
    target="${2:-}"
    if [[ "$target" != "dark" && "$target" != "light" ]]; then
      echo "Usage: $0 set-mode {dark|light}" >&2
      exit 1
    fi
    save_mode "$target"
    apply_theme
    ;;
  set-scheme)
    target="${2:-}"
    if [[ -z "$target" ]]; then
      echo "Usage: $0 set-scheme <scheme-*>" >&2
      exit 1
    fi
    save_scheme "$target"
    apply_theme
    ;;
  menu)
    open_menu
    ;;
  *)
    echo "Usage: $0 {menu|apply [wallpaper]|toggle-mode|set-mode <dark|light>|set-scheme <scheme>}" >&2
    exit 1
    ;;
esac
