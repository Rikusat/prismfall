# -*- coding: utf-8 -*-
"""RI1 段 5b B（スローフィールドの軽い床）: vf_cap.py を、置き場 D:/xgear_tools/ri1s5b/cap/ で使う（使い方は vf_cap.py と同じ）。
  出来上がった場の同じ瞬間の続きで、口 xgear.CCRiLite を 0 → 1 → 2 → 3 → 0 と替えて撮る（0 = 今の形 / 1 = いちばん近い場のほかは小さいかけら無し /
  2 = いちばん近い場のほかは小さいかけら・冷気・粉 無し / 3 = 全部の場で小さいかけら無し）。自分 = ディフェンダー（--extra "xgear.CCRole 1, xgear.CCRi 63"）
    LA = 足元の自分の場 + 前 24 m の敵の場（いちばん近い場 = 自分の場・離れた場 = 敵の場）
    LB = 前 17 m の敵の場 + 右前 34 m の味方の場（どちらも離れた場 = 近い方がいちばん近い場になる）
    LC = 足元の自分の場だけ（場が 1 つ = 口 1・2 では何も変わらないはず・口 3 だけ変わる = 対照）
"""
import importlib.util, os, sys
_p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vf_cap.py")
_s = importlib.util.spec_from_file_location("vf_cap", _p); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
V.ROOT = "D:/xgear_tools/ri1s5b/cap/"
SEQ = (0, 1, 2, 3, 0)
for _k, _pre in {"LA": [(0.1, "xgear.CCVfxDo foe:24:0"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo skill:f:1:0.15"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15")],
                 "LB": [(0.1, "xgear.CCVfxDo foe:17:0"), (0.1, "xgear.CCVfxDo ally:30:16"), (1.0, "xgear.CCVfxDo foeskill:f:1:0.15"), (1.0, "xgear.CCVfxDo allyskill:f:1:0.15")],
                 "LC": [(0.1, "xgear.CCVfxDo foe:46:9"), (0.1, "xgear.CCVfxDo ally:-14:9"), (1.0, "xgear.CCVfxDo skill:f:1:0.15")]}.items():
    V.SC[_k] = (7.4, [(0.0, "me")] + _pre + [(1.0 + 2.8 + 0.5 * i, "xgear.CCRiLite %d" % v) for i, v in enumerate(SEQ)] + [(1.0 + 5.4, "xgear.CCRiLite 0")],
                [(_k, 1.0, "3.10/3.60/4.10/4.60/5.10")])
if __name__ == "__main__":
    k = sys.argv[1] if len(sys.argv) > 1 else ""
    if k == "run": sys.exit(V.run())
    elif k == "sheet": V.sheet(sys.argv[2])
    elif k == "pick": V.pick()
    else: print(__doc__)
