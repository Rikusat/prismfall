# -*- coding: utf-8 -*-
"""C-4H: near mesas, before (s3 = MESA_01/03/04) vs after (s4 = + MESA_02), measured on the placed geometry (world coords).
   Uses the PATCHED shadow kit (mesa_assign) so the numbers are the ones the export would place.
   Columns: asset, yaw, scale, k (= scale / radius-fit), top diff, visible fraction above the cloud plane,
            width seen from the board centre at the cloud line / design diameter, max width above the cloud / design diameter,
   Pair measure (separately named, NOT the same-adjacent count): silhouette IoU of the two members of each adjacent same-design pair as seen from the board centre (above the cloud plane).
   Variant A2 (not built): MESA_02 scaled so that its cloud-line width = design diameter (breaks the +-8% / x1.12 rule) -> k and visible fraction.
   Option B numbers (not built): MESA_02 as a tower beside the mesa at the ordered proportions."""
import io, json, math, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SH = os.path.join(HERE, "shadow")
for p in ("tools/c2n/kit", "tools", "tools/c2n/designer"):
    sys.path.insert(0, os.path.join(SH, p))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_stage2 as S2
import design_default as DD

ZC = S2.MESA_Z_CLOUD
mesas = []
for mi, (az, dist, ztop, rad, _ns, _nf) in enumerate(DD.MESAS):
    x0, y0 = DD.th(dist, az)
    for qi, (sx_, sy_) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        mesas.append({"mi": mi, "qi": qi, "x": sx_ * x0, "y": sy_ * y0, "ztop": ztop, "rad": rad, "ang": math.degrees(math.atan2(sy_ * y0, sx_ * x0)) % 360.0})
mesas.sort(key=lambda m_: m_["ang"])
a3 = S2.mesa_assign(mesas, S2.MESA_KEYS)
a4 = S2.mesa_assign(mesas, S2.MESA_KEYS4)
for j in range(len(mesas)):
    if a4[j]["key"] == a3[j]["key"]:
        a4[j]["yaw"] = a3[j]["yaw"]


def world(m_, key, yaw, u, z_bot):
    lt, e, _c = S2.local(key)
    A = np.array(lt, np.float64)                      # (n, 3, 3): (u, v, h), bbox centre bottom = origin
    cs, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    X = m_["x"] + (A[:, :, 0] * cs + A[:, :, 1] * sn) * u
    Y = m_["y"] + (A[:, :, 0] * sn - A[:, :, 1] * cs) * u
    Z = z_bot + A[:, :, 2] * u
    return X, Y, Z, e


def seen(m_, key, yaw, u, z_bot):
    """tangent coordinate (as seen from the board centre) and z of every triangle vertex + edge samples"""
    X, Y, Z, e = world(m_, key, yaw, u, z_bot)
    r = math.hypot(m_["x"], m_["y"])
    tx, ty = -m_["y"] / r, m_["x"] / r
    T = (X - m_["x"]) * tx + (Y - m_["y"]) * ty
    return T, Z, e


def widths(m_, key, yaw, u, z_bot):
    T, Z, e = seen(m_, key, yaw, u, z_bot)
    # samples along edges
    ts, zs = [T.ravel()], [Z.ravel()]
    for a, b in ((0, 1), (1, 2), (2, 0)):
        for f in (0.2, 0.4, 0.6, 0.8):
            ts.append(T[:, a] * (1 - f) + T[:, b] * f)
            zs.append(Z[:, a] * (1 - f) + Z[:, b] * f)
    t, z = np.concatenate(ts), np.concatenate(zs)
    H = e[2] * u
    band = np.abs(z - ZC) <= max(1.5, 0.015 * H)
    w_cloud = float(t[band].max() - t[band].min()) if band.sum() > 3 else float("nan")
    up = z >= ZC
    w_max = float(t[up].max() - t[up].min())
    top = float(z.max())
    # width at 80% of the visible height
    zz = ZC + 0.8 * (top - ZC)
    b2 = np.abs(z - zz) <= max(1.5, 0.015 * H)
    w_80 = float(t[b2].max() - t[b2].min()) if b2.sum() > 3 else float("nan")
    return w_cloud, w_max, w_80, top


def sil(m_, key, yaw, u, z_bot, n=160):
    T, Z, e = seen(m_, key, yaw, u, z_bot)
    half = 1.5 * m_["rad"]
    hv = 1.25 * (m_["ztop"] - ZC)
    M = np.zeros((n, n), bool)
    U = (T + half) / (2 * half) * (n - 1)
    V = (Z - ZC) / hv * (n - 1)
    for k in range(T.shape[0]):
        x0, x1, x2 = U[k]
        y0, y1, y2 = V[k]
        if max(y0, y1, y2) < 0:
            continue
        xa, xb = int(np.floor(min(x0, x1, x2))), int(np.ceil(max(x0, x1, x2)))
        ya, yb = int(np.floor(min(y0, y1, y2))), int(np.ceil(max(y0, y1, y2)))
        xs = np.arange(max(0, xa), min(n - 1, xb) + 1)
        ys = np.arange(max(0, ya), min(n - 1, yb) + 1)
        if not len(xs) or not len(ys):
            continue
        Xg, Yg = np.meshgrid(xs, ys)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(d) < 1e-12:
            continue
        w0 = ((y1 - y2) * (Xg - x2) + (x2 - x1) * (Yg - y2)) / d
        w1 = ((y2 - y0) * (Xg - x2) + (x0 - x2) * (Yg - y2)) / d
        ins = (w0 >= -0.02) & (w1 >= -0.02) & (1 - w0 - w1 >= -0.02)
        M[n - 1 - Yg[ins], Xg[ins]] = True
    return M


def table(label, asg):
    print("## %s" % label)
    print("| 台地 | 象限 | 方位° | 距離 m | 設計の半径 | 設計の頂 | 資産 | 向き° | 倍率 | 倍率 ÷ 幅で決めた値 | 頂 m | 頂の差 | 雲海の上 ÷ 資産の高さ | 盤面から見た幅: 雲海の線 m（÷ 設計の直径）| 雲海の上の最大の幅 m（÷ 設計の直径）| 上 8 割の高さの幅 m |")
    rows = {}
    for m_, a_ in sorted(zip(mesas, asg), key=lambda q: (q[0]["mi"], q[0]["qi"])):
        az, dist, zt, rad, _ns, _nf = DD.MESAS[m_["mi"]]
        wc, wm, w8, top = widths(m_, a_["key"], a_["yaw"], a_["u"], a_["z_bot"])
        rows[(m_["mi"], m_["qi"])] = (wc, wm, w8)
        print("| M%d | %d | %.0f | %.0f | %.0f | %+.0f | %s | %.0f | %.0f | %.2f | %+.1f | %+.1f | %.0f%% | %.0f（%.2f）| %.0f（%.2f）| %.0f |" % (
            m_["mi"], m_["qi"], az, dist, rad, zt, a_["key"][3:], a_["yaw"], a_["u"], a_["k"], a_["top"], a_["top"] - zt, 100 * a_["vis"], wc, wc / (2 * rad), wm, wm / (2 * rad), w8))
    adj = sum(1 for j in range(len(mesas)) if asg[j]["key"] == asg[j - 1]["key"])
    adjy = sum(1 for j in range(len(mesas)) if asg[j]["key"] == asg[j - 1]["key"] and asg[j]["yaw"] == asg[j - 1]["yaw"])
    by = {}
    for a_ in asg:
        by[a_["key"]] = by.get(a_["key"], 0) + 1
    print("- 数: %s ｜ 隣（方位の順）で同じ資産 %d（うち向きも同じ %d）" % ("・".join("%s %d" % kv for kv in sorted(by.items())), adj, adjy))
    return rows


r3 = table("前（s3_mesa = CC_MESA_01・03・04）", a3)
r4 = table("後・案 A（s4_mesa = + CC_MESA_02・同じ決まり）", a4)
print("## 方位の順（隣どうし）: " + " → ".join("M%d.%d@%.0f° %s/%s" % (m_["mi"], m_["qi"], m_["ang"], a3[j]["key"][8:], a4[j]["key"][8:]) for j, m_ in enumerate(mesas)))
print("## 替わった台地: " + ", ".join("M%d 象限 %d（方位 %.0f°・%s → %s）" % (m_["mi"], m_["qi"], m_["ang"], a3[j]["key"][3:], a4[j]["key"][3:]) for j, m_ in enumerate(mesas) if a3[j]["key"] != a4[j]["key"]))

# pair silhouettes (adjacent, same design mesa)
print("## 隣どうしの同じ設計の台地の対: 盤面の中心から見た輪郭（雲海の上）の重なり IoU（1 = 同じ輪郭）")
sheet = []
for j, m_ in enumerate(mesas):
    p_ = mesas[j - 1]
    if p_["mi"] != m_["mi"]:
        continue
    out = []
    for lab, asg in (("前", a3), ("後 A", a4)):
        Sa = sil(p_, asg[j - 1]["key"], asg[j - 1]["yaw"], asg[j - 1]["u"], asg[j - 1]["z_bot"])
        Sb = sil(m_, asg[j]["key"], asg[j]["yaw"], asg[j]["u"], asg[j]["z_bot"])
        iou = (Sa & Sb).sum() / max(1, (Sa | Sb).sum())
        iou_f = (Sa & Sb[:, ::-1]).sum() / max(1, (Sa | Sb[:, ::-1]).sum())
        out.append((lab, asg[j - 1]["key"][3:], asg[j - 1]["yaw"], asg[j]["key"][3:], asg[j]["yaw"], iou, iou_f))
        sheet.append((Sa, Sb))
    print("| M%d: 象限 %d（%.0f°）と 象限 %d（%.0f°）| " % (m_["mi"], p_["qi"], p_["ang"], m_["qi"], m_["ang"]) + " | ".join("%s: %s@%.0f° と %s@%.0f° = IoU %.2f（左右を返して %.2f）" % o for o in out) + " |")
# negative / positive controls for the IoU: same asset same yaw = 1.00; MESA_01 vs MESA_03 at an M0 site
m0 = [m_ for m_ in mesas if m_["mi"] == 0][0]
j0 = mesas.index(m0)
Sx = sil(m0, a3[j0]["key"], a3[j0]["yaw"], a3[j0]["u"], a3[j0]["z_bot"])
print("- 対照: 同じ資産・同じ向き = IoU %.2f（1.00 のはず）" % ((Sx & Sx).sum() / Sx.sum()))
n = 160
if sheet:
    im = Image.new("L", (len(sheet) * (n + 6), 2 * n + 6), 128)
    for i, (Sa, Sb) in enumerate(sheet):
        im.paste(Image.fromarray((~Sa).astype(np.uint8) * 255), (i * (n + 6), 0))
        im.paste(Image.fromarray((~Sb).astype(np.uint8) * 255), (i * (n + 6), n + 6))
    im.save(os.path.join(HERE, "mesa_pairs_sil.png"))

# A2: MESA_02 with the cloud-line width fitted to the design diameter (not built; breaks the scale rule)
print("## 案 A の変種 A2（建てていない）: CC_MESA_02 を「雲海の線での幅 = 設計の直径」になるまで大きくする")
for j, m_ in enumerate(mesas):
    if a4[j]["key"] != "CC_MESA_02":
        continue
    e = S2.local("CC_MESA_02")[1]
    u0 = 2.0 * m_["rad"] / (0.5 * (e[0] + e[1]))
    lo, hi = u0 * 0.9, u0 * 3.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        zb = m_["ztop"] - e[2] * mid
        wc = widths(m_, "CC_MESA_02", a4[j]["yaw"], mid, zb)[0]
        if not (wc == wc) or wc < 2 * m_["rad"]:
            lo = mid
        else:
            hi = mid
    u = hi
    print("- M%d 象限 %d: 倍率 %.0f（幅で決めた値の × %.2f = 決まりの上限 1.12 の外）・雲海の上 ÷ 資産の高さ %.0f%%・底 z %+.0fm" % (m_["mi"], m_["qi"], u, u / u0, 100 * (m_["ztop"] - ZC) / (e[2] * u), m_["ztop"] - e[2] * u))

# B: tower beside the mesa at the ordered proportions (#45: 80 x 70 x 120 next to #44: 120 x 100 x 80)
print("## 案 B（建てていない）: CC_MESA_02 を台地の脇の岩塔として添える（docs/81 #45 の使い方・発注の寸法の比 = 幅 0.68 × 台地の幅）")
e = S2.local("CC_MESA_02")[1]
for mi in sorted({m_["mi"] for j, m_ in enumerate(mesas) if mesas[j - 1]["mi"] == m_["mi"]}):
    az, dist, zt, rad, _ns, _nf = DD.MESAS[mi]
    w = 0.68 * 2 * rad
    u = w / (0.5 * (e[0] + e[1]))
    Ht = e[2] * u
    print("- M%d（設計の頂 %+.0f・直径 %.0f）: 岩塔の幅 %.0fm・倍率 %.0f・高さ %.0fm → 底を雲海の下 %.0fm に置くと頂 %+.0fm（台地の頂より %+.0fm）/ 頂を台地の頂にそろえると底 %+.0fm（雲海の上に出る %.0f%%）" % (
        mi, zt, 2 * rad, w, u, Ht, S2.MESA_BURY, ZC - S2.MESA_BURY + Ht, ZC - S2.MESA_BURY + Ht - zt, zt - Ht, 100 * (zt - ZC) / Ht))
json.dump({"a3": a3, "a4": a4, "mesas": mesas}, io.open(os.path.join(HERE, "mesa_ab.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
