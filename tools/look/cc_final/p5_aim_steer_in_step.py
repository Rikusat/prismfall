# -*- coding: utf-8 -*-
"""完成フェーズ 段 1 ②-2（docs/86 §3-2）:
   ① 「照準へ舵」の変換（狙う向き → 舵）を機体のフレームの外から、運動の刻みの中へ（入力 = 狙う向きの世界のヨー・舵いっぱいの角。式は同じ = キーの舵 + 角の差 ÷ 舵いっぱいの角）
   ② 最高速のリグ = 0.5 秒の窓の移動距離を「刻みの時間」（刻みの数 × 固定の刻み）で割る（フレームの時間で割ると、刻みで動く位置を 1 刻み多く数える = +1.2% と出た = S1-3）
   ③ 仮配置の編成: チーム B の 4 機目をジャマーに（A・D・S・J）= ロールは 1 チームで被らない（Ric 2026-11-19）+ いちばん幅の広い機体が盤面 B の周回を走る（持ち越し）"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	bool bHeadingLock = false;     // 🔴 C-4H 段 2: 自由アングル（Shift）= 進行方向を固定（舵の入力を全部 無視し、回っていた分もその場で止める）\n",
     "	bool bHeadingLock = false;     // 🔴 C-4H 段 2: 自由アングル（Shift）= 進行方向を固定（舵の入力を全部 無視し、回っていた分もその場で止める）\n"
     "	// 🔴 完成フェーズ 段 1（docs/86 §3-2）: 照準へ舵 = 入力は「狙う向き（世界のヨー）」。舵への変換は刻みの中（今の船体の向きとの差 ÷ 舵いっぱいの角）\n"
     "	bool bAimSteer = false;\n"
     "	float AimWorldYawDeg = 0.f;\n"
     "	float AimSteerFullDeg = 30.f;  // 舵いっぱいになる角（エイムの組の SteerDeg）\n"
     "	float SteerOut = 0.f;          // 直近の刻みで実際に効いた舵（キー + 照準）= 表示と記録\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("		const float WCmd = FMath::Clamp(Steer, -1.f, 1.f) * WFull * ((VF >= (bLegacy ? 0.f : -0.2f)) ? 1.f : -1.f);\n",
     "		float SteerEff = FMath::Clamp(Steer, -1.f, 1.f);\n"
     "		if (bAimSteer && !bHeadingLock && AimSteerFullDeg > 0.f)\n"
     "		{\n"
     "			SteerEff = FMath::Clamp(SteerEff + FMath::FindDeltaAngleDegrees(Rot.Yaw, AimWorldYawDeg) / AimSteerFullDeg, -1.f, 1.f);   // 🔴 完成フェーズ 段 1: 照準へ舵（刻みの中）\n"
     "		}\n"
     "		SteerOut = SteerEff;\n"
     "		const float WCmd = SteerEff * WFull * ((VF >= (bLegacy ? 0.f : -0.2f)) ? 1.f : -1.f);\n"),
    ("	Steer = 0.f;\n", "	Steer = 0.f;\n	bAimSteer = false;\n	SteerOut = 0.f;\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	Move->Steer = Steer;\n	Move->bBrake = bBrake;\n	Move->bBoost = bBoost;\n}\n",
     "	Move->Steer = Steer;\n	Move->bBrake = bBrake;\n	Move->bBoost = bBoost;\n	Move->bAimSteer = false;   // 🔴 完成フェーズ 段 1: 照準へ舵は PollInput が後から入れる（リグの SetDrive は舵をそのまま）\n}\n"),
    ("		if (GM && GM->Aim().Mode == 3 && GM->Aim().SteerDeg > 0.f)\n		{\n			St = FMath::Clamp(St + AimYawOffDeg / GM->Aim().SteerDeg, -1.f, 1.f);\n		}\n	}\n	if (Move) { Move->bHeadingLock = bLock; }\n	SetDrive(T, St, bBr, bBoostKey);\n",
     "	}\n	if (Move) { Move->bHeadingLock = bLock; }\n	SetDrive(T, St, bBr, bBoostKey);\n"
     "	// エイムの組「照準へ舵」: 船体が照準の向きへ舵を切る（A / D はその上乗せ）。🔴 完成フェーズ 段 1: 変換は運動の刻みの中（docs/86 §3-2）= ここは狙う向きを渡すだけ\n"
     "	if (Move && !bLock && GM && GM->Aim().Mode == 3 && GM->Aim().SteerDeg > 0.f)\n"
     "	{\n"
     "		Move->bAimSteer = true;\n"
     "		Move->AimWorldYawDeg = Hull->GetComponentRotation().Yaw + AimYawOffDeg;\n"
     "		Move->AimSteerFullDeg = GM->Aim().SteerDeg;\n"
     "	}\n"),
    ("Move->YawRateDeg, Move->Throttle, Move->Steer, Move->bBrake ? 1 : 0,", "Move->YawRateDeg, Move->Throttle, Move->SteerOut, Move->bBrake ? 1 : 0,"),
])
fix(os.path.join(X, "XGearCCGameMode.h"), [
    ("	float RigYaw0 = 0.f, RigBody0 = 0.f, RigVMaxSeen = 0.f, RigT95 = -1.f;\n",
     "	float RigYaw0 = 0.f, RigBody0 = 0.f, RigVMaxSeen = 0.f, RigT95 = -1.f;\n	int64 RigStep0 = 0;   // 🔴 完成フェーズ 段 1: 最高速の窓の始めの刻みの番号（刻みの時間で割る）\n"),
])
fix(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("			RigP0 = P->MapXY(); RigPrevP = RigP0; RigPrevT = 0.f; RigVMaxSeen = 0.f; RigT95 = -1.f;\n",
     "			RigP0 = P->MapXY(); RigPrevP = RigP0; RigPrevT = 0.f; RigVMaxSeen = 0.f; RigT95 = -1.f;\n			RigStep0 = P->Move->SimSteps;\n"),
    ("				const float V = FVector2D::Distance(RigPrevP, Pos) / RigLogT;   // 0.5 秒で実際に動いた距離から\n"
     "				RigVMaxSeen = FMath::Max(RigVMaxSeen, V);\n"
     "				RigPrevP = Pos; RigLogT = 0.f;\n",
     "				// 🔴 完成フェーズ 段 1: 固定の刻みでは位置が刻みで動く = 窓の時間は「刻みの数 × 固定の刻み」（フレームの時間で割ると 1 刻みぶん多く数える = +1.2%）\n"
     "				const float WinT = (P->Move->FixedDt > 0.f) ? float(P->Move->SimSteps - RigStep0) * P->Move->FixedDt : RigLogT;\n"
     "				const float V = (WinT > 0.f) ? FVector2D::Distance(RigPrevP, Pos) / WinT : 0.f;   // 0.5 秒で実際に動いた距離から\n"
     "				RigVMaxSeen = FMath::Max(RigVMaxSeen, V);\n"
     "				RigPrevP = Pos; RigLogT = 0.f; RigStep0 = P->Move->SimSteps;\n"),
    ("	static const int32 Comp4[] = { 0, 1, 2, 3 };\n",
     "	static const int32 Comp4[] = { 0, 1, 2, 3 };\n	static const int32 Comp4B[] = { 0, 1, 2, 4 };   // 🔴 完成フェーズ: チーム B = A・D・S・J（ロールは 1 チームで被らない・どこかにジャマー = docs/89 §13.1）\n"),
    ("		D->RoleIdx = (TeamN == 4) ? Comp4[i % UE_ARRAY_COUNT(Comp4)] : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n",
     "		D->RoleIdx = (TeamN == 4) ? ((S.Team == 1) ? Comp4B[i % UE_ARRAY_COUNT(Comp4B)] : Comp4[i % UE_ARRAY_COUNT(Comp4)]) : Comp5[i % UE_ARRAY_COUNT(Comp5)];\n"),
    ("TeamN == 4 ? TEXT(\"各ロール 1 機（A・D・S・O）\") : TEXT(\"A2 D1 S1 O1（前）\"));",
     "TeamN == 4 ? TEXT(\"被らない 4 機（チーム A = A・D・S・O / チーム B = A・D・S・J）\") : TEXT(\"A2 D1 S1 O1（前）\"));"),
])
print("ok p5")
