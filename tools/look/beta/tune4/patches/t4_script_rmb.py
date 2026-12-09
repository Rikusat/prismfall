# -*- coding: utf-8 -*-
# 確かめの台本を書く道具に、3 つ目の追記（右クリックの音・docs/78 §5z-27）の当て先を足す。1 回だけ当てる台本
import io

p = "tools/audio/xgear_role_script.py"
s = io.open(p, encoding="utf-8", newline="").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70])
    s = s.replace(a, b)


rep('          "ShotOperator", "Scan", "Drone", "Tracked", "WallPush", "Canopy", "AnchorField"]',
    '          "ShotOperator", "Scan", "Drone", "Tracked", "WallPush", "Canopy", "AnchorField",\n'
    '          "ScopeIn", "BarrierOn", "FlyUp", "FlyDown", "FlyLoop", "BeamRepair"]   # 🔴 3 つ目の追記（右クリック）')
rep("BLOCK = 22.0", "BLOCK = 30.0   # 🔴 3 つ目の追記: 右クリックの後の手順（オペレーターの着地の点・味方の回復・相手のバリア）のために 22 → 30 秒")
rep('                  "%.1f xgear.CCVfxDo skill:alt:%d:2.5" % (t + 16.0, r)]',
    '                  "%.1f xgear.CCVfxDo skill:alt:%d:%s" % (t + 16.0, r, "0.2" if r == 3 else "2.5")]\n'
    '            # 🔴 3 つ目の追記（右クリック）: 役ごとの後の手順\n'
    '            if r == 1:\n'
    '                L += ["%.1f xgear.CCVfxDo foefire:0:me:1.2" % (t + 16.5)]   # バリアを張った間に相手が撃つ = バリアが弾を止めた音（撃たれる側）\n'
    '            if r == 2:\n'
    '                L += ["%.1f xgear.CCVfxDo ally:8:3" % (t + 19.8), "%.1f xgear.CCVfxDo allyskill:alt:2:2.5" % (t + 20.0)]   # 味方のサポートが自機を回復 = 回復される側\n'
    '            if r == 3:\n'
    '                L += ["%.1f xgear.CCVfxDo key:alt:0.2" % (t + 24.8)]   # 飛んで EN が切れた（約 8.3 秒）後の猶予の間に右クリック = 着地の点を指す → 自動で降りて着地')
a = '                  "%.1f xgear.CCNetAutoFire 1" % (t + 18.4), "%.1f xgear.CCNetAutoFire 0" % (t + 21.4)]   # いちばん近い敵（= 分身もある）を撃つ = 分身を割った本人の音'
rep(a, '                  "%.1f xgear.CCNetAutoFire 1" % (t + 18.4), "%.1f xgear.CCNetAutoFire 0" % (t + 21.4),   # いちばん近い敵（= 分身もある）を撃つ = 分身を割った本人の音\n'
       '                  "%.1f xgear.CCVfxDo %s" % (t + 22.3, ME), "%.1f xgear.CCVfxDo foe:6:0" % (t + 22.5), "%.1f xgear.CCVfxDo foeskill:f:4:0.3" % (t + 22.7),   # 🔴 右クリックの追記: 敵のミラージュの透明（6 m）= F の透明の音（敵には小さく）\n'
       '                  "%.1f xgear.CCVfxDo %s" % (t + 26.0, ME), "%.1f xgear.CCVfxDo foe:9:0" % (t + 26.1), "%.1f xgear.CCVfxDo foeskill:alt:1:3.0" % (t + 26.2),   # 敵のバリア\n'
       '                  "%.1f xgear.CCFeelRigFire 1" % (t + 26.6), "%.1f xgear.CCFeelRigFire 0" % (t + 28.0)]   # 自機の弾が敵のバリアに止められる = バリアが弾を止めた音（撃つ側）')
rep('                  "%.1f xgear.CCVfxDo foeskill:alt:4:3.0" % (t + 9.0),   # 敵のジャマーの透明（8 m = 敵には小さめ）',
    '                  "%.1f xgear.CCVfxDo foe:5:0" % (t + 8.8), "%.1f xgear.CCVfxDo foeskill:alt:4:3.0" % (t + 9.0),   # 敵のジャマーの右クリックの透明（5 m = 右クリックの音は敵に 8 m まで・−18 dB）')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
