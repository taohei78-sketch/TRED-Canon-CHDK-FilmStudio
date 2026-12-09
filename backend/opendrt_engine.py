"""
TRED Desktop OpenDRT + darktable + Filmulator + ART/RawTherapee Engine
=======================================================================
Full 32-bit float vectorized desktop implementation of the 32 curated digital-film
& classic camera looks (Clear Airy, Classic Cameras, Fujifilm Simulations, Cinema Moods)
plus 6 optical finishes:
1. OpenDRT (Jed Smith) / AgX chromaticity-inset linear tone transform
2. darktable 3-zone Color Balance RGB split-toning (Shadows / Midtones / Highlights)
3. ART / RawTherapee 6-hue targeted perceptual HSL sculptor (skin glow / sky / foliage / reds)
4. Filmulator chemical developer-diffusion local micro-contrast
5. Physical 1/4 Black Pro-Mist optical highlight diffusion bloom + lens vignette + format-scaled grain
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

from .spektralab_engine import (
    _linear_to_srgb,
    _srgb_to_linear,
    apply_filmulator_developer_diffusion,
    apply_format_micro_grain,
    apply_physical_pre_emulsion_halation,
    compute_kelvin_wb_gains,
)

OPENDRT_FINISHES: List[Dict[str, Any]] = [
    {"id": "drt_standard", "name": "标准直出", "ev": 0.0, "contrast": 1.0, "bloom_m": 1.0, "clarity_m": 1.0, "warm_k": 0.0, "tint": 0.0},
    {"id": "drt_mist_soft", "name": "1/4 黑柔雾（柔化高光）", "ev": 0.04, "contrast": 0.96, "bloom_m": 1.75, "clarity_m": 0.72, "warm_k": 180.0, "tint": 0.0},
    {"id": "drt_crisp_clear", "name": "清晰对比", "ev": 0.02, "contrast": 1.06, "bloom_m": 0.72, "clarity_m": 1.55, "warm_k": -120.0, "tint": 0.0},
    {"id": "drt_pastel_high", "name": "亮调低反差", "ev": 0.16, "contrast": 0.92, "bloom_m": 1.35, "clarity_m": 0.85, "warm_k": -180.0, "tint": -0.04},
    {"id": "drt_warm_silk", "name": "柔光暖调", "ev": 0.02, "contrast": 0.98, "bloom_m": 1.30, "clarity_m": 0.90, "warm_k": 420.0, "tint": 0.04},
    {"id": "drt_cool_gloss", "name": "冷调高反差", "ev": -0.06, "contrast": 1.12, "bloom_m": 0.65, "clarity_m": 1.30, "warm_k": -360.0, "tint": -0.02},
]
_FINISH_BY_ID = {f["id"]: f for f in OPENDRT_FINISHES}


class OpenDrtEngine:
    """Full float32 desktop OpenDRT + darktable + Filmulator + ART engine."""

    def __init__(self, data_dir: str) -> None:
        self.data_dir = data_dir
        self._profiles: List[Dict[str, Any]] = []
        self._by_id: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        path = os.path.join(self.data_dir, "opendrt_profiles.json")
        if not os.path.isfile(path):
            return
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self._profiles = list(raw.get("profiles", []))
        self._by_id = {p["id"]: p for p in self._profiles}

    def list_looks(self) -> List[Dict[str, Any]]:
        out: List[Dict[str, Any]] = []
        for p in self._profiles:
            pid = p["id"]
            tag = pid.split("_")[-1].upper()[:6]
            out.append(
                {
                    "id": f"drt:{pid}",
                    "profileId": pid,
                    "engine": "opendrt",
                    "group": "opendrt",
                    "name": p["name"],
                    "brand": p.get("brand", "OpenDRT"),
                    "subtitle": p.get("subtitle", ""),
                    "shortTag": tag,
                    "category": p.get("category", "RETRO_CAM"),
                    "accentHex": p.get("accentHex", "#D9A45B"),
                    "isMono": bool(p.get("isMono", False)),
                }
            )
        return out

    def list_finishes(self) -> List[Dict[str, Any]]:
        return list(OPENDRT_FINISHES)

    def develop(
        self,
        img_srgb: np.ndarray,
        profile_id: str,
        *,
        finish_id: str = "drt_standard",
        strength: float = 1.0,
        exposure_ev: float = 0.0,
        kelvin: float = 5500.0,
        tint: float = 0.0,
        halation_mult: float = 1.0,
        bloom_mult: float = 1.0,
        diffusion_amount: float = 0.35,
        grain_mult: float = 1.0,
        vignette_mult: float = 1.0,
        clarity_mult: float = 1.0,
        film_format: str = "35mm",
        seed: int = 42,
    ) -> Tuple[np.ndarray, Dict[str, Any]]:
        p = self._by_id.get(profile_id)
        if p is None:
            raise ValueError(f"Unknown OpenDRT profile: {profile_id}")
        fin = _FINISH_BY_ID.get(finish_id, OPENDRT_FINISHES[0])
        st = float(np.clip(strength, 0.0, 1.0))

        # 1) Linear light + Kelvin WB + Exposure EV
        lin = _srgb_to_linear(img_srgb.astype(np.float32))
        wb = compute_kelvin_wb_gains(kelvin + fin["warm_k"], tint + fin["tint"])
        ev_total = float(p.get("exposureBoostEv", 0.14)) + float(exposure_ev) + float(fin["ev"])
        ev_gain = float(2.0 ** np.clip(ev_total, -2.0, 2.0))
        lin = lin * (wb[None, None, :] * ev_gain)

        # Pre-tone physical base-bounce halation (smooth response across 0..200% slider range)
        hm_val = float(np.clip(halation_mult, 0.0, 2.2))
        extra_hal = 0.0 if hm_val <= 0.01 else (0.12 * hm_val + max(0.0, hm_val - 1.0) * 0.44) * st
        if extra_hal > 0.015:
            lin = apply_physical_pre_emulsion_halation(lin, extra_hal, is_mono=bool(p.get("isMono", False)))

        # 2) OpenDRT / AgX Inset Chromaticity Matrix (smooth highlight convergence, zero hue skew)
        luma_lin = 0.2627 * lin[..., 0] + 0.6780 * lin[..., 1] + 0.0593 * lin[..., 2]
        hi_mask = np.clip((luma_lin - 0.45) * 0.85, 0.0, 1.0)
        inset = (0.04 + 0.14 * hi_mask)[..., None]
        lin = lin + (luma_lin[..., None] - lin) * inset

        # 3) OpenDRT Smooth Rational Hyperbolic Display Tone Scale
        peak = np.max(lin, axis=-1)
        roll = float(np.clip(p.get("highlightRoll", 0.86), 0.72, 0.98))
        comp_peak = (peak * (1.0 + peak * (1.0 - roll) * 0.65)) / (1.0 + peak * 0.88)
        ratio = np.where(peak > 1e-5, np.minimum(comp_peak / np.maximum(peak, 1e-5), 1.35), 1.0)
        lin = np.clip(lin * ratio[..., None], 0.0, 1.0)

        s = _linear_to_srgb(lin).astype(np.float32)

        # 4) Black Anchor + S-Curve Contrast + Luminous Shadow Lift
        bp = float(p.get("blackPoint", 0.0))
        if bp > 0.001:
            s = np.clip((s - bp) / max(1.0 - bp, 0.05), 0.0, 1.0)

        eff_con = float(p.get("contrast", 1.06)) * float(fin["contrast"])
        if abs(eff_con - 1.0) > 0.004:
            s = np.clip((s - 0.46) * eff_con + 0.46, 0.0, 1.0)

        sh_lift = float(p.get("shadowLift", 0.03))
        if sh_lift > 0.001:
            luma_s = 0.299 * s[..., 0] + 0.587 * s[..., 1] + 0.114 * s[..., 2]
            lift = ((1.0 - luma_s) ** 2) * sh_lift
            s = np.clip(s + lift[..., None], 0.0, 1.0)

        is_mono = bool(p.get("isMono", False))
        if is_mono:
            mono = 0.34 * s[..., 0] + 0.54 * s[..., 1] + 0.12 * s[..., 2]
            sg_lift = float(p.get("skinGlowLift", 0.0))
            if sg_lift > 0.01:
                mono = np.clip(mono + np.maximum(s[..., 0] - s[..., 2] - 0.05, 0.0) * sg_lift * 0.45, 0.0, 1.0)
            s = np.stack([mono, mono, mono], axis=-1)
        else:
            # 5) Targeted Perceptual HSL Sculptor (Skin / Red / Foliage / Sky + Vibrance)
            r, g, b = s[..., 0], s[..., 1], s[..., 2]
            cmax = np.maximum(np.maximum(r, g), b)
            cmin = np.minimum(np.minimum(r, g), b)
            delta = cmax - cmin
            mask = delta > 0.008

            hue = np.zeros_like(cmax)
            r_eq = mask & (cmax == r)
            g_eq = mask & (cmax == g) & (~r_eq)
            b_eq = mask & (~r_eq) & (~g_eq)
            hue[r_eq] = 60.0 * (((g[r_eq] - b[r_eq]) / delta[r_eq]) % 6.0)
            hue[g_eq] = 60.0 * (((b[g_eq] - r[g_eq]) / delta[g_eq]) + 2.0)
            hue[b_eq] = 60.0 * (((r[b_eq] - g[b_eq]) / delta[b_eq]) + 4.0)
            hue = np.mod(hue, 360.0)
            sat = np.where(cmax > 0.001, delta / np.maximum(cmax, 0.001), 0.0)
            luma = 0.299 * r + 0.587 * g + 0.114 * b

            d_hue = np.zeros_like(hue)
            d_sat = np.ones_like(sat)
            d_lum = np.zeros_like(cmax)

            skin_glow = float(p.get("skinGlowLift", 0.08))
            skin_warm = float(p.get("skinWarmShift", 0.0))
            skin_w = np.clip(1.0 - np.abs(hue - 26.0) / 22.0, 0.0, 1.0)
            skin_w *= np.where((sat >= 0.06) & (sat <= 0.68), 1.0, 0.0)
            skin_w *= 1.0 - np.minimum(np.abs(luma - 0.62), 0.5)
            d_lum += skin_glow * 0.24 * skin_w
            d_hue += skin_warm * 26.0 * skin_w
            if skin_glow > 0.10:
                d_sat *= 1.0 - 0.07 * skin_w

            red_warm = float(p.get("redWarmShift", 0.0))
            if abs(red_warm) > 0.005:
                red_dist = np.minimum(np.abs(hue - 4.0), np.abs(hue - 364.0))
                d_hue += red_warm * 35.0 * np.clip(1.0 - red_dist / 24.0, 0.0, 1.0)

            grn_w = np.clip(1.0 - np.abs(hue - 112.0) / 46.0, 0.0, 1.0)
            d_hue += float(p.get("greenHueShift", 0.0)) * 42.0 * grn_w
            d_sat *= 1.0 + float(p.get("greenSatBoost", 0.0)) * grn_w

            sky_w = np.clip(1.0 - np.abs(hue - 214.0) / 38.0, 0.0, 1.0)
            d_hue += float(p.get("skyHueShift", 0.0)) * 46.0 * sky_w
            d_sat *= 1.0 + float(p.get("skySatBoost", 0.12)) * sky_w
            d_lum += float(p.get("skyLumBoost", 0.04)) * 0.35 * sky_w

            glob_sat = float(p.get("saturation", 1.06))
            vib = float(p.get("vibrance", 0.16))
            vib_scale = glob_sat * (1.0 + vib * (1.0 - sat) * (1.0 - sat * 0.45)) * d_sat

            new_h = np.mod(hue + d_hue, 360.0)
            new_s = np.clip(sat * vib_scale, 0.0, 1.0)
            new_v = np.clip(cmax + d_lum, 0.0, 1.0)

            # Vectorized HSV -> RGB
            c = new_v * new_s
            x = c * (1.0 - np.abs(np.mod(new_h / 60.0, 2.0) - 1.0))
            m = new_v - c
            sec = np.floor(new_h / 60.0).astype(np.int32) % 6
            nr = np.empty_like(new_v)
            ng = np.empty_like(new_v)
            nb = np.empty_like(new_v)
            for si, (rv, gv, bv) in enumerate(
                [(c, x, 0.0), (x, c, 0.0), (0.0, c, x), (0.0, x, c), (x, 0.0, c), (c, 0.0, x)]
            ):
                sm = sec == si
                nr[sm] = (rv[sm] if isinstance(rv, np.ndarray) else rv) + m[sm]
                ng[sm] = (gv[sm] if isinstance(gv, np.ndarray) else gv) + m[sm]
                nb[sm] = (bv[sm] if isinstance(bv, np.ndarray) else bv) + m[sm]
            s = np.where(mask[..., None], np.stack([nr, ng, nb], axis=-1), s)

            # 6) darktable Color Balance RGB 3-Zone Split-Toning
            y = 0.299 * s[..., 0] + 0.587 * s[..., 1] + 0.114 * s[..., 2]
            w_sh = (1.0 - y) ** 2
            w_hi = y ** 2
            w_mid = np.clip(4.0 * y * (1.0 - y), 0.0, 1.0)
            sh_rgb = np.array([p.get("shR", 0.0), p.get("shG", 0.0), p.get("shB", 0.0)], dtype=np.float32)
            mid_rgb = np.array([p.get("midR", 0.0), p.get("midG", 0.0), p.get("midB", 0.0)], dtype=np.float32)
            hi_rgb = np.array([p.get("hiR", 0.0), p.get("hiG", 0.0), p.get("hiB", 0.0)], dtype=np.float32)
            s = np.clip(s + w_sh[..., None] * sh_rgb + w_mid[..., None] * mid_rgb + w_hi[..., None] * hi_rgb, 0.0, 1.0)

        if st < 0.999:
            s = img_srgb * (1.0 - st) + s * st

        # 7) Spatial Optics: Filmulator Developer Diffusion + Clarity + 1/4 Black Pro-Mist Bloom + Vignette + Micro-Grain
        h, w, _ = s.shape
        bm_val = float(np.clip(bloom_mult, 0.0, 2.2))
        base_bl = max(0.08, float(p.get("bloomAmount", 0.12)))
        eff_bloom = 0.0 if bm_val <= 0.01 else float(np.clip((base_bl * float(fin["bloom_m"]) * bm_val + max(0.0, bm_val - 1.0) * 0.24) * st, 0.0, 0.95))
        eff_clarity = float(np.clip(float(p.get("clarity", 0.14)) * float(fin["clarity_m"]) * float(clarity_mult) * st, 0.0, 0.70))

        if eff_clarity > 0.015 or eff_bloom > 0.012:
            sw = int(np.clip(w // 10, 48, 280))
            sh = int(np.clip(h // 10, 48, 280))
            small = cv2.resize(s, (sw, sh), interpolation=cv2.INTER_AREA)
            if eff_clarity > 0.015:
                blur_full = cv2.resize(cv2.blur(small, (7, 7)), (w, h), interpolation=cv2.INTER_LINEAR)
                lum_c = 0.299 * s[..., 0] + 0.587 * s[..., 1] + 0.114 * s[..., 2]
                mid_w = np.clip(4.0 * lum_c * (1.0 - lum_c), 0.15, 1.0) * eff_clarity * 0.55
                s = np.clip(s + (s - blur_full) * mid_w[..., None], 0.0, 1.0)
            if eff_bloom > 0.012:
                sw2 = int(np.clip(w // 4, 96, 360))
                sh2 = int(np.clip(h // 4, 96, 360))
                sm2 = cv2.resize(s, (sw2, sh2), interpolation=cv2.INTER_AREA)
                lum_s = 0.299 * sm2[..., 0] + 0.587 * sm2[..., 1] + 0.114 * sm2[..., 2]
                hm = np.clip((lum_s - 0.48) / 0.52, 0.0, 1.0)
                hi = sm2 * (hm * hm * (3.0 - 2.0 * hm))[..., None]
                s1 = max(1.5, min(sw2, sh2) * 0.022)
                s2 = max(4.0, min(sw2, sh2) * 0.072)
                b1 = cv2.GaussianBlur(hi, (0, 0), sigmaX=s1, sigmaY=s1)
                b2 = cv2.GaussianBlur(hi, (0, 0), sigmaX=s2, sigmaY=s2)
                hi_full = cv2.resize(b1 * 0.52 + b2 * 0.68, (w, h), interpolation=cv2.INTER_LINEAR)
                b_rgb = np.array([p.get("bloomR", 1.0), p.get("bloomG", 0.98), p.get("bloomB", 0.96)], dtype=np.float32)
                add_hi = np.clip(hi_full * (eff_bloom * 1.15) * b_rgb, 0.0, 0.92)
                s = 1.0 - (1.0 - s) * (1.0 - add_hi)

        if diffusion_amount > 0.015:
            s = apply_filmulator_developer_diffusion(s, float(diffusion_amount) * 0.85 * st)

        vm_val = float(np.clip(vignette_mult, 0.0, 2.2))
        base_vig = max(0.10, float(p.get("vignette", 0.10)))
        eff_vig = 0.0 if vm_val <= 0.01 else float(np.clip(base_vig * vm_val + max(0.0, vm_val - 1.0) * 0.22, 0.0, 0.90))
        if eff_vig > 0.01:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            nx = (xx / max(w, 1) - 0.5) * 2.0
            ny = (yy / max(h, 1) - 0.5) * 2.0
            dist2 = np.minimum(nx * nx + ny * ny, 2.0)
            s = s * np.clip(1.0 - dist2 * eff_vig * 0.34, 0.48, 1.0)[..., None]

        gm_val = float(np.clip(grain_mult, 0.0, 2.2))
        eff_grain = 0.0 if gm_val <= 0.01 else max(0.18, float(p.get("defaultGrainScale", 0.28))) * gm_val
        if eff_grain > 0.01:
            s = apply_format_micro_grain(s, eff_grain, film_format=film_format, is_mono=is_mono, seed=seed)

        return np.clip(s, 0.0, 1.0), p
