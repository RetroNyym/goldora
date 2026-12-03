"""GOLDORA Anahtar Üretici — satıcı aracı.

Üretilen anahtarlar Desktop'taki "Goldora Premium Anahtarları" klasörüne
Aylık / Yıllık alt klasörleriyle kaydedilir ve anahtar_defteri.csv'ye işlenir.
Üyelik süresi, müşterinin anahtarı uygulamaya girdiği gün başlar.
"""

import csv
import os
import sys
from datetime import date

import customtkinter as ctk

import fonts
import licensing
import theme as T

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FOLDER = os.path.join(os.path.expanduser("~"), "Desktop", "Goldora Premium Anahtarları")


def generate(plan, count, folder):
    sub = os.path.join(folder, plan)
    os.makedirs(sub, exist_ok=True)
    seq = len([f for f in os.listdir(sub) if f.endswith(".txt")])
    ledger = os.path.join(folder, "anahtar_defteri.csv")
    fresh = not os.path.exists(ledger)
    keys = []
    with open(ledger, "a", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh, delimiter=";")
        if fresh:
            writer.writerow(["Anahtar", "Plan", "Üretim Tarihi", "Durum", "Müşteri", "Aktivasyon Tarihi"])
        for i in range(count):
            key = licensing.make_key(plan)
            seq += 1
            code = "AYLIK" if plan == "Aylık" else "YILLIK"
            path = os.path.join(sub, f"{code}-{seq:03d}.txt")
            with open(path, "w", encoding="utf-8") as kf:
                kf.write(f"GOLDORA Premium Anahtarı\n")
                kf.write(f"Plan: {plan} ({licensing.PLANS['A' if plan == 'Aylık' else 'Y'][1]} gün)\n")
                kf.write(f"Üretim: {date.today():%d.%m.%Y}\n\n")
                kf.write(f"{key}\n\n")
                kf.write("Kurulum: Goldora > Premium menüsü > anahtarı yapıştır > Etkinleştir.\n")
                kf.write("Süre, anahtarın girildiği gün başlar.\n")
            writer.writerow([key, plan, f"{date.today():%d.%m.%Y}", "Bekliyor", "", ""])
            keys.append(key)
    return keys, sub


class Tool(ctk.CTk):
    def __init__(self):
        super().__init__()
        fonts.register(os.path.join(HERE, "assets"))
        ctk.set_appearance_mode("dark")
        self.title("GOLDORA Anahtar Üretici")
        self.geometry("520x430")
        self.configure(fg_color=T.BG)
        self.resizable(False, False)

        ctk.CTkLabel(self, text="GOLDORA Anahtar Üretici", font=T.font(18, "bold"),
                     text_color=T.GOLD).pack(anchor="w", padx=24, pady=(22, 2))
        ctk.CTkLabel(self, text="Satış için premium üyelik anahtarları üretin.",
                     font=T.font(10), text_color=T.MUTED).pack(anchor="w", padx=24)

        card = ctk.CTkFrame(self, fg_color=T.CARD, corner_radius=14,
                            border_width=1, border_color=T.BORDER)
        card.pack(fill="x", padx=24, pady=(16, 0))

        ctk.CTkLabel(card, text="Plan", font=T.font(10, "medium"),
                     text_color=T.TEXT_SOFT).pack(anchor="w", padx=18, pady=(14, 4))
        self.plan = ctk.CTkSegmentedButton(card, values=["Aylık", "Yıllık"],
                                           font=T.font(11, "semibold"),
                                           selected_color=T.GOLD,
                                           selected_hover_color=T.GOLD_LIGHT,
                                           unselected_color=T.CARD_ALT,
                                           unselected_hover_color=T.CARD_HOVER,
                                           text_color=T.TEXT, height=34)
        self.plan.set("Aylık")
        self.plan.pack(fill="x", padx=18)

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=(12, 0))
        ctk.CTkLabel(row, text="Adet", font=T.font(10, "medium"),
                     text_color=T.TEXT_SOFT).pack(side="left")
        self.count = ctk.CTkEntry(row, width=80, height=30, corner_radius=8,
                                  fg_color=T.CARD_ALT, border_color=T.BORDER, border_width=1,
                                  text_color=T.TEXT, font=T.font(11))
        self.count.pack(side="right")
        self.count.insert(0, "10")

        ctk.CTkLabel(card, text="Kayıt klasörü", font=T.font(10, "medium"),
                     text_color=T.TEXT_SOFT).pack(anchor="w", padx=18, pady=(12, 4))
        self.folder = ctk.CTkEntry(card, height=30, corner_radius=8,
                                   fg_color=T.CARD_ALT, border_color=T.BORDER, border_width=1,
                                   text_color=T.TEXT, font=T.font(9))
        self.folder.pack(fill="x", padx=18, pady=(0, 16))
        self.folder.insert(0, DEFAULT_FOLDER)

        self.result = ctk.CTkLabel(self, text="", font=T.font(10), text_color=T.GREEN,
                                   justify="left", wraplength=470)
        self.result.pack(anchor="w", padx=24, pady=(12, 0))

        btns = ctk.CTkFrame(self, fg_color="transparent")
        btns.pack(fill="x", padx=24, pady=(8, 20))
        ctk.CTkButton(btns, text="Anahtar Üret", height=38, corner_radius=10,
                      font=T.font(12, "semibold"), fg_color=T.GOLD,
                      hover_color=T.GOLD_LIGHT, text_color="#17130A",
                      command=self._generate).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(btns, text="Klasörü Aç", height=38, width=120, corner_radius=10,
                      font=T.font(11, "semibold"), fg_color=T.CARD,
                      hover_color=T.CARD_HOVER, border_width=1, border_color=T.BORDER,
                      text_color=T.TEXT_SOFT, command=self._open).pack(side="left")

        ctk.CTkLabel(self, text="Süre, müşterinin anahtarı girdiği gün başlar. Anahtarlar beklerken eskimez.",
                     font=T.font(9), text_color=T.MUTED).pack(anchor="w", padx=24)

    def _generate(self):
        try:
            count = int(self.count.get().strip())
            if not 1 <= count <= 500:
                raise ValueError
        except ValueError:
            self.result.configure(text="Adet 1-500 arasında olmalı.", text_color=T.RED)
            return
        folder = self.folder.get().strip() or DEFAULT_FOLDER
        try:
            keys, sub = generate(self.plan.get(), count, folder)
        except Exception as exc:
            self.result.configure(text=f"Hata: {exc}", text_color=T.RED)
            return
        self.result.configure(
            text=f"{count} {self.plan.get()} anahtar üretildi.\nKlasör: {sub}",
            text_color=T.GREEN,
        )

    def _open(self):
        folder = self.folder.get().strip() or DEFAULT_FOLDER
        os.makedirs(folder, exist_ok=True)
        os.startfile(folder)


if __name__ == "__main__":
    Tool().mainloop()