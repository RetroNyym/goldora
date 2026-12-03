"""Yeniden kullanılabilir arayüz bileşenleri."""

import tkinter as tk

import customtkinter as ctk
from PIL import Image, ImageTk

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
