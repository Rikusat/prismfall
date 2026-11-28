# -*- coding: utf-8 -*-
"""連射の始めと終わりを重ねた谷の深さ（音の第 2 段・批評 第 2 ラウンドの役 B 11 を測る）。

W8 の機械の線（谷の深さ ≥ 14 dB = 6 発/秒より速い・≥ 20 dB = 遅い）は、今まで「弾だけの連射」で測っていた。
UE は連射する 2 役（アサルト・サポート）で、1 発目と同じ刻みに溜めの唸りを鳴らし、撃ち終わりの待ちの後に放電の尾を鳴らす
（XGearCCSound.cpp の NoteOwnShot・TickShotTail = 待ち = xgear.CCSfxTailK 1.6 × 連射の間・唸りは前の弾から xgear.CCSfxSpinGap 0.6 秒の後）。
プレイヤーが聞くのは重ねた形 = 同じ線をその形に当てる（線は動かさない・測る形を足すだけ）。

  py -3 -X utf8 tools/audio/xgear_sfx_burst2.py [--dir assets/audio/cc/new2] [--md out.md] [--json out.json] [--tail-cut 0.04] [--selftest]
場面（役ごと）:
  始め  = 唸り（t = 0）+ 弾 1.5 秒。唸りが鳴っている間の谷（間ごと）の最小と中央 / 唸りの後の谷の中央 / 唸りなしの同じ連射（対照）
  撃ち直し = 1 秒撃つ → 待ちの後に尾 → 尾の始まりから d 秒で撃ち直す（d = 0.05・0.10・0.15 秒 = 唸りは鳴らない = 前の弾から 0.6 秒より前）。
          撃ち直しの最初の 4 つの間の谷の最小。--tail-cut S = UE が撃ち直しの 1 発目で尾を S 秒で消す形（0 = 消さない = 今の UE）
揺らし = UE の表と同じ（弾 = 高さ ±pitch・音量 −vol〜0 dB / 唸りと尾も表の値）・種 7。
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

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

FS = 44100
# UE の表（XGearCCSoundGen.h の第 2 段の揺らし = Pitch2 %・Vol2 dB）と連射の速さ（XGearCC::Weapons の Interval）
ROLES = {
    "assault": {"rate": 8.0, "shot": (4.0, 1.0), "spin": (2.0, 0.5), "tail": (3.0, 1.0)},
    "support": {"rate": 6.0, "shot": (3.0, 1.0), "spin": (2.0, 0.5), "tail": (3.0, 1.0)},
}
TAIL_K = 1.6      # xgear.CCSfxTailK
LINE_FAST = 14.0  # W8: 6 発/秒より速い（6 を含む = judge2 と同じ）
LINE_SLOW = 20.0


def load(p):
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    assert fs == FS, (p, fs)
    return y.mean(axis=1)


def place(out, z, t):
    s = int(round(t * FS))
    if s >= len(out):
        return
    e = min(len(out), s + len(z))
    out[s:e] += z[: e - s]


def jit(y, rng, pv):
    pitch, vol = pv
    return W.pitch_shift(y, rng.uniform(-pitch, pitch)) * 10 ** (rng.uniform(-vol, 0.0) / 20)


def low_flow(out):
    pad = int(0.25 * FS)
    low = W.band(out, FS, None, 300)[pad:pad + len(out)]
    return 20 * np.log10(np.maximum(W.rms_flow(low, FS, 0.010), 1e-4))


def depths(fl, t0, rate, k):
    """t0 から始まる k 個の間（1 発目と 2 発目の間 = 0 番）の谷の深さ。10 ms のコマ。"""
    per = 100.0 / rate
    res = []
    for i in range(k):
        a = int(round(t0 * 100 + i * per))
        b = int(round(t0 * 100 + (i + 1) * per)) + 1
        seg = fl[a:b]
        if len(seg) >= 3:
            res.append(float(seg.max() - seg.min()))
    return res


def scene_start(shots, spin, cfg, rng, with_spin=True, sec=1.5):
    rate = cfg["rate"]
    n = int(sec * rate)
    out = np.zeros(int((sec + 1.0) * FS))
    if with_spin:
        place(out, jit(spin, rng, cfg["spin"]), 0.0)
    for i in range(n):
        place(out, jit(shots[i % len(shots)], rng, cfg["shot"]), i / rate)
    fl = low_flow(out)
    d = depths(fl, 0.0, rate, n - 1)
    spin_ms = len(spin) / FS
    k_spin = max(1, int(math.ceil(spin_ms * rate)))   # 唸りが重なる間の数
    return d[:k_spin], d[k_spin:]


def scene_refire(shots, tail, cfg, rng, d_sec, cut_s):
    rate = cfg["rate"]
    n1 = int(1.0 * rate)
    t_last = (n1 - 1) / rate
    t_tail = t_last + TAIL_K / rate
    t_re = t_tail + d_sec
    n2 = 6
    out = np.zeros(int((t_re + n2 / rate + 1.0) * FS))
    for i in range(n1):
        place(out, jit(shots[i % len(shots)], rng, cfg["shot"]), i / rate)
    z = jit(tail, rng, cfg["tail"]).copy()
    if cut_s > 0:
        k0 = int(round(d_sec * FS))
        k1 = k0 + int(round(cut_s * FS))
        if k0 < len(z):
            ramp = np.linspace(1.0, 0.0, max(1, min(len(z), k1) - k0))
            z[k0:k0 + len(ramp)] *= ramp
            z[k0 + len(ramp):] = 0.0
    place(out, z, t_tail)
    for i in range(n2):
        place(out, jit(shots[(n1 + i) % len(shots)], rng, cfg["shot"]), t_re + i / rate)
    fl = low_flow(out)
    return depths(fl, t_re, rate, 4)


def run(dirp, cut_s, seeds=(7, 8, 9)):
    R = {}
    for role, cfg in ROLES.items():
        shots = [load(os.path.join(dirp, "shot_%s%s.wav" % (role, s))) for s in ("", "_b", "_c") if os.path.isfile(os.path.join(dirp, "shot_%s%s.wav" % (role, s)))]
        spin = load(os.path.join(dirp, "shot_spin_%s.wav" % role))
        tail = load(os.path.join(dirp, "shot_tail_%s.wav" % role))
        line = LINE_FAST if cfg["rate"] >= 6 else LINE_SLOW
        a_spin, a_after, a_ctl = [], [], []
        re = {d: [] for d in (0.05, 0.10, 0.15)}
        re0 = {d: [] for d in (0.05, 0.10, 0.15)}
        for sd in seeds:
            sp, af = scene_start(shots, spin, cfg, np.random.default_rng(sd), True)
            ct, ct2 = scene_start(shots, spin, cfg, np.random.default_rng(sd), False)
            a_spin += sp
            a_after += af
            a_ctl += ct + ct2
            for d in re:
                re[d] += scene_refire(shots, tail, cfg, np.random.default_rng(sd), d, cut_s)
                re0[d] += scene_refire(shots, tail, cfg, np.random.default_rng(sd), d, 0.0) if cut_s > 0 else []
        R[role] = {
            "rate": cfg["rate"], "line": line, "versions": len(shots), "spin_ms": round(len(spin) / FS * 1000, 1), "tail_ms": round(len(tail) / FS * 1000, 1),
            "start_spin_min": round(min(a_spin), 1), "start_spin_med": round(float(np.median(a_spin)), 1),
            "start_after_med": round(float(np.median(a_after)), 1) if a_after else None,
            "control_med": round(float(np.median(a_ctl)), 1), "control_min": round(min(a_ctl), 1),
            "refire_min": {str(d): round(min(v), 1) for d, v in re.items()},
            "refire_min_nocut": {str(d): round(min(v), 1) for d, v in re0.items()} if cut_s > 0 else None,
            "cut_s": cut_s,
        }
        R[role]["ok_start"] = R[role]["start_spin_min"] >= line
        R[role]["ok_refire"] = min(R[role]["refire_min"].values()) >= line
    return R


def md(R, title):
    L = ["# %s" % title, "",
         "- 谷の深さ = 300 Hz より下の 10 ms の大きさの、1 発の間の最大 − 最小（W8 と同じ測り）。種 3 つ（7・8・9）の全部の間の最小。線 = %.0f dB（6 発/秒以上）。" % LINE_FAST,
         "- 始め = 唸り（t = 0）+ 弾 1.5 秒 / 撃ち直し = 1 秒撃つ → 待ち（1.6 × 間）の後に尾 → 尾の始まりから d 秒で撃ち直す（唸りは鳴らない）。", "",
         "| 役 | 発/秒 | 線 | 唸り ms | 唸りの間の谷 最小 / 中央 | 唸りの後の谷 中央 | 唸りなし（対照）最小 / 中央 | 尾 ms | 撃ち直しの谷の最小 d = 0.05 / 0.10 / 0.15 秒 | 尾を消す | 合否 |",
         "|---|---:|---:|---:|---|---:|---|---:|---|---|---|"]
    for role, r in R.items():
        rm = r["refire_min"]
        nc = r.get("refire_min_nocut")
        rtxt = " / ".join("%.1f" % rm[k] for k in ("0.05", "0.1", "0.15"))
        if nc:
            rtxt += "（消さない時 %s）" % " / ".join("%.1f" % nc[k] for k in ("0.05", "0.1", "0.15"))
        L.append("| %s | %.0f | %.0f | %.0f | **%.1f** / %.1f | %s | %.1f / %.1f | %.0f | **%s** | %s | %s |" % (
            role, r["rate"], r["line"], r["spin_ms"], r["start_spin_min"], r["start_spin_med"], "—" if r["start_after_med"] is None else "%.1f" % r["start_after_med"],
            r["control_min"], r["control_med"], r["tail_ms"], rtxt, ("%.0f ms" % (r["cut_s"] * 1000)) if r["cut_s"] > 0 else "消さない",
            ("✅" if r["ok_start"] else "🔴 始め") + ("・✅" if r["ok_refire"] else "・🔴 撃ち直し")))
    return "\n".join(L) + "\n"


def selftest():
    """陰性対照 = 低音の続く唸り（谷を埋める）は落ち、低音の無い唸りは通る。尾を消すと撃ち直しの谷が戻る。"""
    rng = np.random.default_rng(1)
    t = np.arange(int(0.18 * FS)) / FS
    shot = np.sin(2 * math.pi * 70 * t) * np.exp(-t / 0.012) + 0.3 * rng.standard_normal(len(t)) * np.exp(-t / 0.004)
    shot /= np.abs(shot).max()
    tt = np.arange(int(0.32 * FS)) / FS
    spin_low = 0.3 * np.sin(2 * math.pi * 120 * tt)
    spin_hi = 0.3 * np.sin(2 * math.pi * 1500 * tt)
    cfg = ROLES["assault"]
    a, _ = scene_start([shot], spin_low, cfg, np.random.default_rng(7))
    b, _ = scene_start([shot], spin_hi, cfg, np.random.default_rng(7))
    tail = 0.3 * np.sin(2 * math.pi * 90 * np.arange(int(0.4 * FS)) / FS)
    c = scene_refire([shot], tail, cfg, np.random.default_rng(7), 0.10, 0.0)
    d = scene_refire([shot], tail, cfg, np.random.default_rng(7), 0.10, 0.04)
    ok = min(a) < LINE_FAST <= min(b) and min(c) < LINE_FAST <= min(d)
    print("[SFX2-BURST] 自己検査 %s: 低い唸り %.1f dB（落ちる）・高い唸り %.1f dB（通る）・尾を消さない %.1f dB（落ちる）・消す %.1f dB（通る）" % (
        "✅" if ok else "🔴", min(a), min(b), min(c), min(d)))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(ROOT, "assets", "audio", "cc", "new2"))
    ap.add_argument("--tail-cut", type=float, default=0.0)
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    ap.add_argument("--title", default="連射の始めと終わりを重ねた谷の深さ")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    R = run(a.dir, a.tail_cut)
    txt = md(R, a.title)
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8", newline="\n").write(txt)
    if a.json:
        json.dump(R, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 0 if all(r["ok_start"] and r["ok_refire"] for r in R.values()) else 2


if __name__ == "__main__":
    sys.exit(main())
