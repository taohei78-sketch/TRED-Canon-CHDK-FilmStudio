<div align="center">

<img src="./docs/img/tred-icon.png" alt="TRED Desktop Icon" width="128" height="128" />

# TRED Desktop

**Canon CHDK 35mm Film System Studio & Pro Spectral Darkroom // 佳能老相机胶片系统与桌面物理暗房工作台**

[![GitHub release](https://img.shields.io/github/v/release/taohei78-sketch/TRED-Canon-CHDK-FilmStudio?style=flat-square&label=release&color=D4A955)](https://github.com/taohei78-sketch/TRED-Canon-CHDK-FilmStudio/releases)
[![License](https://img.shields.io/github/license/taohei78-sketch/TRED-Canon-CHDK-FilmStudio?style=flat-square&color=2563EB)](LICENSE)
[![GitHub stars](https://img.shields.io/github/stars/taohei78-sketch/TRED-Canon-CHDK-FilmStudio?style=social)](https://github.com/taohei78-sketch/TRED-Canon-CHDK-FilmStudio/stargazers)
[![Windows](https://img.shields.io/badge/Windows-10%2F11%20(x64)-18181B?style=flat-square&logo=windows&logoColor=38BDF8)](#快速下载与运行)
[![Models](https://img.shields.io/badge/Canon%20CHDK-161%20Platforms%20%2F%20213%20Models-27272A?style=flat-square)](#核心功能一览)
[![Darkroom](https://img.shields.io/badge/Darkroom-79%20Film%20Stocks%20%2B%2024%20Frames-C94A38?style=flat-square)](#三引擎物理光谱暗房架构)

[快速下载](#快速下载与运行)
·
[桌面界面展示](#桌面界面展示)
·
[相机屏幕与游戏展示](#相机屏幕与小游戏实机模拟)
·
[核心功能](#核心功能一览)
·
[暗房架构](#三引擎物理光谱暗房架构)
·
[从源码运行与打包](#从源码运行与打包)
·
[交流群](#交流社区)
·
[赞赏支持](#赞赏支持)
·
[开源许可与致谢](#开源许可与上游致谢)

</div>

---

## 项目简介

**TRED Desktop**（作者：**Tred0**）是一款专为 **佳能老卡片机 / 长焦机 / 早期微单**（PowerShot / IXUS / ELPH / IXY / EOS M3, M10, M100，完整覆盖官方 CHDK **161 个硬件平台 / 213 个命名机型 / 399 个固件版本**）打造的 Windows 桌面工作台。

全流程严格坚持 **SD 卡纯无损部署**：绝不刷写相机机身 ROM、绝不修改或覆盖 SD 卡 `DCIM/` 原片目录、严格拦截系统盘/固定盘、全部相机脚本零 Native Calls、支持写前自动增量备份原照片。拔掉 SD 卡即可完全恢复原厂相机。

## 快速下载与运行

> [!TIP]
> - **GitHub Releases**：前往 [Latest Release](https://github.com/taohei78-sketch/TRED-Canon-CHDK-FilmStudio/releases/latest) 下载 `TRED-Desktop-v3.4.0-win64.exe` 单文件版，双击即用（需要 Windows 10/11 自带 Edge WebView2 运行时）。
> - **国内网盘**：[夸克网盘](https://pan.quark.cn/s/95febf984ccf) · [百度网盘](https://pan.baidu.com/s/12FsRy8TESDEycLRbnzYEUQ?pwd=TRED)（提取码 `TRED`）· [迅雷云盘](https://pan.xunlei.com/s/VP8QlHbDwGd6min3K51TX8DaA1?pwd=6ei6)（提取码 `6ei6`），适合国内网络直接下载。
> - **应用内检查更新**：在软件右上角 `教程诊断 → 更新与日志` 点击「立即检查更新」，自动通过国内加速镜像与 GitHub Releases 检查新版本。
> - **首次运行提示**：个人开源软件未购买商业签名证书，若 Windows 弹出 SmartScreen 蓝框提示「已保护你的电脑」，点击「更多信息 → 仍要运行」即可，全部源码均公开在本仓库。
> - **从源码运行**：支持 Python 3.12 直接运行或通过 `build.ps1` 自行打包，见下方 [从源码运行与打包](#从源码运行与打包)。

---

## 桌面界面展示

<table>
  <tr>
    <td width="50%" align="center">
      <img src="./docs/img/ui-workbench.jpg" alt="工作台 · 1:1 相机 LCD 预览与 12 套主题" width="100%" />
    </td>
    <td width="50%" align="center">
      <img src="./docs/img/ui-darkroom.jpg" alt="三引擎物理光谱暗房 · 79 款胶片与分屏对比" width="100%" />
    </td>
  </tr>
  <tr>
    <td align="center"><strong>工作台 · 1:1 像素级相机预览 &amp; 12 套实体主题一键写卡</strong></td>
    <td align="center"><strong>桌面暗房 · 79 款物理光谱胶片、9 种相纸与分屏对比</strong></td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="./docs/img/ui-chdk-pro.jpg" alt="CHDK 隐藏功能一键解锁" width="100%" />
    </td>
    <td width="50%" align="center">
      <img src="./docs/img/ui-models.jpg" alt="161 平台 / 213 机型中版美版日版三区对照库" width="100%" />
    </td>
  </tr>
  <tr>
    <td align="center"><strong>CHDK 隐藏功能一键解锁（12-bit DNG RAW / 斑马纹 / ND 镜）</strong></td>
    <td align="center"><strong>全量机型库 · 中版 IXUS / 美版 ELPH·SD / 日版 IXY 同款对照</strong></td>
  </tr>
</table>

---

## 相机屏幕与小游戏实机模拟

以下 6 屏画面均由真实相机渲染器与 CHDK Lua 5.1 虚拟机直接输出（支持 `480×240`、`360×240` 与 DIGIC 6+ `640×480` / `720×480` 自动居中适配，严格遵循 DryOS 拍照模式安全色盘）：

<div align="center">
  <img src="./docs/img/camera-lcd-showcase.jpg" alt="TRED 相机主题与纯 Lua 实机小游戏画面" width="100%" />
</div>

---

## 核心功能一览

| 模块 | 功能说明 |
| --- | --- |
| **12 套零闪屏相机 LCD 主题** | 内置 `TRED 3D 立体胶卷`、`哈苏腰平取景`、`双轴磁带盒`、`幻灯片灯箱`、`博朗工业测光`、`康泰时钛金屏` 等 12 套中文点阵界面主题；局部脏矩形切卷动画零闪屏，支持 P 档锁卷连拍（方向键直通原厂闪光灯/微距，不误跳菜单）。 |
| **三引擎 79 款胶片桌面暗房** | 融合 **SpektraLab 81 波长光谱模型（25 卷 × 9 种真实相纸 + 放大机 M/Y 滤色）**、**22 款 16-bit 33³ 光谱 3D LUT** 与 **32 款 OpenDRT / Filmulator 风格**；支持双尺度 Pro-Mist 柔光、梦幻柔光（Orton）、高光发光、6 项全引擎实时微调、原图 EXIF 完整保留、自选导出目录、拖拽导入、星标收藏与键盘快捷键。 |
| **24 款胶片边框 & EXIF 铭牌** | 完整提供画廊白框底部 EXIF 胶片铭牌（支持自定义摄影师署名，留空默认 `TRED`，可选胶卷名/焦段曝光/拍摄日期）、15 款胶片齿孔黑边与 6 款复古日期水印。 |
| **双图重曝工坊** | 1:1 移植自 TRED App：5 种线性光学混合模式（滤色剪影 / 胶片叠加 / 高光优先 / 暗部刻蚀 / 柔光叠化）、15%–85% 曝光平衡、7 种画幅裁切与镜像互换，直连 79 款胶片与 24 款边框导出。 |
| **CHDK 隐藏功能一键解锁** | 严格对照官方 CHDK 1.6 C 源码与配置 ID，一键生成 `PRO_UNLOCK.LUA` 解锁 **12-bit DNG RAW（免坏点表）**、**斑马纹**、**实时直方图**、**边缘轮廓辅助对焦**、**精准电池百分比 + 景深标尺**、**强制内置物理 ND 镜** 与 **SuperFine 画质 + 快捷 EV**，并附带延时摄影 `PRO_LAPSE.LUA`、3 张包围 `PRO_HDR.LUA`、闪电抓拍 `PRO_MOTION.LUA` 与长曝/高速快门工具 `PRO_SHUTTER.LUA`。 |
| **33 款相机小游戏 + 10 款隐藏彩蛋** | 内置 **26 款纯 Lua 5.1 扩展游戏**（含纯整数 3D 光线投射 `DOOM 3D`、4 关 `像素水管工 1-1`、2048、贪吃蛇、俄罗斯方块、打砖块、像素飞鸟、青蛙过河、吃豆人、坦克大战等）与 **7 款 CHDK 官方内置 `.flt` 游戏**；所有 Lua 游戏支持多分辨率自动适配与原生 OSD 自动隐藏恢复。 |
| **USB 原厂音效与开机画面直写** | 通过 Windows 原生 WPD COM 接口直连佳能 PTP 自定义槽位（`0x900E–0x9011`），无需安装佳能老版 CameraWindow，支持音视频抽音、波形裁切、8-bit 11025Hz 转码试听、开机图生成、自动保留原厂备份与一键还原。 |
| **全量机型库（中 / 美 / 日三区对照）** | 对齐官方 `mighty-hoernsche.de` 全部 **161 个平台 / 213 个命名机型 / 399 个固件**，内置 **52 组中版 IXUS / 美版 ELPH·SD / 日版 IXY 同款通用标注**，支持拖入原图自动解析佳能 EXIF 固件版本号（如 `1.00C`）并覆盖全 13 套官方 CHDK Propsets。 |
| **新手教程、自动体检与诊断反馈** | 内置 6 步新手入门引导、SD 卡 FAT32 格式自动标红预警、环境/USB/FFmpeg 一键体检、诊断日志打包（绝不包含个人照片）、多源检查更新与「经典暗房 / 宣纸画室」双配色切换。 |

---

## 三引擎物理光谱暗房架构

```mermaid
flowchart LR
    A["佳能 SD 卡原片 / 本地照片\n只读扫描 · 绝不写入 DCIM"] --> B["线性光预处理\nEXIF 方向归正 · Kelvin 色温 · 前置防光晕"]
    B --> C{"三大色彩引擎 (79 款胶片)"}
    C --> C1["SpektraLab 81 波长引擎\n25 卷实测光谱 × 9 种相纸 × M/Y 滤色"]
    C --> C2["Spectral Film 3D LUT\n22 款 16-bit 33³ 四面体插值"]
    C --> C3["OpenDRT + Filmulator\n32 款经典数码/胶片与空气感显影"]
    C1 & C2 & C3 --> D["光学质感与微调\nPro-Mist / 梦幻柔光 / 发光 / 分片幅颗粒"]
    D --> E["24 款相框 & 6 款日期水印\n保留原图 EXIF 安全导出至电脑目录"]
```

---

## 安全写卡原则

- **零变砖**：所有固件与脚本仅写入 SD 卡，绝不刷写相机机身主板 ROM，拔卡即恢复出厂。
- **绝不碰照片**：代码级硬性禁止写入任何 `DCIM/` 目录，并支持写卡前自动增量备份原片与写前/写后文件字节审计。
- **防误写系统盘**：仅允许已验证的 Windows `DRIVE_REMOVABLE` 可移动存储卡，彻底拦截 `C:\` 等固定盘，且每文件写入调用 `os.fsync()`。
- **纯净 CHDK Lua 5.1**：所有写入相机的 `.LUA` 脚本均为 100% 纯 ASCII、纯整数运算、零 Native Calls（禁用 `call_event_proc` / `call_func_ptr` / `poke`）。

---

## 从源码运行与打包

### 环境要求
- **操作系统**：Windows 10 / 11 (x64)，内置 Edge WebView2 运行时
- **Python**：3.12+

### 运行与构建步骤

```powershell
# 1. 克隆仓库
git clone https://github.com/taohei78-sketch/TRED-Canon-CHDK-FilmStudio.git
cd TRED-Canon-CHDK-FilmStudio

# 2. 创建虚拟环境并安装依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. 直接运行桌面端（或双击 启动_TRED.bat）
.\.venv\Scripts\python.exe main.py

# 4. 运行全部 36 项自动化单元测试
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 5. 打包单文件 Windows EXE（输出 dist\TRED.exe）
.\build.ps1
```

---

## 交流社区

欢迎加入 **TRED 官方 QQ 交流群**（软件内 `教程诊断 → QQ 交流群` 支持一键复制群号）：

- **TRED 交流一群**：`1139613094`
- **TRED 交流二群**：`985142884`
- **TRED 交流三群**：`1062909891`

---

## 赞赏支持

TRED Desktop 由 **Tred0** 个人开发与持续维护，全程免费、无广告。如果这个项目帮助到了你，欢迎请作者喝杯咖啡（软件内顶栏「赞赏」亦可查看）：

<div align="center">
  <img src="./frontend/assets/donate_qr.png" alt="支付宝 / 微信赞赏收款码" width="280" />
</div>

---

## 开源许可与上游致谢

TRED Desktop 站在诸多优秀开源摄影与底层固件项目的肩膀之上，在此向所有原作者与社区贡献者致谢：

| 上游项目 / 组件 | 仓库 / 来源 | 许可协议 | 说明 |
| --- | --- | --- | --- |
| **CHDK (Canon Hack Development Kit)** | [mighty-hoernsche.de](https://mighty-hoernsche.de/) | `GPL v2` | 佳能老相机 SD 卡无损扩展固件核心、Lua 相机脚本运行环境与配置 ID 规范 |
| **SpektraLab & spektrafilm** | [JamesQiu2005/SpektraLab](https://github.com/JamesQiu2005/SpektraLab) · [andreavolpato/spektrafilm](https://github.com/andreavolpato/spektrafilm) | `GPL-3.0` / `CC BY-SA 4.0` | 81 波长物理胶片光谱曲线、9 种暗房相纸数据与显影管线参考（详见 [`LICENSE-SPEKTRAFILM.txt`](LICENSE-SPEKTRAFILM.txt)） |
| **SpektraLab-Android** | [SAINTTaiYi/SpektraLab-Android](https://github.com/SAINTTaiYi/SpektraLab-Android) | `GPL-3.0-or-later` | 暗房调色交互体验、画廊白框底部 EXIF 铭牌与多规格齿孔片边参考 |
| **Spectral Film LUT** | [JanLohse/spectral_film_lut](https://github.com/JanLohse/spectral_film_lut) | `MIT` | 17 款基于实测光谱数据烘焙的 33³ 高精度 3D LUT |
| **OpenDRT / AgX** | [jedypod/open-display-transform](https://github.com/jedypod/open-display-transform) | `MIT` | 高光平滑滚降与色相保真显示映射算法参考 |
| **Filmulator · darktable · RawTherapee / ART · fotufilm** | 开源摄影社区 | `GPL` / 色彩参考 | 显影液局部扩散对比模型与经典色彩平衡参考 |
| **基础运行框架** | `pywebview` · `Pillow` · `NumPy` · `SciPy` · `OpenCV` · `PyInstaller` · `FFmpeg` | `BSD` / `MIT` / `LGPL` | 桌面无边框窗口、全浮点图像处理、EXIF 读写与音视频转码 |

本项目代码以 **[GPL-3.0-or-later](LICENSE)** 许可证开源，详见 [`LICENSE`](LICENSE) 与 [`LICENSE-SPEKTRAFILM.txt`](LICENSE-SPEKTRAFILM.txt)。
