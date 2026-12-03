"""GOLDORA — The Pulse of Gold. Premium masaüstü piyasa terminali."""

import ctypes
import json
import os
import queue
import sys
import threading
import time
import winsound
from datetime import date, datetime

import customtkinter as ctk
from PIL import Image

import fonts
import licensing
import theme as T
import widgets as W
from banner import ensure_banner
from extra_feeds import PeriodicFeed, fetch_news, fetch_world
from feed_client import MarketFeed, clear_history_cache, fetch_history
from pages import PAGES

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

APP_NAME = "GOLDORA"
FROZEN = getattr(sys, "frozen", False)
if FROZEN:
    RES_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    DATA_DIR = os.path.dirname(sys.executable)
else:
    RES_DIR = DATA_DIR = os.path.dirname(os.path.abspath(__file__))

ASSET_DIR = os.path.join(RES_DIR, "assets")
STORE_PATH = os.path.join(DATA_DIR, "goldora_data.json")

fonts.register(ASSET_DIR)

NAV = [
    ("ana", "Ana Sayfa", "home"),
    ("altin", "Altın Fiyatları", "gold"),
    ("gumus", "Gümüş Fiyatları", "silver"),
    ("ozet", "Piyasa Özeti", "market"),
    ("haber", "Haberler", "news"),
    ("grafik", "Grafikler", "chart"),
    ("alarm", "Alarm Kur", "alarm"),
    ("bildirim", "Bildirimler", "bell"),
    ("premium", "Premium", "crown"),
    ("ayarlar", "Ayarlar", "settings"),
    ("hakkinda", "Hakkında", "info"),
]


def ensure_icon():
    ico = os.path.join(ASSET_DIR, "icon.ico")
    png = os.path.join(ASSET_DIR, "logo_tile.png")
    return (ico if os.path.exists(ico) else None), (png if os.path.exists(png) else None)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        self.title("GOLDORA  •  The Pulse of Gold")

        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1600, sw - 60), min(900, sh - 90)
        self.geometry(f"{w}x{h}+{max(10, (sw - w) // 2)}+{max(10, (sh - h) // 2 - 20)}")
        self.minsize(1280, 720)
        self.configure(fg_color=T.BG)

        self.ico_path, self.logo_path = ensure_icon()
        try:
            if self.ico_path:
                self.iconbitmap(self.ico_path)
        except Exception:
            pass

        self.banner_path = ensure_banner(ASSET_DIR)
        self.asset_dir = ASSET_DIR

        self.prices = {}
        self.news_items = []
        self.world_items = []
        self.status = "connecting"
        self.last_update = None
        self.current = None
        self.dirty = True
        self._last_alarm = 0
        self._toast = None

        state = self._load_state()
        self.alarms = state.get("alarms", [])
        self.notifications = state.get("notifications", [])
        self.settings = state.get("settings", {"sound": True})
        self.unread = state.get("unread", 0)
        self.license = state.get("license")
        self.license_history = state.get("license_history", {})
        self._last_seen = float(state.get("last_seen", 0))
        self._premium_cached = self.is_premium()
        self._last_lic_check = time.time()

        self.feed_q = queue.Queue()
        self.ui_q = queue.Queue()

        self._build_sidebar()
        self._build_topbar()
        self._build_pages()
        self._dark_titlebar()

        self.feed = MarketFeed(
            on_update=lambda data: self.feed_q.put(("prices", data)),
            on_status=lambda state, detail="": self.feed_q.put(("status", state, detail)),
        )
        self.feed.start()
        self.news_feed = PeriodicFeed(fetch_news, 300, lambda items: self.feed_q.put(("news", items)))
        self.world_feed = PeriodicFeed(fetch_world, 60, lambda items: self.feed_q.put(("world", items)))
        self.news_feed.start()
        self.world_feed.start()

        self.after(100, self._drain_feed)
        self.after(80, self._drain_ui)
        self.after(500, self._render)
        self._update_badges()
        self.bind("<Control-f>", self._focus_search)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ UI
    def _dark_titlebar(self):
        try:
            self.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            on = ctypes.c_int(1)
            for attr in (20, 19):
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(on), ctypes.sizeof(on))
        except Exception:
            pass

    def _build_sidebar(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        side = ctk.CTkFrame(self, width=248, fg_color=T.SIDEBAR, corner_radius=0)
        side.grid(row=0, column=0, rowspan=2, sticky="nsew")
        side.grid_propagate(False)

        brand = ctk.CTkFrame(side, fg_color="transparent")
        brand.pack(fill="x", padx=18, pady=(22, 6))
        try:
            logo = Image.open(self.logo_path)
            self._logo_img = ctk.CTkImage(light_image=logo, dark_image=logo, size=(40, 40))
            ctk.CTkLabel(brand, text="", image=self._logo_img, width=40).pack(side="left")
        except Exception:
            pass
        btxt = ctk.CTkFrame(brand, fg_color="transparent")
        btxt.pack(side="left", padx=(10, 0))
        line = ctk.CTkFrame(btxt, fg_color="transparent")
        line.pack(anchor="w")
        ctk.CTkLabel(line, text="GOLD", font=T.font(18, "bold"), text_color=T.GOLD).pack(side="left")
        ctk.CTkLabel(line, text="ORA", font=T.font(18, "bold"), text_color=T.TEXT).pack(side="left")
        ctk.CTkLabel(btxt, text="The Pulse of Gold.", font=T.font(8, "medium"),
                     text_color=T.MUTED).pack(anchor="w", pady=(2, 0))

        ctk.CTkFrame(side, height=1, fg_color=T.BORDER_SOFT).pack(fill="x", padx=18, pady=(18, 14))

        self.nav_items = {}
        for key, label, icon in NAV:
            item = W.NavItem(side, icon, label, command=lambda k=key: self.show_page(k))
            item.pack(fill="x", padx=10, pady=1)
            self.nav_items[key] = item

        # Alt üyelik kartı
        ctk.CTkLabel(side, text="Sürüm 2.1", font=T.font(8), text_color=T.MUTED).pack(side="bottom", pady=(0, 8))
        card = ctk.CTkFrame(side, fg_color="#141518", corner_radius=12,
                            border_width=1, border_color=T.BORDER)
        card.pack(side="bottom", fill="x", padx=12, pady=(0, 10))
        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(padx=12, pady=10, anchor="w")
        W.icon_label(inner, "crown", 15, T.GOLD).pack(anchor="w")
        self.side_card_title = ctk.CTkLabel(inner, text="GOLDORA", font=T.font(11, "bold"),
                                            text_color=T.GOLD)
        self.side_card_title.pack(anchor="w", pady=(4, 0))
        self.side_card_sub = ctk.CTkLabel(inner, text="Premium Market\nTracking Platform",
                                          font=T.font(8), text_color=T.MUTED, justify="left")
        self.side_card_sub.pack(anchor="w", pady=(2, 0))
        for w in (card, inner) + tuple(inner.winfo_children()):
            w.bind("<Button-1>", lambda _e: self.show_page("premium"))
        self._apply_license_card()

    def _build_topbar(self):
        top = ctk.CTkFrame(self, fg_color=T.BG, corner_radius=0, height=62)
        top.grid(row=0, column=1, sticky="ew")
        top.grid_propagate(False)
        top.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(top, fg_color="transparent")
        left.grid(row=0, column=0, sticky="w", padx=(24, 0), pady=14)

        self.status_pill = ctk.CTkFrame(left, fg_color="#12271E", corner_radius=13)
        self.status_pill.pack(side="left")
        self.status_dot = ctk.CTkLabel(self.status_pill, text="●", font=T.font(8),
                                       text_color=T.GREEN, width=10)
        self.status_dot.pack(side="left", padx=(10, 0), pady=4)
        self.status_text = ctk.CTkLabel(self.status_pill, text="CANLI", font=T.font(9, "bold"),
                                        text_color=T.GREEN)
        self.status_text.pack(side="left", padx=(4, 10))

        ctk.CTkLabel(left, text="Son Güncelleme:", font=T.font(9), text_color=T.MUTED).pack(
            side="left", padx=(18, 6))
        self.updated_label = ctk.CTkLabel(left, text="—", font=T.font(9, "medium"),
                                          text_color=T.TEXT_SOFT)
        self.updated_label.pack(side="left")

        self.refresh_btn = ctk.CTkButton(
            left, text=W.ICONS["refresh"], width=30, height=30, corner_radius=8,
            font=(W.ICON_FONT, 12), fg_color="transparent", hover_color=T.CARD_HOVER,
            text_color=T.MUTED, command=self.refresh_data,
        )
        self.refresh_btn.pack(side="left", padx=(12, 0))

        right = ctk.CTkFrame(top, fg_color="transparent")
        right.grid(row=0, column=2, sticky="e", padx=(0, 22), pady=14)

        bell_wrap = ctk.CTkFrame(right, fg_color="transparent", width=38, height=32)
        bell_wrap.pack(side="left", padx=(0, 6))
        bell_wrap.pack_propagate(False)
        ctk.CTkButton(
            bell_wrap, text=W.ICONS["bell"], width=34, height=32, corner_radius=8,
            font=(W.ICON_FONT, 15), fg_color="transparent", hover_color=T.CARD_HOVER,
            text_color=T.TEXT_SOFT, command=lambda: self.show_page("bildirim"),
        ).place(x=0, y=0)
        self.bell_badge = ctk.CTkLabel(bell_wrap, text="", width=16, height=16, corner_radius=8,
                                       fg_color=T.RED, text_color="white", font=T.font(8, "bold"))
        self.bell_badge.place(x=22, y=0)
        self.bell_badge.place_forget()

        ctk.CTkButton(
            right, text=W.ICONS["settings"], width=34, height=32, corner_radius=8,
            font=(W.ICON_FONT, 15), fg_color="transparent", hover_color=T.CARD_HOVER,
            text_color=T.TEXT_SOFT, command=lambda: self.show_page("ayarlar"),
        ).pack(side="left")

        ctk.CTkFrame(self, height=1, fg_color=T.BORDER_SOFT).grid(
            row=0, column=1, sticky="sew", pady=(61, 0))

    def _build_pages(self):
        self.host = ctk.CTkFrame(self, fg_color=T.BG, corner_radius=0)
        self.host.grid(row=1, column=1, sticky="nsew", padx=24, pady=(6, 18))
        self.host.grid_rowconfigure(0, weight=1)
        self.host.grid_columnconfigure(0, weight=1)

        self.pages = {}
        for key, cls in PAGES.items():
            page = cls(self.host, self)
            page.grid(row=0, column=0, sticky="nsew")
            page.grid_remove()
            self.pages[key] = page
        self.show_page(os.environ.get("GOLDORA_PAGE", "ana"))

    # ------------------------------------------------------------- routing
    def show_page(self, key):
        if key not in self.pages:
            return
        if self.current == key:
            return
        if self.current:
            self.pages[self.current].grid_remove()
        self.current = key
        self.pages[key].grid()
        self.pages[key].on_show()
        for k, item in self.nav_items.items():
            item.set_active(k == key)
        if key == "bildirim":
            self.unread = 0
            self._save_state()
            self._update_badges()
        if self.prices:
            self.pages[key].update_prices(self.prices)

    def _focus_search(self, _event=None):
        page = self.pages.get(self.current)
        entry = getattr(page, "search", None)
        if entry:
            entry.focus_set()

    # -------------------------------------------------------------- stream
    def _drain_feed(self):
        try:
            while True:
                item = self.feed_q.get_nowait()
                if item[0] == "prices":
                    self.prices.update(item[1])
                    self.last_update = time.time()
                    self.dirty = True
                elif item[0] == "news":
                    self.news_items = item[1]
                    for key in ("ana", "haber"):
                        page = self.pages.get(key)
                        if page:
                            page.update_news(self.news_items)
                elif item[0] == "world":
                    self.world_items = item[1]
                    page = self.pages.get("ana")
                    if page:
                        page.update_world(self.world_items)
                else:
                    self.status = item[1]
                    self._apply_status()
        except queue.Empty:
            pass
        self.after(100, self._drain_feed)

    def _drain_ui(self):
        try:
            while True:
                fn = self.ui_q.get_nowait()
                try:
                    fn()
                except Exception:
                    pass
        except queue.Empty:
            pass
        self.after(80, self._drain_ui)

    def post(self, fn):
        self.ui_q.put(fn)

    def load_history(self, code, range_key, callback):
        def work():
            try:
                points = fetch_history(code, range_key)
            except Exception:
                points = []
            self.post(lambda: callback(points))
        threading.Thread(target=work, daemon=True, name="goldora-history").start()

    def _apply_status(self):
        mapping = {
            "connected": ("CANLI", T.GREEN, "#12271E"),
            "connecting": ("BAĞLANIYOR", T.GOLD, "#2A2416"),
            "reconnecting": ("YENİDEN BAĞLANIYOR", T.GOLD, "#2A2416"),
            "error": ("BAĞLANTI HATASI", T.RED, "#2A1618"),
        }
        text, color, bg = mapping.get(self.status, ("—", T.MUTED, T.CARD))
        self.status_text.configure(text=text, text_color=color)
        self.status_dot.configure(text_color=color)
        self.status_pill.configure(fg_color=bg)

    def _render(self):
        if time.time() - self._last_lic_check > 30:
            self._last_lic_check = time.time()
            if self.is_premium() != self._premium_cached:
                self._apply_license()
                if not self._premium_cached:
                    self.toast("Premium süreniz doldu. Ücretsiz sürüme dönüldü.")
        if self.dirty:
            self.dirty = False
            page = self.pages.get(self.current)
            if page and self.prices:
                page.update_prices(self.prices)
            if self.last_update:
                stamp = datetime.fromtimestamp(self.last_update).strftime("%d.%m.%Y %H:%M:%S")
                self.updated_label.configure(text=stamp)
            self._check_alarms()
        self.after(500, self._render)

    # -------------------------------------------------------------- alarms
    def add_alarm(self, code, condition, target):
        if not self.is_premium():
            self.require_premium("Fiyat alarmları")
            return
        self.alarms.append({
            "id": int(time.time() * 1000),
            "code": code,
            "condition": condition,
            "target": float(target),
            "active": True,
        })
        self._save_state()
        self.toast("Alarm eklendi.")

    def remove_alarm(self, alarm):
        self.alarms = [a for a in self.alarms if a["id"] != alarm["id"]]
        self._save_state()

    def _check_alarms(self):
        now = time.time()
        if now - self._last_alarm < 2:
            return
        self._last_alarm = now
        if not self.is_premium():
            return
        for alarm in self.alarms:
            if not alarm.get("active"):
                continue
            data = self.prices.get(alarm["code"])
            if not data:
                continue
            try:
                price = float(data.get("satis") or 0)
            except (TypeError, ValueError):
                continue
            target = float(alarm["target"])
            hit = price >= target if alarm["condition"] == "Üstüne çıkınca" else price <= target
            if not hit:
                continue
            alarm["active"] = False
            word = "üstüne çıktı" if alarm["condition"] == "Üstüne çıkınca" else "altına indi"
            self.notify(
                f"{T.display_name(alarm['code'])} {T.tr_num(target)} ₺ seviyesinin {word}. "
                f"Güncel: {T.tr_num(price)} ₺"
            )
        self._save_state()

    def notify(self, text):
        self.notifications.append({"text": text, "time": datetime.now().strftime("%H:%M")})
        self.unread += 1
        self._save_state()
        self._update_badges()
        self.toast(text, alarm=True)
        if self.settings.get("sound", True):
            threading.Thread(target=self._beep, daemon=True).start()
        page = self.pages.get("bildirim")
        if page and self.current == "bildirim":
            page.refresh()

    @staticmethod
    def _beep():
        try:
            winsound.Beep(1046, 140)
            time.sleep(0.06)
            winsound.Beep(1318, 160)
        except Exception:
            pass

    def clear_notifications(self):
        self.notifications = []
        self.unread = 0
        self._save_state()
        self._update_badges()

    def _update_badges(self):
        count = len([a for a in self.alarms if a.get("active")])
        self.nav_items["alarm"].set_badge(count)
        self.nav_items["bildirim"].set_badge(self.unread)
        if self.unread:
            self.bell_badge.configure(text=str(self.unread))
            self.bell_badge.place(x=22, y=0)
        else:
            self.bell_badge.place_forget()

    # --------------------------------------------------------------- misc
    def refresh_data(self):
        clear_history_cache()
        page = self.pages.get(self.current)
        if hasattr(page, "load_gram"):
            page.load_gram()
            page.load_silver()
            page.load_group()
        elif hasattr(page, "load"):
            page.load()
        self.dirty = True
        self.toast("Veriler yenilendi.")

    def toast(self, text, alarm=False):
        if self._toast is not None:
            try:
                self._toast.destroy()
            except Exception:
                pass
        frame = ctk.CTkFrame(self, fg_color=T.CARD, corner_radius=10,
                             border_width=1, border_color=T.GOLD if alarm else T.BORDER)
        frame.place(relx=0.5, rely=0.975, anchor="s")
        ctk.CTkLabel(frame, text="●", font=T.font(8), text_color=T.GOLD).pack(
            side="left", padx=(14, 8), pady=10)
        ctk.CTkLabel(frame, text=text, font=T.font(10), text_color=T.TEXT).pack(
            side="left", padx=(0, 16), pady=10)
        self._toast = frame

        def close():
            try:
                frame.destroy()
            except Exception:
                pass
            if self._toast is frame:
                self._toast = None
        self.after(3200 if alarm else 2200, close)

    # -------------------------------------------------------------- state
    def _load_state(self):
        try:
            with open(STORE_PATH, encoding="utf-8") as fh:
                return json.load(fh)
        except (OSError, ValueError):
            return {}

    def _save_state(self):
        self._last_seen = max(self._last_seen, time.time())
        try:
            with open(STORE_PATH, "w", encoding="utf-8") as fh:
                json.dump({
                    "alarms": self.alarms,
                    "notifications": self.notifications[-50:],
                    "settings": self.settings,
                    "unread": self.unread,
                    "license": self.license,
                    "license_history": self.license_history,
                    "last_seen": self._last_seen,
                }, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def save_settings(self):
        self._save_state()

    # ------------------------------------------------------------- license
    def is_premium(self):
        lic = self.license
        if not lic:
            return False
        info = licensing.parse_key(lic.get("key", ""))
        if not info:
            return False
        if not licensing.check_activation(lic.get("key"), lic.get("activated_at", ""), lic.get("sig", "")):
            return False
        if time.time() < self._last_seen - 172800:
            return False
        try:
            return date.today() <= licensing.expiry_date(info, lic["activated_at"])
        except (ValueError, KeyError):
            return False

    def license_info(self):
        lic = self.license or {}
        info = licensing.parse_key(lic.get("key", ""))
        if not info:
            return None
        expiry = licensing.expiry_date(info, lic["activated_at"])
        return {
            "label": info["label"],
            "expiry": expiry,
            "days_left": max(0, (expiry - date.today()).days),
            "key": lic["key"],
        }

    def require_premium(self, feature):
        self.toast(f"{feature} Premium üyelik gerektirir.")
        self.show_page("premium")

    def activate_license(self, key):
        key = key.strip().upper()
        info = licensing.parse_key(key)
        if not info:
            self.toast("Anahtar geçersiz. Kontrol edip tekrar deneyin.")
            return False
        if key in self.license_history:
            activated = self.license_history[key]
        else:
            current = self.license_info() if self.is_premium() else None
            if current:
                activated = datetime.combine(current["expiry"], datetime.min.time()).isoformat(timespec="seconds")
            else:
                activated = datetime.now().isoformat(timespec="seconds")
        expiry = licensing.expiry_date(info, activated)
        if expiry < date.today():
            self.toast(f"Bu anahtarın süresi {expiry:%d.%m.%Y} tarihinde dolmuş. Yeni anahtar edinin.")
            return False
        self.license = {
            "key": key,
            "activated_at": activated,
            "sig": licensing.sign_activation(key, activated),
        }
        self.license_history[key] = activated
        self._save_state()
        self._apply_license()
        self.toast(f"{info['label']} Premium etkinleştirildi. Bitiş: {expiry:%d.%m.%Y}")
        return True

    def deactivate_license(self):
        self.license = None
        self._save_state()
        self._apply_license()
        self.toast("Anahtar kaldırıldı. Ücretsiz sürüme dönüldü.")

    def _apply_license(self):
        self._premium_cached = self.is_premium()
        self._apply_license_card()
        for page in self.pages.values():
            page.on_license_change()

    def _apply_license_card(self):
        if self.is_premium():
            info = self.license_info()
            self.side_card_title.configure(text="Premium Aktif")
            self.side_card_sub.configure(text=f"{info['label']} üyelik • bitiş {info['expiry']:%d.%m.%Y}")
        else:
            self.side_card_title.configure(text="Ücretsiz Sürüm")
            self.side_card_sub.configure(text="Premium'a geçmek için tıklayın")

    def _on_close(self):
        try:
            self._save_state()
            self.feed.stop()
            self.news_feed.stop()
            self.world_feed.stop()
        finally:
            self.destroy()


def main():
    try:
        app = App()
        app.mainloop()
    except Exception:
        import traceback
        with open(os.path.join(DATA_DIR, "error.log"), "a", encoding="utf-8") as fh:
            fh.write(f"\n=== {datetime.now():%Y-%m-%d %H:%M:%S} ===\n")
            fh.write(traceback.format_exc())
        raise


if __name__ == "__main__":
    main()
