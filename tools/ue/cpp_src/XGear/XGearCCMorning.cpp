// XGearCCMorning — 「朝」の空と光の 1 組と、見えの全状態の書き出し。設計 = XGearCCMorning.h の頭。
#include "XGearCCMorning.h"
#include "XGearCCProbe.h"   // 🔴 DIST1: 旗 XGEAR_WITH_PROBE（配る版 = 0 = 書き出しの計器を外す）
#include "XGearLookLA.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Engine/PointLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/UnrealType.h"

static int32 GXGearCCMorning = 0;
static FAutoConsoleVariableRef CVarXGearCCMorning(TEXT("xgear.CCMorning"), GXGearCCMorning,
	TEXT("CC 朝の空と光の 1 組（docs/80 §13.22・docs/83 §13.17）: 1 = 朝（淡い青空と白い雲・雲海・明るい石・霞む台地）/ 0 = 切（既定 = 今の夕暮れ → 夜）。"
	     "盤面 B だけ・見えだけ。明示の xgear.CCKit*・xgear.LBParam が勝つ。朝の間は夜の係数 0。🔴 記録用 = 試合の既定には入れていない"), ECVF_Cheat);
static FString GXGearCCLookDump;
#if XGEAR_WITH_PROBE   // 🔴 DIST1 [配る版で外した計器] xgear.CCLookDump（見えの全状態の書き出し = 測る用・閉じた口の名前を並べる表を持つ）
static FAutoConsoleVariableRef CVarXGearCCLookDump(TEXT("xgear.CCLookDump"), GXGearCCLookDump,
	TEXT("CC 見えの全状態の書き出し（測る用）: 札を入れると 40 フレーム後に Saved/XGearAuto/cclook_<札>.txt へ、太陽・空の光・大気・霧・空の雲・後処理・MPC・関係する口の読み戻しを書く。空 / - = 何もしない"), ECVF_Cheat);
#endif

bool XGearCCMorning::On() { return GXGearCCMorning != 0; }
const FString& XGearCCMorning::DumpTag() { return GXGearCCLookDump; }

bool XGearCCMorning::Param(const TCHAR* Name, float& Out)
{
	// 空の層（18 の LB_SKY_HLSL）と雲海（CSEA_HLSL）が MPC から読む値。夕暮れの値 = XGearTuning.h の LB::CC の同じ名前
	static const TMap<FString, float> T = {
		{ TEXT("SkyK"), 0.25f },         // 空の層（太陽の暈・霞の筋）の尺（夕暮れ = 1）
		{ TEXT("Cirrus"), 0.15f },       // 高い雲の筋の量（夕暮れ = 1）
		{ TEXT("CSeaRelief"), 30.f },    // 雲海のうねりの陰影（夕暮れ = 12）
		{ TEXT("CSeaLitR"), 1.0f }, { TEXT("CSeaLitG"), 1.0f }, { TEXT("CSeaLitB"), 1.03f }, { TEXT("CSeaLitK"), 2.6f },         // 雲海の明るい側（夕暮れ = 1.02, 0.88, 0.92 × 1.5）
		{ TEXT("CSeaShadeR"), 0.58f }, { TEXT("CSeaShadeG"), 0.63f }, { TEXT("CSeaShadeB"), 0.90f }, { TEXT("CSeaShadeK"), 2.6f },   // 雲海の暗い側（夕暮れ = 0.50, 0.46, 0.72 × 1.0）
	};
	if (const float* V = T.Find(FString(Name))) { Out = *V; return true; }
	return false;
}

FRotator XGearCCMorning::SunRotUE(float AzDeg, float ElDeg)
{
	const float Az = FMath::DegreesToRadians(AzDeg), El = FMath::DegreesToRadians(ElDeg);
	// 盤面（x 東・y 北・z 上）→ UE（x, −y, z）。灯の向き = 光の進む向き = 太陽の在る向きの逆
	const FVector ToSun = FVector(FMath::Cos(El) * FMath::Cos(Az) * 100.0, -FMath::Cos(El) * FMath::Sin(Az) * 100.0, FMath::Sin(El) * 100.0).GetSafeNormal();
	return (-ToSun).Rotation();
}

FLinearColor XGearCCMorning::GemSunDirBoard()
{
	const float Az = FMath::DegreesToRadians(V::GemSunAzDeg), El = FMath::DegreesToRadians(V::GemSunElDeg);
	return FLinearColor(FMath::Cos(El) * FMath::Cos(Az), FMath::Cos(El) * FMath::Sin(Az), FMath::Sin(El), 0.f);
}

FString XGearCCMorning::Describe()
{
	return FString::Printf(TEXT("xgear.CCMorning %d（%s）"), GXGearCCMorning, On() ? TEXT("朝") : TEXT("切 = 夕暮れ → 夜"));
}

namespace
{
	// 類の欄を全部（StopAt とその子の類が持つ欄だけ = アクタの部品に共通の欄は出さない）
	void DumpProps(TArray<FString>& Out, const TCHAR* Sec, const UObject* Obj, const UClass* StopAt)
	{
		if (!Obj) { Out.Add(FString::Printf(TEXT("%s|(none)|"), Sec)); return; }
		for (TFieldIterator<FProperty> It(Obj->GetClass()); It; ++It)
		{
			const FProperty* P = *It;
			const UClass* Owner = P->GetOwnerClass();
			if (!Owner || !Owner->IsChildOf(StopAt)) { continue; }
			if (P->IsA<FDelegateProperty>() || P->IsA<FMulticastDelegateProperty>()) { continue; }
			FString V;
			P->ExportTextItem_InContainer(V, Obj, nullptr, nullptr, PPF_None);
			Out.Add(FString::Printf(TEXT("%s|%s|%s"), Sec, *P->GetName(), *V.Replace(TEXT("\n"), TEXT(" "))));
		}
	}
	// 後処理の設定 = 上書きの旗が立っている欄だけ
	void DumpPP(TArray<FString>& Out, const TCHAR* Sec, const FPostProcessSettings& S)
	{
		const UScriptStruct* St = FPostProcessSettings::StaticStruct();
		int32 N = 0;
		for (TFieldIterator<FProperty> It(St); It; ++It)
		{
			const FBoolProperty* B = CastField<FBoolProperty>(*It);
			if (!B || !B->GetName().StartsWith(TEXT("bOverride_"))) { continue; }
			if (!B->GetPropertyValue_InContainer(&S)) { continue; }
			const FString Nm = B->GetName().RightChop(10);
			const FProperty* P = St->FindPropertyByName(FName(*Nm));
			FString V = TEXT("(欄が見つからない)");
			if (P) { V.Reset(); P->ExportTextItem_InContainer(V, &S, nullptr, nullptr, PPF_None); }
			Out.Add(FString::Printf(TEXT("%s|%s|%s"), Sec, *Nm, *V.Replace(TEXT("\n"), TEXT(" "))));
			++N;
		}
		Out.Add(FString::Printf(TEXT("%s|_overrides|%d"), Sec, N));
	}
	void DumpMPC(TArray<FString>& Out, const TCHAR* Sec, UWorld* W, const TCHAR* Path)
	{
		UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, Path);
		UMaterialParameterCollectionInstance* KI = KM ? W->GetParameterCollectionInstance(KM) : nullptr;
		if (!KI) { Out.Add(FString::Printf(TEXT("%s|(none)|%s"), Sec, Path)); return; }
		for (const FCollectionScalarParameter& P : KM->ScalarParameters)
		{
			float V = 0.f;
			KI->GetScalarParameterValue(P.ParameterName, V);
			Out.Add(FString::Printf(TEXT("%s|%s|%.5f"), Sec, *P.ParameterName.ToString(), V));
		}
		for (const FCollectionVectorParameter& P : KM->VectorParameters)
		{
			FLinearColor V = FLinearColor::Black;
			KI->GetVectorParameterValue(P.ParameterName, V);
			Out.Add(FString::Printf(TEXT("%s|%s|%.5f,%.5f,%.5f,%.5f"), Sec, *P.ParameterName.ToString(), V.R, V.G, V.B, V.A));
		}
	}
}

void XGearCCMorning::DumpLook(UWorld* W, const FString& Tag, const TArray<FString>& Extra)
{
#if XGEAR_WITH_PROBE
	if (!W) { return; }
	TArray<FString> L;
	L.Add(FString::Printf(TEXT("# cclook %s | map %s | section|name|value"), *Tag, *W->GetMapName()));
	L.Add(FString::Printf(TEXT("STATE|Morning|%d"), GXGearCCMorning));
	for (const FString& E : Extra) { L.Add(E); }
	// ── 関係する口（読み戻し）
	static const TCHAR* Cv[] = {
		TEXT("xgear.CCMorning"), TEXT("xgear.CCNight"), TEXT("xgear.CCNightT"), TEXT("xgear.LA"), TEXT("xgear.LAParam"), TEXT("xgear.LB"), TEXT("xgear.LBParam"), TEXT("xgear.LC"),
		TEXT("xgear.CCBoardV2"), TEXT("xgear.CCKitSun"), TEXT("xgear.CCKitSunRGB"), TEXT("xgear.CCKitSky"), TEXT("xgear.CCKitFog"), TEXT("xgear.CCKitAtmos"), TEXT("xgear.CCKitEV"),
		TEXT("xgear.CCKitEmis"), TEXT("xgear.CCKitSkyLum"), TEXT("xgear.CCKitAsset"), TEXT("xgear.CCMarkState"), TEXT("xgear.CCFilm"), TEXT("xgear.LookV"), TEXT("xgear.CCSkyFlow"), TEXT("xgear.CCSkyT"),
		TEXT("r.ScreenPercentage"), TEXT("r.MotionBlurQuality"), TEXT("r.DepthOfFieldQuality"), TEXT("r.ViewDistanceScale"), TEXT("r.Streaming.PoolSize"),
		TEXT("r.AntiAliasingMethod"), TEXT("sg.AntiAliasingQuality"), TEXT("sg.ShadowQuality"), TEXT("sg.PostProcessQuality"), TEXT("sg.EffectsQuality"), TEXT("sg.GlobalIlluminationQuality"),
		TEXT("sg.ReflectionQuality"), TEXT("sg.ViewDistanceQuality"), TEXT("sg.TextureQuality"), TEXT("sg.ShadingQuality"), TEXT("sg.FoliageQuality"),
		TEXT("r.DynamicGlobalIlluminationMethod"), TEXT("r.ReflectionMethod"), TEXT("r.Lumen.DiffuseIndirect.Allow"), TEXT("r.Lumen.Reflections.Allow"),
		TEXT("r.Shadow.Virtual.Enable"), TEXT("r.DistanceFieldAO"), TEXT("r.AmbientOcclusionLevels"), TEXT("r.BloomQuality"), TEXT("r.SSR.Quality"), TEXT("r.Tonemapper.Sharpen"),
		TEXT("r.DefaultFeature.AutoExposure"), TEXT("r.DefaultFeature.AutoExposure.Method"), TEXT("r.DefaultFeature.MotionBlur"), TEXT("r.DefaultFeature.Bloom"),
		TEXT("r.EyeAdaptation.ExponentialTransitionDistance"), TEXT("r.VolumetricCloud"), TEXT("r.VolumetricFog"), TEXT("r.SkyAtmosphere"), TEXT("r.SkyLight.RealTimeReflectionCapture"),
		TEXT("r.Shadow.MaxResolution"), TEXT("r.Shadow.DistanceScale"), TEXT("r.Shadow.CSM.MaxCascades") };
	for (const TCHAR* N : Cv)
	{
		const IConsoleVariable* C = IConsoleManager::Get().FindConsoleVariable(N);
		L.Add(FString::Printf(TEXT("CVAR|%s|%s"), N, C ? *C->GetString() : TEXT("(無い)")));
	}
	// ── 太陽
	int32 NSun = 0;
	for (TActorIterator<ADirectionalLight> It(W); It; ++It)
	{
		if (const UDirectionalLightComponent* S = Cast<UDirectionalLightComponent>(It->GetLightComponent()))
		{
			const FRotator R = S->GetComponentRotation();
			const FVector ToSun = -R.Vector();
			const FLinearColor C = S->GetLightColor();
			L.Add(FString::Printf(TEXT("SUN|_Rotation|pitch %.3f yaw %.3f roll %.3f"), R.Pitch, R.Yaw, R.Roll));
			L.Add(FString::Printf(TEXT("SUN|_BoardAzElDeg|%.2f,%.2f"), FMath::RadiansToDegrees(FMath::Atan2(-ToSun.Y, ToSun.X)), FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(ToSun.Z, -1.0, 1.0)))));
			L.Add(FString::Printf(TEXT("SUN|_ColorLinear|%.4f,%.4f,%.4f"), C.R, C.G, C.B));
			L.Add(FString::Printf(TEXT("SUN|_Visible|%d"), S->IsVisible() ? 1 : 0));
			DumpProps(L, TEXT("SUN"), S, ULightComponentBase::StaticClass());
		}
		++NSun;
		break;
	}
	L.Add(FString::Printf(TEXT("SUN|_count|%d"), NSun));
	// ── 空の光
	for (TActorIterator<ASkyLight> It(W); It; ++It)
	{
		if (const USkyLightComponent* S = It->GetLightComponent())
		{
			const FLinearColor C = S->GetLightColor();
			L.Add(FString::Printf(TEXT("SKYLIGHT|_ColorLinear|%.4f,%.4f,%.4f"), C.R, C.G, C.B));
			DumpProps(L, TEXT("SKYLIGHT"), S, ULightComponentBase::StaticClass());
		}
		break;
	}
	// ── 霧
	for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
	{
		if (const UExponentialHeightFogComponent* F = It->GetComponent())
		{
			L.Add(FString::Printf(TEXT("FOG|_LocationZm|%.2f"), F->GetComponentLocation().Z / 100.0));
			L.Add(FString::Printf(TEXT("FOG|_Visible|%d"), F->IsVisible() ? 1 : 0));
			DumpProps(L, TEXT("FOG"), F, UExponentialHeightFogComponent::StaticClass());
		}
		break;
	}
	// ── 大気と空の雲
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		if (const USkyAtmosphereComponent* SA = It->FindComponentByClass<USkyAtmosphereComponent>())
		{
			L.Add(FString::Printf(TEXT("ATMOS|_Hidden|%d"), It->IsHidden() ? 1 : 0));
			DumpProps(L, TEXT("ATMOS"), SA, USkyAtmosphereComponent::StaticClass());
		}
		if (const UVolumetricCloudComponent* VC = It->FindComponentByClass<UVolumetricCloudComponent>())
		{
			L.Add(FString::Printf(TEXT("CLOUD|_Hidden|%d"), It->IsHidden() ? 1 : 0));
			L.Add(FString::Printf(TEXT("CLOUD|_Visible|%d"), VC->IsVisible() ? 1 : 0));
			DumpProps(L, TEXT("CLOUD"), VC, UVolumetricCloudComponent::StaticClass());
			if (UMaterialInterface* M = VC->GetMaterial())
			{
				L.Add(FString::Printf(TEXT("CLOUDMAT|_Path|%s"), *M->GetPathName()));
				TArray<FMaterialParameterInfo> Inf;
				TArray<FGuid> Ids;
				M->GetAllScalarParameterInfo(Inf, Ids);
				for (const FMaterialParameterInfo& I : Inf) { float V = 0.f; if (M->GetScalarParameterValue(I, V)) { L.Add(FString::Printf(TEXT("CLOUDMAT|%s|%.5f"), *I.Name.ToString(), V)); } }
				Inf.Reset(); Ids.Reset();
				M->GetAllVectorParameterInfo(Inf, Ids);
				for (const FMaterialParameterInfo& I : Inf) { FLinearColor V; if (M->GetVectorParameterValue(I, V)) { L.Add(FString::Printf(TEXT("CLOUDMAT|%s|%.5f,%.5f,%.5f,%.5f"), *I.Name.ToString(), V.R, V.G, V.B, V.A)); } }
			}
		}
	}
	// ── 後処理（盤面の境界なしの後処理 + カメラに掛ける L-A の後処理）
	int32 NPpv = 0;
	for (TActorIterator<APostProcessVolume> It(W); It; ++It)
	{
		const FString Sec = FString::Printf(TEXT("PPV%d"), NPpv++);
		L.Add(FString::Printf(TEXT("%s|_Name|%s"), *Sec, *It->GetName()));
		L.Add(FString::Printf(TEXT("%s|_Unbound_Enabled_Priority_Weight|%d,%d,%.2f,%.2f"), *Sec, It->bUnbound ? 1 : 0, It->bEnabled ? 1 : 0, It->Priority, It->BlendWeight));
		DumpPP(L, *Sec, It->Settings);
	}
	{
		FPostProcessSettings S;
		XGearLookLA::ApplyCameraPPStandalone(S, W);
		DumpPP(L, TEXT("CAMPP"), S);
	}
	// ── MPC（材が読む値 = 石・床・結晶・空の層・雲海・夜）
	DumpMPC(L, TEXT("MPCKIT"), W, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit"));
	DumpMPC(L, TEXT("MPCLOOK"), W, TEXT("/Game/XGear/Materials/MPC_XGearLook.MPC_XGearLook"));
	// ── 点の光（ランタン・結晶の根・コアを染める灯）
	{
		int32 N[3] = { 0, 0, 0 }, On3[3] = { 0, 0, 0 };
		double Sum[3] = { 0.0, 0.0, 0.0 };
		static const TCHAR* Tg[3] = { TEXT("CCK_LANTERN_LIGHT"), TEXT("CCK_LB_ROOTLIGHT"), TEXT("CCK_LB_CORELIGHT") };
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			for (int32 k = 0; k < 3; ++k)
			{
				if (!It->Tags.Contains(FName(Tg[k]))) { continue; }
				const ULightComponent* C = It->GetLightComponent();
				++N[k];
				if (C && C->IsVisible()) { ++On3[k]; Sum[k] += C->Intensity; }
			}
		}
		for (int32 k = 0; k < 3; ++k) { L.Add(FString::Printf(TEXT("POINTLIGHTS|%s|on %d / %d ・ sum %.2f"), Tg[k], On3[k], N[k], Sum[k])); }
	}
	// ── カメラ（今の視点）
	if (const APlayerController* PC = W->GetFirstPlayerController())
	{
		if (PC->PlayerCameraManager)
		{
			const FMinimalViewInfo& Vw = PC->PlayerCameraManager->GetCameraCacheView();
			L.Add(FString::Printf(TEXT("CAMERA|_BoardPosM|%.2f,%.2f,%.2f"), Vw.Location.X / 100.0, -Vw.Location.Y / 100.0, Vw.Location.Z / 100.0));
			L.Add(FString::Printf(TEXT("CAMERA|_RotationUE|pitch %.2f yaw %.2f"), Vw.Rotation.Pitch, Vw.Rotation.Yaw));
			L.Add(FString::Printf(TEXT("CAMERA|_FOV|%.2f"), Vw.FOV));
			DumpPP(L, TEXT("CAMVIEWPP"), Vw.PostProcessSettings);
		}
	}
	const FString File = FPaths::ProjectSavedDir() / TEXT("XGearAuto") / FString::Printf(TEXT("cclook_%s.txt"), *Tag);
	const bool bOk = FFileHelper::SaveStringArrayToFile(L, *File, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Warning, TEXT("[CC-LOOKDUMP] xgear.CCLookDump %s: %d 行 → %s = %s ｜ %s"), *Tag, L.Num(), *File, bOk ? TEXT("✅") : TEXT("🔴 書けない"), *Describe());
#endif
}
