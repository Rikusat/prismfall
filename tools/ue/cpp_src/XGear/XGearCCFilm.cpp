// XGearCCFilm — 紹介映像の UE 撮影の口。設計 = XGearCCFilm.h の頭。
#include "XGearCCFilm.h"
#include "XGearCCBoard.h"
#include "XGearCCTuning.h"   // 置き物の機体の実寸（HullLongestM × RoleHullK）
#include "XGearLookLA.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/StaticMeshComponent.h"
#include "Components/LightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/CollisionProfile.h"
#include "AssetRegistry/IAssetRegistry.h"
#include "AssetRegistry/AssetData.h"
#include "Engine/SkyLight.h"
#include "Engine/ExponentialHeightFog.h"
#include "Components/SkyLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"   // FScreenshotRequest
#include "UObject/StrongObjectPtr.h"

static FString GXGearCCFilm;
static FAutoConsoleVariableRef CVarXGearCCFilm(TEXT("xgear.CCFilm"), GXGearCCFilm,
	TEXT("CC 紹介映像の撮影（撮影用・試合では使わない）: 撮影の台本のファイル（tools/film/shots/<カット>.txt を ASCII の道へ写した物）。空 = 何もしない（既定）。"
	     "カメラを台本の道に沿って動かし、1 フレーム 1 枚を Saved/FilmShots へ書く。起動の引数 -UseFixedTimeStep -FPS=24 と組で使う"), ECVF_Cheat);

namespace
{
	struct FCamKey
	{
		float T = 0.f;
		FVector P = FVector::ZeroVector, Tg = FVector::ZeroVector;   // 盤面の m（x 東・y 北・z 上）
		float Fov = 60.f, Focus = 0.f, Fstop = 2.8f;
	};
	struct FShot
	{
		FString Name, OutDir;
		int32 Frames = 0, Warm = 48, Still = 0;
		float Fps = 24.f, Ease = 0.6f, Blur = 0.5f, BlurMax = 5.f, Sensor = 36.f, HaloZ = 30.f;
		float SunAz = -999.f, SunEl = -999.f;
		// 撮影の間だけの空と霧（試合の口に無い物）: 大気の空の色の掛け・空の光の色の掛け・霧の色・霧の濃さの倍率（始め → 終わり = 雲が晴れる）
		bool bAtmo = false, bSkyTint = false, bFogCol = false, bFogK = false;
		FLinearColor Atmo = FLinearColor::White, SkyTint = FLinearColor::White, FogCol = FLinearColor::White;
		float FogK0 = 1.f, FogK1 = 1.f, FogKT0 = 0.f, FogKT1 = 1.f;
		bool bHidePawns = true, bQuit = false;
		bool bHold = false;     // 🔴 撮影 第 2 段: キーの間を補間しない（その秒までの最後のキーに止まる）= 静止画を 1 本のランで向きを何通りか撮る。キーを移ったフレームはカメラの切り替えとして知らせる（前の向きの残像を残さない）
		TArray<FString> Exec, HideCls, HideTag;
		struct FMat { TArray<FString> Cls; FString Path; };
		TArray<FMat> Mats;      // 類 → 撮影の間だけ掛ける材（例: 光の線の類 → 高い所だけ残す材 / 拠点の色の床 → 中立の石）
		// 🔴 撮影 第 2 段（監督 2026-11-27）: at = 撮っている途中の決まったコマで流す命令（例: 前の余白 1 秒の後に可動橋を倒し始める）
		struct FAt { int32 Frame = 0; FString Cmd; bool bDone = false; };
		TArray<FAt> At;
		// prop = 置くだけの置き物（機体の資産の形だけ・当たり無し・動かさない・名札もチームの色の物も光も付けない）。
		//   行 = prop | 機体の鍵（/Game/XGear/AI/<鍵>）か資産の道 | x,y,z（盤面の m = 形の箱の中心）| 機首の方位,ピッチ,ロール（°・方位は盤面 = +X から反時計）| 最長辺 m（0 = 試合の ASSAULT の実寸）
		//   6 つ目 = 発光の倍率（省く = 資産のまま / 0 = 光の消えた姿）。資産の材に発光の欄（EmissiveStrength・EmissiveFactor）が在るときだけ効く = 効いた数を行に出す
		struct FProp { FString Key; FVector PosM = FVector::ZeroVector; FVector Rot = FVector::ZeroVector; float LongestM = 0.f; float Emis = -1.f; };
		TArray<FProp> Props;
		TArray<FCamKey> Keys;
	};
	FShot GShot;
	int32 GPhase = 0;       // 0 = まだ / 1 = 慣らし / 2 = 撮る / 3 = 済み
	int32 GFrame = 0, GWarmLeft = 0;
	FString GLoaded;
	TWeakObjectPtr<ACameraActor> GCam;
	TArray<TWeakObjectPtr<AActor>> GHide;
	struct FMatRun { TStrongObjectPtr<UMaterialInterface> Mat; TArray<TWeakObjectPtr<UStaticMeshComponent>> Comp; };
	TArray<FMatRun> GMatRun;
	TArray<TWeakObjectPtr<AActor>> GProps;

	FVector V3(const FString& S)
	{
		TArray<FString> F;
		S.ParseIntoArray(F, TEXT(","), true);
		return (F.Num() >= 3) ? FVector(FCString::Atof(*F[0]), FCString::Atof(*F[1]), FCString::Atof(*F[2])) : FVector::ZeroVector;
	}
	FVector ToUE(const FVector& M) { return FVector(M.X * 100.0, -M.Y * 100.0, M.Z * 100.0); }

	bool Load(const FString& Path)
	{
		TArray<FString> L;
		if (!FFileHelper::LoadFileToStringArray(L, *Path)) { return false; }
		GShot = FShot();
		for (const FString& Raw : L)
		{
			FString Ln = Raw.TrimStartAndEnd();
			if (Ln.IsEmpty() || Ln.StartsWith(TEXT("#"))) { continue; }
			TArray<FString> F;
			Ln.ParseIntoArray(F, TEXT("|"), false);
			for (FString& X : F) { X = X.TrimStartAndEnd(); }
			if (F.Num() < 2) { continue; }
			const FString& K = F[0];
			if (K == TEXT("name")) { GShot.Name = F[1]; }
			else if (K == TEXT("out")) { GShot.OutDir = F[1]; }
			else if (K == TEXT("frames")) { GShot.Frames = FCString::Atoi(*F[1]); }
			else if (K == TEXT("warm")) { GShot.Warm = FCString::Atoi(*F[1]); }
			else if (K == TEXT("fps")) { GShot.Fps = FCString::Atof(*F[1]); }
			else if (K == TEXT("ease")) { GShot.Ease = FCString::Atof(*F[1]); }
			else if (K == TEXT("blur")) { GShot.Blur = FCString::Atof(*F[1]); if (F.Num() > 2) { GShot.BlurMax = FCString::Atof(*F[2]); } }
			else if (K == TEXT("sensor")) { GShot.Sensor = FCString::Atof(*F[1]); }
			else if (K == TEXT("sun")) { GShot.SunAz = FCString::Atof(*F[1]); if (F.Num() > 2) { GShot.SunEl = FCString::Atof(*F[2]); } }
			else if (K == TEXT("atmo")) { const FVector C = V3(F[1]); GShot.Atmo = FLinearColor(C.X, C.Y, C.Z); GShot.bAtmo = true; }
			else if (K == TEXT("skytint")) { const FVector C = V3(F[1]); GShot.SkyTint = FLinearColor(C.X, C.Y, C.Z); GShot.bSkyTint = true; }
			else if (K == TEXT("fogcol")) { const FVector C = V3(F[1]); GShot.FogCol = FLinearColor(C.X, C.Y, C.Z); GShot.bFogCol = true; }
			else if (K == TEXT("fogk") && F.Num() > 2)
			{
				GShot.FogK0 = FCString::Atof(*F[1]); GShot.FogK1 = FCString::Atof(*F[2]); GShot.bFogK = true;
				if (F.Num() > 4) { GShot.FogKT0 = FCString::Atof(*F[3]); GShot.FogKT1 = FCString::Atof(*F[4]); }
			}
			else if (K == TEXT("hold")) { GShot.bHold = FCString::Atoi(*F[1]) != 0; }
			else if (K == TEXT("quit")) { GShot.bQuit = FCString::Atoi(*F[1]) != 0; }
			else if (K == TEXT("pawns")) { GShot.bHidePawns = FCString::Atoi(*F[1]) == 0; }
			else if (K == TEXT("exec")) { GShot.Exec.Add(F[1]); }
			else if (K == TEXT("hide")) { F[1].ParseIntoArray(GShot.HideCls, TEXT(":"), true); }
			else if (K == TEXT("hidetag")) { F[1].ParseIntoArray(GShot.HideTag, TEXT(":"), true); }
			else if (K == TEXT("at") && F.Num() > 2) { FShot::FAt A; A.Frame = FCString::Atoi(*F[1]); A.Cmd = F[2]; GShot.At.Add(A); }
			else if (K == TEXT("prop") && F.Num() > 3)
			{
				FShot::FProp Pr; Pr.Key = F[1]; Pr.PosM = V3(F[2]); Pr.Rot = V3(F[3]);
				if (F.Num() > 4) { Pr.LongestM = FCString::Atof(*F[4]); }
				if (F.Num() > 5) { Pr.Emis = FCString::Atof(*F[5]); }
				GShot.Props.Add(Pr);
			}
			else if (K == TEXT("mat") && F.Num() > 2) { FShot::FMat M; F[1].ParseIntoArray(M.Cls, TEXT(":"), true); M.Path = F[2]; GShot.Mats.Add(M); }
			else if (K == TEXT("key") && F.Num() >= 5)
			{
				FCamKey Q;
				Q.T = FCString::Atof(*F[1]);
				Q.P = V3(F[2]);
				Q.Tg = V3(F[3]);
				Q.Fov = FCString::Atof(*F[4]);
				if (F.Num() > 5) { Q.Focus = FCString::Atof(*F[5]); }
				if (F.Num() > 6) { Q.Fstop = FCString::Atof(*F[6]); }
				GShot.Keys.Add(Q);
			}
		}
		return GShot.Keys.Num() >= 1 && GShot.Frames > 0 && !GShot.OutDir.IsEmpty() && !GShot.Name.IsEmpty();
	}

	// キーの間 = Catmull-Rom（端は端のキーを重ねる）。時刻は全体に「ゆっくり入ってゆっくり出る」を Ease の割合で掛ける（等速にしない）
	template <typename T> T CR(const T& A, const T& B, const T& C, const T& D, float S)
	{
		const float S2 = S * S, S3 = S2 * S;
		return 0.5f * ((2.f * B) + (-A + C) * S + (2.f * A - 5.f * B + 4.f * C - D) * S2 + (-A + 3.f * B - 3.f * C + D) * S3);
	}
	FCamKey Sample(float TSec)
	{
		const TArray<FCamKey>& K = GShot.Keys;
		if (K.Num() == 1) { return K[0]; }
		if (GShot.bHold)
		{
			int32 h = 0;
			while (h < K.Num() - 1 && TSec >= K[h + 1].T - 1e-4f) { ++h; }
			return K[h];
		}
		const float T0 = K[0].T, T1 = K.Last().T;
		float U = FMath::Clamp((TSec - T0) / FMath::Max(1e-4f, T1 - T0), 0.f, 1.f);
		const float Sm = U * U * U * (U * (U * 6.f - 15.f) + 10.f);
		U = FMath::Lerp(U, Sm, FMath::Clamp(GShot.Ease, 0.f, 1.f));
		const float Te = T0 + U * (T1 - T0);
		int32 i = 0;
		while (i < K.Num() - 2 && Te > K[i + 1].T) { ++i; }
		const FCamKey& B = K[i];
		const FCamKey& C = K[i + 1];
		const FCamKey& A = K[FMath::Max(0, i - 1)];
		const FCamKey& D = K[FMath::Min(K.Num() - 1, i + 2)];
		const float S = FMath::Clamp((Te - B.T) / FMath::Max(1e-4f, C.T - B.T), 0.f, 1.f);
		FCamKey R;
		R.T = Te;
		R.P = CR(A.P, B.P, C.P, D.P, S);
		R.Tg = CR(A.Tg, B.Tg, C.Tg, D.Tg, S);
		// 画角・ピント・絞りは行き過ぎない補間（キーの間をなめらかに・Catmull-Rom は 5 m → 88 m の送りで 0 m 未満まで行き過ぎた = 実走 1-3 の頭の枚が全部ぼけた）。
		//   ピントの距離は対数で送る（近い所はゆっくり・遠い所は速く = 目に等速に見える）
		const float Ss = S * S * (3.f - 2.f * S);
		R.Fov = FMath::Lerp(B.Fov, C.Fov, Ss);
		R.Focus = (B.Focus > 0.01f && C.Focus > 0.01f) ? FMath::Exp(FMath::Lerp(FMath::Loge(B.Focus), FMath::Loge(C.Focus), Ss)) : FMath::Lerp(B.Focus, C.Focus, Ss);
		R.Fstop = FMath::Max(0.7f, FMath::Lerp(B.Fstop, C.Fstop, Ss));
		return R;
	}

	void PlaceCam(UWorld* W, float TSec)
	{
		ACameraActor* Cam = GCam.Get();
		if (!Cam) { return; }
		const FCamKey Q = Sample(TSec);
		const FVector P = ToUE(Q.P), Tg = ToUE(Q.Tg);
		if (GShot.bHold && !Cam->GetActorLocation().Equals(P, 1.0))
		{
			if (APlayerController* PC = W->GetFirstPlayerController()) { if (PC->PlayerCameraManager) { PC->PlayerCameraManager->SetGameCameraCutThisFrame(); } }
		}
		Cam->SetActorLocationAndRotation(P, (Tg - P).Rotation());
		UCameraComponent* C = Cam->GetCameraComponent();
		C->SetFieldOfView(Q.Fov);
		C->SetConstraintAspectRatio(false);
		C->PostProcessBlendWeight = 1.f;
		FPostProcessSettings& S = C->PostProcessSettings;
		XGearLookLA::ApplyCameraPPStandalone(S, W);   // 框のカメラと同じ = 試合のカメラと同じ後処理（L-A）
		S.bOverride_MotionBlurAmount = true; S.MotionBlurAmount = GShot.Blur;
		S.bOverride_MotionBlurMax = true; S.MotionBlurMax = GShot.BlurMax;
		S.bOverride_MotionBlurTargetFPS = true; S.MotionBlurTargetFPS = FMath::RoundToInt(GShot.Fps);
		const bool bDof = Q.Focus > 0.01f;
		S.bOverride_DepthOfFieldFocalDistance = true; S.DepthOfFieldFocalDistance = bDof ? Q.Focus * 100.f : 0.f;   // 0 = 被写界深度なし
		S.bOverride_DepthOfFieldFstop = true; S.DepthOfFieldFstop = Q.Fstop;
		S.bOverride_DepthOfFieldSensorWidth = true; S.DepthOfFieldSensorWidth = GShot.Sensor;
	}

	// 🔴 撮影 第 2 段: 置き物（機体の形だけ）。試合の機体（APawn）は使わない = 名札・チームの縁の光・足元の光・試合用の印が付いて来ない。当たり無し・動かさない・この起動の間だけ
	void SpawnProps(UWorld* W)
	{
		for (const TWeakObjectPtr<AActor>& AW : GProps) { if (AActor* A = AW.Get()) { A->Destroy(); } }
		GProps.Reset();
		UXGearCCBoard* CCB = UXGearCCBoard::Get(W);
		for (const FShot::FProp& Pr : GShot.Props)
		{
			UStaticMesh* SM = nullptr;
			float YawFix = 0.f;
			bool bFix = false;
			if (Pr.Key.StartsWith(TEXT("/"))) { SM = LoadObject<UStaticMesh>(nullptr, *Pr.Key); }
			else
			{
				TArray<FAssetData> Found;
				if (IAssetRegistry* AR = IAssetRegistry::Get()) { AR->GetAssetsByPath(FName(*FString::Printf(TEXT("/Game/XGear/AI/%s"), *Pr.Key)), Found, true); }
				for (const FAssetData& A : Found) { if (A.AssetClassPath.GetAssetName() == FName(TEXT("StaticMesh"))) { SM = Cast<UStaticMesh>(A.GetAsset()); break; } }
				if (CCB && SM) { bFix = CCB->GearYawFix(Pr.Key, YawFix); }
			}
			if (!SM)
			{
				// 資産が無い = 黙って代わりの形を置かない（docs/13 §16.5）
				UE_LOG(LogTemp, Error, TEXT("[CC-FILM] 🔴 置き物の形が無い: %s = 置かない"), *Pr.Key);
				continue;
			}
			const FBoxSphereBounds B = SM->GetBounds();
			const float LongM = (Pr.LongestM > 0.01f) ? Pr.LongestM : XGearCC::HullLongestM * XGearCC::RoleHullK[0];
			const float Sc = LongM * 100.f / (2.f * FMath::Max(float(B.BoxExtent.GetMax()), 1.f));
			// 向き: 盤面の方位（+X から反時計）→ UE のヨー = 符号が逆（y が鏡映）。資産の機首の補正（cc_gears.txt）を先に掛ける = 「方位」は機首の向く先
			const FQuat Q = FRotator(Pr.Rot.Y, -Pr.Rot.X, Pr.Rot.Z).Quaternion() * FRotator(0.f, YawFix, 0.f).Quaternion();
			const FVector Loc = ToUE(Pr.PosM) - Q.RotateVector(B.Origin * Sc);
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), Loc, Q.Rotator(), SP);
			if (!A) { continue; }
			UStaticMeshComponent* C = A->GetStaticMeshComponent();
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(SM);
			C->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);   // 当たりの名前で切る（SetCollisionEnabled だけだと資産の既定へ戻る = C-2P のレリックの件）
			A->SetActorEnableCollision(false);
			C->SetCastShadow(true);
			A->SetActorScale3D(FVector(Sc));
			A->Tags.Add(FName(TEXT("CC_FILM_PROP")));
			int32 NEmis = 0;
			FString MatNames;
			for (int32 m = 0; m < C->GetNumMaterials(); ++m)
			{
				UMaterialInterface* MI = C->GetMaterial(m);
				if (!MI) { continue; }
				float S0 = 0.f; FLinearColor C0 = FLinearColor::Black;
				const TCHAR* SName = TEXT("EmissiveIntensity");   // X-GEAR の機体の材（M_XGear_Crystal = 02_import_ai_assets.py）の発光の強さ。無ければ glTF の取り込みの名前
				bool bS = MI->GetScalarParameterValue(FName(SName), S0);
				if (!bS) { SName = TEXT("EmissiveStrength"); bS = MI->GetScalarParameterValue(FName(SName), S0); }
				const bool bC = MI->GetVectorParameterValue(FName(TEXT("EmissiveFactor")), C0);
				MatNames += FString::Printf(TEXT("%s%s（発光の強さ %s・発光の色 %s）"), m ? TEXT("・") : TEXT(""), *MI->GetName(), bS ? *FString::SanitizeFloat(S0) : TEXT("欄なし"), bC ? *C0.ToString() : TEXT("欄なし"));
				if (Pr.Emis >= 0.f && (bS || bC))
				{
					if (UMaterialInstanceDynamic* D = C->CreateDynamicMaterialInstance(m))
					{
						if (bS) { D->SetScalarParameterValue(FName(SName), S0 * Pr.Emis); }
						if (bC) { D->SetVectorParameterValue(FName(TEXT("EmissiveFactor")), C0 * Pr.Emis); }
						++NEmis;
					}
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-FILM] 置き物 %s の材: %s ｜ 発光の倍率 %s・掛けた材 %d 個"), *Pr.Key, *MatNames, Pr.Emis >= 0.f ? *FString::SanitizeFloat(Pr.Emis) : TEXT("資産のまま"), NEmis);
			GProps.Add(A);
			const FBox WB = C->Bounds.GetBox();
			UE_LOG(LogTemp, Warning, TEXT("[CC-FILM] 置き物 %s: 形 %s・中心 (%.1f, %.1f, %.1f) m・機首の方位 %.0f° ピッチ %.0f° ロール %.0f°（資産の機首の補正 %.0f°%s）・最長辺 %.2f m（× %.3f）｜ 置いた箱 %.2f × %.2f × %.2f m・底 z %.2f m ｜ 当たり無し・影あり・材 %d 個は資産のまま"),
			       *Pr.Key, *SM->GetName(), Pr.PosM.X, Pr.PosM.Y, Pr.PosM.Z, Pr.Rot.X, Pr.Rot.Y, Pr.Rot.Z, YawFix, bFix ? TEXT("") : TEXT("・表に無い = 0"), LongM, Sc,
			       WB.GetSize().X / 100.0, WB.GetSize().Y / 100.0, WB.GetSize().Z / 100.0, WB.Min.Z / 100.0, C->GetNumMaterials());
		}
	}

	void Gather(UWorld* W)
	{
		GHide.Reset();
		GMatRun.Reset();
		for (const FShot::FMat& M : GShot.Mats)
		{
			FMatRun R;
			R.Mat.Reset(LoadObject<UMaterialInterface>(nullptr, *M.Path));
			if (!R.Mat.IsValid()) { UE_LOG(LogTemp, Error, TEXT("[CC-FILM] 🔴 撮影の材が無い: %s（tools/film/film_assets.sh を回す）= 類 %s は前の見えのまま"), *M.Path, *FString::Join(M.Cls, TEXT(":"))); }
			GMatRun.Add(MoveTemp(R));
		}
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			AActor* A = *It;
			if (GShot.bHidePawns && A->IsA<APawn>()) { GHide.Add(A); continue; }
			bool bHide = false;
			int32 MatIdx = INDEX_NONE;
			for (const FName& T : A->Tags)
			{
				const FString TS = T.ToString();
				if (GShot.HideTag.Contains(TS)) { bHide = true; }
				if (TS.StartsWith(TEXT("CCK_CLS_")))
				{
					const FString Cls = TS.RightChop(8);
					// 類の名前の終わりの * = 前の一致（例 ISL_* = 中州の印の類の全部）
					for (const FString& H : GShot.HideCls) { if (H == Cls || (H.EndsWith(TEXT("*")) && Cls.StartsWith(H.LeftChop(1)))) { bHide = true; } }
					for (int32 k = 0; k < GShot.Mats.Num(); ++k)
					{
						for (const FString& H : GShot.Mats[k].Cls) { if (H == Cls || (H.EndsWith(TEXT("*")) && Cls.StartsWith(H.LeftChop(1)))) { MatIdx = k; } }
					}
				}
			}
			if (bHide) { GHide.Add(A); }
			else if (MatIdx != INDEX_NONE && GMatRun.IsValidIndex(MatIdx))
			{
				TInlineComponentArray<UStaticMeshComponent*> Cs(A);
				for (UStaticMeshComponent* C : Cs) { GMatRun[MatIdx].Comp.Add(C); }
			}
		}
	}

	float GFogBuilt = -1.f, GFogBuilt2 = -1.f;
	void EnforceSky(UWorld* W, float U01)
	{
		if (GShot.bAtmo)
		{
			for (TActorIterator<ASkyAtmosphere> It(W); It; ++It) { if (USkyAtmosphereComponent* C = It->GetComponent()) { C->SetSkyLuminanceFactor(GShot.Atmo); } break; }
		}
		if (GShot.bSkyTint)
		{
			for (TActorIterator<ASkyLight> It(W); It; ++It) { if (USkyLightComponent* C = It->GetLightComponent()) { if (C->GetLightColor() != GShot.SkyTint) { C->SetLightColor(GShot.SkyTint); } } break; }
		}
		if (GShot.bFogCol || GShot.bFogK)
		{
			for (TActorIterator<AExponentialHeightFog> It(W); It; ++It)
			{
				UExponentialHeightFogComponent* C = It->GetComponent();
				if (!C) { break; }
				if (GShot.bFogCol) { C->SetFogInscatteringColor(GShot.FogCol); }
				if (GShot.bFogK)
				{
					if (GFogBuilt < 0.f) { GFogBuilt = C->FogDensity; GFogBuilt2 = C->SecondFogData.FogDensity; }
					float S = FMath::Clamp((U01 - GShot.FogKT0) / FMath::Max(1e-3f, GShot.FogKT1 - GShot.FogKT0), 0.f, 1.f);
					S = S * S * (3.f - 2.f * S);
					const float K = FMath::Lerp(GShot.FogK0, GShot.FogK1, S);
					C->SetFogDensity(GFogBuilt * K);
					C->SetSecondFogDensity(GFogBuilt2 * K);
				}
				break;
			}
		}
	}

	void Enforce(UWorld* W)
	{
		for (const TWeakObjectPtr<AActor>& AW : GHide)
		{
			if (AActor* A = AW.Get()) { if (!A->IsHidden()) { A->SetActorHiddenInGame(true); } }
		}
		for (const FMatRun& R : GMatRun)
		{
			UMaterialInterface* M = R.Mat.Get();
			if (!M) { continue; }
			for (const TWeakObjectPtr<UStaticMeshComponent>& CW : R.Comp)
			{
				if (UStaticMeshComponent* C = CW.Get()) { for (int32 m = 0; m < C->GetNumMaterials(); ++m) { if (C->GetMaterial(m) != M) { C->SetMaterial(m, M); } } }
			}
		}
		if (GShot.SunAz > -900.f)
		{
			// 太陽の向き（撮影の間だけ）: az = 太陽の在る方位（盤面の °・+X から反時計）・el = 仰角。灯の向き = 光の進む向き = 太陽の在る向きの逆
			const float Az = FMath::DegreesToRadians(GShot.SunAz), El = FMath::DegreesToRadians(GShot.SunEl);
			const FVector ToSun = ToUE(FVector(FMath::Cos(El) * FMath::Cos(Az), FMath::Cos(El) * FMath::Sin(Az), FMath::Sin(El))).GetSafeNormal();
			for (TActorIterator<ADirectionalLight> It(W); It; ++It)
			{
				const FRotator R = (-ToSun).Rotation();
				if (!It->GetActorRotation().Equals(R, 0.01f)) { It->SetActorRotation(R); }
				break;
			}
		}
	}
}

void XGearCCFilm::Tick(UWorld* W, float Dt)
{
	if (GXGearCCFilm.IsEmpty() || !W || W->GetNetMode() == NM_DedicatedServer) { return; }
	APlayerController* PC = W->GetFirstPlayerController();
	if (!PC) { return; }
	if (GPhase == 0 || GLoaded != GXGearCCFilm)
	{
		GLoaded = GXGearCCFilm;
		if (!Load(GXGearCCFilm))
		{
			UE_LOG(LogTemp, Error, TEXT("[CC-FILM] 🔴 台本を読めない・キーか長さか出力が無い: %s"), *GXGearCCFilm);
			GPhase = 3;
			return;
		}
		for (const FString& Cmd : GShot.Exec) { if (GEngine) { GEngine->Exec(W, *Cmd); } }
		Gather(W);
		SpawnProps(W);   // 🔴 撮影 第 2 段: 置き物（Gather の後 = 隠す一覧に入らない）
		if (!GCam.IsValid())
		{
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			GCam = W->SpawnActor<ACameraActor>(ACameraActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
		}
		IFileManager::Get().MakeDirectory(*GShot.OutDir, true);
		GPhase = 1;
		GFrame = 0;
		GWarmLeft = FMath::Max(2, GShot.Warm);
		UE_LOG(LogTemp, Warning, TEXT("[CC-FILM] 始め %s: %d フレーム・%.0f コマ / 秒（この刻み %.4f 秒 = %s）・慣らし %d ｜ キー %d・命令 %d・隠すアクタ %d（機体 %s）・材を掛け替える部品 %d・途中の命令 %d・置き物 %d ｜ 出力 %s"),
		       *GShot.Name, GShot.Frames, GShot.Fps, Dt, FMath::IsNearlyEqual(Dt, 1.f / GShot.Fps, 0.0005f) ? TEXT("固定の刻み ✅") : TEXT("🔴 固定の刻みでない = -UseFixedTimeStep -FPS を付ける"),
		       GShot.Warm, GShot.Keys.Num(), GShot.Exec.Num(), GHide.Num(), GShot.bHidePawns ? TEXT("隠す") : TEXT("出す"), [](){ int32 N = 0; for (const FMatRun& R : GMatRun) { N += R.Comp.Num(); } return N; }(), GShot.At.Num(), GProps.Num(), *GShot.OutDir);
	}
	if (GPhase == 3)
	{
		// 撮り終えたら少し置いて終わる（台本の quit = 1・撮影の道具がそう書く）= 最後の 1 枚が書かれてから
		static int32 QuitWait = 30;
		if (GShot.bQuit && !FScreenshotRequest::IsScreenshotRequested() && --QuitWait == 0) { FPlatformMisc::RequestExit(false); }
		return;
	}
	Enforce(W);
	if (ACameraActor* Cam = GCam.Get()) { if (PC->GetViewTarget() != Cam) { PC->SetViewTarget(Cam); } }
	EnforceSky(W, (GPhase == 2 && GShot.Frames > 1) ? float(FMath::Min(GFrame, GShot.Frames - 1)) / float(GShot.Frames - 1) : 0.f);
	if (GPhase == 1)
	{
		PlaceCam(W, GShot.Keys[0].T);
		if (--GWarmLeft <= 0) { GPhase = 2; }
		return;
	}
	if (FScreenshotRequest::IsScreenshotRequested()) { return; }   // 前の 1 枚が書かれるまで進めない
	if (GFrame >= GShot.Frames)
	{
		GPhase = 3;
		const FString Done = GShot.OutDir / (GShot.Name + TEXT(".done"));
		FFileHelper::SaveStringToFile(FString::Printf(TEXT("frames=%d fps=%.0f\n"), GShot.Frames, GShot.Fps), *Done);
		UE_LOG(LogTemp, Warning, TEXT("[CC-FILM] 終了 %s: %d 枚 → %s"), *GShot.Name, GShot.Frames, *GShot.OutDir);
		return;
	}
	// 🔴 撮影 第 2 段: 決まったコマで流す命令（そのコマの枚を頼む前に流す = 効くのは次の刻みから）
	for (FShot::FAt& A : GShot.At)
	{
		if (!A.bDone && GFrame >= A.Frame)
		{
			A.bDone = true;
			if (GEngine) { GEngine->Exec(W, *A.Cmd); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-FILM] %s フレーム %d で命令: %s"), *GShot.Name, GFrame, *A.Cmd);
		}
	}
	PlaceCam(W, GShot.Keys[0].T + float(GFrame) / GShot.Fps);
	FScreenshotRequest::RequestScreenshot(GShot.OutDir / FString::Printf(TEXT("%s_%04d.png"), *GShot.Name, GFrame), false, false);
	if (GFrame % 24 == 0)
	{
		const FCamKey Q = Sample(GShot.Keys[0].T + float(GFrame) / GShot.Fps);
		UE_LOG(LogTemp, Warning, TEXT("[CC-FILM] %s フレーム %d / %d ｜ カメラ (%.1f, %.1f, %.1f) → (%.1f, %.1f, %.1f)・画角 %.1f°・ピント %.1f m・F %.1f ｜ 刻み %.4f 秒"),
		       *GShot.Name, GFrame, GShot.Frames, Q.P.X, Q.P.Y, Q.P.Z, Q.Tg.X, Q.Tg.Y, Q.Tg.Z, Q.Fov, Q.Focus, Q.Fstop, Dt);
	}
	++GFrame;
}
