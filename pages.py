"""GOLDORA sayfaları."""

import os
import time
import webbrowser
from datetime import date, datetime

import customtkinter as ctk
from PIL import Image

import theme as T
import widgets as W
from charts import Chart


def load_thumbs(asset_dir):
    thumbs = {}
    for key in ("gold", "chart", "fx"):
        try:
            thumbs[key] = Image.open(os.path.join(asset_dir, f"news_{key}.png")).convert("RGB")
        except OSError:
            pass
    return thumbs


def open_news(item):
    link = item.get("link")
    if link:
        webbrowser.open(link)


class Page(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color="transparent")
        self.app = app

    def on_show(self):
        pass

    def update_prices(self, prices):
        pass

    def on_license_change(self):
        pass


class PremiumLock(ctk.CTkFrame):
    """Premium olmayan kullanıcıda sayfanın üzerini kapatan kilit katmanı."""

    def __init__(self, master, app, title, desc):
        super().__init__(master, fg_color=T.BG_DEEP, corner_radius=14)
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.place(relx=0.5, rely=0.5, anchor="center")
        W.icon_label(inner, "crown", 42, T.GOLD).pack()
        ctk.CTkLabel(inner, text=title, font=T.font(18, "bold"),
                     text_color=T.TEXT).pack(pady=(16, 6))
        ctk.CTkLabel(inner, text=desc, font=T.font(10), text_color=T.MUTED,
                     justify="center").pack()
        ctk.CTkButton(
            inner, text="Premium'a Geç", width=180, height=38, corner_radius=10,
            font=T.font(11, "semibold"), fg_color=T.GOLD, hover_color=T.GOLD_LIGHT,
            text_color="#17130A", command=lambda: app.show_page("premium"),
        ).pack(pady=(18, 0))

    def set_locked(self, locked):
        if locked:
            self.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.lift()
        else:
            self.place_forget()


def page_header(parent, title, subtitle=""):
    head = ctk.CTkFrame(parent, fg_color="transparent")
    head.pack(fill="x", pady=(0, 14))
    ctk.CTkLabel(head, text=title, font=T.font(22, "semibold"), text_color=T.TEXT).pack(anchor="w")
    if subtitle:
        ctk.CTkLabel(head, text=subtitle, font=T.font(10), text_color=T.MUTED).pack(anchor="w", pady=(2, 0))
    return head


def live_pill(master):
    pill = ctk.CTkFrame(master, fg_color="#12271E", corner_radius=12)
    ctk.CTkLabel(pill, text="●", font=T.font(8), text_color=T.GREEN, width=10).pack(side="left", padx=(9, 0), pady=3)
    ctk.CTkLabel(pill, text="Canlı", font=T.font(9, "semibold"), text_color=T.GREEN).pack(side="left", padx=(3, 9))
    return pill


def set_change(label, data, with_amount=True):
    diff, pct = T.change_of(data)
    if abs(diff) < 1e-9 and abs(pct) < 1e-9:
        label.configure(text="—", text_color=T.MUTED)
        return
    arrow = "▲" if diff > 0 else "▼"
    color = T.GREEN if diff > 0 else T.RED
    sign = "+" if diff > 0 else ""
    pct_txt = f"{sign}%{abs(pct):.2f}".replace(".", ",")
    if with_amount:
        decimals = 2 if abs(diff) >= 1 else 4
        txt = f"{arrow} {sign}{T.tr_num(diff, decimals)}   ({pct_txt})"
    else:
        txt = f"{arrow} {pct_txt}"
    label.configure(text=txt, text_color=color)


class MiniStat(W.Card):
    def __init__(self, master, code, accent=T.GOLD):
        super().__init__(master)
        self.code = code
        ctk.CTkLabel(self, text=T.display_name(code), font=T.font(10, "medium"),
                     text_color=T.MUTED, anchor="w").pack(fill="x", padx=14, pady=(11, 0))
        self.price = ctk.CTkLabel(self, text="—", font=T.font(20, "semibold"),
                                  text_color=T.TEXT, anchor="w")
        self.price.pack(fill="x", padx=14, pady=(2, 0))
        self.change = W.ChangeLabel(self, anchor="w", font=T.font(9, "semibold"))
        self.change.pack(fill="x", padx=14, pady=(0, 11))

    def update_price(self, data):
        if not data:
            return
        self.price.configure(text=T.tr_num(data.get("satis")))
        set_change(self.change, data, with_amount=False)


# ------------------------------------------------------------------ ANA SAYFA
class DashboardPage(Page):
    SUMMARY = ["ALTIN", "CEYREK_YENI", "YARIM_YENI", "TEK_YENI", "ATA_YENI", "ONS"]

    def __init__(self, master, app):
        super().__init__(master, app)
        self.gram_range = "1G"
        self.gram_points = []
        self.silver_points = []
        self.group_code = "ALTIN"
        self.group_range = "1A" if app.is_premium() else "1G"
        self.group_points = []
        self._last_live = 0
        self._last_group = 0
        self._build()
        self.load_gram()
        self.load_silver()
        self.load_group()

    def _build(self):
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=T.BORDER_SOFT, scrollbar_button_hover_color=T.GOLD_DEEP,
        )
        self.scroll.pack(fill="both", expand=True)
        grid = ctk.CTkFrame(self.scroll, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        self._dash_grid = grid
        self._sync_scroll_height()
        self.bind("<Configure>", self._sync_scroll_height, add="+")
        try:
            self.scroll._parent_canvas.bind("<Configure>", self._sync_scroll_height, add="+")
        except Exception:
            pass
        for c in range(12):
            grid.grid_columnconfigure(c, weight=1, uniform="dash")
        grid.grid_rowconfigure(0, minsize=190)
        grid.grid_rowconfigure(1, weight=1, minsize=300)
        grid.grid_rowconfigure(2, minsize=200)
        grid.grid_rowconfigure(3, minsize=240)
        self.thumbs = load_thumbs(self.app.asset_dir)

        # Hero
        hero = W.Card(grid, corner_radius=16)
        hero.grid(row=0, column=0, columnspan=8, sticky="nsew", padx=(0, 12), pady=(0, 12))
        hero.grid_propagate(False)
        self.banner = W.HeroBanner(hero, self.app.banner_path, height=188)
        self.banner.pack(fill="both", expand=True, padx=1, pady=1)

        # Piyasa özeti
        summary = W.Card(grid)
        summary.grid(row=0, column=8, columnspan=4, sticky="nsew", pady=(0, 12))
        W.SectionTitle(summary, "PİYASA ÖZETİ", icon="market", action="Tümü",
                       command=lambda: self.app.show_page("ozet")).pack(fill="x", padx=14, pady=(12, 2))
        self.summary_list = W.MarketList(
            summary, self.SUMMARY,
            dot_colors={"ONS": T.GOLD_LIGHT, "ATA_YENI": T.GOLD},
        )
        self.summary_list.pack(fill="both", expand=True, padx=14, pady=(2, 8))

        # Gram altın
        gram = W.Card(grid)
        gram.grid(row=1, column=0, columnspan=8, sticky="nsew", padx=(0, 12), pady=(0, 12))
        top = ctk.CTkFrame(gram, fg_color="transparent")
        top.pack(fill="x", padx=16, pady=(12, 0))
        W.icon_label(top, "gold", 15, T.GOLD).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(top, text="GRAM ALTIN", font=T.font(11, "semibold"),
                     text_color=T.TEXT).pack(side="left")
        live_pill(top).pack(side="left", padx=(10, 0))
        ctk.CTkLabel(top, text="ALTIN / TL", font=T.font(9), text_color=T.MUTED).pack(side="right")

        price_row = ctk.CTkFrame(gram, fg_color="transparent")
        price_row.pack(fill="x", padx=16, pady=(2, 0))
        self.gram_price = ctk.CTkLabel(price_row, text="—", font=T.font(38, "semibold"),
                                       text_color=T.TEXT, anchor="w")
        self.gram_price.pack(side="left")
        ctk.CTkLabel(price_row, text="₺", font=T.font(20, "medium"),
                     text_color=T.GOLD).pack(side="left", padx=(4, 0), pady=(10, 0))

        self.gram_change = ctk.CTkLabel(gram, text="—", font=T.font(11, "semibold"),
                                        text_color=T.MUTED, anchor="w")
        self.gram_change.pack(fill="x", padx=16, pady=(0, 2))

        controls = ctk.CTkFrame(gram, fg_color="transparent")
        controls.pack(fill="x", padx=14, pady=(2, 0))
        self.gram_tabs = W.RangeTabs(controls, self._change_gram_range, selected="1G")
        self.gram_tabs.pack(side="left")
        self.gram_quote = ctk.CTkLabel(controls, text="Alış —   Satış —", font=T.font(9),
                                       text_color=T.MUTED)
        self.gram_quote.pack(side="right")

        self.gram_chart = Chart(gram, self.app.asset_dir, height=128, bg=T.CARD, line=T.GOLD)
        self.gram_chart.pack(fill="both", expand=True, padx=10, pady=(2, 8))

        # Gümüş
        silver = W.Card(grid)
        silver.grid(row=1, column=8, columnspan=4, sticky="nsew", pady=(0, 12))
        st = ctk.CTkFrame(silver, fg_color="transparent")
        st.pack(fill="x", padx=16, pady=(12, 0))
        W.icon_label(st, "silver", 15, T.TEXT_SOFT).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(st, text="GÜMÜŞ", font=T.font(11, "semibold"), text_color=T.TEXT).pack(side="left")
        live_pill(st).pack(side="left", padx=(10, 0))
        ctk.CTkLabel(st, text="GÜMÜŞ / TL", font=T.font(9), text_color=T.MUTED).pack(side="right")

        sp = ctk.CTkFrame(silver, fg_color="transparent")
        sp.pack(fill="x", padx=16, pady=(4, 0))
        self.silver_price = ctk.CTkLabel(sp, text="—", font=T.font(32, "semibold"),
                                         text_color=T.TEXT, anchor="w")
        self.silver_price.pack(side="left")
        ctk.CTkLabel(sp, text="₺", font=T.font(17, "medium"), text_color=T.TEXT_SOFT).pack(
            side="left", padx=(4, 0), pady=(8, 0))
        self.silver_change = ctk.CTkLabel(silver, text="—", font=T.font(11, "semibold"),
                                          text_color=T.MUTED, anchor="w")
        self.silver_change.pack(fill="x", padx=16, pady=(0, 4))

        self.silver_chart = Chart(silver, self.app.asset_dir, height=92, bg=T.CARD,
                                  line=T.TEXT_SOFT, compact=True, show_axes=False, show_tag=False)
        self.silver_chart.pack(fill="both", expand=True, padx=10, pady=(0, 4))
        ctk.CTkButton(silver, text="Detaylı  →", height=28, corner_radius=14,
                      font=T.font(9, "semibold"), fg_color=T.CARD_HOVER,
                      hover_color=T.BORDER, text_color=T.TEXT_SOFT,
                      command=lambda: self.app.show_page("gumus")).pack(anchor="e", padx=14, pady=(0, 12))

        # Alt sıra
        charts = W.Card(grid)
        charts.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=(0, 12))
        head = ctk.CTkFrame(charts, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 4))
        W.icon_label(head, "chart", 14, T.GOLD).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(head, text="PİYASA GRAFİKLERİ", font=T.font(11, "semibold"),
                     text_color=T.TEXT).pack(side="left")
        self.group_tabs = W.PillTabs(
            charts, options=[("Altın", "Altın"), ("Gümüş", "Gümüş"), ("Döviz", "Döviz")],
            command=self._change_group, selected="Altın", height=26,
        )
        self.group_tabs.pack(anchor="w", padx=14, pady=(0, 2))
        self.group_chart = Chart(charts, self.app.asset_dir, height=100, bg=T.CARD,
                                 line=T.GOLD, compact=True, range_key=self.group_range)
        self.group_chart.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        doviz = W.Card(grid)
        doviz.grid(row=2, column=4, columnspan=4, sticky="nsew", padx=(0, 12))
        W.SectionTitle(doviz, "DÖVİZ PİYASALARI", icon="world", action="Tümü",
                       command=lambda: self.app.show_page("ozet")).pack(fill="x", padx=14, pady=(12, 6))
        self.fx_list = W.MarketList(
            doviz, ["USDTRY", "EURTRY", "GBPTRY", "CHFTRY"],
            dot_colors={"USDTRY": T.BLUE, "EURTRY": T.BLUE, "GBPTRY": T.BLUE, "CHFTRY": T.BLUE},
        )
        self.fx_list.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        maden = W.Card(grid)
        maden.grid(row=2, column=8, columnspan=4, sticky="nsew")
        W.SectionTitle(maden, "KIYMETLİ MADENLER", icon="star", action="Tümü",
                       command=lambda: self.app.show_page("ozet")).pack(fill="x", padx=14, pady=(12, 6))
        self.metal_list = W.MarketList(
            maden, ["ONS", "GUMUSUSD", "PLATIN", "PALADYUM"],
            dot_colors={"ONS": T.GOLD, "GUMUSUSD": T.TEXT_SOFT, "PLATIN": T.BLUE, "PALADYUM": T.RED},
        )
        self.metal_list.pack(fill="both", expand=True, padx=14, pady=(0, 10))

        # Canlı haberler + dünya piyasaları
        news = W.Card(grid)
        news.grid(row=3, column=0, columnspan=7, sticky="nsew", padx=(0, 12), pady=(12, 0))
        W.SectionTitle(news, "PİYASA HABERLERİ", icon="news", action="Tümü",
                       command=lambda: self.app.show_page("haber")).pack(fill="x", padx=14, pady=(12, 2))
        self.news_list = ctk.CTkFrame(news, fg_color="transparent")
        self.news_list.pack(fill="both", expand=True, padx=14, pady=(2, 10))
        ctk.CTkLabel(self.news_list, text="Haber akışı bekleniyor…", font=T.font(10),
                     text_color=T.MUTED).pack(pady=24)

        world = W.Card(grid)
        world.grid(row=3, column=7, columnspan=5, sticky="nsew", pady=(12, 0))
        W.SectionTitle(world, "DÜNYA PİYASALARI", icon="world").pack(fill="x", padx=14, pady=(12, 2))
        self.world_list = ctk.CTkFrame(world, fg_color="transparent")
        self.world_list.pack(fill="both", expand=True, padx=14, pady=(2, 10))
        ctk.CTkLabel(self.world_list, text="Veri bekleniyor…", font=T.font(10),
                     text_color=T.MUTED).pack(pady=24)
        self.after(60, self._sync_scroll_height)

    def _sync_scroll_height(self, _event=None):
        """İçeriği ekran yüksekliğine yay; içerik büyükse kaydırmaya izin ver."""
        try:
            canvas = self.scroll._parent_canvas
            win = self.scroll._create_window_id
            need = self._dash_grid.winfo_reqheight()
            height = max(need, self.winfo_height(), canvas.winfo_height())
            canvas.itemconfigure(win, height=height)
        except Exception:
            pass

    def on_show(self):
        self.after(120, self._sync_scroll_height)
        self.after(650, self._sync_scroll_height)

    def update_news(self, items):
        for w in self.news_list.winfo_children():
            w.destroy()
        if not items:
            ctk.CTkLabel(self.news_list, text="Haber akışı bekleniyor…", font=T.font(10),
                         text_color=T.MUTED).pack(pady=24)
            return
        for item in items[:3]:
            W.NewsRow(self.news_list, item, thumb=self.thumbs.get(item.get("category")),
                      wraplength=430, on_open=open_news).pack(fill="x", pady=3)
        self.after(80, self._sync_scroll_height)

    def update_world(self, items):
        for w in self.world_list.winfo_children():
            w.destroy()
        if not items:
            ctk.CTkLabel(self.world_list, text="Veri bekleniyor…", font=T.font(10),
                         text_color=T.MUTED).pack(pady=24)
            return
        for item in items:
            W.WorldRow(self.world_list, item).pack(fill="x", pady=1)

    # --- grafikler -------------------------------------------------------
    def _change_gram_range(self, key):
        if key != "1G" and not self.app.is_premium():
            self.gram_tabs.set(self.gram_range)
            self.app.require_premium("Bu grafik aralığı")
            return
        self.gram_range = key
        self.gram_chart.range_key = key
        self.gram_chart.set_data([], key)
        self.load_gram()

    def on_license_change(self):
        rng = "1A" if self.app.is_premium() else "1G"
        if rng != self.group_range:
            self.group_range = rng
            self.group_chart.range_key = rng
            self.load_group()
        if self.gram_range != "1G" and not self.app.is_premium():
            self.gram_range = "1G"
            self.gram_tabs.set("1G")
            self.gram_chart.range_key = "1G"
            self.load_gram()

    def load_gram(self):
        self.app.load_history("ALTIN", self.gram_range, self._gram_history)

    def _gram_history(self, points):
        self.gram_points = list(points)
        self._push_live(self.gram_points, self.app.prices.get("ALTIN"))
        self.gram_chart.set_data(self.gram_points, self.gram_range)

    def load_silver(self):
        self.app.load_history("GUMUSTRY", "1G", self._silver_history)

    def _silver_history(self, points):
        self.silver_points = list(points)
        self._push_live(self.silver_points, self.app.prices.get("GUMUSTRY"))
        self.silver_chart.set_data(self.silver_points, "1G")

    def load_group(self):
        self.group_chart.set_data([], self.group_range)
        self.app.load_history(self.group_code, self.group_range, self._group_history)

    def _group_history(self, points):
        self.group_points = list(points)
        self._push_live(self.group_points, self.app.prices.get(self.group_code))
        self.group_chart.set_data(self.group_points, self.group_range)

    def _change_group(self, value):
        self.group_code = {"Altın": "ALTIN", "Gümüş": "GUMUSTRY", "Döviz": "USDTRY"}.get(value, "ALTIN")
        self.group_chart.set_colors(line=T.GOLD if value == "Altın" else (T.TEXT_SOFT if value == "Gümüş" else T.BLUE))
        self.load_group()

    # --- canlı güncelleme ------------------------------------------------
    def update_prices(self, prices):
        self.summary_list.update_prices(prices)
        self.fx_list.update_prices(prices)
        self.metal_list.update_prices(prices)

        gram = prices.get("ALTIN")
        if gram:
            self.gram_price.configure(text=T.tr_num(gram.get("satis")))
            set_change(self.gram_change, gram)
            self.gram_quote.configure(
                text=f"Alış {T.tr_num(gram.get('alis'))}   Satış {T.tr_num(gram.get('satis'))}")

        silver = prices.get("GUMUSTRY")
        if silver:
            self.silver_price.configure(text=T.tr_num(silver.get("satis")))
            set_change(self.silver_change, silver)

        now = time.time()
        if now - self._last_live > 8:
            self._last_live = now
            for pts, code, chart, rng in (
                (self.gram_points, "ALTIN", self.gram_chart, self.gram_range),
                (self.silver_points, "GUMUSTRY", self.silver_chart, "1G"),
            ):
                if pts and prices.get(code):
                    self._push_live(pts, prices[code])
                    chart.set_data(pts, rng)

        if now - self._last_group > 12:
            self._last_group = now
            if self.group_points and prices.get(self.group_code):
                self._push_live(self.group_points, prices[self.group_code])
                self.group_chart.set_data(self.group_points, self.group_range)

    @staticmethod
    def _push_live(points, data):
        if not data:
            return
        try:
            value = float(data.get("satis") or 0)
        except (TypeError, ValueError):
            return
        if value <= 0:
            return
        now = datetime.now()
        if points and (now - points[-1][0]).total_seconds() < 90:
            points[-1] = (now, value)
        else:
            points.append((now, value))


# ------------------------------------------------------------- ALTIN / GÜMÜŞ
class GoldPage(Page):
    CODES = ["ALTIN", "CEYREK_YENI", "YARIM_YENI", "TEK_YENI", "ATA_YENI", "ONS"]

    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Altın Fiyatları", "Gram, çeyrek, yarım, tam ve Cumhuriyet altını")
        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.pack(fill="x", pady=(0, 12))
        self.stats = {}
        for i, code in enumerate(self.CODES):
            stats.grid_columnconfigure(i, weight=1, uniform="gs")
            card = MiniStat(stats, code)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            self.stats[code] = card

        card = W.Card(self)
        card.pack(fill="both", expand=True)
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(head, text="Tüm Altın Ürünleri", font=T.font(12, "semibold"),
                     text_color=T.TEXT).pack(side="left")
        self.search = ctk.CTkEntry(head, width=210, height=30, corner_radius=8,
                                   fg_color=T.CARD_ALT, border_color=T.BORDER, border_width=1,
                                   placeholder_text="Ürün ara…", placeholder_text_color=T.MUTED,
                                   text_color=T.TEXT, font=T.font(10))
        self.search.pack(side="right")
        self.search.bind("<KeyRelease>", lambda _e: self.table.set_query(self.search.get()))
        self.table = W.PriceTable(card, codes=T.GOLD_CODES)
        self.table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def update_prices(self, prices):
        for code, card in self.stats.items():
            card.update_price(prices.get(code))
        self.table.update_prices(prices)


class SilverPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.range = "1G"
        self.points = []
        page_header(self, "Gümüş Fiyatları", "Gümüş, platin ve paladyum piyasaları")

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", pady=(0, 12))
        self.stats = {}
        for i, code in enumerate(["GUMUSTRY", "GUMUSUSD", "XAGUSD"]):
            top.grid_columnconfigure(i, weight=1, uniform="ss")
            card = MiniStat(top, code)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0))
            self.stats[code] = card

        chart_card = W.Card(self)
        chart_card.pack(fill="x", pady=(0, 12))
        head = ctk.CTkFrame(chart_card, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 2))
        W.icon_label(head, "silver", 14, T.TEXT_SOFT).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(head, text="GÜMÜŞ / TL", font=T.font(11, "semibold"),
                     text_color=T.TEXT).pack(side="left")
        self.tabs = W.RangeTabs(head, self._change_range, selected="1G")
        self.tabs.pack(side="right")
        self.chart = Chart(chart_card, self.app.asset_dir, height=220, bg=T.CARD,
                           line=T.TEXT_SOFT, range_key="1G")
        self.chart.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        card = W.Card(self)
        card.pack(fill="both", expand=True)
        ctk.CTkLabel(card, text="Kıymetli Madenler", font=T.font(12, "semibold"),
                     text_color=T.TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        self.table = W.PriceTable(card, codes=T.METAL_CODES)
        self.table.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.load()

    def _change_range(self, key):
        if key != "1G" and not self.app.is_premium():
            self.tabs.set(self.range)
            self.app.require_premium("Bu grafik aralığı")
            return
        self.range = key
        self.chart.set_data([], key)
        self.load()

    def on_license_change(self):
        if self.range != "1G" and not self.app.is_premium():
            self.range = "1G"
            self.tabs.set("1G")
            self.chart.set_data([], "1G")
            self.load()

    def load(self):
        self.app.load_history("GUMUSTRY", self.range, self._history)

    def _history(self, points):
        self.points = list(points)
        self.chart.set_data(self.points, self.range)

    def update_prices(self, prices):
        for code, card in self.stats.items():
            card.update_price(prices.get(code))
        self.table.update_prices(prices)
        data = prices.get("GUMUSTRY")
        if data and self.points:
            DashboardPage._push_live(self.points, data)
            self.chart.set_data(self.points, self.range)


# --------------------------------------------------------------- PİYASA ÖZETİ
class MarketPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Piyasa Özeti", "Tüm ürünler, canlı alış ve satış fiyatları")
        card = W.Card(self)
        card.pack(fill="both", expand=True)
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=14, pady=(12, 6))
        self.filters = W.PillTabs(
            head, options=[("Tümü", "Tümü"), ("Altın", "Altın"), ("Gümüş", "Gümüş"), ("Döviz", "Döviz")],
            command=self._filter, selected="Tümü", height=28,
        )
        self.filters.pack(side="left")
        self.search = ctk.CTkEntry(head, width=210, height=28, corner_radius=8,
                                   fg_color=T.CARD_ALT, border_color=T.BORDER, border_width=1,
                                   placeholder_text="Ürün ara…", placeholder_text_color=T.MUTED,
                                   text_color=T.TEXT, font=T.font(10))
        self.search.pack(side="right")
        self.search.bind("<KeyRelease>", lambda _e: self.table.set_query(self.search.get()))
        self.table = W.PriceTable(card)
        self.table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _filter(self, value):
        mapping = {
            "Tümü": None,
            "Altın": T.GOLD_CODES,
            "Gümüş": T.SILVER_CODES,
            "Döviz": {c for c in T.NAMES if T.category(c) == "doviz"},
        }
        self.table.codes = mapping.get(value)
        self.table._layout()

    def update_prices(self, prices):
        self.table.update_prices(prices)


# ------------------------------------------------------------------- GRAFİKLER
class ChartsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.range = "1G"
        self.code = "ALTIN"
        self.points = []
        page_header(self, "Grafikler", "İnteraktif fiyat geçmişi ve piyasa analizi")

        card = W.Card(self)
        card.pack(fill="both", expand=True)
        head = ctk.CTkFrame(card, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(14, 4))
        self.names = sorted(T.NAMES, key=lambda c: T.display_name(c))
        self.option = ctk.CTkOptionMenu(
            head, values=[T.display_name(c) for c in self.names], width=220, height=30,
            corner_radius=8, font=T.font(10), fg_color=T.CARD_ALT,
            button_color=T.CARD_HOVER, button_hover_color=T.BORDER,
            dropdown_fg_color=T.CARD, dropdown_hover_color=T.CARD_HOVER,
            dropdown_text_color=T.TEXT, text_color=T.TEXT,
            command=self._change_code,
        )
        self.option.set("Gram Altın")
        self.option.pack(side="left")
        self.tabs = W.RangeTabs(head, self._change_range, selected="1G")
        self.tabs.pack(side="right")

        self.price = ctk.CTkLabel(card, text="—", font=T.font(30, "semibold"),
                                  text_color=T.TEXT, anchor="w")
        self.price.pack(fill="x", padx=16, pady=(6, 0))
        self.change = ctk.CTkLabel(card, text="—", font=T.font(11, "semibold"),
                                   text_color=T.MUTED, anchor="w")
        self.change.pack(fill="x", padx=16, pady=(0, 4))

        self.chart = Chart(card, self.app.asset_dir, height=300, bg=T.CARD, line=T.GOLD)
        self.chart.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        stats = ctk.CTkFrame(card, fg_color="transparent")
        stats.pack(fill="x", padx=16, pady=(0, 14))
        self.stat_labels = {}
        for i, key in enumerate(("Alış", "Satış", "Düşük", "Yüksek", "Kapanış")):
            stats.grid_columnconfigure(i, weight=1, uniform="cps")
            box = ctk.CTkFrame(stats, fg_color=T.CARD_ALT, corner_radius=10)
            box.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 6, 0))
            ctk.CTkLabel(box, text=key, font=T.font(9), text_color=T.MUTED).pack(anchor="w", padx=12, pady=(8, 0))
            lab = ctk.CTkLabel(box, text="—", font=T.font(12, "semibold"), text_color=T.TEXT)
            lab.pack(anchor="w", padx=12, pady=(0, 8))
            self.stat_labels[key] = lab
        self.load()
        self.lock = PremiumLock(
            self, app, "Grafikler Premium Özelliktir",
            "Tüm ürünlerde 1H / 1A / 3A / 1Y / Tümü aralıkları,\ndetaylı fiyat analizi ve canlı grafik takibi.",
        )
        self.lock.set_locked(not app.is_premium())

    def on_license_change(self):
        self.lock.set_locked(not self.app.is_premium())

    def _change_code(self, value):
        self.code = next((c for c in self.names if T.display_name(c) == value), "ALTIN")
        self.load()

    def _change_range(self, key):
        self.range = key
        self.chart.set_data([], key)
        self.load()

    def load(self):
        self.chart.set_data([], self.range)
        self.app.load_history(self.code, self.range, self._history)

    def _history(self, points):
        self.points = list(points)
        self.chart.set_data(self.points, self.range)

    def update_prices(self, prices):
        data = prices.get(self.code)
        if not data:
            return
        self.price.configure(text=T.tr_num(data.get("satis")))
        set_change(self.change, data)
        for key, field in (("Alış", "alis"), ("Satış", "satis"), ("Düşük", "dusuk"),
                           ("Yüksek", "yuksek"), ("Kapanış", "kapanis")):
            self.stat_labels[key].configure(text=T.tr_num(data.get(field)))
        if self.points:
            DashboardPage._push_live(self.points, data)
            self.chart.set_data(self.points, self.range)


# ---------------------------------------------------------------------- ALARM
class AlarmPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Alarm Kur", "Fiyat seviyesine ulaşınca bildirim alın")
        form = W.Card(self)
        form.pack(fill="x", pady=(0, 12))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=16)
        self.names = sorted(T.NAMES, key=lambda c: T.display_name(c))
        self.option = ctk.CTkOptionMenu(
            row, values=[T.display_name(c) for c in self.names], width=210, height=34,
            corner_radius=8, font=T.font(10), fg_color=T.CARD_ALT,
            button_color=T.CARD_HOVER, button_hover_color=T.BORDER,
            dropdown_fg_color=T.CARD, dropdown_hover_color=T.CARD_HOVER,
            dropdown_text_color=T.TEXT, text_color=T.TEXT,
        )
        self.option.set("Gram Altın")
        self.option.pack(side="left", padx=(0, 8))
        self.condition = W.PillTabs(
            row, options=[("Üstüne çıkınca", "Üstüne çıkınca"), ("Altına inince", "Altına inince")],
            command=lambda _k: None, selected="Üstüne çıkınca", height=34,
        )
        self.condition.pack(side="left", padx=(0, 8))
        self.price_entry = ctk.CTkEntry(
            row, width=130, height=34, corner_radius=8, fg_color=T.CARD_ALT,
            border_color=T.BORDER, border_width=1, placeholder_text="Fiyat (₺)",
            placeholder_text_color=T.MUTED, text_color=T.TEXT, font=T.font(10),
        )
        self.price_entry.pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            row, text="Alarm Ekle", width=110, height=34, corner_radius=8,
            font=T.font(10, "semibold"), fg_color=T.GOLD, hover_color=T.GOLD_LIGHT,
            text_color="#17130A", command=self._add,
        ).pack(side="left")

        list_card = W.Card(self)
        list_card.pack(fill="both", expand=True)
        ctk.CTkLabel(list_card, text="Aktif Alarmlar", font=T.font(12, "semibold"),
                     text_color=T.TEXT).pack(anchor="w", padx=14, pady=(12, 6))
        self.list_frame = ctk.CTkScrollableFrame(
            list_card, fg_color="transparent",
            scrollbar_button_color=T.BORDER, scrollbar_button_hover_color=T.GOLD_DEEP,
        )
        self.list_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.refresh()
        self.lock = PremiumLock(
            self, app, "Fiyat Alarmları Premium Özelliktir",
            "İstediğiniz ürüne sınırsız alarm kurun; fiyat seviyeye\nulaşınca masaüstü bildirimi ve sesli uyarı alın.",
        )
        self.lock.set_locked(not app.is_premium())

    def on_license_change(self):
        self.lock.set_locked(not self.app.is_premium())

    def _add(self):
        name = self.option.get()
        code = next((c for c in self.names if T.display_name(c) == name), None)
        try:
            target = float(self.price_entry.get().replace(".", "").replace(",", "."))
        except ValueError:
            self.app.toast("Geçerli bir fiyat girin.")
            return
        if not code or target <= 0:
            self.app.toast("Geçerli bir ürün ve fiyat seçin.")
            return
        self.app.add_alarm(code, self.condition.get(), target)
        self.price_entry.delete(0, "end")
        self.refresh()

    def refresh(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        if not self.app.alarms:
            ctk.CTkLabel(self.list_frame, text="Henüz alarm yok. Yukarıdan ekleyebilirsiniz.",
                         font=T.font(10), text_color=T.MUTED).pack(pady=30)
            return
        for alarm in self.app.alarms:
            row = ctk.CTkFrame(self.list_frame, fg_color=T.CARD_ALT, corner_radius=8)
            row.pack(fill="x", pady=2)
            cond = "üstüne" if alarm["condition"] == "Üstüne çıkınca" else "altına"
            ctk.CTkLabel(
                row, text=f"{T.display_name(alarm['code'])}  ·  {T.tr_num(alarm['target'])} ₺ {cond}",
                font=T.font(10), text_color=T.TEXT_SOFT, anchor="w",
            ).pack(side="left", padx=12, pady=9)
            ctk.CTkButton(
                row, text=W.ICONS["delete"], width=28, height=26, corner_radius=6,
                fg_color="transparent", hover_color=T.BORDER, text_color=T.RED,
                font=(W.ICON_FONT, 12), command=lambda a=alarm: self._remove(a),
            ).pack(side="right", padx=8)

    def _remove(self, alarm):
        self.app.remove_alarm(alarm)
        self.refresh()


# ------------------------------------------------------------------ BİLDİRİMLER
class NotificationsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        head = page_header(self, "Bildirimler", "Tetiklenen alarmlar ve sistem mesajları")
        ctk.CTkButton(
            head, text="Temizle", width=80, height=28, corner_radius=8,
            font=T.font(9, "semibold"), fg_color=T.CARD, hover_color=T.CARD_HOVER,
            border_width=1, border_color=T.BORDER, text_color=T.TEXT_SOFT,
            command=self._clear,
        ).place(relx=1.0, rely=0.0, anchor="ne")
        card = W.Card(self)
        card.pack(fill="both", expand=True)
        self.list_frame = ctk.CTkScrollableFrame(
            card, fg_color="transparent",
            scrollbar_button_color=T.BORDER, scrollbar_button_hover_color=T.GOLD_DEEP,
        )
        self.list_frame.pack(fill="both", expand=True, padx=10, pady=10)

    def _clear(self):
        self.app.clear_notifications()
        self.refresh()

    def refresh(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        if not self.app.notifications:
            ctk.CTkLabel(self.list_frame, text="Bildirim yok.", font=T.font(10),
                         text_color=T.MUTED).pack(pady=40)
            return
        for note in reversed(self.app.notifications):
            row = ctk.CTkFrame(self.list_frame, fg_color=T.CARD_ALT, corner_radius=8)
            row.pack(fill="x", pady=2)
            ctk.CTkLabel(row, text="●", font=T.font(8), text_color=T.GOLD).pack(side="left", padx=(12, 8), pady=10)
            ctk.CTkLabel(row, text=note["text"], font=T.font(10), text_color=T.TEXT_SOFT,
                         anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(row, text=note["time"], font=T.font(9), text_color=T.MUTED).pack(side="right", padx=12)

    def on_show(self):
        self.refresh()


# -------------------------------------------------------------------- AYARLAR
class SettingsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Ayarlar", "Uygulama tercihleri ve veri bilgileri")
        card = W.Card(self)
        card.pack(fill="x", pady=(0, 12))

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(14, 8))
        ctk.CTkLabel(row, text="Alarm sesi", font=T.font(11), text_color=T.TEXT).pack(side="left")
        self.sound = ctk.CTkSwitch(row, text="", width=44, progress_color=T.GOLD,
                                   button_color=T.TEXT_SOFT, button_hover_color=T.TEXT,
                                   command=self._toggle_sound)
        self.sound.pack(side="right")
        if self.app.settings.get("sound", True):
            self.sound.select()

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER_SOFT).pack(fill="x", padx=16)

        row2 = ctk.CTkFrame(card, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(row2, text="Grafik önbelleği", font=T.font(11), text_color=T.TEXT).pack(side="left")
        ctk.CTkButton(row2, text="Temizle", width=80, height=28, corner_radius=8,
                      font=T.font(9, "semibold"), fg_color=T.CARD_ALT, hover_color=T.CARD_HOVER,
                      border_width=1, border_color=T.BORDER, text_color=T.TEXT_SOFT,
                      command=self._clear_cache).pack(side="right")

        ctk.CTkFrame(card, height=1, fg_color=T.BORDER_SOFT).pack(fill="x", padx=16)
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(fill="x", padx=16, pady=12)
        ctk.CTkLabel(info, text="Veri akışı", font=T.font(11), text_color=T.TEXT).pack(side="left")
        ctk.CTkLabel(info, text="Canlı websocket  •  Tarihsel grafikler", font=T.font(9),
                     text_color=T.MUTED).pack(side="right")

    def _toggle_sound(self):
        self.app.settings["sound"] = bool(self.sound.get())
        self.app.save_settings()

    def _clear_cache(self):
        from feed_client import clear_history_cache
        clear_history_cache()
        self.app.toast("Grafik önbelleği temizlendi.")


# -------------------------------------------------------------------- HAKKINDA
class AboutPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Hakkında", "GOLDORA marka ve ürün bilgileri")
        card = W.Card(self)
        card.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=40, pady=34, anchor="nw")

        try:
            img = ctk.CTkImage(light_image=Image.open(self.app.logo_path),
                               dark_image=Image.open(self.app.logo_path),
                               size=(72, 72))
            self._logo = img
            ctk.CTkLabel(inner, text="", image=img).pack(anchor="w")
        except Exception:
            pass
        ctk.CTkLabel(inner, text="GOLDORA", font=T.font(30, "bold"), text_color=T.GOLD).pack(anchor="w", pady=(12, 0))
        ctk.CTkLabel(inner, text="The Pulse of Gold.", font=T.font(14, "medium"),
                     text_color=T.TEXT_SOFT).pack(anchor="w", pady=(2, 16))
        ctk.CTkLabel(
            inner,
            text="Altın, gümüş ve döviz piyasalarını tek ekranda takip etmek için\ntasarlanmış premium masaüstü piyasa terminali.",
            font=T.font(11), text_color=T.MUTED, justify="left",
        ).pack(anchor="w", pady=(0, 18))

        for text in ("Canlı websocket fiyat akışı ve otomatik yeniden bağlanma",
                     "1G / 1H / 1A / 3A / 1Y / Tümü aralıklarında grafikler",
                     "Fiyat alarmları ve bildirim merkezi",
                     "Canlı piyasa haberleri ve dünya endeksleri (BIST, DAX, S&P, NASDAQ, BTC)",
                     "Premium üyelik: gelişmiş grafikler ve sınırsız alarm",
                     "CSV dışa aktarma ve hızlı arama"):
            row = ctk.CTkFrame(inner, fg_color="transparent")
            row.pack(anchor="w", pady=2)
            ctk.CTkLabel(row, text="◆", font=T.font(8), text_color=T.GOLD).pack(side="left", padx=(0, 8))
            ctk.CTkLabel(row, text=text, font=T.font(10), text_color=T.TEXT_SOFT).pack(side="left")

        ctk.CTkLabel(inner, text="Sürüm 2.1  •  Windows", font=T.font(9), text_color=T.MUTED).pack(anchor="w", pady=(18, 0))
        ctk.CTkLabel(inner, text="Veriler bilgilendirme amaçlıdır; yatırım tavsiyesi değildir.",
                     font=T.font(9), text_color=T.MUTED).pack(anchor="w", pady=(4, 0))


# -------------------------------------------------------------------- PREMIUM
class PremiumPage(Page):
    FEATURES = [
        ("58 ürün canlı fiyat takibi", True, True),
        ("Ana sayfa panoları ve piyasa özeti", True, True),
        ("Günlük (1G) grafikler", True, True),
        ("Gelişmiş aralıklar: 1H / 1A / 3A / 1Y / Tümü", False, True),
        ("Grafikler sayfası: tüm ürünler, detaylı analiz", False, True),
        ("Sınırsız fiyat alarmı", False, True),
        ("Sesli uyarı ve bildirim merkezi", False, True),
    ]

    def __init__(self, master, app):
        super().__init__(master, app)
        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", corner_radius=0,
            scrollbar_button_color=T.BORDER_SOFT, scrollbar_button_hover_color=T.GOLD_DEEP,
        )
        self.scroll.pack(fill="both", expand=True)
        self.body = ctk.CTkFrame(self.scroll, fg_color="transparent")
        self.body.pack(fill="both", expand=True)
        self.refresh()

    def on_show(self):
        self.refresh()

    def on_license_change(self):
        self.refresh()

    def refresh(self):
        for w in self.body.winfo_children():
            w.destroy()
        if self.app.is_premium():
            self._build_active()
        else:
            self._build_offer()

    # --- yükseltme teklifi -------------------------------------------------
    def _build_offer(self):
        page_header(self.body, "Premium Üyelik",
                    "Gelişmiş grafikler ve fiyat alarmları ile piyasayı eksiksiz takip edin")

        plans = ctk.CTkFrame(self.body, fg_color="transparent")
        plans.pack(fill="x", pady=(0, 12))
        for i, (title, days, note, highlight) in enumerate((
            ("Aylık Üyelik", "30 gün", "Esnek, kısa dönem takip", False),
            ("Yıllık Üyelik", "365 gün", "En avantajlı seçenek", True),
        )):
            card = W.Card(plans, border_color=T.GOLD if highlight else T.BORDER)
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            plans.grid_columnconfigure(i, weight=1, uniform="plan")
            inner = ctk.CTkFrame(card, fg_color="transparent")
            inner.pack(fill="x", padx=18, pady=16)
            top = ctk.CTkFrame(inner, fg_color="transparent")
            top.pack(fill="x")
            W.icon_label(top, "crown", 18, T.GOLD).pack(side="left")
            ctk.CTkLabel(top, text=title, font=T.font(13, "semibold"),
                         text_color=T.TEXT).pack(side="left", padx=(8, 0))
            if highlight:
                ctk.CTkLabel(top, text="ÖNERİLEN", font=T.font(8, "bold"),
                             text_color="#17130A", fg_color=T.GOLD, corner_radius=8,
                             width=70, height=18).pack(side="right")
            ctk.CTkLabel(inner, text=days, font=T.font(24, "bold"),
                         text_color=T.GOLD).pack(anchor="w", pady=(8, 0))
            ctk.CTkLabel(inner, text=note, font=T.font(9),
                         text_color=T.MUTED).pack(anchor="w", pady=(2, 0))

        compare = W.Card(self.body)
        compare.pack(fill="x", pady=(0, 12))
        head = ctk.CTkFrame(compare, fg_color="transparent")
        head.pack(fill="x", padx=18, pady=(14, 6))
        head.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(head, text="Özellik", font=T.font(10, "semibold"),
                     text_color=T.MUTED, anchor="w").grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(head, text="Ücretsiz", font=T.font(10, "semibold"),
                     text_color=T.TEXT_SOFT, width=90).grid(row=0, column=1)
        ctk.CTkLabel(head, text="Premium", font=T.font(10, "semibold"),
                     text_color=T.GOLD, width=90).grid(row=0, column=2)
        for text, free, prem in self.FEATURES:
            row = ctk.CTkFrame(compare, fg_color="transparent")
            row.pack(fill="x", padx=18, pady=2)
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkLabel(row, text=text, font=T.font(10), text_color=T.TEXT_SOFT,
                         anchor="w").grid(row=0, column=0, sticky="w")
            ctk.CTkLabel(row, text="✓" if free else "—", font=T.font(11, "bold"),
                         text_color=T.GREEN if free else T.MUTED, width=90).grid(row=0, column=1)
            ctk.CTkLabel(row, text="✓" if prem else "—", font=T.font(11, "bold"),
                         text_color=T.GREEN if prem else T.MUTED, width=90).grid(row=0, column=2)
        ctk.CTkFrame(compare, height=8, fg_color="transparent").pack()

        self._activation_card("Anahtarınızı Girin",
                              "Premium anahtarınız yoksa satıcınızdan temin edebilirsiniz.\n"
                              "Üyelik süresi, anahtarı girdiğiniz gün başlar.")

    # --- aktif üyelik -------------------------------------------------------
    def _build_active(self):
        info = self.app.license_info()
        page_header(self.body, "Premium Üyelik", "Üyelik durumunuz ve anahtar yönetimi")

        card = W.Card(self.body, border_color=T.GOLD)
        card.pack(fill="x", pady=(0, 12))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=18)
        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")
        W.icon_label(top, "crown", 26, T.GOLD).pack(side="left")
        ctk.CTkLabel(top, text="Premium Aktif", font=T.font(18, "bold"),
                     text_color=T.GOLD).pack(side="left", padx=(10, 0))
        ctk.CTkLabel(top, text=f"{info['label']} Üyelik", font=T.font(10, "semibold"),
                     text_color="#17130A", fg_color=T.GOLD, corner_radius=10,
                     width=110, height=24).pack(side="right")

        bits = ctk.CTkFrame(inner, fg_color="transparent")
        bits.pack(fill="x", pady=(14, 0))
        for i, (key, val) in enumerate((
            ("Bitiş Tarihi", info["expiry"].strftime("%d.%m.%Y")),
            ("Kalan Süre", f"{info['days_left']} gün"),
            ("Anahtar", info["key"]),
        )):
            bits.grid_columnconfigure(i, weight=1 if i < 2 else 2, uniform="lic")
            box = ctk.CTkFrame(bits, fg_color=T.CARD_ALT, corner_radius=10)
            box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0))
            ctk.CTkLabel(box, text=key, font=T.font(9), text_color=T.MUTED).pack(
                anchor="w", padx=12, pady=(8, 0))
            ctk.CTkLabel(box, text=val, font=T.font(11 if i == 2 else 13, "semibold"),
                         text_color=T.TEXT).pack(anchor="w", padx=12, pady=(0, 8))

        ctk.CTkButton(
            inner, text="Anahtarı Bu Cihazdan Kaldır", width=200, height=30, corner_radius=8,
            font=T.font(9, "semibold"), fg_color="transparent", hover_color=T.CARD_HOVER,
            border_width=1, border_color=T.BORDER, text_color=T.RED,
            command=self._deactivate,
        ).pack(anchor="w", pady=(14, 0))

        self._activation_card("Süreyi Uzatın",
                              "Yeni bir anahtar girerek üyeliğinizi bitiş tarihinden itibaren uzatabilirsiniz.")

    def _activation_card(self, title, note):
        card = W.Card(self.body)
        card.pack(fill="x", pady=(0, 12))
        ctk.CTkLabel(card, text=title, font=T.font(12, "semibold"),
                     text_color=T.TEXT).pack(anchor="w", padx=18, pady=(14, 2))
        ctk.CTkLabel(card, text=note, font=T.font(9), text_color=T.MUTED,
                     justify="left").pack(anchor="w", padx=18)
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(10, 16))
        entry = ctk.CTkEntry(
            row, height=38, corner_radius=8, fg_color=T.CARD_ALT,
            border_color=T.BORDER, border_width=1,
            placeholder_text="GOLD-XXXXXX-XXXXXX-XXXXXX-XXXXXX",
            placeholder_text_color=T.MUTED, text_color=T.TEXT, font=T.font(11),
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        entry.bind("<Return>", lambda _e: self._activate(entry))
        ctk.CTkButton(
            row, text="Etkinleştir", width=130, height=38, corner_radius=8,
            font=T.font(11, "semibold"), fg_color=T.GOLD, hover_color=T.GOLD_LIGHT,
            text_color="#17130A", command=lambda: self._activate(entry),
        ).pack(side="left")

    def _activate(self, entry):
        key = entry.get().strip()
        if not key:
            self.app.toast("Bir anahtar girin.")
            return
        if self.app.activate_license(key):
            entry.delete(0, "end")
            self.refresh()

    def _deactivate(self):
        self.app.deactivate_license()
        self.refresh()


# -------------------------------------------------------------------- HABERLER
class NewsPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        page_header(self, "Piyasa Haberleri",
                    "Canlı RSS akışı · başlıklar özgün kaynaklarına aittir · tıklayınca kaynağın sitesine gider")
        self.thumbs = load_thumbs(self.app.asset_dir)
        card = W.Card(self)
        card.pack(fill="both", expand=True)
        self.list_frame = ctk.CTkScrollableFrame(
            card, fg_color="transparent",
            scrollbar_button_color=T.BORDER, scrollbar_button_hover_color=T.GOLD_DEEP,
        )
        self.list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(self.list_frame, text="Haber akışı bekleniyor…", font=T.font(10),
                     text_color=T.MUTED).pack(pady=40)

    def update_news(self, items):
        for w in self.list_frame.winfo_children():
            w.destroy()
        if not items:
            ctk.CTkLabel(self.list_frame, text="Haber akışı bekleniyor…", font=T.font(10),
                         text_color=T.MUTED).pack(pady=40)
            return
        for item in items:
            W.NewsRow(self.list_frame, item, thumb=self.thumbs.get(item.get("category")),
                      wraplength=760, on_open=open_news).pack(fill="x", pady=4, padx=4)


PAGES = {
    "ana": DashboardPage,
    "altin": GoldPage,
    "gumus": SilverPage,
    "ozet": MarketPage,
    "haber": NewsPage,
    "grafik": ChartsPage,
    "alarm": AlarmPage,
    "bildirim": NotificationsPage,
    "premium": PremiumPage,
    "ayarlar": SettingsPage,
    "hakkinda": AboutPage,
}
