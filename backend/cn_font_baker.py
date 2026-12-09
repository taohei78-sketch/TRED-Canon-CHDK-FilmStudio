"""
Ultra-low-RAM 12x12 Simplified Chinese bitmap font baker for Canon CHDK Lua 5.1.
Packs ALL glyphs into ONE single pure-ASCII string `CNF` (36 bytes/glyph, 4-bit nibbles '0'..'?'
ASCII 48..63 — zero quotes, zero backslashes, ZERO Lua tables!) so CHDK's tiny ~300KB ARM heap
NEVER hits "not enough memory" during luaL_loadfile!
Also keeps rasterize_glyph_runs() for 1:1 desktop Pillow preview rendering.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Tuple
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\simsun.ttc",
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\Deng.ttf",
]


def _load_cn_font(size: int = 12) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _rasterize_glyph_bitmap(ch: str, size: int = 12) -> Image.Image:
    font = _load_cn_font(size)
    img = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(img)
    bbox = draw.textbbox((0, 0), ch, font=font)
    gw = bbox[2] - bbox[0]
    gh = bbox[3] - bbox[1]
    ox = (size - gw) // 2 - bbox[0]
    oy = (size - gh) // 2 - bbox[1]
    draw.text((ox, oy), ch, fill=255, font=font)
    return img


def rasterize_glyph_runs(ch: str, size: int = 12) -> List[Tuple[int, int, int]]:
    """Rasterize one Chinese char into horizontal (y, x1, x2) spans (used by 1:1 desktop preview)."""
    img = _rasterize_glyph_bitmap(ch, size=size)
    runs: List[Tuple[int, int, int]] = []
    px = img.load()
    for y in range(size):
        x = 0
        while x < size:
            if px[x, y] >= 115:
                x1 = x
                while x + 1 < size and px[x + 1, y] >= 115:
                    x += 1
                runs.append((y, x1, x))
            x += 1
    return runs


def rasterize_glyph_packed36(ch: str) -> str:
    """
    Pack a 12x12 glyph into 36 pure-ASCII chars ('0'..'?', ASCII 48..63).
    Each row of 12 pixels becomes 3 nibbles of 4 bits (MSB = leftmost pixel).
    Zero quotes, zero backslashes, zero Lua tables!
    """
    img = _rasterize_glyph_bitmap(ch, size=12)
    px = img.load()
    out: List[str] = []
    for y in range(12):
        for blk in range(3):
            x0 = blk * 4
            v = 0
            if px[x0, y] >= 115:
                v |= 8
            if px[x0 + 1, y] >= 115:
                v |= 4
            if px[x0 + 2, y] >= 115:
                v |= 2
            if px[x0 + 3, y] >= 115:
                v |= 1
            out.append(chr(48 + v))
    return "".join(out)


def build_lua_cn_glyph_table(phrases: Iterable[str]) -> Tuple[str, Dict[str, int]]:
    """
    Build ONE single flat pure-ASCII Lua string `local CNF = "..."` (0 Lua tables!).
    Each unique Chinese character gets a 1-based ID (1..255) and 36 packed bytes.
    """
    unique_chars: List[str] = []
    seen = set()
    for phrase in phrases:
        for ch in phrase:
            if ord(ch) > 127 and ch not in seen:
                seen.add(ch)
                unique_chars.append(ch)
    if len(unique_chars) > 255:
        raise ValueError(f"Too many unique Chinese glyphs ({len(unique_chars)} > 255)")

    char_to_id: Dict[str, int] = {}
    chunks: List[str] = []
    for idx, ch in enumerate(unique_chars, start=1):
        char_to_id[ch] = idx
        chunks.append(rasterize_glyph_packed36(ch))

    # Split literal across lines via concatenation or single string (single string = 1 constant, lowest RAM!)
    lua_code = f'local CNF = "{"".join(chunks)}"'
    return (lua_code, char_to_id)


def encode_cn_phrase_lua(phrase: str, char_to_id: Dict[str, int]) -> str:
    """
    Encode a mixed Chinese/ASCII string into ONE pure-ASCII Lua string literal (0 tables!).
    - Chinese char -> "~XX" (2-digit uppercase hex glyph ID 01..FF)
    - ASCII char -> literal ASCII (escapes quote/backslash, skips '~')
    """
    parts: List[str] = []
    for ch in phrase:
        if ord(ch) > 127:
            gid = char_to_id[ch]
            parts.append(f"~{gid:02X}")
        elif ch == "~":
            parts.append("-")
        elif ch in ('"', "\\"):
            parts.append(" ")
        else:
            parts.append(ch)
    return '"' + "".join(parts) + '"'
