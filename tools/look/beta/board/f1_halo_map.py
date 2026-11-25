# -*- coding: utf-8 -*-
"""段 0（Fable の明日の仕事）の棚卸し: コアのまわりのハロー（水道橋の 8 弧）を上から見た図 = 設計の数（design_default.HALO_ARCS・design_c2p の柱の置き場）から描く。
   出力 = assets/preview/CC/P10_7_halo_top_map.png（北 = 上 = 赤の側 / 南 = 青の側）"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
OUT = os.path.join(REPO, "assets", "preview", "CC", "P10_7_halo_top_map.png")
ARCS = [(8.08, 47.65), (62.35, 78.98), (101.02, 117.65), (132.35, 171.92), (188.08, 227.65), (242.35, 258.98), (281.02, 297.65), (312.35, 351.92)]
PIERS = [14.7, 27.9, 41.1, 70.7, 109.3, 138.9, 152.1, 165.3, 194.7, 207.9, 221.1, 250.7, 289.3, 318.9, 332.1, 345.3]
PYLONS = [9.3, 46.5, 63.5, 77.8, 102.2, 116.5, 133.5, 170.7, 189.3, 226.5, 243.5, 257.8, 282.2, 296.5, 313.5, 350.7]
SPOKES = [(0, 16, "東の坂"), (55, 14, "坂"), (90, 24, "北の道（赤）"), (125, 14, "坂"), (180, 16, "西の坂"), (235, 14, "坂"), (270, 24, "南の道（青）"), (305, 14, "坂")]
W, H = 1600, 1050
CX, CY, S = 470, 520, 4.5       # 中心・m → px
img = Image.new("RGB", (W, H), (28, 26, 36))
d = ImageDraw.Draw(img)
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 17)
FB = ImageFont.truetype(r"C:\Windows\Fonts\meiryob.ttc", 22)
FS = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 15)


def P(r, a):
    return CX + r * S * math.cos(math.radians(a)), CY - r * S * math.sin(math.radians(a))


# 道（口）
for a, w, nm in SPOKES:
    x0, y0 = P(48, a)
    x1, y1 = P(100, a)
    d.line([x0, y0, x1, y1], fill=(92, 84, 110), width=int(w * S))
# 中環（r 101〜115）の内の縁
d.ellipse([CX - 101 * S, CY - 101 * S, CX + 101 * S, CY + 101 * S], outline=(92, 84, 110), width=3)
# コアの結晶の輪（r 31〜39）
d.ellipse([CX - 39 * S, CY - 39 * S, CX + 39 * S, CY + 39 * S], fill=(205, 205, 228))
d.ellipse([CX - 31 * S, CY - 31 * S, CX + 31 * S, CY + 31 * S], fill=(60, 56, 78))
d.text((CX - 70, CY - 12), "コアの結晶の輪 r 31〜39", font=FS, fill=(235, 235, 245))
# 光の輪 B（r 42・z 12）
d.ellipse([CX - 42 * S, CY - 42 * S, CX + 42 * S, CY + 42 * S], outline=(160, 220, 255), width=2)
# ハローの弧（r 75〜81）
for k, (a0, a1) in enumerate(ARCS):
    long_ = (a1 - a0) > 30
    col = (214, 178, 140) if long_ else (238, 150, 110)
    bb = [CX - 81 * S, CY - 81 * S, CX + 81 * S, CY + 81 * S]
    d.arc(bb, start=-a1, end=-a0, fill=col, width=int(6 * S))
    am = (a0 + a1) / 2
    tx, ty = P(91, am)
    d.text((tx - 30, ty - 12), "halo_%d" % k, font=FS, fill=col)
# 切れ目の幅
for i, (a0, a1) in enumerate(ARCS):
    b0 = a1
    b1 = ARCS[(i + 1) % 8][0] + (360.0 if i == 7 else 0.0)
    gap = (b1 - b0) * math.pi / 180.0 * 78.0
    am = (b0 + b1) / 2
    tx, ty = P(67, am)
    d.text((tx - 22, ty - 10), "%.0f m" % gap, font=FB, fill=(120, 255, 170))
# 支柱（橋脚 16）・端の柱（口の柱 16）
for a in PIERS:
    x, y = P(78, a)
    d.rectangle([x - 7, y - 7, x + 7, y + 7], fill=(60, 50, 40), outline=(255, 255, 255), width=2)
for a in PYLONS:
    x, y = P(78, a)
    d.polygon([(x, y - 10), (x - 9, y + 7), (x + 9, y + 7)], fill=(150, 60, 200), outline=(255, 255, 255))
# 可動橋の葉（NE 35°・SE 325°）
for a, nm in ((35, "可動橋 NE（赤）"), (325, "可動橋 SE（青）")):
    x0, y0 = P(100, a)
    x1, y1 = P(20, a)
    d.line([x0, y0, x1, y1], fill=(255, 210, 90), width=5)
    tx, ty = P(58, a + (8 if a < 180 else -8))
    d.text((tx - 40, ty - 10), nm, font=FS, fill=(255, 210, 90))
d.text((CX - 8, CY - 81 * S - 60), "北", font=FB, fill=(255, 255, 255))
# 凡例
L0 = 990
rows = [
    ("ハロー = コアのまわりの水道橋（8 弧・r 75〜81 m・中心 r 78）", (235, 235, 245)),
    ("上面 z 12 m・梁の高さ 4.35 m（z 7.65〜12）・幅 6 m（梁 2 列）", (235, 235, 245)),
    ("■ 支柱 = 橋脚 16 本（CC_AQUEDUCT_PIER_02 基部 5×5×10.5", (235, 235, 245)),
    ("   + 03 軸 3.9×3.4×13.5 m・足は雲の下 z −14）", (235, 235, 245)),
    ("▲ 端の柱 = 口の柱 16 本（CC_GATE_PYLON_01・3.8×3.2×18 m）", (235, 235, 245)),
    ("梁 = CC_BEAM_01 × 36・02 × 12（1 区画 約 13.9 m）", (235, 235, 245)),
    ("欄干 = CC_RAIL_01 × 80・02 × 24 / 結晶 halo_top 16", (235, 235, 245)),
    ("長い弧 ×4（茶）= 支柱 3 + 端の柱 2 = 5 本", (214, 178, 140)),
    ("短い弧 ×4（橙）= 支柱 1 + 端の柱 2 = 3 本", (238, 150, 110)),
    ("緑の数 = 切れ目の幅（弧の長さ）= 道の上", (120, 255, 170)),
    ("円にする = 切れ目 8 を上で繋ぐ（20 m × 4・22 m × 2・30 m × 2）", (120, 255, 170)),
    ("切れ目の下 = 道（z 0 → 坂は −5.9 m）= 上の繋ぎの下は 10 m 以上空く", (180, 180, 200)),
]
y = 40
for t, c in rows:
    d.text((L0, y), t, font=F, fill=c)
    y += 30
d.text((20, H - 40), "設計の数から描いた図（design_default.HALO_ARCS・design_c2p の柱の置き場）= 段 0 の棚卸し（2026-11-25）", font=FS, fill=(170, 170, 190))
img.save(OUT)
print(OUT, img.size)
