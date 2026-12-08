# -*- coding: utf-8 -*-
# tune2 ビルド D: 置けない Q の合図（スキルの枠の揺れ）を画素で確かめる口。
#   xgear.CCHudDenyHold u（出荷の版には無い）= Q の枠の揺れを u（0〜1）の姿で止めて描く / xgear.CCShotPair 10 = 時間を止めた同じ瞬間に 無し・u 0.12・u 0.37・無し を撮る
import tp

n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.ins_after(s, "int32 HudDenyFx() { return GXGearCCHudDenyFx; }", [
    "#if !UE_BUILD_SHIPPING",
    "static float GXGearCCHudDenyHold = -1.f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudDenyHold(TEXT(\"xgear.CCHudDenyHold\"), GXGearCCHudDenyHold, TEXT(\"CC 確かめ（tune2）: Q の枠の「押せなかった」揺れを、この進み（0〜1）の姿で止めて描く（-1 = 切 = 既定）。画素の差を撮る用\"));",
    "float HudDenyHold() { return GXGearCCHudDenyHold; }",
    "#else",
    "float HudDenyHold() { return -1.f; }",
    "#endif",
])
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "int32 HudDenyFx();", ["float HudDenyHold();               // 確かめ（tune2）: 揺れを止めて描く進み（出荷の版では -1）"])
tp.save(n, s)

n = "XGearCCHUDLook.cpp"
s = tp.load(n)
s = tp.ins_after(s, "if (k < 3 && XGearCCCfg::HudDenyFx() != 0 && GetWorld()) { const float Ago = GetWorld()->GetTimeSeconds() - DenyFxAt[k]; if (Ago >= 0.f && Ago < 0.16f) { DenyU = Ago / 0.16f; } }", [
    "if (k == 0 && XGearCCCfg::HudDenyHold() >= 0.f) { DenyU = FMath::Clamp(XGearCCCfg::HudDenyHold(), 0.f, 0.999f); }   // 確かめ: 止めた姿（画素の差を撮る）",
])
tp.save(n, s)

n = "XGearCCGameMode.cpp"
s = tp.load(n)
s = tp.rep(s, "else if (ShotStep > 0 && (ShotMode == 7 || ShotMode == 8 || ShotMode == 9))", "else if (ShotStep > 0 && (ShotMode == 7 || ShotMode == 8 || ShotMode == 9 || ShotMode == 10))")
s = tp.ins_after(s, "if (ShotMode == 8 || ShotMode == 9) { for (int32 i = 0; i < 6; ++i) { Items.Add(TPair<FString, FString>(T8Pre[i], T8Kv[i])); } }", [
    "// 🔴 tune2: 口 10 = 置けない Q の合図（スキルの枠の揺れ）の画素の確かめ = 待ち 3・無し・進み 0.12・進み 0.37・無し（2 枚目）",
    "if (ShotMode == 10)",
    "{",
    "\tstatic const FShotItem T10[] = { { TEXT(\"dn_w0\"), TEXT(\"\") }, { TEXT(\"dn_w1\"), TEXT(\"\") }, { TEXT(\"dn_w2\"), TEXT(\"\") }, { TEXT(\"dn_a\"), TEXT(\"\") },",
    "\t\t{ TEXT(\"dn_b\"), TEXT(\"xgear.CCHudDenyHold=0.12\") }, { TEXT(\"dn_c\"), TEXT(\"xgear.CCHudDenyHold=0.37\") }, { TEXT(\"dn_a2\"), TEXT(\"\") } };",
    "\tfor (const FShotItem& It : T10) { Items.Add(TPair<FString, FString>(It.Pre, It.Kv)); }",
    "}",
])
tp.save(n, s)
tp.commit()
print("p_d OK")
