# -*- coding: utf-8 -*-
# C-4H 段 2 p29（批評の後）: エイムの組 0（= 前・ride 0）には自由アングルが無い
#   ① 実キーのリグの固定の行に組 0 の枝（CHK_BOOST が挙動の組 0 に枝を持つのと同じ形）= 前の組の基準のラン（run1.sh a9 0）が 24 / 25 にならない
#   ② HUD の自由アングルの行: 組 0 のときは「無い = Shift は何もしない」と出す（案内の文と食い違わない）
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''			const float dYaw = FRotator::NormalizeAxis(P->MapYawDeg() - KeyYaw0);
			const int32 Wn = P->Move->WallHits - KeyWall0;
			bOk = FMath::Abs(W) <= 0.5f''', '''			const float dYaw = FRotator::NormalizeAxis(P->MapYawDeg() - KeyYaw0);
			const int32 Wn = P->Move->WallHits - KeyWall0;
			if (Aim().Mode == 0)
			{
				// エイムの組 0（= 前）には自由アングルが無い = Shift は何もしない（D で舵が切れる・固定 0・加速しない）
				bOk = W > 5.f && !P->IsFreeLookLocked() && !P->Move->bHeadingLock && V <= 1.02f * VMax && Wn == 0;
				Got = FString::Printf(TEXT("エイムの組 0 = 自由アングル無し（前の組）: Shift は何もしない = 舵の利き %+.2f°/s（D で右 = 5 超が条件）・固定 %d・前後の速さ %.2f m/s（最高速 %.2f の 1.02 倍以下）・壁 %d 回（0 が条件）"),
				                      W, P->Move->bHeadingLock ? 1 : 0, V, VMax, Wn);
				break;
			}
			bOk = FMath::Abs(W) <= 0.5f''', name="g")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCHUD.cpp")
s = rep(s, '''	Put(FString::Printf(TEXT("自由アングル（Shift）: %s ・ 離したとき %s ・ 数 = %s（感度 %.3f °/カウント）｜ いま %s"),
	                    GM->FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), AXGearCCGameMode::FreeLookReturnName(GM->FreeLookReturn()),
	                    GM->FreeLookNums() == 1 ? TEXT("照準と同じ") : TEXT("保持の組"), GM->FreeLookSens(), Me->FreeLookStateName()), Txt);''',
        '''	if (GM->Aim().Mode == 0)
	{
		Put(TEXT("自由アングル（Shift）: エイムの組 0（前）には無い = Shift は何もしない"), Txt);
	}
	else
	{
		Put(FString::Printf(TEXT("自由アングル（Shift）: %s ・ 離したとき %s ・ 数 = %s（感度 %.3f °/カウント）｜ いま %s"),
		                    GM->FreeLookToggle() == 1 ? TEXT("切り替え") : TEXT("押している間"), AXGearCCGameMode::FreeLookReturnName(GM->FreeLookReturn()),
		                    GM->FreeLookNums() == 1 ? TEXT("照準と同じ") : TEXT("保持の組"), GM->FreeLookSens(), Me->FreeLookStateName()), Txt);
	}''', name="u")
wr(P, s, crlf)
print("ok")
