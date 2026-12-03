import os
import re
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "fonts")
os.makedirs(OUT, exist_ok=True)

CSS_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
req = urllib.request.Request(CSS_URL, headers={"User-Agent": "curl/7.64.1"})
css = urllib.request.urlopen(req, timeout=30).read().decode("utf-8")

blocks = re.findall(r"@font-face\s*\{(.*?)\}", css, re.S)
names = {400: "Inter-Regular.ttf", 500: "Inter-Medium.ttf", 600: "Inter-SemiBold.ttf", 700: "Inter-Bold.ttf"}

for block in blocks:
    w = re.search(r"font-weight:\s*(\d+)", block)
    u = re.search(r"url\((https://[^)]+\.ttf)\)", block)
    if not w or not u:
        continue
    weight = int(w.group(1))
    if weight not in names:
        continue
    path = os.path.join(OUT, names[weight])
    urllib.request.urlretrieve(u.group(1), path)
    print(names[weight], os.path.getsize(path))

print("done")
