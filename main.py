"""
TRED — Canon 35mm Film System Studio.
Frameless Edge WebView2 desktop app with native TRED taskbar/window icon.
"""
from __future__ import annotations

import ctypes
import os
import sys
import webview

from backend.api import StudioAPI


def get_base_dir() -> str:
    """Resolve resource base directory both in source mode and PyInstaller frozen mode."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS  # type: ignore[attr-defined]
    return os.path.dirname(os.path.abspath(__file__))


def _apply_windows_app_icon(ico_path: str, window_title: str = "TRED") -> None:
    """Apply custom TRED .ico to the native Win32 window and taskbar."""
    if sys.platform != "win32" or not os.path.isfile(ico_path):
        return
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.FindWindowW(None, window_title)
        if not hwnd:
            return
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        WM_SETICON = 0x0080
        hicon_big = user32.LoadImageW(None, ico_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
        hicon_small = user32.LoadImageW(None, ico_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
        if hicon_big:
            user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
        if hicon_small:
            user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)
    except Exception:
        pass


def main() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TRED.FilmSystem.Desktop")
        except Exception:
            pass

    base_dir = get_base_dir()
    mirror_url = os.environ.get("FILMOS_MIRROR_URL")
    api = StudioAPI(base_dir=base_dir, mirror_base_url=mirror_url)

    frontend_index = os.path.join(base_dir, "frontend", "index.html")
    ico_path = os.path.join(base_dir, "frontend", "assets", "tred_icon.ico")

    window = webview.create_window(
        title="TRED",
        url=frontend_index,
        js_api=api,
        width=1160,
        height=740,
        min_size=(980, 660),
        frameless=True,
        easy_drag=False,
        background_color="#161615",
    )
    api.attach_window(window)

    def _on_loaded() -> None:
        try:
            window.restore()
            window.show()
            _apply_windows_app_icon(ico_path, "TRED")
        except Exception:
            pass

    window.events.loaded += _on_loaded
    webview.start(debug=False)


if __name__ == "__main__":
    main()
