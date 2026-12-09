"""Comprehensive unit & safety tests for FilmOS Studio."""
from __future__ import annotations

import os
import struct
import tempfile
import unittest
import zipfile

from backend.api import StudioAPI
from backend.camera_games import BUILT_IN_CHDK_GAMES_CN, EXTRA_LUA_GAMES, LUA_GAMES_CATALOG
from backend.camera_themes import CAMERA_THEMES_METADATA
from backend.canon_exif import decode_firmware_revision, parse_canon_jpeg
from backend.chdk_catalog import ChdkCatalog
from backend.deployer import (
    _safe_extract_zip,
    backup_dcim_photos,
    clear_config_only,
    deploy_to_sd,
    get_sd_games_status,
    install_games_to_sd,
    remove_game_from_sd,
    snapshot_dcim,
    uninstall_from_sd,
    update_config_only,
)
from backend.drive_scanner import is_removable_drive
from backend.lcd_renderer import render_camera_lcd_png_bytes
from backend.lua_generator import (
    generate_universal_filmsys_lua,
    sanitize_brand_label,
    validate_generated_lua,
)
from backend.model_db import match_platform, parse_alt_button_hint

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _build_synthetic_canon_jpg(make: bytes, model: bytes, model_id: int, fw_rev: int) -> bytes:
    """Build a valid minimal JPEG with APP1 Exif + Canon MakerNotes (0x0010 & 0x001E)."""
    make_b = make + b"\x00"
    model_b = model + b"\x00"
    # Layout in TIFF:
    # 0..8: II, 42, ifd0_off=8
    # 8..50: IFD0 (3 entries: 0x010F Make, 0x0110 Model, 0x8769 ExifIFD) -> 2 + 36 + 4 = 42 bytes -> ends 50
    # 50..120: strings (make at 50, model at 64)
    # 120..138: ExifIFD (1 entry: 0x927C MakerNote -> off 160) -> 2 + 12 + 4 = 18 bytes
    # 160..190: MakerNote IFD (2 entries: 0x0010 model_id, 0x001E fw_rev) -> 2 + 24 + 4 = 30 bytes
    buf = bytearray(220)
    struct.pack_into("<2sHI", buf, 0, b"II", 42, 8)
    # IFD0
    struct.pack_into("<H", buf, 8, 3)
    struct.pack_into("<HHII", buf, 10, 0x010F, 2, len(make_b), 50)
    struct.pack_into("<HHII", buf, 22, 0x0110, 2, len(model_b), 64)
    struct.pack_into("<HHII", buf, 34, 0x8769, 4, 1, 120)
    buf[50 : 50 + len(make_b)] = make_b
    buf[64 : 64 + len(model_b)] = model_b
    # ExifIFD
    struct.pack_into("<H", buf, 120, 1)
    struct.pack_into("<HHII", buf, 122, 0x927C, 7, 40, 160)
    # MakerNote IFD
    struct.pack_into("<H", buf, 160, 2)
    struct.pack_into("<HHII", buf, 162, 0x0010, 4, 1, model_id)
    struct.pack_into("<HHII", buf, 174, 0x001E, 4, 1, fw_rev)

    payload = b"Exif\x00\x00" + bytes(buf)
    return b"\xFF\xD8\xFF\xE1" + struct.pack(">H", len(payload) + 2) + payload + b"\xFF\xD9"


class TestCanonExif(unittest.TestCase):
    def test_synthetic_canon_makernotes_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "IMG_TEST.JPG")
            with open(p, "wb") as f:
                f.write(_build_synthetic_canon_jpg(b"Canon", b"Canon PowerShot SX210 IS", 0x02870000, 0x01000300))
            api = StudioAPI(BASE_DIR)
            res = api.identify_photo(p)
            self.assertTrue(res["ok"], res.get("error"))
            self.assertEqual(res["platform"], "sx210is")
            self.assertEqual(res["build"]["fw_short"], "100c")
            self.assertTrue(res["screen"]["is_wide"])

    def test_decode_firmware_revision(self) -> None:
        self.assertEqual(decode_firmware_revision(0x01000300), ("100c", "1.00C"))
        self.assertEqual(decode_firmware_revision(0x01010100), ("101a", "1.01A"))
        self.assertEqual(decode_firmware_revision(0x01020500), ("102e", "1.02E"))

    def test_reject_non_jpeg_and_stripped_jpeg(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad = os.path.join(td, "not_jpg.jpg")
            with open(bad, "wb") as f:
                f.write(b"hello world")
            res1 = parse_canon_jpeg(bad)
            self.assertFalse(res1.ok)
            self.assertEqual(res1.error_code, "NOT_JPEG")

            stripped = os.path.join(td, "stripped.jpg")
            with open(stripped, "wb") as f:
                f.write(b"\xFF\xD8\xFF\xE0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00\xFF\xD9")
            res2 = parse_canon_jpeg(stripped)
            self.assertFalse(res2.ok)
            self.assertEqual(res2.error_code, "NO_EXIF")

    def test_real_sx210_photo_if_mounted(self) -> None:
        real_jpg = r"E:\DCIM\199___07\IMG_0031.JPG"
        if not os.path.isfile(real_jpg):
            self.skipTest("E: card not currently inserted")
        res = parse_canon_jpeg(real_jpg)
        self.assertTrue(res.ok, res.error_message)
        self.assertIn("SX210 IS", res.model)
        self.assertEqual(res.model_id, 0x02870000)
        self.assertEqual(res.firmware_short, "100c")


class TestCatalogAndModelDB(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.cat = ChdkCatalog(BASE_DIR)

    def test_catalog_loaded(self) -> None:
        s = self.cat.summary()
        self.assertGreaterEqual(s["platform_count"], 160)
        self.assertGreaterEqual(s["build_count"], 390)
        # Ensure BETA/ALPHA/TRUNK models are present and search is NOT truncated at 60!
        api = StudioAPI(BASE_DIR)
        all_res = api.search_models("", "all")
        self.assertEqual(len(all_res["models"]), all_res["total"])
        self.assertGreaterEqual(len(all_res["models"]), 160)
        m_res = api.search_models("", "m")
        m_plats = {x["platform"] for x in m_res["models"]}
        self.assertIn("m3", m_plats)
        self.assertIn("m10", m_plats)
        self.assertIn("g7x2", self.cat.platforms)
        self.assertIn("g1x2", self.cat.platforms)

    def test_regional_and_model_id_matching(self) -> None:
        slug, _ = match_platform(self.cat.platforms, "Canon PowerShot SX210 IS", 0x02870000)
        self.assertEqual(slug, "sx210is")

        slug_jp, _ = match_platform(self.cat.platforms, "Canon IXY DIGITAL 220 IS", None)
        self.assertEqual(slug_jp, "ixus120_sd940")

        slug_us, _ = match_platform(self.cat.platforms, "Canon PowerShot SD940 IS", None)
        self.assertEqual(slug_us, "ixus120_sd940")

        slug_g12, _ = match_platform(self.cat.platforms, "Canon PowerShot G12", None)
        self.assertEqual(slug_g12, "g12")

    def test_alt_button_extraction(self) -> None:
        sx210_notes = "The default alt button is Video. It can be changed to Playback in CHDK settings"
        hint = parse_alt_button_hint(sx210_notes)
        self.assertIn("录像", hint["alt_cn"])

        play_notes = "The default alt button is Playback."
        hint2 = parse_alt_button_hint(play_notes)
        self.assertIn("回放", hint2["alt_cn"])


class TestLuaGeneratorAndSafety(unittest.TestCase):
    def test_brand_sanitization(self) -> None:
        self.assertEqual(sanitize_brand_label("  sx210 中文 lab!! "), "SX210 LAB")
        self.assertEqual(sanitize_brand_label("中文只有"), "TRED")

    def test_universal_lua_validation(self) -> None:
        self.assertEqual(len(CAMERA_THEMES_METADATA), 12)
        for theme in CAMERA_THEMES_METADATA:
            tid = theme["id"]
            for chinese_ui in (True, False):
                code = generate_universal_filmsys_lua(
                    "MY STUDIO",
                    default_wb_tint=0,
                    enable_boot_anim=True,
                    theme_id=tid,
                    chinese_ui=chinese_ui,
                )
                ok, msg = validate_generated_lua(code)
                self.assertTrue(ok, f"{tid} (zh={chinese_ui}): {msg}")
                self.assertIn('BRAND_FULL  = "MY STUDIO"', code)
                self.assertIn("get_propset()", code)
                self.assertIn("WIDE = (W >= 420)", code)
                self.assertIn('set_exit_key("no_key")', code)
                self.assertIn("flush_keys()", code)
                self.assertIn("is_auto_mode()", code)
                self.assertIn("run_live_shoot_mode", code)
                self.assertIn("get_shooting()", code)
                self.assertIn("PROPS.ev1", code)
                if chinese_ui:
                    self.assertIn("USE_CN      = true", code)
                    self.assertGreater(len(code), 12000)
                else:
                    self.assertIn("USE_CN      = false", code)

    def test_extra_lua_games_validation(self) -> None:
        self.assertEqual(len(EXTRA_LUA_GAMES), 26)
        self.assertEqual(len(LUA_GAMES_CATALOG), 26)
        self.assertIn("GAME_DOOM.LUA", EXTRA_LUA_GAMES)
        self.assertEqual(len(BUILT_IN_CHDK_GAMES_CN), 7)
        for gname, gcode in EXTRA_LUA_GAMES.items():
            ok, msg = validate_generated_lua(gcode)
            self.assertTrue(ok, f"{gname}: {msg}")

    def test_exact_1to1_lcd_renderer_all_themes_both_aspects(self) -> None:
        for theme in CAMERA_THEMES_METADATA:
            for wide in (True, False):
                png = render_camera_lcd_png_bytes(
                    theme_id=theme["id"],
                    film_idx=0,
                    wb_tint=0,
                    chinese_ui=True,
                    brand_title="TRED 35MM",
                    wide=wide,
                )
                self.assertTrue(png.startswith(b"\x89PNG"))
                self.assertGreater(len(png), 800)

    def test_dcim_snapshot_and_incremental_backup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sd = os.path.join(td, "fake_sd")
            bk = os.path.join(td, "backup_base")
            d100 = os.path.join(sd, "DCIM", "100CANON")
            os.makedirs(d100)
            p1 = os.path.join(d100, "IMG_0001.JPG")
            p2 = os.path.join(d100, "IMG_0002.JPG")
            with open(p1, "wb") as f:
                f.write(b"photo-one-bytes")
            with open(p2, "wb") as f:
                f.write(b"photo-two-bytes-longer")

            cnt, total_b = snapshot_dcim(sd)
            self.assertEqual(cnt, 2)
            self.assertEqual(total_b, len(b"photo-one-bytes") + len(b"photo-two-bytes-longer"))

            # First backup copies both
            r1 = backup_dcim_photos(sd, platform="sx210is", backup_base=bk)
            self.assertTrue(r1["performed"])
            self.assertEqual(r1["copied"], 2)
            self.assertEqual(r1["skipped"], 0)
            self.assertTrue(os.path.isfile(os.path.join(r1["backup_dir"], "100CANON", "IMG_0001.JPG")))

            # Second backup skips unchanged files
            r2 = backup_dcim_photos(sd, platform="sx210is", backup_base=bk)
            self.assertTrue(r2["performed"])
            self.assertEqual(r2["copied"], 0)
            self.assertEqual(r2["skipped"], 2)

            # Source DCIM remains 100% untouched
            cnt2, total_b2 = snapshot_dcim(sd)
            self.assertEqual((cnt2, total_b2), (cnt, total_b))

    def test_real_lua_flt_api_cross_check(self) -> None:
        sx_zip = os.path.join(BASE_DIR, "cache", "zips", "sx210is-100c-1.6.1-6355-full.zip")
        if not os.path.isfile(sx_zip):
            self.skipTest("sx210is CHDK cache zip not present")
        with zipfile.ZipFile(sx_zip, "r") as zf:
            lua_flt = zf.read("CHDK/MODULES/lua.flt")
            capmode = zf.read("CHDK/LUALIB/capmode.lua").decode("latin1")
        self.assertIn("get_name", capmode)
        # Verify every core CHDK function we call exists inside lua.flt binary
        for fn in (
            b"set_exit_key",
            b"get_shooting",
            b"is_pressed",
            b"press",
            b"release",
            b"wait_click",
            b"is_key",
            b"get_propset",
            b"get_mode",
            b"get_gui_screen_width",
            b"get_gui_screen_height",
            b"draw_rect_filled",
            b"draw_rect",
            b"draw_line",
            b"draw_pixel",
            b"draw_string",
            b"draw_ellipse",
            b"draw_ellipse_filled",
            b"draw_clear",
            b"set_console_autoredraw",
            b"set_draw_title_line",
            b"exit_alt",
            b"get_tick_count",
        ):
            self.assertIn(fn, lua_flt, f"API missing from real lua.flt: {fn}")

    def test_system_drive_strictly_blocked(self) -> None:
        self.assertFalse(is_removable_drive("C:\\"))
        cat = ChdkCatalog(BASE_DIR)
        for res in (
            deploy_to_sd(cat, "C:\\", "sx210is", "100c"),
            update_config_only("C:\\"),
            clear_config_only("C:\\"),
            install_games_to_sd("C:\\", ["game_2048"]),
            remove_game_from_sd("C:\\", "game_2048"),
            uninstall_from_sd("C:\\"),
        ):
            self.assertFalse(res["ok"])
            self.assertIn("安全拦截", res["error"])

    def test_safe_zip_blocks_dcim_and_traversal(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            z1 = os.path.join(td, "evil_dcim.zip")
            with zipfile.ZipFile(z1, "w") as zf:
                zf.writestr("DCIM/100CANON/IMG_0001.JPG", b"overwrite")
            with self.assertRaises(ValueError):
                _safe_extract_zip(z1, os.path.join(td, "out1"))

            z2 = os.path.join(td, "evil_trav.zip")
            with zipfile.ZipFile(z2, "w") as zf:
                zf.writestr("../escape.txt", b"bad")
            with self.assertRaises(ValueError):
                _safe_extract_zip(z2, os.path.join(td, "out2"))

    def test_api_end_to_end_read_only(self) -> None:
        api = StudioAPI(BASE_DIR)
        st = api.get_init_state()
        self.assertEqual(st["app_name"], "TRED")
        self.assertEqual(st["version"], "3.4.0")
        self.assertEqual(len(st["presets"]), 12)
        self.assertEqual(len(st["themes"]), 12)
        self.assertEqual(len(st["lua_games"]), 26)
        self.assertEqual(len(st["builtin_games"]), 7)
        self.assertEqual(len(st["double_exp_modes"]), 5)
        self.assertEqual(len(st["chdk_pro_features"]), 7)
        self.assertEqual(len(st["chdk_pro_scripts"]), 4)
        self.assertEqual(len(st["qq_groups"]), 3)
        self.assertGreaterEqual(st["catalog"]["platform_count"], 160)
        gstat = get_sd_games_status(None)
        self.assertEqual(len(gstat["lua_games"]), 26)
        self.assertEqual(len(gstat["builtin_games"]), 7)


class TestCanonMyCameraModule(unittest.TestCase):
    def test_real_sx210_backup_blob_roundtrip(self) -> None:
        from pathlib import Path
        from backend.canon_mycamera import parse_customize_blob, build_customize_blob

        backup = Path(BASE_DIR) / "cache" / "sounds" / "sx210_slot2_original_backup.bin"
        if not backup.is_file():
            self.skipTest("sx210_slot2_original_backup.bin not present")

        raw = backup.read_bytes()
        parsed = parse_customize_blob(raw)
        self.assertEqual(len(parsed["items"]), 5)
        self.assertEqual(sorted(parsed["items"].keys()), [0, 1, 2, 3, 4])
        # Kind 0 is JPEG, kinds 1..4 are RIFF/WAVE
        self.assertTrue(parsed["items"][0]["data"].startswith(b"\xff\xd8"))
        for k in (1, 2, 3, 4):
            self.assertEqual(parsed["items"][k]["data"][:4], b"RIFF")

        rebuilt = build_customize_blob(
            items=parsed["items"],
            hdr_t=parsed["hdr_t"],
            hdr_u=parsed["hdr_u"],
            slot_offset=parsed["slot_offset"],
            theme_name=parsed["theme_name"],
            max_area=65504,
        )
        # SX210 IS factory dump is 48308 B: (48308 + 12) % 64 == 0 triggers +1 USB guard byte
        expected_len = len(raw) + (1 if (len(raw) + 12 >= 8192 and (len(raw) + 12) % 64 == 0) else 0)
        self.assertEqual(len(rebuilt), expected_len)
        reparsed = parse_customize_blob(rebuilt)
        self.assertEqual(reparsed["hdr_t"], parsed["hdr_t"])
        self.assertEqual(reparsed["hdr_u"], parsed["hdr_u"])
        self.assertEqual(reparsed["theme_name"], parsed["theme_name"])
        self.assertEqual(sorted(reparsed["items"].keys()), [0, 1, 2, 3, 4])
        for k in (0, 1, 2, 3, 4):
            self.assertEqual(reparsed["items"][k]["name"], parsed["items"][k]["name"])
            self.assertEqual(reparsed["items"][k]["data"], parsed["items"][k]["data"])

    def test_gen6_usb_64byte_guard_and_limits(self) -> None:
        from backend.canon_mycamera import build_customize_blob

        # Header(42) + 1 item table(26) = 68 bytes. Need 68 + payload + 12 = 8192 (multiple of 64) -> payload = 8112
        blob = build_customize_blob({1: {"name": "GUARD", "data": b"\x80" * 8112}}, max_area=65504)
        self.assertEqual(len(blob), 8181, "Must append 1 zero guard byte when (len+12)%64==0 and >=8192")
        self.assertEqual(blob[-1], 0)

        # Item size limit enforcement
        with self.assertRaises(ValueError):
            build_customize_blob({3: {"name": "BIGCLK", "data": b"\x80" * 4000}}, item_limits={3: 3436})

        # Total flash area limit enforcement
        with self.assertRaises(ValueError):
            build_customize_blob({4: {"name": "HUGE", "data": b"\x80" * 70000}}, max_area=65504)

    def test_builtin_presets_strict_canon_wav(self) -> None:
        from pathlib import Path
        from backend.canon_mycamera import ensure_builtin_presets, inspect_wav_bytes

        with tempfile.TemporaryDirectory() as td:
            presets = ensure_builtin_presets(Path(td))
            self.assertGreaterEqual(len(presets), 5)
            for p in presets:
                raw = Path(p["path"]).read_bytes()
                self.assertEqual(raw[:4], b"RIFF")
                self.assertEqual(raw[36:40], b"data", f"Preset {p['id']} must use canonical 44-byte WAV header")
                info = inspect_wav_bytes(raw)
                self.assertEqual(info["sample_rate"], 11025)
                self.assertEqual(info["channels"], 1)
                self.assertEqual(info["bits"], 8)
                self.assertGreater(info["duration"], 0.05)

    def test_analyze_and_transcode_wav_and_video(self) -> None:
        from pathlib import Path
        from backend.canon_mycamera import (
            ensure_builtin_presets,
            analyze_media_file,
            transcode_canon_wav,
            find_ffmpeg,
        )

        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            presets = ensure_builtin_presets(td_path)
            src = presets[1]["path"]  # film_wind 0.58s

            an = analyze_media_file(src, td_path)
            self.assertTrue(an["ok"])
            self.assertEqual(len(an["peaks"]), 64)
            self.assertGreater(an["duration"], 0.4)

            # Strict click-slot limit (3436 B) with 1.5x speed
            out_wav = td_path / "click_test.wav"
            tr = transcode_canon_wav(src, start_sec=0.0, dur_sec=0.35, speed=1.5, max_bytes=3436, out_path=out_wav)
            self.assertTrue(tr["ok"], tr.get("error"))
            self.assertLessEqual(tr["size"], 3436)
            self.assertEqual(tr["sample_rate"], 11025)
            self.assertEqual(tr["bits"], 8)
            raw = out_wav.read_bytes()
            self.assertEqual(raw[36:40], b"data")

            # Test real MP4 audio extraction if optional env sample video & ffmpeg exist
            sample_env = os.environ.get("TRED_TEST_SAMPLE_MP4", "")
            sample_mp4 = Path(sample_env) if sample_env else None
            if find_ffmpeg() and sample_mp4 and sample_mp4.is_file():
                an_mp4 = analyze_media_file(str(sample_mp4), td_path)
                self.assertTrue(an_mp4["ok"], an_mp4.get("error"))
                self.assertEqual(len(an_mp4["peaks"]), 64)
                tr_mp4 = transcode_canon_wav(str(sample_mp4), start_sec=0.0, dur_sec=0.70, speed=1.0, max_bytes=7880, out_path=td_path / "mp4_sht.wav")
                self.assertTrue(tr_mp4["ok"], tr_mp4.get("error"))
                self.assertLessEqual(tr_mp4["size"], 7880)

    def test_startup_jpeg_and_tred_boot_encoding(self) -> None:
        import io
        from PIL import Image
        from backend.canon_mycamera import generate_tred_boot_jpeg

        for fmt_id, expected_size in ((4, (480, 270)), (3, (320, 240))):
            jpg = generate_tred_boot_jpeg(BASE_DIR, format_id=fmt_id, max_bytes=20480)
            self.assertTrue(jpg.startswith(b"\xff\xd8"))
            self.assertLessEqual(len(jpg), 20480)
            # Ensure baseline JPEG (no SOF2 progressive marker 0xFFC2)
            self.assertNotIn(b"\xff\xc2", jpg)
            with Image.open(io.BytesIO(jpg)) as im:
                self.assertEqual(im.size, expected_size)

    def test_mycam_api_staging_workflow(self) -> None:
        api = StudioAPI(BASE_DIR)
        init = api.mycam_get_init()
        self.assertTrue(init["ok"])
        self.assertGreaterEqual(len(init["presets"]), 5)
        self.assertEqual(len(init["slots"]), 5)

        boot_res = api.mycam_stage_tred_boot()
        self.assertTrue(boot_res["ok"], boot_res.get("error"))
        self.assertTrue(boot_res["slots"][0]["is_staged"])
        self.assertTrue(boot_res["slots"][0]["preview_uri"].startswith("data:image/jpeg;base64,"))

        first_preset = init["presets"][0]
        stage_res = api.mycam_stage_sound(first_preset["path"], [1, 2, 3, 4], start_sec=0.0, dur_sec=0.70, speed=1.0, label=first_preset["name"])
        self.assertTrue(stage_res["ok"], stage_res.get("error"))
        self.assertEqual(len(stage_res["staged"]), 4)
        self.assertLessEqual(stage_res["total_bytes"], 65504)
        for s in stage_res["slots"]:
            self.assertTrue(s["is_staged"])
            self.assertLessEqual(s["active_size"], s["max_size"])

        pv = api.mycam_preview_trim(first_preset["path"], 0.0, 0.35, 1.2, 11154)
        self.assertTrue(pv["ok"], pv.get("error"))
        self.assertTrue(pv["audio_uri"].startswith("data:audio/wav;base64,"))

        clr = api.mycam_clear_staged(2)
        self.assertTrue(clr["ok"])
        self.assertFalse(clr["slots"][2]["is_staged"])

    def test_wpd_helper_exe_exists_and_runs_probe(self) -> None:
        import json
        import subprocess
        from backend.canon_mycamera import get_wpd_helper_exe

        exe = get_wpd_helper_exe(BASE_DIR)
        self.assertTrue(exe.is_file(), f"Missing WPD helper binary: {exe}")
        cp = subprocess.run([str(exe), "probe"], capture_output=True, text=True, timeout=15)
        out = (cp.stdout or "").strip()
        self.assertTrue(out.startswith("{"), f"Unexpected WPD helper output: {out!r} stderr={cp.stderr!r}")
        data = json.loads(out)
        self.assertIn("ok", data)
        self.assertIn("connected", data)


class TestDarkroomAndFilmRecipes(unittest.TestCase):
    def test_darkroom_79_stocks_three_engines_and_export(self) -> None:
        from PIL import Image
        from backend.darkroom import DarkroomEngine

        eng = DarkroomEngine(BASE_DIR)
        looks = eng.list_looks()
        self.assertEqual(len(looks), 79)
        spk_looks = [l for l in looks if l.get("engine") == "spektralab"]
        lut_looks = [l for l in looks if l.get("engine") == "spectral_lut"]
        drt_looks = [l for l in looks if l.get("engine") == "opendrt"]
        self.assertEqual(len(spk_looks), 25)
        self.assertEqual(len(lut_looks), 22)
        self.assertEqual(len(drt_looks), 32)
        self.assertEqual(len(eng.list_papers()), 9)
        self.assertEqual(len(eng.list_finishes()), 6)

        with tempfile.TemporaryDirectory() as td:
            # Create synthetic SD layout with DCIM + CHDK/DATA/TREDROLL.LOG
            dcim_sub = os.path.join(td, "DCIM", "100CANON")
            os.makedirs(dcim_sub, exist_ok=True)
            img1 = os.path.join(dcim_sub, "IMG_1042.JPG")
            img2 = os.path.join(dcim_sub, "IMG_1043.JPG")
            Image.new("RGB", (320, 240), (140, 175, 210)).save(img1, "JPEG", quality=92)
            Image.new("RGB", (320, 240), (190, 120, 80)).save(img2, "JPEG", quality=92)
            with open(img1, "rb") as _f:
                orig_bytes = _f.read()

            log_dir = os.path.join(td, "CHDK", "DATA")
            os.makedirs(log_dir, exist_ok=True)
            with open(os.path.join(log_dir, "TREDROLL.LOG"), "w", encoding="ascii") as f:
                f.write("1042,kodakgold,1\n1043,cine800t,1\n")

            scan = eng.scan_sd_photos(td)
            self.assertTrue(scan["ok"])
            self.assertEqual(scan["total"], 2)
            self.assertEqual(scan["matched_count"], 2)
            by_name = {p["name"]: p for p in scan["photos"]}
            # Camera rolls map directly to genuine 81-wavelength SpektraLab physical twins!
            self.assertEqual(by_name["IMG_1042.JPG"]["camera_film_id"], "spk:kodak_gold_200")
            self.assertEqual(by_name["IMG_1043.JPG"]["camera_film_id"], "spk:cinestill_800t")

            # Preview across all 3 physical engines (SpektraLab 81-wl, MIT Spectral LUT, OpenDRT)
            pv1 = eng.render_preview(
                img1, "spk:kodak_portra_400", paper_id="kodak_2383",
                kelvin=6000, enlarger_m=4, enlarger_y=-3, halation_mult=1.2,
                diffusion_amount=0.4, film_format="120", date_stamp=True,
            )
            self.assertTrue(pv1["ok"])
            self.assertEqual(pv1["engine"], "spektralab")

            pv2 = eng.render_preview(img1, "sfl_fuji_natura_1600", kelvin=5200)
            self.assertTrue(pv2["ok"])
            self.assertEqual(pv2["engine"], "spectral_lut")

            pv3 = eng.render_preview(img2, "drt:fuji_classic_neg", finish_id="drt_mist_soft")
            self.assertTrue(pv3["ok"])
            self.assertEqual(pv3["engine"], "opendrt")

            # B&W Multigrade IV RC Grade 4 variable-contrast physical paper test
            pv_bw = eng.render_preview(img1, "spk:kodak_tri_x_400", bw_grade="4", film_format="4x5")
            self.assertTrue(pv_bw["ok"])

            # Security guard: refuse exporting into any DCIM folder
            with self.assertRaises(ValueError):
                eng.export_photos(scan["photos"], default_look_id="spk:kodak_portra_400", out_dir=dcim_sub)

            # Safe export preserves original untouched and writes full-res developed JPEGs
            out_dir = os.path.join(td, "Exported")
            exp = eng.export_photos(scan["photos"], default_look_id="spk:kodak_portra_400", use_camera_roll=True, out_dir=out_dir)
            self.assertTrue(exp["ok"])
            self.assertEqual(exp["exported_count"], 2)
            with open(img1, "rb") as _f:
                self.assertEqual(_f.read(), orig_bytes)
            for out_fp in exp["exported_files"]:
                with Image.open(out_fp) as im:
                    self.assertEqual(im.size, (320, 240))

    def test_maxed_camera_lua_recipes_and_roll_logger(self) -> None:
        for theme in CAMERA_THEMES_METADATA:
            code = generate_universal_filmsys_lua(theme_id=theme["id"], default_wb_tint=1, chinese_ui=True)
            ok, err = validate_generated_lua(code)
            self.assertTrue(ok, f"Theme {theme['id']} invalid: {err}")
            self.assertIn("TREDROLL.LOG", code)
            self.assertIn("log_shot_roll", code)
            self.assertNotIn('require("propcase")', code)
            self.assertNotIn("require, \"propcase\"", code)

    def test_24_frames_6_date_stamps_exif_plate_and_split_alignment(self) -> None:
        import base64
        import io
        from PIL import Image
        from backend.darkroom import DarkroomEngine
        from backend.film_frames import _build_exif_plate_lines, apply_frame_and_date

        eng = DarkroomEngine(BASE_DIR)
        frames = eng.list_frame_styles()
        stamps = eng.list_date_stamp_styles()
        self.assertEqual(len(frames), 24)
        self.assertEqual(len(stamps), 6)

        # Verify default signature falls back to TRED when blank, and optional fields can be unchecked
        ex = {"focal": "35mm", "exposure": "f/2.8  ·  1/250s  ·  ISO 100", "date_dot": "2026.12.08", "date_quartz": "'26  12  08", "date_full": "2026  12  08", "date_en": "DEC 08, 2026", "time_hm": "19:30"}
        l1, l2 = _build_exif_plate_lines("Kodak Portra 400", ex, signature="   ", show_stock=True, show_focal=True, show_exposure=True, show_date=True)
        self.assertEqual(l1, "TRED  ·  KODAK PORTRA 400")
        self.assertIn("35mm", l2)
        self.assertIn("2026.12.08", l2)

        l1_c, l2_c = _build_exif_plate_lines("Kodak Portra 400", ex, signature="LIANG STUDIO", show_stock=False, show_focal=False, show_exposure=False, show_date=False)
        self.assertEqual(l1_c, "LIANG STUDIO")
        self.assertEqual(l2_c, "")

        # Render all 24 frames & all 6 date stamp styles cleanly without error
        src = Image.new("RGB", (480, 320), (140, 165, 195))
        for fm in frames:
            out = apply_frame_and_date(src, frame_style=fm["id"], stock_label="Kodak Portra 400", exif_info=ex, signature="TESTER")
            if fm["id"] == "off":
                self.assertEqual(out.size, src.size)
            else:
                self.assertGreater(out.size[0] * out.size[1], src.size[0] * src.size[1], f"Frame {fm['id']} must expand canvas")

        for ds in stamps:
            out = apply_frame_and_date(src, frame_style="off", date_stamp_style=ds["id"], exif_info=ex)
            self.assertEqual(out.size, src.size)

        # Verify framed preview orig_uri and graded_uri have 100% IDENTICAL pixel sizes (for aligned split compare)
        with tempfile.TemporaryDirectory() as td:
            img_p = os.path.join(td, "sample.jpg")
            Image.new("RGB", (900, 600), (150, 170, 200)).save(img_p, "JPEG", quality=92)
            for interactive in (True, False):
                pv = eng.render_preview(
                    img_p, "spk:kodak_portra_400",
                    frame_style="gallery_white", date_stamp_style="quartz_90s",
                    signature="", interactive=interactive,
                )
                self.assertTrue(pv["ok"])
                orig_im = Image.open(io.BytesIO(base64.b64decode(pv["orig_uri"].split(",", 1)[1])))
                grad_im = Image.open(io.BytesIO(base64.b64decode(pv["graded_uri"].split(",", 1)[1])))
                self.assertEqual(orig_im.size, grad_im.size, f"Split misalignment when interactive={interactive}")

    def test_every_optical_slider_responds_across_all_3_engines(self) -> None:
        import numpy as np
        from backend.darkroom import DarkroomEngine

        eng = DarkroomEngine(BASE_DIR)
        # Create realistic high-dynamic-range synthetic test frame (dark shadows + midtone + bright specular highlight)
        yy, xx = np.mgrid[0:180, 0:240].astype(np.float32)
        base = np.zeros((180, 240, 3), dtype=np.float32)
        base[..., 0] = np.clip(xx / 240.0, 0.05, 0.98)
        base[..., 1] = np.clip(yy / 180.0, 0.05, 0.95)
        base[..., 2] = np.clip(1.0 - 0.5 * (xx / 240.0), 0.1, 0.92)
        # Bright specular highlight disc for halation & bloom
        base[60:110, 90:150, :] = 0.98

        engine_samples = [
            ("spektralab", "spk:kodak_portra_400"),
            ("spectral_lut", "sfl_fuji_natura_1600"),
            ("opendrt", "drt:fuji_classic_neg"),
        ]
        slider_pairs = [
            ("kelvin", 3400.0, 7400.0),
            ("tint", -0.5, 0.5),
            ("exposure_ev", -0.7, 0.7),
            ("halation_mult", 0.0, 2.0),
            ("bloom_mult", 0.0, 2.0),
            ("diffusion_amount", 0.0, 1.2),
            ("grain_mult", 0.0, 2.0),
            ("vignette_mult", 0.0, 2.0),
        ]
        for eng_name, lid in engine_samples:
            for key, lo, hi in slider_pairs:
                a, _ = eng.develop_array(base, lid, **{key: lo})
                b, _ = eng.develop_array(base, lid, **{key: hi})
                diff = float(np.mean(np.abs(a - b)))
                self.assertGreater(diff, 0.0025, f"Slider {key} had too little effect on {eng_name} ({lid}): mean diff={diff:.6f}")

    def test_live_shoot_dpad_forwarding_and_two_skins_only(self) -> None:
        # 1. Verify P-mode live-shoot forwards D-pad (Flash/Macro/ISO/Timer) to Canon firmware
        #    and NEVER returns to film menu on left/right/up/down presses
        code = generate_universal_filmsys_lua(theme_id="tred_cinema", default_wb_tint=1, chinese_ui=True)
        live_idx = code.index("local function run_live_shoot_mode")
        live_body = code[live_idx : code.index("local PREV_OSD", live_idx)]
        for k in ("right", "left", "up", "down"):
            self.assertIn(f'elseif is_pressed("{k}") then\nclick("{k}")', live_body)
        self.assertIn("dpad_tick", live_body)
        self.assertNotIn('is_pressed("set") or is_pressed("left") or is_pressed("right")', live_body)

        # 2. Verify all 12 themes expose on_roll_change and on_idle_tick cleanly
        self.assertEqual(len(CAMERA_THEMES_METADATA), 12)
        for theme in CAMERA_THEMES_METADATA:
            lua_src = generate_universal_filmsys_lua(theme_id=theme["id"], default_wb_tint=1, chinese_ui=True)
            ok, err = validate_generated_lua(lua_src)
            self.assertTrue(ok, f"Theme {theme['id']} invalid: {err}")
            self.assertIn("on_roll_change", lua_src)
            self.assertIn("on_idle_tick", lua_src)

        # 3. Verify removed skins (folia, liziair) are completely gone from frontend
        for rel in ("frontend/index.html", "frontend/app.js", "frontend/style.css"):
            with open(os.path.join(BASE_DIR, rel), "r", encoding="utf-8") as f:
                txt = f.read().lower()
            self.assertNotIn("folia", txt, f"Removed skin 'folia' still referenced in {rel}")
            self.assertNotIn("liziair", txt, f"Removed skin 'liziair' still referenced in {rel}")


class TestEasterEggsVault(unittest.TestCase):
    def test_all_ten_easter_eggs_ascii_safety_and_tred_finale(self) -> None:
        from backend.camera_eggs import EASTER_EGGS_CATALOG, get_easter_egg_scripts

        self.assertEqual(len(EASTER_EGGS_CATALOG), 10)
        self.assertEqual(
            [e["id"] for e in EASTER_EGGS_CATALOG[:4]],
            ["egg_dust", "egg_cat", "egg_talk", "egg_36ex"],
            "4 long-form story Easter Eggs must be placed first (01..04)",
        )
        scripts = get_easter_egg_scripts()
        self.assertEqual(len(scripts), 10)

        for meta in EASTER_EGGS_CATALOG:
            fn = meta["filename"]
            self.assertIn(fn, scripts)
            code = scripts[fn]
            ok, err = validate_generated_lua(code)
            self.assertTrue(ok, f"Easter egg {fn} failed validation: {err}")
            self.assertIn("draw_tred_big", code)
            self.assertIn("function restore()", code)
            self.assertNotIn("call_event_proc", code)
            self.assertNotIn("DCIM", code)

    def test_easter_eggs_api_and_system_drive_safety(self) -> None:
        from backend.deployer import install_eggs_to_sd, remove_egg_from_sd

        api = StudioAPI(BASE_DIR)
        st = api.get_init_state()
        self.assertEqual(len(st["easter_eggs"]), 10)

        cat = api.get_eggs_catalog("")
        self.assertTrue(cat["ok"])
        self.assertEqual(len(cat["eggs"]), 10)

        for res in (
            install_eggs_to_sd("C:\\", ["egg_dust"]),
            remove_egg_from_sd("C:\\", "egg_dust"),
        ):
            self.assertFalse(res["ok"])
            self.assertIn("安全拦截", res["error"])


class TestV34Upgrades(unittest.TestCase):
    def test_dream_glow_luminous_glow_bloom_and_micro_tuning_all_engines(self) -> None:
        import numpy as np
        from backend.darkroom import DarkroomEngine

        eng = DarkroomEngine(BASE_DIR)
        # Create a sunlit high-contrast synthetic test scene (bright window + warm cake + dark wood)
        h, w = 128, 160
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        img = np.zeros((h, w, 3), dtype=np.float32)
        img[..., 0] = 0.25 + 0.35 * (xx / w)
        img[..., 1] = 0.20 + 0.30 * (yy / h)
        img[..., 2] = 0.18 + 0.22 * (xx / w)
        # Bright sunlit highlights
        img[16:58, 92:144, :] = 0.96
        img[72:108, 30:74, :] = [0.95, 0.90, 0.80]

        for lid in ("spk:kodak_portra_400", "sfl_fuji_natura_1600", "drt:fuji_classic_chrome"):
            base, _ = eng.develop_array(img.copy(), lid, bloom_mult=0.0, dream_glow=0.0, glow_amount=0.0, grain_mult=0.0)
            bloomed, _ = eng.develop_array(img.copy(), lid, bloom_mult=1.8, dream_glow=0.0, glow_amount=0.0, grain_mult=0.0)
            dreamed, _ = eng.develop_array(img.copy(), lid, bloom_mult=0.0, dream_glow=1.4, glow_amount=0.0, grain_mult=0.0)
            glowed, _ = eng.develop_array(img.copy(), lid, bloom_mult=0.0, dream_glow=0.0, glow_amount=1.4, grain_mult=0.0)
            tuned, _ = eng.develop_array(
                img.copy(),
                lid,
                bloom_mult=0.0,
                contrast=0.5,
                highlights=-0.5,
                shadows=0.5,
                saturation=0.4,
                fade=0.35,
                clarity=0.4,
                grain_mult=0.0,
            )

            self.assertGreater(float(np.abs(bloomed - base).mean()), 0.010, f"{lid} bloom_mult must be visibly effective")
            self.assertGreater(float(np.abs(dreamed - base).mean()), 0.025, f"{lid} dream_glow must be visibly effective")
            self.assertGreater(float(np.abs(glowed - base).mean()), 0.015, f"{lid} glow_amount must be visibly effective")
            self.assertGreater(float(np.abs(tuned - base).mean()), 0.024, f"{lid} micro-tuning sliders must be effective")

    def test_darkroom_export_preserves_exif_and_resets_orientation(self) -> None:
        from PIL import Image
        from backend.darkroom import DarkroomEngine

        eng = DarkroomEngine(BASE_DIR)
        with tempfile.TemporaryDirectory() as td:
            src_jpg = os.path.join(td, "IMG_TEST.JPG")
            out_dir = os.path.join(td, "out")
            im = Image.new("RGB", (180, 120), (160, 130, 110))
            exif = im.getexif()
            exif[0x010F] = "Canon"
            exif[0x0110] = "Canon PowerShot SX210 IS"
            exif[0x0112] = 6  # rotated orientation in source
            exif[0x0132] = "2026:12:09 14:30:00"
            im.save(src_jpg, format="JPEG", quality=92, exif=exif.tobytes())

            res = eng.export_photos(
                items=[{"path": src_jpg, "name": "IMG_TEST.JPG"}],
                default_look_id="spk:kodak_portra_400",
                use_camera_roll=False,
                out_dir=out_dir,
                dream_glow=0.6,
            )
            self.assertTrue(res["ok"], res.get("error"))
            self.assertEqual(res["exported_count"], 1)
            out_jpg = res["exported_files"][0]
            with Image.open(out_jpg) as out_im:
                out_exif = out_im.getexif()
                self.assertEqual(out_exif.get(0x0110), "Canon PowerShot SX210 IS")
                self.assertEqual(out_exif.get(0x0132), "2026:12:09 14:30:00")
                self.assertEqual(out_exif.get(0x0112), 1)

    def test_double_exposure_all_five_modes_and_export(self) -> None:
        from PIL import Image
        from backend.darkroom import DarkroomEngine
        from backend.double_exposure import DOUBLE_EXPOSURE_MODES, DoubleExposureStudio

        eng = DarkroomEngine(BASE_DIR)
        dx = DoubleExposureStudio(eng)
        with tempfile.TemporaryDirectory() as td:
            p1 = os.path.join(td, "p1.jpg")
            p2 = os.path.join(td, "p2.jpg")
            Image.new("RGB", (240, 160), (45, 70, 130)).save(p1, format="JPEG", quality=90)
            im2 = Image.new("RGB", (240, 160), (220, 170, 90))
            ex = im2.getexif()
            ex[0x0110] = "Canon IXUS 105"
            im2.save(p2, format="JPEG", quality=90, exif=ex.tobytes())

            for m in DOUBLE_EXPOSURE_MODES:
                pr = dx.render_preview(
                    p1, p2, mode=m["id"], balance=0.52, gate_id="3_2", look_id="spk:kodak_portra_400", dream_glow=0.4
                )
                self.assertTrue(pr["ok"], f"DX preview failed for {m['id']}: {pr.get('error')}")
                self.assertTrue(pr["data_uri"].startswith("data:image/jpeg;base64,"))

            exp = dx.export_composite(
                p1,
                p2,
                mode="SCREEN",
                balance=0.50,
                gate_id="3_2",
                flip1_h=True,
                look_id="spk:kodak_portra_400",
                dream_glow=0.5,
                frame_style="gallery_white",
                signature="TESTER",
                out_dir=os.path.join(td, "dx_out"),
            )
            self.assertTrue(exp["ok"], exp.get("error"))
            self.assertTrue(os.path.isfile(exp["out_path"]))
            with Image.open(exp["out_path"]) as cim:
                self.assertEqual(cim.getexif().get(0x0110), "Canon IXUS 105")

    def test_chdk_pro_scripts_pure_ascii_and_safety(self) -> None:
        import glob
        import re
        from backend.chdk_pro import (
            CHDK_PRO_FEATURES_META,
            PRO_UTILITY_SCRIPTS_CODE,
            deploy_chdk_pro_to_sd,
            generate_pro_unlock_lua,
        )

        # Cross-check EVERY config ID against official CHDK 1.6 cnf_core.lua / cnf_osd.lua in cached zip
        zips = sorted(glob.glob(os.path.join(BASE_DIR, "cache", "zips", "*.zip")))
        if zips:
            with zipfile.ZipFile(zips[0], "r") as zf:
                cnf_txt = (
                    zf.read("CHDK/LUALIB/GEN/cnf_core.lua").decode("latin1")
                    + "\n"
                    + zf.read("CHDK/LUALIB/GEN/cnf_osd.lua").decode("latin1")
                )
            valid_ids = {int(m) for m in re.findall(r"=\s*(\d+)", cnf_txt)}
            for feat in CHDK_PRO_FEATURES_META:
                for cid, _ in feat["configs"] + feat["reset_configs"]:
                    self.assertIn(cid, valid_ids, f"Config ID {cid} in {feat['id']} missing from official CHDK 1.6!")

        # Verify exact CHDK 1.6 enum values (prevent inverted DNG / broken Tv / reboot-wipe bugs)
        by_id = {f["id"]: dict(f["configs"]) for f in CHDK_PRO_FEATURES_META}
        self.assertEqual(by_id["raw_dng"][1037], 0, "dng_version MUST be 0 (DNG 1.3), not 1 (DNG 1.1)!")
        self.assertEqual(by_id["raw_dng"][1032], 0, "save_raw_in_auto MUST be 0 so RAW works in AUTO!")
        self.assertEqual(by_id["histogram"][1060], 2, "show_histo MUST be 2 (Rec) so playback is unobstructed!")
        self.assertEqual(by_id["nd_force_in"][2003], 0, "override_disable MUST be 0 so ND override applies!")
        self.assertEqual(by_id["nd_force_in"][1100], 0, "clear_override MUST be 0 so ND survives reboot!")
        self.assertEqual(by_id["shutter_override"][1111], 0, "tv_enum_type MUST be 0 (Ev Step)!")
        self.assertEqual(by_id["shutter_override"][1002], 0, "fast_image_quality MUST be 0 (Sup.Fine)!")
        self.assertNotIn(1110, by_id["shutter_override"], "Must NOT force tv_override_enabled=1 with tv_override[0]=64s/2048s!")

        all_ids = [f["id"] for f in CHDK_PRO_FEATURES_META]
        unlock_code = generate_pro_unlock_lua(all_ids)
        ok, err = validate_generated_lua(unlock_code)
        self.assertTrue(ok, f"PRO_UNLOCK.LUA validation failed: {err}")
        self.assertIn("set_config_value", unlock_code)
        self.assertIn("save_config_file", unlock_code)
        self.assertIn("get_nd_present", unlock_code)
        self.assertIn("function restore()", unlock_code)
        self.assertNotIn("call_event_proc", unlock_code)

        self.assertEqual(len(PRO_UTILITY_SCRIPTS_CODE), 4)
        self.assertIn("set_tv96_direct", PRO_UTILITY_SCRIPTS_CODE["PRO_HDR.LUA"])
        self.assertIn("set_aflock", PRO_UTILITY_SCRIPTS_CODE["PRO_HDR.LUA"])
        self.assertIn("set_tv96_direct", PRO_UTILITY_SCRIPTS_CODE["PRO_SHUTTER.LUA"])

        for fn, code in PRO_UTILITY_SCRIPTS_CODE.items():
            ok_s, err_s = validate_generated_lua(code)
            self.assertTrue(ok_s, f"{fn} validation failed: {err_s}")
            self.assertIn("function restore()", code)
            self.assertNotIn("call_event_proc", code)

        blocked = deploy_chdk_pro_to_sd("C:\\", all_ids, ["pro_shutter", "pro_lapse"])
        self.assertFalse(blocked["ok"])
        self.assertIn("安全拦截", blocked["error"])

    def test_diagnostics_qq_groups_and_frozen_mycamera_backup_path(self) -> None:
        import sys
        from unittest.mock import patch
        from backend.canon_mycamera import CanonMyCameraManager
        from backend.diagnostics import QQ_GROUPS, DiagnosticsManager

        self.assertEqual([g["number"] for g in QQ_GROUPS], ["1139613094", "985142884", "1062909891"])
        dm = DiagnosticsManager(BASE_DIR)
        rep = dm.run_full_diagnostics(catalog_summary={"platform_count": 161, "named_model_count": 213, "build_count": 399})
        self.assertTrue(rep["ok"])
        self.assertGreaterEqual(len(rep["findings"]), 3)

        # Verify frozen _MEIPASS safety fix in CanonMyCameraManager
        with patch.object(sys, "frozen", True, create=True):
            mgr = CanonMyCameraManager(base_dir="C:\\fake\\_MEIPASS_temp")
            self.assertIn(".filmos_studio", str(mgr.sounds_dir))
            self.assertNotIn("_MEIPASS", str(mgr.sounds_dir))
            self.assertNotIn("_MEIPASS", str(mgr.backups_dir))

    def test_all_26_games_watermark_osd_cls_and_all_13_propsets(self) -> None:
        from backend.camera_games import EXTRA_LUA_GAMES
        from PIL import Image

        self.assertEqual(len(EXTRA_LUA_GAMES), 26)
        for fn, code in EXTRA_LUA_GAMES.items():
            ok, err = validate_generated_lua(code)
            self.assertTrue(ok, f"{fn} invalid: {err}")
            self.assertIn("@Tred0", code, f"{fn} missing subtle @Tred0 watermark")
            self.assertIn("2001", code, f"{fn} missing config 2001 hide/restore")
            self.assertIn("cls", code, f"{fn} missing cls() on startup")
            self.assertIn("function restore()", code, f"{fn} missing restore()")
            self.assertNotIn("box(0, 0, W - 1, H - 1, C_BLUE", code, f"{fn} must not flood background with C_BLUE")

        # Verify all 13 CHDK Propsets (including 9 & 13) exist in FILMSYS.LUA
        filmsys = generate_universal_filmsys_lua(theme_id="tred_cinema", chinese_ui=True)
        for ps in range(1, 14):
            self.assertIn(f"[{ps}]", filmsys, f"Propset {ps} missing from PROP_MAP")

        # Verify donation QR asset exists and is valid PNG
        qr_path = os.path.join(BASE_DIR, "frontend", "assets", "donate_qr.png")
        self.assertTrue(os.path.isfile(qr_path))
        with Image.open(qr_path) as im:
            self.assertGreaterEqual(im.size[0], 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
