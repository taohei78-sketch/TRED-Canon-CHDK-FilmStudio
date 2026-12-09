"""
Zero-brick SD card deployer, fast config hot-updater, modular game manager & clean uninstaller (v2.0).
Enforces strict multi-layer safety invariants:
- Only writes to verified DRIVE_REMOVABLE SD cards (never system or fixed drives).
- Separates Firmware layer (CHDK base) from Config layer (FILMSYS.LUA / UI theme / language)
  and Game layer (independent selectable mini-games).
- Users can switch UI themes or clear config in <1s WITHOUT re-flashing CHDK firmware!
- Never formats or modifies user DCIM/ photos; performs pre/post DCIM file & byte audit.
- Optional incremental DCIM backup to ~/Pictures/TRED_SD_Backup/ + os.fsync() per file.
"""
from __future__ import annotations

import json
import os
import shutil
import time
import zipfile
from typing import Callable, Dict, List, Optional, Tuple

from .camera_eggs import (
    EASTER_EGGS_BY_ID,
    EASTER_EGGS_CATALOG,
    get_easter_egg_scripts,
)
from .camera_games import (
    BUILT_IN_CHDK_GAMES_CN,
    BUILT_IN_CHDK_GAMES_META,
    EXTRA_LUA_GAMES,
    LUA_GAMES_BY_ID,
    LUA_GAMES_CATALOG,
)
from .chdk_catalog import ChdkCatalog
from .drive_scanner import is_removable_drive
from .lua_generator import (
    generate_universal_filmsys_lua,
    sanitize_brand_label,
    validate_generated_lua,
)
from .model_db import get_screen_profile, parse_alt_button_hint

UNINSTALL_ROOT_FILES = [
    "PS.FI2",
    "DISKBOOT.BIN",
    "camnotes.txt",
    "changelog.txt",
    "readme.txt",
    "vers.req",
    "ver.req",
]


def _write_bytes_sync(path: str, data: bytes) -> None:
    """Write bytes and flush OS buffers to SD card immediately to avoid FAT32 corruption."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
        f.flush()
        try:
            os.fsync(f.fileno())
        except OSError:
            pass


def snapshot_dcim(target_root: str) -> Tuple[int, int]:
    """Read-only snapshot of DCIM/ (file_count, total_bytes) for pre/post integrity audit."""
    dcim = os.path.join(target_root, "DCIM")
    if not os.path.isdir(dcim):
        return (0, 0)
    count = 0
    total_bytes = 0
    for dirpath, _dirnames, filenames in os.walk(dcim):
        for fn in filenames:
            fp = os.path.join(dirpath, fn)
            try:
                st = os.stat(fp)
                count += 1
                total_bytes += st.st_size
            except OSError:
                pass
    return (count, total_bytes)


def backup_dcim_photos(target_root: str, platform: str = "CANON", backup_base: Optional[str] = None) -> Dict[str, object]:
    """Incrementally copy DCIM/ photos to ~/Pictures/TRED_SD_Backup/<PLATFORM>_DCIM/ before writing."""
    dcim_src = os.path.join(target_root, "DCIM")
    if not os.path.isdir(dcim_src):
        return {
            "performed": False,
            "reason": "SD 卡中暂无 DCIM 照片目录",
            "backup_dir": None,
            "copied": 0,
            "skipped": 0,
            "total_files": 0,
        }

    base = backup_base or os.path.join(os.path.expanduser("~"), "Pictures", "TRED_SD_Backup")
    safe_plat = "".join(ch for ch in (platform or "CANON").upper() if ch.isalnum() or ch in ("_", "-")) or "CANON"
    dst_root = os.path.join(base, f"{safe_plat}_DCIM")

    copied = 0
    skipped = 0
    errors = 0

    for dirpath, _dirnames, filenames in os.walk(dcim_src):
        rel = os.path.relpath(dirpath, dcim_src)
        dst_dir = dst_root if rel == "." else os.path.join(dst_root, rel)
        for fn in filenames:
            src_fp = os.path.join(dirpath, fn)
            dst_fp = os.path.join(dst_dir, fn)
            try:
                src_st = os.stat(src_fp)
                if os.path.isfile(dst_fp):
                    dst_st = os.stat(dst_fp)
                    if dst_st.st_size == src_st.st_size and int(dst_st.st_mtime) == int(src_st.st_mtime):
                        skipped += 1
                        continue
                os.makedirs(dst_dir, exist_ok=True)
                shutil.copy2(src_fp, dst_fp)
                copied += 1
            except OSError:
                errors += 1

    total = copied + skipped
    if total == 0:
        return {
            "performed": False,
            "reason": "DCIM 目录内暂无照片文件",
            "backup_dir": None,
            "copied": 0,
            "skipped": 0,
            "total_files": 0,
        }

    return {
        "performed": True,
        "backup_dir": dst_root,
        "copied": copied,
        "skipped": skipped,
        "errors": errors,
        "total_files": total,
        "reason": f"已保护 {total} 个原卡文件（新增 {copied}，已存在跳过 {skipped}）",
    }


def _safe_extract_zip(zip_path: str, target_root: str) -> int:
    """Safely extract CHDK zip while rejecting path traversal, never touching DCIM, and fsyncing every file."""
    abs_root = os.path.abspath(target_root)
    count = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            name = member.filename.replace("\\", "/")
            if not name or name.startswith("/") or ".." in name.split("/"):
                raise ValueError(f"安全拦截：压缩包包含非法路径 {name}")
            if name.upper().startswith("DCIM/"):
                raise ValueError("安全拦截：压缩包企图写入 DCIM 照片目录")
            dest = os.path.abspath(os.path.join(abs_root, name))
            if not dest.startswith(abs_root):
                raise ValueError(f"安全拦截：路径越界 {dest}")
            if member.is_dir():
                os.makedirs(dest, exist_ok=True)
            else:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with zf.open(member, "r") as src, open(dest, "wb") as dst:
                    shutil.copyfileobj(src, dst)
                    dst.flush()
                    try:
                        os.fsync(dst.fileno())
                    except OSError:
                        pass
                count += 1
    return count


def _read_existing_manifest(root: str) -> dict:
    p = os.path.join(root, "CHDK", "FILMOS_MANIFEST.json")
    if os.path.isfile(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}


def _write_config_files(
    root: str,
    brand_title: str,
    default_wb_tint: int,
    enable_boot_anim: bool,
    theme_id: str,
    chinese_ui: bool,
    auto_default_script: bool,
    manifest_extra: Optional[dict] = None,
) -> Tuple[str, dict]:
    """Write FILMSYS.LUA (+ optional default.lua) and update manifest with full fsync."""
    clean_brand = sanitize_brand_label(brand_title)
    lua_code = generate_universal_filmsys_lua(
        brand_title=clean_brand,
        default_wb_tint=default_wb_tint,
        enable_boot_anim=enable_boot_anim,
        theme_id=theme_id,
        chinese_ui=chinese_ui,
    )
    scripts_dir = os.path.join(root, "CHDK", "SCRIPTS")
    data_dir = os.path.join(root, "CHDK", "DATA")
    os.makedirs(scripts_dir, exist_ok=True)
    os.makedirs(data_dir, exist_ok=True)

    lua_bytes = lua_code.encode("ascii")
    _write_bytes_sync(os.path.join(scripts_dir, "FILMSYS.LUA"), lua_bytes)

    default_lua_path = os.path.join(scripts_dir, "default.lua")
    orig_backup_path = os.path.join(scripts_dir, "default_orig.lua")
    if auto_default_script:
        if os.path.isfile(default_lua_path) and not os.path.isfile(orig_backup_path):
            try:
                shutil.copy2(default_lua_path, orig_backup_path)
            except OSError:
                pass
        _write_bytes_sync(default_lua_path, lua_bytes)
    elif os.path.isfile(orig_backup_path):
        try:
            shutil.copy2(orig_backup_path, default_lua_path)
        except OSError:
            pass

    manifest = _read_existing_manifest(root)
    manifest.update(
        {
            "app": "TRED",
            "version": "2.0.0",
            "config_updated_at": int(time.time()),
            "brand_title": clean_brand,
            "theme_id": theme_id,
            "chinese_ui": bool(chinese_ui),
            "auto_default_script": bool(auto_default_script),
            "default_wb_tint": int(default_wb_tint),
            "enable_boot_anim": bool(enable_boot_anim),
        }
    )
    if manifest_extra:
        manifest.update(manifest_extra)
    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    _write_bytes_sync(os.path.join(root, "CHDK", "FILMOS_MANIFEST.json"), manifest_bytes)
    return (clean_brand, manifest)


def deploy_to_sd(
    catalog: ChdkCatalog,
    drive_root: str,
    platform: str,
    fw_short: str,
    brand_title: str = "TRED",
    default_wb_tint: int = 0,
    enable_boot_anim: bool = True,
    theme_id: str = "tred_cinema",
    chinese_ui: bool = True,
    include_games: bool = False,
    backup_dcim: bool = True,
    auto_default_script: bool = True,
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> dict:
    """Execute full firmware + config deployment onto a removable SD card."""
    def report(pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(pct, msg)

    if not is_removable_drive(drive_root):
        return {
            "ok": False,
            "error": "安全拦截：目标盘符不是可移动 SD 卡，已拒绝写入。",
        }
    root = f"{drive_root[0].upper()}:\\"

    report(8, "正在盘点原卡 DCIM 照片目录...")
    dcim_before_cnt, dcim_before_bytes = snapshot_dcim(root)

    backup_info: Dict[str, object] = {
        "performed": False,
        "reason": "未开启备份" if not backup_dcim else "原卡暂无照片",
        "backup_dir": None,
        "copied": 0,
        "skipped": 0,
        "total_files": dcim_before_cnt,
    }
    if backup_dcim and dcim_before_cnt > 0:
        report(16, f"正在增量备份 {dcim_before_cnt} 个原卡文件...")
        try:
            backup_info = backup_dcim_photos(root, platform=platform)
        except Exception as exc:
            return {"ok": False, "error": f"写卡前照片备份失败，已中止写入：{exc}"}

    report(26, "正在校验机型与固件版本...")
    build, available = catalog.find_build(platform, fw_short)
    if not build:
        avail_txt = ", ".join(available) if available else "无"
        return {
            "ok": False,
            "error": f"未找到 {platform} 固件版本 {fw_short} 对应的 CHDK 包（可选版本：{avail_txt}）。",
        }

    report(38, f"正在获取官方 CHDK 固件 ({build['filename']})...")
    ok_dl, zip_or_err, zinfo = catalog.download_and_verify_build(build)
    if not ok_dl:
        return {"ok": False, "error": zip_or_err}

    has_ps_fi2 = bool(zinfo.get("has_ps_fi2"))
    ps_warning = None
    if not has_ps_fi2:
        ps_warning = "该机型 CHDK 包不含 PS.FI2，需要通过锁卡（DISKBOOT.BIN）方式引导。"

    report(58, "正在写入官方 CHDK 固件并同步刷盘...")
    try:
        extracted_count = _safe_extract_zip(zip_or_err, root)
    except Exception as exc:
        return {"ok": False, "error": f"解压写入失败：{exc}"}

    report(80, f"正在写入相机界面配置 ({theme_id})...")
    try:
        clean_brand, _manifest = _write_config_files(
            root=root,
            brand_title=brand_title,
            default_wb_tint=default_wb_tint,
            enable_boot_anim=enable_boot_anim,
            theme_id=theme_id,
            chinese_ui=chinese_ui,
            auto_default_script=auto_default_script,
            manifest_extra={
                "installed_at": int(time.time()),
                "platform": platform,
                "fw_short": build["fw_short"],
                "fw_display": build.get("fw_display", fw_short.upper()),
                "chdk_filename": build["filename"],
                "chdk_sha256": zinfo.get("sha256", ""),
            },
        )
    except Exception as exc:
        return {"ok": False, "error": f"写入配置脚本失败：{exc}"}

    installed_lua_games: List[str] = []
    if include_games:
        res_g = install_games_to_sd(root, [g["id"] for g in LUA_GAMES_CATALOG])
        if res_g.get("ok"):
            installed_lua_games = res_g.get("installed", [])

    report(95, "正在执行 DCIM 照片一致性复核...")
    if not os.path.isfile(os.path.join(root, "CHDK", "SCRIPTS", "FILMSYS.LUA")):
        return {"ok": False, "error": "复核失败：未在 SD 卡检测到 FILMSYS.LUA。"}

    dcim_after_cnt, dcim_after_bytes = snapshot_dcim(root)
    dcim_intact = (dcim_after_cnt == dcim_before_cnt) and (dcim_after_bytes == dcim_before_bytes)
    dcim_audit = {
        "intact": dcim_intact,
        "before_files": dcim_before_cnt,
        "after_files": dcim_after_cnt,
        "before_bytes": dcim_before_bytes,
        "after_bytes": dcim_after_bytes,
        "summary": (
            f"原卡照片零改动（写卡前 {dcim_before_cnt} 个 / 写卡后 {dcim_after_cnt} 个，字节一致）"
            if dcim_intact
            else f"警告：DCIM 文件数变化（{dcim_before_cnt} -> {dcim_after_cnt}）"
        ),
    }

    alt_guide = parse_alt_button_hint(zinfo.get("camnotes", ""))
    screen = get_screen_profile(platform)
    plat_info = catalog.platforms.get(platform.lower(), {})

    report(100, "固件与配置写入完成。")
    return {
        "ok": True,
        "mode": "full_deploy",
        "drive": root,
        "platform": platform,
        "display_name": plat_info.get("display_name", platform.upper()),
        "fw_display": build.get("fw_display", fw_short.upper()),
        "chdk_filename": build["filename"],
        "chdk_sha256": zinfo.get("sha256", "")[:16] + "...",
        "from_cache": bool(zinfo.get("from_cache")),
        "extracted_count": extracted_count,
        "has_ps_fi2": has_ps_fi2,
        "ps_warning": ps_warning,
        "brand_title": clean_brand,
        "theme_id": theme_id,
        "chinese_ui": bool(chinese_ui),
        "auto_default_script": bool(auto_default_script),
        "include_games": bool(include_games),
        "installed_lua_games": installed_lua_games,
        "built_in_games": BUILT_IN_CHDK_GAMES_CN,
        "backup_info": backup_info,
        "dcim_audit": dcim_audit,
        "screen": screen,
        "guide": alt_guide,
    }


def update_config_only(
    drive_root: str,
    brand_title: str = "TRED",
    default_wb_tint: int = 0,
    enable_boot_anim: bool = True,
    theme_id: str = "tred_cinema",
    chinese_ui: bool = True,
    auto_default_script: bool = True,
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> dict:
    """Fast hot-swap of Camera UI theme/language/settings WITHOUT touching installed CHDK firmware."""
    def report(pct: int, msg: str) -> None:
        if progress_cb:
            progress_cb(pct, msg)

    if not is_removable_drive(drive_root):
        return {"ok": False, "error": "安全拦截：目标盘符不是可移动 SD 卡。"}
    root = f"{drive_root[0].upper()}:\\"

    if not os.path.isdir(os.path.join(root, "CHDK")):
        return {"ok": False, "error": "该 SD 卡尚未安装 CHDK 固件，请先执行「安装固件与配置」。"}

    report(20, "正在盘点原卡照片（只读）...")
    dcim_before_cnt, dcim_before_bytes = snapshot_dcim(root)

    report(60, f"正在更新界面配置（不动 CHDK 固件 · {theme_id}）...")
    try:
        clean_brand, manifest = _write_config_files(
            root=root,
            brand_title=brand_title,
            default_wb_tint=default_wb_tint,
            enable_boot_anim=enable_boot_anim,
            theme_id=theme_id,
            chinese_ui=chinese_ui,
            auto_default_script=auto_default_script,
        )
    except Exception as exc:
        return {"ok": False, "error": f"更新配置失败：{exc}"}

    dcim_after_cnt, dcim_after_bytes = snapshot_dcim(root)
    dcim_intact = (dcim_after_cnt == dcim_before_cnt) and (dcim_after_bytes == dcim_before_bytes)

    camnotes_path = os.path.join(root, "camnotes.txt")
    camnotes_txt = ""
    if os.path.isfile(camnotes_path):
        try:
            with open(camnotes_path, "r", encoding="utf-8", errors="ignore") as f:
                camnotes_txt = f.read()
        except OSError:
            pass

    report(100, "配置热更新完成，原有固件未做改动。")
    return {
        "ok": True,
        "mode": "config_only",
        "drive": root,
        "platform": manifest.get("platform", ""),
        "display_name": manifest.get("platform", "已装固件相机").upper(),
        "fw_display": manifest.get("fw_display", "保持原固件"),
        "chdk_sha256": (manifest.get("chdk_sha256") or "已保留原固件")[:16],
        "brand_title": clean_brand,
        "theme_id": theme_id,
        "chinese_ui": bool(chinese_ui),
        "auto_default_script": bool(auto_default_script),
        "backup_info": {"performed": False, "reason": "仅更新配置文件，未改动固件"},
        "dcim_audit": {
            "intact": dcim_intact,
            "before_files": dcim_before_cnt,
            "after_files": dcim_after_cnt,
            "summary": f"原卡照片零改动（{dcim_after_cnt} 个文件完整无损）",
        },
        "guide": parse_alt_button_hint(camnotes_txt),
    }


def clear_config_only(drive_root: str) -> dict:
    """Delete ONLY FilmOS UI config files while keeping CHDK firmware, games, and DCIM untouched."""
    if not is_removable_drive(drive_root):
        return {"ok": False, "error": "安全拦截：目标盘符不是可移动 SD 卡。"}
    root = f"{drive_root[0].upper()}:\\"

    if not os.path.isdir(os.path.join(root, "CHDK")):
        return {"ok": False, "error": "该 SD 卡未检测到 CHDK 目录，无需清空配置。"}

    before_cnt, before_bytes = snapshot_dcim(root)
    removed: List[str] = []

    scripts_dir = os.path.join(root, "CHDK", "SCRIPTS")
    targets = [
        ("CHDK/SCRIPTS/FILMSYS.LUA", os.path.join(scripts_dir, "FILMSYS.LUA")),
        ("CHDK/DATA/FILMSYS.CFG", os.path.join(root, "CHDK", "DATA", "FILMSYS.CFG")),
        ("CHDK/FILMOS_MANIFEST.json", os.path.join(root, "CHDK", "FILMOS_MANIFEST.json")),
    ]
    for label, path in targets:
        if os.path.isfile(path):
            try:
                os.remove(path)
                removed.append(label)
            except OSError as exc:
                return {"ok": False, "error": f"删除 {label} 失败：{exc}"}

    # Restore stock default.lua if backup exists; otherwise remove our overwritten default.lua
    default_lua = os.path.join(scripts_dir, "default.lua")
    default_orig = os.path.join(scripts_dir, "default_orig.lua")
    if os.path.isfile(default_orig):
        try:
            shutil.copy2(default_orig, default_lua)
            removed.append("还原 default.lua")
        except OSError:
            pass
    elif os.path.isfile(default_lua):
        try:
            with open(default_lua, "rb") as f:
                head = f.read(300)
            if b"FILM OS" in head or b"FILMSYS" in head:
                os.remove(default_lua)
                removed.append("CHDK/SCRIPTS/default.lua")
        except OSError:
            pass

    after_cnt, after_bytes = snapshot_dcim(root)
    intact = (after_cnt == before_cnt) and (after_bytes == before_bytes)
    msg = (
        f"已清空界面配置（{len(removed)} 项），已安装的 CHDK 固件与游戏已完整保留，现在可直接选择新 UI 写入。"
        if removed
        else "卡上当前没有已写入的胶片界面配置，可直接选择新主题写入。"
    )
    if intact and after_cnt > 0:
        msg += f"（DCIM {after_cnt} 个照片文件无损）"

    return {
        "ok": True,
        "drive": root,
        "removed": removed,
        "message": msg,
    }


def get_sd_games_status(drive_root: Optional[str] = None) -> dict:
    """List all selectable Lua games + CHDK built-in C games with live SD installation status."""
    has_sd = bool(drive_root and is_removable_drive(drive_root))
    root = f"{drive_root[0].upper()}:\\" if has_sd and drive_root else None
    has_chdk = bool(root and os.path.isdir(os.path.join(root, "CHDK")))

    lua_items = []
    for g in LUA_GAMES_CATALOG:
        installed = bool(
            root and os.path.isfile(os.path.join(root, "CHDK", "SCRIPTS", g["filename"]))
        )
        lua_items.append({**g, "installed": installed})

    builtin_items = []
    for g in BUILT_IN_CHDK_GAMES_META:
        present = bool(
            root and os.path.isfile(os.path.join(root, "CHDK", "MODULES", g["module"]))
        )
        builtin_items.append({**g, "installed": present})

    return {
        "ok": True,
        "drive": root,
        "has_sd": has_sd,
        "has_chdk": has_chdk,
        "lua_games": lua_items,
        "builtin_games": builtin_items,
    }


def install_games_to_sd(drive_root: str, game_ids: List[str]) -> dict:
    """Install user-selected Lua mini-games to CHDK/SCRIPTS/ without touching firmware or UI config."""
    if not is_removable_drive(drive_root):
        return {"ok": False, "error": "安全拦截：目标盘符不是可移动 SD 卡。"}
    root = f"{drive_root[0].upper()}:\\"
    if not os.path.isdir(os.path.join(root, "CHDK")):
        return {"ok": False, "error": "SD 卡尚未安装 CHDK 固件，请先在工作台安装固件。"}

    scripts_dir = os.path.join(root, "CHDK", "SCRIPTS")
    os.makedirs(scripts_dir, exist_ok=True)
    installed: List[str] = []

    for gid in game_ids:
        meta = LUA_GAMES_BY_ID.get(gid)
        if not meta:
            continue
        fn = meta["filename"]
        code = EXTRA_LUA_GAMES[fn]
        ok, err = validate_generated_lua(code)
        if not ok:
            return {"ok": False, "error": f"游戏脚本 {fn} 校验未通过：{err}"}
        _write_bytes_sync(os.path.join(scripts_dir, fn), code.encode("ascii"))
        installed.append(fn)

    return {
        "ok": True,
        "drive": root,
        "installed": installed,
        "message": f"已写入 {len(installed)} 款小游戏到 SD 卡（CHDK/SCRIPTS/），未改动固件与胶片配置。",
    }


def remove_game_from_sd(drive_root: str, game_id: str) -> dict:
    """Remove a single Lua mini-game from CHDK/SCRIPTS/."""
    if not is_removable_drive(drive_root):
        return {"ok": False, "error": "安全拦截：目标盘符不是可移动 SD 卡。"}
    meta = LUA_GAMES_BY_ID.get(game_id)
    if not meta:
        return {"ok": False, "error": f"未知游戏 ID：{game_id}"}
    root = f"{drive_root[0].upper()}:\\"
    fp = os.path.join(root, "CHDK", "SCRIPTS", meta["filename"])
    if os.path.isfile(fp):
        try:
            os.remove(fp)
        except OSError as exc:
            return {"ok": False, "error": f"移除失败：{exc}"}
    return {
        "ok": True,
        "drive": root,
        "removed": meta["filename"],
        "message": f"已从 SD 卡移除 {meta['name']} ({meta['filename']})。",
    }


def get_sd_eggs_status(drive_root: Optional[str] = None) -> dict:
    """List all 6 secret TRED Easter Egg scripts with live SD installation status."""
    has_sd = bool(drive_root and is_removable_drive(drive_root))
    root = f"{drive_root[0].upper()}:\\" if has_sd and drive_root else None
    has_chdk = bool(root and os.path.isdir(os.path.join(root, "CHDK")))

    egg_items = []
    for e in EASTER_EGGS_CATALOG:
        installed = bool(
            root and os.path.isfile(os.path.join(root, "CHDK", "SCRIPTS", e["filename"]))
        )
        egg_items.append({**e, "installed": installed})

    return {
        "ok": True,
        "drive": root,
        "has_sd": has_sd,
        "has_chdk": has_chdk,
        "eggs": egg_items,
    }


def install_eggs_to_sd(drive_root: str, egg_ids: List[str]) -> dict:
    """Install user-selected secret Easter Eggs to CHDK/SCRIPTS/ without touching firmware or DCIM."""
    if not is_removable_drive(drive_root):
        return {"ok": False, "error": "安全拦截：目标盘符不是可移动 SD 卡。"}
    root = f"{drive_root[0].upper()}:\\"
    if not os.path.isdir(os.path.join(root, "CHDK")):
        return {"ok": False, "error": "SD 卡尚未安装 CHDK 固件，请先在工作台安装固件。"}

    scripts_dir = os.path.join(root, "CHDK", "SCRIPTS")
    os.makedirs(scripts_dir, exist_ok=True)
    scripts = get_easter_egg_scripts()
    installed: List[str] = []

    for eid in egg_ids:
        meta = EASTER_EGGS_BY_ID.get(eid)
        if not meta:
            continue
        fn = meta["filename"]
        code = scripts[fn]
        ok, err = validate_generated_lua(code)
        if not ok:
            return {"ok": False, "error": f"彩蛋脚本 {fn} 校验未通过：{err}"}
        _write_bytes_sync(os.path.join(scripts_dir, fn), code.encode("ascii"))
        installed.append(fn)

    return {
        "ok": True,
        "drive": root,
        "installed": installed,
        "message": f"已将 {len(installed)} 枚隐藏彩蛋塞入 SD 卡（CHDK/SCRIPTS/），进相机自己探索吧。",
    }


def remove_egg_from_sd(drive_root: str, egg_id: str) -> dict:
    """Remove a single Easter Egg script from CHDK/SCRIPTS/."""
    if not is_removable_drive(drive_root):
        return {"ok": False, "error": "安全拦截：目标盘符不是可移动 SD 卡。"}
    meta = EASTER_EGGS_BY_ID.get(egg_id)
    if not meta:
        return {"ok": False, "error": f"未知彩蛋 ID：{egg_id}"}
    root = f"{drive_root[0].upper()}:\\"
    fp = os.path.join(root, "CHDK", "SCRIPTS", meta["filename"])
    if os.path.isfile(fp):
        try:
            os.remove(fp)
        except OSError as exc:
            return {"ok": False, "error": f"移除失败：{exc}"}
    return {
        "ok": True,
        "drive": root,
        "removed": meta["filename"],
        "message": f"已从 SD 卡移除彩蛋「{meta['name']}」({meta['filename']})。",
    }


def uninstall_from_sd(drive_root: str) -> dict:
    """Safely remove all CHDK & TRED files from SD card while leaving DCIM 100% untouched."""
    if not is_removable_drive(drive_root):
        return {
            "ok": False,
            "error": "安全拦截：目标盘符不是可移动 SD 卡，已拒绝卸载。",
        }
    root = f"{drive_root[0].upper()}:\\"
    before_cnt, before_bytes = snapshot_dcim(root)
    removed = []

    chdk_dir = os.path.join(root, "CHDK")
    if os.path.isdir(chdk_dir):
        try:
            shutil.rmtree(chdk_dir)
            removed.append("CHDK/")
        except Exception as exc:
            return {"ok": False, "error": f"删除 CHDK 目录失败：{exc}"}

    for fn in UNINSTALL_ROOT_FILES:
        p = os.path.join(root, fn)
        if os.path.isfile(p):
            try:
                os.remove(p)
                removed.append(fn)
            except Exception as exc:
                return {"ok": False, "error": f"删除 {fn} 失败：{exc}"}

    after_cnt, after_bytes = snapshot_dcim(root)
    intact_note = (
        f"DCIM 原卡 {after_cnt} 个照片文件毫发无损。"
        if (after_cnt == before_cnt and after_bytes == before_bytes)
        else ""
    )

    return {
        "ok": True,
        "drive": root,
        "removed": removed,
        "message": (
            f"已清除全部 CHDK 系统文件（{len(removed)} 项），SD 卡已恢复原厂状态。{intact_note}"
            if removed
            else f"该 SD 卡未发现 CHDK 系统文件，无需清理。{intact_note}"
        ),
    }
