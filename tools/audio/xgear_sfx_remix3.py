# -*- coding: utf-8 -*-
"""音の第 3 段の試合の混ぜ直し（基準 v3 = tools/look/beta/sfx3/CRITERIA3.md の W11・W12・H3・H4・§6）。

同じ出来事の列（第 1 段の 8 分の試合 m8 の [CC-SOUND-EV]）を、第 1 段・第 2 段・第 3 段の音で混ぜ直して比べる（xgear_sfx_remix2.py の読みのまま + 足した物）:
  第 3 段の資産 = assets/audio/cc/new3/<名前>.wav（版つき）→ 無い音は new2 → new（UE の口 3 と同じ落ち方）。
  第 3 段の出来事（列に無い = 作って足す・UE と同じ決まり）:
    橋の軋み = 列の bridge_fall（橋ごと）から 20 秒の間、0.9〜2.5 秒ごと（倒れる速さの近似 = 中ほどが詰まる）・同じ橋の距離の掛け
    結晶の鳴り = 7〜16 秒ごと（sky_mix.crystal_every_s）・大きさ = 空の時刻の重み（crystal_gain_keys）・2D
    雲海の風 = 4 つの空の下に続く 1 本（wind_keys）/ 4 つの空 = 等しい力の重ね替え（sky_mix.equal_power）
    🔴 中立に戻る（cap_neutral）は列から読めない（第 1 段の列は「取られた」に中立を含む）= 足さない（取られたのまま = 大事な音の窓は減らない側）
  足した読み:
    H3 = 混ぜた全体の 300 Hz より下の 50 ms の RMS の 99 パーセンタイル（大事な音の窓 0.5 秒を除く）≤ impact 1 発の low_db（段 × 0.8）− 3 dB（同じ 50 ms の窓どうし）
    H4 = 大事な音の種類ごとの「通った / 数えた」と比の中央（窓 ≥ 5 の種類は第 2 段より下がらない・中央 ≥ +6 dB）+ レイの前触れの着弾の前 0.5 秒の窓

  py -3 -X utf8 tools/audio/xgear_sfx_remix3.py C:/xgear_tools/meas/sfx_m8.log [--md out.md] [--json out.json]
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_remix2 as R2  # noqa: E402
import xgear_sfx_weight as W  # noqa: E402
from xgear_sfx_measure import kweight  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

FS = R2.FS
IMPORTANT = R2.IMPORTANT
D1, D2 = R2.D1, R2.D2
D3 = os.path.join(ROOT, "assets", "audio", "cc", "new3")
SPECS3 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json")
SKY = ("amb_morning", "amb_day", "amb_sunset", "amb_night")


def sky_mix():
    d = json.load(open(SPECS3, encoding="utf-8")) if os.path.isfile(SPECS3) else {}
    m = d.get("sky_mix") or {}
    picked = set(s["name"] for s in d.get("sounds", []) if s.get("pick") and s["pick"] in (s.get("cands") or {}))
    return m, picked


class Bank3(R2.Bank):
    """口 3 の落ち方 = 第 3 段（pick の在る音だけ）→ 第 2 段 → 第 1 段"""
    def __init__(self, picked):
        super().__init__(2)
        self.picked = picked
        self.fell3 = set()

    def path(self, name):
        if name in self.picked:
            vs = [p for p in (os.path.join(D3, name + s + ".wav") for s in ("", "_b", "_c")) if os.path.isfile(p)]
            if vs:
                return vs[int(self.rng.integers(len(vs)))]
            self.fell3.add(name)
        return super().path(name)


def keyat(keys, T):
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    return float(np.interp(T, xs, ys))


def new_events3(evs, endg, m, picked, vol=0.8, seed=23):
    rng = np.random.default_rng(seed)
    out = []
    if "bridge_creak" in picked:
        for e in evs:
            if e["name"] != "bridge_fall":
                continue
            t = e["t"] + 0.4 + 0.8 * rng.random()
            while t < e["t"] + 20.0:
                u = (t - e["t"]) / 20.0
                k = 1.0 - abs(2 * u - 1.0)   # 中ほどが速い（近似）
                out.append({"t": t, "name": "bridge_creak", "vol": e["vol"] / max(1e-3, 1.0) * 10 ** (rng.uniform(-2.0, 0) / 20), "pitch": 1.0 + rng.uniform(-0.04, 0.04), "start": 0.0, "dg": e.get("dg", 1.0), "dist": e.get("dist", -1)})
                t += (2.5 + (0.9 - 2.5) * k) * (0.75 + 0.5 * rng.random())
    if "amb_crystal" in picked:
        lo, hi = (m.get("crystal_every_s") or [7, 16])
        keys = m.get("crystal_gain_keys") or [[0, 0.6], [300, 1.0]]
        t = rng.uniform(lo, hi)
        tend = max(e["t"] for e in evs)
        while t < tend:
            T = min(400.0, t * 300.0 / max(1.0, endg))
            g = keyat(keys, T)
            if g > 0.01:
                out.append({"t": t, "name": "amb_crystal", "vol": vol * g * 10 ** (rng.uniform(-2.0, 0) / 20), "pitch": 1.0 + rng.uniform(-0.06, 0.06), "start": 0.0, "dg": 1.0, "dist": -1})
            t += rng.uniform(lo, hi)
    return out


def mixdown3(evs, endg, bank, m, use_wind, equal_power, vol=0.8, duck=0.35, duck_sec=0.5, duck_min=0.4):
    """xgear_sfx_remix2.mixdown と同じ（大事な音で下げる・いつもの音の列）+ 4 つの空を等しい力・雲海の風"""
    mix, routine, by_name, contribs, skipped, parts = R2.mixdown(evs, endg, NoBeds(bank), vol=vol, duck=duck, duck_sec=duck_sec, duck_min=duck_min)
    n = len(mix)
    dk = np.ones(n)
    for e in evs:
        if e["name"] in IMPORTANT and e["vol"] >= duck_min * vol:
            s, k, f = int(e["t"] * FS), int(duck_sec * FS), int(0.25 * FS)
            dk[s:s + k] = np.minimum(dk[s:s + k], duck)
            ramp = duck + (1 - duck) * np.linspace(0, 1, f)
            seg = dk[s + k:s + k + f]
            dk[s + k:s + k + f] = np.minimum(seg, ramp[: len(seg)])
    tt = np.arange(0, n, FS // 10) / FS
    T = np.clip(tt * 300.0 / max(1.0, endg), 0, 400)
    Wm = np.array([R2.weights(x) for x in T])
    beds = 0.0
    for i, k in enumerate(SKY):
        z = bank.wave(k)
        if z is None:
            continue
        a_ = np.tile(z, int(math.ceil(n / len(z))) + 1)[:n]
        w = np.repeat(np.sqrt(Wm[:, i]) if equal_power else Wm[:, i], FS // 10)[:n]
        if len(w) < n:
            w = np.concatenate([w, np.full(n - len(w), w[-1])])
        a_ = a_ * w * vol * dk
        mix += a_
        routine += a_
    if use_wind:
        z = bank.wave("amb_wind")
        if z is not None:
            keys = m.get("wind_keys") or [[0, 0.0], [300, 0.0]]
            a_ = np.tile(z, int(math.ceil(n / len(z))) + 1)[:n]
            w = np.repeat(np.array([keyat(keys, x) for x in T]), FS // 10)[:n]
            if len(w) < n:
                w = np.concatenate([w, np.full(n - len(w), w[-1])])
            a_ = a_ * w * vol * dk
            mix += a_
            routine += a_
    return mix, routine, by_name, contribs, skipped, parts


class NoBeds:
    """R2.mixdown に 4 つの空を混ぜさせない（mixdown3 が等しい力で混ぜる）"""
    def __init__(self, bank):
        self.bank = bank

    def wave(self, name):
        if name in SKY:
            return None
        return self.bank.wave(name)


def analyse3(evs, endg, bank, m, stage, duck):
    use3 = stage == 3
    mix, routine, by_name, contribs, skipped, parts = mixdown3(evs, endg, bank, m, use3, use3 and bool(m.get("equal_power", True)), duck=duck)
    n = len(mix)
    rows = []
    spans = [(e["name"], s, s + ln) for e, s, ln in contribs]

    def snr_at(e, s, w0, w1):
        a0 = max(0, w0 - int(0.05 * FS))
        cs = by_name[e["name"]][a0:w1].copy()
        rest = mix[a0:w1] - cs
        sig_k = kweight(cs, FS)[w0 - a0:]
        rest_k = kweight(rest, FS)[w0 - a0:]
        snr = 10 * math.log10(max(float(np.mean(sig_k ** 2)), 1e-20) / max(float(np.mean(rest_k ** 2)), 1e-20))
        ls, lr = R2.lowband(cs)[w0 - a0:], R2.lowband(rest)[w0 - a0:]
        snr_low = 10 * math.log10(max(float(np.mean(ls ** 2)), 1e-20) / max(float(np.mean(lr ** 2)), 1e-20))
        other = any(nm != e["name"] and a_ < w1 and b_ > w0 for nm, a_, b_ in spans)
        return snr, snr_low, other
    for e, s, ln in contribs:
        w0, w1 = s, min(n, s + int(0.5 * FS))
        snr, snr_low, other = snr_at(e, s, w0, w1)
        rows.append({"t": e["t"], "name": e["name"], "snr": snr, "snr_low": snr_low, "other_imp": other, "win": "頭"})
        if e["name"] == "ray_warn" and ln > int(0.6 * FS):   # H4: 前触れの着弾の前 0.5 秒
            w1b = min(n, s + ln)
            w0b = max(s, w1b - int(0.5 * FS))
            snr, snr_low, other = snr_at(e, s, w0b, w1b)
            rows.append({"t": e["t"], "name": "ray_warn（着弾の前）", "snr": snr, "snr_low": snr_low, "other_imp": other, "win": "尻"})
    # W12（3 秒の窓・いつもの音）
    rl = R2.lowband(routine)
    k3 = int(3.0 * FS)
    c = np.concatenate([[0.0], np.cumsum(rl * rl)])
    low3 = math.sqrt(float((c[k3:] - c[:-k3]).max()) / k3) if n > k3 else math.sqrt(float(c[-1]) / max(1, n))
    # H3（50 ms の窓・全体の混ぜ・大事な音の窓 0.5 秒を除く）
    ml = R2.lowband(mix)
    k50 = int(0.05 * FS)
    nb = n // k50
    blk = np.sqrt(np.mean(ml[: nb * k50].reshape(nb, k50) ** 2, axis=1))
    mask = np.ones(nb, dtype=bool)
    for e, s, ln in contribs:
        a, b = s // k50, min(nb, (s + int(0.5 * FS)) // k50 + 1)
        mask[a:b] = False
    p99 = float(np.percentile(blk[mask], 99)) if mask.any() else 0.0
    new_rows = [r for r in rows if not r["other_imp"]]
    by = {}
    for r in new_rows:
        by.setdefault(r["name"], []).append(r["snr"])
    return {"events": len(evs), "skipped": skipped, "imp": len([r for r in rows if r["win"] == "頭"]), "old_ok": sum(1 for r in rows if r["win"] == "頭" and r["snr"] >= 3.0),
            "new_n": len([r for r in new_rows if r["win"] == "頭"]), "new_ok": sum(1 for r in new_rows if r["win"] == "頭" and r["snr"] >= 3.0),
            "low_ok": sum(1 for r in new_rows if r["win"] == "頭" and r["snr_low"] >= 0.0),
            "routine_low3_db": W.db(low3), "h3_p99_db": W.db(p99), "mix_peak_db": W.db(np.abs(mix).max()),
            "by_type": {k: {"n": len(v), "ok": sum(1 for x in v if x >= 3.0), "median": float(np.median(v))} for k, v in by.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    evs, endg = R2.load_events(a.log)
    if not evs:
        print("🔴 出来事の列が無い")
        return 1
    m, picked = sky_mix()
    add2 = R2.new_events(evs)
    ev2, nf2, ny2 = R2.apply_rules(sorted(evs + add2, key=lambda e: e["t"]))
    add3 = new_events3(evs, endg, m, picked)
    ev3, nf3, ny3 = R2.apply_rules(sorted(evs + add2 + add3, key=lambda e: e["t"]))
    r1 = analyse3(evs, endg, R2.Bank(1), m, 1, duck=0.4)
    r2 = analyse3(ev2, endg, R2.Bank(2), m, 2, duck=0.35)
    b3 = Bank3(picked)
    r3 = analyse3(ev3, endg, b3, m, 3, duck=0.35)
    imp_p = next((p for p in (os.path.join(D3, "impact.wav") if "impact" in picked else "", os.path.join(D2, "impact.wav"), os.path.join(D1, "impact.wav")) if p and os.path.isfile(p)))
    yi, fi = W.load(imp_p)
    imp_low = W.measure(yi, fi, "impact")["low_db"] + 20 * math.log10(0.8)

    def pct(x, y):
        return 100.0 * x / max(1, y)
    cnt = {}
    for e in add3:
        cnt[e["name"]] = cnt.get(e["name"], 0) + 1
    ok_w11 = pct(r3["new_ok"], r3["new_n"]) >= pct(r2["new_ok"], r2["new_n"]) - 1e-9 and pct(r3["new_ok"], r3["new_n"]) >= pct(r1["new_ok"], r1["new_n"]) - 1e-9
    ok_w11b = pct(r3["low_ok"], r3["new_n"]) >= pct(r1["low_ok"], r1["new_n"]) - 5.0
    ok_w12 = r3["routine_low3_db"] <= imp_low - 3.0
    ok_h3 = r3["h3_p99_db"] <= imp_low - 3.0
    L = ["## W11・W12・H3・H4 — 同じ出来事の列の混ぜ直し（%s）" % os.path.basename(a.log), "",
         "- 出来事 %d 回・第 3 段で足した出来事 %s・第 3 段の資産が無くて前の段へ落ちた音 %d 個（pick が無い音は前の段のまま = 正しい）" % (
             r1["events"], "・".join("%s %d" % kv for kv in sorted(cnt.items())) or "なし", len(b3.fell3)),
         "- 4 つの空 = 第 3 段だけ等しい力（%s）・雲海の風 %s" % ("あり" if m.get("equal_power", True) else "なし", "あり" if "amb_wind" in picked else "まだ無い"), "",
         "| 測り | 第 1 段 | 第 2 段 | 第 3 段 | 線 | 判定 |", "|---|---:|---:|---:|---|---|"]
    L.append("| K 重みの比 ≥ +3 dB（旧の読み = 全部の窓）| %.0f%% | %.0f%% | %.0f%% | 参考 | — |" % (pct(r1["old_ok"], r1["imp"]), pct(r2["old_ok"], r2["imp"]), pct(r3["old_ok"], r3["imp"])))
    L.append("| **W11** K 重みの比 ≥ +3 dB（Ric の読み）| %d / %d | %d / %d | %d / %d | 前の段より下がらない | %s |" % (r1["new_ok"], r1["new_n"], r2["new_ok"], r2["new_n"], r3["new_ok"], r3["new_n"], "✅" if ok_w11 else "❌"))
    L.append("| **W11** 300 Hz より下の比 ≥ 0 dB | %d / %d | %d / %d | %d / %d | 第 1 段 − 5 点まで | %s |" % (r1["low_ok"], r1["new_n"], r2["low_ok"], r2["new_n"], r3["low_ok"], r3["new_n"], "✅" if ok_w11b else "❌"))
    L.append("| **W12** 低音の溜まり（いつもの音・3 秒）dBFS | %.1f | %.1f | %.1f | ≤ %.1f | %s |" % (r1["routine_low3_db"], r2["routine_low3_db"], r3["routine_low3_db"], imp_low - 3.0, "✅" if ok_w12 else "❌"))
    L.append("| **H3** 全体の 300 Hz より下の 50 ms の RMS の 99 パーセンタイル（大事な音の窓の外）dBFS | %.1f | %.1f | %.1f | ≤ impact 1 発 %.1f − 3 = %.1f | %s |" % (r1["h3_p99_db"], r2["h3_p99_db"], r3["h3_p99_db"], imp_low, imp_low - 3.0, "✅" if ok_h3 else "❌"))
    L.append("| 混ぜの最大（× 0.8・出口の −9 dB の前）dBFS | %.1f | %.1f | %.1f | 参考 | — |" % (r1["mix_peak_db"], r2["mix_peak_db"], r3["mix_peak_db"]))
    L += ["", "**H4** 種類ごとの内訳（Ric の読みの窓 = 別の大事な音が重なる窓を数えない・通った / 数えた・比の中央）:", "",
          "| 大事な音 | 第 1 段 | 第 2 段 | 第 3 段 | 線（窓 ≥ 5 = 第 2 段より下がらない・中央 ≥ +6 dB）|", "|---|---|---|---|---|"]
    ok_h4 = True
    for nm in sorted(set(list(r1["by_type"]) + list(r2["by_type"]) + list(r3["by_type"]))):
        def cell(r):
            v = r["by_type"].get(nm)
            return "%d / %d・%+.1f dB" % (v["ok"], v["n"], v["median"]) if v else "—"
        v2, v3 = r2["by_type"].get(nm), r3["by_type"].get(nm)
        verdict = "—"
        if v3:
            good = v3["median"] >= 6.0
            if v2 and v2["n"] >= 5:
                good = good and pct(v3["ok"], v3["n"]) >= pct(v2["ok"], v2["n"]) - 1e-9
            verdict = "✅" if good else "❌"
            ok_h4 = ok_h4 and good
        L.append("| `%s` | %s | %s | %s | %s |" % (nm, cell(r1), cell(r2), cell(r3), verdict))
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
        open(a.md, "w", encoding="utf-8").write(txt)
    if a.json:
        json.dump({"stage1": r1, "stage2": r2, "stage3": r3, "added3": cnt, "impact_low_db": imp_low, "w11": ok_w11, "w11_low": ok_w11b, "w12": ok_w12, "h3": ok_h3, "h4": ok_h4,
                   "fell3": sorted(b3.fell3)}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if (ok_w11 and ok_w11b and ok_w12 and ok_h3 and ok_h4) else 2


if __name__ == "__main__":
    sys.exit(main())
