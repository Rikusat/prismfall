# -*- coding: utf-8 -*-
"""聴き比べのラン（xgear.CCSoundAB 1 + xgear.CCSfxRec）の出口の録音を、1 組ずつ切り分けて、書き出した WAV と大きさを突き合わせる
（同じ量を 2 通りで測る = UE の中で鳴った大きさ ↔ ファイルの大きさ × 設定の音量）。

  py -3 -X utf8 tools/audio/xgear_sfx_abcheck.py <UE のログ> <録音の WAV> [--md 出力]
読む物: ログの [CC-SOUND-REC] 録り始め・[CC-SOUND-AB] の各行（壁の時計）。
出す物: 音ごとに 録った大きさ（LUFS(K)）・期待（ファイル × 0.8）・差・録った最大・録音の中のクリップ・組の間の静けさ（他の音が混ざっていないか）。
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight  # noqa: E402

TS = re.compile(r"^\[(\d{4})\.(\d\d)\.(\d\d)-(\d\d)\.(\d\d)\.(\d\d):(\d{3})\]")


def wall(line):
    m = TS.match(line)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = map(int, m.groups())
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000)


def lufs_k(x, fs):
    if len(x) < int(0.01 * fs):
        return None
    ab = np.abs(x)
    on = np.nonzero(ab >= 1e-3)[0]
    if len(on) == 0:
        return None
    k = kweight(x, fs)[on[0]:on[-1] + 1]
    return -0.691 + 10 * math.log10(max(float(np.mean(k ** 2)), 1e-20))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("wav")
    ap.add_argument("--md")
    ap.add_argument("--vol", type=float, default=0.8, help="設定の既定の音量（全体 0.8 × 効果 / 知らせ 1.0）")
    a = ap.parse_args()
    L = open(a.log, encoding="utf-8", errors="replace").read().splitlines()
    t0 = next((wall(l) for l in L if "[CC-SOUND-REC] 録り始め" in l), None)
    if t0 is None:
        print("🔴 録り始めの行が無い"); return 1
    ev = []
    for l in L:
        if "[CC-SOUND-AB] 聴き比べ " not in l or "▶" not in l:
            continue
        m = re.search(r"聴き比べ (\d+) / (\d+)\s+(\w+)（", l)
        if not m:
            continue
        kind = "old_none" if "前の音 = 無し" in l else ("old" if "▶ 前の音" in l else "new")
        ev.append(((wall(l) - t0).total_seconds(), int(m.group(1)), m.group(3), kind))
    y, fs = sf.read(a.wav, dtype="float64", always_2d=True)
    mono = y.mean(axis=1)
    clip = int(np.sum(np.abs(y) >= 0.999))
    specs = {s["name"]: s for s in json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))["sounds"]}
    rows = []
    for i, (t, idx, name, kind) in enumerate(ev):
        if kind == "old_none":
            continue
        t1 = ev[i + 1][0] if i + 1 < len(ev) else t + 4.0
        seg = mono[int(max(0, t) * fs): int(min(len(mono) / fs, t1) * fs)]
        a0 = int(max(0.0, t - 0.3) * fs)   # 🔴 重ね合わせは 0.3 秒手前から探す（録り始めの音の側のずれで、頭が区間の手前に出ることがある）
        segw = mono[a0: int(min(len(mono) / fs, t1) * fs)]
        lk = lufs_k(seg, fs)
        pk = 20 * math.log10(max(float(np.abs(seg).max()) if len(seg) else 0.0, 1e-9))
        src = os.path.join(ROOT, "assets", "audio", "cc", "new" if kind == "new" else "old", name + ".wav")
        exp = None
        if kind == "new" and os.path.exists(src):
            z, zfs = sf.read(src, dtype="float64", always_2d=True)
            z = z.mean(axis=1) * a.vol
            exp = lufs_k(z if not specs[name].get("loop") else z[: int(3.0 * zfs)], zfs)
        elif kind == "old":
            # 前の音 = 聴き比べは前の版がその出来事に鳴らした音（old_as の倍率込み）
            oa = specs[name].get("old_as")
            on = oa["name"] if oa else name
            og = float(oa["gain"]) if oa else 1.0
            p = os.path.join(ROOT, "assets", "audio", "cc", "old", on + ".wav")
            if os.path.exists(p):
                z, zfs = sf.read(p, dtype="float64", always_2d=True)
                exp = lufs_k(z.mean(axis=1) * og, zfs)
        # 🔴 2 通り目 = 波形の重ね合わせ（元の WAV を録音の区間に当てて、いちばん合う位置の最小二乗の倍率）= 区間の中の小さな音に引きずられない
        fit = lag = None
        if os.path.exists(src) or kind == "old":
            from scipy.signal import resample_poly, correlate
            sp_ = src if kind == "new" else os.path.join(ROOT, "assets", "audio", "cc", "old", (specs[name].get("old_as") or {}).get("name", name) + ".wav")
            if os.path.exists(sp_) and len(seg) > 0:
                z, zfs = sf.read(sp_, dtype="float64", always_2d=True)
                z = resample_poly(z.mean(axis=1), fs, zfs)
                if specs[name].get("loop"):
                    z = z[: int(2.0 * fs)]
                if kind == "new":
                    z = z * a.vol
                else:
                    z = z * float((specs[name].get("old_as") or {}).get("gain", 1.0))
                if len(segw) > len(z) + 1:
                    c = correlate(segw, z, mode="valid")
                    k = int(np.argmax(np.abs(c)))
                    part = segw[k:k + len(z)]
                    g = float(np.dot(part, z) / max(np.dot(z, z), 1e-12))
                    fit = 20 * math.log10(max(abs(g), 1e-9))
                    lag = 1000.0 * (a0 + k) / fs - 1000.0 * t   # ログの時刻 → 音の頭（負 = 録り始めの側のずれ）
        rows.append((idx, name, kind, lk, exp, pk, fit, lag))
    # 組の間の静けさ（新しい音の後、次の前の音までの最後の 0.3 秒 = 何も鳴っていないはず）
    gaps = []
    for i, (t, idx, name, kind) in enumerate(ev):
        if kind != "new" or i + 1 >= len(ev):
            continue
        t1 = ev[i + 1][0]
        g = mono[int(max(0, t1 - 0.3) * fs): int(t1 * fs)]
        if len(g):
            gaps.append(20 * math.log10(max(float(np.sqrt(np.mean(g ** 2))), 1e-9)))
    d = [r[3] - r[4] for r in rows if r[3] is not None and r[4] is not None]
    fits_new = [r[6] for r in rows if r[6] is not None and r[2] == "new"]
    fits_old = [r[6] for r in rows if r[6] is not None and r[2] == "old"]
    lags = [r[7] for r in rows if r[7] is not None and r[2] == "new"]
    # 同じ組の中の差（新 − 前）= 録り始めのずれが消える（ループと前の無い組は除く）
    by = {}
    for r in rows:
        by.setdefault(r[0], {})[r[2]] = r
    pair = [by[k]["new"][7] - by[k]["old"][7] for k in by if "new" in by[k] and "old" in by[k] and by[k]["new"][7] is not None and by[k]["old"][7] is not None
            and not specs[by[k]["new"][1]].get("loop")]
    out = ["| # | 名前 | 前 / 新 | 録った LUFS(K) | 期待（ファイル × 音量）| 差（大きさ）| 差（波形の重ね合わせ）| 呼び出し → 音の頭 ms | 録った最大 dBFS |", "|---:|---|---|---:|---:|---:|---:|---:|---:|"]
    for idx, name, kind, lk, exp, pk, fit, lag in rows:
        f = lambda v: "—" if v is None else f"{v:.1f}"
        out.append(f"| {idx} | `{name}` | {'前' if kind == 'old' else '新'} | {f(lk)} | {f(exp)} | {f(None if lk is None or exp is None else lk - exp)} | {f(fit)} | {f(lag)} | {pk:.1f} |")
    txt = "\n".join(out)
    summ = (f"[SFX-ABCHECK] 組 {len(rows)}（前 {sum(1 for r in rows if r[2] == 'old')}・新 {sum(1 for r in rows if r[2] == 'new')}）・"
            f"録った − 期待 = 大きさで 中央 {np.median(d):+.2f} dB・幅 {min(d):+.2f}〜{max(d):+.2f} dB（{len(d)} 個）／ 波形の重ね合わせで 新 中央 {np.median(fits_new):+.2f}・幅 {min(fits_new):+.2f}〜{max(fits_new):+.2f} dB（{len(fits_new)} 個）・前 中央 {np.median(fits_old):+.2f}・幅 {min(fits_old):+.2f}〜{max(fits_old):+.2f} dB（{len(fits_old)} 個）・"
            f"呼び出し → 音の頭（新）中央 {np.median(lags):.0f} ms・幅 {min(lags):.0f}〜{max(lags):.0f} ms・同じ組の遅れの差（新 − 前）中央 {np.median(pair):+.0f} ms・幅 {min(pair):+.0f}〜{max(pair):+.0f} ms（{len(pair)} 組）・"
            f"録音のクリップ {clip}・組の間の静けさ 中央 {np.median(gaps):.1f} dBFS（最大 {max(gaps):.1f}）・録音 {len(mono) / fs:.1f} 秒")
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt + "\n\n" + summ + "\n")
    print(txt)
    print(summ)
    return 0


if __name__ == "__main__":
    sys.exit(main())
