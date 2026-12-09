# -*- coding: utf-8 -*-
# 確かめの台本の直し（右クリック）: ① オペレーター = 飛ぶ前に撮るリグの壁（前 3 m・15 秒）= 真下が降りてよい床でなくなる → EN が切れて猶予（5 秒）に入る → 右クリックで着地の点を指す
#   （前の撮影の場面 g31 と同じ手順 = tools/look/beta/vfx_s1/run_s1.py）/ ② 相手の右クリックの透明の前に自機を置き直す（F の確かめで鳴った時と同じ手順）。1 回だけ当てる台本
import io

p = "tools/audio/xgear_role_script.py"
s = io.open(p, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)


rep('                L += ["%.1f xgear.CCVfxDo key:alt:0.2" % (t + 24.8)]   # 飛んで EN が切れた（約 8.3 秒）後の猶予の間に右クリック = 着地の点を指す → 自動で降りて着地',
    '                L.insert(len(L) - 1, "%.1f xgear.CCVfxDo wall:3:15" % (t + 15.9))   # 飛ぶ前に前 3 m へ壁 = 真下が降りてよい床でない → EN が切れると猶予（5 秒）\n'
    '                L += ["%.1f xgear.CCVfxDo key:alt:0.2" % (t + 24.8)]   # 飛んで EN が切れた（約 8.3 秒）後の猶予の間に右クリック = 着地の点を指す → 自動で降りて着地')
rep('                  "%.1f xgear.CCVfxDo foe:5:0" % (t + 8.8), "%.1f xgear.CCVfxDo foeskill:alt:4:3.0" % (t + 9.0),',
    '                  "%.1f xgear.CCVfxDo %s" % (t + 8.7, ME), "%.1f xgear.CCVfxDo foe:5:0" % (t + 8.8), "%.1f xgear.CCVfxDo foeskill:alt:4:3.0" % (t + 9.0),')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
