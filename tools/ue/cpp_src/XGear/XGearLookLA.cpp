// XGearLookLA.cpp — 🔴 L-A（docs/80 の一斉適用・部品ごとに xgear.LA のビットで切れる）。説明は XGearLookLA.h
#include "XGearLookLA.h"
#include "XGearLookLB.h"          // L-B ビット 32: ブルームの閾値と強さ（芯に合わせる）

#include "XGearCCBoard.h"         // 🔴 HUD4l: 盤面の表（クライアントにも在る）= 網のクライアントのモード
#include "XGearCCProbe.h"         // 🔴 DIST1: 旗 XGEAR_WITH_PROBE（配る版 = 0 = 測る口を外す）
#include "XGearCCGameMode.h"
#include "XGearF1GameMode.h"
#include "XGearTuning.h"
#include "Camera/CameraComponent.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/Scene.h"
#include "Engine/Texture.h"
#include "Engine/Engine.h"         // 🔴 HUD4l: GEngine->Exec（クライアントの描き方）
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"

using namespace XGearTuning;

extern int32 GXGearLookTitlePin;   // XGearLook.cpp: TITLE の凍結（§24）の間 1
extern int32 GXGearHighQuality;    // XGearGameMode.cpp: v13 の描画品質（0 = 軽い描き方 = 既定）

// 🔴 DIST1（Ric 2026-12-19・docs/78 §5z-60）[配る版で閉じた口]: xgear.LA・xgear.LAParam・xgear.LASeq・xgear.LASeqSec・xgear.LASeqStart・xgear.LAClient は、
//    配る版（ビルドの旗 XGEAR_WITH_PROBE = 0 = 製品の版の既定）では口ごと外す = 値は既定に固定（LA −1 = 全部・LAParam 空・LASeq 空・LAClient 3）。
//    ini・起動の引数・命令のどれからも替わらない（口の名前の字も exe に入らない = 梱包の中身のゲート (a) が数える）。開発の版・測る版（旗 1）は今のまま。
//    理由（§5z-60）: 旗の無い口は配る版でも ini で 0 にでき、その人の画が Lumen の映り込み・色の仕上げ無しに戻る（公平の線）。
#if XGEAR_WITH_PROBE
static int32 GXGearLA = -1;
static FAutoConsoleVariableRef CVarXGearLA(TEXT("xgear.LA"), GXGearLA,
	TEXT("L-A（docs/80・参照動画の見え）の部品のビット: 1 後処理 / 2 LUT / 4 床 / 8 材 / 16 挙動 / 32 VFX / 64 遠景と霧 / 128 空と太陽 / 256 コア。"
	     "-1 = 既定（全部 = 511）/ 0 = L-A の前の見え。切った部品だけが前に戻る（盤面 B と PRISMFALL に掛かる・盤面 A と TITLE には掛からない）"));
static FString GXGearLAParam;
static FAutoConsoleVariableRef CVarXGearLAParam(TEXT("xgear.LAParam"), GXGearLAParam,
	TEXT("L-A の値の上書き（測る・振る用）: \"名前=値:名前=値\"（例 SunEl=8:ExpEV=0.6:Bloom=2.5）。空 = XGearTuning.h の LA の値"));

// 🔴 前後を同じランで撮る口（PRISMFALL の走行の框 = 世界が動く = 1 枚ずつ交互に撮り、分布で比べる）
static FString GXGearLASeq;
static FAutoConsoleVariableRef CVarXGearLASeq(TEXT("xgear.LASeq"), GXGearLASeq,
	TEXT("L-A の前後を同じランで交互に撮る: \"0:511\" のように xgear.LA の値を xgear.LASeqSec 秒ごとに切り替える（起動からの実秒・xgear.LASeqStart 秒から）。空 = 使わない"));
static float GXGearLASeqSec = 2.f;
static FAutoConsoleVariableRef CVarXGearLASeqSec(TEXT("xgear.LASeqSec"), GXGearLASeqSec, TEXT("xgear.LASeq の 1 段の秒数（既定 2）"));
static float GXGearLASeqStart = 0.f;
static FAutoConsoleVariableRef CVarXGearLASeqStart(TEXT("xgear.LASeqStart"), GXGearLASeqStart, TEXT("xgear.LASeq を始める秒（起動からの実秒）"));
// 🔴 HUD4l（Ric 2026-12-19・docs/78 §5z-59「そろえる」）: 網のクライアント（規則の側 = GameMode が居ない世界）のモードを、盤面の表（UXGearCCBoard）に聞く。
//    前 = GameMode に聞いていた = クライアントでは必ず「掛けない」（彩度 1.00・ブルーム 0.68・LUT 無し・挙動のビット 16 も切れていた = HUD4k §2b）
static int32 GXGearLAClient = 3;
static FAutoConsoleVariableRef CVarXGearLAClient(TEXT("xgear.LAClient"), GXGearLAClient,
	TEXT("HUD4l: 網のクライアントの見えを確認部屋にそろえる（ビット）。1 = L-A のモードを盤面の表に聞く（色の仕上げ・挙動）/ 2 = v13 の軽い描き方（Lumen の光の回り込みと映り込みを切る = GameMode が置く物）。"
	     "既定 3 / 0 = 前の作り。見た目だけ（クライアントの世界でだけ効く）"));
#else
static const int32 GXGearLA = -1;          // [配る版で閉じた口] xgear.LA
static const FString GXGearLAParam;        // [配る版で閉じた口] xgear.LAParam（空 = XGearTuning.h の LA の値）
static const int32 GXGearLAClient = 3;     // [配る版で閉じた口] xgear.LAClient（色の仕上げ + 軽い描き方）
#endif

namespace
{
	int32 GGen = 0;
	double GSeqT0 = -1.0;
	int32 GSeqIdx = -1;
	int32 GLastBits = -999;
	FString GLastParam = TEXT("<init>");
	TMap<FString, float> GParams;
	int32 GLoggedGen = -1;
	int32 GLastModeSeen = -1;   // 🔴 HUD4l: モードが替わったら読み戻しの行を出し直す
	TWeakObjectPtr<UWorld> GLastWorldSeen;   // 🔴 DIST1 3f: 世界が替わったら（-XGearJoin でサーバーへ入った = 起動の世界と同じ CC のモード）読み戻しを出し直す
	float GTurbo = 0.f;
	double GTurboAt = -1.0;
	double GLogAt = -1.0;

	void ParseParams()
	{
		GParams.Reset();
		static const TCHAR* Delims[] = { TEXT(":"), TEXT(","), TEXT(" ") };
		TArray<FString> Kv;
		GXGearLAParam.ParseIntoArray(Kv, Delims, 3, true);
		for (const FString& E : Kv)
		{
			FString K, V;
			if (E.Split(TEXT("="), &K, &V)) { GParams.Add(K.TrimStartAndEnd(), FCString::Atof(*V)); }
		}
	}

	UTexture* LutFor(XGearLookLA::EMode M)
	{
		// 🔴 DIST1 3f（製品の版のクライアントを -XGearJoin で網に入れて見つけた）: 前は弱い参照 + 「1 回だけ読む」の旗 = 起動の世界（タイトル）で読んだ表は、
		//    サーバーへ入る移動で前の世界が片付くとゴミ集めで消え、二度と読まれなかった（クライアントの読み戻し「LUT 無し」・確認部屋「T_LA_LUT_CC（0.80）」）。
		//    URL で入る開発の版のクライアントは起動の世界が無い = 出なかった。→ 読めた表は根に付ける（AddToRoot・256 × 16 の小さな絵 3 枚）= 世界をまたいでも消えない
		//    （静的な強い参照は使わない = 終わりの C の後始末で物の仕組みが片付いた後に外そうとする）
		static TWeakObjectPtr<UTexture> Cc, Pf, Id;
		auto Keep = [](UTexture* T) { if (T && !T->IsRooted()) { T->AddToRoot(); } return T; };
		static bool bTriedCc = false, bTriedPf = false, bTriedId = false;
		// 🔴 陰性対照: xgear.LAParam LutId=1 = 恒等の LUT（掛けても画素が変わらないこと = LUT の経路が色を動かしていない）
		if (M != XGearLookLA::EMode::None && XGearLookLA::P(TEXT("LutId"), 0.f) > 0.5f)
		{
			if (!bTriedId) { bTriedId = true; Id = Keep(LoadObject<UTexture>(nullptr, TEXT("/Game/XGear/Look/T_LA_LUT_ID.T_LA_LUT_ID"))); }
			return Id.Get();
		}
		if (M == XGearLookLA::EMode::CC)
		{
			if (!bTriedCc) { bTriedCc = true; Cc = Keep(LoadObject<UTexture>(nullptr, TEXT("/Game/XGear/Look/T_LA_LUT_CC.T_LA_LUT_CC"))); }
			return Cc.Get();
		}
		if (M == XGearLookLA::EMode::PF)
		{
			if (!bTriedPf) { bTriedPf = true; Pf = Keep(LoadObject<UTexture>(nullptr, TEXT("/Game/XGear/Look/T_LA_LUT_PF.T_LA_LUT_PF"))); }
			return Pf.Get();
		}
		return nullptr;
	}

	const TCHAR* ModeName(XGearLookLA::EMode M)
	{
		return M == XGearLookLA::EMode::CC ? TEXT("CC 盤面 B") : M == XGearLookLA::EMode::PF ? TEXT("PRISMFALL") : TEXT("掛けない");
	}
}

int32 XGearLookLA::Bits() { return GXGearLA < 0 ? LA::DefaultBits : GXGearLA; }
bool XGearLookLA::On(int32 Bit) { return (Bits() & Bit) != 0; }

XGearLookLA::EMode XGearLookLA::Mode(const UWorld* W)
{
	if (!W) { return EMode::None; }
	if (AXGearCCGameMode* G = AXGearCCGameMode::Get(W)) { return G->IsKitBoard() ? EMode::CC : EMode::None; }
	if (Cast<AXGearF1GameMode>(W->GetAuthGameMode())) { return GXGearLookTitlePin != 0 ? EMode::None : EMode::PF; }
	// 🔴 HUD4l: 網のクライアント = GameMode が居ない。盤面の表（世界の部品・サーバーにもクライアントにも在る・GameMode::IsKitBoard と同じ表）に聞く。
	//    クライアントで表を最初に読むのは AXGearCCGameState の BeginPlay（盤面の見えも最初の Tick で読む）= 読まれる前は前と同じ「掛けない」（監査 hud4l 注 5 で直した字）
	if ((GXGearLAClient & 1) != 0 && W->GetNetMode() == NM_Client)
	{
		if (const UXGearCCBoard* Bk = UXGearCCBoard::Get(W)) { if (Bk->bLayoutLoaded && Bk->IsKitBoard()) { return EMode::CC; } }
	}
	return EMode::None;
}

bool XGearLookLA::OnFor(const UWorld* W, int32 Bit) { return Mode(W) != EMode::None && On(Bit); }

float XGearLookLA::P(const TCHAR* Name, float Default)
{
	if (const float* V = GParams.Find(FString(Name))) { return *V; }
	return Default;
}

int32 XGearLookLA::Generation() { return GGen; }

void XGearLookLA::NoteTurbo(float T01) { GTurbo = FMath::Clamp(T01, 0.f, 1.f); GTurboAt = FPlatformTime::Seconds(); }
float XGearLookLA::Turbo() { return (GTurboAt > 0.0 && FPlatformTime::Seconds() - GTurboAt < 0.5) ? GTurbo : 0.f; }

bool XGearLookLA::WantsPP() { return On(Post) || On(Lut); }

FString XGearLookLA::Describe()
{
	const int32 B = Bits();
	auto Bt = [&](int32 b) { return (B & b) ? TEXT("入") : TEXT("切"); };
	return FString::Printf(TEXT("xgear.LA %d（後処理 %s・LUT %s・床 %s・材 %s・挙動 %s・VFX %s・遠景と霧 %s・空と太陽 %s・コア %s）・LAParam '%s'"),
	                       B, Bt(Post), Bt(Lut), Bt(Floor), Bt(Mat), Bt(Motion), Bt(Vfx), Bt(Far), Bt(Sky), Bt(Core), *GXGearLAParam);
}

void XGearLookLA::ApplyCameraPP(FPostProcessSettings& S, UWorld* W)
{
	const EMode M = Mode(W);
	const bool bPost = M != EMode::None && On(Post);
	const bool bLut = M != EMode::None && On(Lut);
	// 🔴 露出はここで持たない: CC = 盤面の手動露出の PPV に足す（AXGearCCGameMode::ApplyKitLook = xgear.CCKitEV と同じ口）/ PF = 触らない（今の暗さのまま）
	if (bPost && M == EMode::CC)
	{
		S.bOverride_FilmSlope = true;      S.FilmSlope = P(TEXT("FilmSlope"), LA::CC::FilmSlope);
		S.bOverride_FilmToe = true;        S.FilmToe = P(TEXT("FilmToe"), LA::CC::FilmToe);
		S.bOverride_FilmShoulder = true;   S.FilmShoulder = P(TEXT("FilmShoulder"), LA::CC::FilmShoulder);
		S.bOverride_FilmBlackClip = true;  S.FilmBlackClip = LA::CC::FilmBlackClip;
		S.bOverride_FilmWhiteClip = true;  S.FilmWhiteClip = LA::CC::FilmWhiteClip;
		const float Sat = P(TEXT("Sat"), LA::CC::Saturation);
		S.bOverride_ColorSaturation = true; S.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f);
		const float Con = P(TEXT("Contrast"), LA::CC::Contrast);
		S.bOverride_ColorContrast = true;   S.ColorContrast = FVector4(Con, Con, Con, 1.f);
		S.bOverride_ColorGainShadows = true; S.ColorGainShadows = FVector4(LA::CC::ShadowGainR, LA::CC::ShadowGainG, LA::CC::ShadowGainB, 1.f);
		S.bOverride_ColorSaturationHighlights = true; S.ColorSaturationHighlights = FVector4(LA::CC::HighlightSat, LA::CC::HighlightSat, LA::CC::HighlightSat, 1.f);
		S.bOverride_BloomIntensity = true; S.BloomIntensity = P(TEXT("Bloom"), LA::CC::BloomIntensity);
		S.bOverride_BloomThreshold = true; S.BloomThreshold = P(TEXT("BloomTh"), LA::CC::BloomThreshold);
		S.bOverride_BloomSizeScale = true; S.BloomSizeScale = P(TEXT("BloomSize"), LA::CC::BloomSizeScale);
		// 🔴 L-B ビット 32（発光 = 芯と減衰）: ブルームの閾値・強さを芯に合わせる（−1 = L-A の値のまま）
		if (XGearLookLB::On(XGearLookLB::Emis))
		{
			const float BT = XGearLookLB::P(TEXT("BloomTh"), XGearTuning::LB::CC::BloomThreshold);
			const float BI = XGearLookLB::P(TEXT("Bloom"), XGearTuning::LB::CC::BloomIntensity);
			if (BT >= 0.f) { S.BloomThreshold = BT; }
			if (BI >= 0.f) { S.BloomIntensity = BI; }
		}
		const float T5 = LA::CC::Bloom5Tint, T6 = LA::CC::Bloom6Tint;
		S.bOverride_Bloom5Tint = true;     S.Bloom5Tint = FLinearColor(T5, T5, T5);
		S.bOverride_Bloom6Tint = true;     S.Bloom6Tint = FLinearColor(T6, T6, T6);
		S.bOverride_VignetteIntensity = true; S.VignetteIntensity = P(TEXT("Vignette"), LA::CC::Vignette);
		S.bOverride_SceneFringeIntensity = true; S.SceneFringeIntensity = LA::CC::Fringe;
		// 動きのぼけ: 通常 0.3・速さに連れて 0.6 へ（ビット 16 = 挙動が入っているときだけ）
		S.bOverride_MotionBlurAmount = true;
		S.MotionBlurAmount = LA::CC::MotionBlur + (On(Motion) ? (LA::CC::MotionBlurTurbo - LA::CC::MotionBlur) * Turbo() : 0.f);
		// 🔴 反射 = SSR（Lumen は全モードで切ってある = v13 の性能の裁定 r.Lumen.Reflections.Allow 0 → Lumen を選んでも SSR に落ちる）。明示し、粗さの上限を docs/80 §6.4 へ
		S.bOverride_ReflectionMethod = true; S.ReflectionMethod = EReflectionMethod::ScreenSpace;
		S.bOverride_ScreenSpaceReflectionMaxRoughness = true; S.ScreenSpaceReflectionMaxRoughness = P(TEXT("SSRRough"), LA::CC::SSRMaxRough);
		// 🔴 v201 は全モードで SSR の強さを 30 に書く（PRISMFALL の液体の照り返しを消すため）。濡れた床の映り込みは SSR が効く場合もある = CC は 100 へ戻す。
		//    切ったときは外さない（v201 がこのフレームで先に書いた 30 のまま = L-A の前と同じ）
		S.bOverride_ScreenSpaceReflectionIntensity = true; S.ScreenSpaceReflectionIntensity = P(TEXT("SSR"), LA::CC::SSRIntensity);
	}
	else if (bPost && M == EMode::PF)
	{
		// 🔴 F-2 は今の暗さのまま = 露出・トーンカーブ・コントラストは触らない（v201 の値）。色付きの大きなブルーム・彩度・周辺減光・映り込みだけ
		const float Sat = P(TEXT("PFSat"), LA::PF::Saturation);
		S.bOverride_ColorSaturation = true; S.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f);
		if (LA::PF::BloomIntensity >= 0.f) { S.bOverride_BloomIntensity = true; S.BloomIntensity = LA::PF::BloomIntensity; }
		S.bOverride_BloomSizeScale = true; S.BloomSizeScale = P(TEXT("PFBloomSize"), LA::PF::BloomSizeScale);
		S.bOverride_Bloom5Tint = true;     S.Bloom5Tint = FLinearColor(LA::PF::Bloom5Tint, LA::PF::Bloom5Tint, LA::PF::Bloom5Tint);
		S.bOverride_Bloom6Tint = true;     S.Bloom6Tint = FLinearColor(LA::PF::Bloom6Tint, LA::PF::Bloom6Tint, LA::PF::Bloom6Tint);
		S.bOverride_VignetteIntensity = true; S.VignetteIntensity = LA::PF::Vignette;
		// L-A の CC だけが持つ項目は外す（モードが変わった世界で残さない）
		S.bOverride_BloomThreshold = false;
		S.bOverride_SceneFringeIntensity = false;
		S.bOverride_MotionBlurAmount = false;
		S.bOverride_ReflectionMethod = false;
		S.bOverride_ScreenSpaceReflectionMaxRoughness = false;
		S.bOverride_FilmBlackClip = false;
		S.bOverride_FilmWhiteClip = false;
		S.bOverride_ColorGainShadows = false;
		S.bOverride_ColorSaturationHighlights = false;
	}
	else
	{
		// 🔴 切った（または掛けない世界）: L-A だけが持つ項目の上書きを外す。v201 と同じ項目（トーンカーブ・彩度・コントラスト・ブルームの強さ）は、
		//    v201 がこのフレームで書いた値のまま（v201 は毎フレーム「上書きする / しない」を書く）
		S.bOverride_BloomThreshold = false;
		S.bOverride_BloomSizeScale = false;
		S.bOverride_Bloom5Tint = false;
		S.bOverride_Bloom6Tint = false;
		S.bOverride_VignetteIntensity = false;
		S.bOverride_SceneFringeIntensity = false;
		S.bOverride_MotionBlurAmount = false;
		S.bOverride_ReflectionMethod = false;
		S.bOverride_ScreenSpaceReflectionMaxRoughness = false;
		S.bOverride_FilmBlackClip = false;
		S.bOverride_FilmWhiteClip = false;
		S.bOverride_ColorGainShadows = false;
		S.bOverride_ColorSaturationHighlights = false;
	}
	UTexture* L = bLut ? LutFor(M) : nullptr;
	S.bOverride_ColorGradingLUT = L != nullptr;
	S.bOverride_ColorGradingIntensity = L != nullptr;
	if (L)
	{
		S.ColorGradingLUT = L;
		S.ColorGradingIntensity = P(TEXT("LutI"), M == EMode::CC ? LA::CC::LutIntensity : LA::PF::LutIntensity);
	}
}

void XGearLookLA::ApplyCameraPPStandalone(FPostProcessSettings& S, UWorld* W)
{
	// v201 と共有する項目（v201 は自機のカメラにしか書かない）= ここでは毎回外してから L-A に書かせる
	S.bOverride_FilmSlope = false;
	S.bOverride_FilmToe = false;
	S.bOverride_FilmShoulder = false;
	S.bOverride_ColorSaturation = false;
	S.bOverride_ColorContrast = false;
	S.bOverride_BloomIntensity = false;
	S.bOverride_ScreenSpaceReflectionIntensity = false;
	ApplyCameraPP(S, W);
}

void XGearLookLA::TickWorld(UWorld* W, float Dt)
{
	if (!W) { return; }
	// 🔴 HUD4l: 網のクライアントの描き方 = v13 の軽い描き方（AXGearGameMode::BeginPlay と同じ 2 つ）。GameMode はクライアントに居ない = 手の行で直に入る
	//    クライアントだけ Lumen が入ったまま描いていた（確認部屋と違う見え・重い）。ビット 2 を切った時は、最初に見た値へ戻す
	if (W->GetNetMode() == NM_Client && GEngine)
	{
		static IConsoleVariable* CvLd = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.DiffuseIndirect.Allow"));
		static IConsoleVariable* CvLr = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.Reflections.Allow"));
		static int32 OrigLd = -1, OrigLr = -1;
		if (CvLd && CvLr)
		{
			if (OrigLd < 0) { OrigLd = CvLd->GetInt(); OrigLr = CvLr->GetInt(); }
			const bool bLite = (GXGearLAClient & 2) != 0 && GXGearHighQuality == 0;
			const int32 WantLd = bLite ? 0 : OrigLd, WantLr = bLite ? 0 : OrigLr;
			if (CvLd->GetInt() != WantLd || CvLr->GetInt() != WantLr)
			{
				GEngine->Exec(W, *FString::Printf(TEXT("r.Lumen.DiffuseIndirect.Allow %d"), WantLd));
				GEngine->Exec(W, *FString::Printf(TEXT("r.Lumen.Reflections.Allow %d"), WantLr));
				UE_LOG(LogTemp, Warning, TEXT("[LA-CLIENT] 網のクライアントの描き方: r.Lumen.DiffuseIndirect.Allow → %d・r.Lumen.Reflections.Allow → %d（読み戻し %d・%d ｜ 最初の値 %d・%d ｜ xgear.LAClient %d・xgear.HighQuality %d）"),
				       WantLd, WantLr, CvLd->GetInt(), CvLr->GetInt(), OrigLd, OrigLr, GXGearLAClient, GXGearHighQuality);
			}
		}
	}
#if XGEAR_WITH_PROBE   // [配る版で閉じた口] xgear.LASeq（前後を同じランで撮る口 = 測る用）
	if (!GXGearLASeq.IsEmpty())
	{
		const double NowR = FPlatformTime::Seconds();
		if (GSeqT0 < 0.0) { GSeqT0 = NowR; }
		const double El = NowR - GSeqT0 - GXGearLASeqStart;
		TArray<FString> Vals;
		static const TCHAR* SeqDelims[] = { TEXT(":"), TEXT(";"), TEXT(","), TEXT(" ") };
		GXGearLASeq.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Vals, SeqDelims, 4, true);
		if (El >= 0.0 && Vals.Num() > 0)
		{
			const int32 Idx = int32(El / FMath::Max(0.25, double(GXGearLASeqSec)));
			if (Idx != GSeqIdx)
			{
				GSeqIdx = Idx;
				GXGearLA = FCString::Atoi(*Vals[Idx % Vals.Num()]);
				UE_LOG(LogTemp, Warning, TEXT("[LA-SEQ] 実秒 %.2f（起動から）→ xgear.LA %d（段 %d）"), NowR - GSeqT0, GXGearLA, Idx);
			}
		}
	}
#endif
	if (GLastBits != Bits() || GLastParam != GXGearLAParam)
	{
		GLastBits = Bits();
		GLastParam = GXGearLAParam;
		ParseParams();
		++GGen;
		GLogAt = FPlatformTime::Seconds() + 0.5;    // 次の数フレームで部品が配られてから読み戻す
	}
	if (GLastWorldSeen.Get() != W)
	{
		// 🔴 DIST1 3f: 世界が替わった = 読み戻しを出し直す（前 = モードの値が替わった時だけ = 起動の世界も入った先も「CC」だと、クライアントの世界の行が出なかった）
		GLastWorldSeen = W;
		GLoggedGen = -1;
		GLogAt = FPlatformTime::Seconds() + 1.0;
	}
	{
		// 🔴 HUD4l: モードが替わった（クライアントで盤面の表が読まれた・xgear.LAClient を替えた）= 読み戻しの行を出し直す
		const int32 ModeNow = int32(Mode(W));
		if (ModeNow != GLastModeSeen)
		{
			if (GLastModeSeen >= 0) { GLoggedGen = -1; GLogAt = FPlatformTime::Seconds() + 0.5; }
			GLastModeSeen = ModeNow;
		}
	}
	if (GLogAt > 0.0 && FPlatformTime::Seconds() >= GLogAt && GLoggedGen != GGen)
	{
		GLogAt = -1.0;
		GLoggedGen = GGen;
		const EMode M = Mode(W);
		{
			// 🔴 DIST1 3f: 自機のカメラがまだ無い（世界が立ったばかり）= 1 秒後にもう一度（読み戻しは自機のカメラから読む）
			const APlayerController* PC0 = W->GetFirstPlayerController();
			const APawn* Pw0 = PC0 ? PC0->GetPawn() : nullptr;
			if (!Pw0 || !Pw0->FindComponentByClass<UCameraComponent>()) { GLoggedGen = -1; GLogAt = FPlatformTime::Seconds() + 1.0; return; }
		}
		// 🔴 読み戻し = 自機のカメラの後処理から読む（書いたつもりで終えない）
		FString Rb = TEXT("カメラ無し");
		APlayerController* PC = W->GetFirstPlayerController();
		APawn* Pw = PC ? PC->GetPawn() : nullptr;
		if (UCameraComponent* Cam = Pw ? Pw->FindComponentByClass<UCameraComponent>() : nullptr)
		{
			const FPostProcessSettings& S = Cam->PostProcessSettings;
			Rb = FString::Printf(TEXT("重み %.2f ｜ 露出 %s%.2f ｜ トーン slope %s%.2f toe %s%.2f shoulder %s%.2f ｜ 彩度 %s%.2f ｜ ブルーム %s%.2f・閾値 %s%.2f・大きさ %s%.1f ｜ 周辺減光 %s%.2f ｜ 反射 %s%d・SSR の粗さの上限 %s%.2f・SSR の強さ %s%.0f ｜ LUT %s（%.2f）"),
				Cam->PostProcessBlendWeight,
				S.bOverride_AutoExposureBias ? TEXT("") : TEXT("(既)"), S.AutoExposureBias,
				S.bOverride_FilmSlope ? TEXT("") : TEXT("(既)"), S.FilmSlope, S.bOverride_FilmToe ? TEXT("") : TEXT("(既)"), S.FilmToe,
				S.bOverride_FilmShoulder ? TEXT("") : TEXT("(既)"), S.FilmShoulder,
				S.bOverride_ColorSaturation ? TEXT("") : TEXT("(既)"), S.ColorSaturation.X,
				S.bOverride_BloomIntensity ? TEXT("") : TEXT("(既)"), S.BloomIntensity, S.bOverride_BloomThreshold ? TEXT("") : TEXT("(既)"), S.BloomThreshold,
				S.bOverride_BloomSizeScale ? TEXT("") : TEXT("(既)"), S.BloomSizeScale,
				S.bOverride_VignetteIntensity ? TEXT("") : TEXT("(既)"), S.VignetteIntensity,
				S.bOverride_ReflectionMethod ? TEXT("") : TEXT("(既)"), int32(S.ReflectionMethod.GetValue()),
				S.bOverride_ScreenSpaceReflectionMaxRoughness ? TEXT("") : TEXT("(既)"), S.ScreenSpaceReflectionMaxRoughness,
				S.bOverride_ScreenSpaceReflectionIntensity ? TEXT("") : TEXT("(既)"), S.ScreenSpaceReflectionIntensity,
				S.bOverride_ColorGradingLUT && S.ColorGradingLUT ? *S.ColorGradingLUT->GetName() : TEXT("無し"), S.ColorGradingIntensity);
		}
		UE_LOG(LogTemp, Warning, TEXT("[LA] 世代 %d ｜ モード %s ｜ %s ｜ 自機のカメラの後処理（読み戻し）: %s ｜ LUT の資産 %s"),
		       GGen, ModeName(M), *Describe(), *Rb, LutFor(M) ? TEXT("在る") : TEXT("🔴 無い（content の 19 を回す）"));
#if XGEAR_WITH_PROBE
		// 🔴 DIST1 3f（計器 = 測る版だけ）: 製品の版は UE_LOG を持たない = 同じ読み戻しを probe.txt の F 行へ（網の形 client / 1 人 local）。
		//    今の Lumen の 2 つも並べる（HUD4l の 2 つ目の直し = 網のクライアントでも 0・0 か）
		if (XGearCCProbe::On())
		{
			const IConsoleVariable* CvLd = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.DiffuseIndirect.Allow"));
			const IConsoleVariable* CvLr = IConsoleManager::Get().FindConsoleVariable(TEXT("r.Lumen.Reflections.Allow"));
			XGearCCProbe::Fact(W->GetNetMode() == NM_Client ? TEXT("la_look_client") : TEXT("la_look_local"),
				FString::Printf(TEXT("世代 %d ｜ モード %s ｜ ビット %d ｜ Lumen の光の回り込み %d・映り込み %d ｜ %s"), GGen, ModeName(M), Bits(),
				                CvLd ? CvLd->GetInt() : -1, CvLr ? CvLr->GetInt() : -1, *Rb));
		}
#endif
	}
}
