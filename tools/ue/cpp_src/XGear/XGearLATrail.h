// XGearLATrail.h — 🔴 L-A ビット 32（docs/80 §9 = VFX: 光の尾・床の筋）。docs/80 §2 で法は解除済み（光の尾・床の筋 = 全モード）。
//   機体の軌跡を短く（0.4s）記録し、帯（リボン）を手続きの形で毎フレーム作り直す。見た目だけ（当たり・判定に触れない = R-3 は不変）。
//   材 = M_XG_VertexEmissive（頂点の色 = 発光・頂点の α = 不透明度・無灯火の半透明）= 新しい資産を足さない。
//   2 種: 光の尾（機体の後ろ・カメラへ向けた帯）/ 床の筋（機体の下の床に平らに伸びる帯）。値はモード別（XGearTuning::LA::CC / PF）。
#pragma once

#include "CoreMinimal.h"

class AActor;
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;

struct FXGearLATrailParams
{
	float LifeSec = 0.4f;        // 尾の長さ = 速さ × これ（docs/80 §8 0.3〜0.5s）
	float WidthM = 0.25f;        // 帯の幅
	float HeightM = 0.6f;        // 床からの高さ（床の筋は 0.03）
	float BackM = 1.4f;          // 機体の中心から後ろへ
	float SideM = 0.f;           // 左右へのずれ（2 本のエンジン = ±）
	float Emis = 4.f;            // 発光の強さ（頂点の色 × これ・材の EmissiveMul は 1）
	float Alpha = 0.85f;         // 頭の不透明度（尾へ向かって 0）
	float MinSpeedMps = 3.f;     // これより遅いと出さない（止まっている機体に尾は無い）
	bool bFloor = false;         // true = 床に平らな帯（床の筋）/ false = カメラへ向けた帯（光の尾）
};

class FXGearLATrail
{
public:
	// Owner に手続きの形の部品を足す（世界の座標で持つ = 機体に付いて回らない）
	void Init(AActor* Owner, const FXGearLATrailParams& P, const TCHAR* Name);
	// 毎フレーム: 機体の位置・向き（ヨー）・速さ・色。bOn = L-A ビット 32 とモードが掛かっているか
	void Tick(float Dt, const FVector& PosCm, float YawDeg, float SpeedMps, float FloorZCm, const FLinearColor& Col, bool bOn);
	void Clear();
	int32 NumPoints() const { return Pts.Num(); }
	bool IsVisible() const;
	FXGearLATrailParams Params;

private:
	struct FPt { FVector P; double T; float A; };
	TArray<FPt> Pts;
	TWeakObjectPtr<UProceduralMeshComponent> Mesh;
	TWeakObjectPtr<UMaterialInstanceDynamic> Mid;
	bool bBuilt = false;
};
