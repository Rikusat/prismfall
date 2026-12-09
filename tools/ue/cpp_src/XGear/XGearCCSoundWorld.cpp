// XGearCCSoundWorld — 世界の出来事の音（β 音の作り直し・Ric 2026-11-28）。新しい音（xgear.CCSfxSet 1）のときだけ回る。
//   🔴 読むのは手元にもう届いている値だけ（区画・壁・橋の時刻・灯の点き・機体の位置）= 網で新しく配る物は無い（敵に届く情報は増えない）。
//   🔴 位置のある音 = 距離で小さくするだけ・左右には振らない（docs/29 S1）。自機の技は HUD が鳴らす（NoteOwn）= ここでは 2 度鳴らさない。
//   出来事と時刻（音を合わせる点）= data/audio/cc_sfx_specs.json の event・REPORT_beta_sfx.md の出来事の表。
#include "XGearCCSound.h"
#include "XGearCCGameState.h"
#include "XGearCCPawn.h"
#include "XGearCCWall.h"
#include "XGearCCExt.h"
#include "XGearCCTuning.h"
#include "XGearCCVfx.h"
#include "HAL/IConsoleManager.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "Engine/PointLight.h"
#include "Components/LightComponent.h"

using XGearCCSound::EId;
using XGearCCSound::FOld;

namespace
{
	TSet<uint32> GSeenFields;
	float GBarrWarnT = -100.f;   // 🔴 docs/78 §5z-15: 衛星攻撃の予告の音を最後に鳴らした時刻（9 発ぶんを重ねない）
	struct FRayPend { FVector Pos = FVector::ZeroVector; float EndTime = 0.f; bool bBar = false; };   // bBar = 衛星攻撃 v2（予告 2 秒）の輪 = 着弾の音が別
	TMap<uint32, FRayPend> GRays;
	struct FWallSeen { bool bInit = false; uint8 SeenMask = 0; bool bSolidDone = false; float SeenEnd = 0.f; FVector Pos = FVector::ZeroVector; };   // 🔴 音の側の写し（読むだけ）= 網の欄（Mask・EndTime）と名前を分ける（網の監査 N-1 が写しへの代入を「書いた」と読まないように）
	TMap<TWeakObjectPtr<AXGearCCWall>, FWallSeen> GWalls;
	bool bGBridgeFall = false;
	bool bGBridgeLanded[8] = {};
	float GBridgeUpPrev[8] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f, -1.f, -1.f };   // 🔴 音の第 3 段: 橋の軋み = 前のフレームの上がり具合（倒れる速さ）
	double GCreakNext[8] = { -1.0, -1.0, -1.0, -1.0, -1.0, -1.0, -1.0, -1.0 };      // 次の軋みの時刻（橋ごと）
	int32 GNCreak = 0;
	struct FLamp { TWeakObjectPtr<ULightComponent> LC; FVector Pos = FVector::ZeroVector; bool bLit = false; };
	TArray<FLamp> GLamps;
	double GLampScanT = -99.0;
	struct FLampPend { FVector Pos; double Due; };
	TArray<FLampPend> GLampQ;
	struct FRushW { FVector P0 = FVector::ZeroVector; float T = 0.f; float Cool = 0.f; bool bInit = false; };
	TMap<TWeakObjectPtr<AXGearCCPawn>, FRushW> GRush;
	TSet<TWeakObjectPtr<AXGearCCPawn>> GKnown;
	struct FSpawn { FVector Pos; double T; int8 Team; TWeakObjectPtr<AXGearCCPawn> Pawn; };
	// 🔴 監査（網 N-10 目）: 敵の機体から読む音（突進・ミラージュ）は見通しの門（XGearCCVfx::FoeSeen = 見えの残光と同じ物差し）を通す
	int32 GFoeSeenPlayed = 0, GFoeBlockedSkipped = 0, GFoeBlockedPlayed = 0;
	int32 GXGearCCSfxFoeGateOff = 0;
	FAutoConsoleVariableRef CVarXGearCCSfxFoeGateOff(TEXT("xgear.CCSfxFoeGateOff"), GXGearCCSfxFoeGateOff,
		TEXT("陰性対照（確かめるときだけ）: 1 = 敵の機体から読む音の見通しの門を外す（[CC-SOUND-WORLD] の「塞がれていたのに鳴らした」が 0 より多くなる = 計器が門の外を捉える証人）。既定 0"), ECVF_Cheat);
	// 門: 味方と自分は通す・敵は見通しの在る時だけ。返り = 鳴らしてよいか（数も数える）
	bool FoeGate(UWorld* W, const AXGearCCPawn* P, const AXGearCCPawn* Me)
	{
		if (!P || !Me || P->Team == Me->Team) { return true; }
		const bool bSeen = XGearCCVfx::FoeSeen(W, P, Me->Team);
		if (bSeen) { ++GFoeSeenPlayed; return true; }
		if (GXGearCCSfxFoeGateOff != 0) { ++GFoeBlockedPlayed; return true; }
		++GFoeBlockedSkipped;
		return false;
	}
		int32 GHitPosIn = 0, GHitPosOutPlayed = 0, GHitPosOutHull = 0, GHitPosNoTarget = 0;   // 監査 8: 確定音と撃破の音の位置の門
	TArray<FSpawn> GSpawns;
	double GMirageCool = -99.0, GLastNow = -1.0;
	bool bGFirst = true;
	int32 GNField = 0, GNWall = 0, GNBridge = 0, GNLamp = 0, GNRush = 0, GNMirage = 0;
	int32 GNLampLitEdges = 0;      // 灯が点いた変わり目を見た数（距離に関わらず）
	float GLampEdgeNearest = 1e9f; // 点いた変わり目の時の、いちばん近い灯までの距離 m
	double GWorldLogT = -99.0;

	uint32 FieldKey(const FXGearCCField& Fd)
	{
		return HashCombine(GetTypeHash(FIntVector(FMath::RoundToInt(Fd.Pos.X), FMath::RoundToInt(Fd.Pos.Y), FMath::RoundToInt(Fd.EndTime * 10.f))), uint32(Fd.Kind));
	}
	bool NearMe(const AXGearCCPawn* Me, const FVector& P, float Cm) { return Me && FVector::Dist2D(Me->GetActorLocation(), P) < Cm; }
}

void XGearCCSound::ResetWorld()
{
	GSeenFields.Reset(); GRays.Reset(); GWalls.Reset(); bGBridgeFall = false;
	for (bool& B : bGBridgeLanded) { B = false; }
	for (int32 b = 0; b < 8; ++b) { GBridgeUpPrev[b] = -1.f; GCreakNext[b] = -1.0; }
	GLamps.Reset(); GLampScanT = -99.0; GLampQ.Reset(); GRush.Reset(); GKnown.Reset(); GSpawns.Reset();
	GMirageCool = -99.0; GLastNow = -1.0; bGFirst = true; GWorldLogT = -99.0;   // 監査 j L-j3: 30 秒の行の時刻も世界ごとに
}

void XGearCCSound::TickWorld(UWorld* W, AXGearCCPawn* Me, float Now)
{
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const float Dt = (GLastNow < 0.0) ? 0.f : float(Now - GLastNow);
	GLastNow = Now;
	// 初めの 1 フレームは「もう在る物」を覚えるだけ（途中から入った = 出来事ではない）
	const bool bPrime = bGFirst;
	bGFirst = false;

	// ---- 1. 区画（全員に見える範囲の技）: 1 回復 / 2 アンカー / 3 天蓋 / 4 レイの前触れ / 5 衝撃の輪 ----
	if (GS)
	{
		const float SNow = GS->Now();
		for (const FXGearCCField& Fd : GS->Fields)
		{
			if (SNow >= Fd.EndTime) { continue; }
			const uint32 Key = FieldKey(Fd);
			if (GSeenFields.Contains(Key)) { continue; }
			if (GSeenFields.Num() > 512) { GSeenFields.Reset(); }
			GSeenFields.Add(Key);
			if (bPrime) { continue; }
			const FVector P(Fd.Pos);
			const bool bMine = NearMe(Me, P, 500.f);
			auto Field = [&](EId Id) { if (!(bMine && SinceOwn(Id) < 1.5f)) { Play(Id, 1.f, &P, FOld::None()); ++GNField; } };
			switch (Fd.Kind)
			{
			case 1: Field(EId::RecoveryField); break;
			case 2: Field(EId::AnchorField); break;
			case 3: Field(EId::Canopy); break;
			case 7: if (XGearCCSound::TuneSfx()) { Play(EId::PanelPlace, 1.f, &P, FOld::None()); ++GNField; } break;   // 🔴 段 3: 加速パネルが置かれた（自分で置いた時も同じ音）
			case 5:
				// 🔴 種類 5 = ゲートインパクト（アサルト F・半径 14 m）とジャミングパルス（ジャマー E・半径 16 m）= 網の値に出し手は無い → 半径で分ける（前はどちらもインパクト = 大事な音が鳴り、自分の E では 2 つ鳴った = 監査の網の外の指摘）
				if (Fd.R >= 0.5f * (XGearCC::Skill::ImpactRM + XGearCC::Skill::PulseRM)) { Field(EId::JamPulse); } else { Field(EId::Impact); }
				break;
			case 4:
			{
				// 🔴 溜めの始まり = 終わりの時刻 − 1.5 秒（コードの溜め）。遅れて届いた分は音の途中から鳴らす = 着弾の時刻に溜めの終わりが合う
				const bool bBarS = Fd.StartTime > 0.f; const bool bBar2 = bBarS && (Fd.EndTime - Fd.StartTime) >= 1.8f && XGearCCSound::TuneSfx();   /* 🔴 段 3: 予告 2 秒の輪 = 新しい予告と着弾の音 */   /* 🔴 docs/78 §5z-15: 衛星攻撃の 1 発 */ const float Late = bBarS ? FMath::Clamp(SNow - Fd.StartTime, 0.f, 1.0f) : FMath::Clamp(SNow - (Fd.EndTime - XGearCC::Skill::RayWindupSec), 0.f, XGearCC::Skill::RayWindupSec - 0.1f);
				if (bBarS) { if ((bBar2 && XGearCCSound::ElevenOn()) || SNow - GBarrWarnT > 1.2f || SNow < GBarrWarnT) {   /* 🔴 ElevenLabs の予告 = 予告の地点ごと・同時に 3 つまで */ GBarrWarnT = SNow; Play(bBar2 ? EId::BarrageWarn : EId::RayWarn, bBar2 ? 1.f : 0.8f, &P, FOld::None(), Late); ++GNField; } } else if (SinceOwn(EId::RayWarn) > 1.5f) { Play(EId::RayWarn, 1.f, &P, FOld::None(), Late); ++GNField; }
				GRays.Add(Key, { P, Fd.EndTime, bBar2 });
				break;
			}
			default: break;   // 6 = 道（自機の道は HUD が鳴らす・他の機体の道は鳴らさない）
			}
		}
		for (auto It = GRays.CreateIterator(); It; ++It)
		{
			if (SNow < It.Value().EndTime) { continue; }
			if (SNow - It.Value().EndTime < 0.6f) { Play(It.Value().bBar ? EId::BarrageLand : EId::RayLand, 1.f, &It.Value().Pos, FOld::None()); ++GNField; }   // 着弾 = 区画 4 の終わりの時刻（自機のレイもここ）
			It.RemoveCurrent();
		}
	}

	// ---- 2. 壁: 出た（進む壁）→ 固まった → 節が割れた → 寿命で消えた ----
	TSet<const AXGearCCWall*> Alive;
	for (TActorIterator<AXGearCCWall> It(W); It; ++It)
	{
		AXGearCCWall* Wl = *It;
		Alive.Add(Wl);
		FWallSeen& S = GWalls.FindOrAdd(Wl);
		const FVector P = Wl->GetActorLocation();
		const float SNow = GS ? GS->Now() : Now;
		if (!S.bInit)
		{
			S.bInit = true;
			S.SeenMask = Wl->Mask;
			S.bSolidDone = bPrime || (Wl->SolidTime > 0.f && SNow >= Wl->SolidTime + 0.3f);   // 遅れて見えた壁 = もう固まっている = 鳴らさない
			if (!bPrime && Wl->bWave && Wl->WaveStopCm < 0.f && SNow - Wl->WaveT0 < 1.0f)
			{
				const bool bOwn = NearMe(Me, P, 1500.f) && SinceOwn(EId::WallPush) < 1.5f;
				if (!bOwn) { Play(EId::WallPush, 1.f, &P, FOld::None()); ++GNWall; }
			}
		}
		S.Pos = P;
		S.SeenEnd = Wl->EndTime;
		if (!S.bSolidDone && Wl->SolidTime > 0.f && SNow >= Wl->SolidTime && (!Wl->bWave || Wl->WaveStopCm >= 0.f))
		{
			S.bSolidDone = true;
			Play(EId::CrystalGrow, 1.f, &P, FOld::None());   // 🔴 前の版の「生える」は Q を押した時 = 前の音（口 0）では鳴らさない
			++GNWall;
		}
		const uint8 Lost = uint8(S.SeenMask & ~Wl->Mask);
		if (Lost != 0)
		{
			const int32 NL = FMath::Min(2, FMath::CountBits(uint64(Lost)));
			for (int32 k = 0; k < NL; ++k) { Play(EId::CrystalBreak, 1.f, &P, FOld::None()); ++GNWall; }   // 前の音（口 0）は HUD の前の作り（全部の壁の節の数）
		}
		S.SeenMask = Wl->Mask;
	}
	for (auto It = GWalls.CreateIterator(); It; ++It)
	{
		const AXGearCCWall* K = It.Key().Get();
		if (K && Alive.Contains(K)) { continue; }
		const FWallSeen S = It.Value();
		const float SNow = GS ? GS->Now() : Now;
		if (S.bInit && S.SeenMask != 0 && SNow >= S.SeenEnd - 0.3f) { Play(EId::WallFade, 1.f, &S.Pos, FOld::None()); ++GNWall; }   // 節が残ったまま寿命で消えた
		It.RemoveCurrent();
	}

	// ---- 3. 可動橋: 倒れ始め（橋の位置から）→ 倒れ切った ----
	const int32 NB = FMath::Min(8, XGearCCExt::NumBridges());
	auto BridgeAt = [&](int32 b, float Along, FVector& Out) -> bool
	{
		FVector2D Pv, Dir; float Len = 0.f, HW = 0.f;
		if (!XGearCCExt::BridgeFallFrame(b, Pv, Dir, Len, HW)) { return false; }
		const FVector2D Q = Pv + Dir * Len * Along;
		Out = FVector(Q.X, Q.Y, Me ? Me->GetActorLocation().Z : 0.f);
		return true;
	};
	if (GS && GS->BridgeFallTime >= 0.f)
	{
		if (!bGBridgeFall)
		{
			bGBridgeFall = true;
			if (!bPrime && GS->Now() - GS->BridgeFallTime < 2.f)
			{
				for (int32 b = 0; b < NB; ++b) { FVector P; if (BridgeAt(b, 0.5f, P)) { Play(EId::BridgeFall, 1.f, &P, FOld::None()); ++GNBridge; } }
			}
		}
		for (int32 b = 0; b < NB; ++b)
		{
			if (bGBridgeLanded[b] || XGearCCExt::BridgeUpFrac(b) > 0.02f) { continue; }
			bGBridgeLanded[b] = true;
			FVector P;
			if (!bPrime && BridgeAt(b, 0.85f, P)) { Play(EId::BridgeLand, 1.f, &P, FOld::None()); ++GNBridge; }
		}
		// 🔴 音の第 3 段（docs/78 §5z-5 = 可動橋の「軋み」）: 倒れている間（上がり具合 1 → 0・約 20 秒）、橋ごとに一発ずつ。
		//    間 = 0.9〜2.5 秒（倒れる速さで詰まる）× 0.75〜1.25 の揺らし・橋の上の 0.2〜0.8 の所から・音の専用の乱数（試合の乱数に触れない）。口 3 の時だけ（口 2 以下は乱数も引かない）
		if (XGearCCSound::IsStage3())
		{
			for (int32 b = 0; b < NB; ++b)
			{
				const float Up = XGearCCExt::BridgeUpFrac(b);
				const float Prev = (GBridgeUpPrev[b] < 0.f) ? Up : GBridgeUpPrev[b];
				GBridgeUpPrev[b] = Up;
				if (bPrime || Up <= 0.02f || Up >= 0.995f) { continue; }
				const float Speed = (Dt > 1e-4f) ? FMath::Max(0.f, (Prev - Up) / Dt) : 0.f;   // 1 秒あたりの倒れ（全体で約 1 / 20）
				if (GCreakNext[b] < 0.0) { GCreakNext[b] = double(Now) + 0.4 + 0.8 * double(XGearCCSound::Rand01()); continue; }
				if (double(Now) < GCreakNext[b]) { continue; }
				const float K = FMath::Clamp(Speed / 0.06f, 0.f, 1.f);
				GCreakNext[b] = double(Now) + FMath::Lerp(2.5, 0.9, double(K)) * (0.75 + 0.5 * double(XGearCCSound::Rand01()));
				FVector P;
				if (BridgeAt(b, 0.2f + 0.6f * XGearCCSound::Rand01(), P)) { Play(EId::BridgeCreak, 1.f, &P, FOld::None()); ++GNCreak; }
			}
		}
	}
	else
	{
		bGBridgeFall = false;
		for (bool& B : bGBridgeLanded) { B = false; }
		for (int32 b = 0; b < 8; ++b) { GBridgeUpPrev[b] = -1.f; GCreakNext[b] = -1.0; }
	}

	// ---- 4. ランタン: 灯が入った（夜になってきた頃）= 近い灯ごとに少しずらして / そばの灯の唸り（ループの大きさ）----
	if (Now - GLampScanT > 10.0)
	{
		GLampScanT = Now;
		TMap<ULightComponent*, bool> Was;
		for (const FLamp& L : GLamps) { if (L.LC.IsValid()) { Was.Add(L.LC.Get(), L.bLit); } }
		GLamps.Reset();
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			if (!It->Tags.Contains(FName(TEXT("CCK_LANTERN_LIGHT")))) { continue; }
			ULightComponent* LC = It->GetLightComponent();
			if (!LC) { continue; }
			FLamp L; L.LC = LC; L.Pos = It->GetActorLocation();
			const bool* B = Was.Find(LC);
			L.bLit = B ? *B : LC->IsVisible();   // 初めて見た灯 = 今の状態を覚えるだけ
			GLamps.Add(L);
		}
	}
	const FVector Lp = ListenerPos(W, Me);
	float NearLit = 1e9f;
	for (FLamp& L : GLamps)
	{
		ULightComponent* LC = L.LC.Get();
		if (!LC) { continue; }
		const bool bLit = LC->IsVisible() && LC->Intensity > 0.f;
		const float D = float(FVector::Dist(L.Pos, Lp)) / 100.f;
		if (bLit && !L.bLit && !bPrime) { ++GNLampLitEdges; GLampEdgeNearest = FMath::Min(GLampEdgeNearest, D); }
		if (bLit && !L.bLit && !bPrime && D < 25.f && GLampQ.Num() < 6)
		{
			GLampQ.Add({ L.Pos, double(Now) + 0.1 * GLampQ.Num() });   // 近い灯ごとに 0.1 秒ずつずらす（🔴 乱数は使わない = 試合の乱数に触れない）
		}
		L.bLit = bLit;
		if (bLit) { if (D < NearLit) { XGearCCSound::SetLoopPos(EId::LanternLoop, L.Pos); } NearLit = FMath::Min(NearLit, D); }   /* 🔴 音の空間: 灯のループ = いちばん近い灯の位置から */
	}
	for (int32 k = 0; k < GLampQ.Num();)
	{
		if (GLampQ[k].Due <= Now) { Play(EId::LanternOn, 1.f, &GLampQ[k].Pos, FOld::None()); ++GNLamp; GLampQ.RemoveAt(k); }
		else { ++k; }
	}
	SetLoopWant(EId::LanternLoop, (NearLit < 1e8f) ? FMath::Clamp((12.f - NearLit) / (12.f - 1.5f), 0.f, 1.f) : 0.f);

	// ---- 5. 他の機体の突進（アサルト Q = 0.12 秒の窓の速さ > 45 m/s・跳び 14 m 未満）----
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (P == Me || P->RoleIdx != 0) { continue; }
		FRushW& Rw = GRush.FindOrAdd(P);
		const FVector NowP = P->GetActorLocation();
		Rw.Cool = FMath::Max(0.f, Rw.Cool - Dt);
		if (!Rw.bInit || P->bDead) { Rw.bInit = true; Rw.P0 = NowP; Rw.T = 0.f; continue; }
		Rw.T += Dt;
		if (Rw.T >= 0.12f)
		{
			const float DistM = float(FVector::Dist2D(Rw.P0, NowP)) / 100.f;
			if (DistM / Rw.T > 45.f && DistM < 14.f && Rw.Cool <= 0.f && !bPrime) { Rw.Cool = 1.5f; if (FoeGate(W, P, Me)) { Play(EId::Rush, 1.f, &NowP, FOld::None()); ++GNRush; } }
			Rw.P0 = NowP; Rw.T = 0.f;
		}
	}

	// ---- 6. ミラージュ（他の機体）= 同じチームの機体が 0.5 秒の内に 4 体以上、近くに湧いた ----
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (GKnown.Contains(P)) { continue; }
		GKnown.Add(P);
		if (!bPrime) { GSpawns.Add({ P->GetActorLocation(), double(Now), int8(P->Team), P }); }
	}
	for (int32 k = GSpawns.Num() - 1; k >= 0; --k) { if (Now - GSpawns[k].T > 0.5) { GSpawns.RemoveAtSwap(k); } }
	if (GSpawns.Num() >= 4 && Now > GMirageCool)
	{
		const FSpawn& A = GSpawns[0];
		int32 N = 0; FVector C = FVector::ZeroVector;
		for (const FSpawn& S : GSpawns) { if (S.Team == A.Team && FVector::Dist2D(S.Pos, A.Pos) < 2000.f) { ++N; C += S.Pos; } }
		if (N >= 4)
		{
			C /= float(N);
			GMirageCool = Now + 3.0;
			XGearCCSound::NoteMirage(A.Team, C, Now);   // 🔴 3 つ目の追記: 透明を右クリックと F に分ける（ほかの機体）
			const bool bOwn = Me && Me->Team == A.Team && SinceOwn(EId::Mirage) < 1.5f;
			// 門: 敵のミラージュは、湧いた機体のどれか 1 つに見通しが在る時だけ鳴らす（数は 1 回として数える）
			bool bGate = true;
			if (Me && A.Team != Me->Team)
			{
				bool bAny = false;
				for (const FSpawn& Sp : GSpawns) { if (Sp.Team == A.Team && Sp.Pawn.IsValid() && XGearCCVfx::FoeSeen(W, Sp.Pawn.Get(), Me->Team)) { bAny = true; break; } }
				if (bAny) { ++GFoeSeenPlayed; } else if (GXGearCCSfxFoeGateOff != 0) { ++GFoeBlockedPlayed; } else { ++GFoeBlockedSkipped; bGate = false; }
			}
			if (!bOwn && bGate) { Play(EId::Mirage, 1.f, &C, FOld::None()); ++GNMirage; }
			GSpawns.Reset();
		}
	}
	if (Now - GWorldLogT >= 30.0)
	{
		GWorldLogT = Now;
		int32 NLit = 0;
		for (const FLamp& L : GLamps) { NLit += L.bLit ? 1 : 0; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-WORLD] t=%.0f 鳴らした = 区画 %d・壁 %d・橋 %d（軋み %d）・灯 %d・突進 %d・ミラージュ %d ｜ 灯 = 見つけた %d・点いている %d・点いた変わり目 %d（その時のいちばん近い灯 %.0f m・25 m より遠いと鳴らさない）・そばの灯までの今の距離 %.0f m"),
		       Now, GNField, GNWall, GNBridge, GNCreak, GNLamp, GNRush, GNMirage, GLamps.Num(), NLit, GNLampLitEdges, GLampEdgeNearest < 1e8f ? GLampEdgeNearest : -1.f, NearLit < 1e8f ? NearLit : -1.f);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-WORLD] t=%.0f 敵の機体から読む音（突進・ミラージュ）の見通しの門: 見えていて鳴らした %d・塞がれていて見送った %d・塞がれていたのに鳴らした %d（0 であるべき・陰性対照 xgear.CCSfxFoeGateOff 1 で 0 より多い）"), Now, GFoeSeenPlayed, GFoeBlockedSkipped, GFoeBlockedPlayed);
		UE_LOG(LogTemp, Warning, TEXT("[CC-SOUND-WORLD] t=%.0f 確定音と撃破の音の位置の門（機体の光と同じ = 透明でない・見通しか印）: 門の内で相手の位置から %d・門の外で自機の位置から %d・相手が手元に無くて自機から %d・門の外なのに相手の位置から鳴らした %d（0 であるべき・陰性対照 xgear.CCSfxFoeGateOff 1 で 0 より多い）"), Now, GHitPosIn, GHitPosOutHull, GHitPosNoTarget, GHitPosOutPlayed);
	}
			
	if (GKnown.Num() > 256) { for (auto It = GKnown.CreateIterator(); It; ++It) { if (!It->IsValid()) { It.RemoveCurrent(); } } }
	for (auto It = GRush.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
}

// 🔴 監査 8（N-10・N-12）: 確定音・撃破の音を相手の位置から鳴らしてよいか = 機体の光（XGearCCFx2 の当たりの光）と同じ門。倒れた相手は透明を見ない（撃破の見せ場が出ている）
bool XGearCCSound::HitPosGate(UWorld* W, const AXGearCCPawn* Target, const AXGearCCPawn* Me)
{
	if (!Target || !Me) { ++GHitPosNoTarget; return false; }
	const bool bIn = (Target->bDead || !Target->IsLookGone()) && XGearCCVfx::FoeSeen(W, Target, Me->Team);
	if (bIn) { ++GHitPosIn; return true; }
	if (GXGearCCSfxFoeGateOff != 0) { ++GHitPosOutPlayed; return true; }
	++GHitPosOutHull;
	return false;
}
