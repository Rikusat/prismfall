# -*- coding: utf-8 -*-
"""C-2P 段 1: 走れる面の格子（0.5m）の前後 = 前の設計（design_c2nc.py）と増築の設計（design_c2p.py）を同じ道具（B.raster）で読み、
   面積・増えた所・減った所を出す。葉（可動橋）は格子の外（2 層目）= 別に数える。

   py -3 -X utf8 tools/look/c2p/walk_diff.py [--json out.json]
   🔴 重い（設計を 2 つ建てる = 1〜2 分）。UE のランと同時に回さない。
"""
import io
import json
import math
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "designer"))
sys.path.insert(0, os.path.join(REPO, "tools"))
os.environ.setdefault("C2P_FAST", "1")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    import export_ue as EU
    Ba = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2nc.py"))
    Bb = EU.load_design(os.path.join(REPO, "tools", "c2n", "designer", "design_c2p.py"))
    Ra, Rb = Ba.raster(res=0.5), Bb.raster(res=0.5)
    assert (Ra["x0"], Ra["y0"], Ra["nx"], Ra["ny"]) == (Rb["x0"], Rb["y0"], Rb["nx"], Rb["ny"]), "格子の枠が違う"
    wa, wb = Ra["cnt"] > 0, Rb["cnt"] > 0
    cell = 0.25
    xs = Ra["x0"] + (np.arange(Ra["nx"]) + 0.5) * Ra["res"]
    ys = Ra["y0"] + (np.arange(Ra["ny"]) + 0.5) * Ra["res"]
    X, Y = np.meshgrid(xs, ys)
    Rr = np.hypot(X, Y)
    out = {"before_m2": float(wa.sum() * cell), "after_m2": float(wb.sum() * cell)}
    print("走れる面の格子（0.5m）: 前 %.0f m² → 後 %.0f m²（%+.0f）｜ 増えた %.0f m²・減った %.0f m²" % (
        out["before_m2"], out["after_m2"], out["after_m2"] - out["before_m2"], (wb & ~wa).sum() * cell, (wa & ~wb).sum() * cell))
    isles = [(i["x"], i["y"], i["r"]) for i in getattr(Bb, "isles", [])]
    regs = [("コア（r ≤ 50）", Rr <= 50.0)]
    m_is = np.zeros_like(wa)
    for (ix, iy, ir) in isles:
        m_is |= np.hypot(X - ix, Y - iy) <= ir + 1.0
    regs.append(("中州の床（中心から r + 1m）", m_is))
    m_west = (X < 0) & (Rr > 50.0) & ~m_is
    m_east = (X > 0) & (Rr > 50.0)
    regs.append(("西の半分（コアと中州の床を除く = 入口の橋ほか）", m_west))
    regs.append(("東の半分（コアを除く = 積み替えの台ほか）", m_east))
    print("| 所 | 前 m² | 後 m² | 増えた | 減った |")
    print("|---|---|---|---|---|")
    out["regions"] = []
    for nm, m in regs:
        r = dict(name=nm, before=float((wa & m).sum() * cell), after=float((wb & m).sum() * cell),
                 added=float((wb & ~wa & m).sum() * cell), removed=float((wa & ~wb & m).sum() * cell))
        out["regions"].append(r)
        print("| %s | %.0f | %.0f | %.0f | %.0f |" % (nm, r["before"], r["after"], r["added"], r["removed"]))
    # y の鏡映（陣営の公平）
    mis = int((wb != wb[::-1, :]).sum())
    mis_a = int((wa != wa[::-1, :]).sum())
    misx = int((wb != wb[:, ::-1]).sum())
    out.update(mirror_y_mismatch_after=mis, mirror_y_mismatch_before=mis_a, mirror_x_mismatch_after=misx)
    print("y の鏡映（南 ↔ 北 = 陣営）の不一致: 前 %d セル → 後 %d セル ｜ x の鏡映（西 ↔ 東）の不一致: 後 %d セル = %.0f m²（MW = 中州 西・橋 東 = 東西は鏡映でない）" % (mis_a, mis, misx, misx * cell))
    # 葉（2 層目）
    leaf = 0.0
    for b in getattr(Bb, "bridges", []):
        leaf += b.get("length", 0.0) * b.get("width", 0.0)
    out["leaf_m2"] = leaf
    print("葉（可動橋 2 本・格子の外の 2 層目）= 長さ × 幅 の計 %.0f m²（倒れた姿のときだけ走れる）" % leaf)
    if "--json" in sys.argv:
        io.open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
