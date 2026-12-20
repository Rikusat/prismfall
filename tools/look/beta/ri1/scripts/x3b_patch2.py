# -*- coding: utf-8 -*-
"""RI1 段 1b: C++ の直し
  ① 杭 = 新しい網 IceSpikes2 と材 IceSpike2（自チームの色・網の向きを渡す）。段 1 の見えは口 xgear.CCRiDemoOld 1 で残す（同じランで並べる）
  ② 回復の弾 v2 = DrawX3Heal2（拍動 = 傘の幅と高さが拍で変わる・進みは拍ごと・糸は遅れてしなる・ホロの材・にじみ・床の光）。大きさの口 xgear.CCRiHealK（1.3 / 1.5）
  ③ 粒 = 大きい版（Table3）・漂うもや X3Mist・名指しの口に 7 = X3Mist"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = R + r"\tools\ue\cpp_src\XGear" + "\\"


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p[-40:], a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", p[len(R) + 1:], len(pairs))


# ---- Niagara の表
patch(X + "XGearCCVfxBuild.cpp", [
    ('''{ X1Puff(TEXT("FbDust@N"), 2, 120.f, 210.f, 0.45f, 0.70f, 90.f, 30.f, 90.f, 40.f), X1Puff(TEXT("GlintI@N"), 4, 18.f, 34.f, 0.40f, 0.65f, 90.f, 30.f, 110.f, 60.f, 0.03f) });''',
     '''{ X1Puff(TEXT("MistI@N"), 2, 170.f, 270.f, 0.55f, 0.90f, 90.f, 30.f, 90.f, 40.f), X1Puff(TEXT("GlintI@N"), 4, 50.f, 90.f, 0.45f, 0.75f, 110.f, 30.f, 110.f, 60.f, 0.03f) });'''),
    ('''{ Cry(TEXT("CrystalI@N"), 0, 5, 0.35f, 0.55f, 160.f, 400.f, 70.f, 0.09f, 0.20f, -1500.f, 0.4f), X1Puff(TEXT("GlintI@N"), 3, 14.f, 24.f, 0.30f, 0.45f, 30.f, 40.f, 140.f, -200.f) });''',
     '''{ Cry(TEXT("CrystalI@N"), 0, 5, 0.40f, 0.60f, 160.f, 400.f, 70.f, 0.14f, 0.30f, -1500.f, 0.4f), X1Puff(TEXT("GlintI@N"), 3, 36.f, 60.f, 0.35f, 0.50f, 30.f, 40.f, 140.f, -200.f) });'''),
    ('''{ X1Puff(TEXT("GlintI@N"), 3, 18.f, 32.f, 1.6f, 2.4f, 150.f, 60.f, 150.f, 110.f) });''',
     '''{ X1Puff(TEXT("GlintI@N"), 3, 70.f, 120.f, 1.8f, 2.6f, 180.f, 60.f, 150.f, 110.f) });'''),
    ('''{ Cry(TEXT("CrystalI@N"), 1, 6, 0.45f, 0.75f, 180.f, 560.f, 80.f, 0.14f, 0.30f, -1200.f, 0.5f), X1Puff(TEXT("FbDust@N"), 1, 120.f, 200.f, 0.5f, 0.8f, 60.f, 30.f, 90.f, 30.f) });''',
     '''{ Cry(TEXT("CrystalI@N"), 1, 8, 0.50f, 0.80f, 180.f, 560.f, 80.f, 0.20f, 0.42f, -1200.f, 0.5f), X1Puff(TEXT("MistI@N"), 1, 160.f, 240.f, 0.5f, 0.8f, 60.f, 30.f, 90.f, 30.f) });'''),
    ('''{ Cry(TEXT("CrystalL@N"), 0, 3, 0.45f, 0.70f, 20.f, 90.f, 180.f, 0.06f, 0.12f, -160.f, 1.5f), X1Puff(TEXT("GlintL@N"), 2, 12.f, 20.f, 0.45f, 0.70f, 10.f, 10.f, 30.f, -30.f) });''',
     '''{ Cry(TEXT("CrystalL@N"), 0, 3, 0.45f, 0.70f, 20.f, 90.f, 180.f, 0.09f, 0.18f, -160.f, 1.5f), X1Puff(TEXT("GlintL@N"), 2, 36.f, 60.f, 0.50f, 0.80f, 20.f, 10.f, 30.f, -30.f) });'''),
    ('''{ Cry(TEXT("CrystalL@N"), 0, 12, 0.45f, 0.75f, 150.f, 520.f, 180.f, 0.08f, 0.17f, -900.f, 0.8f), X1Puff(TEXT("GlintL@N"), 10, 18.f, 32.f, 0.5f, 0.9f, 60.f, 40.f, 140.f, -220.f, 0.03f) });''',
     '''{ Cry(TEXT("CrystalL@N"), 0, 12, 0.45f, 0.75f, 150.f, 520.f, 180.f, 0.12f, 0.24f, -900.f, 0.8f), X1Puff(TEXT("GlintL@N"), 10, 45.f, 80.f, 0.6f, 1.0f, 70.f, 40.f, 140.f, -220.f, 0.03f) });'''),
    ('''		Add(TEXT("Gp_X3Ribbon"),''',
     '''		Add(TEXT("Gp_X3Mist"),     { X1Puff(TEXT("MistI@N"), 2, 240.f, 380.f, 2.4f, 3.4f, 220.f, 15.f, 45.f, 12.f) });   // RI1 段 1b: 場が続く間に板の上を漂う氷のもや（続く 8 秒の動く層）
		Add(TEXT("Gp_X3Ribbon"),'''),
])

# ---- 器
patch(X + "XGearCCCombatView.h", [
    ('''		float NextFrost = 0.f, NextChip = 0.f, NextMote = 0.f, NextShat = 0.f; int32 EmitN = 0; };''',
     '''		float NextFrost = 0.f, NextChip = 0.f, NextMote = 0.f, NextShat = 0.f, NextMist = 0.f; int32 EmitN = 0; };'''),
    ('''		float NextShard = 0.f; bool bHitFx = false; };''', '''		float NextShard = 0.f; bool bHitFx = false; float FloorZ = 0.f; };   // FloorZ = 撃った所の床の高さ（床の光を置く）'''),
    ('''	int32 NX3Fx[6] = { 0, 0, 0, 0, 0, 0 };''', '''	int32 NX3Fx[7] = { 0, 0, 0, 0, 0, 0, 0 };'''),
    ('''	bool DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);''',
     '''	bool DrawX3Heal(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);
	bool DrawX3Heal2(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive);   // RI1 段 1b: 拍動・ホロの馴染み・大きさの口'''),
])

HEAL2 = r'''
// 回復の弾 v2（RI1 段 1b・docs/96 §6.10 = Ric の確認部屋の判定）。Tt = 撃ってからの秒（Tt < 0 = ロックの印だけ）。戻り = まだ描く物が在るか
//   拍動 = 体ぜんぶで動く: 1 拍（0.6 秒）の前 30 % で傘が縮み（細く長く）ながら前へ押し出され、残り 70 % で開き（広く平たく）ながら漂う。糸は遅れてしなる。
//   ホロの馴染み: 材 Jelly2（透ける・縁ほど明るく中は薄い）・にじみ（柔らかい光の塊）・床の光（近くの床をうっすら黄緑に）・糸と輪は暗い縁の無い光の帯（HoloThread / HoloFlat）
//   ロックの角だけ段 1 の塗りの帯（Thread = 読みやすさ）。大きさ = 口 xgear.CCRiHealK（1.3 / 1.5）
bool AXGearCCCombatView::DrawX3Heal2(uint32 Obj, FX3Heal& H, float Tt, float Tw, bool bLive)
{
	const FLinearColor Lime = FLinearColor::FromSRGBColor(FColor(178, 255, 72));   // #B2FF48（Ric）
	auto LineT = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("Thread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, Al * 2.5f)), Len, 0.f, 1.0f, 0.f);
	};
	auto LineH = [&](uint64 Key, const FVector& A, const FVector& B, float Al, float Wd, float Taper)
	{
		const FVector D = B - A; const float Len = float(D.Size());
		if (Len < 4.f) { return; }
		X2Draw(Key, TEXT("Ribbon"), TEXT("HoloThread_N"), FTransform(D.Rotation(), A, FVector(Len / 100.f, Wd / 100.f, 1.f)), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Len, Taper, 1.0f, 0.f);
	};
	auto Contract = [](float Beat) -> float   // 傘の縮み 0（開いた）〜 1（縮んだ）: 拍の前 30 % で縮み（減速）・残りで開く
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
	// ロックの印（段 1 の形のまま = 4 つの角・暗い縁つきの塗りの帯）
	if (LockAge >= 0.f && HitAge < 0.35f && !bNeg)
	{
		const float X = XEo(LockAge / 0.25f);
		const float Al = (HitAge > 0.f) ? 1.f - XEo(HitAge / 0.35f) : X;
		const float Flash = (LockAge >= 0.25f) ? FMath::Max(0.f, 1.f - (LockAge - 0.25f) / 0.18f) : 0.f;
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
	}
	if (Tt < 0.f) { return true; }
	// 道筋 = 弧。進みは拍ごと（前 30 % で 1 拍の道のりの 75 % を進む = 速さが拍で伸び縮みする）。全体のならしは掛けない
	const float Dist = float(FVector::Dist(H.From, To));
	const FVector Fw = (To - H.From).GetSafeNormal();
	const FVector P1 = H.From + Fw * (Dist * 0.22f) + Up * FMath::Min(0.12f * Dist + 110.f, 380.f);
	const FVector P2 = To - Fw * (Dist * 0.20f) + Up * FMath::Min(0.14f * Dist + 170.f, 450.f);
	const FVector P3 = To + Up * 70.f;
	const float U = JellyProg(Tt, H.Dur);
	const FVector Pos = Bez(H.From, P1, P2, P3, U);
	FVector Dir = (Bez(H.From, P1, P2, P3, FMath::Min(U + 0.02f, 1.f)) - Bez(H.From, P1, P2, P3, FMath::Max(U - 0.02f, 0.f))).GetSafeNormal();
	if (Dir.IsNearlyZero()) { Dir = Up; }
	const float C = Contract(Tt / KPulse);
	const float Sz = 0.85f * KSz * XEo(Tt / 0.15f) * (0.62f + 0.38f * FMath::Clamp(U / 0.30f, 0.f, 1.f)) * (1.f - 0.15f * U);   // 傘の半径 m
	const float WdK = 1.20f - 0.46f * C, HtK = 0.78f + 0.56f * C;   // 縮む = 細く長く（幅 0.74・高さ 1.34）/ 開く = 広く平たく（幅 1.20・高さ 0.78）
	const float Open = 1.f - 0.9f * C;
	const FQuat Q0 = FRotationMatrix::MakeFromZ(Dir).ToQuat();
	const float FloorZ = H.FloorZ;
	if (Tt < 0.25f)   // 出（砲口の光の輪）
	{
		const float X = Tt / 0.25f;
		X2Draw(XK(Obj, 12), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotationMatrix::MakeFromZ(Fw).Rotator(), H.From, FVector(0.25f + 0.65f * XEo(X))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f - X), 0.f, 0.f, 1.2f, 0.f);
	}
	if (HitAge <= 0.f)
	{
		const float Spin = Tw * 0.9f;
		const FVector S3(Sz * WdK, Sz * WdK, Sz * HtK);
		X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, Spin), Pos, S3), Lime, Open, 0.f, 1.f, 0.f);
		if (!bNeg)
		{
			X2Draw(XK(Obj, 2), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, -Spin * 1.7f + 0.6f), Pos + Dir * (Sz * HtK * 10.f), S3 * 0.64f), Lime, Open, 0.5f, 1.f, 0.f);
			X2Draw(XK(Obj, 3), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0 * FQuat(FVector::UpVector, Spin * 2.3f + 1.9f), Pos + Dir * (Sz * HtK * 18.f), S3 * 0.34f), Lime, Open, 1.f, 1.f, 0.f);
			// にじみ（柔らかい光の塊）と、床の光（近くの床をうっすら黄緑に = 点の光は増やさない・設計 §8.7）
			X2Draw(XK(Obj, 5), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, Pos - Dir * (Sz * 25.f), FVector(Sz * 1.9f)), Lime, 1.f, 2.f, 0.85f + 0.15f * C, 0.f);
			const float Hgt = FMath::Max(float(Pos.Z) - FloorZ, 0.f);
			const float Rf = Sz * (2.3f + Hgt / 260.f);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, FVector(Pos.X, Pos.Y, FloorZ + 6.f), FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.75f * FMath::Exp(-Hgt / 330.f), 0.f);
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
		// 糸 6 本 × 4 節: 節ごとに遅れた拍でしなる（縮む時にすぼまり、開く時に広がって揺れる）
		const float RimR = (0.80f + 0.30f * Open) * Sz * WdK * 100.f;
		for (int32 k = 0; k < (bNeg ? 0 : 6); ++k)
		{
			const float An = 2.f * PI * float(k) / 6.f + Spin;
			const FVector Rd = Q0.RotateVector(FVector(FMath::Cos(An), FMath::Sin(An), 0.f)), Tg = Q0.RotateVector(FVector(-FMath::Sin(An), FMath::Cos(An), 0.f));
			FVector A = Pos + Rd * RimR;
			for (int32 s = 0; s < 4; ++s)
			{
				const float Cs = Contract((Tt - 0.07f * float(s + 1)) / KPulse);
				const float Back = Sz * (30.f + 46.f * float(s + 1));
				const float Fl = (1.f - 0.20f * float(s + 1)) * (1.15f - 0.55f * Cs);
				const float Sw = FMath::Sin(Tw * 5.f + float(k) * 1.7f + float(s) * 1.1f) * (8.f + 10.f * float(s)) * (0.5f + 0.8f * (1.f - Cs)) * Sz;
				const FVector B = Past(Back) + Rd * (RimR * Fl) + Tg * Sw;
				LineH(XK(Obj, 20 + k * 4 + s), A, B, 0.80f - 0.17f * float(s), (7.f - 1.3f * float(s)) * Sz, (s == 3) ? 1.f : 0.f);
				A = B;
			}
		}
	}
	else
	{
		// 当たる: 傘が開いて相手にかぶさり、ほどける（0.6 秒）+ 輪 3 本が機体を下から上へ通る + 相手と床に黄緑の光が残る（1.0 秒）
		if (bLive && GRiDemoNeg == 0 && !H.bHitFx) { H.bHitFx = true; XGearCCFx2::GapFx(GetWorld(), TEXT("X3JellyHit"), P3, FRotator(-90.f, 0.f, 0.f), true); ++NX3Fx[5]; }
		const float Un = FMath::Clamp(HitAge / 0.6f, 0.f, 1.f);
		const float SzH = 0.85f * KSz * 0.85f;
		if (!bNeg)
		{
			const float Xg = FMath::Clamp(HitAge / 1.0f, 0.f, 1.f);
			const float In = FMath::Min(1.f, HitAge / 0.12f);
			X2Draw(XK(Obj, 4), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, To - Up * 80.f, FVector(1.55f + 0.25f * XEo(Xg))), Lime, 1.f, 2.f, (1.f - Xg) * (1.f - Xg) * In, 0.f);
			const float Rf = 2.4f + 0.9f * XEo(Xg);
			X2Draw(XK(Obj, 6), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(FQuat::Identity, FVector(To.X, To.Y, To.Z - 150.f + 6.f), FVector(Rf, Rf, Rf * 0.02f)), Lime, 1.f, 3.f, 0.85f * (1.f - Xg) * In, 0.f);
			const float Xe = FMath::Clamp(HitAge / 0.7f, 0.f, 1.f);
			if (Xe < 1.f) { X2Draw(XK(Obj, 17), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To - Up * 140.f, FVector(1.2f + 3.0f * XEo(Xe))), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, (1.f - Xe) * 2.f)), 0.f, 0.f, 1.2f, 0.f); }
		}
		if (Un < 1.f)
		{
			const float S = SzH * (1.f + 0.9f * XEo(Un));
			X2Draw(XK(Obj, 1), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, P3 - Up * (70.f * XEo(Un)), FVector(S * 1.25f, S * 1.25f, S * 0.62f)), Lime, 1.f, 0.f, 1.f - Un, XEi(Un));
			X2Draw(XK(Obj, 3), TEXT("JellyCap"), TEXT("Jelly2_N"), FTransform(Q0, P3, FVector(SzH * 0.36f * (1.f + 2.2f * XEo(Un)))), Lime, 1.f, 1.f, 1.f - Un, Un);
		}
		for (int32 r = 0; r < (bNeg ? 0 : 3); ++r)
		{
			const float Xr = FMath::Clamp((HitAge - 0.16f * float(r)) / 0.85f, 0.f, 1.f);
			if (Xr <= 0.f || Xr >= 1.f) { continue; }
			X2Draw(XK(Obj, 14 + r), TEXT("RingMid"), TEXT("HoloFlat_N"), FTransform(FRotator::ZeroRotator, To + Up * (-60.f + 210.f * XEo(Xr)), FVector(2.2f - 0.5f * Xr)), FLinearColor(Lime.R, Lime.G, Lime.B, FMath::Min(1.f, FMath::Sin(Xr * PI) * 2.f)), 0.f, 0.f, 1.2f, 0.f);
		}
	}
	return true;
}

void AXGearCCCombatView::TickX3(float Dt)'''

patch(X + "XGearCCCombatView8.cpp", [
    # 口
    ('''	int32 GRiDemoFx = 0;''',
     '''	int32 GRiDemoOld = 0;
	FAutoConsoleVariableRef CVarRiDemoOld(TEXT("xgear.CCRiDemoOld"), GRiDemoOld,
		TEXT("CC RI1 段 1b（開発の版だけ・前後を同じランで並べる）: 1 = 段 1 の見え（杭 = 前の網と材・回復の弾 = 前の描き方）。0 = 既定 = 段 1b の見え"), ECVF_Cheat);
	float GRiHealK = 1.3f;
	FAutoConsoleVariableRef CVarRiHealK(TEXT("xgear.CCRiHealK"), GRiHealK,
		TEXT("CC RI1 段 1b（開発の版だけ・Ric が確認部屋で選ぶ）: 回復の弾の大きさの倍率（段 1 の大きさ = 1.0）。1.3 = 既定 / 1.5"), ECVF_Cheat);
	int32 GRiDemoFx = 0;'''),
    ('''	const int32 GRiDemoNeg = 0, GRiDemoFoe = 0, GRiDemoFx = 0; const float GRiDemoFwd = 0.f;''',
     '''	const int32 GRiDemoNeg = 0, GRiDemoFoe = 0, GRiDemoFx = 0, GRiDemoOld = 0; const float GRiDemoFwd = 0.f, GRiHealK = 1.3f;'''),
    ('''1 = X3Mote / 2 = HealMote（合格済みの対照）/ 3 = X3Frost / 4 = X3Chip / 5 = X3Shatter / 6 = X3JellyShard。0 = 既定"), ECVF_Cheat);''',
     '''1 = X3Mote / 2 = HealMote（合格済みの対照）/ 3 = X3Frost / 4 = X3Chip / 5 = X3Shatter / 6 = X3JellyShard / 7 = X3Mist。0 = 既定"), ECVF_Cheat);'''),
    # 資産
    ('''			&& X2LoadMat(TEXT("IcePlate_N")) && X2LoadMat(TEXT("IceSpike_N")) && X2LoadMat(TEXT("Jelly_N"));''',
     '''			&& X2LoadMat(TEXT("IcePlate_N")) && X2LoadMat(TEXT("IceSpike_N")) && X2LoadMat(TEXT("Jelly_N"))
			&& X2LoadMesh(TEXT("IceSpikes2")) && X2LoadMat(TEXT("IceSpike2_N")) && X2LoadMat(TEXT("Jelly2_N")) && X2LoadMat(TEXT("HoloThread_N")) && X2LoadMat(TEXT("HoloFlat_N"));   // RI1 段 1b'''),
    # 粒
    ('''			F.NextMote = Age + 0.30f;
			for (int32 k = 0; k < 4; ++k) {''', '''			F.NextMote = Age + 0.30f;
			for (int32 k = 0; k < 2; ++k) {'''),
    ('''		if (EndAge >= 0.f && EndAge <= 0.45f && EndAge >= F.NextShat)''',
     '''		if (Age >= 1.0f && EndAge < 0.f && Age >= F.NextMist)   // RI1 段 1b: 板の上を漂う氷のもや（続く 8 秒の動く層）
		{
			F.NextMist = Age + 0.5f;
			XGearCCFx2::GapFx(W, TEXT("X3Mist"), At(0.85f * FMath::Sqrt(FMath::Frac(0.381966f * float(F.EmitN)))), UpRot, true); ++NX3Fx[6];
		}
		if (EndAge >= 0.f && EndAge <= 0.45f && EndAge >= F.NextShat)'''),
    # 杭
    ('''		X2Draw(XK(Obj, 3), TEXT("IceSpikes"), TEXT("IceSpike_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(1.f, 1.f, 1.f, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, 0.f);''',
     '''		if (GRiDemoOld != 0) { X2Draw(XK(Obj, 3), TEXT("IceSpikes"), TEXT("IceSpike_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(1.f, 1.f, 1.f, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, 0.f); }
		// RI1 段 1b: 杭 v2 = コアの結晶の作り（六角の柱・大小の群れ・芯の光）・自チームの色寄り・終わりに片が砕けて飛ぶ。P3 = 網の向き（材が屈折した向きを網の中へ戻す）
		else { X2Draw(XK(Obj, 3), TEXT("IceSpikes2"), TEXT("IceSpike2_N"), FTransform(R0, Ct, FVector(F.Rm / 14.f)), FLinearColor(Tc0.R, Tc0.G, Tc0.B, 1.f), Age, EndAge > 0.f ? EndAge : -1.f, 1.f, FMath::DegreesToRadians(F.YawDeg)); }'''),
    # 名指しの口
    ('''TEXT("X3Shatter"), TEXT("X3JellyShard") };''', '''TEXT("X3Shatter"), TEXT("X3JellyShard"), TEXT("X3Mist") };'''),
    ('''		if (Tw >= SFxNext && GRiDemoFx >= 1 && GRiDemoFx <= 6)''', '''		if (Tw >= SFxNext && GRiDemoFx >= 1 && GRiDemoFx <= 7)'''),
    # 弾
    ('''		H.From = Mp + Fw * 170.f + FVector(0.f, 0.f, 70.f);
		AXGearCCPawn* Best = nullptr; float BestD = 60.f * 100.f;   // ロックの射程 60 m''',
     '''		H.From = Mp + Fw * 170.f + FVector(0.f, 0.f, 70.f);
		H.FloorZ = float(Floor(Mp).Z);
		AXGearCCPawn* Best = nullptr; float BestD = 60.f * 100.f;   // ロックの射程 60 m'''),
    ('''			X3PinH.LockSec = 0.65f; X3PinH.Dur = 1.8f;''', '''			X3PinH.FloorZ = float(Floor(Mp).Z);
			X3PinH.LockSec = 0.65f; X3PinH.Dur = 1.8f;'''),
    ('''		if (DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true)) { ++NX3[3]; }''',
     '''		if ((GRiDemoOld != 0) ? DrawX3Heal(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true) : DrawX3Heal2(200 + uint32(i), X3Heals[i], Tw - X3Heals[i].T0, Tw, true)) { ++NX3[3]; }'''),
    ('''		if (DrawX3Heal(2, X3PinH, Tt, Tw, false)) { ++NX3[3]; }''',
     '''		if ((GRiDemoOld != 0) ? DrawX3Heal(2, X3PinH, Tt, Tw, false) : DrawX3Heal2(2, X3PinH, Tt, Tw, false)) { ++NX3[3]; }'''),
    ('''・クラゲの欠片 %d・クラゲの当たり %d"),''', '''・クラゲの欠片 %d・クラゲの当たり %d・漂うもや %d"),'''),
    ('''NX3Fx[4], NX3Fx[5]);''', '''NX3Fx[4], NX3Fx[5], NX3Fx[6]);'''),
    ('''
void AXGearCCCombatView::TickX3(float Dt)''', HEAL2),
])
p = R + r"\tools\net\xgear_pkg_check.py"
s = io.open(p, encoding="utf-8", newline="").read()
a = '("xgear.CCRiDemoFx", "開発の版だけ", 0),'
assert s.count(a) == 1
s = s.replace(a, a + ' ("xgear.CCRiDemoOld", "開発の版だけ", 0), ("xgear.CCRiHealK", "開発の版だけ", 0),')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
