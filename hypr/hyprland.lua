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

-- Dedicated scratchpad terminal
hl.workspace_rule({
    workspace        = "special:term",
    on_created_empty = "kitty --class scratchpad-term -o remember_window_size=no -o initial_window_width=115c -o initial_window_height=32c",
})


---------------------
---- MY PROGRAMS ----
---------------------

local terminal                = "kitty"
local file_manager            = "nautilus"
local browser                 = "google-chrome-stable"
local notification            = "swaync"
local notification_center     = "swaync-client -t -sw"
local apps                    = "wofi --show drun"
local topbar                  = "waybar"
local screenshot              = "$HOME/.config/hypr/scripts/screenshot.sh full"
local screenshot_to_clipboard = "$HOME/.config/hypr/scripts/screenshot.sh region"
local screenshot_annotate     = "$HOME/.config/hypr/scripts/screenshot.sh annotate"
local screenshot_ocr          = "$HOME/.config/hypr/scripts/screenshot.sh ocr"
local emoji_picker            = "$HOME/.config/hypr/scripts/emoji-picker.sh"
local record_region           = "$HOME/.config/hypr/scripts/record.sh region"
local record_full             = "$HOME/.config/hypr/scripts/record.sh full"
local record_gif              = "$HOME/.config/hypr/scripts/record.sh gif"
local idle                    = "hypridle"
local color_picker            = "hyprpicker -a --format=hex"
local cliphist_watcher        = "wl-paste --watch cliphist store"
local authentication_agent    = "systemctl --user start hyprpolkitagent"
local copy_assets_to_tmp      = "mkdir -p " .. assets_tmp_dir .. " && cp -r " .. assets_dir .. "/* " .. assets_tmp_dir
local start_webcam_window     = "ffplay -x 320 -y 240 /dev/video1"
local wallpaper               = "waypaper --backend hyprpaper --folder $HOME/hyprland-dotfiles/wallpapers --monitor All --random"
local wallpaper_picker        = "waypaper"
local cliphist_show           = "$HOME/.config/hypr/scripts/cliphist-wofi.sh"
local desktop_cava            = "$HOME/.config/hypr/scripts/desktop-cava.py"
local sticky_notes            = "$HOME/.config/hypr/scripts/sticky-notes.py"
local osd                     = "$HOME/.config/hypr/scripts/osd.py"
local nightlight              = "$HOME/.config/hypr/scripts/nightlight.sh"
local gamemode                = "$HOME/.config/hypr/scripts/gamemode.sh"
local theme_switcher          = "$HOME/.config/hypr/scripts/theme-switcher.sh"
local keybinds_help           = "$HOME/.config/hypr/scripts/keybinds.py"
local workspace_overview      = "$HOME/.config/hypr/scripts/workspace-overview.py"
local workspace_snap          = "$HOME/.config/hypr/scripts/workspace-snap.sh"
local wleave                  = "GDK_WAYLAND_DISABLE=ext_background_effect_manager_v1 wleave -b 3 -c 18 -r 18 -L 340 -R 340 -T 220 -B 220"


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
        rounding           = 8,
        rounding_power     = 2.0,
        active_opacity     = 0.95,
        inactive_opacity   = 0.88,
        fullscreen_opacity = 0.95,
        dim_inactive       = true,
        dim_strength     = 0.08,
        dim_special      = 0.35,
        shadow = {
            enabled        = true,
            range          = 20,
            render_power   = 3,
            color          = "rgba(00000077)",
            color_inactive = "rgba(00000033)",
            offset         = { 0, 2 },
        },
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
        key_press_enables_dpms  = true,
        mouse_move_enables_dpms = true,
    },
})

-- Curves and animations (tuned for 100Hz)
hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1},   {0.32, 1} } })
hl.curve("easeOutExpo",  { type = "bezier", points = { {0.16, 1},   {0.3, 1}  } })
hl.curve("quick",        { type = "bezier", points = { {0.15, 0},   {0.1, 1}  } })
hl.curve("almostLinear", { type = "bezier", points = { {0.5, 0.5},  {0.75, 1} } })
hl.curve("snappySpring", { type = "spring", mass = 1, stiffness = 280, damping = 26 })

hl.animation({ leaf = "windows",          enabled = true, speed = 4.5, spring = "snappySpring" })
hl.animation({ leaf = "windowsIn",        enabled = true, speed = 4.0, spring = "snappySpring",  style = "popin 85%" })
hl.animation({ leaf = "windowsOut",       enabled = true, speed = 2.5, bezier = "easeOutQuint",  style = "popin 85%" })
hl.animation({ leaf = "windowsMove",      enabled = true, speed = 4.0, spring = "snappySpring" })
hl.animation({ leaf = "border",           enabled = true, speed = 5.0, bezier = "easeOutQuint" })
hl.animation({ leaf = "fadeIn",           enabled = true, speed = 2.2, bezier = "almostLinear" })
hl.animation({ leaf = "fadeOut",          enabled = true, speed = 1.8, bezier = "almostLinear" })
hl.animation({ leaf = "fadeSwitch",       enabled = true, speed = 3.0, bezier = "quick" })
hl.animation({ leaf = "fadeShadow",       enabled = true, speed = 3.0, bezier = "quick" })
hl.animation({ leaf = "fadeDim",          enabled = true, speed = 3.0, bezier = "quick" })
hl.animation({ leaf = "layersIn",         enabled = true, speed = 3.5, bezier = "easeOutExpo",   style = "popin 90%" })
hl.animation({ leaf = "layersOut",        enabled = true, speed = 2.0, bezier = "easeOutQuint",  style = "fade" })
hl.animation({ leaf = "fadeLayersIn",     enabled = true, speed = 2.0, bezier = "almostLinear" })
hl.animation({ leaf = "fadeLayersOut",    enabled = true, speed = 1.5, bezier = "almostLinear" })
hl.animation({ leaf = "workspaces",       enabled = true, speed = 3.5, bezier = "easeOutExpo",   style = "slidefade 18%" })
hl.animation({ leaf = "specialWorkspace", enabled = true, speed = 3.8, bezier = "easeOutExpo",   style = "slidevert" })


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
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd(file_manager))
hl.bind(mainMod .. " + Z", hl.dsp.exec_cmd(apps))
hl.bind(mainMod .. " + Q", hl.dsp.window.close())
hl.bind(mainMod .. " + W", hl.dsp.exec_cmd(notification_center))
hl.bind(mainMod .. " + R", hl.dsp.window.pseudo())
hl.bind(mainMod .. " + F", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + V", hl.dsp.exec_cmd(cliphist_show))
hl.bind(mainMod .. " + C", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
hl.bind(mainMod .. " + SHIFT + C", hl.dsp.exec_cmd(desktop_cava .. " --toggle"))
hl.bind(mainMod .. " + T", hl.dsp.workspace.toggle_special("magic"))
hl.bind(mainMod .. " + grave", hl.dsp.workspace.toggle_special("term"))
hl.bind(mainMod .. " + M", hl.dsp.workspace.toggle_special("music"))
hl.bind(mainMod .. " + SHIFT + M", hl.dsp.window.move({ workspace = "special:music" }))
hl.bind(mainMod .. " + P", hl.dsp.exec_cmd(color_picker))
hl.bind(mainMod .. " + Escape", hl.dsp.exec_cmd(wleave))
hl.bind(mainMod .. " + slash", hl.dsp.exec_cmd(keybinds_help))
hl.bind(mainMod .. " + N", hl.dsp.exec_cmd(nightlight .. " toggle"))
hl.bind(mainMod .. " + SHIFT + N", hl.dsp.exec_cmd(theme_switcher .. " menu"))
hl.bind(mainMod .. " + ALT + N", hl.dsp.exec_cmd(theme_switcher .. " toggle-mode"))
hl.bind(mainMod .. " + O", hl.dsp.exec_cmd(sticky_notes .. " --toggle"))
hl.bind(mainMod .. " + F1", hl.dsp.exec_cmd(gamemode .. " toggle"))
hl.bind(mainMod .. " + Tab", hl.dsp.exec_cmd(workspace_overview))
hl.bind(mainMod .. " + SHIFT + T", hl.dsp.window.move({ workspace = "special:magic" }))
hl.bind(mainMod .. " + SHIFT + CTRL + S", hl.dsp.exec_cmd(screenshot))
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.exec_cmd(screenshot_to_clipboard))
hl.bind(mainMod .. " + SHIFT + A", hl.dsp.exec_cmd(screenshot_annotate))
hl.bind(mainMod .. " + SHIFT + O", hl.dsp.exec_cmd(screenshot_ocr))
hl.bind(mainMod .. " + period", hl.dsp.exec_cmd(emoji_picker))
hl.bind(mainMod .. " + SHIFT + R", hl.dsp.exec_cmd(record_region))
hl.bind(mainMod .. " + SHIFT + CTRL + R", hl.dsp.exec_cmd(record_full))
hl.bind(mainMod .. " + ALT + R", hl.dsp.exec_cmd(record_gif))
hl.bind(mainMod .. " + SHIFT + W", hl.dsp.exec_cmd(start_webcam_window))
hl.bind(mainMod .. " + SHIFT + B", hl.dsp.exec_cmd(wallpaper_picker))

-- Mouse binds
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- Scroll/navigate workspaces
hl.bind(mainMod .. " + CTRL + right", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + CTRL + left",  hl.dsp.focus({ workspace = "e-1" }))

-- Volume and brightness
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd(osd .. " volume-up"),       { repeating = true })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd(osd .. " volume-down"),     { repeating = true })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd(osd .. " volume-mute"))
hl.bind("XF86AudioMicMute",     hl.dsp.exec_cmd(osd .. " mic-mute"))
hl.bind("XF86MonBrightnessUp",  hl.dsp.exec_cmd(osd .. " brightness-up"),   { repeating = true })
hl.bind("XF86MonBrightnessDown",hl.dsp.exec_cmd(osd .. " brightness-down"), { repeating = true })
hl.bind("XF86AudioPlay",        hl.dsp.exec_cmd("playerctl play-pause"))
hl.bind("XF86AudioPause",       hl.dsp.exec_cmd("playerctl play-pause"))
hl.bind("XF86AudioNext",        hl.dsp.exec_cmd("playerctl next"))
hl.bind("XF86AudioPrev",        hl.dsp.exec_cmd("playerctl previous"))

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

-- Smart gaps: no gaps, borders, or rounding when only 1 tiled window is visible
hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
hl.workspace_rule({ workspace = "f[1]",   gaps_out = 0, gaps_in = 0 })
hl.window_rule({
    name        = "no-gaps-wtv1",
    match       = { float = false, workspace = "w[tv1]" },
    border_size = 0,
    rounding    = 0,
})
hl.window_rule({
    name        = "no-gaps-f1",
    match       = { float = false, workspace = "f[1]" },
    border_size = 0,
    rounding    = 0,
})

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

-- Utility dialogs and popups
local floating_utility_classes = {
    "waypaper",
    "org.pulseaudio.pavucontrol",
    "pavucontrol",
    "blueman-manager",
    "nm-connection-editor",
    "xdg-desktop-portal-gtk",
    "scratchpad-term",
    "com.gabm.satty",
}

for _, cls in ipairs(floating_utility_classes) do
    hl.window_rule({
        name   = "float-" .. cls,
        match  = { class = cls },
        float  = true,
        center = true,
    })
end


---------------------
---- LAYER RULES ----
---------------------

hl.layer_rule({
    name         = "blur-waybar",
    match        = { namespace = "waybar" },
    blur         = true,
    blur_popups  = true,
    ignore_alpha = 0.05,
})

hl.layer_rule({
    name  = "blur-hyprlock",
    match = { namespace = "hyprlock" },
    blur  = true,
})

local overlay_blurred_layers = {
    "wofi",
    "swaync-control-center",
    "swaync-notification-window",
    "wleave",
    "waybar-media-popup",
    "waybar-audio-popup",
    "waybar-system-popup",
    "waybar-wifi-popup",
    "waybar-bluetooth-popup",
    "waybar-weather-popup",
    "hypr-workspace-overview",
    "hypr-osd",
    "hypr-sticky-notes",
}

for _, ns in ipairs(overlay_blurred_layers) do
    hl.layer_rule({
        name         = "blur-" .. ns,
        match        = { namespace = ns },
        blur         = true,
        ignore_alpha = 0.05,
    })
end


-------------------
---- AUTOSTART ----
-------------------

hl.on("workspace.active", function()
    hl.exec_cmd("sleep 0.35 && " .. workspace_snap)
end)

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
    hl.exec_cmd(desktop_cava)
    hl.exec_cmd(sticky_notes)
    hl.exec_cmd(osd .. " --daemon")
end)
