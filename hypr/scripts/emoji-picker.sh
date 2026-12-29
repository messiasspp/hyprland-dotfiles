#!/usr/bin/env bash
set -euo pipefail

OSD="${HOME}/.config/hypr/scripts/osd.py"

ITEMS=$(cat << 'EOF'
😀  grinning smile happy joy
😂  laughing tears lol haha
🤣  rofl laughing hard
😊  blush smile warm happy
😍  heart eyes love
🥰  smiling hearts love cute
😘  kiss love
😎  cool sunglasses
🤔  thinking hmm wonder
😅  sweat smile awkward phew
😭  crying sad sob
🥺  pleading puppy eyes
😤  huff annoyed proud
😡  angry mad
🤯  mind blown shocked
😱  scream surprised
😴  sleepy tired zzz
🫡  salute respect
👍  thumbs up ok yes good
👎  thumbs down no bad
👏  clap applause bravo
🙌  hands up celebrate hooray
🙏  pray thanks please
💪  muscle strong power
✌️  peace victory
🤞  fingers crossed luck
👌  ok perfect nice
🤝  handshake deal agree
👋  wave hello bye
❤️  red heart love
🧡  orange heart
💛  yellow heart
💚  green heart
💙  blue heart
💜  purple heart
🖤  black heart
🤍  white heart
💔  broken heart
🔥  fire lit hot flame
✨  sparkles shine magic new
⭐  star favorite
🌟  glowing star
💯  100 hundred perfect
🎉  party celebrate tada
🚀  rocket launch fast ship
⚡  lightning zap fast bolt
💡  lightbulb idea tip
🎯  target goal bullseye
✅  check mark done yes
❌  cross wrong no error
⚠️  warning alert caution
❓  question help
❗  exclamation important
📌  pin pushpin note
📝  memo note write
📎  paperclip attach
🔒  lock security private
🔓  unlock open
🔑  key password auth
🛠️  tools fix settings
🐛  bug issue error
🧪  test experiment lab
📦  package box bundle
📁  folder directory
📄  file document
🔍  search magnifying glass
⏰  alarm clock time
☕  coffee break caffeine
🎵  music note audio
🎧  headphones audio
🎮  game controller gaming
💻  laptop computer dev
🖥️  desktop monitor
📱  phone mobile
➡️  arrow right
⬅️  arrow left
⬆️  arrow up
⬇️  arrow down
↗️  arrow up right
↩️  return arrow back
•   bullet dot separator
—   em dash
→   unicode right arrow
←   unicode left arrow
󰣇  nerd arch linux distro
  nerd linux penguin tux
  nerd hyprland wm
  nerd terminal shell kitty
󰨞  nerd code vscode editor
󰊢  nerd git branch repo
  nerd github
󰉋  nerd folder directory
󰈔  nerd file document
󰌾  nerd lock security
󰤨  nerd wifi network
󰂯  nerd bluetooth
󰕾  nerd audio volume speaker
󰖁  nerd muted speaker
󰍬  nerd microphone mic
󰁹  nerd battery full
󰃠  nerd brightness sun
󰖔  nerd moon night
󰅶  nerd coffee caffeine
󰑋  nerd record video camera
󰹑  nerd screenshot camera
󰸉  nerd wallpaper theme
󰅌  nerd clipboard copy
󰂚  nerd notification bell
󰊗  nerd gaming controller
󱎫  nerd timer pomodoro clock
EOF
)

choice="$(printf '%s\n' "$ITEMS" | wofi --dmenu --insensitive --prompt "Emoji & Icons" --lines 12 --width 420 || true)"
if [[ -z "$choice" ]]; then
  exit 0
fi

glyph="${choice%% *}"
printf '%s' "$glyph" | wl-copy

if command -v wtype >/dev/null 2>&1; then
  sleep 0.05
  wtype "$glyph" >/dev/null 2>&1 || true
fi

if [[ -x "$OSD" ]]; then
  "$OSD" show "$glyph" "Copied" >/dev/null 2>&1 &
else
  notify-send -e "Emoji Copied" "$glyph" 2>/dev/null || true
fi
