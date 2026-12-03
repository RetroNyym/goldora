"""Ek canlı akışlar: piyasa haberleri (RSS) ve dünya endeksleri (Yahoo Finance).

Haberler Google News Türkiye RSS'inden (ücretsiz, anahtarsız) çekilir;
erişilemezse Yahoo Finance / CNBC RSS'ine düşer. Başlıklar özgün
kaynaklarına aittir ve tıklayınca kaynağın sitesine gider.
"""

import json
import threading
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Goldora/2.1"}

NEWS_QUERIES = (
    ("altın fiyatları", "gold"),
    ("borsa istanbul BIST", "chart"),
    ("dolar euro döviz kuru", "fx"),
)
GOOGLE_RSS = "https://news.google.com/rss/search?q={q}&hl=tr&gl=TR&ceid=TR:tr"
FALLBACK_RSS = (
    ("https://feeds.finance.yahoo.com/rss/2.0/headline?s=GC=F,SI=F,CL=F&region=US&lang=en-US", "gold"),
    ("https://www.cnbc.com/id/100003114/device/rss/rss.html", "chart"),
)

WORLD_SYMBOLS = (
    ("XU100.IS", "BIST 100", "tr"),
    ("^GDAXI", "DAX", "de"),
    ("^GSPC", "S&P 500", "us"),
    ("^IXIC", "NASDAQ", "us"),
    ("BTC-USD", "BTC / USD", "btc"),
)


def _get(url, timeout=15):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _rss_items(url, category):
    root = ET.fromstring(_get(url))
    out = []
    for it in root.iter("item"):
        title = (it.findtext("title") or "").strip()
        if not title:
            continue
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "")
        except (TypeError, ValueError):
            when = None
        out.append({
            "title": title,
            "link": (it.findtext("link") or "").strip(),
            "source": (it.findtext("source") or "").strip(),
            "time": when,
            "category": category,
        })
    return out


def fetch_news(limit=30):
    items, seen = [], set()
    for query, category in NEWS_QUERIES:
        try:
            batch = _rss_items(GOOGLE_RSS.format(q=urllib.parse.quote(query)), category)
        except Exception:
            continue
        for item in batch:
            if item["title"] not in seen:
                seen.add(item["title"])
                items.append(item)
    if not items:
        for url, category in FALLBACK_RSS:
            try:
                items.extend(_rss_items(url, category))
            except Exception:
                continue
    items.sort(key=lambda d: d["time"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return items[:limit]


def fetch_world():
    out = []
    for symbol, name, flag in WORLD_SYMBOLS:
        try:
            url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
                   + urllib.parse.quote(symbol, safe="") + "?range=1d&interval=1d")
            meta = json.loads(_get(url))["chart"]["result"][0]["meta"]
            price = float(meta.get("regularMarketPrice") or 0)
            prev = float(meta.get("chartPreviousClose") or meta.get("previousClose") or 0)
            if price <= 0:
                continue
            out.append({"name": name, "flag": flag, "price": price,
                        "change": price - prev if prev else 0.0})
        except Exception:
            continue
    return out


def time_ago(when):
    if not when:
        return ""
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    secs = max(0, (datetime.now(timezone.utc) - when).total_seconds())
    if secs < 3600:
        return f"{max(1, int(secs // 60))} dk önce"
    if secs < 86400:
        return f"{int(secs // 3600)} saat önce"
    return f"{int(secs // 86400)} gün önce"


class PeriodicFeed:
    """fn'i interval saniyede bir çağıran arka plan akışı."""

    def __init__(self, fn, interval, on_data):
        self.fn = fn
        self.interval = interval
        self.on_data = on_data
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="goldora-extra")
        self._thread.start()

    def stop(self):
        self._stop.set()

    def _run(self):
        while not self._stop.is_set():
            try:
                data = self.fn()
            except Exception:
                data = None
            if data:
                self.on_data(data)
            self._stop.wait(self.interval)