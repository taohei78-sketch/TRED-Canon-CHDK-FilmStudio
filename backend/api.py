"""
PyWebView JS-to-Python API bridge for TRED (v2.0).
Provides:
- Frameless window controls (minimize, maximize, close)
- 1:1 exact CHDK camera LCD pixel preview rendering (480x240 & 360x240)
- Separate Firmware deploy vs fast Config hot-update vs Clear-config-only
- Standalone Mini-Game module (check / install / remove individual games)
"""
from __future__ import annotations

import base64
import json
import os
import sys
import webbrowser
from pathlib import Path
from typing import Any, Dict, List, Optional

from .camera_eggs import EASTER_EGGS_CATALOG
from .camera_games import BUILT_IN_CHDK_GAMES_META, LUA_GAMES_CATALOG
from .camera_themes import CAMERA_THEMES_METADATA
from .canon_exif import parse_canon_jpeg
from .canon_mycamera import (
    CanonMyCameraManager,
    analyze_media_file,
    transcode_canon_wav,
)
from .chdk_catalog import ChdkCatalog
from .chdk_pro import (
    CHDK_PRO_FEATURES_META,
    PRO_UTILITY_SCRIPTS_META,
    deploy_chdk_pro_to_sd,
    get_chdk_pro_status,
)
from .darkroom import DarkroomEngine
from .deployer import (
    clear_config_only,
    deploy_to_sd,
    get_sd_eggs_status,
    get_sd_games_status,
    install_eggs_to_sd,
    install_games_to_sd,
    remove_egg_from_sd,
    remove_game_from_sd,
    uninstall_from_sd,
    update_config_only,
)
from .diagnostics import (
    APP_VERSION,
    QQ_GROUPS,
    VERSION_CHANGELOG,
    DiagnosticsManager,
)
from .double_exposure import (
    DOUBLE_EXPOSURE_GATES,
    DOUBLE_EXPOSURE_MODES,
    DoubleExposureStudio,
)
from .drive_scanner import eject_drive, list_removable_drives
from .lcd_renderer import render_camera_lcd_data_uri
from .lua_generator import FILM_PRESETS_METADATA, sanitize_brand_label
from .model_db import get_screen_profile, match_platform


class StudioAPI:
    def __init__(self, base_dir: str, mirror_base_url: Optional[str] = None) -> None:
        self.base_dir = base_dir
        self.catalog = ChdkCatalog(base_dir=base_dir, mirror_base_url=mirror_base_url)
        self.mycam = CanonMyCameraManager(base_dir=base_dir)
        self.darkroom = DarkroomEngine(base_dir=base_dir)
        self.double_exp = DoubleExposureStudio(self.darkroom)
        self.diag = DiagnosticsManager(base_dir=base_dir)
        self._window = None
        self._is_maximized = False

    def attach_window(self, window: Any) -> None:
        self._window = window

    # ---- Frameless Native Window Controls ----
    def win_minimize(self) -> Dict[str, Any]:
        if self._window is not None:
            try:
                self._window.minimize()
            except Exception:
                pass
        return {"ok": True}

    def win_toggle_maximize(self) -> Dict[str, Any]:
        if self._window is not None:
            try:
                if self._is_maximized:
                    self._window.restore()
                    self._is_maximized = False
                else:
                    self._window.maximize()
                    self._is_maximized = True
            except Exception:
                pass
        return {"ok": True, "maximized": self._is_maximized}

    def win_close(self) -> Dict[str, Any]:
        if self._window is not None:
            try:
                self._window.destroy()
            except Exception:
                pass
        return {"ok": True}

    def _emit_progress(self, pct: int, message: str) -> None:
        if self._window is not None:
            try:
                payload = json.dumps({"pct": pct, "message": message}, ensure_ascii=False)
                self._window.evaluate_js(f"window.__onDeployProgress && window.__onDeployProgress({payload});")
            except Exception:
                pass

    def _emit_darkroom_progress(self, pct: int, message: str) -> None:
        if self._window is not None:
            try:
                payload = json.dumps({"pct": pct, "message": message}, ensure_ascii=False)
                self._window.evaluate_js(f"window.__onDarkroomProgress && window.__onDarkroomProgress({payload});")
            except Exception:
                pass

    # ---- Bootstrap & 1:1 Exact Camera Preview ----
    def get_init_state(self) -> Dict[str, Any]:
        return {
            "app_name": "TRED",
            "version": APP_VERSION,
            "catalog": self.catalog.summary(),
            "presets": FILM_PRESETS_METADATA,
            "themes": CAMERA_THEMES_METADATA,
            "darkroom_looks": self.darkroom.list_looks(),
            "darkroom_papers": self.darkroom.list_papers(),
            "darkroom_finishes": self.darkroom.list_finishes(),
            "darkroom_frames": self.darkroom.list_frame_styles(),
            "darkroom_date_stamps": self.darkroom.list_date_stamp_styles(),
            "double_exp_modes": DOUBLE_EXPOSURE_MODES,
            "double_exp_gates": DOUBLE_EXPOSURE_GATES,
            "chdk_pro_features": CHDK_PRO_FEATURES_META,
            "chdk_pro_scripts": PRO_UTILITY_SCRIPTS_META,
            "qq_groups": QQ_GROUPS,
            "changelog": VERSION_CHANGELOG,
            "lua_games": LUA_GAMES_CATALOG,
            "builtin_games": BUILT_IN_CHDK_GAMES_META,
            "easter_eggs": EASTER_EGGS_CATALOG,
            "drives": [d.to_dict() for d in list_removable_drives()],
        }

    def render_camera_preview(
        self,
        theme_id: str = "tred_cinema",
        film_idx: int = 0,
        wb_tint: int = 0,
        chinese_ui: bool = True,
        brand_title: str = "TRED",
        wide: bool = True,
    ) -> Dict[str, Any]:
        """Return 1:1 exact pixel PNG of the camera LCD screen (480x240 or 360x240)."""
        data_uri = render_camera_lcd_data_uri(
            theme_id=theme_id,
            film_idx=film_idx,
            wb_tint=wb_tint,
            chinese_ui=chinese_ui,
            brand_title=brand_title,
            wide=wide,
        )
        return {"ok": True, "data_uri": data_uri, "width": 480 if wide else 360, "height": 240}

    def scan_drives(self) -> Dict[str, Any]:
        drives = [d.to_dict() for d in list_removable_drives()]
        return {"ok": True, "drives": drives}

    def refresh_catalog(self) -> Dict[str, Any]:
        ok, msg = self.catalog.refresh_online(force=True)
        return {"ok": ok, "message": msg, "catalog": self.catalog.summary()}

    def search_models(self, query: str = "", series: str = "all") -> Dict[str, Any]:
        items = self.catalog.list_platforms_compact(query=query, series=series)
        return {"ok": True, "models": items, "total": len(items)}

    def identify_photo(self, filepath: str) -> Dict[str, Any]:
        exif = parse_canon_jpeg(filepath)
        if not exif.ok:
            return {"ok": False, "exif": exif.to_dict(), "error": exif.error_message}

        slug, reason = match_platform(
            self.catalog.platforms,
            model_str=exif.model,
            model_id=exif.model_id,
        )
        if not slug:
            return {"ok": False, "exif": exif.to_dict(), "error": reason}

        plat_info = self.catalog.platforms[slug]
        build, available_fws = self.catalog.find_build(slug, exif.firmware_short)
        screen = get_screen_profile(slug)

        return {
            "ok": True,
            "exif": exif.to_dict(),
            "match_reason": reason,
            "platform": slug,
            "display_name": plat_info.get("display_name", slug.upper()),
            "aliases": plat_info.get("aliases", []),
            "screen": screen,
            "build": build,
            "available_firmwares": [
                {
                    "fw_short": k,
                    "fw_display": plat_info["builds"][k].get("fw_display", k.upper()),
                    "chdk_ver": plat_info["builds"][k].get("chdk_ver", ""),
                    "stability": plat_info["builds"][k].get("stability", "STABLE"),
                    "size_kb": plat_info["builds"][k].get("size_kb", 0),
                }
                for k in available_fws
            ],
            "exact_fw_matched": build is not None,
        }

    def pick_and_identify_photo(self) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            file_types = ("Canon 原图 (*.jpg;*.jpeg)", "所有文件 (*.*)")
            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.OPEN if dlg_type is not None else webview.OPEN_DIALOG
            res = self._window.create_file_dialog(mode, allow_multiple=False, file_types=file_types)
            if not res:
                return {"ok": False, "cancelled": True}
            path = res[0] if isinstance(res, (list, tuple)) else str(res)
            return self.identify_photo(path)
        except Exception as exc:
            return {"ok": False, "error": f"打开文件选择器失败：{exc}"}

    def select_manual_model(self, platform: str, fw_short: str) -> Dict[str, Any]:
        slug = (platform or "").lower()
        if slug not in self.catalog.platforms:
            return {"ok": False, "error": f"未知机型代号：{platform}"}
        plat_info = self.catalog.platforms[slug]
        build, available = self.catalog.find_build(slug, fw_short)
        return {
            "ok": True,
            "manual": True,
            "platform": slug,
            "display_name": plat_info.get("display_name", slug.upper()),
            "aliases": plat_info.get("aliases", []),
            "screen": get_screen_profile(slug),
            "build": build,
            "available_firmwares": [
                {
                    "fw_short": k,
                    "fw_display": plat_info["builds"][k].get("fw_display", k.upper()),
                    "chdk_ver": plat_info["builds"][k].get("chdk_ver", ""),
                    "stability": plat_info["builds"][k].get("stability", "STABLE"),
                    "size_kb": plat_info["builds"][k].get("size_kb", 0),
                }
                for k in available
            ],
            "exact_fw_matched": build is not None,
        }

    def sanitize_brand(self, text: str) -> Dict[str, Any]:
        return {"ok": True, "brand": sanitize_brand_label(text)}

    # ---- Firmware Deploy vs Fast Config Hot-Update vs Clear Config ----
    def deploy(
        self,
        drive_root: str,
        platform: str,
        fw_short: str,
        brand_title: str = "TRED",
        default_wb_tint: int = 1,
        enable_boot_anim: bool = True,
        theme_id: str = "tred_cinema",
        chinese_ui: bool = True,
        include_games: bool = False,
        backup_dcim: bool = True,
        auto_default_script: bool = True,
    ) -> Dict[str, Any]:
        res = deploy_to_sd(
            catalog=self.catalog,
            drive_root=drive_root,
            platform=platform,
            fw_short=fw_short,
            brand_title=brand_title,
            default_wb_tint=default_wb_tint,
            enable_boot_anim=enable_boot_anim,
            theme_id=theme_id,
            chinese_ui=chinese_ui,
            include_games=include_games,
            backup_dcim=backup_dcim,
            auto_default_script=auto_default_script,
            progress_cb=self._emit_progress,
        )
        self.diag.log(
            "I" if res.get("ok") else "E",
            "Deploy",
            f"deploy({drive_root}, {platform}/{fw_short}, theme={theme_id}) -> ok={res.get('ok')} {res.get('error', '')}",
        )
        return res

    def update_config(
        self,
        drive_root: str,
        brand_title: str = "TRED",
        default_wb_tint: int = 1,
        enable_boot_anim: bool = True,
        theme_id: str = "tred_cinema",
        chinese_ui: bool = True,
        auto_default_script: bool = True,
    ) -> Dict[str, Any]:
        res = update_config_only(
            drive_root=drive_root,
            brand_title=brand_title,
            default_wb_tint=default_wb_tint,
            enable_boot_anim=enable_boot_anim,
            theme_id=theme_id,
            chinese_ui=chinese_ui,
            auto_default_script=auto_default_script,
            progress_cb=self._emit_progress,
        )
        self.diag.log(
            "I" if res.get("ok") else "E",
            "Config",
            f"update_config({drive_root}, theme={theme_id}) -> ok={res.get('ok')} {res.get('error', '')}",
        )
        return res

    def clear_config(self, drive_root: str) -> Dict[str, Any]:
        return clear_config_only(drive_root)

    # ---- Standalone Mini-Game Module ----
    def get_games_catalog(self, drive_root: str = "") -> Dict[str, Any]:
        return get_sd_games_status(drive_root or None)

    def install_games(self, drive_root: str, game_ids: List[str]) -> Dict[str, Any]:
        return install_games_to_sd(drive_root, game_ids)

    def remove_game(self, drive_root: str, game_id: str) -> Dict[str, Any]:
        return remove_game_from_sd(drive_root, game_id)

    # ---- Secret Easter Eggs Module ----
    def get_eggs_catalog(self, drive_root: str = "") -> Dict[str, Any]:
        return get_sd_eggs_status(drive_root or None)

    def install_eggs(self, drive_root: str, egg_ids: List[str]) -> Dict[str, Any]:
        return install_eggs_to_sd(drive_root, egg_ids)

    def remove_egg(self, drive_root: str, egg_id: str) -> Dict[str, Any]:
        return remove_egg_from_sd(drive_root, egg_id)

    def uninstall(self, drive_root: str) -> Dict[str, Any]:
        return uninstall_from_sd(drive_root)

    def eject(self, drive_root: str) -> Dict[str, Any]:
        ok, msg = eject_drive(drive_root)
        return {"ok": ok, "message": msg}

    # ---- Canon USB MyCamera Sound & Startup Image Module (0x900E~0x9011) ----
    def mycam_get_init(self) -> Dict[str, Any]:
        return self.mycam.get_initial_state()

    def mycam_probe_usb(self) -> Dict[str, Any]:
        return self.mycam.probe_camera()

    def mycam_analyze_media(self, filepath: str) -> Dict[str, Any]:
        return analyze_media_file(filepath, self.mycam.staging_dir)

    def mycam_pick_media(self) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            file_types = (
                "音视频文件 (*.mp4;*.mov;*.mkv;*.webm;*.mp3;*.wav;*.m4a;*.aac;*.flac;*.ogg)",
                "所有文件 (*.*)",
            )
            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.OPEN if dlg_type is not None else webview.OPEN_DIALOG
            res = self._window.create_file_dialog(mode, allow_multiple=False, file_types=file_types)
            if not res:
                return {"ok": False, "cancelled": True}
            path = res[0] if isinstance(res, (list, tuple)) else str(res)
            return analyze_media_file(path, self.mycam.staging_dir)
        except Exception as exc:
            return {"ok": False, "error": f"打开文件选择器失败：{exc}"}

    def mycam_preview_trim(
        self,
        source_path: str,
        start_sec: float = 0.0,
        dur_sec: float = 0.70,
        speed: float = 1.0,
        max_bytes: int = 11154,
    ) -> Dict[str, Any]:
        out_wav = self.mycam.staging_dir / "_preview_trim.wav"
        return transcode_canon_wav(
            source_path=source_path,
            start_sec=start_sec,
            dur_sec=dur_sec,
            speed=speed,
            max_bytes=max_bytes,
            out_path=out_wav,
        )

    def mycam_stage_sound(
        self,
        source_path: str,
        kinds: List[int],
        start_sec: float = 0.0,
        dur_sec: float = 0.70,
        speed: float = 1.0,
        label: str = "",
    ) -> Dict[str, Any]:
        return self.mycam.stage_sound_for_slots(
            source_path=source_path,
            kinds=kinds,
            start_sec=start_sec,
            dur_sec=dur_sec,
            speed=speed,
            label=label,
        )

    def mycam_pick_boot_image(self) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            file_types = ("图片文件 (*.jpg;*.jpeg;*.png;*.bmp;*.webp)", "所有文件 (*.*)")
            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.OPEN if dlg_type is not None else webview.OPEN_DIALOG
            res = self._window.create_file_dialog(mode, allow_multiple=False, file_types=file_types)
            if not res:
                return {"ok": False, "cancelled": True}
            path = res[0] if isinstance(res, (list, tuple)) else str(res)
            return self.mycam.stage_startup_image(image_path=path, use_tred_logo=False)
        except Exception as exc:
            return {"ok": False, "error": f"打开图片选择器失败：{exc}"}

    def mycam_stage_tred_boot(self) -> Dict[str, Any]:
        return self.mycam.stage_startup_image(use_tred_logo=True)

    def mycam_clear_staged(self, kind: int) -> Dict[str, Any]:
        return self.mycam.clear_staged_slot(kind)

    def mycam_write_to_camera(self) -> Dict[str, Any]:
        return self.mycam.write_staged_to_camera()

    def mycam_restore_factory(self) -> Dict[str, Any]:
        return self.mycam.restore_factory_to_camera()

    # ---- TRED Desktop Pro Darkroom (SpektraLab 81-wl + Spectral LUT + OpenDRT) ----
    def darkroom_get_looks(self) -> Dict[str, Any]:
        return {
            "ok": True,
            "looks": self.darkroom.list_looks(),
            "papers": self.darkroom.list_papers(),
            "finishes": self.darkroom.list_finishes(),
            "frames": self.darkroom.list_frame_styles(),
            "date_stamps": self.darkroom.list_date_stamp_styles(),
        }

    def darkroom_scan_sd(self, drive_root: str = "") -> Dict[str, Any]:
        return self.darkroom.scan_sd_photos(drive_root)

    def darkroom_pick_photos(self) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            file_types = ("照片文件 (*.jpg;*.jpeg;*.png;*.webp;*.tif;*.tiff)", "所有文件 (*.*)")
            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.OPEN if dlg_type is not None else webview.OPEN_DIALOG
            res = self._window.create_file_dialog(mode, allow_multiple=True, file_types=file_types)
            if not res:
                return {"ok": False, "cancelled": True}
            paths = list(res) if isinstance(res, (list, tuple)) else [str(res)]
            return self.darkroom.load_local_photos(paths)
        except Exception as exc:
            return {"ok": False, "error": f"打开照片选择器失败：{exc}"}

    def darkroom_pick_folder(self) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.FOLDER if dlg_type is not None else webview.FOLDER_DIALOG
            res = self._window.create_file_dialog(mode)
            if not res:
                return {"ok": False, "cancelled": True}
            folder = res[0] if isinstance(res, (list, tuple)) else str(res)
            return self.darkroom.load_local_photos([folder])
        except Exception as exc:
            return {"ok": False, "error": f"打开文件夹失败：{exc}"}

    def darkroom_pick_export_dir(self) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.FOLDER if dlg_type is not None else webview.FOLDER_DIALOG
            res = self._window.create_file_dialog(mode)
            if not res:
                return {"ok": False, "cancelled": True}
            folder = res[0] if isinstance(res, (list, tuple)) else str(res)
            norm = os.path.normpath(folder).upper()
            if "\\DCIM" in norm or norm.endswith("DCIM"):
                return {"ok": False, "error": "安全拦截：禁止将导出目录设为相机 DCIM 文件夹。"}
            return {"ok": True, "dir": folder}
        except Exception as exc:
            return {"ok": False, "error": f"选择导出目录失败：{exc}"}

    def darkroom_load_paths(self, paths: List[str]) -> Dict[str, Any]:
        if not paths:
            return {"ok": False, "error": "未提供照片路径。"}
        return self.darkroom.load_local_photos([str(p) for p in paths if p])

    def darkroom_import_dropped_files(self, files: List[Dict[str, str]]) -> Dict[str, Any]:
        """Receive HTML5 drag-and-drop images ({name, data_b64}) when WebView2 hides local path."""
        if not files:
            return {"ok": False, "error": "未检测到有效图片文件。"}
        if getattr(sys, "frozen", False):
            drop_dir = Path.home() / ".filmos_studio" / "cache" / "dropped"
        else:
            drop_dir = Path(self.base_dir) / "cache" / "dropped"
        drop_dir.mkdir(parents=True, exist_ok=True)
        saved_paths: List[str] = []
        valid_exts = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"}
        for idx, item in enumerate(files[:40]):
            name = os.path.basename(str(item.get("name", f"drop_{idx}.jpg")))
            ext = os.path.splitext(name)[1].lower()
            if ext not in valid_exts:
                continue
            b64 = str(item.get("data_b64", ""))
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            if not b64:
                continue
            try:
                raw = base64.b64decode(b64)
                out_p = drop_dir / name
                out_p.write_bytes(raw)
                saved_paths.append(str(out_p))
            except Exception:
                continue
        if not saved_paths:
            return {"ok": False, "error": "拖入的文件不是受支持的图片格式（JPG/PNG/WEBP/TIFF）。"}
        return self.darkroom.load_local_photos(saved_paths)

    def darkroom_render_preview(
        self,
        filepath: str,
        look_id: str,
        opts: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        o = opts or {}
        try:
            return self.darkroom.render_preview(
                filepath=filepath,
                look_id=look_id,
                paper_id=str(o.get("paper_id", "")),
                finish_id=str(o.get("finish_id", "drt_standard")),
                strength=float(o.get("strength", 1.0)),
                exposure_ev=float(o.get("exposure_ev", 0.0)),
                kelvin=float(o.get("kelvin", 5500.0)),
                tint=float(o.get("tint", 0.0)),
                enlarger_m=float(o.get("enlarger_m", 0.0)),
                enlarger_y=float(o.get("enlarger_y", 0.0)),
                bw_grade=str(o.get("bw_grade", "2")),
                halation_mult=float(o.get("halation_mult", 1.0)),
                bloom_mult=float(o.get("bloom_mult", 1.0)),
                dream_glow=float(o.get("dream_glow", 0.0)),
                glow_amount=float(o.get("glow_amount", 0.0)),
                contrast=float(o.get("contrast", 0.0)),
                highlights=float(o.get("highlights", 0.0)),
                shadows=float(o.get("shadows", 0.0)),
                saturation=float(o.get("saturation", 0.0)),
                fade=float(o.get("fade", 0.0)),
                clarity=float(o.get("clarity", 0.0)),
                diffusion_amount=float(o.get("diffusion_amount", 0.30)),
                grain_mult=float(o.get("grain_mult", 1.0)),
                vignette_mult=float(o.get("vignette_mult", 1.0)),
                clarity_mult=float(o.get("clarity_mult", 1.0)),
                film_format=str(o.get("film_format", "35mm")),
                date_stamp=bool(o.get("date_stamp", False)),
                date_stamp_style=str(o.get("date_stamp_style", "off")),
                frame_style=str(o.get("frame_style", "off")),
                plate_enabled=bool(o.get("plate_enabled", True)),
                signature=str(o.get("signature", "")),
                show_stock=bool(o.get("show_stock", True)),
                show_focal=bool(o.get("show_focal", True)),
                show_exposure=bool(o.get("show_exposure", True)),
                show_date=bool(o.get("show_date", True)),
                interactive=bool(o.get("interactive", False)),
            )
        except Exception as exc:
            self.diag.log("E", "Darkroom", f"render_preview error: {exc}")
            return {"ok": False, "error": str(exc)}

    def darkroom_export_photos(
        self,
        items: List[Dict[str, Any]],
        default_look_id: str,
        use_camera_roll: bool = True,
        out_dir: str = "",
        opts: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        o = opts or {}
        try:
            res = self.darkroom.export_photos(
                items=items,
                default_look_id=default_look_id,
                use_camera_roll=bool(use_camera_roll),
                out_dir=out_dir or None,
                paper_id=str(o.get("paper_id", "")),
                finish_id=str(o.get("finish_id", "drt_standard")),
                strength=float(o.get("strength", 1.0)),
                exposure_ev=float(o.get("exposure_ev", 0.0)),
                kelvin=float(o.get("kelvin", 5500.0)),
                tint=float(o.get("tint", 0.0)),
                enlarger_m=float(o.get("enlarger_m", 0.0)),
                enlarger_y=float(o.get("enlarger_y", 0.0)),
                bw_grade=str(o.get("bw_grade", "2")),
                halation_mult=float(o.get("halation_mult", 1.0)),
                bloom_mult=float(o.get("bloom_mult", 1.0)),
                dream_glow=float(o.get("dream_glow", 0.0)),
                glow_amount=float(o.get("glow_amount", 0.0)),
                contrast=float(o.get("contrast", 0.0)),
                highlights=float(o.get("highlights", 0.0)),
                shadows=float(o.get("shadows", 0.0)),
                saturation=float(o.get("saturation", 0.0)),
                fade=float(o.get("fade", 0.0)),
                clarity=float(o.get("clarity", 0.0)),
                diffusion_amount=float(o.get("diffusion_amount", 0.30)),
                grain_mult=float(o.get("grain_mult", 1.0)),
                vignette_mult=float(o.get("vignette_mult", 1.0)),
                clarity_mult=float(o.get("clarity_mult", 1.0)),
                film_format=str(o.get("film_format", "35mm")),
                date_stamp=bool(o.get("date_stamp", False)),
                date_stamp_style=str(o.get("date_stamp_style", "off")),
                frame_style=str(o.get("frame_style", "off")),
                plate_enabled=bool(o.get("plate_enabled", True)),
                signature=str(o.get("signature", "")),
                show_stock=bool(o.get("show_stock", True)),
                show_focal=bool(o.get("show_focal", True)),
                show_exposure=bool(o.get("show_exposure", True)),
                show_date=bool(o.get("show_date", True)),
                progress_cb=self._emit_darkroom_progress,
            )
            self.diag.log("I", "Darkroom", f"export_photos count={len(items)} look={default_look_id} ok={res.get('ok')}")
            return res
        except Exception as exc:
            self.diag.log("E", "Darkroom", f"export_photos error: {exc}")
            return {"ok": False, "error": str(exc)}

    def darkroom_open_folder(self, folder_path: str) -> Dict[str, Any]:
        if folder_path and os.path.isdir(folder_path):
            try:
                os.startfile(folder_path)
                return {"ok": True}
            except Exception as exc:
                return {"ok": False, "error": str(exc)}
        return {"ok": False, "error": "导出文件夹不存在。"}

    # ---- Double Exposure Workshop (1:1 Port of TRED App DoubleExposureEngine) ----
    def dx_pick_photo(self, multi: bool = False) -> Dict[str, Any]:
        if self._window is None:
            return {"ok": False, "error": "窗口未就绪。"}
        try:
            import webview  # type: ignore

            file_types = ("照片文件 (*.jpg;*.jpeg;*.png;*.webp;*.tif;*.tiff)", "所有文件 (*.*)")
            dlg_type = getattr(webview, "FileDialog", None)
            mode = dlg_type.OPEN if dlg_type is not None else webview.OPEN_DIALOG
            res = self._window.create_file_dialog(mode, allow_multiple=bool(multi), file_types=file_types)
            if not res:
                return {"ok": False, "cancelled": True}
            paths = list(res) if isinstance(res, (list, tuple)) else [str(res)]
            loaded = [self.double_exp.load_slot_thumb(p) for p in paths[:2]]
            loaded = [x for x in loaded if x.get("ok")]
            if not loaded:
                return {"ok": False, "error": "无法读取所选照片。"}
            return {"ok": True, "photos": loaded}
        except Exception as exc:
            return {"ok": False, "error": f"打开照片选择器失败：{exc}"}

    def dx_load_slot(self, filepath: str) -> Dict[str, Any]:
        return self.double_exp.load_slot_thumb(filepath)

    def dx_render_preview(
        self,
        path1: str,
        path2: str,
        opts: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        o = opts or {}
        try:
            return self.double_exp.render_preview(
                path1=path1,
                path2=path2,
                mode=str(o.get("mode", "SCREEN")),
                balance=float(o.get("balance", 0.50)),
                gate_id=str(o.get("gate_id", "ORIGINAL")),
                flip1_h=bool(o.get("flip1_h", False)),
                flip2_h=bool(o.get("flip2_h", False)),
                look_id=str(o.get("look_id", "")),
                dream_glow=float(o.get("dream_glow", 0.0)),
                frame_style=str(o.get("frame_style", "off")),
                signature=str(o.get("signature", "")),
                interactive=bool(o.get("interactive", False)),
            )
        except Exception as exc:
            self.diag.log("E", "DoubleExp", f"render_preview error: {exc}")
            return {"ok": False, "error": str(exc)}

    def dx_export(
        self,
        path1: str,
        path2: str,
        opts: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        o = opts or {}
        try:
            res = self.double_exp.export_composite(
                path1=path1,
                path2=path2,
                mode=str(o.get("mode", "SCREEN")),
                balance=float(o.get("balance", 0.50)),
                gate_id=str(o.get("gate_id", "ORIGINAL")),
                flip1_h=bool(o.get("flip1_h", False)),
                flip2_h=bool(o.get("flip2_h", False)),
                look_id=str(o.get("look_id", "")),
                dream_glow=float(o.get("dream_glow", 0.0)),
                frame_style=str(o.get("frame_style", "off")),
                signature=str(o.get("signature", "")),
                out_dir=str(o.get("out_dir", "")),
            )
            self.diag.log("I", "DoubleExp", f"export mode={o.get('mode')} ok={res.get('ok')}")
            return res
        except Exception as exc:
            self.diag.log("E", "DoubleExp", f"export error: {exc}")
            return {"ok": False, "error": str(exc)}

    # ---- CHDK Hidden Pro Features One-Click Unlock ----
    def chdk_pro_status(self, drive_root: str = "") -> Dict[str, Any]:
        return get_chdk_pro_status(drive_root or "")

    def chdk_pro_deploy(
        self,
        drive_root: str,
        feature_ids: List[str],
        script_ids: List[str],
    ) -> Dict[str, Any]:
        res = deploy_chdk_pro_to_sd(drive_root, feature_ids, script_ids)
        self.diag.log(
            "I" if res.get("ok") else "E",
            "ChdkPro",
            f"deploy_pro({drive_root}, features={len(feature_ids or [])}, scripts={len(script_ids or [])}) -> ok={res.get('ok')} {res.get('error', '')}",
        )
        return res

    # ---- Diagnostics, Auto Health-Check, Update Checker & Support ----
    def diag_get_report(self) -> Dict[str, Any]:
        return self.diag.run_full_diagnostics(catalog_summary=self.catalog.summary())

    def diag_clear_logs(self) -> Dict[str, Any]:
        return self.diag.clear_logs()

    def diag_export_bundle(self, issue_tag: str = "常规问题", user_note: str = "") -> Dict[str, Any]:
        return self.diag.export_feedback_bundle(
            issue_tag=issue_tag,
            user_note=user_note,
            catalog_summary=self.catalog.summary(),
        )

    def diag_check_updates(self) -> Dict[str, Any]:
        res = self.diag.check_for_updates()
        self.diag.log("I", "Updater", f"check_updates -> {res.get('status')} ({res.get('message', '')})")
        return res

    def open_external_url(self, url: str) -> Dict[str, Any]:
        u = (url or "").strip()
        if not (u.startswith("https://") or u.startswith("http://")):
            return {"ok": False, "error": "仅支持打开 http/https 链接。"}
        try:
            webbrowser.open(u)
            return {"ok": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
