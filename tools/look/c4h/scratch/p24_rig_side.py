# -*- coding: utf-8 -*-
# C-4H 段 2 p24: 横へ動く段の向き（2 本目 g_a9_2 の外れ 5 行 = 全部 壁）
#   実走の軌跡: 北向きで A（左）= 地図の西 = 近い壁（x −183.3 で止まった・置き場 x −178 から 約 5m）/ D（右）= 東 = 遠い壁（x −165・約 13m）
#   ① 段 11: 舵が戻るかは D で測り、測ったらすぐ止める（横へ 3m ほど）
#   ② 段 16: 先に右（東）へ振り、次に左で戻す
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''	// 走りながら測る段の置き場 = 裏道（幅 18m・長さ 148m のまっすぐ）の西寄りから北向き（実キーのリグと同じ所）。
	// 🔴 西の壁まで 約 4m・東の壁まで 約 14m（実キーのリグの実走で東の壁 = x −165 に当たった）= 横へ動く段は東（北向きの左）へ振る''',
        '''	// 走りながら測る段の置き場 = 裏道（幅 18m・長さ 148m のまっすぐ）の西寄りから北向き（実キーのリグと同じ所）。
	// 🔴 実走の軌跡（段 2 の 2 本目）: 北向きで A（左・ヨー −）= 地図の西 = 近い壁（x −183.3 で止まった = 置き場から 約 5m）/
	//    D（右・ヨー +）= 東 = 遠い壁（x −165・約 13m）。横へ動く段は右（東）へ振る''', name="c0")
s = rep(s, '''	case 11:  // 離す（なめらか = 既定）: カメラが戻り切るまでの秒 ＋ 🔴 舵はすぐ返る（離した直後 0.2 秒 A = 北向きの左 = 東へ）
	{
		KW = true;
		KA = (AimT < 0.2f);
		if (AimT < 0.25f && P->FreeLook == AXGearCCPawn::EFreeLook::Return)
		{
			AimRetDuring = true;
			AimRetRate = FMath::Min(AimRetRate, P->Move->YawRateDeg);
		}''', '''	case 11:  // 離す（なめらか = 既定）: カメラが戻り切るまでの秒 ＋ 🔴 舵はすぐ返る（離した直後 0.2 秒 D = 北向きの右 = 東 = 遠い壁の側）→ 測ったら止める
	{
		KW = (AimT < 0.25f);
		KD = (AimT < 0.2f);
		KB = (AimT >= 0.3f);
		if (AimT < 0.25f && P->FreeLook == AXGearCCPawn::EFreeLook::Return)
		{
			AimRetDuring = true;
			AimRetRate = FMath::Max(AimRetRate, P->Move->YawRateDeg);
		}''', name="c1")
s = rep(s, '''			Row(AimSub == 1 && Sec >= 0.5f * Est && Sec <= 1.5f * Est + 0.1f && FMath::Abs(Rel) <= 1.0f && AimRetDuring && AimRetRate <= -30.f && Walls == 0,
			    FString::Printf(TEXT("離す（なめらか・既定）: カメラが船首へ戻り切るまで %.2f 秒（式 = 時定数 %.2f × ln(%.0f° ÷ %.0f°) = %.2f 秒・0.5〜1.5 倍 + 0.1）・戻った後 カメラ − 船首 %+.2f° ｜ 🔴 舵はすぐ返る: 離した直後 0.2 秒の A で 舵の利き %+.1f°/s（カメラが戻っている間 %d に −30 °/s より左 = カメラを待たない）・壁 %d 回"),''',
        '''			Row(AimSub == 1 && Sec >= 0.5f * Est && Sec <= 1.5f * Est + 0.1f && FMath::Abs(Rel) <= 1.0f && AimRetDuring && AimRetRate >= 30.f && Walls == 0,
			    FString::Printf(TEXT("離す（なめらか・既定）: カメラが船首へ戻り切るまで %.2f 秒（式 = 時定数 %.2f × ln(%.0f° ÷ %.0f°) = %.2f 秒・0.5〜1.5 倍 + 0.1）・戻った後 カメラ − 船首 %+.2f° ｜ 🔴 舵はすぐ返る: 離した直後 0.2 秒の D で 舵の利き %+.1f°/s（カメラが戻っている間 %d に +30 °/s より右 = カメラを待たない）・壁 %d 回（0 が条件）"),''', name="c2")
s = rep(s, '''	case 16:  // 照準へ舵の芯: 走りながらマウスで 30° 振る → 船体が向き直る秒・行き過ぎ（既定の挙動の組 → 挙動 3）。🔴 先に左（東 = 壁まで遠い側）へ振り、次に右で戻す''',
        '''	case 16:  // 照準へ舵の芯: 走りながらマウスで 30° 振る → 船体が向き直る秒・行き過ぎ（既定の挙動の組 → 挙動 3）。🔴 先に右（東 = 壁まで遠い側）へ振り、次に左で戻す''', name="c3")
s = rep(s, '''				AimSub = 2; AimT = 0.f;
				AimFlickTarget = Hull - 30.f; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();''',
        '''				AimSub = 2; AimT = 0.f;
				AimFlickTarget = Hull + 30.f; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();''', name="c4")
s = rep(s, '''			// 2 = 左へ 30°（北向きの左 = 東 = 壁まで遠い側）/ 3 = 右へ 30°（元の向きへ）
			const float Sign = (AimSub == 2) ? -1.f : 1.f;''',
        '''			// 2 = 右へ 30°（北向きの右 = 東 = 壁まで遠い側）/ 3 = 左へ 30°（元の向きへ）
			const float Sign = (AimSub == 2) ? 1.f : -1.f;''', name="c5")
s = rep(s, '''				                    HandIdx(), Hand().Name, AimSub == 2 ? TEXT("左") : TEXT("右"), AimFlickV, AimFlickSettle, A.SteerDeg,''',
        '''				                    HandIdx(), Hand().Name, AimSub == 2 ? TEXT("右") : TEXT("左"), AimFlickV, AimFlickSettle, A.SteerDeg,''', name="c6")
s = rep(s, '''					AimSub = 3; AimT = 0.f;
					AimFlickTarget += 30.f; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();''',
        '''					AimSub = 3; AimT = 0.f;
					AimFlickTarget -= 30.f; AimFlickOver = 0.f; AimFlickSettle = -1.f; AimFlickV = P->SpeedMps();''', name="c7")
wr(P, s, crlf)
print("ok")
