# -*- coding: utf-8 -*-
"""HUD4 の部品をリポジトリの置き場へ写す（展開した置き場 → assets/ui/core_conquest/<群>/）。在る置き場は上書きしない（止まる）。

  py -3 -X utf8 tools/look/beta/hud4/scripts/h4_place.py <展開した置き場>
"""
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
DST = os.path.join(ROOT, "assets", "ui", "core_conquest")
MAP = [("XGEAR_HUD4_parts_v2", "hud4"), ("XGEAR_HUD4_item_icons_v5", "hud4_items"), ("XGEAR_HUD4_role_logo_v1", "hud4_logo"),
       ("XGEAR_HUD4_store_v1", "hud4_store"), ("XGEAR_HUD4_respawn_v1", "hud4_respawn"), ("XGEAR_HUD4_meeting_v1", "hud4_meeting")]
# 🔴 RI1 段 5a（2026-12-26）: 束 XGEAR_HUD4_role_items_v2 は hud4_role_items/ へ手で写した（この道具は在る置き場が 1 つでも在ると止まる = 1 束だけの時は cp -r で新しい置き場へ）


def main():
    src_root = sys.argv[1]
    for z, grp in MAP:
        s = os.path.join(src_root, z, z)
        d = os.path.join(DST, grp)
        if not os.path.isdir(s):
            print("🔴 展開した置き場が無い: %s" % s)
            return 2
        if os.path.exists(d):
            print("🔴 置き場は在る（上書きしない）: %s" % d)
            return 3
    n_all = 0
    for z, grp in MAP:
        s = os.path.join(src_root, z, z)
        d = os.path.join(DST, grp)
        shutil.copytree(s, d)
        n = sum(len(f) for _, _, f in os.walk(d))
        mb = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(d) for f in fs) / 1048576.0
        big = [os.path.join(dp, f) for dp, _, fs in os.walk(d) for f in fs if os.path.getsize(os.path.join(dp, f)) > 5 * 1048576]
        print("%s → assets/ui/core_conquest/%s/ = %d 枚・%.2f MB%s" % (z, grp, n, mb, ("・🔴 5 MiB 超 " + " ".join(big)) if big else ""))
        n_all += n
    print("計 %d 枚" % n_all)
    return 0


if __name__ == "__main__":
    sys.exit(main())
