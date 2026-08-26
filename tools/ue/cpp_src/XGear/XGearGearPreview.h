// XGearGearPreview — 🔴 v41 §3 機体選択のプレビュー（正典 = docs/41 §3a）
//
// SceneCapture2D で**実機メッシュをリアルタイムに描画**して RenderTarget を作る（HUD がそれを貼る）。
// 事前レンダの画像ファイルではない = バイナリを増やさない / 常に実物と一致（メッシュ差し替え・退行が
// 選択画面に即現れる = それ自体が実在ゲート）/ 回転プレビューが自然に作れる（docs/41 §3a）。
//
// 暗所ステージ（アリーナから遠い定位置）に機体メッシュ + キーライトを置き、ゆっくり回して撮る。
// メッシュは**実プレイヤー機体の Body から複製**する（= サムネが実メッシュと一致 = 退行の可視化）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearGearPreview.generated.h"

class UStaticMeshComponent;
class USceneCaptureComponent2D;
class UTextureRenderTarget2D;
class UPointLightComponent;
class UMaterialInstanceDynamic;

UCLASS()
class AXGearGearPreview : public AActor
{
	GENERATED_BODY()

public:
	AXGearGearPreview();
	virtual void Tick(float Dt) override;

	// HUD が選択画面を描くフレームに毎回呼ぶ（キャプチャは表示中だけ = 常時 SceneCapture のコストを避ける）。
	// Tint = 選択中プロファイルの色 / SrcMesh = 実プレイヤー機体の Body メッシュ（実メッシュ一致）。
	void Ping(const FLinearColor& Tint, class UStaticMesh* SrcMesh, float SrcMaxSpanM);
	UTextureRenderTarget2D* GetRT() const { return RT; }

private:
	UPROPERTY() TObjectPtr<USceneComponent> Root;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Mesh;
	UPROPERTY() TObjectPtr<USceneCaptureComponent2D> Capture;
	UPROPERTY() TObjectPtr<UPointLightComponent> Key;
	UPROPERTY() TObjectPtr<UPointLightComponent> Fill;
	UPROPERTY() TObjectPtr<UTextureRenderTarget2D> RT;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> MeshMid;
	float Spin = 0.f;
	float ShownT = 0.f;   // >0 の間だけ回転 + キャプチャ（HUD の Ping で更新）
	bool bInit = false;
	void EnsureInit();
};
