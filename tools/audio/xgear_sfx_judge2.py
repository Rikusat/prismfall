# -*- coding: utf-8 -*-
"""攻めの基準（tools/look/beta/sfx2/CRITERIA2.md の W1〜W10）を機械で判定する。🔴 下の LINES は CRITERIA2.md §1 の写し（線を変える所ではない）。

  py -3 -X utf8 tools/audio/xgear_sfx_judge2.py --cands [--only a,b] [--md out.md] [--json out.json]   候補（assets/audio/cc/cand2/<名前>__<候補>.wav）
  py -3 -X utf8 tools/audio/xgear_sfx_judge2.py [--dir assets/audio/cc/new2] [--md …]                   残した音（版つき）+ W5・W6・W7（音どうしの段）+ W8 の版
  py -3 -X utf8 tools/audio/xgear_sfx_judge2.py --stage1                                                第 1 段の音を同じ線で（前の数 = 比べの土台）
  py -3 -X utf8 tools/audio/xgear_sfx_judge2.py --selftest                                              陰性対照（第 1 段の主射撃・軽くした音・濁らせた音が落ち、陽性対照の形が W1・W2 を通る）
読み方の注: W8 の「6 発/秒より速い」= 連射する音（6 発/秒以上 = アサルト・サポート・当てた・被弾）と読む（CRITERIA2 W4 の行が同じ分け）。
"""
import argparse
import json
import math
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402

SPECS2 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")
HIT7 = ["rush", "armor_break", "wall_push", "crystal_grow", "canopy", "jam_pulse", "decoy_out"]
LIGHT9 = ["beam_repair", "beam_stun", "scan", "drone", "scope_in", "barrier_on", "road", "fly_up", "cloak_on"]
SPIN = ["shot_spin_assault", "shot_spin_support", "shot_tail_assault", "shot_tail_support"]
ULT_HIT = ["impact", "anchor_field", "ray_land"]
ULT_GROW = ["ray_warn", "recovery_field", "mirage"]
SHOTS5 = ["shot_defender", "shot_operator", "shot_assault", "shot_support", "shot_jammer"]


def _mk():
    L = {}
    # name: w1 = (low_db, sub_db) / w2 = (punch, rise) / o125 / o63 / t20 = (lo, hi) / lowt / w9 / rate / layers
    L["shot_defender"] = dict(w1=(-13, -18), w2=(-11, 8), o125=-20, o63=-20, t20=(150, 400), lowt=250, w9=1, rate=1.25, layers=3)
    L["shot_operator"] = dict(w1=(-15, -20), w2=(-11, 8), o125=-20, o63=-20, t20=(150, 400), lowt=250, w9=1, rate=1.0, layers=3)
    L["shot_assault"] = dict(w1=(-16, -22), w2=(-11, 8), o125=-20, o63=-20, t20=(60, 160), lowt=80, w9=1, rate=8.0, layers=3)
    L["shot_support"] = dict(w1=(-19, -26), w2=(-11, 8), o125=-20, t20=(60, 160), lowt=100, w9=1, rate=6.0, layers=3)
    L["shot_jammer"] = dict(w1=(-21, -28), w2=(-12, 8), o125=-24, t20=(150, 400), lowt=250, w9=1, rate=2.0, layers=3)
    L["decoy_shot"] = dict(w1=(-24, -32), w2=(-12, 8), o125=-24, lowt=250, w9=1, rate=2.0, layers=3)
    L["hit_dealt"] = dict(w1=(-16, -22), w2=(-11, 8), o125=-20, t20=(90, 260), lowt=250, w9=1, rate=8.0, layers=3)
    L["hit_surface"] = dict(w1=(-18, -26), w2=(-11, 8), o125=-20, t20=(90, 260), lowt=250, w9=1, layers=3)
    L["hit_taken"] = dict(w1=(-13, -18), w2=(-11, 8), o125=-20, o63=-20, t20=(90, 260), rate=6.0, layers=3)
    L["kill"] = dict(w1=(-14, -20), w2=(-11, 8), o125=-20, o63=-20, t20=(200, 450), layers=3)
    # 🔴 批評 第 1 ラウンド（役 A・B）: 基準の文は W2 を「主射撃・着弾・被弾・撃破」に当てる = 倒された（killed）も入る。道具が当てていなかった（漏れ）= 足した
    L["killed"] = dict(w1=(-12, -16), w2=(-11, 8), o125=-20, o63=-20, t20=(200, 450), layers=3)
    for n in HIT7:
        L[n] = dict(w1=(-17, -26), o125=-20, o63=-20, layers=3)
    L["jam_pulse"]["o125"] = -20
    for n in LIGHT9:
        L[n] = dict(w1=(-21, -32), o125=-24, layers=3)
    for n in SPIN:
        L[n] = dict(w1=(-22, -32), o125=-24, layers=2)
    for n in ("shot_tail_assault", "shot_tail_support"):
        L[n]["t20"] = (200, 600)
    for n in ULT_HIT:
        L[n] = dict(w1=(-11, -14), w2=(-9, 8), o125=-20, o63=-20, t20=(300, 99999), layers=3)
    L["ray_land"]["w2"] = (-9, 80)   # 立ち上がりの線は C2（技・大技 ≤ 80 ms）のまま = W2 の rise ≤ 8 ms は主射撃・着弾・被弾・撃破だけ
    L["impact"]["w2"] = (-9, 80)
    L["anchor_field"]["w2"] = (-9, 80)
    for n in ULT_GROW:
        L[n] = dict(w1=(-17, -26), o125=-20, layers=3)
    return L


LINES = _mk()
TARGET = {"shot_defender": -22, "shot_operator": -22.5, "shot_assault": -23.5, "shot_support": -24, "shot_jammer": -25, "decoy_shot": -28,
          "shot_spin_assault": -27, "shot_spin_support": -27, "shot_tail_assault": -26, "shot_tail_support": -26, "hit_dealt": -23.5, "hit_surface": -26,
          "hit_taken": -16, "kill": -19, "killed": -17}


def norm(y, fs, to=-20.0):
    cur = W.lufs_k(y, fs)
    return y * 10 ** ((to - cur) / 20) if cur > -119 else y


def band_pct(y, fs, lo, hi):
    z = W.band(y, fs, lo, hi)
    return 100.0 * float(np.sum(z * z)) / max(float(np.sum(y * y)), 1e-20)


def judge_one(name, y, fs, roles=None, n_rec=None, jitter=None):
    """1 つの波を name の線で判定。返り = (数, [(項目, 通った, 文)])"""
    L = LINES[name]
    m = W.measure(norm(y, fs), fs, name)
    m["harsh_pct"] = band_pct(y, fs, 2000, 5000)
    m["high_pct"] = band_pct(y, fs, 5000, None)
    f = W.measure(y, fs, name)   # 段（ファイルのまま）
    m["file_low_db"], m["file_punch_db"], m["file_lufs"] = f["low_db"], f["punch_db"], f["lufs"]
    out = []

    def add(item, ok, txt):
        out.append((item, bool(ok), txt))
    add("W1 low", m["low_db"] >= L["w1"][0], "low_db %.1f（線 ≥ %d）" % (m["low_db"], L["w1"][0]))
    add("W1 sub", m["sub_db"] >= L["w1"][1], "sub_db %.1f（線 ≥ %d）" % (m["sub_db"], L["w1"][1]))
    if "w2" in L:
        add("W2 punch", m["punch_db"] >= L["w2"][0], "punch %.1f（線 ≥ %d）" % (m["punch_db"], L["w2"][0]))
        add("W2 rise", m["rise_ms"] <= L["w2"][1], "rise %.1f ms（線 ≤ %d）" % (m["rise_ms"], L["w2"][1]))
    if roles is not None:
        need = L["layers"]
        okr = len(roles) >= need and (need < 3 or all(r in roles for r in ("core", "body", "top")))
        add("W3 層", okr, "層 %d（%s）（線 ≥ %d%s）" % (len(roles), "/".join(roles), need, "・core/body/top" if need >= 3 else ""))
        add("W3 録音", (n_rec or 0) >= 1, "録音の層 %d（線 ≥ 1）" % (n_rec or 0))
    add("W3 帯の数", m["bands20"] >= 7, "帯 %d（線 ≥ 7）" % m["bands20"])
    add("W3 125Hz", m["oct125_db"] >= L["o125"], "125 Hz の帯 %.0f dB（線 ≥ %d）" % (m["oct125_db"], L["o125"]))
    if "o63" in L:
        add("W3 63Hz", m["oct63_db"] >= L["o63"], "63 Hz の帯 %.0f dB（線 ≥ %d）" % (m["oct63_db"], L["o63"]))
    if "t20" in L:
        add("W4 尾", L["t20"][0] <= m["t20_ms"] <= L["t20"][1], "t20 %.0f ms（線 %d〜%d）" % (m["t20_ms"], L["t20"][0], L["t20"][1]))
    if "lowt" in L:
        add("W4 低音の尾", m["low_t20_ms"] <= L["lowt"], "低音の尾 %.0f ms（線 ≤ %d）" % (m["low_t20_ms"], L["lowt"]))
    if "rate" in L:
        j = jitter or {"pitch_pct": 4, "vol_db": 1.0}
        _, T = W.train(y, fs, L["rate"], float(j.get("pitch_pct", 4)), float(j.get("vol_db", 1.0)))
        need = 14.0 if L["rate"] >= 6 else 20.0
        m.update(T)
        m["train_gain_lu"] = T["train_lufs"] - f["lufs"]
        add("W8 谷", T["train_depth_db"] >= need, "連射 %.4g 発/秒の谷 %.1f dB（線 ≥ %d）" % (L["rate"], T["train_depth_db"], need))
        add("W8 +LU", m["train_gain_lu"] <= 3.0, "連射の大きさ − 1 発 %+.1f LU（線 ≤ +3）" % m["train_gain_lu"])
    if L.get("w9"):
        add("W9 下降", m["sweep_oct"] <= 0.35, "下降 %.2f oct（線 ≤ +0.35）" % m["sweep_oct"])
        add("W9 純音", m["pure"] <= 0.40, "純音 %.2f（線 ≤ 0.40）" % m["pure"])
    add("W10 倍音", m["harm_db"] >= -7.0, "倍音 %.1f dB（線 ≥ −7）" % m["harm_db"])
    add("W10 小スピーカー", m["small_drop"] >= -3.0, "小さなスピーカーの落ち %.1f dB（線 ≥ −3）" % m["small_drop"])
    add("W10 sub%", m["sub_pct"] <= 55.0, "40〜120 Hz %.0f%%（線 ≤ 55）" % m["sub_pct"])
    add("W10 2-5k", m["harsh_pct"] <= 45.0, "2〜5 kHz %.0f%%（線 ≤ 45）" % m["harsh_pct"])
    add("W10 >5k", m["high_pct"] <= 15.0, "5 kHz より上 %.0f%%（線 ≤ 15）" % m["high_pct"])
    return m, out


def rd(p):
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    return y.mean(axis=1), fs


def spec_corr(a, b, fs):
    n = 2048

    def sp(x):
        k = max(1, len(x) // n)
        x = np.concatenate([x, np.zeros(max(0, n - len(x)))])
        fr = [np.abs(np.fft.rfft(x[i * n:(i + 1) * n] * np.hanning(n))) ** 2 for i in range(max(1, min(k, 8))) if len(x[i * n:(i + 1) * n]) == n]
        s = np.mean(fr, axis=0)
        edges = np.geomspace(40, 12000, 33)
        fq = np.fft.rfftfreq(n, 1 / fs)
        return np.log10(np.array([s[(fq >= edges[i]) & (fq < edges[i + 1])].sum() + 1e-12 for i in range(32)]))
    return float(np.corrcoef(sp(a), sp(b))[0, 1])


def wave_corr(a, b):
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    c = np.correlate(a, b, mode="full") if n < 30000 else None
    if c is None:
        from scipy.signal import fftconvolve
        c = fftconvolve(a, b[::-1])
    return float(np.abs(c).max() / (math.sqrt(float(np.sum(a * a)) * float(np.sum(b * b))) + 1e-20))


def cross_set(M):
    """W5・W6・W7（音どうしの段）。M = name → 数"""
    out = []

    def add(item, ok, txt):
        out.append((item, bool(ok), txt))
    lo = {n: M[n]["file_low_db"] for n in M}
    if all(n in lo for n in SHOTS5):
        med = float(np.median([lo[n] for n in SHOTS5]))
        mx = max(lo[n] for n in SHOTS5)
        if "hit_dealt" in lo:
            add("W5", lo["hit_dealt"] >= med, "hit_dealt %.1f ≥ 主射撃の中央 %.1f" % (lo["hit_dealt"], med))
        if "hit_taken" in lo:
            add("W5", lo["hit_taken"] >= mx + 3, "hit_taken %.1f ≥ 主射撃の最大 %.1f + 3" % (lo["hit_taken"], mx))
        if "kill" in lo and "hit_dealt" in lo:
            add("W5", lo["kill"] >= lo["hit_dealt"] + 2, "kill %.1f ≥ hit_dealt %.1f + 2" % (lo["kill"], lo["hit_dealt"]))
        if "killed" in lo and "kill" in lo:
            add("W5", lo["killed"] >= lo["kill"], "killed %.1f ≥ kill %.1f" % (lo["killed"], lo["kill"]))
        order = SHOTS5 + (["decoy_shot"] if "decoy_shot" in lo else [])
        for a_, b_ in zip(order, order[1:]):
            add("W6 順", lo[a_] - lo[b_] >= 1.5, "%s %.1f − %s %.1f = %.1f dB（線 ≥ 1.5）" % (a_, lo[a_], b_, lo[b_], lo[a_] - lo[b_]))
        br = {n: M[n]["bright_pct"] for n in SHOTS5}
        add("W6 明るさ", br["shot_jammer"] == max(br.values()), "ジャマー %.0f%% が 5 役でいちばん高い（%s）" % (br["shot_jammer"], "・".join("%.0f" % br[n] for n in SHOTS5)))
        add("W6 明るさ", br["shot_defender"] == min(br.values()), "ディフェンダー %.0f%% がいちばん低い" % br["shot_defender"])
    non = [n for n in M if n not in ULT_HIT + ULT_GROW + ["killed"]]
    if non and all(n in M for n in ULT_HIT):
        mlo, mpu = max(M[n]["file_low_db"] for n in non), max(M[n]["file_punch_db"] for n in non)
        wl, wp = max(non, key=lambda n: M[n]["file_low_db"]), max(non, key=lambda n: M[n]["file_punch_db"])
        for n in ULT_HIT:
            add("W7 low", M[n]["file_low_db"] >= mlo + 2, "%s low %.1f ≥ %s %.1f + 2" % (n, M[n]["file_low_db"], wl, mlo))
            add("W7 punch", M[n]["file_punch_db"] >= mpu + 2, "%s punch %.1f ≥ %s %.1f + 2" % (n, M[n]["file_punch_db"], wp, mpu))
        ults = [n for n in ULT_HIT + ULT_GROW if n in M]
        add("W7 段", min(M[n]["file_lufs"] for n in ults) >= max(M[n]["file_lufs"] for n in non) - 0.05, "奥の手の最小 %.1f ≥ ほかの最大 %.1f LUFS" % (min(M[n]["file_lufs"] for n in ults), max(M[n]["file_lufs"] for n in non)))
    return out


def report(rows, cross, title):
    nf = sum(1 for _, _, res in rows for r in res if not r[1]) + sum(1 for r in cross if not r[1])
    lines = ["## %s" % title, "", "不合格 **%d**（音ごとの項目 + 音どうしの段）" % nf, "", "| 音 | 不合格 | 落ちた項目 |", "|---|---:|---|"]
    for name, _, res in rows:
        bad = [r for r in res if not r[1]]
        lines.append("| `%s` | %d / %d | %s |" % (name, len(bad), len(res), " ／ ".join("%s: %s" % (b[0], b[2]) for b in bad) or "—"))
    if cross:
        lines += ["", "| 音どうしの段 | 判定 | 数 |", "|---|---|---|"] + ["| %s | %s | %s |" % (c[0], "✅" if c[1] else "❌", c[2]) for c in cross]
    return nf, "\n".join(lines) + "\n"


def selftest():
    ok = True

    def chk(name, cond):
        nonlocal ok
        ok = ok and cond
        print("  %s %s" % ("✅" if cond else "❌", name))
    d1 = os.path.join(ROOT, "assets", "audio", "cc", "new")
    dr = os.path.join(ROOT, "assets", "audio", "cc", "ref2")
    for n in SHOTS5:
        y, fs = rd(os.path.join(d1, n + ".wav"))
        _, res = judge_one(n, y, fs)
        bad = [r[0] for r in res if not r[1]]
        chk("陰性対照: 第 1 段の %s は W1 で落ちる（落ちた: %s）" % (n, "・".join(bad[:6])), "W1 low" in bad and "W1 sub" in bad)
    y, fs = rd(os.path.join(dr, "heavy-frame-revolver-close-dry-report.wav"))
    _, res = judge_one("shot_operator", y, fs)
    d = {r[0]: r[1] for r in res}
    chk("陽性対照: リボルバーの録音は W1・W2 の punch を通る", d["W1 low"] and d["W1 sub"] and d["W2 punch"])
    _, res8 = judge_one("shot_assault", y, fs)
    d8 = {r[0]: r[1] for r in res8}
    chk("録音のまま（尾 360 ms）をアサルトの線で読むと W4 の尾 / 低音の尾 / W8 の +LU のどれかで落ちる（%s）" % "・".join(k for k, v in d8.items() if not v), (not d8["W4 尾"]) or (not d8["W4 低音の尾"]) or (not d8["W8 +LU"]))
    # 軽くした音（300 Hz より下を切る）
    z = W.band(y, fs, 300, None)[int(0.25 * fs): int(0.25 * fs) + len(y)]
    _, res = judge_one("shot_operator", z, fs)
    d = {r[0]: r[1] for r in res}
    chk("陰性対照: 300 Hz より下を切ると W1 で落ちる", not d["W1 low"] and not d["W1 sub"])
    # 濁らせた音（低い棚 +12 dB・低音の尾を伸ばす）= 連射で落ちる
    import xgear_sfx_render2 as R2
    lowz = W.band(y, fs, None, 200)[int(0.25 * fs): int(0.25 * fs) + len(y)]
    t = np.arange(len(y)) / fs
    mud = R2.shelf(y, 150, 12.0) + 2.0 * np.convolve(lowz, np.exp(-t[: int(0.4 * fs)] / 0.15), mode="full")[: len(y)] / fs * 40
    _, res = judge_one("shot_assault", mud, fs)
    d = {r[0]: r[1] for r in res}
    chk("陰性対照: 低音を盛って尾を伸ばすと 連射の谷 / 低音の尾 / sub の割合のどれかで落ちる（%s）" % "・".join(k for k, v in d.items() if not v),
        (not d["W8 谷"]) or (not d["W4 低音の尾"]) or (not d["W10 sub%"]))
    print("selftest: %s" % ("✅" if ok else "❌"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cands", action="store_true")
    ap.add_argument("--stage1", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--dir", default="")
    ap.add_argument("--specs", default=SPECS2)
    ap.add_argument("--only", default="")
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--title", default="")
    a = ap.parse_args()
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass
    if a.selftest:
        return selftest()
    only = set(x for x in a.only.split(",") if x)
    rows, cross, M = [], [], {}
    if a.stage1:
        d = os.path.join(ROOT, "assets", "audio", "cc", "new")
        for n in LINES:
            p = os.path.join(d, n + ".wav")
            if (only and n not in only) or not os.path.isfile(p):
                continue
            y, fs = rd(p)
            m, res = judge_one(n, y, fs)
            rows.append((n, m, res)); M[n] = m
        cross = cross_set(M)
        title = a.title or "第 1 段の音を第 2 段の線で（比べの土台）"
    else:
        import xgear_sfx_render2 as R2
        D = json.load(open(a.specs, encoding="utf-8"))
        for s in D["sounds"]:
            n = s["name"]
            if only and n not in only:
                continue
            if a.cands:
                for k in sorted(s["cands"]):
                    p = os.path.join(ROOT, "assets", "audio", "cc", "cand2", "%s__%s.wav" % (n, k))
                    if not os.path.isfile(p):
                        print("🔴 無い: %s" % p); return 1
                    y, fs = rd(p)
                    roles, rec = R2.n_layers(s["cands"][k])
                    m, res = judge_one(n, y, fs, roles, len(rec), s.get("jitter"))
                    rows.append(("%s__%s" % (n, k), m, res))
            else:
                d = a.dir or os.path.join(ROOT, "assets", "audio", "cc", "new2")
                p = os.path.join(d, n + ".wav")
                if not os.path.isfile(p):
                    print("🔴 無い: %s" % p); return 1
                y, fs = rd(p)
                roles, rec = R2.n_layers(s["cands"][s["pick"]])
                m, res = judge_one(n, y, fs, roles, len(rec), s.get("jitter"))
                nv = int(s.get("variants", 1))
                if n in SHOTS5 + ["hit_dealt", "hit_taken"]:
                    res.append(("W8 版", nv >= 3, "版 %d（線 = 3）" % nv))
                if nv > 1:
                    vs = [y] + [rd(os.path.join(d, n + sfx + ".wav"))[0] for sfx in R2.VAR_SUFFIX[1:nv]]
                    for i in range(len(vs)):
                        for j in range(i + 1, len(vs)):
                            rs, rw = spec_corr(vs[i], vs[j], fs), wave_corr(vs[i], vs[j])
                            res.append(("W8 版の相関", rs >= 0.90 and rw <= 0.80, "版 %d ↔ %d: スペクトル %.2f（線 ≥ 0.90）・波形 %.2f（線 ≤ 0.80）" % (i, j, rs, rw)))
                    for i, v in enumerate(vs[1:], 1):
                        _, rv = judge_one(n, v, fs, roles, len(rec), s.get("jitter"))
                        for r in rv:
                            if not r[1]:
                                res.append(("版 %d の %s" % (i, r[0]), False, r[2]))
                rows.append((n, m, res)); M[n] = m
        if not a.cands:
            cross = cross_set(M)
        title = a.title or ("候補" if a.cands else "第 2 段の音")
    nf, txt = report(rows, cross, title)
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)
    if a.json:
        json.dump({"fails": nf, "rows": [{"name": n, "m": {k: v for k, v in m.items() if not isinstance(v, list)}, "res": res} for n, m, res in rows], "cross": cross},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
