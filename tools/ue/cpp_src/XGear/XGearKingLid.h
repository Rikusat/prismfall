// XGearKingLid — v55 §1: 王の蓋（正典 = docs/54 §1）
//
// 🔴 なぜ作り直すのか（docs/54 §1a = Ric の v54 実走所見）:
//   旧実装は **一枚絵（片面の板）** を寝かせて蓋にしていた。板は片面なので、
//   角度によっては**裏面が見えてしまう**（Ric が実際に見た）。減光や向き調整では直らない —
//   「裏が無い物」を置いている限り、いつか裏は見える。
//   → **閉じた立体（solid）だけで組む。** 板を一枚も使わなければ、
//     どの角度から見ても裏面は原理的に存在しない = **構造で保証する**。
//
// 構成（docs/54 §1b の三層）:
//   [上層] 外環リング（十二宮の彫り）  ← 上からは見えない前提でよい
//   [中層] 虹彩状の扉（開閉する分割板） ← 開くと外へ退く
//   [下層] 開口部の奥へ続く筒          ← **奥に眼が座る**（覗いている感 = 奥行き）
//
// 「覗いている感」の三点（docs/54 §1c）:
//   ① 奥行き: 眼は開口面ではなく**筒の奥**（EyeRecessM）に置く
//   ② 視線の光条: 眼から地上へ届く柔らかいコーン。1 位を追って地面を舐める。
//      🔴 **これは告知であって判定ではない**（Guardian の視線コーン＝捕食判定とは別物）。
//         混同させないため色を分ける（王 = 琥珀〜金 / Guardian = 紫・捕捉赤）。
//   ③ 瞳の追従: 虹彩の中で**瞳がずれる**（眼球ごと回すのではなく、瞳が動く）
//
// トーン（docs/54 §1d）: 血の赤を避け、**琥珀〜金〜白金**の荘厳な発光。
//   王は怪物ではなく**君主**である。恐怖ではなく世界観として成立させる。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearKingLid.generated.h"

class UStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;

UCLASS()
class XGEAR5_API AXGearKingLid : public AActor
{
	GENERATED_BODY()

public:
	AXGearKingLid();

	// 高度 AltM（m）の中央上空に組み上げる。失敗したら nullptr。
	static AXGearKingLid* SpawnLid(UWorld* W, float AltM);

	// ---- 外部（王のスケジュール側）が動かす口。**時刻は一切ここで決めない** ----
	//   🔴 docs/54 の不可侵 = 王のスケジュール。本アクタは「見え」だけを持ち、
	//      いつ開くか・いつ眼が出るかは既存の段階機械が決める。
	void SetOpenAmount(float K01);                       // 0=閉 / 1=全開（虹彩が退く）
	void SetEyeReveal(float K01);                        // 0=閉眼 / 1=開眼
	void SetGaze(const FVector& GroundLoc, bool bOn, bool bTargetLocal = false);   // 視線の光条 + 瞳の追従
	void SetPreset(int32 P);                             // §1e 3 案（眼の露出度・光条の強さ）
	// 🔴 撮影リグ専用。true の間は開閉・開眼を 1 に**固定**する。
	//   これが無いと、王の段階機械が毎 Tick SetOpenAmount(Ease) で上書きするので
	//   リグの「開けろ」が 1 フレームで消える（実写で踏んだ = 閉じた蓋ばかり撮れていた）。
	// 🔴 v61 §1: v56 承認済みビジュアルへ完全復帰。タイトル専用の減光/虹彩拡大/瞳拡大は**全撤去**
	//   （v42.1 承認規約違反の是正）。SetForceOpen は v56 と同じく**フラグを立てるだけ**。
	void SetForceOpen(bool bOn) { bForceOpen = bOn; }

	float AltM() const { return LidAltM; }
	FVector EyeWorldLoc() const;
	// [FEAT] 実在ゲート: 「組んだ」ではなく **「何が何個あるか」** を主張する
	void LogCensus() const;
	// 🔴 「画面を何が占めているか」を**推測でなく数字で**出す（docs/42 §0 の流儀）。
	//   実写を目視で読もうとして 3 回誤読したので、部材ごとの距離と視直径を印字する。
	void LogSeenFrom(const FVector& Cam) const;

	virtual void Tick(float Dt) override;

protected:
	virtual void BeginPlay() override;

private:
	UStaticMeshComponent* MakePart(const TCHAR* Name, UStaticMesh* Mesh, UMaterialInterface* Mat,
	                               const FVector& RelLoc, const FRotator& RelRot,
	                               const FVector& ScaleCm, bool bAbsolute = false);

	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> RingSegs;    // 上層: 外環（十二宮）
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> RingTicks;   // 上層: 12 の目盛り彫り
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> IrisBlades;  // 中層: 虹彩の板
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> TubeStaves;  // 下層: 筒（縦桟）
	UPROPERTY() TObjectPtr<UStaticMeshComponent> EyeIris = nullptr;   // 眼: 虹彩（円盤）
	UPROPERTY() TObjectPtr<UStaticMeshComponent> EyePupil = nullptr;  // 眼: 瞳（追従してずれる）
	UPROPERTY() TObjectPtr<UStaticMeshComponent> EyeBack = nullptr;   // 眼: 奥の眼球（KING_EYE_01）
	UPROPERTY() TObjectPtr<UStaticMeshComponent> GazeCone = nullptr;  // 視線の光条
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> IrisMid = nullptr;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> ShaftMid = nullptr;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> RingMids;
	UPROPERTY() TObjectPtr<UPointLightComponent> EyeLit = nullptr;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> RimLits;   // v60 §1: タイトルで減光する縁灯

	float LidAltM = 240.f;
	float OpenK = 0.f;        // 目標
	float OpenShown = 0.f;    // 実際に反映されている値（なめらかに追う）
	float EyeK = 0.f;
	float EyeShown = 0.f;
	float SpinT = 0.f;        // §1e 微速の回転
	float BlinkT = 0.f;       // 長間隔のまばたき
	float BlinkNext = 11.f;   // v58 §4b: 不規則な間隔（8〜15s 乱数）
	FVector2D EyeFollow = FVector2D::ZeroVector;   // v58: カーソル微追従（遅延つき）
	FRandomStream EyeRand = FRandomStream(7);
	float EyeProbeT = 0.f;
	FVector2D EyeProbePrev = FVector2D::ZeroVector;   // v58 §4b [FEAT]
	FVector2D EyeProbePxPrev = FVector2D(-1.f, -1.f);   // v59 §5 [FEAT] 画面 px 変位
	float GazeT = 0.f;
	bool  bGazeOn = false;
	bool  bGazeTargetLocal = false;   // v60 §2: 標的が自機 = 光条を本人視界に出さない（染め防止）
	FVector GazeGround = FVector::ZeroVector;
	FVector GazeShown = FVector::ZeroVector;
	int32 Preset = 0;
	bool  bBuilt = false;
	bool  bForceOpen = false;
	bool  bTitleIrisScaled = false;   // v59 §5
};
