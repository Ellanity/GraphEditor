import os
from functools import lru_cache
from pathlib import Path

import pygame


@lru_cache(maxsize=24)
def get_font(name, size):
    return pygame.font.Font(name, size)


@lru_cache(maxsize=1024)
def caption(name, size, text, color):
    return get_font(name, size).render(text, True, color)


def fitted_text(name, size, text, width):
    font = get_font(name, size)
    if font.size(text)[0] <= width:
        return text
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if font.size(text[:mid] + "...")[0] <= width:
            low = mid
        else:
            high = mid - 1
    return text[:low] + "..."


# Light
class Theme:
    def __init__(self):
        self.BG_COLOR = (255, 255, 255)
        self.AREA_COLOR = (255, 255, 255)
        self.AREA_COLOR_ACTIVE = (255, 255, 255)
        self.CIRCLE_COLOR = (0, 0, 0)
        self.CIRCLE_COLOR_ACTIVE = (0, 0, 0)
        self.EDGE_COLOR = (0, 0, 0)
        self.EDGE_COLOR_ACTIVE = (64, 64, 64)
        self.BUTTON_COLOR_AREA = (255, 255, 255)
        self.BUTTON_COLOR_TEXT = (0, 0, 0)
        self.GRID_COLOR = (255, 255, 255)
        # text
        self.ROUTE_COLOR = (0, 109, 93)
        self.FONT = "font/CONSOLA.TTF"
        fonts = Path(os.environ.get("WINDIR", "/")) / "Fonts"
        self.UI = str(fonts / "segoeui.ttf") if (fonts / "segoeui.ttf").exists() else self.FONT
        self.STRONG = str(fonts / "seguisb.ttf") if (fonts / "seguisb.ttf").exists() else self.UI
        self.PANEL = (255, 255, 255)
        self.MUTED = (75, 89, 108)
        self.LINE = (211, 219, 230)
        self.ACCENT = (165, 59, 13)
        self.TINT = (251, 235, 216)
        self.DANGER = (169, 46, 48)
        self.SHADOW = (229, 235, 244)


class BlueLightTheme(Theme):
    def __init__(self):
        super().__init__()

        self.BG_COLOR = (246, 248, 251)
        self.AREA_COLOR = (255, 255, 255)
        self.AREA_COLOR_ACTIVE = (211, 234, 255)
        self.CIRCLE_COLOR = (33, 52, 77)
        self.CIRCLE_COLOR_ACTIVE = (20, 94, 188)
        self.EDGE_COLOR = (111, 130, 152)
        self.EDGE_COLOR_ACTIVE = (20, 94, 188)
        self.BUTTON_COLOR_AREA = (237, 241, 247)
        self.BUTTON_COLOR_TEXT = (22, 36, 55)
        self.GRID_COLOR = (204, 213, 226)
        self.ROUTE_COLOR = (0, 111, 87)


class OrangeDarkTheme(Theme):
    def __init__(self):
        super().__init__()

        self.BG_COLOR = (15, 18, 24)
        self.AREA_COLOR = (23, 28, 36)
        self.AREA_COLOR_ACTIVE = (86, 58, 32)
        self.CIRCLE_COLOR = (216, 225, 238)
        self.CIRCLE_COLOR_ACTIVE = (255, 167, 90)
        self.ROUTE_COLOR = (98, 235, 192)
        self.EDGE_COLOR = (102, 118, 142)
        self.EDGE_COLOR_ACTIVE = (255, 167, 90)
        self.BUTTON_COLOR_AREA = (37, 44, 55)
        self.BUTTON_COLOR_TEXT = (232, 236, 245)
        self.GRID_COLOR = (46, 56, 70)
        self.PANEL = (24, 29, 38)
        self.MUTED = (159, 174, 194)
        self.LINE = (51, 60, 74)
        self.ACCENT = (255, 164, 83)
        self.TINT = (60, 43, 32)
        self.DANGER = (255, 147, 143)
        self.SHADOW = (10, 13, 18)


class GreenDarkTheme(Theme):
    def __init__(self):
        super().__init__()

        self.BG_COLOR = (20, 20, 20)
        self.AREA_COLOR = (20, 20, 20)
        self.AREA_COLOR_ACTIVE = (40, 40, 40)
        self.CIRCLE_COLOR = (102, 204, 0)
        self.CIRCLE_COLOR_ACTIVE = (0, 204, 102)
        self.EDGE_COLOR = (204, 255, 153)
        self.EDGE_COLOR_ACTIVE = (0, 204, 102)
        self.BUTTON_COLOR_AREA = (40, 40, 40)
        self.BUTTON_COLOR_TEXT = (102, 204, 0)
        self.GRID_COLOR = (40, 40, 40)


class RedDarkTheme(Theme):
    def __init__(self):
        super().__init__()

        self.BG_COLOR = (20, 20, 20)
        self.AREA_COLOR = (20, 20, 20)
        self.AREA_COLOR_ACTIVE = (40, 40, 40)
        self.CIRCLE_COLOR = (204, 0, 102)
        self.CIRCLE_COLOR_ACTIVE = (255, 0, 127)
        self.EDGE_COLOR = (255, 51, 153)
        self.EDGE_COLOR_ACTIVE = (255, 0, 127)
        self.BUTTON_COLOR_AREA = (40, 40, 40)
        self.BUTTON_COLOR_TEXT = (204, 0, 102)
        self.GRID_COLOR = (40, 40, 40)
