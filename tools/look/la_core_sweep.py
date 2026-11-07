# -*- coding: utf-8 -*-
"""L-A §0（コアを小さくする）: 縮尺ごとに「外環の 4 点からコアの状態が色で読めるか」を数え、両立する一番小さいコアを選ぶ。

  🔴 決め方（数を見る前に決めた規則）:
    ① 制圧エリアの面積 ≥ C-2N-B（r 18.5〜30.5 = 1,847 m²）= 環の外の縁は闘技場の半径 50m のまま → r_in ≤ 43.7m なら満たす（縮めるほど広い）
    ② 外環の 4 点（gw・ge・osw・ose）のどこからでも、コア + 光の輪 B の画素の「最寄りの状態」の正答が 中立 / 青 / 赤 とも ≥ 90%
    ③ 写る大きさの床: 外環の 4 点でコアが画面の ≥ 0.43%（C-2N-B のコアの最小 = Ric が外環から見て合格を出した大きさ）
    → ②③ を 4 点すべてで満たす一番小さい縮尺。足元の半径 = 38m × 縮尺。
  框 = xgear.CCRig 8 の同じランの A/B（縮尺ごとに 中立 / 青 / 赤 + 型抜きの基準 / コアの印 / 光の輪 B の印）。
  使い方: py -3 -X utf8 tools/look/la_core_sweep.py <框の dir> --scales 1.0=B1,0.8=B7,... （各縮尺の先頭の状態の接尾辞 = 以後 6 枚が 中立・青・赤・基準・コア・輪）
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "c2n", "kit"))
from ue_mark_frac import _lab, marked  # noqa: E402

R_FOOT_BUILT = 38.0
CORE_FRAC_MIN = 0.43       # %（③）
READ_MIN = 0.90            # （②）


def f(d, name, sfx):
    c = sorted(glob.glob(os.path.join(d, "frame_*_%s_%s.png" % (name, sfx))))
    return c[0] if c else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--frames", default="gw,ge,osw,ose")
    ap.add_argument("--scales", required=True, help="縮尺=最初の状態の番号（B の番号）。順 = 中立・青・赤・基準・コアの印・輪の印")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    scales = []
    for kv in a.scales.split(","):
        s, b = kv.split("=")
        scales.append((float(s), int(b.lstrip("B"))))
    out = {}
    for s, b0 in scales:
        sfx = {k: "B%d" % (b0 + i) for i, k in enumerate(("A", "blue", "red", "M0", "core", "ring"))}
        rows = {}
        for fn in [x for x in a.frames.split(",") if x]:
            p0 = f(a.dir, fn, sfx["M0"])
            pc, pr = f(a.dir, fn, sfx["core"]), f(a.dir, fn, sfx["ring"])
            if not (p0 and pc and pr):
                rows[fn] = {"missing": True}
                continue
            mc = marked(p0, pc)
            mr = marked(p0, pr)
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
            rows[fn] = {"core_pct": 100.0 * float(mc.mean()), "ring_pct": 100.0 * float(mr.mean()), "acc": acc,
                        "ok_read": bool(acc) and min(acc.values()) >= READ_MIN, "ok_size": 100.0 * float(mc.mean()) >= CORE_FRAC_MIN}
        ok = all(r.get("ok_read") and r.get("ok_size") for r in rows.values())
        out[s] = {"r_foot": R_FOOT_BUILT * s, "rows": rows, "ok": ok}
        print("[LA-CORE] 縮尺 %.2f（足元 r %.1fm・制圧エリア r %.1f〜50 = %.0f m²）%s" % (
            s, R_FOOT_BUILT * s, R_FOOT_BUILT * s, np.pi * (50.0 ** 2 - (R_FOOT_BUILT * s) ** 2), "✅" if ok else "✗"))
        for fn, r in rows.items():
            if r.get("missing"):
                print("    %-4s 🔴 枚が欠けている" % fn)
                continue
            print("    %-4s コア %.2f%%・輪 %.2f%% ｜ 最寄りの正答 中立 %.0f%% / 青 %.0f%% / 赤 %.0f%% ｜ 読める %s・大きさ %s" % (
                fn, r["core_pct"], r["ring_pct"], 100 * r["acc"].get("A", 0), 100 * r["acc"].get("blue", 0), 100 * r["acc"].get("red", 0),
                "✅" if r["ok_read"] else "✗", "✅" if r["ok_size"] else "✗"))
    good = [s for s in out if out[s]["ok"]]
    if good:
        sm = min(good)
        print("[LA-CORE] 🔴 両立する一番小さい縮尺 = %.2f（足元の半径 %.1fm・足元の径 ÷ 外環の外縁 440.8m = %.1f%%）" % (sm, R_FOOT_BUILT * sm, 100 * 2 * R_FOOT_BUILT * sm / 440.8))
    else:
        print("[LA-CORE] 🔴 どの縮尺も両立しない")
    if a.json:
        json.dump({str(k): v for k, v in out.items()}, open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
