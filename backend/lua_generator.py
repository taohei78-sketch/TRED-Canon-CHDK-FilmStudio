"""
Universal cross-camera CHDK Lua Film System generator (FILMSYS.LUA v4.0).
Fixes & Breakthroughs in v4.0:
1. Kills SET-key bounce loop 100% via flush_keys() (drains CHDK's wait_click latch cleanly!)
2. Unmistakably visible, photographer-tuned 9-roll lineup using Canon's hardware-native
   My Colors (Positive Film, Vivid, Neutral, Lighter Skin, Vivid Blue, Sepia, B&W) +
   calibrated Custom Color + EV highlight protection + pre-shutter propcase settle delay!
3. Real-time AUTO-mode detector (capmode.get_name() == "AUTO") warns user to turn dial to P!
4. One-click Simplified Chinese 12x12 pixel bitmap rendering (USE_CN=true) OR English!
5. 6 completely distinct Camera OS themes with buttery-smooth multi-frame roll animations!
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

from .camera_themes import CAMERA_THEMES_METADATA, THEME_LUA_MAP
from .cn_font_baker import build_lua_cn_glyph_table, encode_cn_phrase_lua

FILM_PRESETS_METADATA: List[dict] = [
    {
        "id": "provia100f", "code": "PR", "iso": "100", "name": "Provia 100F", "lbl": "PROVIA", "brand": "FUJIFILM", "proc": "E-6", "cat": 2,
        "cn_name": "标准正片100", "tag": "标准正片 · 色彩自然扎实",
        "en_tag": "STANDARD POSITIVE NATURAL COLOR", "en_stag": "STD POSITIVE",
        "ev": "0.0", "ev_num": 0, "base": "PosFilm", "base_s": "POSFLM", "base_lbl": "POSITIVE FILM",
        "mc": 5, "wb_film": 1, "con": 0, "shp": 0, "sat": 0, "r": 0, "g": 0, "b": 0, "sk": 0,
        "body": "C_BLUE", "hi": "C_BLUE_LIGHT", "shade": "C_BLUE_DARK", "band": "C_WHITE",
        "txt": "C_WHITE", "accent_lua": "C_BLUE_LIGHT", "accent_dk": "C_BLUE_DARK",
        "accent": "#6EC4FF", "swatches": ["#184088", "#3480E8", "#6EC4FF", "#F8F8F8"],
        "sw_lua": "{ C_BLUE_DARK, C_BLUE, C_BLUE_LIGHT, C_WHITE }",
        "meters": {"con": 3, "shp": 3, "sat": 4, "wrm": 2},
    },
    {
        "id": "portra400", "code": "P4", "iso": "400", "name": "Portra 400", "lbl": "PORTRA", "brand": "KODAK", "proc": "C-41", "cat": 1,
        "cn_name": "人像负片400", "tag": "柔光人像 · 提亮肤色低锐度",
        "en_tag": "SOFT PORTRAIT BRIGHT SKIN", "en_stag": "SOFT PORTRAIT",
        "ev": "+1/3", "ev_num": 32, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "PORTRA SOFT",
        "mc": 11, "wb_film": 2, "con": -1, "shp": -2, "sat": 0, "r": 1, "g": 0, "b": -1, "sk": 2,
        "body": "C_GREY_LIGHT", "hi": "C_WHITE", "shade": "C_GREY", "band": "C_YELLOW",
        "txt": "C_BLACK", "accent_lua": "C_YELLOW", "accent_dk": "C_YELLOW_DARK",
        "accent": "#F4C430", "swatches": ["#FFE476", "#F4C430", "#FA8072", "#9E7216"],
        "sw_lua": "{ C_YELLOW_LIGHT, C_YELLOW, C_RED_LIGHT, C_YELLOW_DARK }",
        "meters": {"con": 2, "shp": 1, "sat": 3, "wrm": 4},
    },
    {
        "id": "kodakgold", "code": "G2", "iso": "200", "name": "Gold 200", "lbl": "GOLD", "brand": "KODAK", "proc": "C-41", "cat": 1,
        "cn_name": "暖黄负片200", "tag": "偏暖黄调 · 压高光日常街拍",
        "en_tag": "WARM AMBER DAILY STREET", "en_stag": "WARM AMBER",
        "ev": "-1/3", "ev_num": -32, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "GOLD AMBER",
        "mc": 11, "wb_film": 2, "con": 1, "shp": -1, "sat": 1, "r": 2, "g": 1, "b": -2, "sk": 1,
        "body": "C_YELLOW", "hi": "C_YELLOW_LIGHT", "shade": "C_YELLOW_DARK", "band": "C_RED",
        "txt": "C_BLACK", "accent_lua": "C_YELLOW", "accent_dk": "C_YELLOW_DARK",
        "accent": "#FFE476", "swatches": ["#FFE476", "#F4C430", "#E0342E", "#9E7216"],
        "sw_lua": "{ C_YELLOW_LIGHT, C_YELLOW, C_RED, C_YELLOW_DARK }",
        "meters": {"con": 4, "shp": 2, "sat": 4, "wrm": 5},
    },
    {
        "id": "superia400", "code": "SP", "iso": "400", "name": "Superia 400", "lbl": "SUPERA", "brand": "FUJIFILM", "proc": "C-41", "cat": 1,
        "cn_name": "青绿负片400", "tag": "清冷青绿 · 柔和低反差",
        "en_tag": "COOL CYAN GREEN SOFT TONE", "en_stag": "CYAN GREEN",
        "ev": "0.0", "ev_num": 0, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "FUJI CYAN",
        "mc": 11, "wb_film": 4, "con": -1, "shp": -2, "sat": 0, "r": -2, "g": 2, "b": 1, "sk": 1,
        "body": "C_GREEN", "hi": "C_GREEN_LIGHT", "shade": "C_GREEN_DARK", "band": "C_WHITE",
        "txt": "C_WHITE", "accent_lua": "C_GREEN_LIGHT", "accent_dk": "C_GREEN_DARK",
        "accent": "#74E894", "swatches": ["#186834", "#2EB85C", "#74E894", "#F8F8F8"],
        "sw_lua": "{ C_GREEN_DARK, C_GREEN, C_GREEN_LIGHT, C_WHITE }",
        "meters": {"con": 2, "shp": 1, "sat": 3, "wrm": 2},
    },
    {
        "id": "colorplus", "code": "CP", "iso": "200", "name": "ColorPlus", "lbl": "COLOR+", "brand": "KODAK", "proc": "C-41", "cat": 1,
        "cn_name": "日常暖调200", "tag": "复古暖调 · 柔锐日常记录",
        "en_tag": "WARM DAILY NEGATIVE TONE", "en_stag": "DAILY WARM",
        "ev": "0.0", "ev_num": 0, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "DAILY WARM",
        "mc": 11, "wb_film": 2, "con": 1, "shp": -2, "sat": 0, "r": 1, "g": 1, "b": -2, "sk": 1,
        "body": "C_YELLOW_LIGHT", "hi": "C_WHITE", "shade": "C_YELLOW_DARK", "band": "C_RED_DARK",
        "txt": "C_BLACK", "accent_lua": "C_YELLOW_LIGHT", "accent_dk": "C_YELLOW_DARK",
        "accent": "#F6C85F", "swatches": ["#FFE476", "#F4C430", "#8C1818", "#9E7216"],
        "sw_lua": "{ C_YELLOW_LIGHT, C_YELLOW, C_RED_DARK, C_YELLOW_DARK }",
        "meters": {"con": 3, "shp": 1, "sat": 3, "wrm": 4},
    },
    {
        "id": "astia100f", "code": "AS", "iso": "100", "name": "Astia 100F", "lbl": "ASTIA", "brand": "FUJIFILM", "proc": "E-6", "cat": 2,
        "cn_name": "柔和正片100", "tag": "偏粉柔和 · 提亮人像清淡",
        "en_tag": "SOFT ROSE PORTRAIT SLIDE", "en_stag": "SOFT SLIDE",
        "ev": "+1/3", "ev_num": 32, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "SOFT SLIDE",
        "mc": 11, "wb_film": 5, "con": -1, "shp": -1, "sat": 1, "r": 1, "g": -1, "b": 1, "sk": 2,
        "body": "C_RED", "hi": "C_RED_LIGHT", "shade": "C_RED_DARK", "band": "C_YELLOW",
        "txt": "C_WHITE", "accent_lua": "C_RED_LIGHT", "accent_dk": "C_RED_DARK",
        "accent": "#FA8072", "swatches": ["#8C1818", "#E0342E", "#FA8072", "#F4C430"],
        "sw_lua": "{ C_RED_DARK, C_RED, C_RED_LIGHT, C_YELLOW }",
        "meters": {"con": 2, "shp": 2, "sat": 4, "wrm": 3},
    },
    {
        "id": "velvia50", "code": "V5", "iso": "50", "name": "Velvia 50", "lbl": "VELVIA", "brand": "FUJIFILM", "proc": "E-6", "cat": 2,
        "cn_name": "高饱和风光50", "tag": "高饱和风光 · 浓绿深蓝反差",
        "en_tag": "HIGH SAT LANDSCAPE SLIDE", "en_stag": "VIVID SLIDE",
        "ev": "-1/3", "ev_num": -32, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "VIVID SLIDE",
        "mc": 11, "wb_film": 1, "con": 2, "shp": 0, "sat": 2, "r": 1, "g": 2, "b": 1, "sk": -1,
        "body": "C_GREEN", "hi": "C_WHITE", "shade": "C_GREEN_DARK", "band": "C_YELLOW",
        "txt": "C_WHITE", "accent_lua": "C_GREEN", "accent_dk": "C_GREEN_DARK",
        "accent": "#2EB85C", "swatches": ["#186834", "#2EB85C", "#74E894", "#F4C430"],
        "sw_lua": "{ C_GREEN_DARK, C_GREEN, C_GREEN_LIGHT, C_YELLOW }",
        "meters": {"con": 5, "shp": 3, "sat": 5, "wrm": 3},
    },
    {
        "id": "kodachrome", "code": "K2", "iso": "200", "name": "Kodachrome", "lbl": "KODA", "brand": "KODAK", "proc": "K-14", "cat": 2,
        "cn_name": "暖红反转200", "tag": "高反差暖红 · 偏硬纪实色调",
        "en_tag": "HIGH CONTRAST WARM RED", "en_stag": "WARM RED",
        "ev": "-1/3", "ev_num": -32, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "WARM K-14",
        "mc": 11, "wb_film": 2, "con": 2, "shp": 0, "sat": 1, "r": 2, "g": -1, "b": -2, "sk": -1,
        "body": "C_YELLOW", "hi": "C_YELLOW_LIGHT", "shade": "C_YELLOW_DARK", "band": "C_BLACK",
        "txt": "C_BLACK", "accent_lua": "C_RED", "accent_dk": "C_RED_DARK",
        "accent": "#D9412A", "swatches": ["#08080A", "#E0342E", "#F4C430", "#9E7216"],
        "sw_lua": "{ C_BLACK, C_RED, C_YELLOW, C_YELLOW_DARK }",
        "meters": {"con": 5, "shp": 3, "sat": 4, "wrm": 4},
    },
    {
        "id": "trix400", "code": "TX", "iso": "400", "name": "Tri-X 400", "lbl": "TRI-X", "brand": "KODAK", "proc": "B&W", "cat": 3,
        "cn_name": "高反差黑白", "tag": "高反差黑白 · 偏暗纪实",
        "en_tag": "HIGH CONTRAST MONOCHROME", "en_stag": "CONTRAST BW",
        "ev": "-1/3", "ev_num": -32, "base": "B&W", "base_s": "B & W", "base_lbl": "MONO B&W",
        "mc": 3, "wb_film": 1, "con": 2, "shp": 0, "sat": 0, "r": 0, "g": 0, "b": 0, "sk": 0,
        "body": "C_GREY", "hi": "C_WHITE", "shade": "C_GREY_DARK", "band": "C_YELLOW",
        "txt": "C_BLACK", "accent_lua": "C_WHITE", "accent_dk": "C_GREY",
        "accent": "#F8F8F8", "swatches": ["#08080A", "#2C2E34", "#C0C2C8", "#F8F8F8"],
        "sw_lua": "{ C_BLACK, C_GREY_DARK, C_GREY_LIGHT, C_WHITE }",
        "meters": {"con": 5, "shp": 3, "sat": 1, "wrm": 3},
    },
    {
        "id": "hp5plus", "code": "H5", "iso": "400", "name": "Ilford HP5", "lbl": "HP5+", "brand": "ILFORD", "proc": "B&W", "cat": 3,
        "cn_name": "柔和灰阶黑白", "tag": "柔和黑白 · 偏亮宽灰阶",
        "en_tag": "SOFT BRIGHT MONOCHROME", "en_stag": "SOFT B&W",
        "ev": "+1/3", "ev_num": 32, "base": "B&W", "base_s": "B & W", "base_lbl": "SOFT B&W",
        "mc": 3, "wb_film": 1, "con": -2, "shp": -2, "sat": 0, "r": 0, "g": 0, "b": 0, "sk": 0,
        "body": "C_GREY", "hi": "C_WHITE", "shade": "C_GREY_DARK", "band": "C_BLACK",
        "txt": "C_WHITE", "accent_lua": "C_GREY_LIGHT", "accent_dk": "C_GREY_DARK",
        "accent": "#C0C2C8", "swatches": ["#2C2E34", "#808288", "#C0C2C8", "#F8F8F8"],
        "sw_lua": "{ C_GREY_DARK, C_GREY, C_GREY_LIGHT, C_WHITE }",
        "meters": {"con": 1, "shp": 1, "sat": 1, "wrm": 3},
    },
    {
        "id": "cine800t", "code": "8T", "iso": "800", "name": "Cine 800T", "lbl": "800T", "brand": "CINESTILL", "proc": "ECN-2", "cat": 4,
        "cn_name": "夜景冷蓝800", "tag": "冷蓝夜景 · 钨丝灯低锐度",
        "en_tag": "COOL BLUE NIGHT TUNGSTEN", "en_stag": "NIGHT BLUE",
        "ev": "-1/3", "ev_num": -32, "base": "Custom", "base_s": "CUSTOM", "base_lbl": "NIGHT 800T",
        "mc": 11, "wb_film": 3, "con": 1, "shp": -2, "sat": 1, "r": -2, "g": 1, "b": 2, "sk": -1,
        "body": "C_BLUE", "hi": "C_WHITE", "shade": "C_BLUE_DARK", "band": "C_RED",
        "txt": "C_WHITE", "accent_lua": "C_BLUE", "accent_dk": "C_BLUE_DARK",
        "accent": "#4DA3FF", "swatches": ["#184088", "#3480E8", "#E0342E", "#6EC4FF"],
        "sw_lua": "{ C_BLUE_DARK, C_BLUE, C_RED, C_BLUE_LIGHT }",
        "meters": {"con": 4, "shp": 1, "sat": 4, "wrm": 1},
    },
    {
        "id": "sepia70", "code": "S7", "iso": "200", "name": "Sepia 1970", "lbl": "SEPIA", "brand": "TRED", "proc": "SEPIA", "cat": 4,
        "cn_name": "怀旧棕褐", "tag": "怀旧棕褐 · 单色老照片",
        "en_tag": "CLASSIC WARM SEPIA MONO", "en_stag": "WARM SEPIA",
        "ev": "-1/3", "ev_num": -32, "base": "Sepia", "base_s": "SEPIA", "base_lbl": "WARM SEPIA",
        "mc": 4, "wb_film": 2, "con": 0, "shp": 0, "sat": 0, "r": 0, "g": 0, "b": 0, "sk": 0,
        "body": "C_YELLOW", "hi": "C_WHITE", "shade": "C_YELLOW_DARK", "band": "C_RED",
        "txt": "C_BLACK", "accent_lua": "C_YELLOW", "accent_dk": "C_YELLOW_DARK",
        "accent": "#D49B35", "swatches": ["#2C2E34", "#9E7216", "#F4C430", "#FFE476"],
        "sw_lua": "{ C_GREY_DARK, C_YELLOW_DARK, C_YELLOW, C_YELLOW_LIGHT }",
        "meters": {"con": 3, "shp": 2, "sat": 2, "wrm": 5},
    },
]

UI_CN_STRINGS: Dict[str, str] = {
    "T_LAB_35": "胶片暗房",
    "T_LAB_DIARY": "手账胶片",
    "T_LAB_FUJI": "胶片转盘",
    "T_LAB_ROLL": "胶片",
    "T_LAB_TLR": "腰平取景",
    "T_LAB_TAPE": "双轴磁带",
    "T_LAB_SLIDE": "幻灯灯箱",
    "T_LAB_METER": "工业测光",
    "T_LAB_CONTAX": "钛金顶屏",
    "T_WB_FLASH": "闪光安全",
    "T_WB_TINT": "胶片色温",
    "T_HINT_BAR": "拨轮:切卷 DISP:白平衡 SET:开拍 MENU:退出",
    "T_HINT_TRED": "左右:胶片 上下:分类 DISP:色温 SET:开拍 MENU:退出",
    "T_WARN_AUTO": "请把转盘拧到P档",
    "T_BOOT_SUB": "胶片系统已就绪",
    "T_BOOT_TRED": "35mm 胶片系统",
    "T_WINDING": "正在装入胶卷...",
    "T_LOADED_OK": "装卷完成 连续直拍",
    "T_CAT_ALL": "全部",
    "T_CAT_COLOR": "彩色",
    "T_CAT_SLIDE": "反转",
    "T_CAT_BW": "黑白",
    "T_CAT_CINE": "电影",
    "T_SPEC_ISO": "感光",
    "T_SPEC_PROC": "工艺",
    "T_SPEC_EXP": "张数",
}


def sanitize_brand_label(brand: str, default: str = "TRED") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9 _.-]", "", (brand or "").strip()).upper()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return default
    return cleaned[:10]


def generate_universal_filmsys_lua(
    brand_title: str = "TRED",
    default_wb_tint: int = 1,
    enable_boot_anim: bool = True,
    theme_id: str = "tred_cinema",
    chinese_ui: bool = True,
) -> str:
    """Generate v4.2 FILMSYS.LUA with ultra-low RAM Chinese font, 7 themes (incl. 3D CoverFlow), and 12 films."""
    tid = theme_id if theme_id in THEME_LUA_MAP else "tred_cinema"
    theme_code = THEME_LUA_MAP[tid]
    brand = sanitize_brand_label(brand_title)
    brand_short = brand.split(" ")[0][:6] if " " in brand else brand[:6]
    wb_default = 1 if int(default_wb_tint) == 1 else 0
    boot_flag = "true" if enable_boot_anim else "false"
    cn_flag = "true" if chinese_ui else "false"

    # Only bake UI strings actually used by the selected theme to minimize camera RAM!
    used_ui_keys = [k for k in UI_CN_STRINGS.keys() if k in theme_code]
    if chinese_ui:
        phrases = [UI_CN_STRINGS[k] for k in used_ui_keys]
        for f in FILM_PRESETS_METADATA:
            phrases.append(f["cn_name"])
            phrases.append(f["tag"])
        glyph_table_lua, cmap = build_lua_cn_glyph_table(phrases)
        ui_tokens_lines = [
            f"local {k} = {encode_cn_phrase_lua(UI_CN_STRINGS[k], cmap)}" for k in used_ui_keys
        ]
    else:
        glyph_table_lua = 'local CNF = ""'
        cmap = {}
        ui_tokens_lines = [f"local {k} = nil" for k in used_ui_keys]

    # Build Lua films table dynamically so cn_name / cn_tag tokens stay 100% synced
    film_entries_lua: List[str] = ["local films = {"]
    for f in FILM_PRESETS_METADATA:
        cn_name_tok = encode_cn_phrase_lua(f["cn_name"], cmap) if chinese_ui else "nil"
        cn_tag_tok = encode_cn_phrase_lua(f["tag"], cmap) if chinese_ui else "nil"
        film_entries_lua.append(
            f"""    {{
        id = "{f['id']}", code = "{f['code']}", iso = "{f['iso']}", name = "{f['name']}", lbl = "{f['lbl']}", proc = "{f['proc']}", cat = {f['cat']},
        cn_name = {cn_name_tok}, cn_tag = {cn_tag_tok},
        tag = "{f['en_tag']}", stag = "{f['en_stag']}",
        base_lbl = "{f['base_lbl']}", base_s = "{f['base_s']}", ev_lbl = "{f['ev']}", ev = {f['ev_num']},
        body = {f['body']}, hi = {f['hi']}, shade = {f['shade']}, band = {f['band']},
        txt = {f['txt']}, accent = {f['accent_lua']}, accent_dk = {f['accent_dk']},
        swatch = {f['sw_lua']},
        mc = {f['mc']}, wb_film = {f['wb_film']},
        con = {f['con']}, shp = {f['shp']}, sat = {f['sat']}, r = {f['r']}, g = {f['g']}, b = {f['b']}, sk = {f['sk']},
        m_con = {f['meters']['con']}, m_shp = {f['meters']['shp']}, m_sat = {f['meters']['sat']}, m_wrm = {f['meters']['wrm']}
    }},"""
        )
    film_entries_lua.append("}")

    core_prefix = r'''--[[
@title __BRAND__ FILM OS
@chdk_version 1.3
--]]

-- ============================================================
-- __BRAND__ // UNIVERSAL FILM OS v4.0 (Theme: __THEME_ID__)
-- - Fixed SET-key buffer bounce via flush_keys()
-- - Continuous Live Film Shooting: NEVER resets after 1 shot!
-- - 9 unmistakably distinct Canon CCD film recipes + EV guard
-- - Optional 12x12 crisp Simplified Chinese pixel UI (USE_CN)
-- - Auto-detects green AUTO dial and warns user to switch to P
-- ============================================================

local BRAND_FULL  = "__BRAND__"
local BRAND_SHORT = "__BRAND_SHORT__"
local BOOT_ANIM   = __BOOT_ANIM__
local DEFAULT_WB  = __DEFAULT_WB__
local USE_CN      = __USE_CN__

local PROP_MAP = {
    [1]  = { mc=206, sat=3,   con=4,   shp=2,   r=207, b=208, g=209, sk=210, wb=5,   ev1=25,  ev2=26  },
    [2]  = { mc=184, sat=55,  con=59,  shp=225, b=175, g=176, r=177, sk=178, wb=268, ev1=107, ev2=207 },
    [3]  = { mc=186, sat=55,  con=59,  shp=227, b=175, g=176, r=177, sk=178, wb=270, ev1=107, ev2=209 },
    [4]  = { mc=188, sat=55,  con=59,  shp=229, b=177, g=178, r=179, sk=180, wb=272, ev1=107, ev2=211 },
    [5]  = { mc=188, sat=55,  con=59,  shp=229, b=177, g=178, r=179, sk=180, wb=272, ev1=107, ev2=211 },
    [6]  = { mc=187, sat=55,  con=59,  shp=228, b=176, g=177, r=178, sk=179, wb=271, ev1=107, ev2=210 },
    [7]  = { mc=193, sat=60,  con=64,  shp=234, b=182, g=183, r=184, sk=185, wb=279, ev1=113, ev2=216 },
    [8]  = { mc=190, sat=57,  con=61,  shp=231, b=179, g=180, r=181, sk=182, wb=276, ev1=110, ev2=213 },
    [9]  = { mc=193, sat=503, con=502, shp=501, b=182, g=182, r=184, sk=185, wb=279, ev1=113, ev2=216 },
    [10] = { mc=195, sat=62,  con=66,  shp=236, b=184, g=185, r=186, sk=187, wb=281, ev1=115, ev2=218 },
    [11] = { mc=196, sat=63,  con=67,  shp=238, b=185, g=186, r=187, sk=188, wb=283, ev1=116, ev2=219 },
    [12] = { mc=197, sat=63,  con=67,  shp=239, b=186, g=187, r=188, sk=189, wb=284, ev1=116, ev2=220 },
    [13] = { sat=513, con=512, wb=282, ev1=115, ev2=218 },
}

local PROP_SET = get_propset()
local function resolve_props()
    local m = PROP_MAP[PROP_SET]
    if m then return m end
    return {}
end

local PROPS = resolve_props()

local function is_auto_mode()
    local rec, _, m = get_mode()
    return rec and (m == 1)
end

local C_BLACK        = 257
local C_WHITE        = 258
local C_RED          = 259
local C_RED_DARK     = 260
local C_RED_LIGHT    = 261
local C_GREEN        = 262
local C_GREEN_DARK   = 263
local C_GREEN_LIGHT  = 264
local C_BLUE         = 265
local C_BLUE_DARK    = 266
local C_BLUE_LIGHT   = 267
local C_GREY         = 268
local C_GREY_DARK    = 269
local C_GREY_LIGHT   = 270
local C_YELLOW       = 271
local C_YELLOW_DARK  = 272
local C_YELLOW_LIGHT = 273
local C_MAGENTA      = 275

local CFG_PATH = "A/CHDK/DATA/FILMSYS.CFG"
local LOG_PATH = "A/CHDK/DATA/TREDROLL.LOG"

local RAW_W = get_gui_screen_width()
local RAW_H = get_gui_screen_height()
local VP_OX, VP_OY = 0, 0
local W, H = RAW_W, RAW_H
if RAW_W > 480 or RAW_H > 260 then
    W = (RAW_W >= 480) and 480 or 360
    H = 240
    VP_OX = (RAW_W - W) / 2
    VP_OY = (RAW_H - H) / 2
end
local WIDE = (W >= 420)

if VP_OX > 0 or VP_OY > 0 then
    local _rf, _r, _l, _p, _s, _e, _ef = draw_rect_filled, draw_rect, draw_line, draw_pixel, draw_string, draw_ellipse, draw_ellipse_filled
    draw_rect_filled    = function(x1, y1, x2, y2, c1, c2, t) _rf(x1 + VP_OX, y1 + VP_OY, x2 + VP_OX, y2 + VP_OY, c1, c2, t) end
    draw_rect           = function(x1, y1, x2, y2, c, t)      _r(x1 + VP_OX, y1 + VP_OY, x2 + VP_OX, y2 + VP_OY, c, t) end
    draw_line           = function(x1, y1, x2, y2, c)         _l(x1 + VP_OX, y1 + VP_OY, x2 + VP_OX, y2 + VP_OY, c) end
    draw_pixel          = function(x, y, c)                   _p(x + VP_OX, y + VP_OY, c) end
    draw_string         = function(x, y, s, fg, bg, sx, sy)   _s(x + VP_OX, y + VP_OY, s, fg, bg, sx, sy) end
    draw_ellipse        = function(x, y, rx, ry, c)           _e(x + VP_OX, y + VP_OY, rx, ry, c) end
    draw_ellipse_filled = function(x, y, rx, ry, c)           _ef(x + VP_OX, y + VP_OY, rx, ry, c) end
end

local function s8(v)
    if v < 0 then return 256 + v end
    return v
end

local function pad(s, n)
    if #s > n then return string.sub(s, 1, n) end
    while #s < n do s = s .. " " end
    return s
end

local function safe_set_prop(id, val)
    if id ~= nil and val ~= nil then
        set_prop(id, val)
    end
end

local function box(x1, y1, x2, y2, col)
    if x2 < x1 or y2 < y1 then return end
    draw_rect_filled(x1, y1, x2, y2, col, col, 1)
end

local function draw_corners(x1, y1, x2, y2, len, col)
    box(x1, y1, x1 + len, y1 + 1, col)
    box(x1, y1, x1 + 1, y1 + len, col)
    box(x2 - len, y1, x2, y1 + 1, col)
    box(x2 - 1, y1, x2, y1 + len, col)
    box(x1, y2 - 1, x1 + len, y2, col)
    box(x1, y2 - len, x1 + 1, y2, col)
    box(x2 - len, y2 - 1, x2, y2, col)
    box(x2 - 1, y2 - len, x2, y2, col)
end

-- Drain CHDK clicked-key latch cleanly (kills SET-bounce loop bug!)
local function flush_keys()
    while is_pressed("set") or is_pressed("left") or is_pressed("right") or is_pressed("up") or is_pressed("down") or is_pressed("menu") or is_pressed("display") do
        sleep(25)
    end
    wait_click(1)
    wait_click(1)
    sleep(40)
end

__GLYPH_TABLE__

__UI_TOKENS__

local function hex1(b)
    return (b >= 65) and (b - 55) or (b - 48)
end

local function draw_glyph(id, gx, gy, fg)
    local p = (id - 1) * 36 + 1
    for row = 0, 11 do
        local y = gy + row
        local m = (string.byte(CNF, p) - 48) * 256 + (string.byte(CNF, p + 1) - 48) * 16 + (string.byte(CNF, p + 2) - 48)
        p = p + 3
        if m > 0 then
            local x, b, rs = 0, 2048, -1
            while b >= 1 do
                if m >= b then
                    m = m - b
                    if rs < 0 then rs = x end
                elseif rs >= 0 then
                    if rs == x - 1 then draw_pixel(gx + rs, y, fg)
                    else draw_line(gx + rs, y, gx + x - 1, y, fg) end
                    rs = -1
                end
                x = x + 1
                b = b / 2
            end
            if rs >= 0 then
                if rs == 11 then draw_pixel(gx + 11, y, fg)
                else draw_line(gx + rs, y, gx + 11, y, fg) end
            end
        end
    end
end

local function draw_txt(x, y, cn_s, en_s, fg, bg)
    if USE_CN and cn_s ~= nil then
        local cx, i, n = x, 1, #cn_s
        while i <= n do
            local b = string.byte(cn_s, i)
            if b == 126 and i + 2 <= n then
                local id = hex1(string.byte(cn_s, i + 1)) * 16 + hex1(string.byte(cn_s, i + 2))
                draw_glyph(id, cx, y, fg)
                cx = cx + 13
                i = i + 3
            else
                local j = i + 1
                while j <= n and string.byte(cn_s, j) ~= 126 do j = j + 1 end
                local seg = string.sub(cn_s, i, j - 1)
                draw_string(cx, y - 2, seg, fg, bg, 1, 1)
                cx = cx + (#seg * 8)
                i = j
            end
        end
    else
        draw_string(x, y - 2, en_s, fg, bg, 1, 1)
    end
end

__FILMS_TABLE__

local function load_cfg()
    local idx, wb_tint, exp_left = 2, DEFAULT_WB, 36
    pcall(function()
        local f = io.open(CFG_PATH, "r")
        if not f then return end
        local l1 = tonumber(f:read("*l"))
        local l2 = tonumber(f:read("*l"))
        local l3 = tonumber(f:read("*l"))
        f:close()
        if l1 and l1 >= 1 and l1 <= #films then idx = l1 end
        if l2 and (l2 == 0 or l2 == 1) then wb_tint = l2 end
        if l3 and l3 >= 1 and l3 <= 36 then exp_left = l3 end
    end)
    return idx, wb_tint, exp_left
end

local function save_cfg(idx, wb_tint, exp_left)
    pcall(function()
        local f = io.open(CFG_PATH, "w")
        if f then
            f:write(tostring(idx) .. "\n")
            f:write(tostring(wb_tint) .. "\n")
            f:write(tostring(exp_left) .. "\n")
            f:close()
        end
    end)
end
'''

    core_suffix = r'''
-- ==================== Propcase & Continuous Shooting Engine ====================
local function log_shot_roll(idx, wb_tint)
    local film = films[idx]
    if not film or not film.id then return end
    pcall(function()
        local ec = (get_exp_count and get_exp_count()) or 0
        local f = io.open(LOG_PATH, "a")
        if f then
            f:write(tostring(ec) .. "," .. film.id .. "," .. tostring(wb_tint) .. "\n")
            f:close()
        end
    end)
end

local function apply_film_props(idx, wb_tint)
    local film = films[idx]
    -- Write Custom Color sliders BEFORE activating MY_COLORS (Canon bar: 254=-2, 255=-1, 0, 1, 2)
    if film.mc == 11 then
        safe_set_prop(PROPS.con, s8(film.con))
        safe_set_prop(PROPS.shp, s8(film.shp))
        safe_set_prop(PROPS.sat, s8(film.sat))
        safe_set_prop(PROPS.r,   s8(film.r))
        safe_set_prop(PROPS.g,   s8(film.g))
        safe_set_prop(PROPS.b,   s8(film.b))
        safe_set_prop(PROPS.sk,  s8(film.sk))
    elseif film.mc == 3 then
        safe_set_prop(PROPS.con, s8(film.con))
        safe_set_prop(PROPS.shp, s8(film.shp))
    end
    safe_set_prop(PROPS.mc, film.mc)

    local target_wb = 0
    if wb_tint == 1 then
        target_wb = film.wb_film
        -- Propset 7+ inserted Shade=2, shifting Cloudy/Tungsten/Fluor by +1
        if PROP_SET >= 7 and target_wb >= 2 then
            target_wb = target_wb + 1
        end
    end
    safe_set_prop(PROPS.wb, target_wb)

    safe_set_prop(PROPS.ev1, film.ev)
    safe_set_prop(PROPS.ev2, film.ev)
end

local function nudge_live_view()
    local is_rec = get_mode()
    if is_rec then
        sleep(50)
        press("shoot_half")
        sleep(180)
        release("shoot_half")
        sleep(90)
    end
end

local function run_live_shoot_mode(idx, wb_tint, exp_left)
    flush_keys()
    draw_clear()
    apply_film_props(idx, wb_tint)
    nudge_live_view()
    draw_live_hud(idx, wb_tint, exp_left)

    local hud_tick = 0
    local dpad_tick = 0

    while true do
        if is_pressed("shoot_half") or is_pressed("shoot_full") then
            dpad_tick = 0
            -- Re-lock film recipe BEFORE Canon starts metering!
            apply_film_props(idx, wb_tint)
            sleep(45)
            press("shoot_half")

            local fired = false
            while is_pressed("shoot_half") or is_pressed("shoot_full") do
                if is_pressed("shoot_full") or is_pressed("shoot_full_only") then
                    local wt = 0
                    while (not get_shooting()) and wt < 1000 do
                        sleep(25)
                        wt = wt + 25
                    end
                    -- Fire cleanly WITHOUT rewriting propcases mid-exposure
                    press("shoot_full_only")
                    sleep(95)
                    release("shoot_full_only")
                    release("shoot_half")
                    fired = true
                    break
                end
                sleep(25)
            end

            if fired then
                local st = 0
                while get_shooting() and st < 4000 do
                    sleep(40)
                    st = st + 40
                end
                sleep(340)
                -- Record IMG_XXXX -> film_id for TRED Desktop Darkroom auto-matching!
                log_shot_roll(idx, wb_tint)
                -- Re-apply film recipe immediately after Canon post-shot cycle!
                apply_film_props(idx, wb_tint)
                nudge_live_view()

                exp_left = exp_left - 1
                if exp_left < 1 then exp_left = 36 end
                save_cfg(idx, wb_tint, exp_left)

                while is_pressed("shoot_half") or is_pressed("shoot_full") do
                    sleep(30)
                end
                draw_clear()
                draw_live_hud(idx, wb_tint, exp_left)
            else
                release("shoot_half")
                draw_live_hud(idx, wb_tint, exp_left)
            end

        elseif is_pressed("zoom_in") then
            press("zoom_in")
            while is_pressed("zoom_in") do sleep(25) end
            release("zoom_in")
            draw_live_hud(idx, wb_tint, exp_left)

        elseif is_pressed("zoom_out") then
            press("zoom_out")
            while is_pressed("zoom_out") do sleep(25) end
            release("zoom_out")
            draw_live_hud(idx, wb_tint, exp_left)

        elseif is_pressed("right") then
            -- Forward RIGHT (Flash) directly to Canon P-mode firmware (never hijacks to film menu!)
            click("right")
            while is_pressed("right") do sleep(25) end
            dpad_tick = get_tick_count()
            sleep(35)

        elseif is_pressed("left") then
            -- Forward LEFT (Macro/Focus) directly to Canon P-mode firmware
            click("left")
            while is_pressed("left") do sleep(25) end
            dpad_tick = get_tick_count()
            sleep(35)

        elseif is_pressed("up") then
            -- Forward UP (ISO/EV) directly to Canon P-mode firmware
            click("up")
            while is_pressed("up") do sleep(25) end
            dpad_tick = get_tick_count()
            sleep(35)

        elseif is_pressed("down") then
            -- Forward DOWN (Self-Timer/Drive) directly to Canon P-mode firmware
            click("down")
            while is_pressed("down") do sleep(25) end
            dpad_tick = get_tick_count()
            sleep(35)

        elseif is_pressed("set") then
            -- If user just used D-pad (Flash/Macro/Timer), SET confirms Canon popup instead of leaving live shoot!
            if dpad_tick > 0 and (get_tick_count() - dpad_tick) < 2500 then
                click("set")
                while is_pressed("set") do sleep(25) end
                dpad_tick = 0
                sleep(40)
            else
                flush_keys()
                return "menu", wb_tint, exp_left
            end

        elseif is_pressed("display") then
            flush_keys()
            dpad_tick = 0
            if wb_tint == 0 then wb_tint = 1 else wb_tint = 0 end
            save_cfg(idx, wb_tint, exp_left)
            apply_film_props(idx, wb_tint)
            nudge_live_view()
            draw_live_hud(idx, wb_tint, exp_left)

        elseif is_pressed("menu") then
            flush_keys()
            return "exit", wb_tint, exp_left

        else
            sleep(30)
            hud_tick = hud_tick + 1
            if hud_tick >= 45 then
                hud_tick = 0
                draw_live_hud(idx, wb_tint, exp_left)
            end
        end
    end
end

local PREV_OSD = nil
local function hide_chdk_osd()
    if get_config_value and set_config_value then
        if PREV_OSD == nil then
            local ok_o, v = pcall(get_config_value, 2001)
            if ok_o then PREV_OSD = v end
        end
        pcall(set_config_value, 2001, 0)
    end
end
local function restore_chdk_osd()
    if PREV_OSD ~= nil and set_config_value then
        pcall(set_config_value, 2001, PREV_OSD)
    end
end

function restore()
    release("shoot_full_only")
    release("shoot_half")
    set_exit_key("shoot_full")
    draw_clear()
    restore_chdk_osd()
    set_draw_title_line(1)
    set_console_autoredraw(1)
end

-- ==================== Main Entry ====================
set_exit_key("no_key")
set_console_autoredraw(-1)
set_draw_title_line(0)
hide_chdk_osd()
if cls then pcall(cls) end
sleep(140)
draw_clear()

local idx, wb_tint, exp_left = load_cfg()
collectgarbage("collect")

if BOOT_ANIM then
    play_boot_animation()
end

local running = true
local first_open = true

while running do
    flush_keys()
    paint_full_screen(idx, wb_tint, first_open)
    first_open = false

    local action = "exit"
    local tick_on = true

    while true do
        wait_click(450)

        if is_key("left") or is_key("zoom_out") then
            if step_cat_roll then idx = step_cat_roll(idx, -1)
            else idx = idx - 1; if idx < 1 then idx = #films end end
            on_roll_change(idx, wb_tint, -1)

        elseif is_key("right") or is_key("zoom_in") then
            if step_cat_roll then idx = step_cat_roll(idx, 1)
            else idx = idx + 1; if idx > #films then idx = 1 end end
            on_roll_change(idx, wb_tint, 1)

        elseif is_key("up") then
            if on_cat_change then
                idx = on_cat_change(idx, wb_tint, -1)
            else
                idx = idx - 1; if idx < 1 then idx = #films end
                on_roll_change(idx, wb_tint, -1)
            end

        elseif is_key("down") then
            if on_cat_change then
                idx = on_cat_change(idx, wb_tint, 1)
            else
                idx = idx + 1; if idx > #films then idx = 1 end
                on_roll_change(idx, wb_tint, 1)
            end

        elseif is_key("display") then
            if wb_tint == 0 then wb_tint = 1 else wb_tint = 0 end
            save_cfg(idx, wb_tint, exp_left)
            paint_full_screen(idx, wb_tint, false)

        elseif is_key("set") then
            action = "shoot"
            break

        elseif is_key("menu") then
            action = "exit"
            break

        else
            tick_on = not tick_on
            on_idle_tick(idx, wb_tint, tick_on)
        end
    end

    if action == "shoot" then
        exp_left = 36
        save_cfg(idx, wb_tint, exp_left)
        apply_film_props(idx, wb_tint)
        play_load_anim(idx)

        if films[idx].mc == 0 then
            draw_clear()
            nudge_live_view()
            running = false
        else
            local next_action
            next_action, wb_tint, exp_left = run_live_shoot_mode(idx, wb_tint, exp_left)
            if next_action ~= "menu" then
                running = false
            end
        end
    else
        running = false
    end
end

restore()
exit_alt()
sleep(50)
'''

    full_code = core_prefix + "\n" + theme_code + "\n" + core_suffix
    code = (
        full_code.replace("__BRAND__", brand)
        .replace("__BRAND_SHORT__", brand_short)
        .replace("__BOOT_ANIM__", boot_flag)
        .replace("__DEFAULT_WB__", str(wb_default))
        .replace("__USE_CN__", cn_flag)
        .replace("__THEME_ID__", tid)
        .replace("__GLYPH_TABLE__", glyph_table_lua)
        .replace("__UI_TOKENS__", "\n".join(ui_tokens_lines))
        .replace("__FILMS_TABLE__", "\n".join(film_entries_lua))
    )
    code = _compact_lua(code)
    ok, err = validate_generated_lua(code)
    if not ok:
        raise ValueError(f"Generated Lua ({tid}) failed safety check: {err}")
    return code


def _compact_lua(code: str) -> str:
    """Strip pure comment lines & indentation (preserving CHDK header) to minimize camera Lua RAM."""
    out: List[str] = []
    in_header = False
    for idx, line in enumerate(code.splitlines()):
        s = line.strip()
        if idx == 0 and s.startswith("--[["):
            in_header = True
            out.append(s)
            continue
        if in_header:
            out.append(s)
            if "--]]" in s:
                in_header = False
            continue
        if not s or s.startswith("--"):
            continue
        out.append(s)
    return "\n".join(out) + "\n"


def validate_generated_lua(code: str) -> Tuple[bool, str]:
    raw = code.encode("utf-8")
    if raw.startswith(b"\xef\xbb\xbf"):
        return (False, "Contains UTF-8 BOM")
    if any(b > 127 for b in raw):
        return (False, "Contains non-ASCII characters unsupported by CHDK bitmap font")
    for banned in ("call_event_proc", "call_func_ptr", "math.floor", "poke("):
        if banned in code:
            return (False, f"Contains forbidden token: {banned}")

    stripped = re.sub(r"--\[\[[\s\S]*?\]\]", "", code)
    stripped = re.sub(r"--[^\n]*", "", stripped)
    stripped = re.sub(r'"[^"]*"', '""', stripped)
    opens = len(re.findall(r"\b(function|if|for|while)\b", stripped))
    closes = len(re.findall(r"\bend\b", stripped))
    if opens != closes:
        return (False, f"Block balance mismatch: {opens} opens vs {closes} ends")
    if stripped.count("(") != stripped.count(")"):
        return (False, "Unbalanced parentheses")
    if stripped.count("{") != stripped.count("}"):
        return (False, "Unbalanced braces")
    return (True, "OK")
