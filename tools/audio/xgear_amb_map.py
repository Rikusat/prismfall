# -*- coding: utf-8 -*-
"""環境音の「置いた場所」の図（床の格子 + 場所の音の点 + コアの範囲）。UE なし。
   py -3 -X utf8 tools/audio/xgear_amb_map.py <amb_grid.txt> <UE のログ> <出力.png>
   床の格子 = xgear.CCSfxAmbLog 2 が Saved/XGearAuto/amb_grid.txt に書く。点 = ログの「[CC-AMB] 点（…）」の行。"""
import io, re, sys
from PIL import Image, ImageDraw, ImageFont

grid, log, out = sys.argv[1], sys.argv[2], sys.argv[3]
L = io.open(grid, encoding="utf-8").read().splitlines()
h = dict(zip(L[0].split()[0::2], L[0].split()[1::2]))
x0, y0, st, nx, ny = float(h["x0"]), float(h["y0"]), float(h["step"]), int(h["nx"]), int(h["ny"])
rows = L[1:1 + ny]
pts, core_r = [], 31.0
for ln in io.open(log, encoding="utf-8", errors="replace"):
    if "[CC-AMB] 点（" in ln:
        for m in re.finditer(r"(\d+):(縁|橋|結晶)\(([-0-9.]+),([-0-9.]+),([-0-9.]+)\)p([0-9.]+)", ln):
            pts.append((int(m.group(1)), m.group(2), float(m.group(3)), float(m.group(4)), float(m.group(5)), float(m.group(6))))
    m = re.search(r"コアの内（r ([0-9.]+) m）", ln)
    if m:
        core_r = float(m.group(1))
seen = {}
for p in pts:
    seen[p[0]] = p
pts = [seen[k] for k in sorted(seen)]
S = 2.0   # 1 m = 2 px
W, H = int((nx * st) * S) + 40, int((ny * st) * S) + 70
im = Image.new("RGB", (W, H), (16, 18, 28))
d = ImageDraw.Draw(im)
def px(x, y):   # 盤面の x（東）→ 右・y（北）→ 上
    return 20 + (x - x0 + st / 2) * S, H - 50 - (y - y0 + st / 2) * S
for iy, r in enumerate(rows):
    for ix, c in enumerate(r):
        if c == "#":
            cx, cy = px(x0 + ix * st, y0 + iy * st)
            d.rectangle((cx - st * S / 2, cy - st * S / 2, cx + st * S / 2 - 1, cy + st * S / 2 - 1), fill=(70, 74, 92))
cx, cy = px(0, 0)
d.ellipse((cx - core_r * S, cy - core_r * S, cx + core_r * S, cy + core_r * S), outline=(255, 200, 90), width=2)
col = {"縁": (120, 200, 255), "橋": (255, 150, 90), "結晶": (190, 130, 255)}
n = {"縁": 0, "橋": 0, "結晶": 0}
for i, k, x, y, z, p in pts:
    cx, cy = px(x, y); n[k] += 1
    r = 3 if k == "縁" else 6
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col[k], outline=(0, 0, 0))
try:
    f = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 16)
except Exception:
    f = None
d.text((20, H - 44), "環境音を置いた場所（1 升 = %.0f m・灰 = 床・黄の輪 = コアの中 r %.0f m）  水色 = 縁と落とし口 %d・橙 = 可動橋 %d・紫 = サブ拠点の結晶 %d   上 = 北・右 = 東" % (st, core_r, n["縁"], n["橋"], n["結晶"]), fill=(235, 235, 235), font=f)
im.save(out)
print(out, im.size, n)
