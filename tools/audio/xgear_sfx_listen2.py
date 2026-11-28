# -*- coding: utf-8 -*-
"""音の第 2 段: Ric が聴く用のフォルダと、出来事の表を作る。

  py -3 -X utf8 tools/audio/xgear_sfx_listen2.py [--out-dir tools/look/beta/sfx2/final]
  聴く用 = assets/audio/cc/listen/stage2/（git の外・前の聴く用 assets/audio/cc/listen/*.wav〔前の合成 → 第 1 段〕は触らない）:
     NN_<名前>_1_stage1.wav → NN_<名前>_2_stage2.wav（→ _3_stage2_b.wav・_4_stage2_c.wav = 版）。番号 = 聴く順（影響度の高い順 = specs2 の listen_first = xgear.CCSoundAB 3 と同じ）。
     🔴 大きさは試合と同じ（ファイル × 設定の既定の音量 0.8）。第 2 段だけの音（面の着弾・連射の始めと終わり）は _2_stage2 だけ。
     連射する音には 3 秒の連射（役の速さ・高さと音量の揺らし・版を順に）も置く: NN_<名前>_9_train_stage1.wav・_9_train_stage2.wav
  出来事の表 = <out-dir>/event_table.md（音ごとに「どの出来事の何 ms に合わせたか」= VFX ができた後に合わせ直す回 C-360 の土台）・sound_table.md（数）
"""
import argparse
import json
import os
import shutil
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge2 as J  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

D1 = os.path.join(ROOT, "assets", "audio", "cc", "new")
D2 = os.path.join(ROOT, "assets", "audio", "cc", "new2")
OUT = os.path.join(ROOT, "assets", "audio", "cc", "listen", "stage2")
VOL = 0.8


def rd(p):
    y, fs = sf.read(p, dtype="float64", always_2d=True)
    return y.mean(axis=1), fs


def wr(p, y, fs):
    sf.write(p, np.clip(y * VOL, -1, 1), fs, subtype="PCM_16")


def train_wave(vs, fs, rate, pitch_pct, vol_db, sec=3.0, seed=3):
    rng = np.random.default_rng(seed)
    out = np.zeros(int((sec + 1.0) * fs))
    last = -1
    for i in range(int(sec * rate)):
        k = int(rng.integers(len(vs)))
        if len(vs) > 1 and k == last:
            k = (k + 1) % len(vs)
        last = k
        z = W.pitch_shift(vs[k], rng.uniform(-pitch_pct, pitch_pct)) * 10 ** (rng.uniform(-vol_db, vol_db) / 20)
        s = int(i / rate * fs)
        out[s:s + len(z)] += z[: len(out) - s]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "tools", "look", "beta", "sfx2", "final"))
    a = ap.parse_args()
    D = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json"), encoding="utf-8"))
    S1 = {s["name"]: s for s in json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["sounds"]}
    by = {s["name"]: s for s in D["sounds"]}
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    os.makedirs(a.out_dir, exist_ok=True)
    nfile = 0
    ET = ["# 出来事の表 — 音の第 2 段（芯の音 37 個・聴く順）", "",
          "- 音ごとに「どの出来事の何 ms に合わせたか」。頭 = 出来事から鳴らし始めるまで（UE が遅らせる）/ 溜め = コードの溜め（出来事が溜めの始まりの音）/ 前打ち = 前打ちから本体までの間（お手本の見えの溜め）/ 山 = 10 ms の大きさの最大の位置（測った数）。",
          "- 🔴 VFX は作っていない（今の見た目は仮）= VFX ができた後に、この表の頭・前打ち・長さを合わせ直す回が要る（docs/59 C-360）。設計の数を直して `py -3 -X utf8 tools/audio/xgear_sfx_render2.py --only <名前>` で書き出し直せる。頭の位置はビルドなしで `xgear.CCSfxP \"名前.head=秒\"`。", "",
          "| # | 名前 | 日本語の名 | 鳴らすコードの出来事 | 頭 ms | 溜め ms | 前打ち ms | 長さ ms（第 1 段 → 第 2 段）| 山 ms | 連射 発/秒 | 距離 近〜遠 m | 版 |", "|---:|---|---|---|---:|---:|---:|---|---:|---:|---|---:|"]
    ST = ["# 音の表 — 音の第 2 段（芯の音 37 個・第 1 段 → 第 2 段）", "", "- 形 = −20 LUFS(K) に揃えた数 / 段 = ファイルのまま。数の意味 = `tools/look/beta/sfx2/CRITERIA2.md` §1。", "",
          "| # | 名前 | 大きさ LUFS | 真の最大でない最大 dBFS | 形 low_db | 形 sub_db | 形 punch | t20 ms | 低音の尾 ms | 段 low_db | 段 punch | 層（役）| 録音の層 | 残した候補 |", "|---:|---|---|---|---|---|---|---|---|---|---|---|---:|---|"]
    import xgear_sfx_render2 as R2
    for i, n in enumerate(D["listen_first"], 1):
        s = by[n]
        y2, fs = rd(os.path.join(D2, n + ".wav"))
        vs = [y2] + [rd(os.path.join(D2, n + sfx + ".wav"))[0] for sfx in R2.VAR_SUFFIX[1:int(s.get("variants", 1))]]
        p1 = os.path.join(D1, n + ".wav")
        y1 = rd(p1)[0] if os.path.isfile(p1) else None
        if y1 is not None:
            wr(os.path.join(OUT, "%02d_%s_1_stage1.wav" % (i, n)), y1, fs); nfile += 1
        wr(os.path.join(OUT, "%02d_%s_2_stage2.wav" % (i, n)), y2, fs); nfile += 1
        for k, v in enumerate(vs[1:], 3):
            wr(os.path.join(OUT, "%02d_%s_%d_stage2_%s.wav" % (i, n, k, "bc"[k - 3])), v, fs); nfile += 1
        if s.get("rate_hz"):
            j = s.get("jitter") or {}
            if y1 is not None:
                j1 = S1[n].get("jitter") or {}
                wr(os.path.join(OUT, "%02d_%s_9_train_stage1.wav" % (i, n)), train_wave([y1], fs, s["rate_hz"], float(j1.get("pitch_pct", 0)), float(j1.get("vol_db", 0))), fs); nfile += 1
            wr(os.path.join(OUT, "%02d_%s_9_train_stage2.wav" % (i, n)), train_wave(vs, fs, s["rate_hz"], float(j.get("pitch_pct", 0)), float(j.get("vol_db", 0))), fs); nfile += 1
        f2, m2 = W.measure(y2, fs, n), W.measure(J.norm(y2, fs), fs, n)
        if y1 is not None:
            f1, m1 = W.measure(y1, fs, n), W.measure(J.norm(y1, fs), fs, n)
        w = s.get("world") or {}
        ET.append("| %d | `%s` | %s | %s | %s | %s | %s | %s → %.0f | %.0f | %s | %s | %d |" % (
            i, n, s["label"], s.get("event", ""), s.get("head_ms", 0), s.get("windup_ms", 0), s.get("pre_ms", 0), ("%.0f" % f1["dur_ms"]) if y1 is not None else "（無い）", f2["dur_ms"], f2["peak_at_ms"],
            s.get("rate_hz", "—"), ("%s〜%s" % (w.get("near_m"), w.get("far_m"))) if w else "自機", int(s.get("variants", 1))))

        def ab(k, fmt="%.1f", src1=None, src2=None):
            v2 = fmt % src2[k]
            return ("%s → **%s**" % (fmt % src1[k], v2)) if y1 is not None else ("— → **%s**" % v2)
        roles, rec = R2.n_layers(s["cands"][s["pick"]])
        ST.append("| %d | `%s` | %s | %s | %s | %s | %s | %s | %s | %s | %s | %d（%s）| %d | %s |" % (
            i, n, ab("lufs", "%.1f", f1 if y1 is not None else None, f2), ab("peak_db", "%.1f", f1 if y1 is not None else None, f2), ab("low_db", "%.1f", m1 if y1 is not None else None, m2),
            ab("sub_db", "%.1f", m1 if y1 is not None else None, m2), ab("punch_db", "%.1f", m1 if y1 is not None else None, m2), ab("t20_ms", "%.0f", m1 if y1 is not None else None, m2),
            ab("low_t20_ms", "%.0f", m1 if y1 is not None else None, m2), ab("low_db", "%.1f", f1 if y1 is not None else None, f2), ab("punch_db", "%.1f", f1 if y1 is not None else None, f2),
            len(roles), "/".join(sorted(set(roles), key=roles.index)), len(rec), s["pick"]))
    open(os.path.join(a.out_dir, "event_table.md"), "w", encoding="utf-8").write("\n".join(ET) + "\n")
    open(os.path.join(a.out_dir, "sound_table.md"), "w", encoding="utf-8").write("\n".join(ST) + "\n")
    print("[SFX2-LISTEN] ✅ 聴く用 %d 個 → %s ｜ 表 → %s（event_table.md・sound_table.md）" % (nfile, os.path.relpath(OUT, ROOT), os.path.relpath(a.out_dir, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
