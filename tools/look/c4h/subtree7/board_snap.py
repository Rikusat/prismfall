# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 設計の盤面（design_c2p.make）を 1 回だけ組み、樹の設計に要る物を写して保存する（約 70 秒 → 以後は読むだけ）。
   🔴 本物の書き出しはしない（B.export も書き出しの道具も呼ばない）。経路の覚え書き（c2p_routes_cache.json）は既に在る = 読むだけ（C2P_FAST=1）。
   出力（scratch）: <dir>/board.npz（類ごとの頂点と三角形）+ <dir>/board.json（中州・台座の当たり・コア・P・Z_PLAZA・類の一覧）
   py -3 -X utf8 board_snap.py <出力 dir>"""
import json
import os
import sys
import time

os.environ.setdefault("C2P_FAST", "1")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
for p in (os.path.join(REPO, "tools", "c2n", "designer"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
cache = os.path.join(REPO, "tools", "c2n", "designer", "c2p_routes_cache.json")
sha0 = os.path.getmtime(cache) if os.path.exists(cache) else None
t0 = time.time()
import design_c2p as D  # noqa: E402
B = D.make(quiet=True)
arr = {}
cls = []
for c, m in B.M.items():
    if not m.I:
        continue
    arr["P_" + c] = np.asarray(m.P, np.float32)
    arr["I_" + c] = np.asarray(m.I, np.int32).reshape(-1, 3)
    cls.append(c)
np.savez_compressed(os.path.join(out, "board.npz"), **arr)
peds = [{"name": s["name"], "pts": [list(map(float, p)) for p in s["pts"]], "z0": float(s["z0"]), "z1": float(s["z1"])} for s in B.solids if s["name"].startswith("isle_ped_")]
meta = {"isles": B.isles, "peds": peds, "core": B.core, "P": {k: (list(v) if isinstance(v, tuple) else v) for k, v in D.P.items()},
        "Z_PLAZA": D.Z_PLAZA, "Z_ROAD": D.Z_ROAD, "Z_ARENA": D.Z_ARENA, "classes": cls, "relics": B.relics, "placeholders": B.placeholders,
        "cams": [c for c in B.cams if str(c.get("name", "")).startswith(("p_isle", "v3", "top", "osw", "d1"))] if hasattr(B, "cams") else [],
        "sec": round(time.time() - t0, 1)}
json.dump(meta, open(os.path.join(out, "board.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
sha1 = os.path.getmtime(cache) if os.path.exists(cache) else None
print("[BOARD-SNAP] %d 類・%.1f 秒・経路の覚え書き %s" % (len(cls), time.time() - t0, "触れていない ✅" if sha0 == sha1 else "🔴 書き換わった"))
