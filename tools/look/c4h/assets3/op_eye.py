# -*- coding: utf-8 -*-
"""C-4H 段 4: OPERATOR_01 の「目（センサーの頭）」の向きを数で測る（読むだけ・原本の glTF の座標 = X・Y 上・Z）。
   ① 頭 = 高さ Y ≥ Ycut の三角形を頂点の位置で溶接してつなぎ、中心線（|Z| < 0.07）に在る最大の塊（柄の上の頭）
   ② 柄 = 頭の下（胴の頂 〜 頭の底）で中心線の細い所 → 柄の根元と頭の重心の X の差
   ③ 目 = 頭の大写しを水平 8 方向から描き、頭の塊に属する画素のうち「レンズの色」（テクスチャの色相 330〜40°・彩度 ≥ 0.45・明度 ≥ 0.25）の画素の数
         + その画素の三角形（面積で重み）の法線の平均 = 目が向く向き
   ④ 対照: 同じ数え方で、細く低い端（−X の尾の先 15%）と +X の端の、目の色の画素
   画は scratch へ（引数 1）。"""
import colorsys, os, sys
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import glbview as V  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SCR = sys.argv[1]
os.makedirs(SCR, exist_ok=True)
G = V.load(os.path.join(REPO, "assets", "ai_models", "core_conquest", "gears", "OPERATOR_01.glb"))
P, T, UV, TX = G["P"], G["T"], G["UV"], G["tex"]
lo, hi = P.min(0), P.max(0)
H = hi[1] - lo[1]
A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
cen = (A + B + C) / 3
cr = np.cross(B - A, C - A)
area = 0.5 * np.linalg.norm(cr, axis=1)
nrm = cr / np.maximum(2 * area[:, None], 1e-15)

# 溶接（1e-5 で丸めた位置が同じ頂点 = 同じ点）
key = np.round(P / 1e-5).astype(np.int64)
_, weld = np.unique(key, axis=0, return_inverse=True)
weld = weld.reshape(-1)
TW = weld[T]


def components(mask):
    idx = np.flatnonzero(mask)
    parent = {}

    def find(a):
        while parent.get(a, a) != a:
            parent[a] = parent.get(parent[a], parent[a])
            a = parent[a]
        return a
    for t in idx:
        a, b, c = TW[t]
        for x, y in ((a, b), (b, c)):
            rx, ry = find(x), find(y)
            if rx != ry:
                parent[rx] = ry
    lab = {}
    out = {}
    for t in idx:
        r = find(TW[t][0])
        out.setdefault(r, []).append(t)
    return sorted(out.values(), key=lambda q: -sum(area[q]))


print("bbox X %.4f〜%.4f ・ Y %.4f〜%.4f ・ Z %.4f〜%.4f ｜ 高さ H %.4f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], H))
# ① 頭: Y ≥ Ycut の塊（Ycut を下から上げて、中心線の塊が胴から切れる高さを探す）
head = None
for f in np.arange(0.60, 0.92, 0.02):
    ycut = lo[1] + f * H
    comps = components(np.all(P[T][:, :, 1] >= ycut, axis=1))
    cl = [q for q in comps if abs(np.average(cen[q, 2], weights=area[q])) < 0.03 and np.max(np.abs(cen[q, 2])) < 0.08]
    big = cl[0] if cl else None
    if big is not None:
        q = np.array(big)
        print("  Ycut = 高さの %.2f（Y %+.4f）: 塊 %d 個・中心線の最大の塊 = 三角形 %d・X %+.4f〜%+.4f・Z %+.4f〜%+.4f・重心 X %+.4f" % (
            f, ycut, len(comps), len(q), cen[q, 0].min(), cen[q, 0].max(), cen[q, 2].min(), cen[q, 2].max(), np.average(cen[q, 0], weights=area[q])))
        if head is None and cen[q, 0].max() - cen[q, 0].min() < 0.30:
            head = (f, ycut, q)
f_h, ycut, hq = head
hcen = np.average(cen[hq], axis=0, weights=area[hq])
print("頭 = Ycut 高さの %.2f の中心線の塊: 三角形 %d・面積 %.5f ｜ 重心 X %+.4f Y %+.4f Z %+.4f ｜ X の範囲 %+.4f〜%+.4f（長さ %.4f）・Z の範囲 %+.4f〜%+.4f" % (
    f_h, len(hq), area[hq].sum(), *hcen, cen[hq, 0].min(), cen[hq, 0].max(), cen[hq, 0].max() - cen[hq, 0].min(), cen[hq, 2].min(), cen[hq, 2].max()))

# ② 柄: 頭の底より下・胴の頂より上の帯で、中心線の細い所
ybot = P[np.unique(T[hq])][:, 1].min()
for f in (0.50, 0.55, 0.60, 0.65):
    y0 = lo[1] + f * H
    band = (cen[:, 1] >= y0) & (cen[:, 1] < y0 + 0.02 * H) & (np.abs(cen[:, 2]) < 0.03)
    if band.sum():
        print("  帯 Y %+.4f〜%+.4f・|Z| < 0.03: 三角形 %d・X %+.4f〜%+.4f・重心 X %+.4f" % (y0, y0 + 0.02 * H, band.sum(), cen[band, 0].min(), cen[band, 0].max(), np.average(cen[band, 0], weights=area[band])))
print("頭の底 Y %+.4f（高さの %.2f）" % (ybot, (ybot - lo[1]) / H))

# ③ 目: 頭の大写しを水平 8 方向から
def tex_hsv(img):
    f = img.reshape(-1, 3) / 255.0
    mx, mn = f.max(1), f.min(1)
    d = mx - mn
    h = np.zeros(len(f))
    nz = d > 1e-9
    r, g, b = f[:, 0], f[:, 1], f[:, 2]
    rr = nz & (mx == r)
    gg = nz & (mx == g) & ~rr
    bb = nz & ~rr & ~gg
    h[rr] = (60 * ((g[rr] - b[rr]) / d[rr])) % 360
    h[gg] = 60 * ((b[gg] - r[gg]) / d[gg]) + 120
    h[bb] = 60 * ((r[bb] - g[bb]) / d[bb]) + 240
    s = np.where(mx > 1e-9, d / np.maximum(mx, 1e-9), 0)
    return h.reshape(img.shape[:2]), s.reshape(img.shape[:2]), mx.reshape(img.shape[:2])


inhead = np.zeros(len(T), bool)
inhead[hq] = True
rows = []
tiles = []
for k in range(8):
    az = np.radians(45.0 * k)
    dvec = (-np.cos(az), -0.12, -np.sin(az))            # カメラは (cos az, ·, sin az) の側に居て頭を見る
    img, zb, tid, _ = V.render(G, dvec, (0, 1, 0), size=400, center=hcen, half=0.13, light=(-dvec[0], 0.6, -dvec[2]))
    hh, ss, vv = tex_hsv(img)
    vis = tid >= 0
    hpx = vis & inhead[np.clip(tid, 0, None)]
    lens = hpx & (((hh >= 330) | (hh <= 40)) & (ss >= 0.45) & (vv >= 0.25))
    tids = np.unique(tid[lens])
    w = area[tids]
    nmean = np.average(nrm[tids], axis=0, weights=w) if len(tids) else np.zeros(3)
    nm = "%+.0f°（%s）" % (45.0 * k, ["+X", "+X+Z", "+Z", "−X+Z", "−X", "−X−Z", "−Z", "+X−Z"][k])
    rows.append((nm, hpx.sum(), lens.sum(), len(tids), nmean))
    print("  見る側 %-14s: 頭の画素 %6d・目の色の画素 %5d（%.1f%%）・その三角形 %d ｜ 法線の平均 (%+.3f, %+.3f, %+.3f)" % (
        nm, hpx.sum(), lens.sum(), 100 * lens.sum() / max(1, hpx.sum()), len(tids), *nmean))
    im = Image.fromarray(img)
    ov = np.array(im)
    ov[lens] = (0, 255, 0)
    im2 = Image.fromarray(ov)
    ImageDraw.Draw(im2).text((4, 4), nm, fill=(255, 255, 0))
    tiles.append(im2)
sheet = Image.new("RGB", (400 * 4, 400 * 2))
for k, t in enumerate(tiles):
    sheet.paste(t, ((k % 4) * 400, (k // 4) * 400))
sheet.save(os.path.join(SCR, "OPERATOR_01_eye8.png"))

# 目の色の三角形（+X から見えた物）の 3D の位置
best = max(rows, key=lambda r: r[2])
print("目の色の画素が最も多い見る側 = %s（%d 画素）" % (best[0], best[2]))
# ④ 対照: 端 15% の目の色（テクスチャの色で数える・面の標本）
L = hi[0] - lo[0]
for nm_, m_ in (("−X の端 15%（細く低い側 = cc_gear_intake の機首）", cen[:, 0] <= lo[0] + 0.15 * L), ("+X の端 15%", cen[:, 0] >= hi[0] - 0.15 * L)):
    print("  %s: 三角形 %d・面積 %.5f・最高の Y %+.4f（高さの %.2f）・中心線（|Z|<0.07）の面積 %.5f" % (
        nm_, m_.sum(), area[m_].sum(), cen[m_, 1].max(), (cen[m_, 1].max() - lo[1]) / H, area[m_ & (np.abs(cen[:, 2]) < 0.07)].sum()))
