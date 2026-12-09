"""
TRED Desktop Two-Photo Double Exposure Workshop (backend/double_exposure.py)
============================================================================
1:1 faithful vectorized Python/NumPy port of TRED App's `DoubleExposureEngine.kt`:
- Optically blends both exposures in LINEAR LIGHT *before* feeding the composite negative
  into any of TRED's 79 desktop film stocks (SpektraLab 81-wl / Spectral LUT / OpenDRT)
  + Dream Glow / Pro-Mist + 24 Frames (including EXIF Nameplate) + 6 Date Stamps.
- Exact 5 TRED App Optical Blend Modes:
  1. ADDITIVE (胶片叠加): linear photon addition x 1.50 + smooth knee=0.66 highlight shoulder
  2. SCREEN   (滤色剪影): silhouette screen blend + 20% smoothstep darkroom contrast anchor
  3. BRIGHT   (高光优先): Fujifilm bright-priority smooth-max (k=0.16) + 14% optical glow
  4. DARK     (暗部刻蚀): Fujifilm dark-priority smooth-min (k=0.22) + 32% lifted multiply
  5. AVERAGE  (柔光叠化): linear-light optical dissolve + 15% S-curve midtone separation
"""
from __future__ import annotations

import base64
import io
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageOps

from .darkroom import DarkroomEngine, _clean_plate_stock_label, _extract_upright_exif_bytes
from .film_frames import apply_frame_and_date, extract_photo_exif_info

DOUBLE_EXPOSURE_MODES: List[Dict[str, str]] = [
    {
        "id": "SCREEN",
        "label": "滤色剪影",
        "desc": "经典人像剪影重曝：暗部自动填入第二张画面，同时保留扎实黑位对比。",
    },
    {
        "id": "ADDITIVE",
        "label": "胶片叠加",
        "desc": "模拟 35mm 银盐线性光量累加 + 柔和肩部滚降，高光不生硬死白。",
    },
    {
        "id": "BRIGHT",
        "label": "高光优先",
        "desc": "亮部平滑优先叠加并带轻微光学辉光，适合夜景灯火、烟花与剪影。",
    },
    {
        "id": "DARK",
        "label": "暗部刻蚀",
        "desc": "暗部轮廓优先融合，适合建筑线条、树枝剪影与浅色背景叠拍。",
    },
    {
        "id": "AVERAGE",
        "label": "柔光叠化",
        "desc": "线性光柔和叠化并保留中间调分离，适合双景交融与梦幻回忆感。",
    },
]

DOUBLE_EXPOSURE_GATES: List[Dict[str, Any]] = [
    {"id": "ORIGINAL", "label": "跟随底片②原比例", "ratio": None},
    {"id": "3_2", "label": "3:2 (135 胶片)", "ratio": 1.5},
    {"id": "4_3", "label": "4:3 (经典卡片)", "ratio": 4.0 / 3.0},
    {"id": "1_1", "label": "1:1 (哈苏方画幅)", "ratio": 1.0},
    {"id": "4_5", "label": "4:5 (竖构图)", "ratio": 0.8},
    {"id": "16_9", "label": "16:9 (宽银幕)", "ratio": 16.0 / 9.0},
    {"id": "XPAN", "label": "XPan (65:24)", "ratio": 65.0 / 24.0},
]
_GATE_BY_ID = {g["id"]: g for g in DOUBLE_EXPOSURE_GATES}


def _crop_to_ratio(img: Image.Image, target_ratio: Optional[float], flip_h: bool = False) -> Image.Image:
    sw, sh = img.size
    if target_ratio and target_ratio > 0:
        src_ratio = sw / max(float(sh), 1.0)
        if src_ratio > target_ratio * 1.005:
            crop_h = sh
            crop_w = max(1, min(sw, int(round(sh * target_ratio))))
        elif src_ratio < target_ratio * 0.995:
            crop_w = sw
            crop_h = max(1, min(sh, int(round(sw / target_ratio))))
        else:
            crop_w, crop_h = sw, sh
        x0 = max(0, (sw - crop_w) // 2)
        y0 = max(0, (sh - crop_h) // 2)
        if crop_w != sw or crop_h != sh:
            img = img.crop((x0, y0, x0 + crop_w, y0 + crop_h))
    if flip_h:
        img = ImageOps.mirror(img)
    return img


def _srgb_to_lin_22(arr: np.ndarray) -> np.ndarray:
    """Exact match to DoubleExposureEngine.kt gamma 2.2 LUT."""
    return np.power(np.clip(arr, 0.0, 1.0), 2.2, dtype=np.float32)


def _lin_to_srgb_22(arr: np.ndarray) -> np.ndarray:
    return np.power(np.clip(arr, 0.0, 1.0), 1.0 / 2.2, dtype=np.float32)


def blend_double_exposure_arrays(
    arr1: np.ndarray,
    arr2: np.ndarray,
    mode: str = "SCREEN",
    balance: float = 0.50,
) -> np.ndarray:
    """
    Exact 1:1 vectorized NumPy implementation of DoubleExposureEngine.kt `blendBitmaps`.
    arr1, arr2: float32 RGB arrays in [0..1] of identical (H, W, 3) shape.
    balance: 0.15..0.85 (0.50 = equal; lower favors photo 1, higher favors photo 2).
    """
    m = (mode or "SCREEN").upper()
    w2 = float(np.clip(balance, 0.15, 0.85))
    w1 = 1.0 - w2

    if m == "ADDITIVE":
        lin1 = _srgb_to_lin_22(arr1)
        lin2 = _srgb_to_lin_22(arr2)
        exposure_gain = 1.50
        knee = 0.66
        shoulder = 1.0 - knee
        comb = (lin1 * w1 + lin2 * w2) * exposure_gain
        peak = np.max(comb, axis=-1, keepdims=True)
        excess = np.maximum(peak - knee, 0.0)
        compressed = knee + shoulder * (excess / (excess + shoulder))
        ratio = np.where(peak > knee, compressed / np.maximum(peak, 1e-6), 1.0)
        return _lin_to_srgb_22(comb * ratio)

    if m == "SCREEN":
        s1 = float(np.clip(0.42 + w1 * 1.12, 0.32, 1.32))
        s2 = float(np.clip(0.42 + w2 * 1.12, 0.32, 1.32))
        a1 = np.clip(arr1 * s1, 0.0, 1.0)
        a2 = np.clip(arr2 * s2, 0.0, 1.0)
        out = 1.0 - (1.0 - a1) * (1.0 - a2)
        out = out * 0.80 + (out * out * (3.0 - 2.0 * out)) * 0.20
        return np.clip(out, 0.0, 1.0).astype(np.float32)

    if m == "BRIGHT":
        lin1 = _srgb_to_lin_22(arr1)
        lin2 = _srgb_to_lin_22(arr2)
        b1w = float(np.clip(w1 * 2.0, 0.35, 1.65))
        b2w = float(np.clip(w2 * 2.0, 0.35, 1.65))
        l1 = (0.299 * lin1[..., 0] + 0.587 * lin1[..., 1] + 0.114 * lin1[..., 2]) * b1w
        l2 = (0.299 * lin2[..., 0] + 0.587 * lin2[..., 1] + 0.114 * lin2[..., 2]) * b2w
        t = np.clip(0.5 + 0.5 * ((l2 - l1) / 0.16), 0.0, 1.0)
        st = (t * t * (3.0 - 2.0 * t))[..., None]
        comb = (lin1 * (1.0 - st) + lin2 * st) + (lin1 * lin2 * 0.14)
        return _lin_to_srgb_22(comb)

    if m == "DARK":
        b1w = float(np.clip(w1 * 2.0, 0.35, 1.65))
        b2w = float(np.clip(w2 * 2.0, 0.35, 1.65))
        l1 = 0.299 * arr1[..., 0] + 0.587 * arr1[..., 1] + 0.114 * arr1[..., 2]
        l2 = 0.299 * arr2[..., 0] + 0.587 * arr2[..., 1] + 0.114 * arr2[..., 2]
        diff = (l1 * b2w) - (l2 * b1w)
        t = np.clip(0.5 + 0.5 * (diff / 0.22), 0.0, 1.0)
        st = (t * t * (3.0 - 2.0 * t))[..., None]
        c_min = arr1 * (1.0 - st) + arr2 * st
        c_mul = np.minimum(arr1 * arr2 * 1.18, 1.0)
        return np.clip(c_min * 0.68 + c_mul * 0.32, 0.0, 1.0).astype(np.float32)

    # AVERAGE (Linear-light optical dissolve + 15% S-curve)
    lin1 = _srgb_to_lin_22(arr1)
    lin2 = _srgb_to_lin_22(arr2)
    out = _lin_to_srgb_22(lin1 * w1 + lin2 * w2)
    out = out * 0.85 + (out * out * (3.0 - 2.0 * out)) * 0.15
    return np.clip(out, 0.0, 1.0).astype(np.float32)


class DoubleExposureStudio:
    """Interactive Two-Photo Double Exposure Composer coupled with TRED Desktop Darkroom."""

    MAX_EXPORT_EDGE = 3200

    def __init__(self, darkroom: DarkroomEngine) -> None:
        self.darkroom = darkroom

    def get_meta(self) -> Dict[str, Any]:
        return {
            "ok": True,
            "modes": DOUBLE_EXPOSURE_MODES,
            "gates": DOUBLE_EXPOSURE_GATES,
        }

    def load_slot_thumb(self, filepath: str) -> Dict[str, Any]:
        if not filepath or not os.path.isfile(filepath):
            return {"ok": False, "error": "照片文件不存在。"}
        try:
            with Image.open(filepath) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                w, h = im.size
                im.thumbnail((320, 320), Image.Resampling.BILINEAR)
                buf = io.BytesIO()
                im.save(buf, format="JPEG", quality=82)
                uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
            return {
                "ok": True,
                "path": os.path.abspath(filepath),
                "name": os.path.basename(filepath),
                "width": w,
                "height": h,
                "thumb": uri,
            }
        except Exception as exc:
            return {"ok": False, "error": f"读取照片失败：{exc}"}

    def _prepare_pair(
        self,
        path1: str,
        path2: str,
        gate_id: str,
        flip1_h: bool,
        flip2_h: bool,
        max_edge: int,
    ) -> Tuple[np.ndarray, np.ndarray, Tuple[int, int]]:
        gate = _GATE_BY_ID.get((gate_id or "ORIGINAL").upper(), DOUBLE_EXPOSURE_GATES[0])
        gate_ratio = gate["ratio"]

        with Image.open(path1) as im1:
            im1 = ImageOps.exif_transpose(im1).convert("RGB")
        with Image.open(path2) as im2:
            im2 = ImageOps.exif_transpose(im2).convert("RGB")

        # Frame 2 defines final aspect orientation when gate is ORIGINAL
        c2 = _crop_to_ratio(im2, gate_ratio, flip_h=flip2_h)
        target_ratio = c2.size[0] / max(float(c2.size[1]), 1.0)
        c1 = _crop_to_ratio(im1, target_ratio, flip_h=flip1_h)

        base_w = min(c1.size[0], c2.size[0])
        base_h = min(c1.size[1], c2.size[1])
        long_edge = max(base_w, base_h)
        if max_edge > 0 and long_edge > max_edge:
            scale = max_edge / float(long_edge)
            final_w = max(16, int(round(base_w * scale)))
            final_h = max(16, int(round(base_h * scale)))
        else:
            final_w, final_h = max(16, base_w), max(16, base_h)

        r1 = c1.resize((final_w, final_h), Image.Resampling.LANCZOS) if c1.size != (final_w, final_h) else c1
        r2 = c2.resize((final_w, final_h), Image.Resampling.LANCZOS) if c2.size != (final_w, final_h) else c2

        arr1 = np.asarray(r1, dtype=np.float32) / 255.0
        arr2 = np.asarray(r2, dtype=np.float32) / 255.0
        return arr1, arr2, (final_w, final_h)

    def render_preview(
        self,
        path1: str,
        path2: str,
        *,
        mode: str = "SCREEN",
        balance: float = 0.50,
        gate_id: str = "ORIGINAL",
        flip1_h: bool = False,
        flip2_h: bool = False,
        look_id: str = "",
        dream_glow: float = 0.0,
        frame_style: str = "off",
        signature: str = "",
        interactive: bool = False,
    ) -> Dict[str, Any]:
        if not path1 or not os.path.isfile(path1) or not path2 or not os.path.isfile(path2):
            return {"ok": False, "error": "请先选择两张底片照片。"}
        t0 = time.perf_counter()
        max_edge = 560 if interactive else 960
        arr1, arr2, (fw, fh) = self._prepare_pair(path1, path2, gate_id, flip1_h, flip2_h, max_edge)
        blended = blend_double_exposure_arrays(arr1, arr2, mode=mode, balance=balance)

        stock_label = "DOUBLE EXPOSURE"
        if look_id and look_id != "none":
            blended, meta = self.darkroom.develop_array(
                blended,
                look_id,
                dream_glow=float(dream_glow),
                fast=interactive,
            )
            stock_label = _clean_plate_stock_label(meta)
        elif dream_glow > 0.01:
            from .darkroom import apply_unified_darkroom_finish

            blended = apply_unified_darkroom_finish(blended, dream_glow=float(dream_glow))

        pil_out = Image.fromarray(np.round(np.clip(blended, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")
        if frame_style and frame_style != "off":
            exif_info = extract_photo_exif_info(path2)
            pil_out = apply_frame_and_date(
                pil_out,
                frame_style=frame_style,
                date_stamp_style="off",
                stock_label=stock_label,
                exif_info=exif_info,
                plate_enabled=True,
                signature=signature,
                fast=interactive,
            )

        buf = io.BytesIO()
        pil_out.save(buf, format="JPEG", quality=82 if interactive else 92)
        uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
        ms = int((time.perf_counter() - t0) * 1000)
        return {
            "ok": True,
            "data_uri": uri,
            "width": pil_out.size[0],
            "height": pil_out.size[1],
            "render_ms": ms,
        }

    def export_composite(
        self,
        path1: str,
        path2: str,
        *,
        mode: str = "SCREEN",
        balance: float = 0.50,
        gate_id: str = "ORIGINAL",
        flip1_h: bool = False,
        flip2_h: bool = False,
        look_id: str = "",
        dream_glow: float = 0.0,
        frame_style: str = "off",
        signature: str = "",
        out_dir: str = "",
    ) -> Dict[str, Any]:
        if not path1 or not os.path.isfile(path1) or not path2 or not os.path.isfile(path2):
            return {"ok": False, "error": "请先选择两张底片照片。"}
        target_dir = self.darkroom._safe_export_dir(out_dir or None)
        arr1, arr2, _ = self._prepare_pair(path1, path2, gate_id, flip1_h, flip2_h, self.MAX_EXPORT_EDGE)
        blended = blend_double_exposure_arrays(arr1, arr2, mode=mode, balance=balance)

        stock_label = "DOUBLE EXPOSURE"
        if look_id and look_id != "none":
            blended, meta = self.darkroom.develop_array(
                blended,
                look_id,
                dream_glow=float(dream_glow),
                fast=False,
            )
            stock_label = _clean_plate_stock_label(meta)
        elif dream_glow > 0.01:
            from .darkroom import apply_unified_darkroom_finish

            blended = apply_unified_darkroom_finish(blended, dream_glow=float(dream_glow))

        pil_out = Image.fromarray(np.round(np.clip(blended, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGB")
        exif_info = extract_photo_exif_info(path2)
        exif_bytes = _extract_upright_exif_bytes(path2)
        if frame_style and frame_style != "off":
            pil_out = apply_frame_and_date(
                pil_out,
                frame_style=frame_style,
                date_stamp_style="off",
                stock_label=stock_label,
                exif_info=exif_info,
                plate_enabled=True,
                signature=signature,
                fast=False,
            )

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = os.path.join(target_dir, f"TRED_DX_{mode.upper()}_{stamp}.jpg")
        save_kw: Dict[str, Any] = {"format": "JPEG", "quality": 96, "subsampling": 0}
        if exif_bytes:
            save_kw["exif"] = exif_bytes
        pil_out.save(out_path, **save_kw)
        return {
            "ok": True,
            "out_path": out_path,
            "out_dir": target_dir,
            "width": pil_out.size[0],
            "height": pil_out.size[1],
        }
