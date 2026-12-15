# -*- coding: utf-8 -*-
"""HUD4b 段 G の直し 3（見本の動画 4 本と UE を遅くして撮った枚を同じ時刻で並べ、画素で測って見つけた違い = img/G/G1〜G4_*_vs_mock.jpg）:
  ① G1 帯の線: 見本 = 線 4 px・端の丸 半径 10 px（線 3 px）・真ん中の切り欠き 幅 44 × 深さ 18 px・真ん中から 329 px（UE = 2 px・半径 5・24 × 8・338 px）
  ② G2 出撃の流れ（0 の後・見本を 30 fps で測った）: 0.00 を 0.64 秒保つ → 輪・数が 0.16 秒で溶ける・出撃の帯は 0.70 秒から**輪の中心 y 640**（UE = 画面の真ん中 540）で 0.88 秒保つ・
     暗い板と見出しは 1.17〜1.34 秒で消える（UE = 0.5 秒 → 0.3 秒・0.80〜1.05 秒）。口 xgear.CCResp4AfterK（0 の後の長さの倍率・既定 1 = 見本 / 0.6 = 短く）
  ③ G3 題字: 見本 VICTORY = 幅 665 × 字の高さ 107 px の太い斜体（UE = 340 × 60）→ 字の種類 4 = Tomorrow の太い斜体 140 px（書体から計算 661 × 103）・
     CORE CONQUEST 22 → 40 px（見本 = UE の約 1.8 倍）・題字と小さな札の板を帯と同じ暗い紺（xgear.CCH4BandDark）
  ④ G4 危険の縁: 見本 = 縁の**白い帯**（縁で 0.59・内へ 30 px で 0・1 秒の脈の山で 0.82）+ その内の暗い帯（35〜90 px で 3 割・150 px で 0）。
     UE は縁を黒く暗くして 2 px の白い線 = 逆だった → 見本の形へ。強さの下限 0.35 → 0.75（体力 30 % で見本の強さの 75 %）
  ⑤ G4 妨害の乱れ: 見本 = 塊ごとに暗い砂嵐の箱・字も絵も赤と水色に色ずれ（約 6 px）・絵が横に裂けてずれる・明るい粒（UE = 暗い欠け 2 本と小さなずれだけ）→
     横のずれ ±12 → ±22 px・部品ごとの揺れ ±6 px・色ずれ 7 px を絵・紋章・字・線の全部へ・絵（種類 2）を横 4 本に割って別々にずらす・暗い箱・明るい粒（体力の板は今までどおり弱く = 数は読める）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
# ---- ① 帯の線 ----
s = rep(s, "\tconst float Ty = Cy - 52.f * K, By = Cy + 52.f * K, Th1 = FMath::Max(1.f, 1.6f * K);",
        "\tconst float Ty = Cy - 52.f * K, By = Cy + 52.f * K, Th1 = FMath::Max(1.f, 3.6f * K);   // 🔴 直し 3: 見本の線 = 4 px")
s = rep(s, "\t\tconst float Hw = HalfLine * K * Kx, Nw = FMath::Min(Hw, 12.f * K), Nd = 8.f * K * Dir;",
        "\t\tconst float Hw = HalfLine * K * Kx, Nw = FMath::Min(Hw, 22.f * K), Nd = 18.f * K * Dir;   // 🔴 直し 3: 切り欠き = 見本の幅 44 × 深さ 18")
s = rep(s, "LLine(nullptr, Cx - Nw, Y, Cx, Y + Nd * (Nw / (12.f * K)), Lc, Th1); LLine(nullptr, Cx, Y + Nd * (Nw / (12.f * K)), Cx + Nw, Y, Lc, Th1);",
        "LLine(nullptr, Cx - Nw, Y, Cx, Y + Nd * (Nw / (22.f * K)), Lc, Th1); LLine(nullptr, Cx, Y + Nd * (Nw / (22.f * K)), Cx + Nw, Y, Lc, Th1);")
s = rep(s, "\t\t\tconst float Ak = (Kx - 0.90f) / 0.10f, Rn = 5.f * K;", "\t\t\tconst float Ak = (Kx - 0.90f) / 0.10f, Rn = 10.f * K;   // 🔴 直し 3: 端の丸 = 見本の半径 10")
s = rep(s, "\t\t\tH3Arc(Cx - Hw - Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1);\n\t\t\tH3Arc(Cx + Hw + Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1);",
        "\t\t\tH3Arc(Cx - Hw - Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1 * 0.85f);\n\t\t\tH3Arc(Cx + Hw + Rn, Y, Rn, 1.f, FLinearColor(Lc.R, Lc.G, Lc.B, Lc.A * Ak), Th1 * 0.85f);")
s = rep(s, "FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f), 338.f)) { bGBandCur = false; }", "FMath::Clamp(GXGearCCH4BandHold, 0.5f, 10.f), 330.f)) { bGBandCur = false; }")
# ---- ② 出撃の流れ ----
s = rep(s, "\t\tif (!H4BandDraw(540.f * K, GBandC.A, GBandC.B, Ca, (Now - GBandC.T0) / H4Slow(), GBandCHold, 338.f)) { bGBandC = false; }",
        "\t\tif (!H4BandDraw(640.f * K, GBandC.A, GBandC.B, Ca, (Now - GBandC.T0) / H4Slow(), GBandCHold, 330.f)) { bGBandC = false; }   // 🔴 直し 3: 輪の中心（見本 y 639）")
s = rep(s, "static float GXGearCCH4BandDark = 0.50f;\n",
        "static float GXGearCCH4BandDark = 0.50f;\n"
        "static float GXGearCCResp4AfterK = 1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCResp4AfterK(TEXT(\"xgear.CCResp4AfterK\"), GXGearCCResp4AfterK, TEXT(\"CC HUD4b 段 G 直し 3: リスポーンの秒読み v4 の 0 の後（保つ・溶ける・出撃の帯・暗い板が消える）の長さの倍率（既定 1 = 見本 = 暗い板は 1.34 秒で消える / 0.6 = 短く）\"));\n")
s = rep(s, "\t\tif (Tp >= 1.05f) { return; }\n", "\t\tif (Tp >= 1.40f * FMath::Clamp(GXGearCCResp4AfterK, 0.3f, 2.f)) { return; }\n")
s = rep(s, "\t\tif (Tp >= 1.05f) { RespT0 = -1.f; RespEndT = -1.f; return; }\n"
           "\t\tif (Tp >= 0.f)\n"
           "\t\t{\n"
           "\t\t\tRingA = 1.f - H4EaseI((Tp - 0.5f) / 0.30f);           // 0.00 で 0.5 秒止まる → 輪・数・台が溶ける（0.3 秒）\n"
           "\t\t\tRingS = 1.f - 0.10f * H4EaseO((Tp - 0.5f) / 0.30f);   // 同じ間に 0.9 倍へ縮む\n"
           "\t\t\tOut = 1.f - H4EaseI((Tp - 0.80f) / 0.25f);             // 暗い板・見出し = 0.25 秒で消える\n"
           "\t\t\tif (Tp >= 0.5f && !bGRespBand) { bGRespBand = true; H4CenterBand(TEXT(\"出撃\"), TEXT(\"・リスポーン\"), true, 1.2f); }   // 重ねて真ん中に出撃の帯\n",
        "\t\tconst float Ak2 = FMath::Clamp(GXGearCCResp4AfterK, 0.3f, 2.f);   // 🔴 直し 3: 見本の 0 の後（30 fps で測った）\n"
        "\t\tif (Tp >= 1.40f * Ak2) { RespT0 = -1.f; RespEndT = -1.f; return; }\n"
        "\t\tif (Tp >= 0.f)\n"
        "\t\t{\n"
        "\t\t\tRingA = 1.f - H4EaseI((Tp - 0.64f * Ak2) / (0.16f * Ak2));           // 0.00 で 0.64 秒止まる → 輪・数・台が 0.16 秒で溶ける\n"
        "\t\t\tRingS = 1.f - 0.10f * H4EaseO((Tp - 0.64f * Ak2) / (0.16f * Ak2));   // 同じ間に 0.9 倍へ縮む\n"
        "\t\t\tOut = 1.f - H4EaseI((Tp - 1.17f * Ak2) / (0.17f * Ak2));             // 暗い板・見出し = 1.17〜1.34 秒で消える\n"
        "\t\t\tif (Tp >= 0.70f * Ak2 && !bGRespBand) { bGRespBand = true; H4CenterBand(TEXT(\"出撃\"), TEXT(\"・リスポーン\"), true, 0.88f); }   // 0.70 秒から輪の所に出撃の帯（0.88 秒保つ）\n")
# ---- ③ 題字 ----
s = rep(s, "\tfloat GTextMinK = 1.f;", "\tint32 GFaceForce = -1;           // 🔴 HUD4b 段 G 直し 3: 字の種類を名指し（4 = 題字の太い斜体 = Tomorrow）・−1 = 字から選ぶ\n\tfloat GTextMinK = 1.f;")
s = rep(s, "\tint32 FaceOf(const FString& S) { return (GL && G4 && IsNumStr(S)) ? (GBig ? 3 : 2) : 0; }",
        "\tint32 FaceOf(const FString& S) { if (GFaceForce >= 0) { return GFaceForce; } return (GL && G4 && IsNumStr(S)) ? (GBig ? 3 : 2) : 0; }")
s = rep(s, "\t\t\tH4Part3(TEXT(\"title_plate\"), H4I_title_plate, BX(960.f) - Wd * 0.5f + Dx, BCy - 144.f * Sc, Wd, Hd, 80.f, 80.f, Kp * BA);",
        "\t\t\tconst float PrevDim = GH4Dim;\n"
        "\t\t\tGH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));   // 🔴 直し 3: 題字の板 = 帯と同じ暗い紺（見本）\n"
        "\t\t\tH4Part3(TEXT(\"title_plate\"), H4I_title_plate, BX(960.f) - Wd * 0.5f + Dx, BCy - 144.f * Sc, Wd, Hd, 80.f, 80.f, Kp * BA);\n"
        "\t\t\tGH4Dim = PrevDim;")
s = rep(s, "\t\t\tH4Text(Canvas, BX(960.f), BY(372.f), TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 84.f * K * Ts, 1);",
        "\t\t\tGFaceForce = 4;   // 🔴 直し 3: 見本 = 太い斜体 幅 665 × 高さ 107 px → Tomorrow の太い斜体 140 px（661 × 103）\n"
        "\t\t\tH4Text(Canvas, BX(960.f), BY(372.f), TEXT(\"VICTORY\"), FLinearColor(1.f, 1.f, 1.f, Kt * BA), 140.f * K * Ts, 1);\n"
        "\t\t\tGFaceForce = -1;")
s = rep(s, "TEXT(\"CORE CONQUEST\"), FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA), 22.f * K * Bs, 1);",
        "TEXT(\"CORE CONQUEST\"), FLinearColor(0.80f, 0.84f, 0.90f, Kt * BA), 40.f * K * Bs, 1);   // 🔴 直し 3: 見本 = 約 1.8 倍")
s = rep(s, "\t\tH4Part3(TEXT(\"badge_plate\"), H4I_badge_plate, X0, Y0, Wd, Hd, 160.f, 120.f, Kb);",
        "\t\tconst float PrevDimB = GH4Dim;\n"
        "\t\tGH4Dim = FMath::Max(GH4Dim, FMath::Clamp(GXGearCCH4BandDark, 0.f, 0.95f));\n"
        "\t\tH4Part3(TEXT(\"badge_plate\"), H4I_badge_plate, X0, Y0, Wd, Hd, 160.f, 120.f, Kb);\n"
        "\t\tGH4Dim = PrevDimB;")
# ---- ④ 危険の縁 ----
a0 = s.index("\t\tconst float Sk = 0.35f + 0.65f * FMath::Clamp((0.30f - HpK) / 0.25f, 0.f, 1.f);")
a1 = s.index("\t\tconst int32 Beat = FMath::FloorToInt(Now / Sl);", a0)
s = s[:a0] + (
    "\t\tconst float Sk = 0.75f + 0.25f * FMath::Clamp((0.30f - HpK) / 0.25f, 0.f, 1.f);   // 🔴 直し 3: 強さ（体力 30 % で見本の 75 %・5 % で 100 %）\n"
    "\t\tconst float Ph = FMath::Fmod(Now / Sl, 1.f), Pulse = (Ph < 0.15f) ? Ph / 0.15f : 1.f - H4EaseO((Ph - 0.15f) / 0.85f) * 0.75f;   // 1.0 秒の脈（立ち上がり 0.15 秒）\n"
    "\t\tconst float Pz = FMath::Clamp((Pulse - 0.25f) / 0.75f, 0.f, 1.f);\n"
    "\t\t// 🔴 直し 3（見本 small_v1 の 9.4 秒〜を画素で測った）: 縁の白い帯（縁で 0.59・内へ 30 px で 0・脈の山で 0.82）+ その内の暗い帯（35〜90 px で 0.3・150 px で 0）\n"
    "\t\tauto Ring4 = [&](TArray<FXGearCCHudPlate>* Arr, float O, float Wd, const FLinearColor& C)\n"
    "\t\t{\n"
    "\t\t\tauto One = [&](float X, float Y, float Ww, float Hh) { if (Ww <= 0.f || Hh <= 0.f) { return; } if (Arr) { FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(Ww, Hh); P.Style = 0; P.Tint = C; Arr->Add(P); } else { LTile(Canvas, X, Y, Ww, Hh, C); } };\n"
    "\t\t\tOne(0.f, O, W, Wd); One(0.f, H - O - Wd, W, Wd); One(O, O + Wd, Wd, H - (O + Wd) * 2.f); One(W - O - Wd, O + Wd, Wd, H - (O + Wd) * 2.f);\n"
    "\t\t};\n"
    "\t\tauto Sstep = [](float A, float B, float X) { const float T = FMath::Clamp((X - A) / (B - A), 0.f, 1.f); return T * T * (3.f - 2.f * T); };\n"
    "\t\tTArray<FXGearCCHudPlate> Dk;\n"
    "\t\tfor (int32 i = 0; i < 24; ++i)   // 内の暗い帯（HUD の板より下 = 一覧のいちばん前）\n"
    "\t\t{\n"
    "\t\t\tconst float X = 30.f + 5.f * float(i) + 2.5f, A = 0.30f * Sk * Sstep(25.f, 40.f, X) * (1.f - Sstep(90.f, 150.f, X));\n"
    "\t\t\tif (A > 0.004f) { Ring4(&Dk, (30.f + 5.f * float(i)) * K, 5.f * K, FLinearColor(0.f, 0.f, 0.01f, A)); }\n"
    "\t\t}\n"
    "\t\tHudList.Plates.Insert(Dk, 0);\n"
    "\t\t// 六角の線・縁の白い帯・稲光（上の層 = HUD の上）\n"
    "\t\tFTopLayer Te(&HudListTop);\n"
    "\t\tLTex(0.f, 0.f, W, H, TEXT(\"H4MO_danger_hex\"), FLinearColor(1.f, 1.f, 1.f, 0.45f * Sk * Pulse));\n"
    "\t\tconst float A0 = Sk * (0.59f + 0.23f * Pz);\n"
    "\t\tfor (int32 i = 0; i < 15; ++i)\n"
    "\t\t{\n"
    "\t\t\tconst float X = 2.f * float(i) + 1.f, A = A0 * FMath::Pow(FMath::Max(0.f, 1.f - X / 30.f), 1.4f);\n"
    "\t\t\tif (A > 0.004f) { Ring4(nullptr, 2.f * float(i) * K, 2.f * K, FLinearColor(0.92f, 0.95f, 1.f, A)); }\n"
    "\t\t}\n") + s[a1:]
# ---- ⑤ 妨害の乱れ ----
b0 = s.index("\tfloat Dx[6], Fa[6];\n\tfor (int32 b = 0; b < 6; ++b)\n\t{\n\t\tFRandomStream Rs(Tick * 131 + b * 977);")
b1 = s.index("\n}\n", s.index("for (int32 k = 0; k < 2; ++k)", b0)) + 3
s = s[:b0] + r'''	// 🔴 段 G 直し 3（見本 small_v1 の 5.6〜7.6 秒）: 塊ごとに 暗い砂嵐の箱・色のずれ（赤と水色の写し = 絵・紋章・字・線の全部）・横の裂け（絵を横 4 本へ割って別々にずらす）・走査線・明るい粒。体力の板は弱く（数は読める）
	float Dx[6], Fa[6];
	for (int32 b = 0; b < 6; ++b)
	{
		FRandomStream Rs(Tick * 131 + b * 977);
		const float Kb = (b == 4) ? 0.45f : 1.f;
		Dx[b] = Rs.FRandRange(-22.f, 22.f) * K * I * Kb;
		Fa[b] = 1.f - 0.35f * I * Kb * Rs.FRand();
	}
	FBox2f Bx[6];
	for (FBox2f& B : Bx) { B = FBox2f(ForceInit); }
	const float Os = 7.f * K * I;
	const FLinearColor Rc(1.f, 0.22f, 0.30f, 1.f), Cc(0.25f, 0.95f, 1.f, 1.f);
	auto Apply = [&](FXGearCCHudList& L)
	{
		TArray<FXGearCCHudPlate> Add;
		const int32 NP = L.Plates.Num();
		for (int32 i = 0; i < NP; ++i)
		{
			FXGearCCHudPlate& P = L.Plates[i];
			const int32 b = BlockOf(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f);
			if (b < 0) { continue; }
			const float Kb = (b == 4) ? 0.45f : 1.f;
			FRandomStream Re(Tick * 31 + i * 7);
			P.Pos.X += Dx[b] + Re.FRandRange(-6.f, 6.f) * K * I * Kb;
			P.Tint.A *= Fa[b];
			Bx[b] += FBox2f(P.Pos, P.Pos + P.Size);
			if ((P.Style == 2 || P.Style == 3 || P.Style == 4) && b != 4 && I > 0.25f)
			{
				FXGearCCHudPlate R = P, C = P;
				R.Pos.X -= Os; R.Tint = FLinearColor(Rc.R, Rc.G, Rc.B, P.Tint.A * 0.55f * I);
				C.Pos.X += Os; C.Tint = FLinearColor(Cc.R, Cc.G, Cc.B, P.Tint.A * 0.55f * I);
				if (P.Style == 4) { R.P0 = 1.f; C.P0 = 1.f; }
				Add.Add(R); Add.Add(C);
				if (P.Style == 2 && FMath::IsNearlyZero(P.Angle) && P.Size.Y > 10.f * K)   // 横の裂け = 元を 4 本へ割って別々にずらす（元は消す）
				{
					for (int32 s4 = 0; s4 < 4; ++s4)
					{
						FXGearCCHudPlate Sl = P;
						const float A0 = float(s4) / 4.f, A1 = float(s4 + 1) / 4.f;
						Sl.Pos.Y = P.Pos.Y + P.Size.Y * A0; Sl.Size.Y = P.Size.Y * (A1 - A0);
						Sl.Uv = FVector4f(P.Uv.X, FMath::Lerp(P.Uv.Y, P.Uv.W, A0), P.Uv.Z, FMath::Lerp(P.Uv.Y, P.Uv.W, A1));
						if (Re.FRand() < 0.6f) { Sl.Pos.X += Re.FRandRange(-14.f, 14.f) * K * I; }
						Add.Add(Sl);
					}
					P.Tint.A = 0.f;
				}
			}
		}
		L.Plates.Append(Add);
		for (FXGearCCHudPlate& P : L.Over) { const int32 b = BlockOf(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f); if (b >= 0) { P.Pos.X += Dx[b] * 0.5f; } }
		TArray<FXGearCCHudText> Tx;
		Tx.Reserve(L.Texts.Num() * 3);
		for (FXGearCCHudText& T : L.Texts)
		{
			const int32 b = BlockOf(T.Pos.X, T.Pos.Y);
			if (b < 0) { Tx.Add(T); continue; }
			T.Pos.X += Dx[b];
			T.Col.A *= FMath::Max(0.75f, Fa[b]);
			if (b != 4 && I > 0.25f)
			{
				FXGearCCHudText R = T, C = T;
				R.Pos.X -= Os * 0.8f; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, T.Col.A * 0.6f * I);
				C.Pos.X += Os * 0.8f; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, T.Col.A * 0.6f * I);
				Tx.Add(R); Tx.Add(C);
			}
			Tx.Add(T);
		}
		L.Texts = MoveTemp(Tx);
		TArray<FXGearCCHudLine> Lx;
		for (FXGearCCHudLine& Ln : L.Lines)
		{
			const int32 b = BlockOf((Ln.A.X + Ln.B.X) * 0.5f, (Ln.A.Y + Ln.B.Y) * 0.5f);
			if (b < 0) { continue; }
			Ln.A.X += Dx[b]; Ln.B.X += Dx[b]; Ln.Col.A *= Fa[b];
			if (b != 4 && I > 0.25f)
			{
				FXGearCCHudLine R = Ln, C = Ln;
				R.A.X -= Os; R.B.X -= Os; R.Col = FLinearColor(Rc.R, Rc.G, Rc.B, Ln.Col.A * 0.55f * I);
				C.A.X += Os; C.B.X += Os; C.Col = FLinearColor(Cc.R, Cc.G, Cc.B, Ln.Col.A * 0.55f * I);
				Lx.Add(R); Lx.Add(C);
			}
		}
		L.Lines.Append(Lx);
		for (FXGearCCHudPoly& Pl : L.Polys) { if (Pl.Pts.Num() == 0) { continue; } const int32 b = BlockOf(Pl.Pts[0].X, Pl.Pts[0].Y); if (b >= 0) { for (FVector2f& Q : Pl.Pts) { Q.X += Dx[b]; } Pl.Col.A *= Fa[b]; } }
	};
	Apply(HudList);
	Apply(HudListTop);
	// 暗い砂嵐の箱（塊の下）・走査線・裂けの帯・明るい粒（塊の上）。体力の板は弱め
	for (int32 b = 0; b < 6; ++b)
	{
		if (!Bx[b].bIsValid) { continue; }
		const float Kb = (b == 4) ? 0.45f : 1.f;
		const FVector2f Mn = Bx[b].Min, Mx = Bx[b].Max;
		{
			FXGearCCHudPlate Dk; Dk.Pos = Mn; Dk.Size = Mx - Mn; Dk.Style = 0; Dk.Tint = FLinearColor(0.01f, 0.015f, 0.03f, 0.40f * I * Kb);
			HudList.Plates.Insert(Dk, 0);
		}
		for (float Y = Mn.Y; Y < Mx.Y; Y += 3.f * K)
		{
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X, Y); P.Size = FVector2f(Mx.X - Mn.X, 1.f); P.Style = 0; P.Tint = FLinearColor(0.f, 0.f, 0.02f, 0.22f * I * Kb);
			HudList.Over.Add(P);
		}
		FRandomStream Rs(Tick * 7 + b * 53);
		for (int32 k = 0; k < 3; ++k)
		{
			const float Hh = Rs.FRandRange(6.f, 14.f) * K, Yy = Rs.FRandRange(Mn.Y, FMath::Max(Mn.Y, Mx.Y - Hh));
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X, Yy); P.Size = FVector2f(Mx.X - Mn.X, Hh); P.Style = 0; P.Tint = FLinearColor(0.01f, 0.02f, 0.05f, 0.50f * I * Kb);
			HudList.Over.Add(P);
		}
		for (int32 k = 0; k < 2; ++k)
		{
			const float Hh = Rs.FRandRange(1.f, 3.f) * K, Yy = Rs.FRandRange(Mn.Y, Mx.Y);
			FXGearCCHudPlate P; P.Pos = FVector2f(Mn.X + Rs.FRandRange(-20.f, 20.f) * K, Yy); P.Size = FVector2f(Mx.X - Mn.X, Hh); P.Style = 0; P.Tint = FLinearColor(0.75f, 0.95f, 1.f, 0.35f * I * Kb);
			HudList.Over.Add(P);
		}
		const int32 Ns = FMath::RoundToInt(60.f * I * Kb);
		for (int32 k = 0; k < Ns; ++k)
		{
			FXGearCCHudPlate P; P.Pos = FVector2f(Rs.FRandRange(Mn.X, Mx.X), Rs.FRandRange(Mn.Y, Mx.Y)); P.Size = FVector2f(Rs.FRandRange(1.f, 3.f) * K, FMath::Max(1.f, K)); P.Style = 0;
			P.Tint = FLinearColor(0.85f, 0.92f, 1.f, Rs.FRandRange(0.35f, 0.8f) * I * Kb);
			HudList.Over.Add(P);
		}
	}
}
''' + s[b1:]
save(L, s)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "UFont* HudFontOfSet(int32 Set, int32 Face)\n{\n\tSet = FMath::Clamp(Set, 0, 8);",
        "UFont* HudFontOfSet(int32 Set, int32 Face)\n{\n\tif (Set == 7 && Face == 4) { return HudFontOfSet(1, 2); }   // 🔴 HUD4b 段 G 直し 3: 字の種類 4 = 題字（Tomorrow の太い斜体）\n\tSet = FMath::Clamp(Set, 0, 8);")
c = rep(c, "float HudFaceDy(int32 Set, int32 Face)\n{\n\tif (GXGearCCHudFaceDy == 0) { return 0.f; }",
        "float HudFaceDy(int32 Set, int32 Face)\n{\n\tif (GXGearCCHudFaceDy == 0) { return 0.f; }\n\tif (Face == 4) { return 0.f; }   // 🔴 HUD4b 段 G 直し 3: 題字 = Tomorrow = 縦の位置の基準")
save(C, c)
W = "XGearCCHudWidget.cpp"
w = load(W)
w = rep(w, "\t\t\tif (T.Face >= 2)\n", "\t\t\tif (T.Face >= 2 && T.Face <= 3)   // 🔴 HUD4b 段 G 直し 3: 4 = 題字（字詰めのまま 1 つの字列で描く）\n")
w = rep(w, "\tif (Face < 2) { return FVector2f(float(Sz.X), float(Sz.Y)); }", "\tif (Face < 2 || Face == 4) { return FVector2f(float(Sz.X), float(Sz.Y)); }")
save(W, w)
commit()
print("OK g fix3")
