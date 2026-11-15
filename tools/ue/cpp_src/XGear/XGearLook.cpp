// XGearLook.cpp — 🔴 v201: 質感（UE 感の軽減 = docs/77 §2.4）
//   ① 光源の類ごとの SpecularScale ② カメラのポストプロセス（トーンカーブ・グレーディング・反射）③ 機体本体の発光の基準
//   と、それを決めるための切り分けリグ（xgear.LookProbe）。
//   🔴 どの値も cvar で起動中に動かせる（-1 = 版の表に従う）。版の表 = XGearTuning.h の V201。戻す = xgear.LookV 0。
#include "XGearLook.h"

#include "Components/DirectionalLightComponent.h"
#include "Components/LightComponent.h"
#include "Components/LocalLightComponent.h"
#include "Components/MeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/PointLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/Scene.h"
#include "Engine/SkyLight.h"
#include "Engine/SpotLight.h"
#include "Engine/Texture.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "Materials/Material.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "MaterialCachedData.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"
#include "UObject/UObjectIterator.h"
#include "XGearF1GameMode.h"
#include "XGearLookLA.h"
#include "XGearLookLB.h"
#include "XGearLookLC.h"
#include "XGearGTProbe.h"
#include "XGearLunaMater.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVfx.h"
#include "XGearWarden.h"

using namespace XGearTuning;

// ══════ cvar（-1 / 空 = 版の表に従う）══════
static int32 GXGearLookV = V201::LookVDefault;
static FAutoConsoleVariableRef CVarXGearLookV(
	TEXT("xgear.LookV"), GXGearLookV,
	TEXT("v201: 質感の版（0 = 変更前 / 1 = v201 = ライトの specular・反射・トーンカーブ・機体発光の基準）"));
// 🔴 TITLE（Ric 承認済みの凍結ビジュアル = docs/13 §24）は変更前の質感のまま。シェルがタイトルの蓋を建てている間 1
int32 GXGearLookTitlePin = 0;
static int32 GXGearLookPinTitle = 1;
static FAutoConsoleVariableRef CVarXGearLookPinTitle(
	TEXT("xgear.LookPinTitle"), GXGearLookPinTitle,
	TEXT("v201: 1 = TITLE の背景が出ている間は変更前の質感に固定（既定・凍結ビジュアル）/ 0 = TITLE にも質感の版を掛ける（A/B 用）"));
static bool XGearLookOn() { return GXGearLookV >= 1 && !(GXGearLookTitlePin != 0 && GXGearLookPinTitle != 0); }
static TAutoConsoleVariable<FString> CVarXGearLookSpecK(
	TEXT("xgear.LookSpecK"), TEXT(""),
	TEXT("v201: 光源の類ごとの SpecularScale を上書き。\"前照灯;視線;機体光;PE光;道標;太陽;その他\"（-1 = 版の表 / 空 = 全部 版の表）"));
static TAutoConsoleVariable<FString> CVarXGearLookSoftR(
	TEXT("xgear.LookSoftR"), TEXT(""),
	TEXT("v201: 光源の類ごとの SoftSourceRadius（cm）。並びは LookSpecK と同じ（-1 = 版の表）。ハイライトを点から面へ広げる = 光の側で粗さを足す"));
static TAutoConsoleVariable<FString> CVarXGearLookDiffK(
	TEXT("xgear.LookDiffK"), TEXT(""),
	TEXT("v201: 光源の類ごとの DiffuseScale。並びは LookSpecK と同じ（-1 = 版の表）"));
static float GXGearLookToneCurve = -1.f;
static FAutoConsoleVariableRef CVarXGearLookToneCurve(
	TEXT("xgear.LookToneCurve"), GXGearLookToneCurve, TEXT("v201: ToneCurveAmount 0〜1（-1 = 版の表）"));
static float GXGearLookExpandGamut = -1.f;
static FAutoConsoleVariableRef CVarXGearLookExpandGamut(
	TEXT("xgear.LookExpandGamut"), GXGearLookExpandGamut, TEXT("v201: ExpandGamut 0〜1（-1 = 版の表）"));
static float GXGearLookFilmSlope = -1.f;
static FAutoConsoleVariableRef CVarXGearLookFilmSlope(
	TEXT("xgear.LookFilmSlope"), GXGearLookFilmSlope, TEXT("v201: FilmSlope（-1 = 版の表 / UE 既定 0.88）"));
static float GXGearLookFilmToe = -1.f;
static FAutoConsoleVariableRef CVarXGearLookFilmToe(
	TEXT("xgear.LookFilmToe"), GXGearLookFilmToe, TEXT("v201: FilmToe（-1 = 版の表 / UE 既定 0.55）"));
static float GXGearLookFilmShoulder = -1.f;
static FAutoConsoleVariableRef CVarXGearLookFilmShoulder(
	TEXT("xgear.LookFilmShoulder"), GXGearLookFilmShoulder, TEXT("v201: FilmShoulder（-1 = 版の表 / UE 既定 0.26）"));
static float GXGearLookSat = -1.f;
static FAutoConsoleVariableRef CVarXGearLookSat(
	TEXT("xgear.LookSat"), GXGearLookSat, TEXT("v201: 彩度（ColorSaturation 一様 / -1 = 版の表 / 1 = 等倍）"));
static float GXGearLookContrast = -1.f;
static FAutoConsoleVariableRef CVarXGearLookContrast(
	TEXT("xgear.LookContrast"), GXGearLookContrast, TEXT("v201: コントラスト（ColorContrast 一様 / -1 = 版の表 / 1 = 等倍）"));
static float GXGearLookSSR = -1.f;
static FAutoConsoleVariableRef CVarXGearLookSSR(
	TEXT("xgear.LookSSR"), GXGearLookSSR, TEXT("v201: ScreenSpaceReflectionIntensity 0〜100（-1 = 版の表）"));
static float GXGearLookBloom = -1.f;
static FAutoConsoleVariableRef CVarXGearLookBloom(
	TEXT("xgear.LookBloom"), GXGearLookBloom, TEXT("v201: BloomIntensity（-1 = 版の表 = レベルと BallFix に従う）"));
static float GXGearLookGearEmis = -1.f;
static FAutoConsoleVariableRef CVarXGearLookGearEmis(
	TEXT("xgear.LookGearEmisMul"), GXGearLookGearEmis, TEXT("v201: 機体本体の発光の基準に掛ける倍率（-1 = 版の表 / 1 = 変更前 = ×12 のまま）"));
static float GXGearLookSoftAttK = -1.f;
static FAutoConsoleVariableRef CVarXGearLookSoftAttK(
	TEXT("xgear.LookSoftAttK"), GXGearLookSoftAttK,
	TEXT("v201: 局所光の SoftSourceRadius = k × 届く半径（-1 = 版の表 / 0 = 変更前）。光の側の粗さの床 ≒ 0.76√k（k 0.25 → 0.38）"));
static float GXGearLookSunSoft = -1.f;
static FAutoConsoleVariableRef CVarXGearLookSunSoft(
	TEXT("xgear.LookSunSoftAngle"), GXGearLookSunSoft, TEXT("v201: 太陽の LightSourceSoftAngle（度 / -1 = 版の表 / 0 = 変更前）"));
static float GXGearLookExpBias = -999.f;
static FAutoConsoleVariableRef CVarXGearLookExpBias(
	TEXT("xgear.LookExpBias"), GXGearLookExpBias,
	TEXT("v201: 露出補正に足す段数（-999 = 版の表 / 0 = 変更前）。手動露出の PPV がある世界だけに効く（自動露出の世界は触らない）"));
static float GXGearLookGamma = -1.f;
static FAutoConsoleVariableRef CVarXGearLookGamma(
	TEXT("xgear.LookGamma"), GXGearLookGamma, TEXT("v201: ColorGamma 一様（-1 = 版の表 / 1 = 等倍）。xgear.Gamma（明度ノブ）が立っている間は譲る"));
static float GXGearLookRoughFloor = -1.f;
static FAutoConsoleVariableRef CVarXGearLookRoughFloor(
	TEXT("xgear.LookRoughFloor"), GXGearLookRoughFloor,
	TEXT("v201 ③: 材質の roughness の床 0〜1（-1 = 版の表 = 0.35 / 0 = 変更前）。roughness' = 床 + (1 − 床) × roughness。MPC_XGearLook.RoughnessFloor へ書く"));
static int32 GXGearLookCensus = 0;
static FAutoConsoleVariableRef CVarXGearLookCensus(
	TEXT("xgear.LookCensus"), GXGearLookCensus, TEXT("v201: 1 = 光源の census をもう一度出す"));
static float GXGearLookProbe = 0.f;
static FAutoConsoleVariableRef CVarXGearLookProbe(
	TEXT("xgear.LookProbe"), GXGearLookProbe,
	TEXT("v201 §1 リグ: >0 = この実秒に同じ資産（ガーディアン・PE・ルナ・機体）を正面へ並べ、光の寄与ごとに連続で撮る"));
static TAutoConsoleVariable<FString> CVarXGearLookProbeTag(
	TEXT("xgear.LookProbeTag"), TEXT(""), TEXT("v201 §1 リグ: 枚の名前に付ける札（空 = マップ名）"));
static int32 GXGearLookProbeSubjects = 1;
static FAutoConsoleVariableRef CVarXGearLookProbeSubjects(
	TEXT("xgear.LookProbeSubjects"), GXGearLookProbeSubjects,
	TEXT("v201 §1 リグ: 1 = 資産を並べる（既定）/ 0 = 並べない（その場の框のまま光だけ切り替える）"));
static TAutoConsoleVariable<FString> CVarXGearLookProbeExtra(
	TEXT("xgear.LookProbeExtra"), TEXT(""),
	TEXT("v201 §2 リグ: 候補を同じランの同じ框で撮る。\"名前=cvar:値+cvar:値@名前2=…\"（空白・カンマ・| を使わない）。")
	TEXT("候補ごとに <名前> と <名前>_specoff（ShowFlag.Specular 0 を重ねた枚）を撮り、cvar は撮ったあと元の値へ戻す"));

namespace
{
	float Eff(float CVar, float V201Value)
	{
		if (CVar >= 0.f) { return CVar; }
		return XGearLookOn() ? V201Value : -1.f;
	}

	// 類ごとの値の実効値（-1 = 触らない）: 版の表 → cvar（"a;b;c;d;e;f;g"・-1 や空の欄は表のまま）
	void EffArr(const FString& InStr, const float* Table, float Out[XGearLook::NumLightClasses])
	{
		for (int32 i = 0; i < XGearLook::NumLightClasses; ++i)
		{
			Out[i] = XGearLookOn() ? Table[i] : -1.f;
		}
		const FString Str = InStr.Replace(TEXT("\""), TEXT(""));
		if (!Str.IsEmpty())
		{
			TArray<FString> Parts;
			Str.ParseIntoArray(Parts, TEXT(";"), false);
			for (int32 i = 0; i < Parts.Num() && i < XGearLook::NumLightClasses; ++i)
			{
				if (Parts[i].TrimStartAndEnd().IsEmpty()) { continue; }
				const float V = FCString::Atof(*Parts[i]);
				if (V >= 0.f) { Out[i] = V; }
			}
		}
	}
	void EffSpec(float Out[XGearLook::NumLightClasses]) { EffArr(CVarXGearLookSpecK.GetValueOnGameThread(), V201::LightSpecK, Out); }
	void EffSoft(float Out[XGearLook::NumLightClasses]) { EffArr(CVarXGearLookSoftR.GetValueOnGameThread(), V201::LightSoftRadiusCm, Out); }
	void EffDiff(float Out[XGearLook::NumLightClasses]) { EffArr(CVarXGearLookDiffK.GetValueOnGameThread(), V201::LightDiffK, Out); }
	float EffExpBias()
	{
		if (GXGearLookExpBias > -900.f) { return GXGearLookExpBias; }
		return XGearLookOn() ? V201::ExposureBiasDelta : -999.f;
	}

	// リグ用の一時上書き（-1 = 無し）
	float GProbeSpec[XGearLook::NumLightClasses] = { -1.f, -1.f, -1.f, -1.f, -1.f, -1.f, -1.f };
	// 触る前の値（戻すため）。level の灯が既定以外を持っていても壊さない
	struct FLightOrig { float Spec = 1.f; float Diff = 1.f; float SoftR = 0.f; };   // SoftR: 局所光 = SoftSourceRadius（cm）/ 太陽 = LightSourceSoftAngle（度）
	float EffSoftAttK() { return GXGearLookSoftAttK >= 0.f ? GXGearLookSoftAttK : (XGearLookOn() ? V201::LightSoftAttK : -1.f); }
	float EffSunSoft() { return GXGearLookSunSoft >= 0.f ? GXGearLookSunSoft : (XGearLookOn() ? V201::SunSoftAngleDeg : -1.f); }
	TMap<TWeakObjectPtr<ULightComponent>, FLightOrig> GLightOrig;
	double GSpecNextT = 0.0;
	TWeakObjectPtr<UWorld> GCensusWorld;
	double GCensusAt = -1.0;
	// 手動露出の PPV の露出補正（世界ごとに 1 回読む）
	TWeakObjectPtr<UWorld> GExpWorld;
	bool GExpManual = false;
	float GExpWorldBias = 0.f;

	void ApplyLightsNow(UWorld* W)
	{
		float KS[XGearLook::NumLightClasses], KD[XGearLook::NumLightClasses], SR[XGearLook::NumLightClasses];
		EffSpec(KS);
		EffDiff(KD);
		EffSoft(SR);
		for (int32 i = 0; i < XGearLook::NumLightClasses; ++i)
		{
			if (GProbeSpec[i] >= 0.f) { KS[i] = GProbeSpec[i]; }
		}
		const float AttK = EffSoftAttK();
		const float SunSoft = EffSunSoft();
		for (TObjectIterator<ULightComponent> It; It; ++It)
		{
			ULightComponent* Li = *It;
			if (!Li || Li->GetWorld() != W || !Li->IsRegistered()) { continue; }
			const int32 C = XGearLook::LightClass(Li);
			FLightOrig* Orig = GLightOrig.Find(Li);
			UPointLightComponent* PL = Cast<UPointLightComponent>(Li);
			UDirectionalLightComponent* DL = Cast<UDirectionalLightComponent>(Li);
			const bool bTouch = KS[C] >= 0.f || KD[C] >= 0.f || SR[C] >= 0.f || (PL && AttK >= 0.f) || (DL && SunSoft >= 0.f);
			if (!bTouch && !Orig) { continue; }   // 触っていない灯は見ない
			if (!Orig)
			{
				FLightOrig O;
				O.Spec = Li->SpecularScale;
				O.Diff = Li->DiffuseScale;
				O.SoftR = PL ? PL->SoftSourceRadius : (DL ? DL->LightSourceSoftAngle : 0.f);
				Orig = &GLightOrig.Add(Li, O);
			}
			const float WantS = (KS[C] >= 0.f) ? Orig->Spec * KS[C] : Orig->Spec;
			const float WantD = (KD[C] >= 0.f) ? Orig->Diff * KD[C] : Orig->Diff;
			if (!FMath::IsNearlyEqual(Li->SpecularScale, WantS, 0.001f)) { Li->SetSpecularScale(WantS); }
			if (!FMath::IsNearlyEqual(Li->DiffuseScale, WantD, 0.001f)) { Li->SetDiffuseScale(WantD); }
			if (PL)
			{
				// 元から面光源の灯は小さくしない（大きい方）
				float WantR = (SR[C] >= 0.f) ? FMath::Max(Orig->SoftR, SR[C]) : Orig->SoftR;
				if (AttK >= 0.f) { WantR = FMath::Max(WantR, AttK * PL->AttenuationRadius); }   // 届く半径は試合中に変わる灯がある → 毎回読む
				if (!FMath::IsNearlyEqual(PL->SoftSourceRadius, WantR, 0.5f)) { PL->SetSoftSourceRadius(WantR); }
			}
			else if (DL)
			{
				const float WantA = (SunSoft >= 0.f) ? FMath::Max(Orig->SoftR, SunSoft) : Orig->SoftR;
				if (!FMath::IsNearlyEqual(DL->LightSourceSoftAngle, WantA, 0.01f)) { DL->SetLightSourceSoftAngle(WantA); }
			}
		}
	}

	// ══ ③ 材質の roughness の床（MPC_XGearLook.RoughnessFloor）══
	TWeakObjectPtr<UMaterialParameterCollection> GRoughMPC;
	TWeakObjectPtr<UWorld> GRoughWorld;
	float GRoughApplied = -2.f;   // 最後に書いた値（-2 = まだ）
	bool GRoughMissLogged = false;
	bool GRoughOk = false;        // 直近の書き込みが通ったか（[LOOK-CFG] が読む）
	float EffRoughFloor()
	{
		const float V = Eff(GXGearLookRoughFloor, V201::RoughnessFloor);
		return V >= 0.f ? FMath::Clamp(V, 0.f, 1.f) : 0.f;
	}
	UMaterialParameterCollection* RoughMPC()
	{
		if (!GRoughMPC.IsValid())
		{
			GRoughMPC = LoadObject<UMaterialParameterCollection>(nullptr, V201::RoughnessMPCPath);
			if (!GRoughMPC.IsValid() && !GRoughMissLogged)
			{
				GRoughMissLogged = true;
				// 🔴 黙って通さない: content（16）が走っていない世界では床は効かない
				UE_LOG(LogTemp, Error, TEXT("[LOOK-ROUGH] 🔴 %s が無い = 材質の roughness の床は**効いていない**（content の 16_build_look_roughness.py が走っていない）"),
				       V201::RoughnessMPCPath);
			}
		}
		return GRoughMPC.Get();
	}
	void ApplyRoughFloorNow(UWorld* W)
	{
		if (!W) { return; }
		UMaterialParameterCollection* C = RoughMPC();
		if (!C) { GRoughOk = false; return; }
		const float V = EffRoughFloor();
		if (GRoughWorld.Get() == W && FMath::IsNearlyEqual(V, GRoughApplied, 1e-4f)) { return; }
		UMaterialParameterCollectionInstance* Inst = W->GetParameterCollectionInstance(C);
		const bool bSet = Inst && Inst->SetScalarParameterValue(FName(V201::RoughnessMPCParam), V);
		float Back = -1.f;
		if (Inst) { Inst->GetScalarParameterValue(FName(V201::RoughnessMPCParam), Back); }
		GRoughOk = bSet && FMath::IsNearlyEqual(Back, V, 1e-4f);
		UE_LOG(LogTemp, Warning, TEXT("[LOOK-ROUGH] %s map=%s 床 %.2f → %.2f（読み戻し %.2f）｜ cvar %.2f / 版の表 %.2f / 実効 %s"),
		       GRoughOk ? TEXT("書いた") : TEXT("🔴 書けない（MPC にその名のスカラが無い）"), *W->GetMapName(),
		       GRoughWorld.Get() == W ? GRoughApplied : -1.f, V, Back, GXGearLookRoughFloor, V201::RoughnessFloor,
		       XGearLookOn() ? TEXT("v201") : TEXT("変更前"));
		GRoughWorld = W;
		GRoughApplied = V;
	}
	// 材質が床の MPC を参照して焼かれているか（= Roughness に Lerp が挟まっている証人。名前でなく、焼かれた式の参照で見る）
	bool MatHasRoughFloor(const UMaterialInterface* MI)
	{
		const UMaterial* Base = MI ? MI->GetMaterial() : nullptr;
		const UMaterialParameterCollection* C = GRoughMPC.Get();
		if (!Base || !C) { return false; }
		for (const FMaterialParameterCollectionInfo& Info : Base->GetCachedExpressionData().ParameterCollectionInfos)
		{
			if (Info.ParameterCollection == C) { return true; }
		}
		return false;
	}
	// 🔴 画面に載っている部品が、どのマスター材で描かれているか（床が掛かる材 / 掛からない材を名指す）
	void LogMatCensus(UWorld* W, const TCHAR* Why)
	{
		RoughMPC();
		struct FM { int32 N = 0; bool bFloor = false; FString Ex; };
		TMap<FString, FM> Agg;
		int32 NComp = 0, NFloor = 0;
		for (TObjectIterator<UMeshComponent> It; It; ++It)
		{
			UMeshComponent* MC = *It;
			if (!MC || MC->GetWorld() != W || !MC->IsRegistered() || !MC->IsVisible() || MC->bHiddenInGame) { continue; }
			const AActor* O = MC->GetOwner();
			if (O && O->IsHidden()) { continue; }
			++NComp;
			bool bAny = false;
			for (int32 i = 0; i < MC->GetNumMaterials(); ++i)
			{
				const UMaterialInterface* MI = MC->GetMaterial(i);
				const UMaterial* Base = MI ? MI->GetMaterial() : nullptr;
				FM& G = Agg.FindOrAdd(Base ? Base->GetName() : FString(TEXT("（材なし）")));
				++G.N;
				G.bFloor = MatHasRoughFloor(MI);
				bAny |= G.bFloor;
				if (G.Ex.IsEmpty() && O) { G.Ex = O->GetClass()->GetName(); }
			}
			if (bAny) { ++NFloor; }
		}
		TArray<FString> Keys;
		Agg.GetKeys(Keys);
		Keys.Sort([&](const FString& X, const FString& Y) { return Agg[X].N > Agg[Y].N; });
		FString L;
		for (int32 i = 0; i < Keys.Num() && i < 24; ++i)
		{
			const FM& G = Agg[Keys[i]];
			L += FString::Printf(TEXT(" ｜ %s ×%d %s（例 %s）"), *Keys[i], G.N, G.bFloor ? TEXT("床あり") : TEXT("床なし"), *G.Ex);
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK-MAT] %s map=%s 見えている部品 %d（うち床の掛かる材を載せた部品 %d）/ マスター材 %d 種（スロット数の多い順）%s"),
		       Why, *W->GetMapName(), NComp, NFloor, Keys.Num(), *L);
	}
	// 被写体 1 体の材（リグ用）
	FString SubjectMats(const AActor* A)
	{
		FString L;
		if (!A) { return TEXT("（居ない）"); }
		TInlineComponentArray<UMeshComponent*> Meshes;
		A->GetComponents(Meshes);
		int32 NShown = 0;
		for (UMeshComponent* MC : Meshes)
		{
			if (!MC || !MC->IsVisible() || MC->bHiddenInGame || !MC->IsRegistered() || MC->Bounds.SphereRadius > 2000.f) { continue; }
			for (int32 i = 0; i < MC->GetNumMaterials() && NShown < 6; ++i)
			{
				const UMaterialInterface* MI = MC->GetMaterial(i);
				const UMaterial* Base = MI ? MI->GetMaterial() : nullptr;
				L += FString::Printf(TEXT(" [%s#%d %s → 親 %s %s]"), *MC->GetName(), i, MI ? *MI->GetName() : TEXT("（無し）"),
				                     Base ? *Base->GetName() : TEXT("?"), MatHasRoughFloor(MI) ? TEXT("床あり") : TEXT("床なし"));
				++NShown;
			}
		}
		return L.IsEmpty() ? FString(TEXT("（見えているメッシュが無い）")) : L;
	}

	void LogCensus(UWorld* W, const TCHAR* Why)
	{
		LogMatCensus(W, Why);
		struct FAgg { int32 N = 0, NVis = 0, NShadow = 0; double Sum = 0.0, SpecSum = 0.0; float MaxI = 0.f; float SoftMin = 1e9f, SoftMax = 0.f, SrcMin = 1e9f, SrcMax = 0.f; };
		FAgg A[XGearLook::NumLightClasses];
		// 🔴 「その他」は類の名前にならない。所有者のクラスで名指す（名前の無い類に係数を掛けない = docs/56）
		struct FOwn { int32 N = 0, NVis = 0; double Sum = 0.0; float MaxI = 0.f; float MinD = 1e9f; float SoftMax = 0.f, SrcMax = 0.f, AttMax = 0.f; };
		TMap<FString, FOwn> Owners;
		FVector MeLoc = FVector::ZeroVector;
		bool bMe = false;
		if (APlayerController* PC0 = W->GetFirstPlayerController())
		{
			if (APawn* P0 = PC0->GetPawn()) { MeLoc = P0->GetActorLocation(); bMe = true; }
		}
		for (TObjectIterator<ULightComponent> It; It; ++It)
		{
			ULightComponent* L = *It;
			if (!L || L->GetWorld() != W || !L->IsRegistered()) { continue; }
			const int32 C = XGearLook::LightClass(L);
			FAgg& G = A[C];
			++G.N;
			const UPointLightComponent* PL = Cast<UPointLightComponent>(L);
			const bool bLit = L->IsVisible() && L->Intensity > 0.f;
			if (bLit)
			{
				++G.NVis;
				G.Sum += L->Intensity;
				G.MaxI = FMath::Max(G.MaxI, L->Intensity);
				G.SpecSum += L->SpecularScale;
				if (L->CastShadows) { ++G.NShadow; }
				if (PL)
				{
					G.SoftMin = FMath::Min(G.SoftMin, PL->SoftSourceRadius);
					G.SoftMax = FMath::Max(G.SoftMax, PL->SoftSourceRadius);
					G.SrcMin = FMath::Min(G.SrcMin, PL->SourceRadius);
					G.SrcMax = FMath::Max(G.SrcMax, PL->SourceRadius);
				}
			}
			if (C == 6)
			{
				const AActor* O = L->GetOwner();
				const TCHAR* Kind = L->IsA<USpotLightComponent>() ? TEXT("Spot") : (L->IsA<URectLightComponent>() ? TEXT("Rect") : (PL ? TEXT("Point") : TEXT("?")));
				FOwn& Ow = Owners.FindOrAdd(FString::Printf(TEXT("%s.%s"), O ? *O->GetClass()->GetName() : TEXT("(所有者なし)"), Kind));
				++Ow.N;
				if (bLit)
				{
					++Ow.NVis;
					Ow.Sum += L->Intensity;
					Ow.MaxI = FMath::Max(Ow.MaxI, L->Intensity);
					if (bMe) { Ow.MinD = FMath::Min(Ow.MinD, float(FVector::Dist(L->GetComponentLocation(), MeLoc)) / M2CM); }
					if (PL)
					{
						Ow.SoftMax = FMath::Max(Ow.SoftMax, PL->SoftSourceRadius);
						Ow.SrcMax = FMath::Max(Ow.SrcMax, PL->SourceRadius);
					}
					if (const ULocalLightComponent* LL = Cast<ULocalLightComponent>(L)) { Ow.AttMax = FMath::Max(Ow.AttMax, LL->AttenuationRadius / M2CM); }
				}
			}
		}
		{
			TArray<FString> Keys;
			Owners.GetKeys(Keys);
			Keys.Sort([&](const FString& X, const FString& Y) { return Owners[X].Sum > Owners[Y].Sum; });
			FString OL;
			for (int32 i = 0; i < Keys.Num() && i < 12; ++i)
			{
				const FOwn& Ow = Owners[Keys[i]];
				OL += FString::Printf(TEXT(" ｜ %s %d 灯（点灯 %d / 強度 計 %.0f・最大 %.0f / 自機から最寄り %.1fm / 届く半径 最大 %.0fm / 光源半径 %.0fcm・soft %.0fcm）"),
				                      *Keys[i], Ow.N, Ow.NVis, Ow.Sum, Ow.MaxI, Ow.NVis > 0 ? Ow.MinD : -1.f, Ow.AttMax, Ow.SrcMax, Ow.SoftMax);
			}
			UE_LOG(LogTemp, Warning, TEXT("[LOOK-OTHER] %s map=%s 「その他」の所有者 %d 種（強度の大きい順）%s"), Why, *W->GetMapName(), Keys.Num(),
			       Keys.Num() ? *OL : TEXT(" なし"));
		}
		// 床: 自機の真下の面が、実行時にどの材質を載せているか（glb の ORM か、単色の材か）
		if (bMe)
		{
			FHitResult H;
			FCollisionObjectQueryParams OQ(ECC_WorldStatic);
			if (W->LineTraceSingleByObjectType(H, MeLoc + FVector(0, 0, 50.f), MeLoc - FVector(0, 0, 3000.f), OQ) && H.GetComponent())
			{
				UPrimitiveComponent* PCmp = H.GetComponent();
				UMaterialInterface* MI = PCmp->GetMaterial(0);
				float Rough = -1.f, Metal = -1.f;
				UTexture* Orm = nullptr;
				FString OrmName = TEXT("（無し）");
				if (MI)
				{
					MI->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Roughness")), Rough);
					MI->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("Metallic")), Metal);
					if (MI->GetTextureParameterValue(FHashedMaterialParameterInfo(TEXT("ORMTex")), Orm) && Orm) { OrmName = Orm->GetName(); }
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[LOOK-FLOOR] %s map=%s 自機の真下 %.2fm: %s.%s ｜ 材質 %s（親 %s）｜ スカラ Roughness=%.2f Metallic=%.2f（-1 = その名のパラメータは無い = 定数かテクスチャ直結）｜ ORMTex=%s ｜ 材質スロット %d"),
				       Why, *W->GetMapName(), (MeLoc.Z - H.Location.Z) / M2CM,
				       H.GetActor() ? *H.GetActor()->GetName() : TEXT("?"), *PCmp->GetName(),
				       MI ? *MI->GetName() : TEXT("（無し）"), (MI && MI->GetBaseMaterial()) ? *MI->GetBaseMaterial()->GetName() : TEXT("?"),
				       Rough, Metal, *OrmName, PCmp->GetNumMaterials());
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[LOOK-FLOOR] %s map=%s 🔴 自機の真下に面が無い"), Why, *W->GetMapName());
			}
		}
		float K[XGearLook::NumLightClasses], KR[XGearLook::NumLightClasses], KDf[XGearLook::NumLightClasses];
		EffSpec(K);
		EffSoft(KR);
		EffDiff(KDf);
		FString Line;
		for (int32 i = 0; i < XGearLook::NumLightClasses; ++i)
		{
			Line += FString::Printf(TEXT(" ｜ %s %d 灯（点灯 %d / 強度 計 %.0f・最大 %.0f / 影 %d / SpecularScale 平均 %.2f・版の値 %s / 光源半径 %.0f〜%.0fcm・soft %.0f〜%.0fcm・版の soft %s / 版の DiffuseScale %s）"),
			                        XGearLook::LightClassName(i), A[i].N, A[i].NVis, A[i].Sum, A[i].MaxI, A[i].NShadow,
			                        A[i].NVis > 0 ? A[i].SpecSum / double(A[i].NVis) : 0.0,
			                        K[i] < 0.f ? TEXT("触らない") : *FString::Printf(TEXT("%.2f"), K[i]),
			                        A[i].SrcMin > 1e8f ? 0.f : A[i].SrcMin, A[i].SrcMax, A[i].SoftMin > 1e8f ? 0.f : A[i].SoftMin, A[i].SoftMax,
			                        KR[i] < 0.f ? TEXT("触らない") : *FString::Printf(TEXT("%.0fcm"), KR[i]),
			                        KDf[i] < 0.f ? TEXT("触らない") : *FString::Printf(TEXT("%.2f"), KDf[i]));
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK-LIGHTS] %s map=%s LookV=%d ｜ soft = %s × 届く半径 / 太陽の soft 角 %s%s"), Why, *W->GetMapName(), GXGearLookV,
		       EffSoftAttK() < 0.f ? TEXT("触らない") : *FString::Printf(TEXT("%.2f"), EffSoftAttK()),
		       EffSunSoft() < 0.f ? TEXT("触らない") : *FString::Printf(TEXT("%.1f度"), EffSunSoft()), *Line);
		// 世界側: 空・露出・ポストプロセス・反射
		FString Sky = TEXT("SkyLight なし");
		for (TActorIterator<ASkyLight> Si(W); Si; ++Si)
		{
			if (USkyLightComponent* SC = Si->GetLightComponent())
			{
				Sky = FString::Printf(TEXT("SkyLight 強度 %.2f（実時間キャプチャ %d）"), SC->Intensity, SC->bRealTimeCapture ? 1 : 0);
			}
		}
		FString Sun = TEXT("太陽なし");
		for (TActorIterator<ADirectionalLight> Di(W); Di; ++Di)
		{
			if (ULightComponent* DC = Di->GetLightComponent())
			{
				Sun = FString::Printf(TEXT("太陽 %.2f lux 影 %d 回転 (p%.0f,y%.0f)"), DC->Intensity, DC->CastShadows ? 1 : 0,
				                      Di->GetActorRotation().Pitch, Di->GetActorRotation().Yaw);
			}
		}
		FString Ppv;
		int32 NPpv = 0;
		for (TActorIterator<APostProcessVolume> Vi(W); Vi; ++Vi)
		{
			const FPostProcessSettings& S = Vi->Settings;
			++NPpv;
			Ppv += FString::Printf(TEXT(" PPV%d[露出法 %s%d bias %.2f%s / bloom %.2f%s / SSR %.0f%s / 反射法 %s%d / ToneCurve %.2f%s / FilmSlope %.2f%s Toe %.2f%s Shoulder %.2f%s]"),
			                       NPpv, S.bOverride_AutoExposureMethod ? TEXT("") : TEXT("(既定)"), int32(S.AutoExposureMethod.GetValue()),
			                       S.AutoExposureBias, S.bOverride_AutoExposureBias ? TEXT("") : TEXT("(既定)"),
			                       S.BloomIntensity, S.bOverride_BloomIntensity ? TEXT("") : TEXT("(既定)"),
			                       S.ScreenSpaceReflectionIntensity, S.bOverride_ScreenSpaceReflectionIntensity ? TEXT("") : TEXT("(既定)"),
			                       S.bOverride_ReflectionMethod ? TEXT("") : TEXT("(既定)"), int32(S.ReflectionMethod.GetValue()),
			                       S.ToneCurveAmount, S.bOverride_ToneCurveAmount ? TEXT("") : TEXT("(既定)"),
			                       S.FilmSlope, S.bOverride_FilmSlope ? TEXT("") : TEXT("(既定)"),
			                       S.FilmToe, S.bOverride_FilmToe ? TEXT("") : TEXT("(既定)"),
			                       S.FilmShoulder, S.bOverride_FilmShoulder ? TEXT("") : TEXT("(既定)"));
		}
		auto CvI = [](const TCHAR* Name) -> FString
		{
			IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(Name);
			return V ? V->GetString() : FString(TEXT("?"));
		};
		UE_LOG(LogTemp, Warning,
		       TEXT("[LOOK-WORLD] %s map=%s ｜ %s ｜ %s ｜ PPV %d 基%s ｜ r.Lumen.Reflections.Allow=%s r.Lumen.DiffuseIndirect.Allow=%s r.SSR.Quality=%s"
		            " r.ReflectionMethod=%s r.DefaultFeature.AutoExposure=%s r.DefaultFeature.AutoExposure.Method=%s r.DynamicGlobalIlluminationMethod=%s r.AntiAliasingMethod=%s"),
		       Why, *W->GetMapName(), *Sky, *Sun, NPpv, NPpv ? *Ppv : TEXT("（無し = エンジン既定のポストプロセス・自動露出）"),
		       *CvI(TEXT("r.Lumen.Reflections.Allow")), *CvI(TEXT("r.Lumen.DiffuseIndirect.Allow")), *CvI(TEXT("r.SSR.Quality")),
		       *CvI(TEXT("r.ReflectionMethod")), *CvI(TEXT("r.DefaultFeature.AutoExposure")), *CvI(TEXT("r.DefaultFeature.AutoExposure.Method")),
		       *CvI(TEXT("r.DynamicGlobalIlluminationMethod")), *CvI(TEXT("r.AntiAliasingMethod")));
	}
	// 🔴 起動行（ゲート表の筆頭）へ出す実効値。どちらの質感で動いているかを 1 行で。
	//   起動 +4s と、実効が切り替わるたび（TITLE の固定 → 試合 / xgear.LookV の切り替え）に出す。ゲート表は最後の行を読む。
	void LogLookCfg(const TCHAR* Why)
	{
	auto F2 = [](float V) -> FString { return V < 0.f ? FString(TEXT("触らない")) : FString::Printf(TEXT("%.2f"), V); };
	auto F0 = [](float V) -> FString { return V < 0.f ? FString(TEXT("触らない")) : FString::Printf(TEXT("%.0f"), V); };
	auto F1 = [](float V) -> FString { return V < 0.f ? FString(TEXT("触らない")) : FString::Printf(TEXT("%.1f度"), V); };
	UE_LOG(LogTemp, Warning,
	       TEXT("[LOOK-CFG] %s LookV=%d（実効 %s%s）/ soft=%s×届く半径 / 太陽soft=%s / SSR=%s / Toe=%s / Slope=%s / ToneCurve=%s / 露出差=%s / 機体発光の基準×%s / 材質の床=%s / TitlePin=%d"),
	       Why, GXGearLookV, XGearLookOn() ? TEXT("v201") : TEXT("変更前"), (GXGearLookTitlePin != 0 && GXGearLookPinTitle != 0) ? TEXT(" = TITLE 固定中") : TEXT(""),
	       *F2(EffSoftAttK()), *F1(EffSunSoft()), *F0(Eff(GXGearLookSSR, V201::SSRIntensity)),
	       *F2(Eff(GXGearLookFilmToe, V201::FilmToe)), *F2(Eff(GXGearLookFilmSlope, V201::FilmSlope)),
	       *F2(Eff(GXGearLookToneCurve, V201::ToneCurveAmount)),
	       EffExpBias() > -900.f ? *FString::Printf(TEXT("%+.2f段"), EffExpBias()) : TEXT("触らない"),
	       *FString::Printf(TEXT("%.2f（= ×%.1f）"), XGearLook::GearEmissiveMul(), 12.f * XGearLook::GearEmissiveMul()),
	       *FString::Printf(TEXT("%.2f%s"), EffRoughFloor(), GRoughMPC.IsValid() ? (GRoughOk ? TEXT("（MPC へ書いた）") : TEXT("（🔴 MPC へ書けていない）")) : TEXT("（🔴 MPC が無い = 効いていない）")),
	       GXGearLookPinTitle);
	}

	bool GLookOnLast = false;
	bool GLookOnInit = false;
}

int32 XGearLook::Version() { return GXGearLookV; }

void XGearLook::RebaseLight(ULightComponent* L)
{
	if (!L) { return; }
	if (FLightOrig* O = GLightOrig.Find(L)) { O->Spec = L->SpecularScale; }   // まだ触っていない灯は、最初に触るときに今の値を控える
}

int32 XGearLook::LightClass(const ULightComponent* L)
{
	if (!L) { return 6; }
	if (L->IsA<UDirectionalLightComponent>()) { return 5; }
	const AActor* O = L->GetOwner();
	if (!O) { return 6; }
	if (O->IsA<AXGearPawn>())
	{
		return (L->IsA<USpotLightComponent>() && L->GetName().Contains(TEXT("Headlight"))) ? 0 : 2;
	}
	if (O->IsA<AXGearMob>()) { return L->IsA<USpotLightComponent>() ? 0 : 3; }
	if (O->IsA<AXGearWarden>()) { return 1; }
	if (O->IsA<APointLight>() || O->IsA<ASpotLight>()) { return 4; }
	return 6;
}

const TCHAR* XGearLook::LightClassName(int32 C)
{
	static const TCHAR* Names[NumLightClasses] = {
		TEXT("前照灯"), TEXT("視線"), TEXT("機体光"), TEXT("PE光"), TEXT("道標"), TEXT("太陽"), TEXT("その他") };
	return (C >= 0 && C < NumLightClasses) ? Names[C] : TEXT("?");
}

void XGearLook::TickWorld(UWorld* W, float Dt)
{
	XGEAR_GT_SCOPE("Look.TickWorld");
	if (!W) { return; }
	const double Now = FPlatformTime::Seconds();
	if (Now >= GSpecNextT)
	{
		GSpecNextT = Now + 0.1;   // 灯は試合中に増える（PE の前照灯・弾・火花）ので流し続ける。0.5s だと短命の灯が点のまま光る
		ApplyLightsNow(W);
		ApplyRoughFloorNow(W);    // ③ 材質の roughness の床（値か世界が変わったときだけ書く）
		// 寿命の切れた灯を掃除
		for (auto It = GLightOrig.CreateIterator(); It; ++It)
		{
			if (!It.Key().IsValid()) { It.RemoveCurrent(); }
		}
	}
	if (GCensusWorld.Get() != W)
	{
		GCensusWorld = W;
		GCensusAt = Now + 4.0;   // 機体・PE・Guardian が出そろってから数える
	}
	if (GCensusAt > 0.0 && Now >= GCensusAt)
	{
		GCensusAt = -1.0;
		LogCensus(W, TEXT("起動 +4s"));
		LogLookCfg(TEXT("起動 +4s"));
	}
	if (GXGearLookCensus != 0)
	{
		GXGearLookCensus = 0;
		LogCensus(W, TEXT("手動"));
	}
	if (!GLookOnInit || GLookOnLast != XGearLookOn())
	{
		if (GLookOnInit) { LogLookCfg(TEXT("切り替え")); }
		GLookOnInit = true;
		GLookOnLast = XGearLookOn();
	}
	XGearLookLA::TickWorld(W, Dt);   // 🔴 L-A（docs/80）: 世代・読み戻しの行
	XGearLookLB::TickWorld(W);       // 🔴 L-B 段 3 の前半: PRISMFALL の走路の材の値・交互の撮影
	XGearLookLC::TickWorld(W);       // 🔴 L-C 段 C: TSR の質 2・モーションブラー無し（全モード・xgear.LC）
}

bool XGearLook::WantsCameraPP()
{
	return Eff(GXGearLookToneCurve, V201::ToneCurveAmount) >= 0.f || Eff(GXGearLookExpandGamut, V201::ExpandGamut) >= 0.f
	    || Eff(GXGearLookFilmSlope, V201::FilmSlope) >= 0.f || Eff(GXGearLookFilmToe, V201::FilmToe) >= 0.f
	    || Eff(GXGearLookFilmShoulder, V201::FilmShoulder) >= 0.f || Eff(GXGearLookSat, V201::Saturation) >= 0.f
	    || Eff(GXGearLookContrast, V201::Contrast) >= 0.f || Eff(GXGearLookSSR, V201::SSRIntensity) >= 0.f
	    || Eff(GXGearLookBloom, V201::BloomIntensity) >= 0.f || Eff(GXGearLookGamma, V201::Gamma) >= 0.f || EffExpBias() > -900.f
	    || XGearLookLA::WantsPP();
}

void XGearLook::ApplyCameraPP(FPostProcessSettings& S, UWorld* W)
{
	// 露出: 手動露出の PPV がある世界だけ、その補正に差分を足す（自動露出の世界 = V0 / V1 は触らない）。
	//   明度ノブ（xgear.ExposureEV）が立っている間は譲る（呼び側が先に bOverride_AutoExposureBias を書いている）。
	if (W && GExpWorld.Get() != W)
	{
		GExpWorld = W;
		GExpManual = false;
		GExpWorldBias = 0.f;
		for (TActorIterator<APostProcessVolume> Vi(W); Vi; ++Vi)
		{
			const FPostProcessSettings& VS = Vi->Settings;
			if (Vi->bUnbound && VS.bOverride_AutoExposureMethod && VS.AutoExposureMethod == AEM_Manual)
			{
				GExpManual = true;
				GExpWorldBias = VS.bOverride_AutoExposureBias ? VS.AutoExposureBias : 0.f;
			}
		}
	}
	const float EB = EffExpBias();
	if (!S.bOverride_AutoExposureBias && EB > -900.f && GExpManual)
	{
		S.bOverride_AutoExposureBias = true;
		S.AutoExposureBias = GExpWorldBias + EB;
	}
	const float Gm = Eff(GXGearLookGamma, V201::Gamma);
	if (!S.bOverride_ColorGamma && Gm >= 0.f)
	{
		S.bOverride_ColorGamma = true;
		S.ColorGamma = FVector4(Gm, Gm, Gm, 1.f);
	}
	// 🔴 1 項目ずつ「上書きする / しない」を毎回書く（LookV 0 へ戻したとき、前の上書きが残らない）
	const float TC = Eff(GXGearLookToneCurve, V201::ToneCurveAmount);
	S.bOverride_ToneCurveAmount = TC >= 0.f;
	if (TC >= 0.f) { S.ToneCurveAmount = TC; }
	const float EG = Eff(GXGearLookExpandGamut, V201::ExpandGamut);
	S.bOverride_ExpandGamut = EG >= 0.f;
	if (EG >= 0.f) { S.ExpandGamut = EG; }
	const float FS = Eff(GXGearLookFilmSlope, V201::FilmSlope);
	S.bOverride_FilmSlope = FS >= 0.f;
	if (FS >= 0.f) { S.FilmSlope = FS; }
	const float FT = Eff(GXGearLookFilmToe, V201::FilmToe);
	S.bOverride_FilmToe = FT >= 0.f;
	if (FT >= 0.f) { S.FilmToe = FT; }
	const float FH = Eff(GXGearLookFilmShoulder, V201::FilmShoulder);
	S.bOverride_FilmShoulder = FH >= 0.f;
	if (FH >= 0.f) { S.FilmShoulder = FH; }
	const float Sat = Eff(GXGearLookSat, V201::Saturation);
	S.bOverride_ColorSaturation = Sat >= 0.f;
	if (Sat >= 0.f) { S.ColorSaturation = FVector4(Sat, Sat, Sat, 1.f); }
	const float Con = Eff(GXGearLookContrast, V201::Contrast);
	S.bOverride_ColorContrast = Con >= 0.f;
	if (Con >= 0.f) { S.ColorContrast = FVector4(Con, Con, Con, 1.f); }
	const float SSR = Eff(GXGearLookSSR, V201::SSRIntensity);
	S.bOverride_ScreenSpaceReflectionIntensity = SSR >= 0.f;
	if (SSR >= 0.f) { S.ScreenSpaceReflectionIntensity = SSR; }
	const float Bl = Eff(GXGearLookBloom, V201::BloomIntensity);
	S.bOverride_BloomIntensity = Bl >= 0.f;
	if (Bl >= 0.f) { S.BloomIntensity = Bl; }
	// 🔴 L-A（docs/80）を最後に重ねる。切った部品は上書きを外す（= v201 がこのフレームで書いた値のまま）
	XGearLookLA::ApplyCameraPP(S, W);
}

float XGearLook::GearEmissiveMul()
{
	const float V = Eff(GXGearLookGearEmis, V201::GearEmissiveBaseMul);
	return V >= 0.f ? V : 1.f;
}

// ══════════════════════════════════════════════════════════════════════════════
// 🔴 v201 §1 切り分けリグ: xgear.LookProbe
//   同じ資産（ガーディアン・PE 大小・ルナ・機体）を自機の正面の決まった場所へ置き、世界を止め、
//   光の寄与を 1 つずつ切って連続で撮る（同じランの同じ框 = 差分がその寄与）。
//   枚 = Saved/Screenshots/XGearAuto/look_<札>_<状態>.png / 被写体の矩形 = [LOOK-RECT] / 状態 = [LOOK-PROBE]
//   Python = tools/xgear_look_probe.py
// ══════════════════════════════════════════════════════════════════════════════
namespace
{
	struct FProbeState
	{
		FString Tag;
		int32 Kind = 0;        // 0 = 何もしない / 1 = コンソール / 2 = 類 Arg の SpecularScale 0 / 3 = 全類 0 / 4 = 候補（cvar を一時に書く）
		int32 Arg = 0;
		FString On;            // 適用（; 区切り）
		FString Off;           // 戻す
		TArray<FString> Cmds;  // Kind 4: "cvar:値"
		bool bSpecOff = false; // Kind 4: ShowFlag.Specular 0 を重ねる
	};
	FProbeState MkState(const TCHAR* Tag, int32 Kind, int32 Arg, const TCHAR* On, const TCHAR* Off)
	{
		FProbeState S;
		S.Tag = Tag; S.Kind = Kind; S.Arg = Arg; S.On = On; S.Off = Off;
		return S;
	}
	TArray<FProbeState> BuildStates()
	{
		TArray<FProbeState> R;
		R.Add(MkState(TEXT("base"), 0, 0, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("spec_off"), 1, 0, TEXT("ShowFlag.Specular 0"), TEXT("ShowFlag.Specular 1")));
		R.Add(MkState(TEXT("base2"), 0, 0, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_all"), 3, 0, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_head"), 2, 0, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_gaze"), 2, 1, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_body"), 2, 2, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_mob"), 2, 3, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_land"), 2, 4, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_sun"), 2, 5, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("lightspec0_other"), 2, 6, TEXT(""), TEXT("")));
		R.Add(MkState(TEXT("reflenv_off"), 1, 0, TEXT("ShowFlag.ReflectionEnvironment 0"), TEXT("ShowFlag.ReflectionEnvironment 1")));
		R.Add(MkState(TEXT("ssr_off"), 1, 0, TEXT("ShowFlag.ScreenSpaceReflections 0"), TEXT("ShowFlag.ScreenSpaceReflections 1")));
		// 🔴 空の光（拡散 + 反射）。ShowFlag.Specular / Diffuse では消えない分 = 明るい世界の「残り」の正体
		R.Add(MkState(TEXT("skylight_off"), 1, 0, TEXT("ShowFlag.SkyLighting 0"), TEXT("ShowFlag.SkyLighting 1")));
		R.Add(MkState(TEXT("spec_sky_off"), 1, 0, TEXT("ShowFlag.Specular 0;ShowFlag.SkyLighting 0"), TEXT("ShowFlag.Specular 1;ShowFlag.SkyLighting 1")));
		R.Add(MkState(TEXT("fog_off"), 1, 0, TEXT("ShowFlag.Fog 0"), TEXT("ShowFlag.Fog 1")));
		R.Add(MkState(TEXT("bloom_off"), 1, 0, TEXT("ShowFlag.Bloom 0"), TEXT("ShowFlag.Bloom 1")));
		R.Add(MkState(TEXT("tonemap_off"), 1, 0, TEXT("ShowFlag.Tonemapper 0"), TEXT("ShowFlag.Tonemapper 1")));
		R.Add(MkState(TEXT("emissive_only"), 1, 0,
		              TEXT("ShowFlag.DirectLighting 0;ShowFlag.SkyLighting 0;ShowFlag.ReflectionEnvironment 0;ShowFlag.ScreenSpaceReflections 0;ShowFlag.GlobalIllumination 0"),
		              TEXT("ShowFlag.DirectLighting 1;ShowFlag.SkyLighting 1;ShowFlag.ReflectionEnvironment 1;ShowFlag.ScreenSpaceReflections 1;ShowFlag.GlobalIllumination 1")));
		R.Add(MkState(TEXT("diffuse_off"), 1, 0, TEXT("ShowFlag.Diffuse 0"), TEXT("ShowFlag.Diffuse 1")));
		R.Add(MkState(TEXT("base3"), 0, 0, TEXT(""), TEXT("")));
		// 候補（xgear.LookProbeExtra）: "名前=cvar:値+cvar:値@名前2=…"
		const FString Ex = CVarXGearLookProbeExtra.GetValueOnGameThread().Replace(TEXT("\""), TEXT(""));
		if (!Ex.IsEmpty())
		{
			TArray<FString> Items;
			Ex.ParseIntoArray(Items, TEXT("@"), true);
			for (const FString& It : Items)
			{
				FString Name, Rest;
				if (!It.Split(TEXT("="), &Name, &Rest)) { Name = It; Rest = TEXT(""); }
				FProbeState S;
				S.Tag = Name; S.Kind = 4;
				Rest.ParseIntoArray(S.Cmds, TEXT("+"), true);
				R.Add(S);
				FProbeState S2 = S;
				S2.Tag = Name + TEXT("_specoff");
				S2.bSpecOff = true;
				R.Add(S2);
			}
			R.Add(MkState(TEXT("base4"), 0, 0, TEXT(""), TEXT("")));   // 候補のあと元へ戻ったか（base と同じ画になるはず）
		}
		// 🔴 画面に載っている材質の値（GBuffer）は**最後**に撮る。可視化は画面が明るく、自動露出の世界（V0 / V1）では
		//   露出が下がって、後ろの状態（base3・候補）が全部 1/10 の明るさで写った（edit9 の順序 = 計器が自分を測った）。
		R.Add(MkState(TEXT("gbuf_rough"), 1, 0, TEXT("r.BufferVisualizationTarget Roughness;ShowFlag.VisualizeBuffer 1"), TEXT("ShowFlag.VisualizeBuffer 0")));
		R.Add(MkState(TEXT("gbuf_metal"), 1, 0, TEXT("r.BufferVisualizationTarget Metallic;ShowFlag.VisualizeBuffer 1"), TEXT("ShowFlag.VisualizeBuffer 0")));
		R.Add(MkState(TEXT("gbuf_base"), 1, 0, TEXT("r.BufferVisualizationTarget BaseColor;ShowFlag.VisualizeBuffer 1"), TEXT("ShowFlag.VisualizeBuffer 0")));
		return R;
	}

	struct FSubject { FString Label; TWeakObjectPtr<AActor> Actor; FVector Loc; FRotator Rot; };

	struct FProbe
	{
		TWeakObjectPtr<UWorld> World;
		int32 Phase = 0;          // 0 待ち / 1 置いた（待つ）/ 2 撮影中 / 3 済み
		double ArmT = -1.0;
		double PlacedT = 0.0;
		int32 State = 0;
		int32 Frame = 0;
		int32 AASaved = -1;
		bool bHudSaved = true;
		FVector Base = FVector::ZeroVector;
		FRotator BaseRot = FRotator::ZeroRotator;
		TArray<FSubject> Subjects;
		TArray<TWeakObjectPtr<AActor>> Hidden;
		FString Tag;
		TArray<FProbeState> States;
	};
	FProbe GProbe;
	// 候補の状態で書いた cvar の元の値（撮ったら戻す）
	TArray<TPair<IConsoleVariable*, FString>> GProbeSaved;

	void ExecAll(UWorld* W, const TCHAR* Cmds)
	{
		if (!GEngine || !Cmds || !*Cmds) { return; }
		TArray<FString> Parts;
		FString(Cmds).ParseIntoArray(Parts, TEXT(";"), true);
		for (const FString& C : Parts) { GEngine->Exec(W, *C); }
	}

	FString ApplyExtra(UWorld* W, const FProbeState& St)
	{
		FString Desc;
		GProbeSaved.Reset();
		for (const FString& C : St.Cmds)
		{
			FString Name, Val;
			if (!C.Split(TEXT(":"), &Name, &Val)) { Name = C; Val = TEXT(""); }
			IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(*Name);
			if (!V)
			{
				UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] 🔴 候補 %s: cvar %s が無い（この欄は効いていない）"), *St.Tag, *Name);
				Desc += FString::Printf(TEXT(" 🔴%s=無い"), *Name);
				continue;
			}
			GProbeSaved.Add(TPair<IConsoleVariable*, FString>(V, V->GetString()));
			V->Set(*Val, ECVF_SetByConsole);
			Desc += FString::Printf(TEXT(" %s=%s（元 %s）"), *Name, *V->GetString(), *GProbeSaved.Last().Value);
		}
		if (St.bSpecOff && GEngine) { GEngine->Exec(W, TEXT("ShowFlag.Specular 0")); Desc += TEXT(" + ShowFlag.Specular 0"); }
		ApplyLightsNow(W);
		ApplyRoughFloorNow(W);
		return Desc;
	}

	void RestoreExtra(UWorld* W, const FProbeState& St)
	{
		for (int32 i = GProbeSaved.Num() - 1; i >= 0; --i)
		{
			GProbeSaved[i].Key->Set(*GProbeSaved[i].Value, ECVF_SetByConsole);
		}
		GProbeSaved.Reset();
		if (St.bSpecOff && GEngine) { GEngine->Exec(W, TEXT("ShowFlag.Specular 1")); }
		ApplyLightsNow(W);
		ApplyRoughFloorNow(W);
	}

	bool GroundAt(UWorld* W, FVector& P)
	{
		FHitResult H;
		FCollisionObjectQueryParams OQ(ECC_WorldStatic);
		if (W->LineTraceSingleByObjectType(H, P + FVector(0, 0, 6000.f), P - FVector(0, 0, 6000.f), OQ))
		{
			P.Z = H.Location.Z;
			return true;
		}
		return false;
	}

	// 被写体の画面上の矩形（バウンズの 8 隅の射影）
	bool ScreenRect(APlayerController* PC, AActor* A, FBox2D& Out, int32& NOn)
	{
		Out = FBox2D(ForceInit);
		NOn = 0;
		if (!PC || !A) { return false; }
		// 🔴 GetComponentsBoundingBox は灯の体積・隠した柱・外殻まで含み、矩形が画面いっぱいになった（初版）。
		//   見えているメッシュ（静的・スケルタル）のバウンズだけを合わせる。20m を超える部品（光柱・環）は外す。
		FBox B(ForceInit);
		TInlineComponentArray<UMeshComponent*> Meshes;
		A->GetComponents(Meshes);
		const bool bGear = A->IsA<AXGearPawn>();
		for (UMeshComponent* MC : Meshes)
		{
			if (!MC || !MC->IsVisible() || MC->bHiddenInGame || !MC->IsRegistered()) { continue; }
			if (MC->Bounds.SphereRadius > 2000.f || MC->Bounds.SphereRadius < 1.f) { continue; }
			// 機体は本体（Body）だけ。攻撃の輪・刃の印・弧は箱を画面いっぱいに広げる（自機の矩形が 1075×788 になった）
			if (bGear && MC->GetFName() != FName(TEXT("Body"))) { continue; }
			B += MC->Bounds.GetBox();
		}
		if (!B.IsValid) { return false; }
		int32 VX = 0, VY = 0;
		PC->GetViewportSize(VX, VY);
		FVector CL = FVector::ZeroVector;
		FRotator CR = FRotator::ZeroRotator;
		PC->GetPlayerViewPoint(CL, CR);
		// 🔴 8 隅だけだと、自機は大半の隅がカメラの後ろ（2/8 隅で幅 11px になった）。箱を 5×5×5 の格子で射影する。
		//   NOn は「8 隅のうち框に入った数」のまま返す（ログの意味を変えない）。
		const int32 G = 5;
		int32 NLat = 0;
		for (int32 ix = 0; ix < G; ++ix)
		{
			for (int32 iy = 0; iy < G; ++iy)
			{
				for (int32 iz = 0; iz < G; ++iz)
				{
					const FVector P(FMath::Lerp(B.Min.X, B.Max.X, double(ix) / (G - 1)), FMath::Lerp(B.Min.Y, B.Max.Y, double(iy) / (G - 1)),
					                FMath::Lerp(B.Min.Z, B.Max.Z, double(iz) / (G - 1)));
					if (FVector::DotProduct(P - CL, CR.Vector()) < 10.f) { continue; }
					FVector2D S2;
					if (PC->ProjectWorldLocationToScreen(P, S2, false))
					{
						Out += S2;
						++NLat;
						const bool bCorner = (ix == 0 || ix == G - 1) && (iy == 0 || iy == G - 1) && (iz == 0 || iz == G - 1);
						if (bCorner) { ++NOn; }
					}
				}
			}
		}
		if (NLat == 0) { return false; }
		Out.Min.X = FMath::Clamp(Out.Min.X, 0.0, double(VX));
		Out.Max.X = FMath::Clamp(Out.Max.X, 0.0, double(VX));
		Out.Min.Y = FMath::Clamp(Out.Min.Y, 0.0, double(VY));
		Out.Max.Y = FMath::Clamp(Out.Max.Y, 0.0, double(VY));
		return (Out.Max.X - Out.Min.X) > 2.0 && (Out.Max.Y - Out.Min.Y) > 2.0;
	}

	AXGearMob* SpawnProbeMob(UWorld* W, const TCHAR* Key, const FVector& At)
	{
		const FTransform Tf(FRotator::ZeroRotator, At);
		AXGearMob* M = W->SpawnActorDeferred<AXGearMob>(AXGearMob::StaticClass(), Tf, nullptr, nullptr,
		                                               ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
		if (M)
		{
			M->ModelKey = Key;
			M->FinishSpawning(Tf);
			FVector L2 = At;
			M->RespecModel(Key, &L2);
		}
		return M;
	}

	void PlaceTableau(UWorld* W, AXGearPawn* Me, FProbe& P)
	{
		P.Base = Me->GetActorLocation();
		P.BaseRot = FRotator(0.f, Me->GetActorRotation().Yaw, 0.f);
		const FVector Fwd = P.BaseRot.Vector();
		const FVector Right = FRotationMatrix(P.BaseRot).GetUnitAxis(EAxis::Y);
		FVector Ground = P.Base;
		GroundAt(W, Ground);
		auto At = [&](float F, float R, float Up) -> FVector
		{
			FVector Q = P.Base + Fwd * F * M2CM + Right * R * M2CM;
			FVector G = Q;
			if (GroundAt(W, G)) { Q.Z = G.Z; } else { Q.Z = Ground.Z; }
			Q.Z += Up * M2CM;
			return Q;
		};
		const FRotator Face(0.f, P.BaseRot.Yaw + 180.f, 0.f);   // こちらを向く
		// 全機を止める（アイドリング前進も止まる）
		TArray<AXGearPawn*> Bots;
		for (TActorIterator<AXGearPawn> It(W); It; ++It)
		{
			if (!*It) { continue; }
			It->bSessionFrozen = true;
			if (*It != Me) { Bots.Add(*It); }
		}
		Bots.Sort([&](const AXGearPawn& A, const AXGearPawn& B)
		{
			return FVector::DistSquared(A.GetActorLocation(), P.Base) < FVector::DistSquared(B.GetActorLocation(), P.Base);
		});
		if (GEngine) { GEngine->Exec(W, TEXT("xgear.GuardianFreeze 1")); }
		// 既に居る PE は框から外す（世界ごとに数も種も違う = 比較にならない）
		for (TActorIterator<AXGearMob> It(W); It; ++It)
		{
			if (*It && !It->IsHidden()) { It->SetActorHiddenInGame(true); P.Hidden.Add(*It); }
		}
		auto Add = [&](const TCHAR* Label, AActor* A, const FVector& L, const FRotator& R)
		{
			if (!A) { UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] 🔴 被写体 %s を置けない（居ない / 湧かない）"), Label); return; }
			A->SetActorHiddenInGame(false);
			A->SetActorLocationAndRotation(L, R, false, nullptr, ETeleportType::TeleportPhysics);
			FSubject S;
			S.Label = Label; S.Actor = A; S.Loc = L; S.Rot = R;
			P.Subjects.Add(S);
		};
		// ガーディアン（最寄りの 1 体を連れてくる）
		AXGearWarden* Gd = nullptr;
		float BestD = 1e30f;
		for (TActorIterator<AXGearWarden> It(W); It; ++It)
		{
			const float D = FVector::DistSquared(It->GetActorLocation(), P.Base);
			if (D < BestD) { BestD = D; Gd = *It; }
		}
		if (Gd)
		{
			const float Half = Gd->GetComponentsBoundingBox(true).GetExtent().Z;
			FVector L = At(20.f, -10.5f, 0.f);
			L.Z += Gd->GetActorLocation().Z - (Gd->GetComponentsBoundingBox(true).Min.Z);   // 足が地面に着く高さ
			(void)Half;
			Add(TEXT("guardian"), Gd, L, Face);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] 🔴 ガーディアンが居ない世界"));
		}
		// PE 大・小（確認部屋の判定用 PE と同じ作法で湧かせる）
		Add(TEXT("pe_big"), SpawnProbeMob(W, TEXT("MON_CRYSTAL_BEHEMOTH"), At(10.f, 4.5f, 1.2f)), At(10.f, 4.5f, 1.2f), Face);
		Add(TEXT("pe_small"), SpawnProbeMob(W, TEXT("MON_PRISM_SENTRY"), At(6.5f, 0.9f, 0.8f)), At(6.5f, 0.9f, 0.8f), Face);
		// 機体 2 機（最寄りの bot）
		if (Bots.Num() > 0) { Add(TEXT("gear_a"), Bots[0], At(7.f, -2.6f, 0.f) + FVector(0, 0, Me->GetActorLocation().Z - Ground.Z), Face); }
		if (Bots.Num() > 1) { Add(TEXT("gear_b"), Bots[1], At(4.2f, 3.3f, 0.f) + FVector(0, 0, Me->GetActorLocation().Z - Ground.Z), Face); }
		for (int32 i = 2; i < Bots.Num(); ++i)
		{
			if (!Bots[i]->IsHidden()) { Bots[i]->SetActorHiddenInGame(true); P.Hidden.Add(Bots[i]); }
		}
		// ルナ・マータ（機体 A を標的に呼び、決まった場所へ置く）
		if (Bots.Num() > 0)
		{
			AXGearLunaMater* Lu = AXGearLunaMater::Summon(W, Bots[0]);
			Add(TEXT("luna"), Lu, At(16.f, -1.5f, 4.5f), Face);
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[LOOK-PROBE] 置いた: 被写体 %d（札 %s / map=%s）｜ 自機 (%.0f,%.0f,%.0f) yaw %.0f ｜ 隠した %d ｜ 2.5s 後に世界を止めて撮る"),
		       P.Subjects.Num(), *P.Tag, *W->GetMapName(), P.Base.X, P.Base.Y, P.Base.Z, P.BaseRot.Yaw, P.Hidden.Num());
	}
}

void XGearLook::TickProbe(AXGearF1GameMode* GM, float Dt)
{
	XGEAR_GT_SCOPE("Look.TickProbe");
	if (GXGearLookProbe <= 0.f || !GM) { return; }
	UWorld* W = GM->GetWorld();
	if (!W) { return; }
	FProbe& P = GProbe;
	if (P.World.Get() != W)
	{
		P = FProbe();
		P.World = W;
	}
	if (P.Phase >= 3) { return; }
	const double Now = FPlatformTime::Seconds();
	if (P.ArmT < 0.0) { P.ArmT = Now; }
	APlayerController* PC = W->GetFirstPlayerController();
	AXGearPawn* Me = PC ? Cast<AXGearPawn>(PC->GetPawn()) : nullptr;
	if (!PC || !Me) { return; }
	AWorldSettings* WS = W->GetWorldSettings();
	IConsoleVariable* CvAA = IConsoleManager::Get().FindConsoleVariable(TEXT("r.AntiAliasingMethod"));
	if (P.Phase == 0)
	{
		if (Now - P.ArmT < double(GXGearLookProbe)) { return; }
		P.Tag = CVarXGearLookProbeTag.GetValueOnGameThread().Replace(TEXT("\""), TEXT(""));
		if (P.Tag.IsEmpty()) { P.Tag = W->GetMapName().Replace(TEXT("XGear_"), TEXT("")); }
		if (GXGearLookProbeSubjects != 0) { PlaceTableau(W, Me, P); }
		else
		{
			P.Base = Me->GetActorLocation();
			P.BaseRot = FRotator(0.f, Me->GetActorRotation().Yaw, 0.f);
			for (TActorIterator<AXGearPawn> It(W); It; ++It) { if (*It) { It->bSessionFrozen = true; } }
		}
		P.PlacedT = Now;
		P.Phase = 1;
		return;
	}
	if (P.Phase == 1)
	{
		// 置いてから 2.5s 待つ（メッシュの読み込み・接地）。その間に動いた被写体は置き直す
		Me->SetActorLocation(P.Base, false, nullptr, ETeleportType::TeleportPhysics);
		if (Now - P.PlacedT < 2.5) { return; }
		for (const FSubject& S : P.Subjects)
		{
			if (AActor* A = S.Actor.Get())
			{
				A->SetActorLocationAndRotation(S.Loc, S.Rot, false, nullptr, ETeleportType::TeleportPhysics);
			}
		}
		// 🔴 リグの混入: 資産を置いた拍子に火花（AXGearShardBurst = 点光つき）が出て、止めた世界に残った（初版は「その他」の光の大半がこれ）。
		//   止める前に消す。試合の火花は別（試合の框では消さない = LookProbeSubjects 0 のときは触らない）。
		int32 NBurst = 0;
		if (GXGearLookProbeSubjects != 0)
		{
			for (TActorIterator<AXGearShardBurst> Bi(W); Bi; ++Bi) { if (*Bi) { Bi->Destroy(); ++NBurst; } }
		}
		UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] 止める前: 火花 %d 個を消した（リグの混入 = 資産を置いた拍子の点光）"), NBurst);
		if (WS) { WS->SetTimeDilation(0.0001f); }
		P.AASaved = CvAA ? CvAA->GetInt() : -1;
		if (CvAA) { CvAA->Set(0, ECVF_SetByConsole); }   // TAA の履歴が状態をまたいで混ざらない
		if (AHUD* H = PC->GetHUD()) { P.bHudSaved = H->bShowHUD; H->bShowHUD = false; }
		LogCensus(W, TEXT("リグ"));
		P.States = BuildStates();
		P.Phase = 2;
		P.State = 0;
		P.Frame = 0;
		return;
	}
	// ---- 撮影: 1 状態 = 6 フレーム（0 適用 / 4 撮る / 5 戻す）。候補は 10 フレーム（PP・発光・灯が全部届いてから）----
	if (P.State >= P.States.Num())
	{
		if (WS) { WS->SetTimeDilation(1.f); }
		if (CvAA && P.AASaved >= 0) { CvAA->Set(P.AASaved, ECVF_SetByConsole); }
		if (AHUD* H = PC->GetHUD()) { H->bShowHUD = P.bHudSaved; }
		for (TWeakObjectPtr<AActor>& A : P.Hidden) { if (AActor* X = A.Get()) { X->SetActorHiddenInGame(false); } }
		UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] 完了: %d 状態を撮った（札 %s）/ 時間伸縮・AA・HUD・隠した物を戻した"), P.States.Num(), *P.Tag);
		P.Phase = 3;
		return;
	}
	const FProbeState& St = P.States[P.State];
	const int32 ShotF = (St.Kind == 4) ? 8 : 4;
	static FString GExtraDesc;
	if (P.Frame == 0)
	{
		GExtraDesc.Reset();
		if (St.Kind == 1) { ExecAll(W, *St.On); }
		else if (St.Kind == 4) { GExtraDesc = ApplyExtra(W, St); }
		else if (St.Kind == 2) { GProbeSpec[St.Arg] = 0.f; ApplyLightsNow(W); }
		else if (St.Kind == 3) { for (int32 i = 0; i < NumLightClasses; ++i) { GProbeSpec[i] = 0.f; } ApplyLightsNow(W); }
	}
	else if (P.Frame == ShotF)
	{
		const FString File = FPaths::ProjectSavedDir()
			/ FString::Printf(TEXT("Screenshots/XGearAuto/look_%s_%02d_%s.png"), *P.Tag, P.State, *St.Tag);
		FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/false, /*bAddFilenameSuffix=*/false);
		UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] 撮る 札=%s 状態=%02d %s ｜ 適用 \"%s\" ｜ 時間伸縮 %.4f AA=%d"),
		       *P.Tag, P.State, *St.Tag,
		       St.Kind == 1 ? *St.On : (St.Kind == 2 ? *FString::Printf(TEXT("%s の SpecularScale 0"), LightClassName(St.Arg))
		                                : (St.Kind == 3 ? TEXT("全類の SpecularScale 0") : (St.Kind == 4 ? *GExtraDesc : TEXT("なし")))),
		       WS ? WS->GetEffectiveTimeDilation() : -1.f, CvAA ? CvAA->GetInt() : -1);
		if (P.State == 0)
		{
			// 被写体の矩形（最初の 1 枚のときに出す。世界は止まっているので全状態で同じ）
			int32 VX = 0, VY = 0;
			PC->GetViewportSize(VX, VY);
			auto LogRect = [&](const TCHAR* Label, AActor* A)
			{
				FBox2D R(ForceInit);
				int32 NOn = 0;
				const bool bOk = ScreenRect(PC, A, R, NOn);
				UE_LOG(LogTemp, Warning, TEXT("[LOOK-RECT] 札=%s label=%s x=%.0f y=%.0f w=%.0f h=%.0f vp=%dx%d 隅 %d/8 %s ｜ 距離 %.1fm"),
				       *P.Tag, Label, bOk ? R.Min.X : 0.0, bOk ? R.Min.Y : 0.0, bOk ? R.Max.X - R.Min.X : 0.0, bOk ? R.Max.Y - R.Min.Y : 0.0,
				       VX, VY, NOn, bOk ? TEXT("框内") : TEXT("🔴 框外"),
				       A ? FVector::Dist(A->GetActorLocation(), Me->GetActorLocation()) / M2CM : -1.f);
			};
			LogRect(TEXT("self"), Me);
			for (const FSubject& S : P.Subjects) { LogRect(*S.Label, S.Actor.Get()); }
			// ③ の経路の証人: 被写体がどの材（親のマスター材）で描かれ、その材が床の MPC を参照しているか
			UE_LOG(LogTemp, Warning, TEXT("[LOOK-SUBJ-MAT] 札=%s label=self%s"), *P.Tag, *SubjectMats(Me));
			for (const FSubject& S : P.Subjects) { UE_LOG(LogTemp, Warning, TEXT("[LOOK-SUBJ-MAT] 札=%s label=%s%s"), *P.Tag, *S.Label, *SubjectMats(S.Actor.Get())); }
			FVector CL = FVector::ZeroVector;
			FRotator CR = FRotator::ZeroRotator;
			PC->GetPlayerViewPoint(CL, CR);
			UE_LOG(LogTemp, Warning, TEXT("[LOOK-PROBE] カメラ 札=%s 位置 (%.0f,%.0f,%.0f) 向き (p%.1f,y%.1f) FOV %.1f"),
			       *P.Tag, CL.X, CL.Y, CL.Z, CR.Pitch, CR.Yaw, PC->PlayerCameraManager ? PC->PlayerCameraManager->GetFOVAngle() : -1.f);
		}
	}
	else if (P.Frame == ShotF + 1)
	{
		if (St.Kind == 1) { ExecAll(W, *St.Off); }
		else if (St.Kind == 4) { RestoreExtra(W, St); }
		else if (St.Kind == 2 || St.Kind == 3)
		{
			for (int32 i = 0; i < NumLightClasses; ++i) { GProbeSpec[i] = -1.f; }
			ApplyLightsNow(W);
		}
	}
	if (++P.Frame >= ShotF + 2)
	{
		P.Frame = 0;
		++P.State;
	}
}
