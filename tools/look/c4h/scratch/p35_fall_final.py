# -*- coding: utf-8 -*-
# C-4H 段 3 p35: 行列で決めた落ち方を既定に + 着地の沈み（見た目だけ）+ H キー（落とし口の練習）+ カメラの並べ撮り + 盤面 B の全段に段 17
#   既定: xgear.CCHatchFall 1（筒を撤去）・xgear.CCAirRule 1（宙では推さない・曲がらない・ブーストしない）・xgear.CCAirSupport 1（支えられている間は宙ではない）
#         ・xgear.CCTipMps 3（中心が穴の上で縁に支えられたら縁から穴へ滑り落ちる）= 行列 h_m_tip 40 / 44 ✅・未測定 4（ブーストは曲がり込みで縁 15 m/s）
import io, os
from patchlib import rd, wr, rep

# ---------------- 既定 ----------------
s, crlf, P = rd("XGearCCExt.cpp")
s = rep(s, "static int32 GXGearCCHatchFall = 0;", "static int32 GXGearCCHatchFall = 1;   // 🔴 段 3 の既定（行列 h_m_tip で決めた）", name="d0")
wr(P, s, crlf)
s, crlf, P = rd("XGearCCMovement.cpp")
s = rep(s, "static int32 GXGearCCAirSupport = 0;", "static int32 GXGearCCAirSupport = 1;   // 🔴 段 3 の既定", name="d1")
s = rep(s, "static int32 GXGearCCAirRule = 0;", "static int32 GXGearCCAirRule = 1;   // 🔴 段 3 の既定（宙 = 自由落下）", name="d2")
wr(P, s, crlf)

# ---------------- 着地の沈み（見た目だけ）----------------
s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	FString LastFallVerdict;          // 直近の着地の判定''', '''	FString LastFallVerdict;          // 直近の着地の判定
	float LandSinkZ = 0.f, LandSinkV = 0.f, LandSinkMin = 0.f;   // 🔴 段 3: 着地の沈み（胴体だけ・cm）
	int32 LandSinkSeen = 0;
	float ArmTargetM() const;         // 🔴 段 3: カメラのアームの狙いの長さ m（リグの並べ撮りが読む）''', name="ph")
wr(P, s, crlf)
s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''void AXGearCCPawn::TickFallLog(float Dt)
{''', '''float AXGearCCPawn::ArmTargetM() const { return Arm ? Arm->TargetArmLength / M2Cm : 0.f; }

void AXGearCCPawn::TickFallLog(float Dt)
{''', name="pg")
s = rep(s, '''static int32 GXGearCCCamCollide = 1;''', '''// 🔴 C-4H 段 3（Ric 2026-11-17「着地」）: 着地の沈み = 胴体（見た目の根）だけが沈んで戻る。当たりの箱・カメラ・位置は動かない = 見た目だけ。
//    下向きの初速 = 着く前の落ちる速さ × 0.35（上限 8 m/s）× この倍率 → 臨界減衰のばね（ω 12）= 0.08 秒で最も沈み、約 0.4 秒で戻る（25m 落ちて ≈ 23cm）
static float GXGearCCLandSink = 1.f;
static FAutoConsoleVariableRef CVarXGearCCLandSink(TEXT("xgear.CCLandSink"), GXGearCCLandSink,
	TEXT("CC 着地の沈み（見た目だけ・C-4H 段 3）: 倍率（既定 1 = 25m の降下で ≈ 23cm・0 = 沈まない）"));
static int32 GXGearCCCamCollide = 1;''', name="p0")
s = rep(s, '''		TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ));''', '''		// 🔴 C-4H 段 3: 着地の沈み（見た目だけ）
		if (Move->DropCount != LandSinkSeen)
		{
			LandSinkSeen = Move->DropCount;
			const float Vz = FMath::Max(0.f, -Move->LandVelCm.Z / M2Cm);
			LandSinkV = -FMath::Min(Vz * 0.35f, 8.f) * FMath::Max(GXGearCCLandSink, 0.f) * M2Cm;
			LandSinkMin = 0.f;
		}
		if (LandSinkV != 0.f || LandSinkZ != 0.f)
		{
			const float Wn = 12.f;
			const float Dt = FMath::Min(DeltaSeconds, 0.05f);
			LandSinkV += (-Wn * Wn * LandSinkZ - 2.f * Wn * LandSinkV) * Dt;
			LandSinkZ = FMath::Clamp(LandSinkZ + LandSinkV * Dt, -30.f, 5.f);
			LandSinkMin = FMath::Min(LandSinkMin, LandSinkZ);
			if (FMath::Abs(LandSinkZ) < 0.05f && FMath::Abs(LandSinkV) < 1.f) { LandSinkZ = 0.f; LandSinkV = 0.f; }
		}
		TiltRoot->SetRelativeLocation(FVector(0.f, 0.f, LAZ + LandSinkZ));''', name="p1")
s = rep(s, '''			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地の 1 秒後 %s ｜ 速さ %.1f m/s・動いた %.1fm・その間の壁 %d 回 ｜ %s"),
			       *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, Moved >= 1.0f ? TEXT("✅ 動けている") : TEXT("🔴 動けていない（挟まり?）"));''',
        '''			UE_LOG(LogTemp, Warning, TEXT("[CC-FALL] 着地の 1 秒後 %s ｜ 速さ %.1f m/s・動いた %.1fm・その間の壁 %d 回・胴体の沈み（見た目）最大 %.1f cm ｜ %s"),
			       *GetName(), SpeedMps(), Moved, Move->WallHits - FallPostWall0, -LandSinkMin, Moved >= 1.0f ? TEXT("✅ 動けている") : TEXT("🔴 動けていない（挟まり?）"));''', name="p2")
wr(P, s, crlf)

# ---------------- GameMode: H キー・キーのリグ・行列（hkey・ブーストの帯・カメラの並べ撮り）・盤面 B の全段 ----------------
s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	FString HatchBad;''', '''	FString HatchBad;
	int32 HatchKeyIdx = 0, HatchKeyPend = -1;   // 🔴 段 3: H キー（落とし口の練習）= 次の口・置くのを待っている口
	float HatchKeyPendT = 0.f;
	FVector2D KeyPos0 = FVector2D::ZeroVector;
	float HatchCamLogT = 0.f, HatchFallT0 = -1.f, HatchLandT0 = -1.f;
	int32 HatchShotMask = 0;''', name="g0")
s = rep(s, '''		bool bBoost = false, bExpectDrop = true, bKeys = false;''', '''		bool bBoost = false, bExpectDrop = true, bKeys = false, bHKey = false;''', name="g1")
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
# 共有の置き場の座標
s = rep(s, '''void AXGearCCGameMode::TickPracticeKeys(float Dt)
{''', '''// 🔴 C-4H 段 3: 落とし口の置き場の座標（H キー・行列の hkey が使う）。中点 = 同じ橋の 2 つの口の中点（採取台の中線）・外向き UOut・横 W（口の側）
static bool CCHatchFrame(int32 H, FVector2D& C, FVector2D& UOut, FVector2D& W, float& AM, float& LH, float& ZTop)
{
	float ZFloor = 0.f, Size = 0.f;
	if (!XGearCCExt::GetHatch(H, C, ZTop, ZFloor, Size)) { return false; }
	auto BridgeOf = [](int32 I) { const FString N = XGearCCExt::HatchName(I); int32 Hs = INDEX_NONE; N.FindChar(TEXT('#'), Hs); return (Hs == INDEX_NONE) ? N : N.Left(Hs); };
	FVector2D M = C;
	for (int32 K = 0; K < XGearCCExt::NumHatches(); ++K)
	{
		if (K == H || BridgeOf(K) != BridgeOf(H)) { continue; }
		FVector2D C2; float A1, A2, A3;
		XGearCCExt::GetHatch(K, C2, A1, A2, A3);
		M = (C + C2) * 0.5f;
		break;
	}
	AM = M.Size();
	UOut = M / FMath::Max(AM, 1.f);
	W = C - M;
	LH = W.Size();
	W = (LH > 0.1f) ? W / LH : FVector2D(-UOut.Y, UOut.X);
	return true;
}
// H キーの置き場 = 葉の車線（横 2.5m）・コアから 40m・台へ向く
static bool CCHatchKeySpot(int32 H, FVector2D& OutP, float& OutYaw, float& OutZ)
{
	FVector2D C, U, W; float AM = 0.f, LH = 0.f, ZTop = 0.f;
	if (!CCHatchFrame(H, C, U, W, AM, LH, ZTop)) { return false; }
	OutP = U * 40.f + W * 2.5f;
	const FVector2D Look = U * 31.f + W * 2.5f;
	OutYaw = FMath::RadiansToDegrees(FMath::Atan2(Look.Y - OutP.Y, Look.X - OutP.X));
	OutZ = ZTop - (40.f - AM) * 0.0667f;
	return true;
}

void AXGearCCGameMode::TickPracticeKeys(float Dt)
{
	// 🔴 段 3: H キーの置き直し（橋が倒れた姿へ配られるのを待ってから置く）
	if (HatchKeyPend >= 0)
	{
		HatchKeyPendT -= Dt;
		if (HatchKeyPendT <= 0.f)
		{
			FVector2D Sp; float Yw = 0.f, Zh = 0.f;
			AXGearCCPawn* Me = PlayerPawn();
			if (Me && CCHatchKeySpot(HatchKeyPend, Sp, Yw, Zh))
			{
				Me->PlaceAtLevel(Sp, Yw, Zh);
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H 落とし口の練習: %s の手前（葉の車線・コアから 40m・台へ向く）へ置いた = (%.1f, %.1f) 高さ %.2fm ｜ 可動橋 = 倒れた姿"),
				       *XGearCCExt::HatchName(HatchKeyPend), Sp.X, Sp.Y, Me->GetActorLocation().Z / M2Cm);
			}
			HatchKeyPend = -1;
		}
	}''', name="c0")
s = rep(s, '''	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero, EKeys::T, EKeys::Y, EKeys::U };''',
        '''	// 🔴 C-4H 段 3: H = 落とし口の練習（橋を倒し、次の落とし口の手前の葉の車線へ置く・押すたびに次の口）
	static const FKey Keys[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::R,
	                             EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero, EKeys::T, EKeys::Y, EKeys::U, EKeys::H };''', name="c1")
s = rep(s, '''		++KeyEdges[i];
		if (i >= 7)
		{''', '''		++KeyEdges[i];
		if (i == 14)
		{
			const int32 NH = XGearCCExt::NumHatches();
			if (NH == 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 落とし口が無い盤面（何もしない）"));
			}
			else
			{
				HatchKeyPend = HatchKeyIdx % NH;
				++HatchKeyIdx;
				HatchKeyPendT = 0.4f;
				XGearCCExt::SetBridgeCmd(1);
				UE_LOG(LogTemp, Warning, TEXT("[CC-KEY] H → 落とし口の練習: 可動橋を倒れた姿へ・0.4 秒後に %s の手前へ置く"), *XGearCCExt::HatchName(HatchKeyPend));
			}
			continue;
		}
		if (i >= 7)
		{''', name="c2")
# キーのリグ: H の段
s = rep(s, '''       CHK_BOOST, CHK_RIDE, CHK_HAND, CHK_AIM, CHK_SENS, CHK_LOCK, CHK_FLTOG, CHK_FLRET, CHK_FLNUM };''',
        '''       CHK_BOOST, CHK_RIDE, CHK_HAND, CHK_AIM, CHK_SENS, CHK_LOCK, CHK_FLTOG, CHK_FLRET, CHK_FLNUM, CHK_HATCHKEY };''', name="k0")
s = rep(s, '''		{ TEXT("自由アングルの数（U）"),    EKeys::U,        EKeys::Invalid, 0.3f, 0.3f, CHK_FLNUM,   13 },''',
        '''		{ TEXT("自由アングルの数（U）"),    EKeys::U,        EKeys::Invalid, 0.3f, 0.3f, CHK_FLNUM,   13 },
		{ TEXT("落とし口の練習（H）"),      EKeys::H,        EKeys::Invalid, 0.3f, 0.6f, CHK_HATCHKEY, 14 },''', name="k1")
s = rep(s, '''		KeyYaw0 = P->MapYawDeg(); KeyWall0 = P->Move->WallHits;''', '''		KeyYaw0 = P->MapYawDeg(); KeyWall0 = P->Move->WallHits; KeyPos0 = P->MapXY();''', name="k2")
s = rep(s, '''		case CHK_FLNUM:   bEff = FreeLookNums() != KeyFLNum0;
		                  Got = FString::Printf(TEXT("自由アングルの数 %d → %d（感度 %.4f °/カウント）"), KeyFLNum0, FreeLookNums(), FreeLookSens()); break;''',
        '''		case CHK_FLNUM:   bEff = FreeLookNums() != KeyFLNum0;
		                  Got = FString::Printf(TEXT("自由アングルの数 %d → %d（感度 %.4f °/カウント）"), KeyFLNum0, FreeLookNums(), FreeLookSens()); break;
		case CHK_HATCHKEY:
		{
			// 盤面 A = 落とし口が無い = 何もしない（位置が変わらない）/ 盤面 B は行列のリグ（段 17）の hkey が置き場まで測る
			const float Mv = FVector2D::Distance(P->MapXY(), KeyPos0);
			bEff = (XGearCCExt::NumHatches() == 0) ? (Mv < 1.f) : (XGearCCExt::BridgeCmd() == 1);
			Got = (XGearCCExt::NumHatches() == 0) ? FString::Printf(TEXT("落とし口が無い盤面 = 何もしない（位置の変化 %.2fm・1m 未満が条件）"), Mv)
			                                      : FString::Printf(TEXT("可動橋 = %d（1 = 倒れた姿が条件）"), XGearCCExt::BridgeCmd());
			break;
		}''', name="k3")
s = rep(s, '''	if (!PC || (RigStep >= 0 && RigStep != 7))   // 計測リグの間は読まない。段 7（実キーの経路）だけは読む''',
        '''	if (!PC || (RigStep >= 0 && RigStep != 7 && RigStep != 17))   // 計測リグの間は読まない。段 7（実キーの経路）と 🔴 段 17（行列の H キー）だけは読む''', name="k9")
# 盤面 B の全段に段 17
s = rep(s, '''			else if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13, 15 }; }''', '''			else if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13, 15, 17 }; }   // 🔴 C-4H 段 3: 17 = 落とし口の入り方の行列''', name="q0")
# 行列: ブーストの帯・hkey・カメラの並べ撮り
s = rep(s, '''			Add(TEXT("boost"), TEXT("中線から斜め・ブースト"), 62.f, 0.f, A0, { A0, C, Beyond }, 99.f, true, true, 21.f, 99.f);   // 🔴 助走を縮める（110m からでは縁の前で計器が切れて 18.8 m/s）''',
        '''			Add(TEXT("boost"), TEXT("中線から斜め・ブースト（縁の速さは曲がり込みが決める）"), 62.f, 0.f, A0, { A0, C, Beyond }, 99.f, true, true, 0.f, 99.f);   // 🔴 ブースト 27 m/s でも横の口へ曲がり込むと縁で 15 m/s（h_m_tip）= 帯は付けず測った値を書く''', name="r0")
s = rep(s, '''			if (Pair.Num() > 0 && Pair[0] == h)
			{
				// 落ちてはいけない所（橋ごとに 1 回）''', '''			if (h == 0)
			{
				// 🔴 段 3: H キー（落とし口の練習）= 橋を立てた姿から押す → 倒れた姿・最初の口の手前の葉へ置かれる（キーの押しは PlayerController の入力の口へ）
				FHatchTrial T;
				T.Code = TEXT("hkey"); T.Name = TEXT("H キー（落とし口の練習）（hkey）"); T.bHKey = true; T.bExpectDrop = false;
				T.Start = Pt(AM, 0.f); T.StartYaw = YawTo(T.Start, Pt(AM, LH)); T.StartZ = ZTop;
				if (GXGearCCHatchRigOnly.IsEmpty() || GXGearCCHatchRigOnly == T.Code) { HatchTrials.Add(T); }
			}
			if (Pair.Num() > 0 && Pair[0] == h)
			{
				// 落ちてはいけない所（橋ごとに 1 回）''', name="r1")
s = rep(s, '''		if (T.bExpectDrop)
		{
			const bool bSpeed = (HatchVLip >= T.LipMin && HatchVLip <= T.LipMax) || Falls == 0;''', '''		if (T.bHKey)
		{
			FVector2D Sp; float Yw = 0.f, Zh = 0.f;
			const bool bSpot = CCHatchKeySpot(HatchKeyIdx > 0 ? (HatchKeyIdx - 1) % FMath::Max(XGearCCExt::NumHatches(), 1) : 0, Sp, Yw, Zh);
			const float D = bSpot ? FVector2D::Distance(P->MapXY(), Sp) : 999.f;
			const float ZM = P->GetActorLocation().Z / M2Cm;
			Res = (bSpot && D < 3.f && ZM > 10.f && XGearCCExt::BridgeCmd() == 1 && KeyEdges[14] > HatchFall0) ? 1 : 0;
			Got = FString::Printf(TEXT("H の立ち上がり %d・可動橋 %d（1 = 倒れた姿）・置き場との差 %.2fm（3m 未満）・高さ %.2fm（10m より上 = 葉の上）"),
			                      KeyEdges[14] - HatchFall0, XGearCCExt::BridgeCmd(), D, ZM);
		}
		else if (T.bExpectDrop)
		{
			const bool bSpeed = (HatchVLip >= T.LipMin && HatchVLip <= T.LipMax) || Falls == 0;''', name="r3")
s = rep(s, '''	case 0:   // 置く（止まって）
		KeysOff();
		P->bRigDriven = true;
		P->PlaceAtLevel(T.Start, T.StartYaw, T.StartZ);''', '''	case 0:   // 置く（止まって）
		KeysOff();
		P->bRigDriven = true;
		if (T.bHKey)
		{
			XGearCCExt::SetBridgeCmd(0);       // 立った姿から H を押す
			HatchFall0 = KeyEdges[14];          // （hkey では H の立ち上がりの数の控えに使う）
			HatchT = 0.f;
			HatchPhase = 5;
			return;
		}
		P->PlaceAtLevel(T.Start, T.StartYaw, T.StartZ);''', name="r4")
s = rep(s, '''	case 4:   // 着地（または縁へ戻った）の後 1.3 秒（前へ押す = 動けるか）''', '''	case 5:   // H キー: 0.5 秒待って押す（1 フレーム）→ 次のフレームで離す → 1.2 秒待って測る
		if (HatchT >= 0.5f && HatchT < 0.5f + Dt) { KeyInject(EKeys::H, true); }
		else { KeyInject(EKeys::H, false); }
		if (HatchT >= 1.7f) { Done(TEXT("H を押した")); XGearCCExt::SetBridgeCmd(1); return; }
		return;
	case 4:   // 着地（または縁へ戻った）の後 1.3 秒（前へ押す = 動けるか）''', name="r5")
# カメラの並べ撮り（xgear.CCHatchShot = 試しの番号）
s = rep(s, '''static FString GXGearCCHatchRigOnly;''', '''static int32 GXGearCCHatchShot = 0;
static FAutoConsoleVariableRef CVarXGearCCHatchShot(TEXT("xgear.CCHatchShot"), GXGearCCHatchShot,
	TEXT("CC 落とし口の行列（段 17）: この番号の試しで、落ち始めから着地の 1 秒後まで HUD 入りの枚を撮り、カメラと機体の距離・高さを 0.1 秒ごとに出す（0 = しない）"));
static FString GXGearCCHatchRigOnly;''', name="s0")
s = rep(s, '''	HatchT += Dt;
	const float V = P->SpeedMps();
	switch (HatchPhase)
	{''', '''	HatchT += Dt;
	const float V = P->SpeedMps();
	// 🔴 段 3: カメラの並べ撮り（落ち始め → 着地 + 1 秒）
	if (GXGearCCHatchShot == HatchTi + 1 && (HatchPhase == 3 || HatchPhase == 4))
	{
		const double Now = GetWorld()->GetTimeSeconds();
		if (HatchPhase == 3 && HatchFallT0 < 0.f) { HatchFallT0 = float(Now); HatchShotMask = 0; HatchCamLogT = 0.f; }
		if (HatchPhase == 4 && HatchLandT0 < 0.f) { HatchLandT0 = float(Now); }
		const float Tf = float(Now) - HatchFallT0;
		const float Tl = HatchLandT0 >= 0.f ? float(Now) - HatchLandT0 : -1.f;
		APlayerController* PC = GetWorld()->GetFirstPlayerController();
		const FVector CL = (PC && PC->PlayerCameraManager) ? PC->PlayerCameraManager->GetCameraLocation() : FVector::ZeroVector;
		HatchCamLogT -= Dt;
		if (HatchCamLogT <= 0.f && (Tl < 0.f || Tl <= 1.0f))
		{
			HatchCamLogT = 0.1f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-HATCH-CAM] 落ちて %.2f 秒%s ｜ カメラ − 機体 = 距離 %.2fm・高さ %+.2fm ｜ アームの狙いの長さ %.2fm ｜ 機体の高さ %.2fm・%s・胴体の沈み %.1f cm"),
			       Tf, Tl >= 0.f ? *FString::Printf(TEXT("（着地の %.2f 秒後）"), Tl) : TEXT(""), FVector::Dist(CL, P->GetActorLocation()) / M2Cm,
			       (CL.Z - P->GetActorLocation().Z) / M2Cm, P->ArmTargetM(), P->GetActorLocation().Z / M2Cm,
			       P->Move->bDropping ? TEXT("落ちている") : TEXT("床の上"), -P->LandSinkZ);
		}
		const float Marks[] = { 0.f, 0.4f, 1.0f, 1.6f };
		const TCHAR* Names[] = { TEXT("a_lip"), TEXT("b_f04"), TEXT("c_f10"), TEXT("d_f16") };
		for (int32 k = 0; k < 4; ++k)
		{
			if (!(HatchShotMask & (1 << k)) && Tl < 0.f && Tf >= Marks[k])
			{
				HatchShotMask |= (1 << k);
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/hatchcam_%s.png"), Names[k]), true, false);
			}
		}
		const float LMarks[] = { 0.f, 0.25f, 0.6f };
		const TCHAR* LNames[] = { TEXT("e_land"), TEXT("f_l025"), TEXT("g_l060") };
		for (int32 k = 0; k < 3; ++k)
		{
			if (!(HatchShotMask & (16 << k)) && Tl >= LMarks[k])
			{
				HatchShotMask |= (16 << k);
				FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / FString::Printf(TEXT("Screenshots/XGearAuto/hatchcam_%s.png"), LNames[k]), true, false);
			}
		}
	}
	switch (HatchPhase)
	{''', name="s1")
s = rep(s, '''		HatchT = 0.f; HatchWay = 0; HatchVMax = 0.f; HatchVLip = 0.f; HatchSupT = 0.f; HatchEscT = -1.f;''',
        '''		HatchT = 0.f; HatchWay = 0; HatchVMax = 0.f; HatchVLip = 0.f; HatchSupT = 0.f; HatchEscT = -1.f; HatchFallT0 = -1.f; HatchLandT0 = -1.f;''', name="s2")
wr(P, s, crlf)

# ---------------- HUD ----------------
s, crlf, P = rd("XGearCCHUD.cpp")
s = rep(s, '''	Put(TEXT("7 採用の組 ↔ 前 ・ 8 挙動 2 ↔ 3 ・ 9 エイムの組 ・ 0 感度の段 ・ T 自由アングルの方式 ・ Y 離したときの戻り方 ・ U 自由アングルの数"), Dim);''',
        '''	Put(TEXT("7 採用の組 ↔ 前 ・ 8 挙動 2 ↔ 3 ・ 9 エイムの組 ・ 0 感度の段 ・ T 自由アングルの方式 ・ Y 離したときの戻り方 ・ U 自由アングルの数 ・ H 落とし口の練習（盤面 B）"), Dim);''', name="u0")
wr(P, s, crlf)
print("ok")
