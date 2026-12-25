# -*- coding: utf-8 -*-
"""RI1 段 2c: vf_cap.py を、置き場 C:/xgear_tools/ri1s3/cap/ と、透明・ミラージュの場面で使う（使い方は vf_cap.py と同じ）。
  場面 C*: 1 回の透明の中で xgear.CCCloakShell を 1 → 0 → 1 → 0 → 1 と替えて撮る（1 = 直した後 / 0 = 直す前。止まった機体 = 同じ姿勢）
    CA = 自分の右クリックの透明（自分の画面）/ CF = 自分のミラージュ / AA = 味方の透明（味方の画面）/ AF = 味方のミラージュ
    EA = 敵の透明（敵の画面 = 描かない）/ EF = 敵のミラージュ（分身だけ見える）
"""
import importlib.util, os, sys
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vf_cap.py")
_s = importlib.util.spec_from_file_location("vf_cap", _p); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.ROOT = "C:/xgear_tools/ri1s3/cap/"
FXP1_DEFAULT = 7   # XGearCCCfg.cpp の GXGearCCFxP1 の既定
TG = [(0.75, 0), (1.15, 1), (1.55, 0), (1.95, 1)]            # 技を押してからの秒 → 口の値
CT = "0.60/1.00/1.40/1.80/2.20"                             # 撮る秒 = 後・前・後・前・後
def _sc(who, key, hold, foe, ally):
    c = [(0.0, "me"), (0.1, "xgear.CCVfxDo foe:" + foe), (0.1, "xgear.CCVfxDo ally:" + ally), (1.0, "xgear.CCVfxDo %s:%s:4:%g" % (who, key, hold))]
    c += [(1.0 + t, "xgear.CCCloakShell %d" % v) for t, v in TG] + [(1.0 + 2.6, "xgear.CCCloakShell 1")]
    return (4.8, c, [("X", 1.0, CT)])
for _k, _v in {"CA": ("skill", "alt", 2.6, "46:9", "-14:9"), "CF": ("skill", "f", 0.15, "46:9", "-14:9"),
               "AA": ("allyskill", "alt", 2.6, "46:9", "9:2"), "AF": ("allyskill", "f", 0.15, "46:9", "9:2"),
               "EA": ("foeskill", "alt", 2.6, "9:2", "-14:9"), "EF": ("foeskill", "f", 0.15, "9:2", "-14:9"),
               # 🔴 ck1: EA は味方（14 m 後ろ）が敵を撃って 0.3 秒で透明が解けた・EF は分身に倒された = 味方を 90 m 後ろへ・ミラージュの敵は 40 m 先へ
               "EB": ("foeskill", "alt", 2.6, "9:2", "-90:30"), "EG": ("foeskill", "f", 0.15, "40:6", "-90:30")}.items():
    d, c, cp = _sc(*_v); V.SC[_k] = (d, c, [(_k, 1.0, CT)])
# 🔴 網の監査 1 巡目の気づき 1・2 の陽性対照（ビルド s2c3 から）
#   NA / NC = 味方 / 自分の透明の間に、口 xgear.CCCloakRigNoMe（「手元の機体が届く前」を作る）を 0 → 1 → 0 → 1 → 0 と替える = 1 の枚では殻ごと描かれない（2 → 1 → 2 の道）
#   PC = 色の膜を切った組み合わせ（xgear.CCFxP1 3）の自分の透明: 口 xgear.CCCloakShell 1 → 0 → 1 → 0 → 1 = 1 の枚に塊が出ない（0 = 直す前の塊）。終わりに xgear.CCFxP1 を既定へ戻す
def _sc2(who, key, hold, foe, ally, cv, seq, pre=(), post=()):
    c = [(0.0, "me")] + [(0.02, q) for q in pre] + [(0.1, "xgear.CCVfxDo foe:" + foe), (0.1, "xgear.CCVfxDo ally:" + ally), (1.0, "xgear.CCVfxDo %s:%s:4:%g" % (who, key, hold))]
    c += [(1.0 + 0.35 + 0.4 * i, "%s %d" % (cv, v)) for i, v in enumerate(seq)] + [(1.0 + 2.6, "%s %d" % (cv, seq[0]))] + [(4.4, q) for q in post]
    return (4.8, c)
for _k, _v in {"NA": ("allyskill", "alt", 2.6, "46:9", "9:2", "xgear.CCCloakRigNoMe", (0, 1, 0, 1, 0)),
               "NC": ("skill", "alt", 2.6, "46:9", "-14:9", "xgear.CCCloakRigNoMe", (0, 1, 0, 1, 0)),
               "PC": ("skill", "alt", 2.6, "46:9", "-14:9", "xgear.CCCloakShell", (1, 0, 1, 0, 1), ("xgear.CCFxP1 3",), ("xgear.CCFxP1 %d" % FXP1_DEFAULT,))}.items():
    d, c = _sc2(*_v); V.SC[_k] = (d, c, [(_k, 1.0, CT)])
# 🔴 A3（雲の層を先に描く直し xgear.CCMistSort の前と後）: 雲海を背にする向きへ自機を回して、壁（M*）と敵の場（G*）を撮る。口は世界の始めに 1 回読む = 0 と 1 を別のランで（--extra）
for _k, _yaw in {"MA": 90, "MB": -90, "MC": 180}.items():
    V.SC[_k] = (6.0, [(0.0, "me"), (0.02, "xgear.CCVfxDo me:0:-104:%d" % _yaw), (0.1, "xgear.CCVfxDo foe:22:2"), (0.6, "xgear.CCVfxDo wall:10:6")], [(_k, 0.6, "2.40/4.00")])
    V.SC["G" + _k[1]] = (8.0, [(0.0, "me"), (0.02, "xgear.CCVfxDo me:0:-104:%d" % _yaw), (0.1, "xgear.CCVfxDo foe:14:0"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")], [("G" + _k[1], 1.0, "1.65/3.00/5.00")])
# 🔴 RI1 段 3 B（床の氷の膜を外す）: 出来上がった場の同じ瞬間の続きで、口 xgear.CCRiFilm を 1 → 0 → 1 → 0 → 1（1 = 前の見え = 膜あり / 0 = 既定 = 膜なし）
#   FA = 自分の場（足元）/ FB = 敵の場（17 m 先に縁の全体が入る）/ FC = 敵の場の中に止まった自機
for _k, _pre in {"FA": [(0.1, "xgear.CCVfxDo foe:46:9"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo skill:f:1:0.15")],
                 "FB": [(0.1, "xgear.CCVfxDo foe:17:0"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")],
                 "FC": [(0.1, "xgear.CCVfxDo foe:7:-4"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")]}.items():
    V.SC[_k] = (7.4, [(0.0, "me")] + _pre + [(1.0 + 2.8 + 0.5 * i, "xgear.CCRiFilm %d" % v) for i, v in enumerate((1, 0, 1, 0, 1))] + [(1.0 + 5.4, "xgear.CCRiFilm 0")],
                [(_k, 1.0, "3.10/3.60/4.10/4.60/5.10")])
if __name__ == "__main__":
    k = sys.argv[1] if len(sys.argv) > 1 else ""
    if k == "run": sys.exit(V.run())
    elif k == "sheet": V.sheet(sys.argv[2])
    elif k == "pick": V.pick()
    else: print(__doc__)
