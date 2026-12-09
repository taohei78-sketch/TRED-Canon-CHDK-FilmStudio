"""
TRED Desktop Pro Darkroom Engine (v3.0 — 3 Physical Engines · 79 Real Film Stocks)
===================================================================================
Unifies three desktop-grade full-float photochemical & color-science engines:
1. SpektraLab / spektrafilm (25 datasheet-measured 81-wavelength stocks x 9 real
   RA-4 / Cine Print / Variable-Contrast B&W papers + enlarger Y/M filters + Grades 00..5)
2. Spectral Film LUT & TRED Masters (17 MIT JanLohse/spectral_film_lut 16-bit 33^3
   spectral stocks + 5 TRED curated masters = 22 studio 3D LUTs)
3. OpenDRT + darktable + Filmulator + ART/RawTherapee (32 classic camera, Fujifilm sim,
   clear-airy & cinema-mood looks x 6 optical finishes)

Plus desktop-only physical enhancements across ALL 79 stocks:
- Full linear-light Kelvin White Balance (2500K..8500K) + G/M Tint
- Pre-emulsion physical base-bounce Halation (multi-scale PSF before film curve)
- Filmulator chemical developer-exhaustion local micro-contrast
- Format-scaled (35mm / 120 / 4x5) 3-layer silver-halide dye-cloud grain
- Optional 90s quartz EXIF date stamp
- Read-only SD DCIM/ scanner + automatic CHDK/DATA/TREDROLL.LOG camera-roll matching
- Strict safety guard: NEVER modifies original photos or writes into any DCIM/ directory
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import struct
import time
from collections import OrderedDict
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .film_frames import (
    DATE_STAMP_STYLES_META,
    FRAME_STYLES_META,
    apply_frame_and_date,
    extract_photo_exif_info,
)
from .opendrt_engine import OpenDrtEngine
from .spektralab_engine import (
    SpektraLabEngine,
    _linear_to_srgb,
    _srgb_to_linear,
    apply_filmulator_developer_diffusion,
    apply_format_micro_grain,
    apply_physical_pre_emulsion_halation,
    compute_kelvin_wb_gains,
)


SUPPORTED_IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
_IMG_NUM_RE = re.compile(r"(\d{4,6})(?=\.[^.]+$)")

# Maps the 12 in-camera CHDK rolls directly to their genuine 81-wavelength SpektraLab physical twins!
CAMERA_ROLL_TO_DARKROOM: Dict[str, str] = {
    "provia100f": "spk:fujifilm_provia_100f",
    "portra400": "spk:kodak_portra_400",
    "kodakgold": "spk:kodak_gold_200",
    "superia400": "spk:fujifilm_xtra_400",
    "colorplus": "spk:fujifilm_c200",
    "astia100f": "spk:fujifilm_pro_400h",
    "velvia50": "spk:fujifilm_velvia_100",
    "kodachrome": "spk:kodak_kodachrome_64",
    "trix400": "spk:kodak_tri_x_400",
    "hp5plus": "spk:ilford_hp5_plus_400",
    "cine800t": "spk:cinestill_800t",
    "sepia70": "sfl_eastman_5250_5381",
}


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def load_tlut_binary(path: str) -> np.ndarray:
    """Load TRED TLUT v1 binary (.lut3d) -> [B, G, R, 3] float32 in [0, 1]."""
    with open(path, "rb") as f:
        raw = f.read()
    if len(raw) < 8:
        raise ValueError(f"Invalid TLUT file (too short): {path}")
    magic, ver, size, fmt, _reserved = struct.unpack("<4sBBBB", raw[:8])
    if magic != b"TLUT" or ver != 1 or size < 2 or size > 65:
        raise ValueError(f"Unsupported TLUT header: magic={magic!r} ver={ver} size={size}")
    expected = size * size * size * 3
    if fmt == 1:
        arr = np.frombuffer(raw[8:], dtype="<u2", count=expected).astype(np.float32) / 65535.0
    else:
        arr = np.frombuffer(raw[8:], dtype=np.uint8, count=expected).astype(np.float32) / 255.0
    return arr.reshape((size, size, size, 3))


def load_cube_file(path: str) -> np.ndarray:
    """Load standard Adobe .cube 3D LUT -> [B, G, R, 3] float32 in [0, 1]."""
    size = 0
    rows: List[Tuple[float, float, float]] = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.upper().startswith("LUT_3D_SIZE"):
                size = int(s.split()[-1])
                continue
            if s[0].isalpha():
                continue
            parts = s.split()
            if len(parts) >= 3:
                rows.append((float(parts[0]), float(parts[1]), float(parts[2])))
    if size < 2 or len(rows) != size * size * size:
        raise ValueError(f"Invalid .cube LUT: size={size}, entries={len(rows)}")
    return np.array(rows, dtype=np.float32).reshape((size, size, size, 3))


def apply_lut_tetrahedral(img_float: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Vectorized 6-simplex Sakamoto Tetrahedral 3D LUT interpolation."""
    size = lut.shape[0]
    last = size - 1
    h, w, _ = img_float.shape
    flat = np.clip(img_float.reshape(-1, 3), 0.0, 1.0) * last

    r0 = np.floor(flat[:, 0]).astype(np.int32)
    g0 = np.floor(flat[:, 1]).astype(np.int32)
    b0 = np.floor(flat[:, 2]).astype(np.int32)
    np.clip(r0, 0, last, out=r0)
    np.clip(g0, 0, last, out=g0)
    np.clip(b0, 0, last, out=b0)
    r1 = np.minimum(r0 + 1, last)
    g1 = np.minimum(g0 + 1, last)
    b1 = np.minimum(b0 + 1, last)

    dr = (flat[:, 0] - r0)[:, None]
    dg = (flat[:, 1] - g0)[:, None]
    db = (flat[:, 2] - b0)[:, None]

    c000 = lut[b0, g0, r0]
    c111 = lut[b1, g1, r1]
    out = np.empty_like(c000)

    dr1, dg1, db1 = dr[:, 0], dg[:, 0], db[:, 0]
    m1 = (dr1 >= dg1) & (dg1 >= db1)
    m2 = (dr1 >= dg1) & (~m1) & (dr1 >= db1)
    m3 = (dr1 >= dg1) & (~m1) & (~m2)
    m4 = (dr1 < dg1) & (db1 > dg1)
    m5 = (dr1 < dg1) & (~m4) & (db1 > dr1)
    m6 = (dr1 < dg1) & (~m4) & (~m5)

    if np.any(m1):
        c100, c110 = lut[b0[m1], g0[m1], r1[m1]], lut[b0[m1], g1[m1], r1[m1]]
        out[m1] = c000[m1] + dr[m1] * (c100 - c000[m1]) + dg[m1] * (c110 - c100) + db[m1] * (c111[m1] - c110)
    if np.any(m2):
        c100, c101 = lut[b0[m2], g0[m2], r1[m2]], lut[b1[m2], g0[m2], r1[m2]]
        out[m2] = c000[m2] + dr[m2] * (c100 - c000[m2]) + db[m2] * (c101 - c100) + dg[m2] * (c111[m2] - c101)
    if np.any(m3):
        c001, c101 = lut[b1[m3], g0[m3], r0[m3]], lut[b1[m3], g0[m3], r1[m3]]
        out[m3] = c000[m3] + db[m3] * (c001 - c000[m3]) + dr[m3] * (c101 - c001) + dg[m3] * (c111[m3] - c101)
    if np.any(m4):
        c001, c011 = lut[b1[m4], g0[m4], r0[m4]], lut[b1[m4], g1[m4], r0[m4]]
        out[m4] = c000[m4] + db[m4] * (c001 - c000[m4]) + dg[m4] * (c011 - c001) + dr[m4] * (c111[m4] - c011)
    if np.any(m5):
        c010, c011 = lut[b0[m5], g1[m5], r0[m5]], lut[b1[m5], g1[m5], r0[m5]]
        out[m5] = c000[m5] + dg[m5] * (c010 - c000[m5]) + db[m5] * (c011 - c010) + dr[m5] * (c111[m5] - c011)
    if np.any(m6):
        c010, c110 = lut[b0[m6], g1[m6], r0[m6]], lut[b0[m6], g1[m6], r1[m6]]
        out[m6] = c000[m6] + dg[m6] * (c010 - c000[m6]) + dr[m6] * (c110 - c010) + db[m6] * (c111[m6] - c110)

    return np.clip(out.reshape((h, w, 3)), 0.0, 1.0)


def apply_lut_trilinear_fast(img_float: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """Ultra-fast flat-stride vectorized trilinear 3D LUT lookup for 30+ FPS interactive drag preview."""
    size = lut.shape[0]
    last = size - 1
    h, w, _ = img_float.shape
    flat = np.clip(img_float.reshape(-1, 3), 0.0, 1.0) * last

    r0 = flat[:, 0].astype(np.int32)
    g0 = flat[:, 1].astype(np.int32)
    b0 = flat[:, 2].astype(np.int32)
    np.clip(r0, 0, last, out=r0)
    np.clip(g0, 0, last, out=g0)
    np.clip(b0, 0, last, out=b0)
    r1 = np.minimum(r0 + 1, last)
    g1 = np.minimum(g0 + 1, last)
    b1 = np.minimum(b0 + 1, last)

    dr = (flat[:, 0] - r0)[:, None]
    dg = (flat[:, 1] - g0)[:, None]
    db = (flat[:, 2] - b0)[:, None]

    s2 = size * size
    lf = lut.reshape(-1, 3)
    b0s, b1s = b0 * s2, b1 * s2
    g0s, g1s = g0 * size, g1 * size

    c00 = lf[b0s + g0s + r0] * (1.0 - dr) + lf[b0s + g0s + r1] * dr
    c10 = lf[b0s + g1s + r0] * (1.0 - dr) + lf[b0s + g1s + r1] * dr
    c01 = lf[b1s + g0s + r0] * (1.0 - dr) + lf[b1s + g0s + r1] * dr
    c11 = lf[b1s + g1s + r0] * (1.0 - dr) + lf[b1s + g1s + r1] * dr

    c0 = c00 * (1.0 - dg) + c10 * dg
    c1 = c01 * (1.0 - dg) + c11 * dg
    out = c0 * (1.0 - db) + c1 * db
    return np.clip(out.reshape((h, w, 3)), 0.0, 1.0)


def _clean_plate_stock_label(meta: Dict[str, Any]) -> str:
    """Return crisp authentic factory film stock name for EXIF nameplate & rebate edge codes."""
    sid = str(meta.get("stockId", "") or "")
    if sid:
        return sid.replace("_", " ").replace("xtra", "X-TRA").replace("tri x", "TRI-X").replace("hp5", "HP5").replace("fp4", "FP4").upper()
    lid = str(meta.get("id", "") or "")
    if lid.startswith("sfl_"):
        return lid[4:].replace("_", " ").upper()
    raw_name = str(meta.get("name", "") or "35MM FILM")
    return raw_name.split("·")[0].strip()


def apply_tred_spatial_optics(
    img_float: np.ndarray,
    optics: Dict[str, Any],
    *,
    bloom_mult: float = 1.0,
    grain_mult: float = 1.0,
    vignette_mult: float = 1.0,
    clarity_mult: float = 1.0,
    diffusion_amount: float = 0.25,
    film_format: str = "35mm",
    seed: int = 42,
) -> np.ndarray:
    """Spatial optics for Spectral LUT & TRED Master stocks (Clarity + Bloom + Diffusion + Vignette + Format Grain)."""
    out = img_float.astype(np.float32, copy=True)
    h, w, _ = out.shape

    clarity = max(0.0, float(optics.get("clarity", 0.0)) * clarity_mult)
    bm_val = float(np.clip(bloom_mult, 0.0, 2.2))
    base_bloom = max(0.10, float(optics.get("bloomAmount", 0.12)))
    bloom = 0.0 if bm_val <= 0.01 else max(0.0, base_bloom * bm_val + max(0.0, bm_val - 1.0) * 0.24)
    bloom_rgb = np.array(
        [
            float(optics.get("bloomR", 1.0)),
            float(optics.get("bloomG", 0.98)),
            float(optics.get("bloomB", 0.96)),
        ],
        dtype=np.float32,
    )
    vm_val = float(np.clip(vignette_mult, 0.0, 2.2))
    base_vig = max(0.10, float(optics.get("vignette", 0.10)))
    vignette = 0.0 if vm_val <= 0.01 else min(0.90, base_vig * vm_val + max(0.0, vm_val - 1.0) * 0.22)
    gm_val = float(np.clip(grain_mult, 0.0, 2.2))
    grain_scale = 0.0 if gm_val <= 0.01 else max(0.18, float(optics.get("defaultGrainScale", 0.28))) * gm_val
    is_mono = bool(optics.get("isMono", False))

    if clarity > 0.015 or bloom > 0.012:
        sw = int(np.clip(w // 10, 48, 280))
        sh = int(np.clip(h // 10, 48, 280))
        small = cv2.resize(out, (sw, sh), interpolation=cv2.INTER_AREA)

        if clarity > 0.015:
            blur_s = cv2.blur(small, (7, 7))
            blur_full = cv2.resize(blur_s, (w, h), interpolation=cv2.INTER_LINEAR)
            lum = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
            mid_w = np.clip(4.0 * lum * (1.0 - lum), 0.15, 1.0) * clarity * 0.55
            out = np.clip(out + (out - blur_full) * mid_w[..., None], 0.0, 1.0)

        if bloom > 0.012:
            sw2 = int(np.clip(w // 4, 96, 360))
            sh2 = int(np.clip(h // 4, 96, 360))
            sm2 = cv2.resize(out, (sw2, sh2), interpolation=cv2.INTER_AREA)
            lum_s = 0.299 * sm2[..., 0] + 0.587 * sm2[..., 1] + 0.114 * sm2[..., 2]
            hm = np.clip((lum_s - 0.48) / 0.52, 0.0, 1.0)
            hi = sm2 * (hm * hm * (3.0 - 2.0 * hm))[..., None]
            s1 = max(1.5, min(sw2, sh2) * 0.022)
            s2 = max(4.0, min(sw2, sh2) * 0.072)
            b1 = cv2.GaussianBlur(hi, (0, 0), sigmaX=s1, sigmaY=s1)
            b2 = cv2.GaussianBlur(hi, (0, 0), sigmaX=s2, sigmaY=s2)
            hi_full = cv2.resize(b1 * 0.52 + b2 * 0.68, (w, h), interpolation=cv2.INTER_LINEAR)
            add_hi = np.clip(hi_full * (bloom * 1.15) * bloom_rgb, 0.0, 0.92)
            out = 1.0 - (1.0 - out) * (1.0 - add_hi)

    if diffusion_amount > 0.015:
        out = apply_filmulator_developer_diffusion(out, float(diffusion_amount) * 0.85)

    if vignette > 0.01:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx / max(w, 1) - 0.5) * 2.0
        ny = (yy / max(h, 1) - 0.5) * 2.0
        dist2 = np.minimum(nx * nx + ny * ny, 2.0)
        v_factor = np.clip(1.0 - dist2 * vignette * 0.34, 0.48, 1.0)
        out *= v_factor[..., None]

    if grain_scale > 0.01:
        out = apply_format_micro_grain(out, grain_scale, film_format=film_format, is_mono=is_mono, seed=seed)

    return np.clip(out, 0.0, 1.0)


def apply_unified_darkroom_finish(
    img: np.ndarray,
    *,
    dream_glow: float = 0.0,
    glow_amount: float = 0.0,
    contrast: float = 0.0,
    highlights: float = 0.0,
    shadows: float = 0.0,
    saturation: float = 0.0,
    fade: float = 0.0,
    clarity: float = 0.0,
    is_mono: bool = False,
) -> np.ndarray:
    """
    Unified post-developing optical & tone finisher across ALL 3 engines:
    - Dream Glow (Orton dreamy soft-focus veil + creamy multi-scale highlight diffusion, matching
      real White-Mist / Pro-Mist photography without clipping shadows)
    - Luminous Glow (high-threshold radiant specular luminescence for sunlight, glass, blossoms, water)
    - Contrast, Highlights, Shadows, Perceptual Saturation, Clarity/Soft-Focus, Matte Fade
    """
    out = img.astype(np.float32, copy=True)
    h, w, _ = out.shape

    # 1) Highlights & Shadows recovery / lift
    hi_adj = float(np.clip(highlights, -1.0, 1.0))
    sh_adj = float(np.clip(shadows, -1.0, 1.0))
    if abs(hi_adj) > 0.005 or abs(sh_adj) > 0.005:
        lum = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
        if abs(sh_adj) > 0.005:
            sh_w = (1.0 - lum) ** 2.2
            out = out + (sh_adj * 0.28 * sh_w)[..., None] * (0.35 + 0.65 * (1.0 - out))
        if abs(hi_adj) > 0.005:
            hi_w = lum ** 2.0
            out = out + (hi_adj * 0.26 * hi_w)[..., None]
        out = np.clip(out, 0.0, 1.0)

    # 2) Filmic Midtone Contrast
    con_adj = float(np.clip(contrast, -1.0, 1.0))
    if abs(con_adj) > 0.005:
        factor = 1.0 + con_adj * 0.52
        out = np.clip((out - 0.5) * factor + 0.5, 0.0, 1.0)

    # 3) Perceptual Saturation (vibrance-protected so skin tones stay natural)
    sat_adj = float(np.clip(saturation, -1.0, 1.0))
    if not is_mono and abs(sat_adj) > 0.005:
        lum = (0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2])[..., None]
        cmax = np.max(out, axis=-1, keepdims=True)
        cmin = np.min(out, axis=-1, keepdims=True)
        cur_sat = cmax - cmin
        # Gentle protection on already-high-chroma pixels when boosting
        scale = 1.0 + sat_adj * (0.72 * (1.0 - 0.35 * cur_sat) if sat_adj > 0 else 0.95)
        out = np.clip(lum + (out - lum) * scale, 0.0, 1.0)

    # 4) Clarity / Vintage Soft-Focus (-1.0 = dreamy soft lens, +1.0 = crisp micro-contrast)
    cl_adj = float(np.clip(clarity, -1.0, 1.0))
    if abs(cl_adj) > 0.005:
        sw = int(np.clip(w // 3, 96, 420))
        sh = int(np.clip(h // 3, 96, 420))
        sm = cv2.resize(out, (sw, sh), interpolation=cv2.INTER_AREA)
        sig = max(1.8, min(sw, sh) * 0.025)
        blur_full = cv2.resize(cv2.GaussianBlur(sm, (0, 0), sigmaX=sig, sigmaY=sig), (w, h), interpolation=cv2.INTER_LINEAR)
        lum = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
        mid_w = np.clip(4.0 * lum * (1.0 - lum), 0.22, 1.0)
        if cl_adj > 0:
            out = np.clip(out + (out - blur_full) * (cl_adj * 0.58 * mid_w)[..., None], 0.0, 1.0)
        else:
            soft_w = (-cl_adj) * 0.58
            out = np.clip(out * (1.0 - soft_w) + blur_full * soft_w, 0.0, 1.0)

    # 5) DREAMY SOFT-FOCUS GLOW (Orton + White-Mist Creamy Haze, 0..2.0)
    dg = float(np.clip(dream_glow, 0.0, 2.0))
    if dg > 0.01:
        sw = int(np.clip(w // 3, 110, 440))
        sh = int(np.clip(h // 3, 110, 440))
        sm = cv2.resize(out, (sw, sh), interpolation=cv2.INTER_AREA)
        # Dual-scale creamy Orton blur: tight silky soft-focus + wide dreamy mist halo
        s_tight = max(1.8, min(sw, sh) * 0.022)
        s_wide = max(4.5, min(sw, sh) * 0.068)
        b_tight = cv2.GaussianBlur(sm, (0, 0), sigmaX=s_tight, sigmaY=s_tight)
        b_wide = cv2.GaussianBlur(sm, (0, 0), sigmaX=s_wide, sigmaY=s_wide)

        # Highlight-biased creamy glow layer (lifts bright plates, windows, foliage light, water ripples)
        lum_sm = 0.299 * sm[..., 0] + 0.587 * sm[..., 1] + 0.114 * sm[..., 2]
        hi_mask = _smoothstep(0.36, 0.92, lum_sm)
        hi_src = sm * (hi_mask ** 1.15)[..., None]
        hi_bloom = (
            cv2.GaussianBlur(hi_src, (0, 0), sigmaX=s_tight * 1.1, sigmaY=s_tight * 1.1) * 0.50
            + cv2.GaussianBlur(hi_src, (0, 0), sigmaX=s_wide * 1.2, sigmaY=s_wide * 1.2) * 0.72
        )

        # Warm-creamy optical tint (very subtle, preserves whites while avoiding clinical cold haze)
        cream_tint = np.array([1.02, 1.005, 0.985], dtype=np.float32) if not is_mono else np.array([1.0, 1.0, 1.0], dtype=np.float32)
        veil_full = cv2.resize(b_tight * 0.58 + b_wide * 0.42, (w, h), interpolation=cv2.INTER_LINEAR)
        bloom_full = cv2.resize(hi_bloom, (w, h), interpolation=cv2.INTER_LINEAR) * cream_tint

        # Orton dreamy softness blend (preserves dark anchor while wrapping bright areas in silky haze)
        soft_amt = min(0.56, dg * 0.30)
        screen_amt = min(0.88, dg * 0.46)
        lum_full = (0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2])[..., None]
        # Slightly softer across mid-highlights, preserving crisp dark shadows
        veil_w = soft_amt * (0.45 + 0.55 * _smoothstep(0.15, 0.85, lum_full))
        softened = out * (1.0 - veil_w) + veil_full * veil_w
        # Screen-blend dreamy highlight halo over softened base
        add_bloom = np.clip(bloom_full * screen_amt, 0.0, 0.92)
        out = 1.0 - (1.0 - softened) * (1.0 - add_bloom)
        out = np.clip(out, 0.0, 1.0)

    # 6) LUMINOUS SPECULAR GLOW (0..2.0 — bright light sources, water sparkles, glass rims radiate light!)
    gl = float(np.clip(glow_amount, 0.0, 2.0))
    if gl > 0.01:
        sw = int(np.clip(w // 3, 110, 440))
        sh = int(np.clip(h // 3, 110, 440))
        sm = cv2.resize(out, (sw, sh), interpolation=cv2.INTER_AREA)
        lin_sm = _srgb_to_linear(sm)
        lum_lin = 0.2126 * lin_sm[..., 0] + 0.7152 * lin_sm[..., 1] + 0.0722 * lin_sm[..., 2]
        # High-energy specular mask
        spec_w = _smoothstep(0.24, 0.92, lum_lin) ** 1.55
        spec = lin_sm * spec_w[..., None]
        sg1 = max(1.4, min(sw, sh) * 0.016)
        sg2 = max(4.2, min(sw, sh) * 0.058)
        g_core = cv2.GaussianBlur(spec, (0, 0), sigmaX=sg1, sigmaY=sg1)
        g_aura = cv2.GaussianBlur(spec, (0, 0), sigmaX=sg2, sigmaY=sg2)
        glow_lin = cv2.resize(g_core * 0.72 + g_aura * 0.95, (w, h), interpolation=cv2.INTER_LINEAR)
        base_lin = _srgb_to_linear(out)
        # Soft shoulder-protected additive linear luminescence
        combined_lin = base_lin + glow_lin * (gl * 0.88)
        # Smooth rolloff above 0.92 so bright glows turn creamy luminous instead of harsh clipped flat white
        peak = np.max(combined_lin, axis=-1, keepdims=True)
        over = np.maximum(peak - 0.90, 0.0)
        comp = np.where(peak > 0.90, 0.90 + 0.10 * (over / (over + 0.22)), peak)
        ratio = np.where(peak > 1e-6, comp / np.maximum(peak, 1e-6), 1.0)
        out = _linear_to_srgb(np.clip(combined_lin * ratio, 0.0, 1.0)).astype(np.float32)

    # 7) Matte Darkroom Print Fade (0..1.0)
    fd = float(np.clip(fade, 0.0, 1.0))
    if fd > 0.005:
        out = np.clip(out * (1.0 - 0.18 * fd) + 0.13 * fd, 0.0, 1.0)

    return np.clip(out, 0.0, 1.0)


def _extract_upright_exif_bytes(filepath: str) -> Optional[bytes]:
    """Read original JPEG EXIF and normalize Orientation=1 so exported upright photos keep full EXIF."""
    try:
        with Image.open(filepath) as im:
            ex = im.getexif()
            if not ex:
                return None
            ex[274] = 1  # Orientation = Normal (pixels already transposed upright)
            ex[305] = "TRED Darkroom"  # Software tag
            raw = ex.tobytes()
            return raw if raw else None
    except Exception:
        return None


def apply_vintage_date_stamp(pil_img: Image.Image, date_text: str) -> Image.Image:
    """Burn a classic glowing 90s quartz-date orange-red timestamp into bottom-right corner."""
    if not date_text:
        return pil_img
    w, h = pil_img.size
    font_size = max(16, int(min(w, h) * 0.038))
    font = None
    for cand in (
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\courbd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ):
        if os.path.isfile(cand):
            try:
                font = ImageFont.truetype(cand, font_size)
                break
            except OSError:
                pass
    if font is None:
        font = ImageFont.load_default()

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    bbox = draw.textbbox((0, 0), date_text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    margin_x = int(w * 0.042)
    margin_y = int(h * 0.042)
    tx = max(8, w - tw - margin_x)
    ty = max(8, h - th - margin_y)

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.text((tx, ty), date_text, font=font, fill=(255, 76, 18, 210))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(1.8, font_size * 0.14)))

    draw.text((tx, ty), date_text, font=font, fill=(255, 168, 72, 232))

    base = pil_img.convert("RGBA")
    out = Image.alpha_composite(base, glow)
    out = Image.alpha_composite(out, overlay)
    return out.convert("RGB")


def _extract_exif_date(filepath: str) -> str:
    """Return classic quartz date string like `'26 12 08` from EXIF DateTimeOriginal or mtime."""
    try:
        with Image.open(filepath) as im:
            exif = im.getexif()
            if exif:
                for tag_id in (36867, 36868, 306):
                    val = exif.get(tag_id)
                    if isinstance(val, str) and len(val) >= 10:
                        parts = val[:10].replace("-", ":").split(":")
                        if len(parts) == 3 and len(parts[0]) == 4:
                            return f"'{parts[0][2:]} {parts[1]} {parts[2]}"
    except Exception:
        pass
    try:
        dt = datetime.fromtimestamp(os.path.getmtime(filepath))
        return f"'{dt.strftime('%y %m %d')}"
    except Exception:
        return datetime.now().strftime("'%y %m %d")


def parse_camera_roll_log(drive_root: str) -> Dict[int, Dict[str, Any]]:
    """Parse read-only CHDK/DATA/TREDROLL.LOG written by FILMSYS.LUA after each shot."""
    mapping: Dict[int, Dict[str, Any]] = {}
    if not drive_root:
        return mapping
    log_path = os.path.join(drive_root, "CHDK", "DATA", "TREDROLL.LOG")
    if not os.path.isfile(log_path):
        return mapping
    try:
        with open(log_path, "r", encoding="ascii", errors="ignore") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                parts = s.split(",")
                if len(parts) >= 2:
                    try:
                        ec = int(parts[0].strip())
                    except ValueError:
                        continue
                    fid = parts[1].strip().lower()
                    wb = int(parts[2].strip()) if len(parts) >= 3 and parts[2].strip().isdigit() else 1
                    if ec > 0 and fid:
                        mapping[ec] = {"film_id": fid, "wb_tint": wb}
    except OSError:
        pass
    return mapping


def _extract_img_number(filename: str) -> Optional[int]:
    m = _IMG_NUM_RE.search(filename)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


class DarkroomEngine:
    """Unified 3-engine desktop darkroom manager (79 real film stocks + 9 papers + 6 finishes)."""

    def __init__(self, base_dir: str) -> None:
        self.base_dir = base_dir
        self.luts_dir = os.path.join(base_dir, "backend", "luts")
        self.spectral_dir = os.path.join(base_dir, "backend", "spectral_data")

        self.spektralab = SpektraLabEngine(self.spectral_dir)
        self.opendrt = OpenDrtEngine(self.spectral_dir)

        self._catalog: List[Dict[str, Any]] = []
        self._catalog_by_id: Dict[str, Dict[str, Any]] = {}
        self._lut_cache: Dict[str, np.ndarray] = {}
        # Dual-res LRU preview cache: filepath -> dict(hq_arr, hq_pil, hq_orig_uri, fast_arr, fast_pil, fast_orig_uri, ...)
        self._preview_cache: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        # Cached framed orig URIs so split-compare aligns 1:1 with framed graded image at O(1) cost during slider drag
        self._framed_orig_cache: "OrderedDict[Tuple[Any, ...], str]" = OrderedDict()
        self._reload_catalog()

    def _reload_catalog(self) -> None:
        combined: List[Dict[str, Any]] = []

        # 1) 25 Genuine 81-Wavelength SpektraLab / spektrafilm Physical Emulsions
        combined.extend(self.spektralab.list_stocks())

        # 2) 22 16-bit 33^3 Spectral LUTs (17 MIT JanLohse/spectral_film_lut + 5 TRED Masters)
        lut_cat_path = os.path.join(self.luts_dir, "spectral_lut_catalog.json")
        if os.path.isfile(lut_cat_path):
            with open(lut_cat_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            for item in raw.get("luts", []):
                lid = item["id"]
                fn = os.path.basename(item.get("file", f"{lid}.lut3d"))
                if not os.path.isfile(os.path.join(self.luts_dir, fn)):
                    continue
                is_sfl = lid.startswith("sfl_")
                entry = dict(item)
                entry["file"] = fn
                entry["engine"] = "spectral_lut"
                entry["group"] = "spectral_lut" if is_sfl else "tred_master"
                combined.append(entry)

        # 3) 32 OpenDRT + darktable + Filmulator + ART Classic Camera & Fujifilm Looks
        combined.extend(self.opendrt.list_looks())

        self._catalog = combined
        self._catalog_by_id = {item["id"]: item for item in combined}

    def list_looks(self) -> List[Dict[str, Any]]:
        return self._catalog

    def list_papers(self) -> List[Dict[str, Any]]:
        return self.spektralab.list_papers()

    def list_finishes(self) -> List[Dict[str, Any]]:
        return self.opendrt.list_finishes()

    def list_frame_styles(self) -> List[Dict[str, Any]]:
        return list(FRAME_STYLES_META)

    def list_date_stamp_styles(self) -> List[Dict[str, Any]]:
        return list(DATE_STAMP_STYLES_META)

    def resolve_look_id(self, look_id: str) -> str:
        """Resolve exact ID or map camera roll alias (e.g. 'kodakgold' -> 'spk:kodak_gold_200')."""
        if look_id in self._catalog_by_id:
            return look_id
        mapped = CAMERA_ROLL_TO_DARKROOM.get((look_id or "").lower())
        if mapped and mapped in self._catalog_by_id:
            return mapped
        return self._catalog[0]["id"] if self._catalog else ""

    def get_look(self, look_id: str) -> Optional[Dict[str, Any]]:
        return self._catalog_by_id.get(self.resolve_look_id(look_id))

    def _get_lut_array(self, look_id: str) -> Tuple[np.ndarray, Dict[str, Any]]:
        meta = self._catalog_by_id[look_id]
        if look_id not in self._lut_cache:
            path = os.path.join(self.luts_dir, meta["file"])
            if path.lower().endswith(".cube"):
                self._lut_cache[look_id] = load_cube_file(path)
            else:
                self._lut_cache[look_id] = load_tlut_binary(path)
        return self._lut_cache[look_id], meta

    def _load_preview_source(self, filepath: str, max_edge: int = 1160, fast_edge: int = 440) -> Dict[str, Any]:
        norm = os.path.abspath(filepath)
        if norm in self._preview_cache:
            self._preview_cache.move_to_end(norm)
            return self._preview_cache[norm]
        if not os.path.isfile(norm):
            raise FileNotFoundError(f"找不到照片文件：{filepath}")

        exif_info = extract_photo_exif_info(norm)
        date_str = exif_info.get("date_quartz") or _extract_exif_date(norm)
        with Image.open(norm) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            orig_w, orig_h = im.size
            if max(orig_w, orig_h) > max_edge:
                scale = max_edge / float(max(orig_w, orig_h))
                hq_pil = im.resize((max(1, int(round(orig_w * scale))), max(1, int(round(orig_h * scale)))), Image.Resampling.LANCZOS)
            else:
                hq_pil = im.copy()

            if max(hq_pil.size) > fast_edge:
                fscale = fast_edge / float(max(hq_pil.size))
                fast_pil = hq_pil.resize((max(1, int(round(hq_pil.size[0] * fscale))), max(1, int(round(hq_pil.size[1] * fscale)))), Image.Resampling.BILINEAR)
            else:
                fast_pil = hq_pil

            buf_hq = io.BytesIO()
            hq_pil.save(buf_hq, format="JPEG", quality=91)
            hq_orig_uri = "data:image/jpeg;base64," + base64.b64encode(buf_hq.getvalue()).decode("ascii")

            if fast_pil is hq_pil:
                fast_orig_uri = hq_orig_uri
                hq_arr = np.asarray(hq_pil, dtype=np.float32) / 255.0
                fast_arr = hq_arr
            else:
                buf_f = io.BytesIO()
                fast_pil.save(buf_f, format="JPEG", quality=82)
                fast_orig_uri = "data:image/jpeg;base64," + base64.b64encode(buf_f.getvalue()).decode("ascii")
                hq_arr = np.asarray(hq_pil, dtype=np.float32) / 255.0
                fast_arr = np.asarray(fast_pil, dtype=np.float32) / 255.0

        val = {
            "norm": norm,
            "hq_arr": hq_arr,
            "hq_pil": hq_pil,
            "hq_orig_uri": hq_orig_uri,
            "fast_arr": fast_arr,
            "fast_pil": fast_pil,
            "fast_orig_uri": fast_orig_uri,
            "orig_w": orig_w,
            "orig_h": orig_h,
            "date_str": date_str,
            "exif_info": exif_info,
        }
        self._preview_cache[norm] = val
        while len(self._preview_cache) > 6:
            self._preview_cache.popitem(last=False)
        return val

    def _get_framed_orig_uri(
        self,
        src: Dict[str, Any],
        *,
        interactive: bool,
        frame_style: str,
        stock_label: str,
        plate_enabled: bool,
        signature: str,
        show_stock: bool,
        show_focal: bool,
        show_exposure: bool,
        show_date: bool,
        frame_number: int,
    ) -> str:
        if not frame_style or frame_style == "off":
            return src["fast_orig_uri"] if interactive else src["hq_orig_uri"]
        key = (
            src["norm"],
            bool(interactive),
            frame_style,
            stock_label,
            bool(plate_enabled),
            signature,
            bool(show_stock),
            bool(show_focal),
            bool(show_exposure),
            bool(show_date),
            int(frame_number),
        )
        if key in self._framed_orig_cache:
            self._framed_orig_cache.move_to_end(key)
            return self._framed_orig_cache[key]

        base_pil = src["fast_pil"] if interactive else src["hq_pil"]
        framed = apply_frame_and_date(
            base_pil,
            frame_style=frame_style,
            date_stamp_style="off",
            stock_label=stock_label,
            exif_info=src["exif_info"],
            plate_enabled=plate_enabled,
            signature=signature,
            show_stock=show_stock,
            show_focal=show_focal,
            show_exposure=show_exposure,
            show_date=show_date,
            frame_number=frame_number,
            fast=interactive,
        )
        buf = io.BytesIO()
        framed.save(buf, format="JPEG", quality=82 if interactive else 91)
        uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        self._framed_orig_cache[key] = uri
        while len(self._framed_orig_cache) > 24:
            self._framed_orig_cache.popitem(last=False)
        return uri

    def _make_thumb_data_uri(self, filepath: str, max_edge: int = 160) -> str:
        try:
            with Image.open(filepath) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                im.thumbnail((max_edge, max_edge), Image.Resampling.BILINEAR)
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=76)
                return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        except Exception:
            return ""

    def scan_sd_photos(self, drive_root: str, limit: int = 120) -> Dict[str, Any]:
        """Read-only scan of <drive_root>/DCIM + auto-match CHDK/DATA/TREDROLL.LOG to 81-wl stocks."""
        if not drive_root or not os.path.isdir(drive_root):
            return {"ok": False, "error": "SD 卡路径不存在或未插入。", "photos": []}

        dcim_dir = os.path.join(drive_root, "DCIM")
        if not os.path.isdir(dcim_dir):
            return {"ok": True, "photos": [], "matched_count": 0, "message": "SD 卡内暂无 DCIM 照片目录。"}

        roll_map = parse_camera_roll_log(drive_root)
        found: List[Tuple[float, str]] = []
        for dirpath, _dirnames, filenames in os.walk(dcim_dir):
            for fn in filenames:
                if fn.lower().endswith((".jpg", ".jpeg")):
                    fp = os.path.join(dirpath, fn)
                    try:
                        mt = os.path.getmtime(fp)
                        found.append((mt, fp))
                    except OSError:
                        pass

        found.sort(key=lambda t: t[0], reverse=True)
        found = found[:limit]

        photos: List[Dict[str, Any]] = []
        matched = 0
        for mt, fp in found:
            fn = os.path.basename(fp)
            num = _extract_img_number(fn)
            rec = roll_map.get(num) if num is not None else None
            raw_fid = rec["film_id"] if rec else None
            mapped_id = CAMERA_ROLL_TO_DARKROOM.get(raw_fid, raw_fid) if raw_fid else None
            if mapped_id and mapped_id not in self._catalog_by_id:
                mapped_id = None
            cam_film_name = self._catalog_by_id[mapped_id]["name"] if mapped_id else None
            if mapped_id:
                matched += 1
            photos.append(
                {
                    "path": fp,
                    "name": fn,
                    "source": "sd",
                    "mtime": int(mt),
                    "date_str": datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M"),
                    "camera_film_id": mapped_id,
                    "camera_raw_roll": raw_fid,
                    "camera_film_name": cam_film_name,
                    "thumb": self._make_thumb_data_uri(fp),
                }
            )

        return {
            "ok": True,
            "photos": photos,
            "total": len(photos),
            "matched_count": matched,
            "has_roll_log": len(roll_map) > 0,
        }

    def load_local_photos(self, paths: List[str], limit: int = 120) -> Dict[str, Any]:
        """Load one or more local image files or directories (read-only)."""
        collected: List[str] = []
        seen = set()
        for raw in paths or []:
            p = os.path.abspath(raw)
            if os.path.isfile(p) and p.lower().endswith(SUPPORTED_IMAGE_EXTS):
                if p not in seen:
                    seen.add(p)
                    collected.append(p)
            elif os.path.isdir(p):
                for fn in sorted(os.listdir(p), reverse=True):
                    fp = os.path.join(p, fn)
                    if os.path.isfile(fp) and fn.lower().endswith(SUPPORTED_IMAGE_EXTS):
                        if fp not in seen:
                            seen.add(fp)
                            collected.append(fp)
                        if len(collected) >= limit:
                            break
            if len(collected) >= limit:
                break

        photos: List[Dict[str, Any]] = []
        for fp in collected[:limit]:
            try:
                mt = os.path.getmtime(fp)
            except OSError:
                mt = time.time()
            photos.append(
                {
                    "path": fp,
                    "name": os.path.basename(fp),
                    "source": "local",
                    "mtime": int(mt),
                    "date_str": datetime.fromtimestamp(mt).strftime("%Y-%m-%d %H:%M"),
                    "camera_film_id": None,
                    "camera_film_name": None,
                    "thumb": self._make_thumb_data_uri(fp),
                }
            )
        return {"ok": True, "photos": photos, "total": len(photos)}

    def develop_array(
        self,
        img_float: np.ndarray,
        look_id: str,
        *,
        paper_id: Optional[str] = None,
        finish_id: str = "drt_standard",
        strength: float = 1.0,
        exposure_ev: float = 0.0,
        kelvin: float = 5500.0,
        tint: float = 0.0,
        enlarger_m: float = 0.0,
        enlarger_y: float = 0.0,
        bw_grade: str = "2",
        halation_mult: float = 1.0,
        bloom_mult: float = 1.0,
        diffusion_amount: float = 0.30,
        grain_mult: float = 1.0,
        vignette_mult: float = 1.0,
        clarity_mult: float = 1.0,
        dream_glow: float = 0.0,
        glow_amount: float = 0.0,
        contrast: float = 0.0,
        highlights: float = 0.0,
        shadows: float = 0.0,
        saturation: float = 0.0,
        fade: float = 0.0,
        clarity: float = 0.0,
        film_format: str = "35mm",
        seed: int = 42,
        fast: bool = False,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Dispatch to the right physical engine (SpektraLab 81-wl / Spectral LUT / OpenDRT) + unified finish."""
        rid = self.resolve_look_id(look_id)
        meta = self._catalog_by_id[rid]
        engine = meta["engine"]
        lut_fn = apply_lut_trilinear_fast if fast else apply_lut_tetrahedral

        if engine == "spektralab":
            vm_val = float(np.clip(vignette_mult, 0.0, 2.2))
            vig_amt = 0.0 if vm_val <= 0.01 else min(0.90, 0.14 * vm_val + max(0.0, vm_val - 1.0) * 0.24)
            out, _ = self.spektralab.develop(
                img_float,
                meta["stockId"],
                paper_id=paper_id or meta.get("defaultPaper"),
                strength=strength,
                exposure_ev=exposure_ev,
                kelvin=kelvin,
                tint=tint,
                enlarger_m=enlarger_m,
                enlarger_y=enlarger_y,
                bw_grade=bw_grade,
                halation_mult=halation_mult,
                bloom_mult=bloom_mult,
                diffusion_amount=diffusion_amount,
                grain_mult=grain_mult,
                vignette_amount=vig_amt,
                film_format=film_format,
                seed=seed,
                lut_apply_fn=lut_fn,
            )
            res_meta = meta
        elif engine == "opendrt":
            out, _ = self.opendrt.develop(
                img_float,
                meta["profileId"],
                finish_id=finish_id,
                strength=strength,
                exposure_ev=exposure_ev,
                kelvin=kelvin,
                tint=tint,
                halation_mult=halation_mult,
                bloom_mult=bloom_mult,
                diffusion_amount=diffusion_amount,
                grain_mult=grain_mult,
                vignette_mult=vignette_mult,
                clarity_mult=clarity_mult,
                film_format=film_format,
                seed=seed,
            )
            res_meta = meta
        else:
            # Engine: 16-bit 33^3 Spectral LUT (JanLohse MIT + TRED Masters)
            lut, lut_meta = self._get_lut_array(rid)
            st = float(np.clip(strength, 0.0, 1.0))

            # Linear-light Kelvin WB + Exposure + smooth pre-emulsion physical halation across 0..200%
            lin = _srgb_to_linear(img_float.astype(np.float32))
            wb = compute_kelvin_wb_gains(kelvin, tint)
            ev_gain = float(2.0 ** np.clip(exposure_ev, -2.0, 2.0))
            lin = lin * (wb[None, None, :] * ev_gain)
            hm_val = float(np.clip(halation_mult, 0.0, 2.2))
            extra_hal = 0.0 if hm_val <= 0.01 else (0.16 * hm_val + max(0.0, hm_val - 1.0) * 0.52) * st
            if extra_hal > 0.015:
                lin = apply_physical_pre_emulsion_halation(lin, extra_hal, is_mono=bool(lut_meta.get("isMono", False)))
            pre_srgb = _linear_to_srgb(np.clip(lin, 0.0, 1.0)).astype(np.float32)

            graded = lut_fn(pre_srgb, lut)
            if st < 0.999:
                graded = img_float * (1.0 - st) + graded * st

            out = apply_tred_spatial_optics(
                graded,
                lut_meta,
                bloom_mult=float(np.clip(bloom_mult, 0.0, 2.2)) * st,
                grain_mult=float(np.clip(grain_mult, 0.0, 2.2)),
                vignette_mult=float(np.clip(vignette_mult, 0.0, 2.2)),
                clarity_mult=float(np.clip(clarity_mult, 0.0, 2.2)) * st,
                diffusion_amount=float(diffusion_amount) * st,
                film_format=film_format,
                seed=seed,
            )
            res_meta = lut_meta

        # Apply unified Dreamy Soft-Focus Glow, Luminous Glow & Tone Micro-Adjustments across ALL 3 engines
        if (
            dream_glow > 0.01
            or glow_amount > 0.01
            or abs(contrast) > 0.005
            or abs(highlights) > 0.005
            or abs(shadows) > 0.005
            or abs(saturation) > 0.005
            or fade > 0.005
            or abs(clarity) > 0.005
        ):
            out = apply_unified_darkroom_finish(
                out,
                dream_glow=dream_glow,
                glow_amount=glow_amount,
                contrast=contrast,
                highlights=highlights,
                shadows=shadows,
                saturation=saturation,
                fade=fade,
                clarity=clarity,
                is_mono=bool(res_meta.get("isMono", False)),
            )
        return out, res_meta

    def render_preview(
        self,
        filepath: str,
        look_id: str,
        *,
        paper_id: str = "",
        finish_id: str = "drt_standard",
        strength: float = 1.0,
        exposure_ev: float = 0.0,
        kelvin: float = 5500.0,
        tint: float = 0.0,
        enlarger_m: float = 0.0,
        enlarger_y: float = 0.0,
        bw_grade: str = "2",
        halation_mult: float = 1.0,
        bloom_mult: float = 1.0,
        diffusion_amount: float = 0.30,
        grain_mult: float = 1.0,
        vignette_mult: float = 1.0,
        clarity_mult: float = 1.0,
        dream_glow: float = 0.0,
        glow_amount: float = 0.0,
        contrast: float = 0.0,
        highlights: float = 0.0,
        shadows: float = 0.0,
        saturation: float = 0.0,
        fade: float = 0.0,
        clarity: float = 0.0,
        film_format: str = "35mm",
        date_stamp: bool = False,
        date_stamp_style: str = "off",
        frame_style: str = "off",
        plate_enabled: bool = True,
        signature: str = "",
        show_stock: bool = True,
        show_focal: bool = True,
        show_exposure: bool = True,
        show_date: bool = True,
        interactive: bool = False,
    ) -> Dict[str, Any]:
        """Fast desktop preview developing with dual-res interactive drag + aligned framed split compare."""
        t0 = time.perf_counter()
        src = self._load_preview_source(filepath)
        arr = src["fast_arr"] if interactive else src["hq_arr"]
        seed = abs(hash(os.path.basename(filepath))) % 100000
        frame_num = (seed % 36) + 1
        out, meta = self.develop_array(
            arr,
            look_id,
            paper_id=paper_id or None,
            finish_id=finish_id,
            strength=strength,
            exposure_ev=exposure_ev,
            kelvin=kelvin,
            tint=tint,
            enlarger_m=enlarger_m,
            enlarger_y=enlarger_y,
            bw_grade=bw_grade,
            halation_mult=halation_mult,
            bloom_mult=bloom_mult,
            diffusion_amount=diffusion_amount,
            grain_mult=grain_mult,
            vignette_mult=vignette_mult,
            clarity_mult=clarity_mult,
            dream_glow=dream_glow,
            glow_amount=glow_amount,
            contrast=contrast,
            highlights=highlights,
            shadows=shadows,
            saturation=saturation,
            fade=fade,
            clarity=clarity,
            film_format=film_format,
            seed=seed,
            fast=interactive,
        )
        eff_date_style = date_stamp_style if (date_stamp_style and date_stamp_style != "off") else ("quartz_90s" if date_stamp else "off")
        eff_frame = frame_style or "off"
        stock_label = _clean_plate_stock_label(meta)

        pil_out = Image.fromarray(np.round(out * 255.0).astype(np.uint8), mode="RGB")
        if eff_date_style != "off" or eff_frame != "off":
            pil_out = apply_frame_and_date(
                pil_out,
                frame_style=eff_frame,
                date_stamp_style=eff_date_style,
                stock_label=stock_label,
                exif_info=src["exif_info"],
                plate_enabled=plate_enabled,
                signature=signature,
                show_stock=show_stock,
                show_focal=show_focal,
                show_exposure=show_exposure,
                show_date=show_date,
                frame_number=frame_num,
                fast=interactive,
            )

        orig_uri = self._get_framed_orig_uri(
            src,
            interactive=interactive,
            frame_style=eff_frame,
            stock_label=stock_label,
            plate_enabled=plate_enabled,
            signature=signature,
            show_stock=show_stock,
            show_focal=show_focal,
            show_exposure=show_exposure,
            show_date=show_date,
            frame_number=frame_num,
        )

        buf = io.BytesIO()
        pil_out.save(buf, format="JPEG", quality=82 if interactive else 92)
        graded_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        ms = int((time.perf_counter() - t0) * 1000)

        return {
            "ok": True,
            "look_id": meta["id"],
            "look_name": meta["name"],
            "engine": meta["engine"],
            "orig_uri": orig_uri,
            "graded_uri": graded_uri,
            "orig_width": src["orig_w"],
            "orig_height": src["orig_h"],
            "preview_width": pil_out.size[0],
            "preview_height": pil_out.size[1],
            "date_str": src["date_str"],
            "exif_info": src["exif_info"],
            "interactive": bool(interactive),
            "render_ms": ms,
        }

    def _safe_export_dir(self, out_dir: Optional[str]) -> str:
        """Ensure export directory NEVER points inside any DCIM folder."""
        if out_dir and out_dir.strip():
            target = os.path.abspath(out_dir.strip())
        else:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            target = os.path.join(os.path.expanduser("~"), "Pictures", "TRED_Darkroom_Export", f"Roll_{stamp}")

        parts = [p.upper() for p in target.replace("\\", "/").split("/") if p]
        if "DCIM" in parts:
            raise ValueError("安全拦截：禁止将冲洗成品导出到 DCIM 原图目录，请选择电脑本地相册目录。")
        os.makedirs(target, exist_ok=True)
        return target

    def export_photos(
        self,
        items: List[Dict[str, Any]],
        *,
        default_look_id: str,
        use_camera_roll: bool = True,
        out_dir: Optional[str] = None,
        paper_id: str = "",
        finish_id: str = "drt_standard",
        strength: float = 1.0,
        exposure_ev: float = 0.0,
        kelvin: float = 5500.0,
        tint: float = 0.0,
        enlarger_m: float = 0.0,
        enlarger_y: float = 0.0,
        bw_grade: str = "2",
        halation_mult: float = 1.0,
        bloom_mult: float = 1.0,
        diffusion_amount: float = 0.30,
        grain_mult: float = 1.0,
        vignette_mult: float = 1.0,
        clarity_mult: float = 1.0,
        dream_glow: float = 0.0,
        glow_amount: float = 0.0,
        contrast: float = 0.0,
        highlights: float = 0.0,
        shadows: float = 0.0,
        saturation: float = 0.0,
        fade: float = 0.0,
        clarity: float = 0.0,
        film_format: str = "35mm",
        date_stamp: bool = False,
        date_stamp_style: str = "off",
        frame_style: str = "off",
        plate_enabled: bool = True,
        signature: str = "",
        show_stock: bool = True,
        show_focal: bool = True,
        show_exposure: bool = True,
        show_date: bool = True,
        progress_cb: Optional[Callable[[int, str], None]] = None,
    ) -> Dict[str, Any]:
        """Full-resolution safe batch film developing export across all 3 engines + 24 borders & date stamps."""
        if not items:
            return {"ok": False, "error": "请先选择要冲洗的照片。"}

        target_dir = self._safe_export_dir(out_dir)
        exported: List[str] = []
        errors: List[str] = []
        total = len(items)
        eff_date_style = date_stamp_style if (date_stamp_style and date_stamp_style != "off") else ("quartz_90s" if date_stamp else "off")
        eff_frame = frame_style or "off"

        for idx, item in enumerate(items, start=1):
            fp = item.get("path", "")
            cam_fid = item.get("camera_film_id")
            if use_camera_roll and cam_fid:
                lid = self.resolve_look_id(cam_fid)
            else:
                lid = self.resolve_look_id(default_look_id)

            if progress_cb:
                pct = int((idx - 1) * 100 / max(total, 1))
                progress_cb(pct, f"正在冲洗导出 ({idx}/{total})：{os.path.basename(fp)}")

            try:
                exif_info = extract_photo_exif_info(fp)
                exif_bytes = _extract_upright_exif_bytes(fp)
                with Image.open(fp) as im:
                    im = ImageOps.exif_transpose(im).convert("RGB")
                    arr = np.asarray(im, dtype=np.float32) / 255.0

                seed = abs(hash(os.path.basename(fp))) % 100000
                out, meta = self.develop_array(
                    arr,
                    lid,
                    paper_id=paper_id or None,
                    finish_id=finish_id,
                    strength=strength,
                    exposure_ev=exposure_ev,
                    kelvin=kelvin,
                    tint=tint,
                    enlarger_m=enlarger_m,
                    enlarger_y=enlarger_y,
                    bw_grade=bw_grade,
                    halation_mult=halation_mult,
                    bloom_mult=bloom_mult,
                    diffusion_amount=diffusion_amount,
                    grain_mult=grain_mult,
                    vignette_mult=vignette_mult,
                    clarity_mult=clarity_mult,
                    dream_glow=dream_glow,
                    glow_amount=glow_amount,
                    contrast=contrast,
                    highlights=highlights,
                    shadows=shadows,
                    saturation=saturation,
                    fade=fade,
                    clarity=clarity,
                    film_format=film_format,
                    seed=seed,
                )
                pil_out = Image.fromarray(np.round(out * 255.0).astype(np.uint8), mode="RGB")
                if eff_date_style != "off" or eff_frame != "off":
                    pil_out = apply_frame_and_date(
                        pil_out,
                        frame_style=eff_frame,
                        date_stamp_style=eff_date_style,
                        stock_label=_clean_plate_stock_label(meta),
                        exif_info=exif_info,
                        plate_enabled=plate_enabled,
                        signature=signature,
                        show_stock=show_stock,
                        show_focal=show_focal,
                        show_exposure=show_exposure,
                        show_date=show_date,
                        frame_number=((idx - 1) % 36) + 1,
                        fast=False,
                    )

                stem = os.path.splitext(os.path.basename(fp))[0]
                tag = re.sub(r"[^A-Za-z0-9_-]", "", meta.get("shortTag", lid.upper())) or "TRED"
                out_name = f"{stem}_TRED_{tag}.jpg"
                out_path = os.path.join(target_dir, out_name)
                if os.path.exists(out_path):
                    out_path = os.path.join(target_dir, f"{stem}_{idx:02d}_TRED_{tag}.jpg")

                save_kw: Dict[str, Any] = {"format": "JPEG", "quality": 96, "subsampling": 0}
                if exif_bytes:
                    save_kw["exif"] = exif_bytes
                pil_out.save(out_path, **save_kw)
                exported.append(out_path)
            except Exception as exc:
                errors.append(f"{os.path.basename(fp)}: {exc}")

        if progress_cb:
            progress_cb(100, f"冲洗导出完成：{len(exported)}/{total} 张")

        return {
            "ok": len(exported) > 0,
            "out_dir": target_dir,
            "exported_count": len(exported),
            "exported_files": exported,
            "errors": errors,
        }
