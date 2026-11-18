# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役）: 樹の生成器（kit_new/crystal_tree.py）を盤面の写し（board_snap.py の出力）で回す = 書き出しの道具を通さない試し。
   面の表は新しい表（Table）に樹の行だけを書いて [CRYS2-TAB] と同じ検査を回す（本物の表は書かない）。
   出力（scratch）: <dir>/trees.npz（類ごとの頂点・三角形）・<dir>/trees.json（build の記録と行）・<dir>/CRYSTAB_tree_only.png
   py -3 -X utf8 tree_try.py <board dir> <出力 dir> [CLEAR_M]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
for p in (os.path.join(HERE, "kit_new"), os.path.join(REPO, "tools", "c2n", "kit"), os.path.join(REPO, "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)
import numpy as np  # noqa: E402
import cc_scenery_gen as G  # noqa: E402
import crystal_gen2 as C2  # noqa: E402
import crystal_tree as CT  # noqa: E402

bdir, out = sys.argv[1], sys.argv[2]
clear = float(sys.argv[3]) if len(sys.argv) > 3 else CT.CLEAR_M
os.makedirs(out, exist_ok=True)
meta = json.load(open(os.path.join(bdir, "board.json"), encoding="utf-8"))


class FakeB:
    pass


B = FakeB()
B.isles = meta["isles"]
B.solids = [{"name": p["name"], "pts": [tuple(q) for q in p["pts"]], "z0": p["z0"], "z1": p["z1"]} for p in meta["peds"]]
B.M = {}
tab = C2.Table()
meshes = []
info, lines = CT.build(B, tab, meshes, clear_m=clear)
for ln in lines:
    print(ln)
u16 = tab.encode()
png = os.path.join(out, "CRYSTAB_tree_only.png")
C2.write_png16(png, u16)
om, on = C2.verify_table(C2.read_png16(png), meshes)
print("[SUBTREE-TAB] 樹だけの表 %d 行 ｜ 読み戻した面の式と頂点: 外へ出る量の最大 %.4f m・面からの距離の最大 %.4f m（≤ 0.01 %s）" % (len(tab.rows), om, on, "✅" if om <= 0.01 and on <= 0.01 else "🔴"))
arr = {}
for c, m in B.M.items():
    arr["P_" + c] = np.asarray(m.P, np.float32)
    arr["I_" + c] = np.asarray(m.I, np.int32).reshape(-1, 3)
    if m.C:
        arr["C_" + c] = np.asarray(m.C, np.float32)
np.savez_compressed(os.path.join(out, "trees.npz"), **arr)
info["tab_check"] = {"out_max": om, "on_max": on, "rows": len(tab.rows)}
info["crystals"] = {}
for cls, m in B.M.items():
    pass
json.dump(info, open(os.path.join(out, "trees.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
print("[SUBTREE-TRY] 類 %d・行 %d・帯に外れた類 %s" % (len(B.M), len(tab.rows), info["bad"] or "なし"))
