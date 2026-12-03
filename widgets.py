"""Yeniden kullanılabilir arayüz bileşenleri."""

import math
import tkinter as tk

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageTk

import theme as T

ICON_FONT = "Segoe MDL2 Assets"
ICONS = {
    "home": "\uE80F",
    "gold": "\uE8C7",
    "silver": "\uE7C1",
    "market": "\uE9D9",
    "chart": "\uE9D2",
    "alarm": "\uEA8F",
    "bell": "\uEA8F",
    "settings": "\uE713",
    "info": "\uE946",
    "refresh": "\uE72C",
    "add": "\uE710",
    "delete": "\uE74D",
    "chevron": "\uE76C",
    "clock": "\uE823",
    "world": "\uE909",
    "warning": "\uE7BA",
    "star": "\uE734",
    "crown": "\uE735",
    "news": "\uE946",
}


def icon_label(master, name, size=15, color=T.MUTED, **kwargs):
    return ctk.CTkLabel(
        master, text=ICONS.get(name, ""), font=(ICON_FONT, size),
        text_color=color, width=size + 6, **kwargs,
    )


class Card(ctk.CTkFrame):
    def __init__(self, master, **kwargs):
        kwargs.setdefault("fg_color", T.CARD)
        kwargs.setdefault("corner_radius", 14)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", T.BORDER)
        super().__init__(master, **kwargs)


class SectionTitle(ctk.CTkFrame):
    def __init__(self, master, title, icon=None, action=None, command=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        if icon:
            icon_label(self, icon, 14, T.GOLD).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            self, text=title, font=T.font(12, "semibold"), text_color=T.TEXT,
        ).pack(side="left")
        if action:
            btn = ctk.CTkButton(
                self, text=action, font=T.font(10, "medium"), text_color=T.MUTED,
                fg_color="transparent", hover_color=T.CARD_HOVER, height=24, width=50,
                command=command,
            )
            btn.pack(side="right")


class NavItem(ctk.CTkFrame):
    def __init__(self, master, icon, text, command, badge=None):
        super().__init__(master, fg_color="transparent", corner_radius=10, height=42)
        self.command = command
        self.active = False
        self._badge = badge
        self.pack_propagate(False)

        self.icon = icon_label(self, icon, 15, T.MUTED)
        self.icon.pack(side="left", padx=(14, 10))
        self.label = ctk.CTkLabel(
            self, text=text, font=T.font(12, "medium"), text_color=T.TEXT_SOFT, anchor="w",
        )
        self.label.pack(side="left", fill="x", expand=True)
        self.badge = None
        if badge:
            self.badge = ctk.CTkLabel(
                self, text=str(badge), font=T.font(9, "bold"), text_color="#14100A",
                fg_color=T.GOLD, corner_radius=9, width=20, height=18,
            )
            self.badge.pack(side="right", padx=(0, 10))

        for w in (self, self.icon, self.label) + ((self.badge,) if self.badge else ()):
            w.bind("<Button-1>", lambda _e: self.command())
            w.bind("<Enter>", lambda _e: self._hover(True))
            w.bind("<Leave>", lambda _e: self._hover(False))
        self.bind("<Configure>", lambda _e: self.configure(height=42))

    def _hover(self, inside):
        if self.active:
            return
        self.configure(fg_color=T.CARD_HOVER if inside else "transparent")

    def set_active(self, active):
        self.active = active
        if active:
            self.configure(fg_color="#2A2416")
            self.icon.configure(text_color=T.GOLD)
            self.label.configure(text_color=T.GOLD, font=T.font(12, "semibold"))
        else:
            self.configure(fg_color="transparent")
            self.icon.configure(text_color=T.MUTED)
            self.label.configure(text_color=T.TEXT_SOFT, font=T.font(12, "medium"))

    def set_badge(self, count):
        if self.badge is None:
            if count:
                self.badge = ctk.CTkLabel(
                    self, text=str(count), font=T.font(9, "bold"), text_color="#14100A",
                    fg_color=T.GOLD, corner_radius=9, width=20, height=18,
                )
                self.badge.pack(side="right", padx=(0, 10))
                self.badge.bind("<Button-1>", lambda _e: self.command())
            return
        if count:
            self.badge.configure(text=str(count))
            self.badge.pack(side="right", padx=(0, 10))
        else:
            self.badge.pack_forget()


class ChangeLabel(ctk.CTkLabel):
    def __init__(self, master, **kwargs):
        kwargs.setdefault("font", T.font(10, "semibold"))
        kwargs.setdefault("text_color", T.MUTED)
        kwargs.setdefault("text", "—")
        super().__init__(master, **kwargs)

    def update_change(self, data):
        text, color = T.change_text(data)
        self.configure(text=text, text_color=color)


class MarketRow(ctk.CTkFrame):
    def __init__(self, master, code, dot_color=T.GOLD, height=32):
        super().__init__(master, fg_color="transparent", height=height)
        self.code = code
        self.dot = ctk.CTkLabel(self, text="●", font=T.font(8), text_color=dot_color, width=12)
        self.dot.pack(side="left", padx=(0, 7))
        self.name = ctk.CTkLabel(
            self, text=T.display_name(code), font=T.font(10), text_color=T.TEXT_SOFT, anchor="w",
        )
        self.name.pack(side="left", fill="x", expand=True)
        self.price = ctk.CTkLabel(self, text="—", font=T.font(10, "semibold"), text_color=T.TEXT, anchor="e")
        self.price.pack(side="left", padx=(4, 8))
        self.change = ChangeLabel(self, width=58, anchor="e")
        self.change.pack(side="left")

    def update_price(self, data):
        if not data:
            return
        self.price.configure(text=T.tr_num(data.get("satis")))
        self.change.update_change(data)


class MarketList(ctk.CTkFrame):
    def __init__(self, master, codes, dot_colors=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.rows = {}
        for code in codes:
            color = (dot_colors or {}).get(code, T.GOLD)
            row = MarketRow(self, code, color)
            row.pack(fill="x", pady=1)
            self.rows[code] = row

    def update_prices(self, prices):
        for code, row in self.rows.items():
            row.update_price(prices.get(code))


class PriceTable(ctk.CTkFrame):
    COLS = (("ÜRÜN", 3, "w"), ("ALIŞ", 2, "e"), ("SATIŞ", 2, "e"), ("DEĞİŞİM", 2, "e"), ("GÜNCELLEME", 2, "e"))

    def __init__(self, master, codes=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.codes = set(codes) if codes else None
        self.rows = {}
        self.order = []
        self.query = ""
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=6, pady=(0, 4))
        for col, (text, weight, anchor) in enumerate(self.COLS):
            header.grid_columnconfigure(col, weight=weight, uniform="pt")
            ctk.CTkLabel(
                header, text=text, font=T.font(9, "semibold"), text_color=T.MUTED, anchor=anchor,
            ).grid(row=0, column=col, sticky="ew", padx=(10 if col == 0 else 6, 12), pady=(2, 4))

        self.body = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=T.BORDER, scrollbar_button_hover_color=T.GOLD_DEEP,
        )
        self.body.grid(row=1, column=0, sticky="nsew")

        self.empty = ctk.CTkLabel(
            self.body, text="Eşleşen ürün bulunamadı.", font=T.font(11), text_color=T.MUTED,
        )

    def _matches(self, code):
        if self.codes is not None and code not in self.codes:
            return False
        if self.query:
            hay = f"{code} {T.display_name(code)}".lower()
            return self.query in hay
        return True

    def set_query(self, text):
        self.query = (text or "").strip().lower()
        self._layout()

    def _ensure(self, prices):
        changed = False
        for code in prices:
            if self.codes is not None and code not in self.codes:
                continue
            if code not in self.rows:
                self._create(code)
                changed = True
        if changed:
            self.order = sorted(self.rows, key=lambda c: ({"altin": 0, "gumus": 1, "maden": 2, "doviz": 3}.get(T.category(c), 4), T.display_name(c)))
            self._layout()

    def _create(self, code):
        row = ctk.CTkFrame(self.body, fg_color=T.CARD_ALT, corner_radius=8, height=38)
        row.grid_rowconfigure(0, weight=1)
        for col, (_, weight, _) in enumerate(self.COLS):
            row.grid_columnconfigure(col, weight=weight, uniform="ptr")
        name = ctk.CTkLabel(row, text=T.display_name(code), font=T.font(11), text_color=T.TEXT, anchor="w")
        name.grid(row=0, column=0, sticky="ew", padx=(10, 6), pady=7)
        alis = ctk.CTkLabel(row, text="—", font=T.font(11), text_color=T.TEXT_SOFT, anchor="e")
        alis.grid(row=0, column=1, sticky="ew", padx=(6, 12), pady=7)
        satis = ctk.CTkLabel(row, text="—", font=T.font(11, "semibold"), text_color=T.TEXT, anchor="e")
        satis.grid(row=0, column=2, sticky="ew", padx=(6, 12), pady=7)
        change = ChangeLabel(row, font=T.font(10, "semibold"), anchor="e")
        change.grid(row=0, column=3, sticky="ew", padx=(6, 12), pady=7)
        stamp = ctk.CTkLabel(row, text="—", font=T.font(9), text_color=T.MUTED, anchor="e")
        stamp.grid(row=0, column=4, sticky="ew", padx=(6, 12), pady=7)
        self.rows[code] = {"frame": row, "alis": alis, "satis": satis, "change": change, "stamp": stamp}
        self._bind_hover(row, code)

    def _bind_hover(self, row, code):
        for w in [row] + list(row.winfo_children()):
            w.bind("<Enter>", lambda _e, c=code: self._hover(c, True))
            w.bind("<Leave>", lambda _e, c=code: self._hover(c, False))

    def _hover(self, code, inside):
        row = self.rows[code]["frame"]
        if not row.winfo_ismapped():
            return
        row.configure(fg_color=T.CARD_HOVER if inside else getattr(row, "_base", T.CARD_ALT))

    def _layout(self):
        visible = [c for c in self.order if self._matches(c)]
        for code in self.order:
            self.rows[code]["frame"].pack_forget()
        for idx, code in enumerate(visible):
            row = self.rows[code]["frame"]
            base = T.CARD_ALT if idx % 2 == 0 else T.BG_DEEP
            row._base = base
            row.configure(fg_color=base)
            row.pack(fill="x", padx=2, pady=1)
        if visible:
            self.empty.pack_forget()
        else:
            self.empty.pack(pady=40)

    def update_prices(self, prices):
        self._ensure(prices)
        for code in self.order:
            data = prices.get(code)
            if not data:
                continue
            r = self.rows[code]
            alis = T.tr_num(data.get("alis"))
            satis = T.tr_num(data.get("satis"))
            if r["alis"].cget("text") != alis:
                r["alis"].configure(text=alis)
            if r["satis"].cget("text") != satis:
                r["satis"].configure(text=satis)
            r["change"].update_change(data)
            tarih = data.get("tarih") or ""
            stamp = tarih[-8:] if len(tarih) >= 8 else "—"
            if r["stamp"].cget("text") != stamp:
                r["stamp"].configure(text=stamp)


class PillTabs(ctk.CTkFrame):
    """Tam kontrol edilebilir pill sekmeler (seçili: altın, diğerleri: gri)."""

    def __init__(self, master, options, command, selected=None, height=26,
                 font=None, padx=1, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.command = command
        self.selected = selected or options[0][0]
        self.buttons = {}
        for key, label in options:
            btn = ctk.CTkButton(
                self, text=label, height=height, corner_radius=height // 2,
                font=font or T.font(9, "semibold"), fg_color="transparent",
                text_color=T.MUTED, hover_color=T.CARD_HOVER,
                width=max(40, len(label) * 7 + 22),
                command=lambda k=key: self.select(k),
            )
            btn.pack(side="left", padx=padx)
            self.buttons[key] = btn
        self._style()

    def _style(self):
        for key, btn in self.buttons.items():
            if key == self.selected:
                btn.configure(fg_color=T.GOLD, text_color="#17130A")
            else:
                btn.configure(fg_color="transparent", text_color=T.MUTED)

    def select(self, key):
        self.selected = key
        self._style()
        self.command(key)

    def set(self, key):
        self.selected = key
        self._style()

    def get(self):
        return self.selected


class RangeTabs(ctk.CTkFrame):
    OPTIONS = (("1G", "1G"), ("1H", "1H"), ("1A", "1A"), ("3A", "3A"), ("1Y", "1Y"), ("TUM", "Tümü"))

    def __init__(self, master, command, selected="1G", **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.command = command
        self.selected = selected
        self.buttons = {}
        for key, label in self.OPTIONS:
            btn = ctk.CTkButton(
                self, text=label, width=38, height=24, corner_radius=12,
                font=T.font(9, "semibold"), fg_color="transparent",
                text_color=T.MUTED, hover_color=T.CARD_HOVER,
                command=lambda k=key: self.select(k),
            )
            btn.pack(side="left", padx=1)
            self.buttons[key] = btn
        self._style()

    def _style(self):
        for key, btn in self.buttons.items():
            if key == self.selected:
                btn.configure(fg_color=T.GOLD, text_color="#17130A")
            else:
                btn.configure(fg_color="transparent", text_color=T.MUTED)

    def select(self, key):
        self.selected = key
        self._style()
        self.command(key)


class HeroBanner(tk.Canvas):
    """Görsel + metin katmanlı marka banner'ı."""

    def __init__(self, master, image_path, height=190, **kwargs):
        super().__init__(master, highlightthickness=0, bd=0, bg=T.CARD,
                         height=height, **kwargs)
        self.src = Image.open(image_path).convert("RGB")
        self._photo = None
        self._size = (0, 0)
        self.bind("<Configure>", self._redraw)

    def _redraw(self, _event=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w < 40 or h < 40:
            return
        if (w, h) == self._size:
            return
        img = self.src.resize((w, h), Image.LANCZOS)
        self._photo = ImageTk.PhotoImage(img)
        self.delete("all")
        self.create_image(0, 0, anchor="nw", image=self._photo)

        self.create_text(30, 30, text="GOLDORA", anchor="nw",
                         font=("Inter", 38, "bold"), fill=T.GOLD)
        self.create_text(32, 84, text="The Pulse of Gold.", anchor="nw",
                         font=("Inter", 19, "italic"), fill=T.GOLD_LIGHT)
        self.create_line(32, 122, 92, 122, fill=T.GOLD, width=2)
        self.create_text(32, 136, text="Anlık Piyasa Verileri   •   Güvenilir Kaynaklar   •   Profesyonel Analiz",
                         anchor="nw", font=("Inter", 9), fill=T.TEXT_SOFT)
        self._size = (w, h)


# --------------------------------------------------------- dünya piyasaları
_FLAG_CACHE = {}


def flag_image(flag, size=(22, 15)):
    """Küçük bayrak / sembol görsellerini PIL ile çizer (Windows bayrak emojisi yok)."""
    key = (flag, size)
    if key in _FLAG_CACHE:
        return _FLAG_CACHE[key]
    w, h = size[0] * 4, size[1] * 4
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if flag == "btc":
        d.ellipse([0, 0, w - 1, h - 1], fill="#F7931A")
        try:
            from PIL import ImageFont
            font = ImageFont.truetype("seguisym.ttf", int(h * 0.72))
            d.text((w / 2, h / 2 + h * 0.03), "₿", font=font, fill="white", anchor="mm")
        except Exception:
            from PIL import ImageFont
            font = ImageFont.truetype("arialbd.ttf", int(h * 0.62))
            d.text((w / 2, h / 2), "B", font=font, fill="white", anchor="mm")
            bw = max(2, int(w * 0.045))
            cx = int(w * 0.47)
            d.rectangle([cx, int(h * 0.06), cx + bw, int(h * 0.24)], fill="white")
            d.rectangle([cx, int(h * 0.76), cx + bw, int(h * 0.94)], fill="white")
    else:
        if flag == "tr":
            d.rectangle([0, 0, w, h], fill="#E30A17")
            cx, cy, r = int(w * 0.40), h // 2, int(h * 0.30)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white")
            r2 = int(r * 0.82)
            ox = int(r * 0.38)
            d.ellipse([cx - r2 + ox, cy - r2, cx + r2 + ox, cy + r2], fill="#E30A17")
            sx, sy, sr = int(w * 0.63), cy, int(h * 0.13)
            pts = []
            for i in range(10):
                ang = math.pi / 2 + i * math.pi / 5
                rr = sr if i % 2 == 0 else sr * 0.42
                pts.append((sx + rr * math.cos(ang), sy - rr * math.sin(ang)))
            d.polygon(pts, fill="white")
        elif flag == "de":
            for i, color in enumerate(("#000000", "#DD0000", "#FFCE00")):
                d.rectangle([0, i * h // 3, w, (i + 1) * h // 3 + 1], fill=color)
        else:  # us
            for i in range(13):
                d.rectangle([0, i * h // 13, w, (i + 1) * h // 13 + 1],
                            fill="#B22234" if i % 2 == 0 else "#FFFFFF")
            d.rectangle([0, 0, int(w * 0.45), int(h * 0.55)], fill="#3C3B6E")
            for ry in range(4):
                for rx in range(5):
                    x = int(w * 0.045) + rx * int(w * 0.088)
                    y = int(h * 0.06) + ry * int(h * 0.135)
                    d.ellipse([x, y, x + max(2, w // 40), y + max(2, w // 40)], fill="white")
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=int(h * 0.18), fill=255)
        img.putalpha(mask)
    img = img.resize(size, Image.LANCZOS)
    result = ctk.CTkImage(light_image=img, dark_image=img, size=size)
    _FLAG_CACHE[key] = result
    return result


class WorldRow(ctk.CTkFrame):
    def __init__(self, master, item, height=34):
        super().__init__(master, fg_color="transparent", height=height)
        self.pack_propagate(False)
        ctk.CTkLabel(self, text="", image=flag_image(item["flag"]), width=24).pack(side="left", padx=(0, 9))
        ctk.CTkLabel(self, text=item["name"], font=T.font(10, "medium"),
                     text_color=T.TEXT_SOFT, anchor="w").pack(side="left", fill="x", expand=True)
        change = item.get("change") or 0.0
        color = T.GREEN if change > 0 else (T.RED if change < 0 else T.MUTED)
        arrow = "▲" if change > 0 else ("▼" if change < 0 else "•")
        sign = "+" if change > 0 else ("-" if change < 0 else "")
        dec = 2 if abs(change) >= 1 else 4
        ctk.CTkLabel(self, text=f"{arrow} {sign}{T.tr_num(abs(change), dec)}",
                     font=T.font(9, "semibold"), text_color=color, width=86, anchor="e").pack(side="right")
        ctk.CTkLabel(self, text=T.tr_num(item["price"]), font=T.font(10, "semibold"),
                     text_color=T.TEXT, anchor="e").pack(side="right", padx=(4, 10))


class NewsRow(ctk.CTkFrame):
    def __init__(self, master, item, thumb=None, wraplength=480, on_open=None):
        super().__init__(master, fg_color="transparent")
        self.item = item
        if thumb is not None:
            img = ctk.CTkImage(light_image=thumb, dark_image=thumb, size=(64, 44))
            self._img = img
            ctk.CTkLabel(self, text="", image=img, width=64).pack(side="left", padx=(0, 10), pady=2)
        mid = ctk.CTkFrame(self, fg_color="transparent")
        mid.pack(side="left", fill="both", expand=True)
        ctk.CTkLabel(mid, text=item["title"], font=T.font(10, "semibold"),
                     text_color=T.TEXT, anchor="w", justify="left",
                     wraplength=wraplength).pack(fill="x", anchor="w")
        from extra_feeds import time_ago
        sub = item.get("source") or "Piyasa haberi"
        ctk.CTkLabel(mid, text=sub, font=T.font(9), text_color=T.MUTED,
                     anchor="w").pack(fill="x", anchor="w")
        ctk.CTkLabel(self, text=time_ago(item.get("time")), font=T.font(8),
                     text_color=T.MUTED, width=70, anchor="e").pack(side="right", padx=(6, 0))
        if on_open:
            for w in (self, mid) + tuple(mid.winfo_children()):
                w.bind("<Button-1>", lambda _e: on_open(item))
            self.configure(cursor="hand2")
