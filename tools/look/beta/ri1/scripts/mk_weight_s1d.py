# -*- coding: utf-8 -*-
"""RI1 段 1d: 重さの「並べた画と ms」（Ric の目で決める材料・UE なし）→ C:/xgear_tools/ri1s1d/cmp/
  weight_field_1c_1d.jpg        = 切 / 段 1c / 段 1d（同じラン shot_CF・止めた姿 = 粒〔Niagara〕は写らない）× 足元 1.60 秒・16 m 前 5.00 秒
  weight_field_particles_s1d.jpg = 段 1d の 粒込み / 粒なし（実時間・同じ歳・shot_pd 昼・赤 / shot_pn 夜・青）× 続く間 2.5・5.0 秒・砕け・砕けの後
  + 粒の有無で変わる画素（HUD と自機を除いた世界の窓 x 0.02〜0.98・y 0.24〜0.56・どれかの色が 24 以上）と、同じ口どうし（段 0 ↔ 段 2・同じ歳）の揺れの床。
  ms = data/weight_s1d.txt（weight_s1d.py・frame の B − 隣の A・終盤に重ならない段だけ）。縁どりを消した分（Ric 2026-12-21 05:10）は段 1d の数に含まれる。
  コマ = strip_pick.py が場の歳で選んだ枚（粒込み = 段 2・口 0 / 粒なし = 段 1・口 2 / 揺れの床の相手 = 段 0・口 0）。
使い方: py -3 -X utf8 mk_weight_s1d.py"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
R = "C:/xgear_tools/ri1s1d/"
OUT = R + "cmp/"
os.makedirs(OUT, exist_ok=True)
MS_1C = "材だけ + 0.20・粒込み + 0.28 ms"
MS_1D = "材だけ + 0.22・粒込み + 0.33 ms"


def sheet(name, cols, w, items):
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "mk_sheet.py"), OUT + name, str(cols), str(w)] + items, check=True, stdout=subprocess.DEVNULL)


def f(d, n):
    return R + "shot_%s/%s_s_1_start.png" % (d, n)


sheet("weight_field_1c_1d.jpg", 3, 960, [
    "切（0 ms）足元 1.60 秒=" + f("CF", "off"),
    "段 1c ｜ " + MS_1C + "=" + f("CF", "os160"),
    "段 1d ｜ " + MS_1D + "=" + f("CF", "s160"),
    "切（0 ms）16 m 前 5.00 秒=" + f("CF", "off"),
    "段 1c ｜ " + MS_1C + "=" + f("CF", "of500"),
    "段 1d ｜ " + MS_1D + "=" + f("CF", "f500"),
])
# (秒の札, 粒込み = 段 2 口 0, 粒なし = 段 1 口 2, 揺れの床の相手 = 段 0 口 0)
DAY = [("続く間 2.5 秒", "m_00189", "m_00142", "m_00046"), ("続く間 5.0 秒", "m_00251", "m_00154", "m_00058"),
       ("砕け 8.4 秒", "m_00220", "m_00124", "m_00076"), ("砕けの後 8.6 秒", "m_00269", "m_00171", "m_00076")]
NIGHT = [("続く間 2.5 秒", "m_00288", "m_00094", "m_00046"), ("続く間 5.0 秒", "m_00300", "m_00106", "m_00058"),
         ("砕け 8.3 秒", "m_00316", "m_00171", "m_00075"), ("砕けの後 8.6 秒", "m_00318", "m_00173", "m_00077")]
items = []
for lab, run, rows in (("昼・赤", "pd", DAY), ("夜・青", "pn", NIGHT)):
    items += ["%s 粒込み + 0.33 ms ｜ %s=%sshot_%s/%s.png" % (lab, t, R, run, a) for t, a, _b, _c in rows]
    items += ["%s 粒なし + 0.23 ms ｜ %s=%sshot_%s/%s.png" % (lab, t, R, run, b) for t, _a, b, _c in rows]
sheet("weight_field_particles_s1d.jpg", 4, 800, items)


def load(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32)


def world(a):
    h, w = a.shape[:2]
    return a[int(h * 0.24):int(h * 0.56), int(w * 0.02):int(w * 0.98)]


def d(a, b):
    return (np.abs(world(load(a)) - world(load(b))).max(axis=2) >= 24).mean() * 100.0


for lab, run, rows in (("昼・赤", "pd", DAY), ("夜・青", "pn", NIGHT)):
    p = R + "shot_%s/" % run
    on_off = ["%s %.2f %%" % (t, d(p + a + ".png", p + b + ".png")) for t, a, b, _c in rows]
    same = ["%s %.2f %%" % (t, d(p + a + ".png", p + c + ".png")) for t, a, _b, c in rows[:2]]
    print("粒の有無で変わる画素（世界の窓）%s: %s ｜ 揺れの床（同じ口 0 の段 2 ↔ 段 0・同じ歳）%s" % (lab, " ・ ".join(on_off), " ・ ".join(same)))
print("→ " + OUT + "weight_field_1c_1d.jpg・weight_field_particles_s1d.jpg")
