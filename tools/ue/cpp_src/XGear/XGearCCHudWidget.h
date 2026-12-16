// XGearCCHudWidget — CORE CONQUEST の試合の HUD を描く UMG のウィジェット（完成フェーズ 段 6 b・docs/92 §8・xgear.CCHudLook 2 / 3）。
//
//   🔴 描く物の一覧（板・字・線）は AXGearCCHUD::DrawHUD が毎フレーム埋めて渡す = 読む値・音・計器の行（[CC-EVENT]・[CC-HUD]・[CC-TAB]）は DrawHUD のまま。
//   ここは描くだけ: 板 = UI 用の材 M_CC_UI_Plate（切り子の板・計器・光の走り）/ 字 = Slate の書体をその大きさで（拡大しない = にじまない）+ 暗い縁 / 線 = なめらかな線。
//   🔴 β P2（docs/94・2026-11-23・xgear.CCHudLook 3）: Ric の UI の部品（テクスチャ /Game/XGear/UI/CC/T_CC_<ID>）を描く種類を足した:
//      Style 2 = 絵をそのまま（Slate の Image・回せる）/ 3 = 9 スライスの枠（Slate の Box・伸ばす向きは 1 つ）/
//      4 = 紋章・印（材 M_CC_UI_Icon = 明るさからチームの色を付ける・掛け算でない）/ 5 = スキルの枠（材 M_CC_UI_Skill = 藍の板 + 絵 + 再使用の扇 + 枠 + 使える光）。
//      材の動的インスタンスは種類ごとに別のプール（板・紋章・スキル）。プールは「その種類の何番目か」で引き、見えの値（絵の名前を含む）が変わったときだけ書く。
//   座標は画面の画素（DrawHUD の Canvas と同じ）。寸法は呼ぶ側が画面の比で決める（docs/64）。
#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "Styling/SlateBrush.h"
#include "XGearCCHudWidget.generated.h"

struct FXGearCCHudPlate
{
	FVector2f Pos = FVector2f::ZeroVector, Size = FVector2f::ZeroVector;
	int32 Style = 0;   // 0 = 無地の四角（Tint）/ 1 = 切り子の板の材 / 2 = 絵 / 3 = 9 スライスの枠 / 4 = 紋章の材 / 5 = スキルの枠の材 / 6 = ガラスの板（§5u: 後ろをぼかす + 角の丸い半透明 + 細い光の縁・Chamfer = 角の半径 px・EdgeW = 縁の太さ px・Ghost 1 = ぼかさない）
	                   // 🔴 見え 6（Ric 2026-11-25・docs/94 §2.8 の追記 2）: 7 = ガラスの板の部品（絵 Tex を材 M_CC_UI_Glass で = 中だけ透ける・Axis 0 = 箱〔余白 Margin の左右 = 端と光の点は伸ばさない〕/ -1 = 伸ばさない絵
	                   //    ・P0 = 中の不透明度・P1 = 明るさ・P2 = 全体の不透明度）/ 8 = 後ろのぼかしだけ（角の丸い四角・Chamfer = 角の半径 px・🔴 HUD4: Fill > 0 = その板のぼかしの強さ）
	                   // 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15）: 9 = すりガラスの層（Tex = 板の形 mask・Tex2 = 縁の照り glint・P0 白の混ぜ・P1 暗い色の濃さ・P2 照り・P3 斜めの反射・FillCol = 暗い色・Tint.A = 全体・
	                   //    V2 = 反射の帯（向き x, y・位置・幅）・Sweep 1 = post buffer の試合の画を板の形でぼかして敷く（Fill = ぼかしの σ px）・Axis 0 = 横に 3 つに割る〔Margin の左右〕/ -1 = 伸ばさない・bMirrorX）
	FLinearColor Tint = FLinearColor::Black, FillCol = FLinearColor::White, EdgeCol = FLinearColor(0.f, 0.f, 0.f, 0.f);
	float Fill = 0.f, Ghost = 0.f, Sweep = -1.f, Rainbow = 0.f, Chamfer = 0.18f, EdgeW = 0.045f;
	// β P2: 部品（Style 2〜5）
	FName Tex = NAME_None;                    // 部品の名前（例 U21 = /Game/XGear/UI/CC/T_CC_U21）。Style 5 の絵が無い = NAME_None（線の印は呼ぶ側が線で描く）
	FVector4f Margin = FVector4f(0.f, 0.f, 0.f, 0.f);   // Style 3: 9 スライスの余白（UV の L, T, R, B）
	int32 Axis = 0;                           // Style 3: 0 = 横に伸ばす（高さは元の比）/ 1 = 縦に伸ばす（幅は元の比）
	float Angle = 0.f;                        // Style 2・4: 回す角（ラジアン・時計回り）
	bool bMirrorX = false;                    // Style 7（伸ばさない板）: 左右の鏡で描く（docs/100 §7.1 = 得点の帯）
	FName Tex2 = NAME_None;                   // 🔴 HUD4（Ric 2026-12-14）: 2 枚目の絵（種類 9 = 縁の照り・種類 5 = 枠の差し替え）
	FVector4f Uv = FVector4f(0.f, 0.f, 1.f, 1.f);   // 🔴 HUD4 段 C: 種類 2 の絵の切り抜き（UV の左上 x, y・右下 x, y）= 既定は全部
	FVector4f V2 = FVector4f(0.f, 0.f, 0.f, 0.f);   // 🔴 HUD4: 種類 9 = 斜めの反射（向き x, y・位置・幅）/ 種類 5 = 枠の穴の角の落とし
	float P0 = 0.f, P1 = 0.f, P2 = 0.f, P3 = 0.f;   // Style 4: P0 = 色の付け替えの強さ・P1 = 明るさ・P2 = 影（1 = 色 Tint の一色の形 = 明るい背景の上の縁取り）/ Style 5: P0 = 再使用の満ち・P1 = 使える・P2 = 使えた瞬間の光・P3 = 暗く（封印・麻痺）
	bool SameLook(const FXGearCCHudPlate& O) const
	{
		return Style == O.Style && Tex == O.Tex && Tex2 == O.Tex2 && V2 == O.V2 && Uv == O.Uv && Margin == O.Margin && bMirrorX == O.bMirrorX && Tint == O.Tint && FillCol == O.FillCol && EdgeCol == O.EdgeCol && Fill == O.Fill && Ghost == O.Ghost && Sweep == O.Sweep && Rainbow == O.Rainbow
		       && Chamfer == O.Chamfer && EdgeW == O.EdgeW && P0 == O.P0 && P1 == O.P1 && P2 == O.P2 && P3 == O.P3
		       && FMath::IsNearlyEqual(Size.X * O.Size.Y, O.Size.X * Size.Y, 0.5f);
	}
};
struct FXGearCCHudText { FVector2f Pos = FVector2f::ZeroVector; FString S; float Px = 16.f; FLinearColor Col = FLinearColor::White; int32 Align = 0; int32 Face = 0; float Track = 0.f; bool bName = false; bool bSmall = false; bool bBold = false; float Hollow = 0.f; /* 🔴 HUD4b 段 G 直し 7: Hollow = 輪郭だけ（0〜1）*/ float ClipY0 = 0.f, ClipY1 = 0.f, ClipX1 = 0.f; bool bNoEdge = false; /* 🔴 HUD4f 直し 2: 暗い縁取りなし（撃破の知らせ = 見本）*/ /* 🔴 HUD4f: ClipX1 > 0 = 字を画素の x < ClipX1 だけ描く（撃破の知らせの字を左から拭き出す）*/ bool bTrackChar = false; /* 🔴 HUD4b 段 G 直し 13: 字間を 1 字ずつ置いて効かせる */ /* 🔴 HUD4b 段 G 直し 11: 横の帯だけ描く（画素の y・ClipY1 > ClipY0 のとき = 妨害の裂け）*/ /* 🔴 HUD4b 段 G 直し 2: 太らせる字（同じ色の 1 画素の縁取りでもう 1 回描く）*/   /* 🔴 HUD4b 段 F2: 字の下限（docs/92 §3）より小さい字 = ストアの 0.75 倍（Ric 2026-12-15）。[CC-LOOK] は別に数える */ };   // 🔴 HUD4 段 D: bName = 名札（p228 = 字の下限の外）   // 🔴 HUD4: Track = 字間（em の比・Slate の LetterSpacing）   // Face 3 = 大きな数字（Ric 2026-11-25: 組 7 = Kanit）   // p228: Face 1 = 名札の細い書体 / β P2: Face 2 = 数字（書体の組の数字の字・桁は同じ幅の升）
struct FXGearCCHudLine { FVector2f A = FVector2f::ZeroVector, B = FVector2f::ZeroVector; FLinearColor Col = FLinearColor::White; float Th = 1.f; bool bUnder = false; };   // bUnder = 影つきの線の影（線の層の 1 つ下に描く）
struct FXGearCCHudPoly { TArray<FVector2f> Pts; FLinearColor Col = FLinearColor::White; float Th = 1.f; };   // 折れ線（1 回の描き）
struct FXGearCCHudList
{
	TArray<FXGearCCHudPoly> Polys;
	TArray<FXGearCCHudPlate> Plates;
	TArray<FXGearCCHudText> Texts;
	TArray<FXGearCCHudLine> Lines;
	TArray<FXGearCCHudPlate> Over;   // β P2: 線の上・字の下に描く板（地図の印 = 道の折れ線の上 / 世界に付く撃破の印）
	void Reset() { Plates.Reset(); Texts.Reset(); Lines.Reset(); Polys.Reset(); Over.Reset(); }
	int32 Num() const { return Plates.Num() + Texts.Num() + Lines.Num() + Polys.Num() + Over.Num(); }
};

UCLASS()
class XGEAR5_API UXGearCCHudWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetList(FXGearCCHudList&& In) { List = MoveTemp(In); }
	void ClearList() { List.Reset(); Top.Reset(); Store.Reset(); World.Reset(); }
	void SetWorld(FXGearCCHudList&& In) { World = MoveTemp(In); }   // 🔴 HUD4c 4: 世界に付く印の層（定位置の HUD の板の下 = 先に描く）
	void SetStore(FXGearCCHudList&& In) { Store = MoveTemp(In); }   // 🔴 HUD4 段 C: 3 段目の層 = R のストアの画面（リスポーン待ちの字より上）
	void SetTop(FXGearCCHudList&& In) { Top = MoveTemp(In); }   // 🔴 HUD4 段 B: 上の層（HUD の字より上 = R のストアの画面・リスポーン待ち・作戦会議）
	// 字の幅と高さ（画素）= 描くときと同じ書体・同じ大きさで測る（Px = 字の大きさ = em の画素）
	static FVector2f MeasurePx(const FString& S, float Px, int32 Face = 0, float Track = 0.f, bool bPerChar = false);
	// β P2（§5u-2）: 書体の組（0 = 前の書体 / 1〜3 = 候補）= HUD がフレームの頭で置く（見え 4 のときだけ 1〜3）
	static void SetFontSet(int32 Set);
	static int32 FontSet();
	static int32 TakeBrushResets();   // 🔴 HUD4b 段 F4: 使い回しのブラシの握りを捨てた回数（読むと 0）
	bool MapReady();   // 🔴 HUD4b 段 H: 地図の材が在る
	static bool BlurOn();   // §5u-1: ガラスの板の後ろをぼかすか（xgear.CCHudBlur）
	// β P2（§5u-1）: ガラスの板の数・ぼかした数（前のフレーム）
	int32 NumGlass() const { return LastGlass; }
	int32 NumBlur() const { return LastBlur; }
	int32 NumMids() const { return Mids.Num() + IconMids.Num() + SkillMids.Num() + GlassMids.Num(); }
	bool HasGlassMat() const { return GlassMat != nullptr; }   // 見え 6: ガラスの板の材（無い = HUD は前の見えの板へ落とす）
	static bool GlassMatReady();                               // 同じ問いを、ウィジェットを持たない所から（材を 1 回だけ読む）
	static bool Glass4Ready();                                 // 🔴 HUD4: すりガラスの材 M_CC_UI_Glass4 が在るか（無い = HUD3 のまま）
	int32 NumH4() const { return LastH4; }                     // 🔴 HUD4: 前のフレームに描いたすりガラスの層の数（うち post buffer を読んだ数 = NumH4Post）
	int32 NumH4Post() const { return LastH4Post; }
	bool HasPlateMat() const { return PlateMat != nullptr; }
	// β P2: 部品のテクスチャ（/Game/XGear/UI/CC/T_CC_<名前>）。無い = nullptr（1 回だけ名指しの行）。HUD が「在るか」で線の印へ落とすのに使う
	static class UTexture2D* PartTex(FName Name);
	static int32 PartsLoaded();
	static int32 PartsMissing();
	int32 NumPartDraws() const { return LastPartDraws; }

protected:
	virtual int32 NativePaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect, FSlateWindowElementList& OutDrawElements,
	                          int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

private:
	int32 PaintPlates(const TArray<FXGearCCHudPlate>& Arr, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const;
	int32 PaintList(const FXGearCCHudList& Li, const FGeometry& G, FSlateWindowElementList& Out, int32 L, int32& NPlate, int32& NIcon, int32& NSkill, int32& NGlassP) const;   // 🔴 HUD4 段 B: 1 つの一覧を描く（List と Top）
	FXGearCCHudList List;
	FXGearCCHudList Top;   // 🔴 HUD4 段 B: 上の層
	FXGearCCHudList Store;   // 🔴 HUD4 段 C: 3 段目の層（R のストアの画面）
	FXGearCCHudList World;   // 🔴 HUD4c 4: 世界に付く印の層（いちばん下）
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> PlateMat;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> IconMat;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> SkillMat;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> GlassMat;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> Glass4Mat;    // 🔴 HUD4: すりガラス（ぼかしは Slate の板ごと = 種類 8）
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> Glass4PMat;   // 🔴 HUD4: すりガラス（post buffer = 試合の画を 1 回写して材でぼかす）
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> G4Mids;
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> G4PMids;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> RadialMat;   // 🔴 HUD4 段 B: 輪の満ち（種類 10・12 時から時計回り）
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> RadMids;
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> GlassMids;
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> Mids;
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> IconMids;
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> SkillMids;
	mutable TArray<FSlateBrush> Brushes, IconBrushes, SkillBrushes, GlassBrushes, G4Brushes, G4PBrushes;
	mutable TArray<FXGearCCHudPlate> LastSet, IconLast, SkillLast, GlassLast, G4Last, G4PLast;
	mutable TMap<FName, FSlateBrush> TexBrushes;   // 絵・枠のブラシ（テクスチャごとに 1 つ・描くたびに余白と種類を書いてから渡す = Slate は渡した時に写す）
	mutable bool bMatTried = false;
	mutable int32 LastPartDraws = 0;
	mutable int32 LastGlass = 0, LastBlur = 0, LastH4 = 0, LastH4Post = 0;
	mutable TArray<FSlateBrush> RadBrushes;      // 🔴 HUD4 段 B: 種類 10 のブラシと前に書いた値
	mutable TArray<FXGearCCHudPlate> RadLast;
	mutable int32 RadPool = 0;
	UPROPERTY(Transient) mutable TObjectPtr<class UMaterialInterface> MapMat;   // 🔴 HUD4b 段 H: 地図（種類 11 = 回す・寄せる・丸く切る）
	UPROPERTY(Transient) mutable TArray<TObjectPtr<class UMaterialInstanceDynamic>> MapMids;
	mutable TArray<FSlateBrush> MapBrushes;
	mutable TArray<FXGearCCHudPlate> MapLast;
	mutable int32 MapPool = 0;
	mutable int32 G4Pool[2] = { 0, 0 };   // 🔴 HUD4: 種類 9 のプールの数え（フレームの頭で 0）
	mutable FVector2f LastScr = FVector2f::ZeroVector;   // 🔴 HUD4: 画面の画素の大きさ（post buffer の座標 = 材の InvScr）
};
