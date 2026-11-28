# -*- coding: utf-8 -*-
"""音の第 3 段（docs/78 §5z-5・Ric 2026-11-29）の診断 = 基準 v3 の線を引く前の数（作る前に 1 回・後から動かさない）。

測る物（全部 tools/audio/xgear_sfx_weight.py の measure と同じ物差し・「形」= −20 LUFS(K) に揃えた数）:
  1. 第 2 段の芯の音 37 個（assets/audio/cc/new2/）= 敵対役の基準の穴 12 件の数（低音の尾・尾の力・純音・帯・小さなスピーカー）
  2. 第 1 段のままの 42 個（assets/audio/cc/new/）= 第 3 段で作り直す残りの音
  3. 陽性対照（Lumina の録音のまま・assets/audio/cc/ref3/ = xgear_sfx_raw.py で書き出し直せる）
  4. 役の雛形（主射撃 5 + 当てた・面・被弾・撃破）= 300 Hz より下の重心・頭の 60 ms の包絡の相関・低音の倍音の幅
  5. 環境のループ（第 1 段の 4 つ + 飛行・灯 + 陽性対照のループ）= 大きさの揺れ・400 ms の跳び・目立つ粒の数・帯・継ぎ目

使い方: py -3 -X utf8 tools/audio/xgear_sfx_diag3.py --md tools/look/beta/sfx3/diag/DIAG3_numbers.md --json tools/look/beta/sfx3/diag/diag3.json
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402
from xgear_sfx_measure import kweight  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

KEYS = ["dur_ms", "lufs", "low_db", "sub_db", "punch_db", "rise_ms", "t20_ms", "low_t20_ms", "tail_pct", "pure", "sweep_oct", "flat",
        "bright_pct", "harm_db", "small_drop", "sub_pct", "bands20", "band_top_hz"]


def load(p):
    y, fs = sf.read(p, always_2d=False)
    if y.ndim > 1:
        y = y.mean(axis=1)
    return y.astype(np.float64), fs


def shape(y, fs):
    lu = W.lufs_k(y, fs)
    return y * 10 ** ((-20.0 - lu) / 20.0) if np.isfinite(lu) else y, lu


def low_centroid(y, fs):
    n = 1 << 16
    Y = np.abs(np.fft.rfft(y[:n] * np.hanning(min(len(y), n)), n=n)) ** 2 if len(y) <= n else np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    f = np.fft.rfftfreq(n if len(y) <= n else len(y), 1.0 / fs)
    m = (f >= 40) & (f <= 300)
    return float((Y[m] * f[m]).sum() / max(1e-30, Y[m].sum()))


def head_env(y, fs, ms=60):
    a = np.abs(y)
    i0 = int(np.argmax(a > 0.05 * a.max())) if a.max() > 0 else 0
    seg = y[i0:i0 + int(ms / 1000.0 * fs)]
    w = max(1, int(0.001 * fs))
    e = np.array([np.sqrt(np.mean(seg[k:k + w] ** 2)) for k in range(0, max(1, len(seg) - w), w)])
    return 20 * np.log10(e + 1e-9)


def one(p):
    y, fs = load(p)
    yn, lu = shape(y, fs)
    m = W.measure(yn, fs)
    r = {k: (float(m[k]) if isinstance(m.get(k), (int, float, np.floating, np.integer)) else m.get(k)) for k in KEYS if k in m}
    r["lufs_file"] = float(lu)
    mf = W.measure(y, fs)
    r["file_low_db"] = float(mf["low_db"])
    r["file_punch_db"] = float(mf["punch_db"])
    r["low_centroid_hz"] = low_centroid(yn, fs)
    od = m.get("oct_db")
    r["oct_db"] = [float(v) for v in od] if hasattr(od, "__len__") else od
    return r


def amb(p):
    y, fs = load(p)
    k = kweight(y, fs)

    def lu(z):
        return -0.691 + 10 * np.log10(np.mean(z ** 2) + 1e-20)
    w = int(0.4 * fs)
    st = np.array([lu(k[i:i + w]) for i in range(0, len(k) - w, w // 2)])
    yy = np.concatenate([y, y])  # 継ぎ目を跨ぐ跳びも数える
    kk = kweight(yy, fs)
    st2 = np.array([lu(kk[i:i + w]) for i in range(0, len(kk) - w, w // 2)])
    w10 = int(0.01 * fs)
    e = np.array([np.sqrt(np.mean(y[i:i + w10] ** 2)) for i in range(0, len(y) - w10, w10)])
    ed = 20 * np.log10(e + 1e-9)
    med = np.median(ed)
    tr = float(np.sum((ed[1:] > med + 15) & (ed[:-1] <= med + 15)) / (len(y) / fs / 60.0))
    Y = np.abs(np.fft.rfft(y)) ** 2
    f = np.fft.rfftfreq(len(y), 1.0 / fs)
    tot = Y.sum()
    seam = float(abs(y[0] - y[-1]) / (np.mean(np.abs(np.diff(y))) + 1e-12))
    return {"lufs": float(lu(k)), "st400_std_db": float(np.std(st)), "step400_db": float(np.max(np.abs(np.diff(st2)))),
            "salient_per_min": tr, "low250_pct": float(Y[f < 250].sum() / tot * 100), "k2_5_pct": float(Y[(f >= 2000) & (f <= 5000)].sum() / tot * 100),
            "hi5k_pct": float(Y[f > 5000].sum() / tot * 100), "centroid_hz": float((Y * f).sum() / tot), "seam_ratio": seam, "dur_s": len(y) / fs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", default="")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    s1 = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))
    s2 = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json"), encoding="utf-8"))
    core = [x["name"] for x in s2["sounds"]]
    rest = [x for x in s1["sounds"] if x["name"] not in core]
    out = {"core2": {}, "rest1": {}, "ref3": {}, "amb": {}, "template": {}}
    for n in core:
        out["core2"][n] = one(os.path.join(ROOT, "assets", "audio", "cc", "new2", n + ".wav"))
    for x in rest:
        p = os.path.join(ROOT, "assets", "audio", "cc", "new", x["name"] + ".wav")
        r = one(p)
        r.update({"group": x.get("group"), "lang": x.get("lang"), "target_lufs": x.get("target_lufs"), "loop": bool(x.get("loop")),
                  "layers": len((x.get("design") or {}).get("layers", [])) if isinstance(x.get("design"), dict) else None})
        out["rest1"][x["name"]] = r
        if x.get("loop"):
            out["amb"]["stage1:" + x["name"]] = amb(p)
    for p in sorted(glob.glob(os.path.join(ROOT, "assets", "audio", "cc", "ref3", "*.wav"))):
        n = os.path.basename(p)[:-4]
        if n.endswith("-loop"):
            out["amb"]["ref3:" + n] = amb(p)
        else:
            out["ref3"][n] = one(p)
    shots = ["shot_defender", "shot_operator", "shot_assault", "shot_support", "shot_jammer"]
    env = {}
    for n in shots + ["decoy_shot", "hit_dealt", "hit_surface", "hit_taken", "kill"]:
        y, fs = load(os.path.join(ROOT, "assets", "audio", "cc", "new2", n + ".wav"))
        yn, _ = shape(y, fs)
        env[n] = head_env(yn, fs)
    pairs = {}
    for i, a1 in enumerate(shots):
        for b1 in shots[i + 1:]:
            L = min(len(env[a1]), len(env[b1]))
            pairs[a1 + "~" + b1] = float(np.corrcoef(env[a1][:L], env[b1][:L])[0, 1])
    harm = [out["core2"][n]["harm_db"] for n in shots]
    out["template"] = {"low_centroid_hz": {n: out["core2"][n]["low_centroid_hz"] for n in shots + ["decoy_shot", "hit_dealt", "hit_surface", "hit_taken", "kill"]},
                       "head_env_corr": pairs, "harm_spread_db": float(max(harm) - min(harm))}
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    L = ["# 第 3 段の診断の数（基準 v3 の線の元・作る前）", "", "- 道具 = `tools/audio/xgear_sfx_diag3.py`（物差し = `xgear_sfx_weight.py`）。「形」= −20 LUFS(K) に揃えた数・file_* = ファイルのまま。", ""]

    def tab(title, rows, keys):
        L.append("## " + title)
        L.append("")
        L.append("| 名前 | " + " | ".join(keys) + " |")
        L.append("|---|" + "---:|" * len(keys))
        for n, r in rows.items():
            L.append("| `%s` | %s |" % (n, " | ".join(("%.2f" % r[k]) if isinstance(r.get(k), float) else str(r.get(k)) for k in keys)))
        L.append("")
    k1 = ["lufs_file", "file_low_db", "low_db", "sub_db", "punch_db", "rise_ms", "t20_ms", "low_t20_ms", "tail_pct", "pure", "sweep_oct", "harm_db", "small_drop", "sub_pct", "low_centroid_hz"]
    tab("1. 第 2 段の芯の音（new2）", out["core2"], k1)
    tab("2. 第 1 段のままの音（new）", out["rest1"], ["group", "lang", "layers"] + k1)
    tab("3. 陽性対照（Lumina の録音のまま・ref3）", out["ref3"], k1)
    tab("5. 環境のループ", out["amb"], ["lufs", "st400_std_db", "step400_db", "salient_per_min", "low250_pct", "k2_5_pct", "hi5k_pct", "centroid_hz", "seam_ratio", "dur_s"])
    L.append("## 4. 役の雛形（第 2 段）")
    L.append("")
    for n, v in out["template"]["low_centroid_hz"].items():
        L.append("- 300 Hz より下の重心 `%s` = %.0f Hz" % (n, v))
    for k, v in out["template"]["head_env_corr"].items():
        L.append("- 頭の 60 ms の包絡の相関 %s = %.3f" % (k, v))
    L.append("- 主射撃 5 つの低音の倍音（harm_db）の幅 = %.2f dB" % out["template"]["harm_spread_db"])
    if a.md:
        os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
        open(a.md, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("core2 %d・rest1 %d・ref3 %d・amb %d" % (len(out["core2"]), len(out["rest1"]), len(out["ref3"]), len(out["amb"])))


if __name__ == "__main__":
    main()
