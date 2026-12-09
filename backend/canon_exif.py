"""
Pure-Python Canon JPEG EXIF & MakerNotes fingerprint parser.
Extracts CanonModelID (0x0010) and FirmwareRevision (0x001E) to lock the exact CHDK build
without requiring users to guess their firmware sub-version.
"""
from __future__ import annotations

import os
import re
import struct
from dataclasses import asdict, dataclass
from typing import Any, Dict, Optional, Tuple


@dataclass
class CanonExifResult:
    ok: bool
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    source_file: str = ""
    make: str = ""
    model: str = ""
    datetime: str = ""
    image_type: str = ""
    firmware_str: str = ""
    model_id: Optional[int] = None
    model_id_hex: str = ""
    firmware_rev_raw: Optional[int] = None
    firmware_rev_hex: str = ""
    firmware_short: str = ""   # e.g. "100c"
    firmware_display: str = "" # e.g. "1.00C"

    def to_dict(self) -> dict:
        return asdict(self)


def decode_firmware_revision(rev_raw: int) -> Tuple[str, str]:
    """
    Decode Canon MakerNote 0x001E FirmwareRevision integer into CHDK short & display format.
    Example:
      0x01000300 -> ("100c", "1.00C")
      0x01010100 -> ("101a", "1.01A")
      0x01000000 -> ("100",  "1.00")
    """
    major = (rev_raw >> 24) & 0xFF
    minor = (rev_raw >> 16) & 0xFF
    sub = (rev_raw >> 8) & 0xFF
    if major > 9 or minor > 99:
        return ("", "")
    letter = ""
    if 1 <= sub <= 26:
        letter = chr(ord("a") + sub - 1)
    short = f"{major}{minor:02d}{letter}"
    disp = f"{major}.{minor:02d}{letter.upper()}"
    return (short, disp)


def _find_exif_payload(data: bytes) -> Optional[bytes]:
    """Walk JPEG markers to locate the APP1 Exif TIFF header cleanly."""
    if len(data) < 4 or data[0:2] != b"\xFF\xD8":
        return None
    pos = 2
    n = len(data)
    while pos + 4 <= n:
        if data[pos] != 0xFF:
            pos += 1
            continue
        while pos < n and data[pos] == 0xFF:
            pos += 1
        if pos >= n:
            break
        marker = data[pos]
        pos += 1
        if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
            continue
        if marker == 0xDA:  # Start of Scan - stop scanning metadata
            break
        if pos + 2 > n:
            break
        seg_len = struct.unpack_from(">H", data, pos)[0]
        if seg_len < 2 or pos + seg_len > n:
            break
        seg_data = data[pos + 2 : pos + seg_len]
        if marker == 0xE1 and seg_data.startswith(b"Exif\x00\x00"):
            return seg_data[6:]
        pos += seg_len
    return None


def _read_ifd(buf: bytes, offset: int, endian: str) -> Dict[int, Tuple[int, int, int, int]]:
    if offset < 0 or offset + 2 > len(buf):
        return {}
    count = struct.unpack_from(endian + "H", buf, offset)[0]
    tags: Dict[int, Tuple[int, int, int, int]] = {}
    for i in range(count):
        entry_off = offset + 2 + i * 12
        if entry_off + 12 > len(buf):
            break
        tag, typ, cnt, val_off = struct.unpack_from(endian + "HHII", buf, entry_off)
        tags[tag] = (typ, cnt, val_off, entry_off + 8)
    return tags


def _get_tag_value(buf: bytes, endian: str, entry: Tuple[int, int, int, int]) -> Any:
    typ, cnt, val_off, inline_pos = entry
    type_sizes = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8}
    unit = type_sizes.get(typ, 1)
    size = unit * cnt
    if size <= 0 or size > 65536:
        return None
    off = inline_pos if size <= 4 else val_off
    if off < 0 or off + size > len(buf):
        return None
    raw = buf[off : off + size]
    if typ == 2:
        return raw.split(b"\x00", 1)[0].decode("latin1", errors="replace").strip()
    if typ == 4 and cnt == 1:
        return struct.unpack_from(endian + "I", raw, 0)[0]
    if typ == 9 and cnt == 1:
        return struct.unpack_from(endian + "i", raw, 0)[0]
    if typ == 3 and cnt == 1:
        return struct.unpack_from(endian + "H", raw, 0)[0]
    return raw


def parse_canon_jpeg(filepath: str) -> CanonExifResult:
    """Parse a Canon original JPEG file and return exact model + firmware fingerprint."""
    if not filepath or not os.path.isfile(filepath):
        return CanonExifResult(
            ok=False,
            error_code="FILE_NOT_FOUND",
            error_message="找不到指定的照片文件。",
            source_file=filepath or "",
        )

    try:
        with open(filepath, "rb") as f:
            header = f.read(262144)  # 256KB covers all JPEG EXIF + MakerNotes
    except OSError as exc:
        return CanonExifResult(
            ok=False,
            error_code="READ_ERROR",
            error_message=f"读取照片失败：{exc}",
            source_file=filepath,
        )

    if len(header) < 4 or header[0:2] != b"\xFF\xD8":
        return CanonExifResult(
            ok=False,
            error_code="NOT_JPEG",
            error_message="所选文件不是有效的 JPEG 照片，请拖入相机直出的 .JPG 原图。",
            source_file=filepath,
        )

    tiff = _find_exif_payload(header)
    if not tiff or len(tiff) < 8:
        return CanonExifResult(
            ok=False,
            error_code="NO_EXIF",
            error_message="该照片缺少 EXIF 元数据（可能经微信、QQ 或修图软件压缩），请直接提供相机拍摄的原始 JPG！",
            source_file=filepath,
        )

    if tiff[:2] == b"II":
        endian = "<"
    elif tiff[:2] == b"MM":
        endian = ">"
    else:
        return CanonExifResult(
            ok=False,
            error_code="BAD_TIFF",
            error_message="EXIF 头部格式损坏，请换一张相机直出原图。",
            source_file=filepath,
        )

    ifd0_off = struct.unpack_from(endian + "I", tiff, 4)[0]
    ifd0 = _read_ifd(tiff, ifd0_off, endian)

    make = str(_get_tag_value(tiff, endian, ifd0[0x010F]) or "") if 0x010F in ifd0 else ""
    model = str(_get_tag_value(tiff, endian, ifd0[0x0110]) or "") if 0x0110 in ifd0 else ""
    dt = str(_get_tag_value(tiff, endian, ifd0[0x0132]) or "") if 0x0132 in ifd0 else ""

    if "canon" not in make.lower():
        return CanonExifResult(
            ok=False,
            error_code="NOT_CANON",
            error_message=f"检测到制造商为「{make or '未知'} / {model or '未知'}」，当前仅支持佳能（Canon）PowerShot / IXUS 系列。",
            source_file=filepath,
            make=make,
            model=model,
            datetime=dt,
        )

    if 0x8769 not in ifd0:
        return CanonExifResult(
            ok=False,
            error_code="NO_EXIF_IFD",
            error_message="照片缺少 ExifIFD，请使用未压缩的佳能相机原图。",
            source_file=filepath,
            make=make,
            model=model,
        )

    exif_off = _get_tag_value(tiff, endian, ifd0[0x8769])
    if not isinstance(exif_off, int):
        return CanonExifResult(
            ok=False,
            error_code="BAD_EXIF_IFD",
            error_message="ExifIFD 偏移异常。",
            source_file=filepath,
            make=make,
            model=model,
        )

    exif_ifd = _read_ifd(tiff, exif_off, endian)
    if 0x927C not in exif_ifd:
        return CanonExifResult(
            ok=False,
            error_code="COMPRESSED_NO_MAKERNOTE",
            error_message="该佳能照片的 MakerNotes 厂商指纹已被剥离（常见于社交软件转发或二次保存），请直接用 SD 卡里的相机原图！",
            source_file=filepath,
            make=make,
            model=model,
            datetime=dt,
        )

    _mn_typ, _mn_cnt, mn_off, _mn_in = exif_ifd[0x927C]
    mn_ifd = _read_ifd(tiff, mn_off, endian)

    image_type = str(_get_tag_value(tiff, endian, mn_ifd[0x0006]) or "") if 0x0006 in mn_ifd else ""
    fw_str = str(_get_tag_value(tiff, endian, mn_ifd[0x0007]) or "") if 0x0007 in mn_ifd else ""
    model_id = _get_tag_value(tiff, endian, mn_ifd[0x0010]) if 0x0010 in mn_ifd else None
    fw_rev = _get_tag_value(tiff, endian, mn_ifd[0x001E]) if 0x001E in mn_ifd else None

    if not isinstance(model_id, int):
        model_id = None
    if not isinstance(fw_rev, int):
        fw_rev = None

    fw_short, fw_disp = ("", "")
    if fw_rev is not None:
        fw_short, fw_disp = decode_firmware_revision(fw_rev)
    if not fw_short and fw_str:
        m = re.search(r"(\d+)\.(\d{2})([a-zA-Z]?)", fw_str)
        if m:
            fw_short = f"{m.group(1)}{m.group(2)}{m.group(3).lower()}"
            fw_disp = f"{m.group(1)}.{m.group(2)}{m.group(3).upper()}"

    if not model and not model_id:
        return CanonExifResult(
            ok=False,
            error_code="UNKNOWN_CAMERA",
            error_message="无法从该图片提取佳能机型编号。",
            source_file=filepath,
        )

    return CanonExifResult(
        ok=True,
        source_file=filepath,
        make=make,
        model=model,
        datetime=dt,
        image_type=image_type,
        firmware_str=fw_str,
        model_id=model_id,
        model_id_hex=f"0x{model_id:08X}" if model_id is not None else "",
        firmware_rev_raw=fw_rev,
        firmware_rev_hex=f"0x{fw_rev:08X}" if fw_rev is not None else "",
        firmware_short=fw_short,
        firmware_display=fw_disp,
    )
