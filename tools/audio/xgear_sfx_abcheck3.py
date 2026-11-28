# -*- coding: utf-8 -*-
"""音の第 3 段の聴き比べ 6（xgear.CCSoundAB 6 + xgear.CCSoundABAuto 1）の録音を読む = 64 組の「第 2 段の口の音」と「第 3 段」が、記録の行の時刻に本当に鳴ったか。

  py -3 -X utf8 tools/audio/xgear_sfx_abcheck3.py <UE のログ> [<録音の WAV>] [--md out.md]
  読む: [CC-SOUND-AB] S3S 聴き比べ … ▶ …（壁の時計）と [CC-SOUND-REC] 録り始め（同じ壁の時計）→ 行の時刻の −0.01〜+0.45 秒の録音の RMS（dBFS）と、組と組の間の床。
  🔴 証人 = 鳴った窓の大きさ・床との差。陰性対照 = 「無し」の行（第 3 段で初めて鳴る音の第 2 段の側）の窓は床と同じはず。
"""
import argparse
import datetime as dt
import os
import re
import sys

import numpy as np
import soundfile as sf

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

TS = re.compile(r"^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]")
AB = re.compile(r"\[CC-SOUND-AB\] S3S 聴き比べ (\d+) / (\d+)  (\w+)（.*?）  ▶ (.+)$")
REC0 = re.compile(r"\[CC-SOUND-REC\] 録り始め")
REC1 = re.compile(r"\[CC-SOUND-REC\] 録り終わり .*→ (.+\.wav)")


def wall(l):
    m = TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return dt.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("wav", nargs="?", default="")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    L = open(a.log, encoding="utf-8", errors="replace").read().splitlines()
    t0 = next((wall(l) for l in L if REC0.search(l)), None)
    wavp = a.wav or next((REC1.search(l).group(1) for l in L if REC1.search(l)), "")
    if t0 is None or not os.path.isfile(wavp):
        print("🔴 録り始めの行か録音が無い（%s）" % wavp)
        return 1
    y, fs = sf.read(wavp, always_2d=True)
    y = y.mean(axis=1)
    rows = []
    for l in L:
        m = AB.search(l)
        if not m:
            continue
        t = wall(l) - t0
        side = m.group(4)
        none = "無し" in side or "資産が無い" in side
        s0, s1 = int((t - 0.01) * fs), int((t + 0.45) * fs)   # 🔴 短い HUD の音（36 ms）が窓の前で終わらないように頭は行の時刻から
        seg = y[max(0, s0):max(0, s1)]
        lv = 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9) if len(seg) else -120.0
        rows.append((int(m.group(1)), m.group(3), "第 3 段" if side.startswith("第 3 段") else "第 2 段の口", none, t, lv))
    # 床 = 録音の 50 ms の RMS の 5 パーセンタイル
    w = int(0.05 * fs)
    blk = np.sqrt(np.mean(y[: (len(y) // w) * w].reshape(-1, w) ** 2, axis=1))
    floor = 20 * np.log10(np.percentile(blk, 5) + 1e-9)
    heard = [r for r in rows if not r[3]]
    quiet = [r for r in heard if r[5] < floor + 20.0]
    nones = [r for r in rows if r[3]]
    out = ["## 聴き比べ 6 の録音（%s・%s）" % (os.path.basename(a.log), os.path.basename(wavp)), "",
           "- 行 %d（第 3 段 %d・第 2 段の口 %d）・録音の床 %.1f dBFS（50 ms の RMS の 5 パーセンタイル）" % (len(rows), sum(1 for r in rows if r[2] == "第 3 段"), sum(1 for r in rows if r[2] != "第 3 段"), floor),
           "- 🔴 鳴ったはずの窓（資産の在る行）%d 個のうち、床 + 20 dB に届かない窓 = **%d**" % (len(heard), len(quiet)),
           "- 陰性対照 = 「無し」の行 %d 個の窓の大きさ（床と同じはず）: %s" % (len(nones), "・".join("%s %.1f" % (r[1], r[5]) for r in nones) or "—"), "",
           "| 番 | 名前 | 側 | 時刻 秒 | 窓の大きさ dBFS |", "|---:|---|---|---:|---:|"]
    out += ["| %d | `%s` | %s%s | %.2f | %.1f |" % (r[0], r[1], r[2], "（無し）" if r[3] else "", r[4], r[5]) for r in rows]
    txt = "\n".join(out) + "\n"
    print("\n".join(out[:5]))
    if a.md:
        os.makedirs(os.path.dirname(os.path.abspath(a.md)), exist_ok=True)
        open(a.md, "w", encoding="utf-8").write(txt)
    return 0 if not quiet and rows else 2


if __name__ == "__main__":
    sys.exit(main())
