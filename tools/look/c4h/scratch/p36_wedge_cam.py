# -*- coding: utf-8 -*-
# C-4H 段 3 p36: ① 挟まりの見張り（降下の途中で 0.25 秒 2cm 未満しか動けない = 水平の速さを 0 = 縁から穴への押しが止まった所から効く）
#                ② 落ちている間のカメラ（位置の遅れ 9 → 30 = 機体を見失わない・着地の後 0.5 秒で 9 へ戻す）
#   実走の名指し（h_final）: NE#0 4 m/s = 宙で 4.06 m/s の水平の速さが縁の角へ向いたまま毎刻み止められ、7 秒動けない（宙では地上の式が速さを消さない）
#                          / 並べ撮り = 落ちて 1.6 秒と着地の瞬間に機体が画の下へ外れる（カメラが 2.9m 上に遅れる・ピッチは −8° のまま）
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCMovement.h")
s = rep(s, '''	FVector LastRimDirW = FVector::ZeroVector;
	int32 LastNRim = 0;''', '''	FVector LastRimDirW = FVector::ZeroVector;
	int32 LastNRim = 0;
	FVector WedgeRefPos = FVector::ZeroVector;   // 🔴 段 3: 挟まりの見張り（降下の途中で 0.25 秒 2cm 未満）
	float WedgeT = 0.f;
	int32 FallUnwedges = 0;        // 累計（機体が [CC-FALL] に出す）''', name="h")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, '''	bFallTipping = false;
	FallTipSub = 0;
}''', '''	bFallTipping = false;
	FallTipSub = 0;
	WedgeRefPos = Cur;
	WedgeT = 0.f;
}''', name="m0")
s = rep(s, '''			if (Along < Want) { Velocity += LastRimDirW * (Want - Along); }
			++FallTipSub;
		}''', '''			if (Along < Want) { Velocity += LastRimDirW * (Want - Along); }
			++FallTipSub;
		}
		// 🔴 段 3: 挟まりの見張り = 降下の途中で 0.25 秒 2cm 未満しか動けない → 水平の速さを 0（縁の角へ向いた速さが毎刻み止められ続ける形を断つ。
		//    次の刻みから「縁から穴へ」の押しが 0 から効く）
		{
			const FVector NowL = UpdatedComponent->GetComponentLocation();
			if (FVector::Dist(NowL, WedgeRefPos) > 2.f) { WedgeRefPos = NowL; WedgeT = 0.f; }
			else
			{
				WedgeT += Dt;
				if (WedgeT >= 0.25f)
				{
					Velocity.X = 0.f; Velocity.Y = 0.f;
					WedgeT = 0.f;
					++FallUnwedges;
				}
			}
		}''', name="m1")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	int32 LandSinkSeen = 0;''', '''	int32 LandSinkSeen = 0;
	int32 FallUnwedgeSeen = 0;
	float CamLagNow = 0.f;            // 🔴 段 3: 落ちている間のカメラの位置の遅れ（いまの値）''', name="ph")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''static float GXGearCCLandSink = 1.f;''', '''// 🔴 C-4H 段 3: 落ちている間のカメラ = 位置の遅れの速さ（既定 30 = 25m の降下で機体の 0.7m 上 = 画の下の内）。着地の後 0.5 秒で前の遅れ（9）へ戻す。0 = 前のまま
static float GXGearCCFallCamLag = 30.f;
static FAutoConsoleVariableRef CVarXGearCCFallCamLag(TEXT("xgear.CCFallCamLag"), GXGearCCFallCamLag,
	TEXT("CC 落ちている間のカメラの位置の遅れの速さ（C-4H 段 3・既定 30 = 機体を見失わない・着地の後 0.5 秒で 9 へ戻す・0 = 前のまま 9）"));
static float GXGearCCLandSink = 1.f;''', name="p0")
s = rep(s, '''	Arm->bEnableCameraLag = bLag;''', '''	Arm->bEnableCameraLag = bLag;
	{
		// 🔴 C-4H 段 3: 落ちている間はカメラの位置の遅れを短く（並べ撮り = 遅れ 9 では落ちて 1.6 秒で機体が画の下へ外れた）→ 着地の後 0.5 秒で前の遅れへ戻す
		const float Base = CamLagSpeed;
		const float Fall = (GXGearCCFallCamLag > 0.f) ? GXGearCCFallCamLag : Base;
		const float Want = (Move && Move->bDropping) ? Fall : Base;
		if (CamLagNow <= 0.f) { CamLagNow = Base; }
		CamLagNow = (Want >= CamLagNow) ? Want : FMath::FInterpConstantTo(CamLagNow, Want, DeltaSeconds, FMath::Max(Fall - Base, 1.f) / 0.5f);
		Arm->CameraLagSpeed = CamLagNow;
	}''', name="p1")
s = rep(s, '''	if (Move->LipReturns != FallLipSeen)
	{''', '''	if (Move->FallUnwedges != FallUnwedgeSeen)
	{
		FallUnwedgeSeen = Move->FallUnwedges;
		const FVector2D Q = MapXY();
		UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 挟まりを解いた %s ｜ 降下の途中で 0.25 秒 2cm 未満 = 水平の速さを 0 にした・位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s ｜ 累計 %d 回"),
		       *GetName(), Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT("外"), Move->FallUnwedges);
	}
	if (Move->LipReturns != FallLipSeen)
	{''', name="p2")
wr(P, s, crlf)
print("ok")
