# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 樹の段ごとの設計の数（UE を使わない・測ったのは設計の形 = 【導】）。
   ① コアとの順（[T5] の決まり = 頂の z・上から見た影の面積・横から見た影の面積）
   ② 追いカメラが結晶に入るか（OPERATOR の追いカメラ = アーム 4.80 m・注視点 = 床 + 0.15 + 0.63 + 0.45・腕の上下 = min(視線, +2°)・台座の当たりでアームが縮む）
   ③ 影の足跡（太陽 = 西・仰角 32°）= 南西と北西の鏡映・届く先
   ④ 見える大きさ（1600 × 900・水平の画角 88° の画素）・襟の見える大きさ
   ⑤ 予算（三角形・面の表の行・類）
   py -3 -X utf8 tree_checks.py <board dir> <trees dir> <出力の頭>"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (os.path.join(HERE, "kit_new"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

bdir, tdir, outp = sys.argv[1], sys.argv[2], sys.argv[3]
CLEAR_ARG = float(sys.argv[4]) if len(sys.argv) > 4 else None      # 帯の高さの別案（tree_try.py に同じ値を渡して作った樹と組む）
BZ = np.load(os.path.join(bdir, "board.npz"))
TZ = np.load(os.path.join(tdir, "trees.npz"))
meta = json.load(open(os.path.join(bdir, "board.json"), encoding="utf-8"))
tinfo = json.load(open(os.path.join(tdir, "trees.json"), encoding="utf-8"))
L = []
iso = {i["name"].split("_", 1)[1]: i for i in meta["isles"]}
peds = {p["name"].split("_")[-1]: p for p in meta["peds"]}
tiers = sorted(int(k) for k in tinfo["tiers"])
FX = 800.0 / math.tan(math.radians(44.0))      # 1600 × 900・水平の画角 88° の焦点（画素）


def raster_area(P, I, axes, res=0.1):
    """三角形の影（正射影）の面積（重なりは 1 回）。axes = (0, 1) 上から / (1, 2) 東から"""
    A = P[:, list(axes)]
    lo, hi = A.min(0) - 1.0, A.max(0) + 1.0
    W, H = int((hi[0] - lo[0]) / res) + 1, int((hi[1] - lo[1]) / res) + 1
    img = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(img)
    Q = (A - lo) / res
    for t in I:
        d.polygon([tuple(Q[t[0]]), tuple(Q[t[1]]), tuple(Q[t[2]])], fill=1)
    return float(np.asarray(img).sum()) * res * res


# ---- ① コアとの順
Pc, Ic = BZ["P_CORE"].astype(np.float64), BZ["I_CORE"]
core_apex = float(Pc[:, 2].max())
core_top = raster_area(Pc, Ic, (0, 1), 0.2)
core_side = raster_area(Pc, Ic, (1, 2), 0.2)
L.append("[SUBTREE-CORE] コア（設計の類 CORE = 結晶の輪 r 31〜39）: 頂 z %.2f・上から見た影 %.0f m²・東から見た影 %.0f m²（正射影・0.2 m の升）" % (core_apex, core_top, core_side))
L.append("  決まり（[T5] = 測る前に書いた）: (a) 樹の頂 z ≤ 0.80 × %.2f = %.2f (b) 上から ≤ 0.25 × コア = %.0f m² (c) 東から ≤ 0.35 × コア = %.0f m²" % (
    core_apex, 0.8 * core_apex, 0.25 * core_top, 0.35 * core_side))
rows = {}
for t in tiers:
    c = "SUBTREE_SW_T%d" % t
    P, I = TZ["P_" + c].astype(np.float64), TZ["I_" + c]
    cm = "ISL_SW_MARK_T%d" % t
    P2, I2 = TZ["P_" + cm].astype(np.float64), TZ["I_" + cm]
    PP = np.concatenate([P, P2])
    II = np.concatenate([I, I2 + len(P)])
    apex = float(P[:, 2].max())
    top = raster_area(PP, II, (0, 1), 0.1)
    side = raster_area(PP, II, (1, 2), 0.1)
    rr = np.hypot(P[:, 0] - iso["SW"]["x"], P[:, 1] - iso["SW"]["y"])
    ok = (apex <= 0.8 * core_apex, top <= 0.25 * core_top, side <= 0.35 * core_side)
    rows[t] = {"apex": apex, "top": top, "side": side, "crown_r": float(rr.max()), "ok": ok}
    L.append("  段 %d（H %.0f m）: 頂 z %.2f = コアの %.0f%% %s ｜ 上から %.0f m² = %.0f%% %s ｜ 東から %.0f m² = %.0f%% %s ｜ 冠の半径 %.1f m（全体図の盤面の幅 480 m の %.1f%%）" % (
        t, float(tinfo["tiers"][str(t)]), apex, 100 * apex / core_apex, "✅" if ok[0] else "🔴", top, 100 * top / core_top, "✅" if ok[1] else "🔴",
        side, 100 * side / core_side, "✅" if ok[2] else "🔴", float(rr.max()), 100 * 2 * float(rr.max()) / 480.0))
# ---- ② 追いカメラ（OPERATOR）が結晶に入るか
sys.path.insert(0, os.path.join(HERE, "kit_new"))
import crystal_tree as CT  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
oct_l = CT.oct_local_poly(3.0)
zt = peds["SW"]["z1"]
zf = peds["SW"]["z0"]
clear_l = zf + (CT.CLEAR_M if CLEAR_ARG is None else CLEAR_ARG) - zt
bottom_l = zf - zt


def planes_world(cs):
    out = []
    for c in cs:
        out.append((c["P"][:, :3].copy(), c["P"][:, 3].copy(), np.asarray(c["O"], np.float64)))
    return out


def inside_any(pts, PL, margin=0.0):
    """点（局所）がどれかの結晶の中（全部の面の内・margin だけ外も含む = 近い）"""
    hit = np.zeros(len(pts), bool)
    for N, D, O in PL:
        v = (pts - O[None, :]) @ N.T - D[None, :]
        hit |= (v <= margin).all(1)
    return hit


def arm_hit_pedestal(piv, cam, probe=0.14, n=64, top_l=0.0):
    """アームの線（注視点 → カメラ・(k, 3)）が台座の八角柱（局所: 上面 z top_l〔既定 0 = 台座の上面〕・底 −1.2・内の半径 2.772 を probe だけ太らせる）に初めて入る割合 t（当たらない = 1）。
       top_l > 0 = カメラだけを止める見えない柱（台座の八角を床 + CLEAR_M まで延ばす = 別案）"""
    r_in = 3.0 * math.cos(math.radians(22.5)) + probe
    top, bot = top_l + probe, -1.2 - probe
    tt = np.ones(len(piv))
    done = np.zeros(len(piv), bool)
    nrm = np.array([(math.cos(math.radians(22.5 + 45.0 * j)), math.sin(math.radians(22.5 + 45.0 * j))) for j in range(8)])
    for k in range(1, n + 1):
        t = k / n
        p = piv + (cam - piv) * t
        ins = (p[:, 2] >= bot) & (p[:, 2] <= top) & ((p[:, :2] @ nrm.T) <= r_in).all(1)
        new = ins & ~done
        tt[new] = (k - 1) / n
        done |= ins
    return tt


L.append("[SUBTREE-CAM] OPERATOR の追いカメラ（アーム 4.80 m・注視点 = 床 + 1.23 m・腕の上下 = min(視線, +2°)・台座の八角の当たりでアームが縮む = 14 cm の球）。"
         "機体の中心を 台座の面 + 半幅 1.60 + 0.3〜6.0 m（0.3 m おき）× 方位 15° おき × 向き 15° おきに置き、視線の上下 +2（上を向く = 腕は +2° で止まる）/ −8（基底）/ −20 / −30 / −45°（いちばん下）でカメラが結晶の中に入る割合（樹の局所の形で数える）")
cam_rows = {}
DR = np.arange(0.3, 6.01, 0.3)
AZ = np.radians(np.arange(0, 360, 15))
YW = np.radians(np.arange(0, 360, 15))
g_dr, g_az, g_yw = np.meshgrid(DR, AZ, YW, indexing="ij")
g_dr, g_az, g_yw = g_dr.ravel(), g_az.ravel(), g_yw.ravel()
rr_ = 2.772 + 1.60 + g_dr
MX, MY = rr_ * np.cos(g_az), rr_ * np.sin(g_az)
for t in tiers:
    H = float(tinfo["tiers"][str(t)])
    cs, col, rec = CT.tree_local(H, oct_l, clear_l, bottom_l)
    PL = planes_world(cs)
    res = {}
    for pit in (2.0, -8.0, -20.0, -30.0, -45.0):
        arm = math.radians(min(pit, 2.0))
        piv = np.stack([MX, MY, np.full(len(MX), zf + 1.23 - zt)], 1)
        dvec = np.stack([math.cos(arm) * np.cos(g_yw), math.cos(arm) * np.sin(g_yw), np.full(len(MX), math.sin(arm))], 1)
        cam = piv - dvec * 4.80
        tt = arm_hit_pedestal(piv, cam)
        cam = piv + (cam - piv) * tt[:, None]
        ins = inside_any(cam, PL)
        # 別案: カメラだけを止める見えない柱（台座の八角を床 + CLEAR_M まで延ばす）を置いたとき
        tt2 = arm_hit_pedestal(piv, piv - dvec * 4.80, top_l=clear_l)
        cam2 = piv + (-dvec * 4.80) * tt2[:, None]
        ins2 = inside_any(cam2, PL)
        arm2 = 4.80 * tt2
        near = inside_any(cam, PL, margin=0.15) & ~ins
        over = (np.hypot(cam[:, 0], cam[:, 1]) <= 2.772)
        h_in = cam[ins, 2] + zt - zf
        res[pit] = {"in": int(ins.sum()), "near": int(near.sum()), "n": int(len(cam)), "over_ped": int(over.sum()), "in_out": int((ins & ~over).sum()),
                    "in_blk": int(ins2.sum()), "arm_short": int((tt2 < 0.999).sum()), "arm_min": round(float(arm2.min()), 2),
                    "h_in": [round(float(h_in.min()), 2), round(float(h_in.max()), 2)] if len(h_in) else None,
                    "in_dr_max": round(float(g_dr[ins].max()), 2) if ins.any() else None}
    cam_rows[t] = res
    L.append("  段 %d: %s" % (t, " ｜ ".join("視線 %+.0f° 中 %.2f%%（%d / %d・うち台座の八角の外 %d）・近い %.2f%%・カメラが台座の上 %.1f%% ・🔸カメラだけの柱を置くと 中 %d・アームが縮む %.1f%%（最短 %.2f m）%s" % (
        p, 100.0 * v["in"] / v["n"], v["in"], v["n"], v["in_out"], 100.0 * v["near"] / v["n"], 100.0 * v["over_ped"] / v["n"], v["in_blk"], 100.0 * v["arm_short"] / v["n"], v["arm_min"],
        ("・高さ %.2f〜%.2f m・機体の離れ ≤ %.1f m" % (v["h_in"][0], v["h_in"][1], v["in_dr_max"])) if v["h_in"] else "") for p, v in res.items())))
# 台座の上（八角の内）に入るカメラの割合（結晶に入るかに依らない = 樹の形に依らない数）
# ---- ③ 影の足跡（太陽 = 西・仰角 32° → 影は東へ 1 / tan32 = 1.60 × 高さ）
L.append("[SUBTREE-SHADOW] 影の足跡（太陽 = 西〔−x〕・仰角 32°・床 z %.3f の面へ写す・樹 + 襟）: 南西と北西は y の鏡映（太陽の向きは y の鏡映で変わらない = 影も鏡映）" % zf)
k = 1.0 / math.tan(math.radians(32.0))
for t in tiers:
    for isle in ("SW", "NW"):
        P = TZ["P_SUBTREE_%s_T%d" % (isle, t)].astype(np.float64)
        I = TZ["I_SUBTREE_%s_T%d" % (isle, t)]
        S = P.copy()
        S[:, 0] = P[:, 0] + (P[:, 2] - zf) * k
        S[:, 2] = zf
        a = raster_area(S, I, (0, 1), 0.2)
        far = float(S[:, 0].max())
        if isle == "SW":
            rsw = (a, far)
        else:
            L.append("  段 %d: 影の面積 南西 %.0f m² / 北西 %.0f m²（差 %.2f%%）・東へ届く先 x %.1f / %.1f（中州の中心 x %.1f から %.1f m・その点の盤面の半径 %.1f m）" % (
                t, rsw[0], a, 100.0 * abs(a - rsw[0]) / rsw[0], rsw[1], far, iso["SW"]["x"], far - iso["SW"]["x"], math.hypot(far, iso["SW"]["y"])))
# ---- ④ 見える大きさ（画素）
L.append("[SUBTREE-PX] 見える大きさ（1600 × 900・水平の画角 88° = 焦点 %.0f px・遮る物は見ていない【導】）: 樹の高さ（台座の上面 → 先）の画素 / 襟の外の径の画素" % FX)
for t in tiers:
    H = float(tinfo["tiers"][str(t)])
    col = tinfo["classes"]["ISL_SW_MARK_T%d" % t]["collar"]
    s = []
    for nm, d in (("入口の橋の根元", 70.0), ("中環", 57.0), ("青の出撃点", 153.0), ("外環 90°", 272.0), ("外環の反対側", 380.0)):
        s.append("%s %.0f m = %.0f / %.1f px" % (nm, d, (H + 1.2) / d * FX, 2 * col["r_out"] / d * FX))
    L.append("  段 %d（H %.0f m）: %s" % (t, H, "・".join(s)))
L.append("  前のレリック（高さ 6 m）= 外環の反対側 380 m で %.1f px（docs/83 §3 の 13.4 px と同じ式）" % (6.0 / 380.0 * FX))
# ---- ⑤ 予算
L.append("[SUBTREE-BUDGET] 段ごとの数（1 中州・南西 = 北西）:")
tot_t = tot_r = 0
for t in tiers:
    c = tinfo["classes"]["SUBTREE_SW_T%d" % t]
    cm = tinfo["classes"]["ISL_SW_MARK_T%d" % t]
    tot_t += 2 * (c["tris"] + cm["tris"])
    tot_r += 2 * c["crystals"]
    L.append("  段 %d: 結晶 %d 本（%s）・三角形 樹 %d + 襟 %d = %d ｜ 面の表の行 %d（2 中州で %d）" % (
        t, c["crystals"], "・".join("%s %d" % kv for kv in c["parts"].items()), c["tris"], cm["tris"], c["tris"] + cm["tris"], c["crystals"], 2 * c["crystals"]))
L.append("  全段（建てる物 = 3 段 × 2 中州）: 三角形 %d・面の表の行 %d（今の表 2,208 行 → %d 行）・類 %d（樹 6 + 襟 6）｜ 1 つの段を出したとき（見える物）= 2 中州で 三角形 %d" % (
    tot_t, tot_r, 2208 + tot_r, 4 * len(tiers), 2 * (tinfo["classes"]["SUBTREE_SW_T2"]["tris"] + tinfo["classes"]["ISL_SW_MARK_T2"]["tris"])))
print("\n".join(L))
open(outp + ".txt", "w", encoding="utf-8").write("\n".join(L) + "\n")
json.dump({"core": {"apex": core_apex, "top": core_top, "side": core_side}, "tiers": {str(k): v for k, v in rows.items()}, "cam": {str(k): {str(p): v for p, v in r.items()} for k, r in cam_rows.items()}},
          open(outp + ".json", "w", encoding="utf-8"), indent=1, default=float)
