# -*- coding: utf-8 -*-
"""p277: docs/78 §5t 規則の側（サーバー）= 右クリックのアビリティ・ジャマーの強化（分身も撃つ・ミラージュ）・進む壁・バリアの軽減・透明の解け方・計器。
   py -3 -X utf8 p277_rules_alt.py（もう一度回しても同じ = 当てた所は飛ばす）"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")


def patch(name, pairs):
    p = os.path.join(SRC, name)
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if s.count(new) == 1 and s.count(old) == 0:
            continue
        assert s.count(old) == 1, (name, s.count(old), old[:100])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


# ---------------------------------------------------------------- 機体の状態の欄（壁の弱い参照）
patch("XGearCCPawn.h", [(
'''	float AltOnSec = 0.f;                     // 計器: 効いていた秒
};''',
'''	float AltOnSec = 0.f;                     // 計器: 効いていた秒
	TWeakObjectPtr<class AXGearCCWall> WaveWall;   // ディフェンダー: いま進んでいる自分の壁（もう一度 Q = 止める）
};''')])

# ---------------------------------------------------------------- 運動の計器（道の上の刻み = 味方の道 / 敵の道）
patch("XGearCCMovement.h", [(
'''	int64 RoadSteps = 0;           // 道の上に居た刻み（証人）''',
'''	int64 RoadSteps = 0;           // 道の上に居た刻み（証人）
	int64 RoadUpSteps = 0, RoadDnSteps = 0;   // そのうち 速くなった（味方の道）/ 遅くなった（敵の道）刻み''')])
patch("XGearCCMovement.cpp", [(
'''		if (!FMath::IsNearlyEqual(RoadKStep, 1.f)) { ++RoadSteps; }''',
'''		if (!FMath::IsNearlyEqual(RoadKStep, 1.f)) { ++RoadSteps; }
		if (Up > 1.f) { ++RoadUpSteps; }
		if (Dn < 1.f) { ++RoadDnSteps; }''')])

# ---------------------------------------------------------------- 規則の頭（宣言と計器）
patch("XGearCCRules.h", [(
'''	struct FProj { TWeakObjectPtr<AXGearCCPawn> Owner; int32 Team = 0, Weapon = 0; FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; bool bFFPath = false; };''',
'''	struct FProj { TWeakObjectPtr<AXGearCCPawn> Owner; int32 Team = 0, Weapon = 0; FVector Pos = FVector::ZeroVector, Dir = FVector::ForwardVector, Dir0 = FVector::ForwardVector; float Travel = 0.f; bool bFFPath = false;
		float DmgK = 1.f; bool bNoRewind = false; };   // 🔴 §5t: 分身の弾 = ダメージ × CloneShotK・巻き戻しなし'''
), (
'''	void TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);''',
'''	void TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);
	// 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティ（アサルト スコープ・ディフェンダー バリア・サポート 道・ジャマー 透明）。bCanCont = 続けてよい（封印は始めるのだけ止める = 飛行と同じ）
	void TickAlt(AXGearCCPawn* P, float Dt, bool bCan, bool bCanCont, uint8 Edge);
	void FireDecoyShots(AXGearCCPawn* P, const FRotator& Base, const FVector& Origin);   // 本体が撃つと分身も撃つ
	void Log5t(const TCHAR* Why);
	int32 R5t = 0;                                   // xgear.CC5t（この回りの値・GameState::Rule5t へ写す）
	int32 AltStarts[5] = { 0, 0, 0, 0, 0 };          // 計器: 右クリックの技を始めた回数（役ごと）
	float AltSec[5] = { 0.f, 0.f, 0.f, 0.f, 0.f };   // 計器: 効いていた秒
	int32 AltLogN = 0;                               // [CC-ALT] の 1 回ごとの行の数（上限 = 多すぎる束のログを抑える）
	int32 RoadsMade = 0, RoadsNoEn = 0, CloakHitBreaks = 0, CloakFireBreaks = 0, MirageCasts = 0, WavesMade = 0, WaveStopsQ = 0, WaveNoFloor = 0;
	int64 CloneShots = 0, CloneHits = 0;
	double CloneDamage = 0.0, BarrierAbsorbed = 0.0;
	int32 BarrierHits = 0;
	TMap<FString, int32> WaveStops;                  // 止まった理由ごとの数
	TSet<TWeakObjectPtr<class AXGearCCWall>> WaveSeen;
public:
	int32 Bits5t() const { return R5t; }
private:'''
)])

# ---------------------------------------------------------------- スキル（XGearCCSkills.cpp）
patch("XGearCCSkills.cpp", [
# PickByAim: 透明の敵は照準で選べない（見えない）
(
'''		if (!bAlly && !CanHarm(P, T)) { continue; }   // 🔴 敵対の効果の口（拠点の安全地帯）''',
'''		if (!bAlly && !CanHarm(P, T)) { continue; }   // 🔴 敵対の効果の口（拠点の安全地帯）
		if (!bAlly && T->IsCloaked()) { continue; }   // 🔴 §5t: 透明の敵は照準で選べない（見えない = 人と同じ）'''
),
# スタンビーム: 透明になった相手は照準が外れた扱い
(
'''		const bool bAimOn = bHarm && To.Size() <= Skill::StunRangeM * 100.f && AngleDeg(AimDirOf(P), To) <= Skill::StunConeDeg && HasLos(W, P, F);''',
'''		const bool bAimOn = bHarm && To.Size() <= Skill::StunRangeM * 100.f && AngleDeg(AimDirOf(P), To) <= Skill::StunConeDeg && HasLos(W, P, F) && !F->IsCloaked();   // 🔴 §5t: 透明になった = 照準が外れた扱い'''
),
# 進む壁（ディフェンダーの Q）
(
'''	// ---- Q ★ 結晶の壁: 押した = 下見の始め（向きを横に戻す）・下見の間の右クリック = 90° 回す・離した = 置く ----
	if (bCan && (Edge & 16) != 0)''',
'''	// ---- 🔴 docs/78 §5t: Q ★ 進む壁 = 押すと機体の前から照準の向きへ波のように進む → 一定の距離で止まり本来の壁。進む間にもう一度 Q = そこで止める ----
	if ((R5t & 4) != 0)
	{
		if (bCan && (Edge & 1) != 0)
		{
			AXGearCCWall* Cur = K.WaveWall.Get();
			if (Cur && Cur->bWave && Cur->WaveStopCm < 0.f)
			{
				Cur->ServerStopWave(Now(), Cur->WaveDistAt(Now()), TEXT("もう一度 Q"));
				++WaveStopsQ;
			}
			else if (K.WallCharges <= 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 置けない（回数が無い）"), T, *P->GetName());
			}
			else
			{
				const float Yaw = P->Move->SkAimYawDeg;
				const float Yr = FMath::DegreesToRadians(Yaw);
				const FVector2D D2(FMath::Cos(Yr), FMath::Sin(Yr));
				const float Start = P->Move->PushRCm + XGearCCCfg::AltP(TEXT("WaveStartM"), Alt::WaveStartM) * 100.f + Skill::WallThickM * 50.f;
				const FVector Here = P->GetActorLocation();
				const FVector C0(Here.X + D2.X * Start, Here.Y + D2.Y * Start, Here.Z);
				float Zf = 0.f;
				if (!AXGearCCWall::WaveFloorOK(W, C0, P->Move->FloorZCm, Zf))
				{
					++WaveNoFloor;
					UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 出せない（前に床が無い・動く物の上・段差・橋の倒れる先）"), T, *P->GetName());
				}
				else
				{
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					if (AXGearCCWall* Wl = W->SpawnActor<AXGearCCWall>(AXGearCCWall::StaticClass(), FVector(C0.X, C0.Y, Zf), FRotator(0.f, Yaw, 0.f), SP))
					{
						Wl->WaveOwner = P;
						Wl->ServerInitWave(P->Team, FVector(C0.X, C0.Y, Zf), Yaw, Now(), XGearCCCfg::AltP(TEXT("WaveSpeedMps"), Alt::WaveSpeedMps) * 100.f, XGearCCCfg::AltP(TEXT("WaveMaxM"), Alt::WaveMaxM) * 100.f);
						K.WaveWall = Wl;
						--K.WallCharges;
						++WallsPlaced;
						++WavesMade;
						UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 結晶の壁 %s → 進む壁を出した（向き %.0f°・%.0f m/s・最大 %.0f m・残り %d 回）"), T, *P->GetName(), Yaw,
						       XGearCCCfg::AltP(TEXT("WaveSpeedMps"), Alt::WaveSpeedMps), XGearCCCfg::AltP(TEXT("WaveMaxM"), Alt::WaveMaxM), K.WallCharges);
						P->NetSkill.UseQ += 1;
					}
				}
			}
		}
	}
	// ---- Q ★ 結晶の壁: 押した = 下見の始め（向きを横に戻す）・下見の間の右クリック = 90° 回す・離した = 置く ----
	else if (bCan && (Edge & 16) != 0)'''
),
# 分身: ミラージュの速さの倍率も写す・透明とバリアの見えは写さない
(
'''	D->Sk.MirageUntil = Of->Sk.MirageUntil;
	D->StatusBits = Of->StatusBits;''',
'''	D->Sk.MirageUntil = Of->Sk.MirageUntil;
	D->Sk.MirageK = Of->Sk.MirageK;   // 🔴 §5t: 新しいミラージュの速さ（分身も本体と同じ速さで動く）
	D->StatusBits = Of->StatusBits;
	D->AltBits = 0;                   // 🔴 §5t: 分身は透明にならない・バリアを持たない（見える = 囮）'''
),
# ミラージュの作り替え
(
'''	// ---- F ミラージュ（奥の手）: 30 m 以内の味方（自分も）に分身 1 体ずつ + 3 秒 速さ × 1.25 ----
	if (bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{''',
'''	// ---- 🔴 docs/78 §5t: F ミラージュ（作り替え）= 味方は分身しない・本体の分身 6 体・本体は一定時間 加速して透明（この透明はダメージでも解けない）----
	if ((R5t & 2) != 0 && bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{
		K.Ult = 0.f;
		const float Ms = XGearCCCfg::AltP(TEXT("MirageSec"), Alt::MirageSec);
		K.MirageUntil = Now() + Ms;                 // 速さ（分身にも写す = 先に書く）
		K.MirageK = XGearCCCfg::AltP(TEXT("MirageSpeedK"), Alt::MirageSpeedK);
		K.MirageCloakUntil = Now() + Ms;
		const int32 Nc = FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("MirageClones"), float(Alt::MirageClones))), 0, 8);
		for (int32 i = 0; i < Nc; ++i)
		{
			const float Sg = (i % 2 == 0) ? 1.f : -1.f;
			const float Rk = float(i / 2);
			SpawnDecoy(P, Sg * Skill::CloneSteer * (0.20f + 0.35f * Rk), Sg * (3.f + 2.5f * Rk));   // 左右へ広がる扇（舵も外へ）
		}
		++MirageCasts;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f ミラージュ %s（本体の分身 %d 体・%.1f 秒 透明・速さ × %.2f）"), T, *P->GetName(), Nc, Ms, K.MirageK);
		P->NetSkill.UseF += 1;
	}
	// ---- F ミラージュ（奥の手）: 30 m 以内の味方（自分も）に分身 1 体ずつ + 3 秒 速さ × 1.25 ----
	else if ((R5t & 2) == 0 && bCan && (Edge & 4) != 0 && K.Ult >= 100.f)
	{'''
),
# ResetSkill: 見えの欄も戻す
(
'''	P->StatusBits = 0;
	P->BeamAlly = nullptr;
	P->BeamFoe = nullptr;''',
'''	P->StatusBits = 0;
	P->AltBits = 0;   // 🔴 §5t
	P->BeamAlly = nullptr;
	P->BeamFoe = nullptr;'''
),
# TickSkills の頭: ビットを写す
(
'''	EnsureTeamStates();
	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }
	TickTeamHP();''',
'''	EnsureTeamStates();
	R5t = XGearCCCfg::Skill5t() & 255;   // 🔴 docs/78 §5t（サーバーの cvar = 規則が読む・手元へは GameState で配る）
	if (GS && GS->Rule5t != uint8(R5t)) { GS->Rule5t = uint8(R5t); }
	for (int32 t = 0; t < 2; ++t) { if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { Ts->ServerPrune(Now()); } }
	TickTeamHP();'''
),
# 機体ごとのスキル: 右クリック
(
'''		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 0) { TickAssault(P, Dt, bCan, Edge); }''',
'''		if (FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1) == 0) { TickAssault(P, Dt, bCan, Edge); }
		if ((R5t & 1) != 0) { TickAlt(P, Dt, bCan, !P->bDead && !P->Move->bFrozen && !P->Move->bStun, Edge); }   // 🔴 §5t: 右クリック（封印 = 始めるのだけ止める・麻痺 = 止める）
		else if (K.bAltOn || K.bCloakOn) { K.bAltOn = false; K.bCloakOn = false; }'''
),
# 速さの倍率: 新しいミラージュ
(
'''		P->Move->SpeedK = float(FMath::RoundToInt(K.SlowKTick * (K.bSpeedBuffTick ? Skill::RepairSpeedK : 1.f) * ((Now() < K.MirageUntil) ? Skill::MirageSpeedK : 1.f) * 100.f)) / 100.f;   // 0.01 刻み（配る値と同じ）''',
'''		P->Move->SpeedK = float(FMath::RoundToInt(K.SlowKTick * (K.bSpeedBuffTick ? Skill::RepairSpeedK : 1.f) * ((Now() < K.MirageUntil) ? ((K.MirageK > 0.f) ? K.MirageK : Skill::MirageSpeedK) : 1.f) * 100.f)) / 100.f;   // 0.01 刻み（配る値と同じ）'''
),
# 見えの欄（全員）と持ち主の計器
(
'''		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));''',
'''		P->NetSkill.Charges = uint8(FMath::Clamp(K.WallCharges, 0, 255));
		{
			// 🔴 docs/78 §5t: 透明（右クリック・ミラージュ）・バリアの見え（全員）と、持ち主の計器
			uint8 Ab = 0;
			if (!P->bDead && !P->bIsDecoy)
			{
				if (P->RoleIdx == 4 && (K.bCloakOn || Now() < K.MirageCloakUntil)) { Ab |= 1; }
				if (P->RoleIdx == 1 && K.bAltOn) { Ab |= 2; }
			}
			if (P->AltBits != Ab) { P->AltBits = Ab; }
			if (Ab & 2)
			{
				const uint8 Y8 = uint8(FMath::RoundToInt(FRotator::ClampAxis(K.BarrierYaw) * 256.f / 360.f) & 255);
				if (P->AltYaw8 != Y8) { P->AltYaw8 = Y8; }
			}
			const uint8 On = K.bAltOn ? 1 : 0;
			if (P->NetSkill.AltOn != On) { P->NetSkill.AltOn = On; }
			if (P->NetSkill.AltLockUntil != K.CloakLockUntil) { P->NetSkill.AltLockUntil = K.CloakLockUntil; }
			if (P->NetSkill.AltReady != K.RoadReadyAt) { P->NetSkill.AltReady = K.RoadReadyAt; }
		}'''
),
# TickAlt の本体（TickBridgePush の前）
(
'''void UXGearCCRules::TickBridgePush()''',
'''// ════ 🔴 docs/78 §5t（Ric 2026-11-24）: 右クリックのアビリティ（サーバー）════
//   EN = Sk.EN（サポートのビームと同じ財布・1.5 秒使わないと 12 /s で戻る）。オペレーターの飛行は運動の FlyEN のまま（Ric「今のまま」）。
//   押している間の技（スコープ・バリア・透明）: EN が 0 = 切れて、離して押し直すまで入らない。封印 = 始めるのだけ止める（飛行と同じ）・麻痺・撃破・動けない = 止める。
//   サポートの道 = 押した瞬間に一定の EN（足りなければ出ない）。
void UXGearCCRules::TickAlt(AXGearCCPawn* P, float Dt, bool bCan, bool bCanCont, uint8 Edge)
{
	FXGearCCSkillState& K = P->Sk;
	const int32 Ri = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1);
	const float T = MatchT();
	const bool bHeld = P->Move->bSkillAlt || (Edge & 8) != 0;
	if (!P->Move->bSkillAlt && (Edge & 8) == 0) { K.bAltNeedRelease = false; }
	const bool bWas = K.bAltOn;
	K.bAltOn = false;
	auto LogAlt = [&](const TCHAR* What)
	{
		if (AltLogN >= 600) { return; }
		++AltLogN;
		UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s %s ｜ EN %.0f"), T, *P->GetName(), What, K.EN);
	};
	if (Ri == 3) { return; }   // オペレーター = 飛行（運動の刻みの中・今のまま）
	if (Ri == 2)
	{
		// ---- サポート: マジックディメンション（追い風の道）= 押した瞬間 ----
		if ((Edge & 8) == 0) { return; }
		const float Cost = XGearCCCfg::AltP(TEXT("RoadEnCost"), Alt::RoadEnCost);
		if (!bCan) { LogAlt(TEXT("道 → 出せない（封印・麻痺）")); return; }
		if (Now() < K.RoadReadyAt) { return; }
		if (K.EN < Cost) { ++RoadsNoEn; LogAlt(TEXT("道 → 出せない（EN が足りない）")); return; }
		// 自分の前の道を消す（1 人 1 本）
		for (int32 i = GS->Fields.Num() - 1; i >= 0; --i) { if (GS->Fields[i].Kind == 6 && FieldOwners.IsValidIndex(i) && FieldOwners[i].Get() == P) { RemoveField(i); } }
		K.EN = FMath::Max(0.f, K.EN - Cost);
		K.ENIdleT = 0.f;
		K.RoadReadyAt = Now() + XGearCCCfg::AltP(TEXT("RoadCdSec"), Alt::RoadCdSec);
		FXGearCCField Fd;
		Fd.Pos = P->GetActorLocation();
		Fd.Yaw = P->Move->SkAimYawDeg;
		Fd.Len = XGearCCCfg::AltP(TEXT("RoadLenM"), Alt::RoadLenM);
		Fd.R = XGearCCCfg::AltP(TEXT("RoadHalfWM"), Alt::RoadHalfWM);
		Fd.StartTime = Now() + XGearCCCfg::AltP(TEXT("RoadDelaySec"), Alt::RoadDelaySec);
		Fd.EndTime = Fd.StartTime + XGearCCCfg::AltP(TEXT("RoadSec"), Alt::RoadSec);
		Fd.Kind = 6;
		Fd.Team = int8(P->Team);
		Fd.AllyPct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("RoadAllyK"), Alt::RoadAllyK) * 100.f), 1, 250));
		Fd.FoePct = uint8(FMath::Clamp(FMath::RoundToInt(XGearCCCfg::AltP(TEXT("RoadFoeK"), Alt::RoadFoeK) * 100.f), 1, 250));
		GS->Fields.Add(Fd);
		FieldOwners.Add(P);
		FieldHP.Add(0.f);
		++RoadsMade; ++AltStarts[2];
		P->NetSkill.UseAlt += 1;
		LogAlt(*FString::Printf(TEXT("マジックディメンション（道 %.0f m × 幅 %.0f m・向き %.0f°・%.1f 秒後から %.0f 秒・味方 × %.2f・敵 × %.2f）"), Fd.Len, Fd.R * 2.f, Fd.Yaw, Fd.StartTime - Now(), Fd.EndTime - Fd.StartTime, Fd.AllyPct / 100.f, Fd.FoePct / 100.f));
		return;
	}
	// ---- 押している間の技（アサルト スコープ・ディフェンダー バリア・ジャマー 透明）----
	const float Rate = (Ri == 0) ? XGearCCCfg::AltP(TEXT("ScopeEnPerSec"), Alt::ScopeEnPerSec) : ((Ri == 1) ? XGearCCCfg::AltP(TEXT("BarrierEnPerSec"), Alt::BarrierEnPerSec) : XGearCCCfg::AltP(TEXT("CloakEnPerSec"), Alt::CloakEnPerSec));
	const bool bLocked = (Ri == 4) && Now() < K.CloakLockUntil;
	const bool bOk = bWas ? bCanCont : bCan;
	static const TCHAR* Nm[5] = { TEXT("スコープ"), TEXT("バリア"), TEXT("道"), TEXT("飛行"), TEXT("透明") };
	if (bHeld && !K.bAltNeedRelease && bOk && K.EN > 0.f && !bLocked)
	{
		K.bAltOn = true;
		K.EN = FMath::Max(0.f, K.EN - Rate * Dt);
		K.ENIdleT = 0.f;
		K.AltOnSec += Dt;
		AltSec[Ri] += Dt;
		if (!bWas) { ++AltStarts[Ri]; P->NetSkill.UseAlt += 1; if (Ri == 4) { ++K.CloakStarts; } LogAlt(*FString::Printf(TEXT("%s 入"), Nm[Ri])); }
		if (K.EN <= 0.f) { K.bAltNeedRelease = true; }
	}
	else if (bWas)
	{
		LogAlt(*FString::Printf(TEXT("%s 切（%s）"), Nm[Ri], !bHeld ? TEXT("離した") : (K.EN <= 0.f ? TEXT("EN 切れ") : (!bOk ? TEXT("麻痺・撃破・動けない") : TEXT("透明になれない")))));
	}
	else if (bHeld && (Edge & 8) != 0 && bLocked) { LogAlt(TEXT("透明 → なれない（攻撃を受けて 3 秒）")); }
	if (Ri == 1) { K.BarrierYaw = P->Move->SkAimYawDeg; }
	if (Ri == 4) { K.bCloakOn = K.bAltOn; }
}

void UXGearCCRules::Log5t(const TCHAR* Why)
{
	// 🔴 §5t の計器（記録の行だけ）= 束の道具 tools/net/xgear_bot_batch.py が「alt5t」として拾う
	int64 RoadUp = 0, RoadDn = 0, WavePush = 0;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Move) { RoadUp += It->Move->RoadUpSteps; RoadDn += It->Move->RoadDnSteps; WavePush += It->Move->WavePushSteps; } }
	FString Ws;
	for (const TPair<FString, int32>& Kv : WaveStops) { Ws += FString::Printf(TEXT("%s%s %d"), Ws.IsEmpty() ? TEXT("") : TEXT("・"), *Kv.Key, Kv.Value); }
	UE_LOG(LogTemp, Warning, TEXT("[CC-5T] %s: ビット %d ｜ スコープ 入 %d 回・%.0f 秒 ｜ バリア 入 %d 回・%.0f 秒・減らした %.0f（%d 発）｜ 道 %d 本（EN 不足 %d）・道の上の刻み 速く %lld・遅く %lld ｜ 透明 入 %d 回・%.0f 秒・被弾で解けた %d・撃って解けた %d ｜ 分身の弾 %lld 粒・当たった %lld・ダメージ %.0f ｜ ミラージュ %d ｜ 進む壁 %d（出せない %d・もう一度 Q %d）止まった理由 = %s ｜ 押し出された刻み %lld ｜ 上書き %s"),
	       Why, R5t, AltStarts[0], AltSec[0], AltStarts[1], AltSec[1], BarrierAbsorbed, BarrierHits, RoadsMade, RoadsNoEn, RoadUp, RoadDn,
	       AltStarts[4], AltSec[4], CloakHitBreaks, CloakFireBreaks, CloneShots, CloneHits, CloneDamage, MirageCasts, WavesMade, WaveNoFloor, WaveStopsQ,
	       Ws.IsEmpty() ? TEXT("—") : *Ws, WavePush, *XGearCCCfg::AltPLine());
}

void UXGearCCRules::TickBridgePush()'''
),
# 進む壁の止まった理由を数える（TickSkills の頭の近く = 毎回り）
(
'''	TickDrones(Dt);
	TickDecoys();
	TickBridgePush();''',
'''	TickDrones(Dt);
	TickDecoys();
	TickBridgePush();
	if ((R5t & 4) != 0)
	{
		for (TActorIterator<AXGearCCWall> Wt(W); Wt; ++Wt)
		{
			if (Wt->bWave && Wt->WaveStopCm >= 0.f && !WaveSeen.Contains(*Wt)) { WaveSeen.Add(*Wt); WaveStops.FindOrAdd(Wt->WaveStopWhy) += 1; }
		}
	}'''
),
])

# ---------------------------------------------------------------- ダメージ（XGearCCRules.cpp）
patch("XGearCCRules.cpp", [(
'''	if (From && From->Sk.bDmgBuff) { Amount *= Skill::RepairDamageK; }   // 🔴 段 4: リペアビームで繋がれている = 与ダメ +15%''',
'''	if (From && From->Sk.bDmgBuff) { Amount *= Skill::RepairDamageK; }   // 🔴 段 4: リペアビームで繋がれている = 与ダメ +15%
	// 🔴 docs/78 §5t: ディフェンダーのバリア = 照準の向き ±55° の内から来た当たり × 0.30（当たりの源 = 呼ぶ側が置いた点・2 m 未満 = 撃った機体）
	if ((R5t & 1) != 0 && Target->RoleIdx == 1 && Target->Sk.bAltOn)
	{
		const FVector Tl = Target->GetActorLocation();
		FVector Dv = (bSrc ? Src : (From ? From->GetActorLocation() : Tl)) - Tl;
		Dv.Z = 0.f;
		if (Dv.SizeSquared() < FMath::Square(200.f) && From) { Dv = From->GetActorLocation() - Tl; Dv.Z = 0.f; }
		if (Dv.SizeSquared() > 1.f)
		{
			const float Yd = FMath::RadiansToDegrees(FMath::Atan2(Dv.Y, Dv.X));
			if (FMath::Abs(FMath::FindDeltaAngleDegrees(Target->Sk.BarrierYaw, Yd)) <= XGearCCCfg::AltP(TEXT("BarrierHalfDeg"), Alt::BarrierHalfDeg))
			{
				const float Kb = XGearCCCfg::AltP(TEXT("BarrierDamageK"), Alt::BarrierDamageK);
				BarrierAbsorbed += Amount * (1.f - Kb);
				++BarrierHits;
				Target->Sk.BarrierAbsorbed += Amount * (1.f - Kb);
				++Target->Sk.BarrierHits;
				Amount *= Kb;
			}
		}
	}'''
), (
'''	Target->HP -= Dealt;''',
'''	Target->HP -= Dealt;
	// 🔴 docs/78 §5t: ジャマーは攻撃を受けると 3 秒 透明になれない（右クリックの透明は解ける・ミラージュの透明は解けない）
	if ((R5t & 1) != 0 && Target->RoleIdx == 4 && Dealt > 0.f)
	{
		Target->Sk.CloakLockUntil = Now() + XGearCCCfg::AltP(TEXT("CloakHitLockSec"), Alt::CloakHitLockSec);
		if (Target->Sk.bCloakOn)
		{
			Target->Sk.bCloakOn = false; Target->Sk.bAltOn = false; Target->Sk.bAltNeedRelease = true;
			++Target->Sk.CloakBreaksHit; ++CloakHitBreaks;
			if (Now() >= Target->Sk.MirageCloakUntil) { Target->AltBits &= ~uint8(1); }
			if (AltLogN < 600) { ++AltLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s 透明 切（攻撃を受けた ← %s・%.0f）= %.0f 秒 なれない"), MatchT(), *Target->GetName(), From ? *From->GetName() : TEXT("—"), Dealt, XGearCCCfg::AltP(TEXT("CloakHitLockSec"), Alt::CloakHitLockSec)); }
		}
	}'''
), (
'''	LogFF(TEXT("試合の終わり"));
	LogDecoyRepSend(TEXT("試合の終わり"));''',
'''	LogFF(TEXT("試合の終わり"));
	Log5t(TEXT("試合の終わり"));   // 🔴 docs/78 §5t の計器
	LogDecoyRepSend(TEXT("試合の終わり"));'''
), (
'''			if (E->Team == t || E->bDead || E->MaxHP <= 0.f) { continue; }
			bool bSeen = Ts->IsMarked(*E, Now());
			for (TActorIterator<AXGearCCPawn> A(GetWorld()); A && !bSeen; ++A)
			{
				if (A->Team != t || A->bDead || A->bIsDecoy || A->MaxHP <= 0.f) { continue; }
				const FVector Pa = A->GetActorLocation() + FVector(0.f, 0.f, 80.f), Pe = E->GetActorLocation() + FVector(0.f, 0.f, 80.f);
				if (FVector::DistSquared(Pa, Pe) > FMath::Square(SpotRangeCm)) { continue; }''',
'''			if (E->Team == t || E->bDead || E->MaxHP <= 0.f) { continue; }
			bool bSeen = Ts->IsMarked(*E, Now());
			const float SpotR = E->IsCloaked() ? XGearCCCfg::AltP(TEXT("CloakRevealM"), Alt::CloakRevealM) * 100.f : SpotRangeCm;   // 🔴 §5t: 透明の敵は印か、ぶつかる距離だけ
			for (TActorIterator<AXGearCCPawn> A(GetWorld()); A && !bSeen; ++A)
			{
				if (A->Team != t || A->bDead || A->bIsDecoy || A->MaxHP <= 0.f) { continue; }
				const FVector Pa = A->GetActorLocation() + FVector(0.f, 0.f, 80.f), Pe = E->GetActorLocation() + FVector(0.f, 0.f, 80.f);
				if (FVector::DistSquared(Pa, Pe) > FMath::Square(SpotR)) { continue; }'''
), (
'''void UXGearCCRules::Begin()
{''',
'''void UXGearCCRules::Begin()
{
	R5t = XGearCCCfg::Skill5t() & 255;   // 🔴 docs/78 §5t'''
)])

# ---------------------------------------------------------------- 弾（XGearCCCombat.cpp）
patch("XGearCCCombat.cpp", [(
'''	if (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）
	P->LastFireT = Now();   // 🔴 段 5: 撃ったのは見える出来事（bot の目）''',
'''	if (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）
	P->LastFireT = Now();   // 🔴 段 5: 撃ったのは見える出来事（bot の目）
	// 🔴 docs/78 §5t: 右クリックの透明は撃つと解ける（離して押し直すまで入らない）。ミラージュの透明は解けない
	if ((R5t & 1) != 0 && P->RoleIdx == 4 && P->Sk.bCloakOn)
	{
		P->Sk.bCloakOn = false; P->Sk.bAltOn = false; P->Sk.bAltNeedRelease = true;
		++P->Sk.CloakBreaksFire; ++CloakFireBreaks;
		if (Now() >= P->Sk.MirageCloakUntil) { P->AltBits &= ~uint8(1); }
		if (AltLogN < 600) { ++AltLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] t=%.2f %s 透明 切（撃った）"), MatchT(), *P->GetName()); }
	}'''
), (
'''	P->MultiFire(Origin, Base.Vector(), uint8(WI));   // 見せ弾（全員・Unreliable）。散り方は表から両側で同じ式（PelletDir）
}''',
'''	P->MultiFire(Origin, Base.Vector(), uint8(WI));   // 見せ弾（全員・Unreliable）。散り方は表から両側で同じ式（PelletDir）
	if ((R5t & 2) != 0 && P->RoleIdx == 4 && !P->bIsDecoy) { FireDecoyShots(P, Base, Origin); }   // 🔴 docs/78 §5t: 本体が撃つと分身も撃つ
}

// 🔴 docs/78 §5t（Ric 2026-11-24）: 本体が撃つと分身も撃つ = 分身ごとに、本物の狙う点（砲口から撃つ向きへ射程まで・当たる物があればそこ）へ向けて同じ武器を 1 回。
//    弾のダメージ = 本物 × CloneShotK・持ち主 = 本物（成績・奥の手・当たりの知らせ）・砲口と見せ弾と「撃った」の出来事 = 分身・巻き戻しなし
void UXGearCCRules::FireDecoyShots(AXGearCCPawn* P, const FRotator& Base, const FVector& Origin)
{
	const int32 WI = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1);
	const FWeapon& W = Weapons[WI];
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	Obj.AddObjectTypesToQuery(ECC_Pawn);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCDecoyAim), false);
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == P->Team) { Q.AddIgnoredActor(*It); } }
	FHitResult H;
	const FVector End = Origin + Base.Vector() * (W.RangeM * 100.f);
	const FVector AimPt = GetWorld()->LineTraceSingleByObjectType(H, Origin, End, Obj, Q) ? FVector(H.ImpactPoint) : End;
	const float K = XGearCCCfg::AltP(TEXT("CloneShotK"), Alt::CloneShotK);
	for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList)
	{
		AXGearCCPawn* D = Dw.Get();
		if (!D || D->DecoyOf.Get() != P || D->IsActorBeingDestroyed() || D->bDead || !D->Move) { continue; }
		FVector Dir = AimPt - D->GetActorLocation();
		if (!Dir.Normalize()) { continue; }
		const FVector Od = D->MuzzleWorld(Dir);
		if (D->MuzzleBlocked(Od)) { continue; }
		const FRotator Bd = (AimPt - Od).GetSafeNormal().Rotation();
		D->LastFireT = Now();
		for (int32 i = 0; i < W.Count; ++i)
		{
			FProj Pr;
			Pr.Owner = P;
			Pr.Team = P->Team;
			Pr.Weapon = WI;
			Pr.Pos = Od;
			Pr.Dir = PelletDir(W, i, Bd);
			Pr.Dir0 = Pr.Dir;
			Pr.DmgK = K;
			Pr.bNoRewind = true;
			Projs.Add(Pr);
			++CloneShots;
		}
		D->MultiFire(Od, Bd.Vector(), uint8(WI));
	}
}'''
), (
'''				const AXGearCCPawn* T = Cast<AXGearCCPawn>(E);
				if (!T || T->bDead) { continue; }''',
'''				const AXGearCCPawn* T = Cast<AXGearCCPawn>(E);
				if (!T || T->bDead) { continue; }
				if (T->IsCloaked()) { continue; }   // 🔴 §5t: 透明の敵へは誘導しない（見えない）'''
), (
'''		const float RewSec = RewindSecOf(Pr.Owner.Get(), Pr.Weapon);''',
'''		const float RewSec = Pr.bNoRewind ? 0.f : RewindSecOf(Pr.Owner.Get(), Pr.Weapon);   // 🔴 §5t: 分身の弾は巻き戻さない'''
), (
'''				const float D = ApplyDamage(T, Wp.Damage * K * OverK * BalDmgK(Pr.Weapon), Pr.Owner.Get(), Wp.Name);
				if (D > 0.f)
				{
					++ShotsHit;''',
'''				const float D = ApplyDamage(T, Wp.Damage * K * OverK * BalDmgK(Pr.Weapon) * Pr.DmgK, Pr.Owner.Get(), Wp.Name);
				if (D > 0.f)
				{
					++ShotsHit;
					if (Pr.DmgK < 0.999f) { ++CloneHits; CloneDamage += D; }   // 🔴 §5t の計器'''
), (
'''					Dr->HP -= Wp.Damage * BalDmgK(Pr.Weapon);   // 段 7 L-2: 主射撃のダメージ全部に同じ倍率''',
'''					Dr->HP -= Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK;   // 段 7 L-2: 主射撃のダメージ全部に同じ倍率'''
), (
'''				const float Dw = Wl->DamageNode(Hit.GetComponent(), Wp.Damage * BalDmgK(Pr.Weapon), Pr.Team, bBroke);''',
'''				const float Dw = Wl->DamageNode(Hit.GetComponent(), Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK, Pr.Team, bBroke);'''
), (
'''				FieldHP[CanopyIdx] -= Wp.Damage * BalDmgK(Pr.Weapon);''',
'''				FieldHP[CanopyIdx] -= Wp.Damage * BalDmgK(Pr.Weapon) * Pr.DmgK;'''
), (
'''			const float D = ApplyDamage(T, W.Damage * W.SplashK * BalDmgK(Pr.Weapon), Pr.Owner.Get(), W.Name);''',
'''			const float D = ApplyDamage(T, W.Damage * W.SplashK * BalDmgK(Pr.Weapon) * Pr.DmgK, Pr.Owner.Get(), W.Name);'''
)])

# includes
p = os.path.join(SRC, "XGearCCRules.cpp")
s = io.open(p, encoding="utf-8").read()
if '#include "XGearCCCfg.h"' not in s:
    s = s.replace('#include "XGearCCRules.h"', '#include "XGearCCRules.h"\n#include "XGearCCCfg.h"', 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("p277 ok")
