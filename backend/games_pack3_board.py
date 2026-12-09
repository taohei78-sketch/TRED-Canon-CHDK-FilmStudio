"""
5 brand-new polished CHDK Strategy & Brain Mini-Games (Pack 3):
  6. GAME_OTHELLO.LUA   - Othello 8x8 vs corner-aware AI (emerald felt + legal move hints)
  7. GAME_SLIDE15.LUA   - 15-Puzzle Slider (guaranteed solvable beveled numbered tiles)
  8. GAME_LIGHTS.LUA    - Lights Out 5x5 (progressive solvable cyber-glow matrix)
  9. GAME_MAZE.LUA      - Procedural Maze Runner (iterative DFS random 15x11 dungeon)
 10. GAME_BLACKJACK.LUA - Casino Blackjack (emerald table, white playing cards, chips & dealer AI)
100% pure ASCII, integer-only Lua 5.1, DIGIC 6+ centered viewport, zero flicker, clean restore().
"""
from __future__ import annotations

from typing import Dict, List

from .games_arcade import _VP_HDR

# ------------------------------------------------------------------------------
# 16. OTHELLO 8x8 VS AI (Emerald felt, legal-move yellow dots, corner-smart AI)
# ------------------------------------------------------------------------------
GAME_OTHELLO_LUA = (
    "--[[\n@title OTHELLO AI\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''local N,CS=8,25
local OX=(W>=420) and 34 or 16
local OY=20
local DIRS={{1,0},{-1,0},{0,1},{0,-1},{1,1},{1,-1},{-1,1},{-1,-1}}
local bd,cx,cy,over

local function get_flips(c,r,who)
  if bd[r][c]~=0 then return {} end
  local opp=3-who
  local flips={}
  for i=1,8 do
    local dx,dy=DIRS[i][1],DIRS[i][2]
    local tmp={}
    local nc,nr=c+dx,r+dy
    while nc>=1 and nc<=N and nr>=1 and nr<=N and bd[nr][nc]==opp do
      tmp[#tmp+1]={nc,nr}; nc=nc+dx; nr=nr+dy
    end
    if #tmp>0 and nc>=1 and nc<=N and nr>=1 and nr<=N and bd[nr][nc]==who then
      for k=1,#tmp do flips[#flips+1]=tmp[k] end
    end
  end
  return flips
end

local function has_any_move(who)
  for r=1,N do for c=1,N do if #get_flips(c,r,who)>0 then return true end end end
  return false
end

local function draw_cell(c,r)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local x2,y2=x1+CS-1,y1+CS-1
  box(x1,y1,x2,y2,C_GREEN_DARK)
  draw_rect(x1,y1,x2,y2,C_GREEN,1)
  local mx,my=x1+CS/2,y1+CS/2
  local v=bd[r][c]
  if v==1 then
    draw_ellipse_filled(mx,my,9,9,C_BLACK)
    box(mx-4,my-4,mx-2,my-2,C_GREY)
  elseif v==2 then
    draw_ellipse_filled(mx,my,9,9,C_WHITE)
    box(mx-4,my-4,mx-2,my-2,C_YELLOW_LIGHT)
  elseif #get_flips(c,r,1)>0 then
    box(mx-2,my-2,mx+2,my+2,C_YELLOW)
  end
  if c==cx and r==cy then draw_rect(x1+1,y1+1,x2-1,y2-1,C_YELLOW,2) end
end

local function draw_all()
  for r=1,N do for c=1,N do draw_cell(c,r) end end
end

local function draw_hud()
  local bc,wc=0,0
  for r=1,N do for c=1,N do if bd[r][c]==1 then bc=bc+1 elseif bd[r][c]==2 then wc=wc+1 end end end
  local sx=OX+N*CS+16
  box(sx,OY,W-8,H-12,C_BLACK)
  draw_string(sx,OY+4,"OTHELLO",C_GREEN_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+32,"BLK:"..tostring(bc).."  ",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+52,"WHT:"..tostring(wc).."  ",C_WHITE,C_BLACK,1,1)
  if over then
    local msg=(bc>wc) and "YOU WIN!" or ((wc>bc) and "CPU WIN!" or "DRAW!")
    draw_string(sx,OY+82,msg,C_YELLOW,C_BLACK,1,1)
  else
    draw_string(sx,OY+82,"YOUR TURN",C_YELLOW,C_BLACK,1,1)
  end
  draw_string(sx,OY+122,"SET :PUT",C_WHITE,C_BLACK,1,1)
  draw_string(sx,OY+140,"DISP:NEW",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+158,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function ai_turn()
  local best_s,bc,br,bfl=-999,0,0,nil
  for r=1,N do
    for c=1,N do
      local fl=get_flips(c,r,2)
      if #fl>0 then
        local s=#fl*4
        if (c==1 or c==N) and (r==1 or r==N) then s=s+50
        elseif c==1 or c==N or r==1 or r==N then s=s+10 end
        if s>best_s then best_s=s;bc=c;br=r;bfl=fl end
      end
    end
  end
  if bc>0 then
    bd[br][bc]=2
    for i=1,#bfl do bd[bfl[i][2]][bfl[i][1]]=2 end
  end
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(OX-2,OY-2,OX+N*CS+1,OY+N*CS+1,C_GREEN_LIGHT,2)
  bd={}
  for r=1,N do bd[r]={0,0,0,0,0,0,0,0} end
  bd[4][4]=2; bd[5][5]=2; bd[4][5]=1; bd[5][4]=1
  cx=4; cy=3; over=false
  draw_all(); draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("display") then reset()
  elseif over then
    if is_key("set") then reset() end
  else
    local oc,orw=cx,cy
    if is_key("left") and cx>1 then cx=cx-1
    elseif is_key("right") and cx<N then cx=cx+1
    elseif is_key("up") and cy>1 then cy=cy-1
    elseif is_key("down") and cy<N then cy=cy+1
    elseif is_key("set") then
      local fl=get_flips(cx,cy,1)
      if #fl>0 then
        bd[cy][cx]=1
        for i=1,#fl do bd[fl[i][2]][fl[i][1]]=1 end
        draw_all(); draw_hud(); sleep(220)
        while has_any_move(2) do
          ai_turn(); draw_all(); draw_hud()
          if has_any_move(1) then break end
          sleep(220)
        end
        if (not has_any_move(1)) and (not has_any_move(2)) then over=true; draw_hud() end
      end
    end
    if oc~=cx or orw~=cy then draw_cell(oc,orw); draw_cell(cx,cy) end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 17. 15-PUZZLE SLIDER (Warm ivory/amber beveled numbered tiles, always solvable)
# ------------------------------------------------------------------------------
GAME_SLIDE15_LUA = (
    "--[[\n@title SLIDE 15\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local CS,GAP=46,4
local BW=4*CS+5*GAP
local OX=(W>=420) and 34 or 16
local OY=(H-BW)/2
local bd,ec,er,moves,won

local function draw_tile(c,r)
  local x1=OX+GAP+(c-1)*(CS+GAP)
  local y1=OY+GAP+(r-1)*(CS+GAP)
  local x2,y2=x1+CS-1,y1+CS-1
  local v=bd[r][c]
  if v==0 then
    box(x1,y1,x2,y2,C_BLACK)
  else
    local right_pos=(v==(r-1)*4+c)
    local bg=right_pos and C_GREEN_LIGHT or C_YELLOW_LIGHT
    local dk=right_pos and C_GREEN_DARK or C_YELLOW_DARK
    box(x1,y1,x2,y2,bg)
    draw_line(x1,y1,x2,y1,C_WHITE)
    draw_line(x1,y1,x1,y2,C_WHITE)
    draw_line(x1,y2,x2,y2,dk)
    draw_line(x2,y1,x2,y2,dk)
    local s=tostring(v)
    draw_string(x1+(CS-#s*16)/2,y1+8,s,C_BLACK,bg,2,2)
  end
end

local function draw_hud()
  local sx=OX+BW+18
  box(sx,OY,W-8,H-12,C_BLACK)
  draw_string(sx,OY+6,"15-PUZZLE",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+38,"MOVES",C_GREY_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+56,tostring(moves).."   ",C_WHITE,C_BLACK,1,1)
  if won then draw_string(sx,OY+88,"SOLVED!",C_GREEN_LIGHT,C_BLACK,1,1) end
  draw_string(sx,OY+124,"DIR :SLIDE",C_WHITE,C_BLACK,1,1)
  draw_string(sx,OY+142,"SET :NEW",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+160,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function check_solved()
  local k=1
  for r=1,4 do
    for c=1,4 do
      local want=(k==16) and 0 or k
      if bd[r][c]~=want then return false end
      k=k+1
    end
  end
  return true
end

local function slide_from(sc,sr)
  if sc<1 or sc>4 or sr<1 or sr>4 then return false end
  bd[er][ec]=bd[sr][sc]; bd[sr][sc]=0
  local oec,oer=ec,er; ec,er=sc,sr
  return true,oec,oer
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  box(OX,OY,OX+BW,OY+BW,C_GREY_DARK)
  draw_rect(OX,OY,OX+BW,OY+BW,C_YELLOW_DARK,2)
  bd={}
  local k=1
  for r=1,4 do
    bd[r]={}
    for c=1,4 do bd[r][c]=(k==16) and 0 or k; k=k+1 end
  end
  ec,er=4,4; moves=0; won=false
  -- Guaranteed solvable scramble via 90 valid random moves
  local dirs={{1,0},{-1,0},{0,1},{0,-1}}
  for i=1,90 do
    local d=dirs[math.random(1,4)]
    slide_from(ec+d[1],er+d[2])
  end
  for r=1,4 do for c=1,4 do draw_tile(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("set") then reset()
  elseif not won then
    local ok,oc,orw=false,0,0
    if is_key("left") then ok,oc,orw=slide_from(ec+1,er)
    elseif is_key("right") then ok,oc,orw=slide_from(ec-1,er)
    elseif is_key("up") then ok,oc,orw=slide_from(ec,er+1)
    elseif is_key("down") then ok,oc,orw=slide_from(ec,er-1) end
    if ok then
      moves=moves+1
      draw_tile(oc,orw); draw_tile(ec,er)
      if check_solved() then won=true end
      draw_hud()
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 18. LIGHTS OUT 5x5 (Cyber glowing matrix, guaranteed solvable progressive stages)
# ------------------------------------------------------------------------------
GAME_LIGHTS_LUA = (
    "--[[\n@title LIGHTS OUT\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local N,CS,GAP=5,36,4
local BW=N*CS+(N+1)*GAP
local OX=(W>=420) and 34 or 16
local OY=(H-BW)/2
local grid,cx,cy,lvl,moves,won

local function draw_cell(c,r)
  local x1=OX+GAP+(c-1)*(CS+GAP)
  local y1=OY+GAP+(r-1)*(CS+GAP)
  local x2,y2=x1+CS-1,y1+CS-1
  if grid[r][c] then
    box(x1,y1,x2,y2,C_YELLOW)
    box(x1+5,y1+5,x2-5,y2-5,C_YELLOW_LIGHT)
    draw_rect(x1,y1,x2,y2,C_WHITE,1)
  else
    box(x1,y1,x2,y2,C_BLUE_DARK)
    draw_rect(x1,y1,x2,y2,C_GREY_DARK,1)
    box(x1+14,y1+14,x2-14,y2-14,C_BLACK)
  end
  if c==cx and r==cy then draw_rect(x1-2,y1-2,x2+2,y2+2,C_RED_LIGHT,2)
  else draw_rect(x1-2,y1-2,x2+2,y2+2,C_BLACK,2) end
end

local function toggle_plus(c,r,redraw)
  local pts={{c,r},{c-1,r},{c+1,r},{c,r-1},{c,r+1}}
  for i=1,5 do
    local pc,pr=pts[i][1],pts[i][2]
    if pc>=1 and pc<=N and pr>=1 and pr<=N then
      grid[pr][pc]=not grid[pr][pc]
      if redraw then draw_cell(pc,pr) end
    end
  end
end

local function is_clear()
  for r=1,N do for c=1,N do if grid[r][c] then return false end end end
  return true
end

local function draw_hud()
  local sx=OX+BW+18
  box(sx,OY,W-8,H-12,C_BLACK)
  draw_string(sx,OY+4,"LIGHTS OUT",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+32,"STAGE "..tostring(lvl),C_BLUE_LIGHT,C_BLACK,1,1)
  draw_string(sx,OY+54,"MOVES:"..tostring(moves).."  ",C_WHITE,C_BLACK,1,1)
  if won then
    draw_string(sx,OY+84,"CLEARED!",C_GREEN_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+102,"SET:NEXT",C_YELLOW,C_BLACK,1,1)
  else
    draw_string(sx,OY+84,"TURN ALL",C_GREY_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+100,"LIGHTS OFF",C_GREY_LIGHT,C_BLACK,1,1)
  end
  draw_string(sx,OY+136,"SET :FLIP",C_YELLOW,C_BLACK,1,1)
  draw_string(sx,OY+154,"DISP:NEW",C_GREY,C_BLACK,1,1)
  draw_string(sx,OY+172,"MENU:OUT",C_GREY,C_BLACK,1,1)
end

local function load_stage()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(OX-1,OY-1,OX+BW+1,OY+BW+1,C_BLUE_LIGHT,1)
  grid={}
  for r=1,N do grid[r]={false,false,false,false,false} end
  local steps=3+lvl
  if steps>14 then steps=14 end
  for i=1,steps do toggle_plus(math.random(1,N),math.random(1,N),false) end
  if is_clear() then toggle_plus(3,3,false) end
  cx=3;cy=3;moves=0;won=false
  for r=1,N do for c=1,N do draw_cell(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
lvl=1; load_stage()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("display") then load_stage()
  elseif won then
    if is_key("set") then lvl=lvl+1; load_stage() end
  else
    local oc,orw=cx,cy
    if is_key("left") and cx>1 then cx=cx-1
    elseif is_key("right") and cx<N then cx=cx+1
    elseif is_key("up") and cy>1 then cy=cy-1
    elseif is_key("down") and cy<N then cy=cy+1
    elseif is_key("set") then
      toggle_plus(cx,cy,true); moves=moves+1
      if is_clear() then won=true end
      draw_hud()
    end
    if oc~=cx or orw~=cy then draw_cell(oc,orw); draw_cell(cx,cy) end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 19. PROCEDURAL MAZE RUNNER (Random iterative-DFS dungeon maze + gold exit)
# ------------------------------------------------------------------------------
GAME_MAZE_LUA = (
    "--[[\n@title MAZE ESCAPE\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local COLS,ROWS,CS=15,11,18
local OX=(W>=420) and 38 or 14
local OY=22
local mz,vis,px,py,lvl,steps,won

local function draw_cell(c,r)
  local x1,y1=OX+(c-1)*CS,OY+(r-1)*CS
  local x2,y2=x1+CS-1,y1+CS-1
  if mz[r][c]==1 then
    box(x1,y1,x2,y2,C_GREY_DARK)
    draw_line(x1,y1,x2,y1,C_GREY)
    draw_line(x1,y1,x1,y2,C_GREY)
  else
    box(x1,y1,x2,y2,C_BLACK)
    if vis[r][c] then box(x1+7,y1+7,x1+10,y1+10,C_GREEN_DARK) end
  end
  if c==COLS-1 and r==ROWS-1 then
    box(x1+3,y1+3,x2-3,y2-3,C_YELLOW)
    box(x1+6,y1+6,x2-6,y2-6,C_WHITE)
  end
  if c==px and r==py then
    draw_ellipse_filled(x1+9,y1+9,6,6,C_BLUE_LIGHT)
    box(x1+7,y1+6,x1+9,y1+8,C_WHITE)
  end
end

local function gen_maze()
  mz={}; vis={}
  for r=1,ROWS do
    mz[r]={}; vis[r]={}
    for c=1,COLS do mz[r][c]=1; vis[r][c]=false end
  end
  -- Iterative DFS recursive-backtracker (100% solvable, zero stack overflow!)
  local st={{2,2}}
  mz[2][2]=0
  local dirs={{2,0},{-2,0},{0,2},{0,-2}}
  while #st>0 do
    local top=st[#st]
    local c,r=top[1],top[2]
    local nb={}
    for i=1,4 do
      local nc,nr=c+dirs[i][1],r+dirs[i][2]
      if nc>=2 and nc<=COLS-1 and nr>=2 and nr<=ROWS-1 and mz[nr][nc]==1 then
        nb[#nb+1]={nc,nr,c+dirs[i][1]/2,r+dirs[i][2]/2}
      end
    end
    if #nb>0 then
      local pick=nb[math.random(1,#nb)]
      mz[pick[4]][pick[3]]=0
      mz[pick[2]][pick[1]]=0
      st[#st+1]={pick[1],pick[2]}
    else
      table.remove(st)
    end
  end
  mz[ROWS-1][COLS-1]=0
end

local function draw_hud()
  local sx=OX+COLS*CS+14
  if sx+90<=W then
    box(sx,OY,W-6,H-12,C_BLACK)
    draw_string(sx,OY+4,"MAZE RUN",C_BLUE_LIGHT,C_BLACK,1,1)
    draw_string(sx,OY+32,"FLOOR "..tostring(lvl),C_YELLOW,C_BLACK,1,1)
    draw_string(sx,OY+54,"STEPS:"..tostring(steps).." ",C_WHITE,C_BLACK,1,1)
    if won then
      draw_string(sx,OY+84,"ESCAPED!",C_GREEN_LIGHT,C_BLACK,1,1)
      draw_string(sx,OY+102,"SET:NEXT",C_YELLOW,C_BLACK,1,1)
    end
    draw_string(sx,OY+138,"DIR:WALK",C_GREY,C_BLACK,1,1)
    draw_string(sx,OY+156,"SET:NEW",C_GREY,C_BLACK,1,1)
    draw_string(sx,OY+174,"MENU:OUT",C_GREY,C_BLACK,1,1)
  else
    draw_string(14,4,"MAZE F"..tostring(lvl).." S:"..tostring(steps).." MENU:OUT  ",C_YELLOW,C_BLACK,1,1)
  end
end

local function reset()
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(OX-2,OY-2,OX+COLS*CS+1,OY+ROWS*CS+1,C_BLUE_LIGHT,2)
  gen_maze()
  px,py=2,2; steps=0; won=false; vis[2][2]=true
  for r=1,ROWS do for c=1,COLS do draw_cell(c,r) end end
  draw_hud()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
lvl=1; reset()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif is_key("set") then
    if won then lvl=lvl+1 end
    reset()
  elseif not won then
    local nc,nr=px,py
    if is_key("left") then nc=px-1
    elseif is_key("right") then nc=px+1
    elseif is_key("up") then nr=py-1
    elseif is_key("down") then nr=py+1 end
    if nc>=1 and nc<=COLS and nr>=1 and nr<=ROWS and mz[nr][nc]==0 then
      local ox,oy=px,py; px,py=nc,nr; vis[py][px]=true; steps=steps+1
      draw_cell(ox,oy); draw_cell(px,py)
      if px==COLS-1 and py==ROWS-1 then won=true end
      draw_hud()
    end
  end
end
restore();exit_alt();sleep(50)
'''
)

# ------------------------------------------------------------------------------
# 20. CASINO BLACKJACK 21 (Emerald felt table, crisp white playing cards, chips)
# ------------------------------------------------------------------------------
GAME_BLACKJACK_LUA = (
    "--[[\n@title BLACKJACK 21\n@chdk_version 1.3\n--]]\n"
    + _VP_HDR
    + r'''math.randomseed(get_tick_count())
local RANKS={"A","2","3","4","5","6","7","8","9","10","J","Q","K"}
local SUITS={"H","D","S","C"}
local chips,bet,ph,dh,phase,msg

local function draw_card(x,y,card,hidden)
  local cw,ch=44,62
  box(x+2,y+2,x+cw+2,y+ch+2,C_BLACK)
  if hidden then
    box(x,y,x+cw,y+ch,C_BLUE_DARK)
    draw_rect(x,y,x+cw,y+ch,C_WHITE,2)
    draw_rect(x+5,y+5,x+cw-5,y+ch-5,C_BLUE_LIGHT,1)
    draw_string(x+14,y+22,"??",C_YELLOW,C_BLUE_DARK,1,1)
  else
    box(x,y,x+cw,y+ch,C_WHITE)
    draw_rect(x,y,x+cw,y+ch,C_GREY,1)
    local is_red=(card.s<=2)
    local col=is_red and C_RED or C_BLACK
    draw_string(x+4,y+4,RANKS[card.r],col,C_WHITE,1,1)
    draw_string(x+4,y+20,SUITS[card.s],col,C_WHITE,1,1)
    draw_string(x+cw-16,y+ch-18,SUITS[card.s],col,C_WHITE,1,1)
    if is_red then draw_ellipse_filled(x+cw/2+2,y+ch/2+4,6,6,C_RED)
    else box(x+cw/2-4,y+ch/2-2,x+cw/2+8,y+ch/2+10,C_BLACK) end
  end
end

local function hand_val(h)
  local tot,aces=0,0
  for i=1,#h do
    local r=h[i].r
    if r==1 then tot=tot+11; aces=aces+1
    elseif r>=10 then tot=tot+10
    else tot=tot+r end
  end
  while tot>21 and aces>0 do tot=tot-10; aces=aces-1 end
  return tot
end

local function deal_card()
  return {r=math.random(1,13),s=math.random(1,4)}
end

local function paint()
  box(0,0,W-1,H-1,C_GREEN_DARK)
  draw_rect(4,4,W-5,H-5,C_YELLOW_DARK,2)
  box(6,6,W-7,26,C_BLACK)
  draw_string(12,8,"BLACKJACK 21",C_YELLOW,C_BLACK,1,1)
  draw_string(W/2-20,8,"$"..tostring(chips),C_GREEN_LIGHT,C_BLACK,1,1)
  draw_string(W-94,8,"BET $"..tostring(bet),C_WHITE,C_BLACK,1,1)

  -- Dealer row
  local dtxt=(phase==1) and "DEALER: ?" or ("DEALER: "..tostring(hand_val(dh)))
  draw_string(18,34,dtxt,C_YELLOW_LIGHT,C_GREEN_DARK,1,1)
  for i=1,#dh do draw_card(18+(i-1)*50,52,dh[i],phase==1 and i==2) end

  -- Player row
  draw_string(18,124,"YOU: "..tostring(hand_val(ph)),C_WHITE,C_GREEN_DARK,1,1)
  for i=1,#ph do draw_card(18+(i-1)*50,142,ph[i],false) end

  -- Status & Controls
  local rx=W-148
  box(rx,124,W-12,208,C_BLACK)
  draw_rect(rx,124,W-12,208,C_YELLOW,1)
  if phase==1 then
    draw_string(rx+10,132,"SET : HIT",C_YELLOW,C_BLACK,1,1)
    draw_string(rx+10,152,"DISP: STAND",C_GREEN_LIGHT,C_BLACK,1,1)
    draw_string(rx+10,172,"MENU: EXIT",C_GREY,C_BLACK,1,1)
  else
    draw_string(rx+10,132,msg,C_YELLOW,C_BLACK,1,1)
    draw_string(rx+10,154,"SET : DEAL",C_WHITE,C_BLACK,1,1)
    draw_string(rx+10,174,"^v  : BET",C_BLUE_LIGHT,C_BLACK,1,1)
  end
  draw_string(18,H-22,"SET:HIT/DEAL  DISP:STAND  UP/DN:BET  MENU:OUT",C_GREY_LIGHT,C_GREEN_DARK,1,1)
end

local function new_round()
  if chips<25 then chips=500 end
  if bet>chips then bet=chips end
  ph={deal_card(),deal_card()}
  dh={deal_card(),deal_card()}
  phase=1; msg=""
  if hand_val(ph)==21 then
    phase=2; chips=chips+bet+bet/2; msg="BLACKJACK!"
  end
  paint()
end

set_exit_key("menu");set_console_autoredraw(-1);set_draw_title_line(0);sleep(80)
chips=500; bet=50; new_round()
while true do
  wait_click(0)
  if is_key("menu") then break
  elseif phase==1 then
    if is_key("set") then
      ph[#ph+1]=deal_card()
      if hand_val(ph)>21 then
        phase=2; chips=chips-bet; msg="BUST! -"..tostring(bet)
      end
      paint()
    elseif is_key("display") then
      phase=2
      while hand_val(dh)<17 do dh[#dh+1]=deal_card() end
      local pv,dv=hand_val(ph),hand_val(dh)
      if dv>21 or pv>dv then chips=chips+bet; msg="YOU WIN +"..tostring(bet)
      elseif pv<dv then chips=chips-bet; msg="DEALER WIN"
      else msg="PUSH (TIE)" end
      paint()
    end
  else
    if is_key("up") and bet<200 and bet+25<=chips then bet=bet+25; paint()
    elseif is_key("down") and bet>25 then bet=bet-25; paint()
    elseif is_key("set") then new_round() end
  end
end
restore();exit_alt();sleep(50)
'''
)

PACK3_BOARD_LUA_GAMES: Dict[str, str] = {
    "GAME_OTHELLO.LUA": GAME_OTHELLO_LUA,
    "GAME_SLIDE15.LUA": GAME_SLIDE15_LUA,
    "GAME_LIGHTS.LUA": GAME_LIGHTS_LUA,
    "GAME_MAZE.LUA": GAME_MAZE_LUA,
    "GAME_BLACKJACK.LUA": GAME_BLACKJACK_LUA,
}

PACK3_BOARD_CATALOG: List[dict] = [
    {
        "id": "game_othello",
        "filename": "GAME_OTHELLO.LUA",
        "name": "黑白棋对战",
        "desc": "8×8 绿绒锦标赛棋盘、合法落子黄点提示与占角策略 AI。",
        "controls": "方向键选格 · SET 落子 · DISP 新局 · MENU 退出",
    },
    {
        "id": "game_slide15",
        "filename": "GAME_SLIDE15.LUA",
        "name": "华容道数字盘",
        "desc": "4×4 立体数字滑块拼图，保证可解洗牌，归位方块自动变绿。",
        "controls": "方向键滑动 · SET 新局 · MENU 退出",
    },
    {
        "id": "game_lights",
        "filename": "GAME_LIGHTS.LUA",
        "name": "熄灯谜题",
        "desc": "5×5 发光矩阵十字反转益智挑战，逐关递增难度且 100% 可解。",
        "controls": "方向键移动 · SET 翻转 · DISP 重开 · MENU 退出",
    },
    {
        "id": "game_maze",
        "filename": "GAME_MAZE.LUA",
        "name": "迷宫大逃脱",
        "desc": "每关随机生成全新 15×11 地牢迷宫，含走过路径足迹与金色出口。",
        "controls": "方向键探索 · SET 下一关/刷新 · MENU 退出",
    },
    {
        "id": "game_blackjack",
        "filename": "GAME_BLACKJACK.LUA",
        "name": "21 点纸牌",
        "desc": "经典绿绒牌桌与白底花色纸牌，支持加注、要牌、停牌与庄家 AI。",
        "controls": "SET 要牌/发牌 · DISP 停牌 · 上下加减注 · MENU 退出",
    },
]
