# -*- coding: utf-8 -*-
"""本作成 1 回目: 共通の行 K-4〜K-8 を、同じ場面・同じ秒の 3 枚（全部の層 / 主だけ抜いた / 効果の層を全部 抜いた）で数える: r1_kmain.py <day|night> <撮りの置き場>
  撮り = cap5.sh <札> <day|night> "$(cat scenes_lay.txt)" --hud 0（r1_cap.py の LAYS）
  主の所 = 「全部」と「主だけ抜いた」の差 ΔE が 10 を越えた画素（小さい点は除く）
  K-4 主の中の明るさの幅 = L* の 90 % 点 − 10 % 点（線 25）／ K-5 主の線の太さの揺れ = 標準偏差 ÷ 平均（線 0.30・太さ = 主の所の真ん中の線から縁までの距離 × 2）
  K-6 床の光 = 床の層が効いている所（主の所の外）の、効果なしからの差（夜 = ΔL* の平均 線 +6 ／ 昼 = ΔE の平均 線 4）
  K-7 照準の円（画面の真ん中・半径 26 画素）の中の |ΔL*| の平均（線 3）／ K-8 敵の縁の色と胴の差（ΔE）が効果なしの何 %（線 70）
  揺れの対照 = 「全部」を 2 回 撮った枚どうし（先頭と末尾）で同じ数
"""
import importlib.util
import os
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as N
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
_s = importlib.util.spec_from_file_location("r1_cap", os.path.join(HERE, "r1_cap.py")); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)
M = np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]])
MAIN = {"a": (1, "構えの弧", 2), "b": (16, "割れ目", 64), "c": (128, "壁", 256), "d": (1024, "制圧の弧", 2048), "e": (4096, "パネル装置", 8192), "f": (32768, "尾", None)}


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255


def lab(a):
    l = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    x = l @ M.T / np.array([.9505, 1, 1.089]); f = np.where(x > 0.008856, np.cbrt(np.maximum(x, 1e-9)), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def dE(a, b):
    return np.sqrt(((a - b) ** 2).sum(-1))


def clean(m, n):
    k, c = N.label(N.binary_closing(m, iterations=1)); z = np.bincount(k.ravel()); z[0] = 0
    return z[k] >= n


def thick(m):
    d = N.distance_transform_edt(m); r = (d >= N.maximum_filter(d, 3)) & (d >= 1.0)
    t = 2 * d[r]; return (float(t.std() / t.mean()), float(t.mean()), int(r.sum())) if r.sum() > 30 else (0.0, 0.0, int(r.sum()))


def enemy(L, a, box):
    """効果なしの枚から、敵の縁（青い画素）と胴（縁で囲まれた中）を取る"""
    x0, y0, x1, y1 = box; s = a[y0:y1, x0:x1]; mx = s.max(-1); mn = s.min(-1); d = np.maximum(mx - mn, 1e-6); r, g, b = s[..., 0], s[..., 1], s[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    rim = clean((h > 185) & (h < 225) & (d / np.maximum(mx, 1e-6) > 0.5) & (mx > 0.55), 25); sil = N.binary_fill_holes(N.binary_closing(rim, iterations=6))
    return rim, sil & ~N.binary_dilation(rim, iterations=1)


sky, d = sys.argv[1], sys.argv[2].rstrip("/\\"); bad = 0
for g, (b, ts, bits) in R.LAYS.items():
    n = len(ts.split("/")); f = lambda i, j: "%s/L%s%d_%04d.jpg" % (d, g, i, j)
    if not os.path.exists(f(0, 0)):
        print("🔴 枚が無い:", f(0, 0)); bad += 1; continue
    mb, nm, fb = MAIN[g]; iall = bits.index(max(bits)) if g != "f" else 1; last = len(bits) - 1
    for j in range(n):
        A = lab(rgb(f(0, j))); A2 = lab(rgb(f(last, j))); O = rgb(f(iall, j)); Z = lab(O); Q = lab(rgb(f(bits.index(mb), j))); t = ts.split("/")[j]
        m = clean(dE(A, Q) > 10, 60); m[:, :60] = False; m[:, 1860:] = False
        if m.sum() < 200:
            print("🔴 %s %s 秒: 主の所が %d 画素しか無い" % (nm, t, m.sum())); bad += 1; continue
        v = A[..., 0][m]; p10, p90 = np.percentile(v, [10, 90]); k4 = p90 - p10; tv, tm, tn = thick(m); ok4 = k4 >= 25; ok5 = tv >= 0.30; bad += (not ok4) + (not ok5)
        print("%s %-8s %s 秒 ｜ K-4 明るさの幅 L* %.0f〜%.0f = %.1f %s ｜ K-5 太さの揺れ %.2f（平均 %.0f 画素・%d 点）%s" % (sky, nm, t, p10, p90, k4, "✅" if ok4 else "🔴", tv, tm, tn, "✅" if ok5 else "🔴"))
        if fb:
            B = lab(rgb(f(bits.index(fb), j))); fl = clean((dE(A, B) > 3), 300) & ~N.binary_dilation(m, iterations=8); fl[:540] = False
            if fl.sum() > 500:
                dl = float((A[..., 0] - Z[..., 0])[fl].mean()); de = float(dE(A, Z)[fl].mean()); j0 = float(dE(A, A2)[fl].mean()); ok = dl >= 6 if sky == "night" else de >= 4; bad += not ok
                print("   K-6 床の光（床の層の所 %d 画素）: ΔL* %+.1f・ΔE %.1f ｜ 揺れ ΔE %.1f %s" % (fl.sum(), dl, de, j0, "✅" if ok else "🔴"))
            else: print("   K-6 🔸 床の層だけの所が %d 画素 = 数えない" % fl.sum())
        yy, xx = np.mgrid[0:1080, 0:1920]; c = (xx - 960) ** 2 + (yy - 540) ** 2 <= 26 ** 2
        k7 = float(np.abs(A[..., 0] - Z[..., 0])[c].mean()); j7 = float(np.abs(A[..., 0] - A2[..., 0])[c].mean()); ok7 = k7 <= 3.0 or g in "ce"; bad += not ok7
        print("   K-7 照準の円の中の変わり |ΔL*| %.2f（揺れ %.2f）%s" % (k7, j7, "✅" if k7 <= 3.0 else ("🔸 壁が通る間（≤ 0.10 秒）は除く" if g == "c" else "🔸 照準の先に床の装置が在る場面 = 数えない" if g == "e" else "🔴")))
        if g == "b":
            box = (940, 360, 1360, 720); rim, body = enemy(Z, O, box); s = (slice(box[1], box[3]), slice(box[0], box[2]))
            if rim.sum() > 200 and body.sum() > 200:
                D = lambda X: float(np.sqrt(((X[s][rim].mean(0) - X[s][body].mean(0)) ** 2).sum())); r = D(A) / max(D(Z), 1e-6); ok = r >= 0.70; bad += not ok
                print("   K-8 敵の縁と胴の差 = 効果なしの %.0f %%（縁 %d・胴 %d 画素・ΔE %.1f → %.1f）%s" % (100 * r, rim.sum(), body.sum(), D(Z), D(A), "✅" if ok else "🔴"))
            else: print("   K-8 🔸 敵の縁が取れない（縁 %d・胴 %d）" % (rim.sum(), body.sum()))
print("K-4〜K-8: 線の外 %d" % bad)
sys.exit(1 if bad else 0)
