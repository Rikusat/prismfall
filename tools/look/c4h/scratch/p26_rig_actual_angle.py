# -*- coding: utf-8 -*-
# C-4H 段 2 p26: マウスで振る段は「入れたカウント × 感度」= 実際に振った角で測る（名目の 30°・90°・60° で測らない）
#   エイムのリグ単独のラン（g_aim_shot）: 0.05 秒の窓に入るフレーム数で振った角が 25〜34° に揺れる → 船体は実際の照準に正しく着いたのに
#   名目の 30° から 2° の内に入らず「向き直らない」と出た（同じ行が g_a9_3 では ✅）= 計器の穴
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, "\tfloat AimFlickTarget = 0.f, AimFlickOver = 0.f, AimFlickSettle = -1.f, AimFlickEst = 0.f, AimFlickV = 0.f;",
        "\tfloat AimFlickTarget = 0.f, AimFlickOver = 0.f, AimFlickSettle = -1.f, AimFlickEst = 0.f, AimFlickV = 0.f, AimFlickBase = 0.f;", name="h")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
# ---- 段 12 ----
s = rep(s, '''		if (AimT >= 1.8f && AimT < 2.1f) { const double CX = (30.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); }
		if (AimSub == 1 && AimT >= 2.5f) { AimSub = 2; AimOn[0] = (P->FreeLook == AXGearCCPawn::EFreeLook::On); AimRel1 = Rel; AimRetHull = FRotator::NormalizeAxis(Hull - AimHull0b); }
		if (AimT >= 3.8f)
		{
			Row(AimOn[0] && FMath::Abs(AimRel1 - 30.f) <= 1.5f && FMath::Abs(AimRetHull) <= 0.5f && P->FreeLook == AXGearCCPawn::EFreeLook::Off && P->SpeedMps() <= 0.3f,
			    FString::Printf(TEXT("切り替え式（xgear.CCFreeLookToggle 1・B で止まって）: 1 回押して離した後も 入 = %d・マウス 30° → カメラ − 船首 %+.1f°・その間の船体の向きの変化 %+.2f°・もう 1 回押す → %s・速さ %.2f m/s"),
			                    AimOn[0] ? 1 : 0, AimRel1, AimRetHull, P->FreeLookStateName(), P->SpeedMps()));''',
        '''		if (AimT >= 1.8f && AimT < 2.1f) { const double CX = (30.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
		if (AimSub == 1 && AimT >= 2.5f) { AimSub = 2; AimOn[0] = (P->FreeLook == AXGearCCPawn::EFreeLook::On); AimRel1 = Rel; AimRetHull = FRotator::NormalizeAxis(Hull - AimHull0b); }
		if (AimT >= 3.8f)
		{
			const float Exp = float(AimInj) * FSens;   // 実際に振った角（入れたカウント × 自由アングルの感度）
			Row(AimOn[0] && FMath::Abs(AimRel1 - Exp) <= 1.0f && FMath::Abs(AimRetHull) <= 0.5f && P->FreeLook == AXGearCCPawn::EFreeLook::Off && P->SpeedMps() <= 0.3f,
			    FString::Printf(TEXT("切り替え式（xgear.CCFreeLookToggle 1・B で止まって）: 1 回押して離した後も 入 = %d・マウス %.1f°（入れたカウント %.0f × 感度）→ カメラ − 船首 %+.1f°（1° 以内）・その間の船体の向きの変化 %+.2f°・もう 1 回押す → %s・速さ %.2f m/s"),
			                    AimOn[0] ? 1 : 0, Exp, AimInj, AimRel1, AimRetHull, P->FreeLookStateName(), P->SpeedMps()));''', name="s12")
# ---- 段 13 ----
s = rep(s, '''		if (AimT >= 0.4f && AimT < 0.7f) { const double CX = (90.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); }
		if (AimSub == 1 && AimT >= 0.95f) { AimSub = 2; AimRel1 = Rel; }
		if (AimSub == 2 && AimT >= 1.0f && AimSnapT < 0.f && FMath::Abs(Rel) <= 1.0f) { AimSnapT = AimT - 1.0f; }
		if (AimT >= 1.5f)
		{
			Row(FMath::Abs(AimRel1 - 90.f) <= 2.f && AimSnapT >= 0.f && AimSnapT <= 0.05f && P->FreeLook == AXGearCCPawn::EFreeLook::Off,
			    FString::Printf(TEXT("離す（すぐ = xgear.CCFreeLookReturn 0）: 離す前 カメラ − 船首 %+.1f° → 離してから 1° の内まで %.3f 秒（0.05 秒以内）・状態 %s"),
			                    AimRel1, AimSnapT, P->FreeLookStateName()));''',
        '''		if (AimT >= 0.4f && AimT < 0.7f) { const double CX = (90.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
		if (AimSub == 1 && AimT >= 0.95f) { AimSub = 2; AimRel1 = Rel; }
		if (AimSub == 2 && AimT >= 1.0f && AimSnapT < 0.f && FMath::Abs(Rel) <= 1.0f) { AimSnapT = AimT - 1.0f; }
		if (AimT >= 1.5f)
		{
			const float Exp = float(AimInj) * FSens;
			Row(FMath::Abs(AimRel1 - Exp) <= 1.0f && AimSnapT >= 0.f && AimSnapT <= 0.05f && P->FreeLook == AXGearCCPawn::EFreeLook::Off,
			    FString::Printf(TEXT("離す（すぐ = xgear.CCFreeLookReturn 0）: 離す前 カメラ − 船首 %+.1f°（振った角 %.1f° = 入れたカウント × 感度・1° 以内）→ 離してから 1° の内まで %.3f 秒（0.05 秒以内）・状態 %s"),
			                    AimRel1, Exp, AimSnapT, P->FreeLookStateName()));''', name="s13")
# ---- 段 14 ----
s = rep(s, '''		if (AimT >= 0.4f && AimT < 0.7f) { const double CX = (-60.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); }
		if (AimSub == 1 && AimT >= 1.0f) { AimSub = 2; AimHull0b = Hull; }
		if (AimT >= 2.4f)
		{
			const float dHull = FRotator::NormalizeAxis(Hull - AimHull0b);
			Row(FMath::Abs(dHull + 60.f) <= 5.f && FMath::Abs(Rel) <= 3.f,
			    FString::Printf(TEXT("離す（船体がその向きへ向き直る = xgear.CCFreeLookReturn 2・照準へ舵・B で止まって）: 自由アングルで左へ 60° → 離してから 1.4 秒で船体 %+.1f°（−60° ±5°）・カメラ − 船首 %+.1f°（3° 以内 = 視点はそのまま・船体が追い付く）"),
			                    dHull, Rel));''',
        '''		if (AimT >= 0.4f && AimT < 0.7f) { const double CX = (-60.0 / FSens) / 0.3 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
		if (AimSub == 1 && AimT >= 1.0f) { AimSub = 2; AimHull0b = Hull; }
		if (AimT >= 2.4f)
		{
			const float dHull = FRotator::NormalizeAxis(Hull - AimHull0b);
			const float Exp = float(AimInj) * FSens;
			Row(FMath::Abs(dHull - Exp) <= 5.f && FMath::Abs(Rel) <= 3.f,
			    FString::Printf(TEXT("離す（船体がその向きへ向き直る = xgear.CCFreeLookReturn 2・照準へ舵・B で止まって）: 自由アングルで %+.1f°（入れたカウント × 感度）→ 離してから 1.4 秒で船体 %+.1f°（±5°）・カメラ − 船首 %+.1f°（3° 以内 = 視点はそのまま・船体が追い付く）"),
			                    Exp, dHull, Rel));''', name="s14")
# ---- 段 16 ----
s = rep(s, '''				AimSub = 2; AimT = 0.f;
				AimFlickTarget = Hull + 30.f; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();
				AimFlickEst = FMath::Loge(30.f / 2.f) * A.SteerDeg / FMath::Max(P->Move->DesignYawRateDeg(AimFlickV), 1.f) + P->Move->RudderLagS;''',
        '''				AimSub = 2; AimT = 0.f;
				AimFlickBase = Hull; AimInj = 0.0; AimFlickTarget = Hull; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();''', name="s16a")
s = rep(s, '''			if (AimT < 0.05f) { const double CX = Sign * (30.0 / FMath::Max(Sens, 1e-4f)) / 0.05 * Dt; AimInject(EKeys::MouseX, CX, Dt); }
			const float Err = FRotator::NormalizeAxis(AimFlickTarget - Hull);   // 振った向きに残っている角（行き過ぎると符号が変わる）''',
        '''			if (AimT < 0.05f) { const double CX = Sign * (30.0 / FMath::Max(Sens, 1e-4f)) / 0.05 * Dt; AimInject(EKeys::MouseX, CX, Dt); AimInj += CX; }
			AimFlickTarget = AimFlickBase + float(AimInj) * Sens;                // 🔴 実際に振った角（入れたカウント × 感度）。名目の 30° で測らない
			const float Err = FRotator::NormalizeAxis(AimFlickTarget - Hull);   // 振った向きに残っている角（行き過ぎると符号が変わる）''', name="s16b")
s = rep(s, '''			if (AimT >= 1.0f)
			{
				Row(AimFlickSettle >= 0.f && AimFlickSettle <= 2.f * AimFlickEst && AimFlickOver <= 3.f && Walls == 0,
				    FString::Printf(TEXT("照準へ舵の芯（挙動の組 %d「%s」・%s へ 30° 振る・速さ %.1f m/s）: 船体が向き直る（残り 2° の内）まで %.2f 秒（見積もり = ln(30÷2) × 舵いっぱいの角 %.0f° ÷ 舵の利き %.0f°/s + 舵の遅れ %.2f s = %.2f 秒・2 倍以内）・行き過ぎ %.2f°（3° 以内）・壁 %d 回（0 が条件）"),
				                    HandIdx(), Hand().Name, AimSub == 2 ? TEXT("右") : TEXT("左"), AimFlickV, AimFlickSettle, A.SteerDeg,
				                    P->Move->DesignYawRateDeg(AimFlickV), P->Move->RudderLagS, AimFlickEst, AimFlickOver, Walls));
				if (AimSub == 2)
				{
					AimSub = 3; AimT = 0.f;
					AimFlickTarget -= 30.f; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();
					AimFlickEst = FMath::Loge(30.f / 2.f) * A.SteerDeg / FMath::Max(P->Move->DesignYawRateDeg(AimFlickV), 1.f) + P->Move->RudderLagS;
				}
				else { AimSub = 4; AimT = 0.f; }
			}''', '''			if (AimT >= 1.0f)
			{
				const float Dl = FMath::Abs(float(AimInj) * Sens);
				AimFlickEst = FMath::Loge(FMath::Max(Dl, 2.01f) / 2.f) * A.SteerDeg / FMath::Max(P->Move->DesignYawRateDeg(AimFlickV), 1.f) + P->Move->RudderLagS;
				Row(AimFlickSettle >= 0.f && AimFlickSettle <= 2.f * AimFlickEst && AimFlickOver <= 3.f && Walls == 0,
				    FString::Printf(TEXT("照準へ舵の芯（挙動の組 %d「%s」・%s へ %.1f° 振る = 入れたカウント %.0f × 感度・速さ %.1f m/s）: 船体が向き直る（残り 2° の内）まで %.2f 秒（見積もり = ln(%.1f÷2) × 舵いっぱいの角 %.0f° ÷ 舵の利き %.0f°/s + 舵の遅れ %.2f s = %.2f 秒・2 倍以内）・行き過ぎ %.2f°（3° 以内）・壁 %d 回（0 が条件）"),
				                    HandIdx(), Hand().Name, AimSub == 2 ? TEXT("右") : TEXT("左"), Dl, FMath::Abs(AimInj), AimFlickV, AimFlickSettle, Dl, A.SteerDeg,
				                    P->Move->DesignYawRateDeg(AimFlickV), P->Move->RudderLagS, AimFlickEst, AimFlickOver, Walls));
				if (AimSub == 2)
				{
					AimSub = 3; AimT = 0.f;
					AimFlickBase = AimFlickTarget; AimInj = 0.0; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();
				}
				else { AimSub = 4; AimT = 0.f; }
			}''', name="s16c")
wr(P, s, crlf)
print("ok")
