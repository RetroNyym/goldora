"""PIL tabanlı premium grafik widget'ı (yumuşak çizgi + gradyan dolgu)."""

import math
import os
import tkinter as tk
from datetime import datetime

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageTk

import theme as T

SCALE = 3


def _load_font(asset_dir, size, weight="regular"):
    names = {
        "regular": "Inter-Regular.ttf",
        "medium": "Inter-Medium.ttf",
        "semibold": "Inter-SemiBold.ttf",
        "bold": "Inter-Bold.ttf",
    }
    path = os.path.join(asset_dir, "fonts", names.get(weight, names["regular"]))
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _catmull(points, samples=10):
    """Catmull-Rom ile yumuşatılmış noktalar."""
    if len(points) < 3:
        return points
    out = [points[0]]
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(1, samples + 1):
            t = s / samples
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    return out


def _hex(color):
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


def _fmt_axis(value):
    if abs(value) >= 1000:
        return f"{value:,.0f}".replace(",", ".")
    if abs(value) >= 100:
        return f"{value:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def render_chart(points, width, height, asset_dir, bg=T.CARD, line=T.GOLD,
                 compact=False, show_axes=True, show_tag=True, range_key="1G"):
    """points: [(datetime, value), ...] -> PIL.Image"""
    width, height = max(60, int(width)), max(40, int(height))
    w, h = width * SCALE, height * SCALE
    img = Image.new("RGB", (w, h), _hex(bg))
    draw = ImageDraw.Draw(img)

    if not points:
        f = _load_font(asset_dir, 11 * SCALE, "regular")
        text = "Veri yükleniyor…"
        box = draw.textbbox((0, 0), text, font=f)
        draw.text(((w - (box[2] - box[0])) / 2, (h - (box[3] - box[1])) / 2),
                  text, font=f, fill=_hex(T.MUTED))
        return img.resize((width, height), Image.LANCZOS)

    values = [p[1] for p in points]
    vmin, vmax = min(values), max(values)
    if vmax - vmin < 1e-9:
        pad = max(abs(vmax) * 0.002, 0.01)
        vmin, vmax = vmin - pad, vmax + pad
    span = vmax - vmin
    vmin -= span * 0.08
    vmax += span * 0.08
    span = vmax - vmin

    pad_l = 2 * SCALE
    pad_r = (62 * SCALE) if show_axes else (2 * SCALE)
    pad_t = (10 * SCALE) if show_axes else (6 * SCALE)
    pad_b = (22 * SCALE) if show_axes else (6 * SCALE)
    plot_w = w - pad_l - pad_r
    plot_h = h - pad_t - pad_b

    n = len(points)
    xs = [pad_l + (plot_w * i / (n - 1) if n > 1 else plot_w / 2) for i in range(n)]
    ys = [pad_t + (vmax - v) / span * plot_h for v in values]

    # Grid ve eksen etiketleri
    if show_axes:
        grid = _hex("#26282D")
        f_axis = _load_font(asset_dir, 9 * SCALE, "regular")
        for i in range(4):
            y = pad_t + plot_h * i / 3
            draw.line([(pad_l, y), (w - pad_r, y)], fill=grid, width=max(1, SCALE // 2))
            val = vmax - span * i / 3
            label = _fmt_axis(val)
            box = draw.textbbox((0, 0), label, font=f_axis)
            draw.text((w - pad_r + 8 * SCALE, y - (box[3] - box[1]) / 2 - box[1]),
                      label, font=f_axis, fill=_hex(T.MUTED))

        f_date = _load_font(asset_dir, 9 * SCALE, "regular")
        fmt = "%H:%M" if range_key in ("1G", "1H") else "%d.%m"
        for frac in (0.0, 0.5, 1.0):
            idx = min(n - 1, max(0, int(round(frac * (n - 1)))))
            dt = points[idx][0]
            label = dt.strftime(fmt)
            box = draw.textbbox((0, 0), label, font=f_date)
            tw = box[2] - box[0]
            x = pad_l + plot_w * frac
            x = min(max(pad_l, x - tw / 2), w - pad_r - tw)
            draw.text((x, h - pad_b + 6 * SCALE), label, font=f_date, fill=_hex(T.MUTED))

    # Yumuşatma (çok noktada örnekleme azalt)
    pts = list(zip(xs, ys))
    if len(pts) > 420:
        step = math.ceil(len(pts) / 420)
        pts = pts[::step] + [pts[-1]]
    smooth = _catmull(pts, samples=8)

    # Gradyan dolgu
    mask = Image.new("L", (w, h), 0)
    mdraw = ImageDraw.Draw(mask)
    polygon = [(pad_l, pad_t + plot_h)] + smooth + [(smooth[-1][0], pad_t + plot_h)]
    mdraw.polygon(polygon, fill=255)

    grad = Image.new("L", (1, h), 0)
    gdraw = ImageDraw.Draw(grad)
    max_alpha = 62 if compact else 78
    for y in range(h):
        ratio = max(0.0, 1.0 - (y - pad_t) / max(1, plot_h))
        gdraw.point((0, y), fill=int(max_alpha * (ratio ** 0.85)))
    grad = grad.resize((w, h))
    alpha = ImageChops.multiply(mask, grad)

    fill_layer = Image.new("RGBA", (w, h), _hex(line) + (0,))
    fill_layer.putalpha(alpha)
    img = Image.alpha_composite(img.convert("RGBA"), fill_layer).convert("RGB")
    draw = ImageDraw.Draw(img)

    # Çizgi
    draw.line(smooth, fill=_hex(line), width=2 * SCALE, joint="curve")

    # Son nokta
    lx, ly = smooth[-1]
    r = 3 * SCALE
    draw.ellipse([lx - r, ly - r, lx + r, ly + r], fill=_hex(bg))
    draw.ellipse([lx - r + SCALE, ly - r + SCALE, lx + r - SCALE, ly + r - SCALE], fill=_hex(line))

    # Fiyat etiketi
    if show_tag:
        f_tag = _load_font(asset_dir, 10 * SCALE, "semibold")
        label = _fmt_axis(values[-1])
        box = draw.textbbox((0, 0), label, font=f_tag)
        tw, th = box[2] - box[0], box[3] - box[1]
        tag_w, tag_h = tw + 16 * SCALE, th + 10 * SCALE
        tx = lx + 9 * SCALE
        if tx + tag_w > w - 2 * SCALE:
            tx = lx - tag_w - 9 * SCALE
        ty = min(max(2 * SCALE, ly - tag_h / 2), h - tag_h - 2 * SCALE)
        draw.rounded_rectangle([tx, ty, tx + tag_w, ty + tag_h],
                               radius=tag_h / 2, fill=_hex(T.GOLD))
        draw.text((tx + 8 * SCALE, ty + 5 * SCALE - box[1]), label, font=f_tag, fill=_hex("#17130A"))

    return img.resize((width, height), Image.LANCZOS)


class Chart(tk.Canvas):
    """Kendini yeniden boyutlandıran grafik alanı (Canvas tabanlı)."""

    def __init__(self, master, asset_dir, height=200, bg=T.CARD, line=T.GOLD,
                 compact=False, show_axes=True, show_tag=True, range_key="1G", **kwargs):
        super().__init__(master, highlightthickness=0, bd=0, bg=bg,
                         width=20, height=height, **kwargs)
        self.asset_dir = asset_dir
        self.bg = bg
        self.line = line
        self.compact = compact
        self.show_axes = show_axes
        self.show_tag = show_tag
        self.range_key = range_key
        self.points = []
        self._photo = None
        self._last_size = (0, 0)
        self._job = None
        self.bind("<Configure>", self._on_resize)

    def set_data(self, points, range_key=None):
        self.points = list(points or [])
        if range_key:
            self.range_key = range_key
        self._render()

    def set_colors(self, line=None, bg=None):
        if line:
            self.line = line
        if bg:
            self.bg = bg
            self.configure(bg=bg)
        self._render()

    def _on_resize(self, _event=None):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(120, self._render)

    def _render(self):
        self._job = None
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20:
            return
        if (w, h) == self._last_size and self.points == getattr(self, "_drawn_points", None):
            return
        img = render_chart(self.points, w, h, self.asset_dir, bg=self.bg,
                           line=self.line, compact=self.compact,
                           show_axes=self.show_axes, show_tag=self.show_tag,
                           range_key=self.range_key)
        self._photo = ImageTk.PhotoImage(img)
        self.delete("all")
        self.create_image(0, 0, anchor="nw", image=self._photo)
        self._last_size = (w, h)
        self._drawn_points = list(self.points)
