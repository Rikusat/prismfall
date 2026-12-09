// XGearCCSoundAmb — 環境音の一新（Ric 2026-12-09・docs/78 §5z-21）。説明はヘッダ。
#include "XGearCCSoundAmb.h"
#include "XGearCCSound.h"
#include "XGearCCBoard.h"
#include "XGearCCExt.h"
#include "XGearCCPawn.h"
#include "XGearCCSkyFlow.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundWave.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundAttenuation.h"
#include "Kismet/GameplayStatics.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Misc/PackageName.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

// 🔴 中の物は XGearCCSoundAmb の内の無名の箱に置く（まとめてコンパイルされても、ほかのファイルの同じ名前とぶつからない）
namespace XGearCCSoundAmb
{
namespace
{
	int32 GAmbV2 = 1;
	FAutoConsoleVariableRef CVarAmbV2(TEXT("xgear.CCSfxAmbV2"), GAmbV2, TEXT("CC 環境音の一新（docs/78 §5z-21）: 1 = 新しい環境音（土台 2・コアの中 2・場所の音 3 = 既定）/ 0 = 前の環境音（4 つの空のループ・雲海の風・結晶の粒）へ戻す"));
	float GBedGain = 1.f;
	FAutoConsoleVariableRef CVarBedGain(TEXT("xgear.CCSfxAmbBedGain"), GBedGain, TEXT("CC 環境音: 土台とコアの中の空気の音量の倍率（既定 1）"));
	float GPlaceGain = 1.f;
	FAutoConsoleVariableRef CVarPlaceGain(TEXT("xgear.CCSfxAmbPlaceGain"), GPlaceGain, TEXT("CC 環境音: 場所に置く音（縁・橋・結晶）の音量の倍率（既定 1）"));
	float GNightSec = 6.f;
	FAutoConsoleVariableRef CVarNightSec(TEXT("xgear.CCSfxAmbNightSec"), GNightSec, TEXT("CC 環境音: 昼の土台 → 夜の土台へ移す秒（既定 6）"));
	float GCoreSec = 0.75f;
	FAutoConsoleVariableRef CVarCoreSec(TEXT("xgear.CCSfxAmbCoreSec"), GCoreSec, TEXT("CC 環境音: コアに入った / 出た時に土台 ↔ コアの中の空気を切り替える秒（既定 0.75）"));
	float GCoreLpHz = 2200.f;
	FAutoConsoleVariableRef CVarCoreLpHz(TEXT("xgear.CCSfxAmbCoreLpHz"), GCoreLpHz, TEXT("CC 環境音: コアの中に居る間、外の音の高い音を削る周波数 Hz（既定 2200・20000 以上 = 削らない）"));
	float GCoreOutGain = 0.6f;
	FAutoConsoleVariableRef CVarCoreOutGain(TEXT("xgear.CCSfxAmbCoreOutGain"), GCoreOutGain, TEXT("CC 環境音: コアの中に居る間の、外の場所の音の音量の倍率（既定 0.6）"));
	// 🔴 tune5（docs/78 §5z-28・Ric 2026-12-10「コアの中の空気 A4-2・A4-3 = コアに入るたびに交互」）
	int32 GCoreAlt = 1;
	FAutoConsoleVariableRef CVarCoreAlt(TEXT("xgear.CCSfxAmbCoreAlt"), GCoreAlt, TEXT("CC 環境音（docs/78 §5z-28）: コアの中の空気 A4-2・A4-3 の選び方。1 = コアに入るたびに交互（既定・世界の始めの 1 回目は A4-2）/ 0 = 前（空に合わせる = 朝・昼・夕焼け A4-2・夜 A4-3）"));
	float GCoreAltGapSec = 3.f;
	FAutoConsoleVariableRef CVarCoreAltGap(TEXT("xgear.CCSfxAmbCoreAltGapSec"), GCoreAltGapSec, TEXT("CC 環境音（docs/78 §5z-28）: 交互の時、コアの外にこの秒より長く居てから入った時だけ次の 1 本へ替える（既定 3 = 縁で出入りを繰り返しても空気が跳ばない・0 = 入るたびに替える）"));
	int32 GAmbLog = 0;
	FAutoConsoleVariableRef CVarAmbLog(TEXT("xgear.CCSfxAmbLog"), GAmbLog, TEXT("CC 環境音: 1 = [CC-AMB] の状態の行を 2 秒ごとに（既定 0 = 10 秒ごと）/ 2 = 1 + 床の格子を Saved/XGearAuto/amb_grid.txt に書き出す（図の元）"));

	// 音の並び（表 data/audio/cc_amb_manifest.json と同じ名前）
	enum { WBedDay, WBedNight, WCoreA, WCoreB, WEdge, WBridge, WCrystal, WCount };
	const TCHAR* GWName[WCount] = { TEXT("XGEAR_amb_A1_sky_bed_1"), TEXT("XGEAR_amb_A6_night_bed_3"), TEXT("XGEAR_amb_A4_core_interior_2"), TEXT("XGEAR_amb_A4_core_interior_3"),
	                                TEXT("XGEAR_amb_A2_edge_updraft_1_L"), TEXT("XGEAR_amb_A3_bridge_wind_3_L"), TEXT("XGEAR_amb_A5_crystal_hum_3_L") };
	// 音量の基（原本の実効 −18〜−20 dBFS）。🔴 録音で合わせた（2026-12-09・台本 61）: 土台 0.30 = 出口で −32 dBFS = 前の環境音（−46.7 dBFS）より 15 dB 大きく、技の音（−28〜−32）と並んだ → 0.12（出口で約 −40 dBFS = 前より約 7 dB 大きい）。
	//    場所の音は計算より約 9 dB 小さく出た（基 0.5・一番近い時に出口で −37 dBFS）→ 0.70（約 −34 dBFS = 土台より約 6 dB 上）。コアの中 = 0.15（約 −38 dBFS）
	const float GBedBase[4] = { 0.12f, 0.12f, 0.15f, 0.15f };
	// 場所に置く音の種類: 0 = 縁と落とし口（A2）/ 1 = 可動橋（A3）/ 2 = 結晶（A5）
	struct FKind { int32 Wave; int32 Slots; float NearM, FarM, Base; const TCHAR* Label; };
	const FKind GKind[3] = { { WEdge, 3, 2.f, 16.f, 0.70f, TEXT("縁") }, { WBridge, 2, 6.f, 45.f, 0.70f, TEXT("橋") }, { WCrystal, 2, 4.f, 32.f, 0.70f, TEXT("結晶") } };
	constexpr int32 NBed = 4, NSlot = 7, NComp = NBed + NSlot;   // 部品の並び = 土台 4 + 場所 7（縁 3・橋 2・結晶 2）
	const int32 GSlotKind[NSlot] = { 0, 0, 0, 1, 1, 2, 2 };

	struct FEm { FVector P = FVector::ZeroVector; int32 Kind = 0; float Pitch = 1.f; int32 Bridge = -1; float Along = 0.f; bool bOutCore = true; FString Name; };
	TArray<FEm> GEm;
	FVector BridgePos(const FEm& E);
	struct FSlot { int32 Em = -1; float Cur = 0.f; float Dist = 0.f; };
	FSlot GSlot[NSlot];
	int32 GChosen[3][3] = { { -1, -1, -1 }, { -1, -1, -1 }, { -1, -1, -1 } };   // 種類ごとの、今 選ばれている点（近い順）
	float GBedCur[NBed] = { 0.f, 0.f, 0.f, 0.f };
	float GNight = 0.f, GCore = 0.f;
	bool bNightInit = false;
	bool bInsideNow = false;
	int32 GCoreSel = 0;          // 🔴 tune5: 交互の今の 1 本（0 = A4-2 / 1 = A4-3）
	float GCoreSelW = 0.f;       // A4-2 → A4-3 の重ね替えの重み（0〜1・コアの外で消え切っている時はすぐ合わせる）
	double GCoreOutT = -1.0;     // コアから出た時刻（壁の時計・-1 = この世界でまだ出ていない）
	int32 NEnterWorld = 0, NAltFlip = 0, NAltKeep = 0;   // この世界の入りの数（世界ごと）・替えた・短く出ただけで替えなかった（累計）
	FVector GCoreW = FVector::ZeroVector; float GCoreRCm = 3100.f;

	// 作る段: 0 = まだ / 1 = 縁を探している（格子）/ 2 = 済み
	int32 GBuild = 0;
	TWeakObjectPtr<UWorld> GBuildWorld;
	int32 GGridNX = 0, GGridNY = 0, GGridI = 0;
	float GGridX0 = 0.f, GGridY0 = 0.f;
	constexpr float GridM = 6.f;
	TArray<float> GGridZ;   // 床の高さ cm（無い = -1e9）
	double GBuildT0 = 0.0, GBuildMs = 0.0;
	int32 GTraces = 0;
	int32 NLoaded = 0;
	/** 🔴 監査 tune3_c: 受け口ごとに見る（静的な印 1 つだと、世界が替わって受け口が作り直された時に、空の配列を引いて落ちた = 導線のゲート）*/
	bool Ready(const UXGearCCSfxSynth* S) { return S && S->AmbWaves.Num() == WCount && S->AmbComps.Num() == NComp; }
	double GLogT = 0.0, GPickT = 0.0;
	int32 NStarts = 0, NRebind = 0, NMaxPlaying = 0, NEnterCore = 0, NExitCore = 0, NMuffled = 0, NNotMuffled = 0;
	double GTickMsSum = 0.0; int32 GTickN = 0; double GTickMsMax = 0.0;

	void Load(UXGearCCSfxSynth* S)
	{
		if (!S || Ready(S)) { return; }
		S->AmbWaves.SetNum(WCount);
		S->AmbComps.SetNum(NComp);
		FString Miss;
		NLoaded = 0;
		for (int32 i = 0; i < WCount; ++i)
		{
			const FString Pkg = FString::Printf(TEXT("/Game/XGear/Audio/Amb/%s"), GWName[i]);
			USoundWave* Wv = FPackageName::DoesPackageExist(Pkg) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Pkg, GWName[i])) : nullptr;
			S->AmbWaves[i] = Wv;
			if (Wv) { ++NLoaded; if (S->ClassRest) { Wv->SoundClassObject = S->ClassRest.Get(); } } else { Miss += FString::Printf(TEXT(" %s"), GWName[i]); }
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-AMB] 環境音の資産を読んだ: %d / %d%s"), NLoaded, int32(WCount), NLoaded < WCount ? *FString::Printf(TEXT(" 🔴 無い =%s（無い音は鳴らさない・前の環境音へは戻さない = xgear.CCSfxAmbV2 0 で戻す）"), *Miss) : TEXT(""));
	}

	bool GroundAt(UWorld* W, float Xcm, float Ycm, float FallZcm, float& OutZ)
	{
		FHitResult H;
		FCollisionObjectQueryParams Obj; Obj.AddObjectTypesToQuery(ECC_WorldStatic);
		++GTraces;
		if (W->LineTraceSingleByObjectType(H, FVector(Xcm, Ycm, 12000.f), FVector(Xcm, Ycm, FallZcm), Obj, FCollisionQueryParams(SCENE_QUERY_STAT(XGearCCAmbGround), false))) { OutZ = float(H.ImpactPoint.Z); return true; }
		return false;
	}

	float PitchOf(int32 I) { return 1.f + float(int32(GetTypeHash(I * 7919 + 13) % 61u) - 30) / 1000.f; }   // 置いた点ごとに ±3% の内（決まった値 = 同じ点はいつも同じ高さ）

	void AddEm(const FVector& P, int32 Kind, const FString& Name, int32 Bridge = -1, float Along = 0.f)
	{
		FEm E; E.P = P; E.Kind = Kind; E.Name = Name; E.Bridge = Bridge; E.Along = Along; E.Pitch = PitchOf(GEm.Num());
		E.bOutCore = FVector::Dist2D(P, GCoreW) > GCoreRCm + 200.f;
		GEm.Add(E);
	}

	/** 作る: 結晶・落とし口・橋はすぐ。縁は格子（6 m）で床を探す = 1 フレーム 500 本まで。済んだら 2 */
	void BuildStep(UWorld* W)
	{
		UXGearCCBoard* B = UXGearCCBoard::Get(W);
		if (!B) { return; }
		B->EnsureLayout();
		if (!B->bLayoutLoaded) { return; }
		const float FallZ = B->FallZM * 100.f;
		if (GBuild == 0)
		{
			if (W->GetTimeSeconds() < 1.0f) { return; }   // 盤面の物が置かれてから
			GEm.Reset(); GTraces = 0; GBuildT0 = FPlatformTime::Seconds(); GBuildMs = 0.0;
			GCoreW = FVector::ZeroVector; GCoreRCm = B->ZoneRM * 100.f;
			for (const FXGearCCSite& St : B->Sites) { if (St.Kind == TEXT("core")) { GCoreW = UXGearCCBoard::MapToWorld(St.P); } }
			// 結晶 = サブ拠点（床の 3 m 上）
			for (const FXGearCCSite& St : B->Sites)
			{
				if (St.Kind != TEXT("sub")) { continue; }
				const FVector Pw = UXGearCCBoard::MapToWorld(St.P);
				float Z = 0.f;
				if (!GroundAt(W, float(Pw.X), float(Pw.Y), FallZ, Z)) { Z = 0.f; }
				AddEm(FVector(Pw.X, Pw.Y, Z + 300.f), 2, St.Name);
			}
			// 落とし口 = 口の真ん中（口の上の面）
			for (int32 i = 0; i < XGearCCExt::NumHatches(); ++i)
			{
				FVector2D C; float Zt = 0.f, Zf = 0.f, Sz = 0.f;
				if (XGearCCExt::GetHatch(i, C, Zt, Zf, Sz)) { AddEm(UXGearCCBoard::MapToWorld(C, Zt * 100.f), 0, FString::Printf(TEXT("落とし口 %s"), *XGearCCExt::HatchName(i))); }
			}
			// 可動橋 = 倒れた時に葉が渡る線に沿って 5 点（固定 = 橋の今の角は読まない）
			for (int32 i = 0; i < XGearCCExt::NumBridges(); ++i)
			{
				FVector2D Pv, Dir; float L = 0.f, Hw = 0.f;
				if (!XGearCCExt::BridgeFallFrame(i, Pv, Dir, L, Hw)) { continue; }
				for (const float A : { 0.1f, 0.3f, 0.5f, 0.7f, 0.9f }) { AddEm(FVector(Pv.X, Pv.Y, 0.f), 1, FString::Printf(TEXT("橋 %d の %.0f%%"), i, A * 100.f), i, A); GEm.Last().P = BridgePos(GEm.Last()); GEm.Last().bOutCore = true; }
			}
			// 範囲 = 歩ける範囲（配置ファイルの param bounds・walk_* 行）。無ければ盤面の箱（1 回目は盤面の箱だけ読んで、南北 ±120 m の外を探していなかった）
			const bool bWalk = B->WalkMin.X < B->WalkMax.X && B->WalkMin.Y < B->WalkMax.Y;
			const FVector2D Mn = bWalk ? B->WalkMin : B->BoundsMin, Mx = bWalk ? B->WalkMax : B->BoundsMax;
			GGridX0 = Mn.X; GGridY0 = Mn.Y;
			GGridNX = FMath::Max(1, FMath::CeilToInt((Mx.X - Mn.X) / GridM) + 1);
			GGridNY = FMath::Max(1, FMath::CeilToInt((Mx.Y - Mn.Y) / GridM) + 1);
			GGridZ.Init(-1.e9f, GGridNX * GGridNY);
			GGridI = 0;
			GBuild = 1;
			return;
		}
		if (GBuild == 1)
		{
			const double T0 = FPlatformTime::Seconds();
			const int32 End = FMath::Min(GGridI + 500, GGridNX * GGridNY);
			for (; GGridI < End; ++GGridI)
			{
				const int32 Ix = GGridI % GGridNX, Iy = GGridI / GGridNX;
				const FVector Pw = UXGearCCBoard::MapToWorld(FVector2D(GGridX0 + Ix * GridM, GGridY0 + Iy * GridM));
				float Z = 0.f;
				if (GroundAt(W, float(Pw.X), float(Pw.Y), FallZ, Z)) { GGridZ[GGridI] = Z; }
			}
			GBuildMs += (FPlatformTime::Seconds() - T0) * 1000.0;
			if (GGridI < GGridNX * GGridNY) { return; }
			// 縁 = 床の在る升で、4 つの隣のどれかに床が無い（盤面の外は「無い」）。9 m より近い物は 1 つにする（先に置いた落とし口も数える）
			const double T1 = FPlatformTime::Seconds();
			auto Has = [&](int32 X, int32 Y) { return X >= 0 && Y >= 0 && X < GGridNX && Y < GGridNY && GGridZ[Y * GGridNX + X] > -1.e8f; };
			int32 NEdgeCell = 0, NFloor = 0;
			TArray<FVector> Acc;
			for (const FEm& E : GEm) { if (E.Kind == 0) { Acc.Add(E.P); } }
			for (int32 Y = 0; Y < GGridNY; ++Y)
			{
				for (int32 X = 0; X < GGridNX; ++X)
				{
					if (!Has(X, Y)) { continue; }
					++NFloor;
					// 縁 = 4 つの向きのどれかで、床の無い升が 2 つ（12 m）以上 続く。1 升だけの隙間（細い溝・柱の間）は縁にしない = どこでも鳴る音にしない
					const bool bVoid = (!Has(X - 1, Y) && !Has(X - 2, Y)) || (!Has(X + 1, Y) && !Has(X + 2, Y)) || (!Has(X, Y - 1) && !Has(X, Y - 2)) || (!Has(X, Y + 1) && !Has(X, Y + 2));
					if (!bVoid) { continue; }
					++NEdgeCell;
					const FVector Pw = UXGearCCBoard::MapToWorld(FVector2D(GGridX0 + X * GridM, GGridY0 + Y * GridM), GGridZ[Y * GGridNX + X] + 100.f);
					bool bNear = false;
					for (const FVector& A : Acc) { if (FVector::DistSquared(A, Pw) < FMath::Square(900.0)) { bNear = true; break; } }
					if (bNear) { continue; }
					Acc.Add(Pw);
					const FVector2D Mp = UXGearCCBoard::WorldToMap(Pw);
					AddEm(Pw, 0, FString::Printf(TEXT("縁 (%.0f, %.0f)"), Mp.X, Mp.Y));
				}
			}
			GBuildMs += (FPlatformTime::Seconds() - T1) * 1000.0;
#if !UE_BUILD_SHIPPING
			if (GAmbLog >= 2)
			{
				// 図の元: 床の格子を字で書き出す（# = 床・. = 無い。1 行 = 南から北・1 字 = 西から東・6 m）
				FString Txt = FString::Printf(TEXT("x0 %.1f y0 %.1f step %.1f nx %d ny %d\n"), GGridX0, GGridY0, GridM, GGridNX, GGridNY);
				for (int32 Y = 0; Y < GGridNY; ++Y) { for (int32 X = 0; X < GGridNX; ++X) { Txt += Has(X, Y) ? TEXT("#") : TEXT("."); } Txt += TEXT("\n"); }
				FFileHelper::SaveStringToFile(Txt, *(FPaths::ProjectSavedDir() / TEXT("XGearAuto/amb_grid.txt")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
			}
#endif
			GGridZ.Empty();
			GBuild = 2;
			int32 Nk[3] = { 0, 0, 0 }, NIn = 0;
			for (const FEm& E : GEm) { ++Nk[E.Kind]; if (!E.bOutCore) { ++NIn; } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-AMB] 場所の音を置いた: 縁と落とし口 %d（落とし口 %d）・橋 %d（%d 本 × 5 点）・結晶 %d ｜ コアの内（r %.0f m）に在る点 %d ｜ 探し方: 格子 %.0f m・%d × %d 升・床の在る升 %d・縁の升 %d （床の無い側が 12 m 以上 続く所）→ 9 m より近い物をまとめて %d 点 ｜ 床を探す線 %d 本・掛かった %.1f ms（%.1f 秒に分けた）"),
			       Nk[0], XGearCCExt::NumHatches(), Nk[1], XGearCCExt::NumBridges(), Nk[2], GCoreRCm / 100.f, NIn, GridM, GGridNX, GGridNY, NFloor, NEdgeCell, Nk[0] - XGearCCExt::NumHatches(), GTraces, GBuildMs, FPlatformTime::Seconds() - GBuildT0);
			FString Row;
			for (int32 i = 0; i < GEm.Num(); ++i)
			{
				const FEm& E = GEm[i];
				const FVector2D Mp = UXGearCCBoard::WorldToMap(E.P);
				Row += FString::Printf(TEXT("%s%d:%s(%.0f,%.0f,%.0f)p%.3f"), Row.IsEmpty() ? TEXT("") : TEXT(" | "), i, GKind[E.Kind].Label, Mp.X, Mp.Y, E.P.Z / 100.f, E.Pitch);
				if ((i % 16) == 15 || i == GEm.Num() - 1) { UE_LOG(LogTemp, Warning, TEXT("[CC-AMB] 点（盤面 x, y m・高さ m・音程）: %s"), *Row); Row.Reset(); }
			}
		}
	}

	/** 橋の点の位置 = 倒れた時に葉が渡る線に沿って（軸の点 → 先）・葉の上面の 1.5 m 上。
	    🔴 橋が立っている間も同じ所に置く（1 回目は葉と一緒に立てた = 高さ 16〜66 m の空中で鳴った = 地上で聞こえない）= 立っている間は谷の上を抜ける風・倒れた後は橋の上の風 */
	FVector BridgePos(const FEm& E)
	{
		FVector2D Pv, Dir; float L = 0.f, Hw = 0.f;
		if (!XGearCCExt::BridgeFallFrame(E.Bridge, Pv, Dir, L, Hw)) { return E.P; }
		const float Sd = E.Along * L;
		return FVector(Pv.X + Dir.X * Sd, Pv.Y + Dir.Y * Sd, XGearCCExt::BridgeLeafZCm(E.Bridge, Sd, 0.f) + 150.f);
	}

	void StopComp(UXGearCCSfxSynth* S, int32 Ci)
	{
		if (S && S->AmbComps.IsValidIndex(Ci)) { if (UAudioComponent* C = S->AmbComps[Ci].Get()) { if (IsValid(C)) { C->Stop(); } } }
	}
}

bool On() { return GAmbV2 != 0; }

float MuffleHz(const FVector& SrcWorld)
{
	if (GAmbV2 == 0 || GCore < 0.5f || GCoreLpHz >= 20000.f) { return 0.f; }
	if (FVector::Dist2D(SrcWorld, GCoreW) <= GCoreRCm + 200.f) { ++NNotMuffled; return 0.f; }   // コアの中の出来事 = 削らない
	++NMuffled;
	return FMath::Max(300.f, GCoreLpHz);
}

void Reset(UXGearCCSfxSynth* S)
{
	for (int32 i = 0; i < NComp; ++i) { StopComp(S, i); }
	if (S) { for (TObjectPtr<UAudioComponent>& C : S->AmbComps) { C = nullptr; } }
	for (FSlot& Sl : GSlot) { Sl = FSlot(); }
	for (int32 a = 0; a < 3; ++a) { for (int32 b = 0; b < 3; ++b) { GChosen[a][b] = -1; } }
	for (float& X : GBedCur) { X = 0.f; }
	GNight = 0.f; GCore = 0.f; bNightInit = false; bInsideNow = false;
	GCoreSel = 0; GCoreSelW = 0.f; GCoreOutT = -1.0; NEnterWorld = 0;   // 🔴 tune5: 世界の始めの 1 回目は A4-2（世界ごとに数え直す）
	GBuild = 0; GEm.Reset(); GGridZ.Empty();
}

bool NearestPoint(int32 Kind, const FVector& From, FVector& Out)
{
	if (GBuild < 2) { return false; }
	float Best = 1.e12f; bool bGot = false;
	for (const FEm& E : GEm)
	{
		if (E.Kind != Kind || (Kind == 0 && E.Name.StartsWith(TEXT("落とし口")))) { continue; }
		const FVector P = E.P;
		const float D = float(FVector::DistSquared(P, From));
		if (D < Best) { Best = D; Out = P; bGot = true; }
	}
	return bGot;
}

void LogState(const TCHAR* Why)
{
	FString Sl;
	int32 NPlay = 0;
	for (int32 k = 0; k < NSlot; ++k)
	{
		if (GSlot[k].Em < 0 || !GEm.IsValidIndex(GSlot[k].Em)) { continue; }
		++NPlay;
		Sl += FString::Printf(TEXT(" %s#%d %.0f m ×%.2f"), GKind[GSlotKind[k]].Label, GSlot[k].Em, GSlot[k].Dist / 100.f, GSlot[k].Cur);
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-AMB] %s ｜ 口 %d ｜ 土台 昼 %.2f・夜 %.2f・コアの中 A4-2 %.2f・A4-3 %.2f（夜の重み %.2f・コアの重み %.2f・コアの中 %d・中の空気 %s・交互 %d〔替えた %d・替えなかった %d〕）｜ 場所の音 %d 本:%s ｜ 累計: 鳴らし始め %d・付け替え %d・同時の最大 %d・コアに入った %d / 出た %d・外の一発を削った %d / 削らなかった %d ｜ 1 フレームの重さ 平均 %.4f ms・最大 %.3f ms（%d フレーム）"),
	       Why, GAmbV2, GBedCur[0], GBedCur[1], GBedCur[2], GBedCur[3], GNight, GCore, bInsideNow ? 1 : 0, (GCoreAlt != 0) ? (GCoreSel == 0 ? TEXT("A4-2") : TEXT("A4-3")) : TEXT("空に合わせる"), GCoreAlt, NAltFlip, NAltKeep, NPlay, Sl.IsEmpty() ? TEXT(" なし") : *Sl,
	       NStarts, NRebind, NMaxPlaying, NEnterCore, NExitCore, NMuffled, NNotMuffled, GTickN > 0 ? GTickMsSum / GTickN : 0.0, GTickMsMax, GTickN);
	GTickMsSum = 0.0; GTickN = 0; GTickMsMax = 0.0;
}

void Tick(UWorld* W, UXGearCCSfxSynth* S, AXGearCCPawn* Me, float Dt, bool bOn, float SkyT, float MasterVol)
{
	if (!W || !S) { return; }
	const double TickT0 = FPlatformTime::Seconds();
	if (GBuildWorld.Get() != W) { Reset(S); GBuildWorld = W; }
	const bool bWant = bOn && GAmbV2 != 0;
	if (bWant) { Load(S); if (GBuild < 2) { BuildStep(W); } }
	if (!Ready(S)) { return; }   // 読んでいない受け口（口が切・音を出さない間）= 何もしない
	const double Now = FPlatformTime::Seconds();
	const FVector L = XGearCCSound::ListenerPos(W, Me);
	// ---- 重み: 夜（空の時刻が夜のキーを越えた）・コアの中（盤面の真ん中から zone_r の内）----
	const float NightWant = (SkyT >= XGearCCSkyFlow::NightT) ? 1.f : 0.f;
	if (!bNightInit) { GNight = NightWant; bNightInit = true; }   // 始めは今の空に合わせる（夜に固定した確かめ = すぐ夜）
	GNight = FMath::FInterpConstantTo(GNight, NightWant, Dt, 1.f / FMath::Max(0.05f, GNightSec));
	const bool bInside = bWant && GBuild >= 1 && FVector::Dist2D(L, GCoreW) <= GCoreRCm;
	if (bInside != bInsideNow)
	{
		bInsideNow = bInside;
		if (bInside)
		{
			++NEnterCore; ++NEnterWorld;
			// 🔴 tune5（docs/78 §5z-28）: 交互 = 入るたびに次の 1 本へ。世界の始めの 1 回目 = A4-2・外に居たのが xgear.CCSfxAmbCoreAltGapSec 秒より短い = 同じ 1 本のまま（縁の出入りで跳ばない）
			const double OutSec = (GCoreOutT >= 0.0) ? Now - GCoreOutT : -1.0;
			const TCHAR* How = TEXT("前の作り（空に合わせる）");
			if (GCoreAlt != 0)
			{
				if (NEnterWorld == 1) { GCoreSel = 0; How = TEXT("この世界の 1 回目 = A4-2"); }
				else if (OutSec >= double(FMath::Max(0.f, GCoreAltGapSec))) { GCoreSel ^= 1; ++NAltFlip; How = TEXT("交互 = 替えた"); }
				else { ++NAltKeep; How = TEXT("短く出ただけ = 替えない"); }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-AMB] コアの中の空気 = %s ｜ %s（口 xgear.CCSfxAmbCoreAlt %d・この世界の入り %d 回目・外に居た %.1f 秒・替える境 %.1f 秒）"),
			       (GCoreAlt != 0) ? (GCoreSel == 0 ? TEXT("A4-2") : TEXT("A4-3")) : (NightWant > 0.5f ? TEXT("A4-3（夜）") : TEXT("A4-2（朝・昼・夕焼け）")), How, GCoreAlt, NEnterWorld, OutSec, GCoreAltGapSec);
		}
		else { ++NExitCore; GCoreOutT = Now; }
		LogState(bInside ? TEXT("コアに入った") : TEXT("コアから出た"));
	}
	GCore = FMath::FInterpConstantTo(GCore, bInside ? 1.f : 0.f, Dt, 1.f / FMath::Max(0.05f, GCoreSec));
	// 🔴 tune5: 交互の重ね替え（コアの空気が消え切っている = すぐ合わせる / 中で替わった〔境 0 の時〕= コアの出入りと同じ秒で重ね替える）
	if (GCore < 0.01f) { GCoreSelW = float(GCoreSel); }
	else { GCoreSelW = FMath::FInterpConstantTo(GCoreSelW, float(GCoreSel), Dt, 1.f / FMath::Max(0.05f, GCoreSec)); }
	const float Sc = FMath::Cos(GCoreSelW * HALF_PI), Ss = FMath::Sin(GCoreSelW * HALF_PI);
	// 等しい力の重ね替え（無相関の 2 本の和が真ん中で沈まない）
	const float Nc = FMath::Cos(GNight * HALF_PI), Ns = FMath::Sin(GNight * HALF_PI), Cc = FMath::Cos(GCore * HALF_PI), Cs = FMath::Sin(GCore * HALF_PI);
	const float BedWant[NBed] = { Nc * Cc, Ns * Cc, ((GCoreAlt != 0) ? Sc : Nc) * Cs, ((GCoreAlt != 0) ? Ss : Ns) * Cs };   // 🔴 tune5: コアの中 = 交互の 1 本（口 0 = 前 = 空に合わせる）
	int32 NPlaying = 0;
	for (int32 i = 0; i < NBed; ++i)
	{
		const float Want = bWant ? BedWant[i] : 0.f;
		GBedCur[i] += (Want - GBedCur[i]) * FMath::Min(1.f, Dt / 0.12f);   // 重みは上でなめらか = ここは口の切り替えの跳びを消すだけ
		UAudioComponent* C = S->AmbComps[i].Get();
		if (C && !IsValid(C)) { C = nullptr; S->AmbComps[i] = nullptr; }
		USoundWave* Wv = S->AmbWaves[i].Get();
		if (GBedCur[i] > 0.002f && Wv)
		{
			if (!C) { C = UGameplayStatics::CreateSound2D(W, Wv, 0.0001f, 1.f, 0.f, nullptr, false, false); S->AmbComps[i] = C; }
			if (C)
			{
				if (!C->IsPlaying()) { C->Play(XGearCCSound::Rand01() * FMath::Max(0.f, Wv->Duration - 0.2f)); ++NStarts; }
				C->SetVolumeMultiplier(FMath::Max(0.0001f, GBedCur[i] * GBedBase[i] * FMath::Max(0.f, GBedGain) * MasterVol));
				++NPlaying;
			}
		}
		else if (C && C->IsPlaying()) { C->Stop(); }
	}
	// ---- 場所の音: 0.2 秒ごとに近い物を選ぶ → 枠に付ける。音量は毎フレーム ----
	if (GBuild >= 1 && Now - GPickT >= 0.2)
	{
		GPickT = Now;
		for (int32 Kd = 0; Kd < 3; ++Kd)
		{
			int32 Best[3] = { -1, -1, -1 }; float BestD[3] = { 1.e12f, 1.e12f, 1.e12f };
			const int32 K = GKind[Kd].Slots;
			if (bWant)
			{
				for (int32 i = 0; i < GEm.Num(); ++i)
				{
					FEm& E = GEm[i];
					if (E.Kind != Kd) { continue; }
					const float D = float(FVector::Dist(E.P, L));
					if (D > GKind[Kd].FarM * 100.f) { continue; }
					for (int32 a = 0; a < K; ++a)
					{
						if (D < BestD[a]) { for (int32 b = K - 1; b > a; --b) { Best[b] = Best[b - 1]; BestD[b] = BestD[b - 1]; } Best[a] = i; BestD[a] = D; break; }
					}
				}
			}
			for (int32 a = 0; a < 3; ++a) { GChosen[Kd][a] = (a < K) ? Best[a] : -1; }
			// 付いている枠はそのまま・選ばれた点で枠の無い物を、空いた枠（音が消え切った枠）へ
			for (int32 a = 0; a < K; ++a)
			{
				if (Best[a] < 0) { continue; }
				bool bHave = false;
				for (int32 k = 0; k < NSlot; ++k) { if (GSlotKind[k] == Kd && GSlot[k].Em == Best[a]) { bHave = true; break; } }
				if (bHave) { continue; }
				for (int32 k = 0; k < NSlot; ++k)
				{
					if (GSlotKind[k] != Kd || GSlot[k].Em >= 0) { continue; }
					GSlot[k].Em = Best[a]; GSlot[k].Cur = 0.f; ++NRebind;
					break;
				}
			}
		}
	}
	// 場所の音（風・結晶の鳴り）は低い音が主（重心 550〜700 Hz・2.2 kHz から上は 0.3%）= 一発の音と同じ 2200 Hz で切っても変わらない → その 0.4 倍（既定 880 Hz）で切る
	const float LpHz = FMath::Exp(FMath::Lerp(FMath::Loge(20000.f), FMath::Loge(FMath::Clamp(GCoreLpHz * 0.4f, 200.f, 20000.f)), GCore));
	for (int32 k = 0; k < NSlot; ++k)
	{
		FSlot& Sl = GSlot[k];
		const int32 Ci = NBed + k;
		UAudioComponent* C = S->AmbComps[Ci].Get();
		if (C && !IsValid(C)) { C = nullptr; S->AmbComps[Ci] = nullptr; }
		if (Sl.Em < 0 || !GEm.IsValidIndex(Sl.Em)) { if (C && C->IsPlaying()) { C->Stop(); } Sl.Em = -1; continue; }
		const FEm& E = GEm[Sl.Em];
		const FKind& Kn = GKind[E.Kind];
		USoundWave* Wv = S->AmbWaves[Kn.Wave].Get();
		Sl.Dist = float(FVector::Dist(E.P, L));
		const float Tn = FMath::Clamp((Sl.Dist / 100.f - Kn.NearM) / FMath::Max(1.f, Kn.FarM - Kn.NearM), 0.f, 1.f);
		const bool bChosen = GChosen[E.Kind][0] == Sl.Em || GChosen[E.Kind][1] == Sl.Em || GChosen[E.Kind][2] == Sl.Em;   // 選ばれなくなった点（もっと近い点が出た）= 消して枠を空ける
		const float Want = (bWant && Wv && bChosen) ? FMath::Square(1.f - Tn) : 0.f;   // 距離の減り = 手計算（近い 1 → 遠い 0・二乗）
		Sl.Cur += (Want - Sl.Cur) * FMath::Min(1.f, Dt / 0.35f);
		if (Sl.Cur < 0.003f && Want <= 0.f) { if (C && C->IsPlaying()) { C->Stop(); } Sl.Em = -1; Sl.Cur = 0.f; continue; }   // 消え切った = 枠を空ける
		if (!Wv) { continue; }
		if (!C)
		{
			C = UGameplayStatics::SpawnSoundAtLocation(W, Wv, E.P, FRotator::ZeroRotator, 0.0001f, E.Pitch, 0.f, (XGearCCSound::SpaceOn() && S->SpaceAtt) ? S->SpaceAtt.Get() : nullptr, nullptr, false);
			S->AmbComps[Ci] = C;
			if (C) { C->Stop(); }
		}
		if (!C) { continue; }
		if (!C->IsPlaying())
		{
			if (C->Sound.Get() != Wv) { C->SetSound(Wv); }
			C->SetWorldLocation(E.P);
			C->SetPitchMultiplier(E.Pitch);
			C->Play(XGearCCSound::Rand01() * FMath::Max(0.f, Wv->Duration - 0.2f));   // 始まる位置をずらす（同じ音が並んでも揃わない）
			++NStarts;
		}
		const float OutK = E.bOutCore ? FMath::Lerp(1.f, FMath::Clamp(GCoreOutGain, 0.f, 1.f), GCore) : 1.f;
		C->SetVolumeMultiplier(FMath::Max(0.0001f, Sl.Cur * Kn.Base * OutK * FMath::Max(0.f, GPlaceGain) * MasterVol));
		const bool bLp = E.bOutCore && LpHz < 19000.f;
		C->SetLowPassFilterEnabled(bLp);
		if (bLp) { C->SetLowPassFilterFrequency(LpHz); }
		++NPlaying;
	}
	NMaxPlaying = FMath::Max(NMaxPlaying, NPlaying);
	const double Ms = (FPlatformTime::Seconds() - TickT0) * 1000.0;
	GTickMsSum += Ms; ++GTickN; GTickMsMax = FMath::Max(GTickMsMax, Ms);
	if (bWant && Now - GLogT >= (GAmbLog != 0 ? 2.0 : 10.0)) { GLogT = Now; LogState(TEXT("状態")); }
}
}   // namespace XGearCCSoundAmb
