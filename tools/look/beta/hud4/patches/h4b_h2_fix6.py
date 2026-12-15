# -*- coding: utf-8 -*-
"""HUD4b 段 H の直し 6（監査役 N-13 の証拠の道具）: 全体の地図のリグ = xgear.CCStoreRig 3（既定 0 = 走らない・規則は変えない）。
  実キーの口（PlayerController::InputKey）で M を 0〜6 秒押したまま、1.0〜2.5 秒に左・3.0〜4.5 秒に右を長押し → 地図が開いている間の
  射撃の入力（Move->bFire）と右の入力（Move->bSkillAlt）のフレームを数える（0 のはず）+ 証人 = 地図が開いていたフレーム > 0 +
  陽性対照 = M を離した後 7.0〜8.5 秒の左の長押しで射撃の入力が出る（リグのキーが本当に効いている）。
  🔴 形 A のクライアントには GameMode が無い = このリグは 1 つの工程（スタンドアロン）で回す。止めは手元の機体の入力の枝（IsLocallyControlled）なので
     形 A のクライアントと同じ関数・同じ枝を通る（監査役の 1 節 (a)・(b)）。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCGameMode.cpp"
s = load(L)
s = rep(s, "void AXGearCCGameMode::TickStoreRig(float Dt)\n{\n",
        "// ════ 🔴 HUD4b 段 H（監査役 N-13）: 全体の地図のリグ（xgear.CCStoreRig 3）════\n"
        "namespace\n"
        "{\n"
        "\tfloat GMapRigT = -1.f, GMapRigLive = 0.f;\n"
        "\tint32 GMapRigOpen = 0, GMapRigFire = 0, GMapRigAlt = 0, GMapRigPosFire = 0, GMapRigPosFrames = 0;\n"
        "\tbool bGMapRigM = false;\n"
        "\tvoid XGearCCMapRigTick(float Dt, APlayerController* PC, AXGearCCPawn* P, int32& Rig)\n"
        "\t{\n"
        "\t\tif (GMapRigT < 0.f)\n"
        "\t\t{\n"
        "\t\t\tGMapRigLive = XGearCCCfg::Hud4Live() ? GMapRigLive + Dt : 0.f;\n"
        "\t\t\tif (GMapRigLive < 3.f) { return; }\n"
        "\t\t\tGMapRigT = 0.f; GMapRigOpen = GMapRigFire = GMapRigAlt = GMapRigPosFire = GMapRigPosFrames = 0; bGMapRigM = false;\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MAP-RIG] 始め（実キーの口 = PlayerController::InputKey・M を 0〜6 秒・左 1.0〜2.5 秒・右 3.0〜4.5 秒・陽性対照 = 左 7.0〜8.5 秒）\"));\n"
        "\t\t}\n"
        "\t\tconst float Tp = GMapRigT;\n"
        "\t\tGMapRigT += Dt;\n"
        "\t\tif (GMapRigT < 6.f) { if (!bGMapRigM) { PC->InputKey(FInputKeyParams(EKeys::M, IE_Pressed, 1.0, false)); bGMapRigM = true; UE_LOG(LogTemp, Warning, TEXT(\"[CC-MAP-RIG] %.2f 秒 M を押した\"), GMapRigT); } else { PC->InputKey(FInputKeyParams(EKeys::M, IE_Repeat, 1.0, false)); } }\n"
        "\t\telse if (bGMapRigM) { PC->InputKey(FInputKeyParams(EKeys::M, IE_Released, 0.0, false)); bGMapRigM = false; UE_LOG(LogTemp, Warning, TEXT(\"[CC-MAP-RIG] %.2f 秒 M を離した\"), GMapRigT); }\n"
        "\t\tstruct FH { float T0, T1; FKey K; const TCHAR* Nm; };\n"
        "\t\tconst FH Hs[3] = { { 1.0f, 2.5f, EKeys::LeftMouseButton, TEXT(\"左（地図の間）\") }, { 3.0f, 4.5f, EKeys::RightMouseButton, TEXT(\"右（地図の間）\") }, { 7.0f, 8.5f, EKeys::LeftMouseButton, TEXT(\"左（地図の後 = 陽性対照）\") } };\n"
        "\t\tfor (const FH& Hh : Hs)\n"
        "\t\t{\n"
        "\t\t\tif (Tp < Hh.T0 && GMapRigT >= Hh.T0) { PC->InputKey(FInputKeyParams(Hh.K, IE_Pressed, 1.0, false)); UE_LOG(LogTemp, Warning, TEXT(\"[CC-MAP-RIG] %.2f 秒 %s を押した\"), GMapRigT, Hh.Nm); }\n"
        "\t\t\telse if (GMapRigT >= Hh.T0 && GMapRigT < Hh.T1) { PC->InputKey(FInputKeyParams(Hh.K, IE_Repeat, 1.0, false)); }\n"
        "\t\t\telse if (Tp < Hh.T1 && GMapRigT >= Hh.T1) { PC->InputKey(FInputKeyParams(Hh.K, IE_Released, 0.0, false)); UE_LOG(LogTemp, Warning, TEXT(\"[CC-MAP-RIG] %.2f 秒 %s を離した\"), GMapRigT, Hh.Nm); }\n"
        "\t\t}\n"
        "\t\tif (XGearCCCfg::MapOpen()) { ++GMapRigOpen; if (P->Move->bFire) { ++GMapRigFire; } if (P->Move->bSkillAlt) { ++GMapRigAlt; } }\n"
        "\t\tif (GMapRigT >= 7.0f && GMapRigT < 8.5f) { ++GMapRigPosFrames; if (P->Move->bFire) { ++GMapRigPosFire; } }\n"
        "\t\tif (GMapRigT >= 9.5f)\n"
        "\t\t{\n"
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MAP-RIG] 終わり ｜ 地図が開いていたフレーム %d・その間の射撃の入力 %d フレーム・右の入力 %d フレーム ｜ 陽性対照（地図の後の左の長押し）%d フレーム中 射撃の入力 %d フレーム ｜ 口 xgear.CCH4MapStop %d\"),\n"
        "\t\t\t       GMapRigOpen, GMapRigFire, GMapRigAlt, GMapRigPosFrames, GMapRigPosFire, XGearCCCfg::MapStopsAim() ? 1 : (IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCH4MapStop\")) ? IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCH4MapStop\"))->GetInt() : -1));\n"
        "\t\t\tRig = 0; GMapRigT = -1.f; GMapRigLive = 0.f;\n"
        "\t\t}\n"
        "\t}\n"
        "}\n"
        "void AXGearCCGameMode::TickStoreRig(float Dt)\n{\n")
s = rep(s, "\tAXGearCCPawn* P = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;\n\tif (!PC || !P || !P->Move) { return; }\n\tif (StoreRigT < 0.f)\n",
        "\tAXGearCCPawn* P = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;\n\tif (!PC || !P || !P->Move) { return; }\n"
        "\tif (GXGearCCStoreRig == 3) { XGearCCMapRigTick(Dt, PC, P, GXGearCCStoreRig); return; }   // 🔴 HUD4b 段 H: 全体の地図のリグ\n"
        "\tif (StoreRigT < 0.f)\n")
save(L, s)
commit()
print("OK h2 fix6")
