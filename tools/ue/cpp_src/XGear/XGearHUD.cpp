#include "XGearHUD.h"

#include "XGearF1GameMode.h"

#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "XGearGameMode.h"
#include "XGearMob.h"
#include "XGearPawn.h"
#include "XGearTuning.h"
#include "XGearVSGameMode.h"
#include "XGearWarden.h"

using namespace XGearTuning;

void AXGearHUD::DrawBar(float X, float Y, float W, float H, float Frac,
                        const FColor& Fill, const FColor& Back)
{
	DrawRect(FLinearColor(Back), X, Y, W, H);
	DrawRect(FLinearColor(Fill), X + 1, Y + 1, (W - 2) * FMath::Clamp(Frac, 0.f, 1.f), H - 2);
}

void AXGearHUD::DrawPlate(const FVector& WorldPos, const FString& Name, const FColor& Color,
                          float HpFrac)
{
	const FVector S = Project(WorldPos);
	if (S.Z <= 0.f)   // 背面
	{
		return;
	}
	UFont* Font = GEngine->GetSmallFont();
	float TW = 0.f, TH = 0.f;
	GetTextSize(Name, TW, TH, Font);
	const float X = S.X - TW * 0.5f;
	const float Y = S.Y - TH;
	// ピル背景（動画のネームプレート = 暗色角丸。角丸は省略 = 矩形で近似）
	DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), X - 6, Y - 3, TW + 12, TH + 5);
	DrawText(Name, FLinearColor(Color), X, Y, Font);
	if (HpFrac >= 0.f)
	{
		DrawBar(X - 6, Y + TH + 3, TW + 12, 4.f, HpFrac, Color, FColor(20, 20, 20, 180));
	}
}

void AXGearHUD::DrawMinimalPlayerHud()
{
	AXGearPawn* P = Cast<AXGearPawn>(GetOwningPawn());
	if (!P || !Canvas)
	{
		return;
	}
	UFont* Font = GEngine->GetSmallFont();
	const float H = Canvas->SizeY;

	// 左下: HP / Energy / RPMn の極小バー3本（数字なし = docs/21 §3h）
	const float BX = 24.f, BW = 170.f, BH = 7.f;
	float BY = H - 70.f;
	DrawBar(BX, BY, BW, BH, P->HPn(),
	        P->HPn() < 0.35f ? FColor(255, 60, 40) : FColor(90, 230, 120), FColor(15, 15, 20, 200));
	BY += BH + 4;
	DrawBar(BX, BY, BW, BH, P->Energy / EnergyMax, FColor(80, 210, 255), FColor(15, 15, 20, 200));
	BY += BH + 4;
	const float Rpm = FMath::Clamp(P->RPMn, 0.f, HND_BurstCap) / HND_BurstCap;
	DrawBar(BX, BY, BW, BH, Rpm,
	        P->RPMn > 1.0f ? FColor(255, 210, 80) : FColor(120, 140, 255), FColor(15, 15, 20, 200));
	if (P->bHndCharging)
	{
		DrawText(TEXT(">> BOOST"), FLinearColor(FColor(80, 210, 255)), BX + BW + 10, BY - 4, Font);
	}

	// 上中央: SESSION 残（小さく）
	if (AXGearVSGameMode* GM = AXGearVSGameMode::Get(GetWorld()))
	{
		const float Rem = GM->SessionRemaining();
		const FString T = Rem < 0.f ? FString(TEXT("∞"))
		                            : FString::Printf(TEXT("%d:%02d"), int32(Rem) / 60, int32(Rem) % 60);
		float TW = 0.f, TH = 0.f;
		GetTextSize(T, TW, TH, Font);
		DrawText(T, FLinearColor(FColor(220, 220, 235)), (Canvas->SizeX - TW) * 0.5f, 14.f, Font);
	}

	// v12: 上中央の下に フェーズ / スコア / 順位（製品 HUD。docs/26 §7a Q3 のスコアアタック）
	if (AXGearF1GameMode* F12 = AXGearF1GameMode::Get(GetWorld()))
	{
		const FString Ph = FString::Printf(TEXT("%s"), *F12->PhaseName());
		float PW = 0.f, PH2 = 0.f;
		GetTextSize(Ph, PW, PH2, Font);
		DrawText(Ph, FLinearColor(F12->IsConvergePhase() ? FColor(255, 120, 90)
		                                                : FColor(170, 175, 200)),
		         (Canvas->SizeX - PW) * 0.5f, 34.f, Font);
		const FString SR = FString::Printf(TEXT("SCORE %.0f    %d / %d 位"),
		                                   P->Score, F12->RankOf(P), F12->RankTotal());
		float SW = 0.f, SH = 0.f;
		GetTextSize(SR, SW, SH, Font);
		DrawText(SR, FLinearColor(FColor(235, 232, 245)), (Canvas->SizeX - SW) * 0.5f, 52.f, Font);
		if (P->EvoStage > 1 || P->OrbCount > 0)
		{
			const int32 Need = (P->EvoStage == 1) ? ORB_ToEvo2 : (P->EvoStage == 2 ? ORB_ToEvo3 : 0);
			const FString E = Need > 0
				? FString::Printf(TEXT("EVO %d   ORB %d/%d"), P->EvoStage, P->OrbCount, Need)
				: FString::Printf(TEXT("EVO %d   MAX"), P->EvoStage);
			float EW = 0.f, EH = 0.f;
			GetTextSize(E, EW, EH, Font);
			DrawText(E, FLinearColor(FColor(120, 235, 255)), (Canvas->SizeX - EW) * 0.5f, 70.f, Font);
		}
	}

	// 中央下: R-3 の警告（VULNERABLE / WARDEN 接近 / 免疫）— 極小 HUD でも死守
	FString Warn;
	FColor WC = FColor::Red;
	if (P->IsImmune())
	{
		Warn = TEXT("IMMUNITY");
		WC = FColor(120, 170, 255);
	}
	else if (P->IsVulnerable())
	{
		Warn = P->IsChasedByAnyWarden() ? TEXT("!!! WARDEN が来る — 回転を上げろ (Shift) !!!")
		                                : TEXT("!! VULNERABLE — 回転を上げろ (Shift) !!");
		const float Pulse = 0.6f + 0.4f * FMath::Sin(GetWorld()->GetTimeSeconds() * 8.f);
		WC = FColor(255, uint8(60 * Pulse), 40);
	}
	if (!Warn.IsEmpty())
	{
		float TW = 0.f, TH = 0.f;
		GetTextSize(Warn, TW, TH, Font);
		DrawText(Warn, FLinearColor(WC), (Canvas->SizeX - TW) * 0.5f, H - 120.f, Font);
	}

	// 右下: build tag（検収の生命線 — 極小 HUD でも常時 / D-3 の教訓）
	const FString Tag = FString(BuildTag);
	float TW = 0.f, TH = 0.f;
	GetTextSize(Tag, TW, TH, Font);
	DrawText(Tag, FLinearColor(FColor(120, 120, 130)), Canvas->SizeX - TW - 10.f, H - 22.f, Font);
}

void AXGearHUD::DrawHUD()
{
	Super::DrawHUD();
	if (!AXGearGameMode::VisualV8Enabled(GetWorld()))
	{
		return;   // VSlice/V0: 何も描かない（既存の AddOnScreenDebugMessage HUD が従来どおり）
	}
	// F1 = デバッグ HUD トグル（G-8。コンソール xgear.DebugHud でも切替可）
	if (PlayerOwner && PlayerOwner->WasInputKeyJustPressed(EKeys::F1))
	{
		AXGearGameMode::ToggleDebugHud();
		UE_LOG(LogTemp, Log, TEXT("[HUD] debug HUD %s（F1）"),
		       AXGearGameMode::DebugHudEnabled() ? TEXT("ON") : TEXT("OFF"));
	}
	if (AXGearGameMode::DebugHudEnabled())
	{
		return;   // デバッグ HUD 中は従来表示（Pawn::DrawDebug）に全面を譲る
	}

	APawn* Own = GetOwningPawn();
	const FVector Eye = Own ? Own->GetActorLocation() : FVector::ZeroVector;
	AXGearPawn* OwnGear = Cast<AXGearPawn>(Own);
	AActor* Lock = OwnGear ? OwnGear->GetLockTarget() : nullptr;

	// --- ネームプレート（docs/21 G-6: 種別色分け。v8.1: ロック対象は ▶名前◀ で強調） ---
	auto PlateName = [&](AActor* A, const FString& Name)
	{
		return (A == Lock) ? FString::Printf(TEXT("▶ %s ◀"), *Name) : Name;
	};
	for (TActorIterator<AXGearMob> It(GetWorld()); It; ++It)
	{
		if (It->MobState == EMobState::Dead
			|| FVector::Dist2D(It->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM)
		{
			continue;
		}
		FString Name = It->ModelKey;
		Name.RemoveFromStart(TEXT("MON_"));
		DrawPlate(It->GetActorLocation() + FVector(0, 0, 320.f), PlateName(*It, Name),
		          FColor(255, 160, 60), It->MobHpFrac());   // PE = 橙
	}
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		AXGearPawn* A = *It;
		if (A == Own || A->IsDying()
			|| FVector::Dist2D(A->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM)
		{
			continue;
		}
		if (A->IsStealth())
		{
			// v14 A-1: **消灯中はネームプレートも消える**。
			//   光を切ったのに名札が浮いていたら消灯の意味が消える（= 情報が漏れる）
			continue;
		}
		DrawPlate(A->GetActorLocation() + FVector(0, 0, 180.f), PlateName(A, TEXT("ENEMY X-GEAR")),
		          FColor(255, 70, 60), A->HPn());            // 敵機 = 赤（動画準拠の表記）
	}
	for (TActorIterator<AXGearWarden> It(GetWorld()); It; ++It)
	{
		if (FVector::Dist2D(It->GetActorLocation(), Eye) / M2CM > VIS_NameplateRangeM * 1.6f)
		{
			continue;
		}
		// 🔴 不具合25 要求4: 固定 13.5m ではなく**実際に見えているメッシュの上端**に置く。
		//    メッシュが無い/bounds 異常なら設計値（12m）へ退避する = 空中に浮かない
		const FVector PlateAt(It->GetActorLocation().X, It->GetActorLocation().Y,
		                      It->VisibleTopZCm() + 150.f);
		DrawPlate(PlateAt, PlateName(*It, TEXT("GUARDIAN")),
		          FColor(190, 110, 255), -1.f);              // Guardian = 紫・HP バー無し（不滅の圧）
	}

	// v8.1 設計変更5: ロック対象が画面外のとき、画面端に方向インジケータ
	if (Lock && Canvas)
	{
		const FVector S = Project(Lock->GetActorLocation() + FVector(0, 0, 200.f));
		const bool bOff = S.Z <= 0.f || S.X < 0 || S.X > Canvas->SizeX || S.Y < 0 || S.Y > Canvas->SizeY;
		if (bOff && OwnGear)
		{
			const FVector To = Lock->GetActorLocation() - OwnGear->GetActorLocation();
			const float DYaw = FMath::FindDeltaAngleDegrees(
				OwnGear->GetActorRotation().Yaw, To.GetSafeNormal2D().Rotation().Yaw);
			UFont* F = GEngine->GetSmallFont();
			const FString Ind = DYaw >= 0 ? TEXT("LOCK ▶") : TEXT("◀ LOCK");
			float TW = 0.f, TH = 0.f;
			GetTextSize(Ind, TW, TH, F);
			DrawText(Ind, FLinearColor(FColor(255, 200, 80)),
			         DYaw >= 0 ? Canvas->SizeX - TW - 8.f : 8.f, Canvas->SizeY * 0.45f, F);
		}
	}

	DrawMinimalPlayerHud();
}
