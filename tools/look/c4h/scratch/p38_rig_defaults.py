# -*- coding: utf-8 -*-
# C-4H 段 3 p38: 盤面 A の全段 1 本目（build26）の外れ 2 行 = 段 3 の既定の変更にリグが付いて来ていなかった
#   ① 実キーの H（盤面 A = 落とし口が無い）: 「位置が変わらない」で測った = 実キーの段は入力の道（PollInput）= アイドリング前進で 4.9m 動く
#      → 「何もしない」は H の受け手が数えた「何もしなかった回数」で測る（+ 置き直しの跳び = 10m 以上 が無い）
#   ② エイムのリグの「離す（なめらか・既定）」: 既定の戻り方が 2（船体が向き直る）になった = 段 10 から 11 は戻り方 1 を明示する（すぐ・向き直るの段と同じ形）
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	int32 HatchKeyIdx = 0, HatchKeyPend = -1;   // 🔴 段 3: H キー（落とし口の練習）= 次の口・置くのを待っている口''',
        '''	int32 HatchKeyIdx = 0, HatchKeyPend = -1;   // 🔴 段 3: H キー（落とし口の練習）= 次の口・置くのを待っている口
	int32 HatchKeyNoop = 0, KeyHatchNoop0 = 0;  // 落とし口が無い盤面で H を受けて何もしなかった回数（実キーのリグの証人）''', name="h")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 落とし口が無い盤面（何もしない）"));''',
        '''				++HatchKeyNoop;
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 落とし口が無い盤面（何もしない・%d 回目）"), HatchKeyNoop);''', name="c0")
s = rep(s, '''		KeyYaw0 = P->MapYawDeg(); KeyWall0 = P->Move->WallHits; KeyPos0 = P->MapXY();''',
        '''		KeyYaw0 = P->MapYawDeg(); KeyWall0 = P->Move->WallHits; KeyPos0 = P->MapXY(); KeyHatchNoop0 = HatchKeyNoop;''', name="c1")
s = rep(s, '''			const float Mv = FVector2D::Distance(P->MapXY(), KeyPos0);
			bEff = (XGearCCExt::NumHatches() == 0) ? (Mv < 1.f) : (XGearCCExt::BridgeCmd() == 1);
			Got = (XGearCCExt::NumHatches() == 0) ? FString::Printf(TEXT("落とし口が無い盤面 = 何もしない（位置の変化 %.2fm・1m 未満が条件）"), Mv)
			                                      : FString::Printf(TEXT("可動橋 = %d（1 = 倒れた姿が条件）"), XGearCCExt::BridgeCmd());''',
        '''			// 🔴 p38: 実キーの段は入力の道 = アイドリング前進で動く（1 本目 4.9m）= 位置では測らない。H の受け手の「何もしなかった」回数 + 置き直しの跳び（10m 以上）が無い
			const float Mv = FVector2D::Distance(P->MapXY(), KeyPos0);
			const int32 Noop = HatchKeyNoop - KeyHatchNoop0;
			bEff = (XGearCCExt::NumHatches() == 0) ? (Noop == 1 && Mv < 10.f) : (XGearCCExt::BridgeCmd() == 1);
			Got = (XGearCCExt::NumHatches() == 0) ? FString::Printf(TEXT("落とし口が無い盤面 = 何もしない（受け手の「何もしなかった」%d 回 = 1 が条件・位置の変化 %.1fm = アイドリング前進のぶん・10m 未満 = 置き直しの跳びが無い）"), Noop, Mv)
			                                      : FString::Printf(TEXT("可動橋 = %d（1 = 倒れた姿が条件）"), XGearCCExt::BridgeCmd());''', name="c2")
s = rep(s, '''		if (AimSub == 0) { AimSub = 1; P->FreeLookReturnSec = -1.f; }   // 前の段（実キーのリグ）の戻りの秒を読まない''',
        '''		if (AimSub == 0) { AimSub = 1; P->FreeLookReturnSec = -1.f; GXGearCCFreeLookReturn = 1; }   // 前の段（実キーのリグ）の戻りの秒を読まない・🔴 段 3: 既定は向き直る（2）= ここは「なめらか」を明示''', name="c3")
s = rep(s, '''TEXT("離す（なめらか・既定）: カメラが船首へ戻り切るまで''', '''TEXT("離す（なめらか = xgear.CCFreeLookReturn 1）: カメラが船首へ戻り切るまで''', name="c4")
s = rep(s, '''			                    Sec, FreeLookReturnTau(), FMath::Abs(AimRetRel0), FreeLookDoneDeg, Est, Rel, AimRetRate, AimRetDuring ? 1 : 0, Walls));
			Next();''', '''			                    Sec, FreeLookReturnTau(), FMath::Abs(AimRetRel0), FreeLookDoneDeg, Est, Rel, AimRetRate, AimRetDuring ? 1 : 0, Walls));
			GXGearCCFreeLookReturn = -1;
			Next();''', name="c5")
wr(P, s, crlf)
print("ok")
