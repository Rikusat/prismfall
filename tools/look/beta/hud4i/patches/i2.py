# -*- coding: utf-8 -*-
"""HUD4i 差し込み 2:
  C2. 細い全円の切れ目を閉じる重ね = 太さ 1.2 px 以下の線は 1.0 px まで（build_i1 の測り: 重ね 1.5 px では 1 px の薄い線〔作戦会議の内の細い輪 α 0.30〕の継ぎ目が
      周りより 40 階調 明るくなった・1.0 px なら +10 / −5 階調。太い線〔2 px 前後〕は 1.5 px で切れ目が閉じる・1.0 px では 39 階調の暗がりが残る）
  E2. 撃破の印の測り用のリグ（開発の版だけ・Cheat）: xgear.CCKillTestNear 1 = 撃破の手柄の台本の 1.5 秒前に、いちばん近い敵を人の機体の前 14 m に置く（印が画面の内・見通しの内に出る）
"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = load("XGearCCHUDLook.cpp")
P = rep(P, "\t\tconst float ClosePx = (CloseOvPx > 0.f) ? CloseOvPx : FMath::Max(0.f, GXGearCCH4ArcClose);   // 🔴 HUD4i 直し ①: 呼ぶ側が渡さない全円も閉じる（0 = 前）\n",
        "\t\t// 🔴 HUD4i 直し ①: 呼ぶ側が渡さない全円も閉じる（0 = 前）。太さ 1.2 px 以下の線は重ね 1.0 px まで（1.5 px では薄い 1 px の線の継ぎ目が明るい点になった = build_i1 の測り）\n"
        "\t\tconst float ClosePx = (CloseOvPx > 0.f) ? CloseOvPx : FMath::Max(0.f, (Th <= 1.2f) ? FMath::Min(GXGearCCH4ArcClose, 1.0f) : GXGearCCH4ArcClose);\n")
save("XGearCCHUDLook.cpp", P)

P = load("XGearCCRules.cpp")
P = rep(P, "\tif (GXGearCCKillTest > 0.f && !bKillTestDone && InPlay() && MatchT() >= GXGearCCKillTest)\n",
        "\t// 🔴 HUD4i（計器）: 撃破の印（相手の位置の印）の測り = 台本の 1.5 秒前に、いちばん近い敵を人の機体の前 14 m に置く（画面の内・見通しの内）\n"
        "\tif (GXGearCCKillTest > 0.f && GXGearCCKillTestNear != 0 && !bKillTestDone && InPlay() && MatchT() >= GXGearCCKillTest - 1.5f)\n"
        "\t{\n"
        "\t\tstatic TWeakObjectPtr<UWorld> NearW;\n"
        "\t\tif (NearW.Get() != GetWorld())\n"
        "\t\t{\n"
        "\t\t\tAXGearCCPawn* Hn = nullptr;\n"
        "\t\t\tfor (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hn = P; } } }\n"
        "\t\t\tAXGearCCPawn* En = nullptr;\n"
        "\t\t\tfloat Bn = 1e18f;\n"
        "\t\t\tif (Hn) { for (const FHome& Hh : Homes) { if (AXGearCCPawn* P = Hh.P.Get()) { if (P->Team != Hn->Team && !P->bDead && !P->IsPlayerControlled()) { const float D2 = FVector::DistSquared(P->GetActorLocation(), Hn->GetActorLocation()); if (D2 < Bn) { Bn = D2; En = P; } } } } }\n"
        "\t\t\tif (Hn && En)\n"
        "\t\t\t{\n"
        "\t\t\t\tNearW = GetWorld();\n"
        "\t\t\t\tconst float Yaw = float(Hn->GetActorRotation().Yaw);\n"
        "\t\t\t\tconst FVector2D Fw(FMath::Cos(FMath::DegreesToRadians(Yaw)), FMath::Sin(FMath::DegreesToRadians(Yaw)));\n"
        "\t\t\t\tconst FVector Dst = Hn->GetActorLocation() + FVector(Fw.X, Fw.Y, 0.f) * 1400.f;\n"
        "\t\t\t\tEn->PlaceAt(UXGearCCBoard::WorldToMap(Dst), Hn->MapYawDeg() + 180.f);\n"
        "\t\t\t\tEn->SetDrive(0.f, 0.f, true);\n"
        "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 撃破の手柄の台本（xgear.CCKillTestNear 1）: %s を %s の前 14 m に置いた（向き %.0f°）\"), MatchT(), *En->NameTag, *Hn->NameTag, Yaw);\n"
        "\t\t\t}\n"
        "\t\t}\n"
        "\t}\n"
        "\tif (GXGearCCKillTest > 0.f && !bKillTestDone && InPlay() && MatchT() >= GXGearCCKillTest)\n")
P = rep(P, "static float GXGearCCKillTest = 0.f;   // 🔴 HUD4f（計器）\n",
        "static float GXGearCCKillTest = 0.f;   // 🔴 HUD4f（計器）\n"
        "static int32 GXGearCCKillTestNear = 0;   // 🔴 HUD4i（計器）\n"
        "static FAutoConsoleVariableRef CVarXGearCCKillTestNear(TEXT(\"xgear.CCKillTestNear\"), GXGearCCKillTestNear, TEXT(\"CC HUD4i（計器）: 1 = 撃破の手柄の台本（xgear.CCKillTest）の 1.5 秒前に、いちばん近い敵を人の機体の前 14 m に置く（撃破の印が画面の内に出る）。既定 0・製品では無い\"), ECVF_Cheat);\n")
save("XGearCCRules.cpp", P)
commit()
print("OK i2")
