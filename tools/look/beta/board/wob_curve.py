# -*- coding: utf-8 -*-
"""p253 の揺れの曲線を、UE を回さずに写して数える（C++ の TickGlowMix と同じ式）。
   出す物 = 場面ごとの「1 往復ごとの秒」の列（曲線からの期待値）。框の一覧・[CC-GLOWMIX] の行と突き合わせる物差し。
   py -3 -X utf8 tools/look/beta/board/wob_curve.py"""
import math
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
TBASE, TFAST, TMIN, FAST_AT = 3.6, 0.57, 0.33, 5.0


def period(rem, full):
    r5 = min(FAST_AT, 0.55 * full)
    if rem >= r5:
        u = min(max((full - rem) / max(full - r5, 0.01), 0.0), 1.0)
        t = TBASE * (TFAST / TBASE) ** u
    else:
        u = 1.0 - rem / max(r5, 0.01)
        t = TFAST * (TMIN / TFAST) ** u
    return max(t, TMIN)


def cycles(full, stall_at=None, stall_sec=0.0, dt=1.0 / 240.0):
    """full = 1 機で進めた時の全体の秒。戻り = [(往復が閉じた時刻, その往復の秒, 閉じた時の残り)]"""
    t = 0.0
    prog = 0.0
    ph = 0.0
    last = 0.0
    out = []
    stalled = 0.0
    while prog < 1.0 and t < 120.0:
        rem = (1.0 - prog) * full
        ph_prev = ph
        ph += dt / period(rem, full)
        if stall_at is not None and prog >= stall_at and stalled < stall_sec:
            stalled += dt
        else:
            prog += dt / full
        t += dt
        if math.floor(ph) != math.floor(ph_prev):
            out.append((t, t - last, max(0.0, (1.0 - prog) * full)))
            last = t
    return out, t


def main():
    rows = (("コア 無制圧から（6 秒）", 6.0, None, 0.0), ("コア 取り返し（4 + 6 = 10 秒）", 10.0, None, 0.0),
            ("コア 取り返し・進み 50% で 5 秒 止まる", 10.0, 0.5, 5.0),
            ("サブ拠点 無制圧から（5 秒）", 5.0, None, 0.0), ("サブ拠点 取り返し（3 + 5 = 8 秒）", 8.0, None, 0.0))
    for name, full, sa, ss in rows:
        cy, tend = cycles(full, sa, ss)
        r5 = min(FAST_AT, 0.55 * full)
        print("%s ｜ 「残り 5 秒」に当たる所 = 残り %.2f 秒 ｜ 終わり %.2f 秒 ｜ 往復 %d 回" % (name, r5, tend, len(cy)))
        print("   往復ごとの秒: " + " ".join("%.2f" % c[1] for c in cy))
        print("   周期の値: 始め %.2f・残り %.2f 秒で %.2f・残り 0 で %.2f" % (period(full, full), r5, period(r5, full), period(0.0, full)))


if __name__ == "__main__":
    main()
