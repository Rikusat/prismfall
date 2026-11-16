# -*- coding: utf-8 -*-
"""C-4H: tables from the PATCHED shadow kit's cc_stage2.build (same call shape as tools/look/lc1/mesa_table.py).
   py -3 -X utf8 tables.py c2nc   -> positive control: the first two blocks must equal tools/look/lc1/mesa_table.txt byte for byte
   py -3 -X utf8 tables.py c2p    -> the board as built (design_c2p): mesa before/after + causeway pier tables"""
import contextlib, io, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SH = os.path.join(HERE, "shadow")
for p in ("tools/c2n/kit", "tools", "tools/c2n/designer"):
    sys.path.insert(0, os.path.join(SH, p))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import export_ue as EU
import cc_stage2 as S2
import design_default as DD

which = sys.argv[1] if len(sys.argv) > 1 else "c2p"
os.environ.setdefault("C2P_FAST", "1")
with contextlib.redirect_stdout(io.StringIO()):
    B = EU.load_design(os.path.join(SH, "tools", "c2n", "designer", "design_%s.py" % which))
    B.fence_waist = json.load(io.open(os.path.join(HERE, "try0", "cc_halo_p.build.json") if which == "c2p" else os.path.join(SH, "data", "cc_halo_b.build.json"), encoding="utf-8")).get("fence_waist", [])
    res = S2.build(B, getattr(B.M.get("CRYSTAL"), "RECC", None))
rep = res["report"]
out = []
W = out.append
W([ln for ln in res["lines"] if "S3-MESA" in ln][0])
W("| 台地 | 象限 | 方位° | 距離 m | 設計の半径 | 設計の頂 | 資産 | 向き° | 倍率 | 資産の幅 m（長 × 短）| 頂 m | 頂の差 |")
for r in sorted(rep["mesa"], key=lambda q: (q["mi"], q["qi"])):
    az, dist, zt, rad, ns, nf = DD.MESAS[r["mi"]]
    e = S2.local(r["key"])[1]
    W("| M%d | %d | %.0f | %.0f | %.0f | %+.0f | %s | %.0f | %.0f | %.0f × %.0f | %+.1f | %+.1f |" % (
        r["mi"], r["qi"], az, dist, rad, zt, r["key"][3:], r["yaw"], r["u"], e[0] * r["u"], e[1] * r["u"], r["top"], r["top"] - r["design_top"]))
n_ctl = len(out)
W("")
W([ln for ln in res["lines"] if "S4-MESA" in ln][0])
W("| 台地 | 象限 | 方位° | 距離 m | 設計の半径 | 設計の頂 | 資産 | 向き° | 倍率 | 資産の幅 m（長 × 短）| 頂 m | 頂の差 | 雲海の上 ÷ 資産の高さ | 前の資産・向き |")
for r in sorted(rep["mesa4"], key=lambda q: (q["mi"], q["qi"])):
    az, dist, zt, rad, ns, nf = DD.MESAS[r["mi"]]
    e = S2.local(r["key"])[1]
    W("| M%d | %d | %.0f | %.0f | %.0f | %+.0f | %s | %.0f | %.0f | %.0f × %.0f | %+.1f | %+.1f | %.0f%% | %s |" % (
        r["mi"], r["qi"], az, dist, rad, zt, r["key"][3:], r["yaw"], r["u"], e[0] * r["u"], e[1] * r["u"], r["top"], r["top"] - r["design_top"], 100 * r["vis"],
        ("同じ" if (r["prev_key"] == r["key"] and r["prev_yaw"] == r["yaw"]) else "🔴 %s・%.0f°" % (r["prev_key"][3:], r["prev_yaw"]))))
W("")
W([ln for ln in res["lines"] if "S4-CPIER" in ln][0])
ja = {"ring_pier": "中環", "flank_pier": "側面の道", "lane": "中央レーン", "outer_pier": "外環", "gate": "門の道", "isle": "中州の入口の橋"}
W("| 系統 | 箱の数 | 箱 m（横切る × 沿う × 高さ）| 資産（個数）| 一様の倍率 | 置いた寸法 m（横切る × 沿う × 高さ）| 長さの倍率 | 向きの回し |")
inst = [i for i in res["instances"] if i["kind"] == "s4_cpier"]
k = 0
fam_rows = {}
for r in rep["cpier"]:
    mine = inst[k:k + r["n"]]
    k += r["n"]
    f = fam_rows.setdefault(r["fam"], {"n": 0, "box": set(), "keys": {}, "turn": set()})
    f["n"] += 1
    f["box"].add(tuple(round(v, 2) for v in r["box"]))
    for i in mine:
        e = S2.local(i["key"])[1]
        turn = round((i["yaw"] - r["yaw"]) % 360.0, 1)
        across_u = turn % 180.0 == 0.0
        dims = (e[0] * i["sx"], e[1] * i["sy"], e[2] * i["sz"]) if across_u else (e[1] * i["sy"], e[0] * i["sx"], e[2] * i["sz"])
        kk = f["keys"].setdefault(i["key"], {"n": 0, "u": set(), "dims": set(), "kl": set()})
        kk["n"] += 1
        kk["u"].add(round(i["sz"], 2))
        kk["dims"].add(tuple(round(v, 1) for v in dims))
        kk["kl"].add(round((i["sx"] if across_u else i["sy"]) / i["sz"], 2))
        f["turn"].add(turn)
for fam in ("ring_pier", "flank_pier", "lane", "outer_pier", "gate", "isle"):
    if fam not in fam_rows:
        continue
    f = fam_rows[fam]
    W("| %s | %d | %s | %s | %s | %s | %s | %s |" % (
        ja[fam], f["n"], " / ".join("%g × %g × %g" % b for b in sorted(f["box"])),
        "・".join("%s %d" % (k_.replace("CC_CAUSEWAY_PIER_", ""), v["n"]) for k_, v in sorted(f["keys"].items())),
        "・".join("%s ×%s" % (k_.replace("CC_CAUSEWAY_PIER_", ""), "/".join("%.2f" % u for u in sorted(v["u"]))) for k_, v in sorted(f["keys"].items())),
        "・".join("%s %s" % (k_.replace("CC_CAUSEWAY_PIER_", ""), "/".join("%.1f × %.1f × %.1f" % d for d in sorted(v["dims"]))) for k_, v in sorted(f["keys"].items())),
        "・".join("%s %s" % (k_.replace("CC_CAUSEWAY_PIER_", ""), "/".join("%.2f" % q for q in sorted(v["kl"]))) for k_, v in sorted(f["keys"].items())),
        "/".join("%g°" % t for t in sorted(f["turn"]))))
W("- 置いた後の頂点: 底の浮き 最大 %.4fm・頂の刺さり 最大 %.4fm・床の縁の外へ出た端 %d ｜ 資産 %d 個の三角形の合計 %s" % (
    max(abs(r["float"]) for r in rep["cpier"]), max(abs(r["pierce"]) for r in rep["cpier"]), sum(r["ends_out"] for r in rep["cpier"]), len(inst),
    format(sum(len(S2.local(i["key"])[0]) for i in inst), ",")))
# sequence along each ring (key letters), for the reader
for fam in ("ring_pier", "outer_pier"):
    g = sorted([r for r in rep["cpier"] if r["fam"] == fam], key=lambda r: math.atan2(r["y"], r["x"]))
    if g:
        W("- %s の並び（方位 −180° → +180°）: %s" % (ja[fam], " ".join(r["keys"][0][-3:] for r in g)))
txt = "\n".join(out) + "\n"
io.open(os.path.join(HERE, "tables_%s.txt" % which), "w", encoding="utf-8", newline="\n").write(txt)
if True:
    real = io.open(r"C:\Users\佐藤　陸\prismfall\prismfall\tools\look\lc1\mesa_table.txt", encoding="utf-8").read()
    mine = "\n".join(out[:n_ctl]) + "\n"
    print("[CTL] 前の割り当ての表（s3_mesa）= tools/look/lc1/mesa_table.txt と %s（%d 文字 / %d 文字）" % ("バイト一致 ✅" if mine.replace("\r\n", "\n") == real.replace("\r\n", "\n") else "🔴 違う", len(mine), len(real)))
print(txt)
