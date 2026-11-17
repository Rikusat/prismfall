# -*- coding: utf-8 -*-
"""C-4H 段 4: OPERATOR_01 の「目（センサーの頭）」を形と色から測る（読むだけ）。
   ① 高さの分布 → 胴の頂と頭の間の隙（柄）を探す → 頭 = 隙より上の頂点
   ② 頭の重心・頭の向き（頭の頂点の X 方向の広がり）・柄の根元の位置
   ③ 目（レンズ）= 頭の三角形のうち、基本色のテクスチャが赤〜橙で彩度の高い物 → 面積の重心と法線の平均 = 目が向く向き
   ④ 対照: 同じ測り方を胴の両端（±X の 15%）に掛ける（目の候補が頭以外にもあるか）
   画（頭の大写し）は scratch へ。"""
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
print("bbox lo %s hi %s | H %.4f" % (np.round(lo, 4), np.round(hi, 4), H))

# ① 高さの分布（三角形の重心の Y・面積で重み）
A, B, C = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
cen = (A + B + C) / 3.0
nrm = np.cross(B - A, C - A)
area = 0.5 * np.linalg.norm(nrm, axis=1)
nrm = nrm / np.maximum(2 * area[:, None], 1e-12)
yb = (cen[:, 1] - lo[1]) / H
hist, edges = np.histogram(yb, bins=40, range=(0, 1), weights=area)
print("面積の高さ分布（下 → 上・40 段・各段 = 高さの 2.5%）:")
print("  " + " ".join("%.0f" % (1e4 * h) for h in hist))
# 上から見て、胴の上の面積が 0 に近い段（= 柄だけの所）を探す
# 頭の候補 = 中心線（|Z| < 0.06）の近くで、上 30% にある三角形
near = np.abs(cen[:, 2]) < 0.06
for f in (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90):
    m = (yb >= f) & near
    m_all = (yb >= f)
    if m_all.sum():
        print("  高さ ≥ %.2f: 三角形 %5d（うち中心線 %5d）・面積 %.5f ｜ 重心 X %+.4f Z %+.4f ｜ X の幅 %+.4f〜%+.4f ｜ Z の幅 %+.4f〜%+.4f" % (
            f, m_all.sum(), m.sum(), area[m_all].sum(), np.average(cen[m_all, 0], weights=area[m_all]), np.average(cen[m_all, 2], weights=area[m_all]),
            cen[m_all, 0].min(), cen[m_all, 0].max(), cen[m_all, 2].min(), cen[m_all, 2].max()))

# 胴の主部（翼を除く）: |Z| < 0.06 の帯の X の範囲と、胴の真ん中
band = np.abs(cen[:, 2]) < 0.06
print("中心線の帯（|Z| < 0.06）の X の範囲 %+.4f〜%+.4f・面積の重心 X %+.4f" % (cen[band, 0].min(), cen[band, 0].max(), np.average(cen[band, 0], weights=area[band])))
print("全体の面積の重心 X %+.4f Y %+.4f Z %+.4f ｜ 外接の箱の中心 X %+.4f" % (*np.average(cen, axis=0, weights=area), (lo[0] + hi[0]) / 2))

# ③ 色: 三角形の重心の UV で基本色を読む（3 点 + 重心の 4 標本の平均）
def tex_at(uv):
    h_, w_ = TX.shape[:2]
    ui = np.clip((uv[:, 0] % 1.0) * (w_ - 1), 0, w_ - 1).astype(int)
    vi = np.clip((uv[:, 1] % 1.0) * (h_ - 1), 0, h_ - 1).astype(int)
    return TX[vi, ui] / 255.0

uvc = (UV[T[:, 0]] + UV[T[:, 1]] + UV[T[:, 2]]) / 3.0
col = (tex_at(uvc) + tex_at(UV[T[:, 0]]) + tex_at(UV[T[:, 1]]) + tex_at(UV[T[:, 2]])) / 4.0
hsv = np.array([colorsys.rgb_to_hsv(*c) for c in col])
hue = hsv[:, 0] * 360.0
sat, val = hsv[:, 1], hsv[:, 2]
red = ((hue >= 340) | (hue <= 25)) & (sat >= 0.55) & (val >= 0.35)
print("赤〜橙（色相 340〜25°・彩度 ≥ 0.55・明度 ≥ 0.35）の三角形 %d・面積 %.5f（全体の %.2f%%）" % (red.sum(), area[red].sum(), 100 * area[red].sum() / area.sum()))
for nm, m in (("頭（高さ ≥ 0.80）", red & (yb >= 0.80)), ("頭より下", red & (yb < 0.80))):
    if m.sum():
        c_ = np.average(cen[m], axis=0, weights=area[m])
        n_ = np.average(nrm[m], axis=0, weights=area[m])
        print("  %s: 三角形 %d・面積 %.5f ｜ 重心 X %+.4f Y %+.4f Z %+.4f ｜ 法線の平均 (%+.3f, %+.3f, %+.3f)" % (nm, m.sum(), area[m].sum(), *c_, *n_))
    else:
        print("  %s: 0" % nm)
# 頭の三角形の中で、赤の帯の分布（X の符号ごとの面積）
hd = yb >= 0.80
for sg, nm in ((1, "+X 側"), (-1, "−X 側")):
    m = hd & (np.sign(cen[:, 0] - np.average(cen[hd, 0], weights=area[hd])) == sg)
    mr = m & red
    print("  頭の %s: 面積 %.5f・うち赤 %.5f（%.1f%%）・法線の X の平均 %+.3f" % (nm, area[m].sum(), area[mr].sum(), 100 * area[mr].sum() / max(area[m].sum(), 1e-12),
                                                             np.average(nrm[m, 0], weights=area[m]) if m.sum() else 0))
np.savez(os.path.join(SCR, "op_tri.npz"), cen=cen, area=area, nrm=nrm, hue=hue, sat=sat, val=val, yb=yb)

# 大写し: 頭の周り（上 30%）を ±X・±Z・上から
hc = np.average(cen[yb >= 0.80], axis=0, weights=area[yb >= 0.80])
tiles = []
for nm, d, up in (("head_from+X", (-1, -0.15, 0), (0, 1, 0)), ("head_from-X", (1, -0.15, 0), (0, 1, 0)),
                  ("head_from+Z", (0, -0.15, -1), (0, 1, 0)), ("head_from-Z", (0, -0.15, 1), (0, 1, 0)),
                  ("head_from+Y", (0, -1, 0), (1, 0, 0)), ("ref_like", (-0.35, -0.25, -1), (0, 1, 0))):
    half = 0.16 if nm != "ref_like" else None
    img, zb, tid, _ = V.render(G, d, up, size=480, center=(hc if nm != "ref_like" else None), half=half)
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((6, 4), nm, fill=(255, 255, 0))
    tiles.append(im)
sheet = Image.new("RGB", (480 * 3, 480 * 2))
for k, t in enumerate(tiles):
    sheet.paste(t, ((k % 3) * 480, (k // 3) * 480))
sheet.save(os.path.join(SCR, "OPERATOR_01_head.png"))
print("head center (area, h>=0.80) X %+.4f Y %+.4f Z %+.4f" % tuple(hc))
