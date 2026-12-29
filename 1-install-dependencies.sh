#!/bin/bash

set -e

packages=(
  hyprland
  waybar
  wofi
  kitty
  qt5ct
  playerctl
  cava
  wireplumber
  ffmpeg
  lm_sensors
  cmake
  meson
  scdoc
  wayland-protocols
  gst-libav 
  gst-plugins-base 
  gst-plugins-good 
  gst-plugins-bad 
  gst-plugins-ugly 
  x265 
  x264 
  lame
  gtkmm3
  jsoncpp
  libsigc++
  fmt
  wayland
  chrono-date
  gtk3
  gobject-introspection
  libpulse
  libnl
  libayatana-appindicator
  libdbusmenu-gtk3
  sndio
  libxkbcommon
  upower

  noto-fonts
  noto-fonts-cjk
  noto-fonts-emoji
  noto-fonts-extra
  ttf-jetbrains-mono
  ttf-fira-code
  ttf-ms-fonts
  otf-font-awesome

  qt5-wayland 
  qt6-wayland 
  glib2-devel 
  pavucontrol 
  wl-clipboard 
  cliphist 
  grim 
  slurp 
  satty
  wf-recorder
  tesseract
  tesseract-data-eng
  tesseract-data-por
  wtype
  nautilus 
  bibata-cursor-theme 
  papirus-icon-theme 
  pfetch 
  nano-syntax-highlighting 
  zsh
  google-chrome
  firefox

  swaync 
  hyprpaper 
  waypaper
  matugen
  gtk-layer-shell
  python-gobject
  python-cairo
  pacman-contrib
  imagemagick
  wleave-git 
  hypridle 
  hyprlock 
  hyprpicker 
  hyprsunset
  hyprpolkitagent

  bluez
  bluez-utils
  blueman
  libnotify
  brightnessctl
)

# Get the directory where the script is located
SCRIPT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &> /dev/null && pwd)

install_base() {
  echo ""
  echo ""
  echo ""
  echo ">>> INSTALLING BASE-DEVEL AND GIT..."
  echo ""
  sudo pacman -S --noconfirm --needed git base-devel
}

install_aur_helper() {
  if ! command -v yay &> /dev/null && ! command -v paru &> /dev/null; then
    echo ""
    echo ""
    echo ""
    echo ">>> DOWNLOADING YAY..."
    echo ""
    mkdir -p "$SCRIPT_DIR/temp"
    git clone https://aur.archlinux.org/yay.git "$SCRIPT_DIR/temp/yay"
    cd "$SCRIPT_DIR/temp/yay"
    makepkg -si --noconfirm
    cd "$SCRIPT_DIR"
  fi
}

install_packages() {
  echo ""
  echo ""
  echo ""
  echo ">>> INSTALLING PACKAGES AND DEPENDENCIES..."
  echo ""
  
  # Determine which AUR helper to use
  if command -v paru &> /dev/null; then
    HELPER="paru"
  else
    HELPER="yay"
  fi

  $HELPER -S --noconfirm --needed "${packages[@]}"
}

activate_services() {
  sudo systemctl enable --now bluetooth.service
}

install_zsh_ohmyzsh_p10k() {
  echo ""
  echo ""
  echo ""
  echo ">>> INSTALLING ZSH + OH MY ZSH + POWERLEVEL10K..."
  echo ""
  if [ ! -d "$HOME/.oh-my-zsh" ]; then
    sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" "" --unattended
  fi
  
  ZSH_CUSTOM_DIR="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}"
  
  if [ ! -d "$ZSH_CUSTOM_DIR/themes/powerlevel10k" ]; then
    git clone --depth=1 https://github.com/romkatv/powerlevel10k.git "$ZSH_CUSTOM_DIR/themes/powerlevel10k"
  fi
  
  if [ ! -d "$ZSH_CUSTOM_DIR/plugins/zsh-autosuggestions" ]; then
    git clone https://github.com/zsh-users/zsh-autosuggestions "$ZSH_CUSTOM_DIR/plugins/zsh-autosuggestions"
  fi
  
  if [ ! -d "$ZSH_CUSTOM_DIR/plugins/zsh-syntax-highlighting" ]; then
    git clone https://github.com/zsh-users/zsh-syntax-highlighting.git "$ZSH_CUSTOM_DIR/plugins/zsh-syntax-highlighting"
  fi
  
  sudo chsh -s "$(which zsh)" "$(whoami)"
}

gtk_configuration() {
  echo ""
  echo ""
  echo ""
  echo ">>> APPLYING GTK DARK THEME"
  echo ""
  gsettings set org.gnome.desktop.interface color-scheme "prefer-dark"
}

clean_temp() {
  echo ""
  echo ""
  echo ""
  echo ">>> CLEANING..."
  echo ""
  rm -rf "$SCRIPT_DIR/temp"
}

echo ">>> STARTED <<<"

install_base
install_aur_helper
install_packages
activate_services
install_zsh_ohmyzsh_p10k
gtk_configuration
clean_temp

echo ">>> FINISHED <<<"
