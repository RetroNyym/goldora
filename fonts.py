"""Inter fontlarını Windows'a özel olarak yükler."""

import ctypes
import os

FILES = ("Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf")
FR_PRIVATE = 0x10


def register(asset_dir):
    folder = os.path.join(asset_dir, "fonts")
    for name in FILES:
        path = os.path.join(folder, name)
        if os.path.exists(path):
            try:
                ctypes.windll.gdi32.AddFontResourceExW(path, FR_PRIVATE, 0)
            except Exception:
                pass
