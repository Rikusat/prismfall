# -*- coding: utf-8 -*-
"""本作成 1 回目 K-2: 層を 1 つずつ抜いた枚と、抜かない枚の差を画素で数える: r1_klay.py <撮りの置き場> …
  撮り = cap5.sh <札> <day|night> La0,La1,…（r1_cap.py の LAYS）。差 = ΔE が 6 を越えた画素の数と、その平均。揺れの対照 = 抜かない枚どうし（先頭と末尾）
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("r1_cap", os.path.join(HERE, "r1_cap.py")); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)
NAME = {1: "構えの弧", 2: "構えの床", 4: "照り返し", 8: "レンズ", 16: "割れ目", 32: "破甲の当たり", 64: "破甲の床", 128: "壁", 256: "衝撃の床", 512: "ほこり", 1024: "制圧の弧", 2048: "制圧の床", 4096: "パネル装置", 8192: "パネルの床", 16384: "膜と柱", 32768: "尾と噴き", 65536: "灯"}
M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])


def lab(p):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255; l = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    x = l @ M.T / np.array([.9505, 1, 1.089]); f = np.where(x > 0.008856, np.cbrt(np.maximum(x, 1e-9)), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def de(a, b):
    d = np.sqrt(((a - b) ** 2).sum(-1)); d[890:, :] = 0.0; d[:, :260] = 0.0; d[:, 1640:] = 0.0   # HUD の技の列・左の表・右の地図を除く
    k = d > 6.0; return int(k.sum()), float(d[k].mean()) if k.any() else 0.0


bad = 0
for d in sys.argv[1:]:
    for g, (b, ts, bits) in R.LAYS.items():
        n = len(ts.split("/")); f = lambda i, j: "%s/L%s%d_%04d.jpg" % (d, g, i, j)
        if not os.path.exists(f(0, 0)):
            print("🔴 枚が無い:", f(0, 0)); bad += 1; continue
        for j in range(n):
            L = [lab(f(i, j)) for i in range(len(bits))]; j0 = de(L[0], L[-1])
            for i in range(1, len(bits) - 1):
                c, m = de(L[i], L[0]); ok = c > max(3 * j0[0], 150); bad += not ok
                print("K-2 %s %s %s 秒 ｜ %-6s を抜く: %7d 画素・平均 ΔE %5.1f ｜ 揺れ %6d ｜ %s" % (os.path.basename(d.rstrip("/\\")), b, ts.split("/")[j], NAME.get(bits[i], "全部"), c, m, j0[0], "✅" if ok else "🔴"))
print("K-2: 🔴 %d" % bad)
sys.exit(1 if bad else 0)
