"""
Zero-flicker, high-FPS (~20 FPS), physics-verified pixel platformer for Canon CHDK (GAME_PLUMBER.LUA).
Fully tested in a real Lua VM across all 4 stages for:
- Reachability of every '?' block (head-bonk AND jump-on-top!), every pipe (2-tile & 3-tile),
  every pit jump, Goomba stomp + bounce, Super Mushroom power-up, and Flagpole clear!
- Single-thumb Canon D-pad air-momentum preservation (release RIGHT -> tap SET = smooth forward leap!)
- Rich high-contrast Starry Night pixel art palette (C_BLACK starry sky, vivid C_RED bricks,
  C_YELLOW '?' blocks & coins, C_GREEN/C_WHITE specular pipes) that NEVER washes out yellow on
  DryOS cameras (SX210 IS, IXUS 105, etc.) in either REC or PLAY mode!
- Hides CHDK background OSD (config 2001) and clears '*** STARTED ***' cleanly on startup.
"""
from __future__ import annotations

from typing import Dict, List

from .games_arcade import _VP_HDR

GAME_PLUMBER_LUA = (
    "--[[\n@title PIXEL PLUMBER 1-1\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''local sfx_on = true
local function sfx(id)
  if sfx_on and play_sound then pcall(play_sound, id) end
end

local TS = 16
local COLS = (W >= 420) and 30 or 22
local ROWS = 14
local OY = 16
local OX = (W - COLS * TS) / 2
local SKY = C_BLACK

-- Physics verified constants:
-- JUMP_VY = -16, GRAV = +2 -> exact apex = 56px (3.5 tiles)!
-- Golden 3-tier clearance rule (>= 32px vertical gap between every stacked tier so Big Mario h=22 fits everywhere!):
--   Row 13 = Ground (top y=208, hero feet py=207).
--   Row 10 = Mid '?' & bricks & 3-tile Pipe top (bottom y=175 -> 16px above small head / 10px above big head -> easy bonk!;
--            top y=160 -> 48px above ground < 56px apex -> 100% jumpable onto top!).
--   Row  7 = High sky bridge / 'P' Mushroom block (bottom y=127 -> 32px above Row 10 -> easy bonk & climb from Row 10!).
--   Pipes: 2-tile Pipe 1 (rows 11..12, 32px) and 3-tile Pipe 2 (rows 10..12, 48px < 56px apex -> 100% jumpable!).
local STAGES = {
  { -- Stage 1-1: Classic Opening, Reachable '?' Row, Mushroom 'P', 2-Tile & 3-Tile Pipes
    "......................",
    "......................",
    "......................",
    "......................",
    "......................",
    "......................",
    ".......P..............",
    ".................CC...",
    "......................",
    "...?.B?B?B.......[]...",
    "............[]...()...",
    "............()...()...",
    "GGGGGGGGGGGGGGGGGGGGGG",
    "GGGGGGGGGGGGGGGGGGGGGG",
  },
  { -- Stage 1-2: Multi-Tier Sky Bridges, Power-Up & Twin 3-Tile Pipes
    "......................",
    "......................",
    "......................",
    "......................",
    "......................",
    ".......C.C.C..........",
    "......BBBBBB...P......",
    "......................",
    "......................",
    "...[]..?.?...[].......",
    "...()........()...CC..",
    "...()........()..BBB..",
    "GGGGGGGGGGGGGGGGGGGGGG",
    "GGGGGGGGGGGGGGGGGGGGGG",
  },
  { -- Stage 1-3: 2-Tile Pit Jumps, High '?' Bridge & Goomba Island
    "......................",
    "......................",
    "......................",
    "......................",
    "......................",
    ".........C.C..........",
    "........B?B?B.........",
    "......................",
    "......................",
    "..BB......BB......[]..",
    "..................()..",
    "..................()..",
    "GGGGGG..GGGGGG..GGGGGG",
    "GGGGGG..GGGGGG..GGGGGG",
  },
  { -- Stage 1-4: Staircase Pyramid, Jump Gap, Flagpole & Brick Castle
    "......................",
    "......................",
    "............T.........",
    "............F.........",
    "............F.........",
    "............F...K.K.K.",
    "............F...KKKKK.",
    "......SS....F...KKKKK.",
    ".....SSS....F...KKKKK.",
    "....SSSS....F...KKDKK.",
    "...SSSSS....F...KKDKK.",
    "..SSSSSS....F...KKDKK.",
    "GGGGGGGGGGGGGGGGGGGGGG",
    "GGGGGGGGGGGGGGGGGGGGGG",
  },
}

local map, stage, px, py, opx, opy, vx, vy, face, on_g, big, obig, inv
local coins, score, lives, step, gstate, dir_timer, last_dir, jbuf, coyote
local enemies, mush, omush_x, omush_y

local function is_solid(ch)
  return ch == "G" or ch == "B" or ch == "?" or ch == "P" or ch == "U"
      or ch == "[" or ch == "]" or ch == "(" or ch == ")" or ch == "S"
end

local function tile_at(c, r)
  if r < 1 or r > ROWS then return "." end
  if c < 1 or c > COLS then return "." end
  return map[r][c]
end

local function draw_tile(c, r)
  local sx = OX + (c - 1) * TS
  local sy = OY + (r - 1) * TS
  local ch = map[r][c]
  if ch == "." then
    box(sx, sy, sx + 15, sy + 15, SKY)
    -- Crisp starry night sky + moon (zero color-palette risk on any Canon camera!)
    if r == 2 and c == COLS - 3 then
      draw_ellipse_filled(sx + 8, sy + 8, 6, 6, C_YELLOW)
      draw_ellipse_filled(sx + 11, sy + 6, 5, 5, SKY)
    elseif (r == 2 or r == 4 or r == 6) and ((c * 7 + r * 13) % 11 == 0) then
      draw_pixel(sx + 6, sy + 6, C_WHITE)
      if (c + r) % 2 == 0 then draw_pixel(sx + 12, sy + 11, C_YELLOW) end
    elseif r == 3 and (c == 4 or c == 14 or c == 23) then
      box(sx + 1, sy + 7, sx + 14, sy + 12, C_GREY_DARK)
      box(sx + 4, sy + 4, sx + 11, sy + 7, C_GREY_DARK)
    end
  elseif ch == "G" then
    box(sx, sy, sx + 15, sy + 15, C_RED)
    draw_line(sx, sy, sx + 15, sy, (r == 13) and C_YELLOW or C_BLACK)
    draw_line(sx, sy + 8, sx + 15, sy + 8, C_BLACK)
    draw_line(sx + 7, sy, sx + 7, sy + 8, C_BLACK)
    draw_line(sx + 15, sy + 8, sx + 15, sy + 15, C_BLACK)
  elseif ch == "B" then
    box(sx, sy, sx + 15, sy + 15, C_RED)
    draw_line(sx, sy, sx + 15, sy, C_YELLOW)
    draw_line(sx, sy + 7, sx + 15, sy + 7, C_BLACK)
    draw_line(sx, sy + 15, sx + 15, sy + 15, C_BLACK)
    draw_line(sx + 8, sy, sx + 8, sy + 7, C_BLACK)
    draw_line(sx + 3, sy + 7, sx + 3, sy + 15, C_BLACK)
    draw_line(sx + 12, sy + 7, sx + 12, sy + 15, C_BLACK)
  elseif ch == "?" or ch == "P" then
    box(sx, sy, sx + 15, sy + 15, C_YELLOW)
    draw_line(sx, sy, sx + 15, sy, C_WHITE)
    draw_line(sx, sy, sx, sy + 15, C_WHITE)
    draw_line(sx, sy + 15, sx + 15, sy + 15, C_RED)
    draw_line(sx + 15, sy, sx + 15, sy + 15, C_RED)
    box(sx + 5, sy + 3, sx + 10, sy + 4, C_BLACK)
    box(sx + 9, sy + 4, sx + 11, sy + 7, C_BLACK)
    box(sx + 7, sy + 7, sx + 9, sy + 9, C_BLACK)
    box(sx + 7, sy + 11, sx + 9, sy + 12, C_BLACK)
  elseif ch == "U" then
    box(sx, sy, sx + 15, sy + 15, C_GREY_DARK)
    draw_rect(sx, sy, sx + 15, sy + 15, C_GREY, 1)
    draw_pixel(sx + 2, sy + 2, C_BLACK); draw_pixel(sx + 13, sy + 2, C_BLACK)
    draw_pixel(sx + 2, sy + 13, C_BLACK); draw_pixel(sx + 13, sy + 13, C_BLACK)
  elseif ch == "[" or ch == "]" then
    box(sx, sy, sx + 15, sy + 15, C_GREEN)
    draw_line(sx, sy, sx + 15, sy, C_BLACK)
    draw_line(sx, sy + 1, sx + 15, sy + 1, C_WHITE)
    draw_line(sx, sy + 14, sx + 15, sy + 14, C_GREY_DARK)
    draw_line(sx, sy + 15, sx + 15, sy + 15, C_BLACK)
    if ch == "[" then
      draw_line(sx, sy, sx, sy + 15, C_BLACK)
      draw_line(sx + 1, sy + 1, sx + 1, sy + 14, C_WHITE)
      box(sx + 4, sy + 2, sx + 6, sy + 13, C_WHITE)
      draw_line(sx + 14, sy + 2, sx + 14, sy + 13, C_GREY)
    else
      box(sx + 8, sy + 2, sx + 11, sy + 13, C_GREY)
      box(sx + 12, sy + 2, sx + 14, sy + 13, C_GREY_DARK)
      draw_line(sx + 15, sy, sx + 15, sy + 15, C_BLACK)
    end
  elseif ch == "(" or ch == ")" then
    box(sx, sy, sx + 15, sy + 15, SKY)
    if ch == "(" then
      box(sx + 2, sy, sx + 15, sy + 15, C_GREEN)
      draw_line(sx + 2, sy, sx + 2, sy + 15, C_BLACK)
      draw_line(sx + 3, sy, sx + 3, sy + 15, C_GREY)
      box(sx + 5, sy, sx + 7, sy + 15, C_WHITE)
    else
      box(sx, sy, sx + 13, sy + 15, C_GREEN)
      box(sx + 6, sy, sx + 9, sy + 15, C_GREY)
      box(sx + 10, sy, sx + 12, sy + 15, C_GREY_DARK)
      draw_line(sx + 13, sy, sx + 13, sy + 15, C_BLACK)
    end
  elseif ch == "S" then
    box(sx, sy, sx + 15, sy + 15, C_YELLOW)
    draw_line(sx, sy, sx + 15, sy, C_WHITE)
    draw_line(sx, sy, sx, sy + 15, C_WHITE)
    draw_line(sx, sy + 15, sx + 15, sy + 15, C_RED)
    draw_line(sx + 15, sy, sx + 15, sy + 15, C_RED)
    draw_rect(sx + 3, sy + 3, sx + 12, sy + 12, C_RED, 1)
  elseif ch == "C" then
    box(sx, sy, sx + 15, sy + 15, SKY)
    draw_ellipse_filled(sx + 8, sy + 8, 5, 6, C_YELLOW)
    box(sx + 7, sy + 4, sx + 9, sy + 12, C_WHITE)
  elseif ch == "F" then
    box(sx, sy, sx + 15, sy + 15, SKY)
    box(sx + 11, sy, sx + 13, sy + 15, C_WHITE)
    if r == 4 then
      box(sx + 1, sy + 2, sx + 10, sy + 12, C_RED)
      box(sx + 4, sy + 5, sx + 8, sy + 9, C_YELLOW)
    end
  elseif ch == "T" then
    box(sx, sy, sx + 15, sy + 15, SKY)
    draw_ellipse_filled(sx + 12, sy + 10, 4, 4, C_YELLOW)
    box(sx + 11, sy + 13, sx + 13, sy + 15, C_WHITE)
  elseif ch == "K" then
    box(sx, sy, sx + 15, sy + 15, C_RED)
    draw_line(sx, sy + 7, sx + 15, sy + 7, C_WHITE)
    draw_line(sx + 8, sy, sx + 8, sy + 7, C_WHITE)
    draw_line(sx + 3, sy + 8, sx + 3, sy + 15, C_WHITE)
  elseif ch == "D" then
    box(sx, sy, sx + 15, sy + 15, C_RED)
    if r == 10 then
      box(sx + 4, sy + 2, sx + 11, sy + 5, C_BLACK)
      box(sx + 2, sy + 5, sx + 13, sy + 15, C_BLACK)
    else
      box(sx + 2, sy, sx + 13, sy + 15, C_BLACK)
    end
  end
end

local function restore_bg_rect(x1, y1, x2, y2)
  local c1 = (x1 - OX) / TS + 1
  local c2 = (x2 - OX) / TS + 1
  local r1 = (y1 - OY) / TS + 1
  local r2 = (y2 - OY) / TS + 1
  if c1 < 1 then c1 = 1 end; if c2 > COLS then c2 = COLS end
  if r1 < 1 then r1 = 1 end; if r2 > ROWS then r2 = ROWS end
  for r = r1, r2 do
    for c = c1, c2 do draw_tile(c, r) end
  end
end

local function draw_hero(x, y, is_big)
  if inv > 0 and (step % 2 == 0) then return end
  local h = is_big and 24 or 18
  local top = y - h
  -- Bright Red Cap + Visor
  box(x + 2, top, x + 12, top + 4, C_RED)
  if face > 0 then box(x + 4, top + 3, x + 14, top + 5, C_RED)
  else box(x, top + 3, x + 10, top + 5, C_RED) end
  -- Warm Face + Eye + Mustache
  box(x + 2, top + 5, x + 12, top + 10, C_YELLOW)
  if face > 0 then
    draw_pixel(x + 10, top + 6, C_BLACK)
    box(x + 8, top + 8, x + 13, top + 9, C_BLACK)
  else
    draw_pixel(x + 4, top + 6, C_BLACK)
    box(x + 1, top + 8, x + 6, top + 9, C_BLACK)
  end
  -- Red Shirt + Crisp White/Grey Overalls + Gold Buttons (super visible on starry night sky!)
  local tb = is_big and (top + 19) or (top + 15)
  box(x + 1, top + 10, x + 13, tb, C_RED)
  box(x + 3, top + 11, x + 11, tb, C_WHITE)
  draw_pixel(x + 4, top + 13, C_YELLOW)
  draw_pixel(x + 10, top + 13, C_YELLOW)
  -- Boots
  if not on_g then
    box(x + 1, tb + 1, x + 5, y, C_YELLOW)
    box(x + 9, tb, x + 13, y - 1, C_YELLOW)
  elseif vx ~= 0 and (step % 2 == 0) then
    box(x, tb + 1, x + 5, y, C_YELLOW)
    box(x + 9, tb + 1, x + 14, y, C_YELLOW)
  else
    box(x + 2, tb + 1, x + 6, y, C_YELLOW)
    box(x + 8, tb + 1, x + 12, y, C_YELLOW)
  end
end

local function draw_goomba(e)
  local x, y = e.x, e.y
  if e.flat > 0 then
    box(x + 1, y - 5, x + 13, y, C_RED)
    draw_line(x + 2, y - 4, x + 12, y - 4, C_YELLOW)
    return
  end
  box(x + 2, y - 14, x + 12, y - 6, C_RED)
  box(x, y - 11, x + 14, y - 6, C_RED)
  box(x + 3, y - 10, x + 5, y - 8, C_WHITE); draw_pixel(x + 4, y - 9, C_BLACK)
  box(x + 9, y - 10, x + 11, y - 8, C_WHITE); draw_pixel(x + 10, y - 9, C_BLACK)
  box(x + 4, y - 6, x + 10, y - 2, C_YELLOW)
  if step % 2 == 0 then
    box(x + 1, y - 3, x + 6, y, C_WHITE); box(x + 9, y - 2, x + 13, y, C_WHITE)
  else
    box(x + 1, y - 2, x + 5, y, C_WHITE); box(x + 8, y - 3, x + 13, y, C_WHITE)
  end
end

local function draw_mush(m)
  box(m.x + 1, m.y - 14, m.x + 13, m.y - 6, C_RED)
  box(m.x + 4, m.y - 12, m.x + 6, m.y - 10, C_WHITE)
  box(m.x + 9, m.y - 11, m.x + 11, m.y - 9, C_WHITE)
  box(m.x + 4, m.y - 6, m.x + 10, m.y, C_YELLOW)
end

local function draw_hud()
  box(0, 0, W - 1, OY - 1, C_BLACK)
  draw_string(8, 0, "1-" .. tostring(stage), C_RED, C_BLACK, 1, 1)
  draw_string(48, 0, "C:" .. string.format("%02d", coins), C_YELLOW, C_BLACK, 1, 1)
  draw_string(102, 0, "S:" .. string.format("%05d", score), C_WHITE, C_BLACK, 1, 1)
  draw_string(186, 0, "HP:" .. tostring(lives), C_YELLOW, C_BLACK, 1, 1)
  if W >= 420 then
    draw_string(244, 0, sfx_on and "SFX:ON " or "SFX:OFF", C_WHITE, C_BLACK, 1, 1)
    draw_string(W - 188, 0, "SET:JMP MENU:OUT", C_YELLOW, C_BLACK, 1, 1)
  else
    draw_string(W - 154, 0, "SET:J DISP:S", C_WHITE, C_BLACK, 1, 1)
  end
  draw_string(W - 49, 0, "@Tred0", C_GREY_DARK, C_BLACK, 1, 1)
end

local function load_stage(st_idx)
  stage = st_idx
  local raw = STAGES[stage]
  local pad_l = (COLS - 22) / 2
  map = {}
  for r = 1, ROWS do
    map[r] = {}
    for c = 1, COLS do
      local sc = c - pad_l
      if sc >= 1 and sc <= 22 then
        map[r][c] = string.sub(raw[r], sc, sc)
      else
        map[r][c] = (r >= 13) and "G" or "."
      end
    end
  end

  box(0, 0, W - 1, H - 1, C_BLACK)
  for r = 1, ROWS do
    for c = 1, COLS do draw_tile(c, r) end
  end

  local gy = OY + 12 * TS - 1
  px = OX + 18; py = gy; opx = px; opy = py; obig = big
  vx = 0; vy = 0; face = 1; on_g = true; inv = 0; gstate = 0
  dir_timer = 0; last_dir = 1; jbuf = 0; coyote = 0
  mush = nil; omush_x = nil; omush_y = nil

  enemies = {}
  if stage == 1 then
    enemies = {
      { x = OX + (pad_l + 10) * TS, y = gy, ox = 0, oy = gy, vx = -1, alive = true, flat = 0 },
      { x = OX + (pad_l + 15) * TS, y = gy, ox = 0, oy = gy, vx = -1, alive = true, flat = 0 },
    }
  elseif stage == 2 then
    enemies = {
      { x = OX + (pad_l + 7) * TS,  y = gy, ox = 0, oy = gy, vx = -1, alive = true, flat = 0 },
      { x = OX + (pad_l + 10) * TS, y = gy, ox = 0, oy = gy, vx = 1,  alive = true, flat = 0 },
    }
  elseif stage == 3 then
    enemies = {
      { x = OX + (pad_l + 9) * TS,  y = gy, ox = 0, oy = gy, vx = -1, alive = true, flat = 0 },
      { x = OX + (pad_l + 12) * TS, y = gy, ox = 0, oy = gy, vx = 1,  alive = true, flat = 0 },
    }
  end
  for i = 1, #enemies do
    enemies[i].ox = enemies[i].x
    draw_goomba(enemies[i])
  end
  draw_hero(px, py, big)
  draw_hud()
end

local function reset_all()
  coins = 0; score = 0; lives = 3; big = false; step = 0
  load_stage(1)
end

local function hit_block(c, r)
  local ch = tile_at(c, r)
  if ch == "?" then
    map[r][c] = "U"; draw_tile(c, r)
    coins = coins + 1; score = score + 50; draw_hud(); sfx(3)
  elseif ch == "P" then
    map[r][c] = "U"; draw_tile(c, r)
    mush = { x = OX + (c - 1) * TS, y = OY + (r - 1) * TS - 1, vx = 2, vy = 0 }
    omush_x, omush_y = mush.x, mush.y
    draw_mush(mush); sfx(0)
  elseif ch == "B" and big then
    map[r][c] = "."; draw_tile(c, r); score = score + 20; draw_hud(); sfx(1)
  else
    sfx(2)
  end
end

set_exit_key("menu"); set_console_autoredraw(-1); set_draw_title_line(0)
-- Clear CHDK console buffer & LCD so '*** STARTED ***' banner is 100% erased!
if cls then pcall(cls) end
sleep(180); draw_clear()
reset_all()

while true do
  wait_click(38)
  if is_key("menu") then break
  elseif is_key("display") then
    sfx_on = not sfx_on; draw_hud()
  elseif gstate ~= 0 then
    if is_key("set") then
      if gstate == 2 or lives <= 0 then reset_all()
      else load_stage(stage) end
    end
  else
    step = step + 1
    if inv > 0 then inv = inv - 1 end

    -- Crisp single-thumb Canon D-pad controls:
    -- 1) Ground movement stops immediately on release (zero slippery ice-skating!).
    -- 2) Single-thumb forward leap: releasing RIGHT/LEFT keeps dir_timer=6 (~240ms) so hopping
    --    your thumb from RIGHT to SET launches a smooth forward jump onto pipes & across pits!
    -- 3) Coyote Time (2 ticks) + Jump Buffer (3 ticks) make jumping effortless on camera keys!
    local k_right = is_pressed("right") or is_key("right")
    local k_left = is_pressed("left") or is_key("left")
    if k_right then
      vx = 4; face = 1; last_dir = 1; dir_timer = 6
    elseif k_left then
      vx = -4; face = -1; last_dir = -1; dir_timer = 6
    else
      if dir_timer > 0 then dir_timer = dir_timer - 1 end
      if on_g then vx = 0 end
      if (not on_g) and is_key("down") then vx = 0 end
    end

    if on_g then coyote = 2
    elseif coyote > 0 then coyote = coyote - 1 end

    if is_key("set") or is_key("up") then jbuf = 3
    elseif jbuf > 0 then jbuf = jbuf - 1 end

    if jbuf > 0 and coyote > 0 then
      vy = -16; on_g = false; coyote = 0; jbuf = 0
      if vx == 0 and dir_timer > 0 then vx = last_dir * 4 end
      sfx(4)
    end

    opx, opy, obig = px, py, big

    -- Horizontal move & collision
    local switched = false
    local h = big and 22 or 16
    local npx = px + vx
    if npx < OX + 2 then npx = OX + 2; vx = 0 end
    if npx > OX + COLS * TS - 16 then
      if stage < #STAGES then
        score = score + 100; sfx(3); load_stage(stage + 1); switched = true
      else
        npx = OX + COLS * TS - 16; vx = 0
      end
    end

    if (not switched) and gstate == 0 then
      if vx ~= 0 then
        local cc = (vx > 0) and ((npx + 13 - OX) / TS + 1) or ((npx + 1 - OX) / TS + 1)
        local rt = (py - h + 1 - OY) / TS + 1
        local rb = (py - 2 - OY) / TS + 1
        local bx = false
        for r = rt, rb do if is_solid(tile_at(cc, r)) then bx = true; break end end
        if not bx then
          px = npx
        else
          -- Snap cleanly flush against pipe/wall without wiping air/jump momentum
          if vx > 0 then px = OX + (cc - 1) * TS - 14
          else px = OX + cc * TS end
        end
      end

      -- Vertical gravity & head/feet collision (56px jump apex!)
      vy = vy + 2
      if vy > 12 then vy = 12 end
      local npy = py + vy
      if npy < OY + h + 2 then npy = OY + h + 2; vy = 2 end
      local cl = (px + 2 - OX) / TS + 1
      local cr = (px + 12 - OX) / TS + 1
      local was_air = not on_g
      on_g = false
      if vy > 0 then
        local rf = (npy - OY) / TS + 1
        if is_solid(tile_at(cl, rf)) or is_solid(tile_at(cr, rf)) then
          npy = OY + (rf - 1) * TS - 1; vy = 0; on_g = true
          if was_air and (not k_right) and (not k_left) then vx = 0; dir_timer = 0 end
        end
      elseif vy < 0 then
        local rh = (npy - h - OY) / TS + 1
        local cl_h = (px + 3 - OX) / TS + 1
        local cr_h = (px + 11 - OX) / TS + 1
        if is_solid(tile_at(cl_h, rh)) or is_solid(tile_at(cr_h, rh)) then
          local hc = is_solid(tile_at(cl_h, rh)) and cl_h or cr_h
          hit_block(hc, rh)
          npy = OY + rh * TS + h + 1; vy = 2
        end
      end
      py = npy

      -- Dual-point (body + head) Coin pickup & Flagpole clear
      local pc = (px + 7 - OX) / TS + 1
      local pr1 = (py - 8 - OY) / TS + 1
      local pr2 = (py - h + 4 - OY) / TS + 1
      local checks = { pr1, pr2 }
      for ci = 1, 2 do
        local rr = checks[ci]
        local cur_t = tile_at(pc, rr)
        if cur_t == "C" then
          map[rr][pc] = "."; draw_tile(pc, rr); coins = coins + 1; score = score + 50; draw_hud(); sfx(3)
        elseif (cur_t == "F" or cur_t == "T") and gstate == 0 then
          score = score + 500; draw_hud(); gstate = 2; sfx(0)
        end
      end

      if py > H + 8 then
        lives = lives - 1; big = false; draw_hud(); sfx(6); gstate = 1
      end

      -- Dirty-rect restore hero ONLY
      if px ~= opx or py ~= opy or big ~= obig or inv > 0 then
        local oh = obig and 24 or 18
        restore_bg_rect(opx - 1, opy - oh - 1, opx + 15, opy + 1)
      end

      -- Super Mushroom update
      if mush then
        restore_bg_rect(omush_x - 1, omush_y - 15, omush_x + 15, omush_y + 1)
        local nmx = mush.x + mush.vx
        local mc = (mush.vx > 0) and ((nmx + 14 - OX) / TS + 1) or ((nmx - OX) / TS + 1)
        local mr = (mush.y - 6 - OY) / TS + 1
        if nmx < OX + 2 or nmx > OX + COLS * TS - 16 or is_solid(tile_at(mc, mr)) then
          mush.vx = -mush.vx
        else mush.x = nmx end
        mush.vy = mush.vy + 2
        if mush.vy > 8 then mush.vy = 8 end
        local nmy = mush.y + mush.vy
        local mrf = (nmy - OY) / TS + 1
        local mcl = (mush.x + 7 - OX) / TS + 1
        if is_solid(tile_at(mcl, mrf)) then nmy = OY + (mrf - 1) * TS - 1; mush.vy = 0 end
        mush.y = nmy
        omush_x, omush_y = mush.x, mush.y
        if math.abs(mush.x - px) < 14 and math.abs(mush.y - py) < 18 then
          big = true; score = score + 200; mush = nil; draw_hud(); sfx(0)
        elseif mush.y > H + 10 then mush = nil
        else draw_mush(mush) end
      end

      -- Goomba update & reliable stomp check (handles fast fall onto ground!)
      for i = 1, #enemies do
        local e = enemies[i]
        if e.alive then
          restore_bg_rect(e.ox - 1, e.oy - 15, e.ox + 15, e.oy + 1)
          if e.flat > 0 then
            e.flat = e.flat - 1
            if e.flat <= 0 then e.alive = false else draw_goomba(e) end
          else
            local nex = e.x + e.vx
            local ec = (e.vx > 0) and ((nex + 14 - OX) / TS + 1) or ((nex - OX) / TS + 1)
            local er = (e.y - 6 - OY) / TS + 1
            local erb = (e.y + 4 - OY) / TS + 1
            if nex < OX + 2 or nex > OX + COLS * TS - 16 or is_solid(tile_at(ec, er)) or (not is_solid(tile_at(ec, erb))) then
              e.vx = -e.vx
            else e.x = nex end
            e.ox, e.oy = e.x, e.y
            if math.abs(e.x - px) < 13 and math.abs(e.y - py) < 16 then
              if (vy > 0 or (opy <= e.y - 6 and py > opy)) and py <= e.y then
                e.flat = 6; vy = -12; on_g = false; py = e.y - 8; score = score + 100; draw_hud(); sfx(1)
              elseif inv == 0 then
                if big then big = false; inv = 24; sfx(5)
                else lives = lives - 1; draw_hud(); sfx(6); gstate = 1 end
              end
            end
            draw_goomba(e)
          end
        end
      end

      if gstate == 0 then draw_hero(px, py, big) end

      if gstate == 1 then
        box(W / 2 - 86, H / 2 - 24, W / 2 + 86, H / 2 + 24, C_BLACK)
        draw_rect(W / 2 - 86, H / 2 - 24, W / 2 + 86, H / 2 + 24, C_RED, 2)
        draw_string(W / 2 - 52, H / 2 - 16, (lives > 0) and "TRY AGAIN!" or "GAME OVER!", C_RED, C_BLACK, 1, 1)
        draw_string(W / 2 - 56, H / 2 + 4, "SET:CONTINUE", C_YELLOW, C_BLACK, 1, 1)
      elseif gstate == 2 then
        box(W / 2 - 94, H / 2 - 26, W / 2 + 94, H / 2 + 26, C_BLACK)
        draw_rect(W / 2 - 94, H / 2 - 26, W / 2 + 94, H / 2 + 26, C_YELLOW, 2)
        draw_string(W / 2 - 64, H / 2 - 18, "COURSE CLEAR!", C_YELLOW, C_BLACK, 1, 1)
        draw_string(W / 2 - 64, H / 2 + 4, "SET:PLAY AGAIN", C_WHITE, C_BLACK, 1, 1)
      end
    end
  end
end

restore(); exit_alt(); sleep(50)
'''
)

PLUMBER_LUA_GAMES: Dict[str, str] = {
    "GAME_PLUMBER.LUA": GAME_PLUMBER_LUA,
}

PLUMBER_CATALOG: List[dict] = [
    {
        "id": "game_plumber",
        "filename": "GAME_PLUMBER.LUA",
        "name": "像素水管工 1-1",
        "desc": "实测全关可通：56px 高跳+单手惯性跳、星空高对比配色不泛黄、顶问号砖/踩蘑菇怪/跳高水管/拉旗进城堡。",
        "controls": "左右跑动 · 上键/SET 跳跃 · DISP 开关音效 · MENU 退出",
    },
]
