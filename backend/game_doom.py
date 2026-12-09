"""
Zero-flicker, pure-integer 3D Raycasting FPS inspired by DOOM (1993) for Canon CHDK (GAME_DOOM.LUA).
Engineered specifically for Canon DIGIC 4 single-buffer OSD (~300KB RAM, integer-only Lua 5.1):
- 100% pure ASCII, zero floats, zero math.sin/cos/sqrt/floor, zero Native Calls.
- Fixed-point (scale 256) 128-angle LUT + fast integer DDA wall raycaster with true `tex_u` (0..7)
  wall texture coordinates and fisheye-corrected perpendicular distance.
- Zero-flicker column-delta in-place overpaint (~85-105 draw calls/moving frame -> smooth FPS on DIGIC 4!).
- Authentic DOOM E1M1..E1M3 visual design:
  * Pixel-art 3D beveled DOOM title screen emblem + Doomguy badge
  * 3 maps (E1M1 Hangar, E1M2 Nuclear Plant, E1M3 Toxin Refinery) with 5 textured wall types:
    UAC Riveted Steel, Hell Masonry Brick, Toxic Nukage Pillar, UAC Glowing Computer Console, EXIT Switch Door
  * Z-buffered scaled sprites: Zombieman, Horned Imp (shoots fireballs), Floating Cacodemon,
    Explosive Toxic Barrels (chain splash damage!), Medikit, Ammo Crate, Armor Vest, Shotgun & Chaingun
  * Bold centered DOOM weapon viewmodels with walk-bob, recoil & multi-layer muzzle flash
  * Iconic bottom STBAR HUD with huge red DOOM numerals (AMMO / HEALTH / ARMOR), ARMS 1-2-3,
    and dynamic Doomguy portrait (glances around, evil grin on weapon/kill, bloodied at low HP, grimaces on hit)
  * Toggleable green wireframe Automap (ZOOM_OUT) & weapon cycling (DISP / ZOOM_IN)
- 100% SX210 REC-safe palette (zero C_BLUE/C_BLUE_LIGHT floods), hides/restores CHDK OSD 2001,
  auto-adapts to 480x240, 360x240, and DIGIC 6+ 640x480/720x480.
"""
from __future__ import annotations

import math
from typing import Dict, List

from .games_arcade import _VP_HDR


def _build_trig_tables() -> str:
    """Precompute 128-entry fixed-point (scale 256) SIN/COS tables."""
    sin_vals = []
    cos_vals = []
    for i in range(128):
        rad = (2.0 * math.pi * i) / 128.0
        sin_vals.append(str(int(round(math.sin(rad) * 256.0))))
        cos_vals.append(str(int(round(math.cos(rad) * 256.0))))
    return (
        "local SIN={" + ",".join(sin_vals) + "}\n"
        "local COS={" + ",".join(cos_vals) + "}\n"
    )


GAME_DOOM_LUA = (
    "--[[\n@title DOOM E1M1\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + _build_trig_tables()
    + r'''math.randomseed(get_tick_count())
local function sfx(id)
  if play_sound then pcall(play_sound, id) end
end

-- Viewport layout: 3D view y=0..187 (VH=188), classic DOOM STBAR y=188..239 (52px)
-- 32 columns: 32*15=480px exact full-bleed on 16:9, 32*11=352px centered on 4:3!
local VH = 188
local HALF_H = 94
local NCOLS = 32
local CW = (W >= 420) and 15 or 11
local VX0 = (W - NCOLS * CW) / 2
local STY = 188
local PLANE_K = 168 -- ~66 deg classic DOOM FOV

-- 3 Classic DOOM E1 Maps (16x16 grid):
-- 0=empty, 1=UAC Tech Steel, 2=Hell Brick, 3=Nukage Green Tech, 4=UAC Computer Console, 5=EXIT Door
local MAPS = {
  { -- E1M1: HANGAR
    name = "E1M1", title = "HANGAR",
    sx = 2 * 256 + 128, sy = 12 * 256 + 128, sa = 0,
    grid = {
      "1111111111111111",
      "1440000000000051",
      "1400033003300001",
      "1000030000300001",
      "1000000000000221",
      "1110011001100021",
      "1000001001000001",
      "1022000000003301",
      "1020000000003001",
      "1000011001100001",
      "1000010000100001",
      "1421110000112411",
      "1400000000000041",
      "1400000000000041",
      "1141121112114111",
      "1111111111111111",
    },
    -- Entities: {t, gx, gy}
    -- 1=Zombieman, 2=Imp, 3=Cacodemon, 4=Barrel, 5=Medikit, 6=Ammo, 7=Armor, 8=Shotgun, 9=Chaingun
    ents = {
      {8, 5, 13}, {4, 8, 13}, {1, 9, 13},
      {2, 12, 13}, {6, 14, 14},
      {1, 8, 9}, {4, 7, 9}, {5, 2, 7},
      {2, 8, 7}, {7, 13, 9},
      {2, 7, 3}, {2, 12, 3}, {4, 10, 3}, {6, 3, 3},
    },
  },
  { -- E1M2: NUCLEAR PLANT
    name = "E1M2", title = "NUCLEAR PLANT",
    sx = 2 * 256 + 128, sy = 12 * 256 + 128, sa = 0,
    grid = {
      "3333333333333333",
      "3500003000000443",
      "3002203001100043",
      "3002000000100003",
      "3000003300000333",
      "3330033300330003",
      "3000000000030003",
      "3011002200000223",
      "3010002200000023",
      "3000000000110003",
      "3300330033100003",
      "3000030000000333",
      "3000000000000003",
      "3000030004400003",
      "3333333333333333",
      "3333333333333333",
    },
    ents = {
      {9, 6, 13}, {1, 10, 13}, {4, 9, 13},
      {2, 6, 9}, {5, 2, 9}, {6, 13, 9},
      {3, 8, 6}, {4, 7, 6}, {2, 13, 6},
      {7, 2, 6}, {1, 5, 3}, {3, 11, 3}, {5, 13, 2}, {6, 8, 3},
    },
  },
  { -- E1M3: TOXIN REFINERY
    name = "E1M3", title = "TOXIN REFINERY",
    sx = 8 * 256 + 128, sy = 12 * 256 + 128, sa = 96,
    grid = {
      "2222222222222222",
      "2400000500000042",
      "2002200000022002",
      "2002000000002002",
      "2000003333000002",
      "2200003003000022",
      "2000000000000002",
      "2033000000003302",
      "2030002222000302",
      "2000000000000002",
      "2220011001100222",
      "2000010000100002",
      "2000000000000002",
      "2400000000000042",
      "2222222222222222",
      "2222222222222222",
    },
    ents = {
      {6, 5, 12}, {5, 11, 12}, {7, 3, 12},
      {1, 4, 9}, {1, 12, 9}, {4, 8, 9},
      {2, 5, 6}, {2, 11, 6}, {4, 8, 6},
      {3, 4, 3}, {3, 12, 3}, {2, 8, 3}, {5, 2, 3}, {6, 14, 3},
    },
  },
}

-- Wall shading table: [wallType][1=nearNS, 2=nearEW, 3=mid, 4=far] (100% SX210 REC-safe!)
local WCOL = {
  { C_GREY_LIGHT, C_GREY,       C_GREY,        C_GREY_DARK }, -- 1: UAC Tech Steel
  { C_RED,        C_RED_DARK,   C_RED_DARK,    C_GREY_DARK }, -- 2: Hell Masonry Brick
  { C_GREEN,      C_GREEN_DARK, C_GREEN_DARK,  C_GREY_DARK }, -- 3: Nukage Green Tech
  { C_YELLOW_DARK,C_GREY,       C_GREY_DARK,   C_GREY_DARK }, -- 4: UAC Computer Console
  { C_RED_LIGHT,  C_RED,        C_YELLOW_DARK, C_RED_DARK  }, -- 5: EXIT Switch Door
}

local cur_map, grid, ents, projs
local px, py, pang, hp, armor, ammo, kills, total_kills
local wep, has_sg, has_cg, fire_cd, recoil, walk_phase
local hit_flash, pick_flash, grin_t, face_dir, face_t, show_map
local gstate -- 0=title, 1=playing, 2=dead, 3=map_clear, 4=victory
local prev_top, prev_bot, prev_col, prev_tex, zbuf, dirty_col
local hud_dirty, view_dirty, frame_n, msg_txt, msg_t, had_msg, had_flash

local function iabs(v) return (v < 0) and -v or v end
local function iclamp(v, lo, hi)
  if v < lo then return lo end
  if v > hi then return hi end
  return v
end

local function cell_at(gx, gy)
  if gx < 1 or gx > 16 or gy < 1 or gy > 16 then return 1 end
  return grid[gy][gx]
end

local function is_wall_pos(x, y)
  local r = 54
  local gx1, gx2 = (x - r) / 256 + 1, (x + r) / 256 + 1
  local gy1, gy2 = (y - r) / 256 + 1, (y + r) / 256 + 1
  if cell_at(gx1, gy1) > 0 or cell_at(gx2, gy1) > 0 or cell_at(gx1, gy2) > 0 or cell_at(gx2, gy2) > 0 then
    return true
  end
  for i = 1, #ents do
    local e = ents[i]
    if e.alive and e.t == 4 then
      if iabs(x - e.x) < 76 and iabs(y - e.y) < 76 then return true end
    end
  end
  return false
end

local function near_exit(x, y)
  local gx, gy = x / 256 + 1, y / 256 + 1
  for dy = -1, 1 do
    for dx = -1, 1 do
      if cell_at(gx + dx, gy + dy) == 5 then
        local ex = (gx + dx - 1) * 256 + 128
        local ey = (gy + dy - 1) * 256 + 128
        if iabs(x - ex) < 230 and iabs(y - ey) < 230 then return true end
      end
    end
  end
  return false
end

local function set_msg(s)
  msg_txt = s
  msg_t = 30
  had_msg = true
end

local function reset_col_cache()
  prev_top, prev_bot, prev_col, prev_tex, zbuf, dirty_col = {}, {}, {}, {}, {}, {}
  for c = 1, NCOLS do
    prev_top[c] = HALF_H
    prev_bot[c] = HALF_H - 1
    prev_col[c] = -1
    prev_tex[c] = -1
    zbuf[c] = 99999
    dirty_col[c] = true
  end
end

local function load_map(m_idx, keep_gear)
  cur_map = m_idx
  local m = MAPS[m_idx]
  grid = {}
  for r = 1, 16 do
    local row = {}
    local line = m.grid[r]
    for c = 1, 16 do
      row[c] = tonumber(string.sub(line, c, c)) or 0
    end
    grid[r] = row
  end
  px, py, pang = m.sx, m.sy, m.sa
  if not keep_gear then
    hp = 100; armor = 50; ammo = 40; wep = 1
    has_sg = false; has_cg = false
  else
    if hp < 50 then hp = 50 end
    ammo = ammo + 16
  end
  kills = 0; total_kills = 0
  ents = {}; projs = {}
  for i = 1, #m.ents do
    local d = m.ents[i]
    local et = d[1]
    local ehp = 20
    if et == 1 then ehp = 30; total_kills = total_kills + 1
    elseif et == 2 then ehp = 55; total_kills = total_kills + 1
    elseif et == 3 then ehp = 95; total_kills = total_kills + 1
    elseif et == 4 then ehp = 18
    end
    ents[i] = {
      t = et, x = (d[2] - 1) * 256 + 128, y = (d[3] - 1) * 256 + 128,
      hp = ehp, maxhp = ehp, alive = true,
      hurt = 0, atk = 0, cd = 16 + (i * 5) % 20,
      sc1 = 0, sc2 = -1,
    }
  end
  fire_cd, recoil, walk_phase = 0, 0, 0
  hit_flash, pick_flash, grin_t = 0, 0, 0
  face_dir, face_t, show_map = 0, 0, false
  frame_n, had_msg, had_flash = 0, false, false
  set_msg(m.name .. ": " .. m.title)
  reset_col_cache()
  hud_dirty = true
  view_dirty = true
end

-- =========================================================================
-- ICONIC DOOMGUY FACE PORTRAIT (Classic 1993 STBAR Centerpiece)
-- =========================================================================
local function draw_doomguy(cx, cy)
  box(cx - 19, cy - 21, cx + 18, cy + 20, C_BLACK)
  draw_rect(cx - 19, cy - 21, cx + 18, cy + 20, C_GREY_DARK, 1)
  draw_line(cx - 18, cy + 20, cx + 18, cy + 20, C_GREY_LIGHT)

  local skin = (hp <= 0) and C_GREY or ((hp < 35) and C_RED_LIGHT or C_YELLOW_LIGHT)
  local shade = (hp <= 0) and C_GREY_DARK or C_YELLOW_DARK
  -- Green armor collar + neck
  box(cx - 12, cy + 12, cx + 11, cy + 19, C_GREEN_DARK)
  box(cx - 5, cy + 10, cx + 4, cy + 15, shade)
  -- Square Marine jaw & face
  box(cx - 10, cy - 11, cx + 9, cy + 9, skin)
  box(cx - 8, cy + 8, cx + 7, cy + 11, skin)
  box(cx - 12, cy - 4, cx - 10, cy + 2, shade)
  box(cx + 10, cy - 4, cx + 11, cy + 2, shade)
  -- Classic flat-top Marine hair
  box(cx - 11, cy - 16, cx + 10, cy - 10, C_GREY_DARK)
  box(cx - 11, cy - 12, cx - 8, cy - 6, C_GREY_DARK)
  box(cx + 8, cy - 12, cx + 10, cy - 6, C_GREY_DARK)
  draw_line(cx - 9, cy - 15, cx + 7, cy - 15, C_GREY)

  if hp < 65 then
    box(cx - 8, cy - 9, cx - 5, cy - 7, C_RED)
    draw_pixel(cx + 6, cy + 2, C_RED)
  end
  if hp < 35 then
    box(cx + 3, cy - 10, cx + 7, cy - 6, C_RED)
    box(cx - 7, cy + 1, cx - 4, cy + 5, C_RED_DARK)
    box(cx - 2, cy + 6, cx + 2, cy + 9, C_RED)
  end

  if hp <= 0 then
    draw_line(cx - 7, cy - 5, cx - 3, cy - 1, C_RED)
    draw_line(cx - 3, cy - 5, cx - 7, cy - 1, C_RED)
    draw_line(cx + 2, cy - 5, cx + 6, cy - 1, C_RED)
    draw_line(cx + 6, cy - 5, cx + 2, cy - 1, C_RED)
    box(cx - 5, cy + 4, cx + 4, cy + 7, C_BLACK)
    return
  end

  -- Furrowed brow + glancing eyes
  box(cx - 8, cy - 7, cx - 2, cy - 6, C_BLACK)
  box(cx + 1, cy - 7, cx + 7, cy - 6, C_BLACK)
  local ex = (face_dir < 0) and -1 or ((face_dir > 0) and 1 or 0)
  box(cx - 7, cy - 5, cx - 3, cy - 2, C_WHITE)
  box(cx + 2, cy - 5, cx + 6, cy - 2, C_WHITE)
  box(cx - 6 + ex, cy - 4, cx - 5 + ex, cy - 3, C_BLACK)
  box(cx + 3 + ex, cy - 4, cx + 4 + ex, cy - 3, C_BLACK)
  draw_line(cx - 1, cy - 3, cx - 1, cy + 1, shade)
  draw_line(cx - 2, cy + 1, cx + 1, cy + 1, shade)

  if hit_flash > 0 then
    box(cx - 5, cy + 3, cx + 4, cy + 7, C_RED_DARK)
    draw_line(cx - 4, cy + 4, cx + 3, cy + 4, C_WHITE)
  elseif grin_t > 0 then
    box(cx - 6, cy + 3, cx + 5, cy + 6, C_WHITE)
    draw_rect(cx - 6, cy + 3, cx + 5, cy + 6, C_BLACK, 1)
    draw_line(cx - 3, cy + 4, cx - 3, cy + 5, C_BLACK)
    draw_line(cx, cy + 4, cx, cy + 5, C_BLACK)
    draw_line(cx + 3, cy + 4, cx + 3, cy + 5, C_BLACK)
  else
    box(cx - 4, cy + 4, cx + 3, cy + 5, C_BLACK)
    draw_line(cx - 3, cy + 4, cx + 2, cy + 4, C_WHITE)
  end
end

-- =========================================================================
-- ICONIC DOOM STBAR STATUS BAR (Chunky Red Numerals + Riveted UAC Metal!)
-- =========================================================================
local function draw_stbar()
  local y0 = STY
  box(0, y0, W - 1, H - 1, C_GREY)
  draw_line(0, y0, W - 1, y0, C_WHITE)
  draw_line(0, y0 + 1, W - 1, y0 + 1, C_GREY_LIGHT)
  draw_line(0, H - 1, W - 1, H - 1, C_BLACK)

  local wide = (W >= 420)
  local cx = W / 2

  local function panel(x1, x2, lbl, val, vcol, big)
    box(x1, y0 + 4, x2, H - 4, C_GREY_DARK)
    draw_rect(x1, y0 + 4, x2, H - 4, C_BLACK, 1)
    draw_line(x1 + 1, H - 4, x2, H - 4, C_GREY_LIGHT)
    if big then
      draw_string(x1 + (x2 - x1 - #val * 16) / 2, y0 + 9, val, vcol, C_GREY_DARK, 2, 1)
    else
      draw_string(x1 + (x2 - x1 - #val * 8) / 2, y0 + 10, val, vcol, C_GREY_DARK, 1, 1)
    end
    draw_string(x1 + (x2 - x1 - #lbl * 8) / 2, y0 + 30, lbl, C_GREY_LIGHT, C_GREY_DARK, 1, 1)
  end

  local am_s = tostring(ammo)
  local hp_s = tostring(iclamp(hp, 0, 999)) .. "%"
  local ar_s = tostring(iclamp(armor, 0, 999)) .. "%"
  local hp_col = (hp > 50) and C_RED_LIGHT or ((hp > 25) and C_YELLOW or C_RED)

  if wide then
    panel(6, 78, "AMMO", am_s, (ammo > 8) and C_RED_LIGHT or C_YELLOW, true)
    panel(84, 158, "HEALTH", hp_s, hp_col, #hp_s <= 4)
    -- ARMS 1 2 3
    box(164, y0 + 4, 214, H - 4, C_GREY_DARK)
    draw_rect(164, y0 + 4, 214, H - 4, C_BLACK, 1)
    draw_string(171, y0 + 9, "1", (wep == 1) and C_YELLOW or C_GREY_LIGHT, C_GREY_DARK, 1, 1)
    draw_string(186, y0 + 9, "2", (wep == 2) and C_YELLOW or (has_sg and C_GREY_LIGHT or C_BLACK), C_GREY_DARK, 1, 1)
    draw_string(201, y0 + 9, "3", (wep == 3) and C_YELLOW or (has_cg and C_GREY_LIGHT or C_BLACK), C_GREY_DARK, 1, 1)
    draw_string(173, y0 + 30, "ARMS", C_GREY_LIGHT, C_GREY_DARK, 1, 1)

    draw_doomguy(cx, y0 + 26)

    panel(cx + 26, cx + 100, "ARMOR", ar_s, C_RED_LIGHT, #ar_s <= 4)
    local kx1 = cx + 106
    box(kx1, y0 + 4, W - 6, H - 4, C_GREY_DARK)
    draw_rect(kx1, y0 + 4, W - 6, H - 4, C_BLACK, 1)
    draw_string(kx1 + 8, y0 + 9, MAPS[cur_map].name, C_YELLOW, C_GREY_DARK, 1, 1)
    draw_string(kx1 + 52, y0 + 9, "K:" .. kills .. "/" .. total_kills, C_RED_LIGHT, C_GREY_DARK, 1, 1)
    local wn = (wep == 1) and "PISTOL" or ((wep == 2) and "SHOTGUN" or "CHAINGUN")
    draw_string(kx1 + 8, y0 + 30, wn .. "  DISP:W", C_GREY_LIGHT, C_GREY_DARK, 1, 1)
  else
    panel(4, 58, "AMMO", am_s, (ammo > 8) and C_RED_LIGHT or C_YELLOW, #am_s <= 2)
    panel(62, 120, "HP", hp_s, hp_col, false)
    box(124, y0 + 4, 156, H - 4, C_GREY_DARK)
    draw_rect(124, y0 + 4, 156, H - 4, C_BLACK, 1)
    draw_string(127, y0 + 9, "1", (wep == 1) and C_YELLOW or C_GREY_LIGHT, C_GREY_DARK, 1, 1)
    draw_string(137, y0 + 9, "2", (wep == 2) and C_YELLOW or (has_sg and C_GREY_LIGHT or C_BLACK), C_GREY_DARK, 1, 1)
    draw_string(147, y0 + 9, "3", (wep == 3) and C_YELLOW or (has_cg and C_GREY_LIGHT or C_BLACK), C_GREY_DARK, 1, 1)
    draw_string(128, y0 + 30, "ARM", C_GREY_LIGHT, C_GREY_DARK, 1, 1)

    draw_doomguy(cx, y0 + 26)

    panel(cx + 24, cx + 82, "ARMR", ar_s, C_RED_LIGHT, false)
    local kx1 = cx + 86
    box(kx1, y0 + 4, W - 4, H - 4, C_GREY_DARK)
    draw_rect(kx1, y0 + 4, W - 4, H - 4, C_BLACK, 1)
    draw_string(kx1 + 6, y0 + 9, MAPS[cur_map].name, C_YELLOW, C_GREY_DARK, 1, 1)
    draw_string(kx1 + 6, y0 + 30, "K:" .. kills .. "/" .. total_kills, C_RED_LIGHT, C_GREY_DARK, 1, 1)
  end
  hud_dirty = false
end

-- =========================================================================
-- FIRST-PERSON CENTERED DOOM WEAPON VIEWMODEL (Bold 1993 Proportions!)
-- =========================================================================
local function mark_cols_dirty(x1, x2)
  local c1 = iclamp((x1 - VX0) / CW + 1, 1, NCOLS)
  local c2 = iclamp((x2 - VX0) / CW + 1, 1, NCOLS)
  for c = c1, c2 do dirty_col[c] = true end
end

local function draw_weapon()
  local cx = W / 2
  local bx = ((walk_phase % 8) < 4) and ((walk_phase % 4) - 2) * 2 or (2 - (walk_phase % 4)) * 2
  local by = iabs(bx) + recoil * 5
  local gx = cx + bx
  local gy = STY - 1 + by

  -- Mark weapon silhouette columns dirty ONLY when weapon animates or moves (saves ~40 calls/frame when idle!)
  if view_dirty or recoil > 0 then
    mark_cols_dirty(cx - 34, cx + 34)
  end

  -- Crisp crosshair
  draw_line(cx - 5, HALF_H, cx - 2, HALF_H, C_GREEN_LIGHT)
  draw_line(cx + 2, HALF_H, cx + 5, HALF_H, C_GREEN_LIGHT)
  draw_line(cx, HALF_H - 5, cx, HALF_H - 2, C_GREEN_LIGHT)
  draw_line(cx, HALF_H + 2, cx, HALF_H + 5, C_GREEN_LIGHT)

  -- Big fiery DOOM muzzle flash!
  if recoil >= 2 then
    local fy = (wep == 1) and (gy - 60) or ((wep == 2) and (gy - 72) or (gy - 64))
    local fr = (wep == 2) and 22 or 15
    draw_ellipse_filled(gx, fy, fr + 5, fr, C_RED)
    draw_ellipse_filled(gx, fy, fr, fr - 4, C_YELLOW)
    draw_ellipse_filled(gx, fy, fr / 2, fr / 2, C_WHITE)
    mark_cols_dirty(gx - fr - 6, gx + fr + 6)
  end

  if wep == 1 then
    -- Classic DOOM Beretta-style Pistol + gloved Marine fist
    box(gx - 9, gy - 54, gx + 8, gy - 20, C_BLACK)
    box(gx - 7, gy - 52, gx + 6, gy - 22, C_GREY)
    box(gx - 5, gy - 51, gx - 1, gy - 24, C_GREY_LIGHT)
    box(gx - 2, gy - 57, gx + 1, gy - 53, C_YELLOW)
    -- Gloved fist gripping handle
    box(gx - 15, gy - 24, gx + 14, gy, C_BLACK)
    box(gx - 13, gy - 22, gx + 12, gy - 2, C_YELLOW_DARK)
    box(gx - 11, gy - 16, gx + 10, gy, C_GREY_DARK)
  elseif wep == 2 then
    -- Classic DOOM Pump Shotgun (bold double-shade steel barrel + wood forend)
    local pump = (recoil == 1) and 7 or 0
    box(gx - 12, gy - 68, gx + 11, gy - 20, C_BLACK)
    box(gx - 10, gy - 66, gx - 2, gy - 22, C_GREY)
    box(gx + 1, gy - 66, gx + 9, gy - 22, C_GREY)
    box(gx - 8, gy - 65, gx - 5, gy - 24, C_WHITE)
    box(gx + 3, gy - 65, gx + 5, gy - 24, C_GREY_LIGHT)
    box(gx - 2, gy - 71, gx + 1, gy - 67, C_YELLOW)
    -- Wooden pump grip + brown glove
    box(gx - 17, gy - 30 + pump, gx + 16, gy, C_BLACK)
    box(gx - 15, gy - 28 + pump, gx + 14, gy - 2, C_RED_DARK)
    box(gx - 11, gy - 24 + pump, gx + 10, gy - 4, C_YELLOW_DARK)
  else
    -- Classic DOOM Chaingun (wide 4-barrel rotary cannon + ammo belt)
    local rot = (frame_n % 2) * 2
    box(gx - 26, gy - 58, gx + 25, gy, C_BLACK)
    box(gx - 23, gy - 56, gx + 22, gy - 12, C_GREY_DARK)
    for k = -16, 16, 10 do
      box(gx + k - 2 + rot, gy - 56, gx + k + 2 + rot, gy - 16, C_GREY_LIGHT)
    end
    box(gx - 25, gy - 44, gx + 24, gy - 40, C_WHITE)
    box(gx - 25, gy - 22, gx + 24, gy - 15, C_YELLOW)
    box(gx - 22, gy - 14, gx + 21, gy, C_GREY)
  end
end

-- =========================================================================
-- Z-BUFFERED SPRITE RENDERER (Crisp DOOM Demons, Barrels & Pickups)
-- =========================================================================
local function draw_sprite_entity(e, sx, sy, sh, sw)
  local x1, x2 = sx - sw / 2, sx + sw / 2
  local y1, y2 = sy - sh / 2, sy + sh / 2
  local c1 = iclamp((x1 - VX0) / CW + 1, 1, NCOLS)
  local c2 = iclamp((x2 - VX0) / CW + 1, 1, NCOLS)
  local vis_c1, vis_c2 = 999, -1
  for c = c1, c2 do
    if e.dist < zbuf[c] then
      if c < vis_c1 then vis_c1 = c end
      if c > vis_c2 then vis_c2 = c end
    end
  end
  if vis_c2 < vis_c1 then
    e.sc1, e.sc2 = 0, -1
    return
  end
  local clip_x1 = VX0 + (vis_c1 - 1) * CW
  local clip_x2 = VX0 + vis_c2 * CW - 1
  local rx1 = (x1 > clip_x1) and x1 or clip_x1
  local rx2 = (x2 < clip_x2) and x2 or clip_x2
  if rx2 <= rx1 then return end

  e.sc1, e.sc2 = vis_c1, vis_c2
  for c = vis_c1, vis_c2 do dirty_col[c] = true end

  local cy1 = iclamp(y1, 2, VH - 3)
  local cy2 = iclamp(y2, 2, VH - 2)
  local rw = rx2 - rx1
  local rh = cy2 - cy1
  local mx = (rx1 + rx2) / 2
  local et = e.t

  if not e.alive then
    local dy = iclamp(y2 - rh / 5, 4, VH - 4)
    box(rx1 + rw / 6, dy, rx2 - rw / 6, cy2, (et == 4) and C_BLACK or C_RED_DARK)
    if et ~= 4 then
      box(rx1 + rw / 3, dy + 1, rx2 - rw / 3, cy2 - 1, C_RED)
    end
    return
  end

  local flash = (e.hurt > 0)
  if et == 1 then
    -- ZOMBIEMAN (Trooper): helmet, green vest, red eyes, rifle
    local head_y2 = cy1 + rh * 26 / 100
    local torso_y2 = cy1 + rh * 64 / 100
    box(rx1 + rw / 4, torso_y2, mx - 1, cy2, flash and C_WHITE or C_GREY_DARK)
    box(mx + 1, torso_y2, rx2 - rw / 4, cy2, flash and C_WHITE or C_GREY_DARK)
    box(rx1 + rw / 5, head_y2, rx2 - rw / 5, torso_y2, flash and C_WHITE or C_GREEN_DARK)
    box(rx1 + rw * 28 / 100, cy1, rx2 - rw * 28 / 100, head_y2, flash and C_WHITE or C_YELLOW_LIGHT)
    box(rx1 + rw * 24 / 100, cy1, rx2 - rw * 24 / 100, cy1 + rh * 12 / 100, C_GREEN)
    box(rx1 + rw * 10 / 100, cy1 + rh * 40 / 100, rx2 - rw * 10 / 100, cy1 + rh * 48 / 100, C_BLACK)
    if e.atk > 0 then
      draw_ellipse_filled(mx, cy1 + rh * 44 / 100, iclamp(rw / 5, 2, 7), iclamp(rw / 5, 2, 7), C_YELLOW)
    end
  elseif et == 2 then
    -- DOOM IMP: horned crimson demon + glowing yellow eyes + fire claws
    local head_y2 = cy1 + rh * 28 / 100
    local torso_y2 = cy1 + rh * 66 / 100
    local bc = flash and C_WHITE or C_RED_DARK
    local hc = flash and C_WHITE or C_RED
    box(rx1 + rw / 5, torso_y2, mx - 2, cy2, bc)
    box(mx + 2, torso_y2, rx2 - rw / 5, cy2, bc)
    box(rx1 + rw / 6, head_y2, rx2 - rw / 6, torso_y2, bc)
    box(rx1 + rw / 3, head_y2 + 2, rx2 - rw / 3, torso_y2 - 2, hc)
    box(rx1 + rw * 26 / 100, cy1 + rh * 6 / 100, rx2 - rw * 26 / 100, head_y2, hc)
    box(rx1 + rw * 20 / 100, cy1, rx1 + rw * 32 / 100, cy1 + rh * 10 / 100, C_YELLOW_LIGHT)
    box(rx2 - rw * 32 / 100, cy1, rx2 - rw * 20 / 100, cy1 + rh * 10 / 100, C_YELLOW_LIGHT)
    if rw >= 10 then
      box(mx - rw / 7, cy1 + rh * 14 / 100, mx - rw / 14, cy1 + rh * 19 / 100, C_YELLOW)
      box(mx + rw / 14, cy1 + rh * 14 / 100, mx + rw / 7, cy1 + rh * 19 / 100, C_YELLOW)
    end
    if e.atk > 0 then
      draw_ellipse_filled(rx2 - 2, head_y2 + rh / 5, iclamp(rw / 5, 3, 8), iclamp(rw / 5, 3, 8), C_YELLOW)
    end
  elseif et == 3 then
    -- CACODEMON: floating crimson sphere + horns + single glowing green eye + fanged mouth
    local fcy = iclamp(cy1 + rh * 38 / 100, 8, VH - 10)
    local rad = iclamp(rw * 44 / 100, 4, 48)
    local rrad = iclamp(rh * 36 / 100, 4, 44)
    draw_ellipse_filled(mx, fcy, rad + 1, rrad + 1, C_BLACK)
    draw_ellipse_filled(mx, fcy, rad, rrad, flash and C_WHITE or C_RED)
    box(mx - rad * 65 / 100, iclamp(fcy - rrad - 3, 2, VH - 4), mx - rad * 35 / 100, fcy - rrad / 2, C_YELLOW_LIGHT)
    box(mx + rad * 35 / 100, iclamp(fcy - rrad - 3, 2, VH - 4), mx + rad * 65 / 100, fcy - rrad / 2, C_YELLOW_LIGHT)
    draw_ellipse_filled(mx, fcy - rrad / 4, iclamp(rad / 3, 2, 12), iclamp(rrad / 4, 2, 10), C_GREEN_LIGHT)
    box(mx - 1, fcy - rrad / 4 - 1, mx + 1, fcy - rrad / 4 + 1, C_BLACK)
    box(mx - rad / 2, fcy + rrad / 6, mx + rad / 2, fcy + rrad * 62 / 100, C_BLACK)
    draw_line(mx - rad / 3, fcy + rrad / 6, mx + rad / 3, fcy + rrad / 6, C_WHITE)
  elseif et == 4 then
    -- EXPLOSIVE BARREL: steel drum + glowing green radioactive slime top!
    local by1 = iclamp(y2 - rh * 62 / 100, 2, VH - 4)
    box(rx1 + rw / 5, by1, rx2 - rw / 5, cy2, flash and C_WHITE or C_GREY)
    draw_rect(rx1 + rw / 5, by1, rx2 - rw / 5, cy2, C_BLACK, 1)
    box(rx1 + rw / 4, by1 + 2, rx2 - rw / 4, by1 + iclamp(rh / 8, 2, 7), C_GREEN_LIGHT)
    draw_line(rx1 + rw / 5, (by1 + cy2) / 2, rx2 - rw / 5, (by1 + cy2) / 2, C_YELLOW)
  elseif et == 5 then
    -- MEDIKIT: white box + bold red cross
    local py1 = iclamp(y2 - rh * 38 / 100, 2, VH - 4)
    box(rx1 + rw / 6, py1, rx2 - rw / 6, cy2, C_WHITE)
    local pm = (py1 + cy2) / 2
    box(mx - 1, py1 + 2, mx + 1, cy2 - 2, C_RED)
    box(rx1 + rw / 3, pm - 1, rx2 - rw / 3, pm + 1, C_RED)
  elseif et == 6 then
    -- AMMO BOX
    local py1 = iclamp(y2 - rh * 35 / 100, 2, VH - 4)
    box(rx1 + rw / 6, py1, rx2 - rw / 6, cy2, C_YELLOW_DARK)
    box(rx1 + rw / 4, py1 + 2, rx2 - rw / 4, py1 + 4, C_YELLOW)
  elseif et == 7 then
    -- GREEN ARMOR VEST
    local py1 = iclamp(y2 - rh * 46 / 100, 2, VH - 4)
    box(rx1 + rw / 5, py1, rx2 - rw / 5, cy2, C_GREEN)
    box(rx1 + rw / 3, py1 + 2, rx2 - rw / 3, cy2 - 2, C_GREEN_LIGHT)
  elseif et == 8 or et == 9 then
    -- SHOTGUN / CHAINGUN PICKUP
    local py1 = iclamp(y2 - rh * 34 / 100, 2, VH - 4)
    box(rx1 + rw / 10, py1, rx2 - rw / 10, cy2, (et == 8) and C_YELLOW_DARK or C_YELLOW)
    box(rx1 + rw / 8, py1 + 2, rx2 - rw / 8, (py1 + cy2) / 2, C_GREY_LIGHT)
  end
end

-- =========================================================================
-- FAST INTEGER DDA RAYCASTER + TRUE `tex_u` TEXTURED WALLS (~95 calls/frame!)
-- =========================================================================
local function render_3d_frame()
  local ai = (pang % 128) + 1
  local dirX, dirY = COS[ai], SIN[ai]
  local plX = (-dirY * PLANE_K) / 256
  local plY = (dirX * PLANE_K) / 256

  -- Clear previous frame's entity/flash/message columns via dirty_col (zero ghosting!)
  for i = 1, #ents do
    local e = ents[i]
    if e.sc2 >= e.sc1 and e.sc1 >= 1 then
      for c = e.sc1, e.sc2 do dirty_col[c] = true end
      e.sc1, e.sc2 = 0, -1
    end
  end
  for i = 1, #projs do
    local b = projs[i]
    if b.sc1 and b.sc2 and b.sc2 >= b.sc1 then
      for c = b.sc1, b.sc2 do dirty_col[c] = true end
      b.sc1, b.sc2 = 0, -1
    end
  end
  if had_msg and msg_t == 0 then
    for c = 1, 18 do dirty_col[c] = true end
    had_msg = false
  end
  if had_flash and hit_flash == 0 and pick_flash == 0 then
    dirty_col[1] = true
    dirty_col[NCOLS] = true
    had_flash = false
  end

  for c = 1, NCOLS do
    local camX = ((c * 2 - 1) * 256) / NCOLS - 256
    local rdx = dirX + (plX * camX) / 256
    local rdy = dirY + (plY * camX) / 256
    if rdx == 0 then rdx = 1 end
    if rdy == 0 then rdy = 1 end

    local mapX = px / 256 + 1
    local mapY = py / 256 + 1
    local ddx = 65536 / iabs(rdx)
    local ddy = 65536 / iabs(rdy)
    local stepX, stepY, sideX, sideY
    local fracX = px - (mapX - 1) * 256
    local fracY = py - (mapY - 1) * 256

    if rdx < 0 then
      stepX = -1; sideX = (fracX * ddx) / 256
    else
      stepX = 1; sideX = ((256 - fracX) * ddx) / 256
    end
    if rdy < 0 then
      stepY = -1; sideY = (fracY * ddy) / 256
    else
      stepY = 1; sideY = ((256 - fracY) * ddy) / 256
    end

    local hit, side, steps = 0, 0, 0
    while hit == 0 and steps < 22 do
      steps = steps + 1
      if sideX < sideY then
        sideX = sideX + ddx; mapX = mapX + stepX; side = 0
      else
        sideY = sideY + ddy; mapY = mapY + stepY; side = 1
      end
      hit = cell_at(mapX, mapY)
    end

    local pdist = (side == 0) and (sideX - ddx) or (sideY - ddy)
    if pdist < 42 then pdist = 42 end
    zbuf[c] = pdist

    -- Compute TRUE wall texture coordinate tex_u (0..7) along the hit tile!
    local wall_hit
    if side == 0 then
      wall_hit = py + (pdist * rdy) / 256
    else
      wall_hit = px + (pdist * rdx) / 256
    end
    local tex_u = ((wall_hit % 256) / 32) -- 0..7!

    local lh = (VH * 240) / pdist
    local top = HALF_H - lh / 2
    local bot = HALF_H + lh / 2
    if top < 0 then top = 0 end
    if bot > VH - 1 then bot = VH - 1 end

    local wt = (hit >= 1 and hit <= 5) and hit or 1
    local shade_idx = (pdist > 960) and 4 or ((pdist > 520) and 3 or ((side == 1) and 2 or 1))
    local col = WCOL[wt][shade_idx]
    -- Architectural vertical panel rib on tex_u==0 (gives genuine DOOM segmented steel/brick look at 0 extra calls!)
    if tex_u == 0 and pdist < 900 then
      if wt == 1 then col = C_GREY_DARK
      elseif wt == 2 then col = C_BLACK
      elseif wt == 3 then col = C_BLACK
      elseif wt == 4 then col = C_BLACK
      elseif wt == 5 then col = C_YELLOW
      end
    elseif tex_u == 4 and wt == 1 and pdist < 620 then
      col = (side == 0) and C_GREY or C_GREY_DARK
    end

    local tex_sig = wt * 16 + tex_u * 2 + side
    local need_draw = dirty_col[c] or view_dirty
      or (top ~= prev_top[c]) or (bot ~= prev_bot[c])
      or (col ~= prev_col[c]) or (tex_sig ~= prev_tex[c])

    if need_draw then
      local x1 = VX0 + (c - 1) * CW
      local x2 = x1 + CW - 1

      if dirty_col[c] then
        -- Clean full sliver behind vacated sprite/weapon (only 2 calls!)
        if top > 0 then box(x1, 0, x2, top - 1, C_BLACK) end
        if bot < VH - 1 then box(x1, bot + 1, x2, VH - 1, C_GREY_DARK) end
      else
        -- Delta-only ceiling/floor overpaint (0 calls when wall grows taller!)
        if top > prev_top[c] then
          box(x1, prev_top[c], x2, top - 1, C_BLACK)
        end
        if bot < prev_bot[c] then
          box(x1, bot + 1, x2, prev_bot[c], C_GREY_DARK)
        end
      end

      -- Main wall column
      box(x1, top, x2, bot, col)

      -- Signature DOOM horizontal texture bands (ONLY 1 accent call on close/mid walls!)
      if lh >= 34 and tex_u > 0 then
        if wt == 1 then
          -- UAC industrial mid-seam stripe
          draw_line(x1, top + lh / 4, x2, top + lh / 4, C_BLACK)
        elseif wt == 2 then
          -- Hell masonry brick horizontal mortar
          draw_line(x1, HALF_H, x2, HALF_H, C_BLACK)
        elseif wt == 3 then
          -- Toxic Nukage glowing yellow hazard band
          box(x1, top + lh / 6, x2, top + lh / 6 + 3, C_YELLOW)
        elseif wt == 4 and tex_u >= 2 and tex_u <= 6 then
          -- UAC Computer CRT screen glowing green/amber panel!
          box(x1, HALF_H - lh / 7, x2, HALF_H + lh / 8, (tex_u % 2 == 0) and C_GREEN_LIGHT or C_GREEN)
        elseif wt == 5 and tex_u >= 2 and tex_u <= 6 then
          -- Iconic EXIT red/yellow illuminated switch!
          box(x1, HALF_H - lh / 6, x2, HALF_H + lh / 6, C_YELLOW)
        end
      end

      prev_top[c] = top
      prev_bot[c] = bot
      prev_col[c] = col
      prev_tex[c] = tex_sig
      dirty_col[c] = false
    end
  end
  view_dirty = false

  -- Z-SORT & DRAW ALL VISIBLE ENTITIES (Far -> Near)
  local order = {}
  for i = 1, #ents do
    local e = ents[i]
    local dx, dy = e.x - px, e.y - py
    local tz = (dx * dirX + dy * dirY) / 256
    if tz > 48 and tz < 2200 then
      local tx = (dx * plX + dy * plY) / 256
      local sx = (W / 2) + (tx * (W / 2) * 256) / (tz * PLANE_K)
      if sx > -60 and sx < W + 60 then
        e.dist = tz; e.sx = sx
        order[#order + 1] = e
      end
    end
  end

  for i = 2, #order do
    local cur = order[i]
    local j = i - 1
    while j >= 1 and order[j].dist < cur.dist do
      order[j + 1] = order[j]; j = j - 1
    end
    order[j + 1] = cur
  end

  for i = 1, #order do
    local e = order[i]
    local sh = (VH * 232) / e.dist
    local sw = (sh * 74) / 100
    if sh > 180 then sh = 180 end
    if sw > 124 then sw = 124 end
    if sh >= 8 then
      draw_sprite_entity(e, e.sx, HALF_H + sh / 12, sh, sw)
    end
  end

  -- Imp / Cacodemon Fireballs
  for i = 1, #projs do
    local b = projs[i]
    local dx, dy = b.x - px, b.y - py
    local tz = (dx * dirX + dy * dirY) / 256
    if tz > 44 and tz < 1600 then
      local tx = (dx * plX + dy * plY) / 256
      local sx = (W / 2) + (tx * (W / 2) * 256) / (tz * PLANE_K)
      local rad = iclamp(1600 / tz, 3, 14)
      local c1 = iclamp((sx - rad - VX0) / CW + 1, 1, NCOLS)
      local c2 = iclamp((sx + rad - VX0) / CW + 1, 1, NCOLS)
      if tz < zbuf[iclamp((sx - VX0) / CW + 1, 1, NCOLS)] then
        draw_ellipse_filled(sx, HALF_H, rad, rad, C_RED)
        draw_ellipse_filled(sx, HALF_H, rad / 2 + 1, rad / 2 + 1, C_YELLOW)
        b.sc1, b.sc2 = c1, c2
        for c = c1, c2 do dirty_col[c] = true end
      end
    end
  end

  -- Centered DOOM Weapon
  draw_weapon()

  -- Clean side-bar Hit/Pickup Flash (only 2 draw calls, zero top/bottom residue!)
  if hit_flash > 0 then
    box(VX0, 0, VX0 + 4, VH - 1, C_RED)
    box(VX0 + NCOLS * CW - 5, 0, VX0 + NCOLS * CW - 1, VH - 1, C_RED)
    dirty_col[1] = true; dirty_col[NCOLS] = true; had_flash = true
  elseif pick_flash > 0 then
    box(VX0, 0, VX0 + 3, VH - 1, C_YELLOW)
    box(VX0 + NCOLS * CW - 4, 0, VX0 + NCOLS * CW - 1, VH - 1, C_YELLOW)
    dirty_col[1] = true; dirty_col[NCOLS] = true; had_flash = true
  end

  -- Classic yellow top-left DOOM status message (only dirty columns when message expires, saving ~35 calls/frame!)
  if msg_t > 0 then
    draw_string(VX0 + 6, 4, msg_txt, C_YELLOW, C_BLACK, 1, 1)
  end
  if not show_map then
    draw_string(VX0 + NCOLS * CW - 50, 1, "@Tred0", C_GREY_DARK, C_BLACK, 1, 1)
  end

  -- Optional Classic Green Automap (ZOOM_OUT) with horizontal run-length merging (~4x fewer calls!)
  if show_map then
    local ms = 4
    local mx0 = VX0 + NCOLS * CW - 16 * ms - 6
    local my0 = 6
    box(mx0 - 2, my0 - 2, mx0 + 16 * ms + 1, my0 + 16 * ms + 1, C_BLACK)
    draw_rect(mx0 - 2, my0 - 2, mx0 + 16 * ms + 1, my0 + 16 * ms + 1, C_GREEN, 1)
    for r = 1, 16 do
      local c = 1
      while c <= 16 do
        local v = grid[r][c]
        if v > 0 then
          local c0 = c
          local is_ex = (v == 5)
          while c <= 16 and grid[r][c] > 0 and ((grid[r][c] == 5) == is_ex) do
            c = c + 1
          end
          box(mx0 + (c0 - 1) * ms, my0 + (r - 1) * ms, mx0 + (c - 1) * ms - 1, my0 + r * ms - 1, is_ex and C_YELLOW or C_GREEN_DARK)
        else
          c = c + 1
        end
      end
    end
    for i = 1, #ents do
      local e = ents[i]
      if e.alive and e.t <= 3 then
        local ex = mx0 + (e.x / 256) * ms
        local ey = my0 + (e.y / 256) * ms
        box(ex, ey, ex + 2, ey + 2, C_RED)
      end
    end
    local pmx = mx0 + (px / 256) * ms
    local pmy = my0 + (py / 256) * ms
    box(pmx - 1, pmy - 1, pmx + 2, pmy + 2, C_WHITE)
    mark_cols_dirty(mx0 - 4, mx0 + 16 * ms + 4)
  end
end

-- =========================================================================
-- COMBAT, EXPLOSIVE BARRELS, PICKUPS & DEMON AI
-- =========================================================================
local function hurt_player(dmg)
  if hp <= 0 then return end
  if armor > 0 then
    local abs_d = dmg / 2
    if abs_d > armor then abs_d = armor end
    armor = armor - abs_d
    dmg = dmg - abs_d
  end
  hp = hp - dmg
  hit_flash = 3
  hud_dirty = true
  sfx(6)
  if hp <= 0 then
    hp = 0; gstate = 2
    set_msg("YOU DIED! SET=RETRY")
  end
end

local function explode_barrel(b)
  b.alive = false; b.hp = 0
  sfx(5); set_msg("BARREL BOOM!"); pick_flash = 2
  for i = 1, #ents do
    local e = ents[i]
    if e.alive and e ~= b and e.t <= 4 then
      local d = iabs(e.x - b.x) + iabs(e.y - b.y)
      if d < 580 then
        e.hp = e.hp - 68; e.hurt = 3
        if e.hp <= 0 then
          e.alive = false
          if e.t <= 3 then kills = kills + 1; grin_t = 12; hud_dirty = true end
        end
      end
    end
  end
  if iabs(px - b.x) + iabs(py - b.y) < 340 then hurt_player(18) end
end

local function has_los(x1, y1, x2, y2)
  local dx, dy = x2 - x1, y2 - y1
  local steps = (iabs(dx) + iabs(dy)) / 128
  if steps < 1 then return true end
  for s = 1, steps - 1 do
    local cx = x1 + (dx * s) / steps
    local cy = y1 + (dy * s) / steps
    if cell_at(cx / 256 + 1, cy / 256 + 1) > 0 then return false end
  end
  return true
end

local function fire_weapon()
  if fire_cd > 0 then return end
  if ammo <= 0 then
    set_msg("OUT OF AMMO!"); fire_cd = 6; return
  end
  local cost = (wep == 2) and 2 or 1
  if ammo < cost then cost = ammo end
  ammo = ammo - cost
  fire_cd = (wep == 1) and 6 or ((wep == 2) and 11 or 3)
  recoil = (wep == 2) and 3 or 2
  hud_dirty = true; view_dirty = true; sfx(4)

  local dmg = (wep == 1) and 18 or ((wep == 2) and 48 or 16)
  local max_cone = (wep == 2) and 52 or 36
  local ai = (pang % 128) + 1
  local dirX, dirY = COS[ai], SIN[ai]
  local plX, plY = (-dirY * PLANE_K) / 256, (dirX * PLANE_K) / 256

  local best_e, best_d = nil, 99999
  for i = 1, #ents do
    local e = ents[i]
    if e.alive and e.t <= 4 then
      local dx, dy = e.x - px, e.y - py
      local tz = (dx * dirX + dy * dirY) / 256
      if tz > 32 and tz < 1700 and tz < best_d then
        local tx = (dx * plX + dy * plY) / 256
        local sx = (W / 2) + (tx * (W / 2) * 256) / (tz * PLANE_K)
        if iabs(sx - W / 2) <= max_cone and has_los(px, py, e.x, e.y) then
          best_e = e; best_d = tz
        end
      end
    end
  end

  if best_e then
    best_e.hp = best_e.hp - dmg
    best_e.hurt = 3
    if best_e.hp <= 0 then
      if best_e.t == 4 then
        explode_barrel(best_e)
      else
        best_e.alive = false
        kills = kills + 1; grin_t = 12; hud_dirty = true
        set_msg((best_e.t == 3) and "CACODEMON DOWN!" or ((best_e.t == 2) and "IMP KILLED!" or "TROOPER DOWN!"))
      end
    end
  end
end

local function update_world()
  frame_n = frame_n + 1
  if fire_cd > 0 then fire_cd = fire_cd - 1 end
  if recoil > 0 then recoil = recoil - 1; view_dirty = true end
  if hit_flash > 0 then hit_flash = hit_flash - 1; if hit_flash == 0 then hud_dirty = true end end
  if pick_flash > 0 then pick_flash = pick_flash - 1 end
  if grin_t > 0 then grin_t = grin_t - 1; if grin_t == 0 then hud_dirty = true end end
  if msg_t > 0 then msg_t = msg_t - 1 end

  face_t = face_t + 1
  if face_t >= 26 then
    face_t = 0; face_dir = math.random(-1, 1); hud_dirty = true
  end

  for i = 1, #ents do
    local e = ents[i]
    if e.hurt > 0 then e.hurt = e.hurt - 1 end
    if e.atk > 0 then e.atk = e.atk - 1 end
    if e.alive then
      local dx, dy = px - e.x, py - e.y
      local ad = iabs(dx) + iabs(dy)
      if e.t >= 5 then
        if ad < 175 then
          if e.t == 5 and hp < 100 then
            hp = iclamp(hp + 30, 0, 100); e.alive = false; pick_flash = 2; set_msg("MEDIKIT +30 HP"); hud_dirty = true; sfx(3)
          elseif e.t == 6 then
            ammo = ammo + 20; e.alive = false; pick_flash = 2; set_msg("AMMO +20"); hud_dirty = true; sfx(3)
          elseif e.t == 7 and armor < 100 then
            armor = iclamp(armor + 50, 0, 100); e.alive = false; pick_flash = 2; set_msg("ARMOR +50"); hud_dirty = true; sfx(3)
          elseif e.t == 8 then
            has_sg = true; wep = 2; ammo = ammo + 12; e.alive = false; pick_flash = 3; grin_t = 18; set_msg("GOT THE SHOTGUN!"); hud_dirty = true; view_dirty = true; sfx(3)
          elseif e.t == 9 then
            has_cg = true; wep = 3; ammo = ammo + 30; e.alive = false; pick_flash = 3; grin_t = 18; set_msg("GOT THE CHAINGUN!"); hud_dirty = true; view_dirty = true; sfx(3)
          end
        end
      elseif e.t <= 3 then
        if ad < 1900 and has_los(e.x, e.y, px, py) then
          local spd = (e.t == 3) and 14 or ((e.t == 2) and 12 or 10)
          if ad > 290 then
            local nx = e.x + (dx * spd) / ad
            local ny = e.y + (dy * spd) / ad
            if cell_at(nx / 256 + 1, e.y / 256 + 1) == 0 then e.x = nx end
            if cell_at(e.x / 256 + 1, ny / 256 + 1) == 0 then e.y = ny end
          end
          e.cd = e.cd - 1
          if e.cd <= 0 then
            e.atk = 3
            if e.t == 1 then
              e.cd = 30 + math.random(0, 14)
              if ad < 1200 and math.random(1, 10) <= 5 then hurt_player(6) end
            else
              e.cd = (e.t == 3) and 28 or 34
              local bspd = (e.t == 3) and 48 or 42
              projs[#projs + 1] = {
                x = e.x, y = e.y,
                vx = (dx * bspd) / ad, vy = (dy * bspd) / ad,
                dmg = (e.t == 3) and 12 or 9, sc1 = 0, sc2 = -1,
              }
            end
          end
        end
      end
    end
  end

  local nprojs = {}
  for i = 1, #projs do
    local b = projs[i]
    b.x = b.x + b.vx; b.y = b.y + b.vy
    if iabs(b.x - px) + iabs(b.y - py) < 125 then
      hurt_player(b.dmg)
    elseif cell_at(b.x / 256 + 1, b.y / 256 + 1) == 0 then
      nprojs[#nprojs + 1] = b
    end
  end
  projs = nprojs

  if near_exit(px, py) then
    gstate = (cur_map < #MAPS) and 3 or 4
    sfx(3)
  end
end

-- =========================================================================
-- ICONIC 1993 BLOCKY PIXEL-ART DOOM TITLE SCREEN
-- =========================================================================
local function draw_doom_logo(cx, y0)
  -- Bold 1993 DOOM angular metal-and-flame pixel block letters (total width 206px, height 44px!)
  local x0 = cx - 103
  local function blk(x, y, w, h)
    box(x0 + x, y0 + y, x0 + x + w - 1, y0 + y + h - 1, C_RED)
    box(x0 + x, y0 + y, x0 + x + w - 1, y0 + y + 5, C_YELLOW)
    box(x0 + x, y0 + y + h - 5, x0 + x + w - 1, y0 + y + h - 1, C_RED_DARK)
    draw_rect(x0 + x, y0 + y, x0 + x + w - 1, y0 + y + h - 1, C_BLACK, 1)
  end
  -- D
  blk(0, 0, 12, 42); blk(12, 0, 22, 10); blk(12, 32, 22, 10); blk(32, 6, 12, 30)
  -- O
  blk(52, 0, 12, 42); blk(64, 0, 20, 10); blk(64, 32, 20, 10); blk(84, 0, 12, 42)
  -- O
  blk(104, 0, 12, 42); blk(116, 0, 20, 10); blk(116, 32, 20, 10); blk(136, 0, 12, 42)
  -- M
  blk(156, 0, 11, 42); blk(167, 6, 9, 14); blk(176, 14, 10, 14); blk(186, 6, 9, 14); blk(195, 0, 11, 42)
end

local function draw_title_screen()
  box(0, 0, W - 1, H - 1, C_BLACK)
  -- Fiery Phobos horizon gradient bands
  box(0, 132, W - 1, 152, C_RED_DARK)
  box(0, 153, W - 1, 188, C_GREY_DARK)
  draw_line(0, 132, W - 1, 132, C_RED)
  draw_line(0, 153, W - 1, 153, C_BLACK)

  local cx = W / 2
  draw_doom_logo(cx, 16)
  local sub = "E1M1-E1M3  CHDK 3D"
  draw_string(cx - (#sub * 8) / 2, 64, sub, C_GREY_LIGHT, C_BLACK, 1, 1)

  draw_doomguy(cx, 108)

  local k1 = "UP/DN:MOVE  L/R:TURN"
  local k2 = "SET:FIRE  DISP:GUN  ZM:MAP"
  draw_string(cx - (#k1 * 8) / 2, 135, k1, C_WHITE, C_RED_DARK, 1, 1)
  draw_string(cx - (#k2 * 8) / 2, 162, k2, C_YELLOW_LIGHT, C_GREY_DARK, 1, 1)

  box(cx - 88, 198, cx + 88, 224, C_RED)
  draw_rect(cx - 88, 198, cx + 88, 224, C_YELLOW, 1)
  local ptxt = "PRESS SET TO PLAY"
  draw_string(cx - (#ptxt * 8) / 2, 204, ptxt, C_WHITE, C_RED, 1, 1)
end

local function draw_overlay_banner(t1, t2, t3, bg)
  local cx = W / 2
  box(cx - 126, 52, cx + 126, 134, bg)
  draw_rect(cx - 126, 52, cx + 126, 134, C_YELLOW, 2)
  draw_string(cx - #t1 * 8, 62, t1, C_YELLOW, bg, 2, 1)
  draw_string(cx - #t2 * 4, 88, t2, C_WHITE, bg, 1, 1)
  draw_string(cx - #t3 * 4, 110, t3, C_YELLOW_LIGHT, bg, 1, 1)
end

local function start_stage_view()
  while is_pressed("set") or is_pressed("shoot_half") or is_pressed("shoot_full") do sleep(20) end
  gstate = 1
  box(0, 0, W - 1, HALF_H - 1, C_BLACK)
  box(0, HALF_H, W - 1, VH - 1, C_GREY_DARK)
  draw_stbar()
  render_3d_frame()
end

-- =========================================================================
-- MAIN GAME LOOP
-- =========================================================================
set_exit_key("no_key")
set_console_autoredraw(-1)
set_draw_title_line(0)
if cls then pcall(cls) end
sleep(90)
draw_clear()

load_map(1, false)
gstate = 0
draw_title_screen()

local running = true
while running do
  if gstate == 0 then
    wait_click(250)
    if is_key("menu") then
      running = false
    elseif is_key("set") or is_key("shoot_half") or is_key("shoot_full") then
      load_map(1, false)
      start_stage_view()
    end
  elseif gstate == 1 then
    local moved = false
    if is_pressed("menu") then
      running = false
    else
      if is_pressed("left") then
        pang = (pang + 128 - 4) % 128; moved = true
      elseif is_pressed("right") then
        pang = (pang + 4) % 128; moved = true
      end

      local ai = (pang % 128) + 1
      local dx, dy = (COS[ai] * 36) / 256, (SIN[ai] * 36) / 256
      if is_pressed("up") then
        if not is_wall_pos(px + dx, py) then px = px + dx; moved = true end
        if not is_wall_pos(px, py + dy) then py = py + dy; moved = true end
        walk_phase = walk_phase + 1
      elseif is_pressed("down") then
        if not is_wall_pos(px - dx, py) then px = px - dx; moved = true end
        if not is_wall_pos(px, py - dy) then py = py - dy; moved = true end
        walk_phase = walk_phase + 1
      end

      if is_pressed("set") or is_pressed("shoot_half") then
        fire_weapon()
      end

      if is_pressed("display") or is_pressed("zoom_in") then
        local nw = wep
        for s = 1, 3 do
          nw = (nw % 3) + 1
          if nw == 1 or (nw == 2 and has_sg) or (nw == 3 and has_cg) then break end
        end
        if nw ~= wep then
          wep = nw; hud_dirty = true; view_dirty = true
          set_msg((wep == 1) and "PISTOL" or ((wep == 2) and "SHOTGUN" or "CHAINGUN"))
        end
        while is_pressed("display") or is_pressed("zoom_in") do sleep(20) end
      end

      if is_pressed("zoom_out") then
        show_map = not show_map
        view_dirty = true
        for c = 1, NCOLS do dirty_col[c] = true end
        while is_pressed("zoom_out") do sleep(20) end
      end

      if moved then view_dirty = true end
      update_world()

      if gstate == 1 then
        render_3d_frame()
        if hud_dirty then draw_stbar() end
      elseif gstate == 2 then
        render_3d_frame()
        draw_stbar()
        draw_overlay_banner("YOU DIED", "KILLS " .. kills .. "/" .. total_kills, "SET: RETRY   MENU: EXIT", C_RED_DARK)
      elseif gstate == 3 then
        draw_stbar()
        draw_overlay_banner(MAPS[cur_map].name .. " CLEAR!", "KILLS " .. kills .. "/" .. total_kills .. "  HP " .. hp .. "%", "SET: NEXT (" .. MAPS[cur_map + 1].name .. ")", C_GREEN_DARK)
      elseif gstate == 4 then
        draw_stbar()
        draw_overlay_banner("VICTORY!", "ALL 3 DOOM LEVELS CLEARED!", "SET: PLAY AGAIN   MENU: EXIT", C_RED_DARK)
      end
      sleep(35)
    end
  else
    wait_click(250)
    if is_key("menu") then
      running = false
    elseif is_key("set") then
      if gstate == 3 then load_map(cur_map + 1, true)
      elseif gstate == 2 then load_map(cur_map, false)
      else load_map(1, false) end
      start_stage_view()
    end
  end
end

restore()
exit_alt()
sleep(50)
'''
)

DOOM_LUA_GAMES: Dict[str, str] = {
    "GAME_DOOM.LUA": GAME_DOOM_LUA,
}

DOOM_CATALOG: List[dict] = [
    {
        "id": "game_doom",
        "filename": "GAME_DOOM.LUA",
        "name": "毁灭战士 DOOM 3D",
        "desc": "纯整数 3D 光线投射 FPS，含 E1M1-E1M3 三张地图、手枪/霰弹枪/加特林、小恶魔/巨脑魔、爆炸油桶、状态栏动态头像与小地图。",
        "controls": "上下移动 · 左右转向 · SET 开火 · DISP 换枪 · 变焦开小地图 · MENU 退出",
    }
]
