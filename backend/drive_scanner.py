"""
Win32 safety-first removable SD card scanner & safe-eject helper.
Strictly restricts all operations to DRIVE_REMOVABLE devices and never touches system drives.
"""
from __future__ import annotations

import ctypes
import os
import re
import subprocess
from dataclasses import asdict, dataclass
from typing import List, Optional

DRIVE_REMOVABLE = 2
MAX_SAFE_SD_GB = 128.0  # Warn if > 128GB (likely USB SSD / large drive)


@dataclass
class DriveInfo:
    drive: str               # e.g. "E:\\"
    letter: str              # e.g. "E:"
    label: str               # Volume label
    filesystem: str          # FAT32 / FAT / exFAT / NTFS
    total_gb: float
    free_gb: float
    photo_count: int
    latest_jpg: Optional[str]
    has_chdk: bool
    has_filmsys: bool
    chdk_summary: Optional[str]
    warnings: List[str]
    is_safe_target: bool

    def to_dict(self) -> dict:
        return asdict(self)


def is_removable_drive(root_path: str) -> bool:
    """Strictly verify a path points to a Windows DRIVE_REMOVABLE drive root and NOT system drive."""
    if not root_path or len(root_path) < 2 or root_path[1] != ":":
        return False
    letter = root_path[0].upper()
    sys_drive = os.environ.get("SystemDrive", "C:").upper()[0]
    if letter == sys_drive:
        return False
    root = f"{letter}:\\"
    if not os.path.exists(root):
        return False
    dtype = ctypes.windll.kernel32.GetDriveTypeW(root)
    return dtype == DRIVE_REMOVABLE


def _get_volume_meta(root: str) -> tuple[str, str]:
    vol_buf = ctypes.create_unicode_buffer(261)
    fs_buf = ctypes.create_unicode_buffer(261)
    ok = ctypes.windll.kernel32.GetVolumeInformationW(
        ctypes.c_wchar_p(root),
        vol_buf,
        len(vol_buf),
        None,
        None,
        None,
        fs_buf,
        len(fs_buf),
    )
    if not ok:
        return ("", "")
    return (vol_buf.value.strip(), fs_buf.value.strip())


def _get_disk_space(root: str) -> tuple[float, float]:
    free_bytes = ctypes.c_ulonglong(0)
    total_bytes = ctypes.c_ulonglong(0)
    ok = ctypes.windll.kernel32.GetDiskFreeSpaceExW(
        ctypes.c_wchar_p(root),
        None,
        ctypes.pointer(total_bytes),
        ctypes.pointer(free_bytes),
    )
    if not ok:
        return (0.0, 0.0)
    gb = 1024 ** 3
    return (round(total_bytes.value / gb, 2), round(free_bytes.value / gb, 2))


def _scan_dcim_photos(root: str) -> tuple[int, Optional[str]]:
    """Find total JPG count and most recent original JPG inside DCIM without modifying anything."""
    dcim = os.path.join(root, "DCIM")
    if not os.path.isdir(dcim):
        return (0, None)
    count = 0
    latest_path: Optional[str] = None
    latest_mtime = -1.0
    try:
        for dirpath, _dirnames, filenames in os.walk(dcim):
            for fn in filenames:
                if fn.lower().endswith((".jpg", ".jpeg")) and not fn.startswith("._"):
                    full = os.path.join(dirpath, fn)
                    count += 1
                    try:
                        mt = os.path.getmtime(full)
                        if mt > latest_mtime:
                            latest_mtime = mt
                            latest_path = full
                    except OSError:
                        pass
    except OSError:
        pass
    return (count, latest_path)


def _read_existing_chdk_summary(root: str) -> Optional[str]:
    notes = os.path.join(root, "camnotes.txt")
    if not os.path.isfile(notes):
        return None
    try:
        with open(notes, "r", encoding="utf-8", errors="ignore") as f:
            txt = f.read(1024)
        m = re.search(r"CHDK for\s+(\S+)\s+fw:(\S+)", txt, re.I)
        b = re.search(r"build:(\S+)", txt, re.I)
        if m:
            ver = f" v{b.group(1)}" if b else ""
            return f"{m.group(1)} ({m.group(2)}){ver}"
    except OSError:
        pass
    return None


def list_removable_drives() -> List[DriveInfo]:
    """Enumerate all currently mounted removable SD/USB drives safely."""
    drives: List[DriveInfo] = []
    bitmask = ctypes.windll.kernel32.GetLogicalDrives()
    sys_letter = os.environ.get("SystemDrive", "C:").upper()[0]

    for i in range(26):
        if not (bitmask & (1 << i)):
            continue
        letter = chr(ord("A") + i)
        if letter == sys_letter:
            continue
        root = f"{letter}:\\"
        if ctypes.windll.kernel32.GetDriveTypeW(root) != DRIVE_REMOVABLE:
            continue

        label, fs = _get_volume_meta(root)
        total_gb, free_gb = _get_disk_space(root)
        if total_gb <= 0:
            # Empty card reader slot with no media inserted
            continue

        photo_count, latest_jpg = _scan_dcim_photos(root)
        has_ps = os.path.isfile(os.path.join(root, "PS.FI2"))
        has_db = os.path.isfile(os.path.join(root, "DISKBOOT.BIN"))
        has_chdk = os.path.isdir(os.path.join(root, "CHDK")) and (has_ps or has_db)
        has_filmsys = os.path.isfile(os.path.join(root, "CHDK", "SCRIPTS", "FILMSYS.LUA"))
        chdk_summary = _read_existing_chdk_summary(root) if has_chdk else None

        warnings: List[str] = []
        fs_upper = fs.upper()
        is_safe = True
        if fs_upper not in ("FAT32", "FAT", "FAT16"):
            warnings.append(
                f"当前文件系统为 {fs_upper or '未知'}，老款佳能卡片机仅识别 FAT32/FAT16，建议先用相机内格式化后再部署。"
            )
            is_safe = False
        if total_gb > MAX_SAFE_SD_GB:
            warnings.append(
                f"该磁盘容量较大 ({total_gb} GB)，请确认它确实是相机 SD 卡而不是移动硬盘。"
            )
        if free_gb < 0.05:
            warnings.append("SD 卡剩余空间不足 50MB，无法写入完整系统文件。")
            is_safe = False

        drives.append(
            DriveInfo(
                drive=root,
                letter=f"{letter}:",
                label=label or "未命名 SD 卡",
                filesystem=fs_upper or "UNKNOWN",
                total_gb=total_gb,
                free_gb=free_gb,
                photo_count=photo_count,
                latest_jpg=latest_jpg,
                has_chdk=has_chdk,
                has_filmsys=has_filmsys,
                chdk_summary=chdk_summary,
                warnings=warnings,
                is_safe_target=is_safe,
            )
        )
    return drives


def eject_drive(drive_root: str) -> tuple[bool, str]:
    """Safely eject a removable SD card via Windows Shell."""
    if not is_removable_drive(drive_root):
        return (False, "安全拦截：目标盘符不是有效的可移动 SD 卡。")
    letter = drive_root[0].upper() + ":"
    ps_cmd = (
        f"$sh = New-Object -ComObject Shell.Application; "
        f"$item = $sh.Namespace(17).ParseName('{letter}'); "
        f"if ($item) {{ $item.InvokeVerb('Eject'); Write-Output 'OK' }} else {{ Write-Output 'NOT_FOUND' }}"
    )
    try:
        res = subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if "OK" in (res.stdout or ""):
            return (True, f"已向系统发出安全弹出 {letter} 指令，请等待读卡器指示灯熄灭后拔卡。")
        return (False, f"未能自动弹出 {letter}，请在桌面右下角任务栏手动点击安全删除硬件。")
    except Exception as exc:
        return (False, f"弹出调用异常：{exc}")
