// XGearLookLB.cpp — 🔴 L-B（docs/82 の一斉適用・部品ごとに xgear.LB のビットで切れる）。説明は XGearLookLB.h
#include "XGearLookLB.h"

#include "XGearTuning.h"
#include "HAL/IConsoleManager.h"

static int32 GXGearLB = -1;
static FAutoConsoleVariableRef CVarXGearLB(TEXT("xgear.LB"), GXGearLB,
	TEXT("L-B（docs/82・描画と質感の再設計）の部品のビット: 1 光の釣り合い / 2 影 / 4 大気 / 8 空の層 / 16 床 v2 / 32 発光 / 64 結晶 v2。"
	     "-1 = 既定（XGearTuning::LB::DefaultBits）/ 0 = L-B の前の見え（C-2N-G）。切った部品だけが前に戻る（盤面 B に掛かる・盤面 A と TITLE には掛からない）"));
static FString GXGearLBParam;
static FAutoConsoleVariableRef CVarXGearLBParam(TEXT("xgear.LBParam"), GXGearLBParam,
	TEXT("L-B の値の上書き（測る・振る用）: \"名前=値:名前=値\"（例 SunLux=36:GemGain=1.2）。空 = XGearTuning.h の LB の値"));

namespace
{
	int32 GGen = 0;
	int32 GLastBits = -999;
	FString GLastParam = TEXT("<init>");
	TMap<FString, float> GParams;
}

int32 XGearLookLB::Bits() { return GXGearLB < 0 ? XGearTuning::LB::DefaultBits : GXGearLB; }
bool XGearLookLB::On(int32 Bit) { return (Bits() & Bit) != 0; }

float XGearLookLB::P(const TCHAR* Name, float Default)
{
	if (const float* V = GParams.Find(FString(Name))) { return *V; }
	return Default;
}

bool XGearLookLB::Has(const TCHAR* Name) { return GParams.Contains(FString(Name)); }

int32 XGearLookLB::Poll()
{
	if (GLastBits != Bits() || GLastParam != GXGearLBParam)
	{
		GLastBits = Bits();
		GLastParam = GXGearLBParam;
		GParams.Reset();
		static const TCHAR* Delims[] = { TEXT(":"), TEXT(","), TEXT(" ") };
		TArray<FString> Kv;
		GXGearLBParam.ParseIntoArray(Kv, Delims, 3, true);
		for (const FString& E : Kv)
		{
			FString K, V;
			if (E.Split(TEXT("="), &K, &V)) { GParams.Add(K.TrimStartAndEnd(), FCString::Atof(*V)); }
		}
		++GGen;
		UE_LOG(LogTemp, Warning, TEXT("[LB] %s（世代 %d）"), *Describe(), GGen);
	}
	return GGen;
}

int32 XGearLookLB::Generation() { return GGen; }

FString XGearLookLB::Describe()
{
	const int32 B = Bits();
	auto Bt = [&](int32 b) { return (B & b) ? TEXT("入") : TEXT("切"); };
	return FString::Printf(TEXT("xgear.LB %d（段 1: 光の釣り合い %s・影 %s・大気 %s・空の層 %s・床 v2 %s・発光 %s・結晶 v2 %s ｜ 段 2: 触れる部品 %s・触れない構造 %s・資産の上の層 %s・台地と縁 %s・密度 %s・ハローと広場 %s）・LBParam '%s'"),
	                       B, Bt(Light), Bt(Shadow), Bt(Atmos), Bt(Sky), Bt(Floor), Bt(Emis), Bt(Crystal), Bt(128), Bt(256), Bt(512), Bt(1024), Bt(2048), Bt(4096), *GXGearLBParam);
}
