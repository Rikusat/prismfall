# -*- coding: utf-8 -*-
# 台本を書く道具に「見通しの区間」（--gate）を足す = 網の監査 g の N-13 の陰性対照（分身を割った知らせは、壁の向こうの分身を割っても数えない）。1 回だけ当てる台本
import io

p = "tools/audio/xgear_role_script.py"
s = io.open(p, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


rep('    ap.add_argument("--foe", action="store_true")',
    '    ap.add_argument("--foe", action="store_true")\n'
    '    ap.add_argument("--gate", action="store_true")   # 見通しの区間（口 1・16 秒）: 前の分身を割る → 壁の向こうの分身を割る → 前の分身を割る')
rep('    L.append("%.1f xgear.CCRoleSfx 1" % t)',
    '    if a.gate:\n'
    '        # 🔴 網の監査 g の N-13 の陰性対照: 撮るリグの popdecoy = 一番近い敵の分身を自機の名義で割る（規則の道 = PopDecoy の見通しの門）\n'
    '        L += ["%.1f xgear.CCRoleSfx 1" % t, "%.1f xgear.CCVfxDo %s" % (t + 0.2, ME), "%.1f xgear.CCVfxDo foe:10:0" % (t + 0.3),\n'
    '              "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 0.5),\n'
    '              "%.1f xgear.CCVfxDo popdecoy" % (t + 1.5), "%.1f xgear.CCVfxDo popdecoy" % (t + 1.7),   # 見通しの内 = 数える（2 つ目は間隔の内）\n'
    '              "%.1f xgear.CCVfxDo %s" % (t + 3.0, ME), "%.1f xgear.CCVfxDo skill:q:1:0.2" % (t + 3.1),   # 自機の前へ壁（ディフェンダーの Q・最大 22 m）\n'
    '              "%.1f xgear.CCVfxDo foe:30:0" % (t + 5.5), "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 5.7),   # 壁の向こう 30 m に分身\n'
    '              "%.1f xgear.CCVfxDo popdecoy" % (t + 6.7),   # 見通しが無い = 見送る（音も鳴らない）\n'
    '              "%.1f xgear.CCVfxDo %s" % (t + 10.0, ME), "%.1f xgear.CCVfxDo foe:10:0" % (t + 10.1), "%.1f xgear.CCVfxDo foeskill:q:4:0.2" % (t + 10.3),\n'
    '              "%.1f xgear.CCVfxDo popdecoy" % (t + 11.3), "%.1f xgear.CCVfxDo popdecoy" % (t + 11.5)]   # 壁が消えた後・見通しの内 = 数える\n'
    '        t += 16.0\n'
    '    L.append("%.1f xgear.CCRoleSfx 1" % t)')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
