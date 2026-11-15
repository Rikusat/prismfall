# -*- coding: utf-8 -*-
"""近い台地の割り当ての表（cc_stage2.build の rep["mesa"]）。py -3 -X utf8 tools/look/lc1/mesa_table.py"""
import sys, os, io, contextlib, math
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
for p in ("tools/c2n/kit", "tools", "tools/c2n/designer"):
    sys.path.insert(0, os.path.join(R, p))
import json
import export_ue as EU
import cc_stage2 as S2
import design_default as DD
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(R, "tools", "c2n", "designer", "design_c2nc.py"))
    B.fence_waist = json.load(io.open(os.path.join(R, "data", "cc_halo_b.build.json"), encoding="utf-8")).get("fence_waist", [])
    res = S2.build(B, getattr(B.M.get("CRYSTAL"), "RECC", None))
print([ln for ln in res["lines"] if "S3-MESA" in ln][0])
print("| 台地 | 象限 | 方位° | 距離 m | 設計の半径 | 設計の頂 | 資産 | 向き° | 倍率 | 資産の幅 m（長 × 短）| 頂 m | 頂の差 |")
for r in sorted(res["report"]["mesa"], key=lambda q: (q["mi"], q["qi"])):
    az, dist, zt, rad, ns, nf = DD.MESAS[r["mi"]]
    e = S2.local(r["key"])[1]
    print("| M%d | %d | %.0f | %.0f | %.0f | %+.0f | %s | %.0f | %.0f | %.0f × %.0f | %+.1f | %+.1f |" % (
        r["mi"], r["qi"], az, dist, rad, zt, r["key"][3:], r["yaw"], r["u"], e[0] * r["u"], e[1] * r["u"], r["top"], r["top"] - r["design_top"]))
