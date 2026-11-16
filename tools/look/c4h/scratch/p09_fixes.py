# -*- coding: utf-8 -*-
# C-4H p09: 1 本目のランで見つけた 4 つ
#  (1) 旋回で速さを保てない（ASSAULT・OPERATOR の最高速の点 = 実測 3.97m ÷ 式 6.72m）= 横すべりが食う速さ ω²v/グリップ が加速を超えた → グリップ 5/6/7 → 7/10/16
#  (2) 保持: 船首が照準を横切ると付き直して視点が船体に引きずられた → 付き直す条件に「船体が回っていない」を足す
#  (3) マウスの入力はエンジンの平滑化（bEnableMouseSmoothing）を通る前の生のカウントを読む（上下で入れた 239 → 受け取った 203 = 止めた後も値が続く・欠ける）
#  (4) エイムのリグ: 押すフレームと離すフレームを分ける（同じフレームに押しと離しを入れるとキーが押されたまま残る）+ 上下のカウントの行
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCTuning.h")
s = rep(s, "135.f, 3.0f, 0.25f, 0.40f, 0.14f, 5.f, 1.00f,", "135.f, 3.0f, 0.25f, 0.40f, 0.14f,  7.f, 1.00f,")
s = rep(s, "170.f, 3.0f, 0.45f, 0.35f, 0.10f, 6.f, 1.25f,", "170.f, 3.0f, 0.45f, 0.35f, 0.10f, 10.f, 1.25f,")
s = rep(s, "205.f, 2.5f, 0.70f, 0.30f, 0.08f, 7.f, 1.50f,", "205.f, 2.5f, 0.70f, 0.30f, 0.08f, 16.f, 1.50f,")
s = rep(s, '''	//     最高速を超えた速さ（ブーストの後）は OverBleed m/s² で最高速へ戻る（前の作り = ブレーキの率で落ちる）
''', '''	//     最高速を超えた速さ（ブーストの後）は OverBleed m/s² で最高速へ戻る（前の作り = ブレーキの率で落ちる）
	//     🔴 グリップの決め方（実走 a2）: 舵いっぱいの旋回は、横すべりが 1 秒あたり ω² × 速さ ÷ グリップ の速さを食う。これが加速を超えると速さを保てず、
	//        「最高速の旋回半径」が決まらない（グリップ 6 の ASSAULT = 式 6.72m に対して 3.97m・速さ 16.9 → 11.5 m/s）。
	//        → いちばん速い役割（ASSAULT）で 食う速さ ≤ 加速の 8 割 になるグリップ: 組 1 = 7 / 組 2 = 10 / 組 3 = 16（横すべりの角 = atan(ω ÷ グリップ) = 14° / 13° / 11°・組 0 は 20°）
''')
s = rep(s, '''	//   FollowTau = 照準の角がマウスに追い付く時定数 s（0 = 遅れなし）。船首に付いている間の船体への追従は CamRotLagSpeed のまま。''',
 '''	//   FollowTau = 照準の角がマウスに追い付く時定数 s（0 = 遅れなし）。船首に付いている間の船体への追従は CamRotLagSpeed のまま。
	//   🔴 マウスは生のカウントを読む（UPlayerInput::GetRawKeyValue）。エンジンの軸の感度・画角の倍率・平滑化（bEnableMouseSmoothing = 止めた後も値が続く）を通さない''')
s = rep(s, '''	constexpr float AimArmPitchMaxDeg = 2.f;''', '''	constexpr float AimRelockCalmDps = 10.f;   // 保持: 付き直すのは船体の舵の利きがこれ未満の間だけ（船首が照準を横切っただけでは付き直さない）
	constexpr float AimArmPitchMaxDeg = 2.f;''')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCPawn.cpp")
a0 = s.index("		PC->GetInputMouseDelta(MX, MY);\n")
a1 = s.index("		const bool bMMB = PC->IsInputKeyDown(EKeys::MiddleMouseButton);")
s = s[:a0] + '''		// 🔴 生のカウントを読む: GetInputMouseDelta は「軸の感度 × 画角の倍率」を掛け、平滑化（bEnableMouseSmoothing）を通した値 =
		//    止めた後も値が続き、入れた量と合わない（実走 a2: 上下に 239 カウント入れて 203 を受け取った）。視点が定まらない元を入口で断つ
		if (PC->PlayerInput)
		{
			MX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);
			MY = PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);
		}
''' + s[a1:]
s = rep(s, '''	if (bMoved)
	{
		AimInX += MX; AimInY += MY; ++AimInFrames;
		AimIdleT = 0.f;
	}
	else
	{
		AimIdleT += Dt;
	}
''', '''	if (bMoved)
	{
		AimInX += MX; AimInY += MY; ++AimInFrames;
		AimIdleT = 0.f;
	}
	else if (Move && FMath::Abs(Move->YawRateDeg) >= AimRelockCalmDps)
	{
		AimIdleT = 0.f;      // 船体が回っている間は「止まっている」に数えない（保持の付き直しの条件）
	}
	else
	{
		AimIdleT += Dt;
	}
''')
s = rep(s, '''			// 照準が船首の近くへ戻り、マウスが止まっている = 船首に付き直す（角はそのまま持つ = 視点は跳ばない・滑らない）''',
           '''			// 照準が船首の近くにあり、マウスも船体の向きも RelockIdleSec 止まっている = 船首に付き直す（角はそのまま持つ = 視点は跳ばない・滑らない）''')
s = rep(s, '#include "GameFramework/InputSettings.h"\n#include "Camera/PlayerCameraManager.h"\n', '')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''		KeyInject(EKeys::SpaceBar, false);
		KeyInject(EKeys::W, true); KeyInject(EKeys::D, true);
		const float H = P->GetActorRotation().Yaw;''', '''		// 🔴 押すフレームと離すフレームを分ける（同じフレームに押しと離しを入れると、キーは押されたまま残る = 実走 a2 で D が残り船体が回り続けた）
		if (AimT < 0.7f) { KeyInject(EKeys::SpaceBar, false); KeyInject(EKeys::W, true); KeyInject(EKeys::D, true); }
		const float H = P->GetActorRotation().Yaw;''')
s = rep(s, '''	case 4:   // 止める 1.0 秒 → 上へ 600 カウント/秒 × 0.4 秒 → 0.8 秒待つ
		KeyInject(EKeys::SpaceBar, true);
		if (AimT < 1.0f) { AimA0 = P->ViewPitch; AimInj = 0.0; }''', '''	case 4:   // 止める 1.0 秒 → 上へ 600 カウント/秒 × 0.4 秒 → 0.8 秒待つ
		KeyInject(EKeys::SpaceBar, true);
		if (AimT < 1.0f) { AimA0 = P->ViewPitch; AimInj = 0.0; AimIn0 = P->AimInY; }''')
s = rep(s, '''			const float Exp = float(AimInj) * Sens * A.PitchK;
			Row(FMath::Abs((P->ViewPitch - AimA0) - Exp)''', '''			const float Exp = float(AimInj) * Sens * A.PitchK;
			Row(FMath::Abs(float(P->AimInY - AimIn0) - float(AimInj)) <= FMath::Max(1.0f, 0.02f * float(AimInj)),
			    FString::Printf(TEXT("上下のカウント: 入れた %.1f → 機体が受け取った %.1f（差 2%% 以内）"), AimInj, P->AimInY - AimIn0));
			Row(FMath::Abs((P->ViewPitch - AimA0) - Exp)''')
s = rep(s, '''FString::Printf(TEXT("カウント: 入れた %.1f → 機体が受け取った %.1f（差 2%% 以内が条件 = 軸の感度と画角の倍率の割り戻しが合っている）"), AimA0, Got));''',
           '''FString::Printf(TEXT("左右のカウント: 入れた %.1f → 機体が受け取った %.1f（差 2%% 以内が条件 = 生のカウントが欠けずに届く）"), AimA0, Got));''')
wr(P, s, crlf)
print("ok")
