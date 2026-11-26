# -*- coding: utf-8 -*-
"""β 夜 追記（Ric 2026-11-26 22:05「鉛筆型の結晶を消す・途切れ目を繋ぐために足した梁の上の結晶を消す」）: 消す前の洗い出し。読むだけ（設計を読み、数と図を出す）。
   鉛筆型 = 設計の c2n_kit.pillar（多角柱・先が尖る）で、類が RELAY（中継の標）・RES（衛星の尖塔）・SUB（サブ拠点の標）・TRIM（端の柱 = ハローの柱の前の版）の物。
   物ごとに: 場所・寸法・当たり（設計の solids に在るか）・走れる面までの距離（足跡の縁 → いちばん近い走れる格子・1 m の格子）・走れる面より上に出る高さ。
   出力 = assets/preview/CC/P13_1_pencil_map.jpg（上から見た図）+ C:/xgear_tools/board/n4_pencil.json + 標準出力の表
   py -3 -X utf8 tools/look/beta/board/n4_pencil_census.py"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
for p in ("tools", os.path.join("tools", "c2n", "kit"), os.path.join("tools", "c2n", "designer")):
    sys.path.insert(0, os.path.join(REPO, p))
import export_ue as EU  # noqa: E402

B = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2p.py"))
R = B.raster(res=1.0)
cnt = np.asarray(R["cnt"])
top = np.asarray(R["top"]) if "top" in R else None
ys, xs = np.where(cnt > 0)
wx = R["x0"] + (xs + 0.5) * R["res"]
wy = R["y0"] + (ys + 0.5) * R["res"]
PREF = {"relay_pylon": "RELAY", "sat_spire": "RES", "sub_mark": "SUB", "pylon": "TRIM"}
print("[PENCIL] 走れる面の格子の欄: %s" % sorted(R.keys()))
zkey = next((k for k in ("top", "zmax", "z", "ztop") if k in R), None)
top = np.asarray(R[zkey]) if zkey else None
rows = []
for s_ in B.solids:
    pf = next((k for k in sorted(PREF, key=len, reverse=True) if s_["name"].startswith(k)), None)
    if pf is None:
        continue
    pts = np.asarray(s_["pts"], np.float64)
    cx_, cy_ = float(pts[:, 0].mean()), float(pts[:, 1].mean())
    rr_ = float(np.hypot(pts[:, 0] - cx_, pts[:, 1] - cy_).max())
    d = np.hypot(wx - cx_, wy - cy_) - rr_
    k = int(np.argmin(d))
    zt = float(top[ys[k], xs[k]]) if top is not None else float("nan")
    rows.append({"name": s_["name"], "cls": PREF[pf], "x": cx_, "y": cy_, "z0": float(s_["z0"]), "z1": float(s_["z1"]), "r": rr_, "sides": len(pts),
                 "solid": True, "d_walk": float(d[k]), "walk_z": zt, "above_walk": (float(s_["z1"]) - zt) if zt == zt else None})
rows.sort(key=lambda q: (q["cls"], q["name"]))
print("[PENCIL] 設計の柱（c2n_kit.pillar）%d 本 ｜ 類ごと: %s" % (len(rows), {c: sum(1 for q in rows if q["cls"] == c) for c in sorted({q["cls"] for q in rows})}))
print("  名前 ｜ 類 ｜ 場所 x, y ｜ 半径・角 ｜ z 底〜頂 ｜ 当たり ｜ 走れる面までの距離 m（足跡の縁から）｜ 近い走れる面の高さ・その上に出る高さ m")
for q in rows:
    print("  %-22s %-9s (%7.1f, %7.1f) r %.2f・%s 角 ｜ z %.1f〜%.1f ｜ %s ｜ %6.2f ｜ 床 z %.2f・+%.1f"
          % (q["name"], q["cls"], q["x"], q["y"], q["r"], q["sides"], q["z0"], q["z1"], "在る" if q["solid"] else "無い", q["d_walk"], q["walk_z"], q["above_walk"] or 0.0))
json.dump(rows, open("C:/xgear_tools/board/n4_pencil.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# ---- 図（上から・北が上）
S, RR = 1500, 250.0
F = ImageFont.truetype(r"C:\Windows\Fonts\meiryo.ttc", 17)
FB = ImageFont.truetype(r"C:\Windows\Fonts\meiryob.ttc", 22)
im = Image.new("RGB", (S, S + 70), (16, 16, 24))
d = ImageDraw.Draw(im)


def px(x, y):
    return (S / 2 + x / RR * S / 2, 70 + S / 2 - y / RR * S / 2)


a = np.zeros((S, S, 3), np.uint8) + np.array([16, 16, 24], np.uint8)
ix = np.clip(((wx / RR) * S / 2 + S / 2).astype(int), 0, S - 1)
iy = np.clip((S / 2 - (wy / RR) * S / 2).astype(int), 0, S - 1)
for dx in range(-2, 3):
    for dy in range(-2, 3):
        a[np.clip(iy + dy, 0, S - 1), np.clip(ix + dx, 0, S - 1)] = (58, 58, 84)
im.paste(Image.fromarray(a), (0, 70))
d.text((12, 8), "鉛筆型の結晶（設計の柱）の場所: 水色 = 中継の標 RELAY / 紫 = 衛星の尖塔 RES / 桃 = サブ拠点の標 SUB（各 4 本 = 12 本）", font=FB, fill=(240, 240, 250))
d.text((12, 38), "灰色の面 = 走れる面。数字 = 走れる面までの距離 m（足跡の縁から）。北が上・1 辺 500 m", font=F, fill=(200, 200, 220))
COL = {"RELAY": (90, 220, 255), "RES": (190, 120, 255), "SUB": (255, 150, 200), "TRIM": (150, 150, 160)}
for q in [q for q in rows if q["cls"] != "TRIM"]:
    x, y = px(q["x"], q["y"])
    c = COL.get(q["cls"], (255, 255, 0))
    rr = 9 if q["cls"] != "TRIM" else 5
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=c, outline=(255, 255, 255))
    if q["cls"] != "TRIM":
        lab = "%s %.1f m" % (q["name"], q["d_walk"])
        d.text((x + 12, y - 10) if q["x"] > 0 else (x - 12 - d.textlength(lab, font=F), y - 10), lab, font=F, fill=c)
p = os.path.join(REPO, "assets", "preview", "CC", "P13_1_pencil_map.jpg")
im.save(p, quality=88)
print(p)
