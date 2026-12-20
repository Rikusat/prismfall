# -*- coding: utf-8 -*-
"""RI1 段 1c の C++（真実源 tools/ue/cpp_src/XGear）: 杭 v3（予告 → 飛び出し・全方位の網）・回復の弾 v3（頭を相手へ・床と平行・多面の殻の入れ子・層ごとの拍）・
  ロックの印（合った瞬間の白い光・回る破線の輪を戻す）・壁（Q）の白い筋の口 xgear.CCWallThin（既定 0 = 今の材のまま）。段 1 / 段 1b の描き手は残す（xgear.CCRiDemoOld 1 / 2）。
  2 回当てると落ちる。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def patch(p, pairs):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p, a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p, len(pairs))


X = "tools/ue/cpp_src/XGear/"

HEAL3 = r'''
// 回復の弾 v3（RI1 段 1c・docs/96 §6.11 = Ric の実走の判定）。Tt = 撃ってからの秒（Tt < 0 = ロックの印だけ）。戻り = まだ描く物が在るか
//   飛び方: 頭（傘の頂）を相手へ向け、床と平行に泳ぐ（出どころ → 相手をまっすぐ + ゆるい横の揺れ）。糸は過ぎた道をたどって後ろへたなびく。
//   多面の殻の入れ子: 外（JellyCap = 三角に割った半球）→ 内（JellyCapB = 面の少ない多面・逆に回る・前へずらす）→ 芯（PolyCore = 強い光）。
//   拍は 外 → 内 → 芯 の順に 0.08 秒ずつ遅れて縮み広がる。縮む時に面の線と口の縁が強く光る（材 Jelly3 の P0）。
//   ロックの印 = 見本 docs/96 §6.6 の形（4 つの角・合った瞬間の 1 回の白い光・ゆっくり回る破線の輪）。大きさ = xgear.CCRiHealK（既定 1.3）
bool AXGearCCCombatView::DrawX3Heal3(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive)
{
	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	auto LineT = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, 0.f, 1.7f, 0.f);
	};
	auto LineH = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd, float Taper)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("HoloThread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Len, Taper, 1.0f, 0.f);
	};
	auto Contract = [](float Beat) -> float   // 縮み 0（開いた）〜 1（縮んだ）: 拍の前 30 % で縮み（減速）・残りで開く
	{
		const float F = FMath::Frac(FMath::Max(Beat, 0.f));
		return (F < 0.3f) ? XEo(F / 0.3f) : 1.f - XEio((F - 0.3f) / 0.7f);
	};
	const FVector To = H.To.IsValid() ? H.To->GetActorLocation() + FVector(0.f, 0.f, 90.f) : H.ToPos;
	H.ToPos = To;
	const float HitAge = Tt - H.Dur;
	if (HitAge > 1.35f) { return false; }
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (UWorld* W = GetWorld()) { if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); } }
	const float KSz = FMath::Clamp(GRiHealK, 0.5f, 3.f);
	const FVector Up(0.f, 0.f, 1.f);
	const float LockAge = Tt + H.LockSec;
	const bool bNeg = (GRiDemoNeg & 1) != 0;
	// ロックの印（押している間 → 当たるまで残る）: 外から縮んで合う 4 つの角（0.25 秒・減速）→ 合った瞬間に 1 回白く光り、線が太くなる + ゆっくり回る破線の輪（見本 v1）
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)
	{
		const FRotator Face = FRotationMatrix::MakeFromZ((CamP - To).GetSafeNormal()).Rotator();
		const float X = XEo(LockAge / 0.25f);
		const float Al = (HitAge > 0.f) ? 1.f - XEo(HitAge / 0.35f) : X;
		const float Flash = (LockAge >= 0.25f) ? FMath::Exp(-(LockAge - 0.25f) / 0.08f) : 0.f;
		const FVector Rt = FRotationMatrix(CamR).GetScaledAxis(EAxis::Y), Uv = FRotationMatrix(CamR).GetScaledAxis(EAxis::Z);
		const float Kd = FMath::Clamp(float(FVector::Dist(CamP, To)) / 1500.f, 0.6f, 2.2f);
		const float Hx = 185.f + 120.f * (1.f - X), Hy = 95.f + 70.f * (1.f - X), Lg = 72.f * Kd, Wd = ((LockAge >= 0.25f) ? 9.f + 6.f * Flash : 8.f) * Kd;
		for (int32 c = 0; c < 4; ++c)
		{
			const float Sx = (c & 1) ? 1.f : -1.f, Sy = (c & 2) ? 1.f : -1.f;
			const FVector Cn = To - FVector(0.f, 0.f, 40.f) + Rt * (Sx * Hx) + Uv * (Sy * Hy);
			LineT(XK(Obj, 60 + c * 2), Cn + Rt * (Sx * Wd * 0.5f), Cn - Rt * (Sx * Lg), Al, Wd);
			LineT(XK(Obj, 61 + c * 2), Cn + Uv * (Sy * Wd * 0.5f), Cn - Uv * (Sy * Lg), Al, Wd);
		}
		if (Flash > 0.02f) { X2Draw(XK(Obj, 10), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(Face, To, FVector(0.5f + 0.8f * (1.f - Flash))), FLinearColor(1.f, 1.f, 1.f, 1.f), 0.f, 0.f, Flash * 0.8f, 0.f); }   // 合った瞬間の光（段 1 の形）
		X2Draw(XK(Obj, 11), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform((Face.Quaternion() * FQuat(FVector::UpVector, Tw * 1.4f)).Rotator(), To, FVector(0.9f + 0.6f * (1.f - X))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.8f), 14.f, 0.f, Al * 0.55f, 1.f);   // ゆっくり回る破線の輪（段 1 の形）
	}
	if (Tt < 0.f) { return true; }
	// 道筋 = 出どころ → 相手をまっすぐ（床と平行に近い）+ ゆるい横の揺れ（泳ぐ）。進みは拍ごと（前 30 % で 1 拍の道のりの 75 %）
	const float Dist = float(FVector::Dist(H.From, To));
	FVector Fh(To.X - H.From.X, To.Y - H.From.Y, 0.f);
	Fh = Fh.GetSafeNormal(); if (Fh.IsNearlyZero()) { Fh = FVector(1.f, 0.f, 0.f); }
	const FVector Side = FVector::CrossProduct(Up, Fh);
	auto PathAt = [&](float Uu) -> FVector
	{
		const float Env = FMath::Sin(FMath::Clamp(Uu, 0.f, 1.f) * PI);
		return FMath::Lerp(H.From, To, Uu) + Side * (FMath::Sin(Uu * (Dist / 520.f) * 2.f * PI) * 22.f * Env * KSz);
	};
	const float U = JellyProg(Tt, H.Dur);
	const FVector Pos = PathAt(U);
	FVector Dir = PathAt(FMath::Min(U + 0.02f, 1.f)) - PathAt(FMath::Max(U - 0.02f, 0.f));
	Dir.Z *= 0.35f; Dir = Dir.GetSafeNormal(); if (Dir.IsNearlyZero()) { Dir = Fh; }
	const float Beat = Tt / KPulse;
	const float C0 = Contract(Beat), C1 = Contract(Beat - 0.13f), C2 = Contract(Beat - 0.26f);   // 外 → 内 → 芯（0.08 秒ずつ遅れる）
	const float Sz = 0.85f * KSz * XEo(Tt / 0.15f) * (0.70f + 0.30f * FMath::Clamp(U / 0.25f, 0.f, 1.f));   // 傘の半径 m
	const FQuat Q0 = FRotationMatrix::MakeFromZ(Dir).ToQuat();   // 頂 = 進む向き
	const float Roll = Tw * 0.7f;
	const float FloorZ = H.FloorZ;
	if (Tt < 0.25f)   // 出（砲口の光の輪）
	{
		const float X = Tt / 0.25f;
		X2Draw(XK(Obj, 12), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotationMatrix::MakeFromZ(Fh).Rotator(), H.From, FVector(0.25f + 0.65f * XEo(X))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f - X), 0.f, 0.f, 1.2f, 0.f);
	}
	if (HitAge <= 0.f)
	{
		auto Shell = [&](uint64 Key, const TCHAR* Mesh, float Cc, float Rk, float FwdCm, float RollK, float Layer)
		{
			const float Wd = 1.18f - 0.44f * Cc, Ht = 0.80f + 0.52f * Cc;   // 縮む = 細く長く / 開く = 広く平たく
			X2Draw(Key, Mesh, TEXT("Jelly3_N"), FTransform(Q0 * FQuat(FVector::UpVector, Roll * RollK), Pos + Dir * (Sz * FwdCm), FVector(Sz * Rk * Wd, Sz * Rk * Wd, Sz * Rk * Ht)), Lime, 1.f - 0.9f * Cc, Layer, 1.f, 0.f);
		};
		Shell(XK(Obj, 1), TEXT("JellyCap"), C0, 1.f, 0.f, 1.f, 0.f);
		if (!bNeg)
		{
			Shell(XK(Obj, 2), TEXT("JellyCapB"), C1, 0.60f, 14.f, -1.6f, 1.f);
			const float Rc = Sz * 0.20f * (1.f + 0.30f * C2);
			X2Draw(XK(Obj, 3), TEXT("PolyCore"), TEXT("Jelly3_N"), FTransform(Q0 * FQuat(FVector::UpVector, Roll * 2.3f) * FQuat(FVector(1.f, 0.f, 0.f), Roll * 1.1f), Pos + Dir * (Sz * (46.f + 16.f * C2)), FVector(Rc)), Lime, 1.f - 0.9f * C2, 4.f, 1.f, 0.f);
			// にじみ（柔らかい光の塊）と、床の光（近くの床を黄緑に照らす = 点の光は増やさない・設計 §8.7）。縮む時に強くなる
			X2Draw(XK(Obj, 5), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, Pos - Dir * (Sz * 30.f), FVector(Sz * 1.9f)), Lime, 1.f, 2.f, 1.5f + 0.5f * C0, 0.f);
			const float Hgt = FMath::Max(float(Pos.Z) - FloorZ, 0.f);
			const float Rf = Sz * (2.6f + Hgt / 260.f);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, FVector(Pos.X, Pos.Y, FloorZ + 6.f), FVector(Rf * 0.8f, Rf * 0.8f, Rf * 0.016f)), Lime, 1.f, 3.f, (0.50f + 0.25f * C0) * FMath::Exp(-Hgt / 330.f), 0.f);
			X2Draw(XK(Obj, 7), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, FVector(Pos.X, Pos.Y, FloorZ + 8.f), FVector(Rf * (0.45f + 0.12f * C0))), FLinearColor(Lime.R, Lime.G, Lime.B, 0.75f * FMath::Exp(-Hgt / 330.f)), 0.f, 0.f, 1.2f, 0.f);
		}
		H.Trail.Add(FVector4f(float(Pos.X), float(Pos.Y), float(Pos.Z), Tw));
		if (H.Trail.Num() > 90) { H.Trail.RemoveAt(0, H.Trail.Num() - 90); }
		auto Past = [&](float BackCm) -> FVector   // 過ぎた道を道のり cm でたどる
		{
			FVector Prev = Pos; float Acc = 0.f;
			for (int32 i = H.Trail.Num() - 1; i >= 0; --i)
			{
				const FVector Pi(H.Trail[i].X, H.Trail[i].Y, H.Trail[i].Z);
				const float Seg = float(FVector::Dist(Prev, Pi));
				if (Acc + Seg >= BackCm) { return (Seg > 0.01f) ? Prev + (Pi - Prev) * ((BackCm - Acc) / Seg) : Pi; }
				Acc += Seg; Prev = Pi;
			}
			return Prev - Dir * (BackCm - Acc);
		};
		if (bLive && GRiDemoNeg == 0 && Tw >= H.NextShard)
		{
			H.NextShard = Tw + 0.22f;
			XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyShard"), Pos - Dir * (Sz * 30.f), FRotationMatrix::MakeFromX(-Dir).Rotator(), true); ++NX3Fx[4];
		}
		// 糸 6 本 × 4 節: 口の縁から後ろへたなびく（過ぎた道をたどる・節ごとに遅れた拍ですぼまり、開く時に広がって揺れる・少し垂れる）
		const float RimR = (0.80f + 0.30f * (1.f - 0.9f * C0)) * Sz * (1.18f - 0.44f * C0) * 100.f;
		for (int32 k = 0; k < (bNeg ? 0 : 6); ++k)
		{
			const float An = 2.f * PI * float(k) / 6.f + Roll;
			const FVector Rd = Q0.RotateVector(FVector(FMath::Cos(An), FMath::Sin(An), 0.f)), Tg = Q0.RotateVector(FVector(-FMath::Sin(An), FMath::Cos(An), 0.f));
			FVector A = Pos + Rd * RimR;
			for (int32 s = 0; s < 4; ++s)
			{
				const float Cs = Contract((Tt - 0.07f * float(s + 1)) / KPulse);
				const float Back = Sz * (26.f + 34.f * float(s + 1));
				const float Fl = (1.f - 0.20f * float(s + 1)) * (1.10f - 0.50f * Cs);
				const float Sw = FMath::Sin(Tw * 5.f + float(k) * 1.7f + float(s) * 1.1f) * (7.f + 9.f * float(s)) * (0.5f + 0.8f * (1.f - Cs)) * Sz;
				const float Droop = Sz * 5.f * FMath::Pow(float(s + 1), 1.4f);
				const FVector B = Past(Back) + Rd * (RimR * Fl) - Up * Droop + Tg * Sw;
				LineH(XK(Obj, 20 + k * 4 + s), A, B, 1.0f - 0.12f * float(s), (17.f - 3.f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);
				A = B;
			}
		}
	}
	else
	{
		// 当たる: 殻が 外 → 内 → 芯 の順に開いてほどける（0.55 秒ずつ・0.07 秒ずらす）+ 輪 2 重 × 2 組が機体を下から上へ通る + 相手と床に黄緑の光が残る
		if (bLive && GRiDemoNeg == 0 && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), To + Up * 70.f, FRotator(-90.f, 0.f, 0.f), true); ++NX3Fx[5]; }
		const float SzH = 0.85f * KSz;
		const FQuat QH = FRotationMatrix::MakeFromZ(Fh).ToQuat();
		if (!bNeg)
		{
			const float Xg = FMath::Clamp(HitAge / 1.0f, 0.f, 1.f);
			const float In = FMath::Min(1.f, HitAge / 0.12f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, To - Up * 130.f, FVector(1.45f + 0.25f * XEo(Xg))), Lime, 1.f, 2.f, 1.4f * (1.f - Xg) * (1.f - Xg) * In, 0.f);
			const float Rf = 2.4f + 0.9f * XEo(Xg);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, FVector(To.X, To.Y, To.Z - 150.f + 6.f), FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.55f * (1.f - Xg) * In, 0.f);
			const float Xe = FMath::Clamp(HitAge / 0.7f, 0.f, 1.f);
			if (Xe < 1.f) { X2Draw(XK(Obj, 18), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To - Up * 140.f, FVector(1.2f + 3.0f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, (1.f - Xe) * 2.f)), 0.f, 0.f, 1.2f, 0.f); }
		}
		static const TCHAR* const KMesh[3] = { TEXT("JellyCap"), TEXT("JellyCapB"), TEXT("PolyCore") };
		static const float KRk[3] = { 1.f, 0.60f, 0.20f }, KLayer[3] = { 0.f, 1.f, 4.f };
		for (int32 i = 0; i < (bNeg ? 1 : 3); ++i)
		{
			const float Un = FMath::Clamp((HitAge - 0.07f * float(i)) / 0.55f, 0.f, 1.f);
			if (HitAge < 0.07f * float(i) || Un >= 1.f) { continue; }
			const float S = SzH * KRk[i] * (1.f + (i == 2 ? 2.2f : 1.1f) * XEo(Un));
			X2Draw(XK(Obj, 1 + i), KMesh[i], TEXT("Jelly3_N"), FTransform(QH * FQuat(FVector::UpVector, Roll * (i == 1 ? -1.6f : 1.f)), To - Fh * (S * (i == 2 ? 0.f : 55.f)), FVector(S * 1.25f, S * 1.25f, S * 0.85f)), Lime, 1.f, KLayer[i], 1.f - Un * Un, XEi(Un) * 0.6f);
		}
		for (int32 r = 0; r < (bNeg ? 0 : 4); ++r)
		{
			// 輪 2 重 × 2 組（機体を下から上へ通る・組の中は 0.07 秒ずらす）
			const float Xr = FMath::Clamp((HitAge - 0.22f * float(r / 2) - 0.07f * float(r % 2)) / 0.80f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingThin"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-70.f + 230.f * XEo(Xr)), FVector((2.1f + 0.35f * float(r % 2)) * (1.f - 0.18f * Xr))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, FMath::Sin(Xr * PI) * 2.f)), 0.f, 0.f, 1.2f, 0.f);
		}
	}
	return true;
}
'''

patch(X + "XGearCCCombatView8.cpp", [
    # 定数
    ("	const float KFieldEnd = 0.85f;     // 砕けて消える長さ 秒（見本 v1 = 約 0.8）\n",
     "	const float KFieldEnd = 0.85f;     // 砕けて消える長さ 秒（見本 v1 = 約 0.8）\n"
     "	const float KSpikeBurst = 1.15f;   // 🔴 RI1 段 1c: 杭 v3 の飛び出しの始まりの秒（材 IceSpike3 の KSPIKE_BURST と同じ数・中心の輪から縁へ 0.30 秒で広がる）。段 2 の「突き出しの瞬間の 150」はこの時刻に掛ける\n"),
    # 資産
    ("&& X2LoadMat(TEXT(\"HoloThread_N\")) && X2LoadMat(TEXT(\"HoloFlat_N\"));   // RI1 段 1b\n",
     "&& X2LoadMat(TEXT(\"HoloThread_N\")) && X2LoadMat(TEXT(\"HoloFlat_N\"))   // RI1 段 1b\n"
     "			&& X2LoadMesh(TEXT(\"IceSpikes3\")) && X2LoadMesh(TEXT(\"JellyCapB\")) && X2LoadMesh(TEXT(\"PolyCore\")) && X2LoadMat(TEXT(\"IceSpike3_N\")) && X2LoadMat(TEXT(\"Jelly3_N\"));   // RI1 段 1c\n"),
    # かけらの粒 = 飛び出しの輪に合わせる（段 1c）
    ("		if (Age >= 0.45f && Age <= 1.12f && Age >= F.NextChip)   // 杭の根元から飛ぶかけら（その時に突き出す輪）\n"
     "		{\n"
     "			F.NextChip = Age + 0.05f;\n"
     "			const float Fr = FMath::Clamp((Age - 0.42f) / 0.62f, 0.15f, 0.90f);\n"
     "			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT(\"X3Chip\"), At(Fr), UpRot, true); ++NX3Fx[1]; }\n"
     "		}\n",
     "		if (GRiDemoOld == 0)\n"
     "		{\n"
     "			if (Age >= KSpikeBurst && Age <= KSpikeBurst + 0.45f && Age >= F.NextChip)   // 段 1c: 飛び出す輪の根元から飛ぶかけら（中心 → 縁・0.30 秒）\n"
     "			{\n"
     "				F.NextChip = Age + 0.04f;\n"
     "				const float Fr = FMath::Clamp(0.22f + (Age - KSpikeBurst) / 0.30f * 0.68f, 0.22f, 0.90f);\n"
     "				for (int32 k = 0; k < 3; ++k) { XGearCCFx2::GapFx(W, TEXT(\"X3Chip\"), At(Fr), UpRot, true); ++NX3Fx[1]; }\n"
     "			}\n"
     "		}\n"
     "		else if (Age >= 0.45f && Age <= 1.12f && Age >= F.NextChip)   // 杭の根元から飛ぶかけら（その時に突き出す輪）\n"
     "		{\n"
     "			F.NextChip = Age + 0.05f;\n"
     "			const float Fr = FMath::Clamp((Age - 0.42f) / 0.62f, 0.15f, 0.90f);\n"
     "			for (int32 k = 0; k < 2; ++k) { XGearCCFx2::GapFx(W, TEXT(\"X3Chip\"), At(Fr), UpRot, true); ++NX3Fx[1]; }\n"
     "		}\n"),
    # 杭の描き分け
    ("		if (GRiDemoOld != 0) { X2Draw(XK(Obj, 3), TEXT(\"IceSpikes\"), TEXT(\"IceSpike_N\"),",
     "		if (GRiDemoOld == 0)\n"
     "		{\n"
     "			// RI1 段 1c: 杭 v3 = 中心の周りの全方位・背を高く・白い稜線を細く。動き = 予告（凍る輪が通ると先が少し出て止まる・光る）→ KSpikeBurst から勢いよく飛び出す（材の押し出し）\n"
     "			X2Draw(XK(Obj, 3), TEXT(\"IceSpikes3\"), TEXT(\"IceSpike3_N\"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(Tc0.R, Tc0.G, Tc0.B, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, FMath::DegreesToRadians(F.YawDeg));\n"
     "			const float Xb = (Age - KSpikeBurst) / 0.40f;   // 飛び出しの衝撃の輪（中心 → 縁・減速しながら薄れる）\n"
     "			if (Xb > 0.f && Xb < 1.f) { X2Draw(XK(Obj, 5), TEXT(\"RingThin\"), TEXT(\"FloorRing_N\"), FTransform(FRotator::ZeroRotator, Ct + FVector(0.f, 0.f, 3.f), FVector(2.5f + (F.Rm - 2.5f) * XEo(Xb))), FLinearColor(1.f, 1.f, 1.f, 1.f), 12.f, 0.f, 0.55f * (1.f - Xb), 0.f); }\n"
     "		}\n"
     "		else if (GRiDemoOld == 1) { X2Draw(XK(Obj, 3), TEXT(\"IceSpikes\"), TEXT(\"IceSpike_N\"),"),
    ("		if ((GRiDemoOld != 0) ? DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true) : DrawX3Heal2(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true))",
     "		if ((GRiDemoOld == 1) ? DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true) : ((GRiDemoOld == 2) ? DrawX3Heal2(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true) : DrawX3Heal3(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true)))"),
    ("		if ((GRiDemoOld != 0) ? DrawX3Heal(2, X3PinH, Tt, Tw, false) : DrawX3Heal2(2, X3PinH, Tt, Tw, false))",
     "		if ((GRiDemoOld == 1) ? DrawX3Heal(2, X3PinH, Tt, Tw, false) : ((GRiDemoOld == 2) ? DrawX3Heal2(2, X3PinH, Tt, Tw, false) : DrawX3Heal3(2, X3PinH, Tt, Tw, false)))"),
    ("	return true;\n}\n\nvoid AXGearCCCombatView::", "	return true;\n}\n" + HEAL3 + "\nvoid AXGearCCCombatView::"),
])
patch(X + "XGearCCCombatView.h", [
    ("	bool DrawX3Heal2(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1b: 拍動・ホロの馴染み・大きさの口\n",
     "	bool DrawX3Heal2(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1b: 拍動・ホロの馴染み・大きさの口\n"
     "	bool DrawX3Heal3(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1c: 頭を相手へ・床と平行・多面の殻の入れ子と層ごとの拍・ロックの印を見本の形へ\n"),
])
# 壁（Q）の白い筋の口
patch(X + "XGearCCFx2.cpp", [
    ("	int32 GFxGap = 1;   // 技の VFX の抜けを埋める回（Ric 2026-12-06）\n",
     "	// 🔴 RI1 段 1c（Ric 2026-12-20・docs/96 §6.11）: ディフェンダーの壁（Q）の白い筋（継ぎ目の線・にじみ・頂点の星）を細く小さくした材 M_X2_CrystalWall2_* を使う口。\n"
     "	//    0 = 今の材のまま（既定 = 画素の基準は変わらない）/ 1 = 細い筋。Ric が確認部屋で合格してから、次の段で既定に入れる。配る版では口ごと外す = 0 に固定\n"
     "#if XGEAR_WITH_PROBE\n"
     "	int32 GFxWallThin = 0;\n"
     "	FAutoConsoleVariableRef CVarFxWallThin(TEXT(\"xgear.CCWallThin\"), GFxWallThin, TEXT(\"CC RI1 段 1c（docs/96 §6.11）: ディフェンダーの壁（Q）の白い筋。0 = 今の見え（既定）/ 1 = 細く小さく（材 CrystalWall2）。試合の途中で替えても付いてくる\"));\n"
     "#else\n"
     "	const int32 GFxWallThin = 0;   // [配る版で閉じた口] xgear.CCWallThin\n"
     "#endif\n"
     "	int32 GFxGap = 1;   // 技の VFX の抜けを埋める回（Ric 2026-12-06）\n"),
    ("bool RiLook(const UWorld* W) { return GFxRi != 0 && Gap(W); }",
     "bool WallThin() { return GFxWallThin != 0; }   // 🔴 RI1 段 1c: xgear.CCWallThin（壁の白い筋を細く）\n"
     "bool RiLook(const UWorld* W) { return GFxRi != 0 && Gap(W); }"),
])
patch(X + "XGearCCFx2.h", [
    ("	bool RiLook(const UWorld* W);", "	bool WallThin();                  // 🔴 RI1 段 1c（docs/96 §6.11）: xgear.CCWallThin（壁の白い筋を細く小さくした材を使う・既定 0）\n	bool RiLook(const UWorld* W);"),
])
patch(X + "XGearCCWall.cpp", [
    ("		const int32 AllyNow = (int32(Team) == XGearCCCfg::LocalTeam(W)) ? 1 : 0;\n		if (WantX2 != X2Look || (X2Look == 1 && AllyNow != X2Ally))",
     "		const bool bAlly = int32(Team) == XGearCCCfg::LocalTeam(W);\n"
     "		const int32 AllyNow = (bAlly ? 1 : 0) + (XGearCCFx2::WallThin() ? 2 : 0);   // 🔴 RI1 段 1c: 白い筋の口が替わった時も材を置き直す（+2）\n"
     "		if (WantX2 != X2Look || (X2Look == 1 && AllyNow != X2Ally))"),
    ("UMaterialInterface* Mt = LoadObject<UMaterialInterface>(nullptr, AllyNow ? TEXT(\"/Game/XGear/VFX2/M_X2_CrystalWall_A.M_X2_CrystalWall_A\") : TEXT(\"/Game/XGear/VFX2/M_X2_CrystalWall_F.M_X2_CrystalWall_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);",
     "UMaterialInterface* Mt = LoadObject<UMaterialInterface>(nullptr, bAlly ? TEXT(\"/Game/XGear/VFX2/M_X2_CrystalWall_A.M_X2_CrystalWall_A\") : TEXT(\"/Game/XGear/VFX2/M_X2_CrystalWall_F.M_X2_CrystalWall_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet);\n"
     "				if (XGearCCFx2::WallThin())   // 細い筋の材（無ければ今の材のまま）\n"
     "				{\n"
     "					if (UMaterialInterface* M2 = LoadObject<UMaterialInterface>(nullptr, bAlly ? TEXT(\"/Game/XGear/VFX2/M_X2_CrystalWall2_A.M_X2_CrystalWall2_A\") : TEXT(\"/Game/XGear/VFX2/M_X2_CrystalWall2_F.M_X2_CrystalWall2_F\"), nullptr, LOAD_NoWarn | LOAD_Quiet)) { Mt = M2; }\n"
     "				}"),
])
patch(X + "XGearCCCombatView6.cpp", [
    ("X2Draw(F.Key, *Mn, (F.Team == Lt) ? TEXT(\"CrystalWall_A\") : TEXT(\"CrystalWall_F\"), FTransform(Q, Pf, FVector(1.f)), F.Col);",
     "X2Draw(F.Key, *Mn, XGearCCFx2::WallThin() ? ((F.Team == Lt) ? TEXT(\"CrystalWall2_A\") : TEXT(\"CrystalWall2_F\")) : ((F.Team == Lt) ? TEXT(\"CrystalWall_A\") : TEXT(\"CrystalWall_F\")), FTransform(Q, Pf, FVector(1.f)), F.Col);"),
])
patch("tools/net/xgear_pkg_check.py", [
    ("    (\"xgear.CCFxRi\", \"閉じた口\", 1),\n", "    (\"xgear.CCFxRi\", \"閉じた口\", 1), (\"xgear.CCWallThin\", \"閉じた口\", 1),   # RI1 段 1c: 壁の白い筋の口\n"),
])
