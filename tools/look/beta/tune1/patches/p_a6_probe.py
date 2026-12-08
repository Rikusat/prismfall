# -*- coding: utf-8 -*-
# 監査 6 破（N-4・SnapToNet の加速パネルの再使用の土台）= 直す前の再現の計器
#   計器: 跳び（置き直し・復帰）のたびに、手元の再使用の残り（前 → 踏み直しの後）と届いた値・踏み直した刻みを 1 行 [CC-NET-PAN]
#   リグ: サーバーの xgear.CCNetAutoPlaceSec N = N 秒ごとに、人の機体（倒れていない・地上）をその場に置き直す（= 置き直しの番号が進み、クライアントが跳ぶ）。既定 0
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tp import *

s = load("XGearCCSimStat.h")
s = ins_after(s, "int32 NetAutoLoop();", ["float NetAutoPlaceSec();             // xgear.CCNetAutoPlaceSec（サーバー・N 秒ごとに人の機体をその場に置き直す = 跳びの試し・既定 0）"])
save("XGearCCSimStat.h", s)

s = load("XGearCCSimStat.cpp")
s = ins_after(s, "int32 XGearCCSimStat::NetAutoLoop() { return GXGearCCNetAuto; }", [
    "static float GXGearCCNetAutoPlaceSec = 0.f;",
    "static FAutoConsoleVariableRef CVarXGearCCNetAutoPlaceSec(TEXT(\"xgear.CCNetAutoPlaceSec\"), GXGearCCNetAutoPlaceSec,",
    "\tTEXT(\"CC 網の試し（監査 6）: N > 0 = サーバーが N 秒ごとに、人の機体（倒れていない・地上）をその場に置き直す = クライアントの跳び（SnapToNet）を起こす。既定 0\"));",
    "float XGearCCSimStat::NetAutoPlaceSec() { return GXGearCCNetAutoPlaceSec; }",
])
save("XGearCCSimStat.cpp", s)

s = load("XGearCCGameMode.cpp")
s = ins_before(s, "PushStateToGameState();   // 🔴 ④-2: 見えが読む規則の真実を GameState へ写す（View は GameMode を読まない）", [
    "if (HasAuthority() && XGearCCSimStat::NetAutoPlaceSec() > 0.f)",
    "{",
    "\t// 🔴 監査 6 の試しのリグ（既定 0 = 通らない）: 人の機体をその場に置き直す = クライアントが跳ぶ",
    "\tstatic float PlaceAcc = 0.f; static int32 PlaceN = 0;",
    "\tPlaceAcc += DeltaSeconds;",
    "\tif (PlaceAcc >= XGearCCSimStat::NetAutoPlaceSec())",
    "\t{",
    "\t\tPlaceAcc = 0.f;",
    "\t\tfor (TActorIterator<AXGearCCPawn> Pt(GetWorld()); Pt; ++Pt)",
    "\t\t{",
    "\t\t\tif (Pt->bIsDecoy || Pt->bDead || !Pt->Move || !Cast<APlayerController>(Pt->GetController()) || Pt->IsLocallyControlled()) { continue; }",
    "\t\t\tPt->PlaceAt(UXGearCCBoard::WorldToMap(Pt->GetActorLocation()), -float(Pt->GetActorRotation().Yaw));",
    "\t\t\t++PlaceN;",
    "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NET-PAN] リグ: その場に置き直した %s（%d 回目）｜ サーバーの再使用の残り %.3f 秒\"), *Pt->GetName(), PlaceN, Pt->Move->PanCdT);",
    "\t\t}",
    "\t}",
    "}",
])
save("XGearCCGameMode.cpp", s)

s = load("XGearCCMovement.h")
s = ins_after(s, "int32 PanStarts = 0;", ["int32 PanSnapN = 0;            // 計器（監査 6）: 再使用の途中で跳んだ回数"])
save("XGearCCMovement.h", s)

s = load("XGearCCMovement.cpp")
OLD = '''	FCCMoveState B;
	CaptureState(B);
	const bool bMineDropping = B.bDropping;
	CCApplyNet(B, S);
	RestoreState(B);
	AdoptNetFall(bMineDropping, S);
	History.Reset();
	FCCSaved Base;
	Base.Seq = S.Seq;'''
NEW = '''	FCCMoveState B;
	CaptureState(B);
	const bool bMineDropping = B.bDropping;
	const float PanCdBefore = B.PanCdT;   // 計器（監査 6）
	CCApplyNet(B, S);
	const float PanCdBase = B.PanCdT;
	RestoreState(B);
	AdoptNetFall(bMineDropping, S);
	History.Reset();
	FCCSaved Base;
	Base.Seq = S.Seq;'''
s = rep(s, OLD, NEW)
OLD = '''	ApplyInput(Keep);
	NetReplayed += Rest.Num();
	SimAccum = 0.f;
	bSimPrevValid = false;'''
NEW = '''	ApplyInput(Keep);
	NetReplayed += Rest.Num();
	if (PanCdBefore > 0.f || S.PanCdT > 0.f)
	{
		// 🔴 監査 6 の計器: 跳びの前と後で、手元の再使用の残りが変わらなければ合っている（踏み直しは同じ刻みを踏み直すだけ）。「前 − 後」が踏み直しの秒に近い = 同じ刻みを 2 度引いた
		++PanSnapN;
		if (PanSnapN <= 40)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-NET-PAN] 跳び %d: 再使用の残り 手元の前 %.3f・届いた %.3f（番号 %u）・土台 %.3f（%s）・踏み直し %d 刻み = %.3f 秒・後 %.3f ｜ 前 − 後 = %+.3f 秒"),
			       PanSnapN, PanCdBefore, S.PanCdT, uint32(S.Seq), PanCdBase, FMath::IsNearlyEqual(PanCdBase, S.PanCdT, 0.0005f) ? TEXT("届いた値") : TEXT("手元の控え"), Rest.Num(), Rest.Num() * Dt, PanCdT, PanCdBefore - PanCdT);
		}
	}
	SimAccum = 0.f;
	bSimPrevValid = false;'''
s = rep(s, OLD, NEW)
save("XGearCCMovement.cpp", s)
commit()
