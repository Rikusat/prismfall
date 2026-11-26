// XGearCCExt.cpp — 🔴 C-2P 段 1: 盤面 B の増築の動く部品（可動橋・宙に浮くレリック・仮の形の札）。説明は XGearCCExt.h
#include "XGearCCExt.h"
#include "XGearCCCfg.h"

#include "XGearCCTuning.h"
#include "XGearLookLB.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "Components/InstancedStaticMeshComponent.h"   // β 橋と撮影: 葉に付く資産のまとめ
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Engine/CollisionProfile.h"
#include "Materials/MaterialInterface.h"
#include "UObject/StrongObjectPtr.h"   // β 橋と撮影: 葉の材を GC から守る
#include "Materials/Material.h"   // β 橋と撮影: 材の使い道の旗（インスタンスの網）

using namespace XGearCC;

static int32 GXGearCCBridge = -1;
static FAutoConsoleVariableRef CVarXGearCCBridge(TEXT("xgear.CCBridge"), GXGearCCBridge,
	TEXT("CC 可動橋（盤面 B の増築・docs/83）: -1 = 配置ファイルの既定（param bridge_default）/ 0 = 立った姿 / 1 = 倒れた姿 / 2 = 今から倒す（fall_sec 秒）/ 3 = 今から上げる（確かめ用）。"
	     "倒れる時刻・試合の時計は持たない（C-3）"));
static float GXGearCCBridgeSec = -1.f;
static FAutoConsoleVariableRef CVarXGearCCBridgeSec(TEXT("xgear.CCBridgeSec"), GXGearCCBridgeSec,
	TEXT("CC 可動橋: 倒れる（上がる）のに掛ける秒（-1 = 配置ファイルの fall_sec）"));
static float GXGearCCBridgeAngle = -1.f;   // 🔴 C-4H 段 4: 撮影の口（可動橋の見えの監査 = 倒れる途中の姿を狙った角で撮る）
static FAutoConsoleVariableRef CVarXGearCCBridgeAngle(TEXT("xgear.CCBridgeAngle"), GXGearCCBridgeAngle,
	TEXT("CC 可動橋（C-4H 段 4・撮影の口）: 葉の角を直に置く °（-1 = 使わない / 0 = 倒れた姿 〜 立った姿の角 = その角で止める）。確かめと撮影の用（試合の動きには使わない）"));
static int32 GXGearCCBridgeLook = 31;  // 🔴 C-4H 段 4: 可動橋の見えの監査の磨き（docs/81 §2-E.1 の組 B・組 W + 葉の縞を部品の座標で）+ 段 5: 葉の道の面 = 床の材（Ric 2026-11-18）
static FAutoConsoleVariableRef CVarXGearCCBridgeLook(TEXT("xgear.CCBridgeLook"), GXGearCCBridgeLook,
	TEXT("CC 可動橋の腕と索（C-4H 段 4・見えだけ・当たり無し）: ビット 1 = 天秤の腕と釣り合い重りが葉と一緒に動く（倒れた姿 −12° → 立った姿 +24°）/ "
	     "2 = 腕の内の端から葉の横の面へ吊りの索 / 4 = 葉の仮の形の縞を部品の座標で引く（回る葉の上を模様が滑らない）/ "
	     "8 = 葉の道の面（上を向いた面）を床の材（盤面の床 v2 = 走る面と同じ式・部品の座標で描く = 倒れた姿で周りの道とつながる・側は縞のまま・C-4H 段 5）/ "
	     "16 = 葉の床板の側面・端・下面を石積みと板石に（材 _FLS・葉の向きに沿う・β 橋と撮影 = Ric 2026-11-27「縞模様がまだあります」。切 = 縞の材 _FLR = 前）/ "
	     "31 = 全部（既定）/ 15 = β 夜までの既定（側と下面は縞）/ 7 = 段 4 の既定（床の材の前）/ 0 = 磨く前。"
	     "資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索も縞・床の材の差し替えも出さない = 組み込み前の画素は変わらない。床の材は xgear.LB の床 v2（ビット 16）が入っているときだけ"));
// 🔴 β 橋と撮影（Ric 2026-11-27・軽さの方針 docs/93 §4）: 葉と一緒に回る資産（腰壁 184・肋 29・車止め 11・襟 8 / 本 = 当たり無しの飾り）を、種類ごとに 1 つのインスタンスの部品へまとめて動かす。
//    前 = 1 個ずつ SetActorLocationAndRotation（2 本で 478 個 / フレーム）= 橋が倒れる 20 秒の間だけゲームスレッド +1.5 ms（csvprofile・同じ盤面で 2^26 を切った版との差）。
//    見え・材・影は元の部品から写す。出す・隠すは元の 1 個目のアクタの隠れ（盤面の見えの決まり = AXGearCCBoardView::ShowKitActor が配った値）に付いて行く。専用サーバーではまとめない（前のまま）。
static int32 GXGearCCBridgeMerge = 1;
static FAutoConsoleVariableRef CVarXGearCCBridgeMerge(TEXT("xgear.CCBridgeMerge"), GXGearCCBridgeMerge,
	TEXT("CC 可動橋の葉に付く資産のまとめ（β・見えは同じ・軽さ）: 1 = 種類ごとに 1 つのインスタンスの部品で動かす（既定）/ 0 = 1 個ずつ動かす（前）"));
static int32 GXGearCCPlaceholder = 1;
static FAutoConsoleVariableRef CVarXGearCCPlaceholder(TEXT("xgear.CCPlaceholder"), GXGearCCPlaceholder,
	TEXT("CC 仮の形の名指し: 1 = 確認部屋の HUD に「仮: 何（発注の番号）」の札を出す（既定）/ 0 = 出さない。札の一覧は起動のとき [CC-EXT] に出る"));
static float GXGearCCPlaceholderM = 140.f;
static FAutoConsoleVariableRef CVarXGearCCPlaceholderM(TEXT("xgear.CCPlaceholderM"), GXGearCCPlaceholderM, TEXT("CC 仮の形の札を出す距離 m"));
// 🔴 C-4H 段 3（Ric 2026-11-17「筒が長すぎる。自由落下でよい」）: 鎖の筒の撤去 = 隠して当たりも切る。資産と配置ファイルの行は残す（docs/70 = CFG で戻せる）
static int32 GXGearCCHatchFall = 1;   // 🔴 段 3 の既定（行列 h_m_tip で決めた）
static FAutoConsoleVariableRef CVarXGearCCHatchFall(TEXT("xgear.CCHatchFall"), GXGearCCHatchFall,
	TEXT("CC 落とし口の降り方（C-4H 段 3）: 0 = 鎖の筒（C-2P・橋が倒れた姿のときだけ在る）/ 1 = 自由落下（筒を撤去 = 隠して当たりも切る・仮の形の札も出さない）"));
// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: RELIC_01 を CORE CONQUEST から外す = 既定 0（0 の間は生成もしない）。資産・コード・配置ファイルの relic 行は残す（docs/70 §8 = CFG で戻せる）
static int32 GXGearCCRelic = 0;
static FAutoConsoleVariableRef CVarXGearCCRelic(TEXT("xgear.CCRelic"), GXGearCCRelic,
	TEXT("CC 中州の宙に浮くレリック: 0 = 置かない（既定・C-4H 段 7 = Ric 2026-11-18 サブ拠点は結晶）/ 1 = 置く（前の既定）/ 2 = 置くが動かさない（撮影用）"));

extern int32 GXGearCCKitAsset;   // XGearCCBoardView.cpp（xgear.CCKitAsset = 資産 ↔ 仮の形の口）

namespace
{
	// 🔴 β F3: 資産のインスタンスの種類のビットが実効のマスクに立つか（AXGearCCBoardView::ShowKitActor の CCK_SLOTBIT_ / CCK_DEFMASK_ の読み方と同じ・タグが無ければ偽）
	bool KitBitOn(const AActor* A)
	{
		int32 Bit = 0, Dm = -1;
		for (const FName& T : A->Tags)
		{
			const FString TS = T.ToString();
			if (TS.StartsWith(TEXT("CCK_SLOTBIT_"))) { Bit = FCString::Atoi(*TS.RightChop(12)); }
			else if (TS.StartsWith(TEXT("CCK_DEFMASK_"))) { Dm = FCString::Atoi(*TS.RightChop(12)); }
		}
		if (Bit <= 0) { return false; }
		const int32 Mask = (GXGearCCKitAsset >= 0) ? GXGearCCKitAsset : (Dm >= 0 ? Dm : 31);
		return (Mask & Bit) != 0;
	}
}

namespace
{
	// 🔴 C-4H 段 4: 天秤の腕 1 本（塔 1 本の上）= 腕の節 3・釣り合い重り 1・吊りの索 1
	struct FArm
	{
		int32 Side = 0;                          // 軸の向き（AxisUE）の側 −1 / +1
		FVector Pv = FVector::ZeroVector;        // 支点 = 塔の頂の中心（資産の塔の外形から）
		FVector InEnd0 = FVector::ZeroVector;    // 腕の内の端（置いた姿 = 倒れた姿）
		FVector Att0 = FVector::ZeroVector;      // 葉の留め点（倒れた姿の座標 = 葉のアクタの中の座標）
		bool bAtt = false;
		TArray<TWeakObjectPtr<AActor>> Beam;
		TArray<FTransform> Beam0;
		TWeakObjectPtr<AActor> Cw;
		FTransform Cw0;
		FVector Hang0 = FVector::ZeroVector;     // 重りの吊りの点（輪の頂 = 腕の下面）
		TWeakObjectPtr<AStaticMeshActor> Cable;
		bool bMoved = false;
		TArray<TWeakObjectPtr<AActor>> Fol;      // 🔴 C-4H 段 6: 腕と一緒に振れる物（CCK_MOVE_<名>_ARM = 腕の内の端の留め金具 E19）
		TArray<FTransform> Fol0;
		int32 CableVis = -1;
	};
	struct FBridge
	{
		FString Name, Team;
		FVector PivotUE = FVector::ZeroVector, AxisUE = FVector::ForwardVector;
		FVector TipDownUE = FVector::ZeroVector, TipUpUE = FVector::ZeroVector;
		float UpDeg = 82.5f, FallSec = 20.f;
		TArray<TWeakObjectPtr<AActor>> Leaf, Bar, Chute;
		TArray<TWeakObjectPtr<AActor>> LeafF;   // 🔴 C-4H 段 6: 葉と一緒に回る物（CCK_MOVE_<名>_LEAF = 資産・残りの写しの類）
		TArray<FTransform> LeafF0;              // 倒れた姿の変換（集めた時）
		TArray<TWeakObjectPtr<AActor>> BarA;    // 🔴 C-4H 段 6: 資産の閂（CCK_MOVE_<名>_BAR）
		TArray<TWeakObjectPtr<AActor>> ArmFAll; // 🔴 C-4H 段 6: 腕と一緒に振れる物（GatherArms で側へ分ける）
		TArray<FTransform> ArmFAll0;
		float Angle = -1.f;          // 今の角（倒れた姿 = 0・立った姿 = UpDeg）
		float AnimFrom = 0.f, AnimTo = 0.f, AnimT = -1.f;
		float AppliedAngle = -999.f;
		int32 AppliedVis = -1;
		TArray<FArm> Arms;                 // 🔴 C-4H 段 4
		float ArmApplied = -999.f;
		int32 ArmLookApplied = -1;
		int32 LeafLocApplied = -1;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> LeafComp;          // 葉の類の網（縞の差し替え）
		TArray<TWeakObjectPtr<UMaterialInterface>> LeafM0, LeafMLoc;     // 元の材（世界の座標の縞）/ 写し（_LOC = 部品の座標）
		TArray<TWeakObjectPtr<UMaterialInterface>> LeafMFlr;             // 🔴 C-4H 段 5: 葉の道の面 = 床の材（_FLR = 走れる類だけ・無ければ空）
		TArray<TWeakObjectPtr<UMaterialInterface>> LeafMFls;             // 🔴 β 橋と撮影: 床の材 + 側面と下面は石（_FLS・無ければ空 = _FLR のまま）
		int32 LeafFlrApplied = -1;
		// 🔴 β 橋と撮影: 葉に付く資産のまとめ（種類ごとに 1 つのインスタンスの部品）
		struct FMerge
		{
			TWeakObjectPtr<AActor> Holder;
			TWeakObjectPtr<UInstancedStaticMeshComponent> Ism;
			TArray<TWeakObjectPtr<UStaticMeshComponent>> Src;   // 元の部品（まとめている間は部品の見えを切る）
			TWeakObjectPtr<AActor> Src0;                        // 元の 1 個目（隠れと材を写す）
			FString Key;
			int32 Active = -1;                                   // 1 = まとめて出している / 0 = 元の部品を出している（切・材がインスタンスに使えない）/ -1 = まだ配っていない
		};
		TArray<FMerge> Merges;
		TArray<uint8> LeafFMerged;     // LeafF と同じ並び: 0 = まとめない / g + 1 = Merges[g] に入る
	};
	struct FRelic
	{
		FString Name;
		FVector PosUE = FVector::ZeroVector;
		float HM = 6.f;
		TWeakObjectPtr<AStaticMeshActor> Actor;
		bool bTried = false;
	};
	struct FHatch
	{
		FString Bridge;
		int32 Idx = 0;
		FVector2D C = FVector2D::ZeroVector;
		float ZTop = 0.f, ZFloor = 0.f, Size = 5.f;
	};
	TArray<FHatch> GHatches;
	struct FPh
	{
		FString Key, What, Order;
		FVector PosUE = FVector::ZeroVector;
	};
	TArray<FBridge> GBridges;
	// 🔴 β 橋と撮影: 葉の材（元・_LOC・_FLR・_FLS）を消されないように持つ。FBridge の欄は弱い参照 = どの部品にも掛かっていない材は GC（約 60 秒ごと）で消える
	//    → 実走 p_ba1: xgear.CCBridgeLook を 15 にしている間に _FLS が消え、31 に戻しても石に戻らなかった（石の写しの類 3 → 0）。元の材 M0・_LOC が消えると差し替えの輪そのものが止まる（前からの作り）
	TArray<TStrongObjectPtr<UMaterialInterface>> GLeafMatKeep;
	// 🔴 段 4 波 4: 足跡の数 = 配置ファイルの param（bridge_w・bridge_head_w・bridge_head_len・bridge_thick）。Tick が読む。無ければこの既定（盤面 B の設計の数）
	float GBrWCm = 1000.f, GBrHeadWCm = 1800.f, GBrHeadLenCm = 900.f, GBrThickCm = 160.f;
	bool GBrParamLogged = false;
	int32 GXGearCCBridgeFallRule = 1;
	TArray<FRelic> GRelics;
	TArray<FPh> GPhs;
	int32 GDrops = 0;
	TWeakObjectPtr<UWorld> GWorldRef;
	bool bGathered = false;
	int32 GLastCmd = -99;
	double GTime = 0.0;

	FVector ToUE(float X, float Y, float Z) { return FVector(X * M2Cm, -Y * M2Cm, Z * M2Cm); }

	// 倒れる動きの形: 0〜20% ゆっくり動き出す → 一定の速さ → 75〜100% 制動（速さの台形の積分・0 → 1）
	float Profile(float U)
	{
		U = FMath::Clamp(U, 0.f, 1.f);
		const float A = 0.2f, B = 0.75f;
		const float VMax = 1.f / (0.5f * A + (B - A) + 0.5f * (1.f - B));
		if (U < A) { return 0.5f * VMax * U * U / A; }
		if (U < B) { return 0.5f * VMax * A + VMax * (U - A); }
		const float D = 1.f - B;
		const float T = U - B;
		return 0.5f * VMax * A + VMax * (B - A) + VMax * (T - 0.5f * T * T / D);
	}

	FQuat QuatFor(const FBridge& Br, float AngleDeg)
	{
		// 盤面の座標（右ねじで「倒れた姿 → 立った姿」が正）→ UE（y を反転 = 鏡映）= 軸を鏡映し、角の向きを逆にする
		return FQuat(Br.AxisUE.GetSafeNormal(), -FMath::DegreesToRadians(AngleDeg));
	}

	void ApplyBridge(UWorld* Wd, FBridge& Br)
	{
		const bool bDown = Br.Angle <= 0.01f;
		// 🔴 β 橋と撮影: まとめの切り替え（xgear.CCBridgeMerge）= 元の部品の見え（部品の旗）を切る / 戻す。切り替えたフレームは角を配り直す（まとめている間、元の部品は動かしていない）
		//    🔴 材がインスタンスの網に使えない（使い道の旗 bUsedWithInstancedStaticMeshes が無い = 既定の材に落ちる）種類は、まとめずに元の部品を出す（実走 p_merge1 = 旗の無い材でまとめたら灰色の既定の材になった）
		for (FBridge::FMerge& Mg : Br.Merges)
		{
			AActor* H = Mg.Holder.Get();
			UInstancedStaticMeshComponent* I = Mg.Ism.Get();
			const AActor* S0 = Mg.Src0.Get();
			UStaticMeshComponent* SC0 = Mg.Src.Num() > 0 ? Mg.Src[0].Get() : nullptr;
			if (!H || !I || !S0 || !SC0) { continue; }
			bool bOk = GXGearCCBridgeMerge != 0;
			for (int32 m = 0; bOk && m < SC0->GetNumMaterials(); ++m)
			{
				UMaterialInterface* MI = SC0->GetMaterial(m);
				const UMaterial* BM = MI ? MI->GetBaseMaterial() : nullptr;
				bOk = BM && BM->GetUsageByFlag(MATUSAGE_InstancedStaticMeshes);
			}
			if (Mg.Active != (bOk ? 1 : 0))
			{
				Mg.Active = bOk ? 1 : 0;
				Br.AppliedAngle = -999.f;   // 切り替えたフレームは角を配り直す（まとめている間、元の部品は動かしていない）
				for (const TWeakObjectPtr<UStaticMeshComponent>& SW : Mg.Src) { if (UStaticMeshComponent* SC = SW.Get()) { SC->SetVisibility(!bOk); } }
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s のまとめ %s: %s（xgear.CCBridgeMerge %d・材 %s）"), *Br.Name, *Mg.Key,
				       bOk ? TEXT("インスタンスの部品で出す") : TEXT("元の部品で出す（1 個ずつ動かす）"), GXGearCCBridgeMerge, SC0->GetMaterial(0) ? *SC0->GetMaterial(0)->GetName() : TEXT("-"));
			}
			const bool bHide = !bOk || S0->IsHidden();
			if (H->IsHidden() != bHide) { H->SetActorHiddenInGame(bHide); }
			if (bOk)
			{
				for (int32 m = 0; m < SC0->GetNumMaterials(); ++m) { if (I->GetMaterial(m) != SC0->GetMaterial(m)) { I->SetMaterial(m, SC0->GetMaterial(m)); } }
			}
		}
		if (!FMath::IsNearlyEqual(Br.Angle, Br.AppliedAngle, 0.0005f))
		{
			const FQuat Q = QuatFor(Br, Br.Angle);
			const FVector Loc = Br.PivotUE - Q.RotateVector(Br.PivotUE);
			for (FBridge::FMerge& Mg : Br.Merges) { if (AActor* H = Mg.Holder.Get()) { if (Mg.Active == 1) { H->SetActorLocationAndRotation(Loc, Q, false, nullptr, ETeleportType::TeleportPhysics); } } }
			for (const TWeakObjectPtr<AActor>& W : Br.Leaf)
			{
				if (AActor* A = W.Get()) { A->SetActorLocationAndRotation(Loc, Q, false, nullptr, ETeleportType::TeleportPhysics); }
			}
			// 🔴 C-4H 段 6: 葉と一緒に回る物（資産・残りの写しの類）= 倒れた姿の変換 T0 を軸のまわりに Q で回す（葉の類の式と同じ = 原点・回転なしなら一致）
			for (int32 i = 0; i < Br.LeafF.Num(); ++i)
			{
				if (Br.LeafFMerged.IsValidIndex(i) && Br.LeafFMerged[i] && Br.Merges.IsValidIndex(Br.LeafFMerged[i] - 1) && Br.Merges[Br.LeafFMerged[i] - 1].Active == 1) { continue; }   // 🔴 β: まとめた物はインスタンスの部品が動く
				if (AActor* A = Br.LeafF[i].Get())
				{
					const FTransform& T0 = Br.LeafF0[i];
					A->SetActorLocationAndRotation(Br.PivotUE + Q.RotateVector(T0.GetLocation() - Br.PivotUE), Q * T0.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
				}
			}
			Br.AppliedAngle = Br.Angle;
		}
		// 閂 = 倒れ切るまで在る / 鎖の筒 = 倒れた姿のときだけ在る（毎フレーム配る = ほかの切り替えが隠す・出すを書き換えても戻す）
		// 🔴 β F3（Ric 2026-11-26 = E13）: 資産の閂（CCK_MOVE_<名>_BAR）= 種類のビット（タグ CCK_SLOTBIT_ + CCK_DEFMASK_・xgear.CCKitAsset）が入のときだけ出す（倒れ切ったら隠す）。
		//    入の間は閂の仮の形（類 BR_<名>_BAR）の見えを隠す = 当たりは仮の形のまま（倒れ切るまで在る）。切 = 前と同じ（資産は出ない・仮の形が見える）
		bool bBarAsset = false;
		for (const TWeakObjectPtr<AActor>& W : Br.BarA)
		{
			if (AActor* A = W.Get())
			{
				const bool bKit = KitBitOn(A);
				bBarAsset |= bKit;
				A->SetActorHiddenInGame(bDown || !bKit);
			}
		}
		for (const TWeakObjectPtr<AActor>& W : Br.Bar)
		{
			if (AActor* A = W.Get()) { A->SetActorHiddenInGame(bDown || bBarAsset); A->SetActorEnableCollision(!bDown); }
		}
		const bool bChute = bDown && GXGearCCHatchFall == 0;   // 🔴 段 3: 自由落下（1）= 筒を撤去
		for (const TWeakObjectPtr<AActor>& W : Br.Chute)
		{
			if (AActor* A = W.Get()) { A->SetActorHiddenInGame(!bChute); A->SetActorEnableCollision(bChute); }
		}
	}

	FVector ToM(const FVector& V) { return FVector(V.X / M2Cm, -V.Y / M2Cm, V.Z / M2Cm); }   // UE → 盤面の m（ログ用）

	// 🔴 β 橋と撮影: 葉と一緒に回る資産を種類（資産の鍵 CCK_AKEY_ + 網）ごとに 1 つのインスタンスの部品へ。当たり無し・網の部品 1 つのアクタだけ・8 個以上の種類だけ。
	//    入れ物のアクタは倒れた姿で原点・回転なし = インスタンスの変換 = 元のアクタの倒れた姿の変換（LeafF0）= 葉の類と同じ式（Loc, Q）で回せば元と同じ所に出る
	void BuildMerges(UWorld* W, FBridge& Br)
	{
		for (FBridge::FMerge& Mg : Br.Merges) { if (AActor* H = Mg.Holder.Get()) { H->Destroy(); } }
		Br.Merges.Reset();
		Br.LeafFMerged.Init(0, Br.LeafF.Num());
		if (!W || W->GetNetMode() == NM_DedicatedServer) { return; }
		TMap<FString, TArray<int32>> Groups;
		for (int32 i = 0; i < Br.LeafF.Num(); ++i)
		{
			const AStaticMeshActor* A = Cast<AStaticMeshActor>(Br.LeafF[i].Get());
			const UStaticMeshComponent* C = A ? A->GetStaticMeshComponent() : nullptr;
			if (!C || !C->GetStaticMesh()) { continue; }
			if (A->GetActorEnableCollision() && C->GetCollisionEnabled() != ECollisionEnabled::NoCollision) { continue; }   // 当たりの在る物はまとめない
			TInlineComponentArray<UPrimitiveComponent*> Prims(A);
			if (Prims.Num() != 1) { continue; }
			FString Key;
			for (const FName& T : A->Tags) { if (T.ToString().StartsWith(TEXT("CCK_AKEY_"))) { Key = T.ToString().RightChop(9); break; } }
			if (Key.IsEmpty()) { continue; }
			Groups.FindOrAdd(Key + TEXT("|") + C->GetStaticMesh()->GetName()).Add(i);
		}
		int32 NInst = 0;
		for (const TPair<FString, TArray<int32>>& G : Groups)
		{
			if (G.Value.Num() < 8) { continue; }
			AStaticMeshActor* A0 = Cast<AStaticMeshActor>(Br.LeafF[G.Value[0]].Get());
			UStaticMeshComponent* C0 = A0->GetStaticMeshComponent();
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AActor* H = W->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, SP);
			if (!H) { continue; }
			UInstancedStaticMeshComponent* I = NewObject<UInstancedStaticMeshComponent>(H, TEXT("LeafMerge"));
			I->SetMobility(EComponentMobility::Movable);
			I->SetStaticMesh(C0->GetStaticMesh());
			I->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			I->SetGenerateOverlapEvents(false);
			I->SetCastShadow(C0->CastShadow);
			I->bCastDynamicShadow = C0->bCastDynamicShadow;
			I->bCastStaticShadow = C0->bCastStaticShadow;
			I->bAffectDistanceFieldLighting = C0->bAffectDistanceFieldLighting;
			I->bAffectDynamicIndirectLighting = C0->bAffectDynamicIndirectLighting;
			I->bReceivesDecals = C0->bReceivesDecals;
			I->LightingChannels = C0->LightingChannels;
			I->SetCullDistance(C0->LDMaxDrawDistance);
			for (int32 m = 0; m < C0->GetNumMaterials(); ++m) { I->SetMaterial(m, C0->GetMaterial(m)); }
			H->SetRootComponent(I);
			I->RegisterComponent();
			H->Tags.Add(FName(TEXT("CCK_LEAFMERGE")));
			FBridge::FMerge Mg;
			Mg.Holder = H; Mg.Ism = I; Mg.Src0 = A0; Mg.Key = G.Key;
			for (int32 Idx : G.Value)
			{
				AStaticMeshActor* A = Cast<AStaticMeshActor>(Br.LeafF[Idx].Get());
				I->AddInstance(Br.LeafF0[Idx], false);
				Mg.Src.Add(A->GetStaticMeshComponent());
				Br.LeafFMerged[Idx] = uint8(Br.Merges.Num() + 1);
				++NInst;
			}
			H->SetActorHiddenInGame(true);
			Br.Merges.Add(Mg);
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s のまとめ: %s = %d 個 → インスタンスの部品 1 つ"), *Br.Name, *G.Key, G.Value.Num());
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s のまとめ（xgear.CCBridgeMerge %d）: 葉と一緒に回る物 %d のうち %d 個を %d 部品へ = 1 個ずつ動かす物 %d → %d"),
		       *Br.Name, GXGearCCBridgeMerge, Br.LeafF.Num(), NInst, Br.Merges.Num(), Br.LeafF.Num(), Br.LeafF.Num() - NInst + Br.Merges.Num());
	}

	// 🔴 C-4H 段 4: 天秤の腕・釣り合い重りを集め、葉の留め点を葉の当たりの面へ線を引いて読む（倒れた姿の座標）
	void GatherArms(UWorld* W, FBridge& Br)
	{
		Br.Arms.Reset();
		Br.ArmApplied = -999.f;
		Br.ArmLookApplied = -1;
		Br.LeafLocApplied = -1;
		Br.LeafComp.Reset();
		Br.LeafM0.Reset();
		Br.LeafMLoc.Reset();
		Br.LeafMFlr.Reset();
		Br.LeafMFls.Reset();
		Br.LeafFlrApplied = -1;
		// 葉の類の元の材（名前 = M_CCK_<盤面>_<類> で確かめる = 計測の材が掛かっている時に拾わない）と写し（_LOC）
		TArray<TWeakObjectPtr<AActor>> LeafMatActors = Br.Leaf;
		for (const TWeakObjectPtr<AActor>& FW : Br.LeafF)   // 🔴 C-4H 段 6: 残りの写しの類（CCK_PXOF_<類>）= 元の類の材で縞・床の材を差し替える
		{
			if (const AActor* FA = FW.Get()) { for (const FName& T : FA->Tags) { if (T.ToString().StartsWith(TEXT("CCK_PXOF_"))) { LeafMatActors.Add(FW); break; } } }
		}
		for (const TWeakObjectPtr<AActor>& LW : LeafMatActors)
		{
			AStaticMeshActor* LA = Cast<AStaticMeshActor>(LW.Get());
			UStaticMeshComponent* C = LA ? LA->GetStaticMeshComponent() : nullptr;
			UMaterialInterface* M0 = C ? C->GetMaterial(0) : nullptr;
			FString Cls;
			for (const FName& T : (LA ? LA->Tags : TArray<FName>()))
			{
				if (T.ToString().StartsWith(TEXT("CCK_PXOF_"))) { Cls = T.ToString().RightChop(9); break; }
			}
			for (const FName& T : (LA && Cls.IsEmpty() ? LA->Tags : TArray<FName>()))
			{
				if (T.ToString().StartsWith(TEXT("CCK_CLS_"))) { Cls = T.ToString().RightChop(8); break; }
			}
			if (!M0 || Cls.IsEmpty() || !M0->GetName().EndsWith(TEXT("_") + Cls))
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 🔴 可動橋 %s: 葉の類 %s の元の材 %s が仮の形の材でない = 縞を差し替えない"), *Br.Name, *Cls, M0 ? *M0->GetName() : TEXT("無い"));
				continue;
			}
			const FString N = M0->GetName() + TEXT("_LOC");
			UMaterialInterface* ML = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (!ML && !Cls.Contains(TEXT("_LEAF")))
			{
				// 🔴 β 夜 段 3: 葉に付く飾り（軌条・枕の板 = 借りた類の材・印 CCK_PXOF_<借りた類>）= 縞の写しを持たない類 = 元の材のまま（葉の類だけが縞・床の材を差し替える）
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉に付く飾りの類 %s = 元の材 %s のまま（縞の写しを持たない類）"), *Br.Name, *Cls, *M0->GetName());
				continue;
			}
			if (!ML)
			{
				UE_LOG(LogTemp, Error, TEXT("[CC-EXT] 🔴 可動橋 %s: 葉の縞の写し %s が無い（18 を建て直す）= 前の材のまま"), *Br.Name, *N);
				continue;
			}
			// 🔴 C-4H 段 5: 葉の道の面 = 床の材（18 が走れる葉の類だけに作る = 葉の飾り LEAFV には無い = 空のまま）
			const FString NF = M0->GetName() + TEXT("_FLR");
			UMaterialInterface* MF = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *NF, *NF));
			Br.LeafComp.Add(C);
			Br.LeafM0.Add(M0);
			Br.LeafMLoc.Add(ML);
			Br.LeafMFlr.Add(MF);
			const FString NS = M0->GetName() + TEXT("_FLS");
			UMaterialInterface* MS = MF ? LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *NS, *NS)) : nullptr;
			Br.LeafMFls.Add(MS);
			for (UMaterialInterface* Keep : { M0, ML, MF, MS }) { if (Keep) { GLeafMatKeep.Emplace(Keep); } }
			if (MF) { UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉の類 %s ｜ 側面と下面が石の写し %s"), *Br.Name, *Cls, MS ? *FString::Printf(TEXT("%s ✅"), *NS) : TEXT("🔴 無い（18 を建て直す）= 側と下面は縞のまま")); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉の類 %s ｜ 縞の写し %s ✅ ｜ 床の材の写し %s"), *Br.Name, *Cls, *N,
			       MF ? *FString::Printf(TEXT("%s ✅"), *NF) : (Cls.EndsWith(TEXT("_LEAF")) ? TEXT("🔴 無い（18 を建て直す）= 縞のまま") : TEXT("無し（走れない類 = 作らない）")));
		}
		const FVector Ax = FVector(Br.AxisUE.X, Br.AxisUE.Y, 0.f).GetSafeNormal();
		FVector Out = Br.PivotUE - Br.TipDownUE;
		Out.Z = 0.f;
		Out = (Out - Ax * FVector::DotProduct(Out, Ax)).GetSafeNormal();   // 外向き（軸 → 外環）
		FArm Arm2[2];
		Arm2[0].Side = -1;
		Arm2[1].Side = 1;
		FBox Tw[2] = { FBox(ForceInit), FBox(ForceInit) };
		for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
		{
			AStaticMeshActor* A = *It;
			int32 Kind = -1;
			for (const FName& T : A->Tags)
			{
				const FString TS = T.ToString();
				if (TS == TEXT("CCK_AKEY_CC_TB_TOWER_01")) { Kind = 0; break; }
				if (TS == TEXT("CCK_AKEY_CC_TB_LIFTBEAM_01")) { Kind = 1; break; }
				if (TS == TEXT("CCK_AKEY_CC_TB_COUNTERWEIGHT_01")) { Kind = 2; break; }
			}
			if (Kind < 0) { continue; }
			const FVector D = A->GetActorLocation() - Br.PivotUE;
			if (FVector2D(D.X, D.Y).Size() > 60.f * M2Cm) { continue; }      // ほかの橋の物
			const int32 S = (FVector::DotProduct(D, Ax) >= 0.f) ? 1 : 0;
			FVector O, E;
			A->GetActorBounds(false, O, E);
			if (Kind == 0) { Tw[S] += FBox(O - E, O + E); }
			else if (Kind == 1) { Arm2[S].Beam.Add(A); Arm2[S].Beam0.Add(A->GetActorTransform()); }
			else { Arm2[S].Cw = A; Arm2[S].Cw0 = A->GetActorTransform(); Arm2[S].Hang0 = FVector(O.X, O.Y, O.Z + E.Z); }
		}
		// 🔴 C-4H 段 6: 腕と一緒に振れる物（CCK_MOVE_<名>_ARM）= 塔と同じ側の分け方（軸の向きの側）
		for (int32 i = 0; i < Br.ArmFAll.Num(); ++i)
		{
			if (AActor* A = Br.ArmFAll[i].Get())
			{
				const FVector D = A->GetActorLocation() - Br.PivotUE;
				const int32 S = (FVector::DotProduct(D, Ax) >= 0.f) ? 1 : 0;
				Arm2[S].Fol.Add(A); Arm2[S].Fol0.Add(Br.ArmFAll0[i]);
			}
		}
		// 葉の当たりのある類（LEAF）= 留め点を読む相手
		UStaticMeshComponent* LeafC = nullptr;
		for (const TWeakObjectPtr<AActor>& LW : Br.Leaf)
		{
			if (AStaticMeshActor* LA = Cast<AStaticMeshActor>(LW.Get()))
			{
				UStaticMeshComponent* C = LA->GetStaticMeshComponent();
				if (C && C->GetCollisionEnabled() != ECollisionEnabled::NoCollision) { LeafC = C; break; }
			}
		}
		for (int32 S = 0; S < 2; ++S)
		{
			FArm& Arm = Arm2[S];
			if (!Tw[S].IsValid || Arm.Beam.Num() == 0)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 🔴 可動橋 %s の腕（側 %+d）: 塔 %s・腕の節 %d = 腕を動かさない（資産が無い）"), *Br.Name, Arm.Side,
				       Tw[S].IsValid ? TEXT("在る") : TEXT("無い"), Arm.Beam.Num());
				continue;
			}
			Arm.Pv = FVector(Tw[S].GetCenter().X, Tw[S].GetCenter().Y, Tw[S].Max.Z);
			// 腕の芯 = 腕の形の最も長い向き（内向き = 外向きの逆）・内の端 = 節の端の面の中心のうち最も内
			AStaticMeshActor* B0 = Cast<AStaticMeshActor>(Arm.Beam[0].Get());
			UStaticMesh* SM = (B0 && B0->GetStaticMeshComponent()) ? B0->GetStaticMeshComponent()->GetStaticMesh() : nullptr;
			if (!SM) { continue; }
			const FBox LB = SM->GetBoundingBox();
			const FVector Sc = B0->GetActorScale3D();
			const FVector Ext = LB.GetExtent() * Sc;
			const int32 K = (Ext.X >= Ext.Y && Ext.X >= Ext.Z) ? 0 : ((Ext.Y >= Ext.Z) ? 1 : 2);
			const FVector LAx = (K == 0) ? FVector::ForwardVector : ((K == 1) ? FVector::RightVector : FVector::UpVector);
			FVector InDir = B0->GetActorQuat().RotateVector(LAx).GetSafeNormal();
			if (FVector::DotProduct(InDir, -Out) < 0.f) { InDir = -InDir; }
			float Best = -1e9f;
			for (const TWeakObjectPtr<AActor>& BW : Arm.Beam)
			{
				if (AActor* BA = BW.Get())
				{
					for (const float Sg : { -1.f, 1.f })
					{
						const FVector Pl = LB.GetCenter() + LAx * (LB.GetExtent()[K] * Sg);
						const FVector Pw = BA->GetActorTransform().TransformPosition(Pl);
						const float Dd = FVector::DotProduct(Pw - Arm.Pv, InDir);
						if (Dd > Best) { Best = Dd; Arm.InEnd0 = Pw; }
					}
				}
			}
			// 葉の留め点（倒れた姿の座標）: 内の端の真下の葉の芯で床板の上面 → その高さ − 0.8m で横から葉の横の面
			if (LeafC)
			{
				const FTransform LT = LeafC->GetComponentTransform();
				const FVector Cc = FVector(Br.PivotUE.X, Br.PivotUE.Y, 0.f) + (-Out) * FVector::DotProduct(Arm.InEnd0 - Br.PivotUE, -Out);
				FCollisionQueryParams QP(SCENE_QUERY_STAT(XGearCCArm), true);
				FHitResult H1;
				const FVector S1 = FVector(Cc.X, Cc.Y, Br.PivotUE.Z + 60.f * M2Cm), E1 = FVector(Cc.X, Cc.Y, Br.PivotUE.Z - 20.f * M2Cm);
				if (LeafC->LineTraceComponent(H1, LT.TransformPosition(S1), LT.TransformPosition(E1), QP))
				{
					const FVector Top = LT.InverseTransformPosition(H1.ImpactPoint);
					const float Zs = Top.Z - BridgeLook::AttachDownM * M2Cm;
					const float Sg = (S == 1) ? 1.f : -1.f;
					FHitResult H2;
					const FVector S2 = FVector(Cc.X, Cc.Y, Zs) + Ax * Sg * (20.f * M2Cm), E2 = FVector(Cc.X, Cc.Y, Zs);
					if (LeafC->LineTraceComponent(H2, LT.TransformPosition(S2), LT.TransformPosition(E2), QP))
					{
						Arm.Att0 = LT.InverseTransformPosition(H2.ImpactPoint) + Ax * Sg * (BridgeLook::AttachOutM * M2Cm);
						Arm.bAtt = true;
					}
				}
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の腕（側 %+d）: 節 %d・重り %s ｜ 支点 (%.2f, %.2f, %.2f)m・腕の内の端 (%.2f, %.2f, %.2f)m（支点から %.2fm）・葉の留め点 %s (%.2f, %.2f, %.2f)m ｜ 振れ %.0f°（xgear.CCBridgeLook %d）"),
			       *Br.Name, Arm.Side, Arm.Beam.Num(), Arm.Cw.IsValid() ? TEXT("在る") : TEXT("🔴 無い"),
			       ToM(Arm.Pv).X, ToM(Arm.Pv).Y, ToM(Arm.Pv).Z, ToM(Arm.InEnd0).X, ToM(Arm.InEnd0).Y, ToM(Arm.InEnd0).Z, Best / M2Cm,
			       Arm.bAtt ? TEXT("✅") : TEXT("🔴 読めない（索を出さない）"), ToM(Arm.Att0).X, ToM(Arm.Att0).Y, ToM(Arm.Att0).Z,
			       BridgeLook::ArmSwingDeg, GXGearCCBridgeLook);
			Br.Arms.Add(Arm);
		}
	}

	UMaterialInterface* GunmetalMat(UWorld* W)
	{
		static TWeakObjectPtr<UMaterialInterface> GMat;
		static TWeakObjectPtr<UWorld> GMatWorld;
		if (GMat.IsValid() && GMatWorld.Get() == W) { return GMat.Get(); }
		GMatWorld = W;
		for (TActorIterator<AStaticMeshActor> It(W); It; ++It)
		{
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				if (TS.StartsWith(TEXT("CCK_CLS_")) && TS.EndsWith(TEXT("_GUNMETAL")) && It->GetStaticMeshComponent())
				{
					GMat = It->GetStaticMeshComponent()->GetMaterial(0);
					return GMat.Get();
				}
			}
		}
		return nullptr;
	}

	// 🔴 C-4H 段 4: 腕・重り・索を葉の角へ合わせる（見えだけ・当たり無し）
	void ApplyArms(UWorld* W, FBridge& Br)
	{
		const int32 Look = GXGearCCBridgeLook;
		const float Ang = FMath::Max(Br.Angle, 0.f);
		const bool bDirty = !FMath::IsNearlyEqual(Ang, Br.ArmApplied, 0.0005f) || Look != Br.ArmLookApplied;
		const float Dlt = (Look & 1) ? BridgeLook::ArmSwingDeg * Ang / FMath::Max(Br.UpDeg, 1.f) : 0.f;
		const FQuat R = QuatFor(Br, Dlt);
		const FQuat QL = QuatFor(Br, Ang);
		const FVector LeafLoc = Br.PivotUE - QL.RotateVector(Br.PivotUE);
		int32 NCable = 0;
		for (FArm& Arm : Br.Arms)
		{
			if (bDirty && ((Look & 1) || Arm.bMoved))
			{
				for (int32 i = 0; i < Arm.Beam.Num(); ++i)
				{
					if (AActor* A = Arm.Beam[i].Get())
					{
						if (USceneComponent* RC = A->GetRootComponent()) { if (RC->Mobility != EComponentMobility::Movable) { RC->SetMobility(EComponentMobility::Movable); } }
						const FTransform& T0 = Arm.Beam0[i];
						A->SetActorLocationAndRotation(Arm.Pv + R.RotateVector(T0.GetLocation() - Arm.Pv), R * T0.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
					}
				}
				for (int32 i = 0; i < Arm.Fol.Num(); ++i)   // 🔴 C-4H 段 6: 腕の内の端の留め金具 = 腕と同じ回し方
				{
					if (AActor* A = Arm.Fol[i].Get())
					{
						const FTransform& T0 = Arm.Fol0[i];
						A->SetActorLocationAndRotation(Arm.Pv + R.RotateVector(T0.GetLocation() - Arm.Pv), R * T0.GetRotation(), false, nullptr, ETeleportType::TeleportPhysics);
					}
				}
				if (AActor* A = Arm.Cw.Get())
				{
					if (USceneComponent* RC = A->GetRootComponent()) { if (RC->Mobility != EComponentMobility::Movable) { RC->SetMobility(EComponentMobility::Movable); } }
					const FVector Hang = Arm.Pv + R.RotateVector(Arm.Hang0 - Arm.Pv);
					A->SetActorLocation(Arm.Cw0.GetLocation() + (Hang - Arm.Hang0), false, nullptr, ETeleportType::TeleportPhysics);
				}
				Arm.bMoved = (Look & 1) != 0;
			}
			// 索 = 腕の内の端（回した後）→ 葉の留め点（葉と一緒に回した後）。資産の腕が隠れているときは出さない
			AActor* B0 = Arm.Beam.Num() > 0 ? Arm.Beam[0].Get() : nullptr;
			const bool bWant = (Look & 2) && Arm.bAtt && B0 && !B0->IsHidden();
			if (bWant && !Arm.Cable.IsValid())
			{
				UStaticMesh* Cyl = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
				if (Cyl)
				{
					FActorSpawnParameters SP;
					SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					AStaticMeshActor* C = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator, SP);
					if (C)
					{
						UStaticMeshComponent* CC = C->GetStaticMeshComponent();
						CC->SetMobility(EComponentMobility::Movable);
						CC->SetStaticMesh(Cyl);
						CC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
						if (UMaterialInterface* M = GunmetalMat(W)) { CC->SetMaterial(0, M); }
						C->Tags.Add(FName(TEXT("CCK_BRIDGE_CABLE")));
						Arm.Cable = C;
						Arm.CableVis = -1;
					}
				}
			}
			if (AStaticMeshActor* C = Arm.Cable.Get())
			{
				if (bWant && (bDirty || Arm.CableVis != 1))
				{
					const FVector P1 = Arm.Pv + R.RotateVector(Arm.InEnd0 - Arm.Pv);
					const FVector P2 = LeafLoc + QL.RotateVector(Arm.Att0);
					const FVector Dv = P2 - P1;
					const float Len = Dv.Size();
					if (Len > 1.f)
					{
						const float Dia = BridgeLook::CableDiaM * M2Cm / 100.f;
						C->SetActorTransform(FTransform(FRotationMatrix::MakeFromZ(Dv / Len).ToQuat(), (P1 + P2) * 0.5f, FVector(Dia, Dia, Len / 100.f)));
					}
				}
				if ((bWant ? 1 : 0) != Arm.CableVis)
				{
					C->SetActorHiddenInGame(!bWant);
					Arm.CableVis = bWant ? 1 : 0;
				}
				NCable += bWant ? 1 : 0;
			}
		}
		// 葉の縞 = 部品の座標の写し（ビット 4・資産の腕が見えている時だけ）。毎フレーム確かめる（ApplyKitMaterials が元へ配り直すため）
		bool bArmVis = false;
		for (const FArm& Arm : Br.Arms)
		{
			const AActor* B0 = Arm.Beam.Num() > 0 ? Arm.Beam[0].Get() : nullptr;
			bArmVis |= (B0 && !B0->IsHidden());
		}
		const int32 WantLoc = ((Look & 4) && bArmVis) ? 1 : 0;
		// 🔴 C-4H 段 5: 葉の道の面 = 床の材（盤面の床 v2 が入っているとき = 走る面と同じ見え）
		const int32 WantFlr = ((Look & 8) && bArmVis && XGearLookLB::On(XGearLookLB::Floor)) ? 1 : 0;
		int32 NLoc = 0, NFlr = 0, NFlrCls = 0, NFls = 0;
		for (int32 i = 0; i < Br.LeafComp.Num(); ++i)
		{
			UStaticMeshComponent* C = Br.LeafComp[i].Get();
			UMaterialInterface* M0 = Br.LeafM0[i].Get();
			UMaterialInterface* ML = Br.LeafMLoc[i].Get();
			UMaterialInterface* MF = Br.LeafMFlr.IsValidIndex(i) ? Br.LeafMFlr[i].Get() : nullptr;
			UMaterialInterface* MS = Br.LeafMFls.IsValidIndex(i) ? Br.LeafMFls[i].Get() : nullptr;
			if (!C || !M0 || !ML) { continue; }
			NFlrCls += MF ? 1 : 0;
			UMaterialInterface* Cur = C->GetMaterial(0);
			if (Cur != M0 && Cur != ML && (!MF || Cur != MF) && (!MS || Cur != MS)) { continue; }   // 他の切り替え（類の印・計測の材）が掛けた材は触らない
			// 🔴 β 橋と撮影: ビット 16 = 側面と下面が石の写し（_FLS）。無ければ・切なら前の写し（_FLR = 側と下面は縞）
			UMaterialInterface* WantF = ((Look & 16) && MS) ? MS : MF;
			UMaterialInterface* Want = (WantFlr && WantF) ? WantF : (WantLoc ? ML : M0);
			if (Cur != Want) { C->SetMaterial(0, Want); Cur = Want; }
			NLoc += (Cur == ML) ? 1 : 0;
			NFlr += (MF && (Cur == MF || (MS && Cur == MS))) ? 1 : 0;
			NFls += (MS && Cur == MS) ? 1 : 0;
		}
		const int32 FlrKey = WantFlr * 2 + ((Look & 16) ? 1 : 0);
		if (WantLoc != Br.LeafLocApplied || FlrKey != Br.LeafFlrApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉の縞 = %s（部品の座標の類 %d / 差し替えられる類 %d / 葉の類 %d）｜ 葉の道の面 = %s（床の材の類 %d / 写しのある類 %d）｜ 側面と下面 = %s（石の写しの類 %d）"), *Br.Name,
			       WantLoc ? TEXT("部品の座標（回る葉に付いて動く）") : TEXT("世界の座標（前）"), NLoc, Br.LeafComp.Num(), Br.Leaf.Num(),
			       WantFlr ? TEXT("床の材（上を向いた面・部品の座標）") : TEXT("縞のまま（前）"), NFlr, NFlrCls,
			       NFls > 0 ? TEXT("石積みと板石") : TEXT("縞（前）"), NFls);
			Br.LeafLocApplied = WantLoc;
			Br.LeafFlrApplied = FlrKey;
		}
		if (Look != Br.ArmLookApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の磨き xgear.CCBridgeLook %d: 腕と重り = %s・吊りの索 = %s（見えている索 %d / 腕 %d）・葉の縞 = %s・葉の道の面 = %s・葉 %.1f° → 腕 %.1f°"),
			       *Br.Name, Look, (Look & 1) ? TEXT("葉と一緒に動く") : TEXT("倒れた姿の向きで固定"), (Look & 2) ? TEXT("出す") : TEXT("出さない"),
			       NCable, Br.Arms.Num(), (Look & 4) ? TEXT("部品の座標") : TEXT("世界の座標"), (Look & 8) ? TEXT("床の材") : TEXT("縞"), Ang, Dlt);
		}
		Br.ArmApplied = Ang;
		Br.ArmLookApplied = Look;
	}
}

void XGearCCExt::Reset()
{
	GBridges.Reset();
	GBrParamLogged = false;
	GBrWCm = 1000.f; GBrHeadWCm = 1800.f; GBrHeadLenCm = 900.f; GBrThickCm = 160.f;   // 🔴 監査 C-7: 次の盤面に行が無ければ既定へ（前の盤面の値を持ち越さない）
	GRelics.Reset();
	GPhs.Reset();
	GHatches.Reset();
	GDrops = 0;
	bGathered = false;
	GLastCmd = -99;
}

bool XGearCCExt::ParseRow(const TArray<FString>& P)
{
	if (P.Num() == 0) { return false; }
	auto Num = [&P](int32 i) { return P.IsValidIndex(i) ? FCString::Atof(*P[i]) : 0.f; };
	const FString& K = P[0];
	if (K == TEXT("bridge") && P.Num() > 15)
	{
		// bridge | 名前 | 陣営 | 軸の点 x | y | z | 軸の向き x | y | 立つ角° | 倒れる秒 | 倒れた姿の先 x | y | z | 立った姿の先 x | y | z
		FBridge Br;
		Br.Name = P[1]; Br.Team = P[2];
		Br.PivotUE = ToUE(Num(3), Num(4), Num(5));
		Br.AxisUE = FVector(Num(6), -Num(7), 0.f).GetSafeNormal();
		Br.UpDeg = Num(8); Br.FallSec = FMath::Max(Num(9), 0.5f);
		Br.TipDownUE = ToUE(Num(10), Num(11), Num(12));
		Br.TipUpUE = ToUE(Num(13), Num(14), Num(15));
		GBridges.Add(Br);
		return true;
	}
	if (K == TEXT("drop"))
	{
		// drop | 橋の名前 | 中心 x | y | 床板の高さ | 内部の床の高さ | 口の大きさ m
		if (P.Num() > 6)
		{
			FHatch H;
			H.Bridge = P[1];
			for (const FHatch& O : GHatches) { H.Idx += (O.Bridge == H.Bridge) ? 1 : 0; }
			H.C = FVector2D(Num(2), Num(3)); H.ZTop = Num(4); H.ZFloor = Num(5); H.Size = FMath::Max(Num(6), 0.5f);
			GHatches.Add(H);
		}
		++GDrops;
		return true;
	}
	if (K == TEXT("relic") && P.Num() > 5)
	{
		FRelic R;
		R.Name = P[1]; R.PosUE = ToUE(Num(2), Num(3), Num(4)); R.HM = FMath::Max(Num(5), 0.5f);
		GRelics.Add(R);
		return true;
	}
	if (K == TEXT("ph") && P.Num() > 6)
	{
		FPh H;
		H.Key = P[1]; H.What = P[2]; H.Order = P[3]; H.PosUE = ToUE(Num(4), Num(5), Num(6));
		GPhs.Add(H);
		return true;
	}
	return false;
}

int32 XGearCCExt::NumBridges() { return GBridges.Num(); }

float XGearCCExt::BridgeAngleDeg(int32 Index) { return GBridges.IsValidIndex(Index) ? GBridges[Index].Angle : -1.f; }

namespace
{
	FAutoConsoleVariableRef CVarXGearCCBridgeFallRule(TEXT("xgear.CCBridgeFallRule"), GXGearCCBridgeFallRule,
		TEXT("CC 可動橋が倒れてくる先の決まり（docs/89 §13.4-16・17）: 1 = 入れる（既定・葉が通る所の機体を外へ押す・足跡の内に壁を置けない・着地点に選べない）/ 2 = 壁は高さで決める（倒れ切った葉が壁の頂 + 1 m より高い所は置ける）/ 0 = 切る（陰性対照）"));
}

int32 XGearCCExt::FallRule() { return GXGearCCBridgeFallRule; }
void XGearCCExt::SetFallRule(int32 V) { GXGearCCBridgeFallRule = V; }

bool XGearCCExt::BridgeFallFrame(int32 Index, FVector2D& OutPivot, FVector2D& OutDir, float& OutLenCm, float& OutHalfWCm)
{
	if (!GBridges.IsValidIndex(Index)) { return false; }
	const FBridge& Br = GBridges[Index];
	FVector2D Ax(Br.AxisUE.X, Br.AxisUE.Y);
	if (!Ax.Normalize()) { return false; }
	FVector2D Sp(-Ax.Y, Ax.X);
	float L = float(FVector2D::DotProduct(FVector2D(Br.TipDownUE.X - Br.PivotUE.X, Br.TipDownUE.Y - Br.PivotUE.Y), Sp));
	if (L < 0.f) { Sp = -Sp; L = -L; }
	if (L < 100.f) { return false; }
	OutPivot = FVector2D(Br.PivotUE.X, Br.PivotUE.Y);
	OutDir = Sp;
	OutLenCm = L;
	OutHalfWCm = GBrWCm * 0.5f;
	return true;
}

float XGearCCExt::BridgeLeafZCm(int32 Index, float AlongCm, float AngleDeg)
{
	FVector2D Pv, Sp;
	float L = 0.f, Hw = 0.f;
	if (!BridgeFallFrame(Index, Pv, Sp, L, Hw)) { return 1.e9f; }
	const FBridge& Br = GBridges[Index];
	const float Elev0 = FMath::Atan2(float(Br.TipDownUE.Z - Br.PivotUE.Z), L);
	const float A = FMath::DegreesToRadians((AngleDeg >= 0.f) ? AngleDeg : ((Br.Angle >= 0.f) ? Br.Angle : Br.UpDeg));
	const float El = FMath::Min(Elev0 + A, FMath::DegreesToRadians(89.5f));
	const float Len3 = L / FMath::Max(FMath::Cos(Elev0), 0.01f);
	if (AlongCm > Len3 * FMath::Cos(El) + 100.f) { return 1.e9f; }   // 立ち上がった葉の影の外
	return float(Br.PivotUE.Z) + FMath::Max(AlongCm, 0.f) * FMath::Tan(El) - GBrThickCm;
}

bool XGearCCExt::BridgeFallOutline(int32 Index, TArray<FVector2D>& OutPoly)
{
	OutPoly.Reset();
	FVector2D A, Sp;
	float L = 0.f, Hw = 0.f;
	if (!BridgeFallFrame(Index, A, Sp, L, Hw)) { return false; }
	const FVector2D Sd(-Sp.Y, Sp.X);
	const float Uh = FMath::Max(0.f, L - GBrHeadLenCm - 200.f), Hh = GBrHeadWCm * 0.5f;   // 先の頭（InBridgeFall と同じ境）
	auto P = [&](float U, float V) { OutPoly.Add(A + Sp * U + Sd * V); };
	P(0.f, -Hw); P(Uh, -Hw); P(Uh, -Hh); P(L, -Hh); P(L, Hh); P(Uh, Hh); P(Uh, Hw); P(0.f, Hw);
	return true;
}

bool XGearCCExt::BridgeBlocksWall(const FVector& FloorPt, float WallHCm)
{
	int32 Bi = -1;
	float Al = 0.f;
	if (!InBridgeFall(FVector2D(FloorPt.X, FloorPt.Y), 0.f, &Bi, nullptr, &Al)) { return false; }
	if (GXGearCCBridgeFallRule == 2) { return BridgeLeafZCm(Bi, Al, 0.f) - float(FloorPt.Z) < WallHCm + 100.f; }
	return true;
}

bool XGearCCExt::InBridgeFall(const FVector2D& P, float MarginCm, int32* OutIndex, FVector2D* OutSide, float* OutAlongCm)
{
	if (GXGearCCBridgeFallRule == 0) { return false; }
	for (int32 i = 0; i < GBridges.Num(); ++i)
	{
		FVector2D A, Sp;
		float L = 0.f, Hw = 0.f;
		if (!BridgeFallFrame(i, A, Sp, L, Hw)) { continue; }
		const FVector2D Sd(-Sp.Y, Sp.X);
		const FVector2D D = P - A;
		const float U = float(FVector2D::DotProduct(D, Sp)), V = float(FVector2D::DotProduct(D, Sd));
		const float HwU = (U >= L - GBrHeadLenCm - 200.f) ? (GBrHeadWCm * 0.5f) : Hw;   // 先の頭（落とし口のまわり）は広い
		if (U >= -MarginCm && U <= L + MarginCm && FMath::Abs(V) <= HwU + MarginCm)
		{
			if (OutIndex) { *OutIndex = i; }
			if (OutSide) { *OutSide = Sd * ((V >= 0.f) ? 1.f : -1.f); }
			if (OutAlongCm) { *OutAlongCm = U; }
			return true;
		}
	}
	return false;
}
// 🔴 C-4H 段 4: 資産へ替わった仮の形の札を出さない。ph 行の発注の文の中の鍵（CC_TB_TOWER_01 など）の資産が見えていれば札を出さない・数えない
static TSet<FString> GAssetVisibleKeys;
static double GAssetVisT = -1.0;
static FString PhAssetKey(const FString& Order)
{
	int32 I = Order.Find(TEXT("CC_"));
	while (I != INDEX_NONE)
	{
		int32 J = I;
		while (J < Order.Len() && (FChar::IsUpper(Order[J]) || FChar::IsDigit(Order[J]) || Order[J] == TCHAR('_'))) { ++J; }
		const FString K = Order.Mid(I, J - I);
		if (K.Len() >= 6 && FChar::IsDigit(K[K.Len() - 1]) && FChar::IsDigit(K[K.Len() - 2])) { return K; }
		I = Order.Find(TEXT("CC_"), ESearchCase::CaseSensitive, ESearchDir::FromStart, J);
	}
	return FString();
}
static void RefreshAssetVisible(UWorld* W)
{
	if (!W) { return; }
	const double Now = W->GetTimeSeconds();
	if (GAssetVisT >= 0.0 && Now - GAssetVisT < 1.0) { return; }
	GAssetVisT = Now;
	GAssetVisibleKeys.Reset();
	for (TActorIterator<AActor> It(W); It; ++It)
	{
		if (It->IsHidden()) { continue; }
		for (const FName& T : It->Tags)
		{
			const FString S = T.ToString();
			if (S.StartsWith(TEXT("CCK_AKEY_"))) { GAssetVisibleKeys.Add(S.Mid(9)); }
		}
	}
}
static bool PhReplacedByAsset(const FString& Order)
{
	const FString K = PhAssetKey(Order);
	return !K.IsEmpty() && GAssetVisibleKeys.Contains(K);
}
int32 XGearCCExt::NumPlaceholders()
{
	// レリックの置き場（PH_RELIC）は数えない = 置いてあるのは今ある資産 RELIC_01 そのもの（仮の形ではない）
	int32 N = 0;
	for (const FPh& H : GPhs) { N += (H.Key == TEXT("PH_RELIC") || (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE"))) || PhReplacedByAsset(H.Order)) ? 0 : 1; }   // 🔴 段 4: 資産へ替わった札は数えない
	return N;
}
int32 XGearCCExt::HatchFall() { return GXGearCCHatchFall; }
int32 XGearCCExt::NumHatches() { return GHatches.Num(); }
bool XGearCCExt::GetHatch(int32 I, FVector2D& OutC, float& OutZTop, float& OutZFloor, float& OutSize)
{
	if (!GHatches.IsValidIndex(I)) { return false; }
	const FHatch& H = GHatches[I];
	OutC = H.C; OutZTop = H.ZTop; OutZFloor = H.ZFloor; OutSize = H.Size;
	return true;
}
FString XGearCCExt::HatchName(int32 I) { return GHatches.IsValidIndex(I) ? FString::Printf(TEXT("%s#%d"), *GHatches[I].Bridge, GHatches[I].Idx) : FString(TEXT("-")); }
int32 XGearCCExt::HatchAt(const FVector2D& MapXY, float MarginM)
{
	for (int32 i = 0; i < GHatches.Num(); ++i)
	{
		if (FVector2D::Distance(MapXY, GHatches[i].C) <= GHatches[i].Size * 0.7072f + MarginM) { return i; }
	}
	return -1;
}
void XGearCCExt::SetBridgeCmd(int32 Cmd) { GXGearCCBridge = Cmd; }
int32 XGearCCExt::BridgeCmd() { return GXGearCCBridge; }
float XGearCCExt::BridgeUpFrac(int32 Index)
{
	return GBridges.IsValidIndex(Index) ? FMath::Clamp(GBridges[Index].Angle / FMath::Max(GBridges[Index].UpDeg, 1.f), 0.f, 1.f) : -1.f;
}

namespace { bool GNetBridgeOn = false; float GNetBridgeSec = -1.f; }
void XGearCCExt::SetNetBridge(bool bOn, float SecSinceFall)
{
	GNetBridgeOn = bOn;
	GNetBridgeSec = SecSinceFall;
}

void XGearCCExt::Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params)
{
	if (GBridges.Num() > 0 && !GBrParamLogged)
	{
		GBrParamLogged = true;
		int32 NRead = 0;
		auto Rd = [&](const TCHAR* Key, float& OutCm) { if (const FString* S = Params.Find(Key)) { const float V = FCString::Atof(**S); if (V > 0.f) { OutCm = V * 100.f; ++NRead; } } };
		Rd(TEXT("bridge_w"), GBrWCm); Rd(TEXT("bridge_head_w"), GBrHeadWCm); Rd(TEXT("bridge_head_len"), GBrHeadLenCm); Rd(TEXT("bridge_thick"), GBrThickCm);
		FVector2D Pv, Sp;
		float L = 0.f, Hw = 0.f;
		if (BridgeFallFrame(0, Pv, Sp, L, Hw))
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 橋が倒れてくる先（足跡）= 軸の点から水平 %.1f m・幅 %.1f m（先の頭 %.1f m × %.1f m）・葉の厚み %.1f m ｜ 配置ファイルから読んだ数 %d / 4 ｜ 決まり xgear.CCBridgeFallRule = %d"),
			       L / 100.f, GBrWCm / 100.f, GBrHeadWCm / 100.f, GBrHeadLenCm / 100.f, GBrThickCm / 100.f, NRead, GXGearCCBridgeFallRule);
		}
	}
	if (!W) { return; }
	if (GWorldRef.Get() != W)
	{
		GWorldRef = W;
		bGathered = false;
		GLastCmd = -99;
		for (FRelic& R : GRelics) { R.Actor = nullptr; R.bTried = false; }
	}
	GTime += Dt;
	if (!bGathered)
	{
		bGathered = true;
		for (FBridge& Br : GBridges)
		{
			Br.Leaf.Reset(); Br.Bar.Reset(); Br.Chute.Reset(); Br.AppliedAngle = -999.f; Br.Angle = -1.f; Br.AnimT = -1.f;
			Br.LeafF.Reset(); Br.LeafF0.Reset(); Br.BarA.Reset(); Br.ArmFAll.Reset(); Br.ArmFAll0.Reset();   // 🔴 C-4H 段 6
		}
		for (TActorIterator<AActor> It(W); It; ++It)
		{
			for (const FName& T : It->Tags)
			{
				const FString TS = T.ToString();
				// 🔴 C-4H 段 6: CCK_MOVE_<名>_<LEAF|ARM|BAR> = 動く組に載る資産・残りの写しの類（倒れた姿の変換を覚える）
				if (TS.StartsWith(TEXT("CCK_MOVE_")))
				{
					const FString Rest2 = TS.RightChop(9);
					int32 Us2 = INDEX_NONE;
					if (!Rest2.FindLastChar(TEXT('_'), Us2)) { continue; }
					const FString Nm2 = Rest2.Left(Us2), Grp = Rest2.RightChop(Us2 + 1);
					// 葉の残りの写し（PXA_S6_LEAF_*）は元の類のタグ CCK_CLS_BR_<名>_LEAF(V) も持つ = 葉の類として集まる（原点の類の式で回る）= ここでは二重に集めない
					bool bClsBr = false;
					for (const FName& T2 : It->Tags) { if (T2.ToString().StartsWith(TEXT("CCK_CLS_BR_"))) { bClsBr = true; break; } }
					if (bClsBr) { continue; }
					for (FBridge& Br : GBridges)
					{
						if (Br.Name != Nm2) { continue; }
						if (USceneComponent* RC = It->GetRootComponent()) { if (RC->Mobility != EComponentMobility::Movable) { RC->SetMobility(EComponentMobility::Movable); } }
						if (Grp == TEXT("LEAF")) { Br.LeafF.Add(*It); Br.LeafF0.Add(It->GetActorTransform()); }
						else if (Grp == TEXT("ARM")) { Br.ArmFAll.Add(*It); Br.ArmFAll0.Add(It->GetActorTransform()); }
						else if (Grp == TEXT("BAR")) { Br.BarA.Add(*It); }
					}
					continue;
				}
				if (!TS.StartsWith(TEXT("CCK_CLS_BR_"))) { continue; }
				// CCK_CLS_BR_<名前>_<部品>
				const FString Rest = TS.RightChop(11);
				int32 Us = INDEX_NONE;
				if (!Rest.FindLastChar(TEXT('_'), Us)) { continue; }
				const FString Nm = Rest.Left(Us), Part = Rest.RightChop(Us + 1);
				for (FBridge& Br : GBridges)
				{
					if (Br.Name != Nm) { continue; }
					if (Part == TEXT("LEAF") || Part == TEXT("LEAFV"))
					{
						if (USceneComponent* RC = It->GetRootComponent()) { RC->SetMobility(EComponentMobility::Movable); }
						Br.Leaf.Add(*It);
					}
					else if (Part == TEXT("BAR")) { Br.Bar.Add(*It); }
					else if (Part == TEXT("CHUTE")) { Br.Chute.Add(*It); }
				}
				break;
			}
		}
		GLeafMatKeep.Reset();   // 🔴 β 橋と撮影: 集め直すたびに持ち直す
		for (FBridge& Br : GBridges) { GatherArms(W, Br); }   // 🔴 C-4H 段 4: 腕・重り・葉の留め点
		for (FBridge& Br : GBridges) { BuildMerges(W, Br); }  // 🔴 β 橋と撮影: 葉に付く資産のまとめ
		for (const FBridge& Br : GBridges)
		{
			int32 NFolArm = 0;
			for (const FArm& Arm : Br.Arms) { NFolArm += Arm.Fol.Num(); }
			int32 NLeafCls = 0;
			for (const TWeakObjectPtr<AActor>& LW : Br.LeafF) { if (const AActor* A = LW.Get()) { for (const FName& T : A->Tags) { if (T.ToString().StartsWith(TEXT("CCK_CLS_"))) { ++NLeafCls; break; } } } }
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の動く組（C-4H 段 6）: 葉と一緒に回る物 %d（資産 %d・残りの写しの類 %d）・腕と一緒に振れる物 %d / 集めた %d・資産の閂 %d"),
			       *Br.Name, Br.LeafF.Num(), Br.LeafF.Num() - NLeafCls, NLeafCls, NFolArm, Br.ArmFAll.Num(), Br.BarA.Num());
		}
		for (const FBridge& Br : GBridges)
		{
			const FQuat Q = QuatFor(Br, Br.UpDeg);
			const FVector TipUp = Br.PivotUE + Q.RotateVector(Br.TipDownUE - Br.PivotUE);
			const float Err = float(FVector::Dist(TipUp, Br.TipUpUE));
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s（%s の側）: 葉 %d 類・閂 %d・鎖の筒 %d ｜ 軸の点 (%.1f, %.1f, %.2f)m・立つ角 %.1f°・倒れる秒 %.0f ｜ 倒れた姿の先 (%.1f, %.1f, %.2f)m → 立った姿の先 = C++ (%.1f, %.1f, %.1f)m / 設計 (%.1f, %.1f, %.1f)m = 差 %.1f cm %s"),
			       *Br.Name, *Br.Team, Br.Leaf.Num(), Br.Bar.Num(), Br.Chute.Num(),
			       Br.PivotUE.X / M2Cm, -Br.PivotUE.Y / M2Cm, Br.PivotUE.Z / M2Cm, Br.UpDeg, Br.FallSec,
			       Br.TipDownUE.X / M2Cm, -Br.TipDownUE.Y / M2Cm, Br.TipDownUE.Z / M2Cm,
			       TipUp.X / M2Cm, -TipUp.Y / M2Cm, TipUp.Z / M2Cm, Br.TipUpUE.X / M2Cm, -Br.TipUpUE.Y / M2Cm, Br.TipUpUE.Z / M2Cm, Err,
			       (Br.Leaf.Num() == 0) ? TEXT("🔴 葉の類が盤面に無い") : (Err > 10.f ? TEXT("🔴 軸の写しが設計と合わない") : TEXT("✅")));
		}
		if (GBridges.Num() + GRelics.Num() + GPhs.Num() > 0)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 増築: 可動橋 %d・落とし口 %d（位置を読んだ %d）・レリック %d・仮の形 %d 個（xgear.CCBridge %d・xgear.CCPlaceholder %d・🔴 段 3: 落とし口の降り方 xgear.CCHatchFall %d = %s）"),
			       GBridges.Num(), GDrops, GHatches.Num(), GRelics.Num(), GPhs.Num(), GXGearCCBridge, GXGearCCPlaceholder,
			       GXGearCCHatchFall, GXGearCCHatchFall == 0 ? TEXT("鎖の筒") : TEXT("自由落下（筒を撤去）"));
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] レリック（RELIC_01）: 配置の行 %d ｜ xgear.CCRelic %d = %s（🔴 C-4H 段 7 = Ric 2026-11-18 docs/78 §5c.5: CORE CONQUEST から外す・資産とコードは残す = docs/70 §8）"),
			       GRelics.Num(), GXGearCCRelic, GXGearCCRelic == 0 ? TEXT("置かない（既定）") : (GXGearCCRelic == 2 ? TEXT("置く・動かさない") : TEXT("置く（前の既定）")));
			for (const FPh& H : GPhs)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 仮の形: %s = %s（発注 %s）・位置 (%.1f, %.1f, %.1f)m"), *H.Key, *H.What, *H.Order,
				       H.PosUE.X / M2Cm, -H.PosUE.Y / M2Cm, H.PosUE.Z / M2Cm);
			}
		}
	}
	// ---- 可動橋 ----
	if (GBridges.Num() > 0 && GNetBridgeOn)
	{
		// 🔴 段 3: 試合 = 角はサーバーの時刻の関数（倒れ始めてからの秒）。手元の経過時間も開発の cvar も使わない（N-5）
		for (FBridge& Br : GBridges)
		{
			const float Sec = (GXGearCCBridgeSec > 0.f) ? GXGearCCBridgeSec : Br.FallSec;
			Br.AnimT = -1.f;
			Br.Angle = (GNetBridgeSec < 0.f) ? Br.UpDeg : FMath::Lerp(Br.UpDeg, 0.f, Profile(FMath::Clamp(GNetBridgeSec / FMath::Max(Sec, 0.01f), 0.f, 1.f)));
			ApplyBridge(W, Br);
			ApplyArms(W, Br);
		}
		GLastCmd = -99;   // 試合が終わって開発の口に戻ったら、姿を置き直す
	}
	else if (GBridges.Num() > 0)
	{
		const FString* Def = Params.Find(TEXT("bridge_default"));
		const int32 Cmd = (GXGearCCBridge >= 0) ? GXGearCCBridge : ((Def && *Def == TEXT("down")) ? 1 : 0);
		// 🔴 段 4: 撮影の口（xgear.CCBridgeAngle）を解いたら、姿の命令の角を置き直す（前は解いても途中の角のまま残った = 監査の枚 r0 の立った姿が 41° だった）
		static float GLastAngleCvar = -1.f;
		if (GLastAngleCvar >= 0.f && GXGearCCBridgeAngle < 0.f) { GLastCmd = -99; }
		GLastAngleCvar = GXGearCCBridgeAngle;
		if (Cmd != GLastCmd)
		{
			for (FBridge& Br : GBridges)
			{
				if (Cmd == 0) { Br.Angle = Br.UpDeg; Br.AnimT = -1.f; }
				else if (Cmd == 1) { Br.Angle = 0.f; Br.AnimT = -1.f; }
				else if (Cmd == 2) { Br.AnimFrom = (Br.Angle < 0.f) ? Br.UpDeg : Br.Angle; Br.AnimTo = 0.f; Br.AnimT = 0.f; Br.Angle = Br.AnimFrom; }
				else if (Cmd == 3) { Br.AnimFrom = (Br.Angle < 0.f) ? 0.f : Br.Angle; Br.AnimTo = Br.UpDeg; Br.AnimT = 0.f; Br.Angle = Br.AnimFrom; }
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋の姿: xgear.CCBridge %d（解いた値 %d = %s）"), GXGearCCBridge, Cmd,
			       Cmd == 0 ? TEXT("立った姿") : (Cmd == 1 ? TEXT("倒れた姿") : (Cmd == 2 ? TEXT("倒れる動き") : TEXT("上がる動き"))));
			GLastCmd = Cmd;
		}
		for (FBridge& Br : GBridges)
		{
			if (Br.AnimT >= 0.f)
			{
				const float Sec = (GXGearCCBridgeSec > 0.f) ? GXGearCCBridgeSec : Br.FallSec;
				Br.AnimT += Dt;
				const float S = Profile(Br.AnimT / Sec);
				Br.Angle = FMath::Lerp(Br.AnimFrom, Br.AnimTo, S);
				if (Br.AnimT >= Sec)
				{
					Br.Angle = Br.AnimTo;
					Br.AnimT = -1.f;
					UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 動きが終わった = %s（%.1f 秒）"), *Br.Name, Br.Angle <= 0.01f ? TEXT("倒れた姿") : TEXT("立った姿"), Sec);
				}
			}
			if (Br.Angle < 0.f) { Br.Angle = Br.UpDeg; }
			if (GXGearCCBridgeAngle >= 0.f)   // 🔴 段 4: 撮影の口
			{
				const float Want = FMath::Clamp(GXGearCCBridgeAngle, 0.f, FMath::Max(Br.UpDeg, 0.f));
				if (!FMath::IsNearlyEqual(Br.Angle, Want, 0.01f))
				{
					UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 角を直に置く %.1f°（前 %.1f°・立つ角 %.1f°・xgear.CCBridgeAngle %.1f）"), *Br.Name, Want, Br.Angle, Br.UpDeg, GXGearCCBridgeAngle);
				}
				Br.Angle = Want;
				Br.AnimT = -1.f;
			}
			ApplyBridge(W, Br);
			ApplyArms(W, Br);   // 🔴 C-4H 段 4: 腕・重り・吊りの索
		}
	}
	// ---- 宙に浮くレリック ----
	for (FRelic& R : GRelics)
	{
		if (!R.bTried && GXGearCCRelic != 0)   // 🔴 C-4H 段 7: 既定 0 = 生成しない（1 / 2 にしたらその時に生成する）
		{
			R.bTried = true;
			UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/AI/RELIC_01/RELIC_01_ai/StaticMeshes/RELIC_01_ai.RELIC_01_ai"));
			if (!SM)
			{
				// 資産が無い = 黙って代わりの形を置かない（docs/13 §16.5）
				UE_LOG(LogTemp, Error, TEXT("[CC-EXT] 🔴 RELIC_01 の形が無い（/Game/XGear/AI/RELIC_01）= 中州 %s のレリックは出さない"), *R.Name);
				continue;
			}
			FActorSpawnParameters SP;
			SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), R.PosUE, FRotator::ZeroRotator, SP);
			if (!A) { continue; }
			UStaticMeshComponent* C = A->GetStaticMeshComponent();
			C->SetMobility(EComponentMobility::Movable);
			C->SetStaticMesh(SM);
			C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			C->SetCastShadow(false);
			// 🔴 C-2P を閉じる: AStaticMeshActor の部品は「資産の既定の当たりを使う」（bUseDefaultCollision）が立っている。SetCollisionEnabled だけだと、
			//    部品が登録し直されたときに資産の既定（BlockAll）へ戻る = 「当たり無し」のつもりのレリックが線に当たっていた（光の公平の計器の影の点が回転と上下で動いた正体）。
			//    当たりの名前（NoCollision）で切り、アクターの当たりも切る。前の切り方へ戻す対照 = 環境変数 XGEAR_CC_RELIC_COLL=1
			{
				const FString Ev = FPlatformMisc::GetEnvironmentVariable(TEXT("XGEAR_CC_RELIC_COLL"));
				if (Ev.IsEmpty() || FCString::Atoi(*Ev) == 0)
				{
					C->SetCollisionProfileName(UCollisionProfile::NoCollision_ProfileName);
					A->SetActorEnableCollision(false);
				}
			}
			const FVector Ext = SM->GetBounds().BoxExtent * 2.f;
			const float MaxEdgeM = float(Ext.GetMax()) / M2Cm;
			const float Sc = (MaxEdgeM > 0.001f) ? R.HM / MaxEdgeM : 1.f;
			A->SetActorScale3D(FVector(Sc));
			A->Tags.Add(FName(TEXT("CC_KIT")));
			A->Tags.Add(FName(TEXT("CCK_RELIC")));
			R.Actor = A;
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 宙に浮くレリック %s: 中心 (%.1f, %.1f, %.2f)m・高さ %.1fm（資産の最大辺 %.3fm × %.2f）・影なし ｜ 当たりの設定（置いた直後の読み）= 名前 %s・資産の既定を使う %d・アクターの当たり %d（線に当たるかは [CC-SHADE] の「レリックに当たった線」で数える）"),
			       *R.Name, R.PosUE.X / M2Cm, -R.PosUE.Y / M2Cm, R.PosUE.Z / M2Cm, R.HM, MaxEdgeM, Sc,
			       *C->GetCollisionProfileName().ToString(), C->bUseDefaultCollision ? 1 : 0, A->GetActorEnableCollision() ? 1 : 0);
		}
		if (AStaticMeshActor* A = R.Actor.Get())
		{
			A->SetActorHiddenInGame(GXGearCCRelic == 0);
			if (GXGearCCRelic == 1)
			{
				const float Bob = 25.f * FMath::Sin(float(GTime) * 2.f * PI / 5.f);
				A->SetActorLocationAndRotation(R.PosUE + FVector(0.f, 0.f, Bob), FRotator(0.f, float(FMath::Fmod(GTime * 12.0, 360.0)), 0.f));
			}
			else if (GXGearCCRelic == 2)
			{
				A->SetActorLocationAndRotation(R.PosUE, FRotator::ZeroRotator);
			}
		}
	}
}

void XGearCCExt::DrawLabels(UCanvas* Canvas, APlayerController* PC)
{
	if (GXGearCCPlaceholder == 0 || !Canvas || !PC || !GEngine || GPhs.Num() == 0) { return; }
	FVector CamLoc = FVector::ZeroVector;
	FRotator CamRot = FRotator::ZeroRotator;
	PC->GetPlayerViewPoint(CamLoc, CamRot);
	UFont* F = XGearCCCfg::HudFont();   // 🔴 段 6: 書体を明示
	const float Sc = FMath::Max(1.f, Canvas->ClipY / 720.f);
	const float MaxCm = GXGearCCPlaceholderM * M2Cm;
	int32 NDrawn = 0;
	RefreshAssetVisible(PC->GetWorld());   // 🔴 段 4
	TArray<FVector2D> Used;
	for (const FPh& H : GPhs)
	{
		if (H.Key == TEXT("PH_RELIC")) { continue; }
		if (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE"))) { continue; }   // 🔴 段 3: 筒を撤去 = 札も出さない
		if (PhReplacedByAsset(H.Order)) { continue; }   // 🔴 段 4: 資産へ替わった = 札を出さない
		const float D = float(FVector::Dist(CamLoc, H.PosUE));
		if (D > MaxCm) { continue; }
		FVector2D S;
		if (!PC->ProjectWorldLocationToScreen(H.PosUE, S, false)) { continue; }
		if (S.X < 0.f || S.Y < 0.f || S.X > Canvas->ClipX || S.Y > Canvas->ClipY) { continue; }
		// 同じ所の札（可動橋の 4 類 = 軸の点）は重なって読めない = 下へずらす
		for (int32 Guard = 0; Guard < 10; ++Guard)
		{
			bool bClash = false;
			for (const FVector2D& U : Used)
			{
				if (FMath::Abs(U.Y - S.Y) < 12.f * Sc && FMath::Abs(U.X - S.X) < 360.f * Sc) { bClash = true; break; }
			}
			if (!bClash) { break; }
			S.Y += 13.f * Sc;
		}
		Used.Add(S);
		const FString Txt = FString::Printf(TEXT("仮: %s（%s）%.0fm"), *H.What, *H.Order, D / M2Cm);
		FCanvasTextItem T(S, FText::FromString(Txt), F, FLinearColor(1.f, 0.92f, 0.55f));
		T.Scale = FVector2D(Sc * 0.9f, Sc * 0.9f);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
		if (++NDrawn >= 16) { break; }
	}
}
