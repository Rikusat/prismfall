# -*- coding: utf-8 -*-
"""第 3 段の直しの前と後の数（音ごと）。py -3 -X utf8 probe.py [--dir assets/audio/cc/new3] name ...
出す数 = LUFS・HPF LUFS（180 Hz・ファイル）・small・harm・sub%・low・sub・punch・rise・長さ・重心・2〜5 kHz・>2 kHz・>5 kHz・300 Hz 下の重心。"""
import argparse
import os
import sys

import numpy as np

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(ROOT, "tools", "audio"))
import xgear_sfx_weight as W  # noqa: E402
import xgear_sfx_judge2 as J2  # noqa: E402
import xgear_sfx_judge3 as J3  # noqa: E402


def cen(y, fs):
    Y = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2
    f = np.fft.rfftfreq(len(y), 1 / fs)
    return float((Y * f).sum() / max(Y.sum(), 1e-20))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.join(ROOT, "assets", "audio", "cc", "new3"))
    ap.add_argument("names", nargs="+")
    a = ap.parse_args()
    print("| 名前 | LUFS | HPF | small | harm | sub% | low | sub | punch | rise | 長さ ms | 重心 | 2–5k% | >2k% | >5k% | 低い重心 |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for n in a.names:
        p = n if n.endswith(".wav") else os.path.join(a.dir, n + ".wav")
        if not os.path.isfile(p):
            print("| %s | 無い |" % n)
            continue
        y, fs = J3.rd(p)
        z = J3.norm(y, fs)
        m = W.measure(z, fs, n)
        lu = W.lufs_k(y, fs)
        hp = J3.hpf_lufs(y, fs)
        print("| %s | %.1f | %.1f | %.2f | %.2f | %.1f | %.1f | %.1f | %.2f | %.1f | %.0f | %.0f | %.2f | %.2f | %.2f | %.0f |" % (
            os.path.basename(p)[:-4], lu, hp, m["small_drop"], m["harm_db"], m["sub_pct"], m["low_db"], m["sub_db"], m["punch_db"], m["rise_ms"],
            1000 * len(y) / fs, cen(z, fs), J2.band_pct(z, fs, 2000, 5000), J2.band_pct(z, fs, 2000, fs / 2 - 1), J2.band_pct(z, fs, 5000, fs / 2 - 1), J3.low_centroid(z, fs)))


if __name__ == "__main__":
    main()
