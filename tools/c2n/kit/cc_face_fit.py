# -*- coding: utf-8 -*-
"""機体が触れる部品の受け入れの物差し（Ric 裁定 2026-11-12・docs/78 §5b）:

  🔴 「機体の高さの帯で、見えの面と当たりの面のずれが ±10cm の内」

  帯（固定）  = 床 +0.15m 〜 +1.01m。
               下 = 船底と床のすき間 XGearCCTuning::HoverM 0.15m / 上 = 0.15 + いちばん背の高い機体の当たりの箱の高さ 0.86m（ASSAULT_01・実測 [CC-GEAR]）。
               前の DEFENDER_01（🔴 C-4H 段 8 で JAMMER_01 へ改名）は 0.76m（上面 +0.91m）= 帯の内。🔴 これより背の高い機体（> 0.86m）が来たら名指しして測り直す
               （C-4H 段 8〜9 = OPERATOR 1.26m・新しい DEFENDER・SUPPORT が来た = 名指し済み = 台帳 C-346・帯は変えていない）。
  触れる面    = 当たりの箱の縦の面のうち、その外 1.2〜2.4m に走れる面がある面（設計の走れる面の格子 1m から決める = 手で選ばない）。
               遮蔽 = 長い 2 面 + 端（機体が回り込む）/ 胸壁・腰壁 = 道の側の長い 1 面だけ（反対側は空洞か盤面の外）。
  面のずれ    = 帯の中で、見えの最初の面（面の外から平行に見た奥行き）− 当たりの面。+ = 見えが当たりより内（見えない当たり）/ − = 見えが外（はみ出し）。
  合格        = ずれの p5 ≥ −10cm かつ p95 ≤ +10cm（触れる面ごと・遮蔽は端の面も）・平均 |ずれ| ≤ 5cm・
               面の欠け（帯の中で見えの面が無い所 = 穴）は「+ の外れ」として数える（部品の端から 10cm か長さの 3% の広い方は除く = 並べるとき重ねる帯・角の丸み）・
               引き伸ばし: 長さ（1 個あたり）0.80〜1.25 / 厚み（両面が触れる部品だけ）÷1.35〜×1.35。高さは一様の倍率で当たりの高さに合わせる（引き伸ばさない）。
  置き方      = ① 高さを当たりの箱（見える高さ）に合わせる一様の倍率 ② 長さは n 個並べる（端は「面の欠け」の幅だけ重ねる）
               ③ 両面が触れる部品（遮蔽）= 厚みを「帯の面の中央値」が当たりの両面に来るように決める
                  片面だけ触れる部品（胸壁・腰壁）= 厚みは一様のまま、道の側の面の中央値を当たりの道の側の面に置く（反対側は触れない）
  原本は読むだけ（メッシュは触らない・Transform だけ = docs/13）。

  対照（毎回出す）: 解析の箱 = ずれ 0.0cm / 上の長い 1 辺を 45° にそいだ箱 = 帯の上の端で +（解析値と照らす）。

  py -3 -X utf8 tools/c2n/kit/cc_face_fit.py [--keys CC_COVER_BOX_10A,...] [--json out.json]
     既定 = assets/ai_models/core_conquest/cover/ の全部の glb
"""
import argparse
import contextlib
import io
import json
import math
import os
import sys

import numpy as np

KIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(KIT)))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

import cc_kit_intake as KI  # noqa: E402

BAND_LO = 0.15            # XGearCCTuning::HoverM
HULL_H_MAX = 0.86         # ASSAULT_01 の当たりの箱の高さ（[CC-GEAR] 船体 長 3.20 × 幅 2.04 × 高 0.86 m）
BAND_HI = BAND_LO + HULL_H_MAX
TOL_CM, MEAN_CM = 10.0, 5.0
KL_LO, KL_HI, KT_MAX = 0.80, 1.25, 1.35
N = 160


# ---------------------------------------------------------------- 奥行き（6 方向）
def depth_maps(tris, lo, hi):
    T = (np.asarray(tris, dtype=np.float64) - lo) / (hi - lo)
    maps = []
    for k in range(3):
        a, b = [q for q in range(3) if q != k]
        dmin = np.full((N, N), np.inf)
        dmax = np.full((N, N), -np.inf)
        U, V, D = T[:, :, a] * N - 0.5, T[:, :, b] * N - 0.5, T[:, :, k]
        for i in range(T.shape[0]):
            u, v, d = U[i], V[i], D[i]
            u0, u1 = int(max(0, np.floor(u.min()))), int(min(N - 1, np.ceil(u.max())))
            v0, v1 = int(max(0, np.floor(v.min()))), int(min(N - 1, np.ceil(v.max())))
            if u1 < u0 or v1 < v0:
                continue
            den = (v[1] - v[2]) * (u[0] - u[2]) + (u[2] - u[1]) * (v[0] - v[2])
            if abs(den) < 1e-12:
                continue
            gu, gv = np.meshgrid(np.arange(u0, u1 + 1), np.arange(v0, v1 + 1), indexing="ij")
            l1 = ((v[1] - v[2]) * (gu - u[2]) + (u[2] - u[1]) * (gv - v[2])) / den
            l2 = ((v[2] - v[0]) * (gu - u[2]) + (u[0] - u[2]) * (gv - v[2])) / den
            l3 = 1.0 - l1 - l2
            m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
            if not m.any():
                continue
            dd = l1 * d[0] + l2 * d[1] + l3 * d[2]
            s0 = dmin[u0:u1 + 1, v0:v1 + 1]
            s1 = dmax[u0:u1 + 1, v0:v1 + 1]
            s0[m] = np.minimum(s0[m], dd[m])
            s1[m] = np.maximum(s1[m], dd[m])
        maps.append((dmin, dmax))
    return maps


def load_local(path):
    """原本の glb → 局所の三角形（x = 長手・y = 短手・z = 上・底の中心が原点）と 3 辺（長・短・高）"""
    P, T = KI.geometry(*KI.read_glb(path)[:2])
    xs, ys, zs = [p[0] for p in P], [p[1] for p in P], [p[2] for p in P]
    ex, ey, ez = max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)
    cx, cz, y0 = (max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2, min(ys)
    long_x = ex >= ez

    def loc(p):
        u, v = (p[0] - cx, p[2] - cz) if long_x else (p[2] - cz, p[0] - cx)
        return (u, v, p[1] - y0)
    return [(loc(P[a]), loc(P[b]), loc(P[c])) for a, b, c in T], ((ex, ez, ey) if long_x else (ez, ex, ey))


def box_tris(L, T, H, chamfer=False):
    y0, y1 = -T / 2, T / 2
    sec = [(y0, 0), (y1, 0), (y1, H / 2), (0.0, H), (y0, H)] if chamfer else [(y0, 0), (y1, 0), (y1, H), (y0, H)]
    out = []
    for i in range(len(sec)):
        a, b = sec[i], sec[(i + 1) % len(sec)]
        p0, p1, p2, p3 = (-L / 2, a[0], a[1]), (L / 2, a[0], a[1]), (L / 2, b[0], b[1]), (-L / 2, b[0], b[1])
        out += [(p0, p1, p2), (p0, p2, p3)]
    for x in (-L / 2, L / 2):
        for i in range(1, len(sec) - 1):
            out.append(((x, sec[0][0], sec[0][1]), (x, sec[i][0], sec[i][1]), (x, sec[i + 1][0], sec[i + 1][1])))
    return out


# ---------------------------------------------------------------- 置き場（設計から）
def slots_from_design():
    """設計の当たりの箱と走れる面の格子から、置き場の種類（寸法・触れる面・個数）を作る"""
    import export_ue as EU
    import cc_proc as CP
    with contextlib.redirect_stdout(io.StringIO()):
        B = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    R = B.raster(res=1.0)

    def walk(x, y):
        i, j = int((x - R["x0"]) / R["res"]), int((y - R["y0"]) / R["res"])
        return 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["cnt"][j, i] > 0

    def touch(cx, cy, L, T, yaw):
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        out = []
        for name, (du, dv) in (("+T", (0, 1)), ("-T", (0, -1)), ("+L", (1, 0)), ("-L", (-1, 0))):
            hits = n = 0
            span = L if du == 0 else T
            for k in range(9):
                t = (k + 0.5) / 9 - 0.5
                for off in (1.2, 1.8, 2.4):
                    u = t * span if du == 0 else du * (L / 2 + off)
                    v = dv * (T / 2 + off) if du == 0 else t * span
                    n += 1
                    hits += walk(cx + u * c - v * s, cy + u * s + v * c)
            if hits / n > 0.3:
                out.append(name)
        return out
    kinds = {}

    def add(kind, L, T, H, faces):
        long_n = sum(1 for f in faces if f.endswith("T"))
        key = (kind, round(L, 2), round(T, 2), round(H, 2), 2 if long_n >= 2 else 1)
        kinds[key] = kinds.get(key, 0) + 1
    for s in B.solids:
        if len(s.get("pts", ())) != 4 or not (s["name"].startswith("parapet") or "cov" in s["name"]):
            continue
        p = s["pts"]
        ex, ey = (p[1][0] - p[0][0], p[1][1] - p[0][1]), (p[3][0] - p[0][0], p[3][1] - p[0][1])
        L, T = math.hypot(*ex), math.hypot(*ey)
        cx, cy = sum(q[0] for q in p) / 4, sum(q[1] for q in p) / 4
        add("胸壁" if s["name"].startswith("parapet") else "遮蔽", L, T, s["z1"] - s["z0"], touch(cx, cy, L, T, math.degrees(math.atan2(ex[1], ex[0]))))
    js = json.load(io.open(os.path.join(REPO, "data", "cc_halo_b.build.json"), encoding="utf-8"))
    lens = []
    for f in js.get("fence_waist", []):
        kinds[("腰壁", 0.0, round(f["thick"], 2), CP.FENCE_H, 1)] = kinds.get(("腰壁", 0.0, round(f["thick"], 2), CP.FENCE_H, 1), 0) + 1
        lens.append(f["len"])
    return kinds, lens


# ---------------------------------------------------------------- 数
def fit(tris, ext, slot, cache, ckey):
    """🔴 cache の鍵は資産の名前（ckey）。id(tris) を鍵にしない = 解放された配列の id が再利用され、別の資産の奥行きを読む（L-B 段 1 で実際に踏んだ）"""
    kind, Lb, Tb, Hb, sides = slot
    L0, T0, H0 = ext
    u = Hb / H0
    L_nat, T_nat = L0 * u, T0 * u
    if ckey not in cache:
        cache[ckey] = depth_maps(tris, np.array([-L0 / 2, -T0 / 2, 0.0]), np.array([L0 / 2, T0 / 2, H0]))
    maps = cache[ckey]
    z = (np.arange(N) + 0.5) / N * Hb
    band = (z >= BAND_LO) & (z <= BAND_HI)
    # 端の面（軸 0・格子 = 厚み × 高さ）: 外接の端からのくぼみ（長さの割合）
    emin, emax = maps[0]
    erec = {"-L": emin[:, band], "+L": 1.0 - emax[:, band]}
    eok = {k: np.isfinite(v) for k, v in erec.items()}
    emed = {k: (float(np.median(erec[k][eok[k]])) if eok[k].any() else 0.0) for k in erec}
    if Lb > 0:
        n = max(1, int(round(Lb / L_nat)))
        kL = Lb / (n * L_nat)
        for n2 in (n - 1, n + 1):
            if n2 >= 1 and abs(math.log(Lb / (n2 * L_nat))) < abs(math.log(kL)):
                n, kL = n2, Lb / (n2 * L_nat)
        if sides == 2:              # 遮蔽 = 端も触れる → 並びの両端の「面の中央値」を当たりの端へ（長さの倍率に含める）
            kL = Lb / (L_nat * (n - emed["-L"] - emed["+L"]))
    else:
        n, kL = 0, 1.0              # 腰壁 = 長さは区画ごと（端を重ねて並べる = 引き伸ばさない）
    dmin, dmax = maps[1]
    # 部品の端の帯（10cm か長さの 3% の広い方）は除く = 並べるとき重ねる・角の丸み
    edge = max(0.10 / max(1e-6, L_nat * kL), 0.03)
    xs = (np.arange(N) + 0.5) / N
    keep = (xs >= edge) & (xs <= 1.0 - edge)
    rec = {"-T": dmin[keep][:, band], "+T": 1.0 - dmax[keep][:, band]}           # 厚みの割合（外接の面からのくぼみ）
    ok = {k: np.isfinite(v) for k, v in rec.items()}
    miss = {k: 1.0 - float(ok[k].mean()) for k in rec}
    med = {k: float(np.median(rec[k][ok[k]])) for k in rec}
    BIG = 999.0                     # 面の欠け = + の外れ（cm）
    out = {"n": n, "kL": kL, "L_nat": L_nat, "T_nat": T_nat, "ratio_LH": L0 / H0, "ratio_TH": T0 / H0, "med_recess_frac": 0.5 * (med["-T"] + med["+T"])}
    if sides == 2:
        T_vis = Tb / max(1e-6, 1.0 - med["-T"] - med["+T"])
        kT = T_vis / T_nat
        dev = np.concatenate([np.where(ok[k], (rec[k] - med[k]) * T_vis * 100.0, BIG).ravel() for k in rec])
        out.update({"kT": kT, "face": "両面 + 端", "miss": 0.5 * (miss["-T"] + miss["+T"])})
        # 端の面: 中央値を当たりの端へ置いた後のずれ（厚みの方向の両端 8% = 角は除く）
        ys = (np.arange(N) + 0.5) / N
        kc = (ys >= 0.08) & (ys <= 0.92)
        ev = np.concatenate([np.where(eok[k][kc], (erec[k][kc] - emed[k]) * L_nat * kL * 100.0, BIG).ravel() for k in erec])
        out["end_p5"], out["end_p95"] = float(np.percentile(ev, 5)), float(np.percentile(ev, 95))
        far = 0.0
    else:
        kT = 1.0
        best = None
        for k in rec:                # 道の側に向ける面 = 良い方（もう一方の数も残す）
            d = np.where(ok[k], (rec[k] - med[k]) * T_nat * 100.0, BIG).ravel()
            sc = (max(abs(np.percentile(d, 5)), abs(np.percentile(d, 95))), float(np.abs(d[d < BIG]).mean()), k, d)
            if best is None or sc[:2] < best[:2]:
                best = sc
        dev = best[3]
        out.update({"kT": 1.0, "face": "片面（%s を道の側へ）" % best[2], "miss": miss[best[2]], "end_p5": None, "end_p95": None})
        # 道の側の面の中央値を当たりの面へ置いたとき、反対側が当たりの箱からどれだけ出るか（触れない側・参考）
        far = max(0.0, T_nat * (1.0 - med[best[2]]) - Tb)
    p5, p50, p95 = (float(np.percentile(dev, q)) for q in (5, 50, 95))
    mean = float(np.abs(dev[dev < BIG]).mean())
    ok_dev = p5 >= -TOL_CM and p95 <= TOL_CM and mean <= MEAN_CM
    if out.get("end_p95") is not None:
        ok_dev = ok_dev and out["end_p5"] >= -TOL_CM and out["end_p95"] <= TOL_CM
    ok_L = KL_LO <= kL <= KL_HI
    ok_T = (1.0 / KT_MAX) <= kT <= KT_MAX
    out.update({"p5": p5, "p50": p50, "p95": p95, "mean": mean, "ok_dev": ok_dev, "ok_L": ok_L, "ok_T": ok_T, "pass": ok_dev and ok_L and ok_T, "far_out_m": far})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keys", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    kinds, wlens = slots_from_design()
    print("[FACEFIT] 帯 = 床 +%.2f〜+%.2fm（浮遊 %.2f + 機体の当たりの箱の高さの最大 %.2f）｜ 合格 = ずれ p5 ≥ −%.0fcm・p95 ≤ +%.0fcm・平均 ≤ %.0fcm・長さ %.2f〜%.2f・厚み ≤ ×%.2f" % (
        BAND_LO, BAND_HI, BAND_LO, HULL_H_MAX, TOL_CM, TOL_CM, MEAN_CM, KL_LO, KL_HI, KT_MAX))
    print("[FACEFIT] 置き場（設計の当たりの箱 + 走れる面の格子から）:")
    slots = []
    for (kind, L, T, H, sides), cnt in sorted(kinds.items(), key=lambda kv: (kv[0][0], -kv[1])):
        Hv = H if kind != "腰壁" else H
        slots.append((kind, L, T, Hv, sides))
        print("   %s ｜ 長 %s × 厚 %.2f × 高 %.2f m ｜ 触れる長い面 %d ｜ %d 個%s" % (
            kind, ("%.2f" % L) if L > 0 else "区画ごと（%.1f〜%.1fm・中央 %.1fm・計 %.0fm）" % (min(wlens), max(wlens), sorted(wlens)[len(wlens) // 2], sum(wlens)), T, Hv, sides, cnt,
            "" if kind != "腰壁" else "（見える高さ = 床 +1.2m）"))
    cache = {}
    # 対照
    ctl = fit(box_tris(10, 2, 1.8), (10, 2, 1.8), ("遮蔽", 10.0, 2.0, 1.8, 2), cache, "_ctl_box")
    ch = box_tris(10, 2, 1.8, chamfer=True)
    ctl2 = fit(ch, (10, 2, 1.8), ("胸壁", 10.0, 2.0, 1.8, 1), cache, "_ctl_chamfer")
    # そいだ箱の解析値: そぎは高さ 0.9〜1.8 で面が内へ（z − 0.9）× (1.0 / 0.9)。帯 0.15〜1.01 の上の 0.11m だけ掛かる → 最大 +12.2cm・帯の 12.8% に掛かる
    print("[FACEFIT] 対照: 解析の箱 = ずれ p5 / p95 %.1f / %.1f cm・平均 %.1f（0 になること）｜ そいだ箱 = 良い方の面 p95 %.1f cm（そいでいない面 = 0）・そいだ面は帯の上 0.11m で最大 +12.2cm（解析値）" % (
        ctl["p5"], ctl["p95"], ctl["mean"], ctl2["p95"]))
    d_ = 1.0 - cache["_ctl_chamfer"][1][1][:, ((np.arange(N) + 0.5) / N * 1.8 >= BAND_LO) & ((np.arange(N) + 0.5) / N * 1.8 <= BAND_HI)]
    print("[FACEFIT] 対照（そいだ面を直に）: 最大 %+.1f cm・ずれのある割合 %.1f%%（解析値 +12.2cm・12.8%%）" % (float(np.nanmax(d_)) * 200.0, 100.0 * float((d_ > 1e-4).mean())))
    reg = {r["key"]: r for r in KI.registry()}
    keys = [k.strip() for k in a.keys.split(",") if k.strip()] or [r["key"] for r in KI.registry() if r["group"] == "cover"]
    res = {}
    print("| 鍵 | 原本の 長 ÷ 高 / 厚 ÷ 高 | 置き場 | 個数 × 長さの倍率 | 厚みの倍率 | 触れる面 | ずれ cm p5 / p50 / p95 | 平均 cm | 端のずれ cm p5 / p95 | 面の欠け | 反対側の出 m | 判定 |")
    for key in keys:
        tris, ext = load_local(reg[key]["path"])
        for slot in slots:
            r = fit(tris, ext, slot, cache, key)
            res["%s@%s_%s_%s" % (key, slot[0], slot[1], slot[2])] = r
            why = [x for x, f in (("面のずれ", r["ok_dev"]), ("長さの倍率", r["ok_L"]), ("厚みの倍率", r["ok_T"])) if not f]
            print("| %s | %.2f / %.2f | %s %s × %.1f × %.1f | %s × %.2f | %.2f | %s | %+.1f / %+.1f / %+.1f | %.1f | %s | %.1f%% | %.2f | %s |" % (
                key, r["ratio_LH"], r["ratio_TH"], slot[0], ("%.2f" % slot[1]) if slot[1] > 0 else "区画", slot[2], slot[3], ("%d" % r["n"]) if r["n"] else "並べる", r["kL"], r["kT"],
                r["face"], r["p5"], r["p50"], r["p95"], r["mean"], "—" if r["end_p95"] is None else "%+.1f / %+.1f" % (r["end_p5"], r["end_p95"]), 100 * r["miss"], r["far_out_m"],
                "✅" if r["pass"] else "✗ " + "・".join(why)))
    if a.json:
        json.dump(res, io.open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
