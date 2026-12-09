"""
Six completely distinct, hand-crafted Camera OS Lua UI themes for Canon CHDK (480x240 & 360x240):
  1. cream_diary - 奶油拍立得手账 (Instax cream-ivory Polaroid, girls' & aesthetic favorite)
  2. analog35    - 35mm 电影胶卷暗房 (animated sprockets + 3D canister + LED meters)
  3. leica_m     - 德系红标极简画廊 (Bauhaus black gallery + red dot + scrolling vertical ruler)
  4. fuji_dial   - 富士物理模拟转盘 (rotating circular dial + red pointer + Q-menu tiles)
  5. gb_pocket   - 1998 复古掌机绿屏 (Game Boy dot-matrix + bouncing 8-bit cartridge)
  6. cyber_hud   - 赛博战术色域雷达 (animated radar blip trajectory + terminal roster)

Every theme supports:
  - Both 12x12 pixel Simplified Chinese (USE_CN=true) AND English (USE_CN=false)
  - Smooth multi-frame roll-switch animations (no abrupt blink-cuts!)
  - Zero-flicker single-buffer updates & AUTO-mode warning badge
"""
from __future__ import annotations

from typing import Dict, List

CAMERA_THEMES_METADATA: List[dict] = [
    {
        "id": "tred_cinema",
        "name": "TRED 3D ROLL",
        "cn_name": "TRED 立体胶卷",
        "tag": "5卷3D轮播",
        "desc": "5 卷金属胶卷轮播与分类筛选，切卷扫光过渡",
        "preview_bg": "#0A0B0F",
        "preview_accent": "#E5A932",
    },
    {
        "id": "hassel_tlr",
        "name": "HASSEL 500C",
        "cn_name": "哈苏腰平取景",
        "tag": "裂像毛玻璃",
        "desc": "1:1 腰平毛玻璃取景屏，切卷裂像对焦咬合",
        "preview_bg": "#111214",
        "preview_accent": "#D8D8DC",
    },
    {
        "id": "cassette_90s",
        "name": "TAPE DECK '88",
        "cn_name": "双轴磁带盒",
        "tag": "双轮旋转",
        "desc": "实体磁带盒外观，切卷与待机双卷轴连续转动",
        "preview_bg": "#0D0E10",
        "preview_accent": "#E0342E",
    },
    {
        "id": "slide_tray",
        "name": "SLIDE LIGHTBOX",
        "cn_name": "幻灯片灯箱",
        "tag": "3枚反转夹",
        "desc": "灯箱 3 枚 135 白色幻灯片夹，切卷卷帘切换",
        "preview_bg": "#0A0A0C",
        "preview_accent": "#F4F4F0",
    },
    {
        "id": "braun_meter",
        "name": "BRAUN METER",
        "cn_name": "博朗工业测光",
        "tag": "指针表盘",
        "desc": "博朗实体按键面板与白底模拟指针表盘摆动",
        "preview_bg": "#141416",
        "preview_accent": "#F4C430",
    },
    {
        "id": "contax_lcd",
        "name": "CONTAX TITAN",
        "cn_name": "康泰时钛金屏",
        "tag": "钛金滚轮",
        "desc": "拉丝钛金顶板、黑底琥珀屏与右侧滚花拨轮",
        "preview_bg": "#C2C4CA",
        "preview_accent": "#F4C430",
    },
    {
        "id": "cream_diary",
        "name": "CREAM DIARY",
        "cn_name": "拍立得白底",
        "tag": "相纸显影",
        "desc": "白底相纸卡片与浅黄顶栏，切卷无闪显影拉幕",
        "preview_bg": "#FFFFFF",
        "preview_accent": "#FA8072",
    },
    {
        "id": "analog35",
        "name": "ANALOG 35MM",
        "cn_name": "35mm 暗房",
        "tag": "齿孔过片",
        "desc": "上下齿孔滚动、胶卷罐换色过片与四项刻度条",
        "preview_bg": "#08080A",
        "preview_accent": "#F4C430",
    },
    {
        "id": "leica_m",
        "name": "LEICA M-OS",
        "cn_name": "极简黑底",
        "tag": "红点刻度",
        "desc": "黑底红点与右侧纵向刻度尺滚动切换",
        "preview_bg": "#08080A",
        "preview_accent": "#E0342E",
    },
    {
        "id": "fuji_dial",
        "name": "FUJI X-DIAL",
        "cn_name": "模拟转盘",
        "tag": "机械拨盘",
        "desc": "左侧圆形刻度拨盘转动切换，右侧六格参数表",
        "preview_bg": "#08080A",
        "preview_accent": "#74E894",
    },
    {
        "id": "gb_pocket",
        "name": "POCKET '98",
        "cn_name": "复古绿屏",
        "tag": "像素卡带",
        "desc": "绿色单色液晶与 8-bit 卡带标签扫描切换",
        "preview_bg": "#74E894",
        "preview_accent": "#08080A",
    },
    {
        "id": "cyber_hud",
        "name": "COLOR RADAR",
        "cn_name": "色域坐标",
        "tag": "坐标移点",
        "desc": "左侧冷暖/饱和二维坐标移点，右侧胶卷列表",
        "preview_bg": "#08080A",
        "preview_accent": "#6EC4FF",
    },
]

# ==============================================================================
# THEME 0: CREAM DIARY (Warm Ivory Polaroid Instax Aesthetic — Girls' Favorite!)
# ==============================================================================
THEME_CREAM_LUA = r'''
local CR_BG   = C_WHITE
local CR_CARD = C_YELLOW_LIGHT
local CR_LINE = C_GREY_LIGHT
local CR_INK  = C_BLACK
local CR_SUB  = C_GREY_DARK
local CR_PINK = C_RED_LIGHT

local function draw_polaroid_card(x, y, film)
    -- Soft drop shadow
    box(x + 5, y + 5, x + 109, y + 123, C_GREY_LIGHT)
    -- Crisp white Polaroid photo frame
    box(x, y, x + 104, y + 118, C_WHITE)
    draw_rect(x, y, x + 104, y + 118, C_GREY, 1)
    -- Inner colored film window (simulated mini snapshot!)
    box(x + 8, y + 8, x + 96, y + 86, film.body)
    -- Soft sky/sun decorative hills inside Polaroid photo
    box(x + 8, y + 58, x + 96, y + 86, film.shade)
    draw_ellipse_filled(x + 76, y + 26, 10, 10, film.hi)
    -- Crisp film code centered in photo
    draw_string(x + 22, y + 28, film.code, film.txt, film.body, 2, 2)
    -- Polaroid chin handwriting label
    draw_string(x + 12, y + 95, pad(film.name, 10), CR_INK, C_WHITE, 1, 1)
end

local function draw_cream_chrome(idx, wb_tint)
    box(0, 0, W - 1, H - 1, CR_BG)
    -- Pastel butter-yellow top header ribbon
    box(0, 0, W - 1, 34, CR_CARD)
    draw_line(0, 34, W - 1, 34, C_YELLOW)
    draw_ellipse_filled(18, 17, 6, 6, CR_PINK)
    draw_string(30, 9, pad(BRAND_SHORT, 6), CR_INK, CR_CARD, 1, 1)
    draw_txt(84, 11, T_LAB_DIARY, "DIARY", CR_SUB, CR_CARD)

    local wbx = WIDE and (W - 166) or (W - 144)
    if wb_tint == 0 then
        box(wbx, 7, wbx + 78, 27, C_WHITE)
        draw_rect(wbx, 7, wbx + 78, 27, C_GREEN, 1)
        draw_txt(wbx + 8, 11, T_WB_FLASH, "FLASH", C_GREEN_DARK, C_WHITE)
    else
        box(wbx, 7, wbx + 78, 27, CR_PINK)
        draw_txt(wbx + 8, 11, T_WB_TINT, "TINT", C_WHITE, CR_PINK)
    end
    draw_string(W - 60, 9, string.format("%02d/%02d", idx, #films), CR_INK, CR_CARD, 1, 1)

    -- Soft bottom footer ribbon
    box(0, H - 28, W - 1, H - 1, CR_CARD)
    draw_line(0, H - 28, W - 1, H - 28, C_YELLOW)
    draw_txt(14, H - 20, T_HINT_BAR, "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", CR_SUB, CR_CARD)
end

local function draw_cream_info(idx, full_paint)
    local film = films[idx]
    local ix = WIDE and 156 or 136
    local ix2 = W - 16
    if full_paint then
        box(ix, 44, ix2, 188, CR_BG)
    end

    -- Clear only thin 14px Chinese title row (zero whole-panel white flash!)
    box(ix, 44, ix2, 64, CR_BG)
    if is_auto_mode() then
        box(ix, 44, ix2, 64, C_RED)
        draw_txt(ix + 8, 48, T_WARN_AUTO, "TURN DIAL TO P!", C_WHITE, C_RED)
    else
        draw_txt(ix, 46, film.cn_name, film.name, CR_INK, CR_BG)
    end

    draw_string(ix, 72, pad(film.name, 10), CR_INK, CR_BG, 2, 2)
    box(ix, 108, ix + 84, 111, CR_PINK)
    box(ix + 84, 109, ix2 - 4, 110, CR_LINE)

    box(ix, 116, ix2, 132, CR_BG)
    draw_txt(ix, 118, film.cn_tag, WIDE and film.tag or film.stag, CR_SUB, CR_BG)
    draw_string(ix, 142, "ISO " .. pad(film.iso, 3) .. "  EV " .. pad(film.ev_lbl, 4), CR_INK, CR_BG, 1, 1)

    -- 4 Pastel rounded palette circles (overpainted directly in-place!)
    local px = ix + 10
    for i = 1, 4 do
        draw_ellipse_filled(px, 174, 9, 9, film.swatch[i])
        draw_ellipse(px, 174, 9, 9, C_GREY)
        px = px + 26
    end

    -- Minimal dot pagination at bottom of stage (only clear 8px strip!)
    local dot_y = 198
    box(16, dot_y - 4, W - 16, dot_y + 4, CR_BG)
    local start_x = (W - (#films * 18)) / 2
    for i = 1, #films do
        local dx = start_x + (i - 1) * 18
        if i == idx then
            box(dx - 4, dot_y - 3, dx + 8, dot_y + 3, CR_PINK)
        else
            box(dx, dot_y - 2, dx + 4, dot_y + 2, C_GREY_LIGHT)
        end
    end
end

local function draw_cream_polaroid_anim(idx, dir, full_frame)
    local film = films[idx]
    local px = WIDE and 24 or 14
    local py = 50
    if full_frame then
        draw_polaroid_card(px, py, film)
        return
    end
    -- ZERO-FLICKER 4-frame Polaroid developing curtain wipe inside photo window!
    if dir ~= 0 then
        for s = 1, 4 do
            local h_cur = (78 * s) / 4
            if dir > 0 then
                box(px + 8, py + 8, px + 96, py + 8 + h_cur, film.body)
                if py + 8 + h_cur < py + 85 then
                    draw_line(px + 8, py + 8 + h_cur, px + 96, py + 8 + h_cur, C_WHITE)
                end
            else
                box(px + 8, py + 86 - h_cur, px + 96, py + 86, film.body)
                if py + 86 - h_cur > py + 9 then
                    draw_line(px + 8, py + 86 - h_cur, px + 96, py + 86 - h_cur, C_WHITE)
                end
            end
            sleep(18)
        end
    end
    box(px + 8, py + 8, px + 96, py + 86, film.body)
    box(px + 8, py + 58, px + 96, py + 86, film.shade)
    draw_ellipse_filled(px + 76, py + 26, 10, 10, film.hi)
    draw_string(px + 22, py + 28, film.code, film.txt, film.body, 2, 2)
    draw_string(px + 12, py + 95, pad(film.name, 10), CR_INK, C_WHITE, 1, 1)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, CR_BG)
    -- Soft pastel card expands from center
    for s = 1, 5 do
        local hw = (130 * s) / 5
        local hh = (76 * s) / 5
        box(mx - hw, my - hh, mx + hw, my + hh, CR_CARD)
        draw_rect(mx - hw, my - hh, mx + hw, my + hh, CR_PINK, 1)
        sleep(24)
    end
    draw_string(mx - (#BRAND_FULL * 8), my - 24, BRAND_FULL, CR_INK, CR_CARD, 2, 2)
    draw_txt(mx - 48, my + 18, T_BOOT_SUB, "FILM DIARY", CR_PINK, CR_CARD)
    for p = 1, 5 do
        wait_click(60)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_cream_chrome(idx, wb_tint)
    draw_cream_polaroid_anim(idx, 0, true)
    draw_cream_info(idx, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 60, 9, string.format("%02d/%02d", idx, #films), CR_INK, CR_CARD, 1, 1)
    draw_cream_polaroid_anim(idx, dir, false)
    draw_cream_info(idx, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local px = WIDE and 24 or 14
    draw_ellipse_filled(18, 17, 4, 4, tick_on and CR_PINK or C_YELLOW)
    draw_ellipse_filled(px + 76, 76, 4, 4, tick_on and C_WHITE or films[idx].hi)
end

local function play_load_anim(idx)
    local film = films[idx]
    local mx, my = W / 2, H / 2
    box(0, 36, W - 1, H - 30, CR_BG)
    -- Polaroid developing slide-up animation!
    for y = 92, 48, -11 do
        box(mx - 58, 42, mx + 62, 184, CR_BG)
        draw_polaroid_card(mx - 52, y, film)
        sleep(30)
    end
    box(mx - 86, 174, mx + 86, 196, CR_PINK)
    draw_txt(mx - 48, 179, T_LOADED_OK, "READY 36 EXP", C_WHITE, CR_PINK)
    sleep(280)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 10 + #badge * 8, 22, C_WHITE)
    draw_rect(6, 4, 10 + #badge * 8, 22, CR_PINK, 1)
    draw_string(8, 5, badge, CR_INK, C_WHITE, 1, 1)
end
'''

# ==============================================================================
# THEME 1: ANALOG 35MM (Smooth 6-Frame Eased Canister Glide + Sprocket Rails)
# ==============================================================================
THEME_ANALOG35_LUA = r'''
local sprocket_phase = 0
local function draw_sprockets(phase)
    local step = 24
    local hole_w = 11
    local offset = phase % step
    if offset < 0 then offset = offset + step end
    box(0, 0, W - 1, 11, C_GREY_DARK)
    box(0, H - 12, W - 1, H - 1, C_GREY_DARK)
    draw_line(0, 11, W - 1, 11, C_GREY)
    draw_line(0, H - 12, W - 1, H - 12, C_GREY)
    local x = offset - step
    while x < W do
        local hx1, hx2 = x, x + hole_w
        if hx2 >= 2 and hx1 <= W - 3 then
            if hx1 < 2 then hx1 = 2 end
            if hx2 > W - 3 then hx2 = W - 3 end
            box(hx1, 3, hx2, 8, C_BLACK)
            draw_line(hx1, 2, hx2, 2, C_GREY)
            box(hx1, H - 9, hx2, H - 4, C_BLACK)
            draw_line(hx1, H - 10, hx2, H - 10, C_GREY)
        end
        x = x + step
    end
end

local function draw_hero_canister(x, y, film, tongue_len)
    local tl = tongue_len or 24
    if tl > 0 then
        box(x + 62, y + 16, x + 66, y + 92, C_GREY_DARK)
        local tx1, tx2 = x + 67, x + 67 + tl
        box(tx1, y + 24, tx2, y + 84, C_YELLOW_DARK)
        draw_line(tx1, y + 24, tx2, y + 24, C_YELLOW)
        draw_line(tx1, y + 84, tx2, y + 84, C_GREY_DARK)
        if tl >= 12 then
            box(tx2 - 8, y + 24, tx2, y + 36, C_BLACK)
            draw_line(tx2 - 8, y + 36, tx2, y + 36, C_YELLOW)
        end
        local sx = tx1 + 4
        while sx + 5 < tx2 - 4 do
            box(sx, y + 27, sx + 4, y + 31, C_BLACK)
            box(sx, y + 77, sx + 4, y + 81, C_BLACK)
            sx = sx + 10
        end
    end
    box(x + 22, y, x + 42, y + 8, C_GREY_LIGHT)
    box(x + 24, y + 1, x + 27, y + 7, C_WHITE)
    box(x + 38, y + 1, x + 42, y + 7, C_GREY)
    box(x, y + 8, x + 64, y + 15, C_GREY)
    draw_line(x + 1, y + 8, x + 63, y + 8, C_WHITE)
    draw_line(x + 1, y + 15, x + 63, y + 15, C_GREY_DARK)
    box(x + 3, y + 16, x + 61, y + 94, film.body)
    box(x + 7, y + 17, x + 12, y + 93, film.hi)
    box(x + 14, y + 17, x + 15, y + 93, film.hi)
    box(x + 50, y + 17, x + 61, y + 93, film.shade)
    draw_line(x + 3, y + 16, x + 3, y + 94, C_GREY_LIGHT)
    box(x + 3, y + 72, x + 61, y + 88, C_BLACK)
    draw_string(x + 16, y + 73, "35MM", film.accent, C_BLACK, 1, 1)
    draw_string(x + 17, y + 30, film.code, film.txt, film.body, 2, 2)
    box(x, y + 95, x + 64, y + 102, C_GREY)
    draw_line(x + 1, y + 95, x + 63, y + 95, C_GREY_LIGHT)
    draw_line(x + 1, y + 102, x + 63, y + 102, C_GREY_DARK)
end

local function draw_meter(x, y, label, level, accent, seg_w, seg_step)
    draw_string(x, y, label, C_GREY_LIGHT, C_BLACK, 1, 1)
    local bx = x + 32
    for i = 1, 5 do
        local col = (i <= level) and accent or C_GREY_DARK
        box(bx, y + 3, bx + seg_w, y + 11, col)
        bx = bx + seg_step
    end
end

local function draw_a35_header(idx, wb_tint, led_bright)
    local film = films[idx]
    box(12, 20, 18, 26, led_bright and film.accent or film.accent_dk)
    draw_string(26, 16, pad(BRAND_SHORT, 6), C_WHITE, C_BLACK, 1, 1)
    if WIDE then
        draw_string(78, 16, "//", film.accent, C_BLACK, 1, 1)
        draw_txt(98, 18, T_LAB_35, "35MM LAB", C_GREY_LIGHT, C_BLACK)
        box(210, 15, 326, 33, C_BLACK)
        if wb_tint == 0 then
            draw_rect(210, 15, 326, 33, C_GREEN_LIGHT, 1)
            draw_txt(222, 18, T_WB_FLASH, "WB:FLASH OK", C_GREEN_LIGHT, C_BLACK)
        else
            draw_rect(210, 15, 326, 33, C_YELLOW, 1)
            draw_txt(222, 18, T_WB_TINT, "WB:FILM TINT", C_YELLOW, C_BLACK)
        end
        box(336, 15, 390, 33, C_BLACK)
        draw_rect(336, 15, 390, 33, C_GREY, 1)
        draw_string(343, 17, pad(film.ev_lbl, 5), C_WHITE, C_BLACK, 1, 1)
        box(398, 15, W - 14, 33, C_GREY_DARK)
        draw_rect(398, 15, W - 14, 33, film.accent, 1)
        draw_string(412, 17, string.format("%02d/%02d", idx, #films), C_WHITE, C_GREY_DARK, 1, 1)
    else
        box(136, 15, 248, 33, C_BLACK)
        draw_rect(136, 15, 248, 33, (wb_tint == 0) and C_GREEN_LIGHT or C_YELLOW, 1)
        draw_txt(148, 18, (wb_tint == 0) and T_WB_FLASH or T_WB_TINT, (wb_tint == 0) and "FLASH" or "TINT", (wb_tint == 0) and C_GREEN_LIGHT or C_YELLOW, C_BLACK)
        box(W - 68, 15, W - 12, 33, C_GREY_DARK)
        draw_rect(W - 68, 15, W - 12, 33, film.accent, 1)
        draw_string(W - 60, 17, string.format("%02d/%02d", idx, #films), C_WHITE, C_GREY_DARK, 1, 1)
    end
    box(12, 37, W - 13, 38, C_GREY_DARK)
    box(12, 37, 136, 38, film.accent)
end

local function draw_a35_timeline(idx)
    local film = films[idx]
    local x1, x2, count, gap = 14, W - 15, #films, 4
    local seg_w = (x2 - x1 - gap * (count - 1)) / count
    for i = 1, count do
        local sx1 = x1 + (i - 1) * (seg_w + gap)
        local sx2 = sx1 + seg_w
        if i == idx then
            box(sx1, 185, sx2, 201, film.accent)
            draw_string(sx1 + (seg_w - 16) / 2, 186, string.format("%02d", i), film.txt, film.accent, 1, 1)
        else
            box(sx1, 185, sx2, 201, C_BLACK)
            box(sx1, 190, sx2, 198, C_GREY_DARK)
            draw_line(sx1, 190, sx2, 190, C_GREY)
        end
    end
end

local function draw_a35_footer(idx)
    box(10, 204, W - 11, 224, C_BLACK)
    draw_txt(16, 208, T_HINT_BAR, "DIAL:ROLL   DISP:WB   SET:LOAD&SHOOT   MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function draw_a35_spec(idx, sweep, full_paint)
    local film = films[idx]
    local cx1, cy1, cx2, cy2 = 196, 46, W - 14, 178
    if not WIDE then cx1, cx2 = 132, W - 12 end
    if full_paint then
        box(cx1 + 4, cy1 + 2, cx2 - 2, cy2 - 2, C_BLACK)
        draw_rect(cx1, cy1, cx2, cy2, C_GREY_DARK, 1)
    end
    box(cx1, cy1, cx1 + 3, cy2, film.accent)

    if is_auto_mode() then
        box(cx1 + 10, cy1 + 6, cx2 - 10, cy1 + 24, C_RED)
        draw_txt(cx1 + 16, cy1 + 9, T_WARN_AUTO, "SET DIAL TO P!", C_WHITE, C_RED)
    else
        draw_string(cx1 + 12, cy1 + 6, pad(film.name, 10), C_WHITE, C_BLACK, 2, 2)
    end
    if WIDE and not is_auto_mode() then
        box(cx2 - 58, cy1 + 10, cx2 - 10, cy1 + 32, C_GREY_DARK)
        draw_rect(cx2 - 58, cy1 + 10, cx2 - 10, cy1 + 32, film.accent, 1)
        draw_string(cx2 - 46, cy1 + 14, pad(film.iso, 3), C_WHITE, C_GREY_DARK, 1, 1)
    end

    local ly, lx1, lx2 = cy1 + 40, cx1 + 12, cx2 - 10
    if sweep then
        box(lx1, ly, lx2, ly + 1, C_GREY_DARK)
        for s = 1, 4 do box(lx1, ly, lx1 + ((lx2 - lx1) * s) / 4, ly + 1, film.accent); sleep(12) end
    else
        box(lx1, ly, lx2, ly + 1, film.accent)
    end

    box(cx1 + 10, cy1 + 46, cx2 - 4, cy1 + 62, C_BLACK)
    draw_txt(cx1 + 14, cy1 + 48, film.cn_tag, WIDE and film.tag or film.stag, film.accent, C_BLACK)

    if WIDE then
        draw_meter(cx1 + 14, cy1 + 72, "CON", film.m_con, film.accent, 11, 15)
        draw_meter(cx1 + 140, cy1 + 72, "SHP", film.m_shp, film.accent, 11, 15)
        draw_meter(cx1 + 14, cy1 + 92, "SAT", film.m_sat, film.accent, 11, 15)
        draw_meter(cx1 + 140, cy1 + 92, "WRM", film.m_wrm, film.accent, 11, 15)
        draw_string(cx1 + 14, cy1 + 112, "DNA", C_GREY_LIGHT, C_BLACK, 1, 1)
        local px = cx1 + 48
        for i = 1, 4 do
            box(px, cy1 + 114, px + 44, cy1 + 124, film.swatch[i])
            draw_rect(px, cy1 + 114, px + 44, cy1 + 124, C_GREY, 1)
            px = px + 50
        end
    else
        draw_meter(cx1 + 10, cy1 + 72, "CON", film.m_con, film.accent, 7, 11)
        draw_meter(cx1 + 110, cy1 + 72, "SHP", film.m_shp, film.accent, 7, 11)
        draw_meter(cx1 + 10, cy1 + 92, "SAT", film.m_sat, film.accent, 7, 11)
        draw_meter(cx1 + 110, cy1 + 92, "WRM", film.m_wrm, film.accent, 7, 11)
    end
end

local function draw_a35_carousel(idx, dir, full_paint)
    local film = films[idx]
    local hero_x, hero_y, tl, bx1, bx2 = 54, 53, 24, 18, 184
    if not WIDE then hero_x, tl, bx1, bx2 = 20, 18, 12, 122 end

    if full_paint then
        box(bx1, 46, bx2, 178, C_BLACK)
        draw_hero_canister(hero_x, hero_y, film, tl)
    elseif dir ~= 0 then
        -- ZERO-FLICKER 4-frame film-advance curtain wipe + rolling top/bottom sprockets!
        for s = 1, 4 do
            local ch = (78 * s) / 4
            if dir > 0 then
                box(hero_x + 3, hero_y + 16, hero_x + 61, hero_y + 16 + ch, film.body)
                box(hero_x + 7, hero_y + 17, hero_x + 12, hero_y + 16 + ch, film.hi)
                box(hero_x + 50, hero_y + 17, hero_x + 61, hero_y + 16 + ch, film.shade)
            else
                box(hero_x + 3, hero_y + 94 - ch, hero_x + 61, hero_y + 94, film.body)
                box(hero_x + 7, hero_y + 94 - ch, hero_x + 12, hero_y + 93, film.hi)
                box(hero_x + 50, hero_y + 94 - ch, hero_x + 61, hero_y + 93, film.shade)
            end
            sprocket_phase = sprocket_phase - (dir * 6)
            draw_sprockets(sprocket_phase)
            sleep(18)
        end
        draw_hero_canister(hero_x, hero_y, film, tl)
    else
        draw_hero_canister(hero_x, hero_y, film, tl)
    end
    draw_corners(bx1, 46, bx2, 178, 10, film.accent)
    box(bx1 + 6, 158, bx2 - 6, 174, C_BLACK)
    draw_txt(bx1 + 14, 160, film.cn_name, "35MM // " .. pad(film.iso, 3), C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mid_y, mid_x = H / 2, W / 2
    for step = 1, 5 do
        local band = (mid_y * step) / 5
        box(0, 0, W - 1, band, C_BLACK)
        box(0, H - band, W - 1, H - 1, C_BLACK)
        if step < 5 then
            draw_line(0, band, W - 1, band, C_YELLOW)
            draw_line(0, H - band, W - 1, H - band, C_YELLOW)
        end
        sleep(20)
    end
    for step = 1, 4 do
        local hw = (mid_x * step) / 4
        box(mid_x - hw, mid_y - 1, mid_x + hw, mid_y + 1, C_YELLOW_LIGHT)
        sleep(16)
    end
    box(0, mid_y - 2, W - 1, mid_y + 2, C_BLACK)
    draw_sprockets(0)
    local ex, ey = mid_x - 42, 46
    box(ex, ey + 10, ex + 84, ey + 56, C_GREY_DARK)
    draw_rect(ex, ey + 10, ex + 84, ey + 56, C_WHITE, 1)
    box(ex + 6, ey + 4, ex + 32, ey + 10, C_GREY_LIGHT)
    box(ex + 62, ey + 4, ex + 74, ey + 10, C_YELLOW)
    box(ex + 70, ey + 16, ex + 76, ey + 22, C_RED)
    draw_ellipse_filled(ex + 44, ey + 34, 18, 16, C_BLACK)
    draw_ellipse(ex + 44, ey + 34, 18, 16, C_WHITE)
    draw_ellipse(ex + 44, ey + 34, 12, 11, C_YELLOW)
    draw_ellipse_filled(ex + 44, ey + 34, 6, 5, C_BLUE_DARK)
    box(ex + 40, ey + 31, ex + 43, ey + 33, C_WHITE)
    draw_corners(WIDE and 80 or 40, 30, W - (WIDE and 80 or 40), H - 30, 14, C_YELLOW)
    draw_string(mid_x - (#BRAND_FULL * 8), 116, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mid_x - 56, 154, T_BOOT_SUB, "ANALOG 35MM v4.0", C_YELLOW, C_BLACK)
    local bw = WIDE and 100 or 86
    draw_rect(mid_x - bw, 178, mid_x + bw, 188, C_GREY, 1)
    for p = 1, 6 do
        box(mid_x - bw + 2, 180, mid_x - bw + 2 + ((bw * 2 - 4) * p) / 6, 186, C_YELLOW)
        sprocket_phase = sprocket_phase - 4
        draw_sprockets(sprocket_phase)
        wait_click(35)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_sprockets(sprocket_phase)
    draw_a35_header(idx, wb_tint, true)
    draw_a35_footer(idx)
    draw_a35_timeline(idx)
    draw_a35_carousel(idx, 0, true)
    draw_a35_spec(idx, false, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_a35_header(idx, wb_tint, true)
    draw_a35_timeline(idx)
    draw_a35_carousel(idx, dir, false)
    draw_a35_spec(idx, true, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    box(12, 20, 18, 26, tick_on and films[idx].accent or films[idx].accent_dk)
    sprocket_phase = sprocket_phase - 2
    draw_sprockets(sprocket_phase)
end

local function play_load_anim(idx)
    local film = films[idx]
    box(12, 42, W - 13, 202, C_BLACK)
    local pad_x, can_x, txt_x = 18, 28, 124
    if WIDE then pad_x, can_x, txt_x = 36, 56, 158 end
    draw_corners(pad_x, 56, W - pad_x, 188, 12, film.accent)
    draw_txt(txt_x, 72, T_WINDING, "WINDING FILM...", film.accent, C_BLACK)
    draw_string(txt_x, 92, film.name, C_WHITE, C_BLACK, 2, 2)
    local gx1, gx2 = txt_x, W - pad_x - 16
    draw_rect(gx1, 134, gx2, 148, C_GREY_LIGHT, 1)
    for step = 1, 6 do
        draw_hero_canister(can_x, 70, film, 14 + step * 2)
        box(gx1 + 2, 136, gx1 + 2 + ((gx2 - gx1 - 4) * step) / 6, 146, film.accent)
        sprocket_phase = sprocket_phase - 8
        draw_sprockets(sprocket_phase)
        sleep(40)
    end
    box(gx1 - 2, 154, gx2 + 2, 174, film.accent)
    draw_txt(gx1 + 10, 158, T_LOADED_OK, "READY // 36 EXP", film.txt, film.accent)
    sleep(250)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 10 + #badge * 8, 22, C_BLACK)
    draw_rect(6, 4, 10 + #badge * 8, 22, film.accent, 1)
    draw_string(8, 5, badge, film.accent, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 2: LEICA M-OS (Smooth Vertical Ruler Scroll Animation)
# ==============================================================================
THEME_LEICA_LUA = r'''
local function draw_leica_dot(cx, cy, r)
    draw_ellipse_filled(cx, cy, r, r, C_RED)
    draw_ellipse(cx, cy, r, r, C_RED_LIGHT)
end

local function draw_leica_header(idx, wb_tint)
    draw_leica_dot(24, 22, 9)
    draw_string(42, 14, pad(BRAND_SHORT, 6) .. " M-OS", C_WHITE, C_BLACK, 1, 1)
    draw_txt(W - 154, 16, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "WB:TINT" or "WB:AUTO", (wb_tint == 1) and C_YELLOW or C_GREY_LIGHT, C_BLACK)
    draw_string(W - 72, 14, string.format("%02d / %02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    draw_line(14, 38, W - 15, 38, C_GREY_DARK)
    box(14, 37, 88, 38, C_RED)
end

local function draw_leica_wheel(idx, dir, full_paint)
    local rx1 = WIDE and (W - 144) or (W - 110)
    local rx2 = W - 14
    local prev_i = idx - 1; if prev_i < 1 then prev_i = #films end
    local next_i = idx + 1; if next_i > #films then next_i = 1 end

    if full_paint then
        box(rx1 - 2, 46, rx2, 196, C_BLACK)
        draw_line(rx1, 48, rx1, 194, C_GREY_DARK)
        box(rx1 + 10, 104, rx2, 138, C_GREY_DARK)
        draw_rect(rx1 + 10, 104, rx2, 138, C_RED, 1)
        box(rx1 + 10, 104, rx1 + 13, 138, C_RED)
    end

    -- ZERO-FLICKER 4-frame vertical tick-strip scroll (only repaints 10px ruler column!)
    local steps = (dir ~= 0) and { dir * 9, dir * 6, dir * 3, 0 } or { 0 }
    for s = 1, #steps do
        local dy = steps[s]
        box(rx1 + 1, 48, rx1 + 9, 194, C_BLACK)
        for y = 54, 188, 12 do
            local ty = y + (dy % 12)
            if ty >= 48 and ty <= 194 then
                draw_line(rx1 + 1, ty, rx1 + ((ty >= 110 and ty <= 132) and 9 or 5), ty, C_GREY)
            end
        end
        box(rx1 - 2, 118, rx1 + 7, 123, C_RED)
        if #steps > 1 then sleep(18) end
    end
    local nw = WIDE and 10 or 8
    draw_string(rx1 + 16, 60, pad(films[prev_i].name, nw), C_GREY, C_BLACK, 1, 1)
    draw_string(rx1 + 18, 113, pad(films[idx].name, nw), C_WHITE, C_GREY_DARK, 1, 1)
    draw_string(rx1 + 16, 162, pad(films[next_i].name, nw), C_GREY, C_BLACK, 1, 1)
end

local function draw_leica_main_card(idx, anim, full_paint)
    local film = films[idx]
    local lx = 22
    local rx_lim = WIDE and (W - 152) or (W - 118)
    if full_paint then
        box(lx, 46, rx_lim, 198, C_BLACK)
    end
    box(lx, 50, rx_lim, 68, C_BLACK)
    if is_auto_mode() then
        box(lx, 50, lx + 180, 68, C_RED)
        draw_txt(lx + 6, 53, T_WARN_AUTO, "SET DIAL TO P!", C_WHITE, C_RED)
    else
        draw_txt(lx, 54, film.cn_name, "ISO " .. pad(film.iso, 3), C_GREY_LIGHT, C_BLACK)
    end
    draw_string(lx, 78, pad(film.name, 10), C_WHITE, C_BLACK, 2, 2)
    local rw = WIDE and 250 or 190
    box(lx, 116, lx + rw, 117, C_GREY_DARK)
    if anim then
        for s = 1, 4 do box(lx, 116, lx + (80 * s) / 4, 117, C_RED); sleep(14) end
    else
        box(lx, 116, lx + 80, 117, C_RED)
    end
    box(lx, 124, rx_lim, 140, C_BLACK)
    draw_txt(lx, 126, film.cn_tag, WIDE and film.tag or film.stag, C_GREY_LIGHT, C_BLACK)
    local stat_line = WIDE
        and string.format("EV %s  CON %+d  SHP %+d  SAT %+d", pad(film.ev_lbl, 4), film.con, film.shp, film.sat)
        or  string.format("EV %s  C%+d S%+d A%+d", pad(film.ev_lbl, 4), film.con, film.shp, film.sat)
    draw_string(lx, 148, pad(stat_line, WIDE and 30 or 22), C_WHITE, C_BLACK, 1, 1)
    local dx = lx + 8
    for i = 1, 4 do
        draw_ellipse_filled(dx, 180, 7, 7, film.swatch[i])
        draw_ellipse(dx, 180, 7, 7, C_GREY)
        dx = dx + 22
    end
    draw_string(lx + 104, 172, pad(film.base_lbl, 14), C_GREY, C_BLACK, 1, 1)
end

local function draw_leica_footer()
    draw_line(14, 206, W - 15, 206, C_GREY_DARK)
    draw_txt(16, 214, T_HINT_BAR, "DIAL:SELECT  DISP:WB  SET:LOAD&SHOOT  MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    for r = 3, 21, 3 do draw_leica_dot(mx, my - 22, r); sleep(22) end
    draw_line(mx - 80, my - 22, mx - 28, my - 22, C_GREY)
    draw_line(mx + 28, my - 22, mx + 80, my - 22, C_GREY)
    draw_string(mx - (#BRAND_FULL * 8), my + 14, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mx - 48, my + 54, T_BOOT_SUB, "M-SYSTEM v4.0", C_GREY_LIGHT, C_BLACK)
    for p = 1, 5 do wait_click(60); if not is_key("no_key") then break end end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_leica_header(idx, wb_tint)
    draw_leica_main_card(idx, false, true)
    draw_leica_wheel(idx, 0, true)
    draw_leica_footer()
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 72, 14, string.format("%02d / %02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    draw_leica_wheel(idx, dir, false)
    draw_leica_main_card(idx, true, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local rx1 = WIDE and (W - 144) or (W - 110)
    draw_ellipse_filled(24, 22, 3, 3, tick_on and C_RED_LIGHT or C_RED)
    box(rx1 - 2, 118, rx1 + 7, 123, tick_on and C_RED_LIGHT or C_RED)
end

local function play_load_anim(idx)
    local film = films[idx]
    local mx, my = W / 2, H / 2
    box(0, 42, W - 1, 204, C_BLACK)
    draw_leica_dot(mx, my - 28, 12)
    draw_string(mx - (#film.name * 8), my - 4, film.name, C_WHITE, C_BLACK, 2, 2)
    box(mx - 70, my + 36, mx + 70, my + 38, C_GREY_DARK)
    for s = 1, 5 do box(mx - 70, my + 36, mx - 70 + (140 * s) / 5, my + 38, C_RED); sleep(40) end
    draw_txt(mx - 48, my + 48, T_LOADED_OK, "LOCKED // 36 EXP", C_GREY_LIGHT, C_BLACK)
    sleep(220)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local txt = string.format("  %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 14 + #txt * 8, 22, C_BLACK)
    draw_ellipse_filled(14, 13, 4, 4, C_RED)
    draw_string(20, 5, txt, C_WHITE, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 3: FUJI X-DIAL (Animated Rotating Circular Dial + Q-Menu Grid)
# ==============================================================================
THEME_FUJI_LUA = r'''
local dial_angle = 0

local function draw_fuji_dial_ticks(idx, ang)
    local film = films[idx]
    local cx = WIDE and 98 or 78
    local cy = 122
    local rx, ry = WIDE and 66 or 54, WIDE and 60 or 50
    local ticks = {
        { 0, -(ry - 4) }, { (rx * 7) / 10, -(ry * 7) / 10 },
        { rx - 4, 0 },    { (rx * 7) / 10, (ry * 7) / 10 },
        { 0, ry - 4 },    { -(rx * 7) / 10, (ry * 7) / 10 },
        { -(rx - 4), 0 }, { -(rx * 7) / 10, -(ry * 7) / 10 },
    }
    for i = 1, 8 do
        local tx, ty = cx + ticks[i][1], cy + ticks[i][2]
        local tc = ((i + ang) % 2 == 0) and C_WHITE or C_GREY
        box(tx - 2, ty - 2, tx + 2, ty + 2, tc)
    end
    draw_ellipse(cx, cy, rx - 10, ry - 9, film.accent)
    draw_string(cx - 16, cy - 20, film.code, film.accent, C_BLACK, 2, 2)
    draw_string(cx - 24, cy + 16, "ISO" .. pad(film.iso, 3), C_GREY_LIGHT, C_BLACK, 1, 1)
end

local function draw_fuji_dial_frame(idx, ang)
    local cx = WIDE and 98 or 78
    local cy = 122
    local rx, ry = WIDE and 66 or 54, WIDE and 60 or 50
    draw_ellipse_filled(cx, cy, rx, ry, C_GREY_DARK)
    draw_ellipse(cx, cy, rx, ry, C_GREY_LIGHT)
    draw_ellipse_filled(cx, cy, rx - 10, ry - 9, C_BLACK)
    box(cx - 5, cy - ry - 7, cx + 5, cy - ry - 4, C_RED)
    box(cx - 3, cy - ry - 3, cx + 3, cy - ry - 1, C_RED)
    box(cx - 1, cy - ry, cx + 1, cy - ry + 2, C_RED_LIGHT)
    draw_fuji_dial_ticks(idx, ang)
end

local function draw_fuji_dial(idx, dir, full_paint)
    if full_paint then
        draw_fuji_dial_frame(idx, dial_angle)
        return
    end
    if dir ~= 0 then
        -- ZERO-FLICKER 4-step tactile mechanical dial tick rotation (never redraws big filled ellipses!)
        for s = 1, 4 do
            dial_angle = (dial_angle + dir) % 8
            if dial_angle < 0 then dial_angle = dial_angle + 8 end
            draw_fuji_dial_ticks(idx, dial_angle)
            sleep(20)
        end
    else
        draw_fuji_dial_ticks(idx, dial_angle)
    end
end

local function draw_fuji_qgrid(idx, wb_tint, full_paint)
    local film = films[idx]
    local x1, x2 = (WIDE and 188 or 146), W - 12
    local w_box = x2 - x1
    local b_txt = C_WHITE
    if film.accent == C_YELLOW or film.accent == C_YELLOW_LIGHT or film.accent == C_GREEN_LIGHT or film.accent == C_WHITE or film.accent == C_GREY_LIGHT or film.accent == C_BLUE_LIGHT or film.accent == C_RED_LIGHT then
        b_txt = C_BLACK
    end
    box(x1, 44, x2, 82, film.accent)
    draw_string(x1 + 10, 48, pad(film.name, 10), b_txt, film.accent, 2, 2)
    if WIDE then
        draw_string(x2 - 48, 56, string.format("%02d/%02d", idx, #films), b_txt, film.accent, 1, 1)
    end
    box(x1, 84, x2, 104, C_GREY_DARK)
    if is_auto_mode() then
        draw_txt(x1 + 8, 88, T_WARN_AUTO, "TURN DIAL TO P!", C_YELLOW, C_GREY_DARK)
    else
        draw_txt(x1 + 8, 88, film.cn_tag, WIDE and film.tag or film.stag, C_WHITE, C_GREY_DARK)
    end
    local col_w = w_box / 3
    local cells = {
        { "BASE", pad(film.base_s, 6) },
        { "EV",   pad(film.ev_lbl, 6) },
        { "WB",   (wb_tint == 1) and "FILM  " or "FLASH " },
        { "CON",  pad(string.format("%+d", film.con), 4) },
        { "SHP",  pad(string.format("%+d", film.shp), 4) },
        { "SAT",  pad(string.format("%+d", film.sat), 4) },
    }
    for i = 1, 6 do
        local r, c = (i <= 3) and 0 or 1, (i - 1) % 3
        local tx1, ty1 = x1 + c * col_w, 109 + r * 42
        if full_paint then
            box(tx1, ty1, tx1 + col_w - 3, ty1 + 38, C_BLACK)
            draw_rect(tx1, ty1, tx1 + col_w - 3, ty1 + 38, C_GREY_DARK, 1)
            draw_string(tx1 + 6, ty1 + 3, cells[i][1], C_GREY, C_BLACK, 1, 1)
        end
        draw_string(tx1 + 6, ty1 + 19, cells[i][2], C_WHITE, C_BLACK, 1, 1)
    end
end

local function draw_fuji_chrome(idx, wb_tint)
    box(0, 0, W - 1, 32, C_GREY_DARK)
    draw_line(0, 32, W - 1, 32, C_GREY)
    draw_string(12, 8, pad(BRAND_SHORT, 6) .. " //", C_WHITE, C_GREY_DARK, 1, 1)
    draw_txt(84, 10, T_LAB_FUJI, "FILM DIAL", C_WHITE, C_GREY_DARK)
    draw_txt(W - 84, 10, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "WB:TINT" or "WB:AUTO", (wb_tint == 1) and C_YELLOW or C_GREEN_LIGHT, C_GREY_DARK)
    box(0, H - 26, W - 1, H - 1, C_GREY_DARK)
    draw_line(0, H - 26, W - 1, H - 26, C_GREY)
    draw_txt(12, H - 19, T_HINT_BAR, "DIAL:TURN  DISP:WB  SET:LOAD&SHOOT  MENU:EXIT", C_WHITE, C_GREY_DARK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    for r = 14, 56, 14 do draw_ellipse(mx, my - 10, r + 6, r, C_GREY_LIGHT); sleep(28) end
    box(mx - 4, my - 72, mx + 4, my - 65, C_RED)
    draw_string(mx - (#BRAND_FULL * 8), my - 24, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mx - 48, my + 56, T_BOOT_SUB, "FILM DIAL v4.0", C_GREEN_LIGHT, C_BLACK)
    for p = 1, 5 do wait_click(60); if not is_key("no_key") then break end end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_fuji_chrome(idx, wb_tint)
    draw_fuji_dial(idx, 0, true)
    draw_fuji_qgrid(idx, wb_tint, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_fuji_dial(idx, dir, false)
    draw_fuji_qgrid(idx, wb_tint, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local cx, ry = (WIDE and 98 or 78), (WIDE and 60 or 50)
    box(cx - 1, 122 - ry, cx + 1, 122 - ry + 2, tick_on and C_RED_LIGHT or C_RED)
end

local function play_load_anim(idx)
    local film = films[idx]
    box(10, 38, W - 11, H - 30, C_BLACK)
    for s = 1, 4 do dial_angle = (dial_angle + 1) % 8; draw_fuji_dial_frame(idx, dial_angle); sleep(40) end
    local tx = WIDE and 196 or 152
    draw_string(tx, 90, film.name, C_WHITE, C_BLACK, 2, 2)
    box(tx, 130, W - 24, 152, film.accent)
    draw_txt(tx + 10, 135, T_LOADED_OK, "LOCKED // 36 EXP", C_BLACK, film.accent)
    sleep(250)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    box(6, 4, 30, 22, film.accent)
    draw_string(10, 5, film.code, film.txt, film.accent, 1, 1)
    local info = string.format(" %02d ", exp_left)
    box(32, 4, 32 + #info * 8, 22, C_BLACK)
    draw_string(32, 5, info, C_WHITE, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 4: GAMEBOY POCKET '98 (Bouncing 8-Bit Cartridge + Retro Green LCD)
# ==============================================================================
THEME_GAMEBOY_LUA = r'''
local GB_BG, GB_MID, GB_DARK, GB_INK = C_GREEN_LIGHT, C_GREEN, C_GREEN_DARK, C_BLACK

local function draw_gb_cart(x, y, film)
    box(x, y, x + 68, y + 82, GB_INK)
    box(x + 3, y + 3, x + 65, y + 79, GB_MID)
    for ry = y + 7, y + 17, 4 do box(x + 8, ry, x + 60, ry + 1, GB_DARK) end
    box(x + 8, y + 24, x + 60, y + 66, GB_INK)
    box(x + 11, y + 27, x + 57, y + 63, GB_BG)
    draw_string(x + 18, y + 30, film.code, GB_INK, GB_BG, 2, 2)
    box(x + 28, y + 71, x + 40, y + 76, GB_DARK)
end

local function draw_gb_frame()
    box(0, 0, W - 1, H - 1, GB_BG)
    draw_rect(4, 4, W - 5, H - 5, GB_INK, 2)
    draw_rect(9, 9, W - 10, H - 10, GB_DARK, 1)
    box(12, 12, W - 13, 34, GB_INK)
    draw_string(18, 15, "POCKET 98 // " .. pad(BRAND_SHORT, 6), GB_BG, GB_INK, 1, 1)
    box(12, H - 34, W - 13, H - 13, GB_DARK)
    draw_txt(16, H - 29, T_HINT_BAR, "(A)SET:PLAY  (B)MENU:EXIT  (SEL)DISP:WB", GB_BG, GB_DARK)
end

local function draw_gb_content(idx, wb_tint, anim, full_paint)
    local film = films[idx]
    local cx = WIDE and 24 or 18
    draw_string(W - 64, 15, string.format("%02d/%02d", idx, #films), GB_BG, GB_INK, 1, 1)

    if full_paint then
        draw_gb_cart(cx, 58, film)
    elseif anim then
        -- ZERO-FLICKER 4-frame 8-bit cartridge label scanline shutter wipe!
        for s = 1, 4 do
            local lh = (36 * s) / 4
            box(cx + 11, 85, cx + 57, 85 + lh, (s % 2 == 1) and GB_DARK or GB_MID)
            box(cx + 28, 129, cx + 40, 134, (s % 2 == 1) and GB_INK or GB_DARK)
            sleep(18)
        end
        box(cx + 11, 85, cx + 57, 121, GB_BG)
        draw_string(cx + 18, 88, film.code, GB_INK, GB_BG, 2, 2)
        box(cx + 28, 129, cx + 40, 134, GB_DARK)
    else
        box(cx + 11, 85, cx + 57, 121, GB_BG)
        draw_string(cx + 18, 88, film.code, GB_INK, GB_BG, 2, 2)
    end

    local tx = WIDE and 112 or 98
    if full_paint then
        box(tx - 6, 44, W - 18, 148, GB_BG)
        draw_rect(tx - 6, 46, W - 18, 146, GB_INK, 2)
        box(tx + 2, 88, W - 26, 90, GB_DARK)
        draw_string(20, 162, "ROLL", GB_INK, GB_BG, 1, 1)
    end
    draw_string(tx + 4, 52, ">" .. pad(film.name, 10), GB_INK, GB_BG, 2, 2)
    box(tx + 2, 94, W - 24, 112, GB_BG)
    if is_auto_mode() then
        draw_txt(tx + 4, 96, T_WARN_AUTO, "TURN DIAL TO P!", GB_INK, GB_BG)
    else
        draw_txt(tx + 4, 96, film.cn_tag, WIDE and film.tag or film.stag, GB_DARK, GB_BG)
    end
    box(tx + 2, 118, tx + 92, 136, GB_BG)
    draw_txt(tx + 4, 122, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "WB:TINT" or "WB:FLASH", GB_INK, GB_BG)
    draw_string(tx + 96, 120, "EV:" .. pad(film.ev_lbl, 4), GB_INK, GB_BG, 1, 1)

    local step = (W - 84) / #films
    for i = 1, #films do
        local bx1 = 62 + (i - 1) * step
        local bx2 = bx1 + step - 5
        if full_paint then draw_rect(bx1, 162, bx2, 178, GB_INK, 1) end
        box(bx1 + 2, 164, bx2 - 2, 176, (i == idx) and GB_INK or GB_MID)
    end
end

local function play_boot_animation()
    local mx = W / 2
    box(0, 0, W - 1, H - 1, GB_BG)
    draw_rect(4, 4, W - 5, H - 5, GB_INK, 2)
    local tx = mx - (#BRAND_FULL * 8)
    for y = 18, 92, 14 do
        box(tx - 2, y - 16, tx + #BRAND_FULL * 16 + 2, y, GB_BG)
        draw_string(tx, y, BRAND_FULL, GB_INK, GB_BG, 2, 2)
        sleep(28)
    end
    draw_txt(mx - 48, 134, T_BOOT_SUB, "POCKET FILM 98", GB_DARK, GB_BG)
    for b = 1, 2 do
        sleep(75); draw_string(tx, 92, BRAND_FULL, GB_MID, GB_BG, 2, 2)
        sleep(65); draw_string(tx, 92, BRAND_FULL, GB_INK, GB_BG, 2, 2)
    end
    wait_click(140)
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_gb_frame()
    draw_gb_content(idx, wb_tint, false, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_gb_content(idx, wb_tint, true, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local tx = WIDE and 116 or 102
    local cx = WIDE and 24 or 18
    draw_string(tx, 52, tick_on and ">" or " ", GB_INK, GB_BG, 2, 2)
    box(cx + 28, 129, cx + 40, 134, tick_on and GB_INK or GB_DARK)
end

local function play_load_anim(idx)
    local film = films[idx]
    box(14, 38, W - 15, H - 38, GB_BG)
    local mx = W / 2
    draw_txt(mx - 48, 62, T_WINDING, "INSERTING CART...", GB_INK, GB_BG)
    draw_string(mx - (#film.name * 8), 86, film.name, GB_INK, GB_BG, 2, 2)
    draw_rect(mx - 90, 134, mx + 90, 152, GB_INK, 2)
    for s = 1, 8 do box(mx - 86 + (s - 1) * 21, 138, mx - 70 + (s - 1) * 21, 148, GB_INK); sleep(34) end
    draw_txt(mx - 48, 162, T_LOADED_OK, "READY! 36 EXP", GB_DARK, GB_BG)
    sleep(210)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local badge = string.format(" %s %02d ", film.code, exp_left)
    box(6, 4, 10 + #badge * 8, 22, GB_INK)
    draw_rect(6, 4, 10 + #badge * 8, 22, GB_BG, 1)
    draw_string(8, 5, badge, GB_BG, GB_INK, 1, 1)
end
'''

# ==============================================================================
# THEME 5: CYBER RADAR (Animated Flying Blip Trajectory + Terminal Roster)
# ==============================================================================
THEME_CYBER_LUA = r'''
local last_rx, last_ry = nil, nil

local function draw_cyber_radar_bg()
    local rx1, ry1 = 12, 42
    local rx2, ry2 = (WIDE and 190 or 148), 192
    local cx, cy = (rx1 + rx2) / 2, (ry1 + ry2) / 2
    local rad_x, rad_y = (rx2 - rx1) / 2 - 14, (ry2 - ry1) / 2 - 18

    box(rx1, ry1, rx2, ry2, C_BLACK)
    draw_rect(rx1, ry1, rx2, ry2, C_GREY_DARK, 1)
    draw_corners(rx1, ry1, rx2, ry2, 8, C_YELLOW)
    draw_line(rx1 + 8, cy, rx2 - 8, cy, C_GREY_DARK)
    draw_line(cx, ry1 + 14, cx, ry2 - 14, C_GREY_DARK)
    draw_ellipse(cx, cy, rad_x, rad_y, C_GREY_DARK)
    draw_ellipse(cx, cy, rad_x / 2, rad_y / 2, C_GREY_DARK)
    draw_string(cx - 16, ry1 + 2, "VIVID", C_GREY_LIGHT, C_BLACK, 1, 1)
    draw_string(cx - 16, ry2 - 15, "MUTED", C_GREY_LIGHT, C_BLACK, 1, 1)
    draw_string(rx1 + 4, cy - 8, "C", C_GREY_LIGHT, C_BLACK, 1, 1)
    draw_string(rx2 - 12, cy - 8, "W", C_YELLOW, C_BLACK, 1, 1)
end

local function draw_cyber_blip(px, py, erase)
    local rx1, ry1 = 12, 42
    local rx2, ry2 = (WIDE and 190 or 148), 192
    local cx, cy = (rx1 + rx2) / 2, (ry1 + ry2) / 2
    if erase then
        box(px - 10, py - 10, px + 10, py + 10, C_BLACK)
        -- Repair center crosshair lines cleanly without wiping radar!
        draw_line(rx1 + 8, cy, rx2 - 8, cy, C_GREY_DARK)
        draw_line(cx, ry1 + 14, cx, ry2 - 14, C_GREY_DARK)
    else
        draw_ellipse_filled(px, py, 6, 6, C_RED)
        draw_ellipse(px, py, 10, 10, C_YELLOW)
        box(px - 1, py - 1, px + 1, py + 1, C_WHITE)
    end
end

local function draw_cyber_radar(idx, anim, full_paint)
    local film = films[idx]
    local rx1, ry1 = 12, 42
    local rx2, ry2 = (WIDE and 190 or 148), 192
    local cx, cy = (rx1 + rx2) / 2, (ry1 + ry2) / 2
    local rad_x, rad_y = (rx2 - rx1) / 2 - 14, (ry2 - ry1) / 2 - 18
    local tx = cx + ((film.m_wrm - 3) * (rad_x - 8)) / 2
    local ty = cy - ((film.m_sat - 3) * (rad_y - 8)) / 2

    if full_paint then
        draw_cyber_radar_bg()
        draw_cyber_blip(tx, ty, false)
    elseif anim and last_rx ~= nil then
        -- ZERO-FLICKER 4-frame dirty-rect target glide across radar scope!
        local ox, oy = last_rx, last_ry
        for s = 1, 4 do
            local nx = last_rx + ((tx - last_rx) * s) / 4
            local ny = last_ry + ((ty - last_ry) * s) / 4
            draw_cyber_blip(ox, oy, true)
            draw_cyber_blip(nx, ny, false)
            ox, oy = nx, ny
            sleep(18)
        end
    else
        if last_rx ~= nil then draw_cyber_blip(last_rx, last_ry, true) end
        draw_cyber_blip(tx, ty, false)
    end
    last_rx, last_ry = tx, ty
end

local function draw_cyber_roster(idx, wb_tint, full_paint)
    local film = films[idx]
    local tx1, tx2 = (WIDE and 200 or 156), W - 12
    if full_paint then
        box(tx1, 42, tx2, 192, C_BLACK)
        draw_rect(tx1, 42, tx2, 192, C_GREY_DARK, 1)
        draw_corners(tx1, 42, tx2, 192, 8, C_RED)
        draw_line(tx1 + 6, 155, tx2 - 6, 155, C_GREY_DARK)
    end

    local y = 48
    for offset = -2, 2 do
        local i = ((idx - 1 + offset) % #films) + 1
        if i < 1 then i = i + #films end
        local f = films[i]
        if offset == 0 then
            box(tx1 + 4, y - 1, tx2 - 4, y + 17, C_GREY_DARK)
            draw_rect(tx1 + 4, y - 1, tx2 - 4, y + 17, C_YELLOW, 1)
            local line = string.format(">>%02d %s %s", i, pad(f.name, 10), WIDE and ("ISO" .. pad(f.iso, 3)) or f.code)
            draw_string(tx1 + 8, y, line, C_WHITE, C_GREY_DARK, 1, 1)
        else
            draw_string(tx1 + 8, y, pad(string.format("  %02d %s", i, pad(f.name, 10)), WIDE and 24 or 16), C_GREY, C_BLACK, 1, 1)
        end
        y = y + 21
    end
    box(tx1 + 6, 158, tx2 - 6, 173, C_BLACK)
    if is_auto_mode() then
        draw_txt(tx1 + 8, 160, T_WARN_AUTO, "SET DIAL TO P!", C_YELLOW, C_BLACK)
    else
        draw_txt(tx1 + 8, 160, WIDE and film.cn_tag or film.cn_name, WIDE and film.tag or film.stag, C_WHITE, C_BLACK)
    end
    draw_string(tx1 + 8, 175, pad(string.format("EV:%s MC:%02d WB:%s", pad(film.ev_lbl, 4), film.mc, (wb_tint == 1) and "TINT" or "AUTO"), WIDE and 24 or 17), C_YELLOW, C_BLACK, 1, 1)
end

local function draw_cyber_chrome(idx, wb_tint)
    box(0, 0, W - 1, 32, C_BLACK)
    draw_line(0, 32, W - 1, 32, C_GREY_DARK)
    box(12, 10, 18, 22, C_RED)
    draw_string(26, 8, pad(BRAND_SHORT, 6) .. " // COLOR RADAR", C_WHITE, C_BLACK, 1, 1)
    draw_string(W - 108, 8, string.format("SLOT [%02d/%02d]", idx, #films), C_WHITE, C_BLACK, 1, 1)
    draw_line(0, H - 30, W - 1, H - 30, C_GREY_DARK)
    draw_txt(12, H - 22, T_HINT_BAR, "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    for step = 1, 4 do
        local m = step * 14
        draw_corners(m, m / 2, W - m, H - m / 2, 16, C_YELLOW)
        sleep(24)
        if step < 4 then draw_corners(m, m / 2, W - m, H - m / 2, 16, C_BLACK) end
    end
    draw_string(mx - (#BRAND_FULL * 8), my - 24, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mx - 52, my + 18, T_BOOT_SUB, "COLOR RADAR", C_YELLOW, C_BLACK)
    for p = 1, 4 do wait_click(55); if not is_key("no_key") then break end end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_cyber_chrome(idx, wb_tint)
    draw_cyber_radar(idx, false, true)
    draw_cyber_roster(idx, wb_tint, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 108, 8, string.format("SLOT [%02d/%02d]", idx, #films), C_WHITE, C_BLACK, 1, 1)
    draw_cyber_roster(idx, wb_tint, false)
    draw_cyber_radar(idx, true, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    box(12, 10, 18, 22, tick_on and C_RED or C_YELLOW)
    if last_rx ~= nil then
        draw_ellipse(last_rx, last_ry, 10, 10, tick_on and C_YELLOW or C_GREY_DARK)
    end
end

local function play_load_anim(idx)
    local film = films[idx]
    local mx, my = W / 2, H / 2
    box(10, 38, W - 11, H - 34, C_BLACK)
    draw_corners(36, 54, W - 36, H - 50, 14, C_BLUE_LIGHT)
    draw_txt(mx - 48, 70, T_WINDING, "LOCKING OPTICS...", C_BLUE_LIGHT, C_BLACK)
    draw_string(mx - (#film.name * 8), 96, film.name, C_WHITE, C_BLACK, 2, 2)
    draw_rect(mx - 96, 140, mx + 96, 152, C_BLUE_LIGHT, 1)
    for s = 1, 6 do box(mx - 94, 142, mx - 94 + (188 * s) / 6, 150, C_MAGENTA); sleep(38) end
    draw_txt(mx - 48, 160, T_LOADED_OK, "ACTIVE // 36 EXP", C_BLUE_LIGHT, C_BLACK)
    sleep(220)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local badge = string.format(">> %s %02d", film.code, exp_left)
    box(6, 4, 14 + #badge * 8, 22, C_BLACK)
    draw_rect(6, 4, 14 + #badge * 8, 22, C_BLUE_LIGHT, 1)
    draw_string(10, 5, badge, C_BLUE_LIGHT, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 6: TRED 3D ROLL (Video-Faithful 5-Canister 3D CoverFlow + Category Tabs)
# ==============================================================================
THEME_TRED_CINEMA_LUA = r'''
local cur_cat = 0
local cat_list = {}

local function rebuild_cat_list()
    cat_list = {}
    for i = 1, #films do
        if cur_cat == 0 or films[i].cat == cur_cat then
            cat_list[#cat_list + 1] = i
        end
    end
    if #cat_list == 0 then
        for i = 1, #films do cat_list[i] = i end
    end
end

local function find_in_cat(idx)
    for k = 1, #cat_list do
        if cat_list[k] == idx then return k end
    end
    return 1
end

local function step_cat_roll(idx, dir)
    rebuild_cat_list()
    local pos = find_in_cat(idx) + dir
    if pos < 1 then pos = #cat_list end
    if pos > #cat_list then pos = 1 end
    return cat_list[pos]
end

local function draw_canister_3d(cx, top_y, cw, ch, film, tier)
    local x1 = cx - cw / 2
    local x2 = x1 + cw - 1
    local sp_w = (cw * 3) / 10
    local sp_h = (tier == 2) and 6 or 4
    local cap_h = (tier == 2) and 6 or 4
    local by1 = top_y + sp_h + cap_h
    local by2 = top_y + ch - cap_h

    -- Top 3D metallic spool spindle
    local sx1, sx2 = cx - sp_w / 2, cx + sp_w / 2
    box(sx1, top_y, sx2, top_y + sp_h, C_GREY)
    box(sx1 + 2, top_y, sx1 + 4, top_y + sp_h, C_WHITE)
    box(sx2 - 3, top_y, sx2, top_y + sp_h, C_GREY_DARK)
    draw_line(sx1, top_y, sx2, top_y, C_GREY_LIGHT)

    -- Top metallic crimped end-cap
    local cy1 = top_y + sp_h
    box(x1 - 1, cy1, x2 + 1, by1 - 1, C_GREY)
    draw_line(x1, cy1, x2, cy1, C_WHITE)
    box(x1 + cw / 6, cy1 + 1, x1 + cw / 4 + 2, by1 - 2, C_WHITE)
    box(x2 - cw / 5, cy1 + 1, x2 + 1, by1 - 1, C_GREY_DARK)
    draw_line(x1, by1 - 1, x2, by1 - 1, C_BLACK)

    -- Cylindrical 3D-shaded canister body (vivid primary color on all 5 tiers for DryOS!)
    local b_col = film.body
    box(x1, by1, x2, by2, b_col)
    -- Left bevel shadow
    box(x1, by1, x1 + 2, by2, film.shade)
    -- Glossy vertical cylinder specular streak along left shoulder (unbroken!)
    local hx1 = x1 + 4
    local hx2 = hx1 + ((tier == 2) and 3 or 2)
    box(hx1, by1, hx2, by2, (tier == 0) and film.body or film.hi)
    if tier == 2 then
        draw_line(hx1 + 1, by1 + 1, hx1 + 1, by2 - 1, C_WHITE)
    end
    -- Right curved shadow gradient
    box(x2 - cw / 6, by1, x2, by2, film.shade)
    box(x2 - 2, by1, x2, by2, C_BLACK)

    -- Brand stripe & detailed label graphics
    local bh = by2 - by1
    local s1y = by1 + bh / 5
    local s2y = by2 - bh / 4
    box(x1 + 2, by1 + 2, x2 - 3, s1y, film.band)
    if tier >= 1 then
        draw_line(x1 + 2, s1y + 1, x2 - 3, s1y + 1, film.hi)
        box(x1 + 2, s2y, x2 - 3, by2 - 2, film.band)
    end

    if tier == 2 then
        -- Hero canister fine print: short label + crisp ISO number
        local lbl = film.lbl
        local lx = cx - (#lbl * 8) / 2
        draw_string(lx, s1y + 4, lbl, film.txt, b_col, 1, 1)
        local iso = film.iso
        local ix = cx - (#iso * 8) / 2
        draw_string(ix, s1y + 22, iso, film.txt, b_col, 1, 1)
        -- Subtle glossy film frame bar at bottom
        draw_line(x1 + 4, s2y + 3, x2 - 6, s2y + 3, C_WHITE)
    elseif tier == 1 then
        local iso = film.iso
        draw_string(cx - (#iso * 8) / 2, by1 + bh / 2 - 7, iso, film.txt, b_col, 1, 1)
    end

    -- Bottom metallic crimped end-cap
    box(x1 - 1, by2 + 1, x2 + 1, by2 + cap_h, C_GREY)
    draw_line(x1, by2 + 1, x2, by2 + 1, C_GREY_LIGHT)
    box(x2 - cw / 5, by2 + 1, x2 + 1, by2 + cap_h, C_GREY_DARK)
    draw_line(x1, by2 + cap_h, x2, by2 + cap_h, C_BLACK)

    -- Subtle floor reflection under hero
    if tier == 2 then
        box(x1 + 4, by2 + cap_h + 2, x2 - 4, by2 + cap_h + 3, C_GREY_DARK)
    end
end

local function draw_tred_topbar(idx, wb_tint, exp_left, full_bar)
    local film = films[idx]
    if full_bar then
        box(0, 0, W - 1, 18, C_BLACK)
        box(10, 5, 16, 13, C_RED)
        box(17, 5, 20, 13, C_YELLOW)
        draw_string(26, 2, pad(BRAND_SHORT, 4), C_WHITE, C_BLACK, 1, 1)
        draw_txt(64, 4, T_LAB_ROLL, "FILM", C_GREY_LIGHT, C_BLACK)
        draw_line(0, 19, W - 1, 19, C_GREY_DARK)
    end
    local wb_txt = (wb_tint == 1) and T_WB_TINT or T_WB_FLASH
    local wb_col = (wb_tint == 1) and C_YELLOW or C_GREEN
    if WIDE then
        draw_ellipse_filled(W - 216, 9, 3, 3, film.accent)
        draw_string(W - 208, 2, pad(film.name, 10), C_GREY_LIGHT, C_BLACK, 1, 1)
        if full_bar then
            draw_txt(W - 118, 4, wb_txt, (wb_tint == 1) and "TINT" or "AUTO", wb_col, C_BLACK)
        end
        draw_string(W - 58, 2, string.format("%02d/36", exp_left or 36), C_GREY_LIGHT, C_BLACK, 1, 1)
    else
        if full_bar then
            draw_txt(W - 114, 4, wb_txt, (wb_tint == 1) and "TINT" or "AUTO", wb_col, C_BLACK)
        end
        draw_string(W - 52, 2, string.format("%02d/36", exp_left or 36), C_GREY_LIGHT, C_BLACK, 1, 1)
    end
end

local function draw_tred_cats()
    box(0, 20, W - 1, 38, C_BLACK)
    local tabs = {
        { 0, T_CAT_ALL,   "ALL"   },
        { 1, T_CAT_COLOR, "COLOR" },
        { 2, T_CAT_SLIDE, "SLIDE" },
        { 3, T_CAT_BW,    "B&W"   },
        { 4, T_CAT_CINE,  "CINE"  },
    }
    local step = WIDE and 64 or 56
    local sx = (W - step * 5) / 2
    for i = 1, 5 do
        local tx = sx + (i - 1) * step
        local active = (tabs[i][1] == cur_cat)
        local col = active and C_WHITE or C_GREY
        draw_txt(tx + 14, 23, tabs[i][2], tabs[i][3], col, C_BLACK)
        if active then
            box(tx + 12, 36, tx + 42, 37, C_YELLOW)
        end
    end
end

local function pad_mid(s, n)
    if #s >= n then return string.sub(s, 1, n) end
    local l = (n - #s) / 2
    local r = n - #s - l
    return string.rep(" ", l) .. s .. string.rep(" ", r)
end

local function draw_tred_carousel(idx, dir)
    rebuild_cat_list()
    local n = #cat_list
    local pos = find_in_cat(idx)
    local function at_off(off)
        local k = ((pos - 1 + off) % n) + 1
        if k < 1 then k = k + n end
        return films[cat_list[k]]
    end

    local mx = W / 2
    local side_dx = WIDE and 96 or 84
    local far_dx = 166

    -- ZERO-FLICKER IN-PLACE OVERPAINT: never wipe 480x88 black during roll switches!
    -- Directional 3-frame metallic curtain sweep across hero canister, then neighbors in-place!
    if dir == 0 then
        box(0, 40, W - 1, 127, C_BLACK)
        draw_canister_3d(mx, 42, 58, 82, films[idx], 2)
    else
        local bx1, bx2 = mx - 29, mx + 28
        local by1, by2 = 54, 114
        local bc = films[idx].body
        local hi = films[idx].hi
        for s = 1, 3 do
            local sw = (57 * s) / 3
            if dir > 0 then
                box(bx2 - sw, by1, bx2, by2, bc)
                draw_line(bx2 - sw, by1, bx2 - sw, by2, hi)
            else
                box(bx1, by1, bx1 + sw, by2, bc)
                draw_line(bx1 + sw, by1, bx1 + sw, by2, hi)
            end
            box(mx - (32 * s) / 3, 125, mx + (32 * s) / 3, 126, C_YELLOW)
            sleep(16)
        end
        draw_canister_3d(mx, 42, 58, 82, films[idx], 2)
        box(mx - 32, 125, mx + 32, 126, C_GREY_DARK)
    end
    if n >= 3 then
        draw_canister_3d(mx - side_dx, 56, 40, 62, at_off(-1), 1)
        draw_canister_3d(mx + side_dx, 56, 40, 62, at_off(1), 1)
    end
    if WIDE and n >= 5 then
        draw_canister_3d(mx - far_dx, 66, 26, 48, at_off(-2), 0)
        draw_canister_3d(mx + far_dx, 66, 26, 48, at_off(2), 0)
    end
end

local function draw_tred_info(idx, exp_left, full_paint)
    local film = films[idx]
    local mx = W / 2
    rebuild_cat_list()
    local n = #cat_list
    local pos = find_in_cat(idx)

    if full_paint then
        box(0, 128, W - 1, 212, C_BLACK)
    else
        -- Clear ONLY the tiny 4px dot strip (zero black flash!)
        box(mx - 84, 128, mx + 84, 132, C_BLACK)
    end

    -- Centered pagination dots + active pill
    local dstep = 12
    local dsx = mx - (n * dstep) / 2
    for i = 1, n do
        local x = dsx + (i - 1) * dstep
        if i == pos then
            box(x - 3, 129, x + 7, 131, C_WHITE)
        else
            box(x, 129, x + 3, 131, C_GREY_DARK)
        end
    end

    -- Auto mode warning OR Centered Hero Film Name (fixed-width atomic overwrite = ZERO flicker!)
    if is_auto_mode() then
        box(mx - 110, 136, mx + 110, 158, C_RED)
        draw_txt(mx - 60, 141, T_WARN_AUTO, "TURN DIAL TO P!", C_WHITE, C_RED)
    else
        local nm = pad_mid(film.name, 12)
        draw_string(mx - (#nm * 8), 135, nm, C_WHITE, C_BLACK, 2, 2)
    end

    -- Clear ONLY the thin 13px Chinese tagline bar
    box(24, 169, W - 24, 182, C_BLACK)
    local tag_w = USE_CN and 156 or (#film.stag * 8)
    draw_txt(mx - tag_w / 2, 170, film.cn_tag, film.stag, C_GREY_LIGHT, C_BLACK)

    -- Centered 3 video-style spec pills: draw static boxes once, overwrite values in-place!
    local sy = 189
    local bx = mx - (WIDE and 136 or 124)
    local px = bx + 78
    local ex = px + 90
    if full_paint then
        draw_txt(bx, sy + 2, T_SPEC_ISO, "ISO", C_GREY, C_BLACK)
        draw_rect(bx + 28, sy - 1, bx + 64, sy + 16, C_GREY, 1)
        draw_txt(px, sy + 2, T_SPEC_PROC, "PRC", C_GREY, C_BLACK)
        draw_rect(px + 28, sy - 1, px + 76, sy + 16, C_GREY, 1)
        draw_txt(ex, sy + 2, T_SPEC_EXP, "EXP", C_GREY, C_BLACK)
        box(ex + 28, sy - 1, ex + 58, sy + 16, C_YELLOW_DARK)
        draw_rect(ex + 28, sy - 1, ex + 58, sy + 16, C_YELLOW, 1)
    end
    draw_string(bx + 34, sy, pad(film.iso, 3), C_WHITE, C_BLACK, 1, 1)
    draw_string(px + 34, sy, pad(film.proc, 5), C_WHITE, C_BLACK, 1, 1)
    draw_string(ex + 35, sy, string.format("%02d", exp_left or 36), C_WHITE, C_YELLOW_DARK, 1, 1)
end

local function draw_tred_footer()
    box(0, 214, W - 1, H - 1, C_BLACK)
    draw_line(12, 214, W - 13, 214, C_GREY_DARK)
    draw_txt(WIDE and 62 or 6, 221, T_HINT_TRED, "<>:FILM  ^v:CAT  DISP:WB  SET:SHOOT  MENU:OUT", C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    -- Animated TRED circular film-spool emblem (matching video splash!)
    for s = 1, 5 do
        local r = (24 * s) / 5
        draw_ellipse(mx, my - 34, r, r, C_GREY_LIGHT)
        draw_ellipse_filled(mx, my - 34, (r * 3) / 5, (r * 3) / 5, C_YELLOW)
        draw_ellipse(mx, my - 34, (r * 3) / 5 + 2, (r * 3) / 5 + 2, C_RED)
        sleep(26)
    end
    draw_ellipse(mx, my - 34, 24, 24, C_WHITE)
    draw_ellipse(mx, my - 34, 20, 20, C_GREY)
    -- TRED wordmark + signature red & amber bars
    local title = BRAND_FULL
    draw_string(mx - (#title * 8), my + 4, title, C_WHITE, C_BLACK, 2, 2)
    box(mx - 44, my + 39, mx + 14, my + 42, C_RED)
    box(mx + 18, my + 39, mx + 44, my + 42, C_YELLOW)
    draw_txt(mx - 46, my + 50, T_BOOT_TRED, "35MM FILM SYSTEM", C_GREY_LIGHT, C_BLACK)
    for p = 1, 7 do
        wait_click(55)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_tred_topbar(idx, wb_tint, 36, true)
    draw_tred_cats()
    draw_tred_carousel(idx, 0)
    draw_tred_info(idx, 36, true)
    draw_tred_footer()
end

local function on_roll_change(idx, wb_tint, dir)
    draw_tred_topbar(idx, wb_tint, 36, false)
    draw_tred_carousel(idx, dir)
    draw_tred_info(idx, 36, false)
end

local function on_cat_change(idx, wb_tint, cdir)
    cur_cat = cur_cat + cdir
    if cur_cat < 0 then cur_cat = 4 end
    if cur_cat > 4 then cur_cat = 0 end
    rebuild_cat_list()
    local new_idx = cat_list[1]
    draw_tred_cats()
    draw_tred_topbar(new_idx, wb_tint, 36, false)
    draw_tred_carousel(new_idx, 0)
    draw_tred_info(new_idx, 36, false)
    return new_idx
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local mx = W / 2
    box(10, 5, 16, 13, tick_on and C_RED or C_RED_DARK)
    box(mx - 14, 125, mx + 14, 126, tick_on and C_YELLOW or C_GREY_DARK)
end

local function play_load_anim(idx)
    local film = films[idx]
    local mx, my = W / 2, H / 2
    box(0, 20, W - 1, 212, C_BLACK)
    for s = 1, 4 do
        box(mx - 40, 42, mx + 40, 140, C_BLACK)
        draw_canister_3d(mx, 44 + (4 - s) * 6, 58, 82, film, 2)
        sleep(32)
    end
    draw_string(mx - (#film.name * 8), 138, film.name, C_WHITE, C_BLACK, 2, 2)
    box(mx - 84, 178, mx + 84, 200, C_RED)
    draw_txt(mx - 54, 183, T_LOADED_OK, "LOADED // 36 EXP", C_WHITE, C_RED)
    sleep(260)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 12 + #badge * 8, 22, C_BLACK)
    draw_rect(6, 4, 12 + #badge * 8, 22, C_YELLOW, 1)
    box(6, 4, 9, 22, C_RED)
    draw_string(10, 5, badge, C_WHITE, C_BLACK, 1, 1)
end
-- ==============================================================================
-- THEME 7: HASSEL 500C (Hasselblad Waist-Level Ground Glass + Split Prism + A12 Back)
-- ==============================================================================
'''

THEME_HASSEL_TLR_LUA = r'''
local hassel_last_ex = nil

local function draw_hassel_prism_only(gx, gy, gs, film, split_off)
    local cx = gx + gs / 2
    local cy = gy + gs / 2
    local pr = 22
    local off = split_off or 0
    -- Overpaint ONLY the tiny center split-prism square (ZERO full ground-glass black flash!)
    box(cx - 20, cy - 13, cx + 20, cy + 13, C_BLACK)
    box(cx - 12 + off, cy - 12, cx + 12 + off, cy - 2, film.body)
    box(cx - 6 + off, cy - 10, cx + 6 + off, cy - 4, film.hi)
    box(cx - 12 - off, cy + 2, cx + 12 - off, cy + 12, film.body)
    box(cx - 6 - off, cy + 4, cx + 6 - off, cy + 10, film.shade)
    draw_line(cx - pr + 2, cy, cx + pr - 2, cy, C_WHITE)
    draw_ellipse(cx, cy, pr, pr, C_GREY_LIGHT)
end

local function draw_hassel_ev_pip(gx, gy, gs, film)
    if hassel_last_ex ~= nil then
        box(hassel_last_ex - 3, gy + gs - 18, hassel_last_ex + 3, gy + gs - 10, C_BLACK)
        draw_line(hassel_last_ex - 4, gy + gs - 14, hassel_last_ex + 4, gy + gs - 14, C_GREY_DARK)
    end
    local ev_idx = 4
    if film.ev < -30 then ev_idx = 2
    elseif film.ev < 0 then ev_idx = 3
    elseif film.ev > 30 then ev_idx = 6
    elseif film.ev > 0 then ev_idx = 5 end
    local ex = gx + 16 + (ev_idx * (gs - 36)) / 7
    box(ex - 3, gy + gs - 18, ex + 3, gy + gs - 10, C_YELLOW)
    hassel_last_ex = ex
end

local function draw_hassel_glass(gx, gy, gs, film, split_off)
    local cx = gx + gs / 2
    local cy = gy + gs / 2
    local pr = 22
    -- Chrome metal focusing-hood bevel around 1:1 ground glass
    box(gx - 4, gy - 4, gx + gs + 4, gy + gs + 4, C_GREY_DARK)
    draw_rect(gx - 4, gy - 4, gx + gs + 4, gy + gs + 4, C_GREY_LIGHT, 1)
    draw_line(gx - 3, gy - 3, gx + gs + 3, gy - 3, C_WHITE)
    -- Matte dark ground-glass screen
    box(gx, gy, gx + gs, gy + gs, C_BLACK)
    -- Rule-of-thirds etched focusing glass crosshairs
    local t1 = gx + gs / 3
    local t2 = gx + (gs * 2) / 3
    local v1 = gy + gs / 3
    local v2 = gy + (gs * 2) / 3
    draw_line(t1, gy + 2, t1, gy + gs - 2, C_GREY_DARK)
    draw_line(t2, gy + 2, t2, gy + gs - 2, C_GREY_DARK)
    draw_line(gx + 2, v1, gx + gs - 2, v1, C_GREY_DARK)
    draw_line(gx + 2, v2, gx + gs - 2, v2, C_GREY_DARK)
    -- Fine center cross-reticle
    draw_line(cx - 38, cy, cx - pr - 3, cy, C_GREY)
    draw_line(cx + pr + 3, cy, cx + 38, cy, C_GREY)
    draw_line(cx, cy - 34, cx, cy - pr - 3, C_GREY)
    draw_line(cx, cy + pr + 3, cx, cy + 34, C_GREY)
    -- Microprism outer collar + split-image rangefinder circle
    draw_ellipse(cx, cy, pr + 6, pr + 6, C_GREY_DARK)
    draw_hassel_prism_only(gx, gy, gs, film, split_off)
    -- Etched corner crop marks & top-left 6x6 film indicator inside glass
    draw_corners(gx + 6, gy + 6, gx + gs - 6, gy + gs - 6, 8, C_GREY)
    draw_string(gx + 10, gy + 8, "6x6", C_GREY_LIGHT, C_BLACK, 1, 1)
    draw_string(gx + gs - 26, gy + 8, film.code, film.accent, C_BLACK, 1, 1)
    -- Bottom ground-glass exposure scale bar
    draw_line(gx + 14, gy + gs - 14, gx + gs - 14, gy + gs - 14, C_GREY_DARK)
    draw_string(gx + 10, gy + gs - 22, "-", C_GREY, C_BLACK, 1, 1)
    draw_string(gx + gs - 18, gy + gs - 22, "+", C_GREY, C_BLACK, 1, 1)
    hassel_last_ex = nil
    draw_hassel_ev_pip(gx, gy, gs, film)
end

local function draw_hassel_back(idx, wb_tint, full_paint)
    local film = films[idx]
    local bx = WIDE and 188 or 154
    local bx2 = W - 10
    local by1, by2 = 34, 198
    if full_paint then
        -- Brushed chrome Hasselblad A12 film magazine back
        box(bx, by1, bx2, by2, C_GREY_DARK)
        draw_rect(bx, by1, bx2, by2, C_GREY_LIGHT, 1)
        draw_line(bx + 1, by1 + 1, bx2 - 1, by1 + 1, C_WHITE)
        draw_line(bx + 1, by1 + 2, bx2 - 1, by1 + 2, C_GREY)
        -- 4 corner slotted chrome screws
        draw_ellipse_filled(bx + 8, by1 + 8, 2, 2, C_GREY_LIGHT)
        draw_ellipse_filled(bx2 - 8, by1 + 8, 2, 2, C_GREY_LIGHT)
        draw_ellipse_filled(bx + 8, by2 - 8, 2, 2, C_GREY_LIGHT)
        draw_ellipse_filled(bx2 - 8, by2 - 8, 2, 2, C_GREY_LIGHT)
        -- Metal A12 film memo holder pocket
        box(bx + 10, by1 + 22, bx2 - 10, by1 + 108, C_BLACK)
        draw_rect(bx + 10, by1 + 22, bx2 - 10, by1 + 108, C_GREY, 1)
        draw_string(bx + 18, by1 + 4, "A12 MAGAZINE", C_GREY_LIGHT, C_GREY_DARK, 1, 1)
    end
    -- Red/White magazine loaded window indicator
    draw_ellipse_filled(bx2 - 20, by1 + 11, 4, 4, C_RED)
    draw_ellipse(bx2 - 20, by1 + 11, 5, 5, C_GREY_LIGHT)

    -- Film box-tab memo card inserted inside A12 metal holder (in-place update = zero flash!)
    local mx1, my1, mx2, my2 = bx + 14, by1 + 26, bx2 - 14, by1 + 104
    if full_paint then
        box(mx1, my1, mx2, my2, C_BLACK)
        box(bx + 10, by1 + 114, bx2 - 10, by2 - 14, C_BLACK)
    end
    box(mx1, my1, mx2, my1 + 6, film.body)
    box(mx1, my1 + 6, mx2, my1 + 8, film.accent)
    if is_auto_mode() then
        box(mx1 + 4, my1 + 14, mx2 - 4, my1 + 36, C_RED)
        draw_txt(mx1 + 10, my1 + 19, T_WARN_AUTO, "SET TO P MODE", C_WHITE, C_RED)
    else
        draw_string(mx1 + 6, my1 + 14, pad(film.name, WIDE and 13 or 9), C_WHITE, C_BLACK, 2, 2)
    end
    box(mx1 + 4, my1 + 50, mx2 - 4, my1 + 63, C_BLACK)
    draw_txt(mx1 + 6, my1 + 52, film.cn_name, film.base_lbl, C_YELLOW, C_BLACK)
    draw_string(mx1 + 6, my1 + 64, "ISO " .. pad(film.iso, 3) .. "  " .. pad(film.proc, 5), C_GREY_LIGHT, C_BLACK, 1, 1)

    -- Lower engraved technical plate (only clear thin 14px Chinese row!)
    box(bx + 12, by1 + 118, bx2 - 12, by1 + 133, C_BLACK)
    draw_txt(bx + 14, by1 + 120, film.cn_tag, WIDE and film.tag or film.stag, C_GREY_LIGHT, C_BLACK)
    local sw_x = bx + 14
    for i = 1, 4 do
        box(sw_x, by1 + 138, sw_x + 18, by1 + 144, film.swatch[i])
        sw_x = sw_x + 22
    end
    draw_string(bx2 - 70, by1 + 134, "EV " .. pad(film.ev_lbl, 4), C_YELLOW, C_BLACK, 1, 1)
end

local function draw_hassel_chrome(idx, wb_tint)
    box(0, 0, W - 1, H - 1, C_BLACK)
    -- Top leatherette + chrome strip
    box(0, 0, W - 1, 24, C_BLACK)
    draw_line(0, 24, W - 1, 24, C_GREY_DARK)
    draw_line(0, 25, W - 1, 25, C_GREY)
    box(12, 6, 17, 18, C_WHITE)
    draw_string(24, 4, pad(BRAND_SHORT, 6), C_WHITE, C_BLACK, 1, 1)
    draw_txt(80, 6, T_LAB_TLR, "500C/M", C_GREY_LIGHT, C_BLACK)
    local wbx = WIDE and (W - 156) or (W - 134)
    local wb_c = (wb_tint == 1) and C_YELLOW or C_GREEN
    draw_txt(wbx, 6, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "TINT" or "AUTO", wb_c, C_BLACK)
    draw_string(W - 54, 4, string.format("%02d/%02d", idx, #films), C_WHITE, C_BLACK, 1, 1)

    -- Footer bar
    draw_line(0, H - 26, W - 1, H - 26, C_GREY_DARK)
    draw_txt(12, H - 19, T_HINT_BAR, "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    -- Waist-level focusing hood unfolds into 1:1 square
    for s = 1, 5 do
        local hs = (54 * s) / 5
        draw_rect(mx - hs, my - hs, mx + hs, my + hs, C_GREY_LIGHT, 1)
        draw_ellipse(mx, my, (18 * s) / 5, (18 * s) / 5, C_WHITE)
        sleep(24)
    end
    draw_string(mx - (#BRAND_FULL * 8), my - 16, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mx - 44, my + 24, T_BOOT_SUB, "HASSEL 500C", C_GREY_LIGHT, C_BLACK)
    for p = 1, 5 do
        wait_click(60)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_hassel_chrome(idx, wb_tint)
    local gx, gy, gs = WIDE and 18 or 10, 38, WIDE and 152 or 128
    draw_hassel_glass(gx, gy, gs, films[idx], 0)
    draw_hassel_back(idx, wb_tint, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 54, 4, string.format("%02d/%02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    local gx, gy, gs = WIDE and 18 or 10, 38, WIDE and 152 or 128
    -- ZERO-FLICKER 4-frame split-image rangefinder prism alignment (tiny center prism only!)
    local offs = { dir * 9, dir * 5, dir * 2, 0 }
    for s = 1, 4 do
        draw_hassel_prism_only(gx, gy, gs, films[idx], offs[s])
        sleep(18)
    end
    draw_string(gx + gs - 26, gy + 8, films[idx].code, films[idx].accent, C_BLACK, 1, 1)
    draw_hassel_ev_pip(gx, gy, gs, films[idx])
    draw_hassel_back(idx, wb_tint, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local bx2 = W - 10
    local gx, gy, gs = WIDE and 18 or 10, 38, WIDE and 152 or 128
    draw_ellipse_filled(bx2 - 20, 45, 4, 4, tick_on and C_RED or C_WHITE)
    draw_ellipse(gx + gs / 2, gy + gs / 2, 28, 28, tick_on and C_GREY or C_GREY_DARK)
end

local function play_load_anim(idx)
    local mx, my = W / 2, H / 2
    box(0, 26, W - 1, H - 28, C_BLACK)
    -- Leaf-shutter blade snap close & open
    for s = 1, 4 do
        local r = 56 - s * 11
        box(mx - 60, my - 60, mx + 60, my + 60, C_BLACK)
        draw_rect(mx - 58, my - 58, mx + 58, my + 58, C_GREY_LIGHT, 1)
        draw_ellipse(mx, my, r, r, C_WHITE)
        sleep(26)
    end
    draw_string(mx - (#films[idx].name * 8), my - 18, films[idx].name, C_WHITE, C_BLACK, 2, 2)
    box(mx - 82, my + 24, mx + 82, my + 46, C_RED)
    draw_txt(mx - 52, my + 29, T_LOADED_OK, "A12 LOADED 36", C_WHITE, C_RED)
    sleep(250)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" 6x6 %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 10 + #badge * 8, 22, C_BLACK)
    draw_rect(6, 4, 10 + #badge * 8, 22, C_GREY_LIGHT, 1)
    draw_string(8, 5, badge, C_WHITE, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 8: CASSETTE '88 (Physical 3D Cassette Shell + Dual Spinning 6-Tooth Reels)
# ==============================================================================
THEME_CASSETTE_LUA = r'''
local tape_spin = 0

local function draw_tape_reel_hub(cx, cy, phase)
    -- ZERO-FLICKER in-place hub spin (never erases surrounding cassette window!)
    draw_ellipse_filled(cx, cy, 13, 13, C_WHITE)
    local p = phase % 2
    if p == 0 then
        draw_line(cx - 11, cy, cx + 11, cy, C_BLACK)
        draw_line(cx - 5, cy - 9, cx + 5, cy + 9, C_BLACK)
        draw_line(cx + 5, cy - 9, cx - 5, cy + 9, C_BLACK)
    else
        draw_line(cx, cy - 11, cx, cy + 11, C_BLACK)
        draw_line(cx - 9, cy - 5, cx + 9, cy + 5, C_BLACK)
        draw_line(cx + 9, cy - 5, cx - 9, cy + 5, C_BLACK)
    end
    draw_ellipse_filled(cx, cy, 5, 5, C_BLACK)
end

local function draw_tape_reel(cx, cy, tape_r, phase)
    -- Wound magnetic tape pack around spool
    draw_ellipse_filled(cx, cy, tape_r, tape_r, C_GREY_DARK)
    draw_ellipse(cx, cy, tape_r, tape_r, C_GREY)
    draw_tape_reel_hub(cx, cy, phase)
end

local function get_cassette_reel_pos()
    local cw = WIDE and 364 or 318
    local x1 = (W - cw) / 2
    local lx1, ly1, lx2, ly2 = x1 + 16, 42, x1 + cw - 16, 154
    local wx1, wy1, wx2, wy2 = lx1 + 28, ly1 + 44, lx2 - 28, ly2 - 10
    local lcx = wx1 + (wx2 - wx1) / 4
    local rcx = wx2 - (wx2 - wx1) / 4
    local rcy = (wy1 + wy2) / 2
    return lcx, rcx, rcy, wx1, wy1, wx2, wy2, lx1, ly1, lx2, ly2
end

local function draw_cassette_header_only(idx)
    local film = films[idx]
    local lcx, rcx, rcy, wx1, wy1, wx2, wy2, lx1, ly1, lx2, ly2 = get_cassette_reel_pos()
    box(lx1, ly1, lx2, ly1 + 26, film.body)
    box(lx1, ly1 + 26, lx2, ly1 + 30, film.band)
    draw_string(lx1 + 10, ly1 + 5, "A", film.txt, film.body, 1, 1)
    draw_rect(lx1 + 7, ly1 + 4, lx1 + 20, ly1 + 21, film.txt, 1)
    if is_auto_mode() then
        box(lx1 + 26, ly1 + 3, lx2 - 10, ly1 + 23, C_RED)
        draw_txt(lx1 + 32, ly1 + 7, T_WARN_AUTO, "TURN DIAL TO P!", C_WHITE, C_RED)
    else
        draw_string(lx1 + 28, ly1 + 5, pad(film.name, 14), film.txt, film.body, 1, 1)
    end
    draw_string(lx2 - 58, ly1 + 5, "ISO" .. pad(film.iso, 3), film.txt, film.body, 1, 1)
    -- Center viewing bridge updated in-place
    local mx = (wx1 + wx2) / 2
    box(mx - 28, rcy - 18, mx + 28, rcy + 18, C_GREY_DARK)
    draw_rect(mx - 28, rcy - 18, mx + 28, rcy + 18, film.accent, 1)
    draw_string(mx - 16, rcy - 14, film.code, film.accent, C_GREY_DARK, 2, 2)
    draw_string(mx - 20, rcy + 14, pad(film.proc, 5), C_WHITE, C_BLACK, 1, 1)
end

local function draw_cassette_shell(idx, phase, full_shell)
    local film = films[idx]
    local cw = WIDE and 364 or 318
    local ch = 154
    local x1 = (W - cw) / 2
    local y1 = 28
    local x2 = x1 + cw
    local y2 = y1 + ch

    if full_shell then
        -- Outer molded matte-charcoal cassette casing + specular rim
        box(x1 + 4, y1 + 4, x2 + 4, y2 + 4, C_BLACK)
        box(x1, y1, x2, y2, C_GREY_DARK)
        draw_rect(x1, y1, x2, y2, C_GREY_LIGHT, 1)
        draw_line(x1 + 1, y1 + 1, x2 - 1, y1 + 1, C_WHITE)
        draw_line(x1 + 1, y2 - 1, x2 - 1, y2 - 1, C_BLACK)
        -- 4 corner Phillips screws
        draw_ellipse_filled(x1 + 9, y1 + 9, 3, 3, C_GREY)
        draw_ellipse_filled(x2 - 9, y1 + 9, 3, 3, C_GREY)
        draw_ellipse_filled(x1 + 9, y2 - 9, 3, 3, C_GREY)
        draw_ellipse_filled(x2 - 9, y2 - 9, 3, 3, C_GREY)
        -- Bottom protruding tape-head trapezoid bridge + guide holes
        local bx1, bx2 = x1 + 54, x2 - 54
        box(bx1, y2 - 22, bx2, y2, C_GREY)
        draw_line(bx1, y2 - 22, bx2, y2 - 22, C_GREY_LIGHT)
        draw_ellipse_filled(bx1 + 22, y2 - 11, 5, 5, C_BLACK)
        draw_ellipse_filled(bx2 - 22, y2 - 11, 5, 5, C_BLACK)
        box(bx1 + 52, y2 - 14, bx1 + 60, y2 - 8, C_BLACK)
        box(bx2 - 60, y2 - 14, bx2 - 52, y2 - 8, C_BLACK)
    end

    -- Colorful printed cassette sticker label (changes per film stock!)
    local lx1, ly1, lx2, ly2 = x1 + 16, y1 + 14, x2 - 16, y2 - 28
    box(lx1, ly1, lx2, ly2, C_WHITE)
    box(lx1, ly1, lx2, ly1 + 26, film.body)
    box(lx1, ly1 + 26, lx2, ly1 + 30, film.band)
    draw_line(lx1 + 8, ly1 + 39, lx2 - 8, ly1 + 39, C_GREY_LIGHT)

    -- Printed stock header on top color band
    draw_string(lx1 + 10, ly1 + 5, "A", film.txt, film.body, 1, 1)
    draw_rect(lx1 + 7, ly1 + 4, lx1 + 20, ly1 + 21, film.txt, 1)
    if is_auto_mode() then
        box(lx1 + 26, ly1 + 3, lx2 - 10, ly1 + 23, C_RED)
        draw_txt(lx1 + 32, ly1 + 7, T_WARN_AUTO, "TURN DIAL TO P!", C_WHITE, C_RED)
    else
        draw_string(lx1 + 28, ly1 + 5, pad(film.name, 14), film.txt, film.body, 1, 1)
    end
    draw_string(lx2 - 58, ly1 + 5, "ISO" .. pad(film.iso, 3), film.txt, film.body, 1, 1)

    -- Center smoked transparent tape window + dual spinning reels!
    local wx1, wy1, wx2, wy2 = lx1 + 28, ly1 + 44, lx2 - 28, ly2 - 10
    box(wx1, wy1, wx2, wy2, C_BLACK)
    draw_rect(wx1, wy1, wx2, wy2, C_GREY, 1)

    local lr = 16 + (idx * 10) / #films
    local rr = 26 - (idx * 10) / #films
    local lcx = wx1 + (wx2 - wx1) / 4
    local rcx = wx2 - (wx2 - wx1) / 4
    local rcy = (wy1 + wy2) / 2
    draw_tape_reel(lcx, rcy, lr, phase)
    draw_tape_reel(rcx, rcy, rr, phase)

    -- Center viewing bridge between the two reels showing film code & proc
    local mx = (wx1 + wx2) / 2
    box(mx - 28, rcy - 18, mx + 28, rcy + 18, C_GREY_DARK)
    draw_rect(mx - 28, rcy - 18, mx + 28, rcy + 18, film.accent, 1)
    draw_string(mx - 16, rcy - 14, film.code, film.accent, C_GREY_DARK, 2, 2)
    draw_string(mx - 20, rcy + 14, pad(film.proc, 5), C_WHITE, C_BLACK, 1, 1)

    -- Cassette label side index stamps
    draw_string(lx1 + 6, rcy - 8, "NR", C_GREY_DARK, C_WHITE, 1, 1)
    draw_string(lx2 - 22, rcy - 8, "36", C_RED, C_WHITE, 1, 1)
end

local function draw_cassette_chrome(idx, wb_tint)
    box(0, 0, W - 1, H - 1, C_BLACK)
    -- Top Hi-Fi tape deck transport bar
    box(10, 6, 17, 14, C_RED)
    draw_string(24, 3, pad(BRAND_SHORT, 6), C_WHITE, C_BLACK, 1, 1)
    draw_txt(80, 5, T_LAB_TAPE, "DECK '88", C_GREY_LIGHT, C_BLACK)
    local wbx = WIDE and (W - 160) or (W - 134)
    local wb_c = (wb_tint == 1) and C_YELLOW or C_GREEN
    draw_txt(wbx, 5, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "TINT" or "AUTO", wb_c, C_BLACK)
    draw_string(W - 56, 3, string.format("%03d", idx * 10), C_YELLOW, C_BLACK, 1, 1)
    draw_line(0, 21, W - 1, 21, C_GREY_DARK)

    -- Bottom deck info strip
    draw_line(0, 214, W - 1, 214, C_GREY_DARK)
    draw_txt(12, 221, T_HINT_BAR, "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function draw_cassette_caption(idx)
    local film = films[idx]
    box(0, 188, W - 1, 212, C_BLACK)
    local cx = WIDE and 24 or 16
    draw_txt(cx, 194, film.cn_name, film.name, C_YELLOW, C_BLACK)
    local tx = WIDE and 144 or 134
    draw_txt(tx, 194, film.cn_tag, WIDE and film.tag or film.stag, C_GREY_LIGHT, C_BLACK)
    if WIDE then
        draw_string(W - 64, 192, "EV " .. pad(film.ev_lbl, 4), C_WHITE, C_BLACK, 1, 1)
    end
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    for s = 1, 4 do
        draw_tape_reel(mx - 42, my - 18, 22, s)
        draw_tape_reel(mx + 42, my - 18, 22, s)
        sleep(36)
    end
    draw_string(mx - (#BRAND_FULL * 8), my + 16, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mx - 44, my + 52, T_BOOT_SUB, "TAPE DECK '88", C_YELLOW, C_BLACK)
    for p = 1, 5 do
        wait_click(60)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_cassette_chrome(idx, wb_tint)
    draw_cassette_shell(idx, tape_spin, true)
    draw_cassette_caption(idx)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 56, 3, string.format("%03d", idx * 10), C_YELLOW, C_BLACK, 1, 1)
    local lcx, rcx, rcy = get_cassette_reel_pos()
    -- ZERO-FLICKER 4-frame physical reel spin (hubs only, never wipes white sticker or window!)
    draw_cassette_header_only(idx)
    for s = 1, 4 do
        tape_spin = tape_spin + 1
        draw_tape_reel_hub(lcx, rcy, tape_spin)
        draw_tape_reel_hub(rcx, rcy, tape_spin)
        sleep(20)
    end
    draw_cassette_caption(idx)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local lcx, rcx, rcy = get_cassette_reel_pos()
    box(10, 6, 17, 14, tick_on and C_RED or C_RED_DARK)
    -- Live slowly spinning twin cassette reels on idle!
    tape_spin = tape_spin + 1
    draw_tape_reel_hub(lcx, rcy, tape_spin)
    draw_tape_reel_hub(rcx, rcy, tape_spin)
end

local function play_load_anim(idx)
    local mx = W / 2
    local lcx, rcx, rcy = get_cassette_reel_pos()
    for s = 1, 5 do
        tape_spin = tape_spin + 1
        draw_tape_reel_hub(lcx, rcy, tape_spin)
        draw_tape_reel_hub(rcx, rcy, tape_spin)
        sleep(26)
    end
    box(mx - 88, 186, mx + 88, 210, C_RED)
    draw_txt(mx - 54, 192, T_LOADED_OK, "PLAY // 36 EXP", C_WHITE, C_RED)
    sleep(240)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" PLAY %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 10 + #badge * 8, 22, C_BLACK)
    draw_rect(6, 4, 10 + #badge * 8, 22, C_RED, 1)
    draw_string(8, 5, badge, C_WHITE, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 9: SLIDE LIGHTBOX (3 Physical 135 Reversal Slide Mounts on Darkroom Table)
# ==============================================================================
THEME_SLIDE_TRAY_LUA = r'''
local function draw_slide_mount(cx, cy, mw, mh, film, slide_num, is_hero)
    local x1, y1 = cx - mw / 2, cy - mh / 2
    local x2, y2 = x1 + mw, y1 + mh
    local mount_col = is_hero and C_WHITE or C_GREY_LIGHT
    local edge_col = is_hero and C_GREY or C_GREY_DARK

    -- Molded 135 slide mount body + subtle drop shadow
    box(x1 + 3, y1 + 3, x2 + 3, y2 + 3, C_GREY_DARK)
    box(x1, y1, x2, y2, mount_col)
    draw_rect(x1, y1, x2, y2, edge_col, 1)

    -- Embossed red index stripe + tray number on top border
    local pad_x = is_hero and 16 or 10
    local pad_t = is_hero and 22 or 14
    local pad_b = is_hero and 20 or 12
    if is_hero then
        box(x1 + pad_x, y1 + 7, x1 + pad_x + 14, y1 + 13, C_RED)
        draw_string(x1 + pad_x + 18, y1 + 3, pad(film.base_lbl, 11), C_GREY_DARK, mount_col, 1, 1)
        draw_string(x2 - pad_x - 24, y1 + 3, string.format("#%02d", slide_num), C_GREY, mount_col, 1, 1)
    else
        box(x1 + pad_x, y1 + 5, x1 + pad_x + 10, y1 + 9, C_RED_DARK)
    end

    -- Recessed dark slide aperture bevel
    local ax1, ay1, ax2, ay2 = x1 + pad_x, y1 + pad_t, x2 - pad_x, y2 - pad_b
    box(ax1 - 2, ay1 - 2, ax2 + 2, ay2 + 2, C_BLACK)

    -- Backlit film transparency miniature landscape inside window!
    box(ax1, ay1, ax2, ay2, film.body)
    local hor = ay1 + ((ay2 - ay1) * 58) / 100
    box(ax1, hor, ax2, ay2, film.shade)
    -- Glowing backlit sun/moon disc inside transparency
    draw_ellipse_filled(ax2 - (is_hero and 24 or 14), ay1 + (is_hero and 18 or 11), is_hero and 9 or 5, is_hero and 9 or 5, film.hi)

    if is_hero then
        draw_string(ax1 + 10, ay1 + 10, film.code, film.txt, film.body, 2, 2)
        draw_string(ax1 + 10, hor + 4, pad(film.proc, 5) .. "  ISO " .. pad(film.iso, 3), C_WHITE, film.shade, 1, 1)
        -- Bottom stamped slide mount title
        local nm = pad(film.name, 13)
        draw_string(cx - (#nm * 4), y2 - 17, nm, C_BLACK, mount_col, 1, 1)
    else
        draw_string(cx - 8, ay1 + 8, film.code, film.txt, film.body, 1, 1)
    end
end

local function draw_slide_stage(idx, full_bg)
    local n = #films
    local prev_i = idx - 1; if prev_i < 1 then prev_i = n end
    local next_i = idx + 1; if next_i > n then next_i = 1 end
    local mx = W / 2

    if full_bg then
        -- Matte dark light-table recessed bed
        box(0, 24, W - 1, 160, C_BLACK)
        draw_line(16, 30, W - 17, 30, C_GREY_DARK)
        draw_line(16, 154, W - 17, 154, C_GREY_DARK)
    end

    -- Left & right neighbor slides peeking on light table
    local sdx = WIDE and 158 or 126
    local sw, sh = WIDE and 98 or 78, 80
    draw_slide_mount(mx - sdx, 92, sw, sh, films[prev_i], prev_i, false)
    draw_slide_mount(mx + sdx, 92, sw, sh, films[next_i], next_i, false)
    -- Center hero illuminated 135 slide mount
    draw_slide_mount(mx, 92, WIDE and 186 or 158, 118, films[idx], idx, true)
end

local slide_prev_idx = nil

local function draw_slide_slot(i, active)
    local step = WIDE and 34 or 26
    local sx = (W - step * #films) / 2
    local tx = sx + (i - 1) * step
    if active then
        box(tx, 190, tx + step - 4, 206, C_WHITE)
        draw_string(tx + (WIDE and 7 or 3), 191, string.format("%02d", i), C_BLACK, C_WHITE, 1, 1)
    else
        box(tx, 190, tx + step - 4, 206, C_BLACK)
        draw_rect(tx, 192, tx + step - 4, 205, C_GREY_DARK, 1)
        draw_string(tx + (WIDE and 7 or 3), 191, string.format("%02d", i), C_GREY, C_BLACK, 1, 1)
    end
end

local function draw_slide_info(idx, full_paint)
    local film = films[idx]
    local mx = W / 2
    box(0, 162, W - 1, 184, C_BLACK)
    if is_auto_mode() then
        box(mx - 108, 163, mx + 108, 185, C_RED)
        draw_txt(mx - 60, 168, T_WARN_AUTO, "TURN DIAL TO P!", C_WHITE, C_RED)
    else
        local cn_x = WIDE and 24 or 12
        draw_txt(cn_x, 166, film.cn_name, film.name, C_WHITE, C_BLACK)
        draw_txt(WIDE and 156 or 126, 166, film.cn_tag, WIDE and film.tag or film.stag, C_GREY_LIGHT, C_BLACK)
    end
    if full_paint then
        for i = 1, #films do
            draw_slide_slot(i, i == idx)
        end
    else
        if slide_prev_idx ~= nil and slide_prev_idx ~= idx then
            draw_slide_slot(slide_prev_idx, false)
        end
        draw_slide_slot(idx, true)
    end
    slide_prev_idx = idx
end

local function draw_slide_chrome(idx, wb_tint)
    box(0, 0, W - 1, H - 1, C_BLACK)
    box(10, 6, 18, 14, C_WHITE)
    box(12, 8, 16, 12, C_RED)
    draw_string(24, 3, pad(BRAND_SHORT, 6), C_WHITE, C_BLACK, 1, 1)
    draw_txt(80, 5, T_LAB_SLIDE, "LIGHTBOX", C_GREY_LIGHT, C_BLACK)
    local wbx = WIDE and (W - 156) or (W - 134)
    local wb_c = (wb_tint == 1) and C_YELLOW or C_GREEN
    draw_txt(wbx, 5, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "TINT" or "AUTO", wb_c, C_BLACK)
    draw_string(W - 54, 3, string.format("%02d/%02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    draw_line(0, 21, W - 1, 21, C_GREY_DARK)

    draw_line(0, 215, W - 1, 215, C_GREY_DARK)
    draw_txt(12, 222, T_HINT_BAR, "DIAL:SLIDE  DISP:WB  SET:SHOOT  MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    for s = 1, 4 do
        local hw = (96 * s) / 4
        local hh = (56 * s) / 4
        box(mx - hw, my - hh, mx + hw, my + hh, C_WHITE)
        box(mx - hw + 14, my - hh + 14, mx + hw - 14, my + hh - 14, C_BLACK)
        sleep(26)
    end
    draw_string(mx - (#BRAND_FULL * 8), my - 18, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    draw_txt(mx - 44, my + 20, T_BOOT_SUB, "SLIDE LIGHTBOX", C_RED, C_BLACK)
    for p = 1, 5 do
        wait_click(60)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_slide_chrome(idx, wb_tint)
    draw_slide_stage(idx, true)
    draw_slide_info(idx, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 54, 3, string.format("%02d/%02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    -- ZERO-FLICKER 4-frame transparency shutter curtain wipe inside hero slide aperture!
    local mx = W / 2
    local mw = WIDE and 186 or 158
    local ax1 = mx - mw / 2 + 16
    local ax2 = mx + mw / 2 - 16
    local ay1, ay2 = 55, 131
    local aw = ax2 - ax1
    local film = films[idx]
    for s = 1, 4 do
        local cw = (aw * s) / 4
        if dir >= 0 then
            box(ax2 - cw, ay1, ax2, ay2, film.body)
            if ax2 - cw > ax1 + 1 then draw_line(ax2 - cw, ay1, ax2 - cw, ay2, C_WHITE) end
        else
            box(ax1, ay1, ax1 + cw, ay2, film.body)
            if ax1 + cw < ax2 - 1 then draw_line(ax1 + cw, ay1, ax1 + cw, ay2, C_WHITE) end
        end
        sleep(16)
    end
    draw_slide_stage(idx, false)
    draw_slide_info(idx, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    box(12, 8, 16, 12, tick_on and C_RED or C_YELLOW)
    draw_line(16, 30, W - 17, 30, tick_on and C_GREY or C_GREY_DARK)
end

local function play_load_anim(idx)
    local mx = W / 2
    box(0, 22, W - 1, 214, C_BLACK)
    for y = 112, 86, -9 do
        box(mx - 98, 26, mx + 98, 176, C_BLACK)
        draw_slide_mount(mx, y, WIDE and 186 or 158, 118, films[idx], idx, true)
        sleep(28)
    end
    box(mx - 86, 176, mx + 86, 198, C_RED)
    draw_txt(mx - 54, 181, T_LOADED_OK, "SLIDE LOADED", C_WHITE, C_RED)
    sleep(240)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" #%02d %s %s %02d ", idx, film.code, wt, exp_left)
    box(6, 4, 10 + #badge * 8, 22, C_WHITE)
    box(6, 4, 9, 22, C_RED)
    draw_string(10, 5, badge, C_BLACK, C_WHITE, 1, 1)
end
'''

# ==============================================================================
# THEME 10: BRAUN METER (Dieter Rams ET66 Tactile Grid + Analog Needle Galvanometer)
# ==============================================================================
THEME_BRAUN_LUA = r'''
local needle_pos = 4
-- Integer-only precomputed needle tip offsets (7 stops across meter arc!)
local N_DX = { -42, -29, -15, 0, 15, 29, 42 }
local N_DY = { -34, -44, -50, -52, -50, -44, -34 }

local function get_film_needle_stop(idx)
    local f = films[idx]
    local s = 4
    if f.iso == "50" or f.iso == "64" then s = 2
    elseif f.iso == "100" then s = 3
    elseif f.iso == "200" then s = 4
    elseif f.iso == "400" then s = 5
    else s = 6 end
    if f.ev < 0 and s > 1 then s = s - 1 end
    if f.ev > 0 and s < 7 then s = s + 1 end
    return s
end

local function draw_braun_galvo(x1, y1, mw, mh, stop_idx)
    local x2, y2 = x1 + mw, y1 + mh
    local piv_x = x1 + mw / 2
    local piv_y = y2 - 12
    -- Recessed aluminum bezel + stark white analog meter face
    box(x1 - 2, y1 - 2, x2 + 2, y2 + 2, C_GREY)
    box(x1, y1, x2, y2, C_WHITE)
    draw_rect(x1, y1, x2, y2, C_BLACK, 1)

    -- Printed f-stop / EV calibration scale ticks along top arc
    for i = 1, 7 do
        local tx = piv_x + N_DX[i]
        local ty = piv_y + N_DY[i]
        local tcol = (i == 4) and C_RED or C_BLACK
        box(tx - 1, ty - 4, tx + 1, ty, tcol)
    end
    draw_string(x1 + 8, y1 + 5, "2.8", C_GREY_DARK, C_WHITE, 1, 1)
    draw_string(piv_x - 8, y1 + 3, "5.6", C_RED, C_WHITE, 1, 1)
    draw_string(x2 - 24, y1 + 5, "16", C_GREY_DARK, C_WHITE, 1, 1)

    -- Analog signal-red pointer needle
    local si = stop_idx
    if si < 1 then si = 1 end
    if si > 7 then si = 7 end
    local nx = piv_x + N_DX[si]
    local ny = piv_y + N_DY[si] + 2
    draw_line(piv_x, piv_y, nx, ny, C_RED)
    draw_line(piv_x + 1, piv_y, nx + 1, ny, C_RED)
    -- Matte black pivot cap
    draw_ellipse_filled(piv_x, piv_y, 7, 7, C_BLACK)
    draw_ellipse_filled(piv_x, piv_y, 3, 3, C_GREY_LIGHT)
    draw_string(x1 + 8, y2 - 17, "LUX", C_GREY, C_WHITE, 1, 1)
    draw_string(x2 - 26, y2 - 17, "EV", C_GREY, C_WHITE, 1, 1)
end

local function draw_braun_key(x1, y1, x2, y2, bg, fg, top_lbl, val_txt)
    box(x1 + 2, y1 + 2, x2 + 2, y2 + 2, C_BLACK)
    box(x1, y1, x2, y2, bg)
    draw_line(x1, y1, x2, y1, C_GREY_LIGHT)
    draw_string(x1 + 6, y1 + 4, top_lbl, (bg == C_GREY_DARK) and C_GREY_LIGHT or C_BLACK, bg, 1, 1)
    draw_string(x1 + 6, y1 + 20, val_txt, fg, bg, 1, 1)
end

local function draw_braun_needle_step(x1, y1, mw, mh, old_si, new_si)
    -- ZERO-FLICKER single-line erase & redraw of analog pointer needle (NEVER wipes white meter face!)
    local piv_x = x1 + mw / 2
    local piv_y = y1 + mh - 12
    if old_si ~= nil and old_si >= 1 and old_si <= 7 then
        local ox = piv_x + N_DX[old_si]
        local oy = piv_y + N_DY[old_si] + 2
        draw_line(piv_x, piv_y, ox, oy, C_WHITE)
        draw_line(piv_x + 1, piv_y, ox + 1, oy, C_WHITE)
    end
    local si = new_si
    if si < 1 then si = 1 elseif si > 7 then si = 7 end
    local nx = piv_x + N_DX[si]
    local ny = piv_y + N_DY[si] + 2
    draw_line(piv_x, piv_y, nx, ny, C_RED)
    draw_line(piv_x + 1, piv_y, nx + 1, ny, C_RED)
    draw_ellipse_filled(piv_x, piv_y, 7, 7, C_BLACK)
    draw_ellipse_filled(piv_x, piv_y, 3, 3, C_GREY_LIGHT)
end

local function draw_braun_panel(idx, wb_tint, full_paint)
    local film = films[idx]
    local rx1 = WIDE and 188 or 162
    local rx2 = W - 14
    local rw = rx2 - rx1
    if full_paint then
        box(rx1, 30, rx2, 206, C_BLACK)
    end

    -- Swiss-grid header block (in-place update, only clear thin Chinese rows!)
    if is_auto_mode() then
        box(rx1, 32, rx2, 56, C_RED)
        draw_txt(rx1 + 8, 38, T_WARN_AUTO, "SET MODE TO P!", C_WHITE, C_RED)
    else
        draw_string(rx1, 32, pad(film.name, WIDE and 14 or 11), C_WHITE, C_BLACK, 2, 2)
    end
    box(rx1, 66, rx2, 102, C_BLACK)
    draw_txt(rx1, 68, film.cn_name, film.base_lbl, C_YELLOW, C_BLACK)
    draw_txt(rx1, 86, film.cn_tag, WIDE and film.tag or film.stag, C_GREY_LIGHT, C_BLACK)

    -- Iconic Dieter Rams Braun ET66 tactile button matrix (draw keys once, overwrite values in-place!)
    local gap = 6
    local kw = (rw - gap * 2) / 3
    local kh = 40
    local y1, y2 = 108, 154
    local c1 = rx1
    local c2 = rx1 + kw + gap
    local c3 = rx1 + (kw + gap) * 2

    if full_paint then
        draw_braun_key(c1, y1, c1 + kw, y1 + kh, C_GREY_DARK, C_WHITE, "ISO", pad(film.iso, 4))
        draw_braun_key(c2, y1, c2 + kw, y1 + kh, C_GREY_DARK, C_WHITE, "PRC", pad(film.proc, 5))
        draw_braun_key(c3, y1, c3 + kw, y1 + kh, C_GREY_DARK, C_YELLOW, "EV", pad(film.ev_lbl, 4))
        draw_braun_key(c1, y2, c1 + kw, y2 + kh, C_GREY, C_BLACK, "CODE", pad(film.code, 4))
        draw_braun_key(c2, y2, c2 + kw, y2 + kh, C_YELLOW, C_BLACK, "WB", (wb_tint == 1) and "FILM" or "AUTO")
        draw_braun_key(c3, y2, c3 + kw, y2 + kh, C_RED, C_WHITE, "SET", "LOAD")
    else
        draw_string(c1 + 6, y1 + 20, pad(film.iso, 4), C_WHITE, C_GREY_DARK, 1, 1)
        draw_string(c2 + 6, y1 + 20, pad(film.proc, 5), C_WHITE, C_GREY_DARK, 1, 1)
        draw_string(c3 + 6, y1 + 20, pad(film.ev_lbl, 4), C_YELLOW, C_GREY_DARK, 1, 1)
        draw_string(c1 + 6, y2 + 20, pad(film.code, 4), C_BLACK, C_GREY, 1, 1)
        draw_string(c2 + 6, y2 + 20, (wb_tint == 1) and "FILM" or "AUTO", C_BLACK, C_YELLOW, 1, 1)
    end
end

local function draw_braun_left_info(idx, full_paint)
    local film = films[idx]
    local lx1 = WIDE and 18 or 12
    local mw = WIDE and 152 or 136
    if full_paint then
        box(lx1 - 2, 126, lx1 + mw + 2, 206, C_BLACK)
        draw_string(lx1, 130, "COLOR PROFILE", C_GREY, C_BLACK, 1, 1)
        for row = 0, 2 do
            for col = 0, (WIDE and 14 or 12) do
                box(lx1 + col * 10, 174 + row * 9, lx1 + col * 10 + 2, 176 + row * 9, C_GREY_DARK)
            end
        end
    end
    local sw_w = (mw - 12) / 4
    for i = 1, 4 do
        local sx = lx1 + (i - 1) * (sw_w + 4)
        box(sx, 148, sx + sw_w, 162, film.swatch[i])
    end
end

local function draw_braun_chrome(idx, wb_tint)
    box(0, 0, W - 1, H - 1, C_BLACK)
    -- Functionalist top grid rule
    box(12, 8, 20, 16, C_YELLOW)
    box(23, 8, 31, 16, C_RED)
    draw_string(38, 4, pad(BRAND_SHORT, 6), C_WHITE, C_BLACK, 1, 1)
    draw_txt(94, 6, T_LAB_METER, "ET-66", C_GREY_LIGHT, C_BLACK)
    draw_string(W - 56, 4, string.format("%02d/%02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    draw_line(0, 23, W - 1, 23, C_GREY_DARK)

    draw_line(0, 214, W - 1, 214, C_GREY_DARK)
    draw_txt(12, 221, T_HINT_BAR, "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", C_GREY_LIGHT, C_BLACK)
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_BLACK)
    -- Analog needle sweeps left -> right -> center
    for s = 1, 7, 2 do
        draw_braun_galvo(mx - 74, my - 56, 148, 80, s)
        sleep(30)
    end
    draw_string(mx - (#BRAND_FULL * 8), my + 34, BRAND_FULL, C_WHITE, C_BLACK, 2, 2)
    for p = 1, 5 do
        wait_click(60)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_braun_chrome(idx, wb_tint)
    needle_pos = get_film_needle_stop(idx)
    draw_braun_galvo(WIDE and 18 or 12, 34, WIDE and 152 or 136, 84, needle_pos)
    draw_braun_left_info(idx, true)
    draw_braun_panel(idx, wb_tint, true)
end

local function on_roll_change(idx, wb_tint, dir)
    draw_string(W - 56, 4, string.format("%02d/%02d", idx, #films), C_WHITE, C_BLACK, 1, 1)
    local target = get_film_needle_stop(idx)
    local lx = WIDE and 18 or 12
    local mw = WIDE and 152 or 136
    -- ZERO-FLICKER physical needle swing with spring overshoot (erases ONLY the old 2px line!)
    local over = target + dir
    if over < 1 then over = 1 elseif over > 7 then over = 7 end
    local cur = needle_pos
    if over ~= cur then
        draw_braun_needle_step(lx, 34, mw, 84, cur, over)
        cur = over
        sleep(24)
    end
    if target ~= cur then
        draw_braun_needle_step(lx, 34, mw, 84, cur, target)
    end
    needle_pos = target
    draw_braun_left_info(idx, false)
    draw_braun_panel(idx, wb_tint, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    box(23, 8, 31, 16, tick_on and C_RED or C_RED_DARK)
    box(12, 8, 20, 16, tick_on and C_YELLOW or C_YELLOW_DARK)
end

local function play_load_anim(idx)
    local mx, my = W / 2, H / 2
    box(0, 24, W - 1, 212, C_BLACK)
    for s = 1, 7, 2 do
        draw_braun_galvo(mx - 74, 42, 148, 84, s)
        sleep(26)
    end
    draw_string(mx - (#films[idx].name * 8), 138, films[idx].name, C_WHITE, C_BLACK, 2, 2)
    box(mx - 84, 178, mx + 84, 200, C_RED)
    draw_txt(mx - 54, 183, T_LOADED_OK, "READY // 36 EXP", C_WHITE, C_RED)
    sleep(240)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 12 + #badge * 8, 22, C_BLACK)
    box(6, 4, 10, 22, C_YELLOW)
    draw_rect(6, 4, 12 + #badge * 8, 22, C_GREY, 1)
    draw_string(12, 5, badge, C_WHITE, C_BLACK, 1, 1)
end
'''

# ==============================================================================
# THEME 11: CONTAX TITAN (Brushed Champagne Titanium Top Plate + Amber LCD + Knurled Wheel)
# ==============================================================================
THEME_CONTAX_LUA = r'''
local wheel_phase = 0

local function draw_knurled_wheel(wx1, wy1, wx2, wy2, phase)
    -- Recessed metal slot
    box(wx1 - 3, wy1 - 2, wx2 + 3, wy2 + 2, C_BLACK)
    -- Cylindrical titanium dial body
    box(wx1, wy1, wx2, wy2, C_GREY)
    draw_line(wx1 + 3, wy1, wx1 + 3, wy2, C_GREY_LIGHT)
    draw_line(wx1 + 5, wy1, wx1 + 5, wy2, C_WHITE)
    draw_line(wx2 - 2, wy1, wx2 - 2, wy2, C_GREY_DARK)
    -- Scrolling machined knurling grooves!
    local y = wy1 + (phase % 8)
    while y < wy2 - 2 do
        draw_line(wx1 + 1, y, wx2 - 1, y, C_BLACK)
        draw_line(wx1 + 1, y + 1, wx2 - 1, y + 1, C_GREY_LIGHT)
        y = y + 8
    end
    -- Red machined index mark pointing to center of dial
    local cy = (wy1 + wy2) / 2
    box(wx1 - 9, cy - 2, wx1 - 4, cy + 2, C_RED)
end

local function draw_contax_plate(idx, wb_tint)
    -- Brushed champagne-titanium top deck chassis
    box(0, 0, W - 1, H - 1, C_GREY_LIGHT)
    -- Subtle horizontal brushed titanium grain lines
    local y = 4
    while y < H do
        draw_line(0, y, W - 1, y, C_GREY)
        y = y + 6
    end
    -- Machined top & bottom beveled camera chassis rims
    draw_line(0, 0, W - 1, 0, C_WHITE)
    draw_line(0, 1, W - 1, 1, C_WHITE)
    box(0, H - 24, W - 1, H - 1, C_GREY_DARK)
    draw_line(0, H - 24, W - 1, H - 24, C_BLACK)

    -- Engraved Contax-style titanium top brand badge
    draw_ellipse_filled(18, 16, 4, 4, C_RED)
    draw_string(28, 8, pad(BRAND_SHORT, 6), C_BLACK, C_GREY_LIGHT, 1, 1)
    draw_txt(84, 10, T_LAB_CONTAX, "TITANIUM G2", C_GREY_DARK, C_GREY_LIGHT)
    draw_string(W - 86, 8, "T* CARL", C_GREY_DARK, C_GREY_LIGHT, 1, 1)

    -- Bottom dark rubber grip hint bar
    draw_txt(12, H - 18, T_HINT_BAR, "DIAL:ROLL  DISP:WB  SET:SHOOT  MENU:EXIT", C_GREY_LIGHT, C_GREY_DARK)
end

local contax_last_ex = nil

local function draw_contax_lcd(idx, wb_tint, full_paint)
    local film = films[idx]
    local x1 = WIDE and 18 or 12
    local y1 = 34
    local x2 = W - (WIDE and 72 or 58)
    local y2 = 200
    local ry = y2 - 22
    local span = (x2 - x1) - 32

    if full_paint then
        -- Recessed double-bevel dark backlit amber LCD display window (drawn ONCE = zero flash!)
        box(x1 - 3, y1 - 3, x2 + 3, y2 + 3, C_GREY_DARK)
        draw_line(x1 - 3, y2 + 3, x2 + 3, y2 + 3, C_WHITE)
        draw_line(x2 + 3, y1 - 3, x2 + 3, y2 + 3, C_WHITE)
        box(x1, y1, x2, y2, C_BLACK)
        draw_rect(x1 + 2, y1 + 2, x2 - 2, y2 - 2, C_GREY_DARK, 1)
        box(x1 + 10, y1 + 10, x1 + 22, y1 + 22, C_YELLOW)
        box(x1 + 13, y1 + 8, x1 + 19, y1 + 10, C_YELLOW)
        draw_string(x2 - 48, y1 + 38, "/" .. string.format("%02d", #films), C_GREY, C_BLACK, 1, 1)
        draw_line(x1 + 10, y1 + 54, x2 - 10, y1 + 54, C_GREY_DARK)
        draw_line(x1 + 14, ry, x2 - 14, ry, C_GREY_DARK)
        for t = 0, 8 do
            local tx = x1 + 16 + (t * span) / 8
            local th = (t % 2 == 0) and 6 or 3
            draw_line(tx, ry - th, tx, ry + 2, C_GREY)
        end
        draw_string(x1 + 12, y2 - 17, "-2", C_GREY, C_BLACK, 1, 1)
        draw_string(x2 - 28, y2 - 17, "+2", C_GREY, C_BLACK, 1, 1)
        contax_last_ex = nil
    end

    draw_string(x1 + 28, y1 + 9, "DX " .. pad(film.iso, 3), C_YELLOW, C_BLACK, 1, 1)
    if full_paint then
        local wb_c = (wb_tint == 1) and C_YELLOW or C_GREEN
        draw_txt(x1 + (WIDE and 106 or 96), y1 + 11, (wb_tint == 1) and T_WB_TINT or T_WB_FLASH, (wb_tint == 1) and "TINT" or "AUTO", wb_c, C_BLACK)
    end
    draw_string(x2 - 48, y1 + 8, string.format("%02d", idx), C_YELLOW, C_BLACK, 2, 2)

    -- Main active film name & Chinese label updated in-place
    if is_auto_mode() then
        box(x1 + 10, y1 + 60, x2 - 10, y1 + 84, C_RED)
        draw_txt(x1 + 18, y1 + 66, T_WARN_AUTO, "TURN DIAL TO P!", C_WHITE, C_RED)
    else
        draw_string(x1 + 12, y1 + 60, pad(film.name, WIDE and 15 or 11), C_WHITE, C_BLACK, 2, 2)
    end
    box(x1 + 10, y1 + 94, x2 - 76, y1 + 110, C_BLACK)
    draw_txt(x1 + 12, y1 + 96, film.cn_name, film.base_lbl, C_YELLOW, C_BLACK)
    draw_string(x2 - 72, y1 + 94, pad(film.proc, 5), C_GREY_LIGHT, C_BLACK, 1, 1)
    box(x1 + 10, y1 + 114, x2 - 10, y1 + 130, C_BLACK)
    draw_txt(x1 + 12, y1 + 116, film.cn_tag, WIDE and film.tag or film.stag, C_GREY_LIGHT, C_BLACK)

    -- Erase ONLY previous EV pip, draw new EV pip
    if contax_last_ex ~= nil then
        box(contax_last_ex - 4, ry - 9, contax_last_ex + 4, ry - 3, C_BLACK)
    end
    local ev_slot = 4
    if film.ev < -30 then ev_slot = 2
    elseif film.ev < 0 then ev_slot = 3
    elseif film.ev > 30 then ev_slot = 6
    elseif film.ev > 0 then ev_slot = 5 end
    local ex = x1 + 16 + (ev_slot * span) / 8
    box(ex - 4, ry - 9, ex + 4, ry - 3, C_YELLOW)
    contax_last_ex = ex
end

local function play_boot_animation()
    local mx, my = W / 2, H / 2
    box(0, 0, W - 1, H - 1, C_GREY_LIGHT)
    box(mx - 120, my - 44, mx + 120, my + 44, C_BLACK)
    draw_rect(mx - 120, my - 44, mx + 120, my + 44, C_GREY_DARK, 1)
    draw_string(mx - (#BRAND_FULL * 8), my - 24, BRAND_FULL, C_YELLOW, C_BLACK, 2, 2)
    draw_txt(mx - 44, my + 16, T_BOOT_SUB, "TITANIUM G2", C_WHITE, C_BLACK)
    for p = 1, 5 do
        wait_click(60)
        if not is_key("no_key") then break end
    end
end

local function paint_full_screen(idx, wb_tint, anim_entry)
    draw_contax_plate(idx, wb_tint)
    draw_contax_lcd(idx, wb_tint, true)
    draw_knurled_wheel(W - (WIDE and 48 or 38), 42, W - 14, 194, wheel_phase)
end

local function on_roll_change(idx, wb_tint, dir)
    -- Physically roll the titanium knurled thumbwheel 4 clicks in-place (ZERO LCD flash!)
    local wx1 = W - (WIDE and 48 or 38)
    for s = 1, 4 do
        wheel_phase = wheel_phase + dir * 2
        if wheel_phase < 0 then wheel_phase = wheel_phase + 80 end
        draw_knurled_wheel(wx1, 42, W - 14, 194, wheel_phase)
        sleep(18)
    end
    draw_contax_lcd(idx, wb_tint, false)
end

local function on_idle_tick(idx, wb_tint, tick_on)
    local x1 = WIDE and 18 or 12
    draw_ellipse_filled(18, 16, 4, 4, tick_on and C_RED or C_RED_DARK)
    box(x1 + 10, 44, x1 + 22, 56, tick_on and C_YELLOW or C_YELLOW_DARK)
end

local function play_load_anim(idx)
    local mx, my = W / 2, H / 2
    local wx1 = W - (WIDE and 48 or 38)
    for s = 1, 4 do
        wheel_phase = wheel_phase + 2
        draw_knurled_wheel(wx1, 42, W - 14, 194, wheel_phase)
        sleep(24)
    end
    box(mx - 96, my - 18, mx + 96, my + 18, C_YELLOW)
    draw_txt(mx - 54, my - 6, T_LOADED_OK, "DX LOADED 36", C_BLACK, C_YELLOW)
    sleep(240)
end

local function draw_live_hud(idx, wb_tint, exp_left)
    local film = films[idx]
    local wt = (wb_tint == 1) and "T" or "F"
    local badge = string.format(" G2 %s %s %02d ", film.code, wt, exp_left)
    box(6, 4, 10 + #badge * 8, 22, C_BLACK)
    draw_rect(6, 4, 10 + #badge * 8, 22, C_YELLOW, 1)
    draw_string(8, 5, badge, C_YELLOW, C_BLACK, 1, 1)
end
'''

THEME_LUA_MAP: Dict[str, str] = {
    "tred_cinema": THEME_TRED_CINEMA_LUA,
    "hassel_tlr": THEME_HASSEL_TLR_LUA,
    "cassette_90s": THEME_CASSETTE_LUA,
    "slide_tray": THEME_SLIDE_TRAY_LUA,
    "braun_meter": THEME_BRAUN_LUA,
    "contax_lcd": THEME_CONTAX_LUA,
    "cream_diary": THEME_CREAM_LUA,
    "analog35": THEME_ANALOG35_LUA,
    "leica_m": THEME_LEICA_LUA,
    "fuji_dial": THEME_FUJI_LUA,
    "gb_pocket": THEME_GAMEBOY_LUA,
    "cyber_hud": THEME_CYBER_LUA,
}
