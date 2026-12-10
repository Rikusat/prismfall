# -*- coding: utf-8 -*-
"""xgear_gain_aweight.py — 差し替えた音の倍率を「耳の重み（A 特性）を掛けた大きさ」で見直す（docs/78 §5z-29・ジャマーの射撃の音）。UE なし。

  py -3 -I -X utf8 tools/audio/xgear_gain_aweight.py [--cpp]

経緯: 倍率は「いちばん大きい 0.3 秒の力」を前の音に合わせて決めた（xgear_role_gain.py・xgear_oldsfx_gain.py）。力は低い帯（31〜63 Hz）に寄った音では、ほとんど聞こえない帯で決まる。
      ジャマーの射撃（jammer_fire_1）= 力の大半が 31 Hz の帯・前の音（Lumina）は 2〜4 kHz = 力は同じでも耳には小さい。
ここで出す物: 行ごとに、今の倍率での「耳の重みつきの大きさ」と前の音との差（dB）。差が −6 dB より小さい行 = 耳には前より小さい。
  合わせ直した倍率 = 耳の重みつきで前の音と同じ（上限 CAP）。
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xgear_role_gain as RG  # noqa: E402
import xgear_oldsfx_gain as OG  # noqa: E402

REPO = RG.REPO
CAP = 4.0


def a_weight(x, fr):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / fr)
    f2 = f * f
    ra = (12194.0 ** 2) * f2 * f2 / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2) + 1e-30)
    return np.fft.irfft(X * ra * 1.2589, len(x))


def p03(x, fr):
    return RG.p03_db(list(x), fr)


def lv(path, how):
    x, fr = RG.read_mono(path, how)
    x = np.array(x, dtype=np.float64)
    return p03(x, fr), p03(a_weight(x, fr), fr)


def old_lv(rel):
    base = os.path.join(RG.OLD, rel)
    vs = [p for p in [base + ".wav"] + [base + s + ".wav" for s in ("_b", "_c")] if os.path.isfile(p)]
    if not vs:
        return None
    a = [lv(p, "M") for p in vs]
    return sum(v[0] for v in a) / len(a), sum(v[1] for v in a) / len(a)


def main():
    cpp = "--cpp" in sys.argv
    rows = []
    for key, nm, how, rel, og, diff, kind in RG.ROWS:
        rows.append(("role", key, nm, how, rel, og, diff, kind))
    for key, nm, how, rel, diff, grp in OG.ROWS:
        rows.append(("rep1", key, nm, how, rel, 1.0, diff, grp or "swap"))
    out = []
    for src, key, nm, how, rel, og, diff, kind in rows:
        nl = lv(os.path.join(RG.NEW, nm + ".wav"), how)
        ol = old_lv(rel)
        if ol is None:
            continue
        o_un = ol[0] + 20 * math.log10(og) + diff
        o_a = ol[1] + 20 * math.log10(og) + diff
        g_un = 10 ** ((o_un - nl[0]) / 20.0)
        g_a = 10 ** ((o_a - nl[1]) / 20.0)
        out.append((src, key, nm, how, rel, kind, g_un, g_a, 20 * math.log10(g_a / g_un), nl[0] - nl[1], ol[0] - ol[1]))
    if cpp:
        for r in out:
            print("%s %s_%s %.3f → %.3f（%+.1f dB）" % (r[1], r[2], r[3], min(r[6], 2.0), min(r[7], CAP), r[8]))
        return 0
    print("| 束 | 鍵 | 新しい音 | 前の音 | 力で合わせた倍率 | 耳の重みで合わせた倍率 | 今は耳に何 dB 小さいか | 新の「力 − 耳」dB | 前の「力 − 耳」dB |")
    print("|---|---|---|---|---:|---:|---:|---:|---:|")
    for r in sorted(out, key=lambda r: -r[8]):
        print("| %s | %s | %s（%s）| %s | %.3f | %.3f | %+.1f | %.1f | %.1f |" % (r[0], r[1], r[2].replace("XGEAR_sfx_", ""), r[3], r[4], r[6], r[7], -r[8], r[9], r[10]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
