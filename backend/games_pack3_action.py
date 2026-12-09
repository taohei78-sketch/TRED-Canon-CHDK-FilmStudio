"""
5 brand-new polished CHDK Arcade Action Mini-Games (Pack 3):
  1. GAME_FROGGER.LUA  - Pixel Frogger (river logs + highway traffic + safe banks)
  2. GAME_PACMAN.LUA   - Chomp Maze (neon maze + golden pellets + power pills + 2 ghosts)
  3. GAME_TANK.LUA     - Battle Tank 1990 (brick walls, steel blocks, eagle base, enemy tanks)
  4. GAME_STACKER.LUA  - Neon Tower Stacker (rainbow moving slabs + slice overhang)
  5. GAME_DODGE.LUA    - Meteor Dodge (starfield, 2D starfighter, flaming meteors, gold stars)
100% pure ASCII, integer-only Lua 5.1, DIGIC 6+ centered viewport, zero flicker, clean restore().
"""
from __future__ import annotations

from typing import Dict, List

from .games_arcade import _VP_HDR

# ------------------------------------------------------------------------------
# 11. PIXEL FROGGER (River logs + 3-lane highway + safe banks + lily goals)
# ------------------------------------------------------------------------------
GAME_FROGGER_LUA = (
    "--[[\n@title PIXEL FROGGER\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local RH_SZ=22
local OY=22
-- Rows 1=Goal, 2..4=River(logs), 5=Safe median, 6..8=Road(cars), 9=Start bank
local ROWS=9
local fx,fy,lives,score,lvl,dead
local lanes

local function row_y(r) return OY+(r-1)*RH_SZ end

local function draw_row_bg(r)
  local y1=row_y(r)
  local y2=y1+RH_SZ-1
  if r==1 then
    box(0,y1,W-1,y2,C_BLACK)
    for g=1,4 do
      local gx=(W*g)/5
      draw_ellipse_filled(gx,y1+11,14,8,C_GREEN)
      draw_ellipse_filled(gx,y1+11,9,5,C_GREEN_LIGHT)
    end
  elseif r>=2 and r<=4 then
    box(0,y1,W-1,y2,C_BLACK)
    for wx=6+(r*11)%18,W-14,34 do draw_line(wx,y1+10,wx+10,y1+10,C_GREY_DARK) end
  elseif r==5 or r==9 then
    box(0,y1,W-1,y2,C_GREEN_DARK)
    draw_line(0,y1,W-1,y1,C_GREEN)
    draw_line(0,y2,W-1,y2,C_BLACK)
  else
    box(0,y1,W-1,y2,C_GREY_DARK)
    if r>6 then
      for dx=8,W-12,28 do box(dx,y1,dx+12,y1+1,C_YELLOW) end
    end
  end
end

local function draw_frog(x,r)
  local y=row_y(r)+11
  box(x-7,y-6,x+7,y+6,C_GREEN_LIGHT)
  box(x-9,y-4,x-7,y+4,C_GREEN)
  box(x+7,y-4,x+9,y+4,C_GREEN)
  box(x-5,y-7,x-2,y-4,C_WHITE); draw_pixel(x-4,y-6,C_BLACK)
  box(x+2,y-7,x+5,y-4,C_WHITE); draw_pixel(x+3,y-6,C_BLACK)
end

local function draw_lane(r)
  draw_row_bg(r)
  local L=lanes[r]
  if not L then return end
  local y1=row_y(r)+3
  local y2=y1+15
  for i=1,#L.objs do
    local o=L.objs[i]
    local x1,x2=o.x,o.x+L.w
    if x2>=0 and x1<W then
      local cx1=(x1<0) and 0 or x1
      local cx2=(x2>=W) and (W-1) or x2
      if L.kind==1 then
        -- Wooden river log
        box(cx1,y1,cx2,y2,C_YELLOW_DARK)
        draw_line(cx1,y1+2,cx2,y1+2,C_YELLOW)
        draw_line(cx1,y2-1,cx2,y2-1,C_BLACK)
      else
        -- Colorful highway car
        box(cx1,y1,cx2,y2,L.col)
        if cx2-cx1>10 then
          box(cx1+4,y1+3,cx2-4,y2-3,C_WHITE)
          box(cx1+2,y1-1,cx1+6,y1,C_BLACK)
          box(cx2-6,y1-1,cx2-2,y1,C_BLACK)
          box(cx1+2,y2+1,cx1+6,y2+2,C_BLACK)
          box(cx2-6,y2+1,cx2-2,y2+2,C_BLACK)
        end
      end
    end
  end
  if fy==r then draw_frog(fx,fy) end
end

local function draw_hud()
  box(0,0,W-1,21,C_BLACK)
  draw_string(10,3,"FROGGER",C_GREEN_LIGHT,C_BLACK,1,1)
  draw_string(W/2-40,3,"S:"..tostring(score).." L:"..tostring(lvl),C_YELLOW,C_BLACK,1,1)
  draw_string(W-104,3,"HP:"..tostring(lives).." MENU",C_RED_LIGHT,C_BLACK,1,1)
end

local function build_lanes()
  local s=lvl
  lanes={
    [2]={kind=1,w=66,spd=4+s,objs={{x=20},{x=180},{x=340}}},
    [3]={kind=1,w=54,spd=-(5+s),objs={{x=60},{x=210},{x=360}}},
    [4]={kind=1,w=72,spd=3+s,objs={{x=10},{x=190},{x=370}}},
    [6]={kind=2,w=34,spd=-(6+s),col=C_RED,objs={{x=40},{x=180},{x=320}}},
    [7]={kind=2,w=42,spd=5+s,col=C_YELLOW,objs={{x=90},{x=270}}},
    [8]={kind=2,w=30,spd=-(4+s),col=C_MAGENTA,objs={{x=30},{x=160},{x=290},{x=410}}},
  }
end

local function respawn()
  fx=W/2; fy=9
  for r=1,ROWS do draw_lane(r) end
  draw_frog(fx,fy)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  lives=3; score=0; lvl=1; dead=false
  build_lanes(); draw_hud(); respawn()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(65)
  if is_key("menu") then break
  elseif dead then
    if is_key("set") then reset() end
  else
    local ofy=fy
    if is_key("up") and fy>1 then fy=fy-1; score=score+5
    elseif is_key("down") and fy<ROWS then fy=fy+1
    elseif is_key("left") and fx>18 then fx=fx-22
    elseif is_key("right") and fx<W-18 then fx=fx+22 end
    if ofy~=fy then draw_lane(ofy) end

    -- Move logs & cars
    local killed=false
    for r,L in pairs(lanes) do
      local on_log=false
      for i=1,#L.objs do
        local o=L.objs[i]
        o.x=o.x+L.spd
        if L.spd>0 and o.x>W+10 then o.x=-L.w-10 end
        if L.spd<0 and o.x+L.w<-10 then o.x=W+10 end
        if fy==r then
          if L.kind==1 then
            if fx>=o.x-4 and fx<=o.x+L.w+4 then on_log=true end
          else
            if fx+7>=o.x and fx-7<=o.x+L.w then killed=true end
          end
        end
      end
      if fy==r and L.kind==1 then
        if on_log then
          fx=fx+L.spd
          if fx<8 or fx>W-8 then killed=true end
        else killed=true end
      end
      draw_lane(r)
    end
    if fy==5 or fy==9 then draw_row_bg(fy); draw_frog(fx,fy) end

    if fy==1 then
      score=score+100; lvl=lvl+1
      if lvl>5 then lvl=5 end
      build_lanes(); draw_hud(); respawn()
    elseif killed then
      lives=lives-1; draw_hud()
      if lives<=0 then
        dead=true
        box(W/2-82,H/2-22,W/2+82,H/2+22,C_BLACK)
        draw_rect(W/2-82,H/2-22,W/2+82,H/2+22,C_RED,2)
        draw_string(W/2-44,H/2-14,"GAME OVER",C_RED,C_BLACK,1,1)
        draw_string(W/2-48,H/2+4,"SET:RETRY",C_YELLOW,C_BLACK,1,1)
      else respawn() end
    else
      draw_hud()
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 12. CHOMP MAZE (Classic Pac-Man neon labyrinth + pellets + 2 chasing ghosts)
# ------------------------------------------------------------------------------
GAME_PACMAN_LUA = (
    "--[[\n@title CHOMP MAZE\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local MAP={
  "###############",
  "#o.....#.....o#",
  "#.###..#..###.#",
  "#.............#",
  "#.###.#.#.###.#",
  "#.....#.#.....#",
  "###.#.###.#.###",
  "#.....#.#.....#",
  "#.###.#.#.###.#",
  "#o...........o#",
  "###############",
}
local COLS,ROWS,CS=15,11,18
local OX=(W>=420) and 38 or 14
local OY=22
local grid,px,py,dx,dy,ghosts,score,dots,pow_t,lives,over,tick

local function draw_tile(c,r)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local v=grid[r][c]
  if v==1 then
    box(x1,y1,x1+CS-1,y1+CS-1,C_BLUE_DARK)
    draw_rect(x1+1,y1+1,x1+CS-2,y1+CS-2,C_BLUE_LIGHT,1)
  else
    box(x1,y1,x1+CS-1,y1+CS-1,C_BLACK)
    if v==2 then box(x1+8,y1+8,x1+10,y1+10,C_YELLOW_LIGHT)
    elseif v==3 then draw_ellipse_filled(x1+9,y1+9,4,4,C_RED_LIGHT) end
  end
end

local function draw_pac()
  local cx,cy=OX+(px-1)*CS+9,OY+(py-1)*CS+9
  draw_ellipse_filled(cx,cy,7,7,C_YELLOW)
  if tick%2==0 then
    if dx==1 then box(cx+1,cy-2,cx+7,cy+2,C_BLACK)
    elseif dx==-1 then box(cx-7,cy-2,cx-1,cy+2,C_BLACK)
    elseif dy==-1 then box(cx-2,cy-7,cx+2,cy-1,C_BLACK)
    else box(cx-2,cy+1,cx+2,cy+7,C_BLACK) end
  end
end

local function draw_ghost(g)
  local cx,cy=OX+(g.x-1)*CS+9,OY+(g.y-1)*CS+9
  local col=(pow_t>0) and C_BLUE_LIGHT or g.col
  draw_ellipse_filled(cx,cy-1,6,6,col)
  box(cx-6,cy-1,cx+6,cy+6,col)
  box(cx-4,cy-3,cx-1,cy,C_WHITE); draw_pixel(cx-3,cy-2,C_BLACK)
  box(cx+1,cy-3,cx+4,cy,C_WHITE); draw_pixel(cx+2,cy-2,C_BLACK)
end

local function draw_hud()
  local sx=OX+COLS*CS+14
  if sx+92<=W then
    box(sx,OY,W-6,H-12,C_BLACK)
    draw_string(sx,OY+4,"CHOMP!",C_YELLOW,C_BLACK,1,1)
    draw_string(sx,OY+32,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+50,tostring(score).."   ",C_WHITE,C_BLACK,1,1)
    draw_string(sx,OY+78,"LIVES:"..tostring(lives),C_RED_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+104,(pow_t>0) and "POWER!" or "NORMAL",(pow_t>0) and C_BLUE_LIGHT or C_GREY,C_BLACK,1,1)
    draw_string(sx,OY+142,"DIR:MOVE",C_GREY,C_BLACK,1,1)
    draw_string(sx,OY+160,"MENU:OUT",C_GREY,C_BLACK,1,1)
  else
    draw_string(14,4,"S:"..tostring(score).." HP:"..tostring(lives).." MENU:OUT  ",C_YELLOW,C_BLACK,1,1)
  end
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  grid={}; dots=0
  for r=1,ROWS do
    grid[r]={}
    for c=1,COLS do
      local ch=string.sub(MAP[r],c,c)
      if ch=="#" then grid[r][c]=1
      elseif ch=="." then grid[r][c]=2; dots=dots+1
      elseif ch=="o" then grid[r][c]=3; dots=dots+1
      else grid[r][c]=0 end
      draw_tile(c,r)
    end
  end
  px,py,dx,dy=8,8,1,0
  ghosts={{x=8,y=4,col=C_RED},{x=8,y=6,col=C_MAGENTA}}
  score=0;pow_t=0;lives=3;over=false;tick=0
  draw_pac(); for i=1,#ghosts do draw_ghost(ghosts[i]) end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(135)
  if is_key("menu") then break
  elseif over then
    if is_key("set") then reset() end
  else
    tick=tick+1
    local ndx,ndy=dx,dy
    if is_key("left") then ndx,ndy=-1,0
    elseif is_key("right") then ndx,ndy=1,0
    elseif is_key("up") then ndx,ndy=0,-1
    elseif is_key("down") then ndx,ndy=0,1 end
    if grid[py+ndy][px+ndx]~=1 then dx,dy=ndx,ndy end

    draw_tile(px,py)
    if grid[py+dy][px+dx]~=1 then px=px+dx; py=py+dy end
    if grid[py][px]==2 then grid[py][px]=0; score=score+10; dots=dots-1
    elseif grid[py][px]==3 then grid[py][px]=0; score=score+50; dots=dots-1; pow_t=28 end
    if pow_t>0 then pow_t=pow_t-1 end

    -- Move ghosts
    for i=1,#ghosts do
      local g=ghosts[i]
      draw_tile(g.x,g.y)
      if tick%2==0 or pow_t==0 then
        local dirs={{1,0},{-1,0},{0,1},{0,-1}}
        local opts={}
        for d=1,4 do
          local nx,ny=g.x+dirs[d][1],g.y+dirs[d][2]
          if grid[ny][nx]~=1 then opts[#opts+1]={nx,ny} end
        end
        if #opts>0 then
          local pick=opts[1]
          local best=9999
          for k=1,#opts do
            local dist=math.abs(opts[k][1]-px)+math.abs(opts[k][2]-py)
            if pow_t>0 then dist=-dist end
            if math.random(1,4)==1 then dist=dist-3 end
            if dist<best then best=dist; pick=opts[k] end
          end
          g.x,g.y=pick[1],pick[2]
        end
      end
      if g.x==px and g.y==py then
        if pow_t>0 then
          score=score+100; g.x=8; g.y=4
        else
          lives=lives-1; px=8; py=8
          if lives<=0 then over=true end
        end
      end
    end

    draw_pac()
    for i=1,#ghosts do draw_ghost(ghosts[i]) end
    draw_hud()
    if dots<=0 or over then
      over=true
      box(OX+40,OY+76,OX+COLS*CS-40,OY+120,C_BLACK)
      draw_rect(OX+40,OY+76,OX+COLS*CS-40,OY+120,C_YELLOW,2)
      draw_string(OX+76,OY+82,(dots<=0) and "YOU WIN!" or "GAME OVER",(dots<=0) and C_GREEN_LIGHT or C_RED,C_BLACK,1,1)
      draw_string(OX+72,OY+100,"SET:RETRY",C_WHITE,C_BLACK,1,1)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 13. BATTLE TANK 1990 (Brick walls, steel blocks, eagle base, enemy tanks)
# ------------------------------------------------------------------------------
GAME_TANK_LUA = (
    "--[[\n@title BATTLE TANK\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local COLS,ROWS,CS=13,10,20
local OX=(W>=420) and 32 or 12
local OY=22
local LMAP={
  ".............",
  ".#.#.#.#.#.#.",
  ".#.#..S..#.#.",
  ".....###.....",
  ".S..#...#..S.",
  "....#...#....",
  ".#.##...##.#.",
  ".#.........#.",
  ".....###.....",
  ".....#E#.....",
}
local m,px,py,pd,pb,enemies,score,over,tick

local function draw_cell(c,r)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local x2,y2=x1+CS-1,y1+CS-1
  local v=m[r][c]
  if v==1 then
    box(x1,y1,x2,y2,C_RED_DARK)
    draw_line(x1,y1+6,x2,y1+6,C_GREY)
    draw_line(x1,y1+13,x2,y1+13,C_GREY)
    draw_line(x1+9,y1,x1+9,y1+6,C_GREY)
    draw_line(x1+4,y1+6,x1+4,y1+13,C_GREY)
    draw_line(x1+14,y1+13,x1+14,y2,C_GREY)
  elseif v==2 then
    box(x1,y1,x2,y2,C_GREY_LIGHT)
    draw_rect(x1+3,y1+3,x2-3,y2-3,C_WHITE,1)
    draw_rect(x1,y1,x2,y2,C_GREY_DARK,1)
  elseif v==3 then
    box(x1,y1,x2,y2,C_BLACK)
    box(x1+4,y1+3,x2-4,y2-3,C_YELLOW)
    box(x1+7,y1+6,x2-7,y2-6,C_RED)
  else
    box(x1,y1,x2,y2,C_BLACK)
  end
end

local function draw_tank(c,r,d,body,turret)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local mx,my=x1+10,y1+10
  box(x1+2,y1+2,x1+17,y1+17,body)
  if d==1 or d==2 then
    box(x1+1,y1+2,x1+4,y1+17,C_GREY_DARK)
    box(x1+15,y1+2,x1+18,y1+17,C_GREY_DARK)
  else
    box(x1+2,y1+1,x1+17,y1+4,C_GREY_DARK)
    box(x1+2,y1+15,x1+17,y1+18,C_GREY_DARK)
  end
  box(mx-3,my-3,mx+3,my+3,turret)
  if d==1 then box(mx-1,y1,mx+1,my,C_WHITE)
  elseif d==2 then box(mx-1,my,mx+1,y1+19,C_WHITE)
  elseif d==3 then box(x1,my-1,mx,my+1,C_WHITE)
  else box(mx,my-1,x1+19,my+1,C_WHITE) end
end

local function dir_delta(d)
  if d==1 then return 0,-1 elseif d==2 then return 0,1 elseif d==3 then return -1,0 else return 1,0 end
end

local function draw_hud()
  local sx=OX+COLS*CS+14
  if sx+88<=W then
    box(sx,OY,W-6,H-12,C_BLACK)
    draw_string(sx,OY+4,"TANK 90",C_YELLOW,C_BLACK,1,1)
    draw_string(sx,OY+32,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+50,tostring(score).."   ",C_WHITE,C_BLACK,1,1)
    draw_string(sx,OY+82,"LEFT:"..tostring(#enemies),C_RED_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+124,"SET :FIRE",C_YELLOW,C_BLACK,1,1)
    draw_string(sx,OY+144,"MENU:OUT",C_GREY,C_BLACK,1,1)
  else
    draw_string(12,4,"TANK S:"..tostring(score).." E:"..tostring(#enemies).."  ",C_YELLOW,C_BLACK,1,1)
  end
end

local function spawn_enemies()
  enemies={
    {c=1,r=1,d=2,col=C_RED_LIGHT,b=nil},
    {c=7,r=1,d=2,col=C_BLUE_LIGHT,b=nil},
    {c=13,r=1,d=2,col=C_GREEN_LIGHT,b=nil},
  }
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(OX-2,OY-2,OX+COLS*CS+1,OY+ROWS*CS+1,C_GREY,2)
  m={}
  for r=1,ROWS do
    m[r]={}
    for c=1,COLS do
      local ch=string.sub(LMAP[r],c,c)
      m[r][c]=(ch=="#") and 1 or ((ch=="S") and 2 or ((ch=="E") and 3 or 0))
      draw_cell(c,r)
    end
  end
  px,py,pd=5,10,1; pb=nil; score=0; over=false; tick=0
  spawn_enemies()
  draw_tank(px,py,pd,C_YELLOW,C_YELLOW_DARK)
  for i=1,#enemies do draw_tank(enemies[i].c,enemies[i].r,enemies[i].d,enemies[i].col,C_GREY) end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(95)
  if is_key("menu") then break
  elseif over then
    if is_key("set") then reset() end
  else
    tick=tick+1
    local nd=0
    if is_key("up") then nd=1 elseif is_key("down") then nd=2
    elseif is_key("left") then nd=3 elseif is_key("right") then nd=4 end
    if nd>0 then
      draw_cell(px,py)
      pd=nd
      local dx,dy=dir_delta(pd)
      local nc,nr=px+dx,py+dy
      if nc>=1 and nc<=COLS and nr>=1 and nr<=ROWS and m[nr][nc]==0 then px,py=nc,nr end
    end
    if is_key("set") and pb==nil then
      local dx,dy=dir_delta(pd)
      pb={c=px,r=py,dx=dx,dy=dy}
    end

    -- Move player bullet
    if pb then
      draw_cell(pb.c,pb.r)
      pb.c=pb.c+pb.dx; pb.r=pb.r+pb.dy
      if pb.c<1 or pb.c>COLS or pb.r<1 or pb.r>ROWS then pb=nil
      elseif m[pb.r][pb.c]==1 then m[pb.r][pb.c]=0; draw_cell(pb.c,pb.r); pb=nil
      elseif m[pb.r][pb.c]==2 then pb=nil
      elseif m[pb.r][pb.c]==3 then m[pb.r][pb.c]=0; draw_cell(pb.c,pb.r); pb=nil; over=true
      else
        for i=#enemies,1,-1 do
          if enemies[i].c==pb.c and enemies[i].r==pb.r then
            draw_cell(pb.c,pb.r); table.remove(enemies,i); score=score+100; pb=nil; break
          end
        end
        if pb then box(OX+(pb.c-1)*CS+8,OY+(pb.r-1)*CS+8,OX+(pb.c-1)*CS+12,OY+(pb.r-1)*CS+12,C_WHITE) end
      end
    end

    -- Enemy movement & firing
    if #enemies==0 then spawn_enemies() end
    if tick%3==0 then
      for i=1,#enemies do
        local e=enemies[i]
        draw_cell(e.c,e.r)
        if math.random(1,3)==1 then e.d=math.random(1,4) end
        local dx,dy=dir_delta(e.d)
        local nc,nr=e.c+dx,e.r+dy
        if nc>=1 and nc<=COLS and nr>=1 and nr<=ROWS and m[nr][nc]==0 and not (nc==px and nr==py) then
          e.c,e.r=nc,nr
        else e.d=math.random(1,4) end
        if e.b==nil and math.random(1,3)==1 then
          local bx,by=dir_delta(e.d)
          e.b={c=e.c,r=e.r,dx=bx,dy=by}
        end
      end
    end
    for i=1,#enemies do
      local e=enemies[i]
      if e.b then
        draw_cell(e.b.c,e.b.r)
        e.b.c=e.b.c+e.b.dx; e.b.r=e.b.r+e.b.dy
        if e.b.c<1 or e.b.c>COLS or e.b.r<1 or e.b.r>ROWS then e.b=nil
        elseif m[e.b.r][e.b.c]==1 then m[e.b.r][e.b.c]=0; draw_cell(e.b.c,e.b.r); e.b=nil
        elseif m[e.b.r][e.b.c]==2 then e.b=nil
        elseif m[e.b.r][e.b.c]==3 or (e.b.c==px and e.b.r==py) then e.b=nil; over=true
        else box(OX+(e.b.c-1)*CS+8,OY+(e.b.r-1)*CS+8,OX+(e.b.c-1)*CS+12,OY+(e.b.r-1)*CS+12,C_RED) end
      end
      draw_tank(e.c,e.r,e.d,e.col,C_GREY)
    end
    draw_tank(px,py,pd,C_YELLOW,C_YELLOW_DARK)
    draw_hud()

    if over then
      box(OX+34,OY+76,OX+COLS*CS-34,OY+122,C_BLACK)
      draw_rect(OX+34,OY+76,OX+COLS*CS-34,OY+122,C_RED,2)
      draw_string(OX+76,OY+82,"BASE LOST!",C_RED,C_BLACK,1,1)
      draw_string(OX+72,OY+102,"SET:RETRY",C_YELLOW,C_BLACK,1,1)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 14. NEON TOWER STACKER (Moving rainbow slabs + precision slice drop)
# ------------------------------------------------------------------------------
GAME_STACKER_LUA = (
    "--[[\n@title NEON STACKER\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''local COLS={C_RED,C_RED_LIGHT,C_YELLOW,C_GREEN_LIGHT,C_BLUE_LIGHT,C_MAGENTA}
local AX1,AX2=(W>=420) and 40 or 16, (W>=420) and 320 or 236
local BH=12
local base_x,base_w,mx,mw,dir,spd,floor,score,over

local function draw_slab(x,y,w,col)
  box(x,y,x+w-1,y+BH-2,col)
  draw_line(x,y,x+w-1,y,C_WHITE)
  draw_line(x,y+BH-2,x+w-1,y+BH-2,C_BLACK)
end

local function draw_hud()
  local sx=AX2+18
  box(sx,16,W-8,H-16,C_BLACK)
  draw_string(sx,20,"STACKER",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,52,"FLOOR",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,70,tostring(floor).."   ",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(sx,100,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,118,tostring(score).."   ",C_WHITE,C_BLACK,1,1)
  draw_string(sx,158,"SET :DROP",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,178,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(AX1-2,14,AX2+2,H-10,C_GREY_DARK,2)
  base_w=110; base_x=(AX1+AX2-base_w)/2
  mw=base_w; mx=AX1+4; dir=1; spd=7; floor=0; score=0; over=false
  draw_slab(base_x,H-24,base_w,C_GREY_LIGHT)
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(36)
  if is_key("menu") then break
  elseif over then
    if is_key("set") then reset() end
  else
    local cy=H-24-(floor+1)*BH
    local col=COLS[(floor%#COLS)+1]
    box(AX1,cy,AX2,cy+BH-1,C_BLACK)
    mx=mx+dir*spd
    if mx<=AX1+2 then mx=AX1+2; dir=1 end
    if mx+mw>=AX2-2 then mx=AX2-2-mw; dir=-1 end
    draw_slab(mx,cy,mw,col)

    if is_key("set") or is_key("down") then
      local nx1=(mx>base_x) and mx or base_x
      local nx2=((mx+mw)<(base_x+base_w)) and (mx+mw) or (base_x+base_w)
      local nw=nx2-nx1
      if nw<=4 then
        over=true
        box(AX1+24,H/2-22,AX2-24,H/2+22,C_BLACK)
        draw_rect(AX1+24,H/2-22,AX2-24,H/2+22,C_RED,2)
        draw_string((AX1+AX2)/2-44,H/2-14,"TOWER FELL",C_RED,C_BLACK,1,1)
        draw_string((AX1+AX2)/2-44,H/2+4,"SET:RETRY",C_YELLOW,C_BLACK,1,1)
      else
        -- Perfect snap bonus if within 4px
        if math.abs(mx-base_x)<=4 then nx1=base_x; nw=base_w; score=score+50
        else score=score+20 end
        box(AX1,cy,AX2,cy+BH-1,C_BLACK)
        draw_slab(nx1,cy,nw,col)
        base_x=nx1; base_w=nw; mw=nw; floor=floor+1
        if floor%2==0 and spd<14 then spd=spd+1 end
        if floor>=15 then
          -- Shift tower down cleanly to keep climbing endlessly!
          box(AX1,16,AX2,H-12,C_BLACK)
          floor=1
          draw_slab(base_x,H-24,base_w,C_GREY_LIGHT)
          draw_slab(base_x,H-24-BH,base_w,col)
        end
        draw_hud()
      end
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 15. METEOR DODGE (Free 2D starfighter, flaming meteors + gold star pickups)
# ------------------------------------------------------------------------------
GAME_DODGE_LUA = (
    "--[[\n@title METEOR DODGE\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local AX1,AY1,AX2,AY2=8,26,W-8,H-8
local px,py,meteors,sx,sy,score,hp,dead

local function draw_ship(x,y,show)
  if not show then box(x-10,y-8,x+10,y+8,C_BLACK);return end
  box(x-8,y-3,x+8,y+3,C_BLUE_LIGHT)
  box(x-3,y-7,x+3,y+7,C_WHITE)
  box(x+6,y-2,x+10,y+2,C_YELLOW)
  box(x-10,y-5,x-7,y-2,C_RED)
  box(x-10,y+2,x-7,y+5,C_RED)
end

local function draw_meteor(m,show)
  if not show then box(m.x-m.r-2,m.y-m.r-2,m.x+m.r+6,m.y+m.r+2,C_BLACK);return end
  box(m.x+m.r-2,m.y-2,m.x+m.r+5,m.y+2,C_YELLOW)
  draw_ellipse_filled(m.x,m.y,m.r,m.r,C_RED)
  draw_ellipse_filled(m.x-1,m.y-1,m.r-3,m.r-3,C_YELLOW_DARK)
end

local function draw_star(x,y,show)
  if not show then box(x-5,y-5,x+5,y+5,C_BLACK);return end
  box(x-1,y-5,x+1,y+5,C_YELLOW)
  box(x-5,y-1,x+5,y+1,C_YELLOW)
  box(x-2,y-2,x+2,y+2,C_WHITE)
end

local function update_hud()
  draw_string(10,5,"METEOR DODGE",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(W/2-30,5,"S:"..tostring(score).."   ",C_YELLOW,C_BLACK,1,1)
  draw_string(W-132,5,"SHIELD:"..tostring(hp).." ",C_GREEN_LIGHT,C_BLACK,1,1)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(AX1-1,AY1-1,AX2+1,AY2+1,C_BLUE_DARK,1)
  for k=1,24 do draw_pixel(math.random(AX1+2,AX2-2),math.random(AY1+2,AY2-2),C_GREY) end
  px=56; py=(AY1+AY2)/2; score=0; hp=3; dead=false
  sx=W-60; sy=math.random(AY1+18,AY2-18)
  meteors={}
  for i=1,5 do
    meteors[i]={x=W+i*75,y=math.random(AY1+14,AY2-14),r=math.random(6,9),spd=math.random(7,12)}
  end
  draw_ship(px,py,true); draw_star(sx,sy,true); update_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(42)
  if is_key("menu") then break
  elseif dead then
    if is_key("set") then reset() end
  else
    local npx,npy=px,py
    if is_pressed("up") or is_key("up") then npy=py-10 end
    if is_pressed("down") or is_key("down") then npy=py+10 end
    if is_pressed("left") or is_key("left") then npx=px-10 end
    if is_pressed("right") or is_key("right") then npx=px+10 end
    if npx<AX1+14 then npx=AX1+14 end
    if npx>AX2-14 then npx=AX2-14 end
    if npy<AY1+12 then npy=AY1+12 end
    if npy>AY2-12 then npy=AY2-12 end
    if npx~=px or npy~=py then draw_ship(px,py,false); px,py=npx,npy end

    draw_star(sx,sy,false)
    sx=sx-5
    if sx<AX1+10 then sx=AX2-12; sy=math.random(AY1+16,AY2-16) end
    if math.abs(sx-px)<14 and math.abs(sy-py)<14 then
      score=score+25; sx=AX2-12; sy=math.random(AY1+16,AY2-16); update_hud()
    end
    draw_star(sx,sy,true)

    for i=1,#meteors do
      local m=meteors[i]
      if m.x<AX2-8 and m.x>AX1+8 then draw_meteor(m,false) end
      m.x=m.x-m.spd
      if m.x<AX1+10 then
        m.x=AX2+math.random(10,60); m.y=math.random(AY1+14,AY2-14)
        m.spd=math.random(7,12+score/150); score=score+2
      end
      if m.x<AX2-8 and m.x>AX1+8 then draw_meteor(m,true) end
      if math.abs(m.x-px)<m.r+7 and math.abs(m.y-py)<m.r+5 then
        draw_meteor(m,false); m.x=AX2+40; hp=hp-1; update_hud()
        if hp<=0 then dead=true end
      end
    end
    draw_ship(px,py,true)
    update_hud()

    if dead then
      box(W/2-82,H/2-22,W/2+82,H/2+22,C_BLACK)
      draw_rect(W/2-82,H/2-22,W/2+82,H/2+22,C_RED,2)
      draw_string(W/2-52,H/2-14,"HULL BREACH!",C_RED,C_BLACK,1,1)
      draw_string(W/2-48,H/2+4,"SET:RETRY",C_YELLOW,C_BLACK,1,1)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

PACK3_ACTION_LUA_GAMES: Dict[str, str] = {
    "GAME_FROGGER.LUA": GAME_FROGGER_LUA,
    "GAME_PACMAN.LUA": GAME_PACMAN_LUA,
    "GAME_TANK.LUA": GAME_TANK_LUA,
    "GAME_STACKER.LUA": GAME_STACKER_LUA,
    "GAME_DODGE.LUA": GAME_DODGE_LUA,
}

PACK3_ACTION_CATALOG: List[dict] = [
    {
        "id": "game_frogger",
        "filename": "GAME_FROGGER.LUA",
        "name": "青蛙过河",
        "desc": "跨越三车道车流与浮木河流抵达莲叶终点，逐关提速。",
        "controls": "方向键跳跃 · SET 重开 · MENU 退出",
    },
    {
        "id": "game_pacman",
        "filename": "GAME_PACMAN.LUA",
        "name": "迷宫吃豆人",
        "desc": "霓虹蓝墙迷宫、能量大力丸反吃幽灵与双幽灵追逐 AI。",
        "controls": "方向键转向 · SET 重开 · MENU 退出",
    },
    {
        "id": "game_tank",
        "filename": "GAME_TANK.LUA",
        "name": "坦克大战 1990",
        "desc": "红砖墙可击碎、钢块掩体、守护基地老鹰与多辆敌方坦克对战。",
        "controls": "方向键移动 · SET 开火 · MENU 退出",
    },
    {
        "id": "game_stacker",
        "filename": "GAME_STACKER.LUA",
        "name": "霓虹叠叠乐",
        "desc": "彩色移动方块精准落位堆高楼，超出部分实时裁切，完美对齐加分。",
        "controls": "SET/下键落块 · MENU 退出",
    },
    {
        "id": "game_dodge",
        "filename": "GAME_DODGE.LUA",
        "name": "陨石闪避",
        "desc": "星空自由四向走位躲避火球陨石，吃金色星星叠加高分。",
        "controls": "方向键飞行躲避 · SET 重开 · MENU 退出",
    },
]
