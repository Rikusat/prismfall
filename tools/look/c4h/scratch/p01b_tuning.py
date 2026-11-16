# -*- coding: utf-8 -*-
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCTuning.h")
s = rep(s, '''{ TEXT("0 前（C-4H の前）"),  10.0f,  4.f,  6.f, 2.0f,  6.f, 0.35f, 0.55f,   90.f, 3.0f, 0.00f, 0.45f, 0.25f, 3.f, 1.00f,   1.00f, 1.0f, 1.00f, 0.0f, 1.f, 0.0f, 1.00f },''',
 '''{ TEXT("0 前（C-4H の前）"),  VMax100, Acc100, BrakeAcc, CoastAcc, BrakeAcc, RevRatio, IdleFwdK,   Omega0Deg100, RudderVRef, 0.00f, RudderKV, RudderLagSec, GripPerSec, 1.00f,   1.00f, 1.0f, 1.00f, 0.0f, 1.f, 0.0f, 1.00f },   // 🔴 上の表の定数そのもの（書き写さない）''')
s = rep(s, '''	//   SensDeg = マウスの入力 1（PlayerController::GetInputMouseDelta の 1）あたりの角 °。PitchK = 上下 ÷ 左右。''',
 '''	//   SensDeg = マウスの 1 カウントあたりの角 °（エンジンの軸の感度と画角の倍率は機体が割り戻す = 画角が変わっても同じ）。PitchK = 上下 ÷ 左右。
	//     0.06 °/カウント = 800dpi で 19cm 動かして 1 周（360°）''')
s = rep(s, '1, 0.10f, 0.7f, 0.08f, 150.f', '1, 0.045f, 0.7f, 0.08f, 150.f')
s = rep(s, '2, 0.14f, 0.7f, 0.04f, 150.f', '2, 0.060f, 0.7f, 0.04f, 150.f')
s = rep(s, '3, 0.18f, 0.7f, 0.00f, 150.f', '3, 0.080f, 0.7f, 0.00f, 150.f')
wr(P, s, crlf)
print("ok")
