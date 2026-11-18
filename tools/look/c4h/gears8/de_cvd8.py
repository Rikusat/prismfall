# -*- coding: utf-8 -*-
"""C-4H 段 8: 色覚の模擬の ΔE76 を 2 通りで並べる（emis_color8.json の発光の平均の色 mean_lin とチーム色だけを使う = テクスチャは読まない）。
   A = 色度だけ: 模擬を掛けた**後**に、それぞれの色を最大の成分 = 1 へそろえ直してから CIELAB（emis_color8.py の数 = 明るさの差を消している）
   B = 明るさを残す: 模擬を掛ける**前**に、それぞれの色を最大の成分 = 1 へそろえ、模擬の後はそろえ直さずに CIELAB（白 = (1,1,1) が L* 100）
       = 「同じ明るさの光源として出したとき、模擬の目にどれだけ違って見えるか」。模擬で暗くなる色（1 型の赤）はそのまま暗い。
   どちらもトーンマップ・ブルーム・灯の強さを入れていない粗い見込み【導】。
   py -3 -B -X utf8 de_cvd8.py > de_cvd8.txt"""
import json
import os
import sys

import numpy as np

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, "emis_color8.json"), encoding="utf-8"))
TEAM = {"青（C++ 候補 0）": (0.20, 0.55, 1.00), "赤（C++）": (1.00, 0.16, 0.20)}
MACHADO = {"通常": np.eye(3),
           "1 型（P）": np.array([[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]),
           "2 型（D）": np.array([[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]])}
M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])


def lab_abs(lin):
    X, Y, Z = M @ np.clip(lin, 0, None)
    Xn, Yn, Zn = 0.95047, 1.0, 1.08883

    def f(t):
        return np.cbrt(t) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29
    return np.array([116 * f(Y / Yn) - 16, 500 * (f(X / Xn) - f(Y / Yn)), 200 * (f(Y / Yn) - f(Z / Zn))])


def norm(c):
    c = np.clip(np.asarray(c, np.float64), 0, None)
    return c / max(c.max(), 1e-12)


print("ΔE76 = 発光の平均の色（mean_lin）↔ チーム色。A = 色度だけ（模擬の後にそろえ直す = emis_color8.txt の数）/ B = 明るさを残す（模擬の前にそろえる）")
out = {}
for key, g in J["gears"].items():
    c = np.array(g["mean_lin"])
    rows = []
    out[key] = {}
    for tn, tc in TEAM.items():
        cells = []
        for mn, Mm in MACHADO.items():
            a = float(np.linalg.norm(lab_abs(norm(Mm @ norm(c))) - lab_abs(norm(Mm @ norm(tc)))))
            b = float(np.linalg.norm(lab_abs(Mm @ norm(c)) - lab_abs(Mm @ norm(tc))))
            cells.append("%s A %.0f / B %.0f" % (mn, a, b))
            out[key]["%s|%s" % (tn, mn)] = {"A": a, "B": b}
        rows.append("   ↔ %s: %s" % (tn, "・".join(cells)))
    Lc = {mn: lab_abs(Mm @ norm(c))[0] for mn, Mm in MACHADO.items()}
    print("\n%s（%s）| 模擬の後の L*（B の明るさ）: %s" % (key, g["name"], "・".join("%s %.0f" % (k, v) for k, v in Lc.items())))
    print("\n".join(rows))
Lt = {tn: {mn: lab_abs(Mm @ norm(tc))[0] for mn, Mm in MACHADO.items()} for tn, tc in TEAM.items()}
print("\nチーム色の模擬の後の L*（B）: " + " ｜ ".join("%s %s" % (tn, "・".join("%s %.0f" % (k, v) for k, v in d.items())) for tn, d in Lt.items()))
json.dump(out, open(os.path.join(HERE, "de_cvd8.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
