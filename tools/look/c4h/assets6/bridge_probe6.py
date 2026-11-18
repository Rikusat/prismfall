# -*- coding: utf-8 -*-
"""C-4H 段 6: 可動橋・中州の仮の形を現物で数える（前の版 assets3/bridge_probe.py と同じ作り = 設計の台本を建てて、類ごとの三角形・box() の記録・obox() の呼び出しを記録する。書き出さない）。
   足した物（E16・E19・E18 の幾何に使う）: B.solids（結晶の輪の当たり core_ring_*・遮蔽 core_cov_*・台座 isle_ped_*）・類の網（P・I）を npz へ
   （葉の当たり BR_*_LEAF・葉の見え BR_*_LEAFV・結晶 CRYSTAL・コア CORE・制圧の印 MARK / MARK2・光 GLOW_W・仮の形 PH_SOLID / PH_STONE）
   py -3 -X utf8 bridge_probe6.py <木の根（影）> <出力 json>"""
import contextlib, io, json, math, os, sys, time
ROOT = sys.argv[1]
OUT = sys.argv[2]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (os.path.join(ROOT, "tools", "c2n", "kit"), os.path.join(ROOT, "tools", "c2n", "designer"), os.path.join(ROOT, "tools")):
    sys.path.insert(0, p)
os.environ.setdefault("C2P_FAST", "1")
import numpy as np  # noqa: E402
import c2p_tools as T  # noqa: E402
REC = []
_ob = T.obox


def obox_rec(m, c, u, v, w, hu, hv, hw):
    i0 = len(m.I) // 3
    _ob(m, c, u, v, w, hu, hv, hw)
    REC.append({"m": m, "i0": i0, "i1": len(m.I) // 3, "c": list(c), "u": list(u), "v": list(v), "w": list(w), "h": [hu, hv, hw]})


T.obox = obox_rec
import export_ue as EU  # noqa: E402
import cc_stage5  # noqa: E402,F401   # 設計を建てる間の標準出力の差し替えの前に読み込む（cc_face_fit が読み込みのとき sys.stdout.reconfigure を呼ぶ）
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
pillars = [b for b in getattr(B, "boxes", []) if b.get("src") == "pillar" and b["cls"] == "PH_SOLID"]
import design_c2p as DC  # noqa: E402
P = DC.P
info = {"Z_ROAD": DC.Z_ROAD, "Z_TER": DC.Z_TER, "Z_PLAZA": DC.Z_PLAZA, "TH": DC.TH, "Z_ARENA": DC.Z_ARENA, "P": {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}}
solids = [{"name": s["name"], "pts": [list(p) for p in s["pts"]], "z0": s["z0"], "z1": s["z1"]} for s in B.solids
          if s["name"].startswith(("core_ring", "core_cov", "isle_ped", "tb_"))]
mesh_cls = [k for k in B.M if k.startswith(("BR_", "PH_")) or k in ("CRYSTAL", "CORE", "MARK", "MARK2", "GLOW_W", "GLOW_A", "GLOW_B", "ARENA", "PLAZA", "ROAD", "BRIDGE", "PIER")]
npz = {}
for k in mesh_cls:
    m = B.M[k]
    npz["P_" + k] = np.asarray(m.P, np.float64)
    npz["I_" + k] = np.asarray(m.I, np.int64)
np.savez_compressed(os.path.splitext(OUT)[0] + "_mesh.npz", **npz)
out = {"classes": cls_tris, "obox": obs, "boxes": boxes, "pillars": pillars, "solids": solids, "bridges": getattr(B, "bridges", []),
       "placeholders": getattr(B, "placeholders", []), "relics": getattr(B, "relics", []), "isles": getattr(B, "isles", []), "info": info,
       "core": getattr(B, "core", None), "mesh_classes": mesh_cls}
json.dump(out, io.open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda o: list(o) if isinstance(o, tuple) else str(o))
from collections import Counter  # noqa: E402
cnt = Counter((o["cls"], tuple(round(x, 2) for x in o["h"])) for o in obs)
for (c, h), n in sorted(cnt.items()):
    print("  obox %-14s half %-22s x %d" % (c, h, n))
for b in boxes:
    print("  box %-28s cls %-8s x %.2f y %.2f z %.2f yaw %.1f L %.2f T %.2f H %.2f tris %d-%d" % (b["name"], b["cls"], b["x"], b["y"], b["z"], b["yaw"], b["L"], b["T"], b["H"], b["i0"], b["i1"]))
for b in pillars:
    print("  pillar %-25s cls %-8s x %.2f y %.2f z %.2f r %.2f sides %s H %.2f" % (b["name"], b["cls"], b["x"], b["y"], b["z"], b.get("r", 0), b.get("sides"), b["H"]))
print("solids: %s" % Counter(s["name"].split("_")[0] + "_" + s["name"].split("_")[1] for s in solids))
print("mesh npz classes: %s" % {k: cls_tris[k] for k in mesh_cls})
print("Z_ROAD %.3f Z_TER %.3f Z_PLAZA %.3f TH %.3f Z_ARENA %.3f" % (DC.Z_ROAD, DC.Z_TER, DC.Z_PLAZA, DC.TH, DC.Z_ARENA))
