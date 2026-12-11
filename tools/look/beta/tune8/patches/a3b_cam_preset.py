# -*- coding: utf-8 -*-
# tune8 段 A-3: 全ロールの上げ幅を、枚で測った数から決めて焼く（道具 t8_cam_gap.py・ラン C:/xgear_tools/tune8/proto_cam_r0〜r4）。
#   決まり = 照準の絵の下の端から船体の上端までの空きを、ジャマーの承認の値（0.20 m = +58 画素・900p）にそろえる。オペレーターは Ric が見た 0.40 m のまま（+19 画素）。
#   測った空き（上げ幅 0 → 決めた値）: アサルト +38 → 0.15 m で約 +65 / ディフェンダー −4 → 0.35 m で約 +55 / サポート +3 → 0.30 m で +57 / オペレーター −65 → 0.40 m で +19 / ジャマー +24 → 0.20 m で +58
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, "static const float PresetAll[5] = { 0.15f, 0.15f, 0.15f, 0.40f, 0.20f };", "static const float PresetAll[5] = { 0.15f, 0.35f, 0.30f, 0.40f, 0.20f };")
s = tp.rep(s, "// 🔴 tune8: 全ロール（O・J = Ric が tune7 で見た値・A・D・S = 同じ決まりで枚から測った値）",
           "// 🔴 tune8: 全ロール（O・J = Ric が tune7 で見た値・A・D・S = 枚で測って、照準の下の端から船体の上端までの空きをジャマーの +58 画素〔900p〕にそろえた値 = t8_cam_gap.py）")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("a3b ok")
