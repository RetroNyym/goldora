# GOLDORA — The Pulse of Gold

Canlı altın, gümüş ve döviz fiyatlarını tek ekranda gösteren, karanlık temalı premium masaüstü piyasa terminali. **Ücretsiz + Premium üyelik** modeliyle çalışır.

## İndirme ve Çalıştırma

- Son sürüm: [Releases](https://github.com/RetroNyym/goldora/releases/latest) → `Goldora.exe` indirin, çift tıklayın.
- Python kurulumu gerekmez; EXE tek dosyadır.
- Veya `Goldora.bat` dosyasını kullanın.

## Ücretsiz vs Premium

| Özellik | Ücretsiz | Premium |
|---|:---:|:---:|
| 58 ürün canlı fiyat takibi (altın, gümüş, maden, döviz) | ✓ | ✓ |
| Ana sayfa panoları ve piyasa özeti | ✓ | ✓ |
| Günlük (1G) grafikler | ✓ | ✓ |
| Gelişmiş aralıklar: 1H / 1A / 3A / 1Y / Tümü | — | ✓ |
| Grafikler sayfası: tüm ürünler, detaylı analiz | — | ✓ |
| Sınırsız fiyat alarmı | — | ✓ |
| Sesli uyarı ve bildirim merkezi | — | ✓ |

## Premium Üyelik Sistemi

- Anahtar biçimi: `GOLD-XXXXXX-XXXXXX-XXXXXX-XXXXXX` (Aylık 30 gün / Yıllık 365 gün).
- Anahtarlar **çevrimdışı HMAC imzasıyla** doğrulanır; sunucu gerekmez.
- Süre, anahtarın uygulamaya girildiği gün başlar — bekleyen anahtarlar eskimez.
- Aynı anahtar aynı cihazda yeniden girilirse süre sıfırlanmaz (ilk aktivasyon korunur).
- Aktif üyelikte yeni anahtar girilirse süre bitiş tarihinden itibaren uzar.
- Anahtar ve ayarlar `goldora_data.json` dosyasında saklanır.

### Anahtar üretimi (satıcı aracı)

```powershell
python anahtar_uret.py
```

Küçük bir pencere açılır: plan (Aylık/Yıllık) ve adet seçin, anahtarlar
`Masaüstü\Goldora Premium Anahtarları\Aylık|Yıllık` klasörlerine `.txt` olarak
yazılır ve `anahtar_defteri.csv` defterine işlenir.

> `license_secret.py` repoda **yer almaz** (ticari sır). Kendi anahtarınızı üretmek için
> `license_secret.example.py` dosyasını `license_secret.py` olarak kopyalayıp
> `python -c "import secrets; print(secrets.token_hex(32))"` çıktısını yazın.
> Secret olmadan uygulama Ücretsiz sürüm olarak çalışır.

## Tasarım

- **Dark Luxury Finance** konsepti: obsidyen siyahı, antrasit kartlar, şampanya altını vurgular
- Inter tipografisi, 16:9 düzen (1920×1080 referans, minimum 1280×720)
- Sol menü: Ana Sayfa, Altın, Gümüş, Piyasa Özeti, Grafikler, Alarm Kur, Bildirimler, Premium, Ayarlar, Hakkında
- Altın külçe temalı hero banner ve GOLDORA logosu

## Özellikler

- 58 ürün: gram/külçe/çeyrek/yarım/tam/ata/gremse altın, ons, gümüş, platin, paladyum ve döviz çiftleri
- Canlı websocket akışı; kopunca otomatik yeniden bağlanma
- Gerçek tarihsel veriyle grafikler: **1G / 1H / 1A / 3A / 1Y / Tümü** (Premium)
- Yumuşak çizgili, altın gradyan dolgulu özel Canvas grafik motoru
- Fiyat alarmları, masaüstü bildirimi, sesli uyarı ve bildirim merkezi (Premium)
- **Canlı Piyasa Haberleri:** Google News Türkiye RSS akışı (ücretsiz, anahtarsız); başlık + kaynak + "x saat önce", tıklayınca özgün kaynağa gider. Erişim yoksa Yahoo/CNBC RSS'ine düşer.
- **Dünya Piyasaları:** BIST 100, DAX, S&P 500, NASDAQ ve BTC/USD — Yahoo Finance'ten ücretsiz, 60 sn'de bir canlı yenileme
- Arama, kategori filtreleri ve kaydırılabilir fiyat tabloları

## Kaynaktan çalıştırma

```powershell
pip install customtkinter websocket-client Pillow
python app.py
```

## EXE'yi yeniden derleme

```powershell
pip install pyinstaller
python -m PyInstaller --noconfirm --clean Goldora.spec
```

Çıktı: `dist\Goldora.exe`

## Dosyalar

| Dosya | Görev |
|---|---|
| `app.py` | Ana pencere, menü, üst bar, yönlendirme, alarm, lisans ve durum yönetimi |
| `pages.py` | Ana sayfa, içerik sayfaları, Premium sayfası ve kilit katmanları |
| `licensing.py` | Çevrimdışı HMAC anahtar üretimi ve doğrulaması |
| `license_secret.example.py` | Gizli anahtar şablonu (gerçek secret repoda yoktur) |
| `anahtar_uret.py` | Satıcı için premium anahtar üretim aracı |
| `widgets.py` | Kart, tablo, menü öğesi, pill sekmeler, banner |
| `charts.py` | PIL tabanlı özel grafik çizimi |
| `banner.py` | Hero banner görselinin üretimi |
| `feed_client.py` | Canlı websocket akışı ve tarihsel veri istemcisi |
| `extra_feeds.py` | Haber (RSS) ve dünya endeksleri (Yahoo) canlı akışları |
| `theme.py` | Renkler, tipografi, ürün adları ve biçimlendirme |
| `fonts.py` | Inter fontlarını Windows'a yükler |
| `assets/` | Logo, ikon, banner ve Inter fontları |
| `docs/` | GitHub Pages tanıtım sayfası |

## Notlar

- Veriler bilgilendirme amaçlıdır; yatırım tavsiyesi değildir.
- Canlı akış üçüncü taraf bir kaynaktan sağlanır; kaynak yapısı değişirse bağlantı etkilenebilir.
- Lisans: [MIT](LICENSE)