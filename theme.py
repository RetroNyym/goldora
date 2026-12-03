"""GOLDORA — Dark Luxury Finance tasarım sistemi."""

# ---- Renkler -------------------------------------------------------------
BG = "#101114"          # Obsidian Black
BG_DEEP = "#0B0C0E"
SIDEBAR = "#0C0D10"
CARD = "#1B1D21"        # Charcoal
CARD_ALT = "#16181C"
CARD_HOVER = "#24262B"
BORDER = "#2A2C31"
BORDER_SOFT = "#212327"
TEXT = "#F2F3F5"
TEXT_SOFT = "#C9CDD2"   # Platinum
MUTED = "#8A8F98"
GOLD = "#D6AD55"        # Champagne Gold
GOLD_LIGHT = "#EBCB86"
GOLD_DEEP = "#8A6824"
GREEN = "#20C982"       # Emerald
RED = "#EF6262"         # Coral
BLUE = "#6AA6FF"

# ---- Tipografi -----------------------------------------------------------
FONT = "Inter"
FONT_MEDIUM = "Inter Medium"
FONT_SEMI = "Inter SemiBold"


def font(size, weight="normal"):
    """CustomTkinter için Inter tabanlı font."""
    if weight == "medium":
        return (FONT_MEDIUM, size)
    if weight == "semibold":
        return (FONT_SEMI, size)
    if weight == "bold":
        return (FONT, size, "bold")
    return (FONT, size)


# ---- Ürün adları ---------------------------------------------------------
NAMES = {
    "ALTIN": "Gram Altın",
    "KULCEALTIN": "Külçe Altın",
    "ONS": "Ons Altın",
    "AYAR22": "22 Ayar Bilezik",
    "AYAR14": "14 Ayar Altın",
    "CEYREK_YENI": "Çeyrek Altın",
    "CEYREK_ESKI": "Çeyrek Altın (Eski)",
    "YARIM_YENI": "Yarım Altın",
    "YARIM_ESKI": "Yarım Altın (Eski)",
    "TEK_YENI": "Tam Altın",
    "TEK_ESKI": "Tam Altın (Eski)",
    "ATA_YENI": "Cumhuriyet Altını",
    "ATA_ESKI": "Cumhuriyet Altını (Eski)",
    "ATA5_YENI": "Beşli Ata",
    "ATA5_ESKI": "Beşli Ata (Eski)",
    "GREMESE_YENI": "Gremse Altın",
    "GREMESE_ESKI": "Gremse Altın (Eski)",
    "GUMUSTRY": "Gümüş (TL)",
    "GUMUSUSD": "Gümüş (USD)",
    "PALADYUM": "Paladyum",
    "PLATIN": "Platin",
    "XAUXAG": "Altın / Gümüş Oranı",
    "XAGUSD": "Gümüş (USD/ons)",
    "XPDUSD": "Paladyum (USD)",
    "XPTUSD": "Platin (USD)",
    "USDTRY": "Dolar / TL",
    "EURTRY": "Euro / TL",
    "GBPTRY": "Sterlin / TL",
    "CHFTRY": "Frang / TL",
    "CADTRY": "Kanada Doları / TL",
    "AUDTRY": "Avustralya Doları / TL",
    "JPYTRY": "Japon Yeni / TL",
    "NOKTRY": "Norveç Kronu / TL",
    "SEKTRY": "İsveç Kronu / TL",
    "DKKTRY": "Danimarka Kronu / TL",
    "SARTRY": "Suudi Riyali / TL",
    "KWDTRY": "Kuveyt Dinarı / TL",
    "JODTRY": "Ürdün Dinarı / TL",
    "EURUSD": "Euro / Dolar",
    "GBPUSD": "Sterlin / Dolar",
    "USDJPY": "Dolar / Yen",
    "USDCHF": "Dolar / Frang",
    "USDCAD": "Dolar / Kanada D.",
    "AUDUSD": "Avustralya D. / Dolar",
    "USDKG": "Dolar / Kırgız Somu",
    "EURKG": "Euro / Kırgız Somu",
    "USDPURE": "Has Dolar",
    "USDQAR": "Dolar / Katar Riyali",
    "USDSAR": "Dolar / Suudi Riyali",
    "USDMAD": "Dolar / Fas Dirhemi",
    "USDILS": "Dolar / İsrail Şekeli",
    "JODUSD": "Ürdün Dinarı / Dolar",
    "KWDUSD": "Kuveyt Dinarı / Dolar",
    "OMRUSD": "Umman Riyali / Dolar",
    "OMRTRY": "Umman Riyali / TL",
    "AEDUSD": "BAE Dirhemi / Dolar",
    "ILSTRY": "İsrail Şekeli / TL",
    "MADTRY": "Fas Dirhemi / TL",
}

GOLD_CODES = {
    "ALTIN", "KULCEALTIN", "ONS", "AYAR22", "AYAR14",
    "CEYREK_YENI", "CEYREK_ESKI", "YARIM_YENI", "YARIM_ESKI",
    "TEK_YENI", "TEK_ESKI", "ATA_YENI", "ATA_ESKI",
    "ATA5_YENI", "ATA5_ESKI", "GREMESE_YENI", "GREMESE_ESKI",
}
SILVER_CODES = {"GUMUSTRY", "GUMUSUSD", "XAGUSD"}
METAL_CODES = SILVER_CODES | {"PALADYUM", "PLATIN", "XAUXAG", "XPDUSD", "XPTUSD"}


def display_name(code):
    return NAMES.get(code, code.replace("_", " ").title())


def category(code):
    if code in GOLD_CODES:
        return "altin"
    if code in SILVER_CODES:
        return "gumus"
    if code in METAL_CODES:
        return "maden"
    return "doviz"


def tr_num(value, decimals=None):
    """Türkçe biçim: 12.345,67"""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return "—"
    if f == 0:
        return "—"
    if decimals is None:
        if abs(f) >= 1000 and f == int(f):
            decimals = 0
        elif abs(f) < 10:
            decimals = 4
        else:
            decimals = 2
    s = f"{f:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def change_of(d):
    """(yön, fark, yüzde) döndürür; kapanışa göre."""
    try:
        kapanis = float(d.get("kapanis") or 0)
        satis = float(d.get("satis") or 0)
        if kapanis and satis:
            diff = satis - kapanis
            pct = diff / kapanis * 100
            return diff, pct
    except (TypeError, ValueError):
        pass
    return 0.0, 0.0


def change_text(d):
    diff, pct = change_of(d)
    if abs(pct) < 0.0005 and abs(diff) < 0.0005:
        return "—", MUTED
    arrow = "▲" if diff > 0 else "▼"
    color = GREEN if diff > 0 else RED
    return f"{arrow} %{abs(pct):.2f}".replace(".", ","), color
