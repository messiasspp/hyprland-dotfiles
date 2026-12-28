-- https://wiki.hypr.land/configuring/
-- Migrated from hyprland.conf to Hyprland Lua configuration

-----------------
---- IMPORTS ----
-----------------

package.loaded["colors"] = nil
local ok, colors = pcall(require, "colors")
if not ok then
    colors = require("mocha")
end


--------------
---- VARS ----
--------------

local screenshot_dir         = "$HOME/Pictures/Screenshots"
local assets_dir             = "$HOME/hyprland-dotfiles/assets"
local assets_tmp_dir         = "/tmp/hyprland-dotfiles/assets"
local primary_active_color   = colors.primary or colors.mauve
local secondary_active_color = colors.tertiary or colors.blue
local inactive_color         = colors.outline_variant or colors.surface0


---------------------------
---- MY MONITORS CONFIG ---
---------------------------

local monitor_main = "HDMI-A-1"
hl.monitor({
    output   = monitor_main,
    mode     = "1920x1080@100",
    position = "0x0",
    scale    = 1,
})
-- local monitor_secondary = "DP-1"
-- hl.monitor({
--     output   = monitor_secondary,
--     mode     = "1600x900@60",
--     position = "0x0",
--     scale    = 1,
-- })


--------------------
---- WORKSPACES ----
--------------------

for i = 1, 10 do
    hl.workspace_rule({
        workspace = tostring(i),
        monitor   = monitor_main,
    })
end


---------------------
---- MY PROGRAMS ----
---------------------

local terminal                = "kitty"
local file_manager            = "nautilus"
local browser                 = "google-chrome-stable"
local notification            = "swaync"
local notification_center     = "swaync-client -t -sw"
local apps                    = "wofi -H 600 -W 500 --show drun --allow-images --insensitive -l"
local topbar                  = "waybar"
local screenshot              = 'mkdir -p ' .. screenshot_dir .. ' && grim -g "$(slurp)" "' .. screenshot_dir .. '/screenshot-$(date +%Y%m%d%H%M%S).png" && ' .. file_manager .. ' ' .. screenshot_dir
local screenshot_to_clipboard = 'g=$(slurp -d) && grim -g "$g" - | wl-copy'
local idle                    = "hypridle"
local color_picker            = "hyprpicker -a --format=hex"
local cliphist_watcher        = "wl-paste --watch cliphist store"
local authentication_agent    = "systemctl --user start hyprpolkitagent"
local copy_assets_to_tmp      = "mkdir -p " .. assets_tmp_dir .. " && cp -r " .. assets_dir .. "/* " .. assets_tmp_dir
local start_webcam_window     = "ffplay -x 320 -y 240 /dev/video1"
local wallpaper               = "waypaper --backend hyprpaper --folder $HOME/hyprland-dotfiles/wallpapers --monitor All --random"
local wallpaper_picker        = "waypaper"
local cliphist_show           = "cliphist list | wofi --dmenu | cliphist decode | wl-copy"
local wleave                  = "GDK_WAYLAND_DISABLE=ext_background_effect_manager_v1 wleave"


-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
hl.env("XDG_SESSION_TYPE", "wayland")
hl.env("XDG_SESSION_DESKTOP", "Hyprland")

-- Qt variables
hl.env("QT_AUTO_SCREEN_SCALE_FACTOR", "1")
hl.env("QT_QPA_PLATFORM", "wayland;xcb")
hl.env("QT_WAYLAND_DISABLE_WINDOWDECORATION", "1")
hl.env("QT_QPA_PLATFORMTHEME", "qt5ct")

-- Toolkit
hl.env("GDK_BACKEND", "wayland,x11,*")
hl.env("GDK_WAYLAND_DISABLE", "ext_background_effect_manager_v1")
hl.env("SDL_VIDEODRIVER", "wayland")
hl.env("CLUTTER_BACKEND", "wayland")


-----------------------
---- LOOK AND FEEL ----
-----------------------

hl.config({
    general = {
        gaps_in     = 4,
        gaps_out    = 8,
        border_size = 2,
        col = {
            active_border   = { colors = { primary_active_color, secondary_active_color, primary_active_color }, angle = 45 },
            inactive_border = inactive_color,
        },
        resize_on_border = false,
        allow_tearing    = false,
        layout           = "dwindle",
    },

    decoration = {
        rounding         = 8,
        active_opacity   = 1.0,
        inactive_opacity = 0.9,
        blur = {
            enabled            = true,
            size               = 6,
            passes             = 2,
            ignore_opacity     = true,
            new_optimizations  = true,
            xray               = false,
            noise              = 0.0117,
            contrast           = 0.8916,
            brightness         = 0.9172,
            vibrancy           = 0.1696,
            vibrancy_darkness  = 0.0,
            special            = true,
            popups             = true,
            popups_ignorealpha = 0.2,
        },
    },

    animations = {
        enabled = true,
    },

    dwindle = {
        preserve_split = true,
    },

    master = {
        smart_resizing = true,
    },

    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo   = true,
        vrr                     = 2,
    },
})

-- Curves and animations
hl.curve("overshot",  { type = "bezier", points = { {0.05, 0.9}, {0.1, 1.1} } })
hl.curve("smoothOut", { type = "bezier", points = { {0.36, 0},   {0.66, -0.56} } })
hl.curve("smoothIn",  { type = "bezier", points = { {0.25, 1},   {0.5, 1} } })

hl.animation({ leaf = "windows",     enabled = true, speed = 4, bezier = "overshot",  style = "slide" })
hl.animation({ leaf = "windowsOut",  enabled = true, speed = 3, bezier = "smoothOut", style = "slide" })
hl.animation({ leaf = "windowsMove", enabled = true, speed = 3, bezier = "default" })
hl.animation({ leaf = "border",      enabled = true, speed = 6, bezier = "default" })
hl.animation({ leaf = "fade",        enabled = true, speed = 5, bezier = "smoothIn" })
hl.animation({ leaf = "fadeOut",     enabled = true, speed = 5, bezier = "smoothOut" })
hl.animation({ leaf = "workspaces",  enabled = true, speed = 4, bezier = "smoothIn",  style = "slide" })


---------------
---- INPUT ----
---------------

hl.config({
    input = {
        kb_layout    = "us",
        kb_variant   = "alt-intl",
        kb_model     = "",
        kb_options   = "",
        kb_rules     = "",
        follow_mouse = 1,
        sensitivity  = 0,
        touchpad = {
            natural_scroll = true,
        },
    },
    cursor = {
        no_hardware_cursors = false,
    },
})


---------------------
---- KEYBINDINGS ----
---------------------

local mainMod = "SUPER"

hl.bind(mainMod .. " + A", hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + S", hl.dsp.exec_cmd(browser))
hl.bind(mainMod .. " + D", hl.dsp.exec_cmd(file_manager))
hl.bind(mainMod .. " + Z", hl.dsp.exec_cmd(apps))
hl.bind(mainMod .. " + Q", hl.dsp.window.close())
hl.bind(mainMod .. " + W", hl.dsp.exec_cmd(notification_center))
hl.bind(mainMod .. " + R", hl.dsp.window.pseudo())
hl.bind(mainMod .. " + F", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + V", hl.dsp.exec_cmd(cliphist_show))
hl.bind(mainMod .. " + C", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
hl.bind(mainMod .. " + T", hl.dsp.workspace.toggle_special("magic"))
hl.bind(mainMod .. " + P", hl.dsp.exec_cmd(color_picker))
hl.bind(mainMod .. " + Escape", hl.dsp.exec_cmd(wleave))
hl.bind(mainMod .. " + SHIFT + T", hl.dsp.window.move({ workspace = "special:magic" }))
hl.bind(mainMod .. " + SHIFT + CTRL + S", hl.dsp.exec_cmd(screenshot))
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.exec_cmd(screenshot_to_clipboard))
hl.bind(mainMod .. " + SHIFT + W", hl.dsp.exec_cmd(start_webcam_window))
hl.bind(mainMod .. " + SHIFT + B", hl.dsp.exec_cmd(wallpaper_picker))

-- Mouse binds
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- Scroll/navigate workspaces
hl.bind(mainMod .. " + CTRL + right", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + CTRL + left",  hl.dsp.focus({ workspace = "e-1" }))

-- Volume and brightness
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd([[wpctl set-volume -l 1.5 @DEFAULT_AUDIO_SINK@ 5%+ && v=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ | awk '{print int($2 * 100)}') && notify-send -e -h string:x-canonical-private-synchronous:volume -h int:value:"$v" "Volume: ${v}%"]]), { repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd([[wpctl set-volume -l 1.5 @DEFAULT_AUDIO_SINK@ 5%- && v=$(wpctl get-volume @DEFAULT_AUDIO_SINK@ | awk '{print int($2 * 100)}') && notify-send -e -h string:x-canonical-private-synchronous:volume -h int:value:"$v" "Volume: ${v}%"]]), { repeating = true })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd([[wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle && notify-send -e -h string:x-canonical-private-synchronous:volume "Mute Toggled"]]))
hl.bind("XF86MonBrightnessUp",  hl.dsp.exec_cmd([[brightnessctl set 5%+ && b=$(brightnessctl -m | cut -d, -f4 | tr -d '%') && notify-send -e -h string:x-canonical-private-synchronous:brightness -h int:value:"$b" "Brightness: ${b}%"]]), { repeating = true })
hl.bind("XF86MonBrightnessDown",hl.dsp.exec_cmd([[brightnessctl set 5%- && b=$(brightnessctl -m | cut -d, -f4 | tr -d '%') && notify-send -e -h string:x-canonical-private-synchronous:brightness -h int:value:"$b" "Brightness: ${b}%"]]), { repeating = true })

-- Switch workspaces with mainMod + [0-9]
-- Move active window to a workspace with mainMod + SHIFT + [0-9]
for i = 1, 10 do
    local key = i % 10 -- 10 maps to key 0
    hl.bind(mainMod .. " + " .. key,         hl.dsp.focus({ workspace = i }))
    hl.bind(mainMod .. " + SHIFT + " .. key, hl.dsp.window.move({ workspace = i }))
end

hl.bind(mainMod .. " + ALT + l", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + ALT + h", hl.dsp.focus({ workspace = "e-1" }))

-- Move focus
hl.bind(mainMod .. " + CTRL + h", hl.dsp.focus({ direction = "left" }))
hl.bind(mainMod .. " + CTRL + l", hl.dsp.focus({ direction = "right" }))
hl.bind(mainMod .. " + CTRL + k", hl.dsp.focus({ direction = "up" }))
hl.bind(mainMod .. " + CTRL + j", hl.dsp.focus({ direction = "down" }))

-- Move window
hl.bind(mainMod .. " + SHIFT + h", hl.dsp.window.move({ direction = "left" }))
hl.bind(mainMod .. " + SHIFT + j", hl.dsp.window.move({ direction = "down" }))
hl.bind(mainMod .. " + SHIFT + k", hl.dsp.window.move({ direction = "up" }))
hl.bind(mainMod .. " + SHIFT + l", hl.dsp.window.move({ direction = "right" }))


--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------

hl.window_rule({
    name           = "suppress-maximize-events",
    match          = { class = ".*" },
    suppress_event = "maximize",
})

-- OBS Windows
hl.window_rule({
    name      = "obs-windowed-projector",
    match     = { title = "(Windowed Projector)(.*)" },
    float     = true,
    opacity   = 0.5,
    no_blur   = true,
    no_shadow = true,
    decorate  = true,
    no_dim    = true,
    xray      = true,
})

-- Calculator
hl.window_rule({
    name  = "calculator-float",
    match = { title = "(Calculator)(.*)" },
    float = true,
})


---------------------
---- LAYER RULES ----
---------------------

local blurred_layers = {
    "waybar",
    "wofi",
    "swaync-control-center",
    "hyprlock",
    "wleave",
}

for _, ns in ipairs(blurred_layers) do
    hl.layer_rule({
        name  = "blur-" .. ns,
        match = { namespace = ns },
        blur  = true,
    })
end


-------------------
---- AUTOSTART ----
-------------------

hl.on("hyprland.start", function()
    hl.exec_cmd("dbus-update-activation-environment --systemd WAYLAND_DISPLAY XDG_CURRENT_DESKTOP")
    hl.exec_cmd(authentication_agent)
    hl.exec_cmd(notification)
    hl.exec_cmd(idle)
    hl.exec_cmd(cliphist_watcher)
    hl.exec_cmd(wallpaper)
    hl.exec_cmd('gsettings set org.gnome.desktop.interface cursor-theme "Bibata-Modern-Classic"')
    hl.exec_cmd("gsettings set org.gnome.desktop.interface cursor-size 18")
    hl.exec_cmd('hyprctl setcursor "Bibata-Modern-Classic" 18')
    hl.exec_cmd(copy_assets_to_tmp .. " && " .. topbar)
end)
