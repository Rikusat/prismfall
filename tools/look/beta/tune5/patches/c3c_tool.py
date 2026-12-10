# -*- coding: utf-8 -*-
# 網の監査 c1b 軽い 1: 道具の行 n10_color_in_rules の見る範囲を広げる（XGearCCBotNav.cpp・XGearCCTeamState.cpp と、名前 TeamColor( を足す）。UE のコードは触らない。
import io
import os

P = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "net", "xgear_net_audit.py"))
s = io.open(P, encoding="utf-8", newline="").read()
a = '"XGearCCBots.cpp", "XGearCCBotBrain.cpp", "XGearCCBotEye.cpp"],'
assert s.count(a) == 1, s.count(a)
s = s.replace(a, '"XGearCCBots.cpp", "XGearCCBotBrain.cpp", "XGearCCBotEye.cpp", "XGearCCBotNav.cpp", "XGearCCTeamState.cpp"],')
a = r'\bBlueTeamNow\(|\bTeamColorAbs\(")'
assert s.count(a) == 1, s.count(a)
s = s.replace(a, r'\bBlueTeamNow\(|\bTeamColorAbs\(|\bTeamColor\(")')
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("tool patched")
