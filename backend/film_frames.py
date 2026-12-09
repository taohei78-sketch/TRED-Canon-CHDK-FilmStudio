"""
TRED Desktop Authentic Film Borders, 1:1 Rebates, EXIF Nameplate & Multi-Style Date Stamps
==========================================================================================
1:1 faithful port of TRED App's FilmBorderRenderer.kt & FilmRebateRenderer.kt plus
expanded classic Polaroid, Instax, Leica Museum, FP-100C Peel-Apart, Cinema 2.39:1,
and Wet-Print Deckle archival frames (20 frame styles + 6 vintage date stamp styles).
"""
from __future__ import annotations

import math
import os
import re
from datetime import datetime
from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont


# 24 Frame Styles: None + Gallery White (with EXIF Plate) + 12 Original TRED Rebates + 10 Expanded Classics
FRAME_STYLES_META: List[Dict[str, Any]] = [
    {"id": "off", "name": "无边框（满幅画面）", "group": "none", "supports_plate": False},
    # Gallery, Museum & Instant White/Dark Frames (support custom photographer signature + selectable EXIF plate!)
    {"id": "gallery_white", "name": "画廊白框 · EXIF 胶片铭牌", "group": "white", "supports_plate": True},
    {"id": "leica_museum", "name": "徕卡 M 画廊红点白框", "group": "white", "supports_plate": True},
    {"id": "leica_double_line", "name": "艺术馆双线装裱白框", "group": "white", "supports_plate": True},
    {"id": "fuji_velvia_slide", "name": "反转片 135 幻灯片夹框", "group": "white", "supports_plate": True},
    {"id": "polaroid_white", "name": "拍立得 SX-70 经典白框", "group": "instant", "supports_plate": True},
    {"id": "instax_mini", "name": "富士 Instax 拍立得白框", "group": "instant", "supports_plate": True},
    {"id": "polaroid_black", "name": "拍立得 600 哑光黑框", "group": "instant", "supports_plate": True},
    {"id": "fuji_fp100c_peel", "name": "富士 FP-100C 撕拉片残边", "group": "instant", "supports_plate": False},
    {"id": "wet_print_deckle", "name": "暗房湿印手工毛边相纸", "group": "white", "supports_plate": True},
    {"id": "cinema_239", "name": "宽银幕 2.39:1 影院黑边", "group": "cinema", "supports_plate": True},
    # 1:1 Authentic Film Rebate Black Borders (all 12 TRED App rebates + Super-8 + Kodak 120 Safety)
    {"id": "kodak_35mm", "name": "柯达 135 齿孔黑边", "group": "rebate", "supports_plate": False},
    {"id": "fuji_35mm", "name": "富士 135 齿孔黑边", "group": "rebate", "supports_plate": False},
    {"id": "cinestill_ecn2", "name": "电影卷 ECN-2 齿孔黑边", "group": "rebate", "supports_plate": False},
    {"id": "ilford_bw", "name": "伊尔福黑白 135 齿孔", "group": "rebate", "supports_plate": False},
    {"id": "hasselblad_6x6", "name": "哈苏 6×6 双 V 型缺口", "group": "rebate", "supports_plate": False},
    {"id": "mamiya_6x7", "name": "玛米亚 120 中画幅黑边", "group": "rebate", "supports_plate": False},
    {"id": "kodak_120_gold", "name": "柯达 120 暖金复古双行片边", "group": "rebate", "supports_plate": False},
    {"id": "xpan_pano", "name": "XPan 双格 14 孔宽幅", "group": "rebate", "supports_plate": False},
    {"id": "half_frame_135", "name": "半格机 135 竖向双轨", "group": "rebate", "supports_plate": False},
    {"id": "kodak_super8", "name": "柯达 Super-8 电影单排大齿孔", "group": "rebate", "supports_plate": False},
    {"id": "large_format_4x5", "name": "4×5 大画幅散页（暗房缺口）", "group": "rebate", "supports_plate": False},
    {"id": "darkroom_filed", "name": "玛格南暗房手锉粗黑边", "group": "rebate", "supports_plate": False},
    {"id": "contact_sheet", "name": "暗房印样条（红蜡笔角标）", "group": "rebate", "supports_plate": False},
]

DATE_STAMP_STYLES_META: List[Dict[str, Any]] = [
    {"id": "off", "name": "关闭日期水印"},
    {"id": "quartz_90s", "name": "90s 石英橙红（'26 12 08）"},
    {"id": "fuji_amber", "name": "富士细体琥珀金（2026 12 08）"},
    {"id": "led_dot", "name": "理光复古点阵红（'26·12·08）"},
    {"id": "autoboy_time", "name": "佳能 Autoboy 日期+时间"},
    {"id": "minimal_silver", "name": "徕卡极简冷白（DEC 08, 2026）"},
]


@lru_cache(maxsize=64)
def _load_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(9, int(size))
    candidates = {
        "mono_bold": [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\courbd.ttf", r"C:\Windows\Fonts\arialbd.ttf"],
        "mono": [r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\cour.ttf", r"C:\Windows\Fonts\arial.ttf"],
        "condensed": [r"C:\Windows\Fonts\arialn.ttf", r"C:\Windows\Fonts\bahnschrift.ttf", r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf"],
        "sans_bold": [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\arialbd.ttf"],
        "sans": [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arial.ttf"],
        "cjk": [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\segoeui.ttf"],
        "cjk_bold": [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\segoeuib.ttf"],
    }.get(kind, [r"C:\Windows\Fonts\consola.ttf"])
    for p in candidates:
        if os.path.isfile(p):
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def _has_cjk(text: str) -> bool:
    return any(ord(ch) > 127 for ch in text)


def _font_for_text(text: str, ascii_kind: str, size: int) -> ImageFont.FreeTypeFont:
    if _has_cjk(text):
        return _load_font("cjk_bold" if "bold" in ascii_kind else "cjk", size)
    return _load_font(ascii_kind, size)


def _rational_to_float(v: Any) -> Optional[float]:
    if v is None:
        return None
    try:
        if isinstance(v, (int, float)):
            return float(v)
        if isinstance(v, tuple) and len(v) == 2 and float(v[1]) != 0:
            return float(v[0]) / float(v[1])
        return float(v)
    except Exception:
        return None


def extract_photo_exif_info(filepath: str) -> Dict[str, str]:
    """Extract clean EXIF fields (focal, aperture, shutter, iso, date, time, camera) for nameplate & date stamps."""
    info: Dict[str, str] = {
        "camera": "",
        "focal": "",
        "aperture": "",
        "shutter": "",
        "iso": "",
        "exposure": "",
        "date_dot": "",
        "date_quartz": "",
        "date_full": "",
        "date_en": "",
        "time_hm": "",
    }
    dt: Optional[datetime] = None
    try:
        with Image.open(filepath) as im:
            exif = im.getexif()
            if exif:
                model = str(exif.get(272, "") or "").strip()
                if model:
                    info["camera"] = model

                # Sub-IFD Exif (0x8769) holds ExposureTime, FNumber, ISO, FocalLength, DateTimeOriginal
                sub = {}
                try:
                    sub = exif.get_ifd(0x8769) or {}
                except Exception:
                    sub = {}

                # Focal length (prefer 35mm equiv 41989, else physical 37386)
                fl35 = _rational_to_float(sub.get(41989))
                fl = _rational_to_float(sub.get(37386))
                if fl35 and fl35 > 1:
                    info["focal"] = f"{int(round(fl35))}mm"
                elif fl and fl > 0.5:
                    info["focal"] = f"{int(round(fl)) if abs(fl - round(fl)) < 0.1 else round(fl, 1)}mm"

                fn = _rational_to_float(sub.get(33437))
                if fn and fn > 0.5:
                    info["aperture"] = f"f/{fn:.1f}".rstrip("0").rstrip(".")

                et = _rational_to_float(sub.get(33434))
                if et and et > 0:
                    if et < 0.45:
                        info["shutter"] = f"1/{max(1, int(round(1.0 / et)))}s"
                    else:
                        info["shutter"] = f"{et:.1f}s".rstrip("0").rstrip(".")

                iso_raw = sub.get(34855) or sub.get(34867)
                if isinstance(iso_raw, (tuple, list)) and iso_raw:
                    iso_raw = iso_raw[0]
                if iso_raw:
                    try:
                        info["iso"] = f"ISO {int(iso_raw)}"
                    except Exception:
                        pass

                exp_parts = [x for x in (info["aperture"], info["shutter"], info["iso"]) if x]
                info["exposure"] = "  ·  ".join(exp_parts)

                for tag_id in (36867, 36868, 306):
                    raw_dt = sub.get(tag_id) or exif.get(tag_id)
                    if isinstance(raw_dt, str) and len(raw_dt) >= 10:
                        s = raw_dt.strip().replace("-", ":")
                        for fmt in ("%Y:%m:%d %H:%M:%S", "%Y:%m:%d"):
                            try:
                                dt = datetime.strptime(s[: len(fmt) + 2].strip(), fmt)
                                break
                            except ValueError:
                                continue
                        if dt:
                            break
    except Exception:
        pass

    if dt is None:
        try:
            dt = datetime.fromtimestamp(os.path.getmtime(filepath))
        except Exception:
            dt = datetime.now()

    info["date_dot"] = dt.strftime("%Y.%m.%d")
    info["date_quartz"] = f"'{dt.strftime('%y  %m  %d')}"
    info["date_full"] = dt.strftime("%Y  %m  %d")
    info["date_en"] = dt.strftime("%b %d, %Y").upper()
    info["time_hm"] = dt.strftime("%H:%M")
    return info


# ==================== Multi-Style Vintage Date Stamps ====================

def apply_date_stamp(pil_img: Image.Image, style: str, exif_info: Dict[str, str], *, fast: bool = False) -> Image.Image:
    """Apply one of 5 authentic vintage film camera date stamps in the bottom-right corner."""
    if not style or style == "off":
        return pil_img
    w, h = pil_img.size
    short = min(w, h)

    if style == "quartz_90s":
        text = exif_info.get("date_quartz") or "'26  12  08"
        fsize = max(14, int(short * 0.038))
        font = _load_font("mono_bold", fsize)
        glow_col = (255, 72, 16, 200)
        core_col = (255, 152, 54, 238)
        blur_r = max(1.8, fsize * 0.16)
    elif style == "fuji_amber":
        text = exif_info.get("date_full") or "2026  12  08"
        fsize = max(13, int(short * 0.030))
        font = _load_font("mono", fsize)
        glow_col = (255, 164, 42, 160)
        core_col = (255, 212, 118, 232)
        blur_r = max(1.4, fsize * 0.12)
    elif style == "led_dot":
        q = (exif_info.get("date_quartz") or "'26  12  08").replace("  ", "·")
        text = q
        fsize = max(14, int(short * 0.036))
        font = _load_font("mono_bold", fsize)
        glow_col = (255, 36, 20, 215)
        core_col = (255, 108, 72, 240)
        blur_r = max(2.2, fsize * 0.19)
    elif style == "autoboy_time":
        dq = exif_info.get("date_quartz") or "'26  12  08"
        hm = exif_info.get("time_hm") or "19:20"
        text = f"{dq}   {hm}"
        fsize = max(12, int(short * 0.029))
        font = _load_font("mono_bold", fsize)
        glow_col = (255, 92, 24, 185)
        core_col = (255, 178, 86, 235)
        blur_r = max(1.6, fsize * 0.14)
    elif style == "minimal_silver":
        text = exif_info.get("date_en") or "DEC 08, 2026"
        fsize = max(11, int(short * 0.024))
        font = _load_font("condensed", fsize)
        glow_col = (0, 0, 0, 120)
        core_col = (244, 244, 246, 224)
        blur_r = max(1.0, fsize * 0.08)
    else:
        return pil_img

    if fast:
        out = pil_img.copy()
        odraw = ImageDraw.Draw(out)
        bbox = odraw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        tx = max(8, w - tw - int(w * 0.045))
        ty = max(8, h - th - int(h * 0.045))
        odraw.text((tx + 1, ty + 1), text, font=font, fill=glow_col[:3])
        odraw.text((tx, ty), text, font=font, fill=core_col[:3])
        return out

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    bbox = odraw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = max(8, w - tw - int(w * 0.045))
    ty = max(8, h - th - int(h * 0.045))

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.text((tx, ty), text, font=font, fill=glow_col)
    glow = glow.filter(ImageFilter.GaussianBlur(radius=blur_r))

    odraw.text((tx, ty), text, font=font, fill=core_col)
    base = pil_img.convert("RGBA")
    out = Image.alpha_composite(Image.alpha_composite(base, glow), overlay)
    return out.convert("RGB")


# ==================== Factory Emulsion Codes & Shared Rebate Primitives ====================

def _resolve_factory_emulsion_code(style: str, stock_label: str) -> Tuple[str, str]:
    raw = (stock_label or "").lower()
    kodak = None
    if "portra 160" in raw or "p160" in raw:
        kodak = ("KODAK PORTRA 160", "5031")
    elif "portra 400" in raw or "p400" in raw:
        kodak = ("KODAK PORTRA 400", "5030")
    elif "portra 800" in raw or "p800" in raw:
        kodak = ("KODAK PORTRA 800", "5032")
    elif "gold" in raw:
        kodak = ("KODAK 200  GB", "5095")
    elif "ultramax" in raw:
        kodak = ("KODAK 400  GC", "5094")
    elif "colorplus" in raw:
        kodak = ("KODAK 200  VR", "5096")
    elif "ektar" in raw:
        kodak = ("KODAK EKTAR 100", "5029")
    elif "tri-x" in raw or "trix" in raw:
        kodak = ("KODAK 400TX", "5063")
    elif "tmax" in raw or "t-max" in raw:
        kodak = ("KODAK TMY-2  400", "5053")
    elif "ektachrome" in raw or "e100" in raw:
        kodak = ("KODAK EKTACHROME E100", "5012")
    elif "kodachrome" in raw:
        kodak = ("KODAK KODACHROME 64", "KR")

    fuji = None
    if "c200" in raw:
        fuji = ("FUJI 200", "CA-24")
    elif "superia" in raw or "x-tra" in raw or "xtra" in raw:
        fuji = ("FUJI SUPERIA 400", "CH-4")
    elif "400h" in raw:
        fuji = ("FUJI PRO 400H", "NHG II")
    elif "velvia" in raw:
        fuji = ("FUJI RVP 100", "RDP")
    elif "provia" in raw:
        fuji = ("FUJI RDP III", "100F")
    elif "acros" in raw:
        fuji = ("FUJI NEOPAN ACROS 100", "II")
    elif "natura" in raw:
        fuji = ("FUJI NATURA 1600", "NP")
    elif "eterna" in raw:
        fuji = ("FUJI ETERNA 500", "8573")

    cine = None
    if "800t" in raw:
        cine = ("CINESTILL 800T", "5219")
    elif "50d" in raw:
        cine = ("EASTMAN 5203", "50D")
    elif "250d" in raw:
        cine = ("EASTMAN 5207", "250D")
    elif "200t" in raw:
        cine = ("EASTMAN 5213", "200T")
    elif "500t" in raw:
        cine = ("EASTMAN 5219", "500T")
    elif "5247" in raw:
        cine = ("EASTMAN 5247 II", "ECN-2")

    ilford = None
    if "hp5" in raw:
        ilford = ("ILFORD HP5 PLUS", "400")
    elif "fp4" in raw:
        ilford = ("ILFORD FP4 PLUS", "125")

    if style == "kodak_35mm":
        return kodak or ("KODAK PORTRA 400", "5030")
    if style == "fuji_35mm":
        return fuji or ("FUJI SUPERIA 400", "CH-4")
    if style == "cinestill_ecn2":
        return cine or ("EASTMAN 5219  ECN-2", "KJ 19 8524")
    if style == "ilford_bw":
        return ilford or ("ILFORD HP5 PLUS", "400")
    if style == "xpan_pano":
        return kodak or fuji or ("FUJI TX-1  XPAN", "65x24")
    if style == "half_frame_135":
        return kodak or fuji or ("KODAK 200  GB", "5095")
    if style == "hasselblad_6x6":
        return kodak or ilford or ("KODAK 400TX", "6049")
    if style == "mamiya_6x7":
        return kodak or fuji or ("KODAK PORTRA 400", "6047")
    if style == "large_format_4x5":
        return kodak or ilford or ("KODAK 400TX", "4x5")
    return kodak or fuji or cine or ilford or ("KODAK 400", "5030")


def _draw_emulsion_text(
    base_rgba: Image.Image,
    text: str,
    xy: Tuple[float, float],
    ink_rgb: Tuple[int, int, int],
    font: ImageFont.FreeTypeFont,
    anchor: str = "lm",
    fast: bool = False,
) -> None:
    """Delicate luminous optical emulsion edge text (soft chemical glow + crisp core)."""
    r, g, b = ink_rgb
    if not fast:
        w, h = base_rgba.size
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.text(xy, text, font=font, fill=(r, g, b, 115), anchor=anchor)
        glow = glow.filter(ImageFilter.GaussianBlur(radius=max(1.2, font.size * 0.14)))
        base_rgba.alpha_composite(glow)
    d = ImageDraw.Draw(base_rgba)
    d.text(xy, text, font=font, fill=(r, g, b, 224), anchor=anchor)


def _draw_triangle(draw: ImageDraw.ImageDraw, cx: float, cy: float, size: float, point_right: bool, fill: Tuple[int, ...]) -> None:
    hh = size * 0.44
    hw = size * 0.48
    if point_right:
        pts = [(cx - hw, cy - hh), (cx + hw, cy), (cx - hw, cy + hh)]
    else:
        pts = [(cx + hw, cy - hh), (cx - hw, cy), (cx + hw, cy + hh)]
    draw.polygon(pts, fill=fill)


def _draw_dx_barcode(
    draw: ImageDraw.ImageDraw,
    x: float,
    cy: float,
    width: float,
    band_h: float,
    fill: Tuple[int, ...],
    seed: int,
) -> None:
    """Authentic ISO 1007 2-track 35mm optical DX edge barcode (clock + data tracks)."""
    clock_n = 24
    step = width / float(clock_n)
    clock_h = band_h * 0.34
    data_h = band_h * 0.44
    gap = band_h * 0.16
    top_y = cy - (clock_h + gap + data_h) * 0.5
    data_y = top_y + clock_h + gap

    for i in range(0, clock_n, 2):
        draw.rectangle([x + i * step, top_y, x + i * step + step * 0.72, top_y + clock_h], fill=fill)

    i = 0
    while i < clock_n:
        bit = ((abs(seed) >> (i % 15)) ^ (i * 3)) & 3
        if i == 0 or i == clock_n - 1:
            draw.rectangle([x + i * step, data_y, x + i * step + step * 0.90, data_y + data_h], fill=fill)
            i += 1
        elif bit in (0, 1):
            run = 2 if (bit == 1 and i + 2 < clock_n) else 1
            draw.rectangle([x + i * step, data_y, x + (i + run) * step - step * 0.22, data_y + data_h], fill=fill)
            i += run + 1
        else:
            i += 1


def _draw_hand_filed_edge(
    draw: ImageDraw.ImageDraw,
    left: float,
    top: float,
    w: float,
    h: float,
    roughness: float,
    seed: int,
    color: Tuple[int, int, int] = (8, 8, 8),
) -> None:
    steps = 64

    def _w(val: float) -> float:
        return abs(math.sin(val))

    top_pts = [(left - 2, top - 2)]
    bot_pts = [(left - 2, top + h + 2)]
    left_pts = [(left - 2, top - 2)]
    right_pts = [(left + w + 2, top - 2)]
    for i in range(steps + 1):
        t = i / float(steps)
        jt = roughness * (0.45 + 0.55 * _w(t * 23 + seed * 0.7) * _w(t * 7 + 1.3))
        jb = roughness * (0.45 + 0.55 * _w(t * 19 + seed * 1.1) * _w(t * 9 + 2.7))
        jl = roughness * (0.45 + 0.55 * _w(t * 21 + seed * 1.9) * _w(t * 6 + 0.9))
        jr = roughness * (0.45 + 0.55 * _w(t * 27 + seed * 2.3) * _w(t * 8 + 3.1))
        top_pts.append((left + w * t, top + jt))
        bot_pts.append((left + w * t, top + h - jb))
        left_pts.append((left + jl, top + h * t))
        right_pts.append((left + w - jr, top + h * t))
    top_pts.append((left + w + 2, top - 2))
    bot_pts.append((left + w + 2, top + h + 2))
    left_pts.append((left - 2, top + h + 2))
    right_pts.append((left + w + 2, top + h + 2))
    draw.polygon(top_pts, fill=color)
    draw.polygon(bot_pts, fill=color)
    draw.polygon(left_pts, fill=color)
    draw.polygon(right_pts, fill=color)


# ==================== EXIF Film Nameplate Composition (1:1 TRED App Spec) ====================

def _build_exif_plate_lines(
    stock_label: str,
    exif_info: Dict[str, str],
    *,
    signature: str = "",
    show_stock: bool = True,
    show_focal: bool = True,
    show_exposure: bool = True,
    show_date: bool = True,
) -> Tuple[str, str]:
    """
    1:1 TRED App White-Border EXIF Nameplate text builder:
    - Line 1: `<SIGNATURE>  ·  <STOCK>` (signature defaults to "TRED" if left blank!)
    - Line 2: Optional selectable `<FOCAL>  ·  <EXPOSURE>  ·  <DATE>` (empty if all unchecked!)
    """
    clean_sig = (signature or "").strip()[:28]
    brand = clean_sig if clean_sig else "TRED"
    clean_stock = (stock_label or "35MM FILM").strip().upper()
    if show_stock and clean_stock:
        line1 = f"{brand}  ·  {clean_stock}"
    else:
        line1 = brand

    meta_parts: List[str] = []
    if show_focal and exif_info.get("focal"):
        meta_parts.append(exif_info["focal"])
    if show_exposure and exif_info.get("exposure"):
        meta_parts.append(exif_info["exposure"])
    if show_date and exif_info.get("date_dot"):
        meta_parts.append(exif_info["date_dot"])
    line2 = "  ·  ".join(meta_parts)
    return line1, line2


def _draw_footer_plate(
    canvas: Image.Image,
    img_bottom: int,
    line1: str,
    line2: str,
    *,
    dark_bg: bool = False,
    leica_dot: bool = False,
) -> None:
    cw, ch = canvas.size
    footer_h = max(44, ch - img_bottom)
    cx = cw * 0.5
    base_size = int(max(13, min(52, min(cw, ch) * 0.0235)))
    max_w = cw * 0.88

    f1 = _font_for_text(line1, "mono_bold", base_size)
    draw = ImageDraw.Draw(canvas)
    bb1 = draw.textbbox((0, 0), line1, font=f1)
    w1 = bb1[2] - bb1[0]
    if w1 > max_w and w1 > 1:
        f1 = _font_for_text(line1, "mono_bold", max(11, int(base_size * (max_w / w1))))
        bb1 = draw.textbbox((0, 0), line1, font=f1)
        w1 = bb1[2] - bb1[0]

    fg1 = (232, 232, 236) if dark_bg else (22, 22, 26)
    fg2 = (146, 148, 156) if dark_bg else (118, 118, 126)

    mid_y = img_bottom + footer_h * 0.50
    dot_r = max(3, int(base_size * 0.28))

    if not line2:
        if leica_dot:
            dx = cx - w1 * 0.5 - dot_r * 2.4
            draw.ellipse([dx - dot_r, mid_y - dot_r, dx + dot_r, mid_y + dot_r], fill=(214, 34, 34))
        draw.text((cx, mid_y), line1, font=f1, fill=fg1, anchor="mm")
    else:
        s2 = max(10, int(base_size * 0.72))
        f2 = _font_for_text(line2, "mono", s2)
        bb2 = draw.textbbox((0, 0), line2, font=f2)
        w2 = bb2[2] - bb2[0]
        if w2 > max_w and w2 > 1:
            f2 = _font_for_text(line2, "mono", max(9, int(s2 * (max_w / w2))))
        gap = base_size * 0.98
        y1 = mid_y - gap * 0.52
        y2 = mid_y + gap * 0.66
        if leica_dot:
            dx = cx - w1 * 0.5 - dot_r * 2.4
            draw.ellipse([dx - dot_r, y1 - dot_r, dx + dot_r, y1 + dot_r], fill=(214, 34, 34))
        draw.text((cx, y1), line1, font=f1, fill=fg1, anchor="mm")
        draw.text((cx, y2), line2, font=f2, fill=fg2, anchor="mm")


# ==================== White / Instant / Museum / Cinema Borders ====================

def _render_gallery_white(
    source: Image.Image,
    *,
    plate_enabled: bool,
    line1: str,
    line2: str,
    leica_dot: bool = False,
    paper_bg: Tuple[int, int, int] = (255, 255, 255),
) -> Image.Image:
    """1:1 port of TRED App applyGalleryWhiteBorder with aspect-adaptive archival proportions."""
    w, h = source.size
    ratio = w / float(max(h, 1))
    if ratio >= 1.95:
        side = max(24, int(round(w * 0.036)))
        cw = w + side * 2
        ch = max(int(round(cw * 0.75)), h + int(round(w * 0.14)) * 2)
    elif ratio > 1.06:
        side = max(18, int(round(w * 0.026)))
        sq = w + side * 2
        cw = sq
        ch = max(sq, h + side * 2)
    elif ratio >= 0.94:
        pad = max(28, int(round(max(w, h) * 0.075)))
        cw, ch = w + pad * 2, h + pad * 2
    elif ratio >= 0.82:
        vp = max(18, int(round(h * 0.026)))
        sq = h + vp * 2
        cw, ch = max(sq, w + vp * 2), sq
    else:
        vp = max(22, int(round(h * 0.034)))
        ch = h + vp * 2
        min_s = max(24, int(round(w * 0.058)))
        cw = max(int(round(ch * 0.80)), w + min_s * 2)

    min_plate = max(72, int(round(min(cw, ch) * 0.115))) if plate_enabled else 0
    base_top = (ch - h) // 2
    if plate_enabled and base_top < min_plate:
        ch += min_plate - base_top
        top_off = base_top
    elif plate_enabled:
        top_off = max(int(min(cw, ch) * 0.026), int(round((ch - h) * 0.43)))
    else:
        top_off = (ch - h) // 2

    canvas = Image.new("RGB", (cw, ch), paper_bg)
    left = (cw - w) // 2
    canvas.paste(source, (left, top_off))
    if plate_enabled:
        _draw_footer_plate(canvas, top_off + h, line1, line2, dark_bg=False, leica_dot=leica_dot)
    return canvas


def _render_polaroid_frame(
    source: Image.Image,
    *,
    dark: bool,
    instax: bool,
    plate_enabled: bool,
    line1: str,
    line2: str,
) -> Image.Image:
    """Authentic Polaroid SX-70 / 600 (White or Matte Black) & Instax Mini frames."""
    w, h = source.size
    short = min(w, h)
    if instax:
        side = max(18, int(round(short * 0.062)))
        top = max(20, int(round(short * 0.068)))
        chin = max(64, int(round(short * 0.215)))
        bg = (250, 249, 244)
    elif dark:
        side = max(22, int(round(short * 0.068)))
        top = max(24, int(round(short * 0.072)))
        chin = max(78, int(round(short * 0.238)))
        bg = (18, 18, 20)
    else:
        side = max(22, int(round(short * 0.068)))
        top = max(24, int(round(short * 0.072)))
        chin = max(78, int(round(short * 0.242)))
        bg = (248, 246, 240)

    cw = w + side * 2
    ch = h + top + chin
    canvas = Image.new("RGB", (cw, ch), bg)
    draw = ImageDraw.Draw(canvas)

    # Subtle recessed emulsion bevel around inner photo window
    bevel = max(2, int(short * 0.0045))
    bcol = (6, 6, 7) if dark else (224, 221, 214)
    draw.rectangle([side - bevel, top - bevel, side + w + bevel, top + h + bevel], fill=bcol)
    canvas.paste(source, (side, top))

    # Authentic bottom chemical pod ridge line
    ridge_y = ch - int(chin * 0.13)
    rcol = (34, 34, 38) if dark else (234, 231, 224)
    draw.line([int(side * 0.6), ridge_y, cw - int(side * 0.6), ridge_y], fill=rcol, width=max(1, int(short * 0.0018)))

    if plate_enabled:
        _draw_footer_plate(canvas, top + h, line1, line2, dark_bg=dark, leica_dot=False)
    return canvas


def _render_fp100c_peel(source: Image.Image) -> Image.Image:
    """Fuji FP-100C iconic peel-apart instant film rough chemical black & white border."""
    w, h = source.size
    short = min(w, h)
    pad_x = max(26, int(round(short * 0.078)))
    pad_top = max(28, int(round(short * 0.085)))
    pad_bot = max(34, int(round(short * 0.105)))
    cw, ch = w + pad_x * 2, h + pad_top + pad_bot

    canvas = Image.new("RGB", (cw, ch), (14, 13, 13))
    draw = ImageDraw.Draw(canvas)
    # Chemical developer pull tab bands on left/right + white peel streaks
    tab_col = (232, 228, 218)
    draw.rectangle([0, 0, int(pad_x * 0.24), ch], fill=tab_col)
    draw.rectangle([cw - int(pad_x * 0.24), 0, cw, ch], fill=tab_col)
    canvas.paste(source, (pad_x, pad_top))
    _draw_hand_filed_edge(draw, pad_x, pad_top, w, h, short * 0.013, seed=100, color=(14, 13, 13))
    # Subtle chemical pull-strip mark at bottom
    f = _load_font("condensed", max(10, int(pad_bot * 0.22)))
    draw.text((pad_x, ch - int(pad_bot * 0.42)), "FUJIFILM  FP-100C  PEEL-APART", font=f, fill=(142, 138, 130))
    return canvas


def _render_wet_print_deckle(
    source: Image.Image,
    *,
    plate_enabled: bool,
    line1: str,
    line2: str,
) -> Image.Image:
    """Handmade darkroom cotton-rag wet-print paper with organic deckle edge & subtle embossing."""
    w, h = source.size
    short = min(w, h)
    pad = max(32, int(round(short * 0.095)))
    extra_bot = max(46, int(round(short * 0.085))) if plate_enabled else 0
    cw, ch = w + pad * 2, h + pad * 2 + extra_bot

    # Warm archival cotton rag paper base
    canvas = Image.new("RGB", (cw, ch), (244, 240, 232))
    draw = ImageDraw.Draw(canvas)
    # Soft darkroom easel frame line
    im_x, im_y = pad, pad
    margin = max(4, int(short * 0.008))
    draw.rectangle([im_x - margin, im_y - margin, im_x + w + margin, im_y + h + margin], fill=(22, 21, 20))
    canvas.paste(source, (im_x, im_y))
    _draw_hand_filed_edge(draw, im_x, im_y, w, h, short * 0.0075, seed=77, color=(22, 21, 20))
    if plate_enabled:
        _draw_footer_plate(canvas, im_y + h + margin, line1, line2, dark_bg=False, leica_dot=False)
    return canvas


def _render_cinema_239(
    source: Image.Image,
    *,
    plate_enabled: bool,
    line1: str,
    line2: str,
) -> Image.Image:
    """Anamorphic 2.39:1 theatrical letterbox with crisp matte-black cinema bars & optional footer."""
    w, h = source.size
    bar_h = max(48, int(round(h * 0.145)))
    cw, ch = w, h + bar_h * 2
    canvas = Image.new("RGB", (cw, ch), (7, 7, 8))
    canvas.paste(source, (0, bar_h))
    if plate_enabled:
        _draw_footer_plate(canvas, bar_h + h, line1, line2, dark_bg=True, leica_dot=False)
    return canvas


# ==================== 1:1 Authentic Film Rebate Black Borders ====================

def _render_35mm_rebate(
    source: Image.Image,
    style: str,
    stock_label: str,
    frame_number: int,
    base_rgb: Tuple[int, int, int],
    ink_rgb: Tuple[int, int, int],
    is_cinema: bool = False,
    force_portrait: bool = False,
    is_xpan: bool = False,
    fast: bool = False,
) -> Image.Image:
    """1:1 port of FilmRebateRenderer.render35mmSprocketRebate (KS-1870/BH-1866 + outer rail + DX barcode)."""
    w, h = source.size
    vertical = force_portrait or (not is_xpan and h > w)
    short = min(w, h)
    rail_pad = max(56, int(round(short * (0.215 if is_xpan else 0.172))))
    inter_pad = max(14, int(round(short * 0.036)))

    cw = w + rail_pad * 2 if vertical else w + inter_pad * 2
    ch = h + inter_pad * 2 if vertical else h + rail_pad * 2
    canvas = Image.new("RGBA", (cw, ch), (*base_rgb, 255))

    img_l = rail_pad if vertical else inter_pad
    img_t = inter_pad if vertical else rail_pad

    # Rounded mechanical film-gate aperture
    gate_r = max(2, int(short * 0.0052))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=gate_r, fill=255)
    canvas.paste(source.convert("RGBA"), (img_l, img_t), mask)

    draw = ImageDraw.Draw(canvas)
    perf_count = 14 if is_xpan else 8
    span = ch if vertical else cw
    pitch = span / float(perf_count)
    perf_along = pitch * (0.44 if is_cinema else 0.415)
    perf_across = rail_pad * (0.44 if is_cinema else 0.495)
    perf_r = max(2, int(min(perf_along, perf_across) * (0.40 if is_cinema else 0.23)))
    hole_start = rail_pad * 0.375

    hole_fill = (234, 230, 222, 255)
    hole_rim = (28, 26, 24, 200)
    rim_w = max(1, int(rail_pad * 0.015))

    for i in range(perf_count):
        center = (i + 0.5) * pitch
        if vertical:
            ty = center - perf_along * 0.5
            lx = hole_start
            rx = cw - hole_start - perf_across
            draw.rounded_rectangle([lx, ty, lx + perf_across, ty + perf_along], radius=perf_r, fill=hole_fill, outline=hole_rim, width=rim_w)
            draw.rounded_rectangle([rx, ty, rx + perf_across, ty + perf_along], radius=perf_r, fill=hole_fill, outline=hole_rim, width=rim_w)
        else:
            lx = center - perf_along * 0.5
            ty = hole_start
            by = ch - hole_start - perf_across
            draw.rounded_rectangle([lx, ty, lx + perf_along, ty + perf_across], radius=perf_r, fill=hole_fill, outline=hole_rim, width=rim_w)
            draw.rounded_rectangle([lx, by, lx + perf_along, by + perf_across], radius=perf_r, fill=hole_fill, outline=hole_rim, width=rim_w)

    emul_name, emul_code = _resolve_factory_emulsion_code(style, stock_label)
    t_sz = max(10, int(rail_pad * 0.168))
    font = _load_font("condensed", t_sz)
    outer_c = rail_pad * 0.195
    stock_txt = f"{emul_name}   {emul_code}"
    f_str = str(frame_number)
    fa_str = f"{frame_number}A"
    tri_sz = t_sz * 0.62
    dx_col = (*ink_rgb, 180)
    tri_col = (*ink_rgb, 215)

    if vertical:
        # Render horizontal strip overlays then rotate cleanly 90° for left & right rails
        rail_l = Image.new("RGBA", (ch, rail_pad), (0, 0, 0, 0))
        _draw_emulsion_text(rail_l, stock_txt, (ch * 0.5, outer_c), ink_rgb, font, anchor="mm", fast=fast)
        canvas.alpha_composite(rail_l.rotate(90, expand=True), (0, 0))

        rail_r = Image.new("RGBA", (ch, rail_pad), (0, 0, 0, 0))
        dr_r = ImageDraw.Draw(rail_r)
        ry = rail_pad - outer_c
        x1 = ch * 0.20
        _draw_triangle(dr_r, x1 - tri_sz * 1.15, ry, tri_sz, True, tri_col)
        _draw_emulsion_text(rail_r, f_str, (x1, ry), ink_rgb, font, anchor="lm", fast=fast)
        _draw_dx_barcode(dr_r, ch * 0.34, ry, ch * 0.28, t_sz * 0.85, dx_col, frame_number * 17 + hash(emul_code))
        x2 = ch * 0.72
        _draw_triangle(dr_r, x2 - tri_sz * 1.15, ry, tri_sz, True, tri_col)
        _draw_emulsion_text(rail_r, fa_str, (x2, ry), ink_rgb, font, anchor="lm", fast=fast)
        canvas.alpha_composite(rail_r.rotate(-90, expand=True), (cw - rail_pad, 0))
    else:
        sx = img_l + w * 0.06
        _draw_emulsion_text(canvas, stock_txt, (sx, outer_c), ink_rgb, font, anchor="lm", fast=fast)
        bb = draw.textbbox((0, 0), stock_txt, font=font)
        tw = bb[2] - bb[0]
        _draw_dx_barcode(draw, max(sx + tw + rail_pad * 0.35, cw * 0.56), outer_c, cw * 0.28, t_sz * 0.85, dx_col, frame_number * 13 + hash(emul_code))

        bot_c = ch - outer_c
        bx1 = img_l + w * 0.14
        _draw_triangle(draw, bx1 - tri_sz * 1.15, bot_c, tri_sz, True, tri_col)
        _draw_emulsion_text(canvas, f_str, (bx1, bot_c), ink_rgb, font, anchor="lm", fast=fast)
        _draw_emulsion_text(canvas, emul_name, (cw * 0.5, bot_c), ink_rgb, font, anchor="mm", fast=fast)
        bx2 = img_l + w * 0.82
        _draw_triangle(draw, bx2 - tri_sz * 1.15, bot_c, tri_sz, True, tri_col)
        _draw_emulsion_text(canvas, fa_str, (bx2, bot_c), ink_rgb, font, anchor="lm", fast=fast)

    return canvas.convert("RGB")


def _render_hasselblad_6x6(source: Image.Image, stock_label: str, frame_number: int) -> Image.Image:
    w, h = source.size
    short = min(w, h)
    side = max(22, int(round(short * 0.052)))
    tb = max(30, int(round(short * 0.070)))
    cw, ch = w + side * 2, h + tb * 2
    canvas = Image.new("RGBA", (cw, ch), (9, 9, 9, 255))
    canvas.paste(source.convert("RGBA"), (side, tb))
    draw = ImageDraw.Draw(canvas)

    # Dual Hasselblad A12 V-notches on left edge
    nd = max(6.0, short * 0.0145)
    nh = nd * 0.72
    for frac in (0.145, 0.215):
        cy = tb + h * frac
        draw.polygon([(side - 2, cy - nh), (side + nd, cy), (side - 2, cy + nh)], fill=(9, 9, 9, 255))

    _draw_hand_filed_edge(draw, side, tb, w, h, short * 0.0042, seed=66, color=(9, 9, 9))
    emul_name, emul_code = _resolve_factory_emulsion_code("hasselblad_6x6", stock_label)
    t_sz = max(10, int(tb * 0.26))
    font = _load_font("condensed", t_sz)
    ink = (218, 198, 152)
    _draw_emulsion_text(canvas, f"120  {emul_name}  {emul_code}", (side + short * 0.02, tb * 0.5), ink, font, anchor="lm")

    f120 = str(((frame_number - 1) % 12) + 1)
    bot_cy = ch - tb * 0.5
    rx = side + w - short * 0.06
    _draw_emulsion_text(canvas, f120, (rx, bot_cy), ink, font, anchor="rm")
    _draw_triangle(draw, rx + t_sz * 0.7, bot_cy, t_sz * 0.58, True, (*ink, 215))
    return canvas.convert("RGB")


def _render_mamiya_6x7(source: Image.Image, stock_label: str, frame_number: int) -> Image.Image:
    w, h = source.size
    short = min(w, h)
    side = max(20, int(round(short * 0.048)))
    rail = max(36, int(round(short * 0.086)))
    cw, ch = w + side * 2, h + rail * 2
    canvas = Image.new("RGBA", (cw, ch), (11, 10, 9, 255))
    canvas.paste(source.convert("RGBA"), (side, rail))
    draw = ImageDraw.Draw(canvas)
    _draw_hand_filed_edge(draw, side, rail, w, h, short * 0.0048, seed=120, color=(11, 10, 9))

    emul_name, emul_code = _resolve_factory_emulsion_code("mamiya_6x7", stock_label)
    t_sz = max(11, int(rail * 0.25))
    font = _load_font("condensed", t_sz)
    ink = (228, 172, 72)
    f120 = ((frame_number - 1) % 10) + 1
    _draw_emulsion_text(canvas, f"{emul_name}   {emul_code}   120", (cw * 0.5, rail * 0.5), ink, font, anchor="mm")
    bot_cy = ch - rail * 0.5
    _draw_emulsion_text(canvas, emul_name, (cw * 0.5, bot_cy), ink, font, anchor="mm")
    _draw_triangle(draw, side + w * 0.12 - t_sz, bot_cy, t_sz * 0.56, False, (*ink, 215))
    _draw_emulsion_text(canvas, str(f120), (side + w * 0.12, bot_cy), ink, font, anchor="lm")
    _draw_emulsion_text(canvas, str(f120 + 1), (side + w * 0.86, bot_cy), ink, font, anchor="rm")
    _draw_triangle(draw, side + w * 0.86 + t_sz, bot_cy, t_sz * 0.56, True, (*ink, 215))
    return canvas.convert("RGB")


def _render_large_format_4x5(source: Image.Image, stock_label: str, frame_number: int) -> Image.Image:
    w, h = source.size
    short = min(w, h)
    pad = max(30, int(round(short * 0.070)))
    top_ex = max(10, int(round(short * 0.024)))
    cw, ch = w + pad * 2, h + pad * 2 + top_ex
    canvas = Image.new("RGBA", (cw, ch), (8, 8, 9, 255))
    im_l, im_t = pad, pad + top_ex
    canvas.paste(source.convert("RGBA"), (im_l, im_t))
    draw = ImageDraw.Draw(canvas)

    # 4 corner film-holder retention clips
    cw_c, ch_c = short * 0.022, short * 0.011
    blk = (8, 8, 9, 255)
    draw.rectangle([im_l - 2, im_t - 2, im_l + cw_c, im_t + ch_c], fill=blk)
    draw.rectangle([im_l + w - cw_c, im_t - 2, im_l + w + 2, im_t + ch_c], fill=blk)
    draw.rectangle([im_l - 2, im_t + h - ch_c, im_l + cw_c, im_t + h + 2], fill=blk)
    draw.rectangle([im_l + w - cw_c, im_t + h - ch_c, im_l + w + 2, im_t + h + 2], fill=blk)

    # Tactile top-right sheet-film darkroom notch code
    nbx = cw - pad * 1.45
    nr = max(5.0, pad * 0.135)
    nc = (232, 228, 220, 255)
    draw.ellipse([nbx - nr * 5.4, -nr, nbx - nr * 3.4, nr], fill=nc)
    draw.polygon([(nbx - nr * 2.8, 0), (nbx - nr * 1.9, nr * 1.15), (nbx - nr * 1.0, 0)], fill=nc)
    draw.ellipse([nbx - nr * 0.5, -nr, nbx + nr * 1.5, nr], fill=nc)

    emul_name, _ = _resolve_factory_emulsion_code("large_format_4x5", stock_label)
    t_sz = max(10, int(pad * 0.23))
    font = _load_font("condensed", t_sz)
    _draw_emulsion_text(canvas, f"4x5  {emul_name}  #{frame_number:02d}", (im_l, im_t - pad * 0.42), (212, 202, 180), font, anchor="lm")
    return canvas.convert("RGB")


def _render_darkroom_filed(source: Image.Image) -> Image.Image:
    w, h = source.size
    short = min(w, h)
    pad = max(22, int(round(short * 0.048)))
    cw, ch = w + pad * 2, h + pad * 2
    canvas = Image.new("RGB", (cw, ch), (8, 8, 8))
    canvas.paste(source, (pad, pad))
    draw = ImageDraw.Draw(canvas)
    _draw_hand_filed_edge(draw, pad, pad, w, h, short * 0.0115, seed=1954, color=(8, 8, 8))
    draw.rectangle([int(pad * 0.72), int(pad * 0.72), cw - int(pad * 0.72), ch - int(pad * 0.72)], outline=(34, 33, 31), width=1)
    return canvas


def _render_contact_sheet(source: Image.Image, stock_label: str, frame_number: int) -> Image.Image:
    w, h = source.size
    short = min(w, h)
    side = max(24, int(round(short * 0.065)))
    top = max(38, int(round(short * 0.100)))
    bot = max(34, int(round(short * 0.090)))
    cw, ch = w + side * 2, h + top + bot
    canvas = Image.new("RGBA", (cw, ch), (12, 12, 13, 255))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([side - 3, top - 3, side + w + 3, top + h + 3], outline=(72, 70, 66, 255), width=1)
    canvas.paste(source.convert("RGBA"), (side, top))

    # Red grease-pencil crop marks
    arm = short * 0.034
    off = short * 0.012
    gw = max(2, int(short * 0.005))
    gc = (216, 56, 46, 210)
    draw.line([side - off, top - off, side - off + arm, top - off], fill=gc, width=gw)
    draw.line([side - off, top - off, side - off, top - off + arm], fill=gc, width=gw)
    draw.line([side + w + off, top + h + off, side + w + off - arm, top + h + off], fill=gc, width=gw)
    draw.line([side + w + off, top + h + off, side + w + off, top + h + off - arm], fill=gc, width=gw)

    emul_name, emul_code = _resolve_factory_emulsion_code("contact_sheet", stock_label)
    t_sz = max(10, int(top * 0.24))
    font = _load_font("condensed", t_sz)
    _draw_emulsion_text(canvas, f"PROOF  #{frame_number:02d}A", (side, top * 0.52), (214, 210, 200), font, anchor="lm")
    draw.text((side + w, top * 0.52), f"{emul_name}  {emul_code}", font=font, fill=(166, 162, 154, 210), anchor="rm")
    draw.text((side, ch - bot * 0.45), f"CONTACT SHEET  {frame_number:02d}/36", font=font, fill=(166, 162, 154, 210), anchor="lm")
    return canvas.convert("RGB")


def _render_leica_double_line(
    source: Image.Image,
    *,
    plate_enabled: bool,
    line1: str,
    line2: str,
) -> Image.Image:
    """Archival fine-art gallery matte with refined double-hairline charcoal ink border."""
    w, h = source.size
    short = min(w, h)
    pad_x = max(34, int(round(short * 0.105)))
    pad_t = max(34, int(round(short * 0.105)))
    pad_b = max(78, int(round(short * 0.175))) if plate_enabled else pad_t
    cw, ch = w + pad_x * 2, h + pad_t + pad_b
    canvas = Image.new("RGB", (cw, ch), (250, 248, 243))
    draw = ImageDraw.Draw(canvas)
    canvas.paste(source, (pad_x, pad_t))
    g1 = max(4, int(short * 0.011))
    g2 = max(8, int(short * 0.020))
    draw.rectangle([pad_x - g1, pad_t - g1, pad_x + w + g1, pad_t + h + g1], outline=(58, 56, 52), width=1)
    draw.rectangle([pad_x - g2, pad_t - g2, pad_x + w + g2, pad_t + h + g2], outline=(188, 182, 172), width=1)
    if plate_enabled:
        _draw_footer_plate(canvas, pad_t + h + g2, line1, line2, dark_bg=False, leica_dot=False)
    return canvas


def _render_slide_mount(
    source: Image.Image,
    *,
    stock_label: str,
    frame_number: int,
    plate_enabled: bool,
    line1: str,
    line2: str,
) -> Image.Image:
    """Classic 135 reversal transparency cardboard/plastic slide mount (Fujichrome / Kodachrome)."""
    w, h = source.size
    short = min(w, h)
    pad_x = max(36, int(round(short * 0.11)))
    pad_t = max(44, int(round(short * 0.13)))
    pad_b = max(68, int(round(short * 0.165))) if plate_enabled else pad_t
    cw, ch = w + pad_x * 2, h + pad_t + pad_b
    canvas = Image.new("RGB", (cw, ch), (239, 236, 229))
    draw = ImageDraw.Draw(canvas)

    # Molded plastic mount outer lip & inner recessed aperture shadow
    draw.rectangle([4, 4, cw - 5, ch - 5], outline=(206, 202, 194), width=2)
    bev = max(4, int(short * 0.010))
    draw.rounded_rectangle(
        [pad_x - bev, pad_t - bev, pad_x + w + bev, pad_t + h + bev],
        radius=max(4, int(short * 0.014)),
        fill=(28, 27, 26),
    )
    canvas.paste(source, (pad_x, pad_t))

    # Top embossed slide-mount label + red index stripe
    f_top = _load_font("mono_bold", max(11, int(pad_t * 0.24)))
    s_tag = (stock_label or "CHROME 100").upper()[:22]
    draw.rectangle([pad_x, int(pad_t * 0.38), pad_x + max(18, int(w * 0.055)), int(pad_t * 0.56)], fill=(198, 42, 34))
    draw.text((pad_x + max(24, int(w * 0.075)), int(pad_t * 0.47)), f"SLIDE MOUNT  ·  {s_tag}", font=f_top, fill=(76, 74, 70), anchor="lm")
    draw.text((pad_x + w, int(pad_t * 0.47)), f"#{frame_number:02d}", font=f_top, fill=(138, 134, 126), anchor="rm")

    if plate_enabled:
        _draw_footer_plate(canvas, pad_t + h + bev, line1, line2, dark_bg=False, leica_dot=False)
    return canvas


def _render_super8_rebate(source: Image.Image, stock_label: str, frame_number: int) -> Image.Image:
    """Kodak Super-8 8mm motion-picture frame with iconic single large left sprocket perforation."""
    w, h = source.size
    short = min(w, h)
    left_rail = max(58, int(round(short * 0.195)))
    right_rail = max(18, int(round(short * 0.045)))
    tb_pad = max(18, int(round(short * 0.045)))
    cw, ch = w + left_rail + right_rail, h + tb_pad * 2
    canvas = Image.new("RGBA", (cw, ch), (12, 10, 8, 255))

    gate_r = max(4, int(short * 0.015))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=gate_r, fill=255)
    canvas.paste(source.convert("RGBA"), (left_rail, tb_pad), mask)

    draw = ImageDraw.Draw(canvas)
    # Single large Super-8 center-left perforation
    pw = left_rail * 0.36
    ph = h * 0.28
    px = left_rail * 0.44
    py = (ch - ph) * 0.5
    draw.rounded_rectangle(
        [px, py, px + pw, py + ph],
        radius=max(3, int(pw * 0.25)),
        fill=(236, 232, 224, 255),
        outline=(30, 28, 26, 210),
        width=2,
    )
    # Vertical amber Super-8 stock code on far left edge
    f_sz = max(10, int(left_rail * 0.15))
    font = _load_font("condensed", f_sz)
    emul_name, _ = _resolve_factory_emulsion_code("cinestill_ecn2", stock_label)
    strip = Image.new("RGBA", (ch, left_rail), (0, 0, 0, 0))
    _draw_emulsion_text(strip, f"SUPER 8   {emul_name}   #{frame_number:03d}", (ch * 0.5, left_rail * 0.20), (232, 152, 58), font, anchor="mm", fast=True)
    canvas.alpha_composite(strip.rotate(90, expand=True), (0, 0))
    return canvas.convert("RGB")


def _render_kodak_120_gold(source: Image.Image, stock_label: str, frame_number: int) -> Image.Image:
    """Classic Kodak 120 Safety Film warm amber double-track medium format border."""
    w, h = source.size
    short = min(w, h)
    side = max(18, int(round(short * 0.042)))
    rail = max(40, int(round(short * 0.095)))
    cw, ch = w + side * 2, h + rail * 2
    canvas = Image.new("RGBA", (cw, ch), (13, 10, 7, 255))
    canvas.paste(source.convert("RGBA"), (side, rail))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([side - 1, rail - 1, side + w, rail + h], outline=(38, 30, 20, 255), width=1)

    emul_name, emul_code = _resolve_factory_emulsion_code("kodak_35mm", stock_label)
    t_sz = max(10, int(rail * 0.24))
    font = _load_font("condensed", t_sz)
    ink = (238, 178, 68)
    _draw_emulsion_text(canvas, f"KODAK  SAFETY  FILM   {emul_code}", (side + w * 0.02, rail * 0.50), ink, font, anchor="lm", fast=True)
    _draw_emulsion_text(canvas, f"▶  {((frame_number - 1) % 12) + 1}", (side + w * 0.98, rail * 0.50), ink, font, anchor="rm", fast=True)
    _draw_emulsion_text(canvas, f"{emul_name}   ·   120", (cw * 0.5, ch - rail * 0.50), ink, font, anchor="mm", fast=True)
    return canvas.convert("RGB")


# ==================== Unified Public Dispatcher ====================

def apply_frame_and_date(
    pil_img: Image.Image,
    *,
    frame_style: str = "off",
    date_stamp_style: str = "off",
    stock_label: str = "",
    exif_info: Optional[Dict[str, str]] = None,
    plate_enabled: bool = True,
    signature: str = "",
    show_stock: bool = True,
    show_focal: bool = True,
    show_exposure: bool = True,
    show_date: bool = True,
    frame_number: int = 12,
    fast: bool = False,
) -> Image.Image:
    """Apply vintage date stamp (on photo) + any of 24 film rebates / Polaroid / gallery white EXIF frames."""
    ex = exif_info or {}
    img = pil_img
    if date_stamp_style and date_stamp_style != "off":
        img = apply_date_stamp(img, date_stamp_style, ex, fast=fast)

    st = (frame_style or "off").lower()
    if st == "off":
        return img

    line1, line2 = _build_exif_plate_lines(
        stock_label,
        ex,
        signature=signature,
        show_stock=show_stock,
        show_focal=show_focal,
        show_exposure=show_exposure,
        show_date=show_date,
    )

    if st == "gallery_white":
        return _render_gallery_white(img, plate_enabled=plate_enabled, line1=line1, line2=line2, leica_dot=False)
    if st == "leica_museum":
        return _render_gallery_white(img, plate_enabled=plate_enabled, line1=line1, line2=line2, leica_dot=True, paper_bg=(252, 251, 248))
    if st == "leica_double_line":
        return _render_leica_double_line(img, plate_enabled=plate_enabled, line1=line1, line2=line2)
    if st == "fuji_velvia_slide":
        return _render_slide_mount(img, stock_label=stock_label, frame_number=frame_number, plate_enabled=plate_enabled, line1=line1, line2=line2)
    if st == "polaroid_white":
        return _render_polaroid_frame(img, dark=False, instax=False, plate_enabled=plate_enabled, line1=line1, line2=line2)
    if st == "instax_mini":
        return _render_polaroid_frame(img, dark=False, instax=True, plate_enabled=plate_enabled, line1=line1, line2=line2)
    if st == "polaroid_black":
        return _render_polaroid_frame(img, dark=True, instax=False, plate_enabled=plate_enabled, line1=line1, line2=line2)
    if st == "fuji_fp100c_peel":
        return _render_fp100c_peel(img)
    if st == "wet_print_deckle":
        return _render_wet_print_deckle(img, plate_enabled=plate_enabled, line1=line1, line2=line2)
    if st == "cinema_239":
        return _render_cinema_239(img, plate_enabled=plate_enabled, line1=line1, line2=line2)

    # 1:1 Film Rebate Black Borders
    if st == "kodak_35mm":
        return _render_35mm_rebate(img, st, stock_label, frame_number, (12, 10, 8), (228, 162, 62), fast=fast)
    if st == "fuji_35mm":
        return _render_35mm_rebate(img, st, stock_label, frame_number, (10, 12, 10), (176, 214, 114), fast=fast)
    if st == "cinestill_ecn2":
        return _render_35mm_rebate(img, st, stock_label, frame_number, (13, 9, 8), (232, 124, 62), is_cinema=True, fast=fast)
    if st == "ilford_bw":
        return _render_35mm_rebate(img, st, stock_label, frame_number, (11, 11, 12), (218, 216, 210), fast=fast)
    if st == "xpan_pano":
        return _render_35mm_rebate(img, st, stock_label, frame_number, (10, 10, 9), (226, 174, 78), is_xpan=True, fast=fast)
    if st == "half_frame_135":
        return _render_35mm_rebate(img, st, stock_label, frame_number, (11, 10, 9), (226, 166, 68), force_portrait=True, fast=fast)
    if st == "kodak_super8":
        return _render_super8_rebate(img, stock_label, frame_number)
    if st == "hasselblad_6x6":
        return _render_hasselblad_6x6(img, stock_label, frame_number)
    if st == "mamiya_6x7":
        return _render_mamiya_6x7(img, stock_label, frame_number)
    if st == "kodak_120_gold":
        return _render_kodak_120_gold(img, stock_label, frame_number)
    if st == "large_format_4x5":
        return _render_large_format_4x5(img, stock_label, frame_number)
    if st == "darkroom_filed":
        return _render_darkroom_filed(img)
    if st == "contact_sheet":
        return _render_contact_sheet(img, stock_label, frame_number)

    return img
