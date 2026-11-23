# -*- coding: utf-8 -*-
"""p276: docs/78 §5t 機体 = 運動へ道と進む壁を入れる・透明の見え・スコープのカメラ。py -3 -X utf8 p276_pawn_alt.py"""
import io, os
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "ue", "cpp_src", "XGear")


def patch(name, pairs):
    p = os.path.join(SRC, name)
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        if s.count(new) == 1 and s.count(old) == 0:
            continue   # 当てた後（もう一度回しても同じ）
        assert s.count(old) == 1, (name, old[:90])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


patch("XGearCCPawn.h", [(
'''	UPROPERTY() TObjectPtr<class UStaticMeshComponent> BarrierMesh;   // ディフェンダーのバリアの見え（仮・当たり無し）
	UPROPERTY() TObjectPtr<class UMaterialInstanceDynamic> BarrierMID;
	void TickAltLook(float Dt);       // 透明・バリア・スコープの見え（手元）''',
'''	void TickAltLook(float Dt);       // 透明・スコープの見え（手元）。バリアの板は見えの器（AXGearCCCombatView）が描く'''
), (
'''	float BaseArmCm = 300.f, BaseFovDeg = 88.f, BasePitchDeg = -8.f;   // ApplyCameraCfg が書く（エイムとブーストの画面側の基底）''',
'''	float BaseArmCm = 300.f, BaseFovDeg = 88.f, BasePitchDeg = -8.f;   // ApplyCameraCfg が書く（エイムとブーストの画面側の基底）
	FVector BasePivotRel = FVector::ZeroVector;   // 🔴 §5t: アームの根の相対位置（ApplyCameraCfg が書く = スコープを抜けたらここへ戻す）
	bool bScopePivotDirty = false;'''
)])

patch("XGearCCPawn.cpp", [(
'''	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm + PivotLiftCm));
	if (Arm->IsUsingAbsoluteRotation())''',
'''	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm + PivotLiftCm));
	BasePivotRel = Arm->GetRelativeLocation();   // 🔴 §5t: スコープを抜けたらここへ戻す
	bScopePivotDirty = false;
	if (Arm->IsUsingAbsoluteRotation())'''
), (
'''		if (PC->PlayerInput)
		{
			MX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);
			MY = PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);
		}''',
'''		if (PC->PlayerInput)
		{
			MX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);
			MY = PC->PlayerInput->GetRawKeyValue(EKeys::MouseY);
		}
		if (ScopeVis > 0.f) { const float Sk = ScopeSensK(); MX *= Sk; MY *= Sk; }   // 🔴 §5t: スコープの間は画角の比で感度を下げる（同じ量のマウスで画面の同じ割合が動く）'''
), (
'''		Cam->SetFieldOfView(BaseFovDeg + FovAdd);
		Arm->TargetArmLength = BaseArmCm + BoostArmM * M2Cm * FMath::SmoothStep(0.f, 1.f, BoostVis);
	}''',
'''		Cam->SetFieldOfView(BaseFovDeg + FovAdd);
		Arm->TargetArmLength = BaseArmCm + BoostArmM * M2Cm * FMath::SmoothStep(0.f, 1.f, BoostVis);
	}
	// ---- 🔴 docs/78 §5t: アサルトのスコープ = 主観視点（アームを縮めて根を機首の上へ）+ 画角を絞る。毎フレーム基底から作る = 抜けると前のアーム・画角・根へ戻る ----
	{
		const float Rate = bScopeWant ? (1.f / XGearCC::Alt::ScopeInSec) : (1.f / XGearCC::Alt::ScopeOutSec);
		ScopeVis = FMath::FInterpConstantTo(ScopeVis, bScopeWant ? 1.f : 0.f, Dt, Rate);
		const float Sv = FMath::SmoothStep(0.f, 1.f, ScopeVis);
		if (Sv > 0.f)
		{
			const FVector Nose(HullLenM * M2Cm * 0.30f, 0.f, HullHgtM * M2Cm * 0.55f + 18.f);   // 機首の少し上（胴体は隠す = TickAltLook）
			Cam->SetFieldOfView(FMath::Lerp(Cam->FieldOfView, XGearCC::Alt::ScopeFovDeg, Sv));
			Arm->TargetArmLength = FMath::Lerp(Arm->TargetArmLength, 0.f, Sv);
			Arm->SetRelativeLocation(FMath::Lerp(BasePivotRel, Nose, Sv));
			bScopePivotDirty = true;
		}
		else if (bScopePivotDirty)
		{
			Arm->SetRelativeLocation(BasePivotRel);
			bScopePivotDirty = false;
			UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] スコープを抜けた: アーム %.1f m（基底 %.1f）・画角 %.1f°（基底 %.1f）・根 %.0f cm（基底 %.0f）"), Arm->TargetArmLength / M2Cm, BaseArmCm / M2Cm, Cam->FieldOfView, BaseFovDeg, Arm->GetRelativeLocation().Z, BasePivotRel.Z);
		}
	}'''
), (
'''	TickAllySil();   // p228: 壁越しの味方の影（胴体を隠す口・縁の光の塗り直しの後）''',
'''	TickAllySil();   // p228: 壁越しの味方の影（胴体を隠す口・縁の光の塗り直しの後）
	TickAltLook(DeltaSeconds);   // 🔴 docs/78 §5t: 透明・スコープの見え（縁の光の塗り直しの後 = 毎フレーム当て直す）'''
), (
'''	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる''',
'''	// 🔴 docs/78 §5t: 追い風の道（区画の種類 6）と進む壁を運動へ入れる（配られた値 = 両側で同じ判定）。クライアントの自機はサーバーより先を踏んでいる分の時刻で読む
	if (Move)
	{
		Move->NRoad = 0;
		Move->NWave = 0;
		const AXGearCCGameState* GSr = AXGearCCGameState::Get(GetWorld());
		if (GSr && !bDead)
		{
			const float Tn = GSr->Now() + NetLeadSec();
			const bool bInBase = InOwnBaseZone();
			for (const FXGearCCField& Fd : GSr->Fields)
			{
				if (Fd.Kind != 6 || Move->NRoad >= 4 || Tn < Fd.StartTime || Tn >= Fd.EndTime) { continue; }
				const bool bAlly = int32(Fd.Team) == Team;
				if (!bAlly && bInBase) { continue; }   // 自陣の拠点の区画の中では敵の減速は効かない（アンカーと同じ）
				const float K = float(bAlly ? Fd.AllyPct : Fd.FoePct) / 100.f;
				if (FMath::IsNearlyEqual(K, 1.f)) { continue; }
				const float Yr = FMath::DegreesToRadians(Fd.Yaw);
				const int32 i = Move->NRoad++;
				Move->RoadCm[i] = FVector2D(Fd.Pos.X, Fd.Pos.Y);
				Move->RoadDirW[i] = FVector2D(FMath::Cos(Yr), FMath::Sin(Yr));
				Move->RoadLenCm[i] = Fd.Len * 100.f;
				Move->RoadHalfWCm[i] = Fd.R * 100.f;
				Move->RoadZCm[i] = float(Fd.Pos.Z);
				Move->RoadK[i] = K;
			}
			for (TActorIterator<AXGearCCWall> Wt(GetWorld()); Wt && Move->NWave < 4; ++Wt)
			{
				const AXGearCCWall* Wl = *Wt;
				if (!Wl->bWave || !Wl->WaveActiveAt(Tn) || Wl->Mask == 0) { continue; }
				const int32 i = Move->NWave++;
				const float Dw = Wl->WaveDistAt(Tn);
				Move->WaveOrgCm[i] = FVector2D(Wl->WaveOrigin.X, Wl->WaveOrigin.Y);
				Move->WaveDirW[i] = Wl->WaveDir2();
				Move->WaveDistCm[i] = Dw;
				Move->WaveSpeedCms[i] = (Wl->WaveStopCm >= 0.f || Dw >= Wl->WaveMaxCm - 0.5f || Tn < Wl->WaveT0) ? 0.f : Wl->WaveSpeedCm;
				Move->WaveHalfSpanCm[i] = Wl->WaveHalfSpanCm();
				Move->WaveHalfThickCm[i] = Skill::WallThickM * 50.f;
				Move->WaveZCm[i] = Wl->WaveFloorZ;
				Move->WaveTopCm[i] = Alt::WaveTopM * 100.f;   // 表の値（両側で同じ・cvar で動かさない）
			}
		}
	}
	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる'''
), (
'''void AXGearCCPawn::SnapToFloor()''',
'''// ════ 🔴 docs/78 §5t: 右クリックのアビリティの手元の見え ════
float AXGearCCPawn::ScopeSensK() const
{
	const float Sv = FMath::SmoothStep(0.f, 1.f, ScopeVis);
	const float F1 = FMath::Lerp(BaseFovDeg, XGearCC::Alt::ScopeFovDeg, Sv);
	return FMath::Clamp(FMath::Tan(FMath::DegreesToRadians(F1 * 0.5f)) / FMath::Max(FMath::Tan(FMath::DegreesToRadians(BaseFovDeg * 0.5f)), 1e-3f), 0.1f, 1.f);
}

void AXGearCCPawn::TickAltLook(float Dt)
{
	UWorld* W = GetWorld();
	if (!W || W->GetNetMode() == NM_DedicatedServer || !Body) { return; }
	const AXGearCCGameState* GSa = AXGearCCGameState::Get(W);
	const uint8 R5 = GSa ? GSa->Rule5t : 0;
	const bool bMine = IsLocallyControlled() && IsPlayerControlled();
	// スコープ（手元の自機・アサルト）: 右クリックを押している間。EN が 0 になったら離すまで入らない（サーバーの規則と同じ決まり）
	if (bMine && Move)
	{
		const bool bHeld = Move->bSkillAlt;
		if (!bHeld) { bScopeLatch = false; }
		if (bHeld && NetSkill.EN == 0) { bScopeLatch = true; }
		const bool bWas = bScopeWant;
		bScopeWant = (R5 & 1) != 0 && RoleIdx == 0 && bHeld && !bScopeLatch && !bDead && (StatusBits & 1) == 0 && !bRigDriven && !IsFrozenByShell();
		if (bScopeWant != bWas) { UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] スコープ %s（EN %d）"), bScopeWant ? TEXT("入") : TEXT("切"), int32(NetSkill.EN)); }
	}
	else { bScopeWant = false; ScopeVis = 0.f; }
	// 透明: 0 普通 / 1 敵の画面 = 何も描かない（胴体・灯・尾ごと）/ 2 味方と自分 = 胴体を隠して色の殻だけ（半透明）・前照灯なし / 3 スコープの自機 = 胴体を隠す（主観視点）
	const int32 LocalT = XGearCCCfg::LocalTeam(W);
	int32 Want = 0;
	if (IsCloaked() && !bDead) { Want = (Team != LocalT) ? 1 : 2; }
	else if (bMine && ScopeVis > 0.5f) { Want = 3; }
	if (Want != CloakLookSeen)
	{
		const int32 Was = CloakLookSeen;
		CloakLookSeen = Want;
		SetActorHiddenInGame(bDead || Want == 1);
		if (Headlight) { Headlight->SetVisibility(Want == 0 || Want == 3); }
		if (Want == 0 && Was > 0) { if (!bShipHidden) { Body->SetVisibility(true, true); } ApplyTeamLook(); }
		static int32 LookLogN = 0;
		if (LookLogN < 40) { ++LookLogN; UE_LOG(LogTemp, Warning, TEXT("[CC-ALT] 見え %s: %d → %d（0 普通 / 1 敵の画面 = 描かない / 2 味方 = 半透明 / 3 スコープ）"), *GetName(), Was, Want); }
	}
	if (Want == 2 && !bShipHidden)
	{
		Body->SetVisibility(false, false);
		if (TeamShell) { TeamShell->SetVisibility(true); }
	}
	else if (Want == 3 && !bShipHidden) { Body->SetVisibility(false, true); }
}

void AXGearCCPawn::SnapToFloor()'''
)])

# includes: the pawn needs the wall and game state headers (probably already) - add if missing
p = os.path.join(SRC, "XGearCCPawn.cpp")
s = io.open(p, encoding="utf-8").read()
for inc in ('#include "XGearCCWall.h"', '#include "XGearCCGameState.h"', '#include "EngineUtils.h"'):
    if inc not in s:
        s = s.replace('#include "XGearCCPawn.h"', '#include "XGearCCPawn.h"\n' + inc, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("p276 ok")
