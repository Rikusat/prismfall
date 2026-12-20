# -*- coding: utf-8 -*-
"""RI1 段 1d: 壁の当たりの直し（2 回目）= 押し出し・止まる決め・節を落とす決めが、同じ 1 つの計算（機体の向きつきの箱 × 節の並びの四角）を読む。bot の試しの口も足す。"""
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


# ---------------------------------------------------------------- 壁の頭: 共通の計算
t, nl = rd("XGearCCWall.h")
t = sub(t, "	static float LatOverCm(uint8 InMask, float LatCm, float ExtCm);",
        """	// 機体の箱（向きつき）を壁の枠で読んだ物（A = 進む向きの位置・L = 横の位置・Fa / Fl = 船体の前の向き・Hl / Hw = 半長・半幅。cm）
	struct FHullW { float A = 0.f, L = 0.f, Fa = 1.f, Fl = 0.f, Hl = 0.f, Hw = 0.f; };
	static FHullW HullOf(const FVector2D& RelCm, const FVector2D& WallDir, float HullYawRad, float HalfLenCm, float HalfWidCm);
	// 並びの四角（横の中心 Cr・半幅 Hr・厚みの半分 HalfT）との重なり = 4 つの軸でいちばん浅い物（cm・0 = 離れている）。OutN = 出す向き（壁の枠: X = 進む向き・Y = 横）
	static float BoxOver(const FHullW& H, float Cr, float Hr, float HalfTCm, float PadCm, FVector2D& OutN);
	static float RunsOver(uint8 InMask, const FHullW& H, float HalfTCm, float PadCm);   // 生きている並びの中でいちばん深い重なり
	static float LatOverCm(uint8 InMask, float LatCm, float ExtCm);""")
t = sub(t, "	int32 SolidState[5] = { -1, -1, -1, -1, -1 };\n",
        "	int32 SolidState[5] = { -1, -1, -1, -1, -1 };\n	bool bBreakTested = false;   // 計器: xgear.CCWallBreakTest（開発の版だけ）\n")
wr("XGearCCWall.h", t, nl)

# ---------------------------------------------------------------- 壁
t, nl = rd("XGearCCWall.cpp")
t = sub(t, "float AXGearCCWall::LatOverCm(uint8 InMask, float LatCm, float ExtCm)\n{\n",
        """AXGearCCWall::FHullW AXGearCCWall::HullOf(const FVector2D& RelCm, const FVector2D& WallDir, float HullYawRad, float HalfLenCm, float HalfWidCm)
{
	FHullW H;
	const FVector2D Side(-WallDir.Y, WallDir.X), F(FMath::Cos(HullYawRad), FMath::Sin(HullYawRad));
	H.A = float(FVector2D::DotProduct(RelCm, WallDir));
	H.L = float(FVector2D::DotProduct(RelCm, Side));
	H.Fa = float(FVector2D::DotProduct(F, WallDir));
	H.Fl = float(FVector2D::DotProduct(F, Side));
	H.Hl = HalfLenCm;
	H.Hw = HalfWidCm;
	return H;
}

float AXGearCCWall::BoxOver(const FHullW& H, float Cr, float Hr, float HalfTCm, float PadCm, FVector2D& OutN)
{
	// 船体の右の向き = (−Fl, Fa)（壁の枠は右手系: X = 進む向き・Y = 横）
	const float Ra = -H.Fl, Rl = H.Fa, Ht = HalfTCm + PadCm, Hs = Hr + PadCm, Dl = H.L - Cr;
	float Best = Ht + FMath::Abs(H.Fa) * H.Hl + FMath::Abs(Ra) * H.Hw - FMath::Abs(H.A);
	if (Best <= 0.f) { return 0.f; }
	OutN = FVector2D((H.A >= 0.f) ? 1.f : -1.f, 0.f);   // 🔴 監査 β §5t 破-A: 前の機体は前へ・後ろの機体は後ろへ（真ん中の面で決める）
	const float O1 = Hs + FMath::Abs(H.Fl) * H.Hl + FMath::Abs(Rl) * H.Hw - FMath::Abs(Dl);
	if (O1 <= 0.f) { return 0.f; }
	if (O1 < Best) { Best = O1; OutN = FVector2D(0.f, (Dl >= 0.f) ? 1.f : -1.f); }
	const float P2 = H.A * H.Fa + Dl * H.Fl, O2 = H.Hl + Ht * FMath::Abs(H.Fa) + Hs * FMath::Abs(H.Fl) - FMath::Abs(P2);
	if (O2 <= 0.f) { return 0.f; }
	if (O2 < Best - 0.01f) { Best = O2; const float S2 = (P2 >= 0.f) ? 1.f : -1.f; OutN = FVector2D(H.Fa * S2, H.Fl * S2); }
	const float P3 = H.A * Ra + Dl * Rl, O3 = H.Hw + Ht * FMath::Abs(Ra) + Hs * FMath::Abs(Rl) - FMath::Abs(P3);
	if (O3 <= 0.f) { return 0.f; }
	if (O3 < Best - 0.01f) { Best = O3; const float S3 = (P3 >= 0.f) ? 1.f : -1.f; OutN = FVector2D(Ra * S3, Rl * S3); }
	return Best;
}

float AXGearCCWall::RunsOver(uint8 InMask, const FHullW& H, float HalfTCm, float PadCm)
{
	float C[3], Hr[3], Best = 0.f;
	const int32 N = LatRuns(InMask, C, Hr);
	for (int32 r = 0; r < N; ++r) { FVector2D Nn(0.f, 0.f); Best = FMath::Max(Best, BoxOver(H, C[r], Hr[r], HalfTCm, PadCm, Nn)); }
	return Best;
}

float AXGearCCWall::LatOverCm(uint8 InMask, float LatCm, float ExtCm)
{
""")
# 止まる決め
a0 = """				// 🔴 RI1 段 1d: 節の前に居る機体だけを「押している・押せない」と数える（前 = 左右対称の半幅 = 無い節の前の機体でも壁が止まった）。10 cm までの掛かり = 横へ滑る
				if (bRunsT && LatOverCm(Mask, Lat, P->Move->WaveExtentCm(Pp)) <= 10.f) { WaveStuckT.Remove(P); continue; }
"""
t = sub(t, a0, "")
t = sub(t, "				if (OverP <= -30.f) { WaveStuckT.Remove(P); continue; }   // まだ届いていない\n",
        "				// 🔴 RI1 段 1d: 節の前に居る機体だけを「押している・押せない」と数える（前 = 左右対称の半幅 = 無い節の前の機体でも壁が止まった）。\n"
        "				//    押し出しと同じ計算（船体の向きつきの箱 × 節の並び）で、その機体の刻みの時計での壁の位置から読む = 角の外を斜めに通る機体を「押せない」と読まない\n"
        "				bool bTouch = true;\n"
        "				if (bRunsT)\n"
        "				{\n"
        "					const FHullW Hw = HullOf(Rel + Dir * double(Dist - DistP), Dir, FMath::DegreesToRadians(float(P->GetActorRotation().Yaw)), P->Move->HalfLenCm, P->Move->HalfWidCm);\n"
        "					if (RunsOver(Mask, Hw, HalfT, 30.f) <= 0.f) { WaveStuckT.Remove(P); continue; }   // 節から 30 cm より離れている\n"
        "					bTouch = RunsOver(Mask, Hw, HalfT, 0.f) > 1.f;\n"
        "				}\n"
        "				if (OverP <= -30.f) { WaveStuckT.Remove(P); continue; }   // まだ届いていない\n")
t = sub(t, "				St = (OverP > StuckCm) ? (St + Dt) : 0.f;\n", "				St = (OverP > StuckCm && bTouch) ? (St + Dt) : 0.f;\n")
# 節を落とす決め
a1 = t.index("					// 🔴 RI1 段 1d: 箱が本当に食い込んでいる節だけ落とす")
b1 = t.index("					continue;\n", a1)
t = t[:a1] + """					// 🔴 RI1 段 1d: 箱が本当に食い込んでいる節だけ落とす（前 = 丸の半径 = 前の面に触れて押されているだけの機体の所の節まで落ちて、止まった壁に穴が空いた）。浅い重なりは押し出しが解く
					//    壁の位置 = その機体の刻みの時計での所（押し出しが当てた位置と同じ = 時計のずれ 4 刻み・47 cm を食い込みと読まない）
					const FVector2D Dw = WaveDir2();
					const FVector Lw = It->GetActorLocation();
					const float TPm = (It->Move->ClkStep > 0 && It->Move->FixedDt > 0.f) ? float(double(It->Move->ClkStep) * double(It->Move->FixedDt)) : Now;
					const float Dp = WaveDistAt(TPm);
					const FHullW Hw = HullOf(FVector2D(Lw.X - (WaveOrigin.X + Dw.X * Dp), Lw.Y - (WaveOrigin.Y + Dw.Y * Dp)), Dw, FMath::DegreesToRadians(float(It->GetActorRotation().Yaw)), It->Move->HalfLenCm, It->Move->HalfWidCm);
					for (int32 i = 0; i < NodeN; ++i)
					{
						FVector2D Nn(0.f, 0.f);
						if (BoxOver(Hw, float(i - 2) * Skill::WallNodeWM * 100.f, HalfW, HalfT, 0.f, Nn) > 30.f) { Mask &= ~uint8(1 << i); }
					}
""" + t[b1:]
# 計器: 固まった後に節を割る（bot の頭が隙間を通るかを、本当の試合で測る）
t = sub(t, "	if (HasAuthority() && bWave && bSolid) { ThruCount(); }   // 計器（RI1 段 1d）\n",
        "	if (HasAuthority() && bWave && bSolid) { ThruCount(); }   // 計器（RI1 段 1d）\n"
        "#if !UE_BUILD_SHIPPING\n"
        "	if (HasAuthority() && bWave && bSolid && !bBreakTested && Now >= SolidTime + 0.5f && XGearCCTestWall::BreakTest() != 0)\n"
        "	{\n"
        "		bBreakTested = true;   // 計器（xgear.CCWallBreakTest = 節のビット）: 固まって 0.5 秒後に、弾で割れたのと同じ道（DamageNode）で割る\n"
        "		for (int32 i = 0; i < NodeN; ++i) { bool bB = false; if (XGearCCTestWall::BreakTest() & (1 << i)) { DamageNode(Boxes[i], 1.0e6f, 1 - int32(Team), bB); } }\n"
        "	}\n"
        "#endif\n")
t = sub(t, "#include \"XGearCCWall.h\"\n", "#include \"XGearCCWall.h\"\n#include \"XGearCCTestWall.h\"   // 計器（RI1 段 1d）\n")
wr("XGearCCWall.cpp", t, nl)

# ---------------------------------------------------------------- 計器の口
t, nl = rd("XGearCCTestWall.h")
t = sub(t, "PushOffSolid();", "PushOffSolid();\n	int32 BreakTest();   // xgear.CCWallBreakTest（節のビット・既定 0）= 固まって 0.5 秒後にその節を割る（bot の頭が割れた所を通るかを、本当の試合で測る）")
wr("XGearCCTestWall.h", t, nl)

# ---------------------------------------------------------------- 運動: 共通の計算を読む
t, nl = rd("XGearCCMovement.cpp")
a = t.index("		// 機体の箱の軸（壁の枠）\n")
b = t.index("		float A = A0, L = L0;\n		FVector2D Nm[8];")
t = t[:a] + """		// 機体の箱（壁の枠）。重なりの計算 = AXGearCCWall::BoxOver（サーバーの「押せない」「節を落とす」決めと同じ 1 つの式）
		AXGearCCWall::FHullW Hb = AXGearCCWall::HullOf(Rel, Dw, Yr, HalfLenCm, HalfWidCm);
		const float ExA = FMath::Abs(Hb.Fa) * HalfLenCm + FMath::Abs(Hb.Fl) * HalfWidCm;
		const float Front0 = Ht + ExA - FMath::Abs(A0);   // 前後の重なり（この刻みの始め）
		if (Front0 <= 0.f) { continue; }                  // 壁の帯の外
		auto Overlap = [&](int32 r, float Aa, float Ll, FVector2D& N) -> float { Hb.A = Aa; Hb.L = Ll; return AXGearCCWall::BoxOver(Hb, RunC[r], RunH[r], WaveHalfThickCm[i], PadCm, N); };
""" + t[b:]
t = sub(t, "	const FVector2D Fw(FMath::Cos(Yr), FMath::Sin(Yr)), Rt(-Fw.Y, Fw.X);\n	for (int32 i = 0; i < NWave; ++i)\n	{\n		if (Tc >= double(WaveEndS[i]) || WaveMask[i] == 0)",
        "	for (int32 i = 0; i < NWave; ++i)\n	{\n		if (Tc >= double(WaveEndS[i]) || WaveMask[i] == 0)")
wr("XGearCCMovement.cpp", t, nl)
print("✅")
