#!/usr/bin/env python3
"""Desktop Sticky Notes & Checklist floating on LAYER_BOTTOM (same layer as desktop-cava.py).

Stores tasks in ~/.local/share/hypr-notes/tasks.md and freeform notes in
~/.local/share/hypr-notes/pad.md. Live-reloads matugen colors.css.

Usage:
  sticky-notes.py           Start if not already running (safe for autostart)
  sticky-notes.py --toggle  Toggle visibility (close if running, else start)
"""

import ctypes
import os
import re
import signal
import sys
import traceback

PID_FILE = "/tmp/hypr-sticky-notes.pid"
LOG_FILE = "/tmp/hypr-sticky-notes.log"
NOTES_DIR = os.path.expanduser("~/.local/share/hypr-notes")
TASKS_FILE = os.path.join(NOTES_DIR, "tasks.md")
PAD_FILE = os.path.join(NOTES_DIR, "pad.md")

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
COLORS_CANDIDATES = [
    os.path.expanduser("~/.config/waybar/colors.css"),
    os.path.join(os.path.dirname(os.path.dirname(SCRIPT_DIR)), "waybar", "colors.css"),
]


def is_running() -> int | None:
    if not os.path.exists(PID_FILE):
        return None
    try:
        with open(PID_FILE, "r", encoding="utf-8") as f:
            pid = int(f.read().strip())
        if pid != os.getpid():
            os.kill(pid, 0)
            return pid
    except (ValueError, ProcessLookupError, PermissionError, OSError):
        pass
    return None


def write_pid() -> None:
    try:
        with open(PID_FILE, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
    except OSError:
        pass


def cleanup_pid(*_args) -> None:
    try:
        if os.path.exists(PID_FILE):
            with open(PID_FILE, "r", encoding="utf-8") as f:
                if f.read().strip() == str(os.getpid()):
                    os.remove(PID_FILE)
    except OSError:
        pass


def parse_tasks(text: str) -> list[dict]:
    """Parse Markdown checklist lines (`- [ ] ...` / `- [x] ...`)."""
    tasks: list[dict] = []
    for line in text.splitlines():
        m = re.match(r"^\s*[-*]\s+\[([ xX])\]\s+(.*)$", line)
        if m:
            done = m.group(1).lower() == "x"
            content = m.group(2).strip()
            if content:
                tasks.append({"text": content, "done": done})
    return tasks


def serialize_tasks(tasks: list[dict]) -> str:
    """Serialize task dicts back to Markdown checklist format."""
    if not tasks:
        return ""
    lines = [f"- [{'x' if t['done'] else ' '}] {t['text']}" for t in tasks]
    return "\n".join(lines) + "\n"


def load_tasks() -> list[dict]:
    try:
        with open(TASKS_FILE, "r", encoding="utf-8") as f:
            return parse_tasks(f.read())
    except OSError:
        return []


def save_tasks(tasks: list[dict]) -> None:
    try:
        os.makedirs(NOTES_DIR, exist_ok=True)
        with open(TASKS_FILE, "w", encoding="utf-8") as f:
            f.write(serialize_tasks(tasks))
    except OSError:
        pass


def load_pad() -> str:
    try:
        with open(PAD_FILE, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def save_pad(text: str) -> None:
    try:
        os.makedirs(NOTES_DIR, exist_ok=True)
        with open(PAD_FILE, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass


def get_colors_path() -> str:
    return next((p for p in COLORS_CANDIDATES if os.path.exists(p)), COLORS_CANDIDATES[-1])


def build_css(colors_path: str) -> str:
    return f"""
@import url("file://{colors_path}");

window {{
    background: transparent;
}}

#notes-card {{
    background-image: linear-gradient(155deg, rgba(255, 255, 255, 0.22) 0%, alpha(@background, 0.54) 38%, alpha(@background, 0.66) 100%);
    border: 1px solid rgba(255, 255, 255, 0.30);
    border-top-color: rgba(255, 255, 255, 0.56);
    border-bottom-color: rgba(255, 255, 255, 0.16);
    border-radius: 22px;
    padding: 14px 16px;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.42), inset 0 -1px 1px rgba(255, 255, 255, 0.12);
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
}}

#notes-title {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
}}

button.tab-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 700;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.44) 100%);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-top-color: rgba(255, 255, 255, 0.40);
    border-radius: 999px;
    padding: 3px 10px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.26);
    transition: all 160ms ease;
}}

button.tab-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.28) 0%, alpha(@primary, 0.26) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.tab-active {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.30) 0%, alpha(@primary, 0.32) 100%);
    border-color: rgba(255, 255, 255, 0.52);
    color: @on_surface;
}}

button.tab-active label {{
    color: @on_surface;
}}

button.close-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @on_surface_variant;
    background-image: none;
    background-color: transparent;
    border: none;
    border-radius: 999px;
    padding: 0px 4px;
    min-width: 24px;
    min-height: 24px;
}}

button.close-btn:hover {{
    background-color: alpha(@error, 0.25);
    color: @error;
}}

#task-row {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.42) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-top-color: rgba(255, 255, 255, 0.36);
    border-radius: 12px;
    padding: 5px 10px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.24);
}}

#task-row.done {{
    background-image: none;
    background-color: alpha(@surface_container, 0.26);
    border-color: rgba(255, 255, 255, 0.12);
    box-shadow: none;
}}

button.task-check {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    color: @primary;
    background-image: none;
    background-color: transparent;
    border: none;
    padding: 0px 4px 0px 0px;
    min-width: 20px;
}}

#task-text {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface;
}}

#task-text.done {{
    color: @on_surface_variant;
}}

button.del-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface_variant;
    background-image: none;
    background-color: transparent;
    border: none;
    border-radius: 999px;
    padding: 0px 4px;
    min-width: 18px;
    min-height: 18px;
}}

button.del-btn:hover {{
    background-color: alpha(@error, 0.25);
    color: @error;
}}

#empty-label {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface_variant;
    padding: 14px 4px;
}}

entry {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.16) 0%, alpha(@background, 0.48) 100%);
    border: 1px solid rgba(255, 255, 255, 0.26);
    border-top-color: rgba(255, 255, 255, 0.46);
    border-radius: 999px;
    padding: 4px 12px;
    min-height: 28px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.28);
}}

entry:focus {{
    border-color: rgba(255, 255, 255, 0.58);
}}

button.add-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 13px;
    font-weight: 700;
    color: @on_surface;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.28) 0%, alpha(@primary, 0.34) 100%);
    border: 1px solid rgba(255, 255, 255, 0.46);
    border-radius: 999px;
    padding: 2px 11px;
    min-height: 28px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.38);
    transition: all 160ms ease;
}}

button.add-btn:hover {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.38) 0%, alpha(@primary, 0.48) 100%);
    border-color: rgba(255, 255, 255, 0.66);
}}

button.clear-btn {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 10px;
    font-weight: 600;
    color: @on_surface_variant;
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.14) 0%, alpha(@surface_container, 0.42) 100%);
    border: 1px solid rgba(255, 255, 255, 0.20);
    border-radius: 999px;
    padding: 3px 10px;
    transition: all 160ms ease;
}}

button.clear-btn:hover {{
    background-image: none;
    background-color: alpha(@error, 0.25);
    border-color: alpha(@error, 0.6);
    color: @error;
}}

textview,
textview text {{
    font-family: "JetBrainsMono Nerd Font", "JetBrains Mono", sans-serif;
    font-size: 11px;
    color: @on_surface;
    background-color: transparent;
}}

#pad-frame {{
    background-image: linear-gradient(160deg, rgba(255, 255, 255, 0.12) 0%, alpha(@background, 0.40) 100%);
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 14px;
    padding: 8px 10px;
    box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.24);
}}

scrolledwindow scrollbar slider {{
    background-color: alpha(@primary, 0.45);
    border-radius: 4px;
    min-width: 4px;
}}

scrolledwindow scrollbar trough {{
    background-color: transparent;
}}
"""


def main() -> None:
    toggle_mode = "--toggle" in sys.argv[1:]
    existing_pid = is_running()
    if existing_pid is not None:
        if toggle_mode:
            try:
                os.kill(existing_pid, signal.SIGTERM)
            except OSError:
                pass
        sys.exit(0)

    # gtk-layer-shell must be preloaded before libwayland-client (via Gtk/gi)
    ctypes.CDLL("libgtk-layer-shell.so")

    import gi

    gi.require_version("Gdk", "3.0")
    gi.require_version("Gtk", "3.0")
    gi.require_version("GtkLayerShell", "0.1")
    from gi.repository import Gdk, GLib, Gtk, GtkLayerShell, Pango

    write_pid()

    provider = Gtk.CssProvider()
    colors_state = {"path": "", "mtime": -1.0}

    def reload_css_if_needed() -> bool:
        path = get_colors_path()
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            mtime = 0.0
        if path != colors_state["path"] or mtime != colors_state["mtime"]:
            try:
                provider.load_from_data(build_css(path).encode("utf-8"))
                colors_state["path"] = path
                colors_state["mtime"] = mtime
            except Exception:
                pass
        return True

    reload_css_if_needed()
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(),
        provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )

    win = Gtk.Window()
    win.set_decorated(False)
    win.set_app_paintable(True)
    visual = win.get_screen().get_rgba_visual()
    if visual:
        win.set_visual(visual)

    GtkLayerShell.init_for_window(win)
    GtkLayerShell.set_layer(win, GtkLayerShell.Layer.BOTTOM)
    GtkLayerShell.set_namespace(win, "hypr-sticky-notes")
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.TOP, True)
    GtkLayerShell.set_anchor(win, GtkLayerShell.Edge.RIGHT, True)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.TOP, 44)
    GtkLayerShell.set_margin(win, GtkLayerShell.Edge.RIGHT, 20)
    GtkLayerShell.set_keyboard_mode(win, GtkLayerShell.KeyboardMode.ON_DEMAND)

    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    card.set_name("notes-card")
    card.set_size_request(310, -1)
    win.add(card)

    # Header
    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_lbl = Gtk.Label(label="󱞁  Notes")
    title_lbl.set_name("notes-title")
    title_lbl.set_xalign(0)

    tab_tasks_btn = Gtk.Button(label="Tasks")
    tab_tasks_btn.get_style_context().add_class("tab-btn")
    tab_tasks_btn.get_style_context().add_class("tab-active")

    tab_pad_btn = Gtk.Button(label="Pad")
    tab_pad_btn.get_style_context().add_class("tab-btn")

    close_btn = Gtk.Button(label="󰅖")
    close_btn.get_style_context().add_class("close-btn")
    close_btn.set_tooltip_text("Hide Sticky Notes (SUPER + O)")

    header.pack_start(title_lbl, True, True, 0)
    header.pack_start(tab_tasks_btn, False, False, 0)
    header.pack_start(tab_pad_btn, False, False, 0)
    header.pack_end(close_btn, False, False, 0)
    card.pack_start(header, False, False, 0)

    # Tasks view
    tasks_view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    tasks_scroller = Gtk.ScrolledWindow()
    tasks_scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    tasks_scroller.set_overlay_scrolling(False)
    tasks_scroller.set_propagate_natural_height(True)
    tasks_scroller.set_max_content_height(240)
    tasks_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
    tasks_list.set_margin_end(4)
    tasks_scroller.add(tasks_list)
    tasks_view.pack_start(tasks_scroller, True, True, 0)

    clear_done_btn = Gtk.Button(label="Clear done")
    clear_done_btn.get_style_context().add_class("clear-btn")
    clear_done_btn.set_halign(Gtk.Align.END)
    clear_done_btn.set_no_show_all(True)
    tasks_view.pack_start(clear_done_btn, False, False, 0)

    add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    task_entry = Gtk.Entry()
    task_entry.set_placeholder_text("Add a task...")
    add_btn = Gtk.Button(label="+")
    add_btn.get_style_context().add_class("add-btn")
    add_row.pack_start(task_entry, True, True, 0)
    add_row.pack_end(add_btn, False, False, 0)
    tasks_view.pack_start(add_row, False, False, 0)

    # Pad view
    pad_view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    pad_view.set_no_show_all(True)
    pad_frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    pad_frame.set_name("pad-frame")
    pad_scroller = Gtk.ScrolledWindow()
    pad_scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    pad_scroller.set_overlay_scrolling(False)
    pad_scroller.set_min_content_height(200)
    pad_scroller.set_max_content_height(260)
    pad_tv = Gtk.TextView()
    pad_tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
    pad_tv.set_accepts_tab(False)
    pad_buf = pad_tv.get_buffer()
    pad_buf.set_text(load_pad())
    pad_scroller.add(pad_tv)
    pad_frame.pack_start(pad_scroller, True, True, 0)
    pad_view.pack_start(pad_frame, True, True, 0)
    pad_frame.show_all()

    card.pack_start(tasks_view, True, True, 0)
    card.pack_start(pad_view, True, True, 0)

    state: dict = {
        "tasks": load_tasks(),
        "pad_save_timer": None,
        "tab": "tasks",
    }

    def flush_pad() -> None:
        if state["pad_save_timer"] is not None:
            GLib.source_remove(state["pad_save_timer"])
            state["pad_save_timer"] = None
        start, end = pad_buf.get_bounds()
        save_pad(pad_buf.get_text(start, end, True))

    def schedule_pad_save(*_args) -> None:
        if state["pad_save_timer"] is not None:
            GLib.source_remove(state["pad_save_timer"])

        def _save() -> bool:
            state["pad_save_timer"] = None
            start, end = pad_buf.get_bounds()
            save_pad(pad_buf.get_text(start, end, True))
            return False

        state["pad_save_timer"] = GLib.timeout_add(400, _save)

    def render_tasks() -> None:
        for child in tasks_list.get_children():
            tasks_list.remove(child)

        tasks = state["tasks"]
        if not tasks:
            empty = Gtk.Label(label="No tasks yet — add one below")
            empty.set_name("empty-label")
            tasks_list.pack_start(empty, False, False, 0)
            clear_done_btn.hide()
        else:
            done_count = 0
            for idx, item in enumerate(tasks):
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                row.set_name("task-row")
                if item["done"]:
                    done_count += 1
                    row.get_style_context().add_class("done")

                chk = Gtk.Button(label="󰄲" if item["done"] else "󰄱")
                chk.get_style_context().add_class("task-check")
                chk.set_valign(Gtk.Align.START)

                lbl = Gtk.Label()
                lbl.set_name("task-text")
                lbl.set_xalign(0)
                lbl.set_line_wrap(True)
                lbl.set_line_wrap_mode(Pango.WrapMode.WORD_CHAR)
                lbl.set_max_width_chars(28)
                escaped = GLib.markup_escape_text(item["text"])
                if item["done"]:
                    lbl.get_style_context().add_class("done")
                    lbl.set_markup(f"<s>{escaped}</s>")
                else:
                    lbl.set_text(item["text"])

                del_btn = Gtk.Button(label="󰅖")
                del_btn.get_style_context().add_class("del-btn")
                del_btn.set_valign(Gtk.Align.START)

                def _toggle(_b, i=idx):
                    state["tasks"][i]["done"] = not state["tasks"][i]["done"]
                    save_tasks(state["tasks"])
                    render_tasks()

                def _delete(_b, i=idx):
                    state["tasks"].pop(i)
                    save_tasks(state["tasks"])
                    render_tasks()

                chk.connect("clicked", _toggle)
                del_btn.connect("clicked", _delete)

                row.pack_start(chk, False, False, 0)
                row.pack_start(lbl, True, True, 0)
                row.pack_end(del_btn, False, False, 0)
                tasks_list.pack_start(row, False, False, 0)

            if done_count > 0:
                clear_done_btn.set_label(f"Clear done ({done_count})")
                clear_done_btn.show()
            else:
                clear_done_btn.hide()

        tasks_list.show_all()

    def add_task(*_args) -> None:
        text = task_entry.get_text().strip()
        if not text:
            return
        state["tasks"].append({"text": text, "done": False})
        task_entry.set_text("")
        save_tasks(state["tasks"])
        render_tasks()

    def clear_done(*_args) -> None:
        state["tasks"] = [t for t in state["tasks"] if not t["done"]]
        save_tasks(state["tasks"])
        render_tasks()

    def set_tab(name: str) -> None:
        state["tab"] = name
        t_ctx = tab_tasks_btn.get_style_context()
        p_ctx = tab_pad_btn.get_style_context()
        if name == "tasks":
            t_ctx.add_class("tab-active")
            p_ctx.remove_class("tab-active")
            pad_view.hide()
            tasks_view.show()
        else:
            p_ctx.add_class("tab-active")
            t_ctx.remove_class("tab-active")
            tasks_view.hide()
            pad_view.show()
            pad_tv.grab_focus()

    def on_quit(*_args) -> None:
        flush_pad()
        cleanup_pid()
        Gtk.main_quit()

    signal.signal(signal.SIGTERM, on_quit)
    signal.signal(signal.SIGINT, on_quit)

    tab_tasks_btn.connect("clicked", lambda _b: set_tab("tasks"))
    tab_pad_btn.connect("clicked", lambda _b: set_tab("pad"))
    task_entry.connect("activate", add_task)
    add_btn.connect("clicked", add_task)
    clear_done_btn.connect("clicked", clear_done)
    pad_buf.connect("changed", schedule_pad_save)
    close_btn.connect("clicked", on_quit)
    win.connect("destroy", on_quit)

    win.show_all()
    render_tasks()
    GLib.timeout_add(2000, reload_css_if_needed)
    Gtk.main()
    flush_pad()
    cleanup_pid()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        with open(LOG_FILE, "a", encoding="utf-8") as log:
            traceback.print_exc(file=log)
        raise
