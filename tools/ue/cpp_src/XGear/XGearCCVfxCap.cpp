// XGearCCVfxCap — 見えの連写の口（開発の版だけ・RI1 VFX の磨き込み・CRIT_polish.md §4）。試合の動きと設定には触れない = 枚を書くだけ。
//   口 xgear.CCCap "<置き場/名前> <枚数> <何フレームごと> <HUD 0|1>" … その時から続けて撮る（名前_0000.jpg …・xgear.CCRoleScriptFile の行から試合の秒で打つ）
//     <枚数> の代わりに 0.10/0.30/1.42 のように「/」で区切った秒 = 始めた時からの決まった秒の 1 枚ずつ（続くコマを全部は書かない = C: の余り）
//   口 xgear.CCCapQuit <試合の秒> … その秒を過ぎて、撮り残しが無ければ終わる
//   固定の刻み（起動の引数 -UseFixedTimeStep -FPS=60）と組にすると、1 フレーム = 1/60 秒（描く速さに依らない）。
//   🔴 UE の自動の撮り（XGearAuto・_archive）を通らない = 写しを作らない（C: の余りのため）。1 枚ごとに試合の秒と自機の所をログと <名前>.txt へ書く。
#include "XGearCCVfxCap.h"

#if !UE_BUILD_SHIPPING
#include "XGearCCGameState.h"
#include "XGearCCPawn.h"
#include "XGearCCCfg.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Camera/PlayerCameraManager.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	FString GCap;
	FAutoConsoleVariableRef CVarCap(TEXT("xgear.CCCap"), GCap, TEXT("CC 見えの連写（開発の版だけ）: \"<置き場/名前> <枚数> <何フレームごと> <HUD 0|1>\" = 今から続けて撮る（JPG・_archive を通らない）"), ECVF_Cheat);
	float GCapQuit = 0.f;
	FAutoConsoleVariableRef CVarCapQuit(TEXT("xgear.CCCapQuit"), GCapQuit, TEXT("CC 見えの連写（開発の版だけ）: この試合の秒を過ぎて撮り残しが無ければ終わる（0 = 終わらない）"), ECVF_Cheat);
	struct FCapJob { FString Path; int32 N = 0, Every = 1, Done = 0, Wait = 0; bool bUi = false; FString Rows; TArray<float> At; float T0 = 0.f; };
	TArray<FCapJob> GJobs;
	int32 GShots = 0, GMiss = 0;
	bool bBye = false;
}

void XGearCCVfxCap::Tick(UWorld* W, float Dt)
{
	if (!W || W->GetNetMode() == NM_DedicatedServer) { return; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(W);
	const float E = GS ? GS->Elapsed() : 0.f;
	if (!GCap.IsEmpty())
	{
		TArray<FString> P;
		GCap.ParseIntoArray(P, TEXT(" "), true);
		GCap.Reset();
		if (P.Num() >= 2)
		{
			FCapJob J; J.Path = P[0]; J.N = FMath::Clamp(FCString::Atoi(*P[1]), 1, 2000); J.Every = P.Num() > 2 ? FMath::Clamp(FCString::Atoi(*P[2]), 1, 600) : 1; J.bUi = P.Num() > 3 && FCString::Atoi(*P[3]) != 0; J.T0 = E;
			if (P[1].Contains(TEXT("/"))) { TArray<FString> Sl; P[1].ParseIntoArray(Sl, TEXT("/"), true); for (const FString& S1 : Sl) { J.At.Add(FCString::Atof(*S1)); } J.N = J.At.Num(); }
			IFileManager::Get().MakeDirectory(*FPaths::GetPath(J.Path), true);
			UE_LOG(LogTemp, Warning, TEXT("[CC-CAP] 始め %s: %d 枚・%d フレームごと・HUD %d ｜ 試合 %.3f 秒・この刻み %.4f 秒（%s）"), *J.Path, J.N, J.Every, J.bUi ? 1 : 0, E, Dt,
			       FMath::IsNearlyEqual(Dt, 1.f / 60.f, 0.0003f) ? TEXT("固定の刻み ✅") : TEXT("🔴 1/60 秒でない = -UseFixedTimeStep -FPS=60 を付ける"));
			GJobs.Add(J);
		}
	}
	if (GJobs.Num() > 0)
	{
		FCapJob& J = GJobs[0];
		--J.Wait;
		if (J.At.Num() > 0 ? (E - J.T0 >= J.At[J.Done] - 0.0005f && J.Wait <= 0) : J.Wait <= 0)
		{
			if (FScreenshotRequest::IsScreenshotRequested()) { ++GMiss; J.Wait = 1; }   // 前の 1 枚がまだ = 1 フレーム待つ（数える）
			else
			{
				FScreenshotRequest::RequestScreenshot(FString::Printf(TEXT("%s_%04d.jpg"), *J.Path, J.Done), J.bUi, false);
				const APlayerController* PC = W->GetFirstPlayerController();
				const AXGearCCPawn* Me = PC ? Cast<AXGearCCPawn>(PC->GetPawn()) : nullptr;
				const FVector L = Me ? Me->GetActorLocation() : FVector::ZeroVector;
				FVector Cp = FVector::ZeroVector; FRotator Cr = FRotator::ZeroRotator;
				if (PC) { PC->GetPlayerViewPoint(Cp, Cr); }
				J.Rows += FString::Printf(TEXT("%d %.4f %.1f %.1f %.1f %.2f ｜ %.1f %.1f %.1f %.3f %.3f %.3f\n"), J.Done, E, L.X, L.Y, L.Z, Me ? float(Me->GetActorRotation().Yaw) : 0.f, Cp.X, Cp.Y, Cp.Z, Cr.Pitch, Cr.Yaw, (PC && PC->PlayerCameraManager) ? PC->PlayerCameraManager->GetFOVAngle() : 0.f);   // ｜ の右 = カメラの場所・上下・左右・画角（下見を同じカメラで描くため）
				++J.Done; ++GShots; J.Wait = J.At.Num() > 0 ? 1 : J.Every;
				if (J.Done >= J.N)
				{
					FFileHelper::SaveStringToFile(J.Rows, *(J.Path + TEXT(".txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
					UE_LOG(LogTemp, Warning, TEXT("[CC-CAP] 終わり %s: %d 枚・試合 %.3f 秒・待たされた %d 回"), *J.Path, J.Done, E, GMiss);
					GJobs.RemoveAt(0);
				}
			}
		}
	}
	if (GCapQuit > 0.f && E > GCapQuit && GJobs.Num() == 0 && GCap.IsEmpty() && !bBye && !FScreenshotRequest::IsScreenshotRequested())
	{
		bBye = true;
		UE_LOG(LogTemp, Warning, TEXT("[CC-CAP] 全部 済み: %d 枚・試合 %.2f 秒 = 終わる"), GShots, E);
		FPlatformMisc::RequestExit(false);
	}
}
#else
void XGearCCVfxCap::Tick(UWorld*, float) {}
#endif
