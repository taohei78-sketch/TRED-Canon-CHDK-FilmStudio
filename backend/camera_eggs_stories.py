"""
4 Long-Form (25-40s) Cinematic Emotional & Interactive CHDK Easter Eggs for TRED.
Natural, grounded human dialogue (zero cheesy AI poetry), high-craft pixel art scenes,
zero-flicker dirty-rect animation, 100% REC & PLAY safe palette, 360x240 & 480x240 native.
"""
from __future__ import annotations

from typing import Callable, Dict


# ---------------------------------------------------------------------------
# 01. EGG_DUST.LUA — 《抽屉里的老伙计》 (30-38s: 落灰抽屉 -> 亲手擦灰 -> 真人重逢 -> 约定日落 -> TRED)
# ---------------------------------------------------------------------------
def build_egg_dust(compile_fn: Callable[[str, Dict[str, str], str], str]) -> str:
    phrases = {
        "CN_DARK1": "好黑啊。",
        "CN_DARK2": "好久没人碰我了。",
        "CN_LIGHT": "咦，抽屉打开了？",
        "CN_WIPE1": "按 SET 帮我擦擦镜头上的灰",
        "CN_WIPE2": "再擦一下，快看清了...",
        "CN_WIPE3": "最后一下！",
        "CN_CLEAN": "哇，亮堂多了！",
        "CN_MISS1": "十几年没打开我了。",
        "CN_MISS2": "我还以为你早换手机，把我忘了。",
        "CN_HW1": "刚测了下，芯片 ",
        "CN_HW2": " 度，电池 ",
        "CN_HW3": "，还能干活。",
        "CN_THX": "谢谢你还肯装上电池，再带我转转。",
        "CN_ASK": "接下来想去哪儿？(左右选 SET 确认)",
        "CN_OPT1": "带你去吹吹风",
        "CN_OPT2": "以后天天揣兜里",
        "CN_REP1": "好啊，这次我好好对焦，绝不糊片。",
        "CN_REP2": "哈哈，那你可别嫌我有点沉。",
        "CN_END": "谢谢你没把我忘在抽屉里",
        "CN_HINT": "SET:再看一遍  MENU:退出",
    }
    body = r'''
local function read_hw_dust()
  local tc,mv=29,3900
  if get_temperature then
    local ok,v=pcall(get_temperature,1)
    if ok and type(v)=="number" and v>-20 and v<90 then tc=v end
  end
  if get_vbatt then
    local ok,v=pcall(get_vbatt)
    if ok and type(v)=="number" and v>1000 then mv=v end
  end
  return tc,mv
end

local function draw_old_cam(cx,cy,glow)
  -- Detailed retro Canon compact body centered at (cx,cy)
  box(cx-64,cy-36,cx+64,cy+36,C_GREY_DARK)
  draw_rect(cx-64,cy-36,cx+64,cy+36,C_GREY_LIGHT,1)
  box(cx-64,cy-36,cx+64,cy-18,C_GREY)
  -- Shutter & flash & viewfinder
  box(cx+32,cy-43,cx+50,cy-36,C_RED)
  box(cx-52,cy-31,cx-28,cy-22,glow and C_YELLOW or C_GREY_LIGHT)
  box(cx-16,cy-30,cx-4,cy-22,C_BLACK)
  -- Lens barrel
  draw_ellipse_filled(cx+6,cy+8,26,26,C_BLACK)
  draw_ellipse(cx+6,cy+8,26,26,C_WHITE)
  draw_ellipse(cx+6,cy+8,19,19,glow and C_YELLOW or C_GREY)
  draw_ellipse(cx+6,cy+8,11,11,glow and C_RED or C_GREY_DARK)
  if glow then
    box(cx-1,cy-1,cx+4,cy+4,C_WHITE)
    box(cx+11,cy+11,cx+13,cy+13,C_YELLOW)
  end
end

local function draw_dust_layer(level)
  -- Level 3 = heavy dust, 2 = medium, 1 = light
  local pts={
    {-56,-28},{-40,-10},{-22,-24},{-10,12},{4,-18},{18,6},{34,-22},{48,14},
    {-48,22},{-26,26},{0,28},{24,24},{44,-6},{-14,-4},{12,-2},{32,20},
    {-60,4},{-32,-32},{8,18},{52,-26},{-4,-28},{28,-12},{-44,8},{16,30}
  }
  local lim=level*8
  for i=1,lim do
    local px=CX+pts[i][1]
    local py=104+pts[i][2]
    box(px,py,px+6,py+4,C_GREY)
    draw_pixel(px+2,py+1,C_GREY_LIGHT)
  end
end

local function play_show()
  -- ACT 1: Dark dusty drawer & flipping years (0..7s)
  box(0,0,W-1,H-1,C_BLACK)
  local dust={{52,40},{118,86},{194,54},{268,92},{318,48},{88,162},{242,154}}
  local years={"2010","2013","2016","2019","2022","2026"}
  for f=1,12 do
    for i=1,#dust do
      local ox,oy=dust[i][1],dust[i][2]
      if ox<W-8 then draw_pixel(ox,oy,C_BLACK) end
      oy=oy+4; if oy>210 then oy=28 end
      dust[i][2]=oy
      if ox<W-8 then draw_pixel(ox,oy,C_GREY_DARK) end
    end
    -- Faint standby heartbeat LED
    box(CX-3,54,CX+3,60,(f%2==0) and C_RED or C_RED_DARK)
    if f<=#years then
      draw_string(CX-16,74,years[f],C_GREY,C_BLACK,1,1)
      sfx(4)
    end
    if f==2 then draw_cn_c(116,__CN_DARK1__,C_GREY_LIGHT,C_BLACK) end
    if f==6 then draw_cn_c(146,__CN_DARK2__,C_WHITE,C_BLACK) end
    wait_click(460)
    if is_key("menu") then return "exit" end
  end

  -- ACT 2: Drawer opens! Golden light beam pours in + interactive wipe dust! (7..16s)
  sfx(5)
  for w=6,66,15 do
    box(0,0,W-1,H-1,C_BLACK)
    box(CX-w,18,CX+w,40,C_YELLOW)
    sleep(80)
  end
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  draw_cn_c(26,__CN_LIGHT__,C_YELLOW,C_BLACK)
  draw_old_cam(CX,104,false)
  draw_dust_layer(3)
  draw_cn_c(176,__CN_WIPE1__,C_WHITE,C_BLACK)

  local dust_lvl=3
  local hints={__CN_WIPE3__,__CN_WIPE2__,__CN_WIPE1__}
  while dust_lvl>0 do
    wait_click(300)
    if is_key("menu") then return "exit" end
    if is_key("set") or is_key("shoot_half") or is_key("shoot_full") or is_key("right") or is_key("left") then
      dust_lvl=dust_lvl-1
      sfx(4)
      -- Crisp wipe sweep animation
      for sx=CX-68,CX+68,24 do
        box(sx,60,sx+10,148,C_WHITE)
        sleep(25)
        box(sx,60,sx+10,148,C_BLACK)
      end
      draw_old_cam(CX,104,dust_lvl==0)
      if dust_lvl>0 then
        draw_dust_layer(dust_lvl)
        box(10,170,W-10,198,C_BLACK)
        draw_cn_c(176,hints[dust_lvl],C_YELLOW,C_BLACK)
      end
    end
  end

  -- Clean lens sparkle!
  sfx(5)
  box(10,22,W-10,44,C_BLACK)
  box(10,170,W-10,200,C_BLACK)
  draw_cn_c(176,__CN_CLEAN__,C_YELLOW,C_BLACK)
  wait_click(1100)
  if is_key("menu") then return "exit" end

  -- ACT 3: Real-hardware reunion lines + heartfelt choice (16..28s)
  local tc,mv=read_hw_dust()
  local v1,v2=mv/1000,(mv%1000)/100
  local hw_line=__CN_HW1__..tostring(tc)..__CN_HW2__..tostring(v1).."."..tostring(v2).."V"..__CN_HW3__

  box(0,18,W-1,H-19,C_BLACK)
  local lines={
    {__CN_MISS1__,C_YELLOW},
    {__CN_MISS2__,C_WHITE},
    {hw_line,C_GREY_LIGHT},
    {__CN_THX__,C_WHITE},
  }
  for i=1,#lines do
    sfx(4)
    draw_cn_c(40+(i-1)*32,lines[i][1],lines[i][2],C_BLACK)
    wait_click(1500)
    if is_key("menu") then return "exit" end
  end

  -- Interactive 2-option choice
  local sel=1
  draw_cn_c(166,__CN_ASK__,C_GREY_LIGHT,C_BLACK)
  local function draw_opts()
    local ow=146
    local x1=CX-ow-8
    local x2=CX+8
    box(x1,188,x1+ow,212,(sel==1) and C_RED or C_GREY_DARK)
    box(x2,188,x2+ow,212,(sel==2) and C_RED or C_GREY_DARK)
    draw_cn(x1+(ow-cn_w(__CN_OPT1__))/2,194,__CN_OPT1__,C_WHITE,(sel==1) and C_RED or C_GREY_DARK)
    draw_cn(x2+(ow-cn_w(__CN_OPT2__))/2,194,__CN_OPT2__,C_WHITE,(sel==2) and C_RED or C_GREY_DARK)
  end
  draw_opts()
  while true do
    wait_click(180)
    if is_key("menu") then return "exit" end
    if is_key("left") or is_key("right") then
      sel=(sel==1) and 2 or 1
      sfx(4); draw_opts()
    elseif is_key("set") or is_key("shoot_half") or is_key("shoot_full") then
      sfx(5); break
    end
  end

  -- Personal warm reply
  box(0,18,W-1,H-19,C_BLACK)
  draw_old_cam(CX,92,true)
  draw_cn_c(156,(sel==1) and __CN_REP1__ or __CN_REP2__,C_YELLOW,C_BLACK)
  wait_click(2100)
  if is_key("menu") then return "exit" end

  -- ACT 4: Sunset sea horizon + shooting star -> Giant T R E D (28..36s)
  box(0,18,W-1,H-19,C_BLACK)
  box(0,18,W-1,86,C_RED_DARK)
  box(0,86,W-1,134,C_RED)
  box(0,134,W-1,158,C_YELLOW)
  draw_ellipse_filled(CX,134,26,26,C_WHITE)
  box(0,158,W-1,H-19,C_BLACK)
  -- Shimmering water reflections
  for f=1,8 do
    for ry=164,210,10 do
      local rw=36-(ry-164)/2+((f*5+ry)%10)
      box(CX-50,ry,CX+50,ry+2,C_BLACK)
      box(CX-rw,ry,CX+rw,ry+2,(f%2==0) and C_YELLOW or C_RED)
    end
    wait_click(220)
    if is_key("menu") then return "exit" end
  end

  return run_fireworks_tred("TRED  35MM",__CN_END__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return compile_fn("TRED STORY: DRAWER", phrases, body)


# ---------------------------------------------------------------------------
# 02. EGG_CAT.LUA — 《雨夜的小白猫》 (30-35s: 雨夜路灯纸箱 -> 撑伞靠近 -> 拍立得合照 -> TRED)
# ---------------------------------------------------------------------------
def build_egg_cat(compile_fn: Callable[[str, Dict[str, str], str], str]) -> str:
    phrases = {
        "CN_RAIN1": "下好大的雨啊...",
        "CN_RAIN2": "耳朵都淋湿了。",
        "CN_UMBR": "按 SET 给它打把伞",
        "CN_HI1": "咦，是你啊。",
        "CN_HI2": "你兜里好暖和，我住你相机里行不行？",
        "CN_POSE": "雨停啦！按 SET 帮我拍张照呗！",
        "CN_PHOTO": "拍得真好看，谢谢你呀。",
        "CN_END": "以后出门记得带上我",
        "CN_HINT": "SET:再看一遍  MENU:退出",
    }
    body = r'''
local function draw_lamp(lx)
  -- Warm streetlamp post + soft yellow halo
  box(lx-2,44,lx+2,178,C_GREY_DARK)
  box(lx-12,40,lx+12,46,C_GREY)
  draw_ellipse_filled(lx,52,14,8,C_YELLOW)
  draw_ellipse_filled(lx,52,8,4,C_WHITE)
end

local function draw_box_cat(cx,cy,blink,happy)
  -- Cardboard box (bottom half)
  box(cx-36,cy+14,cx+36,cy+46,C_YELLOW_DARK)
  draw_rect(cx-36,cy+14,cx+36,cy+46,C_YELLOW,1)
  box(cx-42,cy+10,cx-34,cy+18,C_YELLOW_DARK)
  box(cx+34,cy+10,cx+42,cy+18,C_YELLOW_DARK)
  -- Cute peeking white cat head + red scarf
  box(cx-24,cy-12,cx+24,cy+14,C_WHITE)
  box(cx-22,cy-22,cx-10,cy-12,C_WHITE)
  box(cx+10,cy-22,cx+22,cy-12,C_WHITE)
  box(cx-19,cy-19,cx-13,cy-12,C_RED)
  box(cx+13,cy-19,cx+19,cy-12,C_RED)
  box(cx-22,cy+10,cx+22,cy+14,C_RED)
  -- Eyes
  if happy then
    draw_line(cx-14,cy-1,cx-10,cy-5,C_BLACK); draw_line(cx-10,cy-5,cx-6,cy-1,C_BLACK)
    draw_line(cx+6,cy-1,cx+10,cy-5,C_BLACK); draw_line(cx+10,cy-5,cx+14,cy-1,C_BLACK)
  elseif blink then
    box(cx-15,cy-2,cx-7,cy,C_BLACK)
    box(cx+7,cy-2,cx+15,cy,C_BLACK)
  else
    box(cx-14,cy-6,cx-8,cy,C_BLACK)
    box(cx+8,cy-6,cx+14,cy,C_BLACK)
    box(cx-13,cy-5,cx-11,cy-3,C_WHITE)
    box(cx+9,cy-5,cx+11,cy-3,C_WHITE)
  end
  box(cx-2,cy+3,cx+2,cy+5,C_RED)
end

local function draw_umbrella(cx,uy)
  -- Warm red umbrella dome + wooden handle
  draw_ellipse_filled(cx,uy,48,22,C_RED)
  box(cx-50,uy,cx+50,uy+24,C_BLACK)
  draw_line(cx-48,uy,cx+48,uy,C_YELLOW)
  box(cx-1,uy-26,cx+1,uy-21,C_YELLOW)
  box(cx+26,uy,cx+28,uy+42,C_GREY_LIGHT)
end

local function draw_standing_cat(cx,cy,pose)
  -- Full standing pixel cat with scarf & wagging tail
  box(cx+22,cy+16,cx+34,cy+22,C_GREY_LIGHT)
  box(cx+30,cy+4,cx+36,cy+18,C_GREY_LIGHT)
  box(cx-22,cy+8,cx+22,cy+32,C_WHITE)
  box(cx-18,cy+32,cx-6,cy+38,C_GREY_LIGHT)
  box(cx+6,cy+32,cx+18,cy+38,C_GREY_LIGHT)
  box(cx-20,cy+6,cx+20,cy+11,C_RED)
  box(cx-3,cy+10,cx+3,cy+14,C_YELLOW)
  box(cx-24,cy-20,cx+24,cy+6,C_WHITE)
  box(cx-22,cy-30,cx-10,cy-20,C_WHITE)
  box(cx+10,cy-30,cx+22,cy-20,C_WHITE)
  box(cx-19,cy-27,cx-13,cy-20,C_RED)
  box(cx+13,cy-27,cx+19,cy-20,C_RED)
  draw_line(cx-14,cy-7,cx-10,cy-11,C_BLACK); draw_line(cx-10,cy-11,cx-6,cy-7,C_BLACK)
  draw_line(cx+6,cy-7,cx+10,cy-11,C_BLACK); draw_line(cx+10,cy-11,cx+14,cy-7,C_BLACK)
  box(cx-2,cy-3,cx+2,cy-1,C_RED)
  if pose==1 then
    -- Raised little waving paw!
    box(cx-32,cy-2,cx-22,cy+8,C_WHITE)
    box(cx-32,cy-6,cx-26,cy-2,C_RED)
  end
end

local function play_show()
  -- ACT 1: Rainy streetlamp night, cat shivering in cardboard box (0..8s)
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  local lamp_x=(W>=420) and 86 or 48
  draw_lamp(lamp_x)
  box(0,178,W-1,180,C_GREY_DARK)
  draw_box_cat(CX,132,false,false)

  local drops={{40,28},{108,52},{160,36},{210,64},{276,30},{324,58},{142,88},{246,78}}
  for f=1,12 do
    -- Dirty-erase & advance rain streaks
    for i=1,#drops do
      local dx,dy=drops[i][1],drops[i][2]
      if dx<W-12 then draw_line(dx,dy,dx-4,dy+10,C_BLACK) end
      dy=dy+16; dx=dx-5
      if dy>168 then dy=24; dx=(i*47+f*19)%(W-20)+10 end
      drops[i][1],drops[i][2]=dx,dy
      if dx>10 and dx<W-12 and not (dx>CX-44 and dx<CX+44 and dy>105) then
        draw_line(dx,dy,dx-4,dy+10,C_GREY)
      end
    end
    draw_lamp(lamp_x)
    draw_box_cat(CX,132,(f%4==0),false)
    if f==2 then draw_cn_c(190,__CN_RAIN1__,C_GREY_LIGHT,C_BLACK); sfx(4) end
    if f==7 then
      box(10,186,W-10,214,C_BLACK)
      draw_cn_c(190,__CN_RAIN2__,C_WHITE,C_BLACK); sfx(4)
    end
    wait_click(350)
    if is_key("menu") then return "exit" end
  end

  -- ACT 2: User presses SET to hold umbrella over the cat! (8..17s)
  box(10,186,W-10,214,C_BLACK)
  draw_cn_c(192,__CN_UMBR__,C_YELLOW,C_BLACK)
  local pulse=0
  while true do
    pulse=pulse+1
    draw_box_cat(CX,132,(pulse%5==0),false)
    wait_click(260)
    if is_key("menu") then return "exit" end
    if is_key("set") or is_key("shoot_half") or is_key("shoot_full") then break end
  end

  -- Umbrella opens! Cat lights up with joy & hearts!
  sfx(5)
  box(0,18,W-1,H-19,C_BLACK)
  draw_lamp(lamp_x)
  box(0,178,W-1,180,C_GREY_DARK)
  draw_umbrella(CX,84)
  draw_box_cat(CX,132,false,true)
  -- Surprise "!" then floating hearts
  draw_string(CX-4,94,"!",C_YELLOW,C_BLACK,1,1)
  draw_cn_c(192,__CN_HI1__,C_YELLOW,C_BLACK)
  wait_click(1400)
  if is_key("menu") then return "exit" end

  box(CX-8,92,CX+8,108,C_BLACK)
  box(CX-38,100,CX-30,108,C_RED)
  box(CX+32,96,CX+40,104,C_RED)
  box(10,186,W-10,214,C_BLACK)
  draw_cn_c(192,__CN_HI2__,C_WHITE,C_BLACK)
  wait_click(2200)
  if is_key("menu") then return "exit" end

  -- ACT 3: Rain stops, starry sky, cat poses for Polaroid selfie! (17..28s)
  box(0,18,W-1,H-19,C_BLACK)
  local stars={{36,36},{92,52},{154,32},{226,48},{296,36},{342,60},{66,86},{312,92}}
  for i=1,#stars do
    if stars[i][1]<W-10 then draw_pixel(stars[i][1],stars[i][2],C_YELLOW) end
  end
  draw_standing_cat(CX,118,1)
  draw_cn_c(188,__CN_POSE__,C_YELLOW,C_BLACK)
  sfx(4)
  while true do
    wait_click(250)
    if is_key("menu") then return "exit" end
    if is_key("set") or is_key("shoot_half") or is_key("shoot_full") then break end
  end

  -- Camera flash -> Polaroid portrait of smiling cat!
  sfx(0)
  box(0,0,W-1,H-1,C_WHITE)
  sleep(130)
  box(0,0,W-1,H-1,C_BLACK)
  draw_sprockets(0)
  -- Polaroid frame with mini happy cat inside
  local px,py=CX-54,30
  box(px,py,px+108,py+128,C_WHITE)
  box(px+8,py+8,px+100,py+98,C_BLACK)
  draw_pixel(px+20,py+20,C_YELLOW); draw_pixel(px+86,py+24,C_YELLOW); draw_pixel(px+76,py+16,C_WHITE)
  draw_standing_cat(CX,py+56,1)
  draw_string(CX-28,py+106,"MEOW :)",C_BLACK,C_WHITE,1,1)
  draw_cn_c(176,__CN_PHOTO__,C_YELLOW,C_BLACK)
  sfx(5)
  wait_click(2300)
  if is_key("menu") then return "exit" end

  -- ACT 4: T R E D finale
  return run_fireworks_tred("TRED  35MM",__CN_END__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return compile_fn("TRED STORY: RAIN CAT", phrases, body)


# ---------------------------------------------------------------------------
# 03. EGG_TALK.LUA — 《老朋友聊两句》 (28-35s: 呼吸红点 + 两轮真心分支对话 -> TRED)
# ---------------------------------------------------------------------------
def build_egg_talk(compile_fn: Callable[[str, Dict[str, str], str], str]) -> str:
    phrases = {
        "CN_Q0A": "喂，听得见吗？",
        "CN_Q0B": "好久不见，外头现在变啥样了？",
        "CN_A1": "大家都用手机拍了",
        "CN_A2": "好多人又在找老相机",
        "CN_R1A": "手机肯定方便多了吧...",
        "CN_R1B": "不过按快门那一下，还是我有手感。",
        "CN_R2A": "真的假的？",
        "CN_R2B": "那我也算没白等这么多年。",
        "CN_Q2": "那你今天，想拿我拍点啥？",
        "CN_B1": "拍喜欢的人和朋友",
        "CN_B2": "就随便走走拍拍",
        "CN_S1A": "行，交给我吧。",
        "CN_S1B": "我把他们都给你留得清清楚楚的。",
        "CN_S2A": "挺好，不用赶时间。",
        "CN_S2B": "咱就慢慢逛，看到啥拍啥。",
        "CN_PICK": "左右键选择 · 按 SET 回答",
        "CN_END": "走吧，出去拍两张",
        "CN_HINT": "SET:再聊一次  MENU:退出",
    }
    body = r'''
local function draw_rec_dot(on)
  draw_ellipse_filled(CX,58,12,12,on and C_RED or C_RED_DARK)
  if on then box(CX-3,55,CX+1,59,C_WHITE) end
  draw_string(CX-20,76,"REC",on and C_WHITE or C_GREY_DARK,C_BLACK,1,1)
end

local function ask_branch(q_cn,o1_cn,o2_cn)
  box(0,96,W-1,H-19,C_BLACK)
  draw_cn_c(106,q_cn,C_WHITE,C_BLACK)
  draw_cn_c(134,__CN_PICK__,C_GREY,C_BLACK)
  local sel=1
  local ow=(W>=420) and 186 or 154
  local x1=CX-ow-8
  local x2=CX+8
  local function paint()
    box(x1,160,x1+ow,192,(sel==1) and C_RED or C_GREY_DARK)
    draw_rect(x1,160,x1+ow,192,(sel==1) and C_YELLOW or C_GREY,1)
    box(x2,160,x2+ow,192,(sel==2) and C_RED or C_GREY_DARK)
    draw_rect(x2,160,x2+ow,192,(sel==2) and C_YELLOW or C_GREY,1)
    draw_cn(x1+(ow-cn_w(o1_cn))/2,170,o1_cn,C_WHITE,(sel==1) and C_RED or C_GREY_DARK)
    draw_cn(x2+(ow-cn_w(o2_cn))/2,170,o2_cn,C_WHITE,(sel==2) and C_RED or C_GREY_DARK)
  end
  paint()
  local tk=0
  while true do
    tk=tk+1
    draw_rec_dot(tk%2==0)
    wait_click(260)
    if is_key("menu") then return 0 end
    if is_key("left") or is_key("right") then
      sel=(sel==1) and 2 or 1
      sfx(4); paint()
    elseif is_key("set") or is_key("shoot_half") or is_key("shoot_full") then
      sfx(5); return sel
    end
  end
end

local function show_reply(l1,l2)
  box(0,96,W-1,H-19,C_BLACK)
  draw_rec_dot(true)
  sfx(4)
  draw_cn_c(118,l1,C_YELLOW,C_BLACK)
  wait_click(1200)
  if is_key("menu") then return false end
  sfx(4)
  draw_cn_c(152,l2,C_WHITE,C_BLACK)
  wait_click(2000)
  if is_key("menu") then return false end
  return true
end

local function play_show()
  box(0,0,W-1,H-19,C_BLACK)
  draw_sprockets(0)
  -- Breathing REC indicator opening
  for f=1,5 do
    draw_rec_dot(f%2==1)
    if f==2 then sfx(4); draw_cn_c(118,__CN_Q0A__,C_WHITE,C_BLACK) end
    wait_click(520)
    if is_key("menu") then return "exit" end
  end

  -- Round 1 dialogue
  local c1=ask_branch(__CN_Q0B__,__CN_A1__,__CN_A2__)
  if c1==0 then return "exit" end
  if c1==1 then
    if not show_reply(__CN_R1A__,__CN_R1B__) then return "exit" end
  else
    if not show_reply(__CN_R2A__,__CN_R2B__) then return "exit" end
  end

  -- Round 2 dialogue
  local c2=ask_branch(__CN_Q2__,__CN_B1__,__CN_B2__)
  if c2==0 then return "exit" end
  if c2==1 then
    if not show_reply(__CN_S1A__,__CN_S1B__) then return "exit" end
  else
    if not show_reply(__CN_S2A__,__CN_S2B__) then return "exit" end
  end

  -- Red dot expands into 35mm light streak -> shutter burst -> T R E D
  box(0,18,W-1,H-19,C_BLACK)
  for r=10,CX,24 do
    box(CX-r,116,CX+r,122,C_RED)
    box(CX-r/2,118,CX+r/2,120,C_YELLOW)
    sfx(4)
    sleep(55)
  end
  sfx(0)
  box(0,0,W-1,H-1,C_WHITE)
  sleep(110)

  local yr="2026"
  if get_time then
    local ok,v=pcall(get_time,"Y")
    if ok and v then yr=tostring(v) end
  end
  return run_fireworks_tred("TRED  "..yr,__CN_END__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return compile_fn("TRED STORY: TALK", phrases, body)


# ---------------------------------------------------------------------------
# 04. EGG_36EX.LUA — 《一卷 36 张》 (28-32s: 清晨/电车/日落海/深夜灯 -> 第36张留给你 -> TRED)
# ---------------------------------------------------------------------------
def build_egg_36ex(compile_fn: Callable[[str, Dict[str, str], str], str]) -> str:
    phrases = {
        "CN_S1": "第 1 张，早上刚出门，天挺亮。",
        "CN_S2": "第 12 张，路过那条街，风刚好。",
        "CN_S3": "第 24 张，蹲了好久，总算等到日落。",
        "CN_S4": "第 35 张，天黑了，该回家吃饭了。",
        "CN_LAST": "还剩最后 1 张... 按 SET 拍下它",
        "CN_YOU": "第 36 张，留给正在看屏幕的你。",
        "CN_REW": "咔哒咔哒... 正在倒卷...",
        "CN_END": "这卷拍完了，咱们下一卷见",
        "CN_HINT": "SET:再放一遍  MENU:退出",
    }
    body = r'''
local function draw_frame_hud(exp_str)
  draw_sprockets(0)
  box(W-96,24,W-12,42,C_BLACK)
  draw_rect(W-96,24,W-12,42,C_GREY_DARK,1)
  draw_string(W-88,26,"EXP "..exp_str,C_YELLOW,C_BLACK,1,1)
end

local function shutter_flash()
  sfx(0)
  box(0,18,W-1,H-19,C_WHITE)
  sleep(95)
  box(0,18,W-1,H-19,C_BLACK)
end

local function play_show()
  -- SCENE 1: 01/36 Sunrise + flying birds
  shutter_flash()
  draw_frame_hud("01/36")
  -- Warm dawn sky band + rising sun
  for st=1,8 do
    box(0,46,W-1,152,C_BLACK)
    box(0,118,W-1,152,C_RED_DARK)
    box(0,136,W-1,152,C_RED)
    local sy=154-st*5
    draw_ellipse_filled(CX,sy,20,20,C_YELLOW)
    draw_ellipse_filled(CX,sy,12,12,C_WHITE)
    box(0,152,W-1,176,C_BLACK)
    draw_line(0,152,W-1,152,C_YELLOW)
    -- Two little flying bird silhouettes moving across sky
    local bx=40+st*26
    if bx<W-40 then
      draw_line(bx,72,bx+6,76,C_WHITE); draw_line(bx+6,76,bx+12,72,C_WHITE)
      draw_line(bx+22,84,bx+27,87,C_GREY_LIGHT); draw_line(bx+27,87,bx+32,84,C_GREY_LIGHT)
    end
    draw_cn_c(188,__CN_S1__,C_WHITE,C_BLACK)
    wait_click(380)
    if is_key("menu") then return "exit" end
  end

  -- SCENE 2: 12/36 Vintage street tram rolling across afternoon city (clean dirty-rect BG restore!)
  shutter_flash()
  draw_frame_hud("12/36")
  local bldgs={{16,66,52},{74,52,46},{132,72,54},{204,58,48},{268,68,56},{340,60,52},{404,70,58}}
  local function draw_city_range(rx1,rx2)
    for i=1,#bldgs do
      local bx,by,bw=bldgs[i][1],bldgs[i][2],bldgs[i][3]
      if bx+bw<W and bx<=rx2 and bx+bw>=rx1 then
        box(bx,by,bx+bw,153,C_GREY_DARK)
        for wy=by+10,140,14 do
          box(bx+8,wy,bx+16,wy+6,C_YELLOW_DARK)
          box(bx+bw-16,wy,bx+bw-8,wy+6,C_YELLOW_DARK)
        end
      end
    end
    draw_line(rx1,154,rx2,154,C_GREY_LIGHT)
    draw_line(rx1,82,rx2,82,C_GREY)
  end
  draw_city_range(0,W-1)
  draw_cn_c(188,__CN_S2__,C_WHITE,C_BLACK)
  for st=0,9 do
    local tx=20+st*30
    if st>0 then
      local ox=20+(st-1)*30
      box(ox-2,82,ox+72,156,C_BLACK)
      draw_city_range(ox-2,ox+72)
    end
    if tx+70<W-8 then
      -- Cute red & cream vintage tram
      box(tx,112,tx+68,148,C_RED)
      box(tx+2,114,tx+66,128,C_YELLOW)
      box(tx+8,116,tx+20,126,C_BLACK)
      box(tx+26,116,tx+42,126,C_BLACK)
      box(tx+48,116,tx+60,126,C_BLACK)
      draw_line(tx+34,112,tx+28,82,C_GREY_LIGHT)
      draw_ellipse_filled(tx+14,150,4,4,C_GREY_LIGHT)
      draw_ellipse_filled(tx+54,150,4,4,C_GREY_LIGHT)
    end
    wait_click(320)
    if is_key("menu") then return "exit" end
  end

  -- SCENE 3: 24/36 Sunset sea with shimmering golden ripples
  shutter_flash()
  draw_frame_hud("24/36")
  box(0,46,W-1,94,C_RED_DARK)
  box(0,94,W-1,134,C_RED)
  box(0,134,W-1,148,C_YELLOW)
  draw_ellipse_filled(CX,126,24,24,C_WHITE)
  box(0,148,W-1,176,C_BLACK)
  draw_cn_c(188,__CN_S3__,C_YELLOW,C_BLACK)
  for f=1,9 do
    for ry=152,174,7 do
      local rw=42-(ry-152)+((f*7+ry)%12)
      box(CX-56,ry,CX+56,ry+2,C_BLACK)
      box(CX-rw,ry,CX+rw,ry+2,(f%2==0) and C_YELLOW or C_RED)
    end
    wait_click(340)
    if is_key("menu") then return "exit" end
  end

  -- SCENE 4: 35/36 Starry night + crescent moon + warm home window
  shutter_flash()
  draw_frame_hud("35/36")
  local stars={{32,52},{84,74},{146,48},{208,64},{276,50},{330,72},{56,104},{316,96}}
  for i=1,#stars do
    if stars[i][1]<W-10 then draw_pixel(stars[i][1],stars[i][2],C_WHITE) end
  end
  -- Warm crescent moon
  draw_ellipse_filled(CX-76,68,14,14,C_YELLOW)
  draw_ellipse_filled(CX-70,64,12,12,C_BLACK)
  -- Cozy house silhouette with glowing warm yellow window
  box(CX-44,116,CX+44,172,C_GREY_DARK)
  for r=0,24 do draw_line(CX-50+r*2,116-r,CX+50-r*2,116-r,C_RED_DARK) end
  box(CX-14,132,CX+14,154,C_YELLOW)
  draw_line(CX,132,CX,154,C_BLACK)
  draw_line(CX-14,143,CX+14,143,C_BLACK)
  draw_cn_c(188,__CN_S4__,C_WHITE,C_BLACK)
  for f=1,8 do
    local s=stars[(f%#stars)+1]
    if s[1]<W-10 then draw_pixel(s[1],s[2],(f%2==0) and C_YELLOW or C_WHITE) end
    wait_click(380)
    if is_key("menu") then return "exit" end
  end

  -- SCENE 5: 36/36 The final frame - interactive shutter for the viewer!
  box(0,18,W-1,H-19,C_BLACK)
  draw_frame_hud("36/36")
  draw_rect(CX-96,58,CX+96,154,C_GREY,1)
  box(CX-10,104,CX+10,106,C_RED); box(CX-1,95,CX+1,115,C_RED)
  draw_cn_c(182,__CN_LAST__,C_YELLOW,C_BLACK)
  sfx(4)
  while true do
    wait_click(250)
    if is_key("menu") then return "exit" end
    if is_key("set") or is_key("shoot_half") or is_key("shoot_full") then break end
  end

  shutter_flash()
  draw_frame_hud("36/36")
  draw_cn_c(104,__CN_YOU__,C_YELLOW,C_BLACK)
  sfx(5)
  wait_click(2300)
  if is_key("menu") then return "exit" end

  -- Film rewind ticks -> T R E D finale
  box(0,18,W-1,H-19,C_BLACK)
  draw_cn_c(108,__CN_REW__,C_GREY_LIGHT,C_BLACK)
  for r=36,0,-6 do
    draw_frame_hud(tostring(r).."/36")
    sfx(4)
    sleep(130)
  end

  return run_fireworks_tred("TRED  36 EXP",__CN_END__,__CN_HINT__)
end

init_stage()
while true do
  local act=play_show()
  if act~="replay" then break end
end
restore()
'''
    return compile_fn("TRED STORY: 36 EXP", phrases, body)
