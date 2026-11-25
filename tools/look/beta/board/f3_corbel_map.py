# -*- coding: utf-8 -*-
"""β F3（Ric 2026-11-26 05:23「受けの石は必ず支柱 H1 の頂に乗る・宙に浮いた受けの石の数 = 0 を上から見た図で」）:
   建材（data/cc_halo_b.build.json）の組んだ下書き（s9_halo）を上から描く = 支柱 H1（6 × 6 m の正方形）・受けの石（CC_BEAM_01_FOOT の足跡）・梁（足を平らにした写し）・途切れ目。
   受けの石ごとに「支柱の頂の正方形の内か」を足跡の 4 隅で数え、外の物を赤で描く（数 = 宙に浮いた受けの石）。読むだけ。
   py -3 -X utf8 tools/look/beta/board/f3_corbel_map.py [出力 = assets/preview/CC/P11_6_corbels_top.png]"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "assets", "preview", "CC", "P11_6_corbels_top.png")
js = json.load(open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
A = js["assets"]
inst = [i for i in js["instances"] if i["kind"] == "s9_halo"]
PT = js["s9"]["report"]["corbels"]["pillar_top"]          # 支柱の頂の実寸（cc_stage9 が三角形で測った = 頂から 5 cm の帯）
HR, HT = float(PT["half_r"]), float(PT["half_t"])
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 20)
Fs = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 13)
S, C = 2400, 1200
K = (S / 2 - 60) / 90.0          # 画素 / m（r 90 m まで）


def to_px(x, y):
    return (C + x * K, C - y * K)


def rect(cx, cy, yaw, L, T):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(cx + a * c - b * s, cy + a * s + b * c) for a, b in ((-L / 2, -T / 2), (L / 2, -T / 2), (L / 2, T / 2), (-L / 2, T / 2))]


def inside(p, q):
    """点 p が凸の四角 q の内か（q は反時計回りでも時計回りでも = 外積の符号がそろう）"""
    sg = []
    for k in range(4):
        a, b = q[k], q[(k + 1) % 4]
        sg.append((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]))
    return all(v >= -1e-6 for v in sg) or all(v <= 1e-6 for v in sg)


im = Image.new("RGB", (S, S), (22, 20, 30))
d = ImageDraw.Draw(im)
for r in (75.0, 81.0):
    d.ellipse([C - r * K, C - r * K, C + r * K, C + r * K], outline=(70, 66, 90), width=1)
pillars = [i for i in inst if i["key"] == "CC_HALO_PILLAR_01_STR"]
beams = [i for i in inst if i["key"] in ("CC_BEAM_01_NF", "CC_BEAM_02_NF")]
corbels = [i for i in inst if i["key"] == "CC_BEAM_01_FOOT"]
for b in beams:
    a = A[b["key"]]
    q = rect(b["x"], b["y"], b["yaw"], a["L"] * b["sx"], a["T"] * b["sy"])
    d.polygon([to_px(*p) for p in q], outline=(150, 140, 190), fill=(52, 48, 70))
pq = []
for p in pillars:
    a = A[p["key"]]
    q = rect(p["x"], p["y"], p["yaw"], 2.0 * HR, 2.0 * HT)     # 支柱の向き（yaw）= 放射 → 長さ = 放射の実寸・幅 = 輪に沿う実寸
    pq.append(q)
    d.polygon([to_px(*pt) for pt in q], outline=(255, 210, 120), width=2)
n_float = 0
for c_ in corbels:
    a = A[c_["key"]]
    q = rect(c_["x"], c_["y"], c_["yaw"], a["L"] * c_["sx"], a["T"] * c_["sy"])
    ok = any(all(inside(pt, pq_) for pt in q) for pq_ in pq)
    n_float += 0 if ok else 1
    d.polygon([to_px(*pt) for pt in q], fill=(120, 230, 150) if ok else (255, 60, 60))
d.text((30, 24), "β F3 = 上から（入にしたとき）: 黄の枠 = 支柱 H1 の頂の実寸（%.2f × %.2f m）%d / 緑 = 受けの石（頂の内）/ 赤 = 宙に浮いた受けの石 / 灰 = 梁（足を平らにした写し）%d"
       % (2 * HR, 2 * HT, len(pillars), len(beams)), fill=(255, 255, 255), font=F)
d.text((30, 56), "受けの石 %d・宙に浮いた受けの石 %d（外接の箱の 4 隅が全部 支柱の頂の実寸の内 = 乗っている・許容なし）" % (len(corbels), n_float), fill=(120, 230, 150) if n_float == 0 else (255, 80, 80), font=F)
for ang, nm in ((0, "東"), (90, "北（赤）"), (180, "西"), (270, "南（青）")):
    x, y = to_px(86 * math.cos(math.radians(ang)), 86 * math.sin(math.radians(ang)))
    d.text((x - 20, y - 10), nm, fill=(200, 200, 220), font=Fs)
# 拡大の差し込み = 南の途切れ目（270°）のまわり
zx0, zy0, zw = -28.0, -86.0, 56.0
Z = 900 / zw
sub = Image.new("RGB", (900, 900), (22, 20, 30))
dz = ImageDraw.Draw(sub)


def zp(x, y):
    return ((x - zx0) * Z, (zy0 + zw - y) * Z)
for b in beams:
    a = A[b["key"]]
    q = rect(b["x"], b["y"], b["yaw"], a["L"] * b["sx"], a["T"] * b["sy"])
    dz.polygon([zp(*p) for p in q], outline=(150, 140, 190), fill=(52, 48, 70))
for q in pq:
    dz.polygon([zp(*pt) for pt in q], outline=(255, 210, 120), width=3)
for c_ in corbels:
    a = A[c_["key"]]
    q = rect(c_["x"], c_["y"], c_["yaw"], a["L"] * c_["sx"], a["T"] * c_["sy"])
    ok = any(all(inside(pt, pq_) for pt in q) for pq_ in pq)
    dz.polygon([zp(*pt) for pt in q], fill=(120, 230, 150) if ok else (255, 60, 60))
dz.text((12, 10), "拡大: 南の途切れ目（270°・30 m）のまわり", fill=(255, 255, 255), font=F)
im.paste(sub, (S - 940, S - 940))
d.rectangle([S - 942, S - 942, S - 38, S - 38], outline=(255, 255, 255), width=2)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
im.save(OUT)
print("[F3-CORBEL-MAP] 支柱 %d・受けの石 %d・梁 %d ｜ 宙に浮いた受けの石 %d → %s" % (len(pillars), len(corbels), len(beams), n_float, OUT))
