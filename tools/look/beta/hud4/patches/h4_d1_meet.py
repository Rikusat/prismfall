# -*- coding: utf-8 -*-
"""HUD4 段 D の差し込み 1（Ric 2026-12-14・docs/94 §2.18・hud4_meeting の README と layout.json）: 作戦会議（出撃前・ロール選択を含む）。
   新しいファイル XGearCCMeet.h / .cpp（手元の状態）+ HUD の DrawH4Meeting（h4_d1_meet_hud.cpp.txt）+ GameMode の TickMeet・リグ（h4_d1_meet_gm.cpp.txt）。
   流れ = 試合の用意 → 作戦会議（EStage::RoleSelect の段を置き換える・口 xgear.CCMeet 0 = 前のロール選択）→ 出撃。
   導線の台本（xgear.CCFlowRig 2 / 3 / 4）= 前は数字キーでロールを選んで即出撃 → 札のクリック + Space（準備完了 = 残り 5 秒）。
   見本の場面 xgear.CCHudMock 5 = 試合の上に会議の画面（見本の絵に近い線・ステッカー・ポインター）。出撃の後 250 ms は上の層で消える動き"""
import io
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

HERE = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/hud4/patches/"

H = "XGearCCCfg.h"
h = load(H)
h = rep(h, "\tint32 StoreHoldKind();",
        "\tint32 StoreHoldKind();\n"
        "\tint32 Meet();                       // 🔴 HUD4 段 D: xgear.CCMeet（1 = 既定 = 作戦会議 / 0 = 前のロール選択の画面）")
save(H, h)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCStoreHoldKind = 2;\n",
        "static int32 GXGearCCMeet = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCMeet(TEXT(\"xgear.CCMeet\"), GXGearCCMeet, TEXT(\"CC HUD4 段 D（docs/94 §2.18）: 1 = 既定 = 出撃前の作戦会議（ロール選択を含む・60 秒・全員の準備完了で 5 秒）/ 0 = 前のロール選択の画面（1〜5 で選んで即出撃）\"));\n"
        "static int32 GXGearCCStoreHoldKind = 2;\n")
c = rep(c, "int32 StoreHoldKind() { return GXGearCCStoreHoldKind == 3 ? 3 : 2; }\n",
        "int32 StoreHoldKind() { return GXGearCCStoreHoldKind == 3 ? 3 : 2; }\n"
        "int32 Meet() { return GXGearCCMeet; }\n")
save(C, c)

HH = "XGearCCHUD.h"
hh = load(HH)
hh = rep(hh, "\tvoid DrawH4Respawn(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n",
         "\tvoid DrawH4Respawn(class AXGearCCPawn* Me, const class AXGearCCGameState* G);\n"
         "\t// 🔴 HUD4 段 D（docs/94 §2.18）: 作戦会議の画面（FadeK > 0 = 出撃の後の消える動き）・見本の場面 5・上の層へ描く口\n"
         "\tvoid DrawH4Meeting(class AXGearCCPawn* Me, float FadeK);\n"
         "\tvoid DrawH4MeetingOverlay(class AXGearCCPawn* Me);\n"
         "\tvoid MeetMockFill(class AXGearCCPawn* Me, float NowR);\n"
         "\tfloat MeetLogT = -99.f, MeetMockT = -99.f;\n")
save(HH, hh)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "#include \"XGearCCFlow.h\"\n", "#include \"XGearCCFlow.h\"\n#include \"XGearCCMeet.h\"   // 🔴 HUD4 段 D: 作戦会議\n")
NEWF = io.open(HERE + "h4_d1_meet_hud.cpp.txt", encoding="utf-8").read().replace("\r\n", "\n")
OVER = ("void AXGearCCHUD::DrawH4MeetingOverlay(AXGearCCPawn* Me)\n"
        "{\n"
        "\t// 🔴 HUD4 段 D: 見本の場面 5（試合の上に会議）と出撃の後の 250 ms（消える動き）= 上の層へ描く\n"
        "\tif (!Me || !Canvas || !GL || !XGearCCCfg::Hud4Live()) { return; }\n"
        "\tconst bool bMock5 = XGearCCCfg::HudMock() == 5;\n"
        "\tconst float Fk = bMock5 ? 0.f : XGearCCMeet::FadeOutK(GetWorld()->GetRealTimeSeconds());\n"
        "\tif (!bMock5 && Fk <= 0.f) { return; }\n"
        "\tFXGearCCHudList* const PrevGL = GL;\n"
        "\tGL = &HudListTop;\n"
        "\tDrawH4Meeting(Me, Fk);\n"
        "\tGL = PrevGL;\n"
        "}\n\n")
s = rep(s, "void AXGearCCHUD::H4PostSync()\n", NEWF + OVER + "void AXGearCCHUD::H4PostSync()\n")
save(L, s)

U = "XGearCCHUD.cpp"
u = load(U)
u = rep(u, "#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n", "#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n#include \"XGearCCMeet.h\"   // 🔴 HUD4 段 D: 作戦会議\n")
u = rep(u, "\tconst EStage St = Stage();\n\tif (St == EStage::Off || !Canvas || !Me || !GEngine) { return; }\n",
        "\tconst EStage St = Stage();\n"
        "\tif (St != EStage::RoleSelect) { DrawH4MeetingOverlay(Me); }   // 🔴 HUD4 段 D: 見本の場面 5・出撃の後の消える動き\n"
        "\tif (St == EStage::Off || !Canvas || !Me || !GEngine) { return; }\n")
u = rep(u, "\tif (St == EStage::RoleSelect)\n\t{\n\t\tBox(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.72f));\n",
        "\tif (St == EStage::RoleSelect && XGearCCCfg::Meet() != 0 && bGlassUI && XGearCCCfg::Hud4Live())   // 🔴 HUD4 段 D: 作戦会議（前のロール選択を置き換える）\n"
        "\t{\n"
        "\t\tHudListTop.Reset();\n"
        "\t\tHudListStore.Reset();\n"
        "\t\tDrawH4Meeting(Me, 0.f);\n"
        "\t\treturn;\n"
        "\t}\n"
        "\tif (St == EStage::RoleSelect)\n\t{\n\t\tBox(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.72f));\n")
save(U, u)

GH = "XGearCCGameMode.h"
g = load(GH)
g = rep(g, "\tbool bFlowRigRoleDone = false, bFlowRigResultDone = false;",
        "\tbool bFlowRigRoleDone = false, bFlowRigResultDone = false;\n"
        "\tbool bFlowRigReadyDone = false;   // 🔴 HUD4 段 D: 導線の台本 = 作戦会議の札のクリックの後に Space（準備完了）")
g = rep(g, "\tvoid TickStoreRig(float Dt);",
        "\t// 🔴 HUD4 段 D（docs/94 §2.18）: 作戦会議（入力・時計・ロール・出撃）と実キーのリグ（xgear.CCMeetRig 1）\n"
        "\tvoid TickMeet(float Dt, int32 Click);\n"
        "\tvoid MeetTakeRole(int32 R, const TCHAR* Why);\n"
        "\tvoid MeetSyncMembers(float NowR);\n"
        "\tvoid TickMeetRig(float Dt);\n"
        "\tfloat MeetRigT = 0.f;\n"
        "\tint32 MeetRigStep = 0, MeetRigMoveI = -1;\n"
        "\tvoid TickStoreRig(float Dt);")
save(GH, g)

G = "XGearCCGameMode.cpp"
m = load(G)
m = rep(m, "#include \"XGearCCFlow.h\"   // 🔴 段 6: CORE CONQUEST の導線\n", "#include \"XGearCCFlow.h\"   // 🔴 段 6: CORE CONQUEST の導線\n#include \"XGearCCMeet.h\"   // 🔴 HUD4 段 D: 作戦会議\n")
m = rep(m, "\tcase EStage::RoleSelect:\n\t{\n",
        "\tcase EStage::RoleSelect:\n\t{\n"
        "\t\tif (XGearCCCfg::Meet() != 0)   // 🔴 HUD4 段 D: 作戦会議（前のロール選択を置き換える）\n"
        "\t\t{\n"
        "\t\t\tif (GXGearCCFlowRig != 0 && FlowT >= 1.f && (FlowShotMask & 1) == 0) { FlowShotMask |= 1; FlowShot(TEXT(\"flow_1_role\")); }\n"
        "\t\t\tif (GXGearCCFlowRig != 0 && !bFlowRigRoleDone && FlowT >= 2.f)\n"
        "\t\t\t{\n"
        "\t\t\t\t// 台本: 札のクリック（前の数字キーと同じロール = 3 → サポート / 2・4 → オペレーター / ほか → ジャマー）→ 1 秒後に Space（準備完了 = 残り 5 秒）\n"
        "\t\t\t\tconst int32 Cd = GXGearCCFlowRig == 3 ? 3 : ((GXGearCCFlowRig == 2 || GXGearCCFlowRig == 4) ? 4 : 5);\n"
        "\t\t\t\tFVector2D Cc;\n"
        "\t\t\t\tif (HitCenter(Cd, Cc)) { bFlowRigRoleDone = true; SetRigClick(Cc); RigPress(EKeys::LeftMouseButton, *FString::Printf(TEXT(\"クリック（作戦会議の札 %d の中心 (%.0f, %.0f)）\"), Cd, Cc.X, Cc.Y)); }\n"
        "\t\t\t}\n"
        "\t\t\tif (GXGearCCFlowRig != 0 && bFlowRigRoleDone && !bFlowRigReadyDone && FlowT >= 3.f) { bFlowRigReadyDone = true; RigPress(EKeys::SpaceBar, TEXT(\"Space（準備完了）\")); }\n"
        "\t\t\tTickMeet(Dt, Click);\n"
        "\t\t\tbreak;\n"
        "\t\t}\n")
GM = io.open(HERE + "h4_d1_meet_gm.cpp.txt", encoding="utf-8").read().replace("\r\n", "\n")
m = m.rstrip("\n") + "\n\n" + ("static int32 GXGearCCMeetRig = 0;\n"
                               "static FAutoConsoleVariableRef CVarXGearCCMeetRig(TEXT(\"xgear.CCMeetRig\"), GXGearCCMeetRig,\n"
                               "\tTEXT(\"CC HUD4 段 D: 1 = 作戦会議を実キーの経路で 1 巡（札 3・ステッカーを置く・線・Z・右クリック・C・線とステッカーを残す・Space）。会議の画面が出てから\"), ECVF_Cheat);\n\n") + GM
save(G, m)
commit()
print("OK d1 meet")
