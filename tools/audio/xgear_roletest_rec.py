# -*- coding: utf-8 -*-
"""xgear_roletest_rec.py — ロール別の音の試し（xgear.CCRoleTest）の 1 本ずつが、出口の録音に出ているかを数える（docs/78 §5z-29 段 1）。UE なし・数秒。

  py -3 -I -X utf8 tools/audio/xgear_roletest_rec.py <ランの dir>（ue.log・rec.wav）[--md <表>] [--head 秒] [--pre 秒] [--up dB]

ログ = [CC-SOUND-REC] 録り始め t=<世界の時刻> / [CC-ROLE-TEST] t=<世界の時刻> k=<番号> <名前>（<資産>）鳴らした
1 本ごとに: 録音の頭（鳴らした時刻から --head 秒のいちばん大きい値・dBFS）と、直前（--pre 秒）のいちばん大きい値。
判定 = ログが「鳴らした」かつ 頭 ≥ 直前 + --up dB かつ 頭 > −60 dBFS → ✅。それ以外 = 🔴（直前がうるさい = 前の音の尾 = 間を広げて録り直す）。
陰性対照 = 鳴らしていない時刻（最後の 1 本の後ろの静かな所）に同じ線を当てる = ✅ になってはいけない。
"""
import math
import os
import re
import sys
import wave

import numpy as np


def db(x):
    return 20.0 * math.log10(x) if x > 1e-12 else -240.0


def opt(name, dflt):
    return float(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else dflt


def main():
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and not sys.argv[i - 1].startswith("--")]
    d = args[0]
    md = sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None
    head, pre, up = opt("--head", 1.4), opt("--pre", 0.3), opt("--up", 6.0)
    rec0, rows, gap = None, [], None
    for l in open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace").read().splitlines():
        m = re.search(r"\[CC-SOUND-REC\] 録り始め t=([\d.]+)", l)
        if m and rec0 is None:
            rec0 = float(m.group(1))
        m = re.search(r"\[CC-ROLE-TEST\] t=([\d.]+) k=(\d+) (.+)（(XGEAR_\w+)）(鳴らした|🔴 鳴らせなかった)", l)
        if m:
            rows.append((float(m.group(1)), int(m.group(2)), m.group(3), m.group(4), m.group(5) == "鳴らした"))
    if rec0 is None or not rows:
        print("[ROLETEST-REC] 🔴 録り始めの行か試しの行が無い（録り始め %s・試しの行 %d）" % (rec0, len(rows)))
        return 2
    if len(rows) >= 2:
        gap = min(b[0] - a[0] for a, b in zip(rows, rows[1:]))
    w = wave.open(os.path.join(d, "rec.wav"), "rb")
    ch, sr, n = w.getnchannels(), w.getframerate(), w.getnframes()
    a = np.frombuffer(w.readframes(n), dtype="<i2").astype(np.float64) / 32768.0
    w.close()
    x = np.maximum(np.abs(a[0::2]), np.abs(a[1::2])) if ch == 2 else np.abs(a)

    def pk(t0, t1):
        i0, i1 = max(0, int((t0 - rec0) * sr)), min(len(x), int((t1 - rec0) * sr))
        return db(float(x[i0:i1].max())) if i1 > i0 else -240.0

    out = ["| # | 音 | 資産 | ログ | 録音の頭 dBFS（%.1f 秒）| 直前 %.1f 秒 | 出ているか |" % (head, pre), "|---|---|---|---|---:|---:|---|"]
    ok = bad = 0
    for (t, k, label, asset, played) in rows:
        h, p = pk(t, t + head), pk(t - pre, t)
        good = played and h >= p + up and h > -60.0
        ok += 1 if good else 0
        bad += 0 if good else 1
        out.append("| %d | %s | %s | %s | %.1f | %.1f | %s |" % (k, label, asset.replace("XGEAR_sfx_", ""), "鳴らした" if played else "🔴 鳴らせなかった", h, p, "✅" if good else "🔴"))
    # 陰性対照: 最後の 1 本から間の 2 倍あと（何も鳴らしていない時刻）
    tn = rows[-1][0] + 2.0 * (gap or 1.5)
    hn, pn = pk(tn, tn + head), pk(tn - pre, tn)
    neg_ok = not (hn >= pn + up and hn > -60.0)
    print("録音: %d ch・%d Hz・%.1f 秒・録り始め 世界の時刻 %.3f ｜ 試しの行 %d・1 本ごとの間（いちばん短い）%.2f 秒" % (ch, sr, n / sr, rec0, len(rows), gap or 0.0))
    print("\n".join(out))
    print("陰性対照（鳴らしていない時刻 %.1f）: 頭 %.1f・直前 %.1f → %s" % (tn, hn, pn, "✅ 名指しした（出ていないと読んだ）" if neg_ok else "🔴 出ていると読んだ = 線が甘い"))
    print("[ROLETEST-REC] ✅ %d / %d・🔴 %d ｜ 陰性対照 %s" % (ok, len(rows), bad, "✅" if neg_ok else "🔴"))
    if md:
        open(md, "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n\n陰性対照（鳴らしていない時刻 %.1f）: 頭 %.1f・直前 %.1f → %s\n" % (tn, hn, pn, "出ていないと読んだ" if neg_ok else "🔴 出ていると読んだ"))
    return 0 if (bad == 0 and neg_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
