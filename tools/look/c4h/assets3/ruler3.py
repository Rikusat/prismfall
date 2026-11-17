# -*- coding: utf-8 -*-
"""C-4H 段 4: 触れる物（◎ = E4 軸の塔・E11 車止め・E13 閂）を物差し（機体の高さの帯で、見えの面と当たりの面のずれ ±10cm）で測る。読むだけ（原本）。
   道具 = tools/c2n/kit/cc_face_fit.py の depth_maps・load_local（そのまま）+ fit() の写し（個数 n と帯の上の端を引数にした物）。
   🔴 写しの対照: 既定の引数（n = fit の選び方・帯 = 床 +0.15〜+1.01m）で cc_face_fit.fit と同じ数を出す（毎回確かめる）。
   帯 = ① 今の決まり 床 +0.15〜+1.01m（いちばん背の高い機体 = ASSAULT 0.86m）② 🔴 OPERATOR の当たりの箱の高さ 1.26m（op_eye_out.txt）→ 床 +0.15〜+1.41m
       cc_face_fit.py の頭書き「これより背の高い機体（> 0.86m）が来たら名指しして測り直す」に従う。
   置き場（設計の当たりの箱 = bridge_probe.txt）: 塔 5 × 5 × 26（2 段 = 13・3 段 = 8.67）/ 車止め 18 × 0.6 × 1.6（葉の採取台の先）/ 閂 14 × 0.8 × 1.2（台の軸の脇）
   触れる面 = 当たりの箱の縦の面のうち、外 1.2〜2.4m に走れる面がある面（設計の走れる面の格子 1m = bridge_probe の walk_raster）。葉の上（車止め）は格子の外 = 設計から（採取台の側の 1 面）。
   py -3 -X utf8 ruler3.py <bridge_probe.json> <出力 json>"""
import io, json, math, os, sys
import numpy as np
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402
import cc_kit_intake as KI  # noqa: E402

PROBE, OUTJ = sys.argv[1], sys.argv[2]
pr = json.load(io.open(PROBE, encoding="utf-8"))
N = FF.N
BAND_A = FF.BAND_HI                       # 1.01
BAND_B = FF.BAND_LO + 1.26                # 1.41（OPERATOR の当たりの箱の高さ 1.26m）


def fit_ex(tris, ext, slot, cache, ckey, n_force=None, band_hi=None):
    """cc_face_fit.fit の写し（n_force = 並べる数を決め打ち・band_hi = 帯の上の端）。それ以外の式は同じ"""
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
            d = np.where(ok[k], (rec[k] - med[k]) * T_vis * 100.0, BIG).ravel()
            per_face[k] = d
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
        out.update({"kT": 1.0, "face": "片面（%s を道の側へ）" % best[2], "miss": miss[best[2]], "end_p5": None, "end_p95": None})
        out["far_out_m"] = max(0.0, T_nat * (1.0 - med[best[2]]) - Tb)
    p5, p50, p95 = (float(np.percentile(dev, q)) for q in (5, 50, 95))
    mean = float(np.abs(dev[dev < BIG]).mean())
    ok_dev = p5 >= -FF.TOL_CM and p95 <= FF.TOL_CM and mean <= FF.MEAN_CM
    if out.get("end_p95") is not None:
        ok_dev = ok_dev and out["end_p5"] >= -FF.TOL_CM and out["end_p95"] <= FF.TOL_CM
    ok_L = FF.KL_LO <= kL <= FF.KL_HI
    ok_T = (1.0 / FF.KT_MAX) <= kT <= FF.KT_MAX
    out.update({"p5": p5, "p50": p50, "p95": p95, "mean": mean, "ok_dev": ok_dev, "ok_L": ok_L, "ok_T": ok_T, "pass": ok_dev and ok_L and ok_T,
                "faces": {k: {"p5": float(np.percentile(v, 5)), "p95": float(np.percentile(v, 95)), "mean": float(np.abs(v[v < BIG]).mean()) if (v < BIG).any() else None,
                              "miss": float((v >= BIG).mean())} for k, v in per_face.items()}, "med": med, "emed": emed})
    return out


# ---- 写しの対照（既定の引数で cc_face_fit.fit と一致するか）
reg = {r["key"]: r for r in KI.registry()}
cache_a, cache_b = {}, {}
ctl_rows = []
for key, slot in (("CC_TB_BAR_01", ("胸壁", 14.0, 0.8, 1.2, 1)), ("CC_TB_TOWER_01", ("遮蔽", 5.0, 5.0, 13.0, 2)), ("CC_TB_BUFFER_01", ("胸壁", 18.0, 0.6, 1.6, 1))):
    tris, ext = FF.load_local(reg[key]["path"])
    a = FF.fit(tris, ext, slot, cache_a, key)
    b = fit_ex(tris, ext, slot, cache_b, key)
    same = all(abs(float(a[k]) - float(b[k])) < 1e-9 for k in ("n", "kL", "kT", "p5", "p50", "p95", "mean")) and a["pass"] == b["pass"]
    ctl_rows.append("%s %s: fit p5 %+.2f p95 %+.2f mean %.2f kL %.3f kT %.3f n %d pass %s ｜ 写し 同じ = %s" % (key, slot[:4], a["p5"], a["p95"], a["mean"], a["kL"], a["kT"], a["n"], a["pass"], same))
print("[RULER3] 写しの対照（既定の引数 = cc_face_fit.fit と同じ数か）:")
for r_ in ctl_rows:
    print("  " + r_)
assert all("同じ = True" in r_ for r_ in ctl_rows), "🔴 写しが cc_face_fit.fit と違う数を出す"

# ---- 触れる面（設計の走れる面の格子）
cnt = np.load(os.path.join(os.path.dirname(PROBE), "walk_raster_cnt.npy"))
ri = pr["info"]["raster"]


def walk(x, y):
    i, j = int((x - ri["x0"]) / ri["res"]), int((y - ri["y0"]) / ri["res"])
    return 0 <= i < ri["nx"] and 0 <= j < ri["ny"] and cnt[j, i] > 0


def touch(cx, cy, L, T, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    out = {}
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
        out[name] = hits / n
    return out


print()
print("[RULER3] 触れる面（当たりの箱の外 1.2〜2.4m に走れる面がある割合・> 30% = 触れる。L = 箱の L の向き〔盤面の向き yaw〕・T = その左）:")
tw = [b for b in pr["boxes"] if b["base"].startswith("tb_tower_") and not b["base"].startswith("tb_tower_foot")]
for b in tw:
    t = touch(b["x"], b["y"], b["L"], b["T"], b["yaw"])
    print("  塔 %-16s (%.1f, %.1f) yaw %.0f: %s" % (b["name"], b["x"], b["y"], b["yaw"], "・".join("%s %.0f%%" % (k, 100 * v) for k, v in t.items())))
bars = [o for o in pr["obox"] if o["cls"].endswith("_BAR")]
for o in bars:
    yaw = math.degrees(math.atan2(o["u"][1], o["u"][0]))
    t = touch(o["c"][0], o["c"][1], 2 * o["h"][0], 2 * o["h"][1], yaw)
    print("  閂 %-16s (%.1f, %.1f) u の向き %.0f°: 厚み 0.8 の両面（±u = L の面）= %s ｜ 長い面（±v）は走れる面の格子の上 = 端の外" % (o["cls"], o["c"][0], o["c"][1], yaw, "・".join("%s %.0f%%" % (k, 100 * v) for k, v in t.items())))

# ---- 物差し
rows = []
cache = {}
CASES = [
    ("CC_TB_TOWER_01", "E4 軸の塔（2 段 = docs/81 の 8 個）", ("遮蔽", 5.0, 5.0, 26.0 / 2, 2), 1),
    ("CC_TB_TOWER_01", "E4 軸の塔（3 段 = 12 個）", ("遮蔽", 5.0, 5.0, 26.0 / 3, 2), 1),
    ("CC_TB_BUFFER_01", "E11 車止め（3 個 / 本 = docs/81 の 6 個）", ("胸壁", 18.0, 0.6, 1.6, 1), 3),
    ("CC_TB_BUFFER_01", "E11 車止め（物差しの選ぶ数）", ("胸壁", 18.0, 0.6, 1.6, 1), None),
    ("CC_TB_BAR_01", "E13 閂（4 節 / 本 = docs/81 の 8 個）", ("胸壁", 14.0, 0.8, 1.2, 1), 4),
    ("CC_TB_BAR_01", "E13 閂（物差しの選ぶ数）", ("胸壁", 14.0, 0.8, 1.2, 1), None),
]
print()
print("| 部品 | 置き場 | 帯 | 個数 × 長さの倍率 | 厚みの倍率 | 触れる面 | ずれ cm p5 / p50 / p95 | 平均 cm | 端のずれ cm p5 / p95 | 面の欠け | 反対側の出 m | 判定 |")
for key, label, slot, nf in CASES:
    tris, ext = FF.load_local(reg[key]["path"])
    for bn, bh in (("+0.15〜+1.01", BAND_A), ("+0.15〜+1.41", BAND_B)):
        r = fit_ex(tris, ext, slot, cache, key, n_force=nf, band_hi=bh)
        why = [x for x, f in (("面のずれ", r["ok_dev"]), ("長さの倍率", r["ok_L"]), ("厚みの倍率", r["ok_T"])) if not f]
        rows.append({"key": key, "label": label, "slot": list(slot), "band": bn, **{k: v for k, v in r.items()}})
        print("| %s | %s | %s × %.2f × %.2f × %.2f | %s | %d × %.3f | %.3f | %s | %+.1f / %+.1f / %+.1f | %.1f | %s | %.1f%% | %s | %s |" % (
            key.replace("CC_TB_", ""), label, slot[0], slot[1], slot[2], slot[3], bn, r["n"], r["kL"], r["kT"], r["face"], r["p5"], r["p50"], r["p95"], r["mean"],
            "—" if r["end_p95"] is None else "%+.1f / %+.1f" % (r["end_p5"], r["end_p95"]), 100 * r["miss"], ("%.2f" % r["far_out_m"]) if r.get("far_out_m") is not None else "—",
            "✅" if r["pass"] else "✗ " + "・".join(why)))
        if slot[4] == 2:
            print("|  | 面ごと（p5 / p95 / 平均 / 欠け）| | | | | %s | | | | | |" % "・".join("%s %+.1f / %+.1f / %s / %.0f%%" % (k, v["p5"], v["p95"], ("%.1f" % v["mean"]) if v["mean"] is not None else "—", 100 * v["miss"]) for k, v in r["faces"].items()))
json.dump(rows, io.open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
