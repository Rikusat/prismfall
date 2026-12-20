# -*- coding: utf-8 -*-
"""RI1 段 1c: 重さの「並べた画と ms」（Ric の目で決める材料・UE なし）→ C:/xgear_tools/ri1s1c/cmp/
  weight_field_1b_1c.jpg   = 切 / 段 1b / 段 1c（同じラン・止めた姿 = 粒は写らない）× 足元 1.60 秒・16 m 前 5.00 秒
  weight_field_particles.jpg = 段 1c の 粒込み / 粒なし（実時間・同じ歳）× 昼（赤）と夜（青）× 続く間・砕け
  weight_heal.jpg          = 切 / 段 1b / 段 1c（同じラン・止めた姿）× 飛ぶ間・当たり
  + 粒の有無で変わる画素（HUD と自機の窓を除いた世界の所・どれかの色が 24 以上）を出す。
  ms = data/weight_s1c_clean.txt（終盤に重なった段を除いた数・frame）。
使い方: py -3 -X utf8 mk_weight.py"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
R = "C:/xgear_tools/ri1s1c/"
OUT = R + "cmp/"
os.makedirs(OUT, exist_ok=True)


def sheet(name, cols, w, items):
    for it in items:
        p = it.split("=", 1)[1].split("@")[0]
        assert os.path.exists(p), p
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "mk_sheet.py"), OUT + name, str(cols), str(w)] + items, check=True, stdout=subprocess.DEVNULL)
    im = Image.open(OUT + name)
    print("✅ %s ｜ %d × %d ｜ %.0f KB" % (OUT + name, im.width, im.height, os.path.getsize(OUT + name) / 1024.0))


def f(d, n):
    return R + "shot_%s/%s_s_1_start.png" % (d, n)


sheet("weight_field_1b_1c.jpg", 3, 960, [
    "切（0 ms）足元 1.60 秒=" + f("FCr", "off"),
    "段 1b 杭 98 本 ｜ 材だけ + 0.12・粒込み + 0.23 ms=" + f("FCr", "so160"),
    "段 1c 杭 126 本 ｜ 材だけ + 0.20・粒込み + 0.28 ms=" + f("FCr", "sf160"),
    "切（0 ms）16 m 前 5.00 秒=" + f("FCr", "off"),
    "段 1b ｜ 材だけ + 0.12・粒込み + 0.23 ms=" + f("FCr", "fo500"),
    "段 1c ｜ 材だけ + 0.20・粒込み + 0.28 ms=" + f("FCr", "fw500"),
])
DAY = [("続く間 2.5 秒", "m_00288", "m_00094"), ("続く間 5.0 秒", "m_00299", "m_00155"), ("砕け 8.4 秒", "m_00219", "m_00171"), ("砕けの後 8.6 秒", "m_00076", "m_00173")]
NIGHT = [("続く間 2.5 秒", "m_00287", "m_00094"), ("続く間 5.0 秒", "m_00059", "m_00155"), ("砕け 8.3 秒", "m_00074", "m_00171"), ("砕けの後 8.6 秒", "m_00076", "m_00173")]
items = []
for lab, run, rows in (("昼", "R3", DAY), ("夜", "R4", NIGHT)):
    items += ["%s 粒込み + 0.28 ms ｜ %s=%sshot_%s/%s.png" % (lab, t, R, run, a) for t, a, _b in rows]
    items += ["%s 粒なし + 0.11 ms ｜ %s=%sshot_%s/%s.png" % (lab, t, R, run, b) for t, _a, b in rows]
sheet("weight_field_particles.jpg", 4, 800, items)
W = "@0.25,0.05,0.95,0.75"
sheet("weight_heal.jpg", 3, 900, [
    "切（0 ms）=" + f("FNd", "off") + W,
    "段 1b 飛ぶ間 ｜ 材だけ − 0.05・粒込み + 0.04 ms=" + f("FNd", "ho130") + W,
    "段 1c 1.3 倍 飛ぶ間 ｜ 材だけ − 0.11・粒込み + 0.05 ms=" + f("FNd", "hq130") + W,
    "段 1c ロックの印（合った瞬間の白い光）=" + f("FNd", "hl030") + W,
    "段 1c 当たって 0.15 秒=" + f("FNd", "ht260") + W,
    "段 1c 当たって 0.30 秒=" + f("FNd", "ht275") + W,
])


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)


def world(a):
    """HUD と自機を除いた世界の窓（x 0.02〜0.98・y 0.24〜0.56）"""
    h, w = a.shape[:2]
    return a[int(h * 0.24):int(h * 0.56), int(w * 0.02):int(w * 0.98)]


def d(a, b):
    return (np.abs(world(load(a)) - world(load(b))).max(axis=2) >= 24).mean() * 100.0


for lab, run, rows in (("昼", "R3", DAY), ("夜", "R4", NIGHT)):
    p = R + "shot_%s/" % run
    out = ["%s %.2f %%" % (t, d(p + a + ".png", p + b + ".png")) for t, a, b in rows]
    floor = d(p + rows[0][2] + ".png", p + rows[1][2] + ".png")   # 粒なしの 2.5 秒 ↔ 5.0 秒 = 揺れの床
    print("粒の有無で変わる画素（世界の窓）%s: %s ｜ 床（粒なしの 2.5 ↔ 5.0 秒）%.2f %%" % (lab, " ・ ".join(out), floor))
