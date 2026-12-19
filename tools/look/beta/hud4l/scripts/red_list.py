# -*- coding: utf-8 -*-
"""HUD4l 手順 4（併せて）: 赤へ色を替える場面（昼の hud_red・夜の kill_red）が、HUD4k の登録し直しで大きく変わった理由を名指すための撮りの命令を書く。
  撮る口 17 の項目は 4 コマおき（項目の頭で cvar を置き、3 コマ後に撮る）。色を替える項目を同じ値で続けると、
  「替えてから 3・7・11・… コマ後」の枚が 1 本のランで並ぶ（項目の間の戻し → 置き直しは同じコマの中 = 描かれる色は赤のまま）。
  HUD あり（r..）と HUD なし（h.. = xgear.CCHud=0）を交互 = HUD の側か世界の側かも同じランで分ける。ずらしの番号はそろえない（そろえると項目の間が 68 コマ空く）。
  使い方: py -3 -X utf8 red_list.py <day|night> <出すファイル> [足す命令（例 "r.AntiAliasingMethod 0"）]"""
import io
import sys

sys.path.insert(0, r"C:\Users\佐藤　陸\prismfall\prismfall\tools")
import xgear_cc_hudfreeze as hf  # noqa: E402

g, out = sys.argv[1], sys.argv[2]
extra = sys.argv[3] if len(sys.argv) > 3 else ""
hf.JITTER_OVERRIDE.append(None)          # そろえない（前の撮り方 = 項目は 4 コマおき）
line = hf.exec_line(g)
head, _lst = line.split(", xgear.CCShotList ", 1)
base = "hud_blue" if g == "day" else "kill"
items = ["%s_b0@" % base, "%s_b1@" % base]   # 青のまま 2 枚（替える前・同じ瞬間）
for k in range(18):
    if k % 2 == 0:
        items.append("r%02d@xgear.CCTeamColor=2" % k)                   # HUD あり: 替えてから 3 + 4k コマ後
    else:
        items.append("h%02d@xgear.CCTeamColor=2+xgear.CCHud=0" % k)     # HUD なし: 同じ数え方
line2 = "%s%s, xgear.CCShotList %s, xgear.CCShotPair 17" % (head, (", " + extra) if extra else "", "/".join(items))
io.open(out, "w", encoding="utf-8").write(line2 + "\n")
print(line2)
