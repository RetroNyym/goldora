"""Canlı piyasa fiyat akışı ve tarihsel veri (Socket.IO / websocket)."""

import json
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

import websocket

SOCKET_URL = "wss://hrmsocketonly.haremaltin.com/socket.io/?EIO=4&transport=websocket"
HEADERS = {
    "Origin": "https://canlipiyasalar.haremaltin.com",
    "Referer": "https://canlipiyasalar.haremaltin.com/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
}

HISTORY_URL = "https://canlipiyasalar.haremaltin.com/ajax/cur/history.php"
RANGES = {
    "1G": (1, "saat"),
    "1H": (7, "saat"),
    "1A": (30, "gun"),
    "3A": (90, "gun"),
    "1Y": (365, "gun"),
    "TUM": (5000, "gun"),
}
_history_cache = {}


class MarketFeed:
    """Arka planda çalışan, kopunca kendini yeniden bağlayan fiyat akışı."""

    def __init__(self, on_update, on_status):
        self.on_update = on_update
        self.on_status = on_status
        self._stop = threading.Event()
        self._ws = None
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="goldora-feed")
        self._thread.start()

    def stop(self):
        self._stop.set()
        try:
            if self._ws:
                self._ws.close()
        except Exception:
            pass

    def _run(self):
        backoff = 1
        while not self._stop.is_set():
            try:
                self.on_status("connecting")
                ws = websocket.create_connection(SOCKET_URL, header=HEADERS, timeout=60)
                self._ws = ws
                ws.recv()          # 0{...} handshake
                ws.send("40")      # namespace'e bağlan
                self.on_status("connected")
                backoff = 1

                while not self._stop.is_set():
                    msg = ws.recv()
                    if not msg:
                        continue
                    if msg.startswith("2"):          # socket.io ping
                        ws.send("3")
                        continue
                    if msg.startswith("42"):         # event
                        payload = json.loads(msg[2:])
                        if payload[0] == "price_changed":
                            self.on_update(payload[1].get("data", {}))
                    elif msg.startswith("41"):       # namespace disconnect
                        break
            except Exception as exc:  # noqa: BLE001
                if not self._stop.is_set():
                    self.on_status("error", str(exc))
            finally:
                try:
                    if self._ws:
                        self._ws.close()
                except Exception:
                    pass
                self._ws = None

            if self._stop.is_set():
                break
            self.on_status("reconnecting")
            time.sleep(backoff)
            backoff = min(backoff * 2, 15)


def fetch_history(code, range_key="1G", ttl=300):
    """Tarihsel fiyat serisini [(datetime, fiyat), ...] olarak döndürür."""
    days, interval = RANGES.get(range_key, RANGES["1G"])
    cache_key = (code, range_key)
    now = time.time()
    cached = _history_cache.get(cache_key)
    if cached and now - cached[0] < ttl:
        return cached[1]

    end = datetime.now()
    start = end - timedelta(days=days)
    body = urllib.parse.urlencode({
        "kod": code,
        "tarih1": start.strftime("%Y-%m-%d %H:%M:%S"),
        "tarih2": end.strftime("%Y-%m-%d %H:%M:%S"),
        "interval": interval,
        "dil_kodu": "tr",
    }).encode("utf-8")
    req = urllib.request.Request(HISTORY_URL, data=body, headers={
        "User-Agent": HEADERS["User-Agent"],
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": HEADERS["Referer"],
    })
    with urllib.request.urlopen(req, timeout=25) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    points = []
    for row in payload.get("data") or []:
        try:
            dt = datetime.strptime(row["kayit_tarihi"], "%Y-%m-%d %H:%M:%S")
            value = float(row.get("satis") or row.get("alis") or 0)
        except (KeyError, TypeError, ValueError):
            continue
        if start <= dt <= end and value > 0:
            points.append((dt, value))

    points.sort(key=lambda p: p[0])
    _history_cache[cache_key] = (now, points)
    return points


def clear_history_cache():
    _history_cache.clear()
