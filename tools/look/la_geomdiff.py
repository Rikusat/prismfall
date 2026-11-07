# -*- coding: utf-8 -*-
"""L-A §3 ③ 差分の真実源: 設計（tools/c2n/designer/design_c2nc.py）を前と後の値で作り直し、類ごとの形（頂点）を比べる。

  🔴 画素の集合で比べると「隠れていた物が見えた」（コアを縮めて後ろの橋が写った）まで「動かした」に数えてしまう（1 回目の書き出しで 20 類）。
     形は設計の頂点で比べる = 視点に依らない。
  前 = C-2N-C（R_FOOT 38・CORE_H 76）/ 後 = いま（design_c2nc の値）。頂点は 1mm に丸めて集合で比べる（並びの違いを差にしない）。
  使い方: py -3 -X utf8 tools/look/la_geomdiff.py --before "R_FOOT=38,CORE_H=76" [--json out.json]
"""
import argparse
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))


def snapshot(D, over):
    saved = {k: getattr(D, k) for k in over}
    for k, v in over.items():
        setattr(D, k, v)
    try:
        B = D.make(core_h=over.get("CORE_H"), routes=False, quiet=True)
    finally:
        for k, v in saved.items():
            setattr(D, k, v)
    out = {}
    for cls, m in B.M.items():
        pts = sorted({(round(p[0], 3), round(p[1], 3), round(p[2], 3)) for p in m.P})
        out[cls] = pts
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", default="R_FOOT=38,CORE_H=76")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    import design_c2nc as D
    over_b = {k: float(v) for k, v in (kv.split("=") for kv in a.before.split(","))}
    over_a = {k: getattr(D, k) for k in over_b}
    sa = snapshot(D, over_a)
    sb = snapshot(D, over_b)
    added = sorted(c for c in sa if sa[c] and not sb.get(c))
    removed = sorted(c for c in sb if sb[c] and not sa.get(c))
    changed = sorted(c for c in sa if sa[c] and sb.get(c) and sa[c] != sb[c])
    same = sorted(c for c in sa if sa[c] and sb.get(c) and sa[c] == sb[c])
    print("[LA-GEOMDIFF] 前 %s / 後 %s" % (over_b, over_a))
    print("[LA-GEOMDIFF] 足した %d %s ・ 消した %d %s ・ 形が変わった %d %s ・ 変わらない %d 類" % (
        len(added), added, len(removed), removed, len(changed), changed, len(same)))
    for c in changed:
        print("    %-8s 頂点 前 %d → 後 %d（共通 %d）" % (c, len(sb[c]), len(sa[c]), len(set(sb[c]) & set(sa[c]))))
    if a.json:
        json.dump({"added": added, "removed": removed, "changed": changed, "same": same, "before": over_b, "after": over_a},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
