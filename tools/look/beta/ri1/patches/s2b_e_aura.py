# RI1 段 2b D: オーバードライブの金のオーラを C++ から描く（xgear.CCRiLook の 16・既定 31）。当て済みならここは記録
import io, sys
R = "tools/ue/cpp_src/XGear/"


def edit(fn, subs):
    p = R + fn
    t = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in t else "\n"
    for a, b in subs:
        a = a.replace("\n", nl); b = b.replace("\n", nl)
        assert t.count(a) == 1, (fn, t.count(a), a[:120])
        t = t.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(t)


edit("XGearCCCfg.cpp", [
    ("static int32 GXGearCCRiLook = 15;", "static int32 GXGearCCRiLook = 31;"),
    ("（1 霜 / 2 ロックの印 / 4 オーバードライブの金の縁と秒 / 8 過熱の輪）。既定 15 = 全部。", "（1 霜 / 2 ロックの印 / 4 オーバードライブの金の縁と秒 / 8 過熱の輪 / 16 オーバードライブの金のオーラ）。既定 31 = 全部。15 = 段 2 の見え。"),
])
edit("XGearCCCombatView.h", [
    ("		float FrostNext = 0.f; int32 FrostN = 0;   // 🔴 RI1 段 2: 杭に触れた機体の霜の粒の次の秒・出した数（黄金角の番号）\n",
     "		float FrostNext = 0.f; int32 FrostN = 0;   // 🔴 RI1 段 2: 場で遅い機体の霜の粒の次の秒・出した数（黄金角の番号）\n"
     "		bool bOd = false; float OdAt = -9.f, OdEnd = -9.f;   // 🔴 RI1 段 2b: オーバードライブ（旗 256）の始まりと終わりを見た時刻\n"),
    ("	bool DrawX3Heal3(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1c",
     "	bool DrawX3Od(uint64 KeyA, uint64 KeyB, const FVector& Loc, float YawDeg, bool bFloor, float FloorZ, const FVector& HalfCm, float Age, float EndK, bool bOwn, const FVector& CamP);   // RI1 段 2b: オーバードライブの金のオーラ（XGearCCCombatView8.cpp）\n"
     "	int32 NX3Od[4] = { 0, 0, 0, 0 }; float X3OdLogT = -99.f;   // 計器: 始まりを見た・描いたフレーム・終わりの散りのフレーム・資産が無くて描けなかったフレーム\n"
     "	bool DrawX3Heal3(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1c"),
])
edit("XGearCCCombatView6.cpp", [
    ("			if (bGone) { continue; }\n			if (bTn && bVis)\n			{\n",
     "			// 🔴 RI1 段 2b（docs/96 §6.15）: オーバードライブ（旗 256）= 機体にまとう金色のオーラ。押した瞬間に立ち上がり、旗が下りる（過熱に入る）と 0.35 秒で外へ散る。見通しの門（bVis）の内だけ\n"
     "			{\n"
     "				const bool bOdNow = !bGone && (St & 256) != 0;\n"
     "				if (bOdNow && !G.bOd) { G.OdAt = Tw; ++NX3Od[0]; if (bVis && (XGearCCCfg::RiLook() & 16) != 0) { const float RmO = Rh / 100.f; Burst(Feet, FVector::UpVector, RmO * 0.5f, RmO * 2.6f, 0.32f, CGoldA); Shards(Pos + FVector(0.f, 0.f, Ext.Z), bOwn ? 4 : 7, 420.f, 0.20f, 0.50f, CGoldA); } }\n"
     "				if (!bOdNow && G.bOd) { G.OdEnd = bGone ? -9.f : Tw; if (!bGone && bVis && (XGearCCCfg::RiLook() & 16) != 0) { Shards(Pos + FVector(0.f, 0.f, Ext.Z * 0.5f), bOwn ? 4 : 6, 320.f, 0.16f, 0.45f, CGoldA); } }\n"
     "				G.bOd = bOdNow;\n"
     "				const float OdOut = (Tw - G.OdEnd) / 0.35f;\n"
     "				if (bVis && (XGearCCCfg::RiLook() & 16) != 0 && (bOdNow || (OdOut >= 0.f && OdOut < 1.f)))\n"
     "				{\n"
     "					DrawX3Od(GK(P, 250), GK(P, 251), Pos, float(P->GetActorRotation().Yaw), G.bFloor && HeightM < 4.f, G.FloorZ, Ext, Tw - G.OdAt, bOdNow ? 0.f : OdOut, bOwn, CamP);\n"
     "				}\n"
     "			}\n"
     "			if (bGone) { continue; }\n			if (bTn && bVis)\n			{\n"),
])
edit("XGearCCCombatView8.cpp", [
    ("void AXGearCCCombatView::TickX3(float Dt)\n{\n",
     "// 🔴 RI1 段 2b（docs/96 §6.15・§6.4・§6.2 の 4）: オーバードライブの金のオーラ 1 機ぶん = 帯と火の粉（網 OdBands・材 OdAura = 1 つの描く命令）+ 床に落ちる金の光（材 OdPool）\n"
     "//   Age = 押してからの秒 / EndK = 終わりの進み 0〜1（0 = 効いている間）/ 自機の画面 = 低く・薄く（照準を隠さない）/ 遠い機体 = 帯を太らせる（15 m で 1 倍 → 75 m で 1.8 倍）\n"
     "bool AXGearCCCombatView::DrawX3Od(uint64 KeyA, uint64 KeyB, const FVector& Loc, float YawDeg, bool bFloor, float FloorZ, const FVector& HalfCm, float Age, float EndK, bool bOwn, const FVector& CamP)\n"
     "{\n"
     "	const FLinearColor CGold(1.f, 0.68f, 0.14f, 1.f);\n"
     "	const float DistM = float(FVector::Dist(CamP, Loc)) / 100.f;\n"
     "	const float Wide = bOwn ? 1.f : 1.f + 0.8f * FMath::Clamp((DistM - 15.f) / 60.f, 0.f, 1.f);\n"
     "	const FRotator Yr(0.f, YawDeg, 0.f);\n"
     "	if (bFloor)\n"
     "	{\n"
     "		const float In = XEo(Age / 0.25f);\n"
     "		X2Draw(KeyB, TEXT(\"Disc\"), TEXT(\"OdPool_N\"), FTransform(Yr, FVector(Loc.X, Loc.Y, FloorZ + 5.f), FVector(HalfCm.X / 100.f * 2.5f, HalfCm.Y / 100.f * 3.5f, 1.f)), CGold, Age, EndK, In * (bOwn ? 0.7f : 1.f), 0.f);\n"
     "	}\n"
     "	UMaterialInstanceDynamic* Md = X2Draw(KeyA, TEXT(\"OdBands\"), TEXT(\"OdAura_N\"), FTransform(Yr, Loc, FVector::OneVector), CGold, Age, EndK, 1.f, bOwn ? 1.f : 0.f);\n"
     "	if (!Md) { ++NX3Od[3]; }\n"
     "	else { Md->SetVectorParameterValue(TEXT(\"Ex\"), FLinearColor(float(HalfCm.X), float(HalfCm.Y), float(HalfCm.Z), Wide)); ++NX3Od[1]; if (EndK > 0.f) { ++NX3Od[2]; } }\n"
     "	const float Tl = GetWorld() ? float(GetWorld()->GetTimeSeconds()) : 0.f;\n"
     "	if (Tl - X3OdLogT >= 5.f || Tl < X3OdLogT)\n"
     "	{\n"
     "		X3OdLogT = Tl;\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-X3] オーバードライブの金のオーラ: 始まりを見た %d・描いたフレーム %d・終わりの散り %d・🔴 資産が無くて描けない %d ｜ 今の 1 機 = 押してから %.2f 秒・距離 %.1f m・%s・船体の半分 %.0f × %.0f × %.0f cm\"),\n"
     "		       NX3Od[0], NX3Od[1], NX3Od[2], NX3Od[3], Age, DistM, bOwn ? TEXT(\"自機\") : TEXT(\"ほかの機体\"), HalfCm.X, HalfCm.Y, HalfCm.Z);\n"
     "	}\n"
     "	return Md != nullptr;\n"
     "}\n"
     "\n"
     "void AXGearCCCombatView::TickX3(float Dt)\n{\n"),
    ("	if (X3PinKind == 1) { if (DrawX3Field(1, X3PinF, GRiDemoT, Lt, false)) { ++NX3[2]; } }\n",
     "	// 🔴 RI1 段 2b: 金のオーラの止めた姿（xgear.CCRiDemoPin 3 = xgear.CCRiDemoT の秒・4 秒を越えると散る所。xgear.CCRiDemoFoe 1 = いちばん近いほかの機体に）と、重さの場面（xgear.CCRiDemoLoop の 4 = アサルトの機体ぜんぶに 4 秒 + 休み 1.5 秒）\n"
     "	auto DemoOd = [&](AXGearCCPawn* Tg, uint32 Slot, float T)\n"
     "	{\n"
     "		if (!Tg || Tg->bDead || Tg->IsLookGone() || T < 0.f || T >= 4.35f) { return; }\n"
     "		const FVector Tp = Tg->GetActorLocation(), Ex = Tg->Hull ? FVector(Tg->Hull->GetScaledBoxExtent()) : FVector(150.f, 150.f, 40.f);\n"
     "		FVector Cp = FVector::ZeroVector; FRotator Cr = FRotator::ZeroRotator;\n"
     "		if (APlayerController* PCo = W->GetFirstPlayerController()) { PCo->GetPlayerViewPoint(Cp, Cr); }\n"
     "		DrawX3Od(XK(Slot, 0), XK(Slot, 1), Tp, float(Tg->GetActorRotation().Yaw), true, float(Floor(Tp).Z), Ex, T, FMath::Clamp((T - 4.f) / 0.35f, 0.f, 1.f), Tg == Me, Cp);\n"
     "	};\n"
     "	if (X3PinKind == 3 && Me)\n"
     "	{\n"
     "		AXGearCCPawn* Tg = Me;\n"
     "		if (GRiDemoFoe != 0) { float Bd = 1.0e9f; for (AXGearCCPawn* P : FrPawns) { if (P && P != Me && !P->bDead) { const float D = float(FVector::Dist(P->GetActorLocation(), Me->GetActorLocation())); if (D < Bd) { Bd = D; Tg = P; } } } }\n"
     "		DemoOd(Tg, 3, GRiDemoT);\n"
     "	}\n"
     "	if ((GRiDemoLoop & 4) != 0) { uint32 Sl = 40; for (AXGearCCPawn* P : FrPawns) { if (P && P->RoleIdx == 0 && Sl < 50) { DemoOd(P, Sl++, FMath::Fmod(Tw, 5.5f)); } } }\n"
     "	if (X3PinKind == 1) { if (DrawX3Field(1, X3PinF, GRiDemoT, Lt, false)) { ++NX3[2]; } }\n"),
])
print("ok")
