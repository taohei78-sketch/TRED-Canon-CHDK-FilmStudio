"""
Modular mini-game library for Canon CHDK cameras (auto-adapts to 480x240, 360x240, and larger screens).
Includes 4 downloadable pure-Lua games (2048, Snake, Breakout, Flappy Bird) that users can
individually install/remove onto CHDK/SCRIPTS/, plus detection of CHDK's 7 built-in C games.
All scripts are 100% pure ASCII, integer-only Lua 5.1, zero Native Calls, clean restore().
"""
from __future__ import annotations

from typing import Dict, List

from .game_doom import DOOM_CATALOG, DOOM_LUA_GAMES
from .game_plumber import PLUMBER_CATALOG, PLUMBER_LUA_GAMES
from .games_arcade import _VP_HDR, ARCADE_GAMES_CATALOG, ARCADE_LUA_GAMES
from .games_pack3_action import PACK3_ACTION_CATALOG, PACK3_ACTION_LUA_GAMES
from .games_pack3_board import PACK3_BOARD_CATALOG, PACK3_BOARD_LUA_GAMES
from .games_puzzle import PUZZLE_GAMES_CATALOG, PUZZLE_LUA_GAMES

BUILT_IN_CHDK_GAMES_META: List[dict] = [
    {"id": "flt_tetris", "module": "tetris.flt", "name": "俄罗斯方块", "desc": "CHDK 官方内置 C 语言模块，流畅不掉帧"},
    {"id": "flt_snake", "module": "snake.flt", "name": "原厂贪吃蛇", "desc": "CHDK 内置贪吃蛇"},
    {"id": "flt_sokoban", "module": "sokoban.flt", "name": "推箱子", "desc": "经典关卡益智推箱子"},
    {"id": "flt_sudoku", "module": "sudoku.flt", "name": "数独", "desc": "内置多难度数独棋盘"},
    {"id": "flt_reversi", "module": "reversi.flt", "name": "黑白棋", "desc": "人机对战奥赛罗棋"},
    {"id": "flt_4wins", "module": "4wins.flt", "name": "四子棋", "desc": "重力落子四子连珠"},
    {"id": "flt_mastmind", "module": "mastmind.flt", "name": "猜密码", "desc": "经典颜色组合逻辑推理"},
]

BUILT_IN_CHDK_GAMES_CN: List[str] = [
    f"{g['name']} ({g['module']})" for g in BUILT_IN_CHDK_GAMES_META
]

GAME_2048_LUA = (
    "--[[\n@title ARCADE 2048\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''-- Safe 2048 puzzle for Canon CHDK LCD (360x240, 480x240, DIGIC 6+)
-- Controls: UP/DOWN/LEFT/RIGHT=Move, SET=Restart, MENU=Exit

math.randomseed(get_tick_count())

local TILE_COL = {
    [0]    = C_GREY_DARK,
    [2]    = C_GREY_LIGHT,
    [4]    = C_YELLOW_LIGHT,
    [8]    = C_YELLOW,
    [16]   = C_RED,
    [32]   = C_MAGENTA,
    [64]   = C_BLUE,
    [128]  = C_GREEN,
    [256]  = C_YELLOW_DARK,
    [512]  = C_RED,
    [1024] = C_MAGENTA,
    [2048] = C_WHITE,
}

local grid = {}
local score = 0

local function spawn()
    local empty = {}
    for r = 1, 4 do
        for c = 1, 4 do
            if grid[r][c] == 0 then
                empty[#empty + 1] = { r, c }
            end
        end
    end
    if #empty == 0 then return false end
    local pick = empty[math.random(1, #empty)]
    grid[pick[1]][pick[2]] = (math.random(1, 10) == 1) and 4 or 2
    return true
end

local function reset_game()
    score = 0
    for r = 1, 4 do
        grid[r] = { 0, 0, 0, 0 }
    end
    spawn()
    spawn()
end

local function slide_line(line)
    local comp = {}
    for i = 1, 4 do
        if line[i] ~= 0 then comp[#comp + 1] = line[i] end
    end
    local out = {}
    local i = 1
    while i <= #comp do
        if i < #comp and comp[i] == comp[i + 1] then
            local v = comp[i] * 2
            out[#out + 1] = v
            score = score + v
            i = i + 2
        else
            out[#out + 1] = comp[i]
            i = i + 1
        end
    end
    while #out < 4 do out[#out + 1] = 0 end
    local changed = false
    for k = 1, 4 do
        if out[k] ~= line[k] then changed = true end
    end
    return out, changed
end

local function move_dir(dir)
    local any = false
    if dir == "left" or dir == "right" then
        for r = 1, 4 do
            local line = {}
            for c = 1, 4 do
                line[c] = (dir == "left") and grid[r][c] or grid[r][5 - c]
            end
            local res, ch = slide_line(line)
            if ch then any = true end
            for c = 1, 4 do
                if dir == "left" then grid[r][c] = res[c] else grid[r][5 - c] = res[c] end
            end
        end
    else
        for c = 1, 4 do
            local line = {}
            for r = 1, 4 do
                line[r] = (dir == "up") and grid[r][c] or grid[5 - r][c]
            end
            local res, ch = slide_line(line)
            if ch then any = true end
            for r = 1, 4 do
                if dir == "up" then grid[r][c] = res[r] else grid[5 - r][c] = res[r] end
            end
        end
    end
    if any then spawn() end
    return any
end

local function draw_board()
    local cell = 46
    local gap = 4
    local bw = cell * 4 + gap * 5
    local ox = (W >= 420) and 28 or 16
    local oy = (H - bw) / 2
    box(ox, oy, ox + bw, oy + bw, C_GREY)
    for r = 1, 4 do
        for c = 1, 4 do
            local v = grid[r][c]
            local col = TILE_COL[v] or C_YELLOW
            local x1 = ox + gap + (c - 1) * (cell + gap)
            local y1 = oy + gap + (r - 1) * (cell + gap)
            box(x1, y1, x1 + cell - 1, y1 + cell - 1, col)
            if v > 0 then
                local s = tostring(v)
                local tc = (v <= 8 or v == 2048) and C_BLACK or C_WHITE
                draw_string(x1 + (cell - #s * 8) / 2, y1 + 15, s, tc, col, 1, 1)
            end
        end
    end
    local sx = ox + bw + 18
    box(sx, 28, W - 12, H - 20, C_BLACK)
    draw_string(sx, 34, "2048", C_YELLOW, C_BLACK, 2, 2)
    draw_string(sx, 78, "SCORE:", C_GREY_LIGHT, C_BLACK, 1, 1)
    draw_string(sx, 98, tostring(score), C_WHITE, C_BLACK, 2, 2)
    draw_string(sx, 148, "DIR : MOVE", C_GREY_LIGHT, C_BLACK, 1, 1)
    draw_string(sx, 168, "SET : NEW", C_YELLOW, C_BLACK, 1, 1)
    draw_string(sx, 188, "MENU: EXIT", C_GREY_LIGHT, C_BLACK, 1, 1)
end

set_exit_key("no_key")
set_console_autoredraw(-1)
set_draw_title_line(0)
sleep(60)
box(0, 0, W - 1, H - 1, C_BLACK)
reset_game()
draw_board()

while true do
    wait_click(0)
    if is_key("left") then
        if move_dir("left") then draw_board() end
    elseif is_key("right") then
        if move_dir("right") then draw_board() end
    elseif is_key("up") then
        if move_dir("up") then draw_board() end
    elseif is_key("down") then
        if move_dir("down") then draw_board() end
    elseif is_key("set") then
        reset_game()
        draw_board()
    elseif is_key("menu") then
        break
    end
end

restore()
exit_alt()
sleep(50)
'''
)

GAME_SNAKE_LUA = (
    "--[[\n@title ARCADE SNAKE\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''-- Retro Pixel Snake for Canon CHDK LCD (360x240, 480x240, DIGIC 6+)
-- Controls: UP/DOWN/LEFT/RIGHT=Steer, SET=Restart, MENU=Exit

math.randomseed(get_tick_count())

local CELL = 10
local COLS = (W >= 420) and 32 or 22
local ROWS = 18
local OX = 14
local OY = 34

local snake, dx, dy, fx, fy, score, dead

local function place_food()
    fx = math.random(1, COLS)
    fy = math.random(1, ROWS)
end

local function draw_cell(gx, gy, col)
    local x1 = OX + (gx - 1) * CELL + 1
    local y1 = OY + (gy - 1) * CELL + 1
    box(x1, y1, x1 + CELL - 2, y1 + CELL - 2, col)
end

local function paint_arena()
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_string(14, 10, "PIXEL SNAKE", C_GREEN_LIGHT, C_BLACK, 1, 1)
    draw_string(W - 134, 10, "SCORE: 0", C_YELLOW, C_BLACK, 1, 1)
    draw_rect(OX - 1, OY - 1, OX + COLS * CELL, OY + ROWS * CELL, C_GREY, 1)
    local sx = OX + COLS * CELL + 14
    if sx + 88 < W then
        draw_string(sx, 48, "DIR:TURN", C_WHITE, C_BLACK, 1, 1)
        draw_string(sx, 72, "SET:NEW", C_YELLOW, C_BLACK, 1, 1)
        draw_string(sx, 96, "MENU:OUT", C_GREY, C_BLACK, 1, 1)
    end
end

local function reset_snake()
    snake = { { 10, 9 }, { 9, 9 }, { 8, 9 } }
    dx, dy = 1, 0
    score = 0
    dead = false
    place_food()
    paint_arena()
    for i = 1, #snake do
        draw_cell(snake[i][1], snake[i][2], (i == 1) and C_GREEN_LIGHT or C_GREEN)
    end
    draw_cell(fx, fy, C_RED)
end

set_exit_key("no_key")
set_console_autoredraw(-1)
set_draw_title_line(0)
sleep(60)
reset_snake()

while true do
    wait_click(130)
    if is_key("menu") then
        break
    elseif is_key("set") then
        reset_snake()
    elseif is_key("up") and dy ~= 1 then
        dx, dy = 0, -1
    elseif is_key("down") and dy ~= -1 then
        dx, dy = 0, 1
    elseif is_key("left") and dx ~= 1 then
        dx, dy = -1, 0
    elseif is_key("right") and dx ~= -1 then
        dx, dy = 1, 0
    end

    if not dead then
        local nx = snake[1][1] + dx
        local ny = snake[1][2] + dy
        if nx < 1 or nx > COLS or ny < 1 or ny > ROWS then
            dead = true
        else
            for i = 1, #snake do
                if snake[i][1] == nx and snake[i][2] == ny then
                    dead = true
                    break
                end
            end
        end

        if dead then
            draw_string(OX + 20, OY + 70, "GAME OVER! SET=RETRY", C_RED, C_BLACK, 1, 1)
        else
            draw_cell(snake[1][1], snake[1][2], C_GREEN)
            table.insert(snake, 1, { nx, ny })
            draw_cell(nx, ny, C_GREEN_LIGHT)
            if nx == fx and ny == fy then
                score = score + 10
                draw_string(W - 134, 10, "SCORE: " .. tostring(score) .. "  ", C_YELLOW, C_BLACK, 1, 1)
                place_food()
                draw_cell(fx, fy, C_RED)
            else
                local tail = table.remove(snake)
                draw_cell(tail[1], tail[2], C_BLACK)
            end
        end
    end
end

restore()
exit_alt()
sleep(50)
'''
)

GAME_BREAKOUT_LUA = (
    "--[[\n@title ARCADE BREAKOUT\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''-- Retro Brick Breakout for Canon CHDK LCD (360x240, 480x240, DIGIC 6+)
-- Controls: LEFT/RIGHT=Paddle, SET=Restart, MENU=Exit

local AX1, AY1 = 12, 28
local AX2, AY2 = W - 12, H - 10
local PW, PH = 54, 7
local PY = AY2 - 14
local COLS = (W >= 420) and 10 or 8
local ROWS = 4
local BW = (AX2 - AX1 - 12) / COLS
local BH = 12
local ROW_COLS = { C_RED, C_YELLOW, C_GREEN, C_BLUE }

local px, bx, by, vx, vy, bricks, score, dead

local function reset_game()
    px = (AX1 + AX2 - PW) / 2
    bx = (AX1 + AX2) / 2
    by = PY - 12
    vx = 4
    vy = -4
    score = 0
    dead = false
    bricks = {}
    box(0, 0, W - 1, H - 1, C_BLACK)
    draw_string(12, 6, "BREAKOUT", C_YELLOW, C_BLACK, 1, 1)
    draw_string(W - 196, 6, "SET:NEW MENU:OUT", C_GREY, C_BLACK, 1, 1)
    draw_rect(AX1 - 1, AY1 - 1, AX2 + 1, AY2 + 1, C_GREY, 1)
    for r = 1, ROWS do
        bricks[r] = {}
        for c = 1, COLS do
            bricks[r][c] = 1
            local x1 = AX1 + 6 + (c - 1) * BW
            local y1 = AY1 + 8 + (r - 1) * (BH + 4)
            box(x1, y1, x1 + BW - 4, y1 + BH - 1, ROW_COLS[r])
        end
    end
    box(px, PY, px + PW, PY + PH, C_WHITE)
    box(bx - 3, by - 3, bx + 3, by + 3, C_YELLOW)
end

set_exit_key("no_key")
set_console_autoredraw(-1)
set_draw_title_line(0)
sleep(60)
reset_game()

while true do
    wait_click(45)
    if is_key("menu") then
        break
    elseif is_key("set") then
        reset_game()
    end

    if not dead then
        local npx = px
        if is_pressed("left") or is_key("left") then npx = px - 14 end
        if is_pressed("right") or is_key("right") then npx = px + 14 end
        if npx < AX1 + 2 then npx = AX1 + 2 end
        if npx + PW > AX2 - 2 then npx = AX2 - 2 - PW end
        if npx ~= px then
            box(px, PY, px + PW, PY + PH, C_BLACK)
            px = npx
            box(px, PY, px + PW, PY + PH, C_WHITE)
        end

        box(bx - 3, by - 3, bx + 3, by + 3, C_BLACK)
        bx = bx + vx
        by = by + vy
        if bx <= AX1 + 4 then bx = AX1 + 4; vx = -vx end
        if bx >= AX2 - 4 then bx = AX2 - 4; vx = -vx end
        if by <= AY1 + 4 then by = AY1 + 4; vy = -vy end

        if vy > 0 and by >= PY - 4 and by <= PY + 4 and bx >= px - 3 and bx <= px + PW + 3 then
            vy = -vy
            by = PY - 5
        end

        for r = 1, ROWS do
            for c = 1, COLS do
                if bricks[r][c] == 1 then
                    local x1 = AX1 + 6 + (c - 1) * BW
                    local y1 = AY1 + 8 + (r - 1) * (BH + 4)
                    if bx >= x1 - 3 and bx <= x1 + BW - 1 and by >= y1 - 3 and by <= y1 + BH + 2 then
                        bricks[r][c] = 0
                        box(x1, y1, x1 + BW - 4, y1 + BH - 1, C_BLACK)
                        vy = -vy
                        score = score + 10
                        draw_string(106, 6, "S:" .. tostring(score) .. "  ", C_WHITE, C_BLACK, 1, 1)
                    end
                end
            end
        end

        if by >= AY2 - 3 then
            dead = true
            draw_string((W - 144) / 2, H / 2, "GAME OVER  SET=NEW", C_RED, C_BLACK, 1, 1)
        else
            box(bx - 3, by - 3, bx + 3, by + 3, C_YELLOW)
        end
    end
end

restore()
exit_alt()
sleep(50)
'''
)

GAME_FLAPPY_LUA = (
    "--[[\n@title PIXEL FLAPPY\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''-- Flappy Pixel Bird for Canon CHDK LCD (360x240, 480x240, DIGIC 6+, starry dark canvas)
-- Controls: UP or SET=Flap, MENU=Exit

math.randomseed(get_tick_count())

local BX = 72
local GAP = 68
local PW = 26
local by, vy, px, gy, score, dead

local function reset_game()
    by = H / 2
    vy = 0
    px = W - 20
    gy = math.random(50, H - 90)
    score = 0
    dead = false
    box(0, 0, W - 1, H - 1, C_BLACK)
    for k = 1, 18 do
        draw_pixel(math.random(6, W - 6), math.random(26, H - 12), (k % 3 == 0) and C_YELLOW or C_GREY_DARK)
    end
    draw_line(0, 22, W - 1, 22, C_GREY_DARK)
    draw_string(10, 4, "FLAPPY UP/SET:FLY", C_WHITE, C_BLACK, 1, 1)
    draw_string(W - 116, 4, "PT:0  ", C_YELLOW, C_BLACK, 1, 1)
end

set_exit_key("no_key")
set_console_autoredraw(-1)
set_draw_title_line(0)
sleep(60)
reset_game()

while true do
    wait_click(65)
    if is_key("menu") then
        break
    elseif dead and is_key("set") then
        reset_game()
    elseif (not dead) and (is_key("up") or is_key("set")) then
        vy = -10
    end

    if not dead then
        -- Erase previous bird and pipe
        box(BX - 6, by - 6, BX + 6, by + 6, C_BLACK)
        box(px, 24, px + PW, gy, C_BLACK)
        box(px, gy + GAP, px + PW, H - 6, C_BLACK)

        vy = vy + 2
        if vy > 9 then vy = 9 end
        by = by + vy
        px = px - 7
        if px + PW < 4 then
            px = W - 10
            gy = math.random(44, H - GAP - 28)
            score = score + 1
            draw_string(W - 116, 4, "PT:" .. tostring(score) .. "  ", C_YELLOW, C_BLACK, 1, 1)
        end

        -- Draw new pipe and bird (high-contrast border for REC & PLAY palettes)
        box(px, 24, px + PW, gy, C_GREEN)
        draw_rect(px, 24, px + PW, gy, C_BLACK, 1)
        box(px, gy + GAP, px + PW, H - 6, C_GREEN)
        draw_rect(px, gy + GAP, px + PW, H - 6, C_BLACK, 1)
        box(BX - 5, by - 5, BX + 5, by + 5, C_YELLOW)
        draw_pixel(BX + 2, by - 2, C_RED)

        -- Collision check
        local hit_pipe = (BX + 5 >= px and BX - 5 <= px + PW) and (by - 5 <= gy or by + 5 >= gy + GAP)
        if by < 28 or by > H - 12 or hit_pipe then
            dead = true
            draw_string((W - 152) / 2, H / 2 - 8, "CRASH! SET=RETRY", C_RED, C_BLACK, 1, 1)
        end
    end
end

restore()
exit_alt()
sleep(50)
'''
)

EXTRA_LUA_GAMES: Dict[str, str] = {
    **DOOM_LUA_GAMES,
    **PLUMBER_LUA_GAMES,
    "GAME_2048.LUA": GAME_2048_LUA,
    "GAME_SNAKE.LUA": GAME_SNAKE_LUA,
    "GAME_BREAKOUT.LUA": GAME_BREAKOUT_LUA,
    "GAME_FLAPPY.LUA": GAME_FLAPPY_LUA,
    **ARCADE_LUA_GAMES,
    **PUZZLE_LUA_GAMES,
    **PACK3_ACTION_LUA_GAMES,
    **PACK3_BOARD_LUA_GAMES,
}

LUA_GAMES_CATALOG: List[dict] = [
    *DOOM_CATALOG,
    *PLUMBER_CATALOG,
    {
        "id": "game_2048",
        "filename": "GAME_2048.LUA",
        "name": "2048 数字方块",
        "desc": "方向键合并数字方块，适配 4:3 与 16:9 屏。",
        "controls": "方向键移动 · SET 重开 · MENU 退出",
    },
    {
        "id": "game_snake",
        "filename": "GAME_SNAKE.LUA",
        "name": "像素贪吃蛇",
        "desc": "高对比度像素网格贪吃蛇，自动适配屏幕宽度。",
        "controls": "方向键转向 · SET 重开 · MENU 退出",
    },
    {
        "id": "game_breakout",
        "filename": "GAME_BREAKOUT.LUA",
        "name": "复古打砖块",
        "desc": "左右键控制挡板击碎四层彩色砖块。",
        "controls": "左右键移动挡板 · SET 重开 · MENU 退出",
    },
    {
        "id": "game_flappy",
        "filename": "GAME_FLAPPY.LUA",
        "name": "像素飞鸟",
        "desc": "单键控制像素小鸟穿越管道障碍。",
        "controls": "上键/SET 飞行 · MENU 退出",
    },
    *ARCADE_GAMES_CATALOG,
    *PUZZLE_GAMES_CATALOG,
    *PACK3_ACTION_CATALOG,
    *PACK3_BOARD_CATALOG,
]

LUA_GAMES_BY_ID: Dict[str, dict] = {g["id"]: g for g in LUA_GAMES_CATALOG}
