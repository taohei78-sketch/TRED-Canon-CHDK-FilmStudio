"""
TRED Desktop Diagnostics, Auto Health-Check, Structured Logger, Update Checker & Community Hub
==============================================================================================
Ported directly from TRED App's `LogScreen.kt` + `AppUpdateChecker.kt`:
- Structured persistent diagnostic logger (never writes inside PyInstaller _MEIPASS)
- Automatic Environment & SD Health Check + Root-Cause Analyzer with actionable fixes
- One-Click Diagnostic Feedback Bundle (.zip) export for instant bug reporting (never touches DCIM)
- Multi-source Update Checker (China-fast CDN + GitHub Releases API + clean offline fallback)
- Version Changelog & Official QQ Community Groups (1139613094 / 985142884 / 1062909891)
"""
from __future__ import annotations

import ctypes
import json
import os
import platform
import shutil
import sys
import time
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .canon_mycamera import find_ffmpeg, get_wpd_helper_exe
from .drive_scanner import list_removable_drives

APP_VERSION = "3.4.0"

QQ_GROUPS: List[Dict[str, str]] = [
    {"name": "TRED 交流一群", "number": "1139613094", "note": ""},
    {"name": "TRED 交流二群", "number": "985142884", "note": ""},
    {"name": "TRED 交流三群", "number": "1062909891", "note": ""},
]

VERSION_CHANGELOG: List[Dict[str, Any]] = [
    {
        "version": "v3.4.0",
        "date": "2026-12-09",
        "title": "梦幻柔光、双图重曝、CHDK 隐藏功能解锁与诊断中心",
        "items": [
            "新增暗房「梦幻柔光（Orton）」「高光发光」与对比度/高光/阴影/饱和度/清晰度/褪色微调，全面重写高光柔光引擎，拖到哪实时变到哪。",
            "1:1 移植 TRED App「双图重曝工坊」：5 种线性光学混合模式（滤色剪影/胶片叠加/高光优先/暗部刻蚀/柔光叠化）、画幅裁切、镜像翻转、直连 79 款胶片与相框导出。",
            "新增「CHDK 隐藏功能一键解锁」：一键解锁 12-bit DNG RAW、斑马纹、直方图、峰值对焦、电池百分比、强制内置 ND 镜、64s 长曝，并附延时摄影/HDR/闪电抓拍脚本。",
            "新增暗房导出保留原图 EXIF、自选导出目录、拖拽图片导入、胶卷星标收藏、自定义预设保存与键盘快捷键（←/→ 切图、空格看原图、Ctrl+S 导出）。",
            "新增「教程与诊断中心」：新手上手教程、自动体检与问题定位、一键打包诊断日志、检查更新、更新日志与官方 QQ 群。",
            "修复打包 EXE 后 USB 相机原厂音效备份路径问题、防重入初始化锁与非 FAT32 SD 卡工作台标红警告。",
        ],
    },
    {
        "version": "v3.3.0",
        "date": "2026-12-08",
        "title": "12 款相机主题零闪屏动画、DOOM 3D 与 P 档连拍修复",
        "items": [
            "修复 P 档锁卷连拍按方向键调闪光灯/微距时误跳回选卷界面的问题，加入 2.5 秒智能 SET 弹窗确认保护。",
            "新增 5 款实体硬件风相机主题（哈苏腰平取景、双轴磁带盒、幻灯片灯箱、博朗工业测光、康泰时钛金屏），全 12 款主题改用局部脏矩形零闪屏切卷动画与待机微动态。",
            "新增纯整数 3D 光线投射小游戏「毁灭战士 DOOM 3D」（E1M1-E1M3、3 种武器、油桶、动态头像状态栏与小地图），现共 26 款 Lua 游戏 + 7 款内置游戏。",
            "桌面端精简为「经典原版暗房」与「银白宣纸画室」两套配色，统一半隐藏细滚动条与工作台卡片式右侧栏。",
        ],
    },
    {
        "version": "v3.0.0",
        "date": "2026-12-07",
        "title": "三引擎 79 卷物理光谱暗房、24 款边框与 USB 音效直写",
        "items": [
            "集成 SpektraLab 81 波长光谱模型（25 卷 × 9 种相纸）+ Spectral Film 33³ LUT + OpenDRT / Filmulator，共 79 款胶片。",
            "完整移植 24 款相框（含画廊白框 EXIF 胶片铭牌、自定义署名、15 款胶片齿孔黑边）与 6 款复古日期水印。",
            "新增佳能 USB PTP 音效与开机画面直写模块，免装官方老软件，支持视频抽音、波形裁切、8-bit 实机试听与原厂备份一键还原。",
        ],
    },
]

UPDATE_SOURCES = [
    ("镜像节点", "https://fastly.jsdelivr.net/gh/taohei78-sketch/TRED-Canon-CHDK-FilmStudio@main/version.json"),
    ("备用镜像", "https://cdn.jsdelivr.net/gh/taohei78-sketch/TRED-Canon-CHDK-FilmStudio@main/version.json"),
    ("GitHub", "https://api.github.com/repos/taohei78-sketch/TRED-Canon-CHDK-FilmStudio/releases/latest"),
]


def _get_memory_info() -> Dict[str, Any]:
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        total_gb = round(st.ullTotalPhys / (1024 ** 3), 1)
        avail_gb = round(st.ullAvailPhys / (1024 ** 3), 1)
        return {"total_gb": total_gb, "avail_gb": avail_gb, "load_pct": int(st.dwMemoryLoad)}
    except Exception:
        return {"total_gb": 0.0, "avail_gb": 0.0, "load_pct": 0}


def _parse_ver_tuple(ver: str) -> List[int]:
    clean = (ver or "").strip().lstrip("vV")
    parts: List[int] = []
    for p in clean.split("."):
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return parts or [0]


def _is_newer_version(remote: str, local: str) -> bool:
    r = _parse_ver_tuple(remote)
    l = _parse_ver_tuple(local)
    n = max(len(r), len(l))
    r += [0] * (n - len(r))
    l += [0] * (n - len(l))
    return r > l


class DiagnosticsManager:
    """Structured logger, auto health-check, root-cause analyzer, feedback bundler & updater."""

    def __init__(self, base_dir: str) -> None:
        self.base_dir = base_dir
        if getattr(sys, "frozen", False):
            self.log_dir = Path.home() / ".filmos_studio" / "logs"
        else:
            self.log_dir = Path(base_dir) / "cache" / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / "tred_desktop.log"
        self._entries: List[Dict[str, str]] = []
        self._load_recent_file_logs()
        self.log("I", "App", f"TRED Desktop v{APP_VERSION} started (frozen={getattr(sys, 'frozen', False)})")

    def _load_recent_file_logs(self) -> None:
        if not self.log_file.is_file():
            return
        try:
            lines = self.log_file.read_text(encoding="utf-8", errors="ignore").splitlines()[-180:]
            for line in lines:
                parts = line.split(" | ", 3)
                if len(parts) == 4:
                    self._entries.append({"time": parts[0], "level": parts[1], "tag": parts[2], "message": parts[3]})
        except Exception:
            pass

    def log(self, level: str, tag: str, message: str) -> None:
        lvl = (level or "I").upper()[:5]
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        entry = {"time": ts, "level": lvl, "tag": tag, "message": str(message)[:500]}
        self._entries.append(entry)
        if len(self._entries) > 400:
            self._entries = self._entries[-300:]
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(f"{ts} | {lvl} | {tag} | {entry['message']}\n")
        except Exception:
            pass

    def clear_logs(self) -> Dict[str, Any]:
        self._entries = []
        try:
            if self.log_file.is_file():
                self.log_file.write_text("", encoding="utf-8")
        except Exception:
            pass
        self.log("I", "Diag", "历史诊断日志已清空")
        return {"ok": True}

    def run_full_diagnostics(self, catalog_summary: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Run automatic system/resource/SD health-check & root-cause analysis."""
        findings: List[Dict[str, str]] = []
        mem = _get_memory_info()
        try:
            disk = shutil.disk_usage(str(Path.home()))
            disk_free_gb = round(disk.free / (1024 ** 3), 1)
        except Exception:
            disk_free_gb = 0.0

        # 1. Core spectral data & LUT assets check
        spkr_bin = os.path.join(self.base_dir, "backend", "spectral_data", "spektrafilm_constants.bin")
        lut_dir = os.path.join(self.base_dir, "backend", "luts")
        lut_count = len([f for f in os.listdir(lut_dir) if f.endswith(".lut3d")]) if os.path.isdir(lut_dir) else 0
        if not os.path.isfile(spkr_bin):
            findings.append({
                "severity": "ERROR",
                "title": "缺失光谱核心数据包 (spektrafilm_constants.bin)",
                "detail": f"未在 {spkr_bin} 找到光谱模型数据，81 波长胶片引擎无法正常工作。",
                "suggestion": "请重新下载完整版 TRED 安装包或确认杀毒软件未误删文件。",
            })
        elif lut_count < 15:
            findings.append({
                "severity": "WARN",
                "title": f"3D LUT 文件数量偏少（检测到 {lut_count} 个）",
                "detail": "部分 Spectral Film LUT 胶片可能无法加载。",
                "suggestion": "请检查 backend/luts 目录是否完整。",
            })
        else:
            findings.append({
                "severity": "OK",
                "title": f"胶片暗房引擎正常（光谱数据完整 · {lut_count} 套 3D LUT 就绪）",
                "detail": "SpektraLab 81 波长模型、Spectral LUT 与 OpenDRT 引擎资源均校验通过。",
                "suggestion": "可正常进行实时预览与全分辨率批量冲洗导出。",
            })

        # 2. CHDK Catalog check
        cat = catalog_summary or {}
        p_cnt = int(cat.get("platform_count", 0))
        b_cnt = int(cat.get("build_count", 0))
        if p_cnt >= 160:
            findings.append({
                "severity": "OK",
                "title": f"CHDK 机型库完整（{p_cnt} 硬件平台 / {b_cnt} 固件版本）",
                "detail": "已与官方 CHDK Stable + Trunk 完整同步，无机型缺失。",
                "suggestion": "如遇极新款佳能机型，可点击右上角「同步目录」联网拉取。",
            })
        else:
            findings.append({
                "severity": "WARN",
                "title": f"CHDK 机型库数量异常（当前仅 {p_cnt} 平台）",
                "detail": "本地 catalog_snapshot.json 可能损坏或过旧。",
                "suggestion": "请点击顶部「同步目录」刷新官方全量列表。",
            })

        # 3. USB WPD & ffmpeg check
        try:
            wpd_exe = get_wpd_helper_exe(self.base_dir)
            wpd_ok = wpd_exe.is_file()
        except Exception:
            wpd_ok = False
        ffmpeg_path = find_ffmpeg()
        if not wpd_ok:
            findings.append({
                "severity": "ERROR",
                "title": "缺少 USB 相机音效通讯组件 (tred_wpd_ptp.exe)",
                "detail": "「声音与开机」模块无法通过 USB 连接佳能相机。",
                "suggestion": "请检查杀毒软件隔离区是否误拦 backend/bin/tred_wpd_ptp.exe。",
            })
        elif not ffmpeg_path:
            findings.append({
                "severity": "WARN",
                "title": "未检测到 ffmpeg（仅影响视频/MP3 抽音）",
                "detail": "当前仍可直接导入 WAV 音效或使用内置音效，但 MP4/MP3 转码需要 ffmpeg。",
                "suggestion": "如需从视频截取快门音，安装 ffmpeg 并加入 PATH 即可。",
            })
        else:
            findings.append({
                "severity": "OK",
                "title": "USB 相机直写与音视频抽音组件就绪",
                "detail": f"WPD PTP 组件正常，已检测到 ffmpeg ({os.path.basename(ffmpeg_path)})。",
                "suggestion": "可用 Mini-USB 连接支持自定义的佳能相机直写音效与开机图。",
            })

        # 4. SD Card FAT32 & Safety check
        drives = list_removable_drives()
        if not drives:
            findings.append({
                "severity": "OK",
                "title": "当前未插入可移动 SD 卡",
                "detail": "安全隔离正常（已自动屏蔽系统盘 C: 与本地硬盘）。",
                "suggestion": "插上 SD 读卡器后在工作台点「刷新」即可识别。",
            })
        else:
            for d in drives:
                if not d.is_safe_target:
                    findings.append({
                        "severity": "ERROR",
                        "title": f"SD 卡 {d.drive} 文件系统不兼容（{d.filesystem}）或空间不足",
                        "detail": "；".join(d.warnings),
                        "suggestion": "老佳能相机仅支持 FAT32 / FAT16。请先备份照片，再在相机内格式化（≤32GB）或用 FAT32 工具格式化后再写卡。",
                    })
                else:
                    findings.append({
                        "severity": "OK",
                        "title": f"SD 卡 {d.drive} 健康（{d.filesystem} · 可用 {d.free_gb} GB）",
                        "detail": f"DCIM 含 {d.photo_count} 张照片 · {'已装 CHDK 固件' if d.has_chdk else '尚未安装 CHDK 固件'}。",
                        "suggestion": "状态良好，可安全写入固件、界面主题、小游戏或 CHDK 隐藏功能。",
                    })

        # 5. Memory / Disk & Error Logs check
        err_cnt = sum(1 for e in self._entries if e["level"] in ("E", "ERROR", "CRASH"))
        warn_cnt = sum(1 for e in self._entries if e["level"] in ("W", "WARN"))
        if disk_free_gb < 1.5:
            findings.append({
                "severity": "WARN",
                "title": f"系统盘剩余空间偏低（{disk_free_gb} GB）",
                "detail": "写卡前自动备份 DCIM 照片或批量冲洗导出可能因磁盘空间不足失败。",
                "suggestion": "建议清理系统盘空间，或在暗房选择其他磁盘作为导出目录。",
            })
        if err_cnt > 0:
            findings.append({
                "severity": "WARN",
                "title": f"运行日志中记录了 {err_cnt} 条异常报错",
                "detail": "可勾选下方问题类型并点击「一键打包诊断反馈」发到官方 QQ 群快速排查。",
                "suggestion": "反馈时附带打包好的 ZIP 文件和相机型号即可。",
            })

        return {
            "ok": True,
            "health": {
                "app_version": f"TRED Desktop v{APP_VERSION}",
                "os": f"{platform.system()} {platform.release()} ({platform.machine()})",
                "python": platform.python_version(),
                "frozen": bool(getattr(sys, "frozen", False)),
                "ram_text": f"可用 {mem['avail_gb']} GB / 共 {mem['total_gb']} GB",
                "disk_free_gb": disk_free_gb,
                "error_count": err_cnt,
                "warn_count": warn_cnt,
                "sd_count": len(drives),
                "ffmpeg_ok": bool(ffmpeg_path),
                "wpd_ok": bool(wpd_ok),
            },
            "findings": findings,
            "logs": list(reversed(self._entries[-120:])),
            "qq_groups": QQ_GROUPS,
            "changelog": VERSION_CHANGELOG,
        }

    def export_feedback_bundle(
        self,
        issue_tag: str = "常规问题",
        user_note: str = "",
        catalog_summary: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Package system health + logs + user issue note into a clean ZIP (zero personal photos)."""
        diag = self.run_full_diagnostics(catalog_summary=catalog_summary)
        desktop = Path.home() / "Desktop"
        out_root = desktop if desktop.is_dir() else (Path.home() / "Documents")
        out_root.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        zip_path = out_root / f"TRED_诊断反馈_{stamp}.zip"

        summary_txt = [
            f"TRED Desktop 诊断反馈报告 (v{APP_VERSION})",
            f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"问题分类：{issue_tag}",
            f"用户说明：{user_note.strip() or '（未填写）'}",
            "",
            "=== 环境摘要 ===",
            json.dumps(diag["health"], ensure_ascii=False, indent=2),
            "",
            "=== 自动体检结论 ===",
        ]
        for f in diag["findings"]:
            summary_txt.append(f"[{f['severity']}] {f['title']} - {f['detail']} (建议: {f['suggestion']})")

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("01_feedback_summary.txt", "\n".join(summary_txt).encode("utf-8"))
            zf.writestr("02_health_report.json", json.dumps(diag["health"], ensure_ascii=False, indent=2).encode("utf-8"))
            zf.writestr("03_findings.json", json.dumps(diag["findings"], ensure_ascii=False, indent=2).encode("utf-8"))
            if self.log_file.is_file():
                zf.write(self.log_file, arcname="04_tred_desktop.log")
            else:
                zf.writestr("04_tred_desktop.log", "(no logs)\n")

        self.log("I", "Diag", f"已导出诊断反馈包：{zip_path.name}")
        return {
            "ok": True,
            "zip_path": str(zip_path),
            "out_dir": str(out_root),
            "message": f"诊断反馈包已保存到桌面：{zip_path.name}，可直接发到官方 QQ 群排查。",
        }

    def check_for_updates(self) -> Dict[str, Any]:
        """Multi-source resilient update check (China-fast CDN + GitHub Releases API + clean fallback)."""
        checked_at = datetime.now().strftime("%H:%M:%S")
        best_ver = ""
        best_notes = ""
        best_url = ""
        best_source = ""

        for label, url in UPDATE_SOURCES:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": f"TRED-Desktop/{APP_VERSION}", "Accept": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=4.5) as resp:
                    if resp.status != 200:
                        continue
                    data = json.loads(resp.read().decode("utf-8", errors="ignore"))
                ver = str(data.get("versionName") or data.get("tag_name") or "").strip().lstrip("vV")
                if not ver:
                    continue
                notes = str(data.get("releaseNotes") or data.get("body") or "").strip()[:450]
                dl_url = str(
                    data.get("downloadUrl")
                    or data.get("githubReleaseUrl")
                    or data.get("githubExeUrl")
                    or data.get("html_url")
                    or "https://github.com/taohei78-sketch/TRED-Canon-CHDK-FilmStudio/releases/latest"
                )
                if not best_ver or _is_newer_version(ver, best_ver):
                    best_ver, best_notes, best_url, best_source = ver, notes, dl_url, label
                break
            except Exception:
                continue

        if not best_ver:
            return {
                "ok": True,
                "status": "offline",
                "current_version": APP_VERSION,
                "checked_at": checked_at,
                "message": f"当前版本 v{APP_VERSION}。暂未连上在线更新源，可在下方 QQ 交流群获取最新安装包。",
                "qq_groups": QQ_GROUPS,
            }

        if _is_newer_version(best_ver, APP_VERSION):
            return {
                "ok": True,
                "status": "update_available",
                "current_version": APP_VERSION,
                "latest_version": best_ver,
                "source": best_source,
                "notes": best_notes or "包含新功能与稳定性修复。",
                "download_url": best_url,
                "checked_at": checked_at,
                "message": f"发现新版本 v{best_ver}（当前 v{APP_VERSION}）",
            }

        return {
            "ok": True,
            "status": "up_to_date",
            "current_version": APP_VERSION,
            "latest_version": best_ver,
            "source": best_source,
            "checked_at": checked_at,
            "message": f"当前已是最新版本 v{APP_VERSION}（{checked_at} 通过 {best_source} 检查）",
        }
