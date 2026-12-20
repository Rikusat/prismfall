# -*- coding: utf-8 -*-
"""RI1 段 1d: 壁の当たりの直し（bot の側）= 目は節の並びごとの線分・道は割れた節の所を通れる・通った数の計器・押しの見えは節の在る所だけ。"""
import io
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
D = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/"


def rd(n):
    raw = io.open(D + n, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    return raw.replace("\r\n", "\n"), nl


def wr(n, t, nl):
    io.open(D + n, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))


def sub(t, a, b, n=1):
    c = t.count(a)
    if c != n:
        raise SystemExit("🔴 見つかった数 %d（期待 %d）: %r" % (c, n, a[:90]))
    return t.replace(a, b)


# ---------------------------------------------------------------- 頭の形
t, nl = rd("XGearCCBot.h")
t = sub(t, "		FVector2D HomeXY = FVector2D::ZeroVector;\n		float HomeYawDeg = 0.f;\n	};\n",
        "		FVector2D HomeXY = FVector2D::ZeroVector;\n		float HomeYawDeg = 0.f;\n"
        "		float HalfWidM = 1.6f;                  // 🔴 RI1 段 1d: 船体の半幅（割れた壁の隙間に入れるか）\n	};\n")
t = sub(t, "		// 巡回の輪（遮蔽に当たらない事を確かめた節の並び）",
        "		// 🔴 RI1 段 1d（docs/96 §6.13「壊した後も通れない」）: 弾で割れた壁の節の所 = 通れる隙間。回す役が壁のアクタから作る（節の生死と HP の段 = 全員に配られた物）。\n"
        "		//    P1・P2 = 面の両側 3 m の点・L1・L2 = そこから走れる節（床の続きと箱の掃きを確かめた物）。地形で落ちた節は入れない（その所には柵・柱が在る）\n"
        "		struct FGap { uint32 Key = 0; FVector2D C = FVector2D::ZeroVector, P1 = FVector2D::ZeroVector, P2 = FVector2D::ZeroVector; float WidthM = 0.f; bool bSeen = false; TArray<int32, TInlineAllocator<8>> L1, L2; };\n"
        "		TArray<FGap> Gaps;\n"
        "		// 壁が生えている間の道（隙間の点を足した探し・始めと終わりの節は壁をまたがない物）。前の Path はそのまま（規則のビット 64）\n"
        "		bool PathGaps(const FVector2D& From, float FromZ, const FVector2D& To, float ToZ, bool bBridgeOpen, const TArray<FWallSeg, TInlineAllocator<4>>& Walls, float HalfWidM,\n"
        "		              TArray<FVector2D>& Out, float& OutLenM, const FVector2D& AvoidC, float AvoidRM) const;\n"
        "		// 巡回の輪（遮蔽に当たらない事を確かめた節の並び）")
t = sub(t, "	int32 BuildNav(UWorld* W, const UXGearCCBoard& B, FNav& Out);\n",
        "	int32 BuildNav(UWorld* W, const UXGearCCBoard& B, FNav& Out);\n"
        "	// 🔴 RI1 段 1d: 割れた壁の隙間を網へ入れる（回す役が毎フレーム・新しい隙間だけ床と掃きを確かめる）\n"
        "	void UpdateGaps(UWorld* W, float Now, bool bOn, FNav& Nav);\n")
wr("XGearCCBot.h", t, nl)

# ---------------------------------------------------------------- 目
t, nl = rd("XGearCCBotEye.cpp")
t = sub(t, "	Out.HpMax = Me->MaxHP;\n	Out.EN = Me->Sk.EN;\n",
        "	Out.HpMax = Me->MaxHP;\n	if (Me->Move) { Out.HalfWidM = Me->Move->HalfWidCm / 100.f; }   // RI1 段 1d\n	Out.EN = Me->Sk.EN;\n")
t = sub(t, "		const FVector Ctr = Wl->GetActorLocation();\n		const float Yaw = float(Wl->GetActorRotation().Yaw);\n		int32 I0 = -1, I1 = -1;\n",
        "		const FVector Ctr = Wl->GetActorLocation();\n		const float Yaw = float(Wl->GetActorRotation().Yaw);\n"
        "		if ((GS->Rule5t & 64) == 0)\n"
        "		{\n"
        "			// 🔴 RI1 段 1d: 生きている節の並びごとに 1 本（前 = 最初の節から最後の節までの 1 本 = 割った所もふさがっていると読んだ・節 1 枚の壁は向きが 90° 違った）\n"
        "			float RunC[3], RunH[3];\n"
        "			const int32 NRun = AXGearCCWall::LatRuns(Wl->Mask, RunC, RunH);\n"
        "			const float Yr = FMath::DegreesToRadians(Yaw);\n"
        "			const FVector Side(-FMath::Sin(Yr), FMath::Cos(Yr), 0.f);\n"
        "			for (int32 r = 0; r < NRun; ++r)\n"
        "			{\n"
        "				FWallSeg Sr;\n"
        "				Sr.A = UXGearCCBoard::WorldToMap(Ctr + Side * (RunC[r] - RunH[r]));\n"
        "				Sr.B = UXGearCCBoard::WorldToMap(Ctr + Side * (RunC[r] + RunH[r]));\n"
        "				Sr.EndIn = Wl->EndTime - C.Now;\n"
        "				Sr.bMine = (int32(Wl->Team) == Team);\n"
        "				Out.Walls.Add(Sr);\n"
        "			}\n"
        "			continue;\n"
        "		}\n"
        "		int32 I0 = -1, I1 = -1;\n")
wr("XGearCCBotEye.cpp", t, nl)

# ---------------------------------------------------------------- 道
t, nl = rd("XGearCCBotNav.cpp")
t = sub(t, "#include \"XGearCCTuning.h\"\n#include \"Engine/World.h\"\n",
        "#include \"XGearCCTuning.h\"\n#include \"XGearCCWall.h\"   // RI1 段 1d: 割れた節（全員に配られた節の生死と HP の段だけ読む）\n#include \"EngineUtils.h\"\n#include \"Engine/World.h\"\n")
t = sub(t, "namespace XGearCCBot\n{\n	// 盤面の表から網を作る（規則の側が試合の頭で 1 回）。戻り = 節の数\n",
        """// 🔴 RI1 段 1d（docs/96 §6.13）: 壁が生えている間の道。前の Path と同じ探し + 割れた節の隙間（両側の 2 点）+ 始めと終わりの節は壁をまたがない物から選ぶ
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
""")
wr("XGearCCBotNav.cpp", t, nl)

# ---------------------------------------------------------------- 回す役
t, nl = rd("XGearCCBots.cpp")
t = sub(t, "	C.HpDiffs = &EyeHpDiffs;\n	// 目\n",
        "	C.HpDiffs = &EyeHpDiffs;\n"
        "	if (Nav.IsValid() && (Nav->Gaps.Num() > 0 || (GS->Rule5t & 64) == 0)) { UpdateGaps(W, C.Now, (GS->Rule5t & 64) == 0, *Nav); }   // 🔴 RI1 段 1d: 割れた壁の隙間\n"
        "	// 目\n")
wr("XGearCCBots.cpp", t, nl)

# ---------------------------------------------------------------- 頭
t, nl = rd("XGearCCBotBrain.cpp")
t = sub(t, "			if (Nav->Path(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, bNeedBridge && bBridgeOpen, W.Walls, NewPath, Len, W.BaseFoe, BaseZoneRM + 5.f))\n",
        "			// 🔴 RI1 段 1d: 壁が生えている間は、割れた節の隙間も使う探し（前の形 = ビット 64）\n"
        "			const bool bGapPath = (W.Bits5t & 64) == 0 && W.Walls.Num() > 0 && !(bNeedBridge && bBridgeOpen);\n"
        "			if (bGapPath ? Nav->PathGaps(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, W.Walls, Me.HalfWidM, NewPath, Len, W.BaseFoe, BaseZoneRM + 5.f)\n"
        "			             : Nav->Path(Me.Pos, Me.Z - 1.f, Goal, GoalZ - 1.f, bBridgeOpen, bNeedBridge && bBridgeOpen, W.Walls, NewPath, Len, W.BaseFoe, BaseZoneRM + 5.f))\n")
t = sub(t, "		FVector2D To = (M.Path.Num() > 0) ? PathTarget(M.Path, M.PathSeg, Me.Pos, Look, bEnd, LeftM) : Goal;\n",
        "		// 🔴 RI1 段 1d: 壁の隙間の前では狙いを近くに（角を切って節の端へ当たらない）\n"
        "		bool bNearGap = false;\n"
        "		if (Nav && (W.Bits5t & 64) == 0) { for (const FNav::FGap& Gp : Nav->Gaps) { if (Gp.WidthM > 0.f && Dist(Me.Pos, Gp.C) < 9.f) { bNearGap = true; break; } } }\n"
        "		FVector2D To = (M.Path.Num() > 0) ? PathTarget(M.Path, M.PathSeg, Me.Pos, bNearGap ? 4.f : Look, bEnd, LeftM) : Goal;\n")
wr("XGearCCBotBrain.cpp", t, nl)

# ---------------------------------------------------------------- 見え: 押された機体の火花は節の在る所だけ
t, nl = rd("XGearCCCombatView6.cpp")
t = sub(t, "FMath::Abs(Ac) > 2.5f * Skill::WallNodeWM * 100.f || FMath::Abs(L.Z) > 400.f) { continue; }",
        "AXGearCCWall::LatOverCm(Wl->Mask, Ac, 0.f) <= 0.f || FMath::Abs(L.Z) > 400.f) { continue; }   // RI1 段 1d: 節の在る所だけ（前 = 5 枚分の幅）\n			")
wr("XGearCCCombatView6.cpp", t, nl)

# ---------------------------------------------------------------- 計器: 試合の中で壁の面をまたいだ機体（割れた所 / 端の外 / 生きている節 = 抜けた）
t, nl = rd("XGearCCWall.h")
t = sub(t, "	const UBoxComponent* DebugBox(int32 i) const",
        "	// 🔴 RI1 段 1d の計器: 固まった壁の面をまたいだ機体（サーバー・開発の版だけ）。[0] 割れた節の所 [1] 端の外・無い節の所 [2] 🔴 生きている節（0 が正）。人 / bot を分けて数える\n"
        "	static int32 ThruN[2][3];\n"
        "	TMap<TWeakObjectPtr<AXGearCCPawn>, FVector2D> ThruLast;\n"
        "	void ThruCount();\n"
        "	const UBoxComponent* DebugBox(int32 i) const")
wr("XGearCCWall.h", t, nl)

t, nl = rd("XGearCCWall.cpp")
t = sub(t, "void AXGearCCWall::Tick(float DeltaSeconds)\n{\n",
        """int32 AXGearCCWall::ThruN[2][3] = { { 0, 0, 0 }, { 0, 0, 0 } };

void AXGearCCWall::ThruCount()
{
#if !UE_BUILD_SHIPPING
	const FTransform T = GetActorTransform();
	constexpr float Wn = Skill::WallNodeWM * 100.f;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* P = *It;
		const FVector L = T.InverseTransformPosition(P->GetActorLocation());
		const bool bIn = !P->bDead && P->Move && FMath::Abs(L.X) < 500.f && FMath::Abs(L.Y) < 1000.f && L.Z > -150.f && L.Z < Skill::WallHeightM * 100.f;
		FVector2D* Pr = ThruLast.Find(P);
		if (!bIn) { if (Pr) { ThruLast.Remove(P); } continue; }
		const FVector2D Nw(L.X, L.Y);
		if (Pr && (Pr->X < 0.f) != (Nw.X < 0.f) && FVector2D::Distance(*Pr, Nw) < 150.f)
		{
			const float K = float(Pr->X / (Pr->X - Nw.X));
			const float Lat = float(FMath::Lerp(Pr->Y, Nw.Y, double(K)));
			const int32 i = FMath::FloorToInt((Lat + 2.5f * Wn) / Wn);
			const bool bNode = i >= 0 && i < NodeN;
			const int32 Kind = (bNode && (Mask & (1 << i)) != 0) ? 2 : ((bNode && Hp8[i] == 0) ? 0 : 1);
			const int32 Hb = P->IsPlayerControlled() ? 0 : 1;
			++ThruN[Hb][Kind];
			const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 壁の面をまたいだ: %s（%s・役 %d）= %s・横 %+.2f m・節 %d・高さ %.1f m（ここまで 割れた所 人 %d / bot %d・端の外か無い節 %d / %d・生きている節 %d / %d）"), GS ? GS->Elapsed() : 0.f, *P->GetName(),
			       Hb == 0 ? TEXT("人") : TEXT("bot"), P->RoleIdx, Kind == 0 ? TEXT("割れた節の所") : (Kind == 1 ? TEXT("端の外か無い節の所") : TEXT("🔴 生きている節")), Lat / 100.f, i, L.Z / 100.f,
			       ThruN[0][0], ThruN[1][0], ThruN[0][1], ThruN[1][1], ThruN[0][2], ThruN[1][2]);
		}
		ThruLast.Add(P, Nw);
	}
#endif
}

void AXGearCCWall::Tick(float DeltaSeconds)
{
""")
t = sub(t, "	const float GrowK = bWave ? 1.f : FMath::Clamp(", "	if (HasAuthority() && bWave && bSolid) { ThruCount(); }   // 計器（RI1 段 1d）\n	const float GrowK = bWave ? 1.f : FMath::Clamp(")
wr("XGearCCWall.cpp", t, nl)
print("✅ bot の目・道・頭・計器・見え")
