# -*- coding: utf-8 -*-
"""音の第 2 段の W11・W12（tools/look/beta/sfx2/CRITERIA2.md）= 試合 1 本の出来事の列（[CC-SOUND-EV]）を、第 1 段の音と第 2 段の音で混ぜ直して比べる。
   同じ出来事の列で比べる（bot の動きはランごとに違う = 別の試合どうしでは比べられない・天井は試合ごとに 74〜85% と動く）。

  py -3 -X utf8 tools/audio/xgear_sfx_remix2.py <UE のログ> [--md out.md] [--json out.json] [--no-new-events]
  読み:
    K 重みの比（旧）  = 大事な音の 0.5 秒の窓で「その音 ÷ ほか全部」≥ +3 dB の割合（第 1 段の C7 ② と同じ測り）
    K 重みの比（新）  = Ric の判定 ①（2026-11-28）= 窓に**別の名前の大事な音**が重なっている時は数えない
    低音の比         = 同じ窓（新の読み）で、300 Hz より下だけの「その音 ÷ ほか全部」≥ 0 dB の割合（K 重みは低音を軽く数える = 足した低音の埋もれを別に見る）
    低音の溜まり（W12）= いつもの音（大事でない音 + 環境）だけの混ぜの、300 Hz より下の 3 秒の RMS の最大（ファイル × 音量 0.8 の段）↔ impact 1 発の low_db × 0.8 − 3 dB
  第 2 段の音 = assets/audio/cc/new2/<名前>.wav（無い音は第 1 段の new/ へ落ちる = UE の口 2 と同じ）。版（_b・_c）は出来事ごとに種つきで選ぶ。
  第 2 段だけの出来事（列に無い）= 列から作って足す（--no-new-events で足さない）:
    連射の始め（アサルト・サポート: 前の自機の弾から 0.6 秒以上）/ 連射の終わり（3 発以上の後・最後の弾 + 1.6 ÷ 速さ）/
    面に当たった（自機の弾のうち、0.25 秒の内に「当てた」が無い発 = 外れた弾・弾 + 0.15 秒・距離 10〜60 m を種つきで = 近 12 m・遠 70 m の掛け）
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight  # noqa: E402
import xgear_sfx_weight as W  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

IMPORTANT = set(json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["important"])
EV = re.compile(r"\[CC-SOUND-EV\] t=([0-9.]+) (\w+) 音量=([0-9.]+) 距離の掛け=([0-9.]+) ピッチ=([0-9.]+) 距離=(-?[0-9.]+) 始め=([0-9.]+) 声=(\d+) 新")
REC0 = re.compile(r"\[CC-SOUND-REC\] 録り始め t=([0-9.]+)")
RULE = re.compile(r"試合 (\d+) 秒・勝利 \d+ P・終盤 (\d+) 秒")
FS = 48000
D1 = os.path.join(ROOT, "assets", "audio", "cc", "new")
D2 = os.path.join(ROOT, "assets", "audio", "cc", "new2")
RATE = {"shot_assault": 8.0, "shot_support": 6.0}
SHOTS = ("shot_assault", "shot_defender", "shot_support", "shot_operator", "shot_jammer")


def weights(T):
    keys = [0.0, 90.0, 180.0, 300.0]
    w = [0.0, 0.0, 0.0, 0.0]
    if T >= keys[-1]:
        w[3] = 1.0
        return w
    for i in range(3):
        if keys[i] <= T < keys[i + 1]:
            u = (T - keys[i]) / (keys[i + 1] - keys[i])
            w[i], w[i + 1] = 1.0 - u, u
            return w
    w[0] = 1.0
    return w


def load_events(log):
    L = open(log, encoding="utf-8", errors="replace").read().splitlines()
    r0 = next((float(REC0.search(l).group(1)) for l in L if REC0.search(l)), 0.0)
    endg = next((float(RULE.search(l).group(2)) for l in L if RULE.search(l)), 300.0)
    evs = []
    for l in L:
        m = EV.search(l)
        if m:
            evs.append({"t": float(m.group(1)) - r0, "name": m.group(2), "vol": float(m.group(3)), "pitch": float(m.group(5)), "start": float(m.group(7)), "dg": float(m.group(4)), "dist": float(m.group(6))})
    return [e for e in evs if e["t"] >= 0], endg


def new_events(evs, vol=0.8, seed=11, tail_cut=0.04, surf_gap=0.25, spin_after_tail=1.0):
    """第 2 段だけの出来事を列から作る。tail_cut = 尾が鳴っている間に撃ち直したら、その弾の刻みから この秒で消す（UE の xgear.CCSfxTailCut・0 = 消さない）。"""
    rng = np.random.default_rng(seed)
    out = []
    shots = sorted([e for e in evs if e["name"] in SHOTS], key=lambda e: e["t"])
    hits = np.array(sorted(e["t"] for e in evs if e["name"] == "hit_dealt"))
    last, run, role, tail_t = -99.0, 0, None, -99.0
    for i, e in enumerate(shots):
        gap = e["t"] - last
        if e["name"] in RATE and gap >= 0.6 and not (spin_after_tail > 0 and e["t"] - tail_t < spin_after_tail):   # UE の xgear.CCSfxSpinAfterTail（敵対役 2-1）
            out.append({"t": e["t"], "name": "shot_spin_" + e["name"][5:], "vol": vol, "pitch": 1.0, "start": 0.0, "dg": 1.0})
        if gap > 0.5 or e["name"] != role:
            run = 0
        run += 1
        role = e["name"]
        last = e["t"]
        nxt = shots[i + 1]["t"] - e["t"] if i + 1 < len(shots) else 99.0
        if e["name"] in RATE and run >= 3 and nxt > 1.6 / RATE[e["name"]]:
            tev = {"t": e["t"] + 1.6 / RATE[e["name"]], "name": "shot_tail_" + e["name"][5:], "vol": vol, "pitch": 1.0, "start": 0.0, "dg": 1.0}
            if tail_cut > 0 and i + 1 < len(shots):
                tev["cut"] = shots[i + 1]["t"] - tev["t"]   # 次の自機の弾 = 撃ち直し（尾より長ければ mixdown で効かない）
                tev["cut_sec"] = tail_cut
            out.append(tev)
            tail_t = tev["t"]
        j = int(np.searchsorted(hits, e["t"]))
        if not (j < len(hits) and hits[j] - e["t"] <= 0.25):
            d = rng.uniform(10.0, 60.0)
            dg = float(np.clip((70.0 - d) / (70.0 - 12.0), 0.0, 1.0))
            out.append({"t": e["t"] + 0.15, "name": "hit_surface", "vol": vol * dg * 10 ** (rng.uniform(-1.5, 1.5) / 20), "pitch": 1.0 + rng.uniform(-0.04, 0.04), "start": 0.0, "dg": dg})
    # 面の着弾は surf_gap 秒に 1 回まで（UE の xgear.CCSfxSurfGap = 0.25・前 0.125・その前 0.07）
    keep, lt = [], -9.0
    for e in sorted(out, key=lambda e: e["t"]):
        if e["name"] == "hit_surface":
            if e["t"] - lt < surf_gap:
                continue
            lt = e["t"]
        keep.append(e)
    return keep


def apply_rules(evs, hit_fast=0.12, hit_fast_db=-3.0, hit_yield=0.15):
    """UE の口 2 つを、混ぜる前の出来事の列に写す（evs = 時刻の順）:
      xgear.CCSfxHitFast = 被弾・当てたが前の同じ音から hit_fast 秒より短い間で続いたら hit_fast_db（敵対役 2-3・2-4）
      xgear.CCSfxHitYield = 被弾から hit_yield 秒の内に近い敵の奥の手（大事な音・距離の掛け ≥ 0.9・被弾とレイの前触れの外）か倒されたが鳴ったら、被弾をその時刻から 50 ms で消す（敵対役 3-1・3-3）"""
    out, last, n_fast, n_yield = [], {}, 0, 0
    for e in evs:
        e = dict(e)
        if hit_fast > 0 and e["name"] in ("hit_taken", "hit_dealt"):
            if e["t"] - last.get(e["name"], -99.0) < hit_fast:
                e["vol"] = e["vol"] * 10 ** (min(0.0, hit_fast_db) / 20)
                n_fast += 1
            last[e["name"]] = e["t"]
        out.append(e)
    if hit_yield > 0:
        for j, e in enumerate(out):
            if e["name"] != "hit_taken":
                continue
            for f in out[j + 1:]:
                if f["t"] - e["t"] > hit_yield:
                    break
                near_ult = f["name"] in IMPORTANT and f["name"] not in ("hit_taken", "ray_warn") and f.get("dg", 1.0) >= 0.9 and f.get("dist", -1.0) >= 0
                if near_ult or f["name"] == "killed":
                    e["cut"], e["cut_sec"] = f["t"] - e["t"], 0.05
                    n_yield += 1
                    break
    return out, n_fast, n_yield


class Bank:
    def __init__(self, stage):
        self.stage, self.cache, self.fell = stage, {}, set()
        self.rng = np.random.default_rng(5)

    def path(self, name):
        if self.stage == 2:
            vs = [p for p in (os.path.join(D2, name + s + ".wav") for s in ("", "_b", "_c")) if os.path.isfile(p)]
            if vs:
                return vs[int(self.rng.integers(len(vs)))]
            self.fell.add(name)
        p = os.path.join(D1, name + ".wav")
        return p if os.path.isfile(p) else None

    def wave(self, name):
        p = self.path(name)
        if p is None:
            return None
        if p not in self.cache:
            z, zfs = sf.read(p, dtype="float64", always_2d=True)
            self.cache[p] = resample_poly(z.mean(axis=1), FS, zfs)
        return self.cache[p]


def mixdown(evs, endg, bank, vol=0.8, duck=0.4, duck_sec=0.5, duck_min=0.4):
    dur = max(e["t"] for e in evs) + 3.0
    n = int(dur * FS)
    dk = np.ones(n)
    for e in evs:
        if e["name"] in IMPORTANT and e["vol"] >= duck_min * vol:
            s, k, f = int(e["t"] * FS), int(duck_sec * FS), int(0.25 * FS)
            dk[s:s + k] = np.minimum(dk[s:s + k], duck)
            ramp = duck + (1 - duck) * np.linspace(0, 1, f)
            seg = dk[s + k:s + k + f]
            dk[s + k:s + k + f] = np.minimum(seg, ramp[: len(seg)])
    mix, routine = np.zeros(n), np.zeros(n)
    by_name, contribs, skipped = {}, [], 0
    parts = []   # (名前, 始め, 波) = 落ちた窓の中身を名指すため
    for e in evs:
        z = bank.wave(e["name"])
        if z is None:
            skipped += 1
            continue
        if abs(e["pitch"] - 1.0) > 1e-4:
            m_ = int(len(z) / e["pitch"])
            z = np.interp(np.arange(m_) * e["pitch"], np.arange(len(z)), z)
        z = z[int(e["start"] * FS):] * e["vol"]
        if e.get("cut") is not None and 0 <= e["cut"] * FS < len(z):
            k0, k1 = int(e["cut"] * FS), int(e["cut"] * FS) + max(1, int(e.get("cut_sec", 0.04) * FS))
            z = z.copy()
            z[k0:k1] *= np.linspace(1.0, 0.0, k1 - k0)[: len(z[k0:k1])]
            z[k1:] = 0.0
        s = int(e["t"] * FS)
        z = z[: max(0, min(len(z), n - s))]
        if e["name"] not in IMPORTANT:
            z = z * dk[s:s + len(z)]
            routine[s:s + len(z)] += z
        else:
            contribs.append((e, s, len(z)))
            by_name.setdefault(e["name"], np.zeros(n))[s:s + len(z)] += z
        mix[s:s + len(z)] += z
        parts.append((e["name"], s, z))
    tt = np.arange(0, n, FS // 10) / FS
    Wm = np.array([weights(x) for x in np.clip(tt * 300.0 / max(1.0, endg), 0, 400)])
    for i, k in enumerate(("amb_morning", "amb_day", "amb_sunset", "amb_night")):
        z = bank.wave(k)
        if z is None:
            continue
        a_ = np.tile(z, int(math.ceil(n / len(z))) + 1)[:n]
        w = np.repeat(Wm[:, i], FS // 10)[:n]
        if len(w) < n:
            w = np.concatenate([w, np.full(n - len(w), w[-1])])
        a_ = a_ * w * vol * dk
        mix += a_
        routine += a_
    return mix, routine, by_name, contribs, skipped, parts


def lowband(x):
    pad = int(0.25 * FS)
    return W.band(x, FS, None, 300)[pad:pad + len(x)]


def analyse(evs, endg, bank, duck=0.4):
    mix, routine, by_name, contribs, skipped, parts = mixdown(evs, endg, bank, duck=duck)
    n = len(mix)
    rows = []
    spans = [(e["name"], s, s + ln) for e, s, ln in contribs]
    for e, s, ln in contribs:
        w0, w1 = s, min(n, s + int(0.5 * FS))
        a0 = max(0, w0 - int(0.05 * FS))
        cs = by_name[e["name"]][a0:w1].copy()
        rest = mix[a0:w1] - cs
        sig_k = kweight(cs, FS)[w0 - a0:]
        rest_k = kweight(rest, FS)[w0 - a0:]
        snr = 10 * math.log10(max(float(np.mean(sig_k ** 2)), 1e-20) / max(float(np.mean(rest_k ** 2)), 1e-20))
        ls, lr = lowband(cs)[w0 - a0:], lowband(rest)[w0 - a0:]
        snr_low = 10 * math.log10(max(float(np.mean(ls ** 2)), 1e-20) / max(float(np.mean(lr ** 2)), 1e-20))
        other = any(nm != e["name"] and a_ < w1 and b_ > w0 for nm, a_, b_ in spans)
        why = ""
        if not other and (snr < 3.0 or snr_low < 0.0):
            en = {}
            for nm, ps, pz in parts:
                if nm == e["name"]:
                    continue
                lo, hi = max(ps, w0), min(ps + len(pz), w1)
                if hi > lo:
                    en[nm] = en.get(nm, 0.0) + float(np.sum(kweight(pz, FS)[lo - ps:hi - ps] ** 2)) if len(pz) > 64 else en.get(nm, 0.0)
            tot = sum(en.values()) + 1e-20
            why = "・".join("%s %.0f%%" % (k, 100 * v / tot) for k, v in sorted(en.items(), key=lambda kv: -kv[1])[:5])
        rows.append({"t": e["t"], "name": e["name"], "snr": snr, "snr_low": snr_low, "other_imp": other, "why": why, "vol": e["vol"]})
    rl = lowband(routine)
    k3 = int(3.0 * FS)
    c = np.concatenate([[0.0], np.cumsum(rl * rl)])
    low3 = math.sqrt(float((c[k3:] - c[:-k3]).max()) / k3) if n > k3 else math.sqrt(float(c[-1]) / max(1, n))
    kk = kweight(mix, FS)
    k4 = int(0.4 * FS)
    c4 = np.concatenate([[0.0], np.cumsum(kk * kk)])
    mom = -0.691 + 10 * np.log10(np.maximum((c4[k4::k4 // 4] - c4[:-k4:k4 // 4]) / k4, 1e-20))
    old_ok = sum(1 for r in rows if r["snr"] >= 3.0)
    new_rows = [r for r in rows if not r["other_imp"]]
    new_ok = sum(1 for r in new_rows if r["snr"] >= 3.0)
    low_ok = sum(1 for r in new_rows if r["snr_low"] >= 0.0)
    return {"events": len(evs), "skipped": skipped, "fell": sorted(bank.fell), "imp": len(rows), "old_ok": old_ok, "new_n": len(new_rows), "new_ok": new_ok, "low_ok": low_ok,
            "routine_low3_db": W.db(low3), "mix_peak_db": W.db(np.abs(mix).max()), "mom_max": float(mom.max()), "mom_median": float(np.median(mom)), "rows": rows}


def pct(a, b):
    return 100.0 * a / max(1, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--no-new-events", action="store_true")
    ap.add_argument("--tail-cut", type=float, default=0.04, help="撃ち直しで放電の尾を消す秒（UE の xgear.CCSfxTailCut の既定 0.04・0 = 消さない = 前の形）")
    ap.add_argument("--surf-gap", type=float, default=0.25, help="面の着弾の間（UE の xgear.CCSfxSurfGap の既定 0.25・前 0.125）")
    ap.add_argument("--spin-after-tail", type=float, default=1.0, help="尾の後この秒の内は唸りを鳴らさない（UE の xgear.CCSfxSpinAfterTail の既定 1.0・0 = 前の形）")
    ap.add_argument("--hit-fast", type=float, default=0.12, help="被弾・当ての速い連打を下げる間（UE の xgear.CCSfxHitFast の既定 0.12・0 = 前の形）")
    ap.add_argument("--hit-yield", type=float, default=0.15, help="被弾が後の大事な音に譲る間（UE の xgear.CCSfxHitYield の既定 0.15・0 = 前の形）")
    ap.add_argument("--duck2", type=float, default=0.35, help="第 2 段の混ぜで、大事な音が鳴った間 ほかを下げる倍率（UE の xgear.CCSfxDuck2 の既定 0.35・第 1 段は 0.4 のまま）")
    a = ap.parse_args()
    evs, endg = load_events(a.log)
    if not evs:
        print("🔴 出来事の列が無い")
        return 1
    add = [] if a.no_new_events else new_events(evs, tail_cut=a.tail_cut, surf_gap=a.surf_gap, spin_after_tail=a.spin_after_tail)
    r1 = analyse(evs, endg, Bank(1))
    ev2, n_fast, n_yield = apply_rules(sorted(evs + add, key=lambda e: e["t"]), hit_fast=a.hit_fast, hit_yield=a.hit_yield)   # UE の第 2 段の口（第 1 段の混ぜには掛けない = 口 1 では効かない）
    print("[SFX2-REMIX] 第 2 段の口: 速い連打で下げた %d・被弾を譲った %d" % (n_fast, n_yield))
    r2 = analyse(ev2, endg, Bank(2), duck=a.duck2)   # 第 2 段の口の下げる量（UE の xgear.CCSfxDuck2）
    imp_p = os.path.join(D2, "impact.wav")
    if not os.path.isfile(imp_p):
        imp_p = os.path.join(D1, "impact.wav")
    yi, fi = W.load(imp_p)
    imp_low = W.measure(yi, fi, "impact")["low_db"] + 20 * math.log10(0.8)
    cnt = {}
    for e in add:
        cnt[e["name"]] = cnt.get(e["name"], 0) + 1
    L = ["## W11・W12 — 同じ出来事の列の混ぜ直し（%s）" % os.path.basename(a.log), "",
         "- 出来事 %d 回（第 2 段は + 列から作った %d 回 = %s）・大事な音の窓 %d・第 2 段の資産が無くて第 1 段へ落ちた音 %d 個（芯の外の音はこれが正しい）" % (
             r1["events"], len(add), "・".join("%s %d" % kv for kv in sorted(cnt.items())) or "足していない", r1["imp"], len(r2["fell"])), "",
         "- 大事な音が鳴った間 ほかを下げる倍率 = 第 1 段 0.40（xgear.CCSfxDuck）・第 2 段 %.2f（xgear.CCSfxDuck2）× 0.5 秒" % a.duck2, "",
         "| 測り | 第 1 段 | 第 2 段 | 線 | 判定 |", "|---|---:|---:|---|---|"]
    o1, o2 = pct(r1["old_ok"], r1["imp"]), pct(r2["old_ok"], r2["imp"])
    n1, n2 = pct(r1["new_ok"], r1["new_n"]), pct(r2["new_ok"], r2["new_n"])
    l1, l2 = pct(r1["low_ok"], r1["new_n"]), pct(r2["low_ok"], r2["new_n"])
    L.append("| K 重みの比 ≥ +3 dB（旧の読み = 全部の窓）| %d / %d = %.0f%% | %d / %d = %.0f%% | 参考（第 1 段の線 90%% は届かない読みだった）| — |" % (r1["old_ok"], r1["imp"], o1, r2["old_ok"], r2["imp"], o2))
    ok11 = n2 >= n1 - 1e-9
    L.append("| **W11** K 重みの比 ≥ +3 dB（Ric の読み = 別の大事な音が重なる窓を数えない）| %d / %d = %.1f%% | %d / %d = %.1f%% | 第 1 段より下がらない | %s |" % (
        r1["new_ok"], r1["new_n"], n1, r2["new_ok"], r2["new_n"], n2, "✅" if ok11 else "❌"))
    ok11b = l2 >= l1 - 5.0
    L.append("| **W11** 300 Hz より下の比 ≥ 0 dB（同じ窓）| %d / %d = %.1f%% | %d / %d = %.1f%% | 第 1 段 − 5 点まで | %s |" % (r1["low_ok"], r1["new_n"], l1, r2["low_ok"], r2["new_n"], l2, "✅" if ok11b else "❌"))
    ok12 = r2["routine_low3_db"] <= imp_low - 3.0
    L.append("| **W12** 低音の溜まり（いつもの音だけ・300 Hz より下の 3 秒の RMS の最大・dBFS）| %.1f | %.1f | ≤ impact 1 発 %.1f − 3 = %.1f | %s |" % (
        r1["routine_low3_db"], r2["routine_low3_db"], imp_low, imp_low - 3.0, "✅" if ok12 else "❌"))
    L.append("| 混ぜの最大（ファイル × 音量 0.8・出口の −9 dB の前・dBFS）| %.1f | %.1f | 参考（音割れは録音で数える）| — |" % (r1["mix_peak_db"], r2["mix_peak_db"]))
    L.append("| 全体の大きさ（400 ms 窓の最大 / 中央・LUFS・同じ段）| %.1f / %.1f | %.1f / %.1f | 参考 | — |" % (r1["mom_max"], r1["mom_median"], r2["mom_max"], r2["mom_median"]))
    L += ["", "音ごと（Ric の読みの窓・K 重みの比 ≥ +3 dB / 中央の比）:", "", "| 大事な音 | 第 1 段 | 第 2 段 |", "|---|---|---|"]
    names = sorted(set(r["name"] for r in r1["rows"]))
    for nm in names:
        def cell(r):
            v = [x["snr"] for x in r["rows"] if x["name"] == nm and not x["other_imp"]]
            return "%d / %d・%+.1f dB" % (sum(1 for x in v if x >= 3), len(v), float(np.median(v))) if v else "—"
        L.append("| `%s` | %s | %s |" % (nm, cell(r1), cell(r2)))
    for lab, r in (("第 1 段", r1), ("第 2 段", r2)):
        bad = [x for x in r["rows"] if x["why"]]
        if bad:
            L += ["", "落ちた窓（%s・その音より大きかった相手 = K 重みの力の割合）:" % lab, ""]
            L += ["- `%s` t=%.1f 秒・音量 %.2f・K 重みの比 %+.1f dB・低音の比 %+.1f dB ← %s" % (x["name"], x["t"], x["vol"], x["snr"], x["snr_low"], x["why"]) for x in bad[:12]]
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    if a.json:
        for r in (r1, r2):
            r.pop("rows")
        json.dump({"stage1": r1, "stage2": r2, "added": cnt, "impact_low_db": imp_low, "w11": ok11, "w11_low": ok11b, "w12": ok12}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if (ok11 and ok11b and ok12) else 2


if __name__ == "__main__":
    sys.exit(main())
