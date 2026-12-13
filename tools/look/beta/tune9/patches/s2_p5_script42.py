# -*- coding: utf-8 -*-
# tune9 段 2・網の監査 s2 の判断できない 1・2（N-13）を形 A で閉じる台本:
#   台本 42 = 落とし口の縁（型 1 の「縁で滑る」枝をクライアントの予測とサーバーの両方で通す）= 8 場面（SE#0・SE#1・NE#0・NE#1 × W / Space）
#     0〜3599 = ブレーキ（可動橋が倒れ切るのを待つ = 倒れる秒 20 秒）/ 場面 k = 3600 + 960 k: +0〜119 ブレーキ（置き直しの窓）/ +120〜839 W（k 偶数）か Space（k 奇数）・
#     +120+P0 から P1 刻みだけ舵 P2（落とし口の側 = 内向きに見て SE#0 左・SE#1 右・NE#0 左・NE#1 右）/ +840〜959 ブレーキ。P = xgear.CCScript42P（既定 300,60,1.0）
#   台本 43 = 巡回する分身（クライアントがジャマー）: 600 Q + 手を離す（牛歩）3 秒 → Ctrl 3 秒 → 待つ → 2040 Q + Space 3 秒 → S 3 秒
#   入力の式は XGearCCSimStat（口はあちら = 運動のファイルに口・時刻を足さない）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCSimStat.h")
s = tp.rep(s, "	bool SkillProbe();                   // xgear.CCSkillPro",
           "	void ScriptSeqInput(int32 Mode, int64 R, float& Thr, float& Steer, bool& bBoost, bool& bBrake, bool& bSkillQ);   // 🔴 tune9 段 2: 台本 42（落とし口の縁）・43（巡回する分身）の入力（刻みの番号だけで決まる）" + NL
           + "	bool SkillProbe();                   // xgear.CCSkillPro")
tp.save("XGearCCSimStat.h", s)

s = tp.load("XGearCCSimStat.cpp")
s = tp.rep(s, "bool XGearCCSimStat::SkillProbe() { return GXGearCCSkillProbe != 0; }",
           "bool XGearCCSimStat::SkillProbe() { return GXGearCCSkillProbe != 0; }" + NL
           + "// 🔴 tune9 段 2（網の監査 s2 の判断できない 1・2 = 形 A の証拠）: 台本 42 = 落とし口の縁・43 = 巡回する分身。刻みの番号だけで決まる（時刻・乱数を読まない）" + NL
           + "static FString GXGearCCScript42P = TEXT(\"300,60,1.0\");" + NL
           + "static FAutoConsoleVariableRef CVarXGearCCScript42P(TEXT(\"xgear.CCScript42P\"), GXGearCCScript42P, TEXT(\"CC tune9 段 2 の台本 42（落とし口の縁）: 真っ直ぐの刻み,舵の刻み,舵の強さ（既定 300,60,1.0）= 場面の頭から 120 + 1 つ目の刻みで、2 つ目の刻みの間だけ舵\"), ECVF_Cheat);" + NL
           + "void XGearCCSimStat::ScriptSeqInput(int32 Mode, int64 R, float& Thr, float& Steer, bool& bBoost, bool& bBrake, bool& bSkillQ)" + NL
           + "{" + NL
           + T + "Thr = 0.f; Steer = 0.f; bBoost = false; bBrake = true; bSkillQ = false;" + NL
           + T + "if (Mode == 42)" + NL
           + T + "{" + NL
           + T + T + "TArray<FString> Ps; GXGearCCScript42P.ParseIntoArray(Ps, TEXT(\",\"), true);" + NL
           + T + T + "const int64 P0 = Ps.IsValidIndex(0) ? FCString::Atoi64(*Ps[0]) : 300, P1 = Ps.IsValidIndex(1) ? FCString::Atoi64(*Ps[1]) : 60;" + NL
           + T + T + "const float P2 = Ps.IsValidIndex(2) ? FCString::Atof(*Ps[2]) : 1.f;" + NL
           + T + T + "static const float Sg[4] = { -1.f, 1.f, -1.f, 1.f };   // 落とし口 SE#0・SE#1・NE#0・NE#1 の側（内向きに見て 左 = −・右 = +）" + NL
           + T + T + "if (R < 3600 || R >= 3600 + 960 * 8) { return; }" + NL
           + T + T + "const int64 K = (R - 3600) / 960, O = (R - 3600) % 960;" + NL
           + T + T + "if (O < 120 || O >= 840) { return; }" + NL
           + T + T + "bBrake = false;" + NL
           + T + T + "if ((K % 2) == 1) { bBoost = true; } else { Thr = 1.f; }" + NL
           + T + T + "if (O >= 120 + P0 && O < 120 + P0 + P1) { Steer = P2 * Sg[FMath::Clamp(int32(K / 2), 0, 3)]; }" + NL
           + T + T + "return;" + NL
           + T + "}" + NL
           + T + "if (Mode == 43)" + NL
           + T + "{" + NL
           + T + T + "if ((R >= 600 && R < 630) || (R >= 2040 && R < 2070)) { bSkillQ = true; }   // 影分身（再使用 12 秒 = 2 回目は 1440 刻み後）" + NL
           + T + T + "if (R >= 600 && R < 960) { bBrake = false; }                         // 手を離す = 牛歩" + NL
           + T + T + "else if (R >= 2040 && R < 2400) { bBrake = false; bBoost = true; }  // Space" + NL
           + T + T + "else if (R >= 2400 && R < 2760) { bBrake = false; Thr = -1.f; }     // S" + NL
           + T + T + "return;   // ほか（960〜1319 = Ctrl を含む）= ブレーキ" + NL
           + T + "}" + NL
           + "}")
tp.save("XGearCCSimStat.cpp", s)

s = tp.load("XGearCCMovement.cpp")
s = tp.rep(s, "		return S;" + NL + "	}" + NL + "	return In;" + NL + "}",
           "		return S;" + NL + "	}" + NL
           + "	if (XGearCCSimStat::ScriptMode() == 42 || XGearCCSimStat::ScriptMode() == 43)" + NL
           + "	{" + NL
           + "		// 🔴 tune9 段 2（網の監査 s2 の判断できない 1・2）: 台本 42 = 落とし口の縁 / 43 = 巡回する分身。式は XGearCCSimStat（口はあちら）" + NL
           + "		FCCInput S;" + NL
           + "		XGearCCSimStat::ScriptSeqInput(XGearCCSimStat::ScriptMode(), RelStep, S.Throttle, S.Steer, S.bBoost, S.bBrake, S.bSkillQ);" + NL
           + "		return S;" + NL
           + "	}" + NL
           + "	return In;" + NL + "}")
import re  # noqa: E402
assert len(re.findall(r"\bG(XGear)?CC[A-Z]\w+", s)) == 75 and sum(1 for _l in s.split(NL) if re.search(r"\bG(XGear)?CC[A-Z]\w+", _l)) == 63, "Movement の G*CC* の数（75 個・63 行 = 前のまま）"
tp.save("XGearCCMovement.cpp", s)

tp.commit()
