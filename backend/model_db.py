"""
Canon camera ModelID & regional alias (PowerShot / IXUS / SD / ELPH / IXY) matching database.
Maps Canon EXIF MakerNote fingerprints accurately to official CHDK platform slugs.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

# Verified CanonModelID (MakerNote 0x0010) -> CHDK platform slug for high-demand CCD/HS models
MODEL_ID_MAP: Dict[int, str] = {
    0x02870000: "sx210is",
    0x03030000: "sx220hs",
    0x03020000: "sx230hs",
    0x03110000: "sx240hs",
    0x03100000: "sx260hs",
    0x03330000: "sx280hs",
    0x02610000: "sx200is",
    0x02720000: "sx120is",
    0x02920000: "sx130is",
    0x03070000: "sx150is",
    0x03180000: "sx160is",
    0x02700000: "g11",
    0x02950000: "g12",
    0x03080000: "g1x",
    0x03220000: "g15",
    0x03340000: "g16",
    0x02710000: "s90",
    0x02940000: "s95",
    0x03090000: "s100",
    0x03210000: "s110",
    0x02560000: "ixus100_sd780",
    0x02650000: "ixus120_sd940",
    0x02860000: "ixus130_sd1400",
    0x02980000: "ixus115_elph100hs",
    0x02990000: "ixus220_elph300hs",
    0x03040000: "ixus230_elph310hs",
    0x03140000: "ixus240_elph320hs",
    0x02550000: "ixus95_sd1200",
    0x02660000: "ixus200_sd980",
    0x02850000: "ixus210_sd3500",
    0x02900000: "ixus1000_sd4500",
    0x02440000: "ixus870_sd880",
    0x02450000: "ixus980_sd990",
    0x02570000: "ixus110_sd960",
    0x02680000: "a480",
    0x02810000: "a495",
    0x02820000: "a490",
    0x02960000: "a1200",
    0x02970000: "a2200",
    0x03120000: "a2300",
    0x03130000: "a2400",
    0x03270000: "a2500",
}

# Complete verified 3-region naming table for ALL 52 Canon IXUS / ELPH·SD / IXY platforms in CHDK
# cn = 中国/欧洲/亚太版 (IXUS), us = 美版/北美版 (PowerShot SD / ELPH), jp = 日版 (IXY)
PLATFORM_REGIONAL_NAMES: Dict[str, Dict[str, str]] = {
    "ixus30_sd200": {"cn": "IXUS 30", "us": "PowerShot SD200", "jp": "IXY Digital 40"},
    "ixus40_sd300": {"cn": "IXUS 40", "us": "PowerShot SD300", "jp": "IXY Digital 50"},
    "ixus50_sd400": {"cn": "IXUS 50", "us": "PowerShot SD400", "jp": "IXY Digital 55"},
    "ixus55_sd450": {"cn": "IXUS 55", "us": "PowerShot SD450", "jp": "IXY Digital 60"},
    "ixus60_sd600": {"cn": "IXUS 60", "us": "PowerShot SD600", "jp": "IXY Digital 70"},
    "ixus65_sd630": {"cn": "IXUS 65", "us": "PowerShot SD630", "jp": "IXY Digital 80"},
    "ixus70_sd1000": {"cn": "IXUS 70", "us": "PowerShot SD1000", "jp": "IXY Digital 10"},
    "ixus75_sd750": {"cn": "IXUS 75", "us": "PowerShot SD750", "jp": "IXY Digital 90"},
    "ixus80_sd1100": {"cn": "IXUS 80 IS", "us": "PowerShot SD1100 IS", "jp": "IXY Digital 20 IS"},
    "ixus85_sd770": {"cn": "IXUS 85 IS", "us": "PowerShot SD770 IS", "jp": "IXY Digital 25 IS"},
    "ixus90_sd790": {"cn": "IXUS 90 IS", "us": "PowerShot SD790 IS", "jp": "IXY Digital 95 IS"},
    "ixus95_sd1200": {"cn": "IXUS 95 IS", "us": "PowerShot SD1200 IS", "jp": "IXY Digital 110 IS"},
    "ixus100_sd780": {"cn": "IXUS 100 IS", "us": "PowerShot SD780 IS", "jp": "IXY Digital 210 IS"},
    "ixus105_sd1300": {"cn": "IXUS 105", "us": "PowerShot SD1300 IS", "jp": "IXY 200F"},
    "ixus110_sd960": {"cn": "IXUS 110 IS", "us": "PowerShot SD960 IS", "jp": "IXY Digital 510 IS"},
    "ixus115_elph100hs": {"cn": "IXUS 115 HS", "us": "PowerShot ELPH 100 HS", "jp": "IXY 210F"},
    "ixus120_sd940": {"cn": "IXUS 120 IS", "us": "PowerShot SD940 IS", "jp": "IXY Digital 220 IS"},
    "ixus125_elph110hs": {"cn": "IXUS 125 HS", "us": "PowerShot ELPH 110 HS", "jp": "IXY 220F"},
    "ixus130_sd1400": {"cn": "IXUS 130", "us": "PowerShot SD1400 IS", "jp": "IXY 400F"},
    "ixus132_elph115": {"cn": "IXUS 132", "us": "PowerShot ELPH 115 IS", "jp": "IXY 90F"},
    "ixus135_elph120": {"cn": "IXUS 135", "us": "PowerShot ELPH 120 IS", "jp": "IXY 100F"},
    "ixus140_elph130": {"cn": "IXUS 140", "us": "PowerShot ELPH 130 IS", "jp": "IXY 110F"},
    "ixus145_elph135": {"cn": "IXUS 145", "us": "PowerShot ELPH 135", "jp": "IXY 120"},
    "ixus150_elph140": {"cn": "IXUS 150", "us": "PowerShot ELPH 140 IS", "jp": "IXY 130"},
    "ixus155_elph150": {"cn": "IXUS 155", "us": "PowerShot ELPH 150 IS", "jp": "IXY 140"},
    "ixus160_elph160": {"cn": "IXUS 160", "us": "PowerShot ELPH 160", "jp": "IXY 150"},
    "ixus175_elph180": {"cn": "IXUS 175", "us": "PowerShot ELPH 180", "jp": "IXY 180"},
    "ixus180_elph190": {"cn": "IXUS 180", "us": "PowerShot ELPH 190 IS", "jp": "IXY 190"},
    "ixus185_elph185": {"cn": "IXUS 185", "us": "PowerShot ELPH 185", "jp": "IXY 200"},
    "ixus200_sd980": {"cn": "IXUS 200 IS", "us": "PowerShot SD980 IS", "jp": "IXY Digital 930 IS"},
    "ixus210_sd3500": {"cn": "IXUS 210", "us": "PowerShot SD3500 IS", "jp": "IXY 10S"},
    "ixus220_elph300hs": {"cn": "IXUS 220 HS", "us": "PowerShot ELPH 300 HS", "jp": "IXY 410F"},
    "ixus230_elph310hs": {"cn": "IXUS 230 HS", "us": "PowerShot ELPH 310 HS", "jp": "IXY 600F"},
    "ixus240_elph320hs": {"cn": "IXUS 240 HS", "us": "PowerShot ELPH 320 HS", "jp": "IXY 420F"},
    "ixus255_elph330hs": {"cn": "IXUS 255 HS", "us": "PowerShot ELPH 330 HS", "jp": "IXY 610F"},
    "ixus265_elph340hs": {"cn": "IXUS 265 HS", "us": "PowerShot ELPH 340 HS", "jp": "IXY 630"},
    "ixus275_elph350hs": {"cn": "IXUS 275 HS", "us": "PowerShot ELPH 350 HS", "jp": "IXY 640"},
    "ixus285_elph360hs": {"cn": "IXUS 285 HS", "us": "PowerShot ELPH 360 HS", "jp": "IXY 650"},
    "ixus300_sd4000": {"cn": "IXUS 300 HS", "us": "PowerShot SD4000 IS", "jp": "IXY 30S"},
    "ixus310_elph500hs": {"cn": "IXUS 310 HS", "us": "PowerShot ELPH 500 HS", "jp": "IXY 31S"},
    "ixus500_elph520hs": {"cn": "IXUS 500 HS", "us": "PowerShot ELPH 520 HS", "jp": "IXY 3"},
    "ixus510_elph530hs": {"cn": "IXUS 510 HS", "us": "PowerShot ELPH 530 HS", "jp": "IXY 1"},
    "ixus700_sd500": {"cn": "IXUS 700", "us": "PowerShot SD500", "jp": "IXY Digital 600"},
    "ixus750_sd550": {"cn": "IXUS 750", "us": "PowerShot SD550", "jp": "IXY Digital 700"},
    "ixus800_sd700": {"cn": "IXUS 800 IS", "us": "PowerShot SD700 IS", "jp": "IXY Digital 800 IS"},
    "ixus850_sd800": {"cn": "IXUS 850 IS", "us": "PowerShot SD800 IS", "jp": "IXY Digital 900 IS"},
    "ixus860_sd870": {"cn": "IXUS 860 IS", "us": "PowerShot SD870 IS", "jp": "IXY Digital 910 IS"},
    "ixus870_sd880": {"cn": "IXUS 870 IS", "us": "PowerShot SD880 IS", "jp": "IXY Digital 920 IS"},
    "ixus900_sd900": {"cn": "IXUS 900 Ti", "us": "PowerShot SD900", "jp": "IXY Digital 1000"},
    "ixus950_sd850": {"cn": "IXUS 950 IS", "us": "PowerShot SD850 IS", "jp": "IXY Digital 810 IS"},
    "ixus960_sd950": {"cn": "IXUS 960 IS", "us": "PowerShot SD950 IS", "jp": "IXY Digital 2000 IS"},
    "ixus970_sd890": {"cn": "IXUS 970 IS", "us": "PowerShot SD890 IS", "jp": "IXY Digital 820 IS"},
    "ixus980_sd990": {"cn": "IXUS 980 IS", "us": "PowerShot SD990 IS", "jp": "IXY Digital 3000 IS"},
    "ixus990_sd970": {"cn": "IXUS 990 IS", "us": "PowerShot SD970 IS", "jp": "IXY Digital 830 IS"},
    "ixus1000_sd4500": {"cn": "IXUS 1000 HS", "us": "PowerShot SD4500 IS", "jp": "IXY 50S"},
    "ixusizoom_sd30": {"cn": "IXUS i Zoom", "us": "PowerShot SD30", "jp": "IXY Digital L3"},
    "ixusw_sd430": {"cn": "IXUS Wireless", "us": "PowerShot SD430", "jp": "IXY Digital Wireless"},
}

# Japanese IXY & alternative regional naming (normalized keys, without "digital") -> CHDK platform slug
REGIONAL_ALIASES: Dict[str, str] = {}
for _slug, _reg in PLATFORM_REGIONAL_NAMES.items():
    for _val in _reg.values():
        _k = re.sub(r"[^a-z0-9]+", "", _val.lower().replace("canon", "").replace("powershot", "").replace("digital", ""))
        if _k:
            REGIONAL_ALIASES[_k] = _slug
            if _k.endswith("is") and len(_k) > 4:
                REGIONAL_ALIASES.setdefault(_k[:-2], _slug)

# Known 16:9 widescreen (480x240 logical CHDK GUI) platforms
WIDESCREEN_480_PLATFORMS = {
    "sx210is", "sx220hs", "sx230hs", "sx240hs", "sx260hs", "sx270hs", "sx280hs",
    "ixus110_sd960", "ixus200_sd980", "ixus210_sd3500", "ixus220_elph300hs",
    "ixus230_elph310hs", "ixus240_elph320hs", "ixus300_sd4000", "ixus310_elph500hs",
    "ixus1000_sd4500", "ixus500_elph520hs", "ixus510_elph530hs",
    "g7x", "g7x2", "g5x", "g9x", "sx60hs", "sx700hs", "sx710hs", "sx730hs",
}


def normalize_model_key(name: str) -> str:
    """Normalize a Canon camera model string for deterministic matching."""
    s = (name or "").lower()
    s = s.replace("canon", "").replace("powershot", "").replace("digital", "")
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


def match_platform(
    catalog_platforms: Dict[str, dict],
    model_str: str = "",
    model_id: Optional[int] = None,
) -> Tuple[Optional[str], str]:
    """
    Match Canon EXIF model string + ModelID against the official CHDK platform catalog.
    Returns (platform_slug, match_reason).
    """
    # 1. Exact CanonModelID match (highest confidence)
    if model_id is not None and model_id in MODEL_ID_MAP:
        slug = MODEL_ID_MAP[model_id]
        if slug in catalog_platforms:
            return (slug, f"ModelID 精确匹配 (0x{model_id:08X})")

    norm = normalize_model_key(model_str)
    if not norm:
        return (None, "未提供有效机型名")

    # 2. Japanese IXY / Regional alias table
    if norm in REGIONAL_ALIASES:
        slug = REGIONAL_ALIASES[norm]
        if slug in catalog_platforms:
            return (slug, f"日版/地区别名精确匹配 ({model_str})")

    # 3. Exact match against platform slug or any catalog alias
    norm_no_is = norm[:-2] if norm.endswith("is") else norm
    for slug, info in catalog_platforms.items():
        candidates = [slug] + list(info.get("aliases", [])) + [info.get("display_name", "")]
        # Also split underscore slugs like "ixus120_sd940" -> ["ixus120", "sd940"]
        candidates.extend(slug.split("_"))
        for c in candidates:
            cn = normalize_model_key(c)
            if not cn:
                continue
            cn_no_is = cn[:-2] if cn.endswith("is") else cn
            if norm == cn or (len(norm_no_is) >= 3 and norm_no_is == cn_no_is):
                return (slug, f"官方机型名精确匹配 ({info.get('display_name', slug)})")

    return (None, f"暂未在官方 CHDK 列表中找到匹配机型：{model_str}")


def get_screen_profile(platform: str) -> dict:
    """Return UI screen layout profile hint for display in desktop client."""
    is_wide = platform.lower() in WIDESCREEN_480_PLATFORMS
    return {
        "aspect": "16:9 宽屏" if is_wide else "4:3 标屏",
        "gui_res": "480×240" if is_wide else "360×240",
        "is_wide": is_wide,
    }


def parse_alt_button_hint(camnotes_text: str) -> dict:
    """Extract default <ALT> shortcut button and camera-specific notes from CHDK camnotes.txt."""
    text = camnotes_text or ""
    low = text.lower()
    alt_cn = "回放键 (▶) 或 打印/快捷键"
    alt_en = "Playback / Print"

    m = re.search(r"default\s+alt\s+button\s+is\s+([A-Za-z0-9 /_-]+)", text, re.I)
    if m:
        raw_btn = m.group(1).strip().rstrip(".")
        alt_en = raw_btn
        rb = raw_btn.lower()
        if "video" in rb or "movie" in rb:
            alt_cn = "红色录像键 (●)"
        elif "playback" in rb or "play" in rb:
            alt_cn = "回放键 (▶)"
        elif "print" in rb or "shortcut" in rb:
            alt_cn = "打印/快捷键 (🖨 / S)"
        elif "disp" in rb:
            alt_cn = "DISP. 显示键"
        elif "wifi" in rb or "mobile" in rb:
            alt_cn = "Wi-Fi / 手机连接键"
        elif "help" in rb:
            alt_cn = "帮助键 (?)"
        else:
            alt_cn = f"{raw_btn} 键"
    elif "video" in low and "alt" in low:
        alt_cn = "红色录像键 (●)"
        alt_en = "Video"

    return {
        "alt_cn": alt_cn,
        "alt_en": alt_en,
        "raw_notes": text.strip()[:600],
    }
