# -*- coding: utf-8 -*-
"""L-A: PRISMFALL（F-2）の前後を同じランの交互の撮影（xgear.LASeq）で比べる。

  枚 = Saved/Screenshots/XGearAuto/shot_NN_tXX.X.png。前 / 後 = ログの [LB-SEQ]（撮影の時刻の段の xgear.LA）で振り分ける（推測しない）。
  HUD = 枚の並びで動かない画素（自動操縦で世界は動く = 全部の枚で色の差が小さい画素は HUD）→ 型抜きで除く。
  指標 = tools/look/la_metrics.py（参照動画と同じ計器）。🔴「今の暗さのまま」= 前と後の L* の p5 / p50 / p95 の差を出す。
  使い方: py -3 -X utf8 tools/look/la_pf_ab.py <枚の dir>（UE のログ XGear5.log が同じ dir に在ること）[--json out.json]
"""
import argparse
import glob
import json
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import la_metrics as LM  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    shots = sorted(glob.glob(os.path.join(a.dir, "shot_*_t*.png")))
    log = open(os.path.join(a.dir, "XGear5.log"), encoding="utf-8", errors="replace").read()
    seq = [(float(m.group(1)), int(m.group(2))) for m in re.finditer(r"\[LB-SEQ\] 実秒 ([0-9.]+)（起動から）→ xgear\.LB (-?\d+)", log)]
    if not seq:
        raise SystemExit("🔴 [LB-SEQ] の行が無い = 交互に切り替わっていない")

    def la_at(t):
        cur = None
        for ts, v in seq:
            if ts <= t:
                cur = v
        return cur
    rows = []
    for p in shots:
        t = float(re.search(r"_t([0-9.]+)\.png$", p).group(1))
        rows.append((p, t, la_at(t)))
    arrs = np.stack([np.asarray(Image.open(p).convert("RGB")).astype(np.float32) for p, _, _ in rows])
    hud = (arrs.std(axis=0).max(-1) < 3.0)
    print("[LB-PF-AB] 枚 %d（前 %d・後 %d）｜ HUD の型抜き（動かない画素）= 画面の %.1f%%" % (
        len(rows), sum(1 for r in rows if r[2] == 0), sum(1 for r in rows if r[2] not in (0, None)), 100 * hud.mean()))
    res = {"before": [], "after": []}
    for p, t, v in rows:
        if v is None:
            continue
        m = LM.measure(p, invalid=hud, use_hud_rects=False)
        m["t"] = t
        m["LB"] = v
        res["before" if v == 0 else "after"].append(m)
    summ = {k: LM.summarize(v) for k, v in res.items() if v}
    for k in LM.KEYS:
        b, af = summ["before"][k]["med"], summ["after"][k]["med"]
        print("  %-22s 前 %8.3f → 後 %8.3f（差 %+.3f）" % (k, b, af, af - b))
    if a.json:
        json.dump({"rows": res, "summary": summ, "hud_frac": float(hud.mean())}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
