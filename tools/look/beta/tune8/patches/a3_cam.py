# -*- coding: utf-8 -*-
# tune8 段 A-3（Ric 2026-12-12 00:34「xgear.CCOpFix 1 視点は全てのロールにデフォルト適用してください。(H で切り替え)」）:
#   ① カメラを上げた視点を全ロールの既定に = xgear.CCCamUpSet 1（既定）。2 = オペレーターとジャマーだけ（tune7 の CCOpFix 1 の組）/ 0 = 上げない（tune7 の既定）
#   ② H キー = 上げた視点 ↔ 前の視点（xgear.CCCamViewLow が入れ替わる・手元の人だけ）
#   ③ H に入っていた確認部屋の「落とし口の練習」は G へ（仮）= ゲートのリグのキーも G
#   ④ 測る口 xgear.CCCamUpAll（≥ 0 = 全ロールをこの m に）= 上げ幅を枚で決めるための物
#   + 監査 tune7 の軽い 6: 操作の試作はスタンドアロンの世界でだけ掛ける（人が途中で入る境目を無くす）
#   透かしの材（M_CC_HullHole）は使わない（口 CCOpFix 3・4 と CCHullHole は残すが既定は切のまま）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL
PRESET_ALL = sys.argv[1] if len(sys.argv) > 1 else "0.15f, 0.15f, 0.15f, 0.40f, 0.20f"   # A・D・S は枚で測ってから焼き直す

s = tp.load("XGearCCPawn.cpp")
a = "static float RoleCamUpFromCvar(int32 R)" + NL + "{"
b = ("// 🔴 tune8 段 A-3（Ric 2026-12-12 00:34）: カメラを上げた視点を全ロールの既定に。H キーで前の視点と入れ替える" + NL
     + "static int32 GXGearCCCamUpSet = 1;" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCCamUpSet(TEXT(\"xgear.CCCamUpSet\"), GXGearCCCamUpSet," + NL
     + T + "TEXT(\"CC Ric 2026-12-12: カメラを上げる組。1 = 既定 = 全ロール（A:D:S:O:J = 決めた組）/ 2 = オペレーター 0.40 m とジャマー 0.20 m だけ（tune7 の xgear.CCOpFix 1）/ 0 = 上げない（tune7 の既定）。細かい数 = xgear.CCRoleCamUp\"));" + NL
     + "static int32 GXGearCCCamViewLow = 0;" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCCamViewLow(TEXT(\"xgear.CCCamViewLow\"), GXGearCCCamViewLow," + NL
     + T + "TEXT(\"CC Ric 2026-12-12: 1 = 前の視点（カメラを上げない）/ 0 = 既定 = 上げた視点。試合中と確認部屋の H キーが入れ替える\"));" + NL
     + "static float GXGearCCCamUpAll = -1.f;" + NL
     + "static FAutoConsoleVariableRef CVarXGearCCCamUpAll(TEXT(\"xgear.CCCamUpAll\"), GXGearCCCamUpAll," + NL
     + T + "TEXT(\"CC tune8 測る口: ≥ 0 = 全ロールのカメラの注視点をこの m だけ上げる（組と xgear.CCRoleCamUp より先）/ −1 = 既定 = 使わない\"));" + NL
     + a)
s = tp.rep(s, a, b)
a = T + "if (Vals.Num() == 0 && (GXGearCCOpFix == 1 || GXGearCCOpFix == 4)) { static const float Preset[5] = { 0.f, 0.f, 0.f, 0.40f, 0.20f }; return (R >= 0 && R < 5) ? Preset[R] : 0.f; }   // まとめの口 = 決めた組"
assert s.count(a) == 1
b = (T + "if (GXGearCCCamViewLow != 0) { return 0.f; }                                                   // 🔴 tune8: H キー = 前の視点（上げない）" + NL
     + T + "if (GXGearCCCamUpAll >= 0.f) { return FMath::Clamp(GXGearCCCamUpAll, 0.f, 3.f); }               // 測る口" + NL
     + T + "if (Vals.Num() == 0)" + NL
     + T + "{" + NL
     + T * 2 + "static const float PresetAll[5] = { " + PRESET_ALL + " };   // 🔴 tune8: 全ロール（O・J = Ric が tune7 で見た値・A・D・S = 同じ決まりで枚から測った値）" + NL
     + T * 2 + "static const float PresetOJ[5] = { 0.f, 0.f, 0.f, 0.40f, 0.20f };          // tune7 の xgear.CCOpFix 1" + NL
     + T * 2 + "if (R < 0 || R >= 5) { return 0.f; }" + NL
     + T * 2 + "if (GXGearCCCamUpSet == 1) { return PresetAll[R]; }" + NL
     + T * 2 + "if (GXGearCCCamUpSet == 2 || GXGearCCOpFix == 1 || GXGearCCOpFix == 4) { return PresetOJ[R]; }" + NL
     + T * 2 + "return 0.f;" + NL
     + T + "}")
s = s.replace(a, b)

# H キー（手元の人の入力の口）
a = T + "const bool bBoostKey = PC->IsInputKeyDown(EKeys::SpaceBar);"
assert s.count(a) == 1
b = (T + "// 🔴 tune8 段 A-3: H = 視点の切り替え（上げた視点 ↔ 前の視点）。手元の見えだけ = 口 xgear.CCCamViewLow を入れ替える（カメラは下の Tick が値の違いを見て置き直す）" + NL
     + T + "{" + NL
     + T * 2 + "const bool bViewKey = PC->IsInputKeyDown(EKeys::H);" + NL
     + T * 2 + "if (bViewKey && !bViewKeyPrev)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "GXGearCCCamViewLow = (GXGearCCCamViewLow != 0) ? 0 : 1;" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-KEY] H → 視点 = %s（xgear.CCCamViewLow %d・この役の上げ幅 %.2f m）\"), GXGearCCCamViewLow != 0 ? TEXT(\"前（カメラを上げない）\") : TEXT(\"上げた視点（既定）\")," + NL
     + T * 3 + "       GXGearCCCamViewLow, RoleCamUpFromCvar(FMath::Clamp(RoleIdx, 0, RoleCount() - 1)));" + NL
     + T * 2 + "}" + NL
     + T * 2 + "bViewKeyPrev = bViewKey;" + NL
     + T + "}" + NL
     + a)
s = s.replace(a, b)

# 撮るリグのキーに h
s = tp.rep(s, 'TEXT("q"), TEXT("e"), TEXT("f") };', 'TEXT("q"), TEXT("e"), TEXT("f"), TEXT("h") };')
s = tp.rep(s, "EKeys::Q, EKeys::E, EKeys::F };" + NL + T * 3 + "TArray<FString> Want;", "EKeys::Q, EKeys::E, EKeys::F, EKeys::H };" + NL + T * 3 + "TArray<FString> Want;")

# 監査 tune7 軽い 6: スタンドアロンの世界でだけ
a = T * 2 + "if (GXGearCCProto == 0 || !P || !P->Move) { return false; }"
assert s.count(a) == 1
b = (a + NL
     + T * 2 + "// 🔴 tune8（監査 tune7 軽い 6）: スタンドアロンの世界でだけ掛ける = 人が途中で入れる世界（親・サーバー・クライアント）では最初から掛けない（入ったフレームの境目・その時に生きている分身の食い違いが無くなる）" + NL
     + T * 2 + "if (const UWorld* Ws = P->GetWorld()) { if (Ws->GetNetMode() != NM_Standalone) { return false; } }")
s = s.replace(a, b)
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCPawn.h")
s = tp.rep(s, T + "bool bShiftPrev = false;", T + "bool bShiftPrev = false;" + NL + T + "bool bViewKeyPrev = false;   // tune8: H キー（視点の切り替え）の前のフレームの押し")
tp.save("XGearCCPawn.h", s)

# 確認部屋の「落とし口の練習」= H → G（仮）
s = tp.load("XGearCCGameMode.cpp")
assert s.count("EKeys::H") == 4, s.count("EKeys::H")
s = s.replace("EKeys::H", "EKeys::G")
assert s.count("[CC-KEY] H ") == 3, s.count("[CC-KEY] H ")
s = s.replace("[CC-KEY] H ", "[CC-KEY] G（仮・tune8 = H は視点の切り替えへ）")
s = tp.rep(s, "// 🔴 C-4H 段 3: H = 落とし口の練習（橋を倒し、次の落とし口の手前の葉の車線へ置く・押すたびに次の口）",
           "// 🔴 C-4H 段 3: 落とし口の練習（橋を倒し、次の落とし口の手前の葉の車線へ置く・押すたびに次の口）。🔴 tune8（Ric 2026-12-12 00:34「H で視点を切り替え」）: キー = H → G（仮）")
s = tp.rep(s, 'TEXT("落とし口の練習（H）")', 'TEXT("落とし口の練習（G・仮）")')
tp.save("XGearCCGameMode.cpp", s)
tp.commit()
print("a3 ok")
