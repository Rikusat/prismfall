# -*- coding: utf-8 -*-
# 見通しの区間の間隔を直す: 相手の分身（Q）の再使用 12 秒が明けないうちに次の分身を頼んでいた（撮るリグの foeskill は再使用を戻さない = 2 回目と 3 回目の分身が出なかった）。1 回だけ当てる台本
import io

p = "tools/audio/xgear_role_script.py"
s = io.open(p, encoding="utf-8", newline="").read()
a_start = s.index("    if a.gate:")
a_end = s.index("        t += 16.0\n") + len("        t += 16.0\n")
new = (
    "    if a.gate:\n"
    "        # 🔴 網の監査 g の N-13 の陰性対照: 撮るリグの popdecoy = 一番近い敵の分身を自機の名義で割る（規則の道 = PopDecoy の見通しの門）。\n"
    "        #    相手の分身の再使用 = 12 秒（撮るリグの foeskill は再使用を戻さない）= 分身を頼む間を 12.5 秒より空ける\n"
    "        L += [\"%.1f xgear.CCRoleSfx 1\" % t, \"%.1f xgear.CCVfxDo %s\" % (t + 0.2, ME), \"%.1f xgear.CCVfxDo foe:10:0\" % (t + 0.3),\n"
    "              \"%.1f xgear.CCVfxDo foeskill:q:4:0.2\" % (t + 0.5),\n"
    "              \"%.1f xgear.CCVfxDo popdecoy\" % (t + 1.5), \"%.1f xgear.CCVfxDo popdecoy\" % (t + 1.7),   # 見通しの内 = 数える（2 つ目は間隔の内）\n"
    "              \"%.1f xgear.CCVfxDo %s\" % (t + 13.0, ME), \"%.1f xgear.CCVfxDo skill:q:1:0.2\" % (t + 13.1),   # 自機の前へ壁（ディフェンダーの Q・最大 22 m）\n"
    "              \"%.1f xgear.CCVfxDo foe:30:0\" % (t + 15.5), \"%.1f xgear.CCVfxDo foeskill:q:4:0.2\" % (t + 15.7),   # 壁の向こう 30 m に分身（前の分身から 15.2 秒）\n"
    "              \"%.1f xgear.CCVfxDo popdecoy\" % (t + 16.7),   # 見通しが無い = 見送る（音も鳴らない）\n"
    "              \"%.1f xgear.CCVfxDo %s\" % (t + 28.3, ME), \"%.1f xgear.CCVfxDo foe:10:0\" % (t + 28.4), \"%.1f xgear.CCVfxDo foeskill:q:4:0.2\" % (t + 28.6),\n"
    "              \"%.1f xgear.CCVfxDo popdecoy\" % (t + 29.6), \"%.1f xgear.CCVfxDo popdecoy\" % (t + 29.8)]   # 壁が消えた後・見通しの内 = 数える\n"
    "        t += 32.0\n"
)
s = s[:a_start] + new + s[a_end:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
