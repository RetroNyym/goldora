"""GOLDORA hero banner görselini üretir."""

import math
import os

from PIL import Image, ImageDraw, ImageFilter


def _mix(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def ensure_banner(asset_dir):
    path = os.path.join(asset_dir, "banner.png")
    if os.path.exists(path):
        return path

    W, H = 1600, 420
    hw, hh = W // 2, H // 2

    # Temel dikey gradyan
    base = Image.new("RGB", (hw, hh))
    px = base.load()
    top, bottom = (13, 14, 17), (24, 20, 12)
    for y in range(hh):
        c = _mix(top, bottom, y / hh)
        for x in range(hw):
            px[x, y] = c
    img = base.resize((W, H), Image.LANCZOS)

    # Altın ışıma (sağ orta)
    glow = Image.new("RGBA", (hw, hh), (0, 0, 0, 0))
    gp = glow.load()
    cx, cy, rad = hw * 0.76, hh * 0.55, hh * 1.5
    for y in range(hh):
        for x in range(hw):
            d = math.hypot(x - cx, y - cy) / rad
            if d < 1:
                a = int(78 * (1 - d) ** 2.2)
                if a:
                    gp[x, y] = (214, 173, 85, a)
    img = Image.alpha_composite(img.convert("RGBA"), glow.resize((W, H), Image.LANCZOS)).convert("RGB")

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # Dünya/globe çizgileri
    gx, gy, r = 1265, 235, 168
    d.ellipse([gx - r, gy - r, gx + r, gy + r], outline=(214, 173, 85, 42), width=2)
    for i in range(1, 4):
        ry = int(r * math.cos(i * math.pi / 8))
        rx = int(r * math.sin(i * math.pi / 8))
        d.ellipse([gx - rx, gy - ry, gx + rx, gy + ry], outline=(214, 173, 85, 28), width=1)
    for i in range(1, 6):
        rx = int(r * i / 6)
        d.ellipse([gx - rx, gy - r, gx + rx, gy + r], outline=(214, 173, 85, 24), width=1)

    # Işık izleri
    for i, (y0, amp) in enumerate(((90, 26), (150, 18), (300, 22))):
        pts = []
        for x in range(0, W, 8):
            y = y0 + math.sin(x / 190 + i) * amp + x * 0.045
            pts.append((x, y))
        d.line(pts, fill=(235, 203, 134, 26), width=2)

    # Altın külçeler
    def bar(x, y, bw, bh, depth):
        d.polygon([(x, y), (x + depth, y - depth * 0.55), (x + bw + depth, y - depth * 0.55), (x + bw, y)],
                  fill=(232, 199, 126, 255))
        d.polygon([(x, y), (x, y + bh), (x + bw, y + bh), (x + bw, y)], fill=(201, 155, 63, 255))
        d.polygon([(x + bw, y), (x + bw + depth, y - depth * 0.55), (x + bw + depth, y + bh - depth * 0.55), (x + bw, y + bh)],
                  fill=(138, 104, 36, 255))
        d.line([(x, y), (x + bw, y)], fill=(245, 220, 160, 255), width=2)
        d.line([(x + 6, y + 8), (x + bw - 6, y + 8)], fill=(225, 188, 108, 120), width=2)

    bar(1090, 300, 150, 62, 34)
    bar(1180, 250, 170, 72, 38)
    bar(1280, 315, 140, 55, 30)

    # Sol tarafı metin için karart
    shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sp = shade.load()
    for x in range(W):
        a = int(150 * max(0.0, 1 - x / (W * 0.62)) ** 1.2)
        for y in range(0, H, 2):
            sp[x, y] = (8, 9, 11, a)
            if y + 1 < H:
                sp[x, y + 1] = (8, 9, 11, a)
    layer = Image.alpha_composite(layer, shade)

    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
    img = img.filter(ImageFilter.GaussianBlur(0.4))
    img.save(path, optimize=True)
    return path
