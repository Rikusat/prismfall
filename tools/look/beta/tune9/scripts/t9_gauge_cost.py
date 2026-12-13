# -*- coding: utf-8 -*-
"""tune9 段 1（網の監査 s1b の 5 = 軽さの方針）: 仮の計器の重さ = 同じランの A-B-A を読む。

  py -3 -X utf8 tools/look/beta/tune9/scripts/t9_gauge_cost.py <撮った dir（ue.log）> [--md out.md]

  台本 gauge_cost.txt = 試合の時刻 2〜12 秒 無し / 12〜22 案 1 / 22〜32 無し / 32〜42 案 2 / 42〜52 無し / 52〜62 案 1 / 62〜72 案 2 / 72〜82 無し。
  1 秒ごとの [CC-MOTE]（xgear.CCMoteLog 1 = この 1 秒のフレームの平均 ms と GPU ms）を窓ごとに中央値で並べる（窓の始めの 2 秒は除く = 切り替えの直後）。
  🔴 証人 = 窓ごとの置き場の行（[CC-ROLE-SCRIPT] の xgear.CCBoostGaugePos）が台本どおりに当たったこと。
"""
import argparse
import io
import os
import re
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

WIN = [(2, 12, "無し"), (12, 22, "案 1"), (22, 32, "無し"), (32, 42, "案 2"), (42, 52, "無し"), (52, 62, "案 1"), (62, 72, "案 2"), (72, 82, "無し")]
ROW = re.compile(r"\[CC-MOTE\] t=([\d.]+) .*?この 1 秒: フレーム (\d+)・平均 ([\d.]+) ms（最大 ([\d.]+)）・GPU ([\d.]+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--md", default="")
    a = ap.parse_args()
    L = io.open(os.path.join(a.dir, "ue.log"), encoding="utf-8", errors="replace").read().split("\n")
    rows = []
    for l in L:
        m = ROW.search(l)
        if m:
            rows.append((float(m.group(1)), int(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(5))))
    wit = [l for l in L if "CC-ROLE-SCRIPT" in l and "CCBoostGaugePos" in l]
    # 🔴 [CC-MOTE] の t は世界の時刻（台本の窓は試合の時刻）= 台本の行「t=<世界> 試合 <試合>」の差で直す
    offs = [float(m.group(1)) - float(m.group(2)) for m in (re.search(r"\[CC-ROLE-SCRIPT\] t=([\d.]+) 試合 ([\d.]+)", l) for l in L) if m]
    off = statistics.median(offs) if offs else 0.0
    rows = [(r[0] - off,) + r[1:] for r in rows]
    out = ["| 窓（試合の秒）| 置き場 | 秒の数 | フレーム 中央 ms | GPU 中央 ms |", "|---|---|---|---|---|"]
    agg = {}
    for t0, t1, nm in WIN:
        sel = [r for r in rows if t0 + 2 <= r[0] < t1 and r[1] > 50]
        if not sel:
            out.append("| %d〜%d | %s | 0 | 未測定 | 未測定 |" % (t0, t1, nm))
            continue
        f = statistics.median(r[2] for r in sel)
        g = statistics.median(r[4] for r in sel)
        agg.setdefault(nm, []).append((f, g))
        out.append("| %d〜%d | %s | %d | %.3f | %.3f |" % (t0, t1, nm, len(sel), f, g))
    base = agg.get("無し", [])
    if base:
        bf = statistics.median(x[0] for x in base)
        bg = statistics.median(x[1] for x in base)
        spread_f = max(x[0] for x in base) - min(x[0] for x in base)
        spread_g = max(x[1] for x in base) - min(x[1] for x in base)
        for nm in ("案 1", "案 2"):
            v = agg.get(nm, [])
            if v:
                out.append("- %s − 無し: フレーム %+.3f ms・GPU %+.3f ms（%s の窓 %d 個の中央値・無しの窓 %d 個どうしの幅 = フレーム %.3f・GPU %.3f ms = 揺れの目安）" % (
                    nm, statistics.median(x[0] for x in v) - bf, statistics.median(x[1] for x in v) - bg, nm, len(v), len(base), spread_f, spread_g))
    out.append("- 証人（置き場を替えた台本の行）%d 行・世界の時刻 − 試合の時刻 = %.2f 秒（台本の行 %d から）" % (len(wit), off, len(offs)))
    txt = "\n".join(out)
    print(txt)
    if a.md:
        io.open(a.md, "w", encoding="utf-8").write(txt + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
