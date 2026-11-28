# -*- coding: utf-8 -*-
"""撃ち直しで放電の尾を消す（xgear.CCSfxTailCut）を、出口の録音で確かめる（音の第 2 段・批評 第 2 ラウンドの役 B 11）。

測る物 = 直しの目的そのもの = 撃ち直しの 1 発目と 2 発目の間の谷の深さ（録音の 300 Hz より下・10 ms の流れの「1 発目の山 − 間の谷」= W8 と同じ測り）。
  撃ち直し = 放電の尾の始まりの後、尾の長さの内に来た最初の自機の弾（消す方は「尾を消した」の行の時刻と合うかも数える）
  対照    = 尾から離れた連射の中の間（連射の 3 発目以降・どの尾の始まりからも 1 秒以上あと / 尾の始まりより前）
読み = 消す: 撃ち直しの谷 ≈ 対照の谷 / 消さない: 撃ち直しの谷 < 対照の谷（尾の低音が埋める）。
🔴 使わない読み方（2026-11-28 に試して落とした）: ① 同じ種の 2 本の差（実時間のランは同じに進まない = 出来事 720 対 798）
   ② 尾の波形と録音の相関（取り込みの圧縮で波形が変わる = 消さない方でも 0 近く = 陽性対照が落ちた）
  py -3 -X utf8 tools/audio/xgear_sfx_tailcut2.py <消すラン.log> <消すラン.wav> <消さないラン.log> <消さないラン.wav> [--md out.md]
"""
import argparse
import re
import sys

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfiltfilt

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REC0 = re.compile(r"\[CC-SOUND-REC\] 録り始め t=([0-9.]+)")
EV = re.compile(r"\[CC-SOUND-EV\] t=([0-9.]+) (\w+) 音量=([0-9.]+)")
CUT = re.compile(r"\[CC-SOUND-EV\] t=([0-9.]+) (\w+) 尾を消した")
PAIR = {"shot_tail_assault": ("shot_assault", 8.0, 0.399), "shot_tail_support": ("shot_support", 6.0, 0.376)}   # 尾 → 弾・連射の速さ・尾の長さ（秒）


def read(log):
    L = open(log, encoding="utf-8", errors="replace").read().splitlines()
    r0 = next(float(REC0.search(l).group(1)) for l in L if REC0.search(l))
    ev = [(float(m.group(1)) - r0, m.group(2)) for m in (EV.search(l) for l in L) if m]
    cut = [float(m.group(1)) - r0 for m in (CUT.search(l) for l in L) if m]
    return ev, cut


def depth(fl, t, rate):
    """t の弾の山（t〜t+40 ms）− 次の弾までの谷（t+40 ms〜次の弾）。10 ms のコマ。"""
    a, b, c = int(round(t * 100)), int(round((t + 0.04) * 100)), int(round((t + 1.0 / rate) * 100))
    if c - b < 2 or c >= len(fl):
        return None
    return float(fl[a:b + 1].max() - fl[b:c].min())


def analyse(log, wav):
    ev, cut = read(log)
    y, fs = sf.read(wav, dtype="float64", always_2d=True)
    y = y.mean(axis=1)
    low = sosfiltfilt(butter(4, 300, btype="low", fs=fs, output="sos"), y)
    n = int(0.010 * fs)
    k = len(low) // n
    fl = 20 * np.log10(np.maximum(np.sqrt(np.mean(low[: k * n].reshape(k, n) ** 2, axis=1)), 1e-5))
    out = {}
    for tail, (shot, rate, tl) in PAIR.items():
        ts = sorted(e[0] for e in ev if e[1] == shot)
        tails = sorted(e[0] for e in ev if e[1] == tail)
        refire, matched = [], 0
        for t0 in tails:
            nx = [s for s in ts if t0 < s < t0 + tl]
            if not nx:
                continue
            tc = nx[0]
            d = depth(fl, tc, rate)
            if d is not None:
                refire.append((tc - t0, d))
                matched += 1 if any(abs(c - tc) < 0.03 for c in cut) else 0
        ctl = []
        for i in range(2, len(ts) - 1):
            s = ts[i]
            if not (ts[i] - ts[i - 2] < 2.5 / rate and ts[i + 1] - s < 1.5 / rate):
                continue   # 連射の中の 3 発目以降・次の弾が普通の間で来る
            if any(-1.0 < s - t0 < 1.0 for t0 in tails):
                continue
            d = depth(fl, s, rate)
            if d is not None:
                ctl.append(d)
        out[tail] = {"refire": refire, "matched": matched, "ctl": ctl}
    return out, len(cut)


def med(xs):
    return float(np.median(xs)) if xs else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log1")
    ap.add_argument("wav1")
    ap.add_argument("log0")
    ap.add_argument("wav0")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    A1, nc1 = analyse(a.log1, a.wav1)
    A0, nc0 = analyse(a.log0, a.wav0)
    L = ["# 撃ち直しで放電の尾を消す（xgear.CCSfxTailCut）= 出口の録音で確かめた", "",
         "- 測る物 = 撃ち直しの 1 発目と 2 発目の間の谷の深さ（録音の 300 Hz より下・10 ms の流れの「山 − 谷」= W8 と同じ）/ 対照 = 尾から 1 秒以上離れた連射の中の間。",
         "- 2 本 = 同じ設定の 150 秒（自機も bot・録り 130 秒）・消す 0.04 / 消さない 0。🔴 2 本の差では読まない（同じ種でも試合が同じに進まない）。各ランの中で「撃ち直し」と「対照」を比べる。", "",
         "| ラン | 尾 | 撃ち直し（尾の始まりから 中央 秒）| 「尾を消した」の行と合った | **撃ち直しの谷 中央 dB** | 対照の谷 中央 dB（数）| 差（対照 − 撃ち直し）|", "|---|---|---:|---:|---:|---|---:|"]
    res = {}
    for tag, A, nc in (("消す（0.04）", A1, nc1), ("消さない（0）", A0, nc0)):
        for tail, v in A.items():
            rf = v["refire"]
            if not rf and not v["ctl"]:
                continue
            dr, dc = med([d for _, d in rf]), med(v["ctl"])
            res[(tag, tail)] = (dr, dc, len(rf), v["matched"])
            L.append("| %s | %s | %d（%.2f）| %d / %d（行 %d）| **%.1f** | %.1f（%d）| %+.1f |" % (tag, tail, len(rf), med([x for x, _ in rf]), v["matched"], len(rf), nc, dr, dc, len(v["ctl"]), dc - dr))
    k1, k0 = res.get(("消す（0.04）", "shot_tail_assault")), res.get(("消さない（0）", "shot_tail_assault"))
    ok = bool(k1 and k0) and k1[2] >= 5 and k0[2] >= 5 and k1[3] == k1[2] and (k0[1] - k0[0]) >= 3.0 and abs(k1[1] - k1[0]) < 3.0
    L += ["", "判定（アサルト）: %s（消さない方は 撃ち直しの谷が対照より 3 dB 以上浅い = 尾が埋めている・消す方は対照との差が ±3 dB の内・消す方の撃ち直しは全部「尾を消した」の行と合う・各 5 回以上）" % ("✅" if ok else "🔴")]
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8", newline="\n").write(txt)
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
