// XGearCCCombatView3 — P1 VFX 第 2 段（docs/78 §5z-9）: スキルと奥の手の「出した瞬間」の効果（xgear.CCFxSet ≥ 2）。
//   🔴 見えだけ・網に足す物 0: 読むのは、どの機械にも今 届いている物の変わり目だけ
//      （区画 Fields が増えた・壁とドローンのアクタが現れた・機体の全員向けの欄 AltBits / StatusBits / BeamAlly / BeamFoe が変わった・機体が倒れずに消えた）。
//   🔴 敵の機体に付く物は、見通しの門（XGearCCVfx::FoeSeen）と透明の門（IsLookGone）を通す。区画・壁は全員に見えている物 = 門は要らない。
//   🔴 影分身: 現れた瞬間は、新しい機体にも、すぐ横（4 m）の同じチームの機体にも、同じ効果を 1 回ずつ出す（片方だけに出すと本物と分身の見分けになる）。
//      どちらの側も見通しの門を通す・新しい機体が見えていない時はどちらにも出さない（網の監査 第 2 段 破-1）。消えた瞬間（倒れずにアクタが消えた）も出す = 消えた事はもう全員に見えている。
//   溜め（予備の動き）: 規則が溜めを持つ物（壁の 0.4 秒・レイの 1.5 秒・道の 0.25 秒）は、その間の見えを足す。持たない物は、効果の最初の 80 ms を溜めに使う（規則は変えない）。
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "ProfilingDebugging/MiscTrace.h"
#include "XGearCCCombatView.h"
#include "XGearCCFx2.h"
#include "XGearCCVfx.h"
#include "XGearCCCfg.h"
#include "XGearCCPawn.h"
#include "XGearCCMovement.h"
#include "XGearCCWall.h"
#include "XGearCCDrone.h"
#include "XGearCCGameState.h"
#include "XGearCCTuning.h"
#include "EngineUtils.h"
#include "Engine/World.h"

namespace
{
	FVector FloorUnder(UWorld* W, const FVector& P, float UpCm = 80.f, float DownCm = 600.f)
	{
		FCollisionObjectQueryParams Obj;
		Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		FHitResult H;
		if (W->LineTraceSingleByObjectType(H, P + FVector(0.f, 0.f, UpCm), P - FVector(0.f, 0.f, DownCm), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCFx3Floor), false))) { return FVector(H.ImpactPoint); }
		return P - FVector(0.f, 0.f, 40.f);
	}
	const FRotator UpRot(90.f, 0.f, 0.f);   // 面に貼る板・上へ噴く物の向き（効果の前の軸 = 上）
}

void AXGearCCCombatView::TickFx3(float Dt)
{
	TRACE_CPUPROFILER_EVENT_SCOPE(XG_CV_TickFx3);
	UWorld* W = GetWorld();
	if (!W || !XGearCCFx2::On(W, 2)) { if (SkSeen.Num() > 0) { SkSeen.Reset(); SkFields.Reset(); SkWalls.Reset(); SkDrones.Reset(); SkRays.Reset(); SkZones.Reset(); } SkWallAt.Reset(); SkStartT = -1.f; return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	if (!GS) { return; }
	const float NowS = GS->Now();
	const int32 Lt = XGearCCCfg::LocalTeam(W);
	const bool bUnk3 = XGearCCCfg::LocalUnknown(W);   // 🔴 RI1 段 3（C-458）
	if (SkStartT < 0.f) { SkStartT = W->GetTimeSeconds(); }
	using namespace XGearCC;

	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx3_Fields");
	// ---- 区画（全員に届く）: 出た瞬間に 1 回 ----
	for (const FXGearCCField& Fd : GS->Fields)
	{
		const uint32 Key = XGearCCFieldKey(Fd);
		if (SkFields.Contains(Key)) { continue; }
		SkFields.Add(Key);
		if (NowS >= Fd.EndTime) { continue; }
		const bool bAlly = int32(Fd.Team) == Lt;
		const FVector P0 = FVector(Fd.Pos);
		switch (Fd.Kind)
		{
		case 1: XGearCCFx2::Skill(W, TEXT("Sk_Heal"), FloorUnder(W, P0) + FVector(0.f, 0.f, 6.f), UpRot, bAlly, 0); break;
		case 2: XGearCCFx2::Skill(W, TEXT("Sk_Anchor"), FloorUnder(W, P0) + FVector(0.f, 0.f, 6.f), UpRot, bAlly, 1); break;
		case 3: XGearCCFx2::Skill(W, TEXT("Sk_Canopy"), FloorUnder(W, P0) + FVector(0.f, 0.f, 6.f), UpRot, bAlly, 2); break;
		default: break;
		}
		if (Fd.Kind >= 1 && Fd.Kind <= 3) { FSkZone Z; Z.Pos = FloorUnder(W, P0) + FVector(0.f, 0.f, 6.f); Z.End = Fd.EndTime; Z.Next = NowS + 0.9f; Z.Kind = Fd.Kind; Z.bAlly = bAlly; SkZones.Add(Z); }
		switch (Fd.Kind)
		{
		case 4:
		{
			// サテライトレイ = 前触れ（規則の溜め 1.5 秒）→ 着弾。着弾は区画の終わりの時刻に出す
			XGearCCFx2::Skill(W, TEXT("Sk_Ray_Mark"), FloorUnder(W, P0) + FVector(0.f, 0.f, 8.f), UpRot, bAlly, 3);
			FSkRay Ry; Ry.Pos = FloorUnder(W, P0); Ry.End = Fd.EndTime; Ry.bAlly = bAlly; Ry.Shake = (Fd.StartTime > 0.f) ? 0.35f : 1.f;   // 🔴 docs/78 §5z-15: 衛星攻撃は 9 発 = 1 発の揺れを小さく
			SkRays.Add(Ry);
			break;
		}
		case 5:
			// 同じ種類 5 = ゲートインパクト（半径 14 m）とジャミングパルス（16 m）= 半径で見分ける（前の見えと同じ決まり）
			if (FMath::IsNearlyEqual(Fd.R, Skill::PulseRM, 0.5f)) { XGearCCFx2::Skill(W, TEXT("Sk_Pulse"), FloorUnder(W, P0) + FVector(0.f, 0.f, 8.f), UpRot, bAlly, 5, Fd.R); }
			else { if (!X6On(2)) { XGearCCFx2::Skill(W, TEXT("Sk_Impact"), FloorUnder(W, P0) + FVector(0.f, 0.f, 8.f), UpRot, bAlly, 4, Fd.R); } XGearCCFeel::NearBlast(W, P0, 30.f, 0.6f); }   // 🔴 VFX の本作成・1 回目: 新しい衝撃（XGearCCCombatView10.cpp）の時は、前の粒と細い輪を出さない
			break;
		case 6: XGearCCFx2::Skill(W, TEXT("Sk_Road"), FloorUnder(W, P0) + FVector(0.f, 0.f, 30.f), FRotator(0.f, Fd.Yaw, 0.f), bAlly, 6); break;
		default: break;
		}
	}
	if (SkFields.Num() > 1024) { SkFields.Reset(); for (const FXGearCCField& Fd : GS->Fields) { SkFields.Add(XGearCCFieldKey(Fd)); } }
	// 続いている区画の脈（r1: 出た瞬間の後に、続いている間の見えが無い）
	for (int32 i = SkZones.Num() - 1; i >= 0; --i)
	{
		FSkZone& Z = SkZones[i];
		// 🔴 RI1 段 5a: 天蓋の終わりが延びた（補修キット）= 脈の終わりも追う（下の「同じ区画か」は終わりの時刻で見ている）
		if (Z.Kind == 3) { for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == 3 && Fd.EndTime > Z.End + 0.06f && FVector::DistSquared2D(FVector(Fd.Pos), Z.Pos) < FMath::Square(60.0)) { Z.End = Fd.EndTime; break; } } }
		if (NowS >= Z.End - 0.3f) { SkZones.RemoveAtSwap(i); continue; }
		if (NowS < Z.Next) { continue; }
		// 区画が早く消えた（天蓋が割れた・掃除）= もう無い区画の脈を出さない（網の監査 第 2 段 直-1 = 盤面が読める）
		bool bLive = false;
		for (const FXGearCCField& Fd : GS->Fields) { if (Fd.Kind == Z.Kind && FMath::Abs(Fd.EndTime - Z.End) < 0.06f && FVector::DistSquared2D(FVector(Fd.Pos), Z.Pos) < FMath::Square(60.0)) { bLive = true; break; } }
		if (!bLive) { SkZones.RemoveAtSwap(i); continue; }
		Z.Next = NowS + 0.9f;
		XGearCCFx2::Skill(W, Z.Kind == 1 ? TEXT("Sk_Zone_Heal") : Z.Kind == 2 ? TEXT("Sk_Zone_Anchor") : TEXT("Sk_Zone_Canopy"), Z.Pos, UpRot, Z.bAlly, 21);
	}
	// レイの着弾（重い一撃）
	for (int32 i = SkRays.Num() - 1; i >= 0; --i)
	{
		if (NowS < SkRays[i].End) { continue; }
		if (NowS < SkRays[i].End + 0.5f)
		{
			XGearCCFx2::Skill(W, TEXT("Sk_Ray_Strike"), SkRays[i].Pos + FVector(0.f, 0.f, 6.f), UpRot, SkRays[i].bAlly, 7);
			XGearCCFeel::NearBlast(W, SkRays[i].Pos, 40.f, 0.9f * SkRays[i].Shake);
		}
		SkRays.RemoveAtSwap(i);
	}

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx3_Walls");
	// ---- 壁（アクタが現れた瞬間 = 規則の溜め 0.4 秒の頭）----
	for (AXGearCCWall* Wl : FrWalls)
	{
		{
			FSkWallAt& Wa = SkWallAt.FindOrAdd(Wl);
			if (Wa.bEnded && NowS < Wl->EndTime - 0.05f) { Wa.bEnded = false; }   // 🔴 RI1 段 5a（J の 2 d）: 終わりの時刻が延びた（補修キット）= 「終わった」を戻す
			Wa.Pos = Wl->GetActorLocation(); Wa.Yaw = Wl->GetActorRotation().Yaw; Wa.Team = int32(Wl->Team); Wa.Left = Wa.bEnded ? 0 : int32(Wl->Mask); Wa.bCrest = Wl->IsCrest();
			// 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 8）: 寿命の終わり = 壁のアクタが消えるのを待たずに、終わりの時刻のコマで割れの絵へ替える（消えたのを次のコマで見つけると、1 コマ何も無い）
			if (Wa.bCrest && Wa.Left != 0 && X5On(8) && NowS > Wl->SolidTime && NowS >= Wl->EndTime)
			{
				const uint8 L0 = uint8(Wa.Left);
				Wa.bEnded = true; Wa.Left = 0;
				const FVector Rt = Wl->GetActorRightVector();
				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i) { if ((L0 & (1 << i)) != 0) { AddX5Break(Wa.Pos + Rt * (float(i - 2) * XGearCC::Skill::WallNodeWM * 100.f), Wa.Yaw, i, Wa.Team, 0.f, 1.f, Wl, L0); } }
			}
		}
		if (SkWalls.Contains(Wl)) { continue; }
		SkWalls.Add(Wl);
		if (NowS > Wl->SolidTime + 1.0f) { continue; }   // 途中から見えた壁（遅れて入った）には出さない
		if (Wl->IsCrest() && X5On(8)) { continue; }   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 8）: 前の壁の合図（花の形に開く結晶）は出さない = 進む壁そのものが合図
		XGearCCFx2::Skill(W, TEXT("Sk_Wall"), FloorUnder(W, Wl->GetActorLocation()) + FVector(0.f, 0.f, 6.f), FRotator(0.f, Wl->GetActorRotation().Yaw, 0.f), int32(Wl->Team) == Lt, 8);
	}
	for (auto It = SkWalls.CreateIterator(); It; ++It) { if (!It->IsValid()) { It.RemoveCurrent(); } }
	for (auto It = SkWallAt.CreateIterator(); It; ++It)
	{
		if (It.Key().IsValid()) { continue; }
		// 壁が消えた（時間切れ・最後の節が割れた）= 残っていた節が在れば、崩れて落ちる効果（r3: 枠がぷつりと消えた）
		if (It.Value().Left != 0 && It.Value().bCrest && X5On(8))   // 🔴 RI1 VFX の磨き込み（xgear.CCRiVfx の 8）: 残った節が、割れて自分の重さで崩れ落ちる
		{
			const FSkWallAt& Wa = It.Value();
			const FVector Rt = FRotator(0.f, Wa.Yaw, 0.f).RotateVector(FVector::RightVector);
			for (int32 i = 0; i < AXGearCCWall::NodeN; ++i) { if ((Wa.Left & (1 << i)) != 0) { AddX5Break(Wa.Pos + Rt * (float(i - 2) * XGearCC::Skill::WallNodeWM * 100.f), Wa.Yaw, i, Wa.Team, 0.f, 1.f, nullptr, uint8(Wa.Left)); } }
		}
		else if (It.Value().Left != 0) { XGearCCFx2::Skill(W, TEXT("Sk_Wall_End"), FloorUnder(W, It.Value().Pos) + FVector(0.f, 0.f, 120.f), FRotator(0.f, It.Value().Yaw, 0.f), It.Value().Team == Lt, 8); }
		It.RemoveCurrent();
	}

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx3_Drones");
	// ---- ドローン（現れた・張り付いた）----
	for (AXGearCCDrone* D : FrDrones)
	{
		bool* Was = SkDrones.Find(D);
		const bool bAlly = int32(D->Team) == Lt;
		if (!Was) { SkDrones.Add(D, D->bAttached); XGearCCFx2::Skill(W, TEXT("Sk_Drone"), D->GetActorLocation(), FRotator::ZeroRotator, bAlly, 9); continue; }
		if (D->bAttached && !*Was) { XGearCCFx2::Skill(W, TEXT("Sk_Drone_Bite"), D->GetActorLocation() - FVector(0.f, 0.f, 120.f), UpRot, bAlly, 10); }
		*Was = D->bAttached;
	}
	for (auto It = SkDrones.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }

	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	TRACE_CPUPROFILER_EVENT_MANUAL_START("XG_Fx3_Pawns");
	// ---- 機体の全員向けの欄の変わり目 ----
	for (AXGearCCPawn* P : FrPawns)
	{
		FSkSeen* S = SkSeen.Find(P);
		const bool bFly = P->Move && P->Move->bFlying;
		if (!S)
		{
			// 分身が現れた瞬間: 新しく見えた機体のすぐ横（4 m）に同じチームの機体が居る = 分かれた。新しい機体にも、横の機体にも同じ効果（本物と分身の見分けにならない）。試合の頭の 3 秒は数えない
			float SplitT = -9.f;
			if (SkStartT >= 0.f && W->GetTimeSeconds() - SkStartT > 3.f && !P->bDead && !P->IsLookGone())
			{
				for (AXGearCCPawn* O : FrPawns)
				{
					if (O == P || O->Team != P->Team || O->bDead || O->IsLookGone() || FVector::DistSquared(O->GetActorLocation(), P->GetActorLocation()) > FMath::Square(400.0)) { continue; }
					if ((bUnk3 || P->Team != Lt) && !XGearCCVfx::FoeSeen(W, P, Lt)) { break; }
					XGearCCFx2::Skill(W, TEXT("Sk_Split"), P->GetActorLocation() + FVector(0.f, 0.f, 30.f), FRotator::ZeroRotator, P->Team == Lt, 22);
					SplitT = W->GetTimeSeconds();   // 機体ごとに 1 回（後から現れた隣の分身が、この機体にもう 1 回出さない）
					FSkSeen* So = SkSeen.Find(O);
					if (So && W->GetTimeSeconds() - So->SplitAt > 0.5f && ((!bUnk3 && O->Team == Lt) || XGearCCVfx::FoeSeen(W, O, Lt))) { So->SplitAt = W->GetTimeSeconds(); XGearCCFx2::Skill(W, TEXT("Sk_Split"), O->GetActorLocation() + FVector(0.f, 0.f, 30.f), FRotator::ZeroRotator, O->Team == Lt, 22); }
					break;
				}
			}
			FSkSeen N; N.Alt = P->AltBits; N.Status = P->StatusBits; N.bFly = bFly; N.BeamA = P->BeamAlly; N.BeamF = P->BeamFoe; N.LastPos = P->GetActorLocation(); N.Team = P->Team; N.bDown = P->bDead; N.Yaw = P->GetActorRotation().Yaw; N.SplitAt = SplitT;
			SkSeen.Add(P, N);
			continue;
		}
		const bool bAlly = !bUnk3 && P->Team == Lt;   // 🔴 RI1 段 3（C-458）
		XGearCCCfg::NoMeNote(W, 6, P->Team, bAlly);
		const FVector Pos = P->GetActorLocation();
		const bool bGone = P->bDead || P->IsLookGone();
		// 敵の機体に付く物 = 見通しの門（味方と自機はそのまま）
		auto Seen = [&]() { return bAlly || XGearCCVfx::FoeSeen(W, P, Lt); };
		const uint8 AltUp = uint8(P->AltBits & ~S->Alt), AltDn = uint8(S->Alt & ~P->AltBits);
		const uint8 StUp = uint8(P->StatusBits & ~S->Status);
		if (!P->bDead)
		{
			// バリア（AltBits 2）: 張った瞬間 = 前に面が立つ
			if ((AltUp & 2) && !P->IsLookGone() && !XGearCCFx2::DefMesh(W) && Seen())
			{
				const float Yb = float(P->AltYaw8) * 360.f / 256.f;
				XGearCCFx2::Skill(W, TEXT("Sk_Barrier"), Pos + FRotator(0.f, Yb, 0.f).Vector() * (Alt::BarrierAheadM * 100.f) + FVector(0.f, 0.f, 40.f), FRotator(0.f, Yb, 0.f), bAlly, 11);
			}
			// 透明（AltBits 1）: 消える瞬間 / 現れる瞬間（敵は、消える前に見えていた時だけ・現れた後に見えている時だけ）
			if ((AltUp & 1) && (bAlly || S->bSeen)) { XGearCCFx2::Skill(W, TEXT("Sk_Cloak"), Pos + FVector(0.f, 0.f, 30.f), FRotator::ZeroRotator, bAlly, 12); }
			if ((AltDn & 1) && Seen()) { XGearCCFx2::Skill(W, TEXT("Sk_Cloak"), Pos + FVector(0.f, 0.f, 30.f), FRotator::ZeroRotator, bAlly, 12); }
			if (!bGone)
			{
				// 状態が付いた瞬間（当てられた側の機体に）: 1 麻痺 / 4 封印 / 8 破甲。色 = 付けた側のチーム（= 当てられた機体の相手）
				if (StUp != 0 && Seen())
				{
					if ((StUp & 8) && !X6On(1)) { XGearCCFx2::Skill(W, TEXT("Sk_Break"), Pos + FVector(0.f, 0.f, 40.f), FRotator::ZeroRotator, !bAlly, 13); }
					if (StUp & 1) { XGearCCFx2::Skill(W, TEXT("Sk_Stun"), Pos + FVector(0.f, 0.f, 50.f), FRotator::ZeroRotator, !bAlly, 14); }
					if (StUp & 4) { XGearCCFx2::Skill(W, TEXT("Sk_Seal"), Pos + FVector(0.f, 0.f, 50.f), FRotator::ZeroRotator, !bAlly, 15); }
				}
				// ビームの出し始め（リペア / スタン）
				if (P->BeamAlly && S->BeamA.Get() != P->BeamAlly && Seen()) { XGearCCFx2::Skill(W, TEXT("Sk_Beam"), Pos + FVector(0.f, 0.f, 50.f), (P->BeamAlly->GetActorLocation() - Pos).Rotation(), bAlly, 16); }
				if (P->BeamFoe && S->BeamF.Get() != P->BeamFoe && Seen()) { XGearCCFx2::Skill(W, TEXT("Sk_Beam"), Pos + FVector(0.f, 0.f, 50.f), (P->BeamFoe->GetActorLocation() - Pos).Rotation(), bAlly, 16); }
				// 飛行: 離陸 / 着地
				if (bFly != S->bFly && Seen()) { XGearCCFx2::Skill(W, bFly ? TEXT("Sk_Fly_Up") : TEXT("Sk_Fly_Land"), FloorUnder(W, Pos, 80.f, 2400.f) + FVector(0.f, 0.f, 6.f), UpRot, bAlly, bFly ? 17 : 18); }
				// ブレードラッシュ: 位置の差の速さから読む（前の見えと同じ決まり = 0.12 秒の窓で 45 m/s を越えた）
				S->DashWin += Dt;
				if (S->DashWin >= 0.12f)
				{
					const float Sp = float(FVector::Dist2D(Pos, S->DashFrom)) / FMath::Max(S->DashWin, 0.01f) / 100.f;
					if (P->RoleIdx == 0 && Sp > 45.f && Sp < 110.f && NowS - S->DashAt > 0.6f && Seen())   // アサルトだけ・速すぎる動き（置き直し・復帰）は数えない
					{
						S->DashAt = NowS;
						const FVector Dir = (Pos - S->DashFrom).GetSafeNormal2D();
						XGearCCFx2::Skill(W, TEXT("Sk_Dash"), FloorUnder(W, S->DashFrom) + FVector(0.f, 0.f, 40.f), Dir.Rotation(), bAlly, 19);
					}
					S->DashWin = 0.f; S->DashFrom = Pos;
				}
			}
		}
		// 見えていたか（消えた瞬間の効果の門）= 0.2 秒ごと（毎フレーム 見通しの線を引かない）
		S->SeenT += Dt;
		if (S->SeenT >= 0.2f) { S->SeenT = 0.f; S->bSeen = !bGone && (bAlly || XGearCCVfx::FoeSeen(W, P, Lt)); }
		S->Alt = P->AltBits; S->Status = P->StatusBits; S->bFly = bFly; S->BeamA = P->BeamAlly; S->BeamF = P->BeamFoe; S->LastPos = Pos; S->Team = P->Team; S->bDown = P->bDead; S->Yaw = P->GetActorRotation().Yaw;
	}
	TRACE_CPUPROFILER_EVENT_MANUAL_END();
	// 倒れずに消えた機体（影分身が割れた・人が抜けた）= 消えた所に割れる効果。消えた事は全員に見えている = 見分けにならない
	for (auto It = SkSeen.CreateIterator(); It; ++It)
	{
		if (It.Key().IsValid()) { continue; }
		const FSkSeen& S = It.Value();
		if (!S.bDown && S.bSeen) { XGearCCFx2::Skill(W, TEXT("Sk_Pop"), S.LastPos + FVector(0.f, 0.f, 30.f), FRotator(0.f, S.Yaw, 0.f), S.Team == Lt, 20); }
		It.RemoveCurrent();
	}
}
