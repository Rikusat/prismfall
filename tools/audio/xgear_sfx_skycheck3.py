# -*- coding: utf-8 -*-
"""音の第 3 段 L8 の UE の確かめ = 空の早回し（xgear.CCSkyT 0 + xgear.CCSkyRate N）の録音で、4 つの空 + 風の重ね替えが沈まないか・跳ばないか。
  py -3 -X utf8 tools/audio/xgear_sfx_skycheck3.py <等しい力のログ> <陰性対照（振幅の直線）のログ> [--rate 5] [--md out.md]
  読む: 各ログの [CC-SOUND-REC] 録り始め（試合の時計）・録り終わり → 録音の WAV。空の時刻 = 録り始めの壁の時計からの秒 × rate（xgear.CCSkyT 0 を入れた時刻 = 起動）。
  数 = 400 ms の K 重みの大きさの流れ・隣の 400 ms の跳びの最大・移り目の真ん中の沈み（移り目の前後 4 秒の平らな所の平均 − 真ん中 2 秒の最小）。
  🔴 陰性対照 = 振幅の直線（xgear.CCSfxAmbEP 0）= 移り目の真ん中で約 3 dB 沈むはず（落ちなければ計器が見ていない）。
"""
import argparse
import math
import os
import re
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from xgear_sfx_measure import kweight  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

TS = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")
REC1 = re.compile(r"\[CC-SOUND-REC\] 録り終わり .*→ (.+\.wav)")
SKYSET = re.compile(r"xgear\.CCSkyT = \"0\"")


def wall(l):
    m = TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    import datetime as dt
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp()


def series(logp, rate):
    L = open(logp, encoding="utf-8", errors="replace").read().splitlines()
    t_sky = next((wall(l) for l in L if SKYSET.search(l) and wall(l)), None)
    t_rec = next((wall(l) for l in L if "[CC-SOUND-REC] 録り始め" in l and wall(l)), None)
    wav = next((REC1.search(l).group(1) for l in L if REC1.search(l)), None)
    y, fs = sf.read(wav, always_2d=True)
    y = y.mean(axis=1)
    k = kweight(y, fs)
    w = int(0.4 * fs)
    nb = len(k) // w
    lv = np.array([-0.691 + 10 * math.log10(max(float(np.mean(k[i * w:(i + 1) * w] ** 2)), 1e-20)) for i in range(nb)])
    t0 = (t_rec - t_sky) if (t_rec and t_sky) else 0.0
    sky = (t0 + (np.arange(nb) + 0.5) * 0.4) * rate
    return sky, lv, wav, t0


def dips(sky, lv):
    out = []
    for a, b in ((0, 90), (90, 180), (180, 300)):
        mid = 0.5 * (a + b) if b != 300 else 220.0
        m_mid = (np.abs(sky - mid) <= 10)
        m_lo = (sky >= a - 25) & (sky <= a - 5)
        m_hi = (sky >= b + 5) & (sky <= b + 25)
        if m_mid.any() and (m_lo.any() or m_hi.any()):
            plateau = np.mean(np.concatenate([lv[m_lo], lv[m_hi]]))
            out.append((a, b, float(plateau - lv[m_mid].min()), float(plateau - np.median(lv[m_mid]))))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log_ep")
    ap.add_argument("log_lin")
    ap.add_argument("--rate", type=float, default=5.0)
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    L = ["## L8 の UE の確かめ（空の早回し ×%.0f・4 つの空 + 風・結晶の鳴りは切った・bot 無し）" % a.rate, ""]
    res = {}
    for tag, p in (("等しい力（xgear.CCSfxAmbEP 1 = 第 3 段の既定）", a.log_ep), ("🔴 陰性対照 = 振幅の直線（xgear.CCSfxAmbEP 0）", a.log_lin)):
        sky, lv, wav, t0 = series(p, a.rate)
        st = np.abs(np.diff(lv))
        d = dips(sky, lv)
        res[tag] = (sky, lv, st, d)
        L += ["### %s" % tag, "",
              "- 録音 = %s・空の時刻 %.0f〜%.0f 秒（録り始め = 空の起点から %.1f 秒）・400 ms の窓 %d" % (os.path.basename(wav), sky[0], sky[-1], t0, len(lv)),
              "- 隣の 400 ms の跳びの最大 **%.2f dB**（試合の速さに直すと ÷ %.0f の時間で同じ跳び = 線 L8 ③ ≤ 1.0 dB）・中央 %.2f dB" % (st.max(), a.rate, float(np.median(st))),
              "- 移り目の真ん中の沈み（前後の平らな所 − 真ん中 ±10 秒の最小 / 中央）: " + ("・".join("%d→%d 秒 %.2f / %.2f dB" % x for x in d) if d else "—"), ""]
        L += ["| 空の時刻 秒 | " + " | ".join("%d" % s for s in range(0, 420, 30)) + " |", "|---|" + "---:|" * 14,
              "| 5 秒の平均の大きさ LUFS | " + " | ".join(("%.1f" % float(np.mean(lv[(sky >= s - 2.5) & (sky < s + 2.5)]))) if ((sky >= s - 2.5) & (sky < s + 2.5)).any() else "—" for s in range(0, 420, 30)) + " |", ""]
    txt = "\n".join(L) + "\n"
    print(txt)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt)


if __name__ == "__main__":
    main()
