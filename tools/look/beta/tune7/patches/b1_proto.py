# -*- coding: utf-8 -*-
# tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作。口 xgear.CCProto（既定 0 = 今の操作のまま）。人が乗る手元の自機だけ（網の役 = Local・bot・分身・リグの機体は入らない）。
#   運動（XGearCCMovement）: 前の式には触らない = StepOnce に枝を 2 行足すだけ（口が切 = 偽の bool を 1 つ読むだけ）。新しい物理は別の関数（FORCENOINLINE）。
#     ProtoGround = 牛歩・W の加速・Ctrl のブレーキ・Space の「後ろから押す力 + 滑り」・Shift を離した後の向き直り / ProtoBounce = Space の間の壁の跳ね返り
#     状態の一覧（XGEAR_CC_MOVE_FIELDS）・網の入力・台帳・新しい U の型には何も足さない（Local だけ = 踏み直し・照合が無い）
#   機体（XGearCCPawn）: 口と 3 つの組・キーの読み替え（Ctrl = ブレーキ・B は読まない・牛歩は運動の中）・記録の行 [CC-PROTO]・見た目の浮き・撮るリグ（実キーの口）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

# ════ 運動の欄 ════
s = tp.load("XGearCCMovement.h")
s = tp.ins_before(s, 'struct FFloor { float Z = 0.f; FVector N = FVector::UpVector;', [
    '// ════ 🔴 tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作（xgear.CCProto・既定 切）。人が乗る手元の自機だけ = 機体が毎フレーム bProto と数を書く（運動は cvar を読まない）。',
    '//    🔴 状態の一覧（XGEAR_CC_MOVE_FIELDS）には入れていない = 網の役 Local の時だけ動く（踏み直し・照合・複製が無い）。オンラインにする時は一覧と網の姿へ足す（報告の設計のメモ）',
    'bool bProto = false;',
    'struct FProtoCfg',
    '{',
    T + 'float IdleMps = 1.5f;      // 無操作の牛歩の速さ m/s',
    T + 'float NormK = 0.70f;       // 通常（W）の最高速 = 役の最高速 × これ',
    T + 'float AccK = 1.f;          // W の加速 = 役の加速 × これ',
    T + 'float ThrustMps2 = 16.f;   // ブースト（Space）= 後ろから押す力 m/s²（船体の向きへ）',
    T + 'float BoostK = 1.15f;      // ブーストの行き着く速さ = 役の最高速 × これ（抗力 = 押す力 ÷ これ）',
    T + 'float SlideGrip = 1.2f;    // ブーストの間の横すべりの収まり /s（小さい = よく滑る・地上は役の組の値のまま）',
    T + 'float BrakeK = 1.f;        // ブレーキ（Ctrl）= 組のブレーキ × これ',
    T + 'float CoastMps2 = 8.f;     // 目標より速い時に落ちる率 m/s²（Space を離した後・W を離した後）',
    T + 'float Bounce = 0.55f;      // 壁の跳ね返り（面へ向かう速さの何倍で戻るか・Space の間だけ）',
    T + 'float BounceMinMps = 1.5f; // これより遅い当たりは跳ね返らない（前の壁の応答）',
    T + 'float BounceCutS = 0.45f;  // 補助 1・4 の窓 秒',
    T + 'float ReturnK = 1.f;       // Shift を離した後 0.6 秒の舵の利きの倍率（向き直りの速さ）',
    T + 'float TurnK = 1.f;         // 舵の利きの倍率（試作の間ずっと）',
    T + 'float SlideCapK = 0.85f;   // 補助 2: 横すべりがブーストの速さ × これ を超えたら収まりを 4 倍に',
    T + 'int32 Assist = 7;          // 補助のビット: 1 跳ね返った直後は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5',
    T + 'bool bBoostFx = true;      // Space の間 bBoosting を立てる = 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）をそのまま出す',
    '};',
    'FProtoCfg Proto;',
    'bool bProtoBoost = false, bProtoPrevLock = false;   // Space で浮いている・前の刻みの Shift',
    'float ProtoBounceT = 0.f, ProtoReturnT = 0.f;       // 跳ね返りの後の窓・Shift を離した後の窓（残り秒）',
    'float ProtoLastBounceMps = 0.f, ProtoPeakSideMps = 0.f;   // 計器: 最後の跳ね返りで戻った速さ・横すべりの最大',
    'int32 ProtoBounces = 0;                              // 計器: 跳ね返った回数',
    'int64 ProtoSteps = 0, ProtoBoostSteps = 0;           // 計器: 試作の式で踏んだ刻み・そのうち Space の刻み',
    'bool ProtoEnter();                                   // この刻みを試作の式で踏むか（踏まない場面 = 動けない・自動着地・飛行・降下・突進・組 0・bot・台本・Local でない）',
    'void ProtoGround(float Dt, float YawDeg, const FVector& Fwd, const FVector& Right, FRotator& NewRot);',
    'bool ProtoBounce(const FVector& N2, float Into);     // 壁: Space の間だけ跳ね返す（true = 跳ね返した = 前の壁の応答を通らない）',
])
tp.save("XGearCCMovement.h", s)

# ════ 運動 ════
s = tp.load("XGearCCMovement.cpp")
PROTO = r'''// ════ 🔴 tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作（xgear.CCProto・既定 切）════
//   StepOnce の前の式には触らない（/fp:fast = 式の並びを変えない）。口が入で、人が乗る手元の自機（bProto = 機体が書く）の時だけ、下の別の関数で踏む。
//   地上（Space なし）: 無操作 = 牛歩 IdleMps・W = 通常の最高速（役の最高速 × NormK）へ加速・S = 後退・Ctrl = ブレーキ。横すべりは役の組のグリップのまま = 今と同じ握り。
//   ブースト（Space の間ずっと・残量なし）: 船体の向きへ一定の力で押され続ける（後ろから押す力）。抗力は速さに比例 = 行き着く速さ = 役の最高速 × BoostK。
//     横すべりの収まりは SlideGrip（小さい）= 向きを変えても進む向きはすぐには変わらない（カーリング・ドリフト）。
//   Shift（進行方向の固定 = 前から在る bHeadingLock）: 押している間 舵は 0。離した後 0.6 秒は舵の利き × ReturnK（向き直りの速さ）。
//   麻痺・ブースト不可・敵のアンカーフィールドは StepOnce の頭で bBoost を落としてある = 地上の式になる。速さの倍率（SpeedK・道・パネル）は VMaxMps に掛かっている。
FORCENOINLINE bool UXGearCCMovement::ProtoEnter()
{
	const bool bOk = !bLegacy && !bFrozen && !bAutoLand && !bFlying && !bDropping && DashT <= 0.f && NetMode == ECCNetMode::Local && !bBotIn && !bScript;
	if (!bOk) { bProtoBoost = false; }
	return bOk;
}

FORCENOINLINE void UXGearCCMovement::ProtoGround(float Dt, float YawDeg, const FVector& Fwd, const FVector& Right, FRotator& NewRot)
{
	const FProtoCfg& P = Proto;
	++ProtoSteps;
	float VF = FVector::DotProduct(Velocity, Fwd) / M2Cm;
	float VR = FVector::DotProduct(Velocity, Right) / M2Cm;
	const float T = FMath::Clamp(Throttle, -1.f, 1.f);
	const float VNorm = VMaxMps * FMath::Clamp(P.NormK, 0.1f, 2.f);
	const float VBoost = FMath::Max(1.f, VMaxMps * FMath::Clamp(P.BoostK, 0.2f, 3.f));
	const bool bBoostNow = bBoost && !bBrake;
	ProtoBounceT = FMath::Max(0.f, ProtoBounceT - Dt);
	ProtoReturnT = FMath::Max(0.f, ProtoReturnT - Dt);
	const bool bBounceWin = ProtoBounceT > 0.f;
	if (bBoostNow)
	{
		++ProtoBoostSteps;
		const float Thr = FMath::Max(0.f, P.ThrustMps2);
		const float Drag = Thr / VBoost;                                  // 行き着く速さで釣り合う抗力 /s
		float Push = Thr * ((T < -0.5f) ? -0.5f : 1.f);                   // S = 後ろへ弱く押す
		if ((P.Assist & 1) != 0 && bBounceWin) { Push = 0.f; }            // 補助 1: 跳ね返った直後は押さない（壁へ押し戻さない = 向きを立て直す間）
		VF += (Push - Drag * VF) * Dt;
		float G = FMath::Max(0.f, P.SlideGrip) + Drag;
		if ((P.Assist & 2) != 0 && FMath::Abs(VR) > P.SlideCapK * VBoost) { G = 4.f * FMath::Max(0.f, P.SlideGrip) + Drag; }   // 補助 2: 滑りすぎの抑え
		VR *= FMath::Exp(-G * Dt);
	}
	else
	{
		float Target, Rate;
		if (bBrake) { Target = 0.f; Rate = BrakeAccMps2 * FMath::Max(0.1f, P.BrakeK); }
		else if (T > 0.01f) { Target = T * VNorm; Rate = (VF < 0.f) ? BrakeAccMps2 : ((VF > Target) ? P.CoastMps2 : AccMps2 * FMath::Max(0.1f, P.AccK)); }
		else if (T < -0.01f) { Target = T * VNorm * RevRatioK; Rate = (VF > 0.f) ? BrakeAccMps2 : AccMps2 * FMath::Max(0.1f, P.AccK); }
		else { Target = FMath::Min(P.IdleMps, VNorm); Rate = (VF < 0.f) ? BrakeAccMps2 : ((VF > Target) ? P.CoastMps2 : AccMps2 * 0.5f); }   // 無操作 = 牛歩
		VF = FMath::FInterpConstantTo(VF, Target, Dt, Rate);
		VR *= FMath::Exp(-Grip() * Dt);
	}
	const bool bFxWas = bBoosting;
	bProtoBoost = bBoostNow;
	bBoosting = bBoostNow && P.bBoostFx;
	if (bBoosting && !bFxWas) { ++BoostStarts; }
	if (bBoosting) { BoostUsedSec += Dt; }
	EnvMps = FMath::Max(VMaxMps, FMath::Sqrt(VF * VF + VR * VR));        // 口を切った時に前の式が跳ばない
	ProtoPeakSideMps = FMath::Max(ProtoPeakSideMps, FMath::Abs(VR));
	// ---- 舵（前と同じ式 + 倍率）----
	float WK = FMath::Clamp(P.TurnK, 0.1f, 4.f);
	if (ProtoReturnT > 0.f) { WK *= FMath::Clamp(P.ReturnK, 0.1f, 4.f); }
	if ((P.Assist & 4) != 0 && bBounceWin) { WK *= 1.5f; }                 // 補助 4: 跳ね返った直後は向きを立て直しやすく
	const float WFull = DesignYawRateDeg(VF, bBrake) * WK;
	float SteerEff = FMath::Clamp(Steer, -1.f, 1.f);
	if (bAimSteer && !bHeadingLock && AimSteerFullDeg > 0.f)
	{
		SteerEff = FMath::Clamp(SteerEff + FMath::FindDeltaAngleDegrees(YawDeg, AimWorldYawDeg) / AimSteerFullDeg, -1.f, 1.f);
	}
	SteerOut = SteerEff;
	const float WCmd = SteerEff * WFull * ((bBoostNow || VF >= -0.2f) ? 1.f : -1.f);   // 滑って後ろ向きに進んでいる間も、舵は照準の向きへ（逆に切らない）
	if (bProtoPrevLock && !bHeadingLock) { ProtoReturnT = 0.6f; }
	bProtoPrevLock = bHeadingLock;
	if (bHeadingLock) { YawRateDeg = 0.f; }
	else { YawRateDeg += (WCmd - YawRateDeg) * (1.f - FMath::Exp(-Dt / Lag())); }
	NewRot = FRotator(0.f, YawDeg + YawRateDeg * Dt, 0.f);
	Velocity = (Fwd * VF + Right * VR) * M2Cm;
	FwdSpeedMps = VF;
	SideSpeedMps = VR;
}

FORCENOINLINE bool UXGearCCMovement::ProtoBounce(const FVector& N2, float Into)
{
	// 壁（縁の落下止めも）: Space で浮いている間だけ跳ね返る（Ric の答え）。面へ向かう成分を Bounce 倍で戻す・沿う成分はそのまま。遅い当たりは前の壁の応答
	if (!bProtoBoost || Into >= -Proto.BounceMinMps * M2Cm || bDropping || bFlying) { return false; }
	const float E = FMath::Clamp(Proto.Bounce, 0.f, 1.f);
	Velocity -= N2 * (Into * (1.f + E));
	ProtoBounceT = FMath::Max(0.f, Proto.BounceCutS);
	ProtoLastBounceMps = -Into * E / M2Cm;
	++ProtoBounces;
	return true;
}

'''.replace("\n", NL)
i = s.index("void UXGearCCMovement::StepOnce(float Dt)")
s = s[:i] + PROTO + s[i:]
a = (T + T + "SideSpeedMps = FVector::DotProduct(Velocity, Right) / M2Cm;" + NL + T + "}" + NL + T + "else" + NL + T + "{" + NL + T + T + "// ---- 前後 ----")
b = (T + T + "SideSpeedMps = FVector::DotProduct(Velocity, Right) / M2Cm;" + NL + T + "}" + NL
     + T + "else if (bProto && ProtoEnter()) { ProtoGround(Dt, Rot.Yaw, Fwd, Right, NewRot); }   // 🔴 tune7 段 B: 操作の試作（口が切 = bProto は偽 = 下の前の式そのまま）" + NL
     + T + "else" + NL + T + "{" + NL + T + T + "// ---- 前後 ----")
s = tp.rep(s, a, b)
a = (T + T + T + "const float Into = FVector::DotProduct(Velocity, N2);" + NL + T + T + T + "if (Into < 0.f)" + NL + T + T + T + "{" + NL + T + T + T + T + "const float Scrub = bEdge ?")
b = (T + T + T + "const float Into = FVector::DotProduct(Velocity, N2);" + NL
     + T + T + T + "if (bProto && ProtoBounce(N2, Into)) { }   // 🔴 tune7 段 B: Space の間の跳ね返り（口が切 = bProto は偽 = 下の前の応答そのまま）" + NL
     + T + T + T + "else if (Into < 0.f)" + NL + T + T + T + "{" + NL + T + T + T + T + "const float Scrub = bEdge ?")
s = tp.rep(s, a, b)
tp.save("XGearCCMovement.cpp", s)

# ════ 機体 ════
s = tp.load("XGearCCPawn.cpp")
PAWN = r'''// ════ 🔴 tune7 段 B（Ric 2026-12-11 16:37）: 操作の試作の口と組 ════
//   xgear.CCProto 1 = 入（既定 0 = 今の操作）。人が乗る手元の自機だけ（網の役 Local）。数の口は −1 = 組の値。組 = xgear.CCProtoSet 0 おとなしい / 1 既定 / 2 強い
static int32 GXGearCCProto = 0;
static FAutoConsoleVariableRef CVarXGearCCProto(TEXT("xgear.CCProto"), GXGearCCProto,
	TEXT("CC Ric 2026-12-11 操作の試作: 1 = 入（無操作 = 牛歩・W = 加速・Ctrl = ブレーキ〔B は読まない〕・Space = 押している間ずっとブースト〔残量なし・滑る・壁で跳ね返る〕・Shift = 前と同じ）/ 0 = 既定 = 今の操作。人が乗る手元の自機だけ"));
static int32 GXGearCCProtoSet = 1;
static FAutoConsoleVariableRef CVarXGearCCProtoSet(TEXT("xgear.CCProtoSet"), GXGearCCProtoSet, TEXT("CC 操作の試作の組: 0 = おとなしい / 1 = 既定 / 2 = 強い（滑り・押す力・行き着く速さ・跳ね返りが変わる）。数の口（−1 でない物）が勝つ"));
static float GXGearCCProtoIdle = -1.f, GXGearCCProtoNormK = -1.f, GXGearCCProtoAccK = -1.f, GXGearCCProtoThrust = -1.f, GXGearCCProtoBoostK = -1.f, GXGearCCProtoSlide = -1.f;
static float GXGearCCProtoBrakeK = -1.f, GXGearCCProtoBounce = -1.f, GXGearCCProtoReturnK = -1.f, GXGearCCProtoTurnK = -1.f, GXGearCCProtoLift = -1.f, GXGearCCProtoCoast = -1.f;
static int32 GXGearCCProtoAssist = -1, GXGearCCProtoBoostFx = 1, GXGearCCProtoLog = 1;
static FAutoConsoleVariableRef CVarXGearCCProtoIdle(TEXT("xgear.CCProtoIdle"), GXGearCCProtoIdle, TEXT("CC 試作: 牛歩の速さ m/s（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoNormK(TEXT("xgear.CCProtoNormK"), GXGearCCProtoNormK, TEXT("CC 試作: 通常（W）の最高速 = 役の最高速 × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoAccK(TEXT("xgear.CCProtoAccK"), GXGearCCProtoAccK, TEXT("CC 試作: W の加速 = 役の加速 × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoThrust(TEXT("xgear.CCProtoThrust"), GXGearCCProtoThrust, TEXT("CC 試作: ブーストの押す力 m/s²（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBoostK(TEXT("xgear.CCProtoBoostK"), GXGearCCProtoBoostK, TEXT("CC 試作: ブーストの行き着く速さ = 役の最高速 × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoSlide(TEXT("xgear.CCProtoSlide"), GXGearCCProtoSlide, TEXT("CC 試作: 滑りの強さ = ブーストの間の横すべりの収まり /s（小さい = よく滑る・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBrakeK(TEXT("xgear.CCProtoBrakeK"), GXGearCCProtoBrakeK, TEXT("CC 試作: ブレーキの効き = 組のブレーキ × これ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoBounce(TEXT("xgear.CCProtoBounce"), GXGearCCProtoBounce, TEXT("CC 試作: 跳ね返りの強さ 0〜1（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoReturnK(TEXT("xgear.CCProtoReturnK"), GXGearCCProtoReturnK, TEXT("CC 試作: Shift を離した後 0.6 秒の舵の利きの倍率 = 向き直りの速さ（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoTurnK(TEXT("xgear.CCProtoTurnK"), GXGearCCProtoTurnK, TEXT("CC 試作: 舵の利きの倍率（−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoLift(TEXT("xgear.CCProtoLift"), GXGearCCProtoLift, TEXT("CC 試作: ブーストの浮く高さ cm（見た目だけ = 当たり・カメラは動かない・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoCoast(TEXT("xgear.CCProtoCoast"), GXGearCCProtoCoast, TEXT("CC 試作: 目標より速い時に落ちる率 m/s²（Space・W を離した後・−1 = 組）"));
static FAutoConsoleVariableRef CVarXGearCCProtoAssist(TEXT("xgear.CCProtoAssist"), GXGearCCProtoAssist, TEXT("CC 試作: 補助のビット（−1 = 組 = 7）: 1 跳ね返った直後 0.45 秒は押さない / 2 滑りすぎの抑え / 4 跳ね返った直後は舵の利き × 1.5"));
static FAutoConsoleVariableRef CVarXGearCCProtoBoostFx(TEXT("xgear.CCProtoBoostFx"), GXGearCCProtoBoostFx, TEXT("CC 試作: 1 = Space の間 今のブーストの見え（画角 +8°・アーム +0.4 m・ブラー）を出す（既定）/ 0 = 出さない"));
static FAutoConsoleVariableRef CVarXGearCCProtoLog(TEXT("xgear.CCProtoLog"), GXGearCCProtoLog, TEXT("CC 試作: 1 = 0.5 秒ごとに速さと状態の行 [CC-PROTO] を出す（既定）/ 0 = 出さない"));
namespace
{
	struct FCCProtoSet { const TCHAR* Name; float Idle, NormK, AccK, Thrust, BoostK, Slide, BrakeK, Bounce, ReturnK, TurnK, LiftCm, Coast; int32 Assist; };
	//                                         牛歩  通常  加速  押す   行き着く 滑り  ブレーキ 跳ね返り 向き直り 舵   浮き  落ちる率 補助
	const FCCProtoSet GCCProtoSets[3] = {
		{ TEXT("おとなしい"), 1.2f, 0.70f, 1.0f, 14.f, 1.05f, 3.0f, 1.0f, 0.35f, 1.0f, 1.0f, 8.f, 10.f, 7 },
		{ TEXT("既定"),       1.5f, 0.70f, 1.0f, 16.f, 1.15f, 1.2f, 1.0f, 0.55f, 1.0f, 1.0f, 12.f, 8.f, 7 },
		{ TEXT("強い"),       2.0f, 0.75f, 1.2f, 20.f, 1.30f, 0.4f, 1.0f, 0.75f, 1.3f, 1.0f, 18.f, 6.f, 7 } };
	float GCCProtoLiftCm = 12.f;
	// 試作を掛ける機体か = 口が入・手元で人が操る・網の役 Local・bot が動かしていない
	bool CCProtoWanted(const AXGearCCPawn* P)
	{
		if (GXGearCCProto == 0 || !P || !P->Move) { return false; }
		if (P->Move->NetMode != UXGearCCMovement::ECCNetMode::Local)
		{
			static bool bWarned = false;
			if (!bWarned) { bWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-PROTO] 🔴 網の役が Local でない（クライアント・サーバーの遠くの機体）= 操作の試作は効かない（今の操作のまま）。試作はスタンドアロンか親の自機だけ")); }
			return false;
		}
		return !P->Move->bBotIn && P->IsLocallyControlled() && P->IsPlayerControlled();
	}
	void CCProtoFill(UXGearCCMovement::FProtoCfg& C)
	{
		const FCCProtoSet& S = GCCProtoSets[FMath::Clamp(GXGearCCProtoSet, 0, 2)];
		auto Pick = [](float Cv, float Dv) { return Cv >= 0.f ? Cv : Dv; };
		C.IdleMps = Pick(GXGearCCProtoIdle, S.Idle); C.NormK = Pick(GXGearCCProtoNormK, S.NormK); C.AccK = Pick(GXGearCCProtoAccK, S.AccK);
		C.ThrustMps2 = Pick(GXGearCCProtoThrust, S.Thrust); C.BoostK = Pick(GXGearCCProtoBoostK, S.BoostK); C.SlideGrip = Pick(GXGearCCProtoSlide, S.Slide);
		C.BrakeK = Pick(GXGearCCProtoBrakeK, S.BrakeK); C.Bounce = Pick(GXGearCCProtoBounce, S.Bounce); C.ReturnK = Pick(GXGearCCProtoReturnK, S.ReturnK);
		C.TurnK = Pick(GXGearCCProtoTurnK, S.TurnK); C.CoastMps2 = Pick(GXGearCCProtoCoast, S.Coast);
		C.Assist = GXGearCCProtoAssist >= 0 ? GXGearCCProtoAssist : S.Assist;
		C.bBoostFx = GXGearCCProtoBoostFx != 0;
		GCCProtoLiftCm = Pick(GXGearCCProtoLift, S.LiftCm);
	}
#if !UE_BUILD_SHIPPING
	// 撮るリグ（実キーの口 = PlayerController::InputKey）: xgear.CCProtoKeys "w space shift ctrl lmb s a d b"（空 = 全部離す）・xgear.CCProtoTurn <カウント/秒> <秒>（マウスの左右を入れ続ける = 照準を回す）
	FString GCCProtoKeysWant;
	bool bCCProtoKeysDirty = false;
	double GCCProtoTurnCps = 0.0;
	float GCCProtoTurnLeft = 0.f;
	FAutoConsoleCommand CmdCCProtoKeys(TEXT("xgear.CCProtoKeys"), TEXT("CC 試作の撮るリグ: 押し続けるキーの一覧（w s a d space shift ctrl b lmb・空 = 全部離す）= 実キーの口へ入れる"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A) { GCCProtoKeysWant = FString::Join(A, TEXT(" ")).ToLower(); bCCProtoKeysDirty = true; }));
	FAutoConsoleCommand CmdCCProtoTurn(TEXT("xgear.CCProtoTurn"), TEXT("CC 試作の撮るリグ: <カウント/秒> <秒> = マウスの左右のカウントを入れ続ける（正 = 右）"),
		FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A) { GCCProtoTurnCps = A.IsValidIndex(0) ? FCString::Atod(*A[0]) : 0.0; GCCProtoTurnLeft = A.IsValidIndex(1) ? FCString::Atof(*A[1]) : 0.f; }));
#endif
}

// 🔴 tune7 段 B: 人が乗る手元の自機の毎フレーム（入力を読んだ後）= 撮るリグのキー・記録の行・見た目の浮き
void AXGearCCPawn::TickProto(float Dt)
{
	const bool bOn = Move && Move->bProto;
#if !UE_BUILD_SHIPPING
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (IsLocallyControlled() && bCCProtoKeysDirty)
		{
			bCCProtoKeysDirty = false;
			static const TCHAR* Names[] = { TEXT("w"), TEXT("s"), TEXT("a"), TEXT("d"), TEXT("space"), TEXT("shift"), TEXT("ctrl"), TEXT("b"), TEXT("lmb") };
			const FKey Keys[] = { EKeys::W, EKeys::S, EKeys::A, EKeys::D, EKeys::SpaceBar, EKeys::LeftShift, EKeys::LeftControl, EKeys::B, EKeys::LeftMouseButton };
			TArray<FString> Want;
			GCCProtoKeysWant.ParseIntoArray(Want, TEXT(" "), true);
			for (int32 i = 0; i < UE_ARRAY_COUNT(Names); ++i)
			{
				const bool bDown = Want.Contains(FString(Names[i]));
				if (bDown != PC->IsInputKeyDown(Keys[i])) { PC->InputKey(FInputKeyParams(Keys[i], bDown ? IE_Pressed : IE_Released, bDown ? 1.0 : 0.0, false)); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] リグ: 実キーの口へ入れた = 「%s」"), *GCCProtoKeysWant);
		}
		if (IsLocallyControlled() && GCCProtoTurnLeft > 0.f)
		{
			GCCProtoTurnLeft -= Dt;
			PC->InputKey(FInputKeyParams(EKeys::MouseX, GCCProtoTurnCps * double(Dt), Dt, 1));
		}
	}
#endif
	// 見た目の浮き（胴体の根だけ = 当たりの箱・カメラは動かない）
	const float LiftWant = (bOn && Move->bProtoBoost) ? GCCProtoLiftCm : 0.f;
	ProtoLiftZ += (LiftWant - ProtoLiftZ) * (1.f - FMath::Exp(-Dt * 6.f));
	if (FMath::Abs(ProtoLiftZ) < 0.01f && LiftWant == 0.f) { ProtoLiftZ = 0.f; }
	if (bOn != bProtoWas)
	{
		bProtoWas = bOn;
		const UXGearCCMovement::FProtoCfg& C = Move->Proto;
		if (bOn)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 入（xgear.CCProto %d・組 %d = %s）: 牛歩 %.1f m/s・通常の最高速 %.1f m/s（役 %.1f × %.2f）・W の加速 %.1f m/s²・ブースト = 押す力 %.1f m/s²・行き着く速さ %.1f m/s（× %.2f）・滑り %.2f /s（地上のグリップ %.1f）・ブレーキ %.1f m/s²・落ちる率 %.1f・跳ね返り %.2f（%.1f m/s より速い当たり）・向き直り × %.2f・舵 × %.2f・浮き %.0f cm（見た目）・補助 %d・ブーストの見え %d ｜ 前の操作の数: 最高速 %.1f・ブーストの最高速 %.1f m/s"),
			       GXGearCCProto, GXGearCCProtoSet, GCCProtoSets[FMath::Clamp(GXGearCCProtoSet, 0, 2)].Name, C.IdleMps, Move->VMaxMps * C.NormK, Move->VMaxMps, C.NormK, Move->AccMps2 * C.AccK, C.ThrustMps2, Move->VMaxMps * C.BoostK, C.BoostK,
			       C.SlideGrip, Move->GripK, Move->BrakeAccMps2 * C.BrakeK, C.CoastMps2, C.Bounce, C.BounceMinMps, C.ReturnK, C.TurnK, GCCProtoLiftCm, C.Assist, C.bBoostFx ? 1 : 0, Move->VMaxMps, Move->BoostVMaxMps);
		}
		else { UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 切（今の操作へ戻った）: 試作の式で踏んだ刻み %lld・そのうち Space %lld・跳ね返り %d 回"), Move ? Move->ProtoSteps : 0, Move ? Move->ProtoBoostSteps : 0, Move ? Move->ProtoBounces : 0); }
	}
	if (bOn && GXGearCCProtoLog != 0)
	{
		ProtoLogT += Dt;
		if (ProtoLogT >= 0.5f)
		{
			ProtoLogT = 0.f;
			const APlayerController* PC = Cast<APlayerController>(GetController());
			const FVector V = Move->Velocity;
			const float Sp = V.Size2D() / M2Cm;
			const float HullYaw = GetActorRotation().Yaw, VelYaw = (Sp > 0.3f) ? FMath::RadiansToDegrees(FMath::Atan2(V.Y, V.X)) : HullYaw;
			const FVector2D Mp = MapXY();
			UE_LOG(LogTemp, Warning, TEXT("[CC-PROTO] 速さ %.2f m/s（前後 %.2f・横 %.2f）・船体の向き %.0f°・進む向き %.0f°（差 %.0f°）・照準 %.0f° ｜ W %d S %d Space %d Shift %d Ctrl %d ｜ 浮いている %d・固定 %d・跳ね返り %d 回（最後 %.1f m/s）・壁 %d・縁 %d・降下 %d ｜ 位置 (%.1f, %.1f) 高さ %.2f m"),
			       Sp, Move->FwdSpeedMps, Move->SideSpeedMps, HullYaw, VelYaw, FRotator::NormalizeAxis(VelYaw - HullYaw), FRotator::NormalizeAxis(HullYaw + AimYawOffDeg),
			       (PC && PC->IsInputKeyDown(EKeys::W)) ? 1 : 0, (PC && PC->IsInputKeyDown(EKeys::S)) ? 1 : 0, Move->bBoost ? 1 : 0, Move->bHeadingLock ? 1 : 0, Move->bBrake ? 1 : 0,
			       Move->bProtoBoost ? 1 : 0, Move->bHeadingLock ? 1 : 0, Move->ProtoBounces, Move->ProtoLastBounceMps, Move->WallHits, Move->EdgeHits, Move->DropCount, Mp.X, Mp.Y, GetActorLocation().Z / M2Cm);
		}
	}
}

'''.replace("\n", NL)
i = s.index("void AXGearCCPawn::PollInput(float Dt)")
s = s[:i] + PAWN + s[i:]
# PollInput: キーの読み替え
s = tp.rep(s, T + "const bool bBr = PC->IsInputKeyDown(EKeys::B);" + NL + T + "if (FMath::IsNearlyZero(T) && !bBr && XGearCCCfg::IdleFwdOn())",
           T + "// 🔴 tune7 段 B（操作の試作・xgear.CCProto 1 の間だけ）: ブレーキ = Ctrl（B は読まない）・牛歩は運動の中（スロットル 0 のまま渡す）。口が切 = 前のまま" + NL
           + T + "const bool bProtoMe = CCProtoWanted(this);" + NL
           + T + "const bool bBr = bProtoMe ? (PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::RightControl)) : PC->IsInputKeyDown(EKeys::B);" + NL
           + T + "if (!bProtoMe && FMath::IsNearlyZero(T) && !bBr && XGearCCCfg::IdleFwdOn())")
s = tp.rep(s, T + "if (Move) { Move->bHeadingLock = bLock; }" + NL + T + "SetDrive(T, St, bBr, bBoostKey);",
           T + "if (Move) { Move->bHeadingLock = bLock; }" + NL
           + T + "if (Move) { Move->bProto = bProtoMe; if (bProtoMe) { CCProtoFill(Move->Proto); } }   // 🔴 tune7 段 B: 人が乗る手元の自機だけ（ほかの機体は Tick の頭で偽へ戻る）" + NL
           + T + "SetDrive(T, St, bBr, bBoostKey);")
# Tick: 旗を毎フレーム偽へ・入力の後の回り
s = tp.ins_after(s, "const bool bMe = IsLocallyControlled();   // 🔴 段 2: 手元で操縦している機体だけがキーを読む", [
    "if (Move) { Move->bProto = false; }   // 🔴 tune7 段 B: 試作の旗は、入力を読んだ人の機体だけが下の PollInput で立て直す（bot・分身・リグ・シェルの画面の間 = 偽のまま）",
])
s = tp.ins_after(s, "else if (bMe && XGearCCFeel::RigFire()) { TickFireInput(); }", [
    "if (bMe || bProtoWas || ProtoLiftZ != 0.f) { TickProto(DeltaSeconds); }   // 🔴 tune7 段 B: 撮るリグのキー・記録の行・見た目の浮き（口が切で浮きも 0 = 何もしない）",
])
s = tp.rep(s, "TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ + FeelZ));", "TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ + FeelZ + ProtoLiftZ));")
s = tp.rep(s, "TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ));", "TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ + ProtoLiftZ));")
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCPawn.h")
s = tp.ins_after(s, 'bool bHullHoleShellHid = false;', [
    '// 🔴 tune7 段 B（操作の試作）: 入力の後の回り・見た目の浮き cm（なめらかに）・記録の時計',
    'void TickProto(float Dt);',
    'float ProtoLiftZ = 0.f, ProtoLogT = 0.f;',
    'bool bProtoWas = false;',
])
tp.save("XGearCCPawn.h", s)
tp.commit()
print("b1_proto ok")
