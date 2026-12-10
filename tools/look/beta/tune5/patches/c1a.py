# -*- coding: utf-8 -*-
# Ric 2026-12-10 22:15（docs/100 §7.1）段 A: 色の決まりの改め = 実際のチームの色（どの人の画面でも、青チームの物は青・赤チームの物は赤）。
#   作り:
#     ① サーバーが「どちらのチームが青か」を決めて GameState の BlueTeam（複製・uint8・普通の UPROPERTY = UE の型を足さない）に置く。
#        決め方の口 xgear.CCTeamColor: 0 = ランダム（既定・試合の始めに 1 回・半々）/ 1 = 自チーム青に固定 / 2 = 自チーム赤に固定（自チーム = サーバーの PlayerTeam = 今は必ずチーム A）。
#        🔴 乱数は試合の種から引かない = 実時間の時計の下のビット（FPlatformTime::Cycles64）。FMath の乱数も試合の乱数の流れも使わない。
#        🔴 自動のラン（-XGearNoSavedSettings = CC のゲート・撮影・同じ種）= ランダムを引かず「自チーム青」= 前と同じ色（口 1・2 を明示した時だけ替わる）。
#     ② 手元は GameState の値を毎フレーム写し（XGearCCCfg::SyncBlueTeam）、中心の関数 XGearCCCfg::TeamColor が「青のチームの番号と比べる」。
#        相対色の作りは口で残す: xgear.CCTeamColorAbs 1（既定 = 実際の色）/ 0 = 相対色（前の作り = 自分のチーム = 青・相手 = 赤）。
#     ③ 焼き込みの青と赤（中心を替えても付いてこない 3 類 = hud/COLOR_inventory.md §0-5）:
#        盤面の State と ST_BLUE / ST_RED（自分の側 → 青のチームと比べる）・焼いた線 GLOW_A / B と床 BASE_A / B（青のチーム = B の時は材を入れ替えて当てる）・
#        HUD の部品の絵（照準・印・棒 = 青のチームなら青の絵）・得点の帯 U81（自チームが赤の時は左右を鏡に描く = 左 = 自チーム = 赤）。
#     ④ 塗り直し: 青のチームの番号が変わったら、全機の色・盤面の点光（RefreshLooks）・盤面の材（TickBoardV2 の鍵）・効果の材の表（MPC）を書き直す。
#   規則（ダメージ・得点・出撃の側・チームの番号）は変えない = 見えだけ。網に足す値 = BlueTeam の 1 バイト。
import io
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

# ---------------- Cfg ----------------
h = tp.load("XGearCCCfg.h")
h = tp.ins_after(h, "FLinearColor TeamColor(int32 Team, int32 LocalTeam);", [
    "// 🔴 docs/100 §7.1（Ric 2026-12-10）: 実際のチームの色。青のチームの番号はサーバーが決めて GameState::BlueTeam で配る。手元は毎フレーム写す",
    "bool TeamColorAbs();                                // xgear.CCTeamColorAbs（1 既定 = 実際の色 / 0 = 相対色 = 前の作り）",
    "bool TeamIsBlue(int32 Team, int32 LocalTeam);       // このチームを青で描くか（実際の色 = 青のチームか / 相対色 = 自分のチームか）",
    "int32 ColorTeam(const UWorld* W);                   // 青で描くチームの番号（実際の色 = サーバーの決めた青のチーム / 相対色 = 手元の自機のチーム）",
    "void SyncBlueTeam(const UWorld* W);                 // GameState の BlueTeam を手元の写しへ（描く側が毎フレーム呼ぶ）",
    "int32 BlueTeamNow();                                // 手元の写し（0 = チーム A が青 / 1 = チーム B が青）",
    "bool BoardSwapAB();                                 // 焼いた A = 青・B = 赤の盤面の材を入れ替えて当てるか（実際の色で、青のチーム = B）",
])
tp.save("XGearCCCfg.h", h)

c = tp.load("XGearCCCfg.cpp")
a = ("FLinearColor TeamColor(int32 Team, int32 LocalTeam)" + NL + "{" + NL +
     T + "// 相対色: 自分のチーム = 青の候補 / 相手 = 赤（REPORT_C1 §3.7・Ric 裁定 5）" + NL +
     T + "return (Team == LocalTeam) ? BlueCands[BlueCandIdx()].C : Red;" + NL + "}")
b = ("// 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 実際のチームの色 = 青のチーム（サーバーが決めて配る）は青の候補・もう一方は赤。どの人の画面でも同じ。" + NL +
     "//    口 0 = 相対色（前の作り = 自分のチーム = 青の候補 / 相手 = 赤・REPORT_C1 §3.7・Ric 裁定 5）= 内容は消さずに残す" + NL +
     "bool TeamColorAbs() { return GXGearCCTeamColorAbs != 0; }" + NL +
     "int32 BlueTeamNow() { return GXGearCCBlueTeamNow; }" + NL +
     "bool TeamIsBlue(int32 Team, int32 LocalTeam) { return Team == ((GXGearCCTeamColorAbs != 0) ? GXGearCCBlueTeamNow : LocalTeam); }" + NL +
     "bool BoardSwapAB() { return GXGearCCTeamColorAbs != 0 && GXGearCCBlueTeamNow == 1; }" + NL +
     "void SyncBlueTeam(const UWorld* W)" + NL + "{" + NL +
     T + "if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W)) { GXGearCCBlueTeamNow = (GS->BlueTeam != 0) ? 1 : 0; }" + NL + "}" + NL +
     "int32 ColorTeam(const UWorld* W)" + NL + "{" + NL +
     T + "SyncBlueTeam(W);" + NL +
     T + "return (GXGearCCTeamColorAbs != 0) ? GXGearCCBlueTeamNow : LocalTeam(W);" + NL + "}" + NL +
     "FLinearColor TeamColor(int32 Team, int32 LocalTeam)" + NL + "{" + NL +
     T + "return TeamIsBlue(Team, LocalTeam) ? BlueCands[BlueCandIdx()].C : Red;" + NL + "}")
c = tp.rep(c, a, b)
c = tp.ins_before(c, "float GXGearCCFreeLookTau = -1.f;", [
    "// 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 色の決まり。1 = 実際のチームの色（既定・青のチームはサーバーが決める）/ 0 = 相対色（前の作り）",
    "static int32 GXGearCCTeamColorAbs = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCTeamColorAbs(TEXT(\"xgear.CCTeamColorAbs\"), GXGearCCTeamColorAbs,",
    T + "TEXT(\"CC docs/100 §7.1: 1 = 実際のチームの色（既定・どの人の画面でも 青チームの物は青・赤チームの物は赤）/ 0 = 相対色（前の作り = 自分のチーム = 青・相手 = 赤）\"));",
    "static int32 GXGearCCBlueTeamNow = 0;   // 手元の写し（GameState::BlueTeam・0 = チーム A が青）",
])
tp.save("XGearCCCfg.cpp", c)

# ---------------- GameState ----------------
g = tp.load("XGearCCGameState.h")
g = tp.ins_after(g, "UPROPERTY(Replicated) uint16 Rule5t = 0;", [
    "// 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: 青で描くチームの番号（0 = チーム A / 1 = チーム B）。サーバーが決めて全員に配る = 同じ試合の全員の画面で同じ色。見えだけ（規則は読まない）",
    "UPROPERTY(Replicated) uint8 BlueTeam = 0;",
])
tp.save("XGearCCGameState.h", g)
gc = tp.load("XGearCCGameState.cpp")
gc = tp.ins_after(gc, "DOREPLIFETIME(AXGearCCGameState, Rule5t);", [
    "DOREPLIFETIME(AXGearCCGameState, BlueTeam);   // 🔴 docs/100 §7.1: 青のチームの番号（見えだけ）",
])
tp.save("XGearCCGameState.cpp", gc)

# ---------------- GameMode（サーバーが決める）----------------
m = tp.load("XGearCCGameMode.cpp")
m = tp.ins_before(m, "FLinearColor AXGearCCGameMode::TeamColor(int32 Team) const", [
    "// ════ 🔴 docs/100 §7.1（Ric 2026-12-10 22:15）: どちらのチームが青かを決める（サーバーだけ・見えだけ・試合の中身は変えない）════",
    "static int32 GXGearCCTeamColor = 0;",
    "static FAutoConsoleVariableRef CVarXGearCCTeamColor(TEXT(\"xgear.CCTeamColor\"), GXGearCCTeamColor,",
    T + "TEXT(\"CC docs/100 §7.1: チームの色の決め方。0 = ランダム（既定・試合の始めに 1 回・半々）/ 1 = 自チーム青に固定 / 2 = 自チーム赤に固定（自チーム = サーバーの自機のチーム）。自動のランは 0 でも自チーム青（前と同じ色）\"));",
    "static TWeakObjectPtr<UWorld> GXGearCCColorWorld;",
    "static int32 GXGearCCColorMatches = 0, GXGearCCColorLastMode = -99;",
    "// bRoll = ランダムを引いてよい時（世界の始め・2 試合目からの試合の始め）。固定の口はいつでも当てる",
    "static void XGearCCDecideBlue(UWorld* W, int32 OwnTeam, bool bRoll, const TCHAR* Why)",
    "{",
    T + "AXGearCCGameState* GS = AXGearCCGameState::Get(W);",
    T + "if (!W || !GS || W->GetNetMode() == NM_Client) { return; }",
    T + "int32 Want = -1;",
    T + "const TCHAR* How = TEXT(\"\");",
    T + "if (GXGearCCTeamColor == 1) { Want = OwnTeam; How = TEXT(\"自チーム青に固定\"); }",
    T + "else if (GXGearCCTeamColor == 2) { Want = 1 - OwnTeam; How = TEXT(\"自チーム赤に固定\"); }",
    T + "else if (bRoll)",
    T + "{",
    T + T + "if (XGearSettingsAutoRun()) { Want = OwnTeam; How = TEXT(\"自動のラン = 引かない = 自チーム青（前と同じ色）\"); }",
    T + T + "else",
    T + T + "{",
    T + T + T + "// 🔴 試合の種から引かない・FMath の乱数も使わない = 実時間の時計の下のビット（同じ種の試合と盤面の数を変えない）",
    T + T + T + "const uint64 Cy = FPlatformTime::Cycles64();",
    T + T + T + "Want = int32(((Cy >> 5) ^ (Cy >> 13) ^ (Cy >> 23) ^ (Cy >> 37)) & 1ull);",
    T + T + T + "How = TEXT(\"ランダム（半々）\");",
    T + T + "}",
    T + "}",
    T + "if (Want < 0) { return; }",
    T + "const bool bChg = int32(GS->BlueTeam) != Want;",
    T + "GS->BlueTeam = uint8(Want);",
    T + "XGearCCCfg::SyncBlueTeam(W);",
    T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] チームの色: 青 = チーム %s・赤 = チーム %s（%s・口 xgear.CCTeamColor %d・%s・自チーム = %s%s）\"),",
    T + T + "Want == 0 ? TEXT(\"A\") : TEXT(\"B\"), Want == 0 ? TEXT(\"B\") : TEXT(\"A\"), How, GXGearCCTeamColor, Why, OwnTeam == 0 ? TEXT(\"A\") : TEXT(\"B\"), bChg ? TEXT(\"・替わった\") : TEXT(\"\"));",
    "}",
])
# 世界の始め
m = tp.ins_after(m, T + "Brd().EnsureLayout();", [
    "// 🔴 docs/100 §7.1: 世界の始めに 1 回決める（1 試合目はこの色・2 試合目からは試合の始めに引き直す）",
    "GXGearCCColorWorld = GetWorld(); GXGearCCColorMatches = 0; GXGearCCColorLastMode = GXGearCCTeamColor;",
    "XGearCCDecideBlue(GetWorld(), PlayerTeam, true, TEXT(\"世界の始め\"));",
], nth=0)
# 試合の始め
m = tp.rep(m, "if (!Rules) { Rules = NewObject<UXGearCCRules>(this); Rules->Begin(); }",
           "if (!Rules)" + NL + T * 2 + "{" + NL +
           T * 3 + "// 🔴 docs/100 §7.1: 試合の始め（同じ世界の 2 試合目からは引き直す = 毎試合ランダム。1 試合目は世界の始めに決めた色のまま = 画面の途中で色が替わらない）" + NL +
           T * 3 + "if (GXGearCCColorWorld.Get() == GetWorld() && GXGearCCColorMatches++ > 0) { XGearCCDecideBlue(GetWorld(), PlayerTeam, true, TEXT(\"試合の始め\")); }" + NL +
           T * 3 + "Rules = NewObject<UXGearCCRules>(this); Rules->Begin();" + NL +
           T * 2 + "}")
# 口が替わった時（固定の口はいつでも当てる = 確認部屋で両方の色を見る）
m = tp.ins_after(m, T + "XGEAR_GT_SCOPE(\"CCGameMode.Tick\");", [
    "if (GXGearCCColorLastMode != GXGearCCTeamColor) { GXGearCCColorLastMode = GXGearCCTeamColor; XGearCCDecideBlue(GetWorld(), PlayerTeam, false, TEXT(\"口が替わった\")); }   // 🔴 docs/100 §7.1",
])
tp.save("XGearCCGameMode.cpp", m)

# ---------------- BoardView（盤面）----------------
v = tp.load("XGearCCBoardView.cpp")
a = (T + "// ---- CFG が変わったら配る ----" + NL +
     T + "if (LastBlue != BlueCandIdx() || LastCoreOwner != GXGearCCCoreOwner")
b = (T + "// 🔴 docs/100 §7.1: 青のチームの番号（サーバーが配る）を写す。変わったら 全機の色・拠点とコアの点光・効果の材の表を塗り直す" + NL +
     T + "static int32 LastColorKey = -99;" + NL +
     T + "const int32 ColorKey = XGearCCCfg::ColorTeam(GetWorld()) + (XGearCCCfg::TeamColorAbs() ? 10 : 0);" + NL +
     T + "const bool bColorChg = (ColorKey != LastColorKey);" + NL +
     T + "if (bColorChg)" + NL + T + "{" + NL +
     T * 2 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] チームの色を塗り直す: 青で描くチーム = %s（%s・前の鍵 %d → %d）\"), XGearCCCfg::ColorTeam(GetWorld()) == 0 ? TEXT(\"A\") : TEXT(\"B\"), XGearCCCfg::TeamColorAbs() ? TEXT(\"実際の色\") : TEXT(\"相対色\"), LastColorKey, ColorKey);" + NL +
     T * 2 + "LastColorKey = ColorKey;" + NL +
     T * 2 + "XGearCCVfx::ForceTeamColors();" + NL + T + "}" + NL +
     T + "// ---- CFG が変わったら配る ----" + NL +
     T + "if (bColorChg || LastBlue != BlueCandIdx() || LastCoreOwner != GXGearCCCoreOwner")
v = tp.rep(v, a, b)
v = tp.rep(v, "return (GS->CoreOwner == XGearCCCfg::LocalTeam(GetWorld())) ? 1 : 2;", "return (GS->CoreOwner == XGearCCCfg::ColorTeam(GetWorld())) ? 1 : 2;   // 🔴 docs/100 §7.1: State 1 = 焼いた青 = 青で描くチーム")
v = tp.rep(v, T + "const int32 Local = XGearCCCfg::LocalTeam(GetWorld());", T + "const int32 Local = XGearCCCfg::ColorTeam(GetWorld());   // 🔴 docs/100 §7.1: 青で描くチーム（State 1 = 焼いた青）", cnt=3)
a = "XGearCCCfg::LocalTeam(W), (GS->CoreCapTeam != GS->CoreOwner) ? int32(GS->CoreCapTeam) : -1, GlowTbFrom[0] + 1"
v = tp.rep(v, a, a.replace("XGearCCCfg::LocalTeam(W)", "XGearCCCfg::ColorTeam(W) + (XGearCCCfg::TeamColorAbs() ? 10 : 0)"))
# 鍵（丸ごと配り直す側）に、焼いた線と床の入れ替え
v = tp.rep(v, "const FString Key = FString::Printf(TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d|W%d|H%d|M%d\"), BoardV2Eff(),",
           "const bool bSwapAB = XGearCCCfg::BoardSwapAB();   // 🔴 docs/100 §7.1: 青のチーム = B の試合 = 焼いた A = 青・B = 赤の線と床を入れ替えて当てる" + NL +
           T + "const FString Key = FString::Printf(TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d|W%d|H%d|M%d\"), BoardV2Eff() + (bSwapAB ? 1000000 : 0),")
tp.save("XGearCCBoardView.cpp", v)

print("part 1 staged")
tp.commit()
