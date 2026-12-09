"""
5 polished pure-Lua CHDK Arcade Action Mini-Games (100% pure ASCII, integer-only Lua 5.1).
Auto-adapts to 360x240, 480x240, and 640x480/720x480 (DIGIC 6+ centered viewport).
Zero Native Calls, zero flicker, clean restore() on MENU exit.
"""
from __future__ import annotations

from typing import Dict, List

# Shared tiny viewport header for DIGIC 6+ (640x480 / 720x480) centering + 360/480 native support
_VP_HDR = r'''local C_BLACK,C_WHITE,C_RED,C_RED_DARK,C_RED_LIGHT=257,258,259,260,261
local C_GREEN,C_GREEN_DARK,C_GREEN_LIGHT=262,263,264
local C_BLUE,C_BLUE_DARK,C_BLUE_LIGHT=265,266,267
local C_GREY,C_GREY_DARK,C_GREY_LIGHT=268,269,270
local C_YELLOW,C_YELLOW_DARK,C_YELLOW_LIGHT,C_MAGENTA=271,272,273,275
local RW,RH=get_gui_screen_width(),get_gui_screen_height()
local VOX,VOY,W,H=0,0,RW,RH
if RW>480 or RH>260 then W=(RW>=480) and 480 or 360;H=240;VOX=(RW-W)/2;VOY=(RH-H)/2 end
if VOX>0 or VOY>0 then
local _rf,_r,_l,_p,_s,_ef=draw_rect_filled,draw_rect,draw_line,draw_pixel,draw_string,draw_ellipse_filled
draw_rect_filled=function(a,b,c,d,e,f,g) _rf(a+VOX,b+VOY,c+VOX,d+VOY,e,f,g) end
draw_rect=function(a,b,c,d,e,f) _r(a+VOX,b+VOY,c+VOX,d+VOY,e,f) end
draw_line=function(a,b,c,d,e) _l(a+VOX,b+VOY,c+VOX,d+VOY,e) end
draw_pixel=function(a,b,c) _p(a+VOX,b+VOY,c) end
draw_string=function(a,b,c,d,e,f,g) _s(a+VOX,b+VOY,c,d,e,f,g) end
draw_ellipse_filled=function(a,b,c,d,e) _ef(a+VOX,b+VOY,c,d,e) end
end
local _POSD=nil
if get_config_value and set_config_value then local _ok,_v=pcall(get_config_value,2001);if _ok then _POSD=_v;pcall(set_config_value,2001,0) end end
if cls then pcall(cls) end;sleep(60)
local function _wm() draw_string(W-49,1,"@Tred0",C_GREY_DARK,C_BLACK,1,1) end
local function box(x1,y1,x2,y2,c) if x2>=x1 and y2>=y1 then draw_rect_filled(x1,y1,x2,y2,c,c,1);if x1<=0 and y1<=0 and x2>=W-1 and y2>=H-1 then _wm() end end end
function restore() set_exit_key("shoot_full");draw_clear();if _POSD~=nil and set_config_value then pcall(set_config_value,2001,_POSD) end;set_draw_title_line(1);set_console_autoredraw(1) end
'''

# ------------------------------------------------------------------------------
# 1. NEON TETRIS (Beveled 3D blocks, 7 pieces, rotation + wall kick, next box)
# ------------------------------------------------------------------------------
GAME_TETRIS_LUA = (
    "--[[\n@title NEON TETRIS\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local COLS,ROWS,CS=10,18,12
local BW,BH=COLS*CS,ROWS*CS
local OX=(W>=420) and 112 or 52
local OY=12
local SHAPES={
  {{0,1,1,1,2,1,3,1},{2,0,2,1,2,2,2,3},{0,2,1,2,2,2,3,2},{1,0,1,1,1,2,1,3}},
  {{1,0,2,0,1,1,2,1},{1,0,2,0,1,1,2,1},{1,0,2,0,1,1,2,1},{1,0,2,0,1,1,2,1}},
  {{1,0,0,1,1,1,2,1},{1,0,1,1,2,1,1,2},{0,1,1,1,2,1,1,2},{1,0,0,1,1,1,1,2}},
  {{1,0,2,0,0,1,1,1},{1,0,1,1,2,1,2,2},{1,1,2,1,0,2,1,2},{0,0,0,1,1,1,1,2}},
  {{0,0,1,0,1,1,2,1},{2,0,1,1,2,1,1,2},{0,1,1,1,1,2,2,2},{1,0,0,1,1,1,0,2}},
  {{0,0,0,1,1,1,2,1},{1,0,2,0,1,1,1,2},{0,1,1,1,2,1,2,2},{1,0,1,1,0,2,1,2}},
  {{2,0,0,1,1,1,2,1},{1,0,1,1,1,2,2,2},{0,1,1,1,2,1,0,2},{0,0,1,0,1,1,1,2}},
}
local SCOL={C_BLUE_LIGHT,C_YELLOW,C_MAGENTA,C_GREEN_LIGHT,C_RED,C_BLUE,C_RED_LIGHT}
local SHI={C_WHITE,C_YELLOW_LIGHT,C_WHITE,C_WHITE,C_RED_LIGHT,C_BLUE_LIGHT,C_YELLOW_LIGHT}
local grid,cur,rot,px,py,nxt,score,lines,dead

local function draw_blk(gx,gy,cid)
  local x1,y1=OX+(gx-1)*CS,OY+(gy-1)*CS
  if cid==0 then
    box(x1,y1,x1+CS-1,y1+CS-1,C_BLACK)
    draw_pixel(x1+5,y1+5,C_GREY_DARK)
  else
    box(x1,y1,x1+CS-1,y1+CS-1,SCOL[cid])
    draw_line(x1,y1,x1+CS-1,y1,SHI[cid])
    draw_line(x1,y1,x1,y1+CS-1,SHI[cid])
    draw_line(x1+1,y1+CS-1,x1+CS-1,y1+CS-1,C_BLACK)
    draw_line(x1+CS-1,y1+1,x1+CS-1,y1+CS-1,C_BLACK)
  end
end

local function fits(id,r,tx,ty)
  local s=SHAPES[id][r]
  for i=1,7,2 do
    local x,y=tx+s[i],ty+s[i+1]
    if x<1 or x>COLS or y>ROWS then return false end
    if y>=1 and grid[y][x]~=0 then return false end
  end
  return true
end

local function draw_piece(id,r,tx,ty,show)
  local s=SHAPES[id][r]
  for i=1,7,2 do
    local x,y=tx+s[i],ty+s[i+1]
    if y>=1 and y<=ROWS then draw_blk(x,y,show and id or 0) end
  end
end

local function draw_hud()
  local sx=OX+BW+16
  box(sx,OY+28,sx+120,OY+82,C_BLACK)
  draw_string(sx,OY+28,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+44,tostring(score).."    ",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+64,"LINES:"..tostring(lines).."  ",C_WHITE,C_BLACK,1,1)
  local nx,ny=sx+6,OY+102
  box(nx-4,ny-4,nx+56,ny+42,C_GREY_DARK)
  draw_rect(nx-4,ny-4,nx+56,ny+42,C_GREY,1)
  local s=SHAPES[nxt][1]
  for i=1,7,2 do
    local bx,by=nx+s[i]*11,ny+s[i+1]*11
    box(bx,by,bx+9,by+9,SCOL[nxt])
    draw_line(bx,by,bx+9,by,SHI[nxt])
  end
end

local function spawn()
  cur=nxt; nxt=math.random(1,7); rot=1; px=4; py=0
  if not fits(cur,rot,px,py) then
    dead=true
    box(OX+6,OY+80,OX+BW-6,OY+122,C_BLACK)
    draw_rect(OX+6,OY+80,OX+BW-6,OY+122,C_RED,1)
    draw_string(OX+18,OY+86,"GAME OVER",C_RED,C_BLACK,1,1)
    draw_string(OX+14,OY+104,"SET:RETRY",C_YELLOW,C_BLACK,1,1)
  else
    draw_piece(cur,rot,px,py,true)
    draw_hud()
  end
end

local function clear_lines()
  local cleared=0
  local r=ROWS
  while r>=1 do
    local full=true
    for c=1,COLS do if grid[r][c]==0 then full=false;break end end
    if full then
      cleared=cleared+1
      for rr=r,2,-1 do grid[rr]=grid[rr-1] end
      grid[1]={0,0,0,0,0,0,0,0,0,0}
    else
      r=r-1
    end
  end
  if cleared>0 then
    lines=lines+cleared
    score=score+cleared*cleared*100
    for rr=1,ROWS do for cc=1,COLS do draw_blk(cc,rr,grid[rr][cc]) end end
  end
end

local function lock_piece()
  local s=SHAPES[cur][rot]
  for i=1,7,2 do
    local x,y=px+s[i],py+s[i+1]
    if y>=1 and y<=ROWS then grid[y][x]=cur end
  end
  clear_lines()
  spawn()
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(OX-2,OY-2,OX+BW+1,OY+BH+1,C_BLUE_LIGHT,2)
  local sx=OX+BW+16
  draw_string(sx,OY,"TETRIS",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+84,"NEXT",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+154,"<>:MOVE",C_GREY,C_BLACK,1,1)
  draw_string(sx,OY+170,"UP:ROT",C_GREY,C_BLACK,1,1)
  draw_string(sx,OY+186,"SET:DROP",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+202,"MENU:OUT",C_GREY,C_BLACK,1,1)
  grid={}
  for r=1,ROWS do grid[r]={0,0,0,0,0,0,0,0,0,0} end
  for r=1,ROWS do for c=1,COLS do draw_blk(c,r,0) end end
  score=0;lines=0;dead=false;nxt=math.random(1,7)
  spawn()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
local last_drop=get_tick_count()
while true do
  wait_click(60)
  if is_key("menu") then break
  elseif dead then
    if is_key("set") then reset();last_drop=get_tick_count() end
  else
    if is_key("left") and fits(cur,rot,px-1,py) then
      draw_piece(cur,rot,px,py,false);px=px-1;draw_piece(cur,rot,px,py,true)
    elseif is_key("right") and fits(cur,rot,px+1,py) then
      draw_piece(cur,rot,px,py,false);px=px+1;draw_piece(cur,rot,px,py,true)
    elseif is_key("up") then
      local nr=(rot%4)+1
      local kick=0
      if fits(cur,nr,px,py) then kick=0
      elseif fits(cur,nr,px-1,py) then kick=-1
      elseif fits(cur,nr,px+1,py) then kick=1
      else kick=99 end
      if kick~=99 then
        draw_piece(cur,rot,px,py,false);rot=nr;px=px+kick;draw_piece(cur,rot,px,py,true)
      end
    elseif is_key("down") then
      if fits(cur,rot,px,py+1) then
        draw_piece(cur,rot,px,py,false);py=py+1;draw_piece(cur,rot,px,py,true);score=score+1
      else lock_piece() end
    elseif is_key("set") then
      draw_piece(cur,rot,px,py,false)
      while fits(cur,rot,px,py+1) do py=py+1;score=score+2 end
      draw_piece(cur,rot,px,py,true)
      lock_piece()
      last_drop=get_tick_count()
    end
    local spd=460-lines*18
    if spd<140 then spd=140 end
    if (not dead) and (get_tick_count()-last_drop>=spd) then
      last_drop=get_tick_count()
      if fits(cur,rot,px,py+1) then
        draw_piece(cur,rot,px,py,false);py=py+1;draw_piece(cur,rot,px,py,true)
      else lock_piece() end
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 2. STAR DEFENDER (Space Invaders with pixel ships, shields & alien waves)
# ------------------------------------------------------------------------------
GAME_INVADERS_LUA = (
    "--[[\n@title STAR DEFENDER\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local AX1,AY1,AX2,AY2=10,26,W-10,H-8
local px,bx,by,ebx,eby,enemies,dir,score,lives,wave,dead

local function draw_ship(x,show)
  local y=AY2-14
  if not show then box(x-12,y-6,x+12,y+6,C_BLACK);return end
  box(x-10,y,x+10,y+5,C_BLUE_LIGHT)
  box(x-6,y-3,x+6,y,C_WHITE)
  box(x-2,y-6,x+2,y-3,C_YELLOW)
  box(x-12,y+2,x-9,y+5,C_RED)
  box(x+9,y+2,x+12,y+5,C_RED)
end

local function draw_alien(e,show)
  local x,y=e.x,e.y
  if not show then box(x-9,y-6,x+9,y+6,C_BLACK);return end
  local col=(e.r==1) and C_MAGENTA or ((e.r==2) and C_BLUE_LIGHT or C_GREEN_LIGHT)
  box(x-7,y-4,x+7,y+2,col)
  box(x-9,y-1,x+9,y+2,col)
  box(x-4,y-2,x-2,y,C_BLACK)
  box(x+2,y-2,x+4,y,C_BLACK)
  box(x-6,y+3,x-3,y+5,col)
  box(x+3,y+3,x+6,y+5,col)
end

local function spawn_wave()
  enemies={}
  local cols=(W>=420) and 8 or 6
  local gap=(W>=420) and 42 or 40
  local sx=(W-(cols-1)*gap)/2
  for r=1,3 do
    for c=1,cols do
      enemies[#enemies+1]={x=sx+(c-1)*gap,y=AY1+18+(r-1)*24,r=r,alive=true}
    end
  end
  dir=1
  for i=1,#enemies do draw_alien(enemies[i],true) end
end

local function update_hud()
  draw_string(12,5,"STAR DEFENDER",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(W/2-36,5,"S:"..tostring(score).."  ",C_YELLOW,C_BLACK,1,1)
  draw_string(W-104,5,"HP:"..tostring(lives).." W:"..tostring(wave),C_GREEN_LIGHT,C_BLACK,1,1)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(AX1-1,AY1-1,AX2+1,AY2+1,C_GREY_DARK,1)
  px=W/2;bx=0;by=0;ebx=0;eby=0;score=0;lives=3;wave=1;dead=false
  spawn_wave()
  draw_ship(px,true)
  update_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
local tick=0
while true do
  wait_click(45)
  if is_key("menu") then break
  elseif dead then
    if is_key("set") then reset() end
  else
    tick=tick+1
    local npx=px
    if is_pressed("left") or is_key("left") then npx=px-12 end
    if is_pressed("right") or is_key("right") then npx=px+12 end
    if npx<AX1+16 then npx=AX1+16 end
    if npx>AX2-16 then npx=AX2-16 end
    if npx~=px then draw_ship(px,false);px=npx;draw_ship(px,true) end
    if (is_key("set") or is_key("up")) and by==0 then
      bx=px;by=AY2-22
    end

    -- Player laser
    if by>0 then
      box(bx-1,by,bx+1,by+7,C_BLACK)
      by=by-12
      if by<=AY1+2 then by=0
      else
        local hit=false
        for i=1,#enemies do
          local e=enemies[i]
          if e.alive and bx>=e.x-10 and bx<=e.x+10 and by>=e.y-7 and by<=e.y+7 then
            e.alive=false;draw_alien(e,false)
            score=score+(4-e.r)*10;by=0;hit=true;update_hud();break
          end
        end
        if not hit then box(bx-1,by,bx+1,by+7,C_YELLOW) end
      end
    end

    -- Alien march every 3 ticks
    if tick%3==0 then
      local edge=false
      local alive_n=0
      for i=1,#enemies do
        local e=enemies[i]
        if e.alive then
          alive_n=alive_n+1
          if (dir>0 and e.x+14>=AX2) or (dir<0 and e.x-14<=AX1) then edge=true end
        end
      end
      if alive_n==0 then
        wave=wave+1;spawn_wave();update_hud()
      else
        for i=1,#enemies do if enemies[i].alive then draw_alien(enemies[i],false) end end
        if edge then dir=-dir end
        for i=1,#enemies do
          local e=enemies[i]
          if e.alive then
            if edge then e.y=e.y+8 else e.x=e.x+dir*(6+wave) end
            if e.y>=AY2-28 then dead=true end
            draw_alien(e,true)
          end
        end
        if eby==0 then
          local pool={}
          for i=1,#enemies do if enemies[i].alive then pool[#pool+1]=enemies[i] end end
          if #pool>0 then
            local sh=pool[math.random(1,#pool)]
            ebx=sh.x;eby=sh.y+8
          end
        end
      end
    end

    -- Enemy bolt
    if eby>0 then
      box(ebx-1,eby,ebx+1,eby+6,C_BLACK)
      eby=eby+8
      if eby>=AY2-6 then eby=0
      elseif eby>=AY2-20 and ebx>=px-11 and ebx<=px+11 then
        eby=0;lives=lives-1;update_hud()
        if lives<=0 then dead=true end
      else
        box(ebx-1,eby,ebx+1,eby+6,C_RED)
      end
    end

    if dead then
      box(W/2-90,H/2-22,W/2+90,H/2+22,C_BLACK)
      draw_rect(W/2-90,H/2-22,W/2+90,H/2+22,C_RED,1)
      draw_string(W/2-74,H/2-14,"SHIP DESTROYED",C_RED,C_BLACK,1,1)
      draw_string(W/2-64,H/2+4,"SET:NEW WAVE",C_YELLOW,C_BLACK,1,1)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 3. TURBO HIGHWAY RACER (3-lane scrolling road, red-white curbs, GT pixel cars)
# ------------------------------------------------------------------------------
GAME_RACING_LUA = (
    "--[[\n@title TURBO RACER\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local RWID=156
local RX1=(W-RWID)/2
local RX2=RX1+RWID
local LW=RWID/3
local LANE_X={RX1+LW/2,RX1+LW+LW/2,RX1+LW*2+LW/2}
local PY=H-44
local lane,cars,score,spd,phase,dead

local function draw_car(cx,cy,body,win,show)
  if not show then box(cx-13,cy-18,cx+13,cy+18,C_GREY_DARK);return end
  box(cx-12,cy-15,cx+12,cy+15,body)
  box(cx-9,cy-18,cx+9,cy-14,body)
  box(cx-8,cy-8,cx+8,cy+3,win)
  box(cx-13,cy-12,cx-11,cy-5,C_BLACK)
  box(cx+11,cy-12,cx+13,cy-5,C_BLACK)
  box(cx-13,cy+6,cx-11,cy+13,C_BLACK)
  box(cx+11,cy+6,cx+13,cy+13,C_BLACK)
  box(cx-9,cy-17,cx-5,cy-15,C_YELLOW_LIGHT)
  box(cx+5,cy-17,cx+9,cy-15,C_YELLOW_LIGHT)
end

local function draw_curbs(ph)
  for y=0,H-1,20 do
    local c=((y/20+ph)%2==0) and C_RED or C_WHITE
    box(RX1-8,y,RX1-1,y+19,c)
    box(RX2+1,y,RX2+8,y+19,c)
  end
  for l=1,2 do
    local lx=RX1+l*LW
    for y=0,H-1,24 do
      local c=((y/24+ph)%2==0) and C_YELLOW or C_GREY_DARK
      box(lx-1,y,lx+1,y+12,c)
    end
  end
end

local function draw_sidebar()
  local sx=RX2+18
  if sx+80<=W then
    draw_string(sx,20,"TURBO",C_RED_LIGHT,C_BLACK,1,1)
    draw_string(sx,38,"RACER",C_YELLOW,C_BLACK,1,1)
    draw_string(sx,76,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
    draw_string(sx,94,tostring(score).."   ",C_WHITE,C_BLACK,1,1)
    draw_string(sx,132,"SPEED",C_GREY_LIGHT,C_BLACK,1,1)
    draw_string(sx,150,tostring(spd*18).."KM",C_GREEN_LIGHT,C_BLACK,1,1)
    draw_string(sx,192,"<>:STEER",C_GREY,C_BLACK,1,1)
    draw_string(sx,210,"MENU:OUT",C_GREY,C_BLACK,1,1)
  else
    draw_string(6,8,"S:"..tostring(score),C_YELLOW,C_GREEN_DARK,1,1)
  end
end

local function reset()
  box(0,0,W-1,H-1,C_GREEN_DARK)
  if RX2+18<W-70 then box(RX2+18,0,W-1,H-1,C_BLACK) end
  box(RX1,0,RX2,H-1,C_GREY_DARK)
  lane=2;score=0;spd=8;phase=0;dead=false
  cars={
    {l=1,y=-30,col=C_BLUE_LIGHT},
    {l=3,y=-140,col=C_YELLOW},
  }
  draw_curbs(0)
  draw_car(LANE_X[lane],PY,C_RED,C_BLUE_LIGHT,true)
  draw_sidebar()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(45)
  if is_key("menu") then break
  elseif dead then
    if is_key("set") then reset() end
  else
    local nl=lane
    if is_key("left") and lane>1 then nl=lane-1 end
    if is_key("right") and lane<3 then nl=lane+1 end
    if nl~=lane then
      draw_car(LANE_X[lane],PY,C_RED,C_BLUE_LIGHT,false)
      lane=nl
    end
    phase=(phase+1)%2
    draw_curbs(phase)

    for i=1,#cars do
      local c=cars[i]
      if c.y>-20 and c.y<H+20 then draw_car(LANE_X[c.l],c.y,c.col,C_WHITE,false) end
      c.y=c.y+spd
      if c.y>H+24 then
        c.y=-24-math.random(0,45)
        c.l=math.random(1,3)
        local cols={C_BLUE_LIGHT,C_YELLOW,C_GREEN_LIGHT,C_MAGENTA}
        c.col=cols[math.random(1,4)]
        score=score+10
        if score%60==0 and spd<16 then spd=spd+1 end
      end
      if c.y>-20 and c.y<H+20 then draw_car(LANE_X[c.l],c.y,c.col,C_WHITE,true) end
      if c.l==lane and math.abs(c.y-PY)<32 then dead=true end
    end
    draw_car(LANE_X[lane],PY,C_RED,C_BLUE_LIGHT,true)
    draw_sidebar()

    if dead then
      box(RX1+8,H/2-24,RX2-8,H/2+24,C_BLACK)
      draw_rect(RX1+8,H/2-24,RX2-8,H/2+24,C_RED,2)
      draw_string(RX1+32,H/2-16,"CRASHED!",C_RED,C_BLACK,1,1)
      draw_string(RX1+22,H/2+4,"SET:RETRY",C_YELLOW,C_BLACK,1,1)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 4. DESERT DINO RUNNER (Chrome-inspired T-Rex Jump Runner)
# ------------------------------------------------------------------------------
GAME_DINO_LUA = (
    "--[[\n@title DINO RUNNER\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local GY=H-44
local DX=64
local dy,vy,obs,score,dead,step

local function draw_dino(y,show)
  if not show then box(DX-10,y-28,DX+14,y,C_YELLOW_LIGHT);return end
  -- Pixel T-Rex silhouette
  box(DX,y-28,DX+13,y-18,C_GREY_DARK)
  box(DX+8,y-25,DX+10,y-23,C_WHITE)
  box(DX-6,y-18,DX+8,y-6,C_GREY_DARK)
  box(DX-10,y-14,DX-6,y-9,C_GREY_DARK)
  box(DX+8,y-15,DX+12,y-12,C_GREY_DARK)
  if step%2==0 then
    box(DX-4,y-6,DX-1,y,C_GREY_DARK)
    box(DX+3,y-6,DX+6,y-2,C_GREY_DARK)
  else
    box(DX-4,y-6,DX-1,y-2,C_GREY_DARK)
    box(DX+3,y-6,DX+6,y,C_GREY_DARK)
  end
end

local function draw_cactus(o,show)
  local x,h=o.x,o.h
  if not show then box(x-8,GY-h-2,x+10,GY,C_YELLOW_LIGHT);return end
  box(x-2,GY-h,x+3,GY,C_GREEN_DARK)
  box(x-7,GY-h+6,x-2,GY-h+12,C_GREEN_DARK)
  box(x-7,GY-h+3,x-5,GY-h+10,C_GREEN_DARK)
  box(x+3,GY-h+8,x+8,GY-h+14,C_GREEN_DARK)
  box(x+6,GY-h+4,x+8,GY-h+12,C_GREEN_DARK)
end

local function reset()
  box(0,0,W-1,GY,C_YELLOW_LIGHT)
  box(0,GY+1,W-1,H-1,C_YELLOW_DARK)
  draw_line(0,GY+1,W-1,GY+1,C_BLACK)
  -- Clouds
  box(120,34,166,44,C_WHITE);box(130,28,154,34,C_WHITE)
  box(W-130,48,W-86,58,C_WHITE);box(W-120,42,W-98,48,C_WHITE)
  draw_string(12,8,"DINO RUN  UP/SET:JUMP  MENU:OUT",C_BLACK,C_YELLOW_LIGHT,1,1)
  dy=GY;vy=0;score=0;dead=false;step=0
  obs={{x=W-20,h=26},{x=W+170,h=32}}
  draw_dino(dy,true)
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(42)
  if is_key("menu") then break
  elseif dead then
    if is_key("set") or is_key("up") then reset() end
  else
    if (is_key("up") or is_key("set")) and dy>=GY then vy=-15 end
    if is_key("down") and dy<GY then vy=12 end
    draw_dino(dy,false)
    step=step+1
    if dy<GY or vy<0 then
      dy=dy+vy; vy=vy+2
      if dy>=GY then dy=GY;vy=0 end
    end
    local spd=9+score/120
    if spd>16 then spd=16 end
    for i=1,#obs do
      local o=obs[i]
      if o.x>-16 and o.x<W+16 then draw_cactus(o,false) end
      o.x=o.x-spd
      if o.x<-18 then
        o.x=W+math.random(30,130)
        o.h=(math.random(1,2)==1) and 24 or 32
      end
      if o.x>-16 and o.x<W+16 then draw_cactus(o,true) end
      if DX+10>=o.x-5 and DX-4<=o.x+5 and dy>=GY-o.h+4 then dead=true end
    end
    draw_dino(dy,true)
    score=score+1
    if step%3==0 then
      draw_string(W-86,8,"HI "..string.format("%04d",score),C_BLACK,C_YELLOW_LIGHT,1,1)
    end
    if dead then
      box(W/2-82,H/2-22,W/2+82,H/2+22,C_BLACK)
      draw_rect(W/2-82,H/2-22,W/2+82,H/2+22,C_YELLOW,1)
      draw_string(W/2-44,H/2-14,"GAME OVER",C_RED,C_BLACK,1,1)
      draw_string(W/2-52,H/2+4,"SET:RESTART",C_WHITE,C_BLACK,1,1)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 5. NEON PONG AI (Crisp court, glowing paddles, smart AI, first-to-7 match)
# ------------------------------------------------------------------------------
GAME_PONG_LUA = (
    "--[[\n@title NEON PONG\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local AX1,AY1,AX2,AY2=10,28,W-10,H-10
local PH,PW=44,7
local py,ay,bx,by,vx,vy,ps,as,over

local function draw_midline()
  local mx=W/2
  for y=AY1+4,AY2-8,14 do box(mx-1,y,mx+1,y+6,C_GREY_DARK) end
end

local function serve(dir)
  bx=W/2;by=(AY1+AY2)/2
  vx=dir*6; vy=(math.random(1,2)==1) and 4 or -4
end

local function draw_scores()
  draw_string(W/2-44,6,string.format("%d",ps),C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(W/2-4,6,":",C_GREY,C_BLACK,1,1)
  draw_string(W/2+32,6,string.format("%d",as),C_RED_LIGHT,C_BLACK,1,1)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(AX1-1,AY1-1,AX2+1,AY2+1,C_GREY,1)
  draw_string(12,6,"YOU",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(W-132,6,"CPU  MENU",C_RED_LIGHT,C_BLACK,1,1)
  py=(AY1+AY2-PH)/2; ay=py; ps=0; as=0; over=false
  draw_midline(); draw_scores(); serve(1)
  box(AX1+8,py,AX1+8+PW,py+PH,C_BLUE_LIGHT)
  box(AX2-8-PW,ay,AX2-8,ay+PH,C_RED_LIGHT)
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(38)
  if is_key("menu") then break
  elseif over then
    if is_key("set") then reset() end
  else
    local npy=py
    if is_pressed("up") or is_key("up") then npy=py-11 end
    if is_pressed("down") or is_key("down") then npy=py+11 end
    if npy<AY1+2 then npy=AY1+2 end
    if npy+PH>AY2-2 then npy=AY2-2-PH end
    if npy~=py then
      box(AX1+8,py,AX1+8+PW,py+PH,C_BLACK)
      py=npy
      box(AX1+8,py,AX1+8+PW,py+PH,C_BLUE_LIGHT)
    end

    -- Balanced AI paddle
    local nay=ay
    local target=by-PH/2
    if target>ay+6 then nay=ay+5
    elseif target<ay-6 then nay=ay-5 end
    if nay<AY1+2 then nay=AY1+2 end
    if nay+PH>AY2-2 then nay=AY2-2-PH end
    if nay~=ay then
      box(AX2-8-PW,ay,AX2-8,ay+PH,C_BLACK)
      ay=nay
      box(AX2-8-PW,ay,AX2-8,ay+PH,C_RED_LIGHT)
    end

    -- Ball move
    box(bx-4,by-4,bx+4,by+4,C_BLACK)
    draw_midline()
    bx=bx+vx; by=by+vy
    if by<=AY1+5 then by=AY1+5;vy=-vy end
    if by>=AY2-5 then by=AY2-5;vy=-vy end

    -- Player hit
    if vx<0 and bx<=AX1+18 and bx>=AX1+6 and by>=py-4 and by<=py+PH+4 then
      vx=-vx; if vx<9 then vx=vx+1 end
      vy=(by-(py+PH/2))/4
      if vy==0 then vy=2 end
    end
    -- AI hit
    if vx>0 and bx>=AX2-18 and bx<=AX2-6 and by>=ay-4 and by<=ay+PH+4 then
      vx=-vx
      vy=(by-(ay+PH/2))/4
      if vy==0 then vy=-2 end
    end

    if bx<=AX1+3 then
      as=as+1;draw_scores();serve(1)
    elseif bx>=AX2-3 then
      ps=ps+1;draw_scores();serve(-1)
    end

    if ps>=7 or as>=7 then
      over=true
      box(W/2-80,H/2-22,W/2+80,H/2+22,C_BLACK)
      draw_rect(W/2-80,H/2-22,W/2+80,H/2+22,C_YELLOW,1)
      draw_string(W/2-44,H/2-14,(ps>=7) and "YOU WIN!" or "CPU WINS!",(ps>=7) and C_GREEN_LIGHT or C_RED,C_BLACK,1,1)
      draw_string(W/2-52,H/2+4,"SET:REMATCH",C_YELLOW,C_BLACK,1,1)
    else
      box(bx-3,by-3,bx+3,by+3,C_YELLOW)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

ARCADE_LUA_GAMES: Dict[str, str] = {
    "GAME_TETRIS.LUA": GAME_TETRIS_LUA,
    "GAME_INVADERS.LUA": GAME_INVADERS_LUA,
    "GAME_RACING.LUA": GAME_RACING_LUA,
    "GAME_DINO.LUA": GAME_DINO_LUA,
    "GAME_PONG.LUA": GAME_PONG_LUA,
}

ARCADE_GAMES_CATALOG: List[dict] = [
    {
        "id": "game_tetris",
        "filename": "GAME_TETRIS.LUA",
        "name": "霓虹俄罗斯方块",
        "desc": "7 种立体倒角方块、下一方块预览与加速机制，拍照/回放模式均可直接玩。",
        "controls": "左右移动 · 上键旋转 · 下键加速 · SET 速降 · MENU 退出",
    },
    {
        "id": "game_invaders",
        "filename": "GAME_INVADERS.LUA",
        "name": "星际防卫战",
        "desc": "经典街机外星舰队射击，三色像素敌机波次推进与血量计分。",
        "controls": "左右移动战机 · SET/上键发射 · MENU 退出",
    },
    {
        "id": "game_racing",
        "filename": "GAME_RACING.LUA",
        "name": "极速公路赛车",
        "desc": "三车道动态卷轴赛道、红白路肩与渐进提速避障超车。",
        "controls": "左右切换车道 · SET 重开 · MENU 退出",
    },
    {
        "id": "game_dino",
        "filename": "GAME_DINO.LUA",
        "name": "沙漠小恐龙",
        "desc": "像素暴龙沙漠跑酷跳跃仙人掌，随里程逐步提速。",
        "controls": "上键/SET 跳跃 · 下键速降 · MENU 退出",
    },
    {
        "id": "game_pong",
        "filename": "GAME_PONG.LUA",
        "name": "复古乒乓对决",
        "desc": "经典双打球台与智能 AI 对战，七分制记分牌。",
        "controls": "上下移动球拍 · SET 再战 · MENU 退出",
    },
]
