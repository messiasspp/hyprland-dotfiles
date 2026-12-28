from kitty.fast_data_types import Screen
from kitty.tab_bar import DrawData, ExtraData, TabBarData, draw_title


def draw_tab(
    draw_data: DrawData,
    screen: Screen,
    tab: TabBarData,
    before: int,
    max_title_length: int,
    index: int,
    is_last: bool,
    extra_data: ExtraData,
) -> int:
    bg_tab = screen.cursor.bg
    fg_tab = screen.cursor.fg
    bg_transparent = 0

    screen.cursor.bg = bg_transparent
    screen.cursor.fg = bg_tab
    if index == 1:
        screen.draw(" ")
    screen.draw("")

    screen.cursor.bg = bg_tab
    screen.cursor.fg = fg_tab
    screen.cursor.bold = tab.is_active
    screen.draw(f" {index} ")
    draw_title(draw_data, screen, tab, index)
    screen.draw(" ")
    screen.cursor.bold = False

    screen.cursor.bg = bg_transparent
    screen.cursor.fg = bg_tab
    screen.draw("")
    if not is_last:
        screen.draw(" ")
    screen.cursor.bg = bg_tab
    screen.cursor.fg = fg_tab

    return screen.cursor.x
