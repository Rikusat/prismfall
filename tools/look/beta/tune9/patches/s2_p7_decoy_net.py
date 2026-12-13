# -*- coding: utf-8 -*-
# tune9 段 2（網の監査 s2 の判断できない 2 を形 A で回して見つけた不具合）:
#   形 A（往復 100 ms・クライアントがジャマー）で、巡回する分身が本体の意図に合わず 0 m/s のまま = サーバーの [CC-DECOY-SPD] の本体の欄が「W 0・Ctrl 1」のまま。
#   原因 = 遠くのクライアントの機体（サーバーの ServerRemote）の運動の欄 Throttle・bBrake は、機体の Tick の「置いてあるだけの機体」の枝が毎フレーム SetDrive(0, 0, ブレーキ) で書く
#   （刻みは列の入力 ApplyInput で踏むので本体は正しく動く = 欄だけが入力でない）。
#   直し = 型 1 の分身が読む本体の意図は CCOwnerIntent: ServerRemote = 使った最後の入力（LastIn）/ ほか（スタンドアロンの人・bot）= 欄のまま。
#   巡回する分身・巡回しない分身（型 1 の枝）・生まれた時の 3 か所。型 0 の枝は前の式のまま
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCSkills.cpp")
s = tp.rep(s, "AXGearCCPawn* UXGearCCRules::SpawnDecoy(AXGearCCPawn* Of, float Steer, float SideM)" + NL,
           "// 🔴 tune9 段 2（形 A で名指し）: 本体の今の入力（W・Ctrl）。遠くのクライアントの機体（ServerRemote）= 使った最後の入力（LastIn）= 運動の欄の Throttle・bBrake は機体の Tick が" + NL
           + "//    毎フレーム SetDrive(0, 0, ブレーキ) で書く（刻みは列の入力で踏む）= 欄を読むと分身が「W 0・Ctrl 1」を写して止まった（net_decoy_k1_l100）。スタンドアロンの人・bot = 欄のまま" + NL
           + "static void CCOwnerIntent(const AXGearCCPawn* Of, float& OutThr, bool& OutBrake)" + NL
           + "{" + NL
           + T + "const UXGearCCMovement* M = Of->Move;" + NL
           + T + "if (M->NetMode == UXGearCCMovement::ECCNetMode::ServerRemote) { OutThr = M->LastIn.Throttle; OutBrake = M->LastIn.bBrake; }" + NL
           + T + "else { OutThr = M->Throttle; OutBrake = M->bBrake; }" + NL
           + "}" + NL + NL
           + "AXGearCCPawn* UXGearCCRules::SpawnDecoy(AXGearCCPawn* Of, float Steer, float SideM)" + NL)
s = tp.rep(s, "		const bool bGo0 = Of->Move->Throttle > 0.05f || Of->Move->bBoosting;" + NL
           + "		D->SetDrive(bGo0 ? 1.f : 0.f, Steer, Of->Move->bBrake, (RTune & 16) != 0 && Of->Move->bBoosting);",
           "		float Thr0 = 0.f; bool bBrk0 = false; CCOwnerIntent(Of, Thr0, bBrk0);   // 🔴 段 2（形 A）: 遠くのクライアントは使った最後の入力" + NL
           + "		const bool bGo0 = Thr0 > 0.05f || Of->Move->bBoosting;" + NL
           + "		D->SetDrive(bGo0 ? 1.f : 0.f, Steer, bBrk0, (RTune & 16) != 0 && Of->Move->bBoosting);")
s = tp.rep(s, "			const bool bGo = Of->Move->Throttle > 0.05f || Of->Move->bBoosting;" + NL
           + "			D->SetDrive(bGo ? ThrP : 0.f, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoosting);",
           "			float ThrO = 0.f; bool bBrkO = false; CCOwnerIntent(Of, ThrO, bBrkO);   // 🔴 段 2（形 A）: 遠くのクライアントは使った最後の入力" + NL
           + "			const bool bGo = ThrO > 0.05f || Of->Move->bBoosting;" + NL
           + "			D->SetDrive(bGo ? ThrP : 0.f, FMath::Clamp(Dy / Tune::PatrolSteerFullDeg, -1.f, 1.f), bBrkO, Of->Move->bBoosting);")
s = tp.rep(s, "	const float Thr = (Of->Move->MoveKind == 1) ? Of->Move->Throttle : ((FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f));",
           "	float ThrK1 = 0.f; bool bBrkK1 = false; if (Of->Move->MoveKind == 1) { CCOwnerIntent(Of, ThrK1, bBrkK1); }   // 🔴 段 2（形 A）: 型 1 = 遠くのクライアントは使った最後の入力" + NL
           + "	const float Thr = (Of->Move->MoveKind == 1) ? ThrK1 : ((FMath::Abs(Of->Move->Throttle) > 0.05f) ? Of->Move->Throttle : ((Of->Move->FwdSpeedMps > 1.f) ? 0.4f : 0.f));")
s = tp.rep(s, "	D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), Of->Move->bBrake, Of->Move->bBoosting);",
           "	D->SetDrive(Thr, FMath::Clamp(Of->Move->YawRateDeg / Tune::CloneYawRefDps + D->DecoySteer, -1.f, 1.f), (Of->Move->MoveKind == 1) ? bBrkK1 : Of->Move->bBrake, Of->Move->bBoosting);")
# 計器の行も本体の意図を出す（欄と使った入力の両方）
s = tp.rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-SPD] gt=%.2f %s 本体 %.2f m/s（W %.2f・Space %d・Ctrl %d）分身 %s %.2f m/s（型 %d・口 %d）\"), GSd ? GSd->Elapsed() : 0.f, *Of->NameTag, Of->Move->FwdSpeedMps, Of->Move->Throttle, Of->Move->bBoosting ? 1 : 0, Of->Move->bBrake ? 1 : 0,",
           "float ThrL = 0.f; bool bBrkL = false; CCOwnerIntent(Of, ThrL, bBrkL);" + NL
           + T + T + T + T + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-SPD] gt=%.2f %s 本体 %.2f m/s（W %.2f・Space %d・Ctrl %d = 分身が読む本体の意図）分身 %s %.2f m/s（型 %d・口 %d）\"), GSd ? GSd->Elapsed() : 0.f, *Of->NameTag, Of->Move->FwdSpeedMps, ThrL, Of->Move->bBoosting ? 1 : 0, bBrkL ? 1 : 0,")
tp.save("XGearCCSkills.cpp", s)
tp.commit()
