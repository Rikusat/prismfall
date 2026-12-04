// XGearCCVfxBuild — CORE CONQUEST の Niagara の効果を、エンジンの雛形のエミッタから組んで /Game/XGear/VFX に保存する（エディタだけ）。
//
//   🔴 完成フェーズ 段 6 c・docs/92 §6。資産（.uasset）は git に入れない（docs/13 §16）= content の工程（tools/ue/22_build_cc_vfx.py）が毎回ここから作る。
//   🔴 エディタのビルドだけで中身が在る（NiagaraEditor に依る）。焼いたビルドでは空（呼んでも 0 を返す）。
//   欄の名前は推測で書かない: Dump() が雛形の欄を全部ログへ出す（[CC-VFXB]）→ その名前で書く。
#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "XGearCCVfxBuild.generated.h"

UCLASS()
class XGEAR5_API UXGearCCVfxBuild : public UObject
{
	GENERATED_BODY()

public:
	// 雛形のエミッタ（/Niagara/DefaultAssets/Templates/Emitters）の欄・描き手を全部ログへ。返り値 = 出した行の数
	UFUNCTION(BlueprintCallable, Category = "XGear|CC") static int32 Dump();
	// /Game/XGear/VFX/NS_CC_* を作って保存する。返り値 = 作った数（失敗 = −1）。Report = 1 行ずつの結果
	// p236: 効果の素材（爆発のコマ送りの絵・弾の尾の絵・機体が割れた部品）を /Game/XGear/VFX に作る。材を作る前に呼ぶ。1 行目 =「OK …」か「NG …」
	UFUNCTION(BlueprintCallable, Category = "XGear|CC") static FString BuildAssets();
	// P1 VFX 第 1 段（docs/78 §5z-8）: 第 2 の表 = /Game/XGear/VFX2 の NS_X1_*（tools/ue/30_build_cc_vfx2.py が材を作った後に呼ぶ・前の表は触らない）
	UFUNCTION(BlueprintCallable, Category = "XGear|CC") static FString BuildSet2();
	// 素材の回（docs/78 §5z-10）: 専用のメッシュを /Game/XGear/VFX2/<Name> に建てる。Verts = 頂点 1 つ 18 個（位置 3・法線 3・UV0〜3 各 2・色 4）・Tris = 番号 3 つずつ。
	//   形の真実源 = tools/vfx/x2_meshes.py。在る物は描画の資源を放してから建て直す。返り値 = 1 行（✅ / 🔴・頂点・面・境界・UV の数 = 証人）
	UFUNCTION(BlueprintCallable, Category = "XGear|CC") static FString BuildMesh(const FString& Name, const TArray<float>& Verts, const TArray<int32>& Tris);
	// 素材の回: 第 3 の表 = /Game/XGear/VFX2 の NS_X2_*（材 M_X2_*・メッシュ SM_X2_*）。前の表（NS_X1_*）は触らない
	UFUNCTION(BlueprintCallable, Category = "XGear|CC") static FString BuildSet3();
	UFUNCTION(BlueprintCallable, Category = "XGear|CC") static FString BuildAll();   // 1 行目 =「OK 作った n・落ちた 0」か「NG …」・保存は呼んだ側（content のスクリプト）
};
