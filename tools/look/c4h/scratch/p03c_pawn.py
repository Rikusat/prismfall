# -*- coding: utf-8 -*-
# エイムの組 3「照準へ舵」= 照準の向きは世界に対して持つ（船体がそこへ舵を切る）。A / D を押している間は照準が船体と一緒に回る
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	float AimIdleT = 0.f;           // マウスが止まってからの秒
''', '''	float AimIdleT = 0.f;           // マウスが止まってからの秒
	float KeySteerIn = 0.f;         // A / D の入力（照準へ舵の組が読む）
	float PrevHullYaw = 0.f;
''')
wr(P, s, crlf)
s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''	// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）
''', '''	KeySteerIn = St;
	// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）
''')
s = rep(s, '''	else
	{
		// 船首基準（1）・照準へ舵（3）: 角は船体に対して持つ
		AimYawOffDeg = FMath::Clamp(AimYawOffDeg + MX * Sens, -A.YawLimitDeg, A.YawLimitDeg);
		TargetYawW = FollowYawW + AimYawOffDeg;
	}
''', '''	else if (A.Mode == 3)
	{
		// 照準へ舵: 照準の向きは世界に対して持つ（船体がそこへ舵を切る = PollInput）。A / D を押している間は照準が船体と一緒に回る
		if (!bAimInit) { AimWorldYaw = HullYaw; }
		if (bRead && !FMath::IsNearlyZero(KeySteerIn)) { AimWorldYaw += FRotator::NormalizeAxis(HullYaw - PrevHullYaw); }
		if (bAimNoseLock) { AimWorldYaw = HullYaw; bAimNoseLock = false; }   // 中クリック・置き直し = 船首へ
		AimWorldYaw += MX * Sens;
		float Off = FRotator::NormalizeAxis(AimWorldYaw - HullYaw);
		if (FMath::Abs(Off) > A.YawLimitDeg)
		{
			Off = FMath::Clamp(Off, -A.YawLimitDeg, A.YawLimitDeg);
			AimWorldYaw = HullYaw + Off;
		}
		AimYawOffDeg = Off;
		TargetYawW = AimWorldYaw;
	}
	else
	{
		// 船首基準（1）: 角は船体に対して持つ
		AimYawOffDeg = FMath::Clamp(AimYawOffDeg + MX * Sens, -A.YawLimitDeg, A.YawLimitDeg);
		TargetYawW = FollowYawW + AimYawOffDeg;
	}
	PrevHullYaw = HullYaw;
''')
wr(P, s, crlf)
print("ok")
