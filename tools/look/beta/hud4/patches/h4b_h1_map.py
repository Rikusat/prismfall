# -*- coding: utf-8 -*-
"""HUD4b 段 H1・H2（Ric 2026-12-15・docs/94 §2.20・見本 hud4_minimap_scale_compare / new_ingame / fullmap_M）
  H1 ミニマップ: 縮尺 = 今の約 2 倍（xgear.CCH4MapZoom）・自機の向きが上（地図が回る）・自機を半径の 3 割下・
     範囲の外のコア / サブ拠点 / 味方 = 丸の縁に留める（外向きの三角・コアとサブ拠点は距離 m・味方は小さく距離なし）・縁の印は角度で離す・印の大きさは縮尺に関係なく一定・
     地図の絵 = 道・壁・段差の線だけ（作戦会議の真上の絵から = H4MP_map_halo_b）を材 M_CC_UI_MapRot（種類 11）で回して丸く切る。
     🔴 レリックはまだ試合に無い（docs/100）= 縁に留める物から外す（入った時に同じ形で足す）。
  H2 全体の地図（M を押している間）: 真ん中に大きく・北が上（自チームの出撃が下 = チーム B は 180° 回す）・回らない・後ろはぼかして暗く・上の得点と左下の体力の板は残す・
     場所の名前・味方・見えている敵・自分の向きの扇。移動はできる・照準と射撃は止まる（R のストアと同じ・口 xgear.CCH4MapStop）。M は今どこにも使っていない。
  口: xgear.CCH4MapV（1 = 既定 / 0 = 前の地図）・xgear.CCH4MapZoom（既定 2）・xgear.CCH4MapFull（1 = M で全体の地図）・xgear.CCH4MapStop（1 = 全体の地図の間は照準と射撃を止める）・
      xgear.CCH4MapMock（1 = M を押した事にする = 撮る）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static int32 GXGearCCH4Victory = 1;\n",
        "static int32 GXGearCCH4MapV = 1, GXGearCCH4MapFull = 1, GXGearCCH4MapStop = 1, GXGearCCH4MapMock = 0;\n"
        "static float GXGearCCH4MapZoom = 2.f;\n"
        "static uint64 GXGearCCMapOpenFrame = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4MapV(TEXT(\"xgear.CCH4MapV\"), GXGearCCH4MapV, TEXT(\"CC HUD4b 段 H1（Ric 2026-12-15）: ミニマップ = 寄せる・自機の向きが上・自機を 3 割下・範囲の外を縁に留める。1 = 既定 / 0 = 前（全体が入る・北が上）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4MapZoom(TEXT(\"xgear.CCH4MapZoom\"), GXGearCCH4MapZoom, TEXT(\"CC HUD4b 段 H1: ミニマップの縮尺の倍率（前の全体が入る縮尺に対して・既定 2）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4MapFull(TEXT(\"xgear.CCH4MapFull\"), GXGearCCH4MapFull, TEXT(\"CC HUD4b 段 H2: M を押している間 = 全体の地図（1 = 既定 / 0 = 出さない）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4MapStop(TEXT(\"xgear.CCH4MapStop\"), GXGearCCH4MapStop, TEXT(\"CC HUD4b 段 H2: 全体の地図の間は照準と射撃を止める（1 = 既定 = R のストアと同じ / 0 = 止めない）\"));\n"
        "static FAutoConsoleVariableRef CVarXGearCCH4MapMock(TEXT(\"xgear.CCH4MapMock\"), GXGearCCH4MapMock, TEXT(\"CC HUD4b 段 H2: 1 = M を押した事にする（全体の地図を撮る・確認部屋）\"));\n"
        "static int32 GXGearCCH4Victory = 1;\n")
c = rep(c, "int32 H4Victory() { return GXGearCCH4Victory; }\n",
        "int32 H4Victory() { return GXGearCCH4Victory; }\n"
        "int32 H4MapV() { return GXGearCCH4MapV; }\n"
        "float H4MapZoom() { return FMath::Clamp(GXGearCCH4MapZoom, 0.5f, 6.f); }\n"
        "int32 H4MapFull() { return GXGearCCH4MapFull; }\n"
        "int32 H4MapMock() { return GXGearCCH4MapMock; }\n"
        "bool MapOpen() { return GXGearCCMapOpenFrame != 0 && GFrameCounter - GXGearCCMapOpenFrame <= 2; }\n"
        "void SetMapOpen(bool bOpen) { GXGearCCMapOpenFrame = bOpen ? FMath::Max<uint64>(GFrameCounter, 1) : 0; }\n"
        "bool MapStopsAim() { return GXGearCCH4MapStop != 0 && MapOpen(); }\n")
save(C, c)
Hh = "XGearCCCfg.h"
h = load(Hh)
h = rep(h, "\tint32 H4Victory();                  // 🔴 HUD4b 段 G3: xgear.CCH4Victory（勝利の演出）\n",
        "\tint32 H4Victory();                  // 🔴 HUD4b 段 G3: xgear.CCH4Victory（勝利の演出）\n"
        "\tint32 H4MapV(); float H4MapZoom(); int32 H4MapFull(); int32 H4MapMock();   // 🔴 HUD4b 段 H: ミニマップ v2・全体の地図\n"
        "\tbool MapOpen(); void SetMapOpen(bool bOpen);   // 🔴 HUD4b 段 H2: 全体の地図が開いている（HUD が毎フレーム置く・2 フレーム置かれなければ切れる）\n"
        "\tbool MapStopsAim();                 // 🔴 HUD4b 段 H2: 全体の地図の間は照準と射撃を止める（xgear.CCH4MapStop）\n")
save(Hh, h)

# ---- ウィジェット: 種類 11 = 地図（材 M_CC_UI_MapRot）----
WH = "XGearCCHudWidget.h"
w = load(WH)
w = rep(w, "\tmutable int32 RadPool = 0;\n",
        "\tmutable int32 RadPool = 0;\n"
        "\tUPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> MapMat;   // 🔴 HUD4b 段 H: 地図（種類 11 = 回す・寄せる・丸く切る）\n"
        "\tUPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> MapMids;\n"
        "\tmutable TArray<FSlateBrush> MapBrushes;\n"
        "\tmutable TArray<FXGearCCHudPlate> MapLast;\n"
        "\tmutable int32 MapPool = 0;\n")
save(WH, w)
WC = "XGearCCHudWidget.cpp"
x = load(WC)
x = rep(x, "\t\t// ---- 🔴 HUD4 段 B: 輪の満ち（10）",
        "\t\t// ---- 🔴 HUD4b 段 H: 地図（11）= 絵（Tex）を自機を中心に回して寄せ、丸く切る。V2 = (自機の絵の U, V, 回す角, 寄せ)・P0 = 丸の半径・P1 = 自機を下へ・Tint = 色 ----\n"
        "\t\tif (P.Style == 11)\n"
        "\t\t{\n"
        "\t\t\tUTexture2D* T = PartTex(P.Tex);\n"
        "\t\t\tif (!T || !MapMat) { continue; }\n"
        "\t\t\tconst int32 k = Pool(MapMat, MapMids, MapBrushes, MapLast, MapPool++);\n"
        "\t\t\tUMaterialInstanceDynamic* M = MapMids[k];\n"
        "\t\t\tif (M && !MapLast[k].SameLook(P))\n"
        "\t\t\t{\n"
        "\t\t\t\tMapLast[k] = P;\n"
        "\t\t\t\tM->SetTextureParameterValue(TEXT(\"Tex\"), T);\n"
        "\t\t\t\tM->SetScalarParameterValue(TEXT(\"Rad\"), P.P0);\n"
        "\t\t\t\tM->SetScalarParameterValue(TEXT(\"Off\"), P.P1);\n"
        "\t\t\t\tM->SetScalarParameterValue(TEXT(\"Ang\"), P.V2.Z);\n"
        "\t\t\t\tM->SetScalarParameterValue(TEXT(\"Zoom\"), P.V2.W);\n"
        "\t\t\t\tM->SetVectorParameterValue(TEXT(\"Ctr\"), FLinearColor(P.V2.X, P.V2.Y, 0.f, 0.f));\n"
        "\t\t\t\tM->SetVectorParameterValue(TEXT(\"Col\"), P.Tint);\n"
        "\t\t\t}\n"
        "\t\t\t++LastPartDraws;\n"
        "\t\t\tFSlateDrawElement::MakeBox(Out, L, Pg, &MapBrushes[k], ESlateDrawEffect::None, FLinearColor::White);\n"
        "\t\t\tcontinue;\n"
        "\t\t}\n"
        "\t\t// ---- 🔴 HUD4 段 B: 輪の満ち（10）")
x = rep(x, "\t\tRadialMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_Radial.M_CC_UI_Radial\"), nullptr, LOAD_NoWarn | LOAD_Quiet);",
        "\t\tMapMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_MapRot.M_CC_UI_MapRot\"), nullptr, LOAD_NoWarn | LOAD_Quiet);   // 🔴 HUD4b 段 H\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-H4MAP] 地図の材 M_CC_UI_MapRot: %s\"), MapMat ? TEXT(\"在る\") : TEXT(\"🔴 無い（ミニマップは前の地図）\"));\n"
        "\t\tRadialMat = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/UI/CC/M_CC_UI_Radial.M_CC_UI_Radial\"), nullptr, LOAD_NoWarn | LOAD_Quiet);")
x = rep(x, "\tRadPool = 0;   // 🔴 HUD4 段 B\n", "\tRadPool = 0;   // 🔴 HUD4 段 B\n\tMapPool = 0;   // 🔴 HUD4b 段 H\n")
x = rep(x, "bool UXGearCCHudWidget::BlurOn() {", "bool UXGearCCHudWidget::MapReady() { return MapMat != nullptr; }   // 🔴 HUD4b 段 H\nbool UXGearCCHudWidget::BlurOn() {")
save(WC, x)
w = load(WH)
w = rep(w, "\tstatic bool BlurOn();", "\tbool MapReady();   // 🔴 HUD4b 段 H: 地図の材が在る\n\tstatic bool BlurOn();")
save(WH, w)

# ---- HUD ----
H = "XGearCCHUD.h"
hh = load(H)
hh = rep(hh, "\tvoid DrawH4Small(class AXGearCCPawn* Me, const class AXGearCCGameState* G);",
         "\tint32 DrawH4MapV2(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 段 H1: ミニマップ v2（戻り = 見えている敵の数）\n"
         "\tvoid DrawH4FullMap(class AXGearCCPawn* Me, const class AXGearCCGameState* G);  // 🔴 段 H2: 全体の地図（M を押している間）\n"
         "\tvoid DrawH4Small(class AXGearCCPawn* Me, const class AXGearCCGameState* G);")
save(H, hh)

L = "XGearCCHUDLook.cpp"
s = load(L)
# ミニマップ v2 の入口
s = rep(s, "\tif (GH4Live)\n\t{\n\t\t// 🔴 HUD4: 地図の枠 = minimap_frame（八角・線の箱 8〜422 × 13〜422 = 中心 215, 217.5）を八角の箱に合わせる + すりガラス\n",
        "\tif (GH4Live && XGearCCCfg::H4MapV() != 0 && HudW && HudW->MapReady() && HasPart(TEXT(\"H4MP_map_halo_b\"))) { return DrawH4MapV2(Me, G); }   // 🔴 HUD4b 段 H1\n"
        "\tif (GH4Live)\n\t{\n\t\t// 🔴 HUD4: 地図の枠 = minimap_frame（八角・線の箱 8〜422 × 13〜422 = 中心 215, 217.5）を八角の箱に合わせる + すりガラス\n")
s = rep(s, "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); DrawH4Band(Me, G); DrawH4Small(Me, G); }",
        "\tif (XGearCCCfg::Hud4Live()) { DrawH4Top(Me, G); DrawH4Band(Me, G); DrawH4Small(Me, G); DrawH4FullMap(Me, G); }")
# 全体の地図の間 = 上の得点と左下の体力の板の部品を、地図の上の層（3 段目）へ移す（ほかは地図の後ろ = ぼかして暗く）
s = rep(s, "void AXGearCCHUD::H4JamPost()\n{\n",
        "namespace { bool GH4FullMapOn = false; }\n"
        "void AXGearCCHUD::H4JamPost()\n{\n"
        "\tif (GH4FullMapOn && Canvas)\n"
        "\t{\n"
        "\t\tGH4FullMapOn = false;\n"
        "\t\tconst float Hc = Canvas->ClipY, Wc = Canvas->ClipX, Kc = Hc / 1080.f;\n"
        "\t\tauto Keep = [&](float X, float Y) { return (Y < 200.f * Kc && FMath::Abs(X - Wc * 0.5f) < 470.f * Kc) || (X < 570.f * Kc && Y > 820.f * Kc); };   // 上の得点・左下の体力の板（1080p の枚で測った = 板 x 30〜550・y 855〜1025 / Q の絵の中心 x 635 は入れない）\n"
        "\t\tfor (int32 i = HudList.Plates.Num() - 1; i >= 0; --i) { const FXGearCCHudPlate& P = HudList.Plates[i]; if (P.Style != 8 && Keep(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f)) { HudListStore.Plates.Insert(P, 0); HudList.Plates.RemoveAt(i); } }\n"
        "\t\tfor (int32 i = HudList.Texts.Num() - 1; i >= 0; --i) { if (Keep(HudList.Texts[i].Pos.X, HudList.Texts[i].Pos.Y)) { HudListStore.Texts.Insert(HudList.Texts[i], 0); HudList.Texts.RemoveAt(i); } }\n"
        "\t\tfor (int32 i = HudList.Lines.Num() - 1; i >= 0; --i) { const FXGearCCHudLine& Ln = HudList.Lines[i]; if (Keep((Ln.A.X + Ln.B.X) * 0.5f, (Ln.A.Y + Ln.B.Y) * 0.5f)) { HudListStore.Lines.Insert(Ln, 0); HudList.Lines.RemoveAt(i); } }\n"
        "\t\tfor (int32 i = HudList.Over.Num() - 1; i >= 0; --i) { const FXGearCCHudPlate& P = HudList.Over[i]; if (Keep(P.Pos.X + P.Size.X * 0.5f, P.Pos.Y + P.Size.Y * 0.5f)) { HudListStore.Over.Insert(P, 0); HudList.Over.RemoveAt(i); } }\n"
        "\t}\n")
s = s.rstrip("\n") + "\n" + r'''
// ════ 🔴 HUD4b 段 H（Ric 2026-12-15・docs/94 §2.20）: ミニマップ v2・全体の地図 ════
namespace
{
	float GMapLogT = -99.f;
	int32 GMapPinN = 0, GFullMapFrames = 0;
	const FString& H4MapTex() { static const FString S(TEXT("H4MP_map_halo_b")); return S; }   // 絵 = ±250 m・北が上（scripts/h4_map_assets.py）
	constexpr float H4MapHalfM = 250.f;
	void H4Tri(float X, float Y, const FVector2f& Dir, float S, const FLinearColor& C)   // 外向きの三角（先 = Dir の向き）
	{
		const FVector2f N(-Dir.Y, Dir.X), Tip = FVector2f(X, Y) + Dir * S, A = FVector2f(X, Y) + N * S * 0.6f, B = FVector2f(X, Y) - N * S * 0.6f;
		LLine(nullptr, Tip.X, Tip.Y, A.X, A.Y, C, 1.6f); LLine(nullptr, A.X, A.Y, B.X, B.Y, C, 1.6f); LLine(nullptr, B.X, B.Y, Tip.X, Tip.Y, C, 1.6f);
	}
}

int32 AXGearCCHUD::DrawH4MapV2(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	int32 NSpot = 0;
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B || !GL) { return 0; }
	using namespace XGearCCHudPartsGen;
	const float H = Canvas->ClipY, W = Canvas->ClipX, Kh = H / 1080.f, Sb = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	// 八角の枠（前と同じ所・すりガラス）
	const float Ow5 = W * 0.169f, Oh5 = Ow5, Ox5 = W * 0.997f - Ow5, Oy5 = H * 0.985f - Oh5;
	const float Sm = FMath::Min(Ow5 / 414.f, Oh5 / 409.f);
	H4Part(TEXT("minimap_frame"), H4I_minimap_frame, Ox5 + Ow5 * 0.5f - 215.f * Sm, Oy5 + Oh5 * 0.5f - 217.5f * Sm, Sm);
	FInPlate IpMap;
	const float Cx = Ox5 + Ow5 * 0.5f, Cy = Oy5 + Oh5 * 0.5f, D = Ow5 * 0.80f, Rp = D * 0.5f, OwnY = Cy + 0.3f * Rp;
	// 縮尺 = 前の地図（盤面の全体が八角に入る = 1 画素の m）の xgear.CCH4MapZoom 倍に寄せる
	const bool bWalk = B->WalkMin.X < B->WalkMax.X && B->WalkMin.Y < B->WalkMax.Y;
	const FVector2D Sz = bWalk ? (B->WalkMax - B->WalkMin) : (B->BoundsMax - B->BoundsMin);
	const float Ar = float(Sz.Y / FMath::Max(1.0, Sz.X)), MwOld = FMath::Min(Ow5 * 0.78f, Oh5 * 0.78f / FMath::Max(0.1f, Ar));
	const float Mpp = (float(Sz.X) / FMath::Max(1.f, MwOld)) / XGearCCCfg::H4MapZoom();
	const FVector2D Me2 = Me->MapXY();
	const float Th = UE_HALF_PI - FMath::DegreesToRadians(Me->MapYawDeg()), Cs = FMath::Cos(Th), Sn = FMath::Sin(Th);
	// ① 地図の絵（回して寄せて丸く切る）
	FXGearCCHudPlate Pm; Pm.Pos = FVector2f(Cx - Rp, Cy - Rp); Pm.Size = FVector2f(D, D); Pm.Style = 11; Pm.Tex = FName(*H4MapTex());
	Pm.P0 = 0.5f; Pm.P1 = 0.15f;
	Pm.V2 = FVector4f(float((Me2.X + H4MapHalfM) / (H4MapHalfM * 2.f)), float(1.0 - (Me2.Y + H4MapHalfM) / (H4MapHalfM * 2.f)), Th, D * Mpp / (H4MapHalfM * 2.f));
	Pm.Tint = FLinearColor(0.82f, 0.88f, 0.98f, 0.60f);
	GL->Plates.Add(Pm);
	H3Arc(Cx, Cy, Rp, 1.f, FLinearColor(0.85f, 0.92f, 1.f, 0.55f), FMath::Max(1.f, 1.4f * Kh));   // 丸の縁
	// 世界 → 画面（自機を中心に回す）・範囲の外 = 縁に留める
	auto ToScr = [&](const FVector2D& Pw) { const float dx = float(Pw.X - Me2.X) / Mpp, dy = -float(Pw.Y - Me2.Y) / Mpp; return FVector2f(Cx + (Cs * dx + Sn * dy), OwnY + (-Sn * dx + Cs * dy)); };
	const float Sk = H * 0.030f, Rpin = Rp - Sk * 0.55f;
	struct FRim { FVector2f P; FVector2f Dir; float Ang; int32 Kind; FLinearColor C; float Dist; int32 Num; };
	TArray<FRim> Rims;
	auto Place = [&](const FVector2D& Pw, int32 Kind, const FLinearColor& C, int32 Num) -> bool   // 戻り = 範囲の内（その場に描く）
	{
		const FVector2f S = ToScr(Pw), Cc(Cx, Cy), O(Cx, OwnY);
		if ((S - Cc).Size() <= Rpin) { return true; }
		FVector2f U = S - O; const float L = U.Size(); U = (L > 1e-3f) ? U / L : FVector2f(0.f, -1.f);
		const FVector2f Wv = O - Cc; const float Bq = FVector2f::DotProduct(U, Wv), Cq = Wv.SizeSquared() - Rpin * Rpin;
		const float T = -Bq + FMath::Sqrt(FMath::Max(0.f, Bq * Bq - Cq));
		FRim R; R.P = O + U * T; R.Dir = (R.P - Cc).GetSafeNormal(); R.Ang = FMath::Atan2(R.Dir.Y, R.Dir.X); R.Kind = Kind; R.C = C; R.Num = Num;
		R.Dist = float(FVector2D::Distance(Pw, Me2));
		Rims.Add(R);
		return false;
	};
	// ② コア・サブ拠点（色 = 持ち主）
	const FLinearColor CoreC = G->bCoreContested ? Amber : (G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f));
	if (Place(FVector2D::ZeroVector, 0, CoreC, 0) && HasPart(TEXT("U62"))) { const FVector2f Q = ToScr(FVector2D::ZeroVector); LIcon(Q.X, Q.Y, Sk * 1.15f, TEXT("U62"), CoreC, 0.85f, 1.15f, 0.f, false); }
	int32 Ks = 0;
	for (const FXGearCCSite& St : B->Sites)
	{
		if (St.Kind != TEXT("sub")) { continue; }
		const int8 O = Ks == 0 ? G->SubOwner0 : G->SubOwner1;
		const FLinearColor C = O >= 0 ? XGearCCCfg::TeamColor(O, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f);
		if (Place(St.P, 1, C, Ks + 1))
		{
			const FVector2f Q = ToScr(St.P);
			if (HasPart(TEXT("U63"))) { LIcon(Q.X, Q.Y, Sk, TEXT("U63"), C, 0.85f, 1.1f, 0.f, false); }
			LText(Canvas, XGearCCCfg::HudFont(), Q.X + H * 0.021f, Q.Y - H * 0.024f, FString::Printf(TEXT("%d"), Ks + 1), Lift(C, 0.3f), Sb * 0.8f, 1);
		}
		++Ks;
	}
	// ③ 味方（範囲の外 = 縁に小さく・距離なし）・見えている敵（範囲の内だけ）
	const FLinearColor Ally = XGearCCCfg::TeamColor(Mine, Mine);
	auto DiaAt = [&](const FVector2f& Q, float R, const FLinearColor& C) { LLine(nullptr, Q.X, Q.Y - R, Q.X + R, Q.Y, C, 2.f); LLine(nullptr, Q.X + R, Q.Y, Q.X, Q.Y + R, C, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y, C, 2.f); LLine(nullptr, Q.X - R, Q.Y, Q.X, Q.Y - R, C, 2.f); };
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Team != Mine || It->bDead || It->MaxHP <= 0.f || *It == Me) { continue; }
		if (Place(It->MapXY(), 2, Ally, 0)) { DiaAt(ToScr(It->MapXY()), 3.2f * Sb, Ally); }
	}
	if (const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine))
	{
		const FLinearColor Foe = XGearCCCfg::TeamColor(1 - Mine, Mine);
		for (const TObjectPtr<AXGearCCPawn>& E : MyTs->Spotted)
		{
			if (!E) { continue; }
			const FVector2f Q = ToScr(E->MapXY());
			if ((Q - FVector2f(Cx, Cy)).Size() > Rpin) { continue; }
			const float R = 3.4f * Sb;
			LLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f);
			++NSpot;
		}
	}
	// ④ 縁の印 = 角度で離す（近い物は最小 14° あける）→ 印 + 外向きの三角 + 距離（コア・サブ拠点）
	Rims.Sort([](const FRim& A, const FRim& Bb) { return A.Ang < Bb.Ang; });
	const float MinGap = FMath::DegreesToRadians(14.f);
	for (int32 i = 1; i < Rims.Num(); ++i) { if (Rims[i].Ang - Rims[i - 1].Ang < MinGap) { Rims[i].Ang = Rims[i - 1].Ang + MinGap; } }
	for (FRim& R : Rims)
	{
		R.Dir = FVector2f(FMath::Cos(R.Ang), FMath::Sin(R.Ang));
		R.P = FVector2f(Cx, Cy) + R.Dir * Rpin;
		const bool bSmall = R.Kind == 2;
		const float Si = bSmall ? Sk * 0.55f : Sk * 0.85f;
		if (R.Kind == 0 && HasPart(TEXT("U62"))) { LIcon(R.P.X, R.P.Y, Si * 1.1f, TEXT("U62"), R.C, 0.85f, 1.15f, 0.f, false); }
		else if (R.Kind == 1 && HasPart(TEXT("U63"))) { LIcon(R.P.X, R.P.Y, Si, TEXT("U63"), R.C, 0.85f, 1.1f, 0.f, false); }
		else { DiaAt(R.P, Si * 0.32f, R.C); }
		H4Tri(R.P.X + R.Dir.X * (Si * 0.62f + 3.f * Kh), R.P.Y + R.Dir.Y * (Si * 0.62f + 3.f * Kh), R.Dir, (bSmall ? 4.f : 6.f) * Kh, FLinearColor(0.95f, 0.97f, 1.f, 0.95f));
		if (!bSmall)
		{
			const FVector2f Tp = R.P - R.Dir * (Si * 0.95f + 10.f * Kh);
			H4Text(Canvas, Tp.X, Tp.Y, FString::Printf(TEXT("%dm"), FMath::RoundToInt(R.Dist)), FLinearColor(0.92f, 0.95f, 1.f, 0.95f), 18.f * Kh, 1);
		}
		++GMapPinN;
	}
	// ⑤ 自機 = 上向きの矢（地図が回る）
	if (HasPart(TEXT("U64"))) { LIcon(Cx, OwnY, Sk * 0.85f, TEXT("U64"), FLinearColor::White, 0.f, 1.3f, 0.f, true); }
	const float Now = GetWorld()->GetRealTimeSeconds();
	if (Now - GMapLogT >= 10.f)
	{
		GMapLogT = Now;
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4MAP] ミニマップ v2: 1 画素 %.2f m（前の %.2f m の %.1f 倍に寄せた）・丸の半径 %.0f 画素 = %.0f m・自機の向き %.0f°・縁に留めた印 %d（この 10 秒）・全体の地図のフレーム %d"),
		       Mpp, Mpp * XGearCCCfg::H4MapZoom(), XGearCCCfg::H4MapZoom(), Rp, Rp * Mpp, Me->MapYawDeg(), GMapPinN, GFullMapFrames);
		GMapPinN = 0; GFullMapFrames = 0;
	}
	return NSpot;
}

void AXGearCCHUD::DrawH4FullMap(AXGearCCPawn* Me, const AXGearCCGameState* G)
{
	// 出す時 = 試合中（出撃の秒読み = 作戦会議・決着の後は出さない）・倒されていない（リスポーン待ちの画面と重ねない）・R のストアが閉じている・画面の段でない
	const bool bWant = XGearCCCfg::H4MapFull() != 0 && !XGearCCCfg::StoreOpen() && !XGearCCFlow::IsMenu() && GL && Me && G && HudW && HudW->MapReady()
	                   && G->Phase == EXGearCCPhase::Playing && !Me->bDead && !GH4VicOn
	                   && (XGearCCCfg::H4MapMock() != 0 || (PlayerOwner && PlayerOwner->IsInputKeyDown(EKeys::M)));
	XGearCCCfg::SetMapOpen(bWant);
	if (!bWant) { return; }
	++GFullMapFrames;
	GH4FullMapOn = true;   // フレームの終わりに上の得点と体力の板を地図の上へ移す
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B) { return; }
	FTopLayer Tl(&HudListTop);
	const float H = Canvas->ClipY, W = Canvas->ClipX, K = H / 1080.f, Cx = W * 0.5f, Cy = H * 0.565f, Dm = 720.f * K;
	const int32 Mine = Me->Team;
	// 自チームの出撃が下 = 自チームの出撃点（盤面の Spawns = 規則が機体を置く所と同じ表）が北（+y）なら 180° 回す
	float SpY = -1.f;
	for (const FXGearCCSpawn& Sp : B->Spawns) { if (Sp.Team == Mine) { SpY = float(Sp.P.Y); break; } }
	const float Fl = (SpY > 0.f) ? -1.f : 1.f;
	// ① 後ろ = ぼかして暗く（リスポーン待ちと同じ = 全画面の Slate のぼかし + 暗い板 H4R_respawn_dark_plate・真ん中 0.62 → 四隅 0.79）
	const float BlurPx = FMath::Max(0.f, XGearCCCfg::Resp4Blur()) * K;
	if (BlurPx > 0.3f) { FXGearCCHudPlate Pb; Pb.Pos = FVector2f(0.f, 0.f); Pb.Size = FVector2f(W, H); Pb.Style = 8; Pb.Chamfer = 0.f; Pb.Fill = BlurPx; GL->Plates.Add(Pb); }
	if (HasPart(TEXT("H4R_respawn_dark_plate"))) { LTex(0.f, 0.f, W, H, TEXT("H4R_respawn_dark_plate"), FLinearColor(1.f, 1.f, 1.f, 0.85f)); }
	else { LTile(Canvas, 0.f, 0.f, W, H, FLinearColor(0.039f, 0.055f, 0.086f, 0.60f)); }
	// ② 地図の絵（北が上・回らない = 自チームの出撃が北の時だけ 180° = 角はラジアン）+ 丸の縁
	LTex(Cx - Dm * 0.5f, Cy - Dm * 0.5f, Dm, Dm, *H4MapTex(), FLinearColor(0.82f, 0.88f, 0.98f, 0.85f), Fl < 0.f ? UE_PI : 0.f);
	H3Arc(Cx, Cy, Dm * 0.5f * (238.f / 250.f), 1.f, FLinearColor(0.85f, 0.92f, 1.f, 0.60f), FMath::Max(1.f, 1.6f * K));
	const float S = Dm / (H4MapHalfM * 2.f);
	auto ToF = [&](const FVector2D& Pw) { return FVector2f(Cx + float(Pw.X) * S * Fl, Cy - float(Pw.Y) * S * Fl); };
	// ③ 場所の名前（コア・出撃・敵の出撃・中州 1 / 2・西の門・東の門）
	const FLinearColor Lab(0.86f, 0.90f, 0.96f, 0.95f);
	int32 Ks = 0;
	for (const FXGearCCSite& St : B->Sites)
	{
		FString Nm;
		FLinearColor C = Lab;
		if (St.Kind == TEXT("core")) { Nm = TEXT("コア"); }
		else if (St.Kind == TEXT("base")) { const bool bOwn = St.Team == Mine; Nm = bOwn ? TEXT("出撃") : TEXT("敵の出撃"); C = Lift(XGearCCCfg::Hud4TeamColor(St.Team, Mine), 0.25f); }
		else if (St.Kind == TEXT("sub")) { Nm = FString::Printf(TEXT("中州 %d"), ++Ks); }
		else if (St.Kind == TEXT("gate")) { Nm = St.P.X < 0.0 ? TEXT("西の門") : TEXT("東の門"); }
		if (Nm.IsEmpty()) { continue; }
		const FVector2f Q = ToF(St.P);
		H4Text(Canvas, Q.X, Q.Y - 26.f * K, Nm, C, 18.f * K, 1);
		if (St.Kind == TEXT("core") && HasPart(TEXT("U62"))) { LIcon(Q.X, Q.Y, 34.f * K, TEXT("U62"), G->CoreOwner >= 0 ? XGearCCCfg::TeamColor(G->CoreOwner, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f), 0.85f, 1.15f, 0.f, false); }
		if (St.Kind == TEXT("sub") && HasPart(TEXT("U63"))) { const int8 O = Ks == 1 ? G->SubOwner0 : G->SubOwner1; LIcon(Q.X, Q.Y, 28.f * K, TEXT("U63"), O >= 0 ? XGearCCCfg::TeamColor(O, Mine) : FLinearColor(0.85f, 0.85f, 0.88f, 0.9f), 0.85f, 1.1f, 0.f, false); }
	}
	// ④ 味方（ロールのロゴ）・見えている敵（逆三角）・自分（矢 + 向きの扇）
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->Team != Mine || It->bDead || It->MaxHP <= 0.f || *It == Me) { continue; }
		const FVector2f Q = ToF(It->MapXY());
		H4Img(H4LogoTeamNm(FMath::Clamp(int32(It->RoleIdx), 0, 4), true), Q.X, Q.Y, 26.f * K, 1.f);
	}
	if (const AXGearCCTeamState* MyTs = AXGearCCTeamState::Get(GetWorld(), Mine))
	{
		const FLinearColor Foe = XGearCCCfg::TeamColor(1 - Mine, Mine);
		for (const TObjectPtr<AXGearCCPawn>& E : MyTs->Spotted)
		{
			if (!E) { continue; }
			const FVector2f Q = ToF(E->MapXY());
			const float R = 7.f * K;
			LLine(nullptr, Q.X - R, Q.Y - R * 0.8f, Q.X + R, Q.Y - R * 0.8f, Foe, 2.f); LLine(nullptr, Q.X + R, Q.Y - R * 0.8f, Q.X, Q.Y + R, Foe, 2.f); LLine(nullptr, Q.X, Q.Y + R, Q.X - R, Q.Y - R * 0.8f, Foe, 2.f);
		}
	}
	{
		const FVector2f Q = ToF(Me->MapXY());
		const float Yw = FMath::DegreesToRadians(Me->MapYawDeg());
		const FVector2f Fw(FMath::Cos(Yw) * Fl, -FMath::Sin(Yw) * Fl);
		const float Rf = 70.f * K, Half = FMath::DegreesToRadians(30.f);
		const float A0 = FMath::Atan2(Fw.Y, Fw.X);
		for (int32 i = 0; i < 12; ++i)   // 向きの扇（中は薄く・縁を少し明るく）
		{
			const float Aa = A0 - Half + 2.f * Half * float(i) / 12.f, Ab = A0 - Half + 2.f * Half * float(i + 1) / 12.f;
			FXGearCCHudPoly Pl; Pl.Col = FLinearColor(0.85f, 0.95f, 1.f, 0.16f); Pl.Th = Rf * 0.5f;
			Pl.Pts = { Q + FVector2f(FMath::Cos(Aa), FMath::Sin(Aa)) * (Rf * 0.25f), Q + FVector2f(FMath::Cos(Aa), FMath::Sin(Aa)) * (Rf * 0.75f) };
			GL->Polys.Add(MoveTemp(Pl));
			LLine(nullptr, Q.X + FMath::Cos(Aa) * Rf, Q.Y + FMath::Sin(Aa) * Rf, Q.X + FMath::Cos(Ab) * Rf, Q.Y + FMath::Sin(Ab) * Rf, FLinearColor(0.85f, 0.95f, 1.f, 0.45f), 1.4f);
		}
		if (HasPart(TEXT("U64"))) { LIcon(Q.X, Q.Y, 30.f * K, TEXT("U64"), FLinearColor::White, 0.f, 1.3f, UE_HALF_PI + A0, true); }
	}
	// ⑤ 案内（下の真ん中）= キーの札 M + 字（見本 = 「押している間 全体の地図 ・ 移動はできる」）
	{
		const float Kw = 26.f * K, Ky = Cy + Dm * 0.5f + 20.f * K, Xk = Cx - 150.f * K;
		H4Key(Xk, Ky, Kw, true);
		H4Text(Canvas, Xk, Ky + Kw * 0.5f, TEXT("M"), FLinearColor::White, 16.f * K, 1);
		H4Text(Canvas, Xk + Kw * 0.95f, Ky + Kw * 0.5f, TEXT("押している間 全体の地図 ・ 移動はできる"), FLinearColor(0.80f, 0.85f, 0.92f, 0.95f), 17.f * K, 0);
	}
}
'''
save(L, s)

# ---- 機体: 全体の地図の間は照準と射撃を止める（R のストアと同じ 3 か所）----
P = "XGearCCPawn.cpp"
p = load(P)
p = rep(p, "\t\tif (PC->PlayerInput && !XGearCCCfg::StoreOpen())   // 🔴 HUD4 段 B: R のストアの画面 = 照準は止まる（今の向きのまま）\n",
        "\t\tif (PC->PlayerInput && !XGearCCCfg::StoreOpen() && !XGearCCCfg::MapStopsAim())   // 🔴 HUD4 段 B: R のストアの画面 = 照準は止まる（今の向きのまま）/ 🔴 HUD4b 段 H2: 全体の地図の間も\n")
p = rep(p, "\tbool bWant = PC->IsInputKeyDown(EKeys::LeftMouseButton) && !XGearCCCfg::StoreOpen();",
        "\tbool bWant = PC->IsInputKeyDown(EKeys::LeftMouseButton) && !XGearCCCfg::StoreOpen() && !XGearCCCfg::MapStopsAim();")
p = rep(p, "\tMove->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton) && !XGearCCCfg::StoreOpen();",
        "\tMove->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton) && !XGearCCCfg::StoreOpen() && !XGearCCCfg::MapStopsAim();")
save(P, p)
commit()
print("OK h1 map")
