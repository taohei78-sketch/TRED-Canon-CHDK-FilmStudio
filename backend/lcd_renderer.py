"""
1:1 Pixel-Exact CHDK Camera LCD Renderer for TRED Desktop Preview.
Draws using the EXACT coordinates, EXACT CHDK 16-color palette, EXACT 8x16 ASCII spacing,
and EXACT 12x12 baked Chinese bitmap glyphs from camera_themes.py & cn_font_baker.py.
Supports both 480x240 (16:9 widescreen) and 360x240 (4:3 standard) preview modes so what
the user sees in TRED matches the real Canon camera LCD 100%.
"""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

from .cn_font_baker import rasterize_glyph_runs
from .lua_generator import FILM_PRESETS_METADATA, UI_CN_STRINGS, sanitize_brand_label

# Exact CHDK standard symbolic color palette (matches Canon OSD 257..275)
CHDK_PALETTE: Dict[str, Tuple[int, int, int]] = {
    "C_BLACK":        (8, 8, 10),
    "C_WHITE":        (246, 246, 246),
    "C_RED":          (218, 44, 38),
    "C_RED_DARK":     (140, 24, 24),
    "C_RED_LIGHT":    (246, 128, 114),
    "C_GREEN":        (42, 178, 86),
    "C_GREEN_DARK":   (24, 104, 52),
    "C_GREEN_LIGHT":  (124, 224, 148),
    "C_BLUE":         (48, 124, 228),
    "C_BLUE_DARK":    (24, 62, 132),
    "C_BLUE_LIGHT":   (110, 196, 255),
    "C_GREY":         (128, 130, 136),
    "C_GREY_DARK":    (46, 48, 54),
    "C_GREY_LIGHT":   (194, 196, 202),
    "C_YELLOW":       (242, 194, 44),
    "C_YELLOW_DARK":  (158, 114, 22),
    "C_YELLOW_LIGHT": (254, 232, 138),
    "C_MAGENTA":      (226, 72, 192),
}


@lru_cache(maxsize=4)
def _load_mono_font(px: int) -> ImageFont.FreeTypeFont:
    for p in (
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\lucon.ttf",
    ):
        try:
            return ImageFont.truetype(p, px)
        except OSError:
            continue
    return ImageFont.load_default()


@lru_cache(maxsize=512)
def _cached_cn_runs(ch: str) -> Tuple[Tuple[int, int, int], ...]:
    return tuple(rasterize_glyph_runs(ch, size=12))


def _pad(s: str, n: int) -> str:
    if len(s) > n:
        return s[:n]
    return s.ljust(n)


class _ChdkCanvas:
    """Thin 1:1 mirror of CHDK Lua drawing primitives on a Pillow RGB image."""

    def __init__(self, w: int, h: int, use_cn: bool) -> None:
        self.w = w
        self.h = h
        self.wide = w >= 420
        self.use_cn = use_cn
        self.img = Image.new("RGB", (w, h), CHDK_PALETTE["C_BLACK"])
        self.dr = ImageDraw.Draw(self.img)
        self._f1 = _load_mono_font(13)
        self._f2 = _load_mono_font(25)

    def _c(self, col: str | Tuple[int, int, int]) -> Tuple[int, int, int]:
        return CHDK_PALETTE[col] if isinstance(col, str) else col

    def box(self, x1: int, y1: int, x2: int, y2: int, col: str | Tuple[int, int, int]) -> None:
        c = self._c(col)
        xa, xb = (x1, x2) if x1 <= x2 else (x2, x1)
        ya, yb = (y1, y2) if y1 <= y2 else (y2, y1)
        self.dr.rectangle([int(xa), int(ya), int(xb), int(yb)], fill=c)

    def rect(self, x1: int, y1: int, x2: int, y2: int, col: str | Tuple[int, int, int], thick: int = 1) -> None:
        c = self._c(col)
        self.dr.rectangle([int(x1), int(y1), int(x2), int(y2)], outline=c, width=thick)

    def line(self, x1: int, y1: int, x2: int, y2: int, col: str | Tuple[int, int, int]) -> None:
        self.dr.line([(int(x1), int(y1)), (int(x2), int(y2))], fill=self._c(col))

    def ellipse_filled(self, cx: int, cy: int, rx: int, ry: int, col: str | Tuple[int, int, int]) -> None:
        c = self._c(col)
        self.dr.ellipse([int(cx - rx), int(cy - ry), int(cx + rx), int(cy + ry)], fill=c)

    def ellipse(self, cx: int, cy: int, rx: int, ry: int, col: str | Tuple[int, int, int]) -> None:
        c = self._c(col)
        self.dr.ellipse([int(cx - rx), int(cy - ry), int(cx + rx), int(cy + ry)], outline=c)

    def corners(self, x1: int, y1: int, x2: int, y2: int, ln: int, col: str) -> None:
        self.line(x1, y1, x1 + ln, y1, col)
        self.line(x1, y1, x1, y1 + ln, col)
        self.line(x2 - ln, y1, x2, y1, col)
        self.line(x2, y1, x2, y1 + ln, col)
        self.line(x1, y2, x1 + ln, y2, col)
        self.line(x1, y2 - ln, x1, y2, col)
        self.line(x2 - ln, y2, x2, y2, col)
        self.line(x2, y2 - ln, x2, y2, col)

    def string(
        self,
        x: int,
        y: int,
        text: str,
        fg: str | Tuple[int, int, int],
        bg: str | Tuple[int, int, int],
        sx: int = 1,
        sy: int = 1,
    ) -> None:
        cw = 8 * sx
        ch = 16 * sy
        fg_c = self._c(fg)
        bg_c = self._c(bg)
        if text:
            self.dr.rectangle([int(x), int(y), int(x + len(text) * cw - 1), int(y + ch - 1)], fill=bg_c)
        font = self._f2 if sx >= 2 else self._f1
        cx = int(x)
        for ch_c in text:
            if ch_c != " ":
                self.dr.text((cx + (1 if sx >= 2 else 0), int(y) + (3 if sx >= 2 else 1)), ch_c, fill=fg_c, font=font)
            cx += cw

    def txt(self, x: int, y: int, cn_str: str, en_fallback: str, fg: str, bg: str) -> None:
        if self.use_cn and cn_str:
            cx = int(x)
            fg_c = self._c(fg)
            for ch in cn_str:
                if ord(ch) > 127:
                    for row, rx1, rx2 in _cached_cn_runs(ch):
                        self.dr.line([(cx + rx1, int(y) + row), (cx + rx2, int(y) + row)], fill=fg_c)
                    cx += 13
                else:
                    self.string(cx, int(y) - 2, ch, fg, bg, 1, 1)
                    cx += 8
        else:
            self.string(int(x), int(y) - 2, en_fallback, fg, bg, 1, 1)


def _swatch_names(film: dict) -> List[str]:
    raw = film["sw_lua"].strip("{} ")
    return [tok.strip() for tok in raw.split(",")]


def _render_cream_diary(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    sw = _swatch_names(film)
    CR_BG, CR_CARD, CR_LINE, CR_INK, CR_SUB, CR_PINK = (
        "C_WHITE", "C_YELLOW_LIGHT", "C_GREY_LIGHT", "C_BLACK", "C_GREY_DARK", "C_RED_LIGHT"
    )
    cv.box(0, 0, W - 1, H - 1, CR_BG)
    cv.box(0, 0, W - 1, 34, CR_CARD)
    cv.line(0, 34, W - 1, 34, "C_YELLOW")
    cv.ellipse_filled(18, 17, 6, 6, CR_PINK)
    cv.string(30, 9, _pad(brand_short, 6), CR_INK, CR_CARD, 1, 1)
    cv.txt(84, 11, UI_CN_STRINGS["T_LAB_DIARY"], "DIARY", CR_SUB, CR_CARD)

    wbx = (W - 166) if WIDE else (W - 144)
    if wb_tint == 0:
        cv.box(wbx, 7, wbx + 78, 27, "C_WHITE")
        cv.rect(wbx, 7, wbx + 78, 27, "C_GREEN", 1)
        cv.txt(wbx + 8, 11, UI_CN_STRINGS["T_WB_FLASH"], "FLASH", "C_GREEN_DARK", "C_WHITE")
    else:
        cv.box(wbx, 7, wbx + 78, 27, CR_PINK)
        cv.txt(wbx + 8, 11, UI_CN_STRINGS["T_WB_TINT"], "TINT", "C_WHITE", CR_PINK)
    cv.string(W - 60, 9, f"{idx + 1:02d}/{len(FILM_PRESETS_METADATA):02d}", CR_INK, CR_CARD, 1, 1)

    cv.box(0, H - 28, W - 1, H - 1, CR_CARD)
    cv.line(0, H - 28, W - 1, H - 28, "C_YELLOW")
    cv.txt(14, H - 20, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", CR_SUB, CR_CARD)

    # Polaroid Card (exact coordinates!)
    px = 24 if WIDE else 14
    py = 50
    cv.box(px + 5, py + 5, px + 109, py + 123, "C_GREY_LIGHT")
    cv.box(px, py, px + 104, py + 118, "C_WHITE")
    cv.rect(px, py, px + 104, py + 118, "C_GREY", 1)
    cv.box(px + 8, py + 8, px + 96, py + 86, film["body"])
    cv.box(px + 8, py + 58, px + 96, py + 86, film["shade"])
    cv.ellipse_filled(px + 76, py + 26, 10, 10, film["hi"])
    cv.string(px + 22, py + 28, film["code"], film["txt"], film["body"], 2, 2)
    cv.string(px + 12, py + 95, _pad(film["name"], 10), CR_INK, "C_WHITE", 1, 1)

    # Right Info Panel
    ix = 156 if WIDE else 136
    ix2 = W - 16
    cv.txt(ix, 46, film["cn_name"], film["name"], CR_INK, CR_BG)
    cv.string(ix, 72, _pad(film["name"], 10), CR_INK, CR_BG, 2, 2)
    cv.box(ix, 108, ix + 84, 111, CR_PINK)
    cv.box(ix + 84, 109, ix2 - 4, 110, CR_LINE)
    cv.txt(ix, 118, film["tag"], film["en_tag"] if WIDE else film["en_stag"], CR_SUB, CR_BG)
    cv.string(ix, 142, f"ISO {_pad(film['iso'], 3)}  EV {_pad(film['ev'], 4)}", CR_INK, CR_BG, 1, 1)

    sx = ix + 10
    for c in sw:
        cv.ellipse_filled(sx, 174, 9, 9, c)
        cv.ellipse(sx, 174, 9, 9, "C_GREY")
        sx += 26

    dot_y = 198
    n = len(FILM_PRESETS_METADATA)
    start_x = (W - n * 18) // 2
    for i in range(n):
        dx = start_x + i * 18
        if i == idx:
            cv.box(dx - 4, dot_y - 3, dx + 8, dot_y + 3, CR_PINK)
        else:
            cv.box(dx, dot_y - 2, dx + 4, dot_y + 2, "C_GREY_LIGHT")


def _render_analog35(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    sw = _swatch_names(film)
    acc = film["accent_lua"]
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    # Top & Bottom Sprockets
    cv.box(0, 0, W - 1, 11, "C_GREY_DARK")
    cv.box(0, H - 12, W - 1, H - 1, "C_GREY_DARK")
    cv.line(0, 11, W - 1, 11, "C_GREY")
    cv.line(0, H - 12, W - 1, H - 12, "C_GREY")
    for x in range(0, W, 24):
        hx1, hx2 = max(2, x), min(W - 3, x + 11)
        if hx2 > hx1:
            cv.box(hx1, 3, hx2, 8, "C_BLACK")
            cv.line(hx1, 2, hx2, 2, "C_GREY")
            cv.box(hx1, H - 9, hx2, H - 4, "C_BLACK")
            cv.line(hx1, H - 10, hx2, H - 10, "C_GREY")

    # Header
    cv.box(12, 20, 18, 26, acc)
    cv.string(26, 16, _pad(brand_short, 6), "C_WHITE", "C_BLACK", 1, 1)
    if WIDE:
        cv.string(78, 16, "//", acc, "C_BLACK", 1, 1)
        cv.txt(98, 18, UI_CN_STRINGS["T_LAB_35"], "35MM LAB", "C_GREY_LIGHT", "C_BLACK")
        if wb_tint == 0:
            cv.rect(210, 15, 326, 33, "C_GREEN_LIGHT", 1)
            cv.txt(222, 18, UI_CN_STRINGS["T_WB_FLASH"], "WB:FLASH OK", "C_GREEN_LIGHT", "C_BLACK")
        else:
            cv.rect(210, 15, 326, 33, "C_YELLOW", 1)
            cv.txt(222, 18, UI_CN_STRINGS["T_WB_TINT"], "WB:FILM TINT", "C_YELLOW", "C_BLACK")
        cv.rect(336, 15, 390, 33, "C_GREY", 1)
        cv.string(343, 17, _pad(film["ev"], 5), "C_WHITE", "C_BLACK", 1, 1)
        cv.box(398, 15, W - 14, 33, "C_GREY_DARK")
        cv.rect(398, 15, W - 14, 33, acc, 1)
        cv.string(412, 17, f"{idx + 1:02d}/{len(FILM_PRESETS_METADATA):02d}", "C_WHITE", "C_GREY_DARK", 1, 1)
    else:
        col = "C_GREEN_LIGHT" if wb_tint == 0 else "C_YELLOW"
        cv.rect(136, 15, 248, 33, col, 1)
        cv.txt(148, 18, UI_CN_STRINGS["T_WB_FLASH"] if wb_tint == 0 else UI_CN_STRINGS["T_WB_TINT"], "FLASH" if wb_tint == 0 else "TINT", col, "C_BLACK")
        cv.box(W - 68, 15, W - 12, 33, "C_GREY_DARK")
        cv.rect(W - 68, 15, W - 12, 33, acc, 1)
        cv.string(W - 60, 17, f"{idx + 1:02d}/{len(FILM_PRESETS_METADATA):02d}", "C_WHITE", "C_GREY_DARK", 1, 1)

    cv.box(12, 37, W - 13, 38, "C_GREY_DARK")
    cv.box(12, 37, 136, 38, acc)

    # Hero 35mm Canister
    x, y, tl, bx1, bx2 = (54, 53, 24, 18, 184) if WIDE else (20, 53, 18, 12, 122)
    cv.box(x + 62, y + 16, x + 66, y + 92, "C_GREY_DARK")
    tx1, tx2 = x + 67, x + 67 + tl
    cv.box(tx1, y + 24, tx2, y + 84, "C_YELLOW_DARK")
    cv.line(tx1, y + 24, tx2, y + 24, "C_YELLOW")
    cv.box(tx2 - 8, y + 24, tx2, y + 36, "C_BLACK")
    cv.line(tx2 - 8, y + 36, tx2, y + 36, "C_YELLOW")
    sx = tx1 + 4
    while sx + 5 < tx2 - 4:
        cv.box(sx, y + 27, sx + 4, y + 31, "C_BLACK")
        cv.box(sx, y + 77, sx + 4, y + 81, "C_BLACK")
        sx += 10
    cv.box(x + 22, y, x + 42, y + 8, "C_GREY_LIGHT")
    cv.box(x, y + 8, x + 64, y + 15, "C_GREY")
    cv.line(x + 1, y + 8, x + 63, y + 8, "C_WHITE")
    cv.box(x + 3, y + 16, x + 61, y + 94, film["body"])
    cv.box(x + 7, y + 17, x + 12, y + 93, film["hi"])
    cv.box(x + 50, y + 17, x + 61, y + 93, film["shade"])
    cv.box(x + 3, y + 72, x + 61, y + 88, "C_BLACK")
    cv.string(x + 16, y + 73, "35MM", acc, "C_BLACK", 1, 1)
    cv.string(x + 17, y + 30, film["code"], film["txt"], film["body"], 2, 2)
    cv.box(x, y + 95, x + 64, y + 102, "C_GREY")
    cv.corners(bx1, 46, bx2, 178, 10, acc)
    cv.txt(bx1 + 14, 160, film["cn_name"], "35MM // " + _pad(film["iso"], 3), "C_GREY_LIGHT", "C_BLACK")

    # Right Spec Card
    cx1, cy1, cx2, cy2 = (196, 46, W - 14, 178) if WIDE else (132, 46, W - 12, 178)
    cv.rect(cx1, cy1, cx2, cy2, "C_GREY_DARK", 1)
    cv.box(cx1, cy1, cx1 + 3, cy2, acc)
    cv.string(cx1 + 12, cy1 + 6, _pad(film["name"], 10), "C_WHITE", "C_BLACK", 2, 2)
    if WIDE:
        cv.box(cx2 - 58, cy1 + 10, cx2 - 10, cy1 + 32, "C_GREY_DARK")
        cv.rect(cx2 - 58, cy1 + 10, cx2 - 10, cy1 + 32, acc, 1)
        cv.string(cx2 - 46, cy1 + 14, _pad(film["iso"], 3), "C_WHITE", "C_GREY_DARK", 1, 1)
    cv.box(cx1 + 12, cy1 + 40, cx2 - 10, cy1 + 41, acc)
    cv.txt(cx1 + 14, cy1 + 48, film["tag"], film["en_tag"] if WIDE else film["en_stag"], acc, "C_BLACK")

    m = film["meters"]
    def meter(mx: int, my: int, lbl: str, val: int, sw_w: int, step: int) -> None:
        cv.string(mx, my, lbl, "C_GREY_LIGHT", "C_BLACK", 1, 1)
        bx = mx + 32
        for i in range(1, 6):
            cv.box(bx, my + 3, bx + sw_w, my + 11, acc if i <= val else "C_GREY_DARK")
            bx += step

    if WIDE:
        meter(cx1 + 14, cy1 + 72, "CON", m["con"], 11, 15)
        meter(cx1 + 140, cy1 + 72, "SHP", m["shp"], 11, 15)
        meter(cx1 + 14, cy1 + 92, "SAT", m["sat"], 11, 15)
        meter(cx1 + 140, cy1 + 92, "WRM", m["wrm"], 11, 15)
        cv.string(cx1 + 14, cy1 + 112, "DNA", "C_GREY_LIGHT", "C_BLACK", 1, 1)
        px = cx1 + 48
        for c in sw:
            cv.box(px, cy1 + 114, px + 44, cy1 + 124, c)
            cv.rect(px, cy1 + 114, px + 44, cy1 + 124, "C_GREY", 1)
            px += 50
    else:
        meter(cx1 + 10, cy1 + 72, "CON", m["con"], 7, 11)
        meter(cx1 + 110, cy1 + 72, "SHP", m["shp"], 7, 11)
        meter(cx1 + 10, cy1 + 92, "SAT", m["sat"], 7, 11)
        meter(cx1 + 110, cy1 + 92, "WRM", m["wrm"], 7, 11)

    # Timeline & Footer
    x1, x2, count, gap = 14, W - 15, len(FILM_PRESETS_METADATA), 4
    seg_w = (x2 - x1 - gap * (count - 1)) // count
    for i in range(count):
        sx1 = x1 + i * (seg_w + gap)
        sx2 = sx1 + seg_w
        if i == idx:
            cv.box(sx1, 185, sx2, 201, acc)
            cv.string(sx1 + (seg_w - 16) // 2, 186, f"{i + 1:02d}", film["txt"], acc, 1, 1)
        else:
            cv.box(sx1, 190, sx2, 198, "C_GREY_DARK")
            cv.line(sx1, 190, sx2, 190, "C_GREY")
    cv.txt(16, 208, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL   DISP:WB   SET:LOAD&SHOOT   MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")


def _render_leica_m(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    n = len(FILM_PRESETS_METADATA)
    sw = _swatch_names(film)
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    cv.ellipse_filled(24, 22, 9, 9, "C_RED")
    cv.ellipse(24, 22, 9, 9, "C_RED_LIGHT")
    cv.string(42, 14, _pad(brand_short, 6) + " M-OS", "C_WHITE", "C_BLACK", 1, 1)
    cv.txt(W - 154, 16, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "WB:TINT" if wb_tint == 1 else "WB:AUTO", "C_YELLOW" if wb_tint == 1 else "C_GREY_LIGHT", "C_BLACK")
    cv.string(W - 72, 14, f"{idx + 1:02d} / {n:02d}", "C_WHITE", "C_BLACK", 1, 1)
    cv.line(14, 38, W - 15, 38, "C_GREY_DARK")
    cv.box(14, 37, 88, 38, "C_RED")

    lx = 22
    cv.txt(lx, 54, film["cn_name"], "ISO " + _pad(film["iso"], 3), "C_GREY_LIGHT", "C_BLACK")
    cv.string(lx, 78, _pad(film["name"], 10), "C_WHITE", "C_BLACK", 2, 2)
    rw = 250 if WIDE else 190
    cv.box(lx, 116, lx + rw, 117, "C_GREY_DARK")
    cv.box(lx, 116, lx + 80, 117, "C_RED")
    cv.txt(lx, 126, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_GREY_LIGHT", "C_BLACK")
    stat_line = (
        f"EV {_pad(film['ev'], 4)}  CON {film['con']:+d}  SHP {film['shp']:+d}  SAT {film['sat']:+d}"
        if WIDE
        else f"EV {_pad(film['ev'], 4)}  C{film['con']:+d} S{film['shp']:+d} A{film['sat']:+d}"
    )
    cv.string(lx, 148, stat_line, "C_WHITE", "C_BLACK", 1, 1)
    dx = lx + 8
    for c in sw:
        cv.ellipse_filled(dx, 180, 7, 7, c)
        cv.ellipse(dx, 180, 7, 7, "C_GREY")
        dx += 22
    cv.string(lx + 104, 172, _pad(film["base_lbl"], 14), "C_GREY", "C_BLACK", 1, 1)

    # Right Ruler
    rx1 = (W - 144) if WIDE else (W - 110)
    rx2 = W - 14
    prev_f = FILM_PRESETS_METADATA[(idx - 1) % n]
    next_f = FILM_PRESETS_METADATA[(idx + 1) % n]
    cv.line(rx1, 48, rx1, 194, "C_GREY_DARK")
    for ty in range(54, 189, 12):
        cv.line(rx1 + 1, ty, rx1 + (9 if 110 <= ty <= 132 else 5), ty, "C_GREY")
    wlen = 10 if WIDE else 8
    cv.string(rx1 + 16, 60, _pad(prev_f["name"], wlen), "C_GREY", "C_BLACK", 1, 1)
    cv.box(rx1 + 10, 104, rx2, 138, "C_GREY_DARK")
    cv.rect(rx1 + 10, 104, rx2, 138, "C_RED", 1)
    cv.box(rx1 + 10, 104, rx1 + 13, 138, "C_RED")
    cv.string(rx1 + 18, 113, _pad(film["name"], wlen), "C_WHITE", "C_GREY_DARK", 1, 1)
    cv.string(rx1 + 16, 162, _pad(next_f["name"], wlen), "C_GREY", "C_BLACK", 1, 1)
    cv.box(rx1 - 2, 118, rx1 + 7, 123, "C_RED")

    cv.line(14, 206, W - 15, 206, "C_GREY_DARK")
    cv.txt(16, 214, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:SELECT  DISP:WB  SET:LOAD&SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")


def _render_fuji_dial(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    acc = film["accent_lua"]
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    cv.box(0, 0, W - 1, 32, "C_GREY_DARK")
    cv.line(0, 32, W - 1, 32, "C_GREY")
    cv.string(12, 8, _pad(brand_short, 6) + " //", "C_WHITE", "C_GREY_DARK", 1, 1)
    cv.txt(84, 10, UI_CN_STRINGS["T_LAB_FUJI"], "FILM DIAL", "C_WHITE", "C_GREY_DARK")
    cv.txt(W - 84, 10, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "WB:TINT" if wb_tint == 1 else "WB:AUTO", "C_YELLOW" if wb_tint == 1 else "C_GREEN_LIGHT", "C_GREY_DARK")
    cv.box(0, H - 26, W - 1, H - 1, "C_GREY_DARK")
    cv.line(0, H - 26, W - 1, H - 26, "C_GREY")
    cv.txt(12, H - 19, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:TURN  DISP:WB  SET:LOAD&SHOOT  MENU:EXIT", "C_WHITE", "C_GREY_DARK")

    cx = 98 if WIDE else 78
    cy = 122
    rx, ry = (66, 60) if WIDE else (54, 50)
    cv.ellipse_filled(cx, cy, rx, ry, "C_GREY_DARK")
    cv.ellipse(cx, cy, rx, ry, "C_GREY_LIGHT")
    cv.ellipse_filled(cx, cy, rx - 10, ry - 9, "C_BLACK")
    cv.ellipse(cx, cy, rx - 10, ry - 9, acc)
    ticks = [
        (0, -(ry - 4)), (rx * 7 // 10, -(ry * 7 // 10)),
        (rx - 4, 0), (rx * 7 // 10, ry * 7 // 10),
        (0, ry - 4), (-(rx * 7 // 10), ry * 7 // 10),
        (-(rx - 4), 0), (-(rx * 7 // 10), -(ry * 7 // 10)),
    ]
    for i, (dx, dy) in enumerate(ticks):
        cv.box(cx + dx - 2, cy + dy - 2, cx + dx + 2, cy + dy + 2, "C_WHITE" if (i + idx) % 2 == 0 else "C_GREY")
    cv.box(cx - 5, cy - ry - 7, cx + 5, cy - ry - 4, "C_RED")
    cv.box(cx - 3, cy - ry - 3, cx + 3, cy - ry - 1, "C_RED")
    cv.string(cx - 16, cy - 20, film["code"], acc, "C_BLACK", 2, 2)
    cv.string(cx - 24, cy + 16, "ISO" + _pad(film["iso"], 3), "C_GREY_LIGHT", "C_BLACK", 1, 1)

    x1, x2 = (188 if WIDE else 146), W - 12
    w_box = x2 - x1
    b_txt = "C_BLACK" if acc in ("C_YELLOW", "C_YELLOW_LIGHT", "C_GREEN_LIGHT", "C_WHITE", "C_GREY_LIGHT", "C_BLUE_LIGHT", "C_RED_LIGHT") else "C_WHITE"
    cv.box(x1, 44, x2, 82, acc)
    cv.string(x1 + 10, 48, _pad(film["name"], 10), b_txt, acc, 2, 2)
    if WIDE:
        cv.string(x2 - 48, 56, f"{idx + 1:02d}/{len(FILM_PRESETS_METADATA):02d}", b_txt, acc, 1, 1)
    cv.box(x1, 84, x2, 104, "C_GREY_DARK")
    cv.txt(x1 + 8, 88, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_WHITE", "C_GREY_DARK")
    col_w = w_box // 3
    cells = [
        ("BASE", _pad(film["base_s"], 6)),
        ("EV", _pad(film["ev"], 6)),
        ("WB", "FILM  " if wb_tint == 1 else "FLASH "),
        ("CON", f"{film['con']:+d}"),
        ("SHP", f"{film['shp']:+d}"),
        ("SAT", f"{film['sat']:+d}"),
    ]
    for i, (k, v) in enumerate(cells):
        r, c = (0 if i < 3 else 1), i % 3
        tx1, ty1 = x1 + c * col_w, 109 + r * 42
        cv.rect(tx1, ty1, tx1 + col_w - 3, ty1 + 38, "C_GREY_DARK", 1)
        cv.string(tx1 + 6, ty1 + 3, k, "C_GREY", "C_BLACK", 1, 1)
        cv.string(tx1 + 6, ty1 + 19, v, "C_WHITE", "C_BLACK", 1, 1)


def _render_gb_pocket(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    GB_BG, GB_MID, GB_DARK, GB_INK = "C_GREEN_LIGHT", "C_GREEN", "C_GREEN_DARK", "C_BLACK"
    cv.box(0, 0, W - 1, H - 1, GB_BG)
    cv.rect(4, 4, W - 5, H - 5, GB_INK, 2)
    cv.rect(9, 9, W - 10, H - 10, GB_DARK, 1)
    cv.box(12, 12, W - 13, 34, GB_INK)
    cv.string(18, 15, "POCKET 98 // " + _pad(brand_short, 6), GB_BG, GB_INK, 1, 1)
    cv.string(W - 64, 15, f"{idx + 1:02d}/{len(FILM_PRESETS_METADATA):02d}", GB_BG, GB_INK, 1, 1)
    cv.box(12, H - 34, W - 13, H - 13, GB_DARK)
    cv.txt(16, H - 29, UI_CN_STRINGS["T_HINT_BAR"], "(A)SET:PLAY  (B)MENU:EXIT  (SEL)DISP:WB", GB_BG, GB_DARK)

    cx = 24 if WIDE else 18
    cy = 58
    cv.box(cx, cy, cx + 68, cy + 82, GB_INK)
    cv.box(cx + 3, cy + 3, cx + 65, cy + 79, GB_MID)
    for ry in range(cy + 7, cy + 18, 4):
        cv.box(cx + 8, ry, cx + 60, ry + 1, GB_DARK)
    cv.box(cx + 8, cy + 24, cx + 60, cy + 66, GB_INK)
    cv.box(cx + 11, cy + 27, cx + 57, cy + 63, GB_BG)
    cv.string(cx + 18, cy + 30, film["code"], GB_INK, GB_BG, 2, 2)
    cv.box(cx + 28, cy + 71, cx + 40, cy + 76, GB_DARK)

    tx = 112 if WIDE else 98
    cv.rect(tx - 6, 46, W - 18, 146, GB_INK, 2)
    cv.string(tx + 4, 52, ">" + _pad(film["name"], 10), GB_INK, GB_BG, 2, 2)
    cv.box(tx + 2, 88, W - 26, 90, GB_DARK)
    cv.txt(tx + 4, 96, film["tag"], film["en_tag"] if WIDE else film["en_stag"], GB_DARK, GB_BG)
    cv.txt(tx + 4, 122, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "WB:TINT" if wb_tint == 1 else "WB:FLASH", GB_INK, GB_BG)
    cv.string(tx + 96, 120, "EV:" + _pad(film["ev"], 4), GB_INK, GB_BG, 1, 1)

    cv.string(20, 162, "ROLL", GB_INK, GB_BG, 1, 1)
    n = len(FILM_PRESETS_METADATA)
    step = (W - 84) // n
    for i in range(n):
        bx1 = 62 + i * step
        bx2 = bx1 + step - 5
        cv.rect(bx1, 162, bx2, 178, GB_INK, 1)
        cv.box(bx1 + 2, 164, bx2 - 2, 176, GB_INK if i == idx else GB_MID)


def _render_cyber_hud(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    n = len(FILM_PRESETS_METADATA)
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    cv.line(0, 32, W - 1, 32, "C_GREY_DARK")
    cv.box(12, 10, 18, 22, "C_RED")
    cv.string(26, 8, _pad(brand_short, 6) + " // COLOR RADAR", "C_WHITE", "C_BLACK", 1, 1)
    cv.string(W - 108, 8, f"SLOT [{idx + 1:02d}/{n:02d}]", "C_WHITE", "C_BLACK", 1, 1)
    cv.line(0, H - 30, W - 1, H - 30, "C_GREY_DARK")
    cv.txt(12, H - 22, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")

    rx1, ry1 = 12, 42
    rx2, ry2 = (190 if WIDE else 148), 192
    cx, cy = (rx1 + rx2) // 2, (ry1 + ry2) // 2
    rad_x, rad_y = (rx2 - rx1) // 2 - 14, (ry2 - ry1) // 2 - 18
    cv.rect(rx1, ry1, rx2, ry2, "C_GREY_DARK", 1)
    cv.corners(rx1, ry1, rx2, ry2, 8, "C_YELLOW")
    cv.line(rx1 + 8, cy, rx2 - 8, cy, "C_GREY_DARK")
    cv.line(cx, ry1 + 14, cx, ry2 - 14, "C_GREY_DARK")
    cv.ellipse(cx, cy, rad_x, rad_y, "C_GREY_DARK")
    cv.ellipse(cx, cy, rad_x // 2, rad_y // 2, "C_GREY_DARK")
    cv.string(cx - 16, ry1 + 2, "VIVID", "C_GREY_LIGHT", "C_BLACK", 1, 1)
    cv.string(cx - 16, ry2 - 15, "MUTED", "C_GREY_LIGHT", "C_BLACK", 1, 1)
    cv.string(rx1 + 4, cy - 8, "C", "C_GREY_LIGHT", "C_BLACK", 1, 1)
    cv.string(rx2 - 12, cy - 8, "W", "C_YELLOW", "C_BLACK", 1, 1)

    m = film["meters"]
    px = cx + ((m["wrm"] - 3) * (rad_x - 8)) // 2
    py = cy - ((m["sat"] - 3) * (rad_y - 8)) // 2
    cv.ellipse_filled(px, py, 6, 6, "C_RED")
    cv.ellipse(px, py, 10, 10, "C_YELLOW")
    cv.box(px - 1, py - 1, px + 1, py + 1, "C_WHITE")

    tx1, tx2 = (200 if WIDE else 156), W - 12
    cv.rect(tx1, 42, tx2, 192, "C_GREY_DARK", 1)
    cv.corners(tx1, 42, tx2, 192, 8, "C_RED")
    y = 48
    for off in range(-2, 3):
        i = (idx + off) % n
        f = FILM_PRESETS_METADATA[i]
        if off == 0:
            cv.box(tx1 + 4, y - 1, tx2 - 4, y + 17, "C_GREY_DARK")
            cv.rect(tx1 + 4, y - 1, tx2 - 4, y + 17, "C_YELLOW", 1)
            tail = ("ISO" + _pad(f["iso"], 3)) if WIDE else f["code"]
            cv.string(tx1 + 8, y, f">>{i + 1:02d} {_pad(f['name'], 10)} {tail}", "C_WHITE", "C_GREY_DARK", 1, 1)
        else:
            cv.string(tx1 + 8, y, f"  {i + 1:02d} {_pad(f['name'], 10)}", "C_GREY", "C_BLACK", 1, 1)
        y += 21
    cv.line(tx1 + 6, 155, tx2 - 6, 155, "C_GREY_DARK")
    cv.txt(tx1 + 8, 160, film["tag"] if WIDE else film["cn_name"], film["en_tag"] if WIDE else film["en_stag"], "C_WHITE", "C_BLACK")
    cv.string(tx1 + 8, 175, f"EV:{_pad(film['ev'], 4)} MC:{film['mc']:02d} WB:{'TINT' if wb_tint == 1 else 'AUTO'}", "C_YELLOW", "C_BLACK", 1, 1)


def _draw_canister_3d(cv: _ChdkCanvas, cx: int, top_y: int, cw: int, ch: int, film: dict, tier: int) -> None:
    x1 = cx - cw // 2
    x2 = x1 + cw - 1
    sp_w = (cw * 3) // 10
    sp_h = 6 if tier == 2 else 4
    cap_h = 6 if tier == 2 else 4
    by1 = top_y + sp_h + cap_h
    by2 = top_y + ch - cap_h

    # Top 3D metallic spool spindle
    sx1, sx2 = cx - sp_w // 2, cx + sp_w // 2
    cv.box(sx1, top_y, sx2, top_y + sp_h, "C_GREY")
    cv.box(sx1 + 2, top_y, sx1 + 4, top_y + sp_h, "C_WHITE")
    cv.box(sx2 - 3, top_y, sx2, top_y + sp_h, "C_GREY_DARK")
    cv.line(sx1, top_y, sx2, top_y, "C_GREY_LIGHT")

    # Top metallic crimped end-cap
    cy1 = top_y + sp_h
    cv.box(x1 - 1, cy1, x2 + 1, by1 - 1, "C_GREY")
    cv.line(x1, cy1, x2, cy1, "C_WHITE")
    cv.box(x1 + cw // 6, cy1 + 1, x1 + cw // 4 + 2, by1 - 2, "C_WHITE")
    cv.box(x2 - cw // 5, cy1 + 1, x2 + 1, by1 - 1, "C_GREY_DARK")
    cv.line(x1, by1 - 1, x2, by1 - 1, "C_BLACK")

    # Cylindrical 3D-shaded canister body (matches camera_themes.py vivid primary colors)
    b_col = film["body"]
    cv.box(x1, by1, x2, by2, b_col)
    cv.box(x1, by1, x1 + 2, by2, film["shade"])
    hx1 = x1 + 4
    hx2 = hx1 + (3 if tier == 2 else 2)
    cv.box(hx1, by1, hx2, by2, film["body"] if tier == 0 else film["hi"])
    if tier == 2:
        cv.line(hx1 + 1, by1 + 1, hx1 + 1, by2 - 1, "C_WHITE")
    cv.box(x2 - cw // 6, by1, x2, by2, film["shade"])
    cv.box(x2 - 2, by1, x2, by2, "C_BLACK")

    # Brand stripe & detailed label graphics
    bh = by2 - by1
    s1y = by1 + bh // 5
    s2y = by2 - bh // 4
    cv.box(x1 + 2, by1 + 2, x2 - 3, s1y, film["band"])
    if tier >= 1:
        cv.line(x1 + 2, s1y + 1, x2 - 3, s1y + 1, film["hi"])
        cv.box(x1 + 2, s2y, x2 - 3, by2 - 2, film["band"])

    if tier == 2:
        lbl = film["lbl"]
        cv.string(cx - (len(lbl) * 8) // 2, s1y + 4, lbl, film["txt"], b_col, 1, 1)
        iso = film["iso"]
        cv.string(cx - (len(iso) * 8) // 2, s1y + 22, iso, film["txt"], b_col, 1, 1)
        cv.line(x1 + 4, s2y + 3, x2 - 6, s2y + 3, "C_WHITE")
    elif tier == 1:
        iso = film["iso"]
        cv.string(cx - (len(iso) * 8) // 2, by1 + bh // 2 - 7, iso, film["txt"], b_col, 1, 1)

    # Bottom metallic crimped end-cap
    cv.box(x1 - 1, by2 + 1, x2 + 1, by2 + cap_h, "C_GREY")
    cv.line(x1, by2 + 1, x2, by2 + 1, "C_GREY_LIGHT")
    cv.box(x2 - cw // 5, by2 + 1, x2 + 1, by2 + cap_h, "C_GREY_DARK")
    cv.line(x1, by2 + cap_h, x2, by2 + cap_h, "C_BLACK")

    if tier == 2:
        cv.box(x1 + 4, by2 + cap_h + 2, x2 - 4, by2 + cap_h + 3, "C_GREY_DARK")


def _render_tred_cinema(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    n = len(FILM_PRESETS_METADATA)
    mx = W // 2
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    # Top status bar
    cv.box(10, 5, 16, 13, "C_RED")
    cv.box(17, 5, 20, 13, "C_YELLOW")
    cv.string(26, 2, _pad(brand_short, 4), "C_WHITE", "C_BLACK", 1, 1)
    cv.txt(64, 4, UI_CN_STRINGS["T_LAB_ROLL"], "FILM", "C_GREY_LIGHT", "C_BLACK")
    wb_txt = UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"]
    wb_col = "C_YELLOW" if wb_tint == 1 else "C_GREEN_LIGHT"
    if WIDE:
        cv.ellipse_filled(W - 216, 9, 3, 3, film["accent_lua"])
        cv.string(W - 208, 2, _pad(film["name"], 10), "C_GREY_LIGHT", "C_BLACK", 1, 1)
        cv.txt(W - 118, 4, wb_txt, "TINT" if wb_tint == 1 else "AUTO", wb_col, "C_BLACK")
        cv.string(W - 58, 2, "36/36", "C_GREY_LIGHT", "C_BLACK", 1, 1)
    else:
        cv.txt(W - 114, 4, wb_txt, "TINT" if wb_tint == 1 else "AUTO", wb_col, "C_BLACK")
        cv.string(W - 52, 2, "36/36", "C_GREY_LIGHT", "C_BLACK", 1, 1)
    cv.line(0, 19, W - 1, 19, "C_GREY_DARK")

    # Category tabs (default ALL active)
    tabs = [
        (0, UI_CN_STRINGS["T_CAT_ALL"], "ALL"),
        (1, UI_CN_STRINGS["T_CAT_COLOR"], "COLOR"),
        (2, UI_CN_STRINGS["T_CAT_SLIDE"], "SLIDE"),
        (3, UI_CN_STRINGS["T_CAT_BW"], "B&W"),
        (4, UI_CN_STRINGS["T_CAT_CINE"], "CINE"),
    ]
    step = 64 if WIDE else 56
    sx = (W - step * 5) // 2
    for i, (_cid, cn_l, en_l) in enumerate(tabs):
        tx = sx + i * step
        active = (i == 0)
        cv.txt(tx + 14, 23, cn_l, en_l, "C_WHITE" if active else "C_GREY", "C_BLACK")
        if active:
            cv.box(tx + 12, 36, tx + 42, 37, "C_YELLOW")

    # 5-canister 3D CoverFlow Carousel
    if WIDE and n >= 5:
        _draw_canister_3d(cv, mx - 166, 66, 26, 48, FILM_PRESETS_METADATA[(idx - 2) % n], 0)
        _draw_canister_3d(cv, mx + 166, 66, 26, 48, FILM_PRESETS_METADATA[(idx + 2) % n], 0)
    side_dx = 96 if WIDE else 84
    _draw_canister_3d(cv, mx - side_dx, 56, 40, 62, FILM_PRESETS_METADATA[(idx - 1) % n], 1)
    _draw_canister_3d(cv, mx + side_dx, 56, 40, 62, FILM_PRESETS_METADATA[(idx + 1) % n], 1)
    _draw_canister_3d(cv, mx, 42, 58, 82, film, 2)

    # Pagination dots
    dstep = 12
    dsx = mx - (n * dstep) // 2
    for i in range(n):
        x = dsx + i * dstep
        if i == idx:
            cv.box(x - 3, 129, x + 7, 131, "C_WHITE")
        else:
            cv.box(x, 129, x + 3, 131, "C_GREY_DARK")

    # Centered Hero Film Name + Tagline
    nm = film["name"]
    cv.string(mx - len(nm) * 8, 135, nm, "C_WHITE", "C_BLACK", 2, 2)
    tag_w = 156 if cv.use_cn else len(film["en_stag"]) * 8
    cv.txt(mx - tag_w // 2, 170, film["tag"], film["en_stag"], "C_GREY_LIGHT", "C_BLACK")

    # Centered 3 Spec Pills
    sy = 189
    bx = mx - (136 if WIDE else 124)
    cv.txt(bx, sy + 2, UI_CN_STRINGS["T_SPEC_ISO"], "ISO", "C_GREY", "C_BLACK")
    cv.rect(bx + 28, sy - 1, bx + 64, sy + 16, "C_GREY", 1)
    cv.string(bx + 34, sy, _pad(film["iso"], 3), "C_WHITE", "C_BLACK", 1, 1)

    px = bx + 78
    cv.txt(px, sy + 2, UI_CN_STRINGS["T_SPEC_PROC"], "PRC", "C_GREY", "C_BLACK")
    cv.rect(px + 28, sy - 1, px + 76, sy + 16, "C_GREY", 1)
    cv.string(px + 34, sy, _pad(film["proc"], 5), "C_WHITE", "C_BLACK", 1, 1)

    ex = px + 90
    cv.txt(ex, sy + 2, UI_CN_STRINGS["T_SPEC_EXP"], "EXP", "C_GREY", "C_BLACK")
    cv.box(ex + 28, sy - 1, ex + 58, sy + 16, "C_YELLOW_DARK")
    cv.rect(ex + 28, sy - 1, ex + 58, sy + 16, "C_YELLOW", 1)
    cv.string(ex + 35, sy, "36", "C_WHITE", "C_YELLOW_DARK", 1, 1)

    # Bottom footer
    cv.line(12, 214, W - 13, 214, "C_GREY_DARK")
    cv.txt(62 if WIDE else 6, 221, UI_CN_STRINGS["T_HINT_TRED"], "<>:FILM  ^v:CAT  DISP:WB  SET:SHOOT  MENU:OUT", "C_GREY_LIGHT", "C_BLACK")


def _render_hassel_tlr(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    sw = _swatch_names(film)
    n = len(FILM_PRESETS_METADATA)
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    # Top chrome strip
    cv.line(0, 24, W - 1, 24, "C_GREY_DARK")
    cv.line(0, 25, W - 1, 25, "C_GREY")
    cv.box(12, 6, 17, 18, "C_WHITE")
    cv.string(24, 4, _pad(brand_short, 6), "C_WHITE", "C_BLACK", 1, 1)
    cv.txt(80, 6, UI_CN_STRINGS["T_LAB_TLR"], "500C/M", "C_GREY_LIGHT", "C_BLACK")
    wbx = (W - 156) if WIDE else (W - 134)
    wb_c = "C_YELLOW" if wb_tint == 1 else "C_GREEN"
    cv.txt(wbx, 6, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "TINT" if wb_tint == 1 else "AUTO", wb_c, "C_BLACK")
    cv.string(W - 54, 4, f"{idx + 1:02d}/{n:02d}", "C_WHITE", "C_BLACK", 1, 1)
    cv.line(0, H - 26, W - 1, H - 26, "C_GREY_DARK")
    cv.txt(12, H - 19, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")

    # Left 1:1 Ground Glass Focusing Screen
    gx, gy, gs = (18 if WIDE else 10), 38, (152 if WIDE else 128)
    cx, cy, pr = gx + gs // 2, gy + gs // 2, 22
    cv.box(gx - 4, gy - 4, gx + gs + 4, gy + gs + 4, "C_GREY_DARK")
    cv.rect(gx - 4, gy - 4, gx + gs + 4, gy + gs + 4, "C_GREY_LIGHT", 1)
    cv.line(gx - 3, gy - 3, gx + gs + 3, gy - 3, "C_WHITE")
    cv.box(gx, gy, gx + gs, gy + gs, "C_BLACK")
    for frac in (1, 2):
        cv.line(gx + (gs * frac) // 3, gy + 2, gx + (gs * frac) // 3, gy + gs - 2, "C_GREY_DARK")
        cv.line(gx + 2, gy + (gs * frac) // 3, gx + gs - 2, gy + (gs * frac) // 3, "C_GREY_DARK")
    cv.line(cx - 38, cy, cx - pr - 3, cy, "C_GREY")
    cv.line(cx + pr + 3, cy, cx + 38, cy, "C_GREY")
    cv.line(cx, cy - 34, cx, cy - pr - 3, "C_GREY")
    cv.line(cx, cy + pr + 3, cx, cy + 34, "C_GREY")
    cv.ellipse(cx, cy, pr + 6, pr + 6, "C_GREY_DARK")
    cv.ellipse(cx, cy, pr, pr, "C_GREY_LIGHT")
    cv.box(cx - 12, cy - 12, cx + 12, cy - 2, film["body"])
    cv.box(cx - 6, cy - 10, cx + 6, cy - 4, film["hi"])
    cv.box(cx - 12, cy + 2, cx + 12, cy + 12, film["body"])
    cv.box(cx - 6, cy + 4, cx + 6, cy + 10, film["shade"])
    cv.line(cx - pr + 2, cy, cx + pr - 2, cy, "C_WHITE")
    cv.corners(gx + 6, gy + 6, gx + gs - 6, gy + gs - 6, 8, "C_GREY")
    cv.string(gx + 10, gy + 8, "6x6", "C_GREY_LIGHT", "C_BLACK", 1, 1)
    cv.string(gx + gs - 26, gy + 8, film["code"], film["accent_lua"], "C_BLACK", 1, 1)
    cv.line(gx + 14, gy + gs - 14, gx + gs - 14, gy + gs - 14, "C_GREY_DARK")
    ev_n = int(film.get("ev_num", 0))
    ev_i = 2 if ev_n < -30 else (3 if ev_n < 0 else (6 if ev_n > 30 else (5 if ev_n > 0 else 4)))
    ex = gx + 16 + (ev_i * (gs - 36)) // 7
    cv.box(ex - 3, gy + gs - 18, ex + 3, gy + gs - 10, "C_YELLOW")
    cv.string(gx + 10, gy + gs - 22, "-", "C_GREY", "C_BLACK", 1, 1)
    cv.string(gx + gs - 18, gy + gs - 22, "+", "C_GREY", "C_BLACK", 1, 1)

    # Right Brushed Chrome A12 Film Back
    bx, bx2, by1, by2 = (188 if WIDE else 154), W - 10, 34, 198
    cv.box(bx, by1, bx2, by2, "C_GREY_DARK")
    cv.rect(bx, by1, bx2, by2, "C_GREY_LIGHT", 1)
    cv.line(bx + 1, by1 + 1, bx2 - 1, by1 + 1, "C_WHITE")
    cv.line(bx + 1, by1 + 2, bx2 - 1, by1 + 2, "C_GREY")
    for sx, sy in ((bx + 8, by1 + 8), (bx2 - 8, by1 + 8), (bx + 8, by2 - 8), (bx2 - 8, by2 - 8)):
        cv.ellipse_filled(sx, sy, 2, 2, "C_GREY_LIGHT")
    cv.box(bx + 10, by1 + 22, bx2 - 10, by1 + 108, "C_BLACK")
    cv.rect(bx + 10, by1 + 22, bx2 - 10, by1 + 108, "C_GREY", 1)
    cv.string(bx + 18, by1 + 4, "A12 MAGAZINE", "C_GREY_LIGHT", "C_GREY_DARK", 1, 1)
    cv.ellipse_filled(bx2 - 20, by1 + 11, 4, 4, "C_RED")
    cv.ellipse(bx2 - 20, by1 + 11, 5, 5, "C_GREY_LIGHT")

    mx1, my1, mx2, my2 = bx + 14, by1 + 26, bx2 - 14, by1 + 104
    cv.box(mx1, my1, mx2, my1 + 6, film["body"])
    cv.box(mx1, my1 + 6, mx2, my1 + 8, film["accent_lua"])
    cv.string(mx1 + 6, my1 + 14, _pad(film["name"], 13 if WIDE else 9), "C_WHITE", "C_BLACK", 2, 2)
    cv.txt(mx1 + 6, my1 + 52, film["cn_name"], film["base_lbl"], "C_YELLOW", "C_BLACK")
    cv.string(mx1 + 6, my1 + 64, f"ISO {_pad(film['iso'], 3)}  {_pad(film['proc'], 5)}", "C_GREY_LIGHT", "C_BLACK", 1, 1)

    cv.box(bx + 10, by1 + 114, bx2 - 10, by2 - 14, "C_BLACK")
    cv.txt(bx + 14, by1 + 120, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_GREY_LIGHT", "C_BLACK")
    sx = bx + 14
    for c in sw:
        cv.box(sx, by1 + 138, sx + 18, by1 + 144, c)
        sx += 22
    cv.string(bx2 - 70, by1 + 134, f"EV {_pad(film['ev'], 4)}", "C_YELLOW", "C_BLACK", 1, 1)


def _draw_tape_reel_py(cv: _ChdkCanvas, cx: int, cy: int, tape_r: int) -> None:
    cv.ellipse_filled(cx, cy, tape_r, tape_r, "C_GREY_DARK")
    cv.ellipse(cx, cy, tape_r, tape_r, "C_GREY")
    cv.ellipse_filled(cx, cy, 13, 13, "C_WHITE")
    cv.ellipse_filled(cx, cy, 7, 7, "C_BLACK")
    cv.line(cx - 11, cy, cx + 11, cy, "C_BLACK")
    cv.line(cx - 5, cy - 9, cx + 5, cy + 9, "C_BLACK")
    cv.line(cx + 5, cy - 9, cx - 5, cy + 9, "C_BLACK")
    cv.ellipse_filled(cx, cy, 5, 5, "C_BLACK")


def _render_cassette_90s(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    n = len(FILM_PRESETS_METADATA)
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    cv.box(10, 6, 17, 14, "C_RED")
    cv.string(24, 3, _pad(brand_short, 6), "C_WHITE", "C_BLACK", 1, 1)
    cv.txt(80, 5, UI_CN_STRINGS["T_LAB_TAPE"], "DECK '88", "C_GREY_LIGHT", "C_BLACK")
    wbx = (W - 160) if WIDE else (W - 134)
    wb_c = "C_YELLOW" if wb_tint == 1 else "C_GREEN"
    cv.txt(wbx, 5, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "TINT" if wb_tint == 1 else "AUTO", wb_c, "C_BLACK")
    cv.string(W - 56, 3, f"{(idx + 1) * 10:03d}", "C_YELLOW", "C_BLACK", 1, 1)
    cv.line(0, 21, W - 1, 21, "C_GREY_DARK")

    cw, ch = (364 if WIDE else 318), 154
    x1, y1 = (W - cw) // 2, 28
    x2, y2 = x1 + cw, y1 + ch
    cv.box(x1, y1, x2, y2, "C_GREY_DARK")
    cv.rect(x1, y1, x2, y2, "C_GREY_LIGHT", 1)
    cv.line(x1 + 1, y1 + 1, x2 - 1, y1 + 1, "C_WHITE")
    for sx, sy in ((x1 + 9, y1 + 9), (x2 - 9, y1 + 9), (x1 + 9, y2 - 9), (x2 - 9, y2 - 9)):
        cv.ellipse_filled(sx, sy, 3, 3, "C_GREY")
    bx1, bx2 = x1 + 54, x2 - 54
    cv.box(bx1, y2 - 22, bx2, y2, "C_GREY")
    cv.line(bx1, y2 - 22, bx2, y2 - 22, "C_GREY_LIGHT")
    cv.ellipse_filled(bx1 + 22, y2 - 11, 5, 5, "C_BLACK")
    cv.ellipse_filled(bx2 - 22, y2 - 11, 5, 5, "C_BLACK")
    cv.box(bx1 + 52, y2 - 14, bx1 + 60, y2 - 8, "C_BLACK")
    cv.box(bx2 - 60, y2 - 14, bx2 - 52, y2 - 8, "C_BLACK")

    lx1, ly1, lx2, ly2 = x1 + 16, y1 + 14, x2 - 16, y2 - 28
    cv.box(lx1, ly1, lx2, ly2, "C_WHITE")
    cv.box(lx1, ly1, lx2, ly1 + 26, film["body"])
    cv.box(lx1, ly1 + 26, lx2, ly1 + 30, film["band"])
    cv.line(lx1 + 8, ly1 + 39, lx2 - 8, ly1 + 39, "C_GREY_LIGHT")
    cv.string(lx1 + 10, ly1 + 5, "A", film["txt"], film["body"], 1, 1)
    cv.rect(lx1 + 7, ly1 + 4, lx1 + 20, ly1 + 21, film["txt"], 1)
    cv.string(lx1 + 28, ly1 + 5, _pad(film["name"], 14), film["txt"], film["body"], 1, 1)
    cv.string(lx2 - 58, ly1 + 5, "ISO" + _pad(film["iso"], 3), film["txt"], film["body"], 1, 1)

    wx1, wy1, wx2, wy2 = lx1 + 28, ly1 + 44, lx2 - 28, ly2 - 10
    cv.box(wx1, wy1, wx2, wy2, "C_BLACK")
    cv.rect(wx1, wy1, wx2, wy2, "C_GREY", 1)
    lr = 16 + ((idx + 1) * 10) // n
    rr = 26 - ((idx + 1) * 10) // n
    lcx = wx1 + (wx2 - wx1) // 4
    rcx = wx2 - (wx2 - wx1) // 4
    rcy = (wy1 + wy2) // 2
    _draw_tape_reel_py(cv, lcx, rcy, lr)
    _draw_tape_reel_py(cv, rcx, rcy, rr)

    mx = (wx1 + wx2) // 2
    cv.box(mx - 28, rcy - 18, mx + 28, rcy + 18, "C_GREY_DARK")
    cv.rect(mx - 28, rcy - 18, mx + 28, rcy + 18, film["accent_lua"], 1)
    cv.string(mx - 16, rcy - 14, film["code"], film["accent_lua"], "C_GREY_DARK", 2, 2)
    cv.string(mx - 20, rcy + 14, _pad(film["proc"], 5), "C_WHITE", "C_BLACK", 1, 1)
    cv.string(lx1 + 6, rcy - 8, "NR", "C_GREY_DARK", "C_WHITE", 1, 1)
    cv.string(lx2 - 22, rcy - 8, "36", "C_RED", "C_WHITE", 1, 1)

    cv.txt(24 if WIDE else 16, 194, film["cn_name"], film["name"], "C_YELLOW", "C_BLACK")
    cv.txt(144 if WIDE else 134, 194, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_GREY_LIGHT", "C_BLACK")
    if WIDE:
        cv.string(W - 64, 192, f"EV {_pad(film['ev'], 4)}", "C_WHITE", "C_BLACK", 1, 1)
    cv.line(0, 214, W - 1, 214, "C_GREY_DARK")
    cv.txt(12, 221, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")


def _draw_slide_mount_py(cv: _ChdkCanvas, cx: int, cy: int, mw: int, mh: int, film: dict, slide_num: int, is_hero: bool) -> None:
    x1, y1 = cx - mw // 2, cy - mh // 2
    x2, y2 = x1 + mw, y1 + mh
    mount_col = "C_WHITE" if is_hero else "C_GREY_LIGHT"
    edge_col = "C_GREY" if is_hero else "C_GREY_DARK"
    cv.box(x1 + 3, y1 + 3, x2 + 3, y2 + 3, "C_GREY_DARK")
    cv.box(x1, y1, x2, y2, mount_col)
    cv.rect(x1, y1, x2, y2, edge_col, 1)
    pad_x, pad_t, pad_b = (16, 22, 20) if is_hero else (10, 14, 12)
    if is_hero:
        cv.box(x1 + pad_x, y1 + 7, x1 + pad_x + 14, y1 + 13, "C_RED")
        cv.string(x1 + pad_x + 18, y1 + 3, _pad(film["base_lbl"], 11), "C_GREY_DARK", mount_col, 1, 1)
        cv.string(x2 - pad_x - 24, y1 + 3, f"#{slide_num:02d}", "C_GREY", mount_col, 1, 1)
    else:
        cv.box(x1 + pad_x, y1 + 5, x1 + pad_x + 10, y1 + 9, "C_RED_DARK")
    ax1, ay1, ax2, ay2 = x1 + pad_x, y1 + pad_t, x2 - pad_x, y2 - pad_b
    cv.box(ax1 - 2, ay1 - 2, ax2 + 2, ay2 + 2, "C_BLACK")
    cv.box(ax1, ay1, ax2, ay2, film["body"])
    hor = ay1 + ((ay2 - ay1) * 58) // 100
    cv.box(ax1, hor, ax2, ay2, film["shade"])
    cv.ellipse_filled(ax2 - (24 if is_hero else 14), ay1 + (18 if is_hero else 11), 9 if is_hero else 5, 9 if is_hero else 5, film["hi"])
    if is_hero:
        cv.string(ax1 + 10, ay1 + 10, film["code"], film["txt"], film["body"], 2, 2)
        cv.string(ax1 + 10, hor + 4, f"{_pad(film['proc'], 5)}  ISO {_pad(film['iso'], 3)}", "C_WHITE", film["shade"], 1, 1)
        nm = _pad(film["name"], 13)
        cv.string(cx - len(nm) * 4, y2 - 17, nm, "C_BLACK", mount_col, 1, 1)
    else:
        cv.string(cx - 8, ay1 + 8, film["code"], film["txt"], film["body"], 1, 1)


def _render_slide_tray(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    n = len(FILM_PRESETS_METADATA)
    mx = W // 2
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")
    cv.box(10, 6, 18, 14, "C_WHITE")
    cv.box(12, 8, 16, 12, "C_RED")
    cv.string(24, 3, _pad(brand_short, 6), "C_WHITE", "C_BLACK", 1, 1)
    cv.txt(80, 5, UI_CN_STRINGS["T_LAB_SLIDE"], "LIGHTBOX", "C_GREY_LIGHT", "C_BLACK")
    wbx = (W - 156) if WIDE else (W - 134)
    wb_c = "C_YELLOW" if wb_tint == 1 else "C_GREEN"
    cv.txt(wbx, 5, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "TINT" if wb_tint == 1 else "AUTO", wb_c, "C_BLACK")
    cv.string(W - 54, 3, f"{idx + 1:02d}/{n:02d}", "C_WHITE", "C_BLACK", 1, 1)
    cv.line(0, 21, W - 1, 21, "C_GREY_DARK")
    cv.line(16, 30, W - 17, 30, "C_GREY_DARK")
    cv.line(16, 154, W - 17, 154, "C_GREY_DARK")

    prev_i = (idx - 1) % n
    next_i = (idx + 1) % n
    sdx, sw = (158, 98) if WIDE else (126, 78)
    _draw_slide_mount_py(cv, mx - sdx, 92, sw, 80, FILM_PRESETS_METADATA[prev_i], prev_i + 1, False)
    _draw_slide_mount_py(cv, mx + sdx, 92, sw, 80, FILM_PRESETS_METADATA[next_i], next_i + 1, False)
    _draw_slide_mount_py(cv, mx, 92, 186 if WIDE else 158, 118, film, idx + 1, True)

    cv.txt(24 if WIDE else 12, 166, film["cn_name"], film["name"], "C_WHITE", "C_BLACK")
    cv.txt(156 if WIDE else 126, 166, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_GREY_LIGHT", "C_BLACK")

    step = 34 if WIDE else 26
    sx = (W - step * n) // 2
    for i in range(n):
        tx = sx + i * step
        if i == idx:
            cv.box(tx, 190, tx + step - 4, 206, "C_WHITE")
            cv.string(tx + (7 if WIDE else 3), 191, f"{i + 1:02d}", "C_BLACK", "C_WHITE", 1, 1)
        else:
            cv.rect(tx, 192, tx + step - 4, 205, "C_GREY_DARK", 1)
            cv.string(tx + (7 if WIDE else 3), 191, f"{i + 1:02d}", "C_GREY", "C_BLACK", 1, 1)

    cv.line(0, 215, W - 1, 215, "C_GREY_DARK")
    cv.txt(12, 222, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:SLIDE  DISP:WB  SET:SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")


def _render_braun_meter(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    sw = _swatch_names(film)
    n = len(FILM_PRESETS_METADATA)
    cv.box(0, 0, W - 1, H - 1, "C_BLACK")

    cv.box(12, 8, 20, 16, "C_YELLOW")
    cv.box(23, 8, 31, 16, "C_RED")
    cv.string(38, 4, _pad(brand_short, 6), "C_WHITE", "C_BLACK", 1, 1)
    cv.txt(94, 6, UI_CN_STRINGS["T_LAB_METER"], "ET-66", "C_GREY_LIGHT", "C_BLACK")
    cv.string(W - 56, 4, f"{idx + 1:02d}/{n:02d}", "C_WHITE", "C_BLACK", 1, 1)
    cv.line(0, 23, W - 1, 23, "C_GREY_DARK")

    # Left Analog Needle Light Meter
    n_dx = [-42, -29, -15, 0, 15, 29, 42]
    n_dy = [-34, -44, -50, -52, -50, -44, -34]
    iso = film["iso"]
    s_i = 1 if iso in ("50", "64") else (2 if iso == "100" else (3 if iso == "200" else (4 if iso == "400" else 5)))
    ev_n = int(film.get("ev_num", 0))
    if ev_n < 0 and s_i > 0:
        s_i -= 1
    if ev_n > 0 and s_i < 6:
        s_i += 1
    lx1, ly1, mw, mh = (18 if WIDE else 12), 34, (152 if WIDE else 136), 84
    lx2, ly2 = lx1 + mw, ly1 + mh
    piv_x, piv_y = lx1 + mw // 2, ly2 - 12
    cv.box(lx1 - 2, ly1 - 2, lx2 + 2, ly2 + 2, "C_GREY")
    cv.box(lx1, ly1, lx2, ly2, "C_WHITE")
    cv.rect(lx1, ly1, lx2, ly2, "C_BLACK", 1)
    for i in range(7):
        tx, ty = piv_x + n_dx[i], piv_y + n_dy[i]
        cv.box(tx - 1, ty - 4, tx + 1, ty, "C_RED" if i == 3 else "C_BLACK")
    cv.string(lx1 + 8, ly1 + 5, "2.8", "C_GREY_DARK", "C_WHITE", 1, 1)
    cv.string(piv_x - 8, ly1 + 3, "5.6", "C_RED", "C_WHITE", 1, 1)
    cv.string(lx2 - 24, ly1 + 5, "16", "C_GREY_DARK", "C_WHITE", 1, 1)
    nx, ny = piv_x + n_dx[s_i], piv_y + n_dy[s_i] + 2
    cv.line(piv_x, piv_y, nx, ny, "C_RED")
    cv.line(piv_x + 1, piv_y, nx + 1, ny, "C_RED")
    cv.ellipse_filled(piv_x, piv_y, 7, 7, "C_BLACK")
    cv.ellipse_filled(piv_x, piv_y, 3, 3, "C_GREY_LIGHT")
    cv.string(lx1 + 8, ly2 - 17, "LUX", "C_GREY", "C_WHITE", 1, 1)
    cv.string(lx2 - 26, ly2 - 17, "EV", "C_GREY", "C_WHITE", 1, 1)

    cv.string(lx1, 130, "COLOR PROFILE", "C_GREY", "C_BLACK", 1, 1)
    sw_w = (mw - 12) // 4
    for i, c in enumerate(sw):
        sx = lx1 + i * (sw_w + 4)
        cv.box(sx, 148, sx + sw_w, 162, c)
    for row in range(3):
        for col in range(15 if WIDE else 13):
            cv.box(lx1 + col * 10, 174 + row * 9, lx1 + col * 10 + 2, 176 + row * 9, "C_GREY_DARK")

    # Right Braun ET66 Key Matrix
    rx1, rx2 = (188 if WIDE else 162), W - 14
    rw = rx2 - rx1
    cv.string(rx1, 32, _pad(film["name"], 14 if WIDE else 11), "C_WHITE", "C_BLACK", 2, 2)
    cv.txt(rx1, 68, film["cn_name"], film["base_lbl"], "C_YELLOW", "C_BLACK")
    cv.txt(rx1, 86, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_GREY_LIGHT", "C_BLACK")

    gap = 6
    kw = (rw - gap * 2) // 3
    kh = 40
    def key(kx1: int, ky1: int, bg: str, fg: str, top_l: str, val_t: str) -> None:
        cv.box(kx1, ky1, kx1 + kw, ky1 + kh, bg)
        cv.line(kx1, ky1, kx1 + kw, ky1, "C_GREY_LIGHT")
        cv.string(kx1 + 6, ky1 + 4, top_l, "C_GREY_LIGHT" if bg == "C_GREY_DARK" else "C_BLACK", bg, 1, 1)
        cv.string(kx1 + 6, ky1 + 20, val_t, fg, bg, 1, 1)

    c1, c2, c3 = rx1, rx1 + kw + gap, rx1 + (kw + gap) * 2
    key(c1, 108, "C_GREY_DARK", "C_WHITE", "ISO", _pad(film["iso"], 4))
    key(c2, 108, "C_GREY_DARK", "C_WHITE", "PRC", _pad(film["proc"], 5))
    key(c3, 108, "C_GREY_DARK", "C_YELLOW", "EV", _pad(film["ev"], 4))
    key(c1, 154, "C_GREY", "C_BLACK", "CODE", _pad(film["code"], 4))
    key(c2, 154, "C_YELLOW", "C_BLACK", "WB", "FILM" if wb_tint == 1 else "AUTO")
    key(c3, 154, "C_RED", "C_WHITE", "SET", "LOAD")

    cv.line(0, 214, W - 1, 214, "C_GREY_DARK")
    cv.txt(12, 221, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_BLACK")


def _render_contax_lcd(cv: _ChdkCanvas, idx: int, wb_tint: int, brand_short: str) -> None:
    film = FILM_PRESETS_METADATA[idx]
    W, H, WIDE = cv.w, cv.h, cv.wide
    n = len(FILM_PRESETS_METADATA)

    # Brushed Titanium Top Plate
    cv.box(0, 0, W - 1, H - 1, "C_GREY_LIGHT")
    for y in range(4, H, 6):
        cv.line(0, y, W - 1, y, "C_GREY")
    cv.line(0, 0, W - 1, 0, "C_WHITE")
    cv.line(0, 1, W - 1, 1, "C_WHITE")
    cv.box(0, H - 24, W - 1, H - 1, "C_GREY_DARK")
    cv.line(0, H - 24, W - 1, H - 24, "C_BLACK")

    cv.ellipse_filled(18, 16, 4, 4, "C_RED")
    cv.string(28, 8, _pad(brand_short, 6), "C_BLACK", "C_GREY_LIGHT", 1, 1)
    cv.txt(84, 10, UI_CN_STRINGS["T_LAB_CONTAX"], "TITANIUM G2", "C_GREY_DARK", "C_GREY_LIGHT")
    cv.string(W - 86, 8, "T* CARL", "C_GREY_DARK", "C_GREY_LIGHT", 1, 1)
    cv.txt(12, H - 18, UI_CN_STRINGS["T_HINT_BAR"], "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", "C_GREY_LIGHT", "C_GREY_DARK")

    # Recessed Backlit Amber LCD
    x1, y1, x2, y2 = (18 if WIDE else 12), 34, W - (72 if WIDE else 58), 200
    cv.box(x1 - 3, y1 - 3, x2 + 3, y2 + 3, "C_GREY_DARK")
    cv.line(x1 - 3, y2 + 3, x2 + 3, y2 + 3, "C_WHITE")
    cv.line(x2 + 3, y1 - 3, x2 + 3, y2 + 3, "C_WHITE")
    cv.box(x1, y1, x2, y2, "C_BLACK")
    cv.rect(x1 + 2, y1 + 2, x2 - 2, y2 - 2, "C_GREY_DARK", 1)

    cv.box(x1 + 10, y1 + 10, x1 + 22, y1 + 22, "C_YELLOW")
    cv.box(x1 + 13, y1 + 8, x1 + 19, y1 + 10, "C_YELLOW")
    cv.string(x1 + 28, y1 + 9, "DX " + _pad(film["iso"], 3), "C_YELLOW", "C_BLACK", 1, 1)
    wb_c = "C_YELLOW" if wb_tint == 1 else "C_GREEN"
    cv.txt(x1 + (106 if WIDE else 96), y1 + 11, UI_CN_STRINGS["T_WB_TINT"] if wb_tint == 1 else UI_CN_STRINGS["T_WB_FLASH"], "TINT" if wb_tint == 1 else "AUTO", wb_c, "C_BLACK")
    cv.string(x2 - 48, y1 + 8, f"{idx + 1:02d}", "C_YELLOW", "C_BLACK", 2, 2)
    cv.string(x2 - 48, y1 + 38, f"/{n:02d}", "C_GREY", "C_BLACK", 1, 1)
    cv.line(x1 + 10, y1 + 54, x2 - 10, y1 + 54, "C_GREY_DARK")

    cv.string(x1 + 12, y1 + 60, _pad(film["name"], 15 if WIDE else 11), "C_WHITE", "C_BLACK", 2, 2)
    cv.txt(x1 + 12, y1 + 96, film["cn_name"], film["base_lbl"], "C_YELLOW", "C_BLACK")
    cv.string(x2 - 72, y1 + 94, _pad(film["proc"], 5), "C_GREY_LIGHT", "C_BLACK", 1, 1)
    cv.txt(x1 + 12, y1 + 116, film["tag"], film["en_tag"] if WIDE else film["en_stag"], "C_GREY_LIGHT", "C_BLACK")

    ry = y2 - 22
    cv.line(x1 + 14, ry, x2 - 14, ry, "C_GREY_DARK")
    span = (x2 - x1) - 32
    for t in range(9):
        tx = x1 + 16 + (t * span) // 8
        th = 6 if (t % 2 == 0) else 3
        cv.line(tx, ry - th, tx, ry + 2, "C_GREY")
    ev_n = int(film.get("ev_num", 0))
    ev_slot = 2 if ev_n < -30 else (3 if ev_n < 0 else (6 if ev_n > 30 else (5 if ev_n > 0 else 4)))
    ex = x1 + 16 + (ev_slot * span) // 8
    cv.box(ex - 4, ry - 9, ex + 4, ry - 3, "C_YELLOW")
    cv.string(x1 + 12, y2 - 17, "-2", "C_GREY", "C_BLACK", 1, 1)
    cv.string(x2 - 28, y2 - 17, "+2", "C_GREY", "C_BLACK", 1, 1)

    # Right Knurled Titanium Thumbwheel
    wx1, wy1, wx2, wy2 = W - (48 if WIDE else 38), 42, W - 14, 194
    cv.box(wx1 - 3, wy1 - 2, wx2 + 3, wy2 + 2, "C_BLACK")
    cv.box(wx1, wy1, wx2, wy2, "C_GREY")
    cv.line(wx1 + 3, wy1, wx1 + 3, wy2, "C_GREY_LIGHT")
    cv.line(wx1 + 5, wy1, wx1 + 5, wy2, "C_WHITE")
    cv.line(wx2 - 2, wy1, wx2 - 2, wy2, "C_GREY_DARK")
    for y in range(wy1, wy2 - 2, 8):
        cv.line(wx1 + 1, y, wx2 - 1, y, "C_BLACK")
        cv.line(wx1 + 1, y + 1, wx2 - 1, y + 1, "C_GREY_LIGHT")
    cy = (wy1 + wy2) // 2
    cv.box(wx1 - 9, cy - 2, wx1 - 4, cy + 2, "C_RED")


_THEME_RENDERERS = {
    "tred_cinema": _render_tred_cinema,
    "hassel_tlr": _render_hassel_tlr,
    "cassette_90s": _render_cassette_90s,
    "slide_tray": _render_slide_tray,
    "braun_meter": _render_braun_meter,
    "contax_lcd": _render_contax_lcd,
    "cream_diary": _render_cream_diary,
    "analog35": _render_analog35,
    "leica_m": _render_leica_m,
    "fuji_dial": _render_fuji_dial,
    "gb_pocket": _render_gb_pocket,
    "cyber_hud": _render_cyber_hud,
}


def render_camera_lcd_png_bytes(
    theme_id: str = "tred_cinema",
    film_idx: int = 0,
    wb_tint: int = 0,
    chinese_ui: bool = True,
    brand_title: str = "TRED",
    wide: bool = True,
) -> bytes:
    """Render an exact 480x240 (16:9) or 360x240 (4:3) CHDK camera screen as PNG bytes."""
    w, h = (480, 240) if wide else (360, 240)
    idx = max(0, min(len(FILM_PRESETS_METADATA) - 1, int(film_idx)))
    brand = sanitize_brand_label(brand_title)
    brand_short = brand.split(" ")[0][:6] if " " in brand else brand[:6]
    cv = _ChdkCanvas(w, h, use_cn=bool(chinese_ui))
    fn = _THEME_RENDERERS.get(theme_id, _render_tred_cinema)
    fn(cv, idx, 1 if int(wb_tint) == 1 else 0, brand_short)
    buf = io.BytesIO()
    cv.img.save(buf, format="PNG", compress_level=1)
    return buf.getvalue()


def render_camera_lcd_data_uri(
    theme_id: str = "tred_cinema",
    film_idx: int = 0,
    wb_tint: int = 0,
    chinese_ui: bool = True,
    brand_title: str = "TRED",
    wide: bool = True,
) -> str:
    raw = render_camera_lcd_png_bytes(
        theme_id=theme_id,
        film_idx=film_idx,
        wb_tint=wb_tint,
        chinese_ui=chinese_ui,
        brand_title=brand_title,
        wide=wide,
    )
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")
