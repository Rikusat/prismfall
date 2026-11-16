# -*- coding: utf-8 -*-
# C-4H p17: コアの内部の試験（xgear.CCRig 15）= 10 機を「十字の入口の通り抜け 6 本 + 内部の円 4 本」へ載せる。
#   Ric の測る事「コアの内部 r 31 と入口の幅で 10 機が動けるか（stall 0）」。今の配置の周回 14 本・経路 10 本は、内部（r < 31）を回る物が 1 本も無い
#   （core_sub_enemy が中心から出るだけ）。周回は配置ファイルの数（zone_r・spire_r・plaza_r）から作る = 盤面の寸法を変えれば追従する
import io, os
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCPawn.h")
s = rep(s, '''	bool bSlopeStatsOn = false;''', '''	bool bCountFlat = false;        // 🔴 C-4H: コアの内部の試験（段 15）= 平らな床でも速さと旋回半径の標本を取る
	bool bSlopeStatsOn = false;''')
wr(P, s, crlf)
s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''	if (Move && Move->FloorTiltDeg > 3.f)
	{
		RampTimeS += Dt;''', '''	if (Move && (Move->FloorTiltDeg > 3.f || bCountFlat))
	{
		RampTimeS += Dt;''')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.h")
s = rep(s, '''	void TickEdgeRig(float Dt);''', '''	void BuildCoreLoops(TArray<FXGearCCRoute>& Out) const;   // 🔴 C-4H 段 15: コアの内部の周回（通り抜け 6 + 内部の円 4）を配置ファイルの数から作る
	TArray<FXGearCCRoute> LoopsSaved;
	bool bCoreLoopsOn = false;
	float CoreSecSaved = 180.f, CoreFloorZM = 0.f;
	void TickEdgeRig(float Dt);''')
wr(P, s, crlf)

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''	case 14:  // 🔴 C-4H: エイム''', '''	case 15:  // 🔴 C-4H: コアの内部（10 機・十字の入口の通り抜け + 内部の円）
		TickSlopeRig(Dt);
		break;

	case 14:  // 🔴 C-4H: エイム''')
s = rep(s, '''			else if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13 }; }''', '''			else if (GXGearCCRig == 11) { RigQueue = { 1, 5, 10, 13, 15 }; }   // 🔴 C-4H: 15 = コアの内部''')
s = rep(s, '''void AXGearCCGameMode::TickSlopeRig(float Dt)
{
	XGEAR_GT_SCOPE("CCGameMode.TickSlopeRig");
	if (RigPhase == 0)
	{
''', '''static float GXGearCCCoreSec = 90.f;
static FAutoConsoleVariableRef CVarXGearCCCoreSec(TEXT("xgear.CCCoreSec"), GXGearCCCoreSec, TEXT("CC C-4H: コアの内部の試験（xgear.CCRig 15）の長さ s（既定 90）"));

void AXGearCCGameMode::BuildCoreLoops(TArray<FXGearCCRoute>& Out) const
{
	// 内部 = 半径 zone_r・輪の外 = spire_r・回廊の外 = plaza_r（配置ファイルの param）。入口 = 北・南・東・西（幅 12m）。内部の低い遮蔽 4 = 対角・r 17（設計の台本）
	Out.Reset();
	const float Ro = SpireRM, Rp = PlazaRM;
	const float Rc = 0.5f * (Ro + Rp);        // 回廊の中心線
	auto Line = [](TArray<FVector2D>& Pt, const FVector2D& B)
	{
		const FVector2D A = Pt.Last();
		const int32 N = FMath::Max(1, FMath::CeilToInt(FVector2D::Distance(A, B) / 6.f));
		for (int32 i = 1; i <= N; ++i) { Pt.Add(A + (B - A) * (float(i) / float(N))); }
	};
	auto Arc = [](TArray<FVector2D>& Pt, const FVector2D& C, float R, float A0Deg, float A1Deg, bool bFirst)
	{
		const float Len = FMath::Abs(FMath::DegreesToRadians(A1Deg - A0Deg)) * R;
		const int32 N = FMath::Max(2, FMath::CeilToInt(Len / 6.f));
		for (int32 i = bFirst ? 0 : 1; i <= N; ++i)
		{
			const float A = FMath::DegreesToRadians(A0Deg + (A1Deg - A0Deg) * (float(i) / float(N)));
			Pt.Add(C + FVector2D(FMath::Cos(A), FMath::Sin(A)) * R);
		}
	};
	auto Rot = [](const TArray<FVector2D>& In, float Deg) { TArray<FVector2D> O; const float C = FMath::Cos(FMath::DegreesToRadians(Deg)), S = FMath::Sin(FMath::DegreesToRadians(Deg)); for (const FVector2D& Q : In) { O.Add(FVector2D(Q.X * C - Q.Y * S, Q.X * S + Q.Y * C)); } return O; };
	auto Add = [&](const TCHAR* Name, const TArray<FVector2D>& Pt) { FXGearCCRoute R; R.Name = Name; R.Team = 0; R.Pts = Pt; Out.Add(R); };
	// 通り抜け 1: 西の入口 → 中心 → 東の入口 → 回廊を北へ → 北の入口 → 中心 → 南の入口 → 回廊を西へ（入口の中心線から 2m ずらす）
	TArray<FVector2D> T1;
	T1.Add(FVector2D(-Rc, 2.f));
	Line(T1, FVector2D(Rc, 2.f));
	Arc(T1, FVector2D::ZeroVector, Rc, 4.f, 86.f, false);
	Line(T1, FVector2D(-2.f, Rc - 9.f));
	Line(T1, FVector2D(-2.f, -Rc));
	Arc(T1, FVector2D::ZeroVector, Rc, 266.f, 184.f, false);
	Add(TEXT("core_cross_1"), T1);
	TArray<FVector2D> T2;
	for (const FVector2D& Q : T1) { T2.Add(FVector2D(-Q.X, -Q.Y)); }      // 180° 回した写し（東 → 西・南 → 北）
	Add(TEXT("core_cross_2"), T2);
	// 通り抜け 2: 入口から入り、内部で 90° 曲がって隣の入口から出て、回廊で戻る（4 つの向き）
	TArray<FVector2D> Q1;
	Q1.Add(FVector2D(-Rc, 0.f));
	Line(Q1, FVector2D(-20.f, 0.f));
	Arc(Q1, FVector2D(-20.f, 20.f), 20.f, -90.f, 0.f, false);
	Line(Q1, FVector2D(0.f, Rc - 4.f));
	Arc(Q1, FVector2D::ZeroVector, Rc, 94.f, 176.f, false);
	Add(TEXT("core_turn_WN"), Q1);
	Add(TEXT("core_turn_NE"), Rot(Q1, -90.f));
	Add(TEXT("core_turn_ES"), Rot(Q1, 180.f));
	Add(TEXT("core_turn_SW"), Rot(Q1, 90.f));
	// 内部の円（遮蔽の内 = r 10・13 / 遮蔽の外 = r 27。向きは交互）
	TArray<FVector2D> C1, C2, C3, C4;
	Arc(C1, FVector2D::ZeroVector, 10.f, 0.f, 360.f - 360.f / 12.f, true);
	Arc(C2, FVector2D::ZeroVector, 13.f, 360.f, 360.f / 14.f, true);
	Arc(C3, FVector2D::ZeroVector, 27.f, 0.f, 360.f - 360.f / 28.f, true);
	Arc(C4, FVector2D::ZeroVector, 27.f, 540.f, 180.f + 360.f / 28.f, true);
	Add(TEXT("core_circle_r10"), C1);
	Add(TEXT("core_circle_r13"), C2);
	Add(TEXT("core_circle_r27a"), C3);
	Add(TEXT("core_circle_r27b"), C4);
}

void AXGearCCGameMode::TickSlopeRig(float Dt)
{
	XGEAR_GT_SCOPE("CCGameMode.TickSlopeRig");
	if (RigPhase == 0)
	{
		if (RigStep == 15 && !bCoreLoopsOn)
		{
			// 🔴 C-4H: 周回の道をコアの内部の 10 本に差し替える（終わりに戻す）。内部の床の高さ = 中心の真上から下へ探す
			bCoreLoopsOn = true;
			LoopsSaved = Loops;
			BuildCoreLoops(Loops);
			CoreSecSaved = GXGearCCSlopeSec;
			GXGearCCSlopeSec = GXGearCCCoreSec;
			FHitResult Hc;
			FCollisionQueryParams Pc(SCENE_QUERY_STAT(XGearCCCoreZ), false);
			CoreFloorZM = GetWorld()->LineTraceSingleByChannel(Hc, FVector(0.f, 0.f, 30000.f), FVector(0.f, 0.f, -10000.f), ECC_Visibility, Pc) ? float(Hc.ImpactPoint.Z) / M2Cm : 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-CORE] 開始: 周回 %d 本（通り抜け 6 + 内部の円 4）・内部の半径 %.0fm・輪の外 %.0fm・回廊の外 %.0fm・内部の床の高さ %.2fm ｜ %.0f 秒 ｜ 挙動の組 %d・リグのブースト %d"),
			       Loops.Num(), ZoneRM, SpireRM, PlazaRM, CoreFloorZM, GXGearCCCoreSec, HandIdx(), GXGearCCRigBoost);
		}
''')
s = rep(s, '''		int32 From = CvFrom ? FMath::Max(0, CvFrom->GetInt()) : 0;
''', '''		int32 From = CvFrom ? FMath::Max(0, CvFrom->GetInt()) : 0;
		if (RigStep == 15) { From = 0; }
''')
s = rep(s, '''			P->PlaceAt(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X)));
			P->ResetSlopeStats();
			P->Move->DropCount = 0;''', '''			if (RigStep == 15) { P->PlaceAtLevel(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X)), CoreFloorZM); }
			else { P->PlaceAt(A, FMath::RadiansToDegrees(FMath::Atan2(B.Y - A.Y, B.X - A.X))); }
			P->bCountFlat = (RigStep == 15);
			P->ResetSlopeStats();
			P->Move->DropCount = 0;''')
# 総括: 段 15 は別のタグ（[CC-CORE]）= 坂のゲートの行（[CC-SLOPE] 総括）に混ぜない
a0 = s.index('		UE_LOG(LogTemp, Warning, TEXT("[CC-SLOPE] 総括 %.0f 秒・機体 %d')
a1 = s.index("RN > 0 ? RMin : 0.f, RN, SeamMax, SeamN, Loops.Num(), UXGearCCMovement::GroundFollowOn() ? 1 : 0);", a0) + len("RN > 0 ? RMin : 0.f, RN, SeamMax, SeamN, Loops.Num(), UXGearCCMovement::GroundFollowOn() ? 1 : 0);")
old = s[a0:a1]
new = '''		if (RigStep == 15)
		{
			int32 WallSum = 0;
			for (AXGearCCPawn* P2 : SlopePawns) { if (P2) { WallSum += P2->Move->WallHits; P2->bCountFlat = false; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-CORE] 総括 %.0f 秒・機体 %d ｜ stall %d 回（%d 機）・落下 %d 回・区間が進まない %d 回（%d 機）｜ 周回 最少 %.2f 回 / 平均 %.2f 回 ｜ 壁 %d 回 ｜ 最高速 %.2f m/s・押している間の下位 10%% %.2f m/s・最低 %.2f m/s（標本 %d）｜ 旋回半径 平均 %.1fm / 最小 %.1fm（標本 %d）｜ 周回の道 %d 本 ｜ 挙動の組 %d・リグのブースト %d"),
			       RigT, SlopePawns.Num(), Stalls, NStallPawns, Falls, NStuck, NStuckPawns,
			       SlopePawns.Num() > 0 ? LapsMin : 0.0, SlopePawns.Num() > 0 ? LapsSum / SlopePawns.Num() : 0.0, WallSum,
			       RampV, AllP10, AllMin, AllRampV.Num(), RN > 0 ? float(RSum / RN) : 0.f, RN > 0 ? RMin : 0.f, RN, Loops.Num(), HandIdx(), GXGearCCRigBoost);
			Loops = LoopsSaved;
			LoopsSaved.Reset();
			bCoreLoopsOn = false;
			GXGearCCSlopeSec = CoreSecSaved;
		}
		else
		{
	''' + old.replace("\n", "\n\t") + '''
		}'''
s = s[:a0] + new + s[a1:]
wr(P, s, crlf)

# ゲートの表: 新盤面の全段に「コアの内部」の行
P = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))), "xgear_gate_table.py")
g = io.open(P, encoding="utf-8").read()
g = rep(g, '''def _cck_slope_one(g):''', '''def v_cck_core(lines):
    # 🔴 C-4H: コアの内部の試験（段 15）。10 機・stall 0・落下 0・区間が進まない 0・全機 1 周以上・周回 10 本（通り抜け 6 + 内部の円 4）
    r = re.compile(r'\\[CC-CORE\\] 総括 (\\d+) 秒・機体 (\\d+) ｜ stall (\\d+) 回（(\\d+) 機）・落下 (\\d+) 回・区間が進まない (\\d+) 回（(\\d+) 機）｜ 周回 最少 ([\\d.]+) 回 / 平均 ([\\d.]+) 回 ｜ 壁 (\\d+) 回 ｜ '
                   r'最高速 ([\\d.]+) m/s・押している間の下位 10% ([-\\d.]+) m/s・最低 ([-\\d.]+) m/s（標本 (\\d+)）｜ 旋回半径 平均 ([\\d.]+)m / 最小 ([\\d.]+)m（標本 (\\d+)）｜ 周回の道 (\\d+) 本 ｜ 挙動の組 (\\d+)')
    m = [r.search(l) for l in lines]
    m = [x for x in m if x]
    if not m:
        return None, '[CC-CORE] 総括 の行が無い（xgear.CCRig 15 か 11 で走る）'
    (sec, n, st, stn, fall, stuck, stuckn, lapmin, lapavg, wall, vmax, p10, vlow, vn, rmean, rmin, rn, nloop, hand) = m[-1].groups()
    ok = (int(st) == 0 and int(fall) == 0 and int(stuck) == 0 and float(lapmin) >= 1.0 and int(n) >= 10 and int(nloop) >= 10 and int(vn) > 0)
    return ok, ('%s 秒・機体 %s ｜ stall %s 回・落下 %s 回・区間が進まない %s 回 ｜ 周回 最少 %s / 平均 %s 回 ｜ 壁 %s 回（報告）｜ 最高速 %s m/s・下位 10%% %s m/s（最低 %s）｜ '
                '旋回半径 平均 %sm（最小 %sm）｜ 周回の道 %s 本 ｜ 挙動の組 %s') % (sec, n, st, fall, stuck, lapmin, lapavg, wall, vmax, p10, vlow, rmean, rmin, nloop, hand)


def _cck_slope_one(g):''')
g = rep(g, '''verdict=v_cck_slope),
''', '''verdict=v_cck_slope),
    dict(key='cck_core', title='コアの内部（10 機・十字の入口の通り抜け 6 + 内部の円 4・stall 0・落下 0・進まない 0・全機 1 周以上）', find=r'\\[CC-CORE\\] 総括', verdict=v_cck_core),
''')
g = rep(g, "'cck_slope': '決定論的', 'cc_perf': '間欠的'}", "'cck_slope': '決定論的', 'cck_core': '決定論的', 'cc_perf': '間欠的'}")
io.open(P, "w", encoding="utf-8", newline="\n").write(g)
print("ok")
