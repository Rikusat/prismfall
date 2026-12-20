// XGearCCBotNav — bot の道の網（完成フェーズ 段 5・docs/89 §10.1-4）。🔴 サーバーだけ。機体は読まない（世界の形と盤面の表だけ）。
//   作り方: 配置ファイルの route（青 + 赤の写し）と loop の折れ線 → 約 4 m で間引いた節。同じ所を通る折れ線の節は 1.5 m で 1 つにまとめる。
//           折れ線どうしの繋ぎ = 8 m 以内の節を「足元の床が続いている + いちばん幅の広い機体の箱の掃きが通る」で確かめてから。
//           橋 = 周回 bridge_* の ^1 の点（葉の上）と !drop（落とし口）。葉の上は地上の節とまとめない・繋がない・落とし口へ向かう一方通行。
//           内部 = 半径 24 m と 12 m の輪の節を足す（内部は開けた床 = 入口の節どうしを遠回りさせない）。
//   🔴 route の bridge_core は使わない（葉の上の点に印が無い = 地上の節と混ざる）。葉は周回 bridge_* から取る。
#include "XGearCCBot.h"
#include "XGearCCBoard.h"
#include "XGearCCExt.h"
#include "XGearCCTuning.h"
#include "XGearCCWall.h"   // RI1 段 1d: 割れた節（全員に配られた節の生死と HP の段だけ読む）
#include "EngineUtils.h"
#include "Engine/World.h"

using namespace XGearCCBot;

namespace
{
	constexpr float NodeStepM = 4.f, MergeM = 1.5f, LinkM = 8.f, InteriorLinkM = 15.f;

	bool FloorAt(UWorld* W, const FVector2D& P, float TopZM, float& OutZM)
	{
		FHitResult H;
		FCollisionQueryParams Q(SCENE_QUERY_STAT(CCBotNavFloor), false);
		const FVector A = UXGearCCBoard::MapToWorld(P, TopZM * 100.f), B = UXGearCCBoard::MapToWorld(P, (TopZM - 40.f) * 100.f);
		// 世界の動かない物だけ（出撃点に立っている機体を床と読まない）
		if (!W->LineTraceSingleByObjectType(H, A, B, FCollisionObjectQueryParams(ECC_WorldStatic), Q) || H.ImpactNormal.Z < 0.5f) { return false; }
		OutZM = float(H.ImpactPoint.Z) / 100.f;
		return true;
	}

	// 2 つの節の間を機体が走れるか: 1 m ごとの床が続いていて（段差 0.6 m まで）、いちばん幅の広い機体の箱の掃きが世界の物に当たらない
	bool SegWalkable(UWorld* W, const FNavNode& A, const FNavNode& B)
	{
		const float Len = float(FVector2D::Distance(A.P, B.P));
		const int32 N = FMath::Max(1, FMath::CeilToInt(Len));
		float Zp = A.Z;
		for (int32 i = 1; i <= N; ++i)
		{
			const FVector2D P = FMath::Lerp(A.P, B.P, float(i) / float(N));
			float Z = 0.f;
			if (!FloorAt(W, P, Zp + 2.f, Z) || FMath::Abs(Z - Zp) > 0.6f) { return false; }
			// 🔴 船体の幅の分も床が在る事（名指し = 拠点の円の縁をかすめる繋ぎ。中心の線には床が在るが、船体の足元が縁の外へ出て「縁で止まる」運動に止められ続けた）
			if (Len > 0.5f)
			{
				const FVector2D Side = FVector2D(-(B.P - A.P).Y, (B.P - A.P).X).GetSafeNormal() * 1.6f;
				float Zs = 0.f;
				if (!FloorAt(W, P + Side, Z + 2.f, Zs) || FMath::Abs(Zs - Z) > 0.6f) { return false; }
				if (!FloorAt(W, P - Side, Z + 2.f, Zs) || FMath::Abs(Zs - Z) > 0.6f) { return false; }
			}
			Zp = Z;
		}
		if (FMath::Abs(Zp - B.Z) > 0.6f) { return false; }
		const FVector S = UXGearCCBoard::MapToWorld(A.P, (A.Z + 1.3f) * 100.f), E = UXGearCCBoard::MapToWorld(B.P, (B.Z + 1.3f) * 100.f);
		const FQuat Rot = FRotationMatrix::MakeFromX((E - S).GetSafeNormal()).ToQuat();
		FCollisionQueryParams Q(SCENE_QUERY_STAT(CCBotNavSweep), false);
		FHitResult H;
		return !W->SweepSingleByObjectType(H, S, E, Rot, FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeBox(FVector(60.f, 140.f, 40.f)), Q);
	}

	float SegSegDist(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FVector2D& D)
	{
		auto PtSeg = [](const FVector2D& P, const FVector2D& S0, const FVector2D& S1)
		{
			const FVector2D V = S1 - S0;
			const float T = FMath::Clamp(float(FVector2D::DotProduct(P - S0, V) / FMath::Max(V.SizeSquared(), 1e-6)), 0.f, 1.f);
			return float(FVector2D::Distance(P, S0 + V * T));
		};
		auto Cross = [](const FVector2D& U, const FVector2D& V) { return U.X * V.Y - U.Y * V.X; };
		const FVector2D R = B - A, S = D - C;
		const double Den = Cross(R, S);
		if (FMath::Abs(Den) > 1e-9)
		{
			const double T = Cross(C - A, S) / Den, U = Cross(C - A, R) / Den;
			if (T >= 0.0 && T <= 1.0 && U >= 0.0 && U <= 1.0) { return 0.f; }
		}
		return FMath::Min(FMath::Min(PtSeg(A, C, D), PtSeg(B, C, D)), FMath::Min(PtSeg(C, A, B), PtSeg(D, A, B)));
	}
}

int32 FNav::Nearest(const FVector2D& P, float Z, bool bLeafOK) const
{
	int32 Best = -1;
	float BestD = 1e18f;
	const int32 Cx = FMath::FloorToInt(P.X / 8.f), Cy = FMath::FloorToInt(P.Y / 8.f);
	for (int32 Ring = 1; Ring <= 6 && Best < 0; ++Ring)
	{
		for (int32 dx = -Ring; dx <= Ring; ++dx)
		{
			for (int32 dy = -Ring; dy <= Ring; ++dy)
			{
				const int64 Key = (int64(Cx + dx + 4096) << 20) | int64(Cy + dy + 4096);
				const TArray<int32>* L = Grid.Find(Key);
				if (!L) { continue; }
				for (int32 i : *L)
				{
					const FNavNode& N = Nodes[i];
					const bool bLeaf = (N.Flags & Leaf) != 0;
					if (bLeaf && !bLeafOK) { continue; }
					const float Dz = FMath::Abs(N.Z - Z);
					float D = float(FVector2D::DistSquared(N.P, P)) + ((Dz > 3.f) ? 1e6f : 0.f);
					if (D < BestD) { BestD = D; Best = i; }
				}
			}
		}
	}
	return Best;
}

bool FNav::Path(const FVector2D& From, float FromZ, const FVector2D& To, float ToZ, bool bBridgeOpen, bool bForceBridge,
                const TArray<FWallSeg, TInlineAllocator<4>>& Walls, TArray<FVector2D>& Out, float& OutLenM, const FVector2D& AvoidC, float AvoidRM) const
{
	Out.Reset();
	OutLenM = 0.f;
	if (bForceBridge && bBridgeOpen && FromZ <= 10.f)
	{
		// 橋を使うと決めた機体: 根元（葉の上の並びの頭）まで地上を行き、葉の並びを落とし口までたどる。近い方の橋を選ぶ
		TArray<FVector2D> BestP;
		float BestL = 1e18f;
		for (int32 r = 0; r < Nodes.Num(); ++r)
		{
			if (!(Nodes[r].Flags & Leaf) || Nodes[r].Seq != 0) { continue; }
			int32 Gr = -1;
			for (int32 j : Nodes[r].Adj) { if (!(Nodes[j].Flags & Leaf)) { Gr = j; break; } }
			if (Gr < 0) { continue; }
			TArray<FVector2D> P1;
			float L1 = 0.f;
			if (!Path(From, FromZ, Nodes[Gr].P, Nodes[Gr].Z, false, false, Walls, P1, L1, AvoidC, AvoidRM)) { continue; }
			int32 Cur = r;
			for (int32 Guard = 0; Guard < 64; ++Guard)
			{
				P1.Add(Nodes[Cur].P);
				int32 Next = -1;
				for (int32 j : Nodes[Cur].Adj) { if ((Nodes[j].Flags & Leaf) && Nodes[j].Seq > Nodes[Cur].Seq && (Next < 0 || Nodes[j].Seq < Nodes[Next].Seq)) { Next = j; } }
				if (Next < 0)
				{
					for (int32 j : Nodes[Cur].Adj) { if (!(Nodes[j].Flags & Leaf) && (Nodes[Cur].Flags & Hatch)) { P1.Add(Nodes[j].P); break; } }   // 落とし口の先 = 内部
					break;
				}
				Cur = Next;
			}
			float L = 0.f;
			for (int32 k = 1; k < P1.Num(); ++k) { L += float(FVector2D::Distance(P1[k - 1], P1[k])); }
			if (L < BestL) { BestL = L; BestP = MoveTemp(P1); }
		}
		if (BestP.Num() > 0) { Out = MoveTemp(BestP); OutLenM = BestL; return true; }
		return false;
	}
	const int32 S = Nearest(From, FromZ, FromZ > 10.f), G = Nearest(To, ToZ, false);
	if (S < 0 || G < 0) { return false; }
	const int32 N = Nodes.Num();
	TArray<float> Cost; Cost.Init(1e18f, N);
	TArray<int32> Prev; Prev.Init(-1, N);
	TArray<uint8> Closed; Closed.Init(0, N);
	struct FOpen { float F; int32 I; bool operator<(const FOpen& O) const { return F < O.F; } };
	TArray<FOpen> Heap;
	Cost[S] = 0.f;
	Heap.HeapPush(FOpen{ float(FVector2D::Distance(Nodes[S].P, Nodes[G].P)), S });
	while (Heap.Num() > 0)
	{
		FOpen Cur;
		Heap.HeapPop(Cur, EAllowShrinking::No);
		if (Closed[Cur.I]) { continue; }
		Closed[Cur.I] = 1;
		if (Cur.I == G) { break; }
		const FNavNode& A = Nodes[Cur.I];
		for (int32 J : A.Adj)
		{
			if (Closed[J]) { continue; }
			const FNavNode& B = Nodes[J];
			if (AvoidRM > 0.f && J != G && FVector2D::DistSquared(B.P, AvoidC) < AvoidRM * AvoidRM) { continue; }   // 相手の拠点の区画は通れない（運動が縁で止める）
			const bool bLeafA = (A.Flags & Leaf) != 0, bLeafB = (B.Flags & Leaf) != 0;
			if (bLeafA || bLeafB)
			{
				if (!bBridgeOpen) { continue; }
				if (bLeafA && bLeafB && B.Seq <= A.Seq) { continue; }   // 葉の上 = 落とし口へ向かう一方通行
				if (bLeafA && !bLeafB && !(A.Flags & Hatch)) { continue; }   // 葉から地上へ戻るのは落とし口からだけ（= 内部へ落ちる）
				if (!bLeafA && bLeafB && B.Seq != 0) { continue; }           // 葉へ上がるのは根元からだけ
			}
			if (!bLeafA && !bLeafB && Walls.Num() > 0)
			{
				bool bBlock = false;
				for (const FWallSeg& Wl : Walls) { if (SegSegDist(A.P, B.P, Wl.A, Wl.B) < 1.8f) { bBlock = true; break; } }
				if (bBlock) { continue; }
			}
			const float Step = float(FVector2D::Distance(A.P, B.P));
			const float C2 = Cost[Cur.I] + Step;
			if (C2 < Cost[J])
			{
				Cost[J] = C2;
				Prev[J] = Cur.I;
				Heap.HeapPush(FOpen{ C2 + float(FVector2D::Distance(B.P, Nodes[G].P)), J });
			}
		}
	}
	if (!Closed[G]) { return false; }
	TArray<int32> Rev;
	for (int32 i = G; i >= 0; i = Prev[i]) { Rev.Add(i); if (i == S) { break; } }
	for (int32 k = Rev.Num() - 1; k >= 0; --k) { Out.Add(Nodes[Rev[k]].P); }
	for (int32 k = 1; k < Out.Num(); ++k) { OutLenM += float(FVector2D::Distance(Out[k - 1], Out[k])); }
	return true;
}

// 🔴 RI1 段 1d（docs/96 §6.13）: 壁が生えている間の道。前の Path と同じ探し + 割れた節の隙間（両側の 2 点）+ 始めと終わりの節は壁をまたがない物から選ぶ
bool FNav::PathGaps(const FVector2D& From, float FromZ, const FVector2D& To, float ToZ, bool bBridgeOpen, const TArray<FWallSeg, TInlineAllocator<4>>& Walls, float HalfWidM,
                    TArray<FVector2D>& Out, float& OutLenM, const FVector2D& AvoidC, float AvoidRM) const
{
	Out.Reset();
	OutLenM = 0.f;
	const int32 N0 = Nodes.Num();
	auto ClearOf = [&Walls](const FVector2D& A, const FVector2D& B, float D) { for (const FWallSeg& Wl : Walls) { if (SegSegDist(A, B, Wl.A, Wl.B) < D) { return false; } } return true; };
	auto NearClear = [&](const FVector2D& P, float Z, bool bLeafOK) -> int32
	{
		int32 Best = -1;
		float BestD = 48.f * 48.f;
		for (int32 i = 0; i < N0; ++i)
		{
			const FNavNode& Nd = Nodes[i];
			if ((Nd.Flags & Leaf) && !bLeafOK) { continue; }
			if (FMath::Abs(Nd.Z - Z) > 3.f) { continue; }
			const float D = float(FVector2D::DistSquared(Nd.P, P));
			if (D >= BestD || !ClearOf(P, Nd.P, 0.7f)) { continue; }
			BestD = D; Best = i;
		}
		return (Best >= 0) ? Best : Nearest(P, Z, bLeafOK);
	};
	const int32 S = NearClear(From, FromZ, FromZ > 10.f), G = NearClear(To, ToZ, false);
	if (S < 0 || G < 0) { return false; }
	TArray<int32, TInlineAllocator<4>> Ug;   // この機体が入れる隙間
	for (int32 g = 0; g < Gaps.Num(); ++g) { if (Gaps[g].WidthM >= 2.f * HalfWidM + 0.5f) { Ug.Add(g); } }
	const int32 N = N0 + 2 * Ug.Num();
	auto PosOf = [&](int32 I) -> FVector2D { if (I < N0) { return Nodes[I].P; } const FGap& Gp = Gaps[Ug[(I - N0) >> 1]]; return ((I - N0) & 1) ? Gp.P2 : Gp.P1; };
	TArray<float> Cost; Cost.Init(1e18f, N);
	TArray<int32> Prev; Prev.Init(-1, N);
	TArray<uint8> Closed; Closed.Init(0, N);
	struct FOpen { float F; int32 I; bool operator<(const FOpen& O) const { return F < O.F; } };
	TArray<FOpen> Heap;
	const FVector2D Gp0 = Nodes[G].P;
	Cost[S] = 0.f;
	Heap.HeapPush(FOpen{ float(FVector2D::Distance(Nodes[S].P, Gp0)), S });
	auto Relax = [&](int32 I, int32 J)
	{
		if (Closed[J]) { return; }
		const FVector2D Pj = PosOf(J);
		const float C2 = Cost[I] + float(FVector2D::Distance(PosOf(I), Pj));
		if (C2 < Cost[J]) { Cost[J] = C2; Prev[J] = I; Heap.HeapPush(FOpen{ C2 + float(FVector2D::Distance(Pj, Gp0)), J }); }
	};
	while (Heap.Num() > 0)
	{
		FOpen Cur;
		Heap.HeapPop(Cur, EAllowShrinking::No);
		if (Closed[Cur.I]) { continue; }
		Closed[Cur.I] = 1;
		if (Cur.I == G) { break; }
		if (Cur.I >= N0)
		{
			// 隙間の点: 向こう側の点へ・こちら側の節へ
			const int32 K = Cur.I - N0;
			const FGap& Gp = Gaps[Ug[K >> 1]];
			Relax(Cur.I, N0 + (K ^ 1));
			for (int32 J : ((K & 1) ? Gp.L2 : Gp.L1)) { Relax(Cur.I, J); }
			continue;
		}
		const FNavNode& A = Nodes[Cur.I];
		for (int32 J : A.Adj)
		{
			if (Closed[J]) { continue; }
			const FNavNode& B = Nodes[J];
			if (AvoidRM > 0.f && J != G && FVector2D::DistSquared(B.P, AvoidC) < AvoidRM * AvoidRM) { continue; }
			const bool bLeafA = (A.Flags & Leaf) != 0, bLeafB = (B.Flags & Leaf) != 0;
			if (bLeafA || bLeafB)
			{
				if (!bBridgeOpen) { continue; }
				if (bLeafA && bLeafB && B.Seq <= A.Seq) { continue; }
				if (bLeafA && !bLeafB && !(A.Flags & Hatch)) { continue; }
				if (!bLeafA && bLeafB && B.Seq != 0) { continue; }
			}
			else if (!ClearOf(A.P, B.P, 1.8f)) { continue; }
			Relax(Cur.I, J);
		}
		for (int32 k = 0; k < Ug.Num(); ++k)
		{
			const FGap& Gp = Gaps[Ug[k]];
			if (Gp.L1.Contains(Cur.I)) { Relax(Cur.I, N0 + 2 * k); }
			if (Gp.L2.Contains(Cur.I)) { Relax(Cur.I, N0 + 2 * k + 1); }
		}
	}
	if (!Closed[G]) { return false; }
	TArray<int32> Rev;
	for (int32 i = G; i >= 0; i = Prev[i]) { Rev.Add(i); if (i == S) { break; } }
	for (int32 k = Rev.Num() - 1; k >= 0; --k) { Out.Add(PosOf(Rev[k])); }
	for (int32 k = 1; k < Out.Num(); ++k) { OutLenM += float(FVector2D::Distance(Out[k - 1], Out[k])); }
	return true;
}

namespace XGearCCBot
{
	// 🔴 RI1 段 1d: 弾で割れた節の並び → 隙間。新しく出た隙間だけ、床の続きと箱の掃きで「そこから走れる節」を確かめる（前と同じ物は使い回す）
	void UpdateGaps(UWorld* W, float Now, bool bOn, FNav& Nav)
	{
		for (FNav::FGap& G : Nav.Gaps) { G.bSeen = false; }
		if (W && bOn)
		{
			for (TActorIterator<AXGearCCWall> It(W); It; ++It)
			{
				const AXGearCCWall* Wl = *It;
				if (Wl->EndTime <= Now || Wl->Mask == 0 || (Wl->bWave && Wl->WaveStopCm < 0.f)) { continue; }
				const float Yaw = float(Wl->GetActorRotation().Yaw);
				const FVector Ctr = Wl->GetActorLocation();
				const FVector Fw = FRotator(0.f, Yaw, 0.f).Vector();
				auto Broken = [Wl](int32 i) { return (Wl->Mask & (1 << i)) == 0 && Wl->Hp8[i] == 0; };   // HP が残っていない = 弾で割れた（地形・機体で落ちた節は HP が残る）
				for (int32 i = 0; i < AXGearCCWall::NodeN; ++i)
				{
					if (!Broken(i)) { continue; }
					int32 j = i;
					while (j + 1 < AXGearCCWall::NodeN && Broken(j + 1)) { ++j; }
					const uint32 Key = uint32(Wl->GetUniqueID()) * 64u + uint32(i * 8 + j);
					if (FNav::FGap* Old = Nav.Gaps.FindByPredicate([Key](const FNav::FGap& X) { return X.Key == Key; })) { Old->bSeen = true; i = j; continue; }
					FNav::FGap G;
					G.Key = Key;
					G.bSeen = true;
					const FVector C = Ctr + (AXGearCCWall::NodeOffsetCm(i, Yaw) + AXGearCCWall::NodeOffsetCm(j, Yaw)) * 0.5f;
					G.C = UXGearCCBoard::WorldToMap(C);
					G.P1 = UXGearCCBoard::WorldToMap(C + Fw * 300.f);
					G.P2 = UXGearCCBoard::WorldToMap(C - Fw * 300.f);
					G.WidthM = float(j - i + 1) * XGearCC::Skill::WallNodeWM;
					// 隙間の中: 床の続き（1 m ごと）と、狭い箱の掃き（割れ残りの節に当てない幅）
					const float Zw = float(Ctr.Z) / 100.f;
					FNavNode N1, N2;
					N1.P = G.P1; N2.P = G.P2;
					float Zp = 0.f;
					bool bOk = FloorAt(W, G.P1, Zw + 3.f, N1.Z) && FloorAt(W, G.P2, Zw + 3.f, N2.Z);
					Zp = N1.Z;
					for (int32 k = 1; k <= 6 && bOk; ++k) { float Z = 0.f; bOk = FloorAt(W, FMath::Lerp(G.P1, G.P2, float(k) / 6.f), Zp + 2.f, Z) && FMath::Abs(Z - Zp) <= 0.6f; Zp = Z; }
					if (bOk)
					{
						const FVector S = UXGearCCBoard::MapToWorld(N1.P, (N1.Z + 1.3f) * 100.f), E = UXGearCCBoard::MapToWorld(N2.P, (N2.Z + 1.3f) * 100.f);
						FHitResult H;
						bOk = !W->SweepSingleByObjectType(H, S, E, FRotationMatrix::MakeFromX((E - S).GetSafeNormal()).ToQuat(), FCollisionObjectQueryParams(ECC_WorldStatic),
							FCollisionShape::MakeBox(FVector(30.f, G.WidthM * 50.f - 30.f, 40.f)), FCollisionQueryParams(SCENE_QUERY_STAT(CCBotGapSweep), false));
					}
					if (bOk)
					{
						for (int32 n = 0; n < Nav.Nodes.Num(); ++n)
						{
							const FNavNode& Nd = Nav.Nodes[n];
							if (Nd.Flags & FNav::Leaf) { continue; }
							const float D1 = float(FVector2D::Distance(Nd.P, G.P1)), D2 = float(FVector2D::Distance(Nd.P, G.P2));
							if (FMath::Min(D1, D2) > 9.f) { continue; }
							const bool b1 = D1 <= D2;   // 近い方の側だけ
							if ((b1 ? G.L1 : G.L2).Num() < 8 && SegWalkable(W, b1 ? N1 : N2, Nd)) { (b1 ? G.L1 : G.L2).Add(n); }
						}
					}
					if (!bOk || G.L1.Num() == 0 || G.L2.Num() == 0) { G.WidthM = 0.f; }   // 使えない隙間（覚えておく = 毎フレーム調べ直さない）
					UE_LOG(LogTemp, Warning, TEXT("[CC-BOT] 壁の割れた所: 節 %d〜%d・(%.1f, %.1f)・幅 %.1f m・つながる節 %d + %d%s"), i, j, G.C.X, G.C.Y, G.WidthM, G.L1.Num(), G.L2.Num(), (G.WidthM > 0.f) ? TEXT("") : TEXT(" = 使わない（物か床の切れ目）"));
					Nav.Gaps.Add(MoveTemp(G));
					i = j;
				}
			}
		}
		Nav.Gaps.RemoveAll([](const FNav::FGap& X) { return !X.bSeen; });
	}

	// 盤面の表から網を作る（規則の側が試合の頭で 1 回）。戻り = 節の数
	int32 BuildNav(UWorld* W, const UXGearCCBoard& B, FNav& Out)
	{
		Out = FNav();
		auto AddNode = [&Out](const FVector2D& P, float Z, uint8 Flags, int32 Seq) -> int32
		{
			FNavNode N;
			N.P = P; N.Z = Z; N.Flags = Flags; N.Seq = Seq;
			const int32 I = Out.Nodes.Add(N);
			Out.Grid.FindOrAdd(FNav::Cell(P)).Add(I);
			return I;
		};
		auto FindNear = [&Out](const FVector2D& P, float Z, float R) -> int32
		{
			const int32 Cx = FMath::FloorToInt(P.X / 8.f), Cy = FMath::FloorToInt(P.Y / 8.f);
			for (int32 dx = -1; dx <= 1; ++dx) { for (int32 dy = -1; dy <= 1; ++dy)
			{
				const TArray<int32>* L = Out.Grid.Find((int64(Cx + dx + 4096) << 20) | int64(Cy + dy + 4096));
				if (!L) { continue; }
				for (int32 i : *L)
				{
					const FNavNode& N = Out.Nodes[i];
					if (!(N.Flags & FNav::Leaf) && FVector2D::Distance(N.P, P) <= R && FMath::Abs(N.Z - Z) <= 1.5f) { return i; }
				}
			} }
			return -1;
		};
		auto Link = [&Out](int32 A, int32 C) { if (A >= 0 && C >= 0 && A != C) { Out.Nodes[A].Adj.AddUnique(C); Out.Nodes[C].Adj.AddUnique(A); } };
		int32 NFloorMiss = 0;
		// 折れ線 → 節。bLoop = 閉じた折れ線
		auto AddPoly = [&](const FXGearCCRoute& R, bool bLoop)
		{
			const int32 N = R.Pts.Num();
			if (N < 2) { return; }
			int32 PrevNode = -1, FirstNode = -1;
			FVector2D LastKept = R.Pts[0];
			float Zhint = 0.f;
			bool bHint = false;
			for (int32 k = 0; k < N; ++k)
			{
				const uint8 Mk = R.PtFlags.IsValidIndex(k) ? R.PtFlags[k] : 0;
				const bool bLeaf = (Mk & 1) != 0;
				const bool bKeep = (k == 0) || (k == N - 1) || bLeaf || FVector2D::Distance(R.Pts[k], LastKept) >= NodeStepM
				                   || (R.PtFlags.IsValidIndex(k - 1) && (R.PtFlags[k - 1] & 1));
				if (!bKeep) { continue; }
				int32 Node = -1;
				if (bLeaf)
				{
					Node = AddNode(R.Pts[k], 20.f, FNav::Leaf | ((Mk & 2) ? FNav::Hatch : 0), k);
				}
				else
				{
					float Z = 0.f;
					// 床 = 前の節の高さ + 3 m から下を見る（頭上の橋・結晶に当てない）。最初の点は 12 m から
					if (!FloorAt(W, R.Pts[k], bHint ? Zhint + 3.f : 12.f, Z) && !FloorAt(W, R.Pts[k], 12.f, Z)) { ++NFloorMiss; continue; }
					Zhint = Z; bHint = true;
					Node = FindNear(R.Pts[k], Z, MergeM);
					if (Node >= 0) { ++Out.NMerged; }
					else { Node = AddNode(R.Pts[k], Z, (Z < -3.f) ? FNav::Interior : 0, 0); }
				}
				LastKept = R.Pts[k];
				if (PrevNode >= 0 && PrevNode != Node) { Link(PrevNode, Node); ++Out.NPolyEdges; }
				if (FirstNode < 0) { FirstNode = Node; }
				PrevNode = Node;
			}
			if (bLoop && PrevNode >= 0 && FirstNode >= 0 && PrevNode != FirstNode) { Link(PrevNode, FirstNode); ++Out.NPolyEdges; }
		};
		for (const FXGearCCRoute& R : B.Routes) { if (!R.Name.StartsWith(TEXT("bridge_core"))) { AddPoly(R, false); } }
		for (const FXGearCCRoute& L : B.Loops) { AddPoly(L, true); }
		// 内部の輪（開けた床）
		{
			float Zc = 0.f;
			TArray<int32> Ring;
			for (const float Rr : { 24.f, 12.f })
			{
				const int32 Nn = (Rr > 20.f) ? 12 : 6;
				for (int32 k = 0; k < Nn; ++k)
				{
					const float A = FMath::DegreesToRadians(360.f * float(k) / float(Nn) + ((Rr > 20.f) ? 0.f : 30.f));
					const FVector2D P(Rr * FMath::Cos(A), Rr * FMath::Sin(A));
					if (!FloorAt(W, P, 4.f, Zc)) { continue; }
					int32 Node = FindNear(P, Zc, MergeM);
					if (Node < 0) { Node = AddNode(P, Zc, (Zc < -3.f) ? FNav::Interior : 0, 0); }
					Ring.Add(Node);
					((Rr > 20.f) ? Out.CoreRingOut : Out.CoreRingIn).Add(Out.Nodes[Node].P);
				}
			}
			// 出撃点の節（名指し = 外側の出撃点の機体が、いちばん近い節へ真っすぐ向かって拠点の柱に当たり続けた）= 確かめた辺だけで道へ出る
			for (const FXGearCCSpawn& Sp : B.Spawns)
			{
				float Zs = 0.f;
				if (!FloorAt(W, Sp.P, 6.f, Zs)) { continue; }
				int32 Node = FindNear(Sp.P, Zs, MergeM);
				if (Node < 0) { Node = AddNode(Sp.P, Zs, 0, 0); }
				Ring.AddUnique(Node);
			}
			// サブ拠点（中州）の輪 = 台座（r 3）と遮蔽（r 13）の間
			int32 Ks = 0;
			for (const FXGearCCSite& St : B.Sites)
			{
				if (St.Kind != TEXT("sub") || Ks >= 2) { continue; }
				for (int32 k = 0; k < 8; ++k)
				{
					const float A = FMath::DegreesToRadians(45.f * float(k));
					const FVector2D P = St.P + FVector2D(FMath::Cos(A), FMath::Sin(A)) * 8.5f;
					float Zs = 0.f;
					if (!FloorAt(W, P, 6.f, Zs)) { continue; }
					int32 Node = FindNear(P, Zs, MergeM);
					if (Node < 0) { Node = AddNode(P, Zs, 0, 0); }
					Ring.Add(Node);
					Out.SubRing[Ks].Add(Out.Nodes[Node].P);
				}
				++Ks;
			}
			for (int32 a = 0; a < Ring.Num(); ++a)
			{
				for (int32 i = 0; i < Out.Nodes.Num(); ++i)
				{
					if (i == Ring[a] || (Out.Nodes[i].Flags & FNav::Leaf)) { continue; }
					const FNavNode& Na = Out.Nodes[Ring[a]];
					const FNavNode& Nb = Out.Nodes[i];
					if (FVector2D::Distance(Na.P, Nb.P) > InteriorLinkM || Na.Adj.Contains(i)) { continue; }
					if (SegWalkable(W, Na, Nb)) { Link(Ring[a], i); ++Out.NCross; } else { ++Out.NCrossRej; }
				}
			}
		}
		// 折れ線どうしの繋ぎ（8 m 以内・確かめた物だけ・近い順に 4 本まで）
		const int32 N0 = Out.Nodes.Num();
		for (int32 i = 0; i < N0; ++i)
		{
			if (Out.Nodes[i].Flags & FNav::Leaf) { continue; }
			struct FCand { float D; int32 J; };
			TArray<FCand, TInlineAllocator<16>> Cand;
			const FVector2D P = Out.Nodes[i].P;
			const int32 Cx = FMath::FloorToInt(P.X / 8.f), Cy = FMath::FloorToInt(P.Y / 8.f);
			for (int32 dx = -1; dx <= 1; ++dx) { for (int32 dy = -1; dy <= 1; ++dy)
			{
				const TArray<int32>* L = Out.Grid.Find((int64(Cx + dx + 4096) << 20) | int64(Cy + dy + 4096));
				if (!L) { continue; }
				for (int32 j : *L)
				{
					if (j <= i || (Out.Nodes[j].Flags & FNav::Leaf) || Out.Nodes[i].Adj.Contains(j)) { continue; }
					const float D = float(FVector2D::Distance(P, Out.Nodes[j].P));
					if (D <= LinkM && FMath::Abs(Out.Nodes[j].Z - Out.Nodes[i].Z) <= 1.5f) { Cand.Add(FCand{ D, j }); }
				}
			} }
			Cand.Sort([](const FCand& A, const FCand& C) { return A.D < C.D; });
			int32 Made = 0;
			for (const FCand& Cd : Cand)
			{
				if (Made >= 4) { break; }
				if (SegWalkable(W, Out.Nodes[i], Out.Nodes[Cd.J])) { Link(i, Cd.J); ++Out.NCross; ++Made; } else { ++Out.NCrossRej; }
			}
		}
		// 繋がりの数（計器）: いちばん大きい塊の節の数
		int32 Big = 0, NComp = 0;
		{
			TArray<int32> Comp; Comp.Init(-1, Out.Nodes.Num());
			for (int32 s = 0; s < Out.Nodes.Num(); ++s)
			{
				if (Comp[s] >= 0) { continue; }
				int32 Cnt = 0;
				TArray<int32> St; St.Add(s); Comp[s] = NComp;
				while (St.Num() > 0) { const int32 u = St.Pop(EAllowShrinking::No); ++Cnt; for (int32 v : Out.Nodes[u].Adj) { if (Comp[v] < 0) { Comp[v] = NComp; St.Add(v); } } }
				Big = FMath::Max(Big, Cnt);
				++NComp;
			}
		}
		int32 NLeaf = 0, NHatch = 0, NInt = 0;
		for (const FNavNode& Nd : Out.Nodes) { NLeaf += (Nd.Flags & FNav::Leaf) ? 1 : 0; NHatch += (Nd.Flags & FNav::Hatch) ? 1 : 0; NInt += (Nd.Flags & FNav::Interior) ? 1 : 0; }
		UE_LOG(LogTemp, Warning, TEXT("[CC-NAV] 道の網: 節 %d（葉の上 %d・落とし口 %d・内部 %d・まとめた %d・床が無くて捨てた %d）・折れ線の辺 %d・確かめて繋いだ %d（退けた %d）・塊 %d（いちばん大きい塊 = 節 %d）・巡回の輪: 内部の外 %d / 内 %d・サブ %d / %d"),
		       Out.Nodes.Num(), NLeaf, NHatch, NInt, Out.NMerged, NFloorMiss, Out.NPolyEdges, Out.NCross, Out.NCrossRej, NComp, Big,
		       Out.CoreRingOut.Num(), Out.CoreRingIn.Num(), Out.SubRing[0].Num(), Out.SubRing[1].Num());
		return Out.Nodes.Num();
	}
}
