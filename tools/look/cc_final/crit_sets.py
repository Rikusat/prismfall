#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""crit_sets.py — 批評役に渡す目隠しの組（P / Q）を作る（K10・docs/92 §9）。

  場面 = 決めた 14 個（ラウンド 3 から同じ名前）。1 つの組 = P と Q の 2 つの置き場に 01.png〜14.png（名前から見えの版が分からない）。
  どちらに何を入れたかは、この道具の引数とラウンドの README にだけ残す（批評役には渡さない）。
  使い方:
    py -3 -X utf8 tools/look/cc_final/crit_sets.py --out C:/xgear_tools/crit/r6/set1 --p C:/xgear_tools/crit/r6/run1:d_ --q C:/xgear_tools/crit/r5/run1:d_
  🔴 14 個のどれかが無ければ止まる（欠けた組を渡さない）。並べた 1 枚（sheet.py）も P / Q ごとに作る。
"""
import argparse
import os
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SCENES = ["s_1_start", "m_030", "e_fire_1", "e_fire_3", "e_hit_1", "e_kill_1", "e_skill_1", "e_status_1", "e_status_2", "m_090", "s_2_endgame", "m_150", "e_kill_2", "s_3_ended"]
HERE = os.path.dirname(os.path.abspath(__file__))


def pick(spec, scene):
    d, _, pre = spec.rpartition(":")   # 最後のコロンで分ける（C:/… のドライブのコロンで切らない）
    p = os.path.join(d, "%s%s.png" % (pre, scene))
    if not os.path.exists(p):
        raise SystemExit("🔴 無い: %s" % p)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--p", required=True, help="置き場:接頭（例 C:/xgear_tools/crit/r6/run1:d_）")
    ap.add_argument("--q", required=True)
    ap.add_argument("--ended", default="", help="決着の場面だけ別のランから取る（置き場:接頭 の組を P,Q の順にカンマで）")
    a = ap.parse_args()
    ended = a.ended.split(",") if a.ended else []
    for side, spec, k in (("P", a.p, 0), ("Q", a.q, 1)):
        d = os.path.join(a.out, side)
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
        outs = []
        for i, sc in enumerate(SCENES, 1):
            src = pick(ended[k] if (sc == "s_3_ended" and len(ended) == 2) else spec, sc)
            dst = os.path.join(d, "%02d.png" % i)
            shutil.copyfile(src, dst)
            outs.append(dst)
        sheet = os.path.join(a.out, "sheet_%s.jpg" % side)
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "sheet.py"), sheet, "4", "640"] + outs, check=True)
        print("%s = %s（%d 枚）→ %s" % (side, spec, len(outs), sheet))
    return 0


if __name__ == "__main__":
    sys.exit(main())
