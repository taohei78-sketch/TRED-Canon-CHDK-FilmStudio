"""
TRED Secret Easter Eggs Module — 6 Interactive Pure-Lua CHDK Camera Experiences.
All 6 scripts are:
  - 100% pure ASCII (Simplified Chinese baked into flat 0-table CNF nibble string via cn_font_baker)
  - Integer-only Lua 5.1 (zero floats, zero math.floor/math.ceil)
  - Zero Native Calls, zero ROM writes, zero DCIM access
  - Auto-adapted to 360x240, 480x240, and DIGIC 6+ 640x480/720x480 centered viewport
  - DryOS REC & PLAY palette safe (C_BLACK canvas + C_RED / C_YELLOW / C_WHITE / C_GREY)
  - Every experience ends with the signature giant T R E D finale!
"""
from __future__ import annotations

from typing import Dict, List

from backend.camera_eggs_stories import (
    build_egg_36ex,
    build_egg_cat,
    build_egg_dust,
    build_egg_talk,
)
from backend.cn_font_baker import build_lua_cn_glyph_table, encode_cn_phrase_lua

# Minimalist, spoiler-free mystery metadata shown in TRED's secret vault UI
# Top 4 long-form (25-40s) interactive stories placed FIRST!
EASTER_EGGS_CATALOG: List[Dict[str, str]] = [
    {
        "id": "egg_dust",
        "code": "01",
        "name": "抽屉里的老伙计",
        "filename": "EGG_DUST.LUA",
        "tag": "35秒互动",
        "teaser": "十几年没人打开过，里面落了点灰。",
        "controls": "按 SET 擦灰 / 左右选择 · MENU 退出",
    },
    {
        "id": "egg_cat",
        "code": "02",
        "name": "雨夜的小白猫",
        "filename": "EGG_CAT.LUA",
        "tag": "35秒动画",
        "teaser": "下雨天路灯底下，纸箱里好像有动静。",
        "controls": "按 SET 互动拍照 · MENU 退出",
    },
    {
        "id": "egg_talk",
        "code": "03",
        "name": "老朋友聊两句",
        "filename": "EGG_TALK.LUA",
        "tag": "30秒对话",
        "teaser": "它刚醒过来，想问问你外头现在咋样了。",
        "controls": "左右键选择 · SET 回答 · MENU 退出",
    },
    {
        "id": "egg_36ex",
        "code": "04",
        "name": "一卷 36 张",
        "filename": "EGG_36EX.LUA",
        "tag": "30秒微电影",
        "teaser": "从早拍到晚，看看最后一张留给了谁。",
        "controls": "观赏放映 · SET 拍最后一张 · MENU 退出",
    },
    {
        "id": "egg_wakeup",
        "code": "05",
        "name": "机魂觉醒",
        "filename": "EGG_WAKE.LUA",
        "tag": "互动短片",
        "teaser": "它沉睡了十几年，似乎想和你握个手。",
        "controls": "按 SET / 快门互动 · MENU 退出",
    },
    {
        "id": "egg_cinema",
        "code": "06",
        "name": "35mm 放映厅",
        "filename": "EGG_FILM.LUA",
        "tag": "暗房动画",
        "teaser": "暗房灯灭，倒计时响起，看看镜头吐出了什么。",
        "controls": "观赏放映 · SET 重播 · MENU 退出",
    },
    {
        "id": "egg_darkroom",
        "code": "07",
        "name": "暗房显影术",
        "filename": "EGG_DARK.LUA",
        "tag": "实机光感",
        "teaser": "别只按按键，试着和相机的光线玩个小魔术。",
        "controls": "拍照档手捂镜头 2 秒（回放档长按 SET）",
    },
    {
        "id": "egg_pet",
        "code": "08",
        "name": "主板里的房客",
        "filename": "EGG_PET.LUA",
        "tag": "养成存档",
        "teaser": "听，你的老相机里面好像一直住着一个小家伙。",
        "controls": "上:摸头 右:喂卷 SET:自拍 下:举牌 MENU:退出",
    },
    {
        "id": "egg_letter",
        "code": "09",
        "name": "抽屉来信",
        "filename": "EGG_NOTE.LUA",
        "tag": "实机数据",
        "teaser": "每台相机读出的数据各不相同，只写给你的几句话。",
        "controls": "按 SET 快进/重播 · MENU 退出",
    },
    {
        "id": "egg_glitch",
        "code": "10",
        "name": "404 反转",
        "filename": "EGG_404.LUA",
        "tag": "整蛊惊喜",
        "teaser": "胆小的慎勾，1 秒后见分晓。",
        "controls": "观赏反转 · SET 重播 · MENU 退出",
    },
]

EASTER_EGGS_BY_ID: Dict[str, Dict[str, str]] = {e["id"]: e for e in EASTER_EGGS_CATALOG}


# ---------------------------------------------------------------------------
# Shared Lua Core Header: Viewport, Safe Palette, Flat CNF Chinese Renderer,
# Giant Pixel-Block T R E D Emblem + Multi-Burst Fireworks
# ---------------------------------------------------------------------------
_EGG_COMMON_HDR = r'''local C_BLACK,C_WHITE,C_RED,C_RED_DARK,C_RED_LIGHT=257,258,259,260,261
local C_GREEN,C_GREEN_DARK,C_GREEN_LIGHT=262,263,264
local C_BLUE,C_BLUE_DARK,C_BLUE_LIGHT=265,266,267
local C_GREY,C_GREY_DARK,C_GREY_LIGHT=268,269,270
local C_YELLOW,C_YELLOW_DARK,C_YELLOW_LIGHT,C_MAGENTA=271,272,273,275
local RW,RH=get_gui_screen_width(),get_gui_screen_height()
local VOX,VOY,W,H=0,0,RW,RH
if RW>480 or RH>260 then W=(RW>=480) and 480 or 360;H=240;VOX=(RW-W)/2;VOY=(RH-H)/2 end
if VOX>0 or VOY>0 then
  local _rf,_r,_l,_p,_s,_e,_ef=draw_rect_filled,draw_rect,draw_line,draw_pixel,draw_string,draw_ellipse,draw_ellipse_filled
  draw_rect_filled=function(a,b,c,d,e,f,g) _rf(a+VOX,b+VOY,c+VOX,d+VOY,e,f,g) end
  draw_rect=function(a,b,c,d,e,f) _r(a+VOX,b+VOY,c+VOX,d+VOY,e,f) end
  draw_line=function(a,b,c,d,e) _l(a+VOX,b+VOY,c+VOX,d+VOY,e) end
  draw_pixel=function(a,b,c) _p(a+VOX,b+VOY,c) end
  draw_string=function(a,b,c,d,e,f,g) _s(a+VOX,b+VOY,c,d,e,f,g) end
  draw_ellipse=function(a,b,c,d,e) _e(a+VOX,b+VOY,c,d,e) end
  draw_ellipse_filled=function(a,b,c,d,e) _ef(a+VOX,b+VOY,c,d,e) end
end
local CX=W/2
local _POSD=nil
if get_config_value and set_config_value then
  local _ok,_v=pcall(get_config_value,2001)
  if _ok then _POSD=_v; pcall(set_config_value,2001,0) end
end
local function box(x1,y1,x2,y2,c)
  if x2>=x1 and y2>=y1 then draw_rect_filled(x1,y1,x2,y2,c,c,1) end
end
local function sfx(id)
  if play_sound then pcall(play_sound,id) end
end
local function init_stage()
  set_exit_key("no_key")
  set_console_autoredraw(0)
  set_draw_title_line(0)
  if cls then pcall(cls) end
  sleep(150)
  draw_clear()
  box(0,0,W-1,H-1,C_BLACK)
end
function restore()
  pcall(release,"shoot_half")
  set_exit_key("shoot_full")
  draw_clear()
  if _POSD~=nil and set_config_value then pcall(set_config_value,2001,_POSD) end
  set_draw_title_line(1)
  set_console_autoredraw(1)
end
__CNF_DECL__
local function hex1(b) return (b>=65) and (b-55) or (b-48) end
local function draw_glyph(id,gx,gy,fg)
  local p=(id-1)*36+1
  for row=0,11 do
    local y=gy+row
    local m=(string.byte(CNF,p)-48)*256+(string.byte(CNF,p+1)-48)*16+(string.byte(CNF,p+2)-48)
    p=p+3
    if m>0 then
      local x,b,rs=0,2048,-1
      while b>=1 do
        if m>=b then m=m-b; if rs<0 then rs=x end
        elseif rs>=0 then
          if rs==x-1 then draw_pixel(gx+rs,y,fg) else draw_line(gx+rs,y,gx+x-1,y,fg) end
          rs=-1
        end
        x=x+1; b=b/2
      end
      if rs>=0 then
        if rs==11 then draw_pixel(gx+11,y,fg) else draw_line(gx+rs,y,gx+11,y,fg) end
      end
    end
  end
end
local function cn_w(s)
  local w,i,n=0,1,#s
  while i<=n do
    if string.byte(s,i)==126 and i+2<=n then w=w+13; i=i+3
    else w=w+8; i=i+1 end
  end
  return w
end
local function draw_cn(x,y,s,fg,bg)
  local cx,i,n=x,1,#s
  while i<=n do
    local b=string.byte(s,i)
    if b==126 and i+2<=n then
      local id=hex1(string.byte(s,i+1))*16+hex1(string.byte(s,i+2))
      draw_glyph(id,cx,y,fg)
      cx=cx+13; i=i+3
    else
      local j=i+1
      while j<=n and string.byte(s,j)~=126 do j=j+1 end
      local seg=string.sub(s,i,j-1)
      draw_string(cx,y-2,seg,fg,bg,1,1)
      cx=cx+#seg*8; i=j
    end
  end
end
local function draw_cn_c(y,s,fg,bg)
  draw_cn((W-cn_w(s))/2,y,s,fg,bg)
end
local function draw_sprockets(off)
  box(0,0,W-1,16,C_BLACK)
  box(0,H-17,W-1,H-1,C_BLACK)
  draw_line(0,17,W-1,17,C_RED)
  draw_line(0,H-18,W-1,H-18,C_YELLOW)
  local o=(off or 0)%24
  for x=-24+o,W,24 do
    if x>=2 and x+10<W-2 then
      box(x,4,x+10,12,C_GREY_DARK)
      box(x,H-13,x+10,H-5,C_GREY_DARK)
    end
  end
end
local function draw_tred_big(ox,oy,fg)
  -- Giant crisp block letters: T R E D (total 164x42, stroke=7)
  -- T (0..31)
  box(ox,oy,ox+31,oy+6,fg)
  box(ox+12,oy+7,ox+19,oy+41,fg)
  -- R (44..75)
  local rx=ox+44
  box(rx,oy,rx+6,oy+41,fg)
  box(rx+7,oy,rx+26,oy+6,fg)
  box(rx+24,oy+4,rx+30,oy+20,fg)
  box(rx+7,oy+18,rx+26,oy+23,fg)
  box(rx+16,oy+24,rx+23,oy+32,fg)
  box(rx+22,oy+31,rx+30,oy+41,fg)
  -- E (88..119)
  local ex=ox+88
  box(ex,oy,ex+6,oy+41,fg)
  box(ex+7,oy,ex+30,oy+6,fg)
  box(ex+7,oy+18,ex+25,oy+23,fg)
  box(ex+7,oy+35,ex+30,oy+41,fg)
  -- D (132..163)
  local dx=ox+132
  box(dx,oy,dx+6,oy+41,fg)
  box(dx+7,oy,dx+24,oy+6,fg)
  box(dx+23,oy+4,dx+30,oy+37,fg)
  box(dx+7,oy+35,dx+24,oy+41,fg)
end
local function draw_tred_badge(en_sub,cn_sub)
  local tx=CX-82
  local ty=68
  draw_tred_big(tx+2,ty+2,C_GREY_DARK)
  draw_tred_big(tx,ty,C_WHITE)
  -- Signature TRED red + amber double bar
  box(tx,ty+49,tx+114,ty+53,C_RED)
  box(tx+118,ty+49,tx+163,ty+53,C_YELLOW)
  if en_sub and #en_sub>0 then
    draw_string(CX-(#en_sub*4),ty+64,en_sub,C_YELLOW,C_BLACK,1,1)
  end
  if cn_sub and #cn_sub>0 then
    draw_cn_c(ty+86,cn_sub,C_WHITE,C_BLACK)
  end
end
local function run_fireworks_tred(en_sub,cn_sub,hint_cn)
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_tred_badge(en_sub,cn_sub)
  draw_cn_c(H-36,hint_cn,C_GREY_LIGHT,C_BLACK)
  local centers={
    {CX-110,54,C_RED},{CX+110,54,C_YELLOW},
    {CX-120,168,C_YELLOW},{CX+120,168,C_RED},
    {CX,40,C_WHITE}
  }
  local dirs={{-6,0},{6,0},{0,-5},{0,5},{-5,-4},{5,-4},{-5,4},{5,4},{-3,-6},{3,6},{-3,6},{3,-6}}
  local wave=0
  while true do
    wave=(wave%#centers)+1
    local bx,by,col=centers[wave][1],centers[wave][2],centers[wave][3]
    if bx<24 then bx=24 elseif bx>W-24 then bx=W-24 end
    sfx(4)
    local prev={}
    for step=1,7 do
      for i=1,#prev do
        local px,py=prev[i][1],prev[i][2]
        if py>19 and py<H-40 then box(px,py,px+2,py+2,C_BLACK) end
      end
      prev={}
      local c=(step>=6) and C_GREY_DARK or ((step%2==0) and C_WHITE or col)
      for i=1,#dirs do
        local px=bx+dirs[i][1]*step
        local py=by+dirs[i][2]*step+(step*step)/3
        if px>4 and px<W-6 and py>20 and py<H-42 then
          -- Never overwrite center TRED logo box
          if not (px>CX-88 and px<CX+88 and py>62 and py<130) then
            box(px,py,px+2,py+2,c)
            prev[#prev+1]={px,py}
          end
        end
      end
      wait_click(65)
      if is_key("menu") then return "exit" end
      if is_key("set") or is_key("shoot_half") or is_key("shoot_full") then return "replay" end
    end
    for i=1,#prev do
      local px,py=prev[i][1],prev[i][2]
      if py>19 and py<H-40 then box(px,py,px+2,py+2,C_BLACK) end
    end
    draw_tred_badge(en_sub,cn_sub)
  end
end
'''


def _compile_egg_script(title: str, phrases: Dict[str, str], body_template: str) -> str:
    """Compile one self-contained pure-ASCII Lua 5.1 Easter Egg script with baked CNF Chinese glyphs."""
    cnf_decl, char_to_id = build_lua_cn_glyph_table(phrases.values())
    code = (
        f"--[[\n@title {title}\n@chdk_version 1.3\n--]]\n"
        + _EGG_COMMON_HDR.replace("__CNF_DECL__", cnf_decl)
        + body_template
    )
    for token, text in phrases.items():
        encoded = encode_cn_phrase_lua(text, char_to_id)
        code = code.replace(f"__{token}__", encoded)
    return code


# ---------------------------------------------------------------------------
# 01. EGG_WAKE.LUA — 老相机“突然觉醒”反差短片 + 握手像素烟花 -> T R E D
# ---------------------------------------------------------------------------
def _build_egg_wakeup() -> str:
    phrases = {
        "CN_GREET": "你好！我还醒着。",
        "CN_SHAKE": "按 SET 或快门 握个手",
        "CN_SUB": "老相机永不落幕",
        "CN_HINT": "SET:重播  MENU:退出",
    }
    body = r'''
local function draw_eyes(pup_dx,pup_dy,blink)
  local ey=88
  local lx,rx=CX-48,CX+48
  box(lx-32,ey-28,lx+32,ey+28,C_BLACK)
  box(rx-32,ey-28,rx+32,ey+28,C_BLACK)
  if blink then
    box(lx-26,ey-2,lx+26,ey+3,C_WHITE)
    box(rx-26,ey-2,rx+26,ey+3,C_WHITE)
    return
  end
  -- Expressive glowing pixel eyes
  box(lx-24,ey-20,lx+24,ey+20,C_WHITE)
  box(lx-20,ey-24,lx+20,ey+24,C_WHITE)
  box(rx-24,ey-20,rx+24,ey+20,C_WHITE)
  box(rx-20,ey-24,rx+20,ey+24,C_WHITE)
  -- Pupils + bright catchlights
  local lp=lx+pup_dx
  local rp=rx+pup_dx
  local py=ey+pup_dy
  box(lp-9,py-9,lp+9,py+9,C_BLACK)
  box(rp-9,py-9,rp+9,py+9,C_BLACK)
  box(lp-5,py-6,lp-1,py-2,C_WHITE)
  box(rp-5,py-6,rp-1,py-2,C_WHITE)
  -- Warm pixel smile below eyes
  box(CX-14,ey+34,CX+14,ey+36,C_YELLOW)
  box(CX-18,ey+30,CX-14,ey+34,C_YELLOW)
  box(CX+14,ey+30,CX+18,ey+34,C_YELLOW)
end

local function play_show()
  box(0,0,W-1,H-1,C_BLACK)
  -- Act 1: Wake-up diagnostic terminal
  local logs={
    {"[BOOT] WAKE UP...",C_GREY_LIGHT},
    {"[CPU]  DIGIC HEARTBEAT: OK",C_GREEN_LIGHT},
    {"[CLK]  YEAR: 2010 -> 2026",C_YELLOW},
    {"[MEM]  SOUL FOUND: 100%",C_WHITE},
    {"[SYS]  I AM STILL ALIVE.",C_RED},
  }
  local lx=(W>=420) and 86 or 30
  for i=1,#logs do
    sfx(4)
    draw_string(lx,36+(i-1)*28,logs[i][1],logs[i][2],C_BLACK,1,1)
    wait_click(440)
    if is_key("menu") then return "exit" end
  end
  sleep(320)

  -- Act 2: CRT static snow flash
  sfx(5)
  for f=1,4 do
    box(0,0,W-1,H-1,C_BLACK)
    for k=1,28 do
      local sy=(k*7+f*19)%H
      local sx=(k*37+f*53)%(W-60)
      box(sx,sy,sx+48,sy+2,(k%3==0) and C_WHITE or C_GREY)
    end
    sleep(65)
  end

  -- Act 3: Blinking pixel eyes waiting for handshake
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_cn_c(150,__CN_GREET__,C_WHITE,C_BLACK)
  local poses={{0,0,false},{-8,0,false},{8,0,false},{0,0,true},{0,0,false},{0,-4,false},{0,0,true}}
  local pi=1
  local pulse=0
  while true do
    local p=poses[pi]
    draw_eyes(p[1],p[2],p[3])
    pi=(pi%#poses)+1
    pulse=pulse+1
    box(20,178,W-20,196,C_BLACK)
    draw_cn_c(180,__CN_SHAKE__,(pulse%2==0) and C_YELLOW or C_RED,C_BLACK)
    if p[3] then sfx(4) end
    wait_click(360)
    if is_key("menu") then return "exit" end
    if is_key("set") or is_key("shoot_half") or is_key("shoot_full") then break end
  end

  -- Handshake bright flash -> Fireworks -> TRED
  sfx(0)
  box(0,0,W-1,H-1,C_WHITE)
  sleep(110)
  return run_fireworks_tred("OLD CAMERA NEVER DIES",__CN_SUB__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return _compile_egg_script("TRED EGG: WAKE UP", phrases, body)


# ---------------------------------------------------------------------------
# 02. EGG_FILM.LUA — 35mm 放映厅（倒计时 + 像素相机吐拍立得显影 + 快门定格 TRED）
# ---------------------------------------------------------------------------
def _build_egg_cinema() -> str:
    phrases = {
        "CN_DEV": "暗房显影中...",
        "CN_DONE": "显影完成 · 35MM",
        "CN_SUB": "35mm 暗房放映厅",
        "CN_HINT": "SET:重播  MENU:退出",
    }
    body = r'''
local function draw_big_digit(d,ox,oy,col)
  -- Crisp 30x44 7-segment style digit (0..9)
  local segs={
    [1]={{22,0,29,43}},
    [2]={{0,0,29,6},{23,0,29,22},{0,19,29,25},{0,22,6,43},{0,37,29,43}},
    [3]={{0,0,29,6},{23,0,29,43},{4,19,29,25},{0,37,29,43}},
  }
  local s=segs[d]
  if not s then return end
  for i=1,#s do
    local r=s[i]
    box(ox+r[1],oy+r[2],ox+r[3],oy+r[4],col)
  end
end

local function draw_mini_cam(cx,cy)
  -- Classic matte retro camera icon at top
  box(cx-44,cy-22,cx+44,cy+22,C_GREY_DARK)
  draw_rect(cx-44,cy-22,cx+44,cy+22,C_WHITE,1)
  box(cx-44,cy-22,cx+44,cy-10,C_GREY)
  box(cx+22,cy-27,cx+34,cy-22,C_RED) -- red shutter button
  box(cx-34,cy-18,cx-18,cy-12,C_BLACK) -- viewfinder
  draw_ellipse_filled(cx,cy+4,16,16,C_BLACK)
  draw_ellipse(cx,cy+4,16,16,C_WHITE)
  draw_ellipse(cx,cy+4,10,10,C_YELLOW)
  box(cx-4,cy-2,cx-1,cy+1,C_WHITE)
end

local function draw_polaroid(px,py,stage)
  -- White Polaroid frame 96x106
  box(px,py,px+96,py+106,C_WHITE)
  local ix1,iy1,ix2,iy2=px+8,py+8,px+88,py+78
  if stage==0 then
    box(ix1,iy1,ix2,iy2,C_BLACK)
  elseif stage==1 then
    box(ix1,iy1,ix2,iy2,C_RED_DARK)
    box(ix1+16,iy1+20,ix2-16,iy2-14,C_BLACK)
  elseif stage==2 then
    box(ix1,iy1,ix2,iy2,C_GREY_DARK)
    draw_ellipse_filled(px+64,iy1+20,10,10,C_YELLOW)
    box(ix1,iy2-22,ix2,iy2,C_BLACK)
    box(ix1+10,iy2-32,ix1+42,iy2-22,C_BLACK)
  else
    -- Developed golden sunset + mountain + red sun silhouette
    box(ix1,iy1,ix2,iy1+28,C_RED)
    box(ix1,iy1+28,ix2,iy2-18,C_YELLOW)
    draw_ellipse_filled(px+48,iy1+30,12,12,C_WHITE)
    box(ix1,iy2-18,ix2,iy2,C_BLACK)
    box(ix1+8,iy2-28,ix1+34,iy2-18,C_BLACK)
    box(ix1+48,iy2-26,ix2-6,iy2-18,C_BLACK)
    draw_string(px+30,py+86,"35MM",C_BLACK,C_WHITE,1,1)
  end
end

local function play_show()
  -- Act 1: 35mm cinema countdown 3 -> 2 -> 1
  local scroll=0
  for num=3,1,-1 do
    sfx(4)
    for sub=1,4 do
      box(0,18,W-1,H-19,C_BLACK)
      draw_sprockets(scroll)
      scroll=scroll+6
      draw_ellipse(CX,120,58,58,C_GREY)
      draw_ellipse(CX,120,46,46,C_WHITE)
      draw_line(CX-68,120,CX+68,120,C_GREY_DARK)
      draw_line(CX,52,CX,188,C_GREY_DARK)
      -- Film scratch flash
      local sx=CX-90+((num*43+sub*29)%180)
      draw_line(sx,20,sx,H-20,C_GREY_DARK)
      draw_big_digit(num,CX-15,98,C_YELLOW)
      wait_click(170)
      if is_key("menu") then return "exit" end
    end
  end

  -- Act 2: Pixel camera snaps flash + ejects Polaroid + develops!
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_mini_cam(CX,52)
  sleep(350)
  sfx(0)
  box(0,0,W-1,H-1,C_WHITE)
  sleep(110)

  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_mini_cam(CX,50)
  -- Slide Polaroid slowly out of camera slot
  for step=1,5 do
    local py=70+step*5
    box(CX-52,72,CX+52,H-20,C_BLACK)
    draw_polaroid(CX-48,py,0)
    draw_mini_cam(CX,50)
    sfx(4)
    wait_click(130)
    if is_key("menu") then return "exit" end
  end

  -- Develop inside photo frame
  draw_cn_c(206,__CN_DEV__,C_RED,C_BLACK)
  for st=1,3 do
    wait_click(520)
    if is_key("menu") then return "exit" end
    draw_polaroid(CX-48,95,st)
    sfx(4)
  end
  box(20,204,W-20,220,C_BLACK)
  draw_cn_c(206,__CN_DONE__,C_YELLOW,C_BLACK)
  wait_click(900)
  if is_key("menu") then return "exit" end

  -- Act 3: Mechanical shutter blades close & snap open into T R E D
  sfx(1)
  for s=1,6 do
    local h=s*20
    box(0,0,W-1,h,C_GREY_DARK)
    box(0,H-h,W-1,H-1,C_GREY_DARK)
    draw_line(0,h,W-1,h,C_WHITE)
    draw_line(0,H-h,W-1,H-h,C_WHITE)
    sleep(45)
  end
  sleep(200)
  sfx(0)
  return run_fireworks_tred("35MM FILM CINEMA",__CN_SUB__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return _compile_egg_script("TRED EGG: 35MM CINEMA", phrases, body)


# ---------------------------------------------------------------------------
# 03. EGG_DARK.LUA — 物理捂镜头暗房显影术（真实光线传感器交互 + 回放档自动降级）
# ---------------------------------------------------------------------------
def _build_egg_darkroom() -> str:
    phrases = {
        "CN_TITLE": "暗房显影魔术",
        "CN_COVER": "用手捂住镜头 2 秒",
        "CN_ORSET": "(或长按 SET 键 2 秒)",
        "CN_PLAY": "长按 SET 键 2 秒显影",
        "CN_PLAY2": "(切拍照档可真手捂镜头)",
        "CN_RED": "暗房红灯亮起 正在显影...",
        "CN_KEEP": "继续捂住镜头...",
        "CN_OPEN": "显影完成！请松开手！",
        "CN_SUB": "光影已定格 · 暗房奇迹",
        "CN_HINT": "SET:再玩一次  MENU:退出",
    }
    body = r'''
local function read_bv_safe()
  if not get_bv96 then return nil end
  local ok,v=pcall(get_bv96)
  if ok and type(v)=="number" then return v end
  return nil
end

local function play_show()
  local is_rec=false
  if get_mode then
    local ok,m=pcall(get_mode)
    if ok and m then is_rec=true end
  end

  local base_bv=nil
  if is_rec then
    pcall(press,"shoot_half")
    sleep(280)
    base_bv=read_bv_safe()
  end

  -- Blank bright paper waiting for darkness
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_cn_c(26,__CN_TITLE__,C_YELLOW,C_BLACK)
  box(CX-92,50,CX+92,158,C_WHITE)
  box(CX-84,58,CX+84,150,C_GREY_LIGHT)
  if is_rec and base_bv~=nil then
    draw_cn_c(172,__CN_COVER__,C_WHITE,C_BLACK)
    draw_cn_c(192,__CN_ORSET__,C_GREY_LIGHT,C_BLACK)
  else
    draw_cn_c(172,__CN_PLAY__,C_WHITE,C_BLACK)
    draw_cn_c(192,__CN_PLAY2__,C_GREY_LIGHT,C_BLACK)
  end

  -- Phase 1: Wait for hand covering lens (real BV drop) OR SET held
  local prog=0
  local in_dark=false
  local dark_bv=base_bv or 0
  while prog<100 do
    local cur_bv=is_rec and read_bv_safe() or nil
    local covered=is_pressed("set")
    if cur_bv~=nil and base_bv~=nil then
      if (cur_bv<=base_bv-180) or (cur_bv<=-80) then
        covered=true
        if cur_bv<dark_bv then dark_bv=cur_bv end
      end
    end

    if covered then
      if not in_dark then
        in_dark=true
        -- Darkroom red safelight mode!
        box(0,18,W-1,H-19,C_BLACK)
        draw_rect(CX-94,48,CX+94,160,C_RED,2)
        box(CX-86,56,CX+86,152,C_BLACK)
        -- Red darkroom bulb icon top-right
        draw_ellipse_filled(CX+120,44,10,10,C_RED)
        draw_cn_c(26,__CN_RED__,C_RED,C_BLACK)
        sfx(4)
      end
      prog=prog+10
      if prog>100 then prog=100 end
      -- Gradual red silhouette developing inside frame
      local fh=(prog*86)/100
      box(CX-80,148-fh,CX+80,148,C_RED_DARK)
      if prog>=60 then
        draw_string(CX-56,96,"T R E D",C_RED,C_RED_DARK,2,2)
      end
      -- Progress bar
      box(CX-90,174,CX+90,186,C_GREY_DARK)
      box(CX-88,176,CX-88+(prog*176)/100,184,C_RED)
      draw_string(CX-16,194,tostring(prog).."% ",C_YELLOW,C_BLACK,1,1)
      if prog%20==0 then sfx(4) end
    else
      if in_dark then
        draw_cn_c(194,__CN_KEEP__,C_GREY_LIGHT,C_BLACK)
      end
    end

    wait_click(160)
    if is_key("menu") then
      pcall(release,"shoot_half")
      return "exit"
    end
  end

  -- Phase 2: Developed! Prompt user to uncover lens / release hand!
  sfx(5)
  box(20,168,W-20,214,C_BLACK)
  draw_cn_c(180,__CN_OPEN__,C_YELLOW,C_BLACK)
  local wait_ticks=0
  while wait_ticks<45 do
    wait_ticks=wait_ticks+1
    local cur_bv=is_rec and read_bv_safe() or nil
    local opened=false
    if is_rec and cur_bv~=nil and base_bv~=nil then
      if (cur_bv>=dark_bv+140) or (cur_bv>=base_bv-70) then opened=true end
      if (not is_pressed("set")) and wait_ticks>=8 and cur_bv>=base_bv-100 then opened=true end
    else
      if not is_pressed("set") then opened=true end
    end
    if opened then break end
    wait_click(120)
    if is_key("menu") then
      pcall(release,"shoot_half")
      return "exit"
    end
  end

  pcall(release,"shoot_half")
  -- Boom! Light floods in -> Bright flash -> T R E D finale
  sfx(0)
  box(0,0,W-1,H-1,C_WHITE)
  sleep(140)
  return run_fireworks_tred("DARKROOM MAGIC",__CN_SUB__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return _compile_egg_script("TRED EGG: DARKROOM", phrases, body)


# ---------------------------------------------------------------------------
# 04. EGG_PET.LUA — 主板里的房客（像素暗房电子宠物小猫：读真实时间/温度/电量 + 存档）
# ---------------------------------------------------------------------------
def _build_egg_pet() -> str:
    phrases = {
        "CN_EGG": "发现一枚主板里的神秘蛋...",
        "CN_HATCH": "破壳啦！我是暗房小猫！",
        "CN_LOWB": "好饿啊 电量低 快充电!",
        "CN_HOT": "芯片有点热 烫爪子啦!",
        "CN_NIGHT": "这么晚不睡 陪我拍夜景?",
        "CN_MORN": "早安! 今天光线很出片!",
        "CN_DAY": "状态满血! 带我去扫街吧!",
        "CN_PET": "呼噜呼噜~ 好喜欢你!",
        "CN_FEED": "啊呜! 35mm 胶卷真香!",
        "CN_SNAP": "咔嚓! 拍下小猫自拍!",
        "CN_SIGN": "给你举个牌: TRED!",
        "CN_BYE": "下次打开我还记得你哦!",
        "CN_BAR": "上:摸头 右:喂卷 SET:自拍 下:举牌 MENU:退",
        "CN_LV": "好感",
    }
    body = r'''
local SAVE_PATH="A/CHDK/DATA/TRED_PET.TXT"
local hatched,love,feeds=0,1,0

local function load_pet()
  pcall(function()
    local f=io.open(SAVE_PATH,"r")
    if not f then return end
    local s=f:read("*a") or ""
    f:close()
    local h,l,fd=string.match(s,"(%d+),(%d+),(%d+)")
    if h then hatched=tonumber(h) or 0 end
    if l then love=tonumber(l) or 1 end
    if fd then feeds=tonumber(fd) or 0 end
  end)
end

local function save_pet()
  pcall(function()
    local f=io.open(SAVE_PATH,"w")
    if not f then return end
    f:write(tostring(hatched)..","..tostring(love)..","..tostring(feeds))
    f:close()
  end)
end

local function read_hw()
  local hr,tc,mv=12,28,3900
  if get_time then
    local ok,v=pcall(get_time,"h")
    if ok and tonumber(v) then hr=tonumber(v) end
  end
  if get_temperature then
    local ok,v=pcall(get_temperature,1)
    if ok and type(v)=="number" and v>-20 and v<90 then tc=v
    else
      local ok0,v0=pcall(get_temperature,0)
      if ok0 and type(v0)=="number" and v0>-20 and v0<90 then tc=v0 end
    end
  end
  if get_vbatt then
    local ok,v=pcall(get_vbatt)
    if ok and type(v)=="number" and v>1000 then mv=v end
  end
  return hr,tc,mv
end

local function draw_bubble(cn_s,col)
  box(24,24,W-24,52,C_BLACK)
  draw_rect(26,24,W-26,50,col or C_GREY_LIGHT,1)
  draw_cn_c(31,cn_s,C_WHITE,C_BLACK)
end

local function draw_cat(cx,cy,mood,tail_dir)
  -- Clear pet stage cleanly
  box(cx-70,cy-42,cx+70,cy+46,C_BLACK)
  -- Wagging tail
  local tx=cx+30
  if tail_dir==0 then
    box(tx,cy+14,tx+14,cy+20,C_GREY_LIGHT)
    box(tx+10,cy+2,tx+16,cy+16,C_GREY_LIGHT)
  else
    box(tx,cy+16,tx+18,cy+22,C_GREY_LIGHT)
    box(tx+14,cy+8,tx+20,cy+18,C_GREY_LIGHT)
  end
  -- Plump pixel body + white paws
  box(cx-26,cy+8,cx+26,cy+34,C_WHITE)
  box(cx-22,cy+34,cx-8,cy+40,C_GREY_LIGHT)
  box(cx+8,cy+34,cx+22,cy+40,C_GREY_LIGHT)
  -- Signature TRED red collar scarf!
  box(cx-24,cy+6,cx+24,cy+12,C_RED)
  box(cx-3,cy+10,cx+3,cy+15,C_YELLOW)
  -- Round head + pointy ears
  box(cx-28,cy-22,cx+28,cy+6,C_WHITE)
  box(cx-26,cy-34,cx-12,cy-22,C_WHITE)
  box(cx+12,cy-34,cx+26,cy-22,C_WHITE)
  box(cx-22,cy-30,cx-15,cy-22,C_RED)
  box(cx+15,cy-30,cx+22,cy-22,C_RED)
  -- Whiskers
  draw_line(cx-38,cy-6,cx-28,cy-4,C_GREY)
  draw_line(cx-38,cy,cx-28,cy,C_GREY)
  draw_line(cx+28,cy-4,cx+38,cy-6,C_GREY)
  draw_line(cx+28,cy,cx+38,cy,C_GREY)
  -- Face expression
  if mood=="happy" then
    -- ^ ^ happy eyes + hearts
    draw_line(cx-18,cy-8,cx-13,cy-13,C_BLACK); draw_line(cx-13,cy-13,cx-8,cy-8,C_BLACK)
    draw_line(cx+8,cy-8,cx+13,cy-13,C_BLACK); draw_line(cx+13,cy-13,cx+18,cy-8,C_BLACK)
    box(cx-44,cy-30,cx-36,cy-22,C_RED)
    box(cx+36,cy-34,cx+44,cy-26,C_RED)
  elseif mood=="blink" then
    box(cx-18,cy-10,cx-8,cy-8,C_BLACK)
    box(cx+8,cy-10,cx+18,cy-8,C_BLACK)
  elseif mood=="eat" then
    box(cx-16,cy-12,cx-10,cy-6,C_BLACK)
    box(cx+10,cy-12,cx+16,cy-6,C_BLACK)
    -- Little yellow 35mm film roll in mouth!
    box(cx-8,cy-1,cx+8,cy+6,C_YELLOW)
    box(cx-8,cy-1,cx+8,cy+1,C_BLACK)
  else
    -- Bright alert eyes
    box(cx-17,cy-14,cx-9,cy-6,C_BLACK)
    box(cx+9,cy-14,cx+17,cy-6,C_BLACK)
    box(cx-15,cy-13,cx-13,cy-11,C_WHITE)
    box(cx+11,cy-13,cx+13,cy-11,C_WHITE)
  end
  -- Cute nose
  box(cx-2,cy-4,cx+2,cy-2,C_RED)

  -- Holding TRED sign when mood=="sign"
  if mood=="sign" then
    box(cx-42,cy-38,cx+42,cy-14,C_RED)
    draw_rect(cx-42,cy-38,cx+42,cy-14,C_YELLOW,1)
    draw_string(cx-28,cy-32,"T R E D",C_WHITE,C_RED,1,1)
  end
end

local function draw_status(tc,mv)
  local v1,v2=mv/1000,(mv%1000)/100
  local lv=1+(love/3)
  box(14,174,W-14,194,C_BLACK)
  draw_string(18,176,"LV."..lv.."  "..tc.."C  "..v1.."."..v2.."V",C_YELLOW,C_BLACK,1,1)
  draw_cn(W-108,178,__CN_LV__..":"..tostring(love),C_RED,C_BLACK)
  box(0,198,W-1,218,C_BLACK)
  draw_cn_c(202,__CN_BAR__,C_GREY_LIGHT,C_BLACK)
end

local function hatch_intro()
  draw_bubble(__CN_EGG__,C_YELLOW)
  for f=1,6 do
    local dx=(f%2==0) and -4 or 4
    box(CX-34,80,CX+34,160,C_BLACK)
    draw_ellipse_filled(CX+dx,122,22,28,C_WHITE)
    draw_ellipse_filled(CX+dx-6,114,4,4,C_YELLOW)
    draw_ellipse_filled(CX+dx+8,128,5,5,C_RED)
    if f>=4 then
      draw_line(CX+dx-16,120,CX+dx-4,114,C_BLACK)
      draw_line(CX+dx-4,114,CX+dx+6,124,C_BLACK)
      draw_line(CX+dx+6,124,CX+dx+16,116,C_BLACK)
    end
    sfx(4)
    wait_click(260)
    if is_key("menu") then return false end
  end
  sfx(5)
  box(CX-48,76,CX+48,162,C_WHITE)
  sleep(90)
  box(CX-48,76,CX+48,162,C_BLACK)
  hatched=1
  save_pet()
  return true
end

init_stage()
load_pet()
draw_sprockets(0)
local hr,tc,mv=read_hw()

if hatched==0 then
  if not hatch_intro() then restore(); return end
  draw_bubble(__CN_HATCH__,C_RED)
else
  if mv<3550 then draw_bubble(__CN_LOWB__,C_RED)
  elseif tc>=36 then draw_bubble(__CN_HOT__,C_RED)
  elseif hr>=23 or hr<=4 then draw_bubble(__CN_NIGHT__,C_YELLOW)
  elseif hr>=5 and hr<=10 then draw_bubble(__CN_MORN__,C_YELLOW)
  else draw_bubble(__CN_DAY__,C_YELLOW) end
end

draw_status(tc,mv)
local tick=0
local mood="idle"
local mood_t=0

while true do
  tick=tick+1
  if mood_t>0 then
    mood_t=mood_t-1
    if mood_t==0 then mood="idle" end
  end
  local show_mood=mood
  if show_mood=="idle" and tick%9==0 then show_mood="blink" end
  draw_cat(CX,118,show_mood,tick%2)

  wait_click(260)
  if is_key("menu") then break end
  if is_key("up") then
    love=love+1; save_pet()
    mood="happy"; mood_t=5
    sfx(5)
    draw_bubble(__CN_PET__,C_RED)
    draw_status(tc,mv)
  elseif is_key("right") then
    feeds=feeds+1; love=love+1; save_pet()
    mood="eat"; mood_t=5
    sfx(4)
    draw_bubble(__CN_FEED__,C_YELLOW)
    draw_status(tc,mv)
  elseif is_key("set") or is_key("shoot_half") or is_key("shoot_full") then
    sfx(0)
    box(0,18,W-1,H-19,C_WHITE)
    sleep(90)
    box(0,18,W-1,H-19,C_BLACK)
    mood="happy"; mood_t=6
    draw_bubble(__CN_SNAP__,C_YELLOW)
    draw_status(tc,mv)
  elseif is_key("down") then
    mood="sign"; mood_t=7
    sfx(5)
    draw_bubble(__CN_SIGN__,C_RED)
  end
end

-- Signature T R E D goodbye card
box(0,0,W-1,H-1,C_BLACK)
draw_sprockets(0)
draw_tred_badge("MY POCKET DARKROOM PET",__CN_BYE__)
sfx(5)
wait_click(1300)
restore()
'''
    return _compile_egg_script("TRED EGG: CAMERA PET", phrases, body)


# ---------------------------------------------------------------------------
# 05. EGG_NOTE.LUA — 抽屉来信（读真实机身温度/电压/照片计数，打字机情书 + 流星定格 TRED）
# ---------------------------------------------------------------------------
def _build_egg_letter() -> str:
    phrases = {
        "CN_L1": "你好，新主人。",
        "CN_L2A": "此刻芯片 ",
        "CN_L2B": "度，电池 ",
        "CN_L2C": "，心跳正常。",
        "CN_L3A": "这台机身已定格 ",
        "CN_L3B": " 次快门。",
        "CN_L3F": "我已准备好记录下一次快门。",
        "CN_L4": "记不清在抽屉里睡了多少年...",
        "CN_L5": "谢谢你重新装上电池，",
        "CN_L6": "带我再去看一次世界。",
        "CN_SUB": "继续去记录光影吧",
        "CN_HINT": "SET:重读  MENU:退出",
    }
    body = r'''
local function read_diag()
  local tc,mv,cnt,yr=29,3900,0,2026
  if get_temperature then
    local ok,v=pcall(get_temperature,1)
    if ok and type(v)=="number" and v>-20 and v<90 then tc=v end
  end
  if get_vbatt then
    local ok,v=pcall(get_vbatt)
    if ok and type(v)=="number" and v>1000 then mv=v end
  end
  if get_exp_count then
    local ok,v=pcall(get_exp_count)
    if ok and type(v)=="number" and v>0 then cnt=v end
  end
  if get_time then
    local ok,v=pcall(get_time,"Y")
    if ok and tonumber(v) then yr=tonumber(v) end
  end
  return tc,mv,cnt,yr
end

local function play_show()
  local tc,mv,cnt,yr=read_diag()
  local v1,v2=mv/1000,(mv%1000)/100
  local l2=__CN_L2A__..tostring(tc)..__CN_L2B__..tostring(v1).."."..tostring(v2).."V"..__CN_L2C__
  local l3=(cnt>0) and (__CN_L3A__..tostring(cnt)..__CN_L3B__) or __CN_L3F__

  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(14,14,W-15,H-15,C_GREY_DARK,1)
  box(14,14,28,16,C_RED); box(14,14,16,28,C_RED)
  box(W-29,H-17,W-15,H-15,C_YELLOW); box(W-17,H-29,W-15,H-15,C_YELLOW)

  local lines={
    {__CN_L1__,C_YELLOW},
    {l2,C_WHITE},
    {l3,C_GREY_LIGHT},
    {__CN_L4__,C_GREY_LIGHT},
    {__CN_L5__,C_WHITE},
    {__CN_L6__,C_YELLOW},
  }
  local fast=false
  for i=1,#lines do
    sfx(4)
    draw_cn_c(34+(i-1)*28,lines[i][1],lines[i][2],C_BLACK)
    if not fast then
      wait_click(850)
      if is_key("menu") then return "exit" end
      if is_key("set") then fast=true end
    else
      sleep(120)
    end
  end
  wait_click(1100)
  if is_key("menu") then return "exit" end

  -- Shooting star across starry cinema night sky!
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  local stars={{36,44},{98,62},{154,34},{220,56},{288,38},{330,74},{68,148},{310,162},{190,180}}
  for i=1,#stars do
    if stars[i][1]<W-10 then draw_pixel(stars[i][1],stars[i][2],C_WHITE) end
  end
  sfx(5)
  local prevx,prevy=-1,-1
  for st=0,14 do
    if prevx>0 then draw_line(prevx,prevy,prevx-22,prevy-8,C_BLACK) end
    local sx=40+st*20
    local sy=32+st*7
    if sx<W-20 and sy<H-30 then
      draw_line(sx,sy,sx-22,sy-8,C_YELLOW)
      box(sx-1,sy-1,sx+2,sy+2,C_WHITE)
      prevx,prevy=sx,sy
    end
    wait_click(55)
    if is_key("menu") then return "exit" end
  end
  return run_fireworks_tred("KEEP SHOOTING  "..tostring(yr),__CN_SUB__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return _compile_egg_script("TRED EGG: LETTER", phrases, body)


# ---------------------------------------------------------------------------
# 06. EGG_404.LUA — 1 秒假故障整蛊 → 彩色碎片笑脸反转 → 烟花 T R E D
# ---------------------------------------------------------------------------
def _build_egg_glitch() -> str:
    phrases = {
        "CN_WARN": "检测到过于有趣的灵魂...",
        "CN_JK": "骗你的！老相机状态满血！",
        "CN_SUB": "被吓到了吧 · 状态满血",
        "CN_HINT": "SET:再整一次  MENU:退出",
    }
    body = r'''
local function play_show()
  -- Act 1: Retro CRT power-off collapse to white center line
  sfx(6)
  box(0,0,W-1,H-1,C_WHITE)
  sleep(70)
  for s=1,6 do
    local bh=(6-s)*18
    box(0,0,W-1,H-1,C_BLACK)
    if bh>2 then box(0,120-bh,W-1,120+bh,C_WHITE)
    else box(20,119,W-20,121,C_WHITE) end
    sleep(45)
  end
  box(0,0,W-1,H-1,C_BLACK)
  box(CX-4,118,CX+4,122,C_WHITE)
  sleep(110)

  -- Act 2: 1.2s playful minimalist glitch screen (never says brick!)
  box(0,0,W-1,H-1,C_BLACK)
  draw_rect(12,12,W-13,H-13,C_RED,2)
  box(CX-68,52,CX+68,74,C_RED)
  draw_string(CX-36,56,"ERROR 404",C_WHITE,C_RED,1,1)
  draw_string(CX-100,98,"BORING CAMERA NOT FOUND",C_RED,C_BLACK,1,1)
  draw_cn_c(136,__CN_WARN__,C_GREY_LIGHT,C_BLACK)
  sfx(4)
  wait_click(1250)
  if is_key("menu") then return "exit" end

  -- Act 3: Confetti pixel explosion + cheerful smiley twist!
  sfx(5)
  local shards={
    {-10,-8,C_RED},{10,-8,C_YELLOW},{-12,4,C_WHITE},{12,4,C_RED},
    {-6,-12,C_YELLOW},{6,-12,C_WHITE},{-8,10,C_YELLOW},{8,10,C_RED},
    {0,-12,C_RED},{0,12,C_YELLOW},{-14,-2,C_WHITE},{14,-2,C_YELLOW}
  }
  for st=1,6 do
    box(0,0,W-1,H-1,C_BLACK)
    for i=1,#shards do
      local sx=CX+shards[i][1]*st
      local sy=116+shards[i][2]*st
      if sx>4 and sx<W-8 and sy>4 and sy<H-8 then
        box(sx,sy,sx+6,sy+6,shards[i][3])
      end
    end
    sleep(65)
  end

  -- Big pixel smiley face + punchline
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_ellipse_filled(CX,96,38,38,C_YELLOW)
  box(CX-16,82,CX-10,92,C_BLACK)
  box(CX+10,82,CX+16,92,C_BLACK)
  box(CX-16,108,CX+16,112,C_BLACK)
  box(CX-20,103,CX-15,109,C_BLACK)
  box(CX+15,103,CX+20,109,C_BLACK)
  draw_cn_c(156,__CN_JK__,C_WHITE,C_BLACK)
  wait_click(1350)
  if is_key("menu") then return "exit" end

  -- Act 4: Grand Fireworks -> T R E D
  return run_fireworks_tred("GOTCHA! 35MM FILM OS",__CN_SUB__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return _compile_egg_script("TRED EGG: 404 TWIST", phrases, body)


# Lazy-built cache so baking 6 tiny CNF tables only happens once per process
_EGG_SCRIPTS_CACHE: Dict[str, str] | None = None


def get_easter_egg_scripts() -> Dict[str, str]:
    """Return mapping of {filename: pure_ascii_lua_code} for all 10 Easter Eggs."""
    global _EGG_SCRIPTS_CACHE
    if _EGG_SCRIPTS_CACHE is None:
        _EGG_SCRIPTS_CACHE = {
            "EGG_DUST.LUA": build_egg_dust(_compile_egg_script),
            "EGG_CAT.LUA": build_egg_cat(_compile_egg_script),
            "EGG_TALK.LUA": build_egg_talk(_compile_egg_script),
            "EGG_36EX.LUA": build_egg_36ex(_compile_egg_script),
            "EGG_WAKE.LUA": _build_egg_wakeup(),
            "EGG_FILM.LUA": _build_egg_cinema(),
            "EGG_DARK.LUA": _build_egg_darkroom(),
            "EGG_PET.LUA": _build_egg_pet(),
            "EGG_NOTE.LUA": _build_egg_letter(),
            "EGG_404.LUA": _build_egg_glitch(),
        }
    return _EGG_SCRIPTS_CACHE
