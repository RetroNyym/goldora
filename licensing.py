"""GOLDORA premium lisans sistemi — çevrimdışı HMAC anahtar doğrulama.

Anahtar biçimi: GOLD-XXXXXX-XXXXXX-XXXXXX-XXXXXX
Süre, anahtarın ilk etkinleştirildiği gün başlar (Aylık 30, Yıllık 365 gün).
"""

import base64
import hashlib
import hmac
import secrets
import struct
from datetime import datetime, timedelta

try:
    from license_secret import SECRET
except ImportError:
    SECRET = None

PREFIX = "GOLD"
PLANS = {"A": ("Aylık", 30), "Y": ("Yıllık", 365)}


def _secret_bytes():
    if not SECRET:
        raise RuntimeError("license_secret.py eksik; anahtar üretilemez/doğrulanamaz.")
    return SECRET.encode("utf-8")


def _mac(payload):
    return hmac.new(_secret_bytes(), payload, hashlib.sha256).digest()[:8]


def make_key(plan):
    code = "A" if str(plan).lower().startswith("a") else "Y"
    payload = struct.pack(">B", ord(code)) + secrets.token_bytes(6)
    raw = payload + _mac(payload)
    text = base64.b32encode(raw).decode("ascii").rstrip("=")
    return PREFIX + "-" + "-".join(text[i:i + 6] for i in range(0, 24, 6))


def parse_key(key):
    """Anahtar imzasını ve planını çözer; geçersizse None."""
    try:
        text = str(key).strip().upper().replace(" ", "")
        if not text.startswith(PREFIX + "-"):
            return None
        body = text[len(PREFIX) + 1:].replace("-", "")
        if len(body) != 24:
            return None
        raw = base64.b32decode(body + "=" * (-len(body) % 8))
        payload, mac = raw[:7], raw[7:]
        if not hmac.compare_digest(mac, _mac(payload)):
            return None
        code = chr(payload[0])
        if code not in PLANS:
            return None
        label, days = PLANS[code]
        return {"plan": code, "label": label, "days": days}
    except Exception:
        return None


def sign_activation(key, activated_iso):
    msg = f"{key}|{activated_iso}".encode("utf-8")
    return hmac.new(_secret_bytes(), msg, hashlib.sha256).hexdigest()[:32]


def check_activation(key, activated_iso, sig):
    try:
        return hmac.compare_digest(str(sig), sign_activation(key, activated_iso))
    except Exception:
        return False


def expiry_date(info, activated_iso):
    start = datetime.fromisoformat(activated_iso).date()
    return start + timedelta(days=info["days"])