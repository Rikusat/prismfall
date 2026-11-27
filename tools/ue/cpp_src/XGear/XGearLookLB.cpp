// XGearLookLB.cpp — 🔴 L-B（docs/82 の一斉適用・部品ごとに xgear.LB のビットで切れる）。説明は XGearLookLB.h
#include "XGearLookLB.h"

#include "XGearTuning.h"
#include "HAL/IConsoleManager.h"
#include "XGearLookLA.h"
#include "XGearCCMorning.h"   // 朝の 1 組（docs/83 §13.17）= 明示の xgear.LBParam の下・既定の上の層
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Components/PrimitiveComponent.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"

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
	int32 GLastMorning = -1;   // 朝の口（xgear.CCMorning）が変わったら世代を進める = 値を読む所が配り直す
	FString GLastParam = TEXT("<init>");
	TMap<FString, float> GParams;
}

int32 XGearLookLB::Bits() { return GXGearLB < 0 ? XGearTuning::LB::DefaultBits : GXGearLB; }
bool XGearLookLB::On(int32 Bit) { return (Bits() & Bit) != 0; }

float XGearLookLB::P(const TCHAR* Name, float Default)
{
	if (const float* V = GParams.Find(FString(Name))) { return *V; }
	// 🔴 朝の 1 組: 明示の上書きが無いときだけ、朝の表の値（切れば前と同じ = Default）
	float MV = 0.f;
	if (XGearCCMorning::On() && XGearCCMorning::Param(Name, MV)) { return MV; }
	return Default;
}

bool XGearLookLB::Has(const TCHAR* Name) { return GParams.Contains(FString(Name)); }

int32 XGearLookLB::Poll()
{
	const int32 MorningNow = XGearCCMorning::On() ? 1 : 0;
	if (GLastBits != Bits() || GLastParam != GXGearLBParam || GLastMorning != MorningNow)
	{
		GLastBits = Bits();
		GLastMorning = MorningNow;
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

static int32 GXGearGearShadow = 0;
static FAutoConsoleVariableRef CVarXGearGearShadow(TEXT("xgear.GearShadow"), GXGearGearShadow,
	TEXT("機体（全モード・自機と bot）の影: 0 = 落とさない（既定・Ric 2026-11-13。本体は C-2 / D-3 から落としていない = 後から付く部品も外す）/ 1 = 本体だけ落とす（落とした場合の重さを測る対照）"));

void XGearLookLB::TickGearShadow(AActor* Pawn)
{
	if (!Pawn) { return; }
	struct FSt { int32 Applied = -99; double NextScan = 0.0; };
	static TMap<TWeakObjectPtr<AActor>, FSt> Map;
	static int32 Logged = 0;
	const double Now = FPlatformTime::Seconds();
	FSt& St = Map.FindOrAdd(Pawn);
	if (St.Applied == GXGearGearShadow && Now < St.NextScan) { return; }
	St.NextScan = Now + 0.5;
	const bool bBodyOn = GXGearGearShadow != 0;
	static const FName NameBody(TEXT("Body"));
	int32 NPrim = 0, NWas = 0, NChanged = 0;
	TInlineComponentArray<UPrimitiveComponent*> Comps(Pawn);
	for (UPrimitiveComponent* C : Comps)
	{
		if (!C) { continue; }
		++NPrim;
		const bool bWant = bBodyOn && C->GetFName() == NameBody;   // 1 のときも本体だけ（発光の板・刃の印は落とさないまま）
		if (C->CastShadow) { ++NWas; }
		if (bool(C->CastShadow) != bWant) { C->SetCastShadow(bWant); ++NChanged; }
	}
	if (St.Applied != GXGearGearShadow)
	{
		St.Applied = GXGearGearShadow;
		if (Logged++ < 40) { UE_LOG(LogTemp, Warning, TEXT("[LB-GEARSHADOW] %s: 描く部品 %d 個・影を落とす設定だった物 %d 個・切り替えた物 %d 個 → %s（xgear.GearShadow %d）"), *Pawn->GetName(), NPrim, NWas, NChanged, bBodyOn ? TEXT("本体だけ落とす（対照）") : TEXT("落とさない"), GXGearGearShadow); }
	}
	else if (NChanged > 0)
	{
		UE_LOG(LogTemp, Warning, TEXT("[LB-GEARSHADOW] %s: 後から付いた部品 %d 個の影を切り替えた（xgear.GearShadow %d）"), *Pawn->GetName(), NChanged, GXGearGearShadow);
	}
	if (Map.Num() > 256)
	{
		for (auto It = Map.CreateIterator(); It; ++It) { if (!It.Key().IsValid()) { It.RemoveCurrent(); } }
	}
}

// 🔴 段 3 の前半（PRISMFALL = F-2）: 走路の材（10_build_f2 の M_F2_TrackV102）が MPC_XGearLook の LBFloor / LBPool を読む。
//    値はモード別（XGearTuning::LB::PF）。xgear.LB のビット 16（床）/ 32（発光）で切れる（0 = 前の単色の材と同じ画）。確認部屋も同じ世界 = 同じ値。TITLE には掛けない。
//    交互の撮影（前後を同じランで）: xgear.LBSeq "0:-1" = xgear.LBSeqSec 秒ごとに xgear.LB を並びの値へ（L-A の xgear.LASeq と同じ作法）
static FString GXGearLBSeq;
static FAutoConsoleVariableRef CVarXGearLBSeq(TEXT("xgear.LBSeq"), GXGearLBSeq, TEXT("L-B: xgear.LB を並びの値へ順に切り替える（例 \"0:-1\"）= 同じランの前後の撮影"));
static float GXGearLBSeqSec = 3.f;
static FAutoConsoleVariableRef CVarXGearLBSeqSec(TEXT("xgear.LBSeqSec"), GXGearLBSeqSec, TEXT("L-B: xgear.LBSeq の 1 段の秒"));
static float GXGearLBSeqStart = 0.f;
static FAutoConsoleVariableRef CVarXGearLBSeqStart(TEXT("xgear.LBSeqStart"), GXGearLBSeqStart, TEXT("L-B: xgear.LBSeq を始める実秒（起動から）"));

void XGearLookLB::TickWorld(UWorld* W)
{
	if (!W) { return; }
	static double SeqT0 = -1.0;
	static int32 SeqIdx = -1;
	if (!GXGearLBSeq.IsEmpty())
	{
		const double NowR = FPlatformTime::Seconds();
		if (SeqT0 < 0.0) { SeqT0 = NowR; }
		const double El = NowR - SeqT0 - GXGearLBSeqStart;
		TArray<FString> Vals;
		static const TCHAR* SeqDelims[] = { TEXT(":"), TEXT(";"), TEXT(","), TEXT(" ") };
		GXGearLBSeq.Replace(TEXT("\""), TEXT("")).ParseIntoArray(Vals, SeqDelims, 4, true);
		if (El >= 0.0 && Vals.Num() > 0)
		{
			const int32 Idx = int32(El / FMath::Max(0.25, double(GXGearLBSeqSec)));
			if (Idx != SeqIdx)
			{
				SeqIdx = Idx;
				GXGearLB = FCString::Atoi(*Vals[Idx % Vals.Num()]);
				UE_LOG(LogTemp, Warning, TEXT("[LB-SEQ] 実秒 %.2f（起動から）→ xgear.LB %d（段 %d）"), NowR - SeqT0, GXGearLB, Idx);
			}
		}
	}
	Poll();
	if (XGearLookLA::Mode(W) != XGearLookLA::EMode::PF) { return; }
	static TWeakObjectPtr<UMaterialParameterCollection> Mpc;
	static TWeakObjectPtr<UWorld> LastW;
	static float LastF = -9.f, LastP = -9.f;
	static bool bMissLogged = false;
	const float F = On(Floor) ? P(TEXT("PFFloor"), XGearTuning::LB::PF::Floor) : 0.f;
	const float Pl = On(Emis) ? P(TEXT("PFPool"), XGearTuning::LB::PF::Pool) : 0.f;
	if (LastW.Get() == W && F == LastF && Pl == LastP) { return; }
	if (!Mpc.IsValid()) { Mpc = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/Materials/MPC_XGearLook.MPC_XGearLook")); }
	if (!Mpc.IsValid())
	{
		if (!bMissLogged) { bMissLogged = true; UE_LOG(LogTemp, Error, TEXT("[LB-PF] 🔴 MPC_XGearLook が無い = 走路の石の肌理と光の溜まりは効いていない（content の 10 / 16）")); }
		return;
	}
	UMaterialParameterCollectionInstance* I = W->GetParameterCollectionInstance(Mpc.Get());
	if (!I) { return; }
	const bool b1 = I->SetScalarParameterValue(FName(TEXT("LBFloor")), F);
	const bool b2 = I->SetScalarParameterValue(FName(TEXT("LBPool")), Pl);
	float RF = -1.f, RP = -1.f;
	I->GetScalarParameterValue(FName(TEXT("LBFloor")), RF);
	I->GetScalarParameterValue(FName(TEXT("LBPool")), RP);
	LastW = W; LastF = F; LastP = Pl;
	UE_LOG(LogTemp, Warning, TEXT("[LB-PF] PRISMFALL（F-2）: xgear.LB %d ｜ 走路の石の肌理 %.2f（読み戻し %.2f）・縁の線の光の溜まり %.2f（読み戻し %.2f）%s ｜ 光の釣り合い・影・大気・空・結晶 v2 は写していない（F-2 は今の暗さのまま・承認済みの結晶の見えは凍結）"),
	       Bits(), F, RF, Pl, RP, (b1 && b2) ? TEXT("") : TEXT(" ｜ 🔴 MPC に LBFloor / LBPool が無い（10_build_f2 を建て直す）"));
}

FString XGearLookLB::Describe()
{
	const int32 B = Bits();
	auto Bt = [&](int32 b) { return (B & b) ? TEXT("入") : TEXT("切"); };
	return FString::Printf(TEXT("xgear.LB %d（段 1: 光の釣り合い %s・影 %s・大気 %s・空の層 %s・床 v2 %s・発光 %s・結晶 v2 %s ｜ 段 2: 触れる部品 %s・触れない構造 %s・資産の上の層 %s・台地と縁 %s・密度 %s・ハローと広場 %s）・LBParam '%s'"),
	                       B, Bt(Light), Bt(Shadow), Bt(Atmos), Bt(Sky), Bt(Floor), Bt(Emis), Bt(Crystal), Bt(128), Bt(256), Bt(512), Bt(1024), Bt(2048), Bt(4096), *GXGearLBParam)
	       + FString::Printf(TEXT(" ｜ 段 C: 近い台地の資産（8192）%s・遮蔽の混ぜ（16384）%s"), Bt(8192), Bt(16384))
	       + (XGearCCMorning::On() ? (TEXT(" ｜ ") + XGearCCMorning::Describe()) : FString());
}
