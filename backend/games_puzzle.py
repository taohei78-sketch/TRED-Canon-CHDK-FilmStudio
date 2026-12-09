"""
5 polished pure-Lua CHDK Puzzle & Board Mini-Games (100% pure ASCII, integer-only Lua 5.1).
Auto-adapts to 360x240, 480x240, and 640x480/720x480 (DIGIC 6+ centered viewport).
Zero Native Calls, zero recursion overflow, zero flicker, clean restore() on MENU exit.
"""
from __future__ import annotations

from typing import Dict, List

from .games_arcade import _VP_HDR

# ------------------------------------------------------------------------------
# 6. MINESWEEPER 10x8 (3D beveled tiles, safe first click, BFS flood-fill, flags)
# ------------------------------------------------------------------------------
GAME_MINE_LUA = (
    "--[[\n@title MINESWEEPER\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local COLS,ROWS,CS,MINES=10,8,24,12
local OX=(W>=420) and 24 or 12
local OY=24
local NUM_COL={C_BLUE_LIGHT,C_GREEN,C_RED,C_MAGENTA,C_RED_DARK,C_BLUE,C_BLACK,C_GREY}
local mine,rev,flg,adj,cx,cy,placed,state,flags_left

local function draw_cell(c,r)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local x2,y2=x1+CS-1,y1+CS-1
  if rev[r][c] then
    box(x1,y1,x2,y2,C_GREY_LIGHT)
    draw_rect(x1,y1,x2,y2,C_GREY,1)
    if mine[r][c] then
      box(x1+1,y1+1,x2-1,y2-1,C_RED)
      draw_ellipse_filled(x1+12,y1+12,6,6,C_BLACK)
      box(x1+9,y1+9,x1+11,y1+11,C_WHITE)
    elseif adj[r][c]>0 then
      draw_string(x1+8,y1+4,tostring(adj[r][c]),NUM_COL[adj[r][c]] or C_BLACK,C_GREY_LIGHT,1,1)
    end
  else
    box(x1,y1,x2,y2,C_GREY)
    draw_line(x1,y1,x2,y1,C_WHITE)
    draw_line(x1,y1,x1,y2,C_WHITE)
    draw_line(x1,y2,x2,y2,C_GREY_DARK)
    draw_line(x2,y1,x2,y2,C_GREY_DARK)
    if flg[r][c] then
      draw_line(x1+10,y1+5,x1+10,y1+19,C_BLACK)
      box(x1+10,y1+5,x1+18,y1+12,C_RED)
      box(x1+7,y1+18,x1+15,y1+20,C_BLACK)
    end
  end
  if c==cx and r==cy then draw_rect(x1+1,y1+1,x2-1,y2-1,C_YELLOW,2) end
end

local function draw_hud()
  local sx=OX+COLS*CS+14
  box(sx,OY,W-8,H-12,C_BLACK)
  draw_string(sx,OY+4,"MINESWEEP",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+32,"MINES:"..tostring(flags_left).."  ",C_RED_LIGHT,C_BLACK,1,1)
  if state==1 then draw_string(sx,OY+60,"YOU WIN!",C_GREEN_LIGHT,C_BLACK,1,1)
  elseif state==2 then draw_string(sx,OY+60,"BOOM!",C_RED,C_BLACK,1,1)
  else draw_string(sx,OY+60,"PLAYING",C_WHITE,C_BLACK,1,1) end
  draw_string(sx,OY+100,"SET :DIG",C_WHITE,C_BLACK,1,1)
  draw_string(sx,OY+118,"DISP:FLAG",C_RED_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+136,"MENU:EXIT",C_GREY,C_BLACK,1,1)
end

local function place_mines(sc,sr)
  local left=MINES
  while left>0 do
    local rc,rr=math.random(1,COLS),math.random(1,ROWS)
    if (not mine[rr][rc]) and (math.abs(rc-sc)>1 or math.abs(rr-sr)>1) then
      mine[rr][rc]=true; left=left-1
    end
  end
  for r=1,ROWS do
    for c=1,COLS do
      local cnt=0
      for dr=-1,1 do
        for dc=-1,1 do
          local nr,nc=r+dr,c+dc
          if nr>=1 and nr<=ROWS and nc>=1 and nc<=COLS and mine[nr][nc] then cnt=cnt+1 end
        end
      end
      adj[r][c]=cnt
    end
  end
  placed=true
end

local function reveal(c,r)
  if rev[r][c] or flg[r][c] then return end
  if not placed then place_mines(c,r) end
  if mine[r][c] then
    state=2
    for rr=1,ROWS do for cc=1,COLS do if mine[rr][cc] then rev[rr][cc]=true;draw_cell(cc,rr) end end end
    draw_hud(); return
  end
  -- Iterative BFS flood-fill (zero recursion risk!)
  local q={{c,r}}
  local head=1
  while head<=#q do
    local cc,rr=q[head][1],q[head][2]; head=head+1
    if not rev[rr][cc] and not flg[rr][cc] then
      rev[rr][cc]=true; draw_cell(cc,rr)
      if adj[rr][cc]==0 then
        for dr=-1,1 do
          for dc=-1,1 do
            local nr,nc=rr+dr,cc+dc
            if nr>=1 and nr<=ROWS and nc>=1 and nc<=COLS and not rev[nr][nc] and not mine[nr][nc] then
              q[#q+1]={nc,nr}
            end
          end
        end
      end
    end
  end
  local safe_left=0
  for rr=1,ROWS do for cc=1,COLS do if (not mine[rr][cc]) and (not rev[rr][cc]) then safe_left=safe_left+1 end end end
  if safe_left==0 then state=1; draw_hud() end
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  mine={};rev={};flg={};adj={}
  for r=1,ROWS do
    mine[r]={};rev[r]={};flg[r]={};adj[r]={}
    for c=1,COLS do mine[r][c]=false;rev[r][c]=false;flg[r][c]=false;adj[r][c]=0 end
  end
  cx=5;cy=4;placed=false;state=0;flags_left=MINES
  for r=1,ROWS do for c=1,COLS do draw_cell(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif state~=0 then
    if is_key("set") then reset() end
  else
    local oc,orw=cx,cy
    if is_key("left") and cx>1 then cx=cx-1
    elseif is_key("right") and cx<COLS then cx=cx+1
    elseif is_key("up") and cy>1 then cy=cy-1
    elseif is_key("down") and cy<ROWS then cy=cy+1
    elseif is_key("set") then reveal(cx,cy)
    elseif is_key("display") then
      if not rev[cy][cx] then
        flg[cy][cx]=not flg[cy][cx]
        flags_left=flags_left+(flg[cy][cx] and -1 or 1)
        draw_cell(cx,cy); draw_hud()
      end
    end
    if oc~=cx or orw~=cy then draw_cell(oc,orw); draw_cell(cx,cy) end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 7. GEM MATCH-3 (6x6 jewel board, 5 distinct pixel gems, gravity + combos)
# ------------------------------------------------------------------------------
GAME_MATCH_LUA = (
    "--[[\n@title GEM MATCH 3\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local N,CS=6,34
local OX=(W>=420) and 32 or 14
local OY=18
local GCOL={C_RED,C_BLUE_LIGHT,C_GREEN_LIGHT,C_YELLOW,C_MAGENTA}
local GDK={C_RED_DARK,C_BLUE_DARK,C_GREEN_DARK,C_YELLOW_DARK,C_BLUE_DARK}
local board,cx,cy,sx,sy,score,moves

local function draw_gem(c,r)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local x2,y2=x1+CS-1,y1+CS-1
  box(x1,y1,x2,y2,((r+c)%2==0) and C_BLACK or C_GREY_DARK)
  local g=board[r][c]
  local mx,my=x1+CS/2,y1+CS/2
  if g==1 then
    -- Ruby octagon
    box(x1+7,y1+7,x2-7,y2-7,C_RED)
    box(x1+10,y1+4,x2-10,y2-4,C_RED)
    box(x1+4,y1+10,x2-4,y2-10,C_RED)
    box(x1+10,y1+8,x1+15,y1+13,C_RED_LIGHT)
  elseif g==2 then
    -- Sapphire circle
    draw_ellipse_filled(mx,my,11,11,C_BLUE)
    draw_ellipse_filled(mx-3,my-3,4,4,C_BLUE_LIGHT)
    draw_pixel(mx-4,my-4,C_WHITE)
  elseif g==3 then
    -- Emerald diamond
    for k=0,10 do box(mx-k,y1+5+k,mx+k,y1+5+k,C_GREEN) end
    for k=0,10 do box(mx-k,y2-5-k,mx+k,y2-5-k,C_GREEN_DARK) end
    box(mx-4,my-4,mx+1,my-1,C_GREEN_LIGHT)
  elseif g==4 then
    -- Gold topaz tile
    box(x1+6,y1+6,x2-6,y2-6,C_YELLOW)
    draw_rect(x1+6,y1+6,x2-6,y2-6,C_YELLOW_DARK,1)
    box(x1+10,y1+10,x2-10,y2-10,C_YELLOW_LIGHT)
  elseif g==5 then
    -- Amethyst cross star
    box(mx-4,y1+5,mx+4,y2-5,C_MAGENTA)
    box(x1+5,my-4,x2-5,my+4,C_MAGENTA)
    box(mx-2,my-2,mx+2,my+2,C_WHITE)
  end
  if sx==c and sy==r then draw_rect(x1+1,y1+1,x2-1,y2-1,C_RED_LIGHT,2) end
  if cx==c and cy==r then draw_rect(x1+1,y1+1,x2-1,y2-1,C_WHITE,2) end
end

local function draw_hud()
  local hx=OX+N*CS+18
  box(hx,OY,W-8,H-12,C_BLACK)
  draw_string(hx,OY+6,"GEM MATCH",C_MAGENTA,C_BLACK,1,1)
  draw_string(hx,OY+36,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(hx,OY+54,tostring(score).."    ",C_YELLOW,C_BLACK,1,1)
  draw_string(hx,OY+82,"MOVES:"..tostring(moves).."  ",C_WHITE,C_BLACK,1,1)
  draw_string(hx,OY+122,"SET :PICK",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(hx,OY+140,"DISP:NEW",C_GREEN_LIGHT,C_BLACK,1,1)
  draw_string(hx,OY+158,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function find_matches()
  local m={}
  for r=1,N do m[r]={false,false,false,false,false,false} end
  local any=false
  for r=1,N do
    for c=1,N-2 do
      local v=board[r][c]
      if v>0 and v==board[r][c+1] and v==board[r][c+2] then
        m[r][c]=true;m[r][c+1]=true;m[r][c+2]=true;any=true
      end
    end
  end
  for c=1,N do
    for r=1,N-2 do
      local v=board[r][c]
      if v>0 and v==board[r+1][c] and v==board[r+2][c] then
        m[r][c]=true;m[r+1][c]=true;m[r+2][c]=true;any=true
      end
    end
  end
  return m,any
end

local function resolve_board(award)
  local combo=0
  while true do
    local m,any=find_matches()
    if not any then break end
    combo=combo+1
    local cnt=0
    for r=1,N do
      for c=1,N do
        if m[r][c] then board[r][c]=0; cnt=cnt+1 end
      end
    end
    if award then
      score=score+cnt*10*combo
      for r=1,N do for c=1,N do if m[r][c] then draw_gem(c,r) end end end
      sleep(90)
    end
    -- Gravity drop & refill
    for c=1,N do
      local wr=N
      for r=N,1,-1 do
        if board[r][c]>0 then
          board[wr][c]=board[r][c]
          if wr~=r then board[r][c]=0 end
          wr=wr-1
        end
      end
      for r=wr,1,-1 do board[r][c]=math.random(1,5) end
    end
    if award then
      for r=1,N do for c=1,N do draw_gem(c,r) end end
      draw_hud()
      sleep(80)
    end
  end
  return combo>0
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(OX-2,OY-2,OX+N*CS+1,OY+N*CS+1,C_GREY,2)
  board={}
  for r=1,N do
    board[r]={}
    for c=1,N do board[r][c]=math.random(1,5) end
  end
  resolve_board(false)
  cx=3;cy=3;sx=0;sy=0;score=0;moves=0
  for r=1,N do for c=1,N do draw_gem(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("display") then reset()
  else
    local oc,orw=cx,cy
    if is_key("left") and cx>1 then cx=cx-1
    elseif is_key("right") and cx<N then cx=cx+1
    elseif is_key("up") and cy>1 then cy=cy-1
    elseif is_key("down") and cy<N then cy=cy+1
    elseif is_key("set") then
      if sx==0 then
        sx=cx;sy=cy;draw_gem(cx,cy)
      elseif sx==cx and sy==cy then
        sx=0;sy=0;draw_gem(cx,cy)
      elseif math.abs(sx-cx)+math.abs(sy-cy)==1 then
        local a,b=board[sy][sx],board[cy][cx]
        board[sy][sx]=b;board[cy][cx]=a
        local px,py=sx,sy
        sx=0;sy=0
        draw_gem(px,py);draw_gem(cx,cy)
        sleep(70)
        local _,ok=find_matches()
        if ok then
          moves=moves+1; resolve_board(true)
        else
          board[py][px]=a;board[cy][cx]=b
          draw_gem(px,py);draw_gem(cx,cy)
        end
      else
        local px,py=sx,sy;sx=cx;sy=cy
        draw_gem(px,py);draw_gem(cx,cy)
      end
    end
    if oc~=cx or orw~=cy then draw_gem(oc,orw); draw_gem(cx,cy) end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 8. GOMOKU 11x11 VS AI (Warm wooden goban, shaded stones, smart tactical AI)
# ------------------------------------------------------------------------------
GAME_GOMOKU_LUA = (
    "--[[\n@title GOMOKU AI\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local N,CS=11,19
local BW=(N-1)*CS
local OX=(W>=420) and 38 or 22
local OY=24
local bd,cx,cy,winner

local function draw_inter(c,r)
  local x,y=OX+(c-1)*CS,OY+(r-1)*CS
  local hr=CS/2
  box(x-hr,y-hr,x+hr,y+hr,C_YELLOW_DARK)
  draw_line(c>1 and (x-hr) or x, y, c<N and (x+hr) or x, y, C_BLACK)
  draw_line(x, r>1 and (y-hr) or y, x, r<N and (y+hr) or y, C_BLACK)
  if (c==3 or c==6 or c==9) and (r==3 or r==6 or r==9) then
    box(x-1,y-1,x+1,y+1,C_BLACK)
  end
  local v=bd[r][c]
  if v==1 then
    draw_ellipse_filled(x,y,7,7,C_BLACK)
    box(x-3,y-3,x-2,y-2,C_GREY)
  elseif v==2 then
    draw_ellipse_filled(x,y,7,7,C_WHITE)
    draw_ellipse_filled(x-2,y-2,2,2,C_YELLOW_LIGHT)
    draw_rect(x-2,y-2,x-2,y-2,C_WHITE,1)
  end
  if c==cx and r==cy then draw_rect(x-8,y-8,x+8,y+8,C_RED,1) end
end

local function check_win(c,r,who)
  local dirs={{1,0},{0,1},{1,1},{1,-1}}
  for i=1,4 do
    local dx,dy=dirs[i][1],dirs[i][2]
    local cnt=1
    for s=-1,1,2 do
      local k=1
      while true do
        local nc,nr=c+dx*s*k,r+dy*s*k
        if nc>=1 and nc<=N and nr>=1 and nr<=N and bd[nr][nc]==who then cnt=cnt+1;k=k+1 else break end
      end
    end
    if cnt>=5 then return true end
  end
  return false
end

local function eval_pt(c,r,who)
  local dirs={{1,0},{0,1},{1,1},{1,-1}}
  local total=0
  for i=1,4 do
    local dx,dy=dirs[i][1],dirs[i][2]
    local cnt,open=1,0
    for s=-1,1,2 do
      local k=1
      while true do
        local nc,nr=c+dx*s*k,r+dy*s*k
        if nc>=1 and nc<=N and nr>=1 and nr<=N then
          if bd[nr][nc]==who then cnt=cnt+1;k=k+1
          else if bd[nr][nc]==0 then open=open+1 end; break end
        else break end
      end
    end
    if cnt>=5 then total=total+100000
    elseif cnt==4 and open==2 then total=total+12000
    elseif cnt==4 and open==1 then total=total+2500
    elseif cnt==3 and open==2 then total=total+1800
    elseif cnt==3 and open==1 then total=total+240
    elseif cnt==2 and open==2 then total=total+120
    elseif cnt==2 and open==1 then total=total+20 end
  end
  return total
end

local function ai_move()
  local best_s,bc,br=-1,6,6
  for r=1,N do
    for c=1,N do
      if bd[r][c]==0 then
        local atk=eval_pt(c,r,2)
        local def=eval_pt(c,r,1)
        local s=atk*11+def*10+(10-math.abs(c-6)-math.abs(r-6))
        if s>best_s then best_s=s;bc=c;br=r end
      end
    end
  end
  bd[br][bc]=2
  draw_inter(bc,br)
  if check_win(bc,br,2) then winner=2 end
end

local function draw_hud()
  local sx=OX+BW+26
  box(sx,16,W-8,H-16,C_BLACK)
  draw_string(sx,20,"GOMOKU",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,44,"YOU:BLACK",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,62,"CPU:WHITE",C_WHITE,C_BLACK,1,1)
  if winner==1 then draw_string(sx,96,"YOU WIN!",C_GREEN_LIGHT,C_BLACK,1,1)
  elseif winner==2 then draw_string(sx,96,"CPU WINS!",C_RED,C_BLACK,1,1)
  else draw_string(sx,96,"YOUR TURN",C_YELLOW,C_BLACK,1,1) end
  draw_string(sx,142,"SET :DROP",C_WHITE,C_BLACK,1,1)
  draw_string(sx,160,"DISP:NEW",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,178,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  box(OX-12,OY-12,OX+BW+12,OY+BW+12,C_YELLOW_DARK)
  draw_rect(OX-12,OY-12,OX+BW+12,OY+BW+12,C_YELLOW,2)
  bd={}
  for r=1,N do bd[r]={0,0,0,0,0,0,0,0,0,0,0} end
  cx=6;cy=6;winner=0
  for r=1,N do for c=1,N do draw_inter(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("display") then reset()
  elseif winner~=0 then
    if is_key("set") then reset() end
  else
    local oc,orw=cx,cy
    if is_key("left") and cx>1 then cx=cx-1
    elseif is_key("right") and cx<N then cx=cx+1
    elseif is_key("up") and cy>1 then cy=cy-1
    elseif is_key("down") and cy<N then cy=cy+1
    elseif is_key("set") and bd[cy][cx]==0 then
      bd[cy][cx]=1; draw_inter(cx,cy)
      if check_win(cx,cy,1) then winner=1; draw_hud()
      else ai_move(); draw_hud() end
    end
    if oc~=cx or orw~=cy then draw_inter(oc,orw); draw_inter(cx,cy) end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 9. MEMORY FLIP 4x4 (16 beveled cards hiding 8 vivid geometric pixel icons)
# ------------------------------------------------------------------------------
GAME_MEMORY_LUA = (
    "--[[\n@title MEMORY FLIP\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local CW,CH,GAP=46,44,6
local OX=(W>=420) and 32 or 14
local OY=22
local vals,open,done,cx,cy,p1c,p1r,moves,pairs_ok

local function draw_icon(x,y,id)
  local mx,my=x+CW/2,y+CH/2
  if id==1 then box(mx-9,my-9,mx+9,my+9,C_RED);box(mx-4,my-4,mx+4,my+4,C_WHITE)
  elseif id==2 then draw_ellipse_filled(mx,my,11,11,C_BLUE_LIGHT);draw_ellipse_filled(mx,my,5,5,C_BLUE_DARK)
  elseif id==3 then box(mx-3,my-11,mx+3,my+11,C_GREEN_LIGHT);box(mx-11,my-3,mx+11,my+3,C_GREEN_LIGHT)
  elseif id==4 then for k=0,10 do box(mx-k,my-10+k,mx+k,my-10+k,C_YELLOW);box(mx-k,my+10-k,mx+k,my+10-k,C_YELLOW_DARK) end
  elseif id==5 then draw_rect(mx-10,my-10,mx+10,my+10,C_MAGENTA,3);box(mx-3,my-3,mx+3,my+3,C_WHITE)
  elseif id==6 then box(mx-11,my-9,mx+11,my-4,C_RED_LIGHT);box(mx-11,my-1,mx+11,my+3,C_YELLOW);box(mx-11,my+6,mx+11,my+10,C_GREEN_LIGHT)
  elseif id==7 then draw_ellipse_filled(mx-5,my-3,6,6,C_RED);draw_ellipse_filled(mx+5,my-3,6,6,C_RED);box(mx-8,my,mx+8,my+6,C_RED);box(mx-4,my+6,mx+4,my+10,C_RED)
  else box(mx-10,my-6,mx-3,my+6,C_BLUE_LIGHT);box(mx+3,my-6,mx+10,my+6,C_YELLOW);box(mx-3,my-2,mx+3,my+2,C_WHITE) end
end

local function draw_card(c,r)
  local x1,y1=OX+(c-1)*(CW+GAP),OY+(r-1)*(CH+GAP)
  local x2,y2=x1+CW-1,y1+CH-1
  if done[r][c] or open[r][c] then
    box(x1,y1,x2,y2,done[r][c] and C_GREY_DARK or C_WHITE)
    draw_rect(x1,y1,x2,y2,done[r][c] and C_GREEN or C_YELLOW,2)
    draw_icon(x1,y1,vals[r][c])
  else
    box(x1,y1,x2,y2,C_BLUE_DARK)
    draw_rect(x1,y1,x2,y2,C_BLUE_LIGHT,1)
    draw_rect(x1+5,y1+5,x2-5,y2-5,C_BLUE,1)
    draw_string(x1+19,y1+14,"?",C_BLUE_LIGHT,C_BLUE_DARK,1,1)
  end
  if c==cx and r==cy then draw_rect(x1-2,y1-2,x2+2,y2+2,C_YELLOW,2)
  else draw_rect(x1-2,y1-2,x2+2,y2+2,C_BLACK,2) end
end

local function draw_hud()
  local sx=OX+4*(CW+GAP)+14
  box(sx,OY,W-8,H-12,C_BLACK)
  draw_string(sx,OY+6,"MEMORY",C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+34,"PAIRS:"..tostring(pairs_ok).."/8",C_GREEN_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+56,"MOVES:"..tostring(moves).."  ",C_YELLOW,C_BLACK,1,1)
  if pairs_ok==8 then draw_string(sx,OY+88,"ALL CLEAR!",C_YELLOW,C_BLACK,1,1) end
  draw_string(sx,OY+126,"SET :FLIP",C_WHITE,C_BLACK,1,1)
  draw_string(sx,OY+144,"DISP:NEW",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+162,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  local deck={}
  for i=1,8 do deck[#deck+1]=i;deck[#deck+1]=i end
  for i=16,2,-1 do local j=math.random(1,i); local t=deck[i];deck[i]=deck[j];deck[j]=t end
  vals={};open={};done={}
  local k=1
  for r=1,4 do
    vals[r]={};open[r]={};done[r]={}
    for c=1,4 do vals[r][c]=deck[k];open[r][c]=false;done[r][c]=false;k=k+1 end
  end
  cx=1;cy=1;p1c=0;p1r=0;moves=0;pairs_ok=0
  for r=1,4 do for c=1,4 do draw_card(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("display") then reset()
  elseif pairs_ok==8 then
    if is_key("set") then reset() end
  else
    local oc,orw=cx,cy
    if is_key("left") and cx>1 then cx=cx-1
    elseif is_key("right") and cx<4 then cx=cx+1
    elseif is_key("up") and cy>1 then cy=cy-1
    elseif is_key("down") and cy<4 then cy=cy+1
    elseif is_key("set") and (not done[cy][cx]) and (not open[cy][cx]) then
      open[cy][cx]=true; draw_card(cx,cy)
      if p1c==0 then
        p1c=cx;p1r=cy
      else
        moves=moves+1
        if vals[p1r][p1c]==vals[cy][cx] then
          done[p1r][p1c]=true;done[cy][cx]=true;pairs_ok=pairs_ok+1
          draw_card(p1c,p1r);draw_card(cx,cy)
        else
          sleep(520)
          open[p1r][p1c]=false;open[cy][cx]=false
          draw_card(p1c,p1r);draw_card(cx,cy)
        end
        p1c=0;p1r=0;draw_hud()
      end
    end
    if oc~=cx or orw~=cy then draw_card(oc,orw); draw_card(cx,cy) end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 10. WHACK-A-MOLE 3x3 (Turf burrows, cute pixel moles + golden bonus, 30s rush)
# ------------------------------------------------------------------------------
GAME_WHACK_LUA = (
    "--[[\n@title WHACK MOLE\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local CW,CH=72,58
local OX=(W>=420) and 28 or 14
local OY=34
local cx,cy,mc,mr,mgold,score,t_end,over

local function draw_hole(c,r)
  local x1,y1=OX+(c-1)*CW,OY+(r-1)*CH
  local mx,my=x1+CW/2,y1+CH/2
  box(x1+2,y1+2,x1+CW-3,y1+CH-3,C_GREEN)
  draw_ellipse_filled(mx,my+12,24,10,C_GREY_DARK)
  draw_ellipse_filled(mx,my+12,20,7,C_BLACK)
  if c==mc and r==mr then
    local body=mgold and C_YELLOW or C_YELLOW_DARK
    local ear=mgold and C_YELLOW_LIGHT or C_GREY
    draw_ellipse_filled(mx-11,my-6,5,5,ear)
    draw_ellipse_filled(mx+11,my-6,5,5,ear)
    draw_ellipse_filled(mx,my+2,15,14,body)
    box(mx-6,my-4,mx-3,my-1,C_BLACK)
    box(mx+3,my-4,mx+6,my-1,C_BLACK)
    draw_ellipse_filled(mx,my+3,5,3,C_RED_LIGHT)
  end
  if c==cx and r==cy then draw_rect(x1+2,y1+2,x1+CW-3,y1+CH-3,C_YELLOW,2)
  else draw_rect(x1+2,y1+2,x1+CW-3,y1+CH-3,C_GREEN_DARK,2) end
end

local function pop_mole()
  local omc,omr=mc,mr
  mc=math.random(1,3);mr=math.random(1,3)
  mgold=(math.random(1,5)==1)
  if omc>0 then draw_hole(omc,omr) end
  draw_hole(mc,mr)
end

local function draw_hud(rem)
  local sx=OX+CW*3+14
  if sx+96<=W then
    box(sx,OY,W-8,H-12,C_BLACK)
    draw_string(sx,OY+4,"WHACK!",C_YELLOW,C_BLACK,1,1)
    draw_string(sx,OY+32,"SCORE",C_GREY_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+50,tostring(score).."   ",C_WHITE,C_BLACK,1,1)
    draw_string(sx,OY+82,"TIME:"..tostring(rem).."s ",(rem<=5) and C_RED or C_GREEN_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+120,"SET:HIT",C_YELLOW,C_BLACK,1,1)
    draw_string(sx,OY+140,"MENU:OUT",C_GREY,C_BLACK,1,1)
  else
    draw_string(14,8,"SCORE:"..tostring(score).."  TIME:"..tostring(rem).."s  ",C_YELLOW,C_BLACK,1,1)
  end
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_string(OX,8,"WHACK-A-MOLE  SET:HIT  MENU:OUT",C_GREEN_LIGHT,C_BLACK,1,1)
  cx=2;cy=2;mc=0;mr=0;mgold=false;score=0;over=false
  t_end=get_tick_count()+30000
  for r=1,3 do for c=1,3 do draw_hole(c,r) end end
  pop_mole(); draw_hud(30)
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
local next_pop=get_tick_count()+950
while true do
  wait_click(65)
  if is_key("menu") then break
  elseif over then
    if is_key("set") then reset();next_pop=get_tick_count()+950 end
  else
    local now=get_tick_count()
    local rem=(t_end-now)/1000
    if rem<=0 then
      rem=0;over=true;draw_hud(0)
      box(OX+18,OY+64,OX+CW*3-18,OY+116,C_BLACK)
      draw_rect(OX+18,OY+64,OX+CW*3-18,OY+116,C_YELLOW,2)
      draw_string(OX+40,OY+72,"TIME UP! S:"..tostring(score),C_YELLOW,C_BLACK,1,1)
      draw_string(OX+52,OY+94,"SET:PLAY AGAIN",C_WHITE,C_BLACK,1,1)
    else
      local oc,orw=cx,cy
      if is_key("left") and cx>1 then cx=cx-1
      elseif is_key("right") and cx<3 then cx=cx+1
      elseif is_key("up") and cy>1 then cy=cy-1
      elseif is_key("down") and cy<3 then cy=cy+1
      elseif is_key("set") then
        if cx==mc and cy==mr then
          score=score+(mgold and 30 or 10)
          local x1,y1=OX+(cx-1)*CW,OY+(cy-1)*CH
          box(x1+10,y1+10,x1+CW-10,y1+CH-10,C_YELLOW_LIGHT)
          sleep(60)
          pop_mole()
          next_pop=now+math.max(480,950-score*2)
        end
      end
      if oc~=cx or orw~=cy then draw_hole(oc,orw); draw_hole(cx,cy) end
      if now>=next_pop then
        pop_mole()
        next_pop=now+math.max(480,950-score*2)
      end
      draw_hud(rem)
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

PUZZLE_LUA_GAMES: Dict[str, str] = {
    "GAME_MINE.LUA": GAME_MINE_LUA,
    "GAME_MATCH.LUA": GAME_MATCH_LUA,
    "GAME_GOMOKU.LUA": GAME_GOMOKU_LUA,
    "GAME_MEMORY.LUA": GAME_MEMORY_LUA,
    "GAME_WHACK.LUA": GAME_WHACK_LUA,
}

PUZZLE_GAMES_CATALOG: List[dict] = [
    {
        "id": "game_mine",
        "filename": "GAME_MINE.LUA",
        "name": "经典扫雷",
        "desc": "10×8 立体凸起方格、首击必安全、零区自动展开与红旗插旗标记。",
        "controls": "方向键移动 · SET 翻开 · DISP 插旗 · MENU 退出",
    },
    {
        "id": "game_match",
        "filename": "GAME_MATCH.LUA",
        "name": "宝石消消乐",
        "desc": "6×6 五色几何像素宝石，支持交换消除、重力下落与连锁加分。",
        "controls": "方向键选格 · SET 选中/交换 · DISP 新局 · MENU 退出",
    },
    {
        "id": "game_gomoku",
        "filename": "GAME_GOMOKU.LUA",
        "name": "五子棋人机",
        "desc": "11×11 木纹棋盘与高光黑白子，内置攻防估值 AI 自动堵三冲四。",
        "controls": "方向键移动 · SET 落子 · DISP 新局 · MENU 退出",
    },
    {
        "id": "game_memory",
        "filename": "GAME_MEMORY.LUA",
        "name": "翻牌配对",
        "desc": "4×4 复古卡背翻牌记忆挑战，内置 8 种像素几何图案。",
        "controls": "方向键选牌 · SET 翻牌 · DISP 新局 · MENU 退出",
    },
    {
        "id": "game_whack",
        "filename": "GAME_WHACK.LUA",
        "name": "像素打地鼠",
        "desc": "3×3 草地洞穴 30 秒限时挑战，含高分金色地鼠与渐进加速。",
        "controls": "方向键移锤 · SET 敲击 · MENU 退出",
    },
]
