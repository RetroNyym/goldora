"""Kaynak logodan Goldora logo.png ve icon.ico üretir."""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
SRC = os.path.join(ASSETS, "logo_source.jpg")

src = Image.open(SRC).convert("RGB")
w, h = src.size
px = src.load()

# Altın "G"yi arka plandan ayır (parlaklık + renk maskesi)
mask = Image.new("L", (w, h), 0)
mp = mask.load()
for y in range(h):
    for x in range(w):
        r, g, b = px[x, y]
        lum = max(r, g, b)
        if lum > 95 and r > b + 15:
            a = min(255, int((lum - 80) * 2.4))
            mp[x, y] = a

bbox = mask.getbbox()
pad = 12
bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
        min(w, bbox[2] + pad), min(h, bbox[3] + pad))
glyph = src.crop(bbox)
glyph.putalpha(mask.crop(bbox))

# Kare tuvale ortala
side = max(glyph.size)
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(glyph, ((side - glyph.width) // 2, (side - glyph.height) // 2), glyph)

logo = canvas.resize((512, 512), Image.LANCZOS)
logo.save(os.path.join(ASSETS, "logo.png"))

# Koyu yuvarlatılmış kare zemin + G -> uygulama ikonu
tile_size = 512
tile = Image.new("RGBA", (tile_size, tile_size), (0, 0, 0, 0))
d = ImageDraw.Draw(tile)
d.rounded_rectangle([0, 0, tile_size - 1, tile_size - 1], radius=112, fill="#0B1322")
d.rounded_rectangle([10, 10, tile_size - 11, tile_size - 11], radius=104, outline="#1E2A45", width=4)
g = logo.resize((360, 360), Image.LANCZOS)
tile.paste(g, ((tile_size - 360) // 2, (tile_size - 360) // 2), g)
tile.save(os.path.join(ASSETS, "logo_tile.png"))
tile.save(os.path.join(ASSETS, "icon.ico"),
          sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

print("ok", logo.size, tile.size, "bbox", bbox)
