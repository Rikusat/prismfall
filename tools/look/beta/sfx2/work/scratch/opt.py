# -*- coding: utf-8 -*-
"""座標ごとの貪欲な探し（線は J2.LINES のまま・余裕を広げる向き）。"""
import copy, json, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from h import *

# 形の low_db の狙い（W6 の梯子 = 床 + 0.5〜2）
LOW_AIM = {"shot_defender": (0.4, 1.15), "shot_operator": (0.8, 1.2), "shot_assault": (0.3, 1.2), "shot_support": (0.7, 1.7), "shot_jammer": (0.7, 1.7), "decoy_shot": (0.7, 2.2), "shot_spin_assault": (1.0, 4.0), "shot_spin_support": (0.7, 2.0), "shot_tail_assault": (1.0, 5.0), "shot_tail_support": (1.0, 5.0)}
CORE_MIN = {"shot_operator": 0.305, "shot_defender": 0.30}
SH_MIN = {}   # (名前, 層の番号) → 下限
PURE_MAX = {"shot_defender": 0.285, "shot_operator": 0.285}
WELCH_HI = {"shot_jammer": 13.0, "decoy_shot": 6.8}
LOWT_MAX = {"shot_tail_assault": 210.0}
FLAT_MIN = {"shot_assault": 0.25}
FLAT_MAX = {"shot_support": 0.145}
TAIL_MIN = {"shot_assault": 4.0}

def margins(name, m):
    L = J2.LINES[name]
    M = {}
    lo, hi = LOW_AIM.get(name, (0.7, 6.0))
    M["low"] = (m["low_db"] - L["w1"][0]) / lo            # ≥1 = 狙いの下端
    M["low_hi"] = 1.0 + (L["w1"][0] + hi - m["low_db"])   # 上に出すぎない
    M["sub"] = (m["sub_db"] - L["w1"][1]) / 0.8
    if "w2" in L:
        M["punch"] = (m["punch_db"] - L["w2"][0]) / 0.5
        M["rise"] = (L["w2"][1] - m["rise_ms"]) / 2.0
    M["bands"] = 1.0 + (m["bands20"] - 7)
    M["o125"] = (m["oct125_db"] - L["o125"]) / 2.0
    if "o63" in L:
        M["o63"] = (m["oct63_db"] - L["o63"]) / 2.0
    if "t20" in L:
        M["t20"] = min(m["t20_ms"] - L["t20"][0], L["t20"][1] - m["t20_ms"]) / 20.0
    if "lowt" in L:
        M["lowt"] = (L["lowt"] - m["low_t20_ms"]) / 10.0 + 0.01
    if "rate" in L:
        need = 14.0 if L["rate"] >= 6 else 20.0
        M["depth"] = (m["train_depth_db"] - need) / 3.0
        M["lu"] = (3.0 - m["train_gain_lu"]) / 0.5
    if L.get("w9"):
        M["sweep"] = (0.35 - m["sweep_oct"]) / 0.15
        M["pure"] = (0.40 - m["pure"]) / 0.04
    M["harm"] = (m["harm_db"] + 7.0) / 1.0
    M["small"] = (m["small_drop"] + 3.0) / 0.4
    M["subpct"] = (55.0 - m["sub_pct"]) / 5.0
    M["harsh"] = (45.0 - m["harsh_pct"]) / 5.0
    M["high"] = (15.0 - m["high_pct"]) / 2.0
    return M

def cost(name, m, extra=None):
    M = margins(name, m)
    c = 0.0
    for k, v in M.items():
        if v < 0:
            c += 100.0 + 50.0 * v * v
        elif v < 1.0:
            c += (1.0 - v) ** 2
    if extra:
        c += extra(m)
    return c, M

def getp(c, path):
    o = c
    for p in path[:-1]:
        o = o[p]
    return o[path[-1]]

def setp(c, path, v):
    o = c
    for p in path[:-1]:
        o = o[p]
    o[path[-1]] = v

from xgear_sfx_measure import kweight as _kw
MIN_SH, MIN_CORE = 0.03, 0.15


def shares(cand):
    rng = np.random.default_rng(17)
    es = []
    for L in cand["layers"]:
        y, o = R2.make_layer(L, 0, rng)
        z = _kw(np.concatenate([y, np.zeros(2000)]), FS)
        es.append(float(np.sum(z * z)))
    t = sum(es) + 1e-20
    return [e / t for e in es]


def lift(cand):
    """層が実質 無い（K 重みの力の割合 < 3%・芯 < 15%）なら、その層の gain を割合が届く所まで上げる（調える前の手当て）"""
    for _ in range(4):
        sh = shares(cand)
        ch = False
        for L, x in zip(cand["layers"], sh):
            need = MIN_SH * 1.25 if L.get("role") != "core" else MIN_CORE * 1.25
            if x < need:
                L["gain_db"] = round(L["gain_db"] + min(12.0, 10 * math.log10(need / max(x, 1e-6)) + 0.5), 2)
                ch = True
        if not ch:
            break
    return cand


def evalc(spec, cand, extra=None, vars_=(0,)):
    tot = 0.0
    for i, (L, x) in enumerate(zip(cand["layers"], shares(cand))):
        need = CORE_MIN.get(spec["name"], MIN_CORE) if L.get("role") == "core" else SH_MIN.get((spec["name"], i), MIN_SH)
        if x < need:
            tot += (400.0 if L.get("role") == "core" else 60.0) * ((need - x) / need) ** 2 + (50.0 if L.get("role") == "core" else 5.0)
    ms = []
    ys = []
    for v in vars_:
        y, info = R2.finish(spec, cand, v)
        y = q16(y)
        ys.append(y)
        m = W.measure(J2.norm(y, FS), FS, spec["name"])
        m["harsh_pct"] = J2.band_pct(y, FS, 2000, 5000); m["high_pct"] = J2.band_pct(y, FS, 5000, None)
        f_l = W.lufs_k(y, FS)
        L = J2.LINES[spec["name"]]
        if "rate" in L:
            j = spec.get("jitter") or {"pitch_pct": 4, "vol_db": 1.0}
            _, T = W.train(y, FS, L["rate"], float(j.get("pitch_pct", 4)), float(j.get("vol_db", 1.0)))
            m.update(T); m["train_gain_lu"] = T["train_lufs"] - f_l
        m["file_lufs"] = f_l; m["gain_db"] = info["gain_db"]; m["limit_db"] = info["limit_db"]; m["short"] = info["peak_short_db"]; m["ms"] = 1000 * len(y) / FS
        c, M = cost(spec["name"], m, extra)
        nm = spec["name"]
        if nm in WELCH_HI:
            import xgear_sfx_analyze as _AN
            m["welch_hi"] = 100.0 * _AN.metrics(y, FS)["hi"]
            c += 2.0 * max(0.0, m["welch_hi"] - WELCH_HI[nm]) ** 2
        if nm in PURE_MAX:
            c += 2000.0 * max(0.0, m["pure"] - PURE_MAX[nm]) ** 2
        if nm in LOWT_MAX:
            c += 0.01 * max(0.0, m["low_t20_ms"] - LOWT_MAX[nm]) ** 2
        if nm in FLAT_MIN:
            c += 800.0 * max(0.0, FLAT_MIN[nm] - m["flat"]) ** 2
        if nm in FLAT_MAX:
            c += 800.0 * max(0.0, m["flat"] - FLAT_MAX[nm]) ** 2
        if nm in TAIL_MIN:
            c += 0.3 * max(0.0, TAIL_MIN[nm] - m["tail_pct"]) ** 2
        c += 4.0 * max(0.0, abs(f_l - spec["target_lufs"]) - 0.25) ** 2 + 30.0 * m["short"] + 0.5 * max(0.0, -m["limit_db"] - 2.5) ** 2
        tot += c
        ms.append((m, M))
    if len(ys) == 3:
        w = max(J2.wave_corr(ys[i], ys[j]) for i in range(3) for j in range(i + 1, 3))
        sc = min(J2.spec_corr(ys[i], ys[j], FS) for i in range(3) for j in range(i + 1, 3))
        tot += 3000.0 * max(0.0, w - 0.74) ** 2 + 3000.0 * max(0.0, 0.94 - sc) ** 2
    return tot, ms

def tune(spec, cand, knobs, extra=None, rounds=2, vars_=(0,), log=True):
    """knobs = [(path, [値…]) | (path, step, lo, hi)]"""
    cand = copy.deepcopy(cand)
    best, _ = evalc(spec, cand, extra, vars_)
    t0 = time.time()
    for r in range(rounds):
        moved = False
        for kb in knobs:
            path = kb[0]
            cur = getp(cand, path)
            if len(kb) == 2:
                vals = [v for v in kb[1] if v != cur]
            else:
                step, lo, hi = kb[1], kb[2], kb[3]
                vals = [v for v in (cur - step, cur + step, cur - 2.5 * step, cur + 2.5 * step) if lo <= v <= hi]
            for v in vals:
                setp(cand, path, round(v, 3) if isinstance(v, float) else v)
                c, _ = evalc(spec, cand, extra, vars_)
                if c < best - 1e-6:
                    best, cur, moved = c, getp(cand, path), True
                setp(cand, path, cur)
        if log:
            print("   round %d cost %.3f (%.0f s)" % (r, best, time.time() - t0))
        if not moved:
            break
    return cand, best

def show(spec, cand, vars_=(0,)):
    c, ms = evalc(spec, cand, None, vars_)
    for (m, M) in ms:
        weak = sorted(M.items(), key=lambda kv: kv[1])[:6]
        print("   cost %.2f lufs %.1f gain %.1f | low %.1f sub %.1f punch %.1f rise %.1f t20 %.0f lowt %.0f pure %.2f sw %.2f harm %.1f small %.1f sub%% %.0f bright %.1f b20 %d | 弱い: %s" % (
            c, m["file_lufs"], m["gain_db"], m["low_db"], m["sub_db"], m.get("punch_db", 0), m.get("rise_ms", 0), m["t20_ms"], m["low_t20_ms"], m["pure"], m["sweep_oct"], m["harm_db"], m["small_drop"], m["sub_pct"], m["bright_pct"], m["bands20"],
            " ".join("%s %.1f" % kv for kv in weak)))
    return c
