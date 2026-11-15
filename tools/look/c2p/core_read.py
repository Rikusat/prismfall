# -*- coding: utf-8 -*-
"""C-2P 段 1: 外環の 4 点（gw・ge・osw・ose）から、コア（結晶の輪）+ 光の輪 B の状態（中立 / 青 / 赤）が色で読めるか。
   物差しは L-A の tools/look/la_core_sweep.py と同じ（決まり ② = 最寄りの状態の正答が 3 状態とも ≥ 90% / ③ = コアが画面の ≥ 0.43%）。
   違い = 縮尺の掃引をせず、可動橋の姿（立った / 倒れた）ごとに 1 組を読む。

   框 = xgear.CCRig 8 の同じランの A/B。1 組 = 連続する 6 状態 [中立・青・赤・型抜きの基準・コアの印・輪の印]。
   py -3 -X utf8 tools/look/c2p/core_read.py <框の dir> --sets 立った姿=B1,倒れた姿=B7 [--frames gw,ge,osw,ose] [--json out.json]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "c2n", "kit"))
from ue_mark_frac import _lab, marked  # noqa: E402

CORE_FRAC_MIN = 0.43
READ_MIN = 0.90


def f(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    c = [x for x in c if os.path.basename(x).split("_", 2)[2] == "%s_%s.png" % (name, sfx)]
    return c[0] if c else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--frames", default="gw,ge,osw,ose")
    ap.add_argument("--sets", required=True)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    out = {}
    for kv in a.sets.split(","):
        label, b = kv.split("=")
        b0 = int(b.lstrip("B"))
        sfx = {k: "B%d" % (b0 + i) for i, k in enumerate(("A", "blue", "red", "M0", "core", "ring"))}
        rows = {}
        print("== 状態の読み（%s・状態 %s〜B%d）==" % (label, b, b0 + 5))
        print("| 框 | コアが画面に占める % | 光の輪 B % | 最寄りの状態の正答 中立 / 青 / 赤 % | 読める（3 つとも ≥ 90%）| 大きさ（≥ 0.43%）|")
        print("|---|---|---|---|---|---|")
        for fn in [x for x in a.frames.split(",") if x]:
            p0, pc, pr = f(a.dir, fn, sfx["M0"]), f(a.dir, fn, sfx["core"]), f(a.dir, fn, sfx["ring"])
            if not (p0 and pc and pr):
                print("| %s | 🔴 枚が欠けている |" % fn)
                rows[fn] = {"missing": True}
                continue
            mc, mr = marked(p0, pc), marked(p0, pr)
            m = mc | mr
            labs = {st: _lab(np.asarray(Image.open(f(a.dir, fn, sfx[st])).convert("RGB"))) for st in ("A", "blue", "red") if f(a.dir, fn, sfx[st])}
            refs = {st: labs[st][m].mean(axis=0) for st in labs} if m.any() else {}
            acc = {}
            if refs:
                names = list(refs)
                R = np.array([refs[k] for k in names])
                for st in names:
                    px = labs[st][m]
                    k = np.linalg.norm(px[:, None, :] - R[None, :, :], axis=-1).argmin(axis=1)
                    acc[st] = float((k == names.index(st)).mean())
            r = {"core_pct": 100.0 * float(mc.mean()), "ring_pct": 100.0 * float(mr.mean()), "acc": acc,
                 "ok_read": bool(acc) and min(acc.values()) >= READ_MIN, "ok_size": 100.0 * float(mc.mean()) >= CORE_FRAC_MIN}
            rows[fn] = r
            print("| %s | %.2f | %.2f | %.0f / %.0f / %.0f | %s | %s |" % (fn, r["core_pct"], r["ring_pct"], 100 * acc.get("A", 0), 100 * acc.get("blue", 0), 100 * acc.get("red", 0),
                                                                    "✅" if r["ok_read"] else "✗", "✅" if r["ok_size"] else "✗"))
        ok = all((not r.get("missing")) and r.get("ok_read") and r.get("ok_size") for r in rows.values())
        accs = [min(r["acc"].values()) for r in rows.values() if r.get("acc")]
        print("%s: %s ｜ 最寄りの正答の最小 %.0f%%・コアの大きさ %.2f〜%.2f%%" % (
            label, "✅ 4 点とも読める" if ok else "✗", 100 * min(accs) if accs else 0,
            min(r["core_pct"] for r in rows.values() if "core_pct" in r), max(r["core_pct"] for r in rows.values() if "core_pct" in r)))
        out[label] = {"rows": rows, "ok": ok}
    if a.json:
        json.dump(out, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
