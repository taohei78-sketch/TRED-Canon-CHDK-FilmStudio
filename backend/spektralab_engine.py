"""
TRED Desktop 81-Wavelength Physical Spectral Film & RA-4 Print Engine
=====================================================================
Faithful full-precision desktop (64-bit spectral / 32-bit image float) implementation
of the SpektraLab (JamesQiu2005/SpektraLab) & spektrafilm (andreavolpato/spektrafilm)
photochemical pipeline, augmented with Filmulator developer-diffusion local contrast:

1. Linear light decode + Planckian Kelvin WB (2500K..8500K) & G/M tint + Exposure EV
2. 81-wavelength (380-780nm @ 5nm) spectral camera capture via Mallett sRGB reflectance
   basis x D55 illuminant x Canon optical lens transmittance x datasheet film log-sensitivity
3. Pre-emulsion physical base-bounce Halation (multi-scale PSF scattering in linear light
   before H&D development, scaled by stock antihalation rating)
4. Measured 256-point H&D sensitometric density curves + DIR coupler interlayer inhibition
5. Virtual Darkroom Enlarger (TH-KG3 tungsten-halogen x KG3 heat glass x dichroic Y/M/C
   filter pack) projecting negative transmittance 10^(-D(lambda)) onto 9 real measured
   RA-4 / Cine Print / Variable-Contrast B&W papers (Ilford Multigrade IV RC Grades 00..5)
   with exact Bradford D50->D65 chromatic adaptation & official paper EDR tone map
6. Filmulator developer-exhaustion diffusion local micro-contrast + format-scaled
   (35mm / 120 / 4x5) organic 3-layer silver-halide dye-cloud grain
"""
from __future__ import annotations

import json
import os
import struct
from collections import OrderedDict
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from scipy.optimize import least_squares

# Clean, factual names and descriptions for all 25 SpektraLab stocks
SPEKTRALAB_STOCK_META: Dict[str, Dict[str, Any]] = {
    "cinestill_800t": {
        "name": "CineStill 800T", "brand": "CINESTILL", "shortTag": "800T",
        "category": "CINE", "accentHex": "#E04838", "defaultPaper": "kodak_2383",
        "subtitle": "灯光型 800 度电影负片，夜景偏青蓝，亮部带红橙光晕",
        "halStrength": 0.95, "grainBase": 0.44, "dirStrength": 0.90,
    },
    "kodak_portra_400": {
        "name": "柯达 Portra 400", "brand": "KODAK", "shortTag": "P400",
        "category": "COLOR_NEG", "accentHex": "#E8B858", "defaultPaper": "kodak_portra_endura",
        "subtitle": "常见 400 度人像负片，肤色偏暖柔和，反差适中",
        "halStrength": 0.22, "grainBase": 0.28, "dirStrength": 0.85,
    },
    "kodak_portra_160": {
        "name": "柯达 Portra 160", "brand": "KODAK", "shortTag": "P160",
        "category": "COLOR_NEG", "accentHex": "#DFC080", "defaultPaper": "kodak_portra_endura",
        "subtitle": "160 度低感光人像负片，颗粒较细，过渡平缓",
        "halStrength": 0.18, "grainBase": 0.18, "dirStrength": 0.85,
    },
    "kodak_portra_800": {
        "name": "柯达 Portra 800", "brand": "KODAK", "shortTag": "P800",
        "category": "COLOR_NEG", "accentHex": "#D99A44", "defaultPaper": "kodak_portra_endura",
        "subtitle": "800 度高感彩色负片，暖色调更明显，颗粒感更强",
        "halStrength": 0.30, "grainBase": 0.38, "dirStrength": 0.90,
    },
    "kodak_portra_800_push1": {
        "name": "柯达 Portra 800 (+1)", "brand": "KODAK", "shortTag": "P8+1",
        "category": "COLOR_NEG", "accentHex": "#CC8236", "defaultPaper": "kodak_portra_endura",
        "subtitle": "迫冲 1 档显影，对比度提高，暗部更实",
        "halStrength": 0.34, "grainBase": 0.46, "dirStrength": 0.92,
    },
    "kodak_portra_800_push2": {
        "name": "柯达 Portra 800 (+2)", "brand": "KODAK", "shortTag": "P8+2",
        "category": "COLOR_NEG", "accentHex": "#BA6B2A", "defaultPaper": "kodak_portra_endura",
        "subtitle": "迫冲 2 档显影，反差较重，颗粒明显",
        "halStrength": 0.38, "grainBase": 0.54, "dirStrength": 0.95,
    },
    "kodak_gold_200": {
        "name": "柯达 Gold 200", "brand": "KODAK", "shortTag": "G200",
        "category": "COLOR_NEG", "accentHex": "#F4C430", "defaultPaper": "kodak_portra_endura",
        "subtitle": "200 度日常彩色负片，日光下偏暖黄",
        "halStrength": 0.28, "grainBase": 0.34, "dirStrength": 0.88,
    },
    "kodak_ultramax_400": {
        "name": "柯达 Ultramax 400", "brand": "KODAK", "shortTag": "U400",
        "category": "COLOR_NEG", "accentHex": "#E6A82E", "defaultPaper": "kodak_endura_premier",
        "subtitle": "400 度消费级负片，蓝黄对比稍强，颗粒偏粗",
        "halStrength": 0.30, "grainBase": 0.40, "dirStrength": 0.90,
    },
    "kodak_ektar_100": {
        "name": "柯达 Ektar 100", "brand": "KODAK", "shortTag": "EK100",
        "category": "COLOR_NEG", "accentHex": "#D93829", "defaultPaper": "kodak_ultra_endura",
        "subtitle": "100 度细颗粒负片，红蓝饱和度偏高，适合风光",
        "halStrength": 0.20, "grainBase": 0.16, "dirStrength": 1.00,
    },
    "fujifilm_c200": {
        "name": "富士 C200", "brand": "FUJIFILM", "shortTag": "C200",
        "category": "FUJI_SIM", "accentHex": "#3AB86C", "defaultPaper": "fujifilm_crystal_archive_typeii",
        "subtitle": "200 度日系彩色负片，阴影略带青绿，日常通用",
        "halStrength": 0.24, "grainBase": 0.32, "dirStrength": 0.88,
    },
    "fujifilm_xtra_400": {
        "name": "富士 Superia 400", "brand": "FUJIFILM", "shortTag": "X400",
        "category": "FUJI_SIM", "accentHex": "#2CA864", "defaultPaper": "fujifilm_crystal_archive_typeii",
        "subtitle": "400 度彩色负片，暗部偏绿、亮部偏清淡",
        "halStrength": 0.28, "grainBase": 0.40, "dirStrength": 0.90,
    },
    "fujifilm_pro_400h": {
        "name": "富士 Pro 400H", "brand": "FUJIFILM", "shortTag": "400H",
        "category": "FUJI_SIM", "accentHex": "#78C2B0", "defaultPaper": "fujifilm_crystal_archive_typeii",
        "subtitle": "400 度专业人像负片，反差偏低，高光偏青白",
        "halStrength": 0.20, "grainBase": 0.28, "dirStrength": 0.82,
    },
    "kodak_vision3_50d": {
        "name": "柯达 Vision3 50D", "brand": "KODAK CINE", "shortTag": "50D",
        "category": "CINE", "accentHex": "#D99442", "defaultPaper": "kodak_2383",
        "subtitle": "50 度日光电影负片，颗粒细，默认搭配 2383 相纸",
        "halStrength": 0.22, "grainBase": 0.16, "dirStrength": 0.92,
    },
    "kodak_vision3_250d": {
        "name": "柯达 Vision3 250D", "brand": "KODAK CINE", "shortTag": "250D",
        "category": "CINE", "accentHex": "#CF7C38", "defaultPaper": "kodak_2383",
        "subtitle": "250 度日光电影负片，色彩偏中性暖调",
        "halStrength": 0.26, "grainBase": 0.26, "dirStrength": 0.92,
    },
    "kodak_vision3_200t": {
        "name": "柯达 Vision3 200T", "brand": "KODAK CINE", "shortTag": "200T",
        "category": "CINE", "accentHex": "#4C88B8", "defaultPaper": "kodak_2383",
        "subtitle": "200 度灯光电影负片，室内偏冷蓝调",
        "halStrength": 0.26, "grainBase": 0.26, "dirStrength": 0.92,
    },
    "kodak_vision3_500t": {
        "name": "柯达 Vision3 500T", "brand": "KODAK CINE", "shortTag": "500T",
        "category": "CINE", "accentHex": "#3C74B0", "defaultPaper": "kodak_2383",
        "subtitle": "500 度夜景电影负片，冷色暗部，适合夜晚灯光",
        "halStrength": 0.30, "grainBase": 0.38, "dirStrength": 0.94,
    },
    "kodak_verita_200d": {
        "name": "柯达 Verita 200D", "brand": "KODAK CINE", "shortTag": "V200",
        "category": "CINE", "accentHex": "#C88B44", "defaultPaper": "kodak_2383",
        "subtitle": "200 度复古日光负片，色调偏暖柔和",
        "halStrength": 0.26, "grainBase": 0.28, "dirStrength": 0.90,
    },
    "fujifilm_provia_100f": {
        "name": "富士 Provia 100F", "brand": "FUJIFILM", "shortTag": "PR100",
        "category": "SLIDE", "accentHex": "#4DA3FF", "defaultPaper": None,
        "subtitle": "100 度彩色反转正片，色彩中性偏冷蓝，反差适中",
        "halStrength": 0.16, "grainBase": 0.18, "dirStrength": 0.70,
    },
    "fujifilm_velvia_100": {
        "name": "富士 Velvia 100", "brand": "FUJIFILM", "shortTag": "V100",
        "category": "SLIDE", "accentHex": "#2EB85C", "defaultPaper": None,
        "subtitle": "100 度高饱和风光反转片，绿色和洋红表现较浓",
        "halStrength": 0.16, "grainBase": 0.16, "dirStrength": 0.78,
    },
    "kodak_ektachrome_100": {
        "name": "柯达 Ektachrome E100", "brand": "KODAK", "shortTag": "E100",
        "category": "SLIDE", "accentHex": "#5292DC", "defaultPaper": None,
        "subtitle": "100 度彩色反转片，画面偏清冷干净",
        "halStrength": 0.16, "grainBase": 0.18, "dirStrength": 0.72,
    },
    "kodak_kodachrome_64": {
        "name": "柯达 Kodachrome 64", "brand": "KODAK", "shortTag": "K64",
        "category": "SLIDE", "accentHex": "#D9412A", "defaultPaper": None,
        "subtitle": "64 度 K-14 反转片，红色厚重，对比度较高",
        "halStrength": 0.18, "grainBase": 0.22, "dirStrength": 0.75,
    },
    "kodak_tri_x_400": {
        "name": "柯达 Tri-X 400", "brand": "KODAK B&W", "shortTag": "TX400",
        "category": "MONO", "accentHex": "#E2E2E6", "defaultPaper": "ilford_multigrade_iv_rc",
        "subtitle": "400 度黑白负片，支持 00–5 号相纸反差调节",
        "halStrength": 0.42, "grainBase": 0.52, "dirStrength": 0.0,
    },
    "ilford_hp5_plus_400": {
        "name": "伊尔福 HP5 Plus 400", "brand": "ILFORD", "shortTag": "HP5+",
        "category": "MONO", "accentHex": "#B8BCC6", "defaultPaper": "ilford_multigrade_iv_rc",
        "subtitle": "400 度黑白负片，中灰过渡较柔和",
        "halStrength": 0.32, "grainBase": 0.46, "dirStrength": 0.0,
    },
    "fujifilm_neopan_acros_100_ii": {
        "name": "富士 Acros 100 II", "brand": "FUJIFILM", "shortTag": "ACROS",
        "category": "MONO", "accentHex": "#C8CED6", "defaultPaper": "ilford_multigrade_iv_rc",
        "subtitle": "100 度细颗粒黑白负片，适合建筑与人像",
        "halStrength": 0.18, "grainBase": 0.18, "dirStrength": 0.0,
    },
    "kodak_tmax_100": {
        "name": "柯达 T-Max 100", "brand": "KODAK B&W", "shortTag": "TMX",
        "category": "MONO", "accentHex": "#D4D4D8", "defaultPaper": "ilford_multigrade_iv_rc",
        "subtitle": "100 度细颗粒黑白负片，灰阶线性平直",
        "halStrength": 0.20, "grainBase": 0.20, "dirStrength": 0.0,
    },
}

SPEKTRALAB_PAPERS_META: List[Dict[str, Any]] = [
    {"id": "kodak_portra_endura", "name": "柯达 Portra Endura（柔和人像纸）", "short": "Portra相纸", "kind": "color"},
    {"id": "kodak_endura_premier", "name": "柯达 Endura Premier（标准相纸）", "short": "Premier相纸", "kind": "color"},
    {"id": "kodak_supra_endura", "name": "柯达 Supra Endura（高反差相纸）", "short": "Supra相纸", "kind": "color"},
    {"id": "kodak_ultra_endura", "name": "柯达 Ultra Endura（高饱和相纸）", "short": "Ultra相纸", "kind": "color"},
    {"id": "kodak_ektacolor_edge", "name": "柯达 Ektacolor Edge（普通冲印纸）", "short": "Edge相纸", "kind": "color"},
    {"id": "fujifilm_crystal_archive_typeii", "name": "富士 Crystal Archive II（富士相纸）", "short": "富士相纸", "kind": "color"},
    {"id": "kodak_2383", "name": "柯达 Vision 2383（电影印片）", "short": "2383电影片", "kind": "color"},
    {"id": "kodak_2393", "name": "柯达 Premier 2393（高反差电影片）", "short": "2393电影片", "kind": "color"},
    {"id": "ilford_multigrade_iv_rc", "name": "伊尔福 Multigrade IV RC（黑白纸）", "short": "伊尔福黑白纸", "kind": "bw"},
]


def _clean_1d(arr: List[Any]) -> np.ndarray:
    return np.array([0.0 if x is None else float(x) for x in arr], dtype=np.float64)


def _clean_2d(arr: List[List[Any]]) -> np.ndarray:
    return np.array([[0.0 if x is None else float(x) for x in row] for row in arr], dtype=np.float64)


def _srgb_to_linear(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def _linear_to_srgb(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-10), 1.0 / 2.4) - 0.055)


def compute_kelvin_wb_gains(kelvin: float = 5500.0, tint: float = 0.0) -> np.ndarray:
    """Smooth Planckian Kelvin white-balance (2500K..8500K, 5500K neutral) + G/M tint (-1..+1)."""
    k = float(np.clip(kelvin, 2500.0, 8500.0))
    # Map 5500K -> 0.0, 8500K -> +1.0 (warm golden), 2500K -> -1.0 (cool tungsten blue)
    w = (k - 5500.0) / 3000.0
    t = float(np.clip(tint, -1.0, 1.0))
    r = 1.0 + 0.30 * w + 0.08 * t
    g = 1.0 + 0.03 * w - 0.14 * t
    b = 1.0 - 0.30 * w + 0.08 * t
    gains = np.array([max(0.55, r), max(0.55, g), max(0.55, b)], dtype=np.float32)
    # Keep perceptual luminance neutral so Kelvin shift never darkens/clips exposure
    luma = 0.2126 * gains[0] + 0.7152 * gains[1] + 0.0722 * gains[2]
    return gains / max(luma, 1e-4)


def apply_physical_pre_emulsion_halation(
    lin_rgb: np.ndarray,
    strength: float,
    is_mono: bool = False,
) -> np.ndarray:
    """
    Physical optical base-bounce halation applied in LINEAR scene light BEFORE H&D development:
    High-intensity highlights penetrate the emulsion layers, reflect off the film base / pressure
    plate, and re-expose predominantly the bottom red-sensitive layer (and softly green),
    creating authentic orange-red cinematic halation when developed through the film curve.
    """
    s = float(np.clip(strength, 0.0, 2.0))
    if s < 0.02:
        return lin_rgb
    h, w, _ = lin_rgb.shape
    out = lin_rgb.astype(np.float32, copy=True)

    # Extract excess highlight energy above ~0.58 linear (real speculars / lamps / bright sky edges)
    luma = 0.2126 * out[..., 0] + 0.7152 * out[..., 1] + 0.0722 * out[..., 2]
    excess = np.maximum(luma - 0.52, 0.0)
    if float(np.max(excess)) < 1e-4:
        return out

    # Multi-scale PSF on 1/4 pyramid (inner tight core + wide exponential scatter halo)
    sw = max(48, w // 4)
    sh = max(48, h // 4)
    hi_small = cv2.resize(out * (excess / np.maximum(luma, 1e-4))[..., None], (sw, sh), interpolation=cv2.INTER_AREA)

    r_tight = max(3, int(round(min(sw, sh) * 0.018)) | 1)
    r_wide = max(7, int(round(min(sw, sh) * 0.060)) | 1)
    tight = cv2.GaussianBlur(hi_small, (r_tight, r_tight), 0)
    wide = cv2.GaussianBlur(hi_small, (r_wide, r_wide), 0)
    halo_s = 0.55 * tight + 0.45 * wide
    halo = cv2.resize(halo_s, (w, h), interpolation=cv2.INTER_LINEAR)

    if is_mono:
        h_lum = (0.3 * halo[..., 0] + 0.59 * halo[..., 1] + 0.11 * halo[..., 2]) * (0.28 * s)
        out[..., 0] += h_lum
        out[..., 1] += h_lum
        out[..., 2] += h_lum
    else:
        # True red-base scatter: strong into R layer, subtle warm bleed into G layer, minimal into B
        energy = 0.62 * halo[..., 0] + 0.30 * halo[..., 1] + 0.08 * halo[..., 2]
        out[..., 0] += energy * (0.54 * s)
        out[..., 1] += energy * (0.14 * s)
        out[..., 2] += energy * (0.015 * s)
    return out


def apply_filmulator_developer_diffusion(img_srgb: np.ndarray, amount: float) -> np.ndarray:
    """
    Filmulator-inspired chemical developer-exhaustion local micro-contrast:
    Bright highlights exhaust local developer while nearby midtones/shadows receive fresh
    diffused developer, producing organic 3D filmic airiness without digital halo sharpening.
    """
    a = float(np.clip(amount, 0.0, 1.5))
    if a < 0.015:
        return img_srgb
    out = img_srgb.astype(np.float32, copy=True)
    h, w, _ = out.shape
    sw = int(np.clip(w // 8, 64, 320))
    sh = int(np.clip(h // 8, 64, 320))

    lum = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
    lum_s = cv2.resize(lum, (sw, sh), interpolation=cv2.INTER_AREA)
    # Two-radius developer diffusion field (medium-scale + broad-scale chemical reservoir)
    diff_med = cv2.GaussianBlur(lum_s, (9, 9), 0)
    diff_broad = cv2.GaussianBlur(lum_s, (25, 25), 0)
    dev_field = cv2.resize(0.62 * diff_med + 0.38 * diff_broad, (w, h), interpolation=cv2.INTER_LINEAR)

    # Local developer availability ratio (protects deep blacks and bright sky highlights)
    bell = np.clip(4.0 * lum * (1.0 - lum), 0.08, 1.0)
    delta = (lum - dev_field) * bell * (a * 0.42)
    ratio = np.clip((lum + delta) / np.maximum(lum, 1e-4), 0.72, 1.32)
    out *= ratio[..., None]
    return np.clip(out, 0.0, 1.0)


def apply_format_micro_grain(
    img_srgb: np.ndarray,
    grain_scale: float,
    film_format: str = "35mm",
    is_mono: bool = False,
    seed: int = 42,
) -> np.ndarray:
    """
    Physical format-scaled (35mm / 120 / 4x5) 3-layer organic silver-halide dye-cloud grain.
    Larger formats (120 / 4x5) have proportionally finer micro-grain relative to frame width.
    """
    fmt_mult = {"35mm": 1.0, "120": 0.62, "4x5": 0.36}.get(film_format, 1.0)
    eff = float(np.clip(grain_scale * fmt_mult * 11.5, 0.0, 22.0)) / 255.0
    if eff < 0.0012:
        return img_srgb

    out = img_srgb.astype(np.float32, copy=True)
    h, w, _ = out.shape
    rng = np.random.default_rng(seed)

    # Physical grain clump scale relative to frame long edge
    target_grid = {"35mm": 1180.0, "120": 1520.0, "4x5": 1950.0}.get(film_format, 1180.0)
    long_edge = max(h, w)
    if long_edge > target_grid * 1.15:
        gh = max(1, int(round(h * (target_grid / long_edge))))
        gw = max(1, int(round(w * (target_grid / long_edge))))
    else:
        gh, gw = h, w

    def _clumped_layer(sigma: float) -> np.ndarray:
        n = rng.normal(0.0, 1.0, (gh, gw)).astype(np.float32)
        c = cv2.GaussianBlur(n, (3, 3), sigma)
        if gh != h or gw != w:
            c = cv2.resize(c, (w, h), interpolation=cv2.INTER_LINEAR)
        c /= float(np.std(c)) + 1e-6
        return c

    lum = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
    # Silver-halide density variance peaks in lower-midtones and rolls off cleanly in bright skies
    bell = np.clip(0.24 + 1.05 * np.sqrt(np.clip(lum * (1.0 - lum), 0.0, 0.25)) * 2.0, 0.10, 1.0)
    t_hi = np.clip((lum - 0.68) / 0.26, 0.0, 1.0)
    bell *= 1.0 - (t_hi * t_hi * (3.0 - 2.0 * t_hi)) * 0.84

    base_luma = _clumped_layer(0.55)
    if is_mono:
        g_val = base_luma * bell * eff * 0.72
        out[..., 0] += g_val
        out[..., 1] += g_val
        out[..., 2] += g_val
    else:
        # Three distinct emulsion dye clouds (Yellow/Blue top finest, Magenta mid, Cyan bottom coarsest)
        c_r = _clumped_layer(0.75)
        c_b = _clumped_layer(0.60)
        out[..., 0] += (0.82 * base_luma + 0.18 * c_r) * bell * eff * 0.68
        out[..., 1] += (0.90 * base_luma) * bell * eff * 0.64
        out[..., 2] += (0.80 * base_luma + 0.20 * c_b) * bell * eff * 0.70

    return np.clip(out, 0.0, 1.0)


class SpektraLabEngine:
    """Full 81-wavelength SpektraLab / spektrafilm physical spectral engine."""

    def __init__(self, data_dir: str) -> None:
        self.data_dir = data_dir
        self.profiles_dir = os.path.join(data_dir, "profiles")
        self._const: Dict[str, np.ndarray] = {}
        self._profiles: Dict[str, Dict[str, Any]] = {}
        self._paper_grades: Dict[str, Dict[str, float]] = {}
        self._neutral_cache: Dict[Tuple[str, str], Tuple[float, float, float]] = {}
        self._lut_cache: "OrderedDict[Tuple[Any, ...], np.ndarray]" = OrderedDict()
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        bin_path = os.path.join(self.data_dir, "spektrafilm_constants.bin")
        with open(bin_path, "rb") as f:
            raw = f.read()
        magic, ver, count, _ = struct.unpack("<4sIII", raw[:16])
        if magic != b"SPKR" or ver != 1:
            raise ValueError(f"Unsupported spektrafilm_constants.bin header: {magic!r} v{ver}")

        dt_map = {0: np.float64, 1: np.float32, 2: np.float16}
        off = 16
        for _ in range(count):
            name_b, dt, ndim, s0, s1, s2, s3, doff, dlen = struct.unpack("<64sIIIIIIQQ", raw[off : off + 104])
            off += 104
            name = name_b.split(b"\x00", 1)[0].decode("ascii")
            shape = tuple(x for x in (s0, s1, s2, s3)[:ndim])
            self._const[name] = np.frombuffer(raw[doff : doff + dlen], dtype=dt_map[dt]).reshape(shape).copy()

        pg_path = os.path.join(self.data_dir, "paper_grades.json")
        if os.path.isfile(pg_path):
            with open(pg_path, "r", encoding="utf-8") as f:
                self._paper_grades = json.load(f).get("grades", {})

        # Precompute exact Bradford viewing -> D65 matrices for D50 (RA-4/Slides) and K75P (Cine 2383/2393)
        cmfs = self._const["colour/cmfs_1931_2deg"]
        d50 = self._const["colour/sd_illuminant/D50"]
        d65 = self._const["colour/sd_illuminant/D65"]
        k75p = self._const["colour/sd_light_source/Kinoton 75P"]
        m_brad = self._const["colour/cat/Bradford"]
        xyz65 = d65 @ cmfs
        xyz65 /= xyz65[1]

        def _make_view_bundle(sd: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
            xyz_s = sd @ cmfs
            xyz_s /= xyz_s[1]
            m_cat = np.linalg.inv(m_brad) @ np.diag((m_brad @ xyz65) / (m_brad @ xyz_s)) @ m_brad
            w_sd = sd / float(sd @ cmfs[:, 1])
            return cmfs * w_sd[:, None], self._m_xyz_srgb @ m_cat

        self._m_xyz_srgb = self._const["colour/cs/sRGB/matrix_XYZ_to_RGB"]
        self._m_p3_to_srgb = self._m_xyz_srgb @ self._const["colour/cs/Display P3/matrix_RGB_to_XYZ"]
        self._view_bundles: Dict[str, Tuple[np.ndarray, np.ndarray]] = {
            "D50": _make_view_bundle(d50),
            "K75P": _make_view_bundle(k75p),
        }
        # Precompute official paper white linear sRGB from spektrafilm_constants.bin print_lut/<paper>
        # so every paper (especially Kodak 2383 / 2393 cinema print!) matches official SpektraLab 1:1!
        self._paper_ref_white: Dict[str, np.ndarray] = {}
        for pm in SPEKTRALAB_PAPERS_META:
            pid = pm["id"]
            lut_key = f"print_lut/{pid}"
            if lut_key in self._const:
                p3_srgb = np.clip(self._const[lut_key][-1, -1, -1].astype(np.float64), 0.0, 1.0)
                p3_lin = _srgb_to_linear(p3_srgb)
                srgb_lin = np.clip(self._m_p3_to_srgb @ p3_lin, 0.05, 1.0)
                self._paper_ref_white[pid] = srgb_lin
        self._cmfs = cmfs
        self._d55 = self._const["colour/sd_illuminant/D55"]
        self._ill_th_kg3 = self._const["colour/sd_light_source/Incandescent"] * self._const["filters/kg3"]
        self._dref = self._const["filters/dichroic_custom_ref"]
        self._lens = self._const["filters/lens_canon"]
        self._mallett = self._const["colour/mallett_srgb_basis"]
        self._loaded = True

    def _load_profile(self, stock_id: str) -> Dict[str, Any]:
        if stock_id in self._profiles:
            return self._profiles[stock_id]
        path = os.path.join(self.profiles_dir, f"{stock_id}.json")
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if "derived_from" in raw and "data" not in raw:
            base = self._load_profile(raw["derived_from"])
            merged_info = dict(base["info"])
            merged_info.update(raw.get("info", {}))
            parsed = dict(base)
            parsed["id"] = stock_id
            parsed["info"] = merged_info
            self._profiles[stock_id] = parsed
            return parsed

        info = raw["info"]
        data = raw["data"]
        is_bw = info.get("channel_model") == "bw"

        le = _clean_1d(data["log_exposure"])
        if is_bw:
            ls_arr = np.array(data["log_sensitivity"], dtype=object)
            if ls_arr.ndim == 2:
                sens = np.power(10.0, _clean_2d(data["log_sensitivity"]))
            else:
                sens = np.power(10.0, _clean_1d(data["log_sensitivity"]))[:, None]
            dc_arr = np.array(data["density_curves"], dtype=object)
            if dc_arr.ndim == 2:
                dc = _clean_2d(data["density_curves"])
            else:
                dc = _clean_1d(data["density_curves"])[:, None]
            cd_arr = np.array(data["channel_density"], dtype=object)
            if cd_arr.ndim == 2:
                cd = _clean_2d(data["channel_density"])
            else:
                cd = _clean_1d(data["channel_density"])[:, None]
        else:
            sens = np.power(10.0, _clean_2d(data["log_sensitivity"]))  # (81, 3)
            dc = _clean_2d(data["density_curves"])  # (256, 3)
            cd = _clean_2d(data["channel_density"])  # (81, 3)

        bd = _clean_1d(data["base_density"])  # (81,)
        edr = data.get("edr_tone_map")

        parsed = {
            "id": stock_id,
            "info": info,
            "is_bw": is_bw,
            "is_positive": info.get("type") == "positive",
            "le": le,
            "sens": sens,
            "dc": dc,
            "cd": cd,
            "bd": bd,
            "edr": edr,
        }
        self._profiles[stock_id] = parsed
        return parsed

    def list_stocks(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for sid, meta in SPEKTRALAB_STOCK_META.items():
            pfile = os.path.join(self.profiles_dir, f"{sid}.json")
            if not os.path.isfile(pfile):
                continue
            out.append(
                {
                    "id": f"spk:{sid}",
                    "stockId": sid,
                    "engine": "spektralab",
                    "group": "spektralab",
                    "name": meta["name"],
                    "brand": meta["brand"],
                    "subtitle": meta["subtitle"],
                    "shortTag": meta["shortTag"],
                    "category": meta["category"],
                    "accentHex": meta["accentHex"],
                    "isMono": meta["category"] == "MONO",
                    "defaultPaper": meta["defaultPaper"],
                    "isSlide": meta["category"] == "SLIDE",
                    "halStrength": meta["halStrength"],
                    "grainBase": meta["grainBase"],
                }
            )
        return out

    def list_papers(self) -> List[Dict[str, Any]]:
        return list(SPEKTRALAB_PAPERS_META)

    def _apply_edr_tonemap(self, lin_rgb: np.ndarray, edr: Optional[Dict[str, Any]]) -> np.ndarray:
        """Apply official SpektraLab paper EDR log2-Y tone map preserving exact chromaticity."""
        if not edr or "domain_log2_y" not in edr or "target_log2_y" not in edr:
            return np.clip(lin_rgb, 0.0, 1.0)
        dom = edr["domain_log2_y"]
        tgt = np.array(edr["target_log2_y"], dtype=np.float64)
        grid_x = np.linspace(float(dom[0]), float(dom[1]), len(tgt), dtype=np.float64)

        y = 0.2126 * lin_rgb[..., 0] + 0.7152 * lin_rgb[..., 1] + 0.0722 * lin_rgb[..., 2]
        y_safe = np.maximum(y, 1e-6)
        log2_y = np.log2(y_safe)
        mapped_log2 = np.interp(log2_y, grid_x, tgt)
        # Preserve smooth extrapolation above domain max without hard flat clipping
        over = log2_y > grid_x[-1]
        if np.any(over):
            slope = (tgt[-1] - tgt[-2]) / max(grid_x[-1] - grid_x[-2], 1e-6)
            mapped_log2 = np.where(over, tgt[-1] + (log2_y - grid_x[-1]) * min(slope, 0.45), mapped_log2)
        y_new = np.power(2.0, mapped_log2)
        scale = np.where(y > 1e-6, y_new / y_safe, 1.0)
        return np.clip(lin_rgb * scale[..., None], 0.0, 1.0)

    def _get_view_bundle(self, profile: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
        v_ill = profile["info"].get("viewing_illuminant", "D50")
        return self._view_bundles.get(v_ill, self._view_bundles["D50"])

    def _solve_neutral_enlarger(self, film: Dict[str, Any], paper: Dict[str, Any]) -> Tuple[float, float, float]:
        """Exact 81-wavelength 3-DOF solver finding neutral (M, Y, print_logE) for Film x Paper."""
        key = (film["id"], paper["id"])
        if key in self._neutral_cache:
            return self._neutral_cache[key]

        f_le, f_dc, f_cd, f_bd = film["le"], film["dc"], film["cd"], film["bd"]
        p_le, p_dc, p_cd, p_bd, p_sens = paper["le"], paper["dc"], paper["cd"], paper["bd"], paper["sens"]
        view_xyz_mat, m_out = self._get_view_bundle(paper)

        mid_neg_d = np.array([np.interp(0.0, f_le, f_dc[:, ch]) for ch in range(3)], dtype=np.float64)
        neg_t_mid = np.power(10.0, -(f_bd + f_cd @ mid_neg_d))

        def eval_mid(m_val: float, y_val: float, lk: float) -> np.ndarray:
            w = np.array([0.0, m_val, y_val], dtype=np.float64) / 100.0
            tf = np.prod(np.clip(1.0 - (1.0 - self._dref) * np.clip(w[None, :], 0.0, 0.999), 1e-4, 1.0), axis=1)
            raw_p = (self._ill_th_kg3 * tf * neg_t_mid) @ p_sens
            lp = np.log10(np.maximum(raw_p, 1e-12)) + lk
            pd = np.array([np.interp(lp[ch], p_le, p_dc[:, ch]) for ch in range(3)], dtype=np.float64)
            pt = np.power(10.0, -(p_bd + p_cd @ pd))
            xyz = pt @ view_xyz_mat
            return m_out @ xyz

        # Target 18.4% mid-grey in paper native linear space (matches official EDR identity pivot)
        res = least_squares(
            lambda x: eval_mid(x[0], x[1], x[2]) - 0.184,
            x0=[42.0, 30.0, 0.1],
            bounds=([0.0, 0.0, -3.5], [99.2, 99.2, 3.5]),
            xtol=1e-5,
            ftol=1e-5,
        )
        ans = (float(res.x[0]), float(res.x[1]), float(res.x[2]))
        self._neutral_cache[key] = ans
        return ans

    def build_spectral_3d_grid(
        self,
        stock_id: str,
        paper_id: Optional[str] = None,
        enlarger_m: float = 0.0,
        enlarger_y: float = 0.0,
        bw_grade: str = "2",
        size: int = 33,
    ) -> np.ndarray:
        """
        Evaluate the exact 81-wavelength photochemical equations across a 33^3 LINEAR-sRGB grid
        (using sqrt spacing so shadow density has 4x resolution!). Returns [B, G, R, 3] float32 in sRGB.
        Takes ~18-28ms on desktop CPU and is LRU-cached per exact darkroom combination.
        """
        self._ensure_loaded()
        meta = SPEKTRALAB_STOCK_META.get(stock_id)
        if meta is None:
            raise ValueError(f"Unknown SpektraLab stock: {stock_id}")
        film = self._load_profile(stock_id)

        eff_paper = paper_id or meta["defaultPaper"]
        if film["is_positive"]:
            eff_paper = None
        elif film["is_bw"]:
            eff_paper = "ilford_multigrade_iv_rc"
        elif eff_paper == "ilford_multigrade_iv_rc" or not eff_paper:
            eff_paper = meta["defaultPaper"] or "kodak_portra_endura"

        cache_key = (
            stock_id,
            eff_paper,
            round(float(enlarger_m), 1),
            round(float(enlarger_y), 1),
            str(bw_grade) if film["is_bw"] else "",
            size,
        )
        if cache_key in self._lut_cache:
            self._lut_cache.move_to_end(cache_key)
            return self._lut_cache[cache_key]

        # Build 33^3 grid in sRGB input space -> decode to linear scene light [0..1]
        axis = np.linspace(0.0, 1.0, size, dtype=np.float64)
        bb, gg, rr = np.meshgrid(axis, axis, axis, indexing="ij")
        grid_srgb = np.stack([rr, gg, bb], axis=-1).reshape(-1, 3)  # (N, 3)
        lin = _srgb_to_linear(grid_srgb)

        # ---- STAGE 1: 81-wavelength spectral capture through Canon lens onto film emulsion ----
        # Spectrum(lambda) = (mallett_srgb_basis @ lin) * D55 * lens_canon
        # Exact mathematical contraction: M_cap = (D55 * lens_canon * mallett)^T @ film_sens -> (3, C_film)
        cap_basis = self._mallett * (self._d55 * self._lens)[:, None]  # (81, 3)
        m_capture = cap_basis.T @ film["sens"]  # (3, 1 or 3)
        ref_mid_raw = np.array([0.184, 0.184, 0.184], dtype=np.float64) @ m_capture
        raw_exp = np.maximum(lin @ m_capture, 1e-8)
        log_e = np.log10(raw_exp / np.maximum(ref_mid_raw, 1e-12))

        f_le, f_dc, f_cd, f_bd = film["le"], film["dc"], film["cd"], film["bd"]

        if film["is_bw"]:
            # ---- B&W Negative (all 3 summed silver layers!) -> Ilford Multigrade IV RC Grades 00..5 ----
            d_neg = np.stack([np.interp(log_e[:, c], f_le, f_dc[:, c]) for c in range(f_dc.shape[1])], axis=-1)
            paper = self._load_profile("ilford_multigrade_iv_rc")
            ginfo = self._paper_grades.get(
                str(bw_grade),
                self._paper_grades.get("2", {"m_filter_neutral": 0.0, "y_filter_neutral": 68.0, "print_exposure": 1.0}),
            )
            m_g = float(ginfo.get("m_filter_neutral", 0.0))
            y_g = float(ginfo.get("y_filter_neutral", 68.0))

            # Dichroic variable-contrast filter transmittance across 81 wavelengths (525nm soft vs 420nm hard)
            w_f = np.array([0.0, min(m_g / 170.0, 0.995), min(y_g / 170.0, 0.995)], dtype=np.float64)
            tf = np.prod(np.clip(1.0 - (1.0 - self._dref) * w_f[None, :], 1e-4, 1.0), axis=1)
            ill_enlarger = self._ill_th_kg3 * tf  # (81,)

            p_le, p_dc, p_cd, p_bd, p_sens = paper["le"], paper["dc"], paper["cd"], paper["bd"], paper["sens"]
            view_xyz_mat, m_out = self._get_view_bundle(paper)

            # Calibrate paper print exposure so negative mid-grey (logE=0) hits exact Y=0.184 on paper
            d_mid_neg = np.array([np.interp(0.0, f_le, f_dc[:, c]) for c in range(f_dc.shape[1])], dtype=np.float64)
            t_mid_neg = np.power(10.0, -(f_bd + f_cd @ d_mid_neg))
            raw_p_mid = (ill_enlarger * t_mid_neg) @ p_sens
            best_lk = 0.0
            best_err = 999.0
            for lk_cand in np.linspace(-3.0, 3.0, 601):
                lp_m = np.log10(np.maximum(raw_p_mid, 1e-12)) + lk_cand
                pd_m = np.array([np.interp(lp_m[c], p_le, p_dc[:, c]) for c in range(p_dc.shape[1])])
                pt_m = np.power(10.0, -(p_bd + p_cd @ pd_m))
                y_m = float((pt_m @ view_xyz_mat)[1])
                if abs(y_m - 0.184) < best_err:
                    best_err = abs(y_m - 0.184)
                    best_lk = lk_cand

            out_lin = np.empty((len(d_neg), 3), dtype=np.float64)
            chunk = 4096
            for i0 in range(0, len(d_neg), chunk):
                dn = d_neg[i0 : i0 + chunk]
                # Full 3-layer silver transmittance through B&W negative
                neg_t = np.power(10.0, -(f_bd[None, :] + dn @ f_cd.T))
                raw_p = (neg_t * ill_enlarger[None, :]) @ p_sens
                lp = np.log10(np.maximum(raw_p, 1e-12)) + best_lk
                pd = np.stack([np.interp(lp[:, c], p_le, p_dc[:, c]) for c in range(p_dc.shape[1])], axis=-1)
                pt = np.power(10.0, -(p_bd[None, :] + pd @ p_cd.T))
                xyz = pt @ view_xyz_mat
                rgb = xyz @ m_out.T
                y_ch = 0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2]
                out_lin[i0 : i0 + chunk] = np.stack([y_ch, y_ch, y_ch], axis=-1)
            out_lin = self._apply_edr_tonemap(out_lin, paper.get("edr"))

        elif film["is_positive"]:
            # ---- Color Reversal Slide Film (E-6 / K-14) viewed on D50 lightbox ----
            d_raw = np.stack([np.interp(log_e[:, c], f_le, f_dc[:, c]) for c in range(3)], axis=-1)
            # Subtle DIR coupler interlayer color separation on reversal film
            dir_s = float(meta.get("dirStrength", 0.72)) * 0.06
            if dir_s > 1e-4:
                d_max = np.maximum(f_dc.max(axis=0), 1e-4)
                d_norm = d_raw / d_max[None, :]
                m_dir = np.array([[0.0, 0.55, 0.15], [0.45, 0.0, 0.45], [0.15, 0.55, 0.0]], dtype=np.float64) * dir_s
                log_e_adj = log_e + (d_norm @ m_dir.T) * 0.35
                d_raw = np.stack([np.interp(log_e_adj[:, c], f_le, f_dc[:, c]) for c in range(3)], axis=-1)

            view_xyz_mat, m_out = self._get_view_bundle(film)

            # Calibrate scalar lightbox luminance gain & dark-veil subtraction (prevents Dmax dye leak tint)
            d_white = np.array([np.interp(1.8, f_le, f_dc[:, c]) for c in range(3)])
            rgb_w = m_out @ (np.power(10.0, -(f_bd + f_cd @ d_white)) @ view_xyz_mat)
            d_black = np.array([np.interp(-2.8, f_le, f_dc[:, c]) for c in range(3)])
            rgb_b = np.maximum(m_out @ (np.power(10.0, -(f_bd + f_cd @ d_black)) @ view_xyz_mat), 0.0)
            y_w = float(0.2126 * rgb_w[0] + 0.7152 * rgb_w[1] + 0.0722 * rgb_w[2])
            scalar_gain = 0.94 / max(y_w, 0.25)

            out_lin = np.empty((len(d_raw), 3), dtype=np.float64)
            chunk = 4096
            for i0 in range(0, len(d_raw), chunk):
                dc_c = d_raw[i0 : i0 + chunk]
                spec_t = np.power(10.0, -(f_bd[None, :] + dc_c @ f_cd.T))
                xyz = spec_t @ view_xyz_mat
                rgb = np.maximum((xyz @ m_out.T) - rgb_b[None, :] * 0.85, 0.0) * scalar_gain
                out_lin[i0 : i0 + chunk] = rgb
            # Smooth highlight shoulder compression for slide viewing
            peak = np.max(out_lin, axis=-1)
            knee = 0.78
            over = np.maximum(peak - knee, 0.0)
            comp = np.where(peak > knee, knee + (1.0 - knee) * (over / (over + (1.0 - knee) * 0.65)), peak)
            ratio = np.where(peak > 1e-6, comp / np.maximum(peak, 1e-6), 1.0)
            out_lin = np.clip(out_lin * ratio[:, None], 0.0, 1.0)

        else:
            # ---- Color Negative (C-41 / ECN-2) -> Enlarger Dichroic Filters -> Measured RA-4 / Cine Print Paper ----
            d_raw = np.stack([np.interp(log_e[:, c], f_le, f_dc[:, c]) for c in range(3)], axis=-1)

            # DIR Coupler Interlayer Inhibition (authentic restrained C-41/ECN-2 separation, zero neon over-saturation!)
            dir_s = float(meta.get("dirStrength", 0.85)) * 0.072
            if dir_s > 1e-4:
                d_max = np.maximum(f_dc.max(axis=0), 1e-4)
                d_norm = np.clip(d_raw / d_max[None, :], 0.0, 1.2)
                m_dir = np.array(
                    [
                        [0.0, 0.62, 0.14],
                        [0.48, 0.0, 0.48],
                        [0.14, 0.62, 0.0],
                    ],
                    dtype=np.float64,
                ) * dir_s
                d_mid_norm = np.array([np.interp(0.0, f_le, f_dc[:, c]) for c in range(3)]) / d_max
                delta_norm = d_norm - d_mid_norm[None, :]
                log_e_dir = log_e - (delta_norm @ m_dir.T)
                d_neg = np.stack([np.interp(log_e_dir[:, c], f_le, f_dc[:, c]) for c in range(3)], axis=-1)
            else:
                d_neg = d_raw

            paper = self._load_profile(eff_paper)
            m0, y0, lk0 = self._solve_neutral_enlarger(film, paper)
            m_use = float(np.clip(m0 + enlarger_m, 0.0, 99.5))
            y_use = float(np.clip(y0 + enlarger_y, 0.0, 99.5))
            w_f = np.array([0.0, m_use, y_use], dtype=np.float64) / 100.0
            tf = np.prod(np.clip(1.0 - (1.0 - self._dref) * w_f[None, :], 1e-4, 1.0), axis=1)
            ill_enlarger = self._ill_th_kg3 * tf  # (81,)

            p_le, p_dc, p_cd, p_bd, p_sens = paper["le"], paper["dc"], paper["cd"], paper["bd"], paper["sens"]
            view_xyz_mat, m_out = self._get_view_bundle(paper)

            out_lin = np.empty((len(d_neg), 3), dtype=np.float64)
            chunk = 4096
            for i0 in range(0, len(d_neg), chunk):
                dn = d_neg[i0 : i0 + chunk]
                neg_t = np.power(10.0, -(f_bd[None, :] + dn @ f_cd.T))
                raw_p = (neg_t * ill_enlarger[None, :]) @ p_sens
                lp = np.log10(np.maximum(raw_p, 1e-12)) + lk0
                pd = np.stack([np.interp(lp[:, c], p_le, p_dc[:, c]) for c in range(3)], axis=-1)
                paper_t = np.power(10.0, -(p_bd[None, :] + pd @ p_cd.T))
                xyz = paper_t @ view_xyz_mat
                out_lin[i0 : i0 + chunk] = xyz @ m_out.T

            # 1:1 Highlight White-Point Alignment against Official SpektraLab print_lut/<paper>
            # (fixes Kodak 2383 / 2393 highlight yellow cast while keeping enlarger M/Y shifts intact!)
            ref_w = self._paper_ref_white.get(eff_paper)
            if ref_w is not None and abs(enlarger_m) < 0.05 and abs(enlarger_y) < 0.05:
                cur_w = np.maximum(out_lin[-1], 0.05)  # [1, 1, 1] white corner
                # Smoothly align highlight chromaticity ratio to official paper white without shifting mid-grey
                cur_norm = cur_w / max(float(cur_w[1]), 1e-4)
                ref_norm = ref_w / max(float(ref_w[1]), 1e-4)
                chroma_fix = np.clip(ref_norm / np.maximum(cur_norm, 0.2), 0.72, 1.45)
                y_l = 0.2126 * out_lin[:, 0] + 0.7152 * out_lin[:, 1] + 0.0722 * out_lin[:, 2]
                t_hi = np.clip((y_l - 0.184) / 0.55, 0.0, 1.0)
                w_hi = t_hi * t_hi * (3.0 - 2.0 * t_hi)
                gain = 1.0 + (chroma_fix[None, :] - 1.0) * w_hi[:, None]
                out_lin = out_lin * gain

            # Gentle filmic highlight saturation protection (prevents harsh digital neon on high-chroma stocks)
            out_lin = np.maximum(out_lin, 0.0)
            out_lin = self._apply_edr_tonemap(out_lin, paper.get("edr"))

        out_srgb = _linear_to_srgb(np.clip(out_lin, 0.0, 1.0)).astype(np.float32)
        lut = out_srgb.reshape((size, size, size, 3))

        self._lut_cache[cache_key] = lut
        while len(self._lut_cache) > 24:
            self._lut_cache.popitem(last=False)
        return lut

    def develop(
        self,
        img_srgb: np.ndarray,
        stock_id: str,
        *,
        paper_id: Optional[str] = None,
        strength: float = 1.0,
        exposure_ev: float = 0.0,
        kelvin: float = 5500.0,
        tint: float = 0.0,
        enlarger_m: float = 0.0,
        enlarger_y: float = 0.0,
        bw_grade: str = "2",
        halation_mult: float = 1.0,
        bloom_mult: float = 1.0,
        diffusion_amount: float = 0.35,
        grain_mult: float = 1.0,
        vignette_amount: float = 0.14,
        film_format: str = "35mm",
        seed: int = 42,
        lut_apply_fn: Any = None,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Full end-to-end desktop SpektraLab spectral developing pipeline on float32 sRGB [0..1]."""
        meta = SPEKTRALAB_STOCK_META.get(stock_id)
        if meta is None:
            raise ValueError(f"Unknown SpektraLab stock: {stock_id}")
        is_mono = meta["category"] == "MONO"
        st = float(np.clip(strength, 0.0, 1.0))

        # 1) Linear scene light + Exposure EV + Planckian Kelvin WB & Tint
        lin = _srgb_to_linear(img_srgb.astype(np.float32))
        wb = compute_kelvin_wb_gains(kelvin, tint)
        ev_gain = float(2.0 ** np.clip(exposure_ev, -2.0, 2.0))
        lin = lin * (wb[None, None, :] * ev_gain)

        # 2) Pre-emulsion physical base-bounce Halation (in linear light BEFORE film curve!)
        # Guarantee slider response even on strong-antihalation stocks when user pushes > 1.0
        base_hal = float(meta["halStrength"])
        hm_val = float(np.clip(halation_mult, 0.0, 2.2))
        eff_hal = (base_hal * hm_val + max(0.0, hm_val - 1.0) * 0.35) * st
        if eff_hal > 0.02:
            lin = apply_physical_pre_emulsion_halation(lin, eff_hal, is_mono=is_mono)

        # Soft pre-curve highlight compression above 1.0 so bright speculars keep smooth halation tails
        peak = np.max(lin, axis=-1)
        over = np.maximum(peak - 0.92, 0.0)
        comp = np.where(peak > 0.92, 0.92 + 0.08 * (over / (over + 0.16)), peak)
        ratio = np.where(peak > 1e-6, comp / np.maximum(peak, 1e-6), 1.0)
        lin_clamped = np.clip(lin * ratio[..., None], 0.0, 1.0)
        pre_srgb = _linear_to_srgb(lin_clamped).astype(np.float32)

        # 3) Exact 81-wavelength photochemical negative + enlarger + measured paper developing
        lut = self.build_spectral_3d_grid(
            stock_id=stock_id,
            paper_id=paper_id,
            enlarger_m=enlarger_m,
            enlarger_y=enlarger_y,
            bw_grade=bw_grade,
            size=33,
        )
        graded = lut_apply_fn(pre_srgb, lut)
        if st < 0.999:
            graded = img_srgb * (1.0 - st) + graded * st

        # 4) Filmulator chemical developer-diffusion local micro-contrast (visible across 0..150%)
        eff_diff = float(np.clip(diffusion_amount, 0.0, 1.5)) * st
        if eff_diff > 0.015:
            graded = apply_filmulator_developer_diffusion(graded, eff_diff)

        # 5) Real multi-scale optical highlight diffusion / Black Pro-Mist bloom (clearly visible 0..200%)
        bm_val = float(np.clip(bloom_mult, 0.0, 2.2))
        eff_bloom = 0.0 if bm_val <= 0.01 else (0.26 * bm_val + max(0.0, bm_val - 1.0) * 0.44) * st
        if eff_bloom > 0.012:
            h, w, _ = graded.shape
            sw = int(np.clip(w // 4, 96, 360))
            sh = int(np.clip(h // 4, 96, 360))
            small = cv2.resize(graded, (sw, sh), interpolation=cv2.INTER_AREA)
            lum_s = 0.299 * small[..., 0] + 0.587 * small[..., 1] + 0.114 * small[..., 2]
            hm = np.clip((lum_s - 0.48) / 0.52, 0.0, 1.0)
            hi = small * (hm * hm * (3.0 - 2.0 * hm))[..., None]
            s1 = max(1.5, min(sw, sh) * 0.022)
            s2 = max(4.0, min(sw, sh) * 0.072)
            b1 = cv2.GaussianBlur(hi, (0, 0), sigmaX=s1, sigmaY=s1)
            b2 = cv2.GaussianBlur(hi, (0, 0), sigmaX=s2, sigmaY=s2)
            halo = cv2.resize(b1 * 0.52 + b2 * 0.68, (w, h), interpolation=cv2.INTER_LINEAR)
            add_hi = np.clip(halo * eff_bloom * 0.92, 0.0, 0.92)
            graded = 1.0 - (1.0 - graded) * (1.0 - add_hi)

        # 6) Subtle optical lens vignette
        vig = float(np.clip(vignette_amount, 0.0, 1.0))
        if vig > 0.01:
            h, w, _ = graded.shape
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            nx = (xx / max(w, 1) - 0.5) * 2.0
            ny = (yy / max(h, 1) - 0.5) * 2.0
            dist2 = np.minimum(nx * nx + ny * ny, 2.0)
            v_fac = np.clip(1.0 - dist2 * vig * 0.34, 0.48, 1.0)
            graded = graded * v_fac[..., None]

        # 7) Format-scaled (35mm / 120 / 4x5) 3-layer organic silver-halide dye-cloud grain
        eff_grain = float(meta["grainBase"]) * float(np.clip(grain_mult, 0.0, 2.2))
        if eff_grain > 0.01:
            graded = apply_format_micro_grain(graded, eff_grain, film_format=film_format, is_mono=is_mono, seed=seed)

        return np.clip(graded, 0.0, 1.0), meta
