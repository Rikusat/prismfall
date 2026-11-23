# -*- coding: utf-8 -*-
"""p253 — 制圧中の結晶の色の揺れの作り直し（Ric 2026-11-23・docs/78 §5r = 前の「揺れを遅く」を上書き）:
   Ric:「制圧中のクリスタルの色の揺れは基本 3.6 秒…間に紫色も挟んで…制圧残り時間によって色の揺れを激しく…残り 5 秒で 0.57…外周の輪っかは既に制圧しているチームの色…現在の複合は禁止」
       「無制圧状態で赤が制圧 → 白と赤で揺れる。青も同様。取返しの場合は既制圧チームの色から紫に揺れる、既制圧チーム色への揺れ時間を多く残しつつ、取返しチームの色への揺れを徐々に早くする」
   決まり（一問一答で決めた 6 つ）→ 作り:
   1. 無制圧からの制圧 = 白 ↔ 制圧している側の色。
   2. 取り返し = 既制圧の色 → 紫 → 取り返す側の色。既制圧の色に居る時間を長く（波の形を尖らせる）・取り返す側への振れは残りが減るほど速く大きく。
   3. 速さ = 1 往復 3.6 秒から、残り 5 秒で 0.57 秒・0 秒で 0.33 秒（上限 = 1 秒に 3 回）。同じ曲線を 1 と 2 に使う。
      🔴 位相は C++ が毎フレーム積む（材の時刻 × 周波数だと、周波数が変わるたびに位相が跳ぶ）→ 混ぜ具合を材の表（MPC GlowMix = コア・サブ拠点 2 つ）へ 1 フレームに 1 回 書く。
   4. 結晶の外周の輪・床の線・コアの染める灯 = 今の持ち主の色だけ（複合の色は出さない・持ち主なし = 白）。
   5. 内側の光だけ色を変える（表面は中立のまま）。灯りは足さない。
   6. 残り時間 = 複製される制圧の進み（CoreProgress・SubProgress）× 規則の秒（1 機ぶん）から。クライアントは「取り返しか」を、制圧が始まった時の持ち主から覚える。
   口: xgear.CCWobbleV2 1（既定）/ 0 = 前（争奪の間だけ・一定の周期）。値 = xgear.LBParam GlowWobbleSec（3.6）・GlowWobbleFastSec（0.57）・GlowWobbleMinSec（0.33）・GlowWobbleFastAt（5）・GlowMidR/G/B。
   content 18 = BETA-B7（材に GlowMid・GlowSite・MPC GlowMix）。
   py -3 -X utf8 tools/look/cc_final/p253_wobble_v2.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")

TICK = r'''void AXGearCCBoardView::TickGlowMix()
{
	// p253（Ric 2026-11-23・docs/78 §5r）: 制圧中の色の揺れ。場所 0 = コア / 1・2 = サブ拠点。位相をここで積み、混ぜ具合（0 = 元の色・0.5 = 間の色・1 = 制圧している側の色）を材の表へ書く
	UWorld* W = GetWorld();
	if (!W) { return; }
	namespace LBC = XGearTuning::LB::CC;
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const bool bOn = GXGearCCWobbleV2 != 0 && BoardV2On(16) && GS && GS->MatchStartTime >= 0.f;
	static IConsoleVariable* CvNs[2] = { nullptr, nullptr };
	static IConsoleVariable* CvCs[2] = { nullptr, nullptr };
	if (!CvNs[0])
	{
		CvNs[0] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCCoreNeutSec")); CvCs[0] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCCoreCapSec"));
		CvNs[1] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSubNeutSec")); CvCs[1] = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.CCSubCapSec"));
	}
	const float TBase = FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleSec"), LBC::GlowWobbleSec), 0.33f, 30.f);
	const float TMin = FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleMinSec"), LBC::GlowWobbleMinSec), 0.33f, TBase);   // 🔴 下限 0.33 秒 = 1 秒に 3 回まで（光の点滅への配慮）
	const float TFast = FMath::Clamp(XGearLookLB::P(TEXT("GlowWobbleFastSec"), LBC::GlowWobbleFastSec), TMin, TBase);
	const float FastAt = FMath::Max(0.5f, XGearLookLB::P(TEXT("GlowWobbleFastAt"), LBC::GlowWobbleFastAt));
	const float Dt = W->GetDeltaSeconds();
	float Mix[3] = { 0.f, 0.f, 0.f };
	for (int32 s = 0; s < 3; ++s)
	{
		int32 Owner = -1, Cap = -1;
		float Prog = 0.f;
		if (bOn)
		{
			if (s == 0) { Owner = GS->CoreOwner; Cap = GS->CoreCapTeam; Prog = GS->CoreProgress; }
			else if (s == 1) { Owner = GS->SubOwner0; Cap = GS->SubCapTeam0; Prog = GS->SubProgress0; }
			else { Owner = GS->SubOwner1; Cap = GS->SubCapTeam1; Prog = GS->SubProgress1; }
		}
		if (Cap < 0 || Cap == Owner)
		{
			GlowPhase[s] = 0.f; GlowTbCap[s] = -1; GlowTbFrom[s] = -1; GlowWrapT[s] = 0.f;
			continue;
		}
		// 取り返しか = 制圧が始まった時の持ち主を覚える（中立化の後は持ち主が −1 になる = その後も「取り返し」と分かる）
		if (GlowTbCap[s] != Cap)
		{
			GlowTbCap[s] = Cap; GlowTbFrom[s] = Owner; GlowPhase[s] = 0.f; GlowWrapT[s] = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[CC-GLOWMIX] t=%.2f 場所 %d 始まり: %s ｜ 持ち主 %d・制圧している側 %d ｜ 手元のチーム %d ｜ 網 %d"), GS->Elapsed(), s, Owner >= 0 ? TEXT("取り返し") : TEXT("無制圧から"), Owner, Cap, XGearCCCfg::LocalTeam(W), int32(GetNetMode()));
		}
		else if (Owner >= 0) { GlowTbFrom[s] = Owner; }
		const bool bTb = GlowTbFrom[s] >= 0;
		const int32 k = (s == 0) ? 0 : 1;
		const float NS = CvNs[k] ? CvNs[k]->GetFloat() : (k == 0 ? 4.f : 3.f), CS = CvCs[k] ? CvCs[k]->GetFloat() : (k == 0 ? 6.f : 5.f);
		const float Full = FMath::Max(bTb ? NS + CS : CS, 0.5f);
		const float Rem = FMath::Clamp((1.f - Prog) * Full, 0.f, Full);   // 残りの秒（1 機で進めたときの秒）
		const float R5 = FMath::Min(FastAt, 0.55f * Full);                // 「残り 5 秒」= 短い制圧（全体が 9 秒より短い）では全体の 55% の所
		float T;
		if (Rem >= R5) { const float U = FMath::Clamp((Full - Rem) / FMath::Max(Full - R5, 0.01f), 0.f, 1.f); T = TBase * FMath::Pow(TFast / TBase, U); }
		else { const float U = 1.f - Rem / FMath::Max(R5, 0.01f); T = TFast * FMath::Pow(TMin / TFast, U); }
		T = FMath::Max(T, TMin);
		const float Prev = GlowPhase[s];
		GlowPhase[s] += Dt / T;
		GlowWrapT[s] += Dt;
		if (FMath::FloorToInt(GlowPhase[s]) != FMath::FloorToInt(Prev))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-GLOWMIX] t=%.2f 場所 %d（0 コア・1 / 2 サブ拠点）%s: 1 往復 %.2f 秒（残り %.1f / %.1f 秒・今の周期 %.2f 秒）｜ 持ち主 %d・制圧している側 %d・元の持ち主 %d"),
			       GS->Elapsed(), s, bTb ? TEXT("取り返し") : TEXT("無制圧から"), GlowWrapT[s], Rem, Full, T, Owner, Cap, GlowTbFrom[s]);
			GlowWrapT[s] = 0.f;
		}
		const float Base = 0.5f - 0.5f * FMath::Cos(6.2831853f * GlowPhase[s]);
		if (bTb)
		{
			// 取り返し: 元の色に居る時間を長く（波を尖らせる）・始めは紫まで・残りが減るほど取り返す側の色まで届く
			const float P = FMath::Clamp(1.f - Rem / Full, 0.f, 1.f);
			const float Sharp = FMath::Lerp(2.6f, 1.0f, P);
			const float Amp = FMath::Lerp(0.55f, 1.0f, FMath::SmoothStep(0.f, 0.85f, P));
			Mix[s] = Amp * FMath::Pow(Base, Sharp);
		}
		else { Mix[s] = Base; }
	}
	if (!FMath::IsNearlyEqual(Mix[0], GlowMixNow[0], 1e-4f) || !FMath::IsNearlyEqual(Mix[1], GlowMixNow[1], 1e-4f) || !FMath::IsNearlyEqual(Mix[2], GlowMixNow[2], 1e-4f))
	{
		if (!KitMpcW.IsValid()) { KitMpcW = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")); }
		if (UMaterialParameterCollection* KM = KitMpcW.Get())
		{
			UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM);
			const bool bSet = KI && KI->SetVectorParameterValue(FName(TEXT("GlowMix")), FLinearColor(Mix[0], Mix[1], Mix[2], 0.f));
			static bool bWarned = false;
			if (!bSet && !bWarned) { bWarned = true; UE_LOG(LogTemp, Error, TEXT("[CC-GLOWMIX] 🔴 材の表に GlowMix が無い = 揺れが出ない（content 18 が古い = BETA-B7 より前）")); }
		}
		GlowMixNow[0] = Mix[0]; GlowMixNow[1] = Mix[1]; GlowMixNow[2] = Mix[2];
	}
}

int32 AXGearCCBoardView::RingStateEff() const
{
	// p253（決まり 4）: 結晶の外周の輪・床の線・コアの染める灯 = 今の持ち主の色だけ。見本の「争奪」（xgear.CCMarkState 3）= 自分の側が持っていて相手が取り返している形 = 輪は自分の側の色
	const int32 M = CoreMarkEff();
	if (GXGearCCWobbleV2 == 0) { return M; }
	return (M == 3) ? 1 : M;
}

void AXGearCCBoardView::TickBoardV2()
{
	if (!bFirstTickDone || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return; }
	TickGlowMix();
'''

COREGLOW = r'''AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlow() const
{
	FCCGlow G;
	G.A = G.B = G.Mid = FLinearColor(0.936f, 0.957f, 1.f);
	if (GXGearCCWobbleV2 != 0 && GXGearCCMarkState <= 0)
	{
		// p253: 試合の状態（複製される持ち主・制圧している側）から。揺れ = 誰かが制圧を進めている間（争奪で止まっている間も、その時の速さのまま）
		const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
		if (!IsKitBoard() || !BoardV2On(16) || GetNetMode() == NM_DedicatedServer || !GSc || GSc->MatchStartTime < 0.f) { return G; }
		return SiteGlow(0, int32(GSc->CoreOwner), int32(GSc->CoreCapTeam));
	}
'''

SITEGLOW = r'''AXGearCCBoardView::FCCGlow AXGearCCBoardView::SiteGlow(int32 Site, int32 Owner, int32 Cap) const
{
	// p253（決まり 1・2・5）: 場所の内側の光の 3 色。A = 元の色・Mid = 間の色・B = 制圧している側の色
	FCCGlow G;
	const FLinearColor Neu(0.936f, 0.957f, 1.f);
	const int32 Local = XGearCCCfg::LocalTeam(GetWorld());
	G.State = (Owner < 0) ? 0 : ((Owner == Local) ? 1 : 2);
	G.A = G.B = G.Mid = (Owner >= 0) ? GlowTeam(Owner) : Neu;
	G.bANeutral = (Owner < 0);
	if (Cap >= 0 && Cap != Owner)
	{
		namespace LBC = XGearTuning::LB::CC;
		G.bWobble = true;
		G.Site = Site;
		G.B = GlowTeam(Cap);
		const int32 From = (Owner >= 0) ? Owner : GlowTbFrom[FMath::Clamp(Site, 0, 2)];
		if (From >= 0)
		{
			// 取り返し: 既制圧の色 → 紫 → 取り返す側の色
			G.A = GlowTeam(From);
			G.bANeutral = false;
			G.bMidSet = true;
			G.Mid = FLinearColor(XGearLookLB::P(TEXT("GlowMidR"), LBC::GlowMidR), XGearLookLB::P(TEXT("GlowMidG"), LBC::GlowMidG), XGearLookLB::P(TEXT("GlowMidB"), LBC::GlowMidB), 1.f);
		}
		else
		{
			// 無制圧から: 白 ↔ 制圧している側の色（間 = 2 色の真ん中）
			G.A = Neu;
			G.bANeutral = true;   // 間の色は材へ渡す時に、明るさを合わせた白と色の真ん中で作る
		}
	}
	return G;
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::SubGlow(const FVector& WorldPos) const
{'''

EDITS = [
    (os.path.join(REPO, "tools", "ue", "18_build_cc_kit.py"), [
        ('VER = "BETA-B6"', 'VER = "BETA-B7"'),
        ('("RidgeGain", (RIDGE_SIL_GAIN["RIDGE1"], RIDGE_SIL_GAIN["RIDGE2"], RIDGE_SIL_GAIN["RIDGE3"], 1.0))):',
         '("RidgeGain", (RIDGE_SIL_GAIN["RIDGE1"], RIDGE_SIL_GAIN["RIDGE2"], RIDGE_SIL_GAIN["RIDGE3"], 1.0)),\n'
         '                    # p253: 制圧中の色の揺れの混ぜ具合（x = コア・y・z = サブ拠点 2 つ・0 = 元の色・0.5 = 間の色・1 = 制圧している側の色）。C++ が毎フレーム書く\n'
         '                    ("GlowMix", (0.0, 0.0, 0.0, 0.0))):'),
        ("        mix_ = _lerp(m, live, _un(m, unreal.MaterialExpressionSaturate, gh, -2960, 2340), on_, -2660, 2460)\n"
         "        gcol = _lerp(m, ga, gb, mix_, -2500, 1900)\n",
         "        mix0_ = _lerp(m, live, _un(m, unreal.MaterialExpressionSaturate, gh, -2960, 2340), on_, -2660, 2460)\n"
         "        # p253（Ric 2026-11-23・docs/78 §5r）: 混ぜ具合 = 止めた値（GlowHold ≥ 0）> 場所の値（GlowSite 0 / 1 / 2 = MPC GlowMix の成分・C++ が位相を積む）> 時間の正弦。\n"
         "        #   色 = 3 点（GlowA → GlowMid → GlowB）: 取り返し = 既制圧の色 → 紫 → 取り返す側の色 / 無制圧から = 白 → 間 → 制圧している側の色\n"
         "        gsite = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2900, parameter_name=\"GlowSite\", default_value=-1.0)\n"
         "        gmid = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2100, parameter_name=\"GlowMid\", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))\n"
         "        mix_ = _custom(m, \"float mm = Old; if (Site > -0.5 && Gh < 0.0) { mm = (Site < 0.5) ? Mix.x : ((Site < 1.5) ? Mix.y : Mix.z); } return saturate(mm);\",\n"
         "                       unreal.CustomMaterialOutputType.CMOT_FLOAT1, \"GlowMixSel\",\n"
         "                       [(\"Old\", mix0_), (\"Site\", gsite), (\"Gh\", gh), (\"Mix\", _mpc_vec(m, mpc, \"GlowMix\", -3400, 3000))], -2660, 2700)\n"
         "        c1_ = _lerp(m, ga, gmid, _un(m, unreal.MaterialExpressionSaturate, _mul(m, mix_, _k1(m, 2.0, -2600, 2000), -2560, 2000), -2520, 2000), -2500, 1960)\n"
         "        gcol = _lerp(m, c1_, gb, _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, mix_, _k1(m, 2.0, -2600, 2080), -2560, 2080), _k1(m, -1.0, -2560, 2140), -2520, 2100), -2480, 2100), -2440, 1900)\n"),
    ]),
    (os.path.join(X, "XGearTuning.h"), [
        ("\t\t\tconstexpr float GlowWobbleSec    = 2.4f;\n",
         "\t\t\tconstexpr float GlowWobbleSec    = 3.6f;     // p253（Ric 2026-11-23・docs/78 §5r）: 基本の 1 往復の秒（制圧の始め）\n"
         "\t\t\tconstexpr float GlowWobbleSecV1  = 2.4f;     //        前の作り（xgear.CCWobbleV2 0 = 一定の周期）\n"
         "\t\t\tconstexpr float GlowWobbleFastSec = 0.57f;   //        残り GlowWobbleFastAt 秒での 1 往復\n"
         "\t\t\tconstexpr float GlowWobbleMinSec = 0.33f;    //        残り 0 秒・上限（1 秒に 3 回まで = 光の点滅への配慮。これより短くしない）\n"
         "\t\t\tconstexpr float GlowWobbleFastAt = 5.f;\n"
         "\t\t\tconstexpr float GlowMidR         = 0.62f;    //        取り返しの間の色（紫 = 青と赤の中間色）\n"
         "\t\t\tconstexpr float GlowMidG         = 0.28f;\n"
         "\t\t\tconstexpr float GlowMidB         = 1.00f;\n"),
    ]),
    (os.path.join(X, "XGearCCBoardView.h"), [
        ("\tstruct FCCGlow { FLinearColor A = FLinearColor::White, B = FLinearColor::White; int32 State = 0; bool bWobble = false; };",
         "\tstruct FCCGlow { FLinearColor A = FLinearColor::White, B = FLinearColor::White; int32 State = 0; bool bWobble = false;\n"
         "\t                 FLinearColor Mid = FLinearColor::White; int32 Site = -1; bool bANeutral = false; bool bMidSet = false; };   // p253: Mid = 間の色・Site = 混ぜ具合を読む場所（−1 = 時間の正弦）"),
        ("\tvoid TickBoardV2();\n",
         "\tvoid TickBoardV2();\n"
         "\t// p253（Ric 2026-11-23・docs/78 §5r）: 制圧中の色の揺れ = 位相を積んで混ぜ具合を材の表へ（場所 0 コア・1 / 2 サブ拠点）\n"
         "\tvoid TickGlowMix();\n"
         "\tint32 RingStateEff() const;\n"
         "\tFCCGlow SiteGlow(int32 Site, int32 Owner, int32 Cap) const;\n"
         "\tfloat GlowPhase[3] = { 0.f, 0.f, 0.f };\n"
         "\tfloat GlowMixNow[3] = { 0.f, 0.f, 0.f };\n"
         "\tfloat GlowWrapT[3] = { 0.f, 0.f, 0.f };\n"
         "\tint32 GlowTbCap[3] = { -1, -1, -1 };    // 制圧している側（変わったら覚え直す）\n"
         "\tint32 GlowTbFrom[3] = { -1, -1, -1 };   // 制圧が始まった時の持ち主（−1 = 無制圧から）\n"
         "\tTWeakObjectPtr<class UMaterialParameterCollection> KitMpcW;\n"),
    ]),
    (os.path.join(X, "XGearCCBoardView.cpp"), [
        ("static int32 GXGearCCRidgeFar = 1;\n",
         "static int32 GXGearCCWobbleV2 = 1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCWobbleV2(TEXT(\"xgear.CCWobbleV2\"), GXGearCCWobbleV2,\n"
         "\tTEXT(\"CC 制圧中の結晶の色の揺れ（Ric 2026-11-23・docs/78 §5r）: 1 = 既定 = 制圧を進めている間 揺れる（無制圧から = 白 ↔ 色 / 取り返し = 既制圧の色 → 紫 → 取り返す側の色・残りが減るほど速く）・外周の輪は持ち主の色だけ / 0 = 前（争奪の間だけ・一定の周期）\"));\n"
         "static int32 GXGearCCRidgeFar = 1;\n"),
        ("\tif (GS->bCoreContested) { return 3; }\n\tif (GS->CoreOwner < 0) { return 0; }\n",
         "\tif (GS->bCoreContested && GXGearCCWobbleV2 == 0) { return 3; }   // p253: 複合の色は出さない = 持ち主だけ\n\tif (GS->CoreOwner < 0) { return 0; }\n"),
        ("AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlow() const\n{\n\tFCCGlow G;\n\tG.A = G.B = FLinearColor(0.936f, 0.957f, 1.f);\n", COREGLOW),
        ("\telse if (M == 3) { G.bWobble = true; G.A = GlowTeam(Local); G.B = GlowTeam(1 - Local); }",
         "\telse if (M == 3)\n\t{\n\t\tG.bWobble = true; G.A = GlowTeam(Local); G.B = GlowTeam(1 - Local);\n"
         "\t\tif (GXGearCCWobbleV2 != 0)\n\t\t{\n\t\t\t// p253: 見本の「争奪」= 取り返しの形（自分の側の色 → 紫 → 相手の色・基本の周期）\n"
         "\t\t\tnamespace LBC = XGearTuning::LB::CC;\n"
         "\t\t\tG.State = 1; G.bMidSet = true;\n"
         "\t\t\tG.Mid = FLinearColor(XGearLookLB::P(TEXT(\"GlowMidR\"), LBC::GlowMidR), XGearLookLB::P(TEXT(\"GlowMidG\"), LBC::GlowMidG), XGearLookLB::P(TEXT(\"GlowMidB\"), LBC::GlowMidB), 1.f);\n"
         "\t\t}\n\t}"),
        ("AXGearCCBoardView::FCCGlow AXGearCCBoardView::SubGlow(const FVector& WorldPos) const\n{", SITEGLOW),
        ("\tif (OwnT >= 0) { G.State = (OwnT == Local) ? 1 : 2; G.A = G.B = GlowTeam(OwnT); }\n",
         "\tif (GXGearCCWobbleV2 != 0) { return SiteGlow(Idx + 1, OwnT, (GXGearCCSubWobble != 0) ? CapT : -1); }   // p253\n"
         "\tif (OwnT >= 0) { G.State = (OwnT == Local) ? 1 : 2; G.A = G.B = GlowTeam(OwnT); }\n"),
        ("\tif (G.State == 0 && G.bWobble && KCo > 1e-3f) { const float Kk = KCn / KCo; A.R *= Kk; A.G *= Kk; A.B *= Kk; }   // 中立 ↔ 相手の色の揺れ = 白の側は中立の明るさ\n",
         "\tif (((GXGearCCWobbleV2 != 0) ? G.bANeutral : (G.State == 0)) && G.bWobble && KCo > 1e-3f) { const float Kk = KCn / KCo; A.R *= Kk; A.G *= Kk; A.B *= Kk; }   // 中立 ↔ 色の揺れ = 白の側は中立の明るさ（p253: 取り返しの中立化の後は、元の色のまま）\n"
         "\t{\n"
         "\t\t// p253: 間の色と、混ぜ具合を読む場所。前の作り（xgear.CCWobbleV2 0）・揺れない時 = 間の色は 2 色の真ん中 = 前と同じ式\n"
         "\t\tconst bool bMid3 = GXGearCCWobbleV2 != 0 && G.bWobble && G.bMidSet;\n"
         "\t\tconst FLinearColor Md = bMid3 ? G.Mid : FLinearColor((A.R + G.B.R) * 0.5f, (A.G + G.B.G) * 0.5f, (A.B + G.B.B) * 0.5f, 1.f);\n"
         "\t\tMID->SetVectorParameterValue(TEXT(\"GlowMid\"), Md);\n"
         "\t\tMID->SetScalarParameterValue(TEXT(\"GlowSite\"), (GXGearCCWobbleV2 != 0 && G.bWobble) ? float(G.Site) : -1.f);\n"
         "\t}\n"),
        ("\tMID->SetScalarParameterValue(TEXT(\"GlowWobbleF\"), 1.f / FMath::Clamp(XGearLookLB::P(TEXT(\"GlowWobbleSec\"), LBC::GlowWobbleSec), 0.2f, 30.f));",
         "\tMID->SetScalarParameterValue(TEXT(\"GlowWobbleF\"), 1.f / FMath::Clamp((GXGearCCWobbleV2 != 0) ? XGearLookLB::P(TEXT(\"GlowWobbleSec\"), LBC::GlowWobbleSec) : LBC::GlowWobbleSecV1, 0.2f, 30.f));"),
        ("void AXGearCCBoardView::TickBoardV2()\n{\n\tif (!bFirstTickDone || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return; }\n", TICK),
        ("\t\tLive = FString::Printf(TEXT(\"%d|%d|%d|%d|%d|%d|%d|L%d\"), GS->MatchStartTime >= 0.f ? 1 : 0, int32(GS->CoreOwner), GS->bCoreContested ? 1 : 0, int32(GS->SubOwner0), int32(GS->SubOwner1),",
         "\t\tLive = FString::Printf(TEXT(\"%d|%d|%d|%d|%d|%d|%d|L%d|C%d|T%d%d%d\"), GS->MatchStartTime >= 0.f ? 1 : 0, int32(GS->CoreOwner), GS->bCoreContested ? 1 : 0, int32(GS->SubOwner0), int32(GS->SubOwner1),"),
        ("\t\t\tXGearCCCfg::LocalTeam(W));\n\t}\n\tconst FString Key = FString::Printf(TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d\"),",
         "\t\t\tXGearCCCfg::LocalTeam(W), (GS->CoreCapTeam != GS->CoreOwner) ? int32(GS->CoreCapTeam) : -1, GlowTbFrom[0] + 1, GlowTbFrom[1] + 1, GlowTbFrom[2] + 1);   // p253: コアの制圧している側・取り返しの覚え\n\t}\n\tconst FString Key = FString::Printf(TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d|W%d\"),"),
        ("LBGenNow, BlueCandIdx(), GXGearCCRidgeFar);", "LBGenNow, BlueCandIdx(), GXGearCCRidgeFar, GXGearCCWobbleV2);"),
        ("\t\tconst int32 M = CoreMarkEff();\n\t\tfor (TActorIterator<APointLight> It(W); It; ++It)\n", "\t\tconst int32 M = RingStateEff();   // p253: 持ち主の色だけ\n\t\tfor (TActorIterator<APointLight> It(W); It; ++It)\n"),
        ("\tconst int32 MarkEff = CoreMarkEff();   // 🔴 p227:", "\tconst int32 MarkEff = RingStateEff();   // p253: 輪・床の線 = 持ち主の色だけ ｜ 🔴 p227:"),
        ("LC->SetLightColor(StateCol[FMath::Clamp(CoreMarkEff(), 0, 3)], /*bSRGB=*/true); }   // 🔴 p227: 確認部屋の cvar か、試合の状態", "LC->SetLightColor(StateCol[FMath::Clamp(RingStateEff(), 0, 3)], /*bSRGB=*/true); }   // 🔴 p227: 確認部屋の cvar か、試合の状態（p253: 持ち主の色だけ）"),
    ]),
]

loaded = []
for path, pairs in EDITS:
    raw = open(path, "rb").read()
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, _b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:100]))
    loaded.append((path, b"\r\n" in raw, s, pairs))
for path, crlf, s, pairs in loaded:
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor(2) %d in %s: %s" % (s.count(a), os.path.basename(path), a[:100]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p253 ok")
