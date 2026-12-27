#include "XGearCCHudWidget.h"
#include "XGearCCFrameRec.h"   // LOAD1（計器）
#include "XGearCCCfg.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "Brushes/SlateRoundedBoxBrush.h"
#include "Rendering/SlateResourceHandle.h"   // 🔴 HUD4b 段 F4: 握っている資源の実寸
#include "Textures/SlateShaderResource.h"
#include "HAL/IConsoleManager.h"
#include "MaterialShared.h"   // 🔴 HUD4i（計器）: 材の影（シェーダー）が揃っているか
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif

// 🔴 HUD4i（Ric 2026-12-18・REPORT_hud4i.md §2）: 開発の版（エディタの -game）は、材の影を「初めて描く時に頼んで、裏で作る」（エンジンの作り = 頼んだフレームは代わりの材で描く）。
//    ストアの長押しの輪の満ち（材 M_CC_UI_Radial）は試合の途中で初めて描く = 開発の版だけ、最初の数フレーム 輪が写らなかった（製品の版は影を梱包の時に作ってある = 1 回目から写る）。
//    直し = 開発の版だけ、先に影を揃える（UMaterialInterface::EnsureIsComplete）。何も描かない = ほかの HUD の線には触らない。製品の版ではこの関数は何もしない。
static int32 GXGearCCH4RadialEnsure = 1;
static FAutoConsoleVariableRef CVarXGearCCH4RadialEnsure(TEXT("xgear.CCH4RadialEnsure"), GXGearCCH4RadialEnsure, TEXT("CC HUD4i（開発の版だけ）: ストアの長押しの輪の満ちの材 M_CC_UI_Radial の影（シェーダー）を先に揃える。1 = 既定 / 0 = 前の作り = 初めて描く時に頼む（最初の数フレーム 輪が写らない）。製品の版では何もしない"));
namespace
{
	int32 GRadEnsured = 0, GRadDrawN = 0;
	int32 RadShaderComplete(UMaterialInterface* M)   // 1 = 揃っている / 0 = 揃っていない / −1 = 分からない
	{
		const FMaterialResource* R = M ? M->GetMaterialResource(GMaxRHIShaderPlatform) : nullptr;
		return R ? (R->IsGameThreadShaderMapComplete() ? 1 : 0) : -1;
	}
	int32 RadJobsLeft()
	{
#if WITH_EDITOR
		return GShaderCompilingManager ? GShaderCompilingManager->GetNumRemainingJobs() : -1;
#else
		return -1;
#endif
	}
}
void XGearCCHudRadialEnsure(const TCHAR* Why)
{
#if WITH_EDITOR
	if (GXGearCCH4RadialEnsure == 0 || GRadEnsured != 0) { return; }
	UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Radial.M_CC_UI_Radial"), nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (!M) { GRadEnsured = -1; return; }   // 監査 hud4i e3: 読めない時は 1 回で止める（毎フレーム読みに行かない）
	GRadEnsured = 1;
	const int32 C0 = RadShaderComplete(M), J0 = RadJobsLeft();
	const double T0 = FPlatformTime::Seconds();
	M->EnsureIsComplete();
	UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-RAD] 輪の満ちの材の影を先に揃えた（%s・xgear.CCH4RadialEnsure %d）: 揃っていたか %d → %d（1 = 揃っている）・掛かった %.1f ms・待ちの仕事 %d → %d・フレーム %llu"),
	       Why, GXGearCCH4RadialEnsure, C0, RadShaderComplete(M), (FPlatformTime::Seconds() - T0) * 1000.0, J0, RadJobsLeft(), (unsigned long long)GFrameCounter);
#endif
}

// 🔴 β P2（Ric 2026-11-24・docs/78 §5u-1）: ガラスの板の後ろのぼかし（Slate の SBackgroundBlur と同じ式）。重さの比べ = 0 でぼかさない半透明の板だけ
// 🔴 2026-11-25: 影つきの線の影を線の層の 1 つ下へ（1 = 既定）/ 0 = 前（全部の線が同じ層 = 太さの束の順で影が色の線の上に乗ることがあった = 延長の砂時計が黒い塊）
static int32 GXGearCCHudLineUnder = 1;
static FAutoConsoleVariableRef CVarXGearCCHudLineUnder(TEXT("xgear.CCHudLineUnder"), GXGearCCHudLineUnder,
	TEXT("CC の HUD: 影つきの線（印の線）の影を線の層の 1 つ下に描く（1 = 既定 / 0 = 前 = 全部の線が同じ層。同じ層の線は太さの束に分かれ、束の順で影が色の線の上に乗ることがあった）"));
static int32 GXGearCCHudBlur = 1;
static FAutoConsoleVariableRef CVarXGearCCHudBlur(TEXT("xgear.CCHudBlur"), GXGearCCHudBlur,
	TEXT("CC β P2: 見え 4 のガラスの板の後ろをぼかす（1 = 既定 / 0 = ぼかさない半透明の板だけ = 軽い版）"));
static float GXGearCCHudBlurStr = 6.f;
static int32 GXGearCCHudBrushFix = 1;
static FAutoConsoleVariableRef CVarXGearCCHudBrushFix(TEXT("xgear.CCHudBrushFix"), GXGearCCHudBrushFix,
	TEXT("CC HUD4b 段 F4（Ric 2026-12-15）: 使い回しの材のブラシの絵の大きさが変わったら資源の握りを捨てる（1 = 既定 / 0 = 前 = 最初の部品の大きさの握りを持ち続ける = 3 つに割る板の端の幅が狂い、すりガラスが板の外へ四角く出た）"));
static FAutoConsoleVariableRef CVarXGearCCHudBlurStr(TEXT("xgear.CCHudBlurStr"), GXGearCCHudBlurStr,
	TEXT("CC β P2: ガラスの板のぼかしの強さ（SBackgroundBlur の Strength・既定 6）"));

namespace
{
	int32 GFontSet = 0;   // β P2: 書体の組（0 = 前の書体）= HUD がフレームの頭で置く
	// 🔴 HUD4b 段 F4（Ric 2026-12-15）: 使い回しの材のブラシの大きさを置く。FSlateBrush は最初の描きで握った資源（材 × 絵の大きさ）を持ち続ける
	//   （UE 5.7 SlateBrush.cpp UpdateRenderingResource = 握りが有効なら取り直さない）= 大きさが変わったら握りを捨てて取り直させる（種類 3 のテクスチャの板と同じ考え）
	int32 GBrushReset = 0;   // 記録: 握りを捨てた回数（10 秒ごとに HUD が読んで 0）
	void SizeBrush(FSlateBrush& Br, const FVector2D& Sz)
	{
		Br.ImageSize = Sz;
		if (GXGearCCHudBrushFix == 0) { return; }
		const FSlateResourceHandle& Hd = Br.GetRenderingResource();   // 握りが無ければ今の大きさで握る（= 合っている）
		const FSlateShaderResourceProxy* Px = Hd.IsValid() ? Hd.GetResourceProxy() : nullptr;
		if (!Px || (Px->ActualSize.X == FMath::RoundToInt(Sz.X) && Px->ActualSize.Y == FMath::RoundToInt(Sz.Y))) { return; }
		UObject* R = Br.GetResourceObject();
		Br.SetResourceObject(nullptr);
		Br.SetResourceObject(R);
		++GBrushReset;
	}
	bool IsDigit(TCHAR C) { return C >= TEXT('0') && C <= TEXT('9'); }
	// Px（em の画素）→ Slate の字の大きさ（pt・96 dpi）
	// p228: Face 1 = 名札の細い書体（XGearCCCfg::HudFontLight・無ければ Regular へ落ちる）/ β P2: Face 2 = 数字（書体の組の数字の字）
	FSlateFontInfo FontOf(float Px, int32 OutlinePx, int32 Face = 0)
	{
		UFont* Fo = (GFontSet > 0) ? XGearCCCfg::HudFontOfSet(GFontSet, Face) : ((Face == 1) ? XGearCCCfg::HudFontLight() : XGearCCCfg::HudFont());
		FSlateFontInfo Fi(Fo, FMath::Max(1.f, Px * 0.75f));
		if (OutlinePx > 0) { Fi.OutlineSettings = FFontOutlineSettings(OutlinePx, FLinearColor(0.f, 0.f, 0.01f, 0.85f)); }
		return Fi;
	}
	// β P2: 部品のテクスチャの表（名前 → テクスチャ）。無い物は nullptr を覚える（毎フレーム探さない）。🔴 GC に拾われないよう根に付ける（UI の小さな絵だけ）
	TMap<FName, UTexture2D*> GPartTex;
	int32 GPartLoaded = 0, GPartMissing = 0;
	// β P2（§5u-2）: 数字の字の置き方 = 桁は同じ幅の升（0〜9 の最も広い字）・ほかの字は自分の幅。戻り = 全体の幅・Adv に字ごとの送り・Ink に字ごとの幅
	float DigitLayout(const TSharedRef<FSlateFontMeasure>& Fm, const FString& S, const FSlateFontInfo& Fi, TArray<float>* Adv, TArray<float>* Ink)
	{
		float Cell = 0.f;
		for (TCHAR C = TEXT('0'); C <= TEXT('9'); ++C) { Cell = FMath::Max(Cell, float(Fm->Measure(FString(1, &C), Fi, 1.f).X)); }
		float Tot = 0.f;
		for (int32 i = 0; i < S.Len(); ++i)
		{
			const TCHAR C = S[i];
			const float W = float(Fm->Measure(FString(1, &C), Fi, 1.f).X);
			const float A = IsDigit(C) ? Cell : W;
			if (Adv) { Adv->Add(A); }
			if (Ink) { Ink->Add(W); }
			Tot += A;
		}
		return Tot;
	}
}

void UXGearCCHudWidget::SetFontSet(int32 Set) { GFontSet = FMath::Clamp(Set, 0, 8); }   // 🔴 2026-11-25: 組 7 = Ric の割り当て（Kanit + IBM Plex）   // 🔴 §5w-1: 組 4〜6（D・E・F）を足した = 0〜3 で切ると 4〜6 が C で描かれた（撮る口 6 の 1 回目）
bool UXGearCCHudWidget::MapReady() { return MapMat != nullptr; }   // 🔴 HUD4b 段 H
bool UXGearCCHudWidget::BlurOn() { return GXGearCCHudBlur != 0 && GXGearCCHudBlurStr > 0.f; }
int32 UXGearCCHudWidget::FontSet() { return GFontSet; }
int32 UXGearCCHudWidget::TakeBrushResets() { const int32 N = GBrushReset; GBrushReset = 0; return N; }   // 🔴 HUD4b 段 F4: 握りを捨てた回数（読むと 0）

UTexture2D* UXGearCCHudWidget::PartTex(FName Name)
{
	if (Name.IsNone()) { return nullptr; }
	if (UTexture2D** F = GPartTex.Find(Name)) { return *F; }
	const FString S = Name.ToString();
	const FString Path = FString::Printf(TEXT("/Game/XGear/UI/CC/T_CC_%s.T_CC_%s"), *S, *S);
	UTexture2D* T = LoadObject<UTexture2D>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet);
	if (T) { T->AddToRoot(); ++GPartLoaded; }
	else
	{
		++GPartMissing;
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 部品が無い: %s（tools/ue/25_import_cc_ui_parts.py が取り込む）→ この所は前の線と面の形で描く ｜ 在る %d・無い %d"), *Path, GPartLoaded, GPartMissing);
	}
	GPartTex.Add(Name, T);
	return T;
}
int32 UXGearCCHudWidget::PartsLoaded() { return GPartLoaded; }
bool UXGearCCHudWidget::GlassMatReady()
{
	static int32 GState = -1;   // -1 = まだ見ていない
	if (GState < 0)
	{
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass.M_CC_UI_Glass"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		GState = M ? 1 : 0;
		if (!M) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD] 🔴 ガラスの板の材が無い: /Game/XGear/UI/CC/M_CC_UI_Glass（tools/ue/25_import_cc_ui_parts.py が作る）→ 見え 6 は前の見え（見え 5 の板）で描く")); }
	}
	return GState == 1;
}
int32 UXGearCCHudWidget::PartsMissing() { return GPartMissing; }
bool UXGearCCHudWidget::Glass4Ready()
{
	static int32 GState4 = -1;
	if (GState4 < 0)
	{
		UMaterialInterface* M = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass4.M_CC_UI_Glass4"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		GState4 = M ? 1 : 0;
		if (!M) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD4] 🔴 すりガラスの材が無い: /Game/XGear/UI/CC/M_CC_UI_Glass4（tools/ue/25_import_cc_ui_parts.py が作る）→ HUD3 のまま描く")); }
	}
	return GState4 == 1;
}

FVector2f UXGearCCHudWidget::MeasurePx(const FString& S, float Px, int32 Face, float Track, bool bPerChar)
{
	// 🔴 HUD4b 段 G 直し 13: 字間を効かせる字 = 1 字ずつの幅の和 + 字間（Slate の Measure も LetterSpacing を数えない）
	if ((bPerChar || XGearCCCfg::HudTrackAll() != 0) && (Face < 2 || Face >= 4) && FMath::Abs(Track) > 0.001f && S.Len() > 1 && FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())
	{
		const TSharedRef<FSlateFontMeasure> Fm1 = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		const FSlateFontInfo F1 = FontOf(Px, 0, Face);
		float Wd = 0.f;
		for (int32 i = 0; i < S.Len(); ++i) { Wd += float(Fm1->Measure(FString(1, &S[i]), F1, 1.f).X); }
		return FVector2f(Wd + Track * Px * float(S.Len() - 1), float(Fm1->Measure(S, F1, 1.f).Y));
	}
	if (!FSlateApplication::IsInitialized() || !FSlateApplication::Get().GetRenderer()) { return FVector2f(float(S.Len()) * Px * 0.6f, Px * 1.25f); }
	const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	FSlateFontInfo Fi = FontOf(Px, 0, Face);
	Fi.LetterSpacing = int32(Track * 1000.f);   // 🔴 HUD4: 字間（描くときと同じ）
	const FVector2D Sz = Fm->Measure(S, Fi, 1.f);
	if (Face < 2 || Face >= 4) { return FVector2f(float(Sz.X), float(Sz.Y)); }   // 2 = 数字・3 = 大きな数字（Kanit）= 桁は同じ幅の升
	return FVector2f(DigitLayout(Fm, S, Fi, nullptr, nullptr), float(Sz.Y));   // 数字の字 = 描くときと同じ置き方の幅
}

#if !UE_BUILD_SHIPPING
// 🔴 VFX の外しの回（確認部屋 ②・製品の版には無い）: 画面に出す番号と名前の 1 行
static FString GXGearCCDemoLabel;
static FAutoConsoleVariableRef CVarXGearCCDemoLabel(TEXT("xgear.CCDemoLabel"), GXGearCCDemoLabel, TEXT("CC 外しの回（確認部屋・製品の版には無い）: 画面の上に出す 1 行の字（空 = 出さない）"), ECVF_Cheat);
static float GXGearCCDemoLabelY = 0.205f;
static FAutoConsoleVariableRef CVarXGearCCDemoLabelY(TEXT("xgear.CCDemoLabelY"), GXGearCCDemoLabelY, TEXT("CC 外しの回（確認部屋・製品の版には無い）: その字の高さ（画面の高さの割合）"), ECVF_Cheat);
#endif
// 🔴 HUD4d（計器）: 部品 v2 と v3 を部品ごとに比べる = 1 つだけ隠す口と、画面の箱のログ
static FString GXGearCCHud4HidePart;
static FAutoConsoleVariableRef CVarXGearCCHud4HidePart(TEXT("xgear.CCHud4HidePart"), GXGearCCHud4HidePart, TEXT("CC HUD4d（計器）: その名の HUD4 部品（絵の名前 H4_<名> / H4_<名>_…）の板だけを描かない（空 = 既定 = 全部描く）"));
static int32 GXGearCCHud4RectLog = 0;
static FAutoConsoleVariableRef CVarXGearCCHud4RectLog(TEXT("xgear.CCHud4RectLog"), GXGearCCHud4RectLog, TEXT("CC HUD4d（計器）: N > 0 = 次の N フレーム、HUD4 部品の板の画面の箱・割り・鏡をログ [CC-HUD4-RECT] に出す（既定 0）"));
namespace
{
	bool H4NameIs(const FName& N, const FString& Base)
	{
		if (N.IsNone() || Base.IsEmpty()) { return false; }
		const FString S = N.ToString(), Pre = TEXT("H4_") + Base;
		return S.StartsWith(Pre) && (S.Len() == Pre.Len() || S[Pre.Len()] == TEXT('_'));
	}
	bool H4Name(const FName& N) { return !N.IsNone() && N.ToString().StartsWith(TEXT("H4_")); }
}

// 🔴 HUD4d（部品 v3）: 2 倍の版の使い分け = 描く倍率が口の値を越える HUD4 部品の板だけ <名>_x2 を引く
static float GXGearCCHud4X2Above = 1.f;
static FAutoConsoleVariableRef CVarXGearCCHud4X2Above(TEXT("xgear.CCHud4X2Above"), GXGearCCHud4X2Above, TEXT("CC HUD4d: HUD4 部品の 2 倍の版を使う描く倍率の境（板の高さ ÷ 1 倍の絵の高さ・既定 1.0 = 1 倍の絵を拡大する所だけ 2 倍の版 / 0 = いつも 2 倍 / 99 = 使わない）"));
namespace
{
	int32 GH4X2N[2] = { 0, 0 };   // このフレーム: 2 倍にした板・1 倍のままの板（HUD4 部品）
	TSet<FString> GH4X2Names;
	float GH4X2Max = 0.f;
	bool GH4X2Collect = false;   // 🔴 直し 3: 記録を出すフレームだけ名前を集める
	double GH4X2LogT = -99.0;
	bool H4X2Able(const FName& N) { if (N.IsNone()) { return false; } const FString S = N.ToString(); return (S.StartsWith(TEXT("H4_")) || S.StartsWith(TEXT("H4S_"))) && !S.EndsWith(TEXT("_x2")); }
	UTexture2D* H4X2Tex(const FName& N);
	FName H4X2NameOf(const FName& N)   // 🔴 直し 3: 2 倍の版の名前（無い = NAME_None）= 初めての名前の時だけ文字を操作して探し、覚える
	{
		if (N.IsNone()) { return NAME_None; }
		static TMap<FName, FName> GX2Name;
		if (const FName* F = GX2Name.Find(N)) { return *F; }
		FName R = NAME_None;
		if (H4X2Able(N)) { const FName N2(*(N.ToString() + TEXT("_x2"))); if (H4X2Tex(N2)) { R = N2; } }
		GX2Name.Add(N, R);
		return R;
	}
	UTexture2D* H4X2Tex(const FName& N)   // 無い物を警告しないで探す（2 倍の版が無い部品は普通）
	{
		static TMap<FName, UTexture2D*> GX2;
		if (UTexture2D** F = GX2.Find(N)) { return *F; }
		const FString S = N.ToString();
		UTexture2D* T = LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/XGear/UI/CC/T_CC_%s.T_CC_%s"), *S, *S), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (T) { T->AddToRoot(); }
		GX2.Add(N, T);
		return T;
	}
	const FXGearCCHudPlate& H4X2Pick(const FXGearCCHudPlate& In, FXGearCCHudPlate& Tmp)
	{
		const FName X1 = H4X2NameOf(In.Tex), X2n = H4X2NameOf(In.Tex2);
		if (X1.IsNone() && X2n.IsNone()) { return In; }   // 2 倍の版の無い板（CC の部品・HUD3 など）= 素通り
		const bool b1 = !X1.IsNone();
		UTexture2D* T1 = UXGearCCHudWidget::PartTex(b1 ? In.Tex : In.Tex2);
		if (!T1 || T1->GetSizeY() <= 0) { return In; }
		if (T1->GetSizeX() == 32 && T1->GetSizeY() == 32) { return In; }   // 🔴 直し 2: 読み込み前の仮の大きさ（HUD4 の部品に 32 × 32 の絵は無い）= 判定しない
		const float Vh = (In.Uv.W - In.Uv.Y) > 0.01f ? (In.Uv.W - In.Uv.Y) : 1.f;
		const float Sc = In.Size.Y / (float(T1->GetSizeY()) * Vh);
		GH4X2Max = FMath::Max(GH4X2Max, Sc);
		if (Sc <= GXGearCCHud4X2Above) { ++GH4X2N[1]; return In; }
		Tmp = In;
		if (b1) { Tmp.Tex = X1; }
		if (!X2n.IsNone()) { Tmp.Tex2 = X2n; }
		++GH4X2N[0];
		if (GH4X2Collect && GH4X2Names.Num() < 48) { GH4X2Names.Add(FString::Printf(TEXT("%s×%.2f"), *(b1 ? In.Tex : In.Tex2).ToString(), Sc)); }
		return Tmp;
	}
}

int32 UXGearCCHudWidget::PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const
{
	int32& NH4 = G4Pool[0];    // 🔴 HUD4: 種類 9 のプールの何番目（板ごと / post buffer）= フレームの頭で 0
	int32& NH4P = G4Pool[1];
	const float Inv = 1.f / FMath::Max(0.01f, G.Scale);   // 画素 → このウィジェットの座標
	const FSlateBrush* White = FCoreStyle::Get().GetBrush("WhiteBrush");
	// 種類ごとのプールから、その種類の k 番目の動的インスタンスとブラシを引く（無ければ作る）。見えの値が変わったときだけ書く
	auto Pool = [this](UMaterialInterface* Mat, TArray<TObjectPtr<UMaterialInstanceDynamic>>& M, TArray<FSlateBrush>& B, TArray<FXGearCCHudPlate>& Last, int32 k) -> int32
	{
		if (!M.IsValidIndex(k))
		{
			M.Add(UMaterialInstanceDynamic::Create(Mat, const_cast<UXGearCCHudWidget*>(this)));
			FSlateBrush Br;
			Br.DrawAs = ESlateBrushDrawType::Image;
			Br.ImageSize = FVector2D(64.0, 64.0);
			Br.SetResourceObject(M[k]);
			B.Add(Br);
			Last.AddDefaulted();
			Last[k].Sweep = -12345.f;   // 最初は必ず書く
			Last[k].Style = -1;
		}
		return k;
	};
	for (int32 i = 0; i < Arr.Num(); ++i)
	{
		FXGearCCHudPlate Px2;
		const FXGearCCHudPlate& P = H4X2Pick(Arr[i], Px2);   // 🔴 HUD4d（部品 v3）: 描く倍率が xgear.CCHud4X2Above を越える HUD4 部品 = 2 倍の版
		if (P.Size.X <= 0.f || P.Size.Y <= 0.f) { continue; }
		if (!GXGearCCHud4HidePart.IsEmpty() && (H4NameIs(P.Tex, GXGearCCHud4HidePart) || H4NameIs(P.Tex2, GXGearCCHud4HidePart))) { continue; }   // 🔴 HUD4d（計器）: 部品を 1 つだけ隠す
		if (GXGearCCHud4RectLog > 0 && (H4Name(P.Tex) || H4Name(P.Tex2)))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-RECT] 形 %d 絵 %s 絵2 %s 位置 %.2f %.2f 大きさ %.2f %.2f 割り %.5f %.5f %.5f %.5f 鏡 %d 切り %.4f %.4f %.4f %.4f"), P.Style, *P.Tex.ToString(), *P.Tex2.ToString(),
			       P.Pos.X, P.Pos.Y, P.Size.X, P.Size.Y, P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W, P.bMirrorX ? 1 : 0, P.Uv.X, P.Uv.Y, P.Uv.Z, P.Uv.W);
		}
		const FPaintGeometry Pg = G.ToPaintGeometry(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
		++L;
		// ---- β P2（§5u-1）: ガラスの板（6）= 後ろをぼかす（形 = 角の丸い四角 = 板と同じ形）+ 半透明の板 + 細い光の縁（板の内側）----
		if (P.Style == 6)
		{
			++LastGlass;
			const float Rad = FMath::Max(0.f, P.Chamfer);   // 角の半径（画面の画素）
			const FGeometry Child = G.MakeChild(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
			if (GXGearCCHudBlur != 0 && GXGearCCHudBlurStr > 0.f && P.Ghost < 0.5f)
			{
				// SBackgroundBlur::OnPaint（UE 5.7）と同じ式: 描画の空間の四角・強さ → 核の大きさ・縮め・角の半径は描画の画素
				const FSlateRect Rr = Child.GetRenderBoundingRect();
				const FPaintGeometry Bg(Rr.GetTopLeft(), Rr.GetSize(), Child.GetAccumulatedLayoutTransform().GetScale());
				int32 RtW = FMath::RoundToInt(Rr.GetSize().X), RtH = FMath::RoundToInt(Rr.GetSize().Y);
				int32 Kernel = FMath::RoundToInt(GXGearCCHudBlurStr * 3.f), Down = 0;
				if (Kernel > 9) { Down = Kernel >= 64 ? (Kernel >= 96 ? 4 : 3) : 2; Kernel /= Down; }
				if (Kernel % 2 == 0) { ++Kernel; }
				Kernel = FMath::Clamp(Kernel, 3, 255);
				float Str = FMath::Max(0.5f, GXGearCCHudBlurStr);
				if (Down > 0) { RtW = FMath::DivideAndRoundUp(RtW, Down); RtH = FMath::DivideAndRoundUp(RtH, Down); Str /= float(Down); }
				if (RtW > 0 && RtH > 0)
				{
					Out.PushClip(FSlateClippingZone(Child));
					FSlateDrawElement::MakePostProcessBlur(Out, L, Bg, FVector4f(float(Kernel), Str, float(RtW), float(RtH)), Down, FVector4f(Rad, Rad, Rad, Rad));
					Out.PopClip();
					++LastBlur;
				}
				++L;
			}
			// 板 + 縁（Slate の角の丸い箱 = 縁は箱の内側に描かれる = 板の外へはみ出さない）
			// 🔴 p265: 塗りの色は MakeBox の色（ブラシの色は使われない = UE 5.7 DrawElementTypes.cpp の ET_RoundedBox）・縁の色はブラシの縁の設定。b264 は白を渡して板が不透明の白になった
			const FSlateRoundedBoxBrush Rb(P.Tint, Rad * Inv, P.EdgeCol, FMath::Max(1.f, P.EdgeW) * Inv);
			FSlateDrawElement::MakeBox(Out, L, Child.ToPaintGeometry(), &Rb, ESlateDrawEffect::None, P.Tint);
			continue;
		}
		// ---- 🔴 見え 6（Ric 2026-11-25）: 後ろのぼかしだけ（8）= ガラスの板の部品の下に敷く。形 = 角の丸い四角（部品の芯の内に収まる箱を HUD が渡す = 尖った端・斜め・八角の外へ出さない）----
		if (P.Style == 8)
		{
			const float BlurStr8 = (P.Fill > 0.f) ? P.Fill : GXGearCCHudBlurStr;   // 🔴 HUD4: 板ごとの強さ（Fill > 0）= 画面の高さに合わせた σ
			if (GXGearCCHudBlur != 0 && BlurStr8 > 0.f)
			{
				const float Rad = FMath::Max(0.f, P.Chamfer);
				const FGeometry Child = G.MakeChild(FVector2f(P.Size.X * Inv, P.Size.Y * Inv), FSlateLayoutTransform(FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
				const FSlateRect Rr = Child.GetRenderBoundingRect();
				const FPaintGeometry Bg(Rr.GetTopLeft(), Rr.GetSize(), Child.GetAccumulatedLayoutTransform().GetScale());
				int32 RtW = FMath::RoundToInt(Rr.GetSize().X), RtH = FMath::RoundToInt(Rr.GetSize().Y);
				int32 Kernel = FMath::RoundToInt(BlurStr8 * 3.f), Down = 0;
				if (Kernel > 9) { Down = Kernel >= 64 ? (Kernel >= 96 ? 4 : 3) : 2; Kernel /= Down; }
				if (Kernel % 2 == 0) { ++Kernel; }
				Kernel = FMath::Clamp(Kernel, 3, 255);
				float Str = FMath::Max(0.5f, BlurStr8);
				if (Down > 0) { RtW = FMath::DivideAndRoundUp(RtW, Down); RtH = FMath::DivideAndRoundUp(RtH, Down); Str /= float(Down); }
				if (RtW > 0 && RtH > 0)
				{
					Out.PushClip(FSlateClippingZone(Child));
					FSlateDrawElement::MakePostProcessBlur(Out, L, Bg, FVector4f(float(Kernel), Str, float(RtW), float(RtH)), Down, FVector4f(Rad, Rad, Rad, Rad));
					Out.PopClip();
					++LastBlur;
				}
			}
			continue;
		}
		// ---- 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15）: すりガラスの層（9）= 板の形（Tex）+ 縁の照り（Tex2）を材で。Sweep 1 = post buffer の試合の画を板の形でぼかして敷く（1 枚のぼかし）----
		if (P.Style == 9)
		{
			UTexture2D* Tm = PartTex(P.Tex);
			UTexture2D* Tg = PartTex(P.Tex2);
			const bool bPost = P.Sweep > 0.5f && Glass4PMat != nullptr;
			UMaterialInterface* Mat = bPost ? Glass4PMat.Get() : Glass4Mat.Get();
			if (!Tm || !Mat) { continue; }
			const int32 k = bPost ? Pool(Glass4PMat, G4PMids, G4PBrushes, G4PLast, NH4P++) : Pool(Glass4Mat, G4Mids, G4Brushes, G4Last, NH4++);
			UMaterialInstanceDynamic* M = bPost ? G4PMids[k] : G4Mids[k];
			FXGearCCHudPlate& Lk = bPost ? G4PLast[k] : G4Last[k];
			const FVector2f Scr(FMath::Max(1.f, G.GetLocalSize().X * G.Scale), FMath::Max(1.f, G.GetLocalSize().Y * G.Scale));
			if (M && (!Lk.SameLook(P) || Lk.Fill != P.Fill || LastScr != Scr))
			{
				Lk = P;
				M->SetTextureParameterValue(TEXT("Mask"), Tm);
				if (Tg) { M->SetTextureParameterValue(TEXT("Glint"), Tg); }
				M->SetScalarParameterValue(TEXT("WhiteK"), P.P0);
				M->SetScalarParameterValue(TEXT("DarkK"), P.P1);
				M->SetScalarParameterValue(TEXT("GlintK"), Tg ? P.P2 : 0.f);
				M->SetScalarParameterValue(TEXT("ReflK"), P.P3);
				M->SetScalarParameterValue(TEXT("Alpha"), P.Tint.A);
				M->SetVectorParameterValue(TEXT("DarkCol"), P.FillCol);
				M->SetVectorParameterValue(TEXT("Diag"), FLinearColor(P.V2.X, P.V2.Y, P.V2.Z, P.V2.W));
				if (bPost)
				{
					M->SetScalarParameterValue(TEXT("BlurPx"), P.Fill);
					M->SetVectorParameterValue(TEXT("InvScr"), FLinearColor(1.f / Scr.X, 1.f / Scr.Y, 0.f, 0.f));
				}
			}
			++LastPartDraws;
			++LastH4;
			if (bPost) { ++LastH4Post; }
			FSlateBrush& Br = bPost ? G4PBrushes[k] : G4Brushes[k];
			const float Tw = float(FMath::Max(1, Tm->GetSizeX())), Th = float(FMath::Max(1, Tm->GetSizeY()));
			SizeBrush(Br, FVector2D(Tw, Th));   // 🔴 HUD4b 段 F4: 枠が別の部品へ移ったら握りを取り直す
			Br.Mirroring = P.bMirrorX ? ESlateBrushMirrorType::Horizontal : ESlateBrushMirrorType::NoMirror;
			if (P.Axis == 0)
			{
				const float K = P.Size.Y / Th;
				if (K <= 0.f) { continue; }
				Br.DrawAs = ESlateBrushDrawType::Box;
				Br.Margin = FMargin(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W);
				const FPaintGeometry Pk = G.ToPaintGeometry(FVector2f(P.Size.X / K, P.Size.Y / K), FSlateLayoutTransform(K * Inv, FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
				FSlateDrawElement::MakeBox(Out, L, Pk, &Br, ESlateDrawEffect::None, FLinearColor::White);
			}
			else
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, FLinearColor::White);
			}
			Br.Mirroring = ESlateBrushMirrorType::NoMirror;
			continue;
		}
		// ---- 🔴 HUD4b 段 H: 地図（11）= 絵（Tex）を自機を中心に回して寄せ、丸く切る。V2 = (自機の絵の U, V, 回す角, 寄せ)・P0 = 丸の半径・P1 = 自機を下へ・Tint = 色 ----
		if (P.Style == 11)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T || !MapMat) { continue; }
			const int32 k = Pool(MapMat, MapMids, MapBrushes, MapLast, MapPool++);
			UMaterialInstanceDynamic* M = MapMids[k];
			if (M && !MapLast[k].SameLook(P))
			{
				MapLast[k] = P;
				M->SetTextureParameterValue(TEXT("Tex"), T);
				M->SetScalarParameterValue(TEXT("Rad"), P.P0);
				M->SetScalarParameterValue(TEXT("Off"), P.P1);
				M->SetScalarParameterValue(TEXT("Ang"), P.V2.Z);
				M->SetScalarParameterValue(TEXT("Zoom"), P.V2.W);
				M->SetVectorParameterValue(TEXT("Ctr"), FLinearColor(P.V2.X, P.V2.Y, 0.f, 0.f));
				M->SetVectorParameterValue(TEXT("Col"), P.Tint);
				M->SetVectorParameterValue(TEXT("Bg"), P.EdgeCol.A > 0.f ? P.EdgeCol : FLinearColor(0.012f, 0.016f, 0.028f, 0.50f));   // 🔴 HUD4b 段 H 直し 7: 丸の中の下地（板の EdgeCol）
			}
			++LastPartDraws;
			FSlateDrawElement::MakeBox(Out, L, Pg, &MapBrushes[k], ESlateDrawEffect::None, FLinearColor::White);
			continue;
		}
		// ---- 🔴 HUD4 段 B: 輪の満ち（10）= 絵（Tex）を 12 時から時計回りに P0（0〜1）まで・色 Tint（材 M_CC_UI_Radial = tools/ue/25_import_cc_ui_parts.py）----
		if (P.Style == 10)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T || !RadialMat) { continue; }
			if (GRadDrawN < 16)   // 🔴 HUD4i（計器）: 輪の満ちを描くよう頼んだ最初の 16 回
			{
				++GRadDrawN;
				UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-RAD] 輪の満ちを頼んだ %d 回目: フレーム %llu・材の影が揃っているか %d・待ちの仕事 %d 個・先に揃えたか %d（xgear.CCH4RadialEnsure %d）"),
				       GRadDrawN, (unsigned long long)GFrameCounter, RadShaderComplete(RadialMat.Get()), RadJobsLeft(), GRadEnsured, GXGearCCH4RadialEnsure);
			}
			const int32 k = Pool(RadialMat, RadMids, RadBrushes, RadLast, RadPool++);
			UMaterialInstanceDynamic* M = RadMids[k];
			if (M && !RadLast[k].SameLook(P))
			{
				RadLast[k] = P;
				M->SetTextureParameterValue(TEXT("Tex"), T);
				M->SetScalarParameterValue(TEXT("Frac"), P.P0);
				M->SetVectorParameterValue(TEXT("Col"), P.Tint);
			}
			++LastPartDraws;
			FSlateDrawElement::MakeBox(Out, L, Pg, &RadBrushes[k], ESlateDrawEffect::None, FLinearColor::White);
			continue;
		}
		// ---- 🔴 見え 6: ガラスの板の部品（7）= 絵を材 M_CC_UI_Glass で描く（縁と光は明るいまま・中だけ透ける = docs/94 §2.8 の追記 2 の決まり 1）----
		//      Axis 0 = 箱（余白の左右 = 端と光の点の半分は伸ばさない・間だけ伸びる = 決まり 3）。描く箱はテクスチャの画素の座標で作って k 倍（種類 3 と同じ理由）/ -1 = 伸ばさない絵
		if (P.Style == 7)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T || !GlassMat) { continue; }
			const int32 k = Pool(GlassMat, GlassMids, GlassBrushes, GlassLast, NGlassP++);
			UMaterialInstanceDynamic* M = GlassMids[k];
			if (M && !GlassLast[k].SameLook(P))
			{
				GlassLast[k] = P;
				M->SetTextureParameterValue(TEXT("Tex"), T);
				M->SetScalarParameterValue(TEXT("InK"), P.P0);
				M->SetScalarParameterValue(TEXT("Bright"), P.P1 > 0.f ? P.P1 : 1.f);
				M->SetScalarParameterValue(TEXT("Alpha"), P.P2);
			}
			++LastPartDraws;
			++LastGlass;
			FSlateBrush& Br = GlassBrushes[k];
			const float Tw = float(FMath::Max(1, T->GetSizeX())), Th = float(FMath::Max(1, T->GetSizeY()));
			SizeBrush(Br, FVector2D(Tw, Th));   // 🔴 HUD4b 段 F4: 同じ（ガラスの板の部品も 3 つに割る）
			if (P.Axis == 0)
			{
				const float K = P.Size.Y / Th;
				if (K <= 0.f) { continue; }
				Br.DrawAs = ESlateBrushDrawType::Box;
				Br.Margin = FMargin(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W);
				const FPaintGeometry Pk = G.ToPaintGeometry(FVector2f(P.Size.X / K, P.Size.Y / K), FSlateLayoutTransform(K * Inv, FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
				FSlateDrawElement::MakeBox(Out, L, Pk, &Br, ESlateDrawEffect::None, FLinearColor::White);
			}
			else
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				Br.Mirroring = P.bMirrorX ? ESlateBrushMirrorType::Horizontal : ESlateBrushMirrorType::NoMirror;   // docs/100 §7.1
				FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, FLinearColor::White);
				Br.Mirroring = ESlateBrushMirrorType::NoMirror;
			}
			continue;
		}
		// ---- β P2: 絵（2）・9 スライスの枠（3）----
		if (P.Style == 2 || P.Style == 3)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T) { continue; }
			FSlateBrush& Br = TexBrushes.FindOrAdd(P.Tex);
			// 🔴 tune7: 絵の大きさが前に見た値から変わったら、ブラシごと作り直す。起動の直後は絵が読み込みの途中（仮の 32 × 32）の事が在り、その時に作ったブラシは
			//    描画の資源の控え（絵の大きさ込み）を持ち続ける = 3 つに割る描き（種類 3）の「伸ばさない端」が 12 分の 1 に潰れた（撮影の台本のランで出た・計器 [CC-HUD-DIAG3] で名指し）
			const FVector2D TexNow(T->GetSizeX(), T->GetSizeY());
			if (Br.GetResourceObject() != T || Br.ImageSize != TexNow) { Br = FSlateBrush(); Br.SetResourceObject(T); Br.ImageSize = TexNow; }
			++LastPartDraws;
			Br.Mirroring = P.bMirrorX ? ESlateBrushMirrorType::Horizontal : ESlateBrushMirrorType::NoMirror;   // 🔴 HUD4: 鏡（既定 = 鏡でない = 前と同じ）
			if (P.Style == 2)
			{
				Br.DrawAs = ESlateBrushDrawType::Image;
				Br.Margin = FMargin(0.f);
				const bool bUv = P.Uv != FVector4f(0.f, 0.f, 1.f, 1.f);   // 🔴 HUD4 段 C: 絵の切り抜き（描く要素が作られる時に UV が写される = 直後に戻す）
				const FBox2f UvPrev = Br.GetUVRegion();
				if (bUv) { Br.SetUVRegion(FBox2f(FVector2f(P.Uv.X, P.Uv.Y), FVector2f(P.Uv.Z, P.Uv.W))); }
				if (P.Angle != 0.f) { FSlateDrawElement::MakeRotatedBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, P.Tint); }
				else { FSlateDrawElement::MakeBox(Out, L, Pg, &Br, ESlateDrawEffect::None, P.Tint); }
				if (bUv) { Br.SetUVRegion(UvPrev); }
				continue;
			}
			// 9 スライス: Slate は余白をテクスチャの画素の大きさで描く = 画面の大きさに合わせるため、描く箱を「テクスチャの画素の座標」で作って k 倍する
			//   横に伸ばす（Axis 0）= k = 高さ ÷ テクスチャの高さ / 縦に伸ばす（Axis 1）= k = 幅 ÷ テクスチャの幅
			const float Tw = float(FMath::Max(1, T->GetSizeX())), Th = float(FMath::Max(1, T->GetSizeY()));
			const float K = (P.Axis == 0) ? (P.Size.Y / Th) : (P.Size.X / Tw);
			if (K <= 0.f) { continue; }
			Br.DrawAs = ESlateBrushDrawType::Box;
			Br.Margin = FMargin(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W);
			const FPaintGeometry Pk = G.ToPaintGeometry(FVector2f(P.Size.X / K, P.Size.Y / K), FSlateLayoutTransform(K * Inv, FVector2f(P.Pos.X * Inv, P.Pos.Y * Inv)));
			FSlateDrawElement::MakeBox(Out, L, Pk, &Br, ESlateDrawEffect::None, P.Tint);
			continue;
		}
		// ---- β P2: 紋章・印（4）= 明るさからチームの色を付ける材 ----
		if (P.Style == 4)
		{
			UTexture2D* T = PartTex(P.Tex);
			if (!T || !IconMat) { continue; }
			const int32 k = Pool(IconMat, IconMids, IconBrushes, IconLast, NIcon++);
			UMaterialInstanceDynamic* M = IconMids[k];
			if (M && !IconLast[k].SameLook(P))
			{
				IconLast[k] = P;
				M->SetTextureParameterValue(TEXT("Tex"), T);
				M->SetVectorParameterValue(TEXT("TeamCol"), P.Tint);
				M->SetScalarParameterValue(TEXT("TintK"), P.P0);
				M->SetScalarParameterValue(TEXT("Bright"), P.P1 > 0.f ? P.P1 : 1.f);
				M->SetScalarParameterValue(TEXT("Sil"), P.P2);
			}
			++LastPartDraws;
			if (P.Angle != 0.f) { FSlateDrawElement::MakeRotatedBox(Out, L, Pg, &IconBrushes[k], ESlateDrawEffect::None, P.Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, FLinearColor::White); }
			else { FSlateDrawElement::MakeBox(Out, L, Pg, &IconBrushes[k], ESlateDrawEffect::None, FLinearColor::White); }
			continue;
		}
		// ---- β P2: スキルの枠（5）= 藍の板 + 絵 + 再使用の扇 + 枠 U51 + 使える光（材 M_CC_UI_Skill）----
		if (P.Style == 5)
		{
			UTexture2D* Fr = PartTex(P.Tex2.IsNone() ? FName(TEXT("U51")) : P.Tex2);   // 🔴 HUD4: 枠の差し替え（H4_skill_slot）
			if (!Fr || !SkillMat) { continue; }
			UTexture2D* Art = PartTex(P.Tex);   // 無い = 板だけ（線の印は呼ぶ側が線で重ねる）
			const int32 k = Pool(SkillMat, SkillMids, SkillBrushes, SkillLast, NSkill++);
			UMaterialInstanceDynamic* M = SkillMids[k];
			if (M && !SkillLast[k].SameLook(P))
			{
				SkillLast[k] = P;
				if (Art) { M->SetTextureParameterValue(TEXT("Art"), Art); }
				M->SetTextureParameterValue(TEXT("Frame"), Fr);
				M->SetScalarParameterValue(TEXT("HasArt"), Art ? 1.f : 0.f);
				M->SetScalarParameterValue(TEXT("CdK"), P.P0);
				M->SetScalarParameterValue(TEXT("Ready"), P.P1);
				M->SetScalarParameterValue(TEXT("Flash"), P.P2);
				M->SetScalarParameterValue(TEXT("Dim"), P.P3);
				M->SetScalarParameterValue(TEXT("Sweep"), P.Sweep);
				M->SetScalarParameterValue(TEXT("Ult"), P.Rainbow);
				M->SetVectorParameterValue(TEXT("PlateCol"), P.Tint);
				M->SetVectorParameterValue(TEXT("GlowCol"), P.EdgeCol);
				if (!P.Tex2.IsNone())
				{
					// 🔴 HUD4: 枠の穴（UV）・角の落とし・枠の大きさ（Pad = 板の一辺 ÷ 枠の絵の一辺）= 生成物 H4_SKILL_Hole / HoleCh
					M->SetVectorParameterValue(TEXT("Hole"), FLinearColor(P.Margin.X, P.Margin.Y, P.Margin.Z, P.Margin.W));
					M->SetVectorParameterValue(TEXT("HoleCh"), FLinearColor(P.V2.X, P.V2.Y, P.V2.Z, P.V2.W));
					if (P.Fill > 0.f) { M->SetScalarParameterValue(TEXT("Pad"), P.Fill); }
				}
			}
			++LastPartDraws;
			FSlateDrawElement::MakeBox(Out, L, Pg, &SkillBrushes[k], ESlateDrawEffect::None, FLinearColor::White);
			continue;
		}
		// ---- 板（0 = 無地 / 1 = 切り子の板の材）= 前のまま ----
		if (P.Style == 0 || !PlateMat)
		{
			FLinearColor C = P.Tint;
			if (P.Style != 0 && P.Fill > 0.f) { C = FLinearColor(P.FillCol.R, P.FillCol.G, P.FillCol.B, P.FillCol.A); }
			FSlateDrawElement::MakeBox(Out, L, Pg, White, ESlateDrawEffect::None, C);
			continue;
		}
		const int32 k = Pool(PlateMat, Mids, Brushes, LastSet, NPlate++);
		UMaterialInstanceDynamic* M = Mids[k];
		if (M && !LastSet[k].SameLook(P))
		{
			LastSet[k] = P;
			M->SetScalarParameterValue(TEXT("Aspect"), P.Size.X / FMath::Max(1.f, P.Size.Y));
			M->SetScalarParameterValue(TEXT("Chamfer"), P.Chamfer);
			M->SetScalarParameterValue(TEXT("EdgeW"), P.EdgeW);
			M->SetScalarParameterValue(TEXT("Fill"), P.Fill);
			M->SetScalarParameterValue(TEXT("Ghost"), P.Ghost);
			M->SetScalarParameterValue(TEXT("Sweep"), P.Sweep);
			M->SetScalarParameterValue(TEXT("Rainbow"), P.Rainbow);
			M->SetVectorParameterValue(TEXT("Tint"), P.Tint);
			M->SetVectorParameterValue(TEXT("FillCol"), P.FillCol);
			M->SetVectorParameterValue(TEXT("EdgeCol"), P.EdgeCol);
		}
		FSlateDrawElement::MakeBox(Out, L, Pg, &Brushes[k], ESlateDrawEffect::None, FLinearColor::White);
	}
	return L;
}

int32 UXGearCCHudWidget::NativePaint(const FPaintArgs& Args, const FGeometry& G, const FSlateRect& Cull, FSlateWindowElementList& Out,
                                     int32 LayerId, const FWidgetStyle& Style, bool bParentEnabled) const
{
	int32 L = Super::NativePaint(Args, G, Cull, Out, LayerId, Style, bParentEnabled);
	if (List.Num() == 0 && Top.Num() == 0 && World.Num() == 0) { return L; }
	if (!bMatTried)
	{
		bMatTried = true;
		PlateMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/M_CC_UI_Plate.M_CC_UI_Plate"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		if (!PlateMat) { UE_LOG(LogTemp, Error, TEXT("[CC-HUD] 🔴 UI 用の材が無い: /Game/XGear/UI/M_CC_UI_Plate（tools/ue/23_build_cc_ui.py が作る）→ 板は無地の四角で描く")); }
		IconMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Icon.M_CC_UI_Icon"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		SkillMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Skill.M_CC_UI_Skill"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		GlassMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass.M_CC_UI_Glass"), nullptr, LOAD_NoWarn | LOAD_Quiet);
		Glass4Mat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass4.M_CC_UI_Glass4"), nullptr, LOAD_NoWarn | LOAD_Quiet);     // 🔴 HUD4
		Glass4PMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Glass4P.M_CC_UI_Glass4P"), nullptr, LOAD_NoWarn | LOAD_Quiet);  // 🔴 HUD4（post buffer）
		MapMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_MapRot.M_CC_UI_MapRot"), nullptr, LOAD_NoWarn | LOAD_Quiet);   // 🔴 HUD4b 段 H
		UE_LOG(LogTemp, Warning, TEXT("[CC-H4MAP] 地図の材 M_CC_UI_MapRot: %s"), MapMat ? TEXT("在る") : TEXT("🔴 無い（ミニマップは前の地図）"));
		RadialMat = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/XGear/UI/CC/M_CC_UI_Radial.M_CC_UI_Radial"), nullptr, LOAD_NoWarn | LOAD_Quiet);       // 🔴 HUD4 段 B（輪の満ち）
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4] 輪の満ちの材 M_CC_UI_Radial: %s"), RadialMat ? TEXT("在る") : TEXT("🔴 無い（長押しの輪は満ちを描かない）"));
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4] すりガラスの材: 板ごとのぼかし %s・post buffer %s（tools/ue/25_import_cc_ui_parts.py が作る）"), Glass4Mat ? TEXT("在る") : TEXT("🔴 無い"), Glass4PMat ? TEXT("在る") : TEXT("🔴 無い"));
		UE_LOG(LogTemp, Warning, TEXT("[CC-HUD] 部品の材（β P2）: 紋章 %s・スキルの枠 %s・ガラスの板 %s（tools/ue/25_import_cc_ui_parts.py が作る）"), IconMat ? TEXT("在る") : TEXT("🔴 無い"), SkillMat ? TEXT("在る") : TEXT("🔴 無い"),
		       GlassMat ? TEXT("在る") : TEXT("🔴 無い"));
	}
	LastPartDraws = 0;
	LastGlass = LastBlur = 0;
	LastH4 = LastH4Post = 0;
	G4Pool[0] = G4Pool[1] = 0;
	RadPool = 0;   // 🔴 HUD4 段 B
	MapPool = 0;   // 🔴 HUD4b 段 H
	int32 NPlate = 0, NIcon = 0, NSkill = 0, NGlassP = 0;
	if (World.Num() > 0) { L = PaintList(World, G, Out, L, NPlate, NIcon, NSkill, NGlassP); ++L; }   // 🔴 HUD4c 4: 世界に付く印 = 定位置の HUD の板の下（前 = 同じ一覧の後ろ = 板と字の上に描かれた）
	L = PaintList(List, G, Out, L, NPlate, NIcon, NSkill, NGlassP);
	if (Top.Num() > 0) { L = PaintList(Top, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }   // 🔴 HUD4 段 B: 上の層 = HUD の字より上
	if (Store.Num() > 0) { L = PaintList(Store, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }
	if (GXGearCCHud4RectLog > 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-RECT] このフレームの終わり（残り %d フレーム）"), GXGearCCHud4RectLog - 1); --GXGearCCHud4RectLog; }
	{
		// 🔴 HUD4d: 2 倍の版の記録（10 秒ごと・このフレームの数）
		const double Nw = FPlatformTime::Seconds();
		if (GH4X2Collect && (GH4X2N[0] + GH4X2N[1]) > 0)
		{
			GH4X2LogT = Nw;
			TArray<FString> Ns = GH4X2Names.Array();
			Ns.Sort();
			UE_LOG(LogTemp, Warning, TEXT("[CC-HUD4-X2] 2 倍の版 %d 枚・1 倍のまま %d 枚（このフレーム・描く倍率 > %.2f で 2 倍・最大の倍率 %.2f・画面 %.0f px の高さ）｜ %s"),
			       GH4X2N[0], GH4X2N[1], GXGearCCHud4X2Above, GH4X2Max, G.GetLocalSize().Y * G.Scale, *FString::Join(Ns, TEXT(" ")));
		}
		GH4X2N[0] = GH4X2N[1] = 0; GH4X2Names.Reset(); GH4X2Max = 0.f;
		GH4X2Collect = (Nw - GH4X2LogT >= 10.0);   // 🔴 直し 3: 次のフレームが記録を出すフレームなら名前を集める
	}   // 🔴 HUD4d（計器）   // 🔴 HUD4 段 C: 3 段目 = R のストアの画面（リスポーン待ちの字より上）
	// 🔴 HUD4b 段 G 直し 10（計器）: 枚に HUD の時計を刻む（xgear.CCHudStamp 1 のときだけ・既定 0 = 描かない）。
	//    撮影の遅れがランごとに違い（0〜0.5 秒）、段 G の批評で 4 回時刻を読み違えた = 枚そのものから時刻を読む。
	//    左下の 26 升（8 画素）: 頭の 2 つ = 白と黒の見本 / 次の 24 = GetRealTimeSeconds のミリ秒の下 24 ビット（下位から・白 = 1）。HUD の一覧の外 = 乱れ・ぼかし・閃きの上
	if (XGearCCCfg::HudStamp() != 0 && GetWorld())
	{
		const uint32 Ms = uint32(FMath::Max(0.0, double(GetWorld()->GetRealTimeSeconds())) * 1000.0) & 0xFFFFFFu;
		const float InvS = 1.f / FMath::Max(0.01f, G.Scale), Bs = 8.f, Yb = G.GetLocalSize().Y * G.Scale - 44.f;
		const FSlateBrush* Wb = FCoreStyle::Get().GetBrush("WhiteBrush");
		++L;
		for (int32 i = 0; i < 26; ++i)
		{
			const bool bOn = (i == 0) || (i >= 2 && ((Ms >> (i - 2)) & 1u) != 0);
			FSlateDrawElement::MakeBox(Out, L, G.ToPaintGeometry(FVector2f(Bs * InvS, Bs * InvS), FSlateLayoutTransform(FVector2f((4.f + Bs * float(i)) * InvS, Yb * InvS))), Wb, ESlateDrawEffect::None, bOn ? FLinearColor::White : FLinearColor::Black);
		}
	}
#if !UE_BUILD_SHIPPING
	// 🔴 VFX の外しの回（確認部屋 ②・製品の版には無い）: 番号と名前を画面に 1 行出す（xgear.CCDemoLabel）。HUD の一覧の外 = 空なら 1 画素も描かない = HUD の画素の基準に写らない
	if (!GXGearCCDemoLabel.IsEmpty())
	{
		const FVector2f Vp = FVector2f(G.GetLocalSize());
		const float PxD = Vp.Y * 0.034f, Pad = PxD * 0.45f;
		const FSlateFontInfo Fd = FCoreStyle::GetDefaultFontStyle("Bold", FMath::Max(8, FMath::RoundToInt(PxD * 0.75f)));   // 日本語が出る、エンジンの既定の書体（HUD の書体には日本語が無い）
		const FVector2D Wd = FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(GXGearCCDemoLabel, Fd, 1.f);
		const FVector2f P0((Vp.X - float(Wd.X)) * 0.5f, Vp.Y * FMath::Clamp(GXGearCCDemoLabelY, 0.02f, 0.95f));
		++L;
		FSlateDrawElement::MakeBox(Out, L, G.ToPaintGeometry(FVector2f(float(Wd.X) + Pad * 2.f, float(Wd.Y) + Pad), FSlateLayoutTransform(FVector2f(P0.X - Pad, P0.Y - Pad * 0.5f))), FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, FLinearColor(0.f, 0.f, 0.01f, 0.72f));
		++L;
		FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(P0)), GXGearCCDemoLabel, Fd, ESlateDrawEffect::None, FLinearColor::White);
	}
#endif
	return L;
}

// ════ 🔴 HUD4h 計器 2（製品では無い）: 画素の基準の陰性対照 = 四角の中の部品を横へずらす ════
#if !UE_BUILD_SHIPPING
static float GXGearCCHudAuditShiftPx = 0.f, GXGearCCHudAuditShiftX0 = 0.f, GXGearCCHudAuditShiftY0 = 0.f, GXGearCCHudAuditShiftX1 = 0.f, GXGearCCHudAuditShiftY1 = 0.f;
static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftPx(TEXT("xgear.CCHudAuditShiftPx"), GXGearCCHudAuditShiftPx, TEXT("CC HUD4h（計器）: HUD の画素の基準の陰性対照 = 四角（xgear.CCHudAuditShiftX0・Y0・X1・Y1 = 画面の画素）の中にまるごと入る HUD の部品を横へこの画素だけずらす（既定 0 = 何もしない・製品では無い）"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftX0(TEXT("xgear.CCHudAuditShiftX0"), GXGearCCHudAuditShiftX0, TEXT("CC HUD4h（計器）: ずらす四角の左"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftY0(TEXT("xgear.CCHudAuditShiftY0"), GXGearCCHudAuditShiftY0, TEXT("CC HUD4h（計器）: ずらす四角の上"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftX1(TEXT("xgear.CCHudAuditShiftX1"), GXGearCCHudAuditShiftX1, TEXT("CC HUD4h（計器）: ずらす四角の右"), ECVF_Cheat);
static FAutoConsoleVariableRef CVarXGearCCHudAuditShiftY1(TEXT("xgear.CCHudAuditShiftY1"), GXGearCCHudAuditShiftY1, TEXT("CC HUD4h（計器）: ずらす四角の下"), ECVF_Cheat);
static void XGearCCHudAuditShift(FXGearCCHudList& Li, const FXGearCCHudList* Key)
{
	const float X0 = GXGearCCHudAuditShiftX0, Y0 = GXGearCCHudAuditShiftY0, X1 = GXGearCCHudAuditShiftX1, Y1 = GXGearCCHudAuditShiftY1, Dx = GXGearCCHudAuditShiftPx;
	auto In = [&](const FVector2f& P) { return P.X >= X0 && P.X <= X1 && P.Y >= Y0 && P.Y <= Y1; };
	int32 Np = 0, Nl = 0, Nt = 0, Ny = 0;
	for (TArray<FXGearCCHudPlate>* Arr : { &Li.Plates, &Li.Over }) { for (FXGearCCHudPlate& P : *Arr) { if (P.Size.X > 0.f && In(P.Pos) && In(P.Pos + P.Size)) { P.Pos.X += Dx; ++Np; } } }
	for (FXGearCCHudLine& Ln : Li.Lines) { if (In(Ln.A) && In(Ln.B)) { Ln.A.X += Dx; Ln.B.X += Dx; ++Nl; } }
	for (FXGearCCHudText& T : Li.Texts) { if (In(T.Pos)) { T.Pos.X += Dx; ++Nt; } }
	for (FXGearCCHudPoly& Po : Li.Polys)
	{
		bool bAll = Po.Pts.Num() > 0;
		for (const FVector2f& Q : Po.Pts) { bAll = bAll && In(Q); }
		if (bAll) { for (FVector2f& Q : Po.Pts) { Q.X += Dx; } ++Ny; }
	}
	// 証人: 層ごとに、ずらした数か四角が変わった時だけ 1 行
	static TMap<const FXGearCCHudList*, uint32> Last;
	const uint32 Sig = HashCombine(HashCombine(GetTypeHash(X0 + 7.f * Y0), GetTypeHash(X1 + 13.f * Y1 + 31.f * Dx)), uint32(Np * 1000003 + Nl * 10007 + Nt * 101 + Ny));
	uint32& Ls = Last.FindOrAdd(Key);
	if (Ls != Sig) { Ls = Sig; if (Np + Nl + Nt + Ny > 0) { UE_LOG(LogTemp, Warning, TEXT("[CC-HUD-AUDIT] ずらした: 板 %d・線 %d・字 %d・折れ線 %d（四角 %.0f, %.0f 〜 %.0f, %.0f・横へ %+.1f px）"), Np, Nl, Nt, Ny, X0, Y0, X1, Y1, Dx); } }
}
#endif
int32 UXGearCCHudWidget::PaintList(const FXGearCCHudList& LiIn, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const
{
	XGearCCFrameRec::FScope RecSc(TEXT("hud_paint"));   // LOAD1（計器 2）
#if !UE_BUILD_SHIPPING
	FXGearCCHudList AuditCopy;
	const bool bAuditShift = GXGearCCHudAuditShiftPx != 0.f;
	if (bAuditShift) { AuditCopy = LiIn; XGearCCHudAuditShift(AuditCopy, &LiIn); }
	const FXGearCCHudList& Li = bAuditShift ? AuditCopy : LiIn;
#else
	const FXGearCCHudList& Li = LiIn;
#endif
	const float Inv = 1.f / FMath::Max(0.01f, G.Scale);   // 画素 → このウィジェットの座標
	// ---- 板と部品（順に 1 層ずつ = 重なりの順を保つ）----
	L = PaintPlates(Li.Plates, G, Out, L, NPlate, NIcon, NSkill, NGlassP);
	// ---- 折れ線（地図の道）----
	++L;
	for (const FXGearCCHudPoly& Pl : Li.Polys)
	{
		if (Pl.Pts.Num() < 2) { continue; }
		TArray<FVector2f> Pts;
		Pts.Reserve(Pl.Pts.Num());
		for (const FVector2f& Q : Pl.Pts) { Pts.Add(FVector2f(Q.X * Inv, Q.Y * Inv)); }
		FSlateDrawElement::MakeLines(Out, L, G.ToPaintGeometry(), Pts, ESlateDrawEffect::None, Pl.Col, true, FMath::Max(1.f, Pl.Th * Inv));
	}
	// ---- 線 ----（影つきの線の影 = 1 つ下の層 → 色の線 = その上の層。xgear.CCHudLineUnder 0 = 前 = 全部が同じ層）
	++L;
	if (GXGearCCHudLineUnder != 0)
	{
		bool bAny = false;
		for (const FXGearCCHudLine& Ln : Li.Lines)
		{
			if (!Ln.bUnder) { continue; }
			TArray<FVector2f> Pts;
			Pts.Add(FVector2f(Ln.A.X * Inv, Ln.A.Y * Inv));
			Pts.Add(FVector2f(Ln.B.X * Inv, Ln.B.Y * Inv));
			FSlateDrawElement::MakeLines(Out, L, G.ToPaintGeometry(), Pts, ESlateDrawEffect::None, Ln.Col, true, FMath::Max(1.f, Ln.Th * Inv));
			bAny = true;
		}
		if (bAny) { ++L; }
	}
	for (const FXGearCCHudLine& Ln : Li.Lines)
	{
		if (GXGearCCHudLineUnder != 0 && Ln.bUnder) { continue; }
		TArray<FVector2f> Pts;
		Pts.Add(FVector2f(Ln.A.X * Inv, Ln.A.Y * Inv));
		Pts.Add(FVector2f(Ln.B.X * Inv, Ln.B.Y * Inv));
		FSlateDrawElement::MakeLines(Out, L, G.ToPaintGeometry(), Pts, ESlateDrawEffect::None, Ln.Col, true, FMath::Max(1.f, Ln.Th * Inv));
	}
	// ---- β P2: 線の上の板（地図の印・世界に付く撃破の印）----
	if (Li.Over.Num() > 0) { L = PaintPlates(Li.Over, G, Out, L, NPlate, NIcon, NSkill, NGlassP); }
	LastScr = FVector2f(G.GetLocalSize().X * G.Scale, G.GetLocalSize().Y * G.Scale);   // 🔴 HUD4: 次のフレームの材の画面の大きさ（変わった時だけ書き直す）
	// ---- 字（暗い縁つき）----
	++L;
	if (FSlateApplication::IsInitialized() && FSlateApplication::Get().GetRenderer())
	{
		const TSharedRef<FSlateFontMeasure> Fm = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
		// 🔴 HUD4b 段 G 直し 11: 字の横の帯だけを描く（妨害の裂け = ClipY1 > ClipY0）。帯の外は描かない = 3 本に裂いた字を別々にずらせる
		struct FTextClip
		{
			FSlateWindowElementList& O; bool b;
			FTextClip(FSlateWindowElementList& InO, const FGeometry& Gm, const FXGearCCHudText& Tt, float Iv) : O(InO), b(Tt.ClipY1 > Tt.ClipY0 || Tt.ClipX1 > 0.f)
			{
				if (!b) { return; }
				const bool bY = Tt.ClipY1 > Tt.ClipY0;   // 🔴 HUD4f: 横の切り抜き（ClipX1）も = 縦は帯が無ければ全部
				const double Y0 = bY ? double(Tt.ClipY0 * Iv) : 0.0, Y1 = bY ? double(Tt.ClipY1 * Iv) : double(Gm.GetLocalSize().Y), X1 = (Tt.ClipX1 > 0.f) ? double(Tt.ClipX1 * Iv) : double(Gm.GetLocalSize().X);
				const FVector2D A = Gm.LocalToAbsolute(FVector2D(0.0, Y0)), B = Gm.LocalToAbsolute(FVector2D(X1, Y1));
				O.PushClip(FSlateClippingZone(FSlateRect(float(A.X), float(A.Y), float(B.X), float(B.Y))));
			}
			~FTextClip() { if (b) { O.PopClip(); } }
		};
		// p228: 名札の字（Face 1 = 細い書体）= 1 画素の暗い縁 + 影（1 画素ずらした暗い字を 1 層下に）。太い縁は細い線を呑むので 1 画素まで
		bool bAnyName = false;
		for (const FXGearCCHudText& T : Li.Texts)
		{
			if (T.Face != 1 || T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
			const FTextClip Tcl(Out, G, T, Inv);
			const float PxS = T.Px * Inv;
			const float DyS = XGearCCCfg::HudFaceDy(GFontSet, 1) * PxS;   // 字の縦の位置を書体 A にそろえる
			const FSlateFontInfo FiS = FontOf(PxS, 0, 1);
			float Xs = T.Pos.X * Inv;
			if (T.Align != 0)
			{
				const float WdS = float(Fm->Measure(T.S, FiS, 1.f).X);
				Xs -= (T.Align == 1) ? WdS * 0.5f : WdS;
			}
			FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xs + 1.f * Inv, T.Pos.Y * Inv + 1.f * Inv + DyS))), T.S, FiS, ESlateDrawEffect::None,
										FLinearColor(0.f, 0.f, 0.01f, 0.8f * T.Col.A));
			bAnyName = true;
		}
		if (bAnyName) { ++L; }
		for (const FXGearCCHudText& T : Li.Texts)
		{
			if (T.S.IsEmpty() || T.Col.A <= 0.01f) { continue; }
			const FTextClip Tcl(Out, G, T, Inv);
			const float PxL = T.Px * Inv;
			FSlateFontInfo Fi = FontOf(PxL, T.bNoEdge ? 0 : ((T.bSmall && XGearCCCfg::Hud4SmallEdge() != 0) ? 2 : ((T.Face == 1) ? 1 : (PxL >= 22.f ? 2 : 1))), T.Face);   // 🔴 HUD4b 段 F 直し 6: 小さい字 = 縁取り 2 画素
			Fi.LetterSpacing = (T.Face < 2 || T.Face >= 4) ? int32(T.Track * 1000.f) : 0;   // 🔴 HUD4: 字間（数字の升の字には掛けない）
			const float Dy = XGearCCCfg::HudFaceDy(GFontSet, T.Face) * PxL;   // 🔴 2026-11-25: 字の縦の位置を書体 A（Tomorrow）にそろえる（Kanit は 0.15 字ぶん下にある）
			// 🔴 HUD4b 段 G 直し 13: 字間は 1 字ずつ置く（MakeText は LetterSpacing を描きに使わない）= 段 G の字（bTrackChar）か xgear.CCHudTrackAll 1
			const bool bPerChar = (T.bTrackChar || XGearCCCfg::HudTrackAll() != 0) && (T.Face < 2 || T.Face >= 4) && FMath::Abs(T.Track) > 0.001f && T.S.Len() > 1;   // 🔴 HUD4c 直し 4: 題字（4）も
			auto RunW = [&](const FSlateFontInfo& Fx) { FSlateFontInfo F1 = Fx; F1.LetterSpacing = 0; float Wr = 0.f; for (int32 i = 0; i < T.S.Len(); ++i) { Wr += float(Fm->Measure(FString(1, &T.S[i]), F1, 1.f).X); } return Wr + T.Track * PxL * float(T.S.Len() - 1); };
			auto DrawRun = [&](float Xs, const FSlateFontInfo& Fx, const FLinearColor& Cx)
			{
				if (!bPerChar) { FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xs, T.Pos.Y * Inv + Dy))), T.S, Fx, ESlateDrawEffect::None, Cx); return; }
				FSlateFontInfo F1 = Fx; F1.LetterSpacing = 0;
				float Xc = Xs;
				for (int32 i = 0; i < T.S.Len(); ++i)
				{
					const FString Ch(1, &T.S[i]);
					FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xc, T.Pos.Y * Inv + Dy))), Ch, F1, ESlateDrawEffect::None, Cx);
					Xc += float(Fm->Measure(Ch, F1, 1.f).X) + T.Track * PxL;
				}
			};
			if (T.Face >= 2 && T.Face <= 3)   // 🔴 HUD4b 段 G 直し 3: 4 = 題字（字詰めのまま 1 つの字列で描く）
			{
				// 🔴 β P2（§5u-2）: 数字の字 = 桁は同じ幅の升（候補の 3 書体とも数字の幅がそろわない = 時計や点が桁で揺れる・Slate は等幅の数字の機能を選べない）
				TArray<float> Adv, Ink;
				const float Tot = DigitLayout(Fm, T.S, FontOf(PxL, 0, T.Face), &Adv, &Ink);
				float X0 = T.Pos.X * Inv - ((T.Align == 1) ? Tot * 0.5f : (T.Align == 2 ? Tot : 0.f));
				for (int32 i = 0; i < T.S.Len(); ++i)
				{
					const TCHAR C = T.S[i];
					const float Xc = IsDigit(C) ? X0 + (Adv[i] - Ink[i]) * 0.5f : X0;   // 升の真ん中に置く
					FSlateDrawElement::MakeText(Out, L, G.ToPaintGeometry(FSlateLayoutTransform(FVector2f(Xc, T.Pos.Y * Inv + Dy))), FString(1, &C), Fi, ESlateDrawEffect::None, T.Col);
					X0 += Adv[i];
				}
				continue;
			}
			float X = T.Pos.X * Inv;
			if (T.Align != 0)
			{
				FSlateFontInfo Fa = FontOf(PxL, 0, T.Face);
				Fa.LetterSpacing = Fi.LetterSpacing;
				const float Wd = bPerChar ? RunW(Fa) : float(Fm->Measure(T.S, Fa, 1.f).X);
				X -= (T.Align == 1) ? Wd * 0.5f : Wd;
			}
			FLinearColor Tc = T.Col;
			if (T.Hollow > 0.01f)   // 🔴 HUD4b 段 G 直し 7: 輪郭だけの字 = 字の色の 1 画素の縁 + 中の塗りを薄く（塗りの不透明度を縁と分ける）
			{
				Fi.OutlineSettings = FFontOutlineSettings(2, T.Col);   // 🔴 直し 8: 輪郭 2 px（1 px は見えなかった）
				Fi.OutlineSettings.bSeparateFillAlpha = true;
				Tc.A = T.Col.A * FMath::Max(0.22f, 1.f - FMath::Clamp(T.Hollow, 0.f, 1.f));   // 🔴 直し 10: 塗り 0 = Slate が不透明度 0 の字を捨てる = 輪郭も出なかった → 塗り 22 % を残す
			}
			DrawRun(X, Fi, Tc);
			if (T.bBold)   // 🔴 HUD4b 段 G 直し 2: 太らせる = 同じ字を字の色の 1 画素の縁取りでもう 1 回（暗い縁は外側の 1 画素が残る）
			{
				FSlateFontInfo Fb = Fi;
				Fb.OutlineSettings = FFontOutlineSettings(1, T.Col);
				DrawRun(X, Fb, T.Col);
			}
		}
	}
	return L;
}
