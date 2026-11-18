# -*- coding: utf-8 -*-
"""C-4H 段 6: 触れる物（◎ = E2 レリックの台・E11 車止め・E13 閂）を物差し（機体の高さの帯で、見えの面と当たりの面のずれ ±10cm）で測る。読むだけ（原本）。
   道具 = tools/c2n/kit/cc_face_fit.py の depth_maps・load_local（そのまま）+ fit() の写し（前の版 assets3/ruler3.py の fit_ex = 個数 n と帯の上の端を引数にした物）。
   🔴 写しの対照: 既定の引数で cc_face_fit.fit と同じ数を出す（毎回確かめる・外れたら止まる）。
   足した物:
     ① 向き（swap）: 局所の x・y を入れ替えて測る（E13 = 梁が短手の向きに走る = 原本の長手は地面の板の差し渡し）。回すだけ（形は変えない）
     ② 多角形の当たり（E2 = 八角の台・当たり = 頂点の半径 3m・辺 8・高さ 1.2m）: 面ごとに、面の外から内へ見た最初の見えの面 − 当たりの面（+ = 見えが内 = 見えない当たり）。
        資産の向き（z まわり）は 0.5° 刻みで全周を回して最も良い角を選ぶ（6 角の資産を 8 角の当たりへ）。高さ = 一様の倍率 u・床に沈める深さ = 帯が段のどこに来るか
   帯 = ① 今の決まり 床 +0.15〜+1.01m ② 参考 OPERATOR の帯 +0.15〜+1.41m（前の版の [F5] = 決まりではない）
   py -3 -X utf8 ruler6.py <出力 json>"""
import io, json, math, os, sys
import numpy as np
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402
import cc_kit_intake as KI  # noqa: E402

OUTJ = sys.argv[1]
N = FF.N
BAND_A = FF.BAND_HI                       # 1.01
BAND_B = FF.BAND_LO + 1.26                # 1.41（OPERATOR の当たりの箱の高さ 1.26m = 参考）


def fit_ex(tris, ext, slot, cache, ckey, n_force=None, band_hi=None):
    """cc_face_fit.fit の写し（前の版 ruler3.fit_ex と同じ）。n_force = 並べる数を決め打ち・band_hi = 帯の上の端。それ以外の式は同じ"""
    kind, Lb, Tb, Hb, sides = slot
    L0, T0, H0 = ext
    u = Hb / H0
    L_nat, T_nat = L0 * u, T0 * u
    if ckey not in cache:
        cache[ckey] = FF.depth_maps(tris, np.array([-L0 / 2, -T0 / 2, 0.0]), np.array([L0 / 2, T0 / 2, H0]))
    maps = cache[ckey]
    z = (np.arange(N) + 0.5) / N * Hb
    bh = FF.BAND_HI if band_hi is None else band_hi
    band = (z >= FF.BAND_LO) & (z <= bh)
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
        if n_force:
            n, kL = n_force, Lb / (n_force * L_nat)
        if sides == 2:
            kL = Lb / (L_nat * (n - emed["-L"] - emed["+L"]))
    else:
        n, kL = 0, 1.0
    dmin, dmax = maps[1]
    edge = max(0.10 / max(1e-6, L_nat * kL), 0.03)
    xs = (np.arange(N) + 0.5) / N
    keep = (xs >= edge) & (xs <= 1.0 - edge)
    rec = {"-T": dmin[keep][:, band], "+T": 1.0 - dmax[keep][:, band]}
    ok = {k: np.isfinite(v) for k, v in rec.items()}
    miss = {k: 1.0 - float(ok[k].mean()) for k in rec}
    med = {k: float(np.median(rec[k][ok[k]])) for k in rec}
    BIG = 999.0
    out = {"n": n, "kL": kL, "L_nat": L_nat, "T_nat": T_nat, "u": u, "ratio_LH": L0 / H0, "ratio_TH": T0 / H0}
    per_face = {}
    if sides == 2:
        T_vis = Tb / max(1e-6, 1.0 - med["-T"] - med["+T"])
        kT = T_vis / T_nat
        for k in rec:
            per_face[k] = np.where(ok[k], (rec[k] - med[k]) * T_vis * 100.0, BIG).ravel()
        dev = np.concatenate([per_face[k] for k in rec])
        out.update({"kT": kT, "face": "両面 + 端", "miss": 0.5 * (miss["-T"] + miss["+T"])})
        ys = (np.arange(N) + 0.5) / N
        kc = (ys >= 0.08) & (ys <= 0.92)
        for k in erec:
            per_face[k] = np.where(eok[k][kc], (erec[k][kc] - emed[k]) * L_nat * kL * 100.0, BIG).ravel()
        ev = np.concatenate([per_face["-L"], per_face["+L"]])
        out["end_p5"], out["end_p95"] = float(np.percentile(ev, 5)), float(np.percentile(ev, 95))
    else:
        kT = 1.0
        best = None
        for k in rec:
            d = np.where(ok[k], (rec[k] - med[k]) * T_nat * 100.0, BIG).ravel()
            per_face[k] = d
            sc = (max(abs(np.percentile(d, 5)), abs(np.percentile(d, 95))), float(np.abs(d[d < BIG]).mean()), k, d)
            if best is None or sc[:2] < best[:2]:
                best = sc
        dev = best[3]
        out.update({"kT": 1.0, "face": "片面（%s を道の側へ）" % best[2], "face_key": best[2], "miss": miss[best[2]], "end_p5": None, "end_p95": None})
        out["far_out_m"] = max(0.0, T_nat * (1.0 - med[best[2]]) - Tb)
        out["med_touch_frac"] = med[best[2]]
    p5, p50, p95 = (float(np.percentile(dev, q)) for q in (5, 50, 95))
    mean = float(np.abs(dev[dev < BIG]).mean()) if (dev < BIG).any() else float("nan")
    ok_dev = p5 >= -FF.TOL_CM and p95 <= FF.TOL_CM and mean <= FF.MEAN_CM
    if out.get("end_p95") is not None:
        ok_dev = ok_dev and out["end_p5"] >= -FF.TOL_CM and out["end_p95"] <= FF.TOL_CM
    ok_L = FF.KL_LO <= kL <= FF.KL_HI
    ok_T = (1.0 / FF.KT_MAX) <= kT <= FF.KT_MAX
    out.update({"p5": p5, "p50": p50, "p95": p95, "mean": mean, "ok_dev": ok_dev, "ok_L": ok_L, "ok_T": ok_T, "pass": ok_dev and ok_L and ok_T,
                "faces": {k: {"p5": float(np.percentile(v, 5)), "p95": float(np.percentile(v, 95)), "mean": float(np.abs(v[v < BIG]).mean()) if (v < BIG).any() else None,
                              "miss": float((v >= BIG).mean())} for k, v in per_face.items()}, "med": med, "emed": emed})
    return out


def swap_xy(tris, ext):
    """局所の x・y を入れ替える（z まわりに 90° 回すのと同じ・形は変えない）"""
    return [tuple((p[1], -p[0], p[2]) for p in t) for t in tris], (ext[1], ext[0], ext[2])


# ---------------------------------------------------------------- 多角形の当たり（E2）
def poly_fit(tris, ext, R, sides, Hc, u, sink, band_hi, rot_deg, a0_deg=0.0):
    """当たり = 正 sides 角柱（頂点の半径 R・頂点の角 a0 + 360k/sides・床から高さ Hc）。資産 = 一様の倍率 u・z まわり rot_deg・底を床 − sink へ。
       面ごとに（面の局所: t = 面に沿う・n = 外向きの法線・z = 床からの高さ）、面の外から内へ見た最初の見えの面の深さ − 当たりの面 → ずれ cm（+ = 見えが内）。
       面の端の帯（10cm か 3% の広い方）は除く・帯の中で見えの面が無い所 = +999（欠け）"""
    T = np.asarray(tris, np.float64) * u
    T = T[(T[:, :, 2].max(1) - sink >= -0.05) & (T[:, :, 2].min(1) - sink <= band_hi + 0.05)]     # 帯にかかる三角形だけ（速さ・数は同じ）
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    X = T[:, :, 0] * c - T[:, :, 1] * s
    Y = T[:, :, 0] * s + T[:, :, 1] * c
    Z = T[:, :, 2] - sink
    apo = R * math.cos(math.pi / sides)                  # 面までの距離（当たりの面）
    w = 2 * R * math.sin(math.pi / sides)                # 面の幅
    devs, rows = [], []
    for k in range(sides):
        am = math.radians(a0_deg + (k + 0.5) * 360.0 / sides)     # 面の法線の向き（頂点 k と k+1 の間）
        nx, ny = math.cos(am), math.sin(am)
        tx, ty = -ny, nx
        tt = X * tx + Y * ty                     # 面に沿う
        nn = X * nx + Y * ny                     # 外向きの法線の座標（当たりの面 = apo）
        sel = (tt.max(1) >= -w / 2 - 0.05) & (tt.min(1) <= w / 2 + 0.05) & (nn.max(1) >= apo - 3.0)     # この面の窓にかかる三角形だけ
        loc = np.stack([tt[sel], apo + 3.0 - nn[sel], Z[sel]], 2)      # 奥行き = 面の外 3m の平面から内へ
        lo, hi = np.array([-w / 2, 0.0, 0.0]), np.array([w / 2, 6.0, Hc])
        maps = FF.depth_maps(loc, lo, hi)
        dmin, _dmax = maps[1]                     # 軸 1 = 奥行き。格子 = (t, z)
        zz = (np.arange(N) + 0.5) / N * Hc
        band = (zz >= FF.BAND_LO) & (zz <= band_hi)
        xs = (np.arange(N) + 0.5) / N
        edge = max(0.10 / w, 0.03)
        keep = (xs >= edge) & (xs <= 1.0 - edge)
        d = dmin[keep][:, band] * 6.0 - 3.0      # 当たりの面から内への深さ m（+ = 見えが内）
        dv = np.where(np.isfinite(d), d * 100.0, 999.0).ravel()
        devs.append(dv)
        rows.append({"face": k, "p5": float(np.percentile(dv, 5)), "p95": float(np.percentile(dv, 95)), "miss": float((dv >= 999.0).mean())})
    dev = np.concatenate(devs)
    p5, p50, p95 = (float(np.percentile(dev, q)) for q in (5, 50, 95))
    mean = float(np.abs(dev[dev < 999.0]).mean()) if (dev < 999.0).any() else float("nan")
    ok = p5 >= -FF.TOL_CM and p95 <= FF.TOL_CM and mean <= FF.MEAN_CM
    return {"p5": p5, "p50": p50, "p95": p95, "mean": mean, "pass": ok, "faces": rows, "miss": float((dev >= 999.0).mean())}


# ---- 写しの対照（既定の引数で cc_face_fit.fit と一致するか）
RAW = KI.RAW_ROOT
P_E11 = os.path.join(RAW, "bridge", "CC_TB_BUFFER_01.glb")
P_E13 = os.path.join(RAW, "bridge", "CC_TB_BAR_01.glb")
P_E2 = os.path.join(RAW, "isle", "CC_RELIC_PLINTH_01.glb")
ctl_rows = []
for key, path, slot in (("CC_TB_BAR_01", P_E13, ("胸壁", 14.0, 0.8, 1.2, 1)), ("CC_TB_BUFFER_01", P_E11, ("胸壁", 18.0, 0.6, 1.6, 1)),
                        ("CC_RELIC_PLINTH_01", P_E2, ("遮蔽", 6.0, 6.0, 1.2, 2))):
    tris, ext = FF.load_local(path)
    a = FF.fit(tris, ext, slot, {}, key)
    b = fit_ex(tris, ext, slot, {}, key)
    same = all(abs(float(a[k]) - float(b[k])) < 1e-9 for k in ("n", "kL", "kT", "p5", "p50", "p95", "mean")) and a["pass"] == b["pass"]
    ctl_rows.append("%s %s: fit p5 %+.2f p95 %+.2f mean %.2f kL %.3f kT %.3f n %d pass %s ｜ 写し 同じ = %s" % (key, slot[:4], a["p5"], a["p95"], a["mean"], a["kL"], a["kT"], a["n"], a["pass"], same))
print("[RULER6] 写しの対照（既定の引数 = cc_face_fit.fit と同じ数か）:")
for r_ in ctl_rows:
    print("  " + r_)
assert all("同じ = True" in r_ for r_ in ctl_rows), "🔴 写しが cc_face_fit.fit と違う数を出す"
# 多角形の物差しの対照: 解析の八角柱（頂点の半径 3・高さ 1.2）= ずれ 0 / 半径 3.1 = −10cm 近く（面までの距離 × 1/30 の差）
def prism_tris(R, sides, H, a0=0.0):
    out = []
    pts = [(R * math.cos(math.radians(a0 + 360.0 * k / sides)), R * math.sin(math.radians(a0 + 360.0 * k / sides))) for k in range(sides)]
    for k in range(sides):
        (x0, y0), (x1, y1) = pts[k], pts[(k + 1) % sides]
        out += [((x0, y0, 0.0), (x1, y1, 0.0), (x1, y1, H)), ((x0, y0, 0.0), (x1, y1, H), (x0, y0, H))]
        out += [((0.0, 0.0, H), (x0, y0, H), (x1, y1, H)), ((0.0, 0.0, 0.0), (x1, y1, 0.0), (x0, y0, 0.0))]
    return out
c0 = poly_fit(prism_tris(3.0, 8, 1.2), None, 3.0, 8, 1.2, 1.0, 0.0, BAND_A, 0.0)
c1 = poly_fit(prism_tris(3.1, 8, 1.2), None, 3.0, 8, 1.2, 1.0, 0.0, BAND_A, 0.0)
c2 = poly_fit(prism_tris(3.0 * math.cos(math.pi / 8) / math.cos(math.pi / 6), 6, 1.2), None, 3.0, 8, 1.2, 1.0, 0.0, BAND_A, 0.0)
print("[RULER6] 多角形の物差しの対照: 解析の八角柱（R 3.0）p5 / p95 %+.1f / %+.1f cm（0 になること）｜ R 3.1 = %+.1f / %+.1f（解析 −%.1f cm）｜ 6 角柱（面までの距離を八角と同じ）= %+.1f / %+.1f（6 角の角で −）" % (
    c0["p5"], c0["p95"], c1["p5"], c1["p95"], 100 * 0.1 * math.cos(math.pi / 8), c2["p5"], c2["p95"]))
assert abs(c0["p5"]) < 2.0 and abs(c0["p95"]) < 2.0, "🔴 多角形の物差しが解析の八角柱で 0 にならない"

rows = []
cache = {}
print()
print("| 部品 | 置き方 | 帯 | 個数 × 長さの倍率 | 厚みの倍率 | 触れる面 | ずれ cm p5 / p50 / p95 | 平均 cm | 面の欠け | 反対側の出 m | 判定 |")
CASES = [
    ("CC_TB_BUFFER_01", P_E11, False, "E11 車止め（3 個 / 本 = docs/81 の 6 個）", ("胸壁", 18.0, 0.6, 1.6, 1), 3),
    ("CC_TB_BUFFER_01", P_E11, False, "E11 車止め（物差しの選ぶ数）", ("胸壁", 18.0, 0.6, 1.6, 1), None),
    ("CC_TB_BAR_01", P_E13, False, "E13 閂（原本の長手 = 地面の板の差し渡しのまま・4 節）", ("胸壁", 14.0, 0.8, 1.2, 1), 4),
    ("CC_TB_BAR_01", P_E13, True, "E13 閂（梁の向き = 短手を長さへ回す・4 節 = docs/81 の 8 個）", ("胸壁", 14.0, 0.8, 1.2, 1), 4),
    ("CC_TB_BAR_01", P_E13, True, "E13 閂（梁の向き・物差しの選ぶ数）", ("胸壁", 14.0, 0.8, 1.2, 1), None),
]
for key, path, sw, label, slot, nf in CASES:
    tris, ext = FF.load_local(path)
    ck = key
    if sw:
        tris, ext = swap_xy(tris, ext)
        ck = key + "@swap"
    for bn, bh in (("+0.15〜+1.01", BAND_A), ("+0.15〜+1.41", BAND_B)):
        r = fit_ex(tris, ext, slot, cache, ck, n_force=nf, band_hi=bh)
        why = [x for x, f in (("面のずれ", r["ok_dev"]), ("長さの倍率", r["ok_L"]), ("厚みの倍率", r["ok_T"])) if not f]
        rows.append({"key": key, "label": label, "swap": sw, "slot": list(slot), "band": bn, **{k: v for k, v in r.items()}})
        print("| %s | %s | %s | %d × %.3f | %.3f | %s | %+.1f / %+.1f / %+.1f | %.1f | %.1f%% | %s | %s |" % (
            key.replace("CC_TB_", ""), label, bn, r["n"], r["kL"], r["kT"], r["face"], r["p5"], r["p50"], r["p95"], r["mean"], 100 * r["miss"],
            ("%.2f" % r["far_out_m"]) if r.get("far_out_m") is not None else "—", "✅" if r["pass"] else "✗ " + "・".join(why)))
        print("|  | 面ごと（p5 / p95 / 平均 / 欠け）| | | | | %s | | | | |" % "・".join(
            "%s %+.1f / %+.1f / %s / %.0f%%" % (k, v["p5"], v["p95"], ("%.1f" % v["mean"]) if v["mean"] is not None else "—", 100 * v["miss"]) for k, v in r["faces"].items()))

# ---- E2: 八角の台（当たり = 頂点の半径 3・高さ 1.2・床 = 中州の床）
tris, ext = FF.load_local(P_E2)
L0, T0, H0 = ext
prof_full = 0.98                        # 下 60% の幅（shape13 = 0.98〜1.0）
print()
print("[RULER6] E2 八角の台: 当たり = 頂点の半径 3.0m の正八角柱（面までの距離 %.3fm・辺 %.3fm）・高さ 1.2m。資産 = 6 角の段（shape13）。置き方の候補ごとに z まわりの角を 0.5° 刻みで全周回して最も良い角" % (3.0 * math.cos(math.pi / 8), 2 * 3.0 * math.sin(math.pi / 8)))
E2C = []
apo8 = 3.0 * math.cos(math.pi / 8)
for nm, u, sink in (
        ("docs/81 = 全高 2.4m・下 1.2m を沈める（u = 2.4 / 高）", 2.4 / H0, 1.2),
        ("下の塊の差し渡しを当たりの面の間（%.2fm）へ・下の塊の頂を当たりの頂へ" % (2 * apo8), 2 * apo8 / (prof_full * min(L0, T0)), None),
        ("一段目（幅 0.855）の差し渡しを当たりの面の間へ・一段目を帯へ", 2 * apo8 / (0.855 * min(L0, T0)), "step1")):
    if sink is None:
        sink = 0.60 * H0 * u - 1.2          # 下の塊（下 60%）の頂 = 床 + 1.2
    elif sink == "step1":
        sink = 0.60 * H0 * u - 0.15          # 一段目の下の端 = 床 + 0.15
    best = None
    for rd in list(np.arange(0.0, 60.0, 3.0)):                      # 粗く 3° 刻みで全周の 60°（6 角の周期）
        r = poly_fit(tris, ext, 3.0, 8, 1.2, u, sink, BAND_A, float(rd))
        sc = max(abs(r["p5"]), abs(r["p95"]))
        if best is None or sc < best[0]:
            best = (sc, float(rd), r)
    for rd in [best[1] + d for d in (-2.5, -2.0, -1.5, -1.0, -0.5, 0.5, 1.0, 1.5, 2.0, 2.5)]:     # 細かく ±2.5° を 0.5° 刻み
        r = poly_fit(tris, ext, 3.0, 8, 1.2, u, sink, BAND_A, float(rd))
        sc = max(abs(r["p5"]), abs(r["p95"]))
        if sc < best[0]:
            best = (sc, float(rd), r)
    _sc, rd, r = best
    rb = poly_fit(tris, ext, 3.0, 8, 1.2, u, sink, BAND_B, rd)
    E2C.append({"case": nm, "u": u, "sink": sink, "rot": rd, "A": r, "B": rb, "top_above_floor": H0 * u - sink})
    print("  %s ｜ 倍率 ×%.3f（資産の高 %.2fm・差し渡し %.2f × %.2fm）・沈める %.2fm（資産の頂 = 床 %+.2fm）・角 %.1f° ｜ 帯 1.01: p5 %+.1f / p50 %+.1f / p95 %+.1f cm・平均 %.1f・欠け %.1f%% %s ｜ 帯 1.41: p5 %+.1f / p95 %+.1f %s" % (
        nm, u, H0 * u, L0 * u, T0 * u, sink, H0 * u - sink, rd, r["p5"], r["p50"], r["p95"], r["mean"], 100 * r["miss"], "✅" if r["pass"] else "✗",
        rb["p5"], rb["p95"], "✅" if rb["pass"] else "✗"))
    print("     面ごと p5 / p95（帯 1.01）: %s" % " ・ ".join("%d: %+.0f / %+.0f" % (f["face"], f["p5"], f["p95"]) for f in r["faces"]))
json.dump({"rows": rows, "e2": E2C, "controls": ctl_rows}, io.open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1,
          default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
