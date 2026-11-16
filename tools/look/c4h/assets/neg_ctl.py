# -*- coding: utf-8 -*-
"""C-4H: controls on the pier code of the PATCHED shadow kit (no full export; calls the functions directly on the built design).
   (0) default config: instances == the s4_cpier instances of the trial export try3 (same numbers through a second call path)
   (1) y-mirror: every pier at (x, y) has a partner at (x, -y) with the same asset(s)
   (2) negative control: CPIER_EDGE_M = -1.0 (no shrink) -> M02 stays 15.0 m under the 14 m deck -> 'ends outside the deck' must fire and cpier_bad > 0
   (3) switch: outer / gate / isle removed from CPIER_FAM -> 67 boxes replaced, the rest class = 60 + 96 x 10 triangles, placement runs"""
import contextlib, io, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SH = os.path.join(HERE, "shadow")
for p in ("tools/c2n/kit", "tools", "tools/c2n/designer"):
    sys.path.insert(0, os.path.join(SH, p))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
os.environ.setdefault("C2P_FAST", "1")
import export_ue as EU
import cc_stage2 as S2

with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_c2p.py"))
R = B.raster(res=1.0)


def walk(x, y):
    i, j = int((x - R["x0"]) / R["res"]), int((y - R["y0"]) / R["res"])
    return 0 <= i < R["nx"] and 0 <= j < R["ny"] and R["cnt"][j, i] > 0


def run():
    inst, lines, rep = [], [], {}
    S2.place_causeway(B, inst, lines, rep, walk)
    return inst, lines, rep


# (0)
inst, lines, rep = run()
T3 = [i for i in json.load(io.open(os.path.join(HERE, "try3", "cc_halo_p.build.json"), encoding="utf-8"))["instances"] if i["kind"] == "s4_cpier"]
mine = [{k: (round(v, 5) if isinstance(v, float) else v) for k, v in i.items()} for i in inst]
print("(0) 既定: 資産 %d 個 ｜ 試しの書き出し try3 の s4_cpier %d 個と %s ｜ cpier_bad %d" % (len(inst), len(T3), "一致 ✅" if mine == T3 else "🔴 違う", rep["cpier_bad"]))
# (1)
rows = rep["cpier"]
miss = bad = 0
for r in rows:
    tw = [q for q in rows if q["fam"] == r["fam"] and abs(q["x"] - r["x"]) < 1e-6 and abs(q["y"] + r["y"]) < 1e-6]
    if not tw:
        miss += 1
    elif tw[0]["keys"] != r["keys"]:
        bad += 1
print("(1) 鏡映の対（y → −y）: 箱 %d のうち 相手が無い %d・相手と資産が違う %d %s" % (len(rows), miss, bad, "✅" if (miss == 0 and bad == 0) else "🔴"))
# (2)
e0 = S2.CPIER_EDGE_M
S2.CPIER_EDGE_M = -1.0
inst2, lines2, rep2 = run()
S2.CPIER_EDGE_M = e0
eo = sum(r["ends_out"] for r in rep2["cpier"])
who = sorted({(r["fam"], tuple(r["keys"])) for r in rep2["cpier"] if r["ends_out"]})
print("(2) 陰性対照（縁の余白 −1.0m = 縮めない）: 床の縁の外へ出た端 %d（0 より大きいはず）・cpier_bad %d・出た箱の系統と資産 = %s %s" % (
    eo, rep2["cpier_bad"], " / ".join("%s %s" % (f, "+".join(k[-3:] for k in ks)) for f, ks in who), "✅ 鳴る" if (eo > 0 and rep2["cpier_bad"] > 0) else "🔴 鳴らない"))
print("    その行の末尾: %s" % lines2[0][-40:])
# (3)
fam0 = dict(S2.CPIER_FAM)
for f in ("outer_pier", "gate", "isle"):
    S2.CPIER_FAM.pop(f)
reps, keep = S2.causeway_boxes(B)
B.M.pop(EU.PIER_REST, None)
pr = EU.make_pier_rest(B)
inst3, lines3, rep3 = run()
by = {}
for i in inst3:
    by[i["key"][-3:]] = by.get(i["key"][-3:], 0) + 1
print("(3) 切り替え（外環・門の道・中州の入口を CPIER_FAM から外す）: 替える箱 %d（67 のはず）・残す箱 %d（102 のはず）・類の残りの写し 三角形 %d（1020 のはず）・置いた資産 %d 個（%s）・cpier_bad %d %s" % (
    len(reps), len(keep), pr["tris"], len(inst3), "・".join("%s %d" % kv for kv in sorted(by.items())), rep3["cpier_bad"],
    "✅" if (len(reps) == 67 and len(keep) == 102 and pr["tris"] == 1020 and rep3["cpier_bad"] == 0) else "🔴"))
S2.CPIER_FAM.clear()
S2.CPIER_FAM.update(fam0)
