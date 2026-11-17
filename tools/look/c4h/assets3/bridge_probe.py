# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の仮の形を現物で数える（設計の台本を建てて、類ごとの三角形・box() の記録・obox() の呼び出しを記録する。書き出さない）。
   py -3 -X utf8 bridge_probe.py <木の根（影）> <出力 json>
   obox の記録 = design_c2p が c2p_tools.obox / seg_box で書いた箱（中心・軸・半分の寸法・類・三角形の範囲）= 箱の記録（c2n_kit.Board.box）に入らない形"""
import contextlib, io, json, math, os, sys, time
ROOT = sys.argv[1]
OUT = sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(ROOT, "tools", "c2n", "kit"), os.path.join(ROOT, "tools", "c2n", "designer"), os.path.join(ROOT, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import c2p_tools as T  # noqa: E402
REC = []
_ob = T.obox


def obox_rec(m, c, u, v, w, hu, hv, hw):
    i0 = len(m.I) // 3
    _ob(m, c, u, v, w, hu, hv, hw)
    REC.append({"m": m, "i0": i0, "i1": len(m.I) // 3, "c": list(c), "u": list(u), "v": list(v), "w": list(w), "h": [hu, hv, hw]})


T.obox = obox_rec
import export_ue as EU  # noqa: E402
t0 = time.time()
lay = os.path.join(ROOT, "data", "cc_halo_b.txt")
prm = {}
for ln in io.open(lay, encoding="utf-8"):
    f = [x.strip() for x in ln.split("|")]
    if f and f[0] == "param" and len(f) > 2:
        prm[f[1]] = f[2]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    B = EU.load_design(os.path.join(ROOT, prm["design"]))
print("design %s built in %.1fs" % (prm["design"], time.time() - t0))
ids = {id(m): k for k, m in B.M.items()}
cls_tris = {k: len(m.I) // 3 for k, m in B.M.items()}
want = [k for k in cls_tris if k.startswith(("BR_", "PH_")) or k in ("PIER",)]
print("classes:", {k: cls_tris[k] for k in sorted(want)})
obs = []
for r in REC:
    k = ids.get(id(r["m"]), "?")
    if k.startswith(("BR_", "PH_")):
        obs.append({kk: vv for kk, vv in r.items() if kk != "m"} | {"cls": k})
boxes = [b for b in getattr(B, "boxes", []) if b["cls"] in ("PH_SOLID", "PH_STONE", "PIER") and b["base"].startswith(("tb_", "isle_"))]
import design_c2p as DC  # noqa: E402
P = DC.P
info = {"Z_ROAD": DC.Z_ROAD, "Z_TER": DC.Z_TER, "Z_PLAZA": DC.Z_PLAZA, "TH": DC.TH, "Z_ARENA": DC.Z_ARENA, "P": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}}
R = B.raster(res=1.0)
import numpy as np  # noqa: E402
np.save(os.path.join(os.path.dirname(OUT), "walk_raster_cnt.npy"), np.asarray(R["cnt"]))
np.save(os.path.join(os.path.dirname(OUT), "walk_raster_top.npy"), np.asarray(R["top"]))
info["raster"] = {k: R[k] for k in ("x0", "y0", "res", "nx", "ny")}
out = {"classes": cls_tris, "obox": obs, "boxes": boxes, "bridges": getattr(B, "bridges", []), "placeholders": getattr(B, "placeholders", []), "info": info}
json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: list(o) if isinstance(o, tuple) else str(o))
from collections import Counter  # noqa: E402
cnt = Counter((o["cls"], tuple(round(x, 2) for x in o["h"])) for o in obs)
for (c, h), n in sorted(cnt.items()):
    print("  obox %-14s half %-22s x %d" % (c, h, n))
for b in boxes:
    print("  box %-28s cls %-8s x %.2f y %.2f z %.2f yaw %.1f L %.2f T %.2f H %.2f tris %d-%d" % (b["name"], b["cls"], b["x"], b["y"], b["z"], b["yaw"], b["L"], b["T"], b["H"], b["i0"], b["i1"]))
print("Z_ROAD %.3f Z_TER %.3f Z_PLAZA %.3f TH %.3f Z_ARENA %.3f" % (DC.Z_ROAD, DC.Z_TER, DC.Z_PLAZA, DC.TH, DC.Z_ARENA))
