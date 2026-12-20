# -*- coding: utf-8 -*-
"""RI1 段 1d: 壁の当たりの直し（1 回目）= 押し出し・止まる決め・節を落とす決めを、生きている節の並びごとの四角で。前の形 = 規則のビット 64。"""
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


# ---------------------------------------------------------------- 運動の頭
t, nl = rd("XGearCCMovement.h")
t = sub(t, "	float WaveTopCm[4] = { 0.f, 0.f, 0.f, 0.f };        // これより高い機体は押さない（床から）\n",
        "	float WaveTopCm[4] = { 0.f, 0.f, 0.f, 0.f };        // これより高い機体は押さない（床から）\n"
        "	// 🔴 RI1 段 1d（docs/96 §6.13「横幅に異常・壊した後も通れない」）: 押し出しは生きている節の並びごとの四角で見る（前 = 左右対称の半幅 1 つ = 割った所・無い側にも見えない壁が残った）\n"
        "	bool bWaveRuns = false;                             // 機体が毎フレーム入れる（配られた規則のビット 64 が無い = 新しい形）\n"
        "	uint8 WaveMask[4] = { 0, 0, 0, 0 };                 // 節の生死（配られた値）\n")
t = sub(t, "	void WavePush(const FVector& Cur, FVector& Delta, float Dt);",
        "	void WavePushRuns(const FVector& Cur, FVector& Delta);         // 🔴 RI1 段 1d: 節の並びごとの四角の押し出し（WavePush の頭から分かれる）\n"
        "	void WavePush(const FVector& Cur, FVector& Delta, float Dt);")
wr("XGearCCMovement.h", t, nl)

# ---------------------------------------------------------------- 運動
t, nl = rd("XGearCCMovement.cpp")
t = sub(t, "FORCENOINLINE void UXGearCCMovement::WavePush(const FVector& Cur, FVector& Delta, float Dt)\n{\n	(void)Dt;\n",
        """// ════ 🔴 RI1 段 1d（Ric 2026-12-21 02:17・docs/96 §6.13「当たり判定が横幅に異常」「目の前のブロックを壊したあとも通れない」）════
//   元 = 前の押し出し（下の WavePush）は「壁の中心からいちばん遠い生きている節までの半幅」を左右対称に使い、固まった後も崩れるまで続く = 割った節・無い側の節の所に見えない壁が残った。
//   直し = 生きている節の続き（並び）を 1 つの四角と読み、機体の箱（向きつき）と重なった時だけ、いちばん浅い向きへ出す = 固い壁の箱に当たった時と同じ答え（割った所は空く・端は見えの所まで）。
//     ・正面から来た = 前の面で止まる / 角に掛かった = 角の向きへ滑る / 割った所に機体が入りきらない（幅が足りない）= 正面で止まる
//     ・固まる前（進む間）も後も同じ式（形 A f8 = 押す → 固い壁の切り替えを刻みの時計の外で決めない）
//   前の形に戻す = xgear.CC5t にビット 64（サーバーが読む・全員に配られる）
FORCENOINLINE void UXGearCCMovement::WavePushRuns(const FVector& Cur, FVector& Delta)
{
	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);
	if (Tc < 0.0) { return; }
	if (bWaveBaseImmune)
	{
		const FVector2D Here0(Cur.X + Delta.X, Cur.Y + Delta.Y);
		for (int32 b = 0; b < NOwnBase; ++b) { if (FVector2D::DistSquared(Here0, OwnBaseCm[b]) <= OwnBaseRCm * OwnBaseRCm) { return; } }
	}
	constexpr float PadCm = 2.f;          // 面からの余白（前の押し出しと同じ 2 cm）
	constexpr float FrontMaxCm = 60.f;   // これより浅い重なり = 正面から来た（1 刻みの動き 33 cm + 壁の進み 12 cm より広く）
	const float Yr = UpdatedComponent ? FMath::DegreesToRadians(float(UpdatedComponent->GetComponentRotation().Yaw)) : 0.f;
	const FVector2D Fw(FMath::Cos(Yr), FMath::Sin(Yr)), Rt(-Fw.Y, Fw.X);
	for (int32 i = 0; i < NWave; ++i)
	{
		if (Tc >= double(WaveEndS[i]) || WaveMask[i] == 0) { continue; }
		const float Zr = float(Cur.Z) - WaveZCm[i];
		if (Zr < -150.f || Zr > WaveTopCm[i]) { continue; }
		float Lim = WaveLimitCm[i];
		if (WaveMine[i] && !WaveStopped[i] && OwnStopClk > 0 && OwnStopT0 == WaveT0S[i])   // 自分で止めた壁（前の押し出しと同じ決まり）
		{
			Lim = FMath::Min(Lim, FMath::Max(0.f, float(double(WaveSpeedCms[i]) * (double(OwnStopClk) * double(FixedDt) - double(WaveT0S[i])))));
		}
		const float Dj = FMath::Clamp(WaveSpeedCms[i] * float(Tc - double(WaveT0S[i])), 0.f, Lim);
		const FVector2D C = WaveOrgCm[i] + WaveDirW[i] * Dj;
		const FVector2D Dw = WaveDirW[i], Rw(-Dw.Y, Dw.X);
		float RunC[3], RunH[3];
		const int32 NRun = AXGearCCWall::LatRuns(WaveMask[i], RunC, RunH);
		const FVector2D Rel = FVector2D(Cur.X + Delta.X, Cur.Y + Delta.Y) - C;   // この刻みで動いた後の所
		const float A0 = float(FVector2D::DotProduct(Rel, Dw)), L0 = float(FVector2D::DotProduct(Rel, Rw));
		const float Ht = WaveHalfThickCm[i] + PadCm;
		// 機体の箱の軸（壁の枠）
		const float Fa = float(FVector2D::DotProduct(Fw, Dw)), Fl = float(FVector2D::DotProduct(Fw, Rw)), Ra = float(FVector2D::DotProduct(Rt, Dw)), Rl = float(FVector2D::DotProduct(Rt, Rw));
		const float ExA = FMath::Abs(Fa) * HalfLenCm + FMath::Abs(Ra) * HalfWidCm, ExL = FMath::Abs(Fl) * HalfLenCm + FMath::Abs(Rl) * HalfWidCm;
		const float Front0 = Ht + ExA - FMath::Abs(A0);   // 前後の重なり（この刻みの始め）
		if (Front0 <= 0.f) { continue; }                  // 壁の帯の外
		// 四角 r との重なり（4 つの軸のうち、いちばん浅い物）。0 = 離れている。N = 出す向き（壁の枠: x = 進む向き・y = 横）
		auto Overlap = [&](int32 r, float A, float L, FVector2D& N) -> float
		{
			const float Dl = L - RunC[r], Hr = RunH[r] + PadCm;
			float Best = Ht + ExA - FMath::Abs(A);
			if (Best <= 0.f) { return 0.f; }
			N = FVector2D((A >= 0.f) ? 1.f : -1.f, 0.f);   // 🔴 監査 β §5t 破-A と同じ: 前の機体は前へ・後ろの機体は後ろへ（真ん中の面で決める）
			const float O1 = Hr + ExL - FMath::Abs(Dl);
			if (O1 <= 0.f) { return 0.f; }
			if (O1 < Best) { Best = O1; N = FVector2D(0.f, (Dl >= 0.f) ? 1.f : -1.f); }
			const float P2 = A * Fa + Dl * Fl, O2 = HalfLenCm + Ht * FMath::Abs(Fa) + Hr * FMath::Abs(Fl) - FMath::Abs(P2);
			if (O2 <= 0.f) { return 0.f; }
			if (O2 < Best - 0.01f) { Best = O2; const float S2 = (P2 >= 0.f) ? 1.f : -1.f; N = FVector2D(Fa * S2, Fl * S2); }
			const float P3 = A * Ra + Dl * Rl, O3 = HalfWidCm + Ht * FMath::Abs(Ra) + Hr * FMath::Abs(Rl) - FMath::Abs(P3);
			if (O3 <= 0.f) { return 0.f; }
			if (O3 < Best - 0.01f) { Best = O3; const float S3 = (P3 >= 0.f) ? 1.f : -1.f; N = FVector2D(Ra * S3, Rl * S3); }
			return Best;
		};
		float A = A0, L = L0;
		FVector2D Nm[8];
		int32 NN = 0;
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			for (int32 r = 0; r < NRun; ++r)
			{
				FVector2D N(0.f, 0.f);
				const float O = Overlap(r, A, L, N);
				if (O <= 0.f) { continue; }
				A += float(N.X) * O;
				L += float(N.Y) * O;
				if (NN < 8) { Nm[NN++] = N; }
			}
		}
		if (NN == 0) { continue; }
		// まだ重なっている = 入りきらない（割った所の幅が機体より狭い）
		float Rest = 0.f;
		for (int32 r = 0; r < NRun; ++r) { FVector2D N(0.f, 0.f); Rest = FMath::Max(Rest, Overlap(r, A, L, N)); }
		if (Rest > 0.5f)
		{
			NN = 0;
			A = A0; L = L0;
			if (Front0 <= FrontMaxCm)
			{
				// 正面から来た = 前の面で止める
				const float Sg = (A0 >= 0.f) ? 1.f : -1.f;
				A += Sg * Front0;
				Nm[NN++] = FVector2D(Sg, 0.f);
			}
			else
			{
				// もう中に居て、向きを変えて両側に当たった = 隙間の真ん中へ寄せる（1 刻み 10 cm まで・前後へは出さない = 何 m も跳ばさない）
				int32 Rn = -1;
				for (int32 r = 0; r + 1 < NRun; ++r) { if (L0 > RunC[r] && L0 < RunC[r + 1]) { Rn = r; break; } }
				if (Rn >= 0)
				{
					const float Mid = 0.5f * ((RunC[Rn] + RunH[Rn]) + (RunC[Rn + 1] - RunH[Rn + 1]));
					L += FMath::Clamp(Mid - L0, -10.f, 10.f);
				}
			}
			++WaveTightSteps;
		}
		Delta.X += Dw.X * (A - A0) + Rw.X * (L - L0);
		Delta.Y += Dw.Y * (A - A0) + Rw.Y * (L - L0);
		for (int32 k = 0; k < NN; ++k)
		{
			// 面へ向かう速さを消す / 型 1 = 跳ね返す（前の押し出しと同じ決まり）
			const FVector2D Nn = Dw * Nm[k].X + Rw * Nm[k].Y;
			const float Vn = float(Velocity.X) * float(Nn.X) + float(Velocity.Y) * float(Nn.Y);
			if (Vn >= 0.f) { continue; }
			const int32 HitSer0 = ProtoHitSerial;
			const bool bWaveBnc = bProto && ProtoBounce(FVector(Nn.X, Nn.Y, 0.f), Vn);
			if (ProtoHitSerial != HitSer0) { ProtoHitKind = 3; }
			if (bWaveBnc) { ++ProtoWaveBounces; }
			else { Velocity.X -= Nn.X * Vn; Velocity.Y -= Nn.Y * Vn; }
		}
		++WavePushSteps;
	}
}

FORCENOINLINE void UXGearCCMovement::WavePush(const FVector& Cur, FVector& Delta, float Dt)
{
	if (bWaveRuns) { WavePushRuns(Cur, Delta); return; }   // 🔴 RI1 段 1d: 節の並びごと（下 = 前の形・ビット 64）
	(void)Dt;
""")
if "#include \"XGearCCWall.h\"" not in t:
    t = sub(t, "#include \"XGearCCMovement.h\"\n", "#include \"XGearCCMovement.h\"\n#include \"XGearCCWall.h\"   // 節の並び（LatRuns）\n")
wr("XGearCCMovement.cpp", t, nl)

t, nl = rd("XGearCCMovement.h")
t = sub(t, "	int64 WavePushSteps = 0;       // 押し出された刻み（証人）\n",
        "	int64 WavePushSteps = 0;       // 押し出された刻み（証人）\n"
        "	int64 WaveTightSteps = 0;      // 🔴 RI1 段 1d: 割った所に入りきらなかった刻み（計器）\n")
wr("XGearCCMovement.h", t, nl)

# ---------------------------------------------------------------- 機体（写す所）
t, nl = rd("XGearCCPawn.cpp")
t = sub(t, "			Move->bWaveBaseImmune = (GSr->Rule5t & 16) == 0;\n",
        "			Move->bWaveBaseImmune = (GSr->Rule5t & 16) == 0;\n"
        "			Move->bWaveRuns = (GSr->Rule5t & 64) == 0;   // 🔴 RI1 段 1d: 押し出し = 生きている節の並びごと（前へ戻す = xgear.CC5t にビット 64）\n")
t = sub(t, "				Move->WaveHalfSpanCm[i] = Wl->WaveHalfSpanCm();\n",
        "				Move->WaveHalfSpanCm[i] = Wl->WaveHalfSpanCm();\n"
        "				Move->WaveMask[i] = Wl->Mask;\n")
wr("XGearCCPawn.cpp", t, nl)

# ---------------------------------------------------------------- 壁
t, nl = rd("XGearCCWall.h")
t = sub(t, "	float WaveHalfSpanCm() const;                                // 生きている節の端までの半幅（壁の中心から）\n",
        "	float WaveHalfSpanCm() const;                                // 生きている節の端までの半幅（壁の中心から）\n"
        "	// 🔴 RI1 段 1d: 生きている節の続き（並び）= 壁の横の向きの四角（中心・半幅 cm・最大 3 つ）。運動の押し・サーバーの決め・bot の目・見えが同じ物を読む\n"
        "	static int32 LatRuns(uint8 InMask, float OutC[3], float OutH[3]);\n"
        "	static float LatOverCm(uint8 InMask, float LatCm, float ExtCm);   // 機体の横の幅（中心 ± 張り出し）と、いちばん重なる並びとの重なり cm（0 以下 = どの節の前でもない）\n")
wr("XGearCCWall.h", t, nl)

t, nl = rd("XGearCCWall.cpp")
t = sub(t, "bool AXGearCCWall::WaveFloorOK(UWorld* W, const FVector& Center, float RefZ, float& OutZ, float StepMaxCm)\n{\n",
        """int32 AXGearCCWall::LatRuns(uint8 InMask, float OutC[3], float OutH[3])
{
	constexpr float Wn = Skill::WallNodeWM * 100.f;
	int32 N = 0;
	for (int32 i = 0; i < NodeN && N < 3; ++i)
	{
		if ((InMask & (1 << i)) == 0) { continue; }
		int32 j = i;
		while (j + 1 < NodeN && (InMask & (1 << (j + 1))) != 0) { ++j; }
		OutC[N] = (0.5f * float(i + j) - 2.f) * Wn;
		OutH[N] = 0.5f * float(j - i + 1) * Wn;
		++N;
		i = j;
	}
	return N;
}

float AXGearCCWall::LatOverCm(uint8 InMask, float LatCm, float ExtCm)
{
	float C[3], H[3], Best = -1.0e6f;
	const int32 N = LatRuns(InMask, C, H);
	for (int32 r = 0; r < N; ++r) { Best = FMath::Max(Best, H[r] + ExtCm - FMath::Abs(LatCm - C[r])); }
	return Best;
}

bool AXGearCCWall::WaveFloorOK(UWorld* W, const FVector& Center, float RefZ, float& OutZ, float StepMaxCm)
{
""")
t = sub(t, "		if (NodeHP[i] <= 0.f) { Mask &= ~uint8(1 << i); bOutBroke = true; }\n",
        "		if (NodeHP[i] <= 0.f)\n"
        "		{\n"
        "			Mask &= ~uint8(1 << i);\n"
        "			bOutBroke = true;\n"
        "			const AXGearCCGameState* Gb = AXGearCCGameState::Get(GetWorld());\n"
        "			if (Gb && (Gb->Rule5t & 64) == 0) { ForceNetUpdate(); }   // 🔴 RI1 段 1d: 割れた事をすぐ配る（前 = 配る間隔の 0.1 秒まで、手元の機体は割れた所で止まったまま）\n"
        "		}\n")
t = sub(t, "				const float R = P->Move->PushRCm;\n				if (FMath::Abs(Lat) > Span + R || float(L.Z) < WaveFloorZ - 150.f",
        "				const float R = P->Move->PushRCm;\n"
        "				// 🔴 RI1 段 1d: 節の前に居る機体だけを「押している・押せない」と数える（前 = 左右対称の半幅 = 無い節の前の機体でも壁が止まった）。10 cm までの掛かり = 横へ滑る\n"
        "				if (bRunsT && LatOverCm(Mask, Lat, P->Move->WaveExtentCm(Pp)) <= 10.f) { WaveStuckT.Remove(P); continue; }\n"
        "				if (FMath::Abs(Lat) > Span + R || float(L.Z) < WaveFloorZ - 150.f")
t = sub(t, "			const FVector2D Pp(-Dir.Y, Dir.X);\n			for (TActorIterator<AXGearCCPawn> It(W); It && !Why; ++It)\n",
        "			const FVector2D Pp(-Dir.Y, Dir.X);\n"
        "			const bool bRunsT = GS && (GS->Rule5t & 64) == 0;\n"
        "			for (TActorIterator<AXGearCCPawn> It(W); It && !Why; ++It)\n")
t = sub(t, "			const float HalfW = Skill::WallNodeWM * 50.f, HalfT = Skill::WallThickM * 50.f;\n			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n",
        "			const float HalfW = Skill::WallNodeWM * 50.f, HalfT = Skill::WallThickM * 50.f;\n"
        "			const bool bRunsM = bWave && GS && (GS->Rule5t & 64) == 0;\n"
        "			const uint8 Mask0 = Mask;\n"
        "			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n")
t = sub(t, "				const float R = It->Move->PushRCm;\n				for (int32 i = 0; i < NodeN; ++i)\n				{\n					const float Yi = float(i - 2) * Skill::WallNodeWM * 100.f;\n",
        "				const float R = It->Move->PushRCm;\n"
        "				if (bRunsM)\n"
        "				{\n"
        "					// 🔴 RI1 段 1d: 箱が本当に食い込んでいる節だけ落とす（前 = 丸の半径 = 前の面に触れて押されているだけの機体の所の節まで落ちて、止まった壁に穴が空いた）。浅い重なりは押し出しが解く\n"
        "					const float Yw = FMath::DegreesToRadians(WaveYaw);\n"
        "					const FVector2D Dx(FMath::Cos(Yw), FMath::Sin(Yw)), Dy(-Dx.Y, Dx.X);\n"
        "					const float ExA = It->Move->WaveExtentCm(Dx), ExL = It->Move->WaveExtentCm(Dy);\n"
        "					for (int32 i = 0; i < NodeN; ++i)\n"
        "					{\n"
        "						const float Yi = float(i - 2) * Skill::WallNodeWM * 100.f;\n"
        "						if (HalfT + ExA - FMath::Abs(float(L.X)) > 30.f && HalfW + ExL - FMath::Abs(float(L.Y) - Yi) > 30.f) { Mask &= ~uint8(1 << i); }\n"
        "					}\n"
        "					continue;\n"
        "				}\n"
        "				for (int32 i = 0; i < NodeN; ++i)\n				{\n					const float Yi = float(i - 2) * Skill::WallNodeWM * 100.f;\n")
t = sub(t, "					if (FMath::Abs(L.X) < HalfT + R && FMath::Abs(L.Y - Yi) < HalfW + R) { Mask &= ~uint8(1 << i); }\n				}\n			}\n",
        "					if (FMath::Abs(L.X) < HalfT + R && FMath::Abs(L.Y - Yi) < HalfW + R) { Mask &= ~uint8(1 << i); }\n				}\n			}\n"
        "			if (bWave && Mask != Mask0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 固まる前に、機体と重なる節が落ちた（残りの節 %d → %d）\"), GS ? GS->Elapsed() : 0.f, FMath::CountBits(uint64(Mask0)), FMath::CountBits(uint64(Mask))); }\n")
wr("XGearCCWall.cpp", t, nl)
print("✅ 押し出し・止まる決め・節を落とす決め")
