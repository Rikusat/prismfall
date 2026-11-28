# -*- coding: utf-8 -*-
"""試合 1 本の出来事の列（[CC-SOUND-EV]）を、今の WAV で混ぜ直して、C7 ②（大事な音が埋もれないか）を測る。
   = 直す前と後を **同じ出来事の列** で比べる（bot の動きはランごとに違う = 別の試合どうしでは比べられない）。
   🔴 道具の確かめ = 直す前の WAV で混ぜ直した値が、同じ版の録音から測った値（xgear_sfx_match.py）と合うこと（同じ量を 2 通りで測る）。

  py -3 -X utf8 tools/audio/xgear_sfx_remix.py <UE のログ> [--duck 0.5 --duck-sec 0.45 --duck-min 0.4] [--wavs DIR] [--out md]
  --duck = 大事な音（大事さ 1・音量 ≥ --duck-min）が鳴った瞬間から --duck-sec 秒、ほかの一発の音と環境を この倍率に（UE の SoundMix と同じ形）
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

IMPORTANT = {"hit_taken", "impact", "anchor_field", "recovery_field", "ray_warn", "ray_land", "mirage", "cap_lost", "killed"}
_SPEC_IMP = set(json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["important"])
assert set(IMPORTANT) == _SPEC_IMP, f"🔴 大事な音の一覧が設計と違う: {sorted(set(IMPORTANT) ^ _SPEC_IMP)}"
EV = re.compile(r"\[CC-SOUND-EV\] t=([0-9.]+) (\w+) 音量=([0-9.]+) 距離の掛け=([0-9.]+) ピッチ=([0-9.]+) 距離=(-?[0-9.]+) 始め=([0-9.]+) 声=(\d+) 新")
REC0 = re.compile(r"\[CC-SOUND-REC\] 録り始め t=([0-9.]+)")
RULE = re.compile(r"試合 (\d+) 秒・勝利 \d+ P・終盤 (\d+) 秒")
FS = 48000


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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--wavs", default=os.path.join(ROOT, "assets", "audio", "cc", "new"))
    ap.add_argument("--duck", type=float, default=1.0)
    ap.add_argument("--duck-sec", type=float, default=0.45)
    ap.add_argument("--duck-min", type=float, default=0.4)
    ap.add_argument("--vol", type=float, default=0.8)
    ap.add_argument("--path-db", type=float, default=-9.05)
    ap.add_argument("--out")
    ap.add_argument("--tag", default="")
    ap.add_argument("--imp-floor", type=float, default=0.0, help="大事な音の距離の掛けの下限（UE の xgear.CCSfxImpFloor と同じ形 = 遠 m の内なら この値より小さくしない）")
    ap.add_argument("--explain", type=int, default=0, help="いちばん悪い N 回について、窓の中のほかの音の上位を出す")
    ap.add_argument("--preduck", default="", help="試し: 名前=秒（\"ray_land=0.15\"）= その音が鳴る この秒前から ほか全部を下げ始める（UE の xgear.CCSfxPreDuck と同じ形 = 着弾の時刻はコードで先に分かる）")
    ap.add_argument("--imp-duck", default="", help="試し: 大事な音どうしの順（\"killed:0.5:0.6,ult:0.5:0.25\" = 倒されたが鳴ったら 0.6 秒 下の大事な音を ×0.5 / 敵の奥の手が鳴ったら 0.25 秒 自分の被弾を ×0.5）。段 = 倒された 3 > 敵の奥の手・取られた 2 > 自分の被弾 1")
    ap.add_argument("--hit-merge", type=float, default=0.0, help="試し: 同じ原因の音を 2 つ鳴らさない = 近い敵の奥の手（距離の掛け ≥ --hit-merge-dg）が鳴ってから この秒の間に始まる自分の被弾を鳴らさない（UE の xgear.CCSfxHitMerge と同じ形）")
    ap.add_argument("--hit-merge-dg", type=float, default=0.9)
    ap.add_argument("--hit-burst", default="", help="試し: 被弾の束 = \"窓秒:1 発ごとの dB:床 dB\"（\"1.0:1.5:6\" = 1 秒の内の 3 発目から 1.5 dB ずつ下げ、−6 dB で止める・UE の xgear.CCSfxHitBurst と同じ形）")
    ap.add_argument("--death-cut", action="store_true", help="試し: 倒されたが鳴ったら、その時に鳴っている自分の被弾を止める（0.03 秒で消す）")
    ap.add_argument("--only-important", action="store_true", help="天井の診断: 大事な音だけで混ぜ直す（いつもの音と環境を 0）= この出来事の列で大事な音どうしの重なりだけが残る = C7 ② の届きうる上限")
    ap.add_argument("--gain", default="", help="試し: 音ごとの大きさの上げ下げ dB（\"hit_taken=+3,shot_*=-2\" = 末尾 * は前方一致）")
    a = ap.parse_args()
    L = open(a.log, encoding="utf-8", errors="replace").read().splitlines()
    r0 = next((float(REC0.search(l).group(1)) for l in L if REC0.search(l)), 0.0)
    endg = next((float(RULE.search(l).group(2)) for l in L if RULE.search(l)), 300.0)
    evs = []
    for l in L:
        m = EV.search(l)
        if m:
            vol, dg = float(m.group(3)), float(m.group(4))
            if a.imp_floor > 0 and m.group(2) in IMPORTANT and 0.0 < dg < a.imp_floor:
                vol = vol / dg * a.imp_floor   # 距離の掛けの下限（記録した音量は前の掛けで割ってから下限を掛ける）
            evs.append({"t": float(m.group(1)) - r0, "name": m.group(2), "vol": vol, "pitch": float(m.group(5)), "start": float(m.group(7)), "dg": dg})
    evs = [e for e in evs if e["t"] >= 0]
    if a.hit_merge > 0:
        ULTS = {"impact", "anchor_field", "recovery_field", "ray_land", "mirage"}
        ut = [e["t"] for e in evs if e["name"] in ULTS and e["dg"] >= a.hit_merge_dg]
        n0 = len(evs)
        evs = [e for e in evs if not (e["name"] == "hit_taken" and any(0.0 <= e["t"] - u < a.hit_merge for u in ut))]
        print(f"[SFX-REMIX] 同じ原因の被弾を鳴らさない: {n0 - len(evs)} 回（近い奥の手 {len(ut)} 回の {a.hit_merge} 秒の内）")
    if a.hit_burst:
        wsec, step, floor_ = (float(x) for x in a.hit_burst.split(":"))
        hits = []
        for e in evs:
            if e["name"] == "hit_taken":
                hits = [h for h in hits if e["t"] - h < wsec]
                k_ = len(hits)   # この発より前の、窓の内の被弾の数
                if k_ >= 2:
                    e["vol"] *= 10 ** (-min(floor_, step * (k_ - 1)) / 20)
                hits.append(e["t"])
    if a.only_important:
        evs = [e for e in evs if e["name"] in IMPORTANT]
    if not evs:
        print("🔴 出来事の列が無い"); return 1
    dur = max(e["t"] for e in evs) + 3.0
    n = int(dur * FS)
    g = 10 ** (a.path_db / 20)
    cache = {}
    GN = {}
    for kv in [x for x in a.gain.split(",") if x.strip()]:
        k, v = kv.split("=")
        GN[k.strip()] = float(v)

    def gdb(name):
        for k, v in GN.items():
            if k == name or (k.endswith("*") and name.startswith(k[:-1])):
                return v
        return 0.0

    def wave(name):
        if name not in cache:
            z, zfs = sf.read(os.path.join(a.wavs, name + ".wav"), dtype="float64", always_2d=True)
            cache[name] = resample_poly(z.mean(axis=1), FS, zfs) * 10 ** (gdb(name) / 20)
        return cache[name]

    PRE = {}
    for kv in [x for x in a.preduck.split(",") if x.strip()]:
        k_, v_ = kv.split("=")
        PRE[k_.strip()] = float(v_)
    # 大事な音の窓（ダッキング）
    duck = np.ones(n)
    if a.duck < 1.0:
        for e in evs:
            if e["name"] in IMPORTANT and e["vol"] >= a.duck_min * a.vol:
                s = int(e["t"] * FS)
                k = int(a.duck_sec * FS)
                f = int(0.25 * FS)   # 外れる時の戻り 0.25 秒
                pre = int(PRE.get(e["name"], 0.0) * FS)
                duck[max(0, s - pre):s + k] = np.minimum(duck[max(0, s - pre):s + k], a.duck)
                ramp = a.duck + (1 - a.duck) * np.linspace(0, 1, f)
                duck[s + k:s + k + f] = np.minimum(duck[s + k:s + k + f], ramp[: max(0, min(f, n - s - k))])
    TIER = {"killed": 3, "impact": 2, "anchor_field": 2, "recovery_field": 2, "ray_warn": 2, "ray_land": 2, "mirage": 2, "cap_lost": 2, "hit_taken": 1}
    IDK = {}
    for kv in [x for x in a.imp_duck.split(",") if x.strip()]:
        nm_, g_, s_ = kv.split(":")
        IDK[nm_.strip()] = (float(g_), float(s_))
    tierduck = {1: np.ones(n), 2: np.ones(n)}   # 段ごとの下げ（その段の音に掛ける）
    for e in evs:
        key = "killed" if e["name"] == "killed" else ("ult" if TIER.get(e["name"]) == 2 else None)
        if key and key in IDK:
            gg, ss = IDK[key]
            s0 = int(e["t"] * FS); k0 = int(ss * FS)
            for tr in (1, 2):
                if tr < TIER[e["name"]]:
                    tierduck[tr][s0:s0 + k0] = np.minimum(tierduck[tr][s0:s0 + k0], gg)
    death_t = sorted(e["t"] for e in evs if e["name"] == "killed") if a.death_cut else []
    mix = np.zeros(n)
    by_name = {}   # 🔴 「その音」= 同じ名前の音（窓の中の連なり = 撃たれ続けている間の被弾の音どうしは隠し合わない）
    contribs = []
    for e in evs:
        z = wave(e["name"])
        if abs(e["pitch"] - 1.0) > 1e-4:
            m_ = int(len(z) / e["pitch"])
            z = np.interp(np.arange(m_) * e["pitch"], np.arange(len(z)), z)
        z = z[int(e["start"] * FS):] * e["vol"] * g
        s = int(e["t"] * FS)
        z = z[: max(0, min(len(z), n - s))]
        if e["name"] not in IMPORTANT:
            z = z * duck[s:s + len(z)]
        elif IDK and TIER.get(e["name"], 3) < 3:
            z = z * tierduck[TIER[e["name"]]][s:s + len(z)]
        if death_t and e["name"] == "hit_taken":
            dt_ = next((d_ for d_ in death_t if d_ >= e["t"]), None)
            if dt_ is not None and dt_ - e["t"] < len(z) / FS:
                c0 = int((dt_ - e["t"]) * FS); fz = int(0.03 * FS)
                z = z.copy(); z[c0:c0 + fz] *= np.linspace(1, 0, len(z[c0:c0 + fz])); z[c0 + fz:] = 0.0
        mix[s:s + len(z)] += z
        e["_s"], e["_z"] = s, z
        if e["name"] in IMPORTANT:
            contribs.append((e, s, z))
            if e["name"] not in by_name:
                by_name[e["name"]] = np.zeros(n)
            by_name[e["name"]][s:s + len(z)] += z
    # 環境（4 つのループを空の流れの重みで）
    amb = {}
    for k in ("amb_morning", "amb_day", "amb_sunset", "amb_night"):
        z = wave(k)
        reps = int(math.ceil(n / len(z))) + 1
        amb[k] = np.tile(z, reps)[:n]
    tt = np.arange(n) / FS
    T = np.clip(tt * 300.0 / max(1.0, endg), 0, 400)
    Wm = np.array([weights(x) for x in T[:: FS // 10]])   # 0.1 秒ごと
    for i, k in enumerate(("amb_morning", "amb_day", "amb_sunset", "amb_night")):
        w = np.repeat(Wm[:, i], FS // 10)[:n]
        if len(w) < n:
            w = np.concatenate([w, np.full(n - len(w), w[-1] if len(w) else 0.0)])
        if not a.only_important:
            mix += amb[k] * w * a.vol * g * duck
    rows = []
    for e, s, z in contribs:
        w0, w1 = s, min(n, s + int(0.5 * FS))
        pre = int(0.05 * FS)
        a0 = max(0, w0 - pre)
        cs = by_name[e["name"]][a0:w1].copy()   # その音 = 同じ名前の音の連なり（窓の手前 50 ms は K 重みの立ち上がりの余白）
        sig = kweight(cs, FS)[w0 - a0:]
        rest = kweight(mix[a0:w1] - cs, FS)[w0 - a0:]
        snr = 10 * math.log10(max(float(np.mean(sig ** 2)), 1e-20) / max(float(np.mean(rest ** 2)), 1e-20))
        rows.append((e["name"], snr))
        e["_snr"] = snr
    ok = sum(1 for _, v in rows if v >= 3.0)
    by = {}
    for nme, v in rows:
        by.setdefault(nme, []).append(v)
    txt = [f"[SFX-REMIX] {a.tag} 出来事 {len(evs)}・C7 ② = {ok} / {len(rows)}（{100.0 * ok / max(1, len(rows)):.0f}%）・ダッキング {a.duck} × {a.duck_sec} 秒（音量 ≥ {a.duck_min} × {a.vol}）"]
    for nme, vs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        vs = sorted(vs)
        txt.append(f"  {nme:15s} {sum(1 for v in vs if v >= 3)} / {len(vs)}・中央 {vs[len(vs) // 2]:+.1f} dB")
    if a.explain:
        worst = sorted([e for e, _, _ in contribs], key=lambda e: e["_snr"])[: a.explain]
        for w in worst:
            w0, w1 = w["_s"], min(n, w["_s"] + int(0.5 * FS))
            en = {}
            for e in evs:
                if e is w or "_s" not in e or e["name"] == w["name"]:
                    continue
                s, z = e["_s"], e["_z"]
                lo, hi = max(s, w0), min(s + len(z), w1)
                if hi <= lo:
                    continue
                en[e["name"]] = en.get(e["name"], 0.0) + float(np.sum(z[lo - s:hi - s] ** 2))
            tot = sum(en.values()) + 1e-20
            txt.append(f"  ・{w['name']} t={w['t']:.1f} 比 {w['_snr']:+.1f} dB ← " + "・".join(f"{k} {100 * v / tot:.0f}%" for k, v in sorted(en.items(), key=lambda kv: -kv[1])[:5]))
    print("\n".join(txt))
    if a.out:
        open(a.out, "w", encoding="utf-8").write("\n".join(txt) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
