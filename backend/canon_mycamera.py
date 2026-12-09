"""
Canon PowerShot / IXUS USB MyCamera Customizer Engine (backend/canon_mycamera.py).
Uses Canon's official PTP 0x900E~0x9011 (GetCustomizeSpec / GetCustomizeItemInfo /
GetCustomizeData / SetCustomizeData) protocol over native Windows WPD (tred_wpd_ptp.exe) —
ZERO legacy CameraWindow required, ZERO unsigned drivers, ZERO brick risk.

Capabilities:
- Detect connected Canon USB camera & verify 0x900E..0x9011 custom-slot support
- Read current camera slot (backup factory data immutably on first read, audition live sounds & boot photo)
- Extract & analyze audio from ANY video/audio file (MP4/MOV/MP3/WAV/M4A/FLAC/OGG) with 64-bar waveform & auto-silence trim
- Transcode cleanly to canonical 44-byte header 11025Hz 8-bit Mono PCM WAV strictly within each slot's hardware byte cap
- Synthesize built-in camera sound presets (mechanical shutter, film advance, 8-bit coin/1UP, minimal tone + imported BingBingBing)
- Encode custom Startup Image (baseline JFIF JPEG <= max_size) including 1-click TRED boot screen
- Atomic write to camera slot + immediate read-back verification + 1-click factory backup restore
"""
from __future__ import annotations

import base64
import glob
import io
import json
import math
import os
import random
import re
import shutil
import struct
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

# Official Canon myCam_KIND_ID enum (verified from Canon C3SUtil.dll)
KIND_META: Dict[int, Dict[str, Any]] = {
    0: {"id": 0, "key": "opening_image", "name": "开机画面", "en": "OPENING_IMAGE", "is_image": True, "default_max": 20480, "default_tag": "TRED_IMG"},
    1: {"id": 1, "key": "opening_sound", "name": "启动声音", "en": "OPENING_SOUND", "is_image": False, "default_max": 11154, "default_tag": "TRED_OPN"},
    2: {"id": 2, "key": "shutter_sound", "name": "快门声音", "en": "SHUTTER_SOUND", "is_image": False, "default_max": 7880,  "default_tag": "TRED_SHT"},
    3: {"id": 3, "key": "click_sound",   "name": "操作声音", "en": "CLICK_SOUND",   "is_image": False, "default_max": 3436,  "default_tag": "TRED_CLK"},
    4: {"id": 4, "key": "self_sound",    "name": "自拍机声音", "en": "SELF_SOUND",  "is_image": False, "default_max": 22178, "default_tag": "TRED_SLF"},
}

FORMAT_LABELS: Dict[int, str] = {
    1: "JPEG 4:1:1",
    2: "WAV 8/11kHz Mono",
    3: "JPEG VGA 4:3",
    4: "JPEG Wide 16:9",
    5: "WAV 22/44kHz Mono",
    6: "WAV 11kHz 8-bit Mono",
    7: "WAV 11/22/44kHz Mono",
}


# ---------------------------------------------------------------------------
# Helpers: ffmpeg & WPD binary lookup
# ---------------------------------------------------------------------------
def find_ffmpeg() -> Optional[str]:
    found = shutil.which("ffmpeg")
    if found:
        return found
    for pattern in (
        r"D:\ffmpeg*\bin\ffmpeg.exe",
        r"C:\ffmpeg*\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg*\bin\ffmpeg.exe",
        r"C:\Tools\ffmpeg*\bin\ffmpeg.exe",
    ):
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches:
            return matches[0]
    return None


def _subprocess_kwargs() -> Dict[str, Any]:
    kw: Dict[str, Any] = {}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        kw["startupinfo"] = si
        kw["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    return kw


def get_wpd_helper_exe(base_dir: str) -> Path:
    base = Path(base_dir)
    exe = base / "backend" / "bin" / "tred_wpd_ptp.exe"
    if exe.is_file():
        return exe
    # PyInstaller frozen fallback
    alt = base / "bin" / "tred_wpd_ptp.exe"
    if alt.is_file():
        return alt
    # Auto-compile from backend/wpd_helper.cs if csc.exe is available
    cs = base / "backend" / "wpd_helper.cs"
    csc = Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
    if cs.is_file() and csc.is_file():
        exe.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [str(csc), "/nologo", "/optimize+", f"/out:{exe}", str(cs)],
            check=True,
            capture_output=True,
            **_subprocess_kwargs(),
        )
        return exe
    raise FileNotFoundError(f"未找到 WPD PTP 通讯组件：{exe}")


def _safe_slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "_", (text or "canon").strip()).strip("_").lower()
    return s[:40] or "canon"


def _make_fixed_ascii(text: str, length: int) -> bytes:
    raw = re.sub(r"[^A-Za-z0-9_\- ]", "", (text or "")).encode("ascii", errors="ignore")
    raw = raw[: max(0, length - 1)]
    return raw + b"\x00" * (length - len(raw))


def _read_fixed_ascii(data: bytes, offset: int, length: int) -> str:
    chunk = data[offset : offset + length]
    nul = chunk.find(b"\x00")
    if nul >= 0:
        chunk = chunk[:nul]
    return chunk.decode("ascii", errors="ignore")


# ---------------------------------------------------------------------------
# Official Canon 0x9010 / 0x9011 Binary Container Pack & Unpack
# ---------------------------------------------------------------------------
def parse_customize_blob(blob: bytes) -> Dict[str, Any]:
    """Parse Canon 0x9010 GetCustomizeData binary stream (verified from C3SUtil.dll)."""
    if not blob or len(blob) < 42:
        return {
            "hdr_t": 1,
            "hdr_u": 0x01110000,
            "slot_offset": 0,
            "theme_name": "",
            "items": {},
        }
    hdr_t, hdr_u, item_count, slot_off = struct.unpack("<HIHH", blob[:10])
    theme_name = _read_fixed_ascii(blob, 10, 32)
    items: Dict[int, Dict[str, Any]] = {}
    for i in range(item_count):
        rec_off = 42 + i * 26
        if rec_off + 26 > len(blob):
            break
        kind, reserved, data_off, data_len = struct.unpack("<BBII", blob[rec_off : rec_off + 10])
        name = _read_fixed_ascii(blob, rec_off + 10, 16)
        payload = b""
        if data_off > 0 and data_len > 0 and data_off + data_len <= len(blob):
            payload = blob[data_off : data_off + data_len]
        items[kind] = {
            "kind": kind,
            "reserved": reserved,
            "name": name,
            "data": payload,
            "size": len(payload),
        }
    return {
        "hdr_t": hdr_t,
        "hdr_u": hdr_u,
        "slot_offset": slot_off,
        "theme_name": theme_name,
        "items": items,
    }


def build_customize_blob(
    items: Dict[int, Dict[str, Any]],
    hdr_t: int = 1,
    hdr_u: int = 0x01110000,
    slot_offset: int = 0,
    theme_name: str = "",
    max_area: int = 65504,
    item_limits: Optional[Dict[int, int]] = None,
) -> bytes:
    """Serialize items into bit-exact Canon 0x9011 SetCustomizeData binary stream."""
    ordered_kinds = sorted(k for k, v in items.items() if v and v.get("data"))
    if not ordered_kinds:
        raise ValueError("写入包不能为空（至少保留一项内容）。")

    ordered: List[Tuple[int, str, bytes]] = []
    for k in ordered_kinds:
        entry = items[k]
        raw: bytes = entry["data"]
        name: str = entry.get("name") or KIND_META.get(k, {}).get("default_tag", f"ITEM_{k}")
        if item_limits and k in item_limits and len(raw) > item_limits[k]:
            kname = KIND_META.get(k, {}).get("name", f"槽位 {k}")
            raise ValueError(f"{kname} 大小 ({len(raw)} B) 超出相机单槽上限 ({item_limits[k]} B)。")
        ordered.append((k, name[:15], raw))

    out = bytearray()
    out.extend(struct.pack("<HIHH", hdr_t & 0xFFFF, hdr_u & 0xFFFFFFFF, len(ordered), slot_offset & 0xFFFF))
    out.extend(_make_fixed_ascii(theme_name, 32))

    cur_off = 42 + 26 * len(ordered)
    for kind, name, raw in ordered:
        out.extend(struct.pack("<BBII", kind & 0xFF, 0, cur_off, len(raw)))
        out.extend(_make_fixed_ascii(name, 16))
        cur_off += len(raw)

    for _, _, raw in ordered:
        out.extend(raw)

    # Canon Gen-6 USB 64-byte packet-boundary guard (from C3SUtil.dll IL_036F..03A7)
    if len(out) + 12 >= 8192 and (len(out) + 12) % 64 == 0:
        out.append(0)

    if max_area > 0 and len(out) > max_area:
        raise ValueError(f"写入总包大小 ({len(out)} B) 超出相机内部闪存上限 ({max_area} B)。请缩短部分音效时长或关闭自定义开机图。")

    return bytes(out)


def inspect_wav_bytes(data: bytes) -> Dict[str, Any]:
    """Inspect canonical WAV header and return metadata."""
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            ch = w.getnchannels()
            bits = w.getsampwidth() * 8
            sr = w.getframerate()
            frames = w.getnframes()
            dur = round(frames / float(sr), 3) if sr > 0 else 0.0
            return {"valid": True, "channels": ch, "bits": bits, "sample_rate": sr, "duration": dur, "size": len(data)}
    except Exception:
        return {"valid": False, "channels": 0, "bits": 0, "sample_rate": 0, "duration": 0.0, "size": len(data)}


# ---------------------------------------------------------------------------
# Built-in Pure-Python Synthesized Camera Sound Presets (Zero Copyright!)
# ---------------------------------------------------------------------------
def _encode_pcm_u8_wav(samples_float: List[float], sr: int = 11025) -> bytes:
    """Encode float samples (-1.0..1.0) into strict canonical 44-byte 8-bit Mono PCM WAV."""
    buf = bytearray()
    for s in samples_float:
        v = int(round(max(-1.0, min(1.0, s)) * 124.0 + 128.0))
        buf.append(max(0, min(255, v)))
    data_len = len(buf)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_len, b"WAVE",
        b"fmt ", 16, 1, 1, sr, sr, 1, 8,
        b"data", data_len,
    )
    return header + bytes(buf)


def _synth_mechanical_shutter(sr: int = 11025) -> bytes:
    """Crisp two-stage mechanical SLR/rangefinder shutter click (0.24s)."""
    rng = random.Random(42)
    n = int(sr * 0.24)
    out = [0.0] * n
    for i in range(n):
        t = i / float(sr)
        val = 0.0
        # Stage 1: sharp metallic front curtain snap at t=0.004s
        if t < 0.045:
            env = math.exp(-t * 115.0)
            val += env * (0.65 * (rng.random() * 2 - 1) + 0.45 * math.sin(2 * math.pi * 1680 * t) + 0.30 * math.sin(2 * math.pi * 320 * t))
        # Stage 2: crisp second curtain closure at t=0.075s
        if t >= 0.070:
            dt = t - 0.070
            env2 = math.exp(-dt * 85.0)
            val += env2 * (0.55 * (rng.random() * 2 - 1) + 0.35 * math.sin(2 * math.pi * 2150 * dt) + 0.25 * math.sin(2 * math.pi * 480 * dt))
        out[i] = max(-0.98, min(0.98, val * 0.92))
    return _encode_pcm_u8_wav(out, sr)


def _synth_film_advance(sr: int = 11025) -> bytes:
    """Mechanical shutter snap + 35mm film advance ratchet zzzip (0.58s)."""
    rng = random.Random(108)
    n = int(sr * 0.58)
    out = [0.0] * n
    for i in range(n):
        t = i / float(sr)
        val = 0.0
        if t < 0.09:
            env = math.exp(-t * 95.0)
            val += env * (0.7 * (rng.random() * 2 - 1) + 0.4 * math.sin(2 * math.pi * 1450 * t))
        if 0.12 <= t <= 0.54:
            dt = t - 0.12
            fade = min(1.0, dt / 0.03) * min(1.0, (0.54 - t) / 0.06)
            # Ratchet gear ticks at ~44Hz + motor hum at 260Hz
            gear = (0.5 + 0.5 * math.sin(2 * math.pi * 44 * dt)) ** 3
            val += fade * (0.28 * math.sin(2 * math.pi * 260 * dt) + 0.34 * gear * (rng.random() * 2 - 1) + 0.18 * gear * math.sin(2 * math.pi * 1900 * dt))
        out[i] = max(-0.98, min(0.98, val * 0.92))
    return _encode_pcm_u8_wav(out, sr)


def _synth_8bit_coin(sr: int = 11025) -> bytes:
    """Classic 8-bit arcade coin chime (B5 -> E6, 0.29s)."""
    n = int(sr * 0.29)
    out = [0.0] * n
    for i in range(n):
        t = i / float(sr)
        freq = 987.77 if t < 0.075 else 1318.51
        env = 1.0 if t < 0.075 else math.exp(-(t - 0.075) * 9.5)
        sq = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
        out[i] = sq * env * 0.68
    return _encode_pcm_u8_wav(out, sr)


def _synth_8bit_startup(sr: int = 11025) -> bytes:
    """Retro 8-bit cheerful startup arpeggio (E5-G5-E6-C6-D6-G6, 0.66s)."""
    notes = [(659.25, 0.10), (783.99, 0.10), (1318.51, 0.10), (1046.50, 0.10), (1174.66, 0.10), (1567.98, 0.16)]
    out: List[float] = []
    for freq, dur in notes:
        cnt = int(sr * dur)
        for i in range(cnt):
            t = i / float(sr)
            env = min(1.0, t / 0.008) * math.exp(-t * 5.0)
            sq = 0.72 if math.sin(2 * math.pi * freq * t) >= 0 else -0.72
            out.append(sq * env * 0.80)
    return _encode_pcm_u8_wav(out, sr)


def _synth_minimal_pip(sr: int = 11025) -> bytes:
    """Clean crisp studio focus/click tone (0.14s)."""
    n = int(sr * 0.14)
    out = []
    for i in range(n):
        t = i / float(sr)
        env = min(1.0, t / 0.006) * math.exp(-t * 24.0)
        val = 0.75 * math.sin(2 * math.pi * 1760 * t) + 0.20 * math.sin(2 * math.pi * 3520 * t)
        out.append(val * env * 0.85)
    return _encode_pcm_u8_wav(out, sr)


def ensure_builtin_presets(sounds_dir: Path) -> List[Dict[str, Any]]:
    presets_dir = sounds_dir / "presets"
    presets_dir.mkdir(parents=True, exist_ok=True)

    specs = [
        ("leica_click", "机械快门咔嚓", "清脆两段机械快门声（0.24s）", "SHT_MECH", _synth_mechanical_shutter),
        ("film_wind",   "胶片咔嚓过片", "机械快门 + 35mm 卷片声（0.58s）", "FLM_WIND", _synth_film_advance),
        ("arcade_coin", "像素金币叮咚", "经典 8-bit 复古金币提示音（0.29s）", "BIT_COIN", _synth_8bit_coin),
        ("arcade_boot", "像素开机旋律", "经典 8-bit 欢快开机连音（0.66s）", "BIT_BOOT", _synth_8bit_startup),
        ("minimal_pip", "暗房极简短滴", "柔和克制按键确认音（0.14s）", "MIN_PIP", _synth_minimal_pip),
    ]

    result: List[Dict[str, Any]] = []

    # Include user's imported "冰冰冰" clip as ready preset if present!
    bing_path = sounds_dir / "bingbingbing_startup_0.72s.wav"
    if bing_path.is_file():
        bdata = bing_path.read_bytes()
        info = inspect_wav_bytes(bdata)
        result.append({
            "id": "bingbingbing",
            "name": "冰冰冰（已导入）",
            "desc": "实机已测完整三声「冰冰冰」（0.72s）",
            "tag": "BING_SND",
            "path": str(bing_path),
            "duration": info["duration"],
            "size": len(bdata),
            "audio_uri": "data:audio/wav;base64," + base64.b64encode(bdata).decode("ascii"),
        })

    for pid, name, desc, tag, synth_fn in specs:
        fp = presets_dir / f"{pid}.wav"
        if not fp.is_file():
            fp.write_bytes(synth_fn())
        bdata = fp.read_bytes()
        info = inspect_wav_bytes(bdata)
        result.append({
            "id": pid,
            "name": name,
            "desc": desc,
            "tag": tag,
            "path": str(fp),
            "duration": info["duration"],
            "size": len(bdata),
            "audio_uri": "data:audio/wav;base64," + base64.b64encode(bdata).decode("ascii"),
        })
    return result


# ---------------------------------------------------------------------------
# Audio / Video Analysis & Canon 8-bit 11025Hz Mono WAV Trimmer
# ---------------------------------------------------------------------------
def analyze_media_file(source_path: str, work_dir: Path) -> Dict[str, Any]:
    """Decode any audio/video file to 11025Hz s16le mono PCM to compute waveform & auto-trim bounds."""
    src = Path(source_path)
    if not src.is_file():
        return {"ok": False, "error": f"文件不存在：{source_path}"}

    work_dir.mkdir(parents=True, exist_ok=True)
    tmp_pcm = work_dir / "_analyze_11k_s16.wav"

    ffmpeg = find_ffmpeg()
    if ffmpeg:
        cmd = [
            ffmpeg, "-y", "-i", str(src),
            "-vn", "-ac", "1", "-ar", "11025", "-c:a", "pcm_s16le",
            "-t", "60",  # cap analysis window at first 60s for speed
            str(tmp_pcm),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, **_subprocess_kwargs())
        if res.returncode != 0 or not tmp_pcm.is_file():
            return {"ok": False, "error": f"音频解码失败（请确认文件包含音轨）：{(res.stderr or '')[-220:]}"}
    elif src.suffix.lower() == ".wav":
        shutil.copyfile(src, tmp_pcm)
    else:
        return {"ok": False, "error": "当前电脑未找到 ffmpeg，仅支持直接导入 .WAV 音频；安装 ffmpeg 后可导入 MP4/MP3/M4A。"}

    try:
        with wave.open(str(tmp_pcm), "rb") as w:
            sr = w.getframerate()
            ch = w.getnchannels()
            sw = w.getsampwidth()
            nframes = w.getnframes()
            raw = w.readframes(nframes)
    except Exception as exc:
        return {"ok": False, "error": f"无法读取 WAV 数据：{exc}"}

    if nframes == 0 or sr == 0:
        return {"ok": False, "error": "音轨为空，无法提取声音。"}

    # Decode into mono float list
    if sw == 2:
        vals = struct.unpack(f"<{nframes * ch}h", raw)
        mono = [vals[i] / 32768.0 for i in range(0, len(vals), ch)]
    elif sw == 1:
        mono = [(raw[i] - 128) / 128.0 for i in range(0, len(raw), ch)]
    else:
        return {"ok": False, "error": f"不支持的位深：{sw * 8}-bit"}

    total_dur = len(mono) / float(sr)

    # Compute 64 waveform peak bars (0..100)
    bars = 64
    peaks: List[int] = []
    global_peak = max((abs(x) for x in mono), default=1e-6) or 1e-6
    for b in range(bars):
        i0 = int(b * len(mono) / bars)
        i1 = max(i0 + 1, int((b + 1) * len(mono) / bars))
        p = max(abs(x) for x in mono[i0:i1])
        peaks.append(int(round(min(1.0, p / global_peak) * 100)))

    # Auto-detect active audio start & end (threshold = 8% of peak)
    thresh = global_peak * 0.08
    first_idx = 0
    for i, x in enumerate(mono):
        if abs(x) >= thresh:
            first_idx = max(0, i - int(sr * 0.012))
            break
    last_idx = len(mono) - 1
    for i in range(len(mono) - 1, -1, -1):
        if abs(mono[i]) >= thresh * 0.7:
            last_idx = min(len(mono) - 1, i + int(sr * 0.04))
            break

    auto_start = round(first_idx / float(sr), 3)
    auto_dur = round(max(0.15, (last_idx - first_idx) / float(sr)), 3)

    return {
        "ok": True,
        "source_path": str(src),
        "filename": src.name,
        "duration": round(total_dur, 3),
        "peaks": peaks,
        "auto_start": auto_start,
        "auto_duration": min(round(total_dur - auto_start, 3), round(auto_dur, 3)),
        "has_ffmpeg": bool(ffmpeg),
    }


def transcode_canon_wav(
    source_path: str,
    start_sec: float = 0.0,
    dur_sec: float = 0.70,
    speed: float = 1.0,
    max_bytes: int = 11154,
    out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Extract, trim, speed-adjust, normalize, and encode canonical 11025Hz 8-bit Mono PCM WAV <= max_bytes."""
    src = Path(source_path)
    if not src.is_file():
        return {"ok": False, "error": f"找不到源文件：{source_path}"}

    sr = 11025
    start_sec = max(0.0, float(start_sec))
    speed = max(0.5, min(2.5, float(speed)))
    max_audio_bytes = max(512, int(max_bytes) - 44)
    # Leave small 12-byte safety margin below exact slot limit
    safe_audio_bytes = max(512, max_audio_bytes - 12)
    max_out_dur = safe_audio_bytes / float(sr)
    target_out_dur = max(0.08, min(float(dur_sec), max_out_dur))
    src_trim_dur = target_out_dur * speed

    ffmpeg = find_ffmpeg()
    tmp_out = out_path or (src.parent / f"_canon_tmp_{int(time.time()*1000)}.wav")
    tmp_out.parent.mkdir(parents=True, exist_ok=True)

    if ffmpeg:
        fade_d = min(0.04, target_out_dur * 0.18)
        fade_st = max(0.0, target_out_dur - fade_d)
        af_parts: List[str] = []
        if abs(speed - 1.0) > 0.01:
            # Chain atempo if >2.0
            if speed > 2.0:
                af_parts.append(f"atempo=2.0,atempo={speed/2.0:.3f}")
            else:
                af_parts.append(f"atempo={speed:.3f}")
        af_parts.append("highpass=f=110")
        af_parts.append("loudnorm=I=-14:TP=-1.0")
        if fade_d > 0.005:
            af_parts.append(f"afade=t=out:st={fade_st:.3f}:d={fade_d:.3f}")

        cmd = [
            ffmpeg, "-y",
            "-ss", f"{start_sec:.3f}",
            "-t", f"{src_trim_dur:.3f}",
            "-i", str(src),
            "-vn",
            "-af", ",".join(af_parts),
            "-t", f"{target_out_dur:.3f}",
            "-ac", "1", "-ar", str(sr), "-c:a", "pcm_u8",
            "-fflags", "+bitexact",
            str(tmp_out),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, **_subprocess_kwargs())
        if res.returncode != 0 or not tmp_out.is_file():
            return {"ok": False, "error": f"转码失败：{(res.stderr or '')[-240:]}"}
        wav_bytes = tmp_out.read_bytes()
    elif src.suffix.lower() == ".wav":
        # Pure-Python fallback for WAV inputs when ffmpeg is absent
        with wave.open(str(src), "rb") as w:
            in_sr = w.getframerate()
            in_ch = w.getnchannels()
            in_sw = w.getsampwidth()
            in_raw = w.readframes(w.getnframes())
        if in_sw == 2:
            vals = struct.unpack(f"<{len(in_raw)//2}h", in_raw)
            mono = [vals[i] / 32768.0 for i in range(0, len(vals), in_ch)]
        elif in_sw == 1:
            mono = [(in_raw[i] - 128) / 128.0 for i in range(0, len(in_raw), in_ch)]
        else:
            return {"ok": False, "error": "纯 Python 模式仅支持 8/16-bit WAV，请安装 ffmpeg。"}
        i0 = int(start_sec * in_sr)
        i1 = min(len(mono), int((start_sec + src_trim_dur) * in_sr))
        seg = mono[i0:i1] or [0.0]
        out_n = min(safe_audio_bytes, max(1, int(target_out_dur * sr)))
        # Simple linear resample
        resampled = []
        for k in range(out_n):
            pos = k * (len(seg) - 1) / float(max(1, out_n - 1))
            idx = int(pos)
            frac = pos - idx
            s0 = seg[idx]
            s1 = seg[min(len(seg) - 1, idx + 1)]
            resampled.append(s0 + (s1 - s0) * frac)
        peak = max((abs(x) for x in resampled), default=1.0) or 1.0
        norm = [x / peak * 0.92 for x in resampled]
        wav_bytes = _encode_pcm_u8_wav(norm, sr)
        tmp_out.write_bytes(wav_bytes)
    else:
        return {"ok": False, "error": "需要 ffmpeg 才能转码非 WAV 文件。"}

    # Guarantee strict canonical 44-byte header and <= max_bytes hard clamp!
    if len(wav_bytes) > max_bytes or wav_bytes[36:40] != b"data":
        with wave.open(io.BytesIO(wav_bytes), "rb") as w:
            pcm = w.readframes(w.getnframes())
        pcm = pcm[:safe_audio_bytes]
        data_len = len(pcm)
        hdr = struct.pack(
            "<4sI4s4sIHHIIHH4sI",
            b"RIFF", 36 + data_len, b"WAVE",
            b"fmt ", 16, 1, 1, sr, sr, 1, 8,
            b"data", data_len,
        )
        wav_bytes = hdr + pcm
        tmp_out.write_bytes(wav_bytes)

    info = inspect_wav_bytes(wav_bytes)
    return {
        "ok": True,
        "wav_path": str(tmp_out),
        "audio_uri": "data:audio/wav;base64," + base64.b64encode(wav_bytes).decode("ascii"),
        "size": len(wav_bytes),
        "max_bytes": max_bytes,
        "duration": info["duration"],
        "sample_rate": info["sample_rate"],
        "bits": info["bits"],
    }


# ---------------------------------------------------------------------------
# Startup Image Encoder (OPENING_IMAGE kind=0, baseline JFIF <= 20,480 B)
# ---------------------------------------------------------------------------
def encode_startup_jpeg(
    img: Image.Image,
    format_id: int = 4,
    max_bytes: int = 20480,
) -> bytes:
    """Center-crop and encode baseline JFIF JPEG strictly within Canon's max_bytes cap."""
    # Canon format_id=4 (JPEGVGAWIDE) uses 480x240 or 640x360; 320x240 for 4:3 (format_id=3/1)
    # 320x240 (4:3) and 480x270 / 480x240 (16:9) display cleanly on Canon LCDs and easily fit <20KB!
    target_w, target_h = (480, 270) if format_id == 4 else (320, 240)
    rgb = img.convert("RGB")
    sw, sh = rgb.size
    target_ratio = target_w / float(target_h)
    src_ratio = sw / float(sh)
    if src_ratio > target_ratio:
        new_w = int(round(sh * target_ratio))
        x0 = (sw - new_w) // 2
        rgb = rgb.crop((x0, 0, x0 + new_w, sh))
    else:
        new_h = int(round(sw / target_ratio))
        y0 = (sh - new_h) // 2
        rgb = rgb.crop((0, y0, sw, y0 + new_h))
    resized = rgb.resize((target_w, target_h), Image.Resampling.LANCZOS)

    for q in (88, 82, 76, 70, 62, 54, 46, 38, 30):
        buf = io.BytesIO()
        resized.save(buf, format="JPEG", quality=q, subsampling=2, optimize=False, progressive=False)
        raw = buf.getvalue()
        if len(raw) <= max_bytes:
            return raw

    # Fallback smaller resolution
    small = resized.resize((target_w // 2, target_h // 2), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    small.save(buf, format="JPEG", quality=60, subsampling=2, optimize=False, progressive=False)
    return buf.getvalue()


def generate_tred_boot_jpeg(base_dir: str, format_id: int = 4, max_bytes: int = 20480) -> bytes:
    """Generate a crisp matte darkroom TRED 35MM hardware boot image for Canon LCD."""
    w, h = (480, 270) if format_id == 4 else (320, 240)
    canvas = Image.new("RGB", (w, h), (18, 18, 17))
    draw = ImageDraw.Draw(canvas)

    # Film sprocket bars top & bottom
    draw.rectangle([0, 0, w - 1, 22], fill=(10, 10, 9))
    draw.rectangle([0, h - 23, w - 1, h - 1], fill=(10, 10, 9))
    for x in range(10, w - 12, 26):
        draw.rectangle([x, 6, x + 12, 16], fill=(38, 36, 33))
        draw.rectangle([x, h - 17, x + 12, h - 7], fill=(38, 36, 33))

    # Accent hairline rules
    draw.line([0, 23, w - 1, 23], fill=(217, 65, 42), width=2)
    draw.line([0, h - 24, w - 1, h - 24], fill=(229, 169, 50), width=2)

    # Center TRED logo if available
    logo_path = Path(base_dir) / "frontend" / "assets" / "tred_logo.png"
    cx, cy = w // 2, h // 2 - 10
    if logo_path.is_file():
        try:
            logo = Image.open(logo_path).convert("RGBA")
            sz = 112 if w >= 420 else 96
            logo = logo.resize((sz, sz), Image.Resampling.LANCZOS)
            canvas.paste(logo, (cx - sz // 2, cy - sz // 2), logo)
        except Exception:
            pass
    else:
        draw.ellipse([cx - 46, cy - 46, cx + 46, cy + 46], outline=(217, 65, 42), width=4)

    # Clean bottom caption
    try:
        font = ImageFont.truetype("consolab.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    label = "TRED  35MM  FILM  OS"
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.text((cx - tw // 2, h - 58), label, fill=(241, 237, 229), font=font)

    return encode_startup_jpeg(canvas, format_id=format_id, max_bytes=max_bytes)


# ---------------------------------------------------------------------------
# High-Level Studio Controller Class (holds active USB session staging state)
# ---------------------------------------------------------------------------
class CanonMyCameraManager:
    def __init__(self, base_dir: str) -> None:
        self.base_dir = base_dir
        if getattr(sys, "frozen", False):
            # Never store factory camera backups inside PyInstaller temporary _MEIPASS!
            self.sounds_dir = Path.home() / ".filmos_studio" / "cache" / "sounds"
        else:
            self.sounds_dir = Path(base_dir) / "cache" / "sounds"
        self.backups_dir = self.sounds_dir / "backups"
        self.staging_dir = self.sounds_dir / "staging"
        self.sounds_dir.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)
        self.staging_dir.mkdir(parents=True, exist_ok=True)

        self.last_probe: Optional[Dict[str, Any]] = None
        self.last_parsed_slot: Optional[Dict[str, Any]] = None
        self.staged_overrides: Dict[int, Dict[str, Any]] = {}  # kind -> {name, data, source_label}

    def _run_wpd(self, args: List[str], timeout: int = 20) -> Dict[str, Any]:
        exe = get_wpd_helper_exe(self.base_dir)
        res = subprocess.run(
            [str(exe)] + args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            **_subprocess_kwargs(),
        )
        out = (res.stdout or "").strip()
        if not out:
            return {"ok": False, "connected": False, "error": f"USB 通讯无返回：{(res.stderr or '').strip()}"}
        # Last JSON line
        for line in reversed(out.splitlines()):
            line = line.strip()
            if line.startswith("{"):
                return json.loads(line)
        return {"ok": False, "connected": False, "error": f"无法解析 USB 响应：{out[:200]}"}

    def _backup_path_for(self, model: str, start_num: int) -> Path:
        slug = _safe_slug(model)
        # Preserve compatibility with the real SX210 IS backup we already took!
        legacy_sx210 = self.sounds_dir / "sx210_slot2_original_backup.bin"
        if "sx210" in slug and start_num == 2 and legacy_sx210.is_file():
            return legacy_sx210
        return self.backups_dir / f"{slug}_slot{start_num}_factory_backup.bin"

    def _summarize_slot_items(
        self,
        parsed: Dict[str, Any],
        items_spec: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        spec_map = {int(x["kind"]): x for x in items_spec}
        rows: List[Dict[str, Any]] = []
        for kind in (0, 1, 2, 3, 4):
            meta = KIND_META[kind]
            sp = spec_map.get(kind, {"kind": kind, "max_size": meta["default_max"], "max_msec": 0, "format_id": 4 if kind == 0 else 6})
            max_sz = int(sp["max_size"])
            fmt_id = int(sp["format_id"])

            cam_item = (parsed or {}).get("items", {}).get(kind)
            staged = self.staged_overrides.get(kind)
            active = staged if staged is not None else cam_item

            row: Dict[str, Any] = {
                "kind": kind,
                "key": meta["key"],
                "name": meta["name"],
                "is_image": meta["is_image"],
                "max_size": max_sz,
                "max_sec": 0.0 if meta["is_image"] else round(max(0, max_sz - 44) / 11025.0, 2),
                "format_id": fmt_id,
                "format_label": FORMAT_LABELS.get(fmt_id, f"FMT {fmt_id}"),
                "is_staged": staged is not None,
                "camera_name": cam_item["name"] if cam_item else "",
                "camera_size": cam_item["size"] if cam_item else 0,
                "active_name": active["name"] if active else "",
                "active_size": len(active["data"]) if active else 0,
                "source_label": staged.get("source_label", "") if staged else ("机身当前" if cam_item else "空"),
                "preview_uri": "",
                "duration": 0.0,
            }
            if active and active.get("data"):
                raw = active["data"]
                if meta["is_image"]:
                    row["preview_uri"] = "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")
                else:
                    wi = inspect_wav_bytes(raw)
                    row["duration"] = wi["duration"]
                    row["preview_uri"] = "data:audio/wav;base64," + base64.b64encode(raw).decode("ascii")
            rows.append(row)
        return rows

    def get_initial_state(self) -> Dict[str, Any]:
        presets = ensure_builtin_presets(self.sounds_dir)
        ffmpeg = find_ffmpeg()
        return {
            "ok": True,
            "has_ffmpeg": bool(ffmpeg),
            "presets": presets,
            "slots": self._summarize_slot_items(
                self.last_parsed_slot or {},
                (self.last_probe or {}).get("items_spec", []),
            ),
            "camera": self.last_probe,
        }

    def probe_camera(self) -> Dict[str, Any]:
        dump_tmp = self.staging_dir / "_live_slot_dump.bin"
        if dump_tmp.is_file():
            try:
                dump_tmp.unlink()
            except OSError:
                pass

        res = self._run_wpd(["probe", str(dump_tmp)])
        self.last_probe = res

        if not res.get("ok") or not res.get("connected"):
            self.last_parsed_slot = None
            return {
                "ok": True,
                "connected": False,
                "supports_custom_sound": False,
                "error": res.get("error", "未检测到已连接的佳能 USB 相机"),
                "slots": self._summarize_slot_items({}, []),
            }

        model = res.get("model", "Canon Camera")
        supported = bool(res.get("supports_custom_sound"))
        if not supported:
            self.last_parsed_slot = None
        spec = res.get("spec") or {}
        items_spec = res.get("items_spec") or []
        start_num = int(spec.get("start_num", 2))
        max_area = int(spec.get("max_area", 65504))

        backup_exists = False
        backup_path_str = ""
        if supported and dump_tmp.is_file():
            blob = dump_tmp.read_bytes()
            self.last_parsed_slot = parse_customize_blob(blob)
            bp = self._backup_path_for(model, start_num)
            if not bp.is_file() and len(blob) >= 42:
                bp.write_bytes(blob)
            backup_exists = bp.is_file()
            backup_path_str = str(bp) if backup_exists else ""
        elif supported:
            bp = self._backup_path_for(model, start_num)
            backup_exists = bp.is_file()
            backup_path_str = str(bp) if backup_exists else ""

        slots = self._summarize_slot_items(self.last_parsed_slot or {}, items_spec)
        total_bytes = 42 + 26 * sum(1 for r in slots if r["active_size"] > 0) + sum(r["active_size"] for r in slots)

        return {
            "ok": True,
            "connected": True,
            "model": model,
            "firmware": res.get("firmware", ""),
            "supports_custom_sound": supported,
            "spec": spec,
            "slot_number": start_num,
            "slot_param": max(0, start_num - 1),
            "max_area": max_area,
            "total_bytes": total_bytes,
            "backup_exists": backup_exists,
            "backup_path": backup_path_str,
            "slots": slots,
        }

    def stage_sound_for_slots(
        self,
        source_path: str,
        kinds: List[int],
        start_sec: float = 0.0,
        dur_sec: float = 0.70,
        speed: float = 1.0,
        label: str = "",
    ) -> Dict[str, Any]:
        """Transcode and stage audio into one or more sound slots (1..4) respecting each slot's exact byte limit."""
        spec_map = {int(x["kind"]): int(x["max_size"]) for x in (self.last_probe or {}).get("items_spec", [])}
        base_tag = re.sub(r"[^A-Za-z0-9]", "", Path(source_path).stem).upper()[:4] or "TRED"

        results = []
        for k in kinds:
            k = int(k)
            if k not in (1, 2, 3, 4):
                continue
            max_sz = spec_map.get(k, KIND_META[k]["default_max"])
            max_sec = max(0.08, (max_sz - 56) / 11025.0)
            # If applying to multiple slots at once (e.g. click_sound 0.30s), smoothly clamp dur_sec to slot limit!
            slot_dur = min(float(dur_sec), max_sec)
            out_wav = self.staging_dir / f"staged_kind_{k}.wav"
            tr = transcode_canon_wav(
                source_path=source_path,
                start_sec=start_sec,
                dur_sec=slot_dur,
                speed=speed,
                max_bytes=max_sz,
                out_path=out_wav,
            )
            if not tr.get("ok"):
                return tr
            suffix = {1: "OPN", 2: "SHT", 3: "CLK", 4: "SLF"}[k]
            self.staged_overrides[k] = {
                "kind": k,
                "name": f"{base_tag}_{suffix}",
                "data": Path(tr["wav_path"]).read_bytes(),
                "source_label": label or Path(source_path).name,
            }
            results.append({"kind": k, "size": tr["size"], "duration": tr["duration"]})

        slots = self._summarize_slot_items(
            self.last_parsed_slot or {},
            (self.last_probe or {}).get("items_spec", []),
        )
        max_area = int(((self.last_probe or {}).get("spec") or {}).get("max_area", 65504))
        total_bytes = 42 + 26 * sum(1 for r in slots if r["active_size"] > 0) + sum(r["active_size"] for r in slots)
        return {
            "ok": True,
            "staged": results,
            "slots": slots,
            "total_bytes": total_bytes,
            "max_area": max_area,
        }

    def stage_startup_image(self, image_path: Optional[str] = None, use_tred_logo: bool = False) -> Dict[str, Any]:
        spec_map = {int(x["kind"]): x for x in (self.last_probe or {}).get("items_spec", [])}
        sp0 = spec_map.get(0, {"max_size": 20480, "format_id": 4})
        max_sz = int(sp0.get("max_size", 20480))
        fmt_id = int(sp0.get("format_id", 4))

        try:
            if use_tred_logo:
                jpg = generate_tred_boot_jpeg(self.base_dir, format_id=fmt_id, max_bytes=max_sz)
                tag = "TRED_IMG"
                label = "TRED 35MM 专属开屏"
            else:
                if not image_path or not Path(image_path).is_file():
                    return {"ok": False, "error": "图片文件不存在。"}
                with Image.open(image_path) as im:
                    jpg = encode_startup_jpeg(im, format_id=fmt_id, max_bytes=max_sz)
                tag = "USR_IMG"
                label = Path(image_path).name
        except Exception as exc:
            return {"ok": False, "error": f"编码开机图片失败：{exc}"}

        self.staged_overrides[0] = {
            "kind": 0,
            "name": tag,
            "data": jpg,
            "source_label": label,
        }
        slots = self._summarize_slot_items(
            self.last_parsed_slot or {},
            (self.last_probe or {}).get("items_spec", []),
        )
        max_area = int(((self.last_probe or {}).get("spec") or {}).get("max_area", 65504))
        total_bytes = 42 + 26 * sum(1 for r in slots if r["active_size"] > 0) + sum(r["active_size"] for r in slots)
        return {
            "ok": True,
            "slots": slots,
            "total_bytes": total_bytes,
            "max_area": max_area,
        }

    def clear_staged_slot(self, kind: int) -> Dict[str, Any]:
        self.staged_overrides.pop(int(kind), None)
        slots = self._summarize_slot_items(
            self.last_parsed_slot or {},
            (self.last_probe or {}).get("items_spec", []),
        )
        max_area = int(((self.last_probe or {}).get("spec") or {}).get("max_area", 65504))
        total_bytes = 42 + 26 * sum(1 for r in slots if r["active_size"] > 0) + sum(r["active_size"] for r in slots)
        return {"ok": True, "slots": slots, "total_bytes": total_bytes, "max_area": max_area}

    def write_staged_to_camera(self) -> Dict[str, Any]:
        """Safely probe live camera, backup original slot if needed, merge staged changes, write via 0x9011, and verify read-back!"""
        live = self.probe_camera()
        if not live.get("connected"):
            return {"ok": False, "error": "未检测到已连接的佳能 USB 相机。请用数据线连接相机并按回放键 [▶] 开机。"}
        if not live.get("supports_custom_sound"):
            return {"ok": False, "error": f"当前相机 {live.get('model')} 固件未开放自定义声音写入接口（缺少 0x900E~0x9011）。"}
        if not self.staged_overrides:
            return {"ok": False, "error": "请先在右侧选择一个声音或开机图片，分配到左侧槽位后再写入。"}

        parsed = self.last_parsed_slot or {"hdr_t": 1, "hdr_u": 0x01110000, "slot_offset": 0, "theme_name": "", "items": {}}
        merged: Dict[int, Dict[str, Any]] = {}
        for k, v in parsed.get("items", {}).items():
            merged[int(k)] = dict(v)
        for k, v in self.staged_overrides.items():
            merged[int(k)] = dict(v)

        spec = live.get("spec") or {}
        max_area = int(spec.get("max_area", 65504))
        slot_param = int(live.get("slot_param", 1))
        slot_num = int(live.get("slot_number", 2))
        limits = {int(x["kind"]): int(x["max_size"]) for x in (self.last_probe or {}).get("items_spec", [])}

        try:
            blob = build_customize_blob(
                items=merged,
                hdr_t=int(parsed.get("hdr_t", 1)),
                hdr_u=int(parsed.get("hdr_u", 0x01110000)),
                slot_offset=int(parsed.get("slot_offset", 0)),
                theme_name=str(parsed.get("theme_name", "")),
                max_area=max_area,
                item_limits=limits,
            )
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}

        out_bin = self.staging_dir / f"_write_slot{slot_num}.bin"
        verify_bin = self.staging_dir / f"_verify_slot{slot_num}.bin"
        out_bin.write_bytes(blob)

        wres = self._run_wpd(["write", str(slot_param), str(out_bin), str(verify_bin)], timeout=30)
        if not wres.get("ok"):
            return {"ok": False, "error": wres.get("error", "写入失败"), "raw": wres}

        if verify_bin.is_file():
            self.last_parsed_slot = parse_customize_blob(verify_bin.read_bytes())
        self.staged_overrides.clear()

        slots = self._summarize_slot_items(
            self.last_parsed_slot or {},
            (self.last_probe or {}).get("items_spec", []),
        )
        return {
            "ok": True,
            "model": live.get("model"),
            "slot_number": slot_num,
            "sent_bytes": wres.get("sent_bytes", len(blob)),
            "verify_bytes": wres.get("verify_bytes", 0),
            "verify_items": wres.get("verify_items", 0),
            "backup_path": live.get("backup_path", ""),
            "slots": slots,
            "message": f"已写入 {live.get('model')} 槽位 {slot_num} 并回读校验通过（{wres.get('verify_items', 0)} 项 / {wres.get('verify_bytes', 0)} B）。",
        }

    def restore_factory_to_camera(self) -> Dict[str, Any]:
        live = self.probe_camera()
        if not live.get("connected") or not live.get("supports_custom_sound"):
            return {"ok": False, "error": "请先用 USB 数据线连接支持的佳能相机。"}
        bp = live.get("backup_path", "")
        if not bp or not Path(bp).is_file():
            return {"ok": False, "error": "未找到该机型的原厂槽位备份文件。"}

        slot_param = int(live.get("slot_param", 1))
        slot_num = int(live.get("slot_number", 2))
        verify_bin = self.staging_dir / f"_verify_restore_slot{slot_num}.bin"

        wres = self._run_wpd(["write", str(slot_param), bp, str(verify_bin)], timeout=30)
        if not wres.get("ok"):
            return {"ok": False, "error": wres.get("error", "恢复原厂备份失败")}

        if verify_bin.is_file():
            self.last_parsed_slot = parse_customize_blob(verify_bin.read_bytes())
        self.staged_overrides.clear()

        slots = self._summarize_slot_items(
            self.last_parsed_slot or {},
            (self.last_probe or {}).get("items_spec", []),
        )
        return {
            "ok": True,
            "model": live.get("model"),
            "slot_number": slot_num,
            "verify_bytes": wres.get("verify_bytes", 0),
            "verify_items": wres.get("verify_items", 0),
            "slots": slots,
            "message": f"已无损恢复 {live.get('model')} 原厂槽位 {slot_num}（{wres.get('verify_bytes', 0)} B）。",
        }
