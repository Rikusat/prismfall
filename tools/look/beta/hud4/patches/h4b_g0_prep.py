# -*- coding: utf-8 -*-
"""HUD4b 段 G0: 整える台本 xgear_ui_prep_h4.py に「動く HUD の CC の部品」の置き場を足す。
   assets/ui/core_conquest/hud4_motion_cc/{parts,masks,glints}/XGEAR_HUD4_<名>.png = すりガラスの板の部品（H4_<名>・段 A の部品と同じ作り）
   assets/ui/core_conquest/hud4_motion_cc/gen/XGEAR_HUD4_<名>.png = そのまま描く絵（H4MO_<名>）
   部品は scripts/h4_motion_parts.py が描く（見本 XGEAR_HUD4_motion_parts_v1 の形を 2 倍の大きさで描き直した）。"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ui/xgear_ui_prep_h4.py"
s = io.open(P, encoding="utf-8").read()


def rep(s, a, b, n=1):
    c = s.count(a)
    assert c == n, (c, a[:80])
    return s.replace(a, b)


s = rep(s, "    dl = os.path.join(base, \"hud4_logo\")\n",
        "    dm = os.path.join(base, \"hud4_motion_cc\")   # 🔴 HUD4b 段 G: 動く HUD の CC の部品（すりガラスの板 = H4_<名>）\n"
        "    if os.path.isdir(os.path.join(dm, \"parts\")):\n"
        "        for sub in (\"parts\", \"masks\", \"glints\"):\n"
        "            d = os.path.join(dm, sub)\n"
        "            for fn in sorted(os.listdir(d)):\n"
        "                if fn.startswith(\"XGEAR_HUD4_\") and fn.endswith(\".png\"):\n"
        "                    want.append((\"H4_\" + fn[len(\"XGEAR_HUD4_\"):-4], os.path.join(d, fn), \"part\"))\n"
        "    dl = os.path.join(base, \"hud4_logo\")\n")
s = rep(s, "(\"hud4_meeting_cc\", \"H4MC_\", (\"gen\",))):",
        "(\"hud4_meeting_cc\", \"H4MC_\", (\"gen\",)), (\"hud4_motion_cc\", \"H4MO_\", (\"gen\",))):")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("OK g0 prep")
