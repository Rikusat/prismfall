# -*- coding: utf-8 -*-
# docs/100 §7.1 段 A: ゲートの走行を「今と同じ色」に固定する穴をふさぐ（網の監査 c1 軽い 3）。
#   前 = 自動のラン（-XGearNoSavedSettings が在り -XGearSettingsFile= が無い）だけ引かない → 設定のファイルを指定する試しのランは半々で赤になった
#   今 = 道具が起こしたラン（-XGearNoSavedSettings か -XGearSettingsFile= のどちらかが在る）は引かない = 自チーム青。Ric の起動と出荷の版はどちらも無い = 引く
#   製品のランダムの枝を道具のランで通す口 = 起動の引数 -XGearColorRoll（在れば道具のランでも引く）
#   引く式は 1 つの関数（XGearCCColorBit）= 口 3（今すぐ引き直す）と製品の枝が同じ行を通る
#   台帳の頻度の文を実装に合わせる（試合ごとに世界を読み直す = 世界の始めに 1 回）
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
m = tp.load("XGearCCGameMode.cpp")
a = "// bRoll = ランダムを引いてよい時（世界の始め・2 試合目からの試合の始め）。固定の口はいつでも当てる"
b = ("// 🔴 試合の種から引かない・FMath の乱数も使わない = 実時間の時計の下のビット（同じ種の試合と盤面の数を変えない）。引く式はここ 1 つ（製品の枝と口 3 が同じ行を通る）" + NL +
     "static int32 XGearCCColorBit() { const uint64 Cy = FPlatformTime::Cycles64(); return int32(((Cy >> 5) ^ (Cy >> 13) ^ (Cy >> 23) ^ (Cy >> 37)) & 1ull); }" + NL +
     "// 道具が起こしたラン（-XGearNoSavedSettings か -XGearSettingsFile= = tools/xgear_ready.py・tools/net/xgear_net_run.py）は引かない = 自チーム青（ゲートと枚の基準を今と同じ色に）。" + NL +
     "//   Ric の起動と出荷の版はどちらの引数も無い = 引く。道具のランで製品の枝を通す口 = -XGearColorRoll" + NL +
     "static bool XGearCCColorNoRoll()" + NL + "{" + NL +
     T + "FString P;" + NL +
     T + "const bool bTool = FParse::Param(FCommandLine::Get(), TEXT(\"XGearNoSavedSettings\")) || FParse::Value(FCommandLine::Get(), TEXT(\"XGearSettingsFile=\"), P);" + NL +
     T + "return bTool && !FParse::Param(FCommandLine::Get(), TEXT(\"XGearColorRoll\"));" + NL + "}" + NL + a)
m = tp.rep(m, a, b)
a = T + "else if (GXGearCCTeamColor == 3) { const uint64 Cy3 = FPlatformTime::Cycles64(); Want = int32(((Cy3 >> 5) ^ (Cy3 >> 13) ^ (Cy3 >> 23) ^ (Cy3 >> 37)) & 1ull); How = TEXT(\"確かめの口 3 = 今すぐランダムを引いた（半々）\"); }   // 網の監査 c1 N-13: ランダムの枝の証拠を取る口"
m = tp.rep(m, a, T + "else if (GXGearCCTeamColor == 3) { Want = XGearCCColorBit(); How = TEXT(\"口 3 = 今すぐランダムを引いた（半々）\"); }   // 網の監査 c1 N-13・確認部屋で引き直す口")
i = m.index(T * 2 + "if (XGearSettingsAutoRun()) { Want = OwnTeam; How = TEXT(\"自動のラン = 引かない = 自チーム青（前と同じ色）\"); }")
j = m.index(T + "if (Want < 0) { return; }", i)
m = m[:i] + (T * 2 + "if (XGearCCColorNoRoll()) { Want = OwnTeam; How = TEXT(\"道具のラン = 引かない = 自チーム青（前と同じ色）\"); }" + NL +
             T * 2 + "else { Want = XGearCCColorBit(); How = TEXT(\"ランダム（半々）\"); }" + NL + T + "}" + NL) + m[j:]
m = tp.rep(m, "自動のランは 0 でも自チーム青（前と同じ色）。3 = 確かめ（口を 3 にした時に今すぐランダムを引く）",
           "道具のラン（-XGearNoSavedSettings か -XGearSettingsFile=）は 0 でも自チーム青（前と同じ色・-XGearColorRoll で引く）。3 = 今すぐランダムを引き直す（口を 3 にした時）")
tp.save("XGearCCGameMode.cpp", m)
tp.commit()

REG = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "..", "data", "cc_net_registry.json"))
g = io.open(REG, encoding="utf-8", newline="").read()
a = '"rate": "変わったとき（世界の始めに 1 回・同じ世界の 2 試合目からは試合の始めに 1 回・口 xgear.CCTeamColor を替えた時）= 1 バイト",'
assert g.count(a) == 1
g = g.replace(a, '"rate": "変わったとき（世界の始めに 1 回 = 試合ごとに世界を読み直すので試合ごとに 1 回・口 xgear.CCTeamColor を替えた時）= 1 バイト",')
a = "自動のランは自チーム青に固定）"
assert g.count(a) == 1
g = g.replace(a, "道具が起こしたラン = 起動の引数 -XGearNoSavedSettings か -XGearSettingsFile= が在る時は自チーム青に固定）")
io.open(REG, "w", encoding="utf-8", newline="").write(g)
print("registry text ok")
