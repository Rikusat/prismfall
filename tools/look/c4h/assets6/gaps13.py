# -*- coding: utf-8 -*-
"""C-4H 段 6: 高さの方向の空き（ある高さの帯で網が 1 つも無い = 上の塊が浮いている）を、頂点の標本でなく三角形の高さの区間で確かめる（読むだけ）。
   三角形 1 枚 = その最低〜最高の高さを覆う。どの三角形にも覆われない高さの区間 = 本当の空き。"""
import os, sys
import numpy as np
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools", "c2n", "kit"))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import cc_face_fit as FF  # noqa: E402
import cc_kit_intake as KI  # noqa: E402
OLD = sys.argv[1]
ITEMS = [("isle", "CC_RELIC_PLINTH_01"), ("bridge", "CC_TB_BAR_01"), ("bridge", "CC_TB_RIB_01"), ("bridge", "CC_TB_BUFFER_01"), ("bridge", "CC_TB_HATCH_COLLAR_01"),
         ("bridge", "CC_TB_PIVOT_01"), ("bridge", "CC_TB_CABLE_EYE_01"), ("bridge", "CC_TB_SADDLE_01"), ("bridge", "CC_TB_HEAD_CORBEL_01"),
         ("halo", "CC_PIER_BASE_01"), ("halo", "CC_PIER_SHAFT_01"), ("halo", "CC_PIER_SHAFT_02"), ("halo", "CC_PIER_CAPITAL_01")]
for g, k in ITEMS:
    tris, ext = FF.load_local(os.path.join(KI.RAW_ROOT, g, k + ".glb"))
    T = np.asarray(tris)
    z0, z1 = T[:, :, 2].min(1), T[:, :, 2].max(1)
    order = np.argsort(z0)
    gaps, reach = [], z0[order[0]]
    for i in order:
        if z0[i] > reach + 1e-6:
            gaps.append((float(reach), float(z0[i])))
        reach = max(reach, z1[i])
    H = ext[2]
    print("%-24s 高 %.4f ｜ 空き（三角形が 1 枚も無い高さの区間）%s" % (k, H, "無し" if not gaps else " ・ ".join("%.4f〜%.4f（高さの %.1f〜%.1f%%・幅 %.2f%%）" % (a, b, 100 * a / H, 100 * b / H, 100 * (b - a) / H) for a, b in gaps)))
