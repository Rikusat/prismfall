// XGearLookLC.cpp — 🔴 L-C 段 C（引き算の運用・全モード）。説明は XGearLookLC.h
#include "XGearLookLC.h"

#include "XGearTuning.h"
#include "HAL/IConsoleManager.h"
#include "Engine/World.h"

static int32 GXGearLC = -1;
static FAutoConsoleVariableRef CVarXGearLC(TEXT("xgear.LC"), GXGearLC,
	TEXT("L-C（docs/80 §13.14・軽くするための描画の設定・全モード）のビット: 1 = TSR の質 2（sg.AntiAliasingQuality 2）/ 2 = モーションブラー無し（r.MotionBlurQuality 0）。"
	     "-1 = 既定（XGearTuning::LC::DefaultBits）/ 0 = L-C の前（起動のときの値へ戻す）。SSAO と影は残す"));

int32 XGearLookLC::Bits() { return GXGearLC < 0 ? XGearTuning::LC::DefaultBits : GXGearLC; }
bool XGearLookLC::On(int32 Bit) { return (Bits() & Bit) != 0; }

FString XGearLookLC::Describe()
{
	const int32 B = Bits();
	return FString::Printf(TEXT("xgear.LC %d（TSR の質 2 %s・モーションブラー無し %s）"), B, (B & TsrQ2) ? TEXT("入") : TEXT("切"), (B & NoMotionBlur) ? TEXT("入") : TEXT("切"));
}

void XGearLookLC::TickWorld(UWorld* W)
{
	static int32 Applied = -999;
	static int32 BootAAQ = -1, BootMB = -1;
	const int32 B = Bits();
	if (B == Applied) { return; }
	IConsoleManager& CM = IConsoleManager::Get();
	IConsoleVariable* CvAAQ = CM.FindConsoleVariable(TEXT("sg.AntiAliasingQuality"));
	IConsoleVariable* CvMB = CM.FindConsoleVariable(TEXT("r.MotionBlurQuality"));
	IConsoleVariable* CvHist = CM.FindConsoleVariable(TEXT("r.TSR.History.ScreenPercentage"));
	IConsoleVariable* CvAAM = CM.FindConsoleVariable(TEXT("r.AntiAliasingMethod"));
	if (!CvAAQ || !CvMB)
	{
		Applied = B;
		UE_LOG(LogTemp, Error, TEXT("[LC] 🔴 sg.AntiAliasingQuality / r.MotionBlurQuality が見つからない = L-C の設定は効いていない"));
		return;
	}
	if (Applied == -999)
	{
		// 起動のときの値（= L-C の前の値）を 1 回だけ控える。xgear.LC 0 はここへ戻す
		BootAAQ = CvAAQ->GetInt();
		BootMB = CvMB->GetInt();
	}
	Applied = B;
	const int32 WantAAQ = (B & TsrQ2) ? XGearTuning::LC::AAQuality : BootAAQ;
	const int32 WantMB = (B & NoMotionBlur) ? XGearTuning::LC::MotionBlurQuality : BootMB;
	if (CvAAQ->GetInt() != WantAAQ) { CvAAQ->Set(WantAAQ, ECVF_SetByConsole); }
	if (CvMB->GetInt() != WantMB) { CvMB->Set(WantMB, ECVF_SetByConsole); }
	UE_LOG(LogTemp, Warning, TEXT("[LC] %s ｜ 起動のときの値 sg.AntiAliasingQuality %d・r.MotionBlurQuality %d ｜ 読み戻し sg.AntiAliasingQuality %d・r.TSR.History.ScreenPercentage %.0f・r.MotionBlurQuality %d・r.AntiAliasingMethod %d ｜ SSAO と影は触らない"),
	       *Describe(), BootAAQ, BootMB, CvAAQ->GetInt(), CvHist ? CvHist->GetFloat() : -1.f, CvMB->GetInt(), CvAAM ? CvAAM->GetInt() : -1);
}
