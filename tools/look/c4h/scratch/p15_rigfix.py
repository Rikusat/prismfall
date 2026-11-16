# -*- coding: utf-8 -*-
# C-4H p15: (1) エイムのリグ = 左右の角と「視点が定まる」は世界に対するカメラの向きで測る（照準へ舵の組は、止まっていても船体が照準へ回る = 「カメラ − 船首」は 0 へ戻るのが正しい）
#           (2) 実キーの経路: 右・左へ舵の押す長さ = 最高速の舵の利きで 40° ぶん（組 3 は 0.5 秒で 90° 回り、裏道の壁に触れた = 壁 101 回・ブーストの段が外れた）
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''	auto Next = [&]() { ++AimStep; AimT = 0.f; AimInj = 0.0; AimIn0 = P->AimInX; AimMaxAbs = 0.f; AimLastFastT = 0.f; AimPrevRel = P->ViewYawRelDeg(); };''',
           '''	auto Next = [&]() { ++AimStep; AimT = 0.f; AimInj = 0.0; AimIn0 = P->AimInX; AimMaxAbs = 0.f; AimLastFastT = 0.f; AimPrevRel = P->ViewYawRelDeg(); AimViewAcc = 0.f; AimHullAcc = 0.f; };''')
s = rep(s, '''		AimStep = 0; AimOk = 0; AimNg = 0; AimT = 0.f; AimBad.Reset();
		RigPhase = 1;''', '''		AimStep = 0; AimOk = 0; AimNg = 0; AimT = 0.f; AimBad.Reset();
		AimPrevView = P->ViewYawW; AimPrevHull = P->GetActorRotation().Yaw; AimViewAcc = 0.f; AimHullAcc = 0.f;
		RigPhase = 1;''')
s = rep(s, '''	const float Rel = P->ViewYawRelDeg();
	const float RateDps = FMath::Abs(FRotator::NormalizeAxis(Rel - AimPrevRel)) / FMath::Max(Dt, 1e-4f);
	AimPrevRel = Rel;
''', '''	const float Rel = P->ViewYawRelDeg();
	// 🔴 視点の動きは世界に対するカメラの向きで測る（船体が動いても視点が動いたかどうかが読める）
	const float DView = FRotator::NormalizeAxis(P->ViewYawW - AimPrevView);
	AimPrevView = P->ViewYawW;
	AimViewAcc += DView;
	const float HullNow = P->GetActorRotation().Yaw;
	AimHullAcc += FRotator::NormalizeAxis(HullNow - AimPrevHull);
	AimPrevHull = HullNow;
	const float RateDps = FMath::Abs(DView) / FMath::Max(Dt, 1e-4f);
	AimPrevRel = Rel;
''')
s = rep(s, '''		else { AimA0 = float(AimInj); AimA1 = float(P->AimInX - AimIn0); ++AimStep; AimT = 0.f; AimMaxAbs = FMath::Abs(Rel); AimLastFastT = 0.f; }''',
           '''		else { AimA0 = float(AimInj); AimA1 = float(P->AimInX - AimIn0); ++AimStep; AimT = 0.f; AimMaxAbs = FMath::Abs(AimViewAcc); AimLastFastT = 0.f; }''')
s = rep(s, '''		AimMaxAbs = FMath::Max(AimMaxAbs, FMath::Abs(Rel));
		if (RateDps >= 1.f) { AimLastFastT = AimT; }''', '''		AimMaxAbs = FMath::Max(AimMaxAbs, FMath::Abs(AimViewAcc));
		if (RateDps >= 1.f) { AimLastFastT = AimT; }''')
s = rep(s, '''			Row(FMath::Abs(Rel - Exp) <= FMath::Max(0.3f, 0.02f * FMath::Abs(Exp)),
			    FString::Printf(TEXT("左右の角: カメラ − 船首 %+.3f°（式 = カウント × 感度 = %+.3f°）"), Rel, Exp));
			Row(AimMaxAbs - FMath::Abs(Rel) <= 0.3f && AimLastFastT <= 4.f * Tau + 0.15f,
			    FString::Printf(TEXT("視点が定まる: 入力を止めた後の行き過ぎ %.3f°（0.3° 以内）・1 °/s 未満になるまで %.2f 秒（追従の時定数 %.3f s × 4 + 0.15 = %.2f 秒以内）"),
			                    AimMaxAbs - FMath::Abs(Rel), AimLastFastT, Tau, 4.f * Tau + 0.15f));
			AimHullAcc = 0.f; AimViewAcc = 0.f; AimPrevHull = P->GetActorRotation().Yaw; AimPrevView = P->ViewYawW; AimA0 = Rel;
			Next();''', '''			Row(FMath::Abs(AimViewAcc - Exp) <= FMath::Max(0.3f, 0.02f * FMath::Abs(Exp)),
			    FString::Printf(TEXT("左右の角: カメラの向き（世界）%+.3f°（式 = カウント × 感度 = %+.3f°）・カメラ − 船首 %+.3f°・その間に船体が回った %+.2f°"), AimViewAcc, Exp, Rel, AimHullAcc));
			Row(AimMaxAbs - FMath::Abs(AimViewAcc) <= 0.3f && AimLastFastT <= 4.f * Tau + 0.15f,
			    FString::Printf(TEXT("視点が定まる: 入力を止めた後の行き過ぎ %.3f°（0.3° 以内）・カメラの向き（世界）が 1 °/s 未満になるまで %.2f 秒（追従の時定数 %.3f s × 4 + 0.15 = %.2f 秒以内）"),
			                    AimMaxAbs - FMath::Abs(AimViewAcc), AimLastFastT, Tau, 4.f * Tau + 0.15f));
			AimA0 = Rel;
			Next();''')
s = rep(s, '''		const float H = P->GetActorRotation().Yaw;
		AimHullAcc += FRotator::NormalizeAxis(H - AimPrevHull); AimPrevHull = H;
		AimViewAcc += FRotator::NormalizeAxis(P->ViewYawW - AimPrevView); AimPrevView = P->ViewYawW;
''', '')
s = rep(s, '''		else if (S.Check == CHK_RIGHT || S.Check == CHK_LEFT) { S.Hold = 0.5f; }''',
           '''		else if (S.Check == CHK_RIGHT || S.Check == CHK_LEFT) { S.Hold = FMath::Clamp(40.f / FMath::Max(P->Move->DesignYawRateDeg(P->Move->VMaxMps), 1.f), 0.25f, 1.0f); }   // 最高速の舵の利きで 40° ぶん''')
wr(P, s, crlf)
print("ok")
