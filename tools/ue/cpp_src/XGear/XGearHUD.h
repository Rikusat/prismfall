// XGearHUD — 製品 HUD（Canvas 直描画）
//
// v8: 動画準拠の極小 HUD（ネームプレート + 最小バー / docs/21 G-6・G-8）
// 🔴 v17: **ゲーム UI 実装**（参考画像 `assets/reference/ui/ffa_hud_mockup.JPG` / 正典 docs/16 §9）
//   構成 = 左上 機体ステータス / 上中央 セッション / 右上 レーダー / 右下 順位 / 左下 アクション。
//
//   採用 = **Canvas 直描画（UMG ではない）**。根拠は docs/16 §9.1。要旨:
//     ① アセット非依存 = 再インポートで消えない（不具合25/27 は「資産が実行時に落ちる」型の事故だった）
//     ② 全てが cpp_src に載る = ready の 1 コマンドで再現でき、CC が無人ランで自己検証できる
//     ③ 参考画像の意匠（暗い半透明 + 細い枠 + グロー）は矩形/線/文字で十分に出せる
//
//   **段階分け**: 情報設計（本ファイル）と意匠（XGearTuning.h の `UI_*` 定数）を分離してある。
//   参考画像へ寄せる調整は `UI_*` だけを触れば済む。
//
// R-3 は死守 — VULNERABLE / WARDEN 接近の警告は本 HUD が引き継ぐ。
// デバッグ HUD は従来どおり F1 トグル内（CLAUDE.md §8 恒久規約）。

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "XGearHUD.generated.h"

class AXGearPawn;

UCLASS()
class XGEAR5_API AXGearHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;

private:
	// ---- 描画プリミティブ（意匠の最小単位） ----
	void DrawPanel(float X, float Y, float W, float H, float Alpha = -1.f);
	void DrawFrameLine(float X, float Y, float W, float H, const FColor& C, float A);
	void DrawBar(float X, float Y, float W, float H, float Frac,
	             const FColor& Fill, const FColor& Back);
	void DrawRing(float CX, float CY, float R, const FColor& C, float A, int32 Seg = 40);
	void DrawPlate(const FVector& WorldPos, const FString& Name, const FColor& Color,
	               float HpFrac /* <0 = バー無し */);

	// ---- 構成要素（参考画像の 5 ブロック） ----
	void DrawStatusPanel(AXGearPawn* P);    // 左上: ロゴ / HP / EN / RPM（旧 BLADES 列の読み替え）
	void DrawSessionBar(AXGearPawn* P);     // 上中央: スコア | 残時間 | 順位 + フェーズ + 予告
	void DrawRadar(AXGearPawn* P);          // 右上: 地形・管轄・弦・オーブ（**敵は出さない** = Ric 裁定）
	void DrawRanking(AXGearPawn* P);        // 右下: 上位3 + 自分（**Guardian を含めない** = Ric 裁定）
	void DrawActionBar(AXGearPawn* P);      // 左下: Shift/Space/C/E/R/B と CD
	void DrawWarnings(AXGearPawn* P);       // 中央下: VULNERABLE 等（R-3 の死守分）
	void DrawStore(class AXGearPawn* P);   // v79 docs/63 §5
	// 🔴 v123 / docs/66 §4: 確認部屋のキルストリーク・ボタン（pt を消費しない）
	void DrawPracticeBar(class AXGearPawn* P);
	// ══════ 🔴 v181 / docs/68 §0b: モデル確認コンソール（INSPECT）══════
	//   一覧 + **出所の常時表示** + 操作列。UMG ではなくここで描く理由:
	//   基底 `MkButton` は別々に配線できるのが 6 個までで（index 5 以上が全部 OnBtn5）、
	//   18 件の一覧が作れない。確認部屋の帯・ストアで実証済みの
	//   「格子 + カーソル当たり判定」を使う（§5.32 = 在るものを使う）。
	void DrawInspect(class AXGearPawn* P);
	int32 InspectSel = 0;        // 一覧の選択
	int32 InspectHover = -1;
	int32 InspectApplied = -1;   // 🔴 実際に着せた添字（選択 ≠ 適用 を必ず区別する）
	float InspectLogT = 0.f;
	float InspectTurnDeg = 0.f;  // ターンテーブル角
	bool  bInspectAutoTurn = true;
	int32 InspectMotion = 0;     // 0=静止 1=前進 2=旋回
	int32 InspectCtlHover = -1;  // 操作列のホバー
	// ══════ 🔴 v185 §1: 比較 2 体 + 段の入れ替え ══════
	//   B 体は**部屋に居る機体を借りる**（新しい被写体を作らない / §5.32）。
	int32 InspectCmpIdx = -1;    // B に着せた添字（-1 = 比較していない）
	TWeakObjectPtr<class AXGearPawn> InspectPartner;
	// 🔴 選ぶ動作は 1 本（人のクリックも検証リグもここを通る）
	void  InspectPick(class AXGearPawn* P, int32 K, const TCHAR* Why);
	void  InspectSetCompare(class AXGearPawn* P, int32 K);   // 🔴 v185 §1 比較 2 体
	float InspectRigT = 0.f;
	int32 InspectRigStep = 0;
	float PracticeLogT = 0.f;
	float PracticeFadeK = 0.f;
	float FramingLogT = 0.f;
	void DrawShotGauge(AXGearPawn* P);      // v35 §3: スピードメーター型 射撃ゲージ（docs/36）
	void DrawCrosshair(AXGearPawn* P);      // v35 §1: カーソル照準の照星（画面中央）
	void DrawGearSelect(AXGearPawn* P);     // v40 §3: リスポーン/開始の機体選択（名 + 三軸バー）
	void DrawMarked(AXGearPawn* P);
	void DrawIdleFwd(AXGearPawn* P);   // 🔴 v177: 前進の到達を画面に出す         // v58 §4c: MARKED 最小 HUD
	float MarkPulseT = 0.f;
	// 🔴 v163 §3: 捕捉 1 回につき 1 行だけ「描いた」を出す（毎フレーム出さない）
	bool  bMarkDrawLogged = false;
	// 🔴 v165 §2: 過去ステージの一覧（最小の選択画面）
	void  DrawStageList();
	int32 StageSel = 0;
	void DrawActionIcon(float X, float Y, const TCHAR* Key, const TCHAR* Name,
	                    float ReadyFrac, bool bActive, const FColor& Tint,
	                    float RejectFlash = 0.f, int32 RejectReason = 0,
	                    int32 Verb = -1, bool bLack = false, float Tile = 0.f);   // v41.1 拒否明滅 / v89 動詞グリフ
	// 🔴 v89 / docs/64 §3: 動詞アイコンを**手続きで描く**（新規アセットに依存しない）。
	//   単色のベクタ図形 + 状態色。Verb は EXGearVerb（XGearHUD.cpp 内の enum）。
	void DrawVerbGlyph(int32 Verb, float CX, float CY, float R, const FColor& C, float A);
	// 🔴 v89: アイコンの**状態そのもの**を記録する（画素ではなく、描画を駆動している値を測る）。
	//   経緯 = 画素プローブは枠線とキー文字を拾って状態色を測れず、閾値を 2 度動かしかけた
	//   （docs/56 §1e「数字を良くする調整」の形）。→ 測る対象を描画の**入力**へ移した。
	//   0=使用可 / 1=CD中 / 2=資源不足 / 3=選択中
	int32 HudIconState[16] = {0};
	int32 HudIconN = 0;
	float HudStateLogT = 0.f;
	float StoreHoverLogT = 0.f;   // v91: ホバー実測の 1Hz census
	// 🔴 v113 / docs/65 §1.3: **重なりは実測から逆算して解く**（v92 の作法）。
	//   ストアで描いた「インク」（文字 / 画像）の矩形を全部集めて、交差を数える。
	//   🔴 セルの枠と強調は**領域を厳密に分割**しているので構造的に重ならない
	//      → 測る対象は「セルからはみ出し得るもの」= 文字と画像だけにしてある。
	struct FXGearUiBox
	{
		float X = 0.f, Y = 0.f, W = 0.f, H = 0.f;
		FString Tag;
	};
	TArray<FXGearUiBox> StoreBoxes;
	float StoreLayoutLogT = 0.f;
	// 🔴 v114 docs/65 §3 の対照専用（`xgear.VisProbeCtl 1` 以外では常に 1.0 = v113 と画素一致）
	float StoreFadeK = 1.f;
	bool  bStorePrevOpen = false;
	// 🔴 v116: HERO が**実際にどれだけ大きく描かれたか**を実測して出す
	//   （「主役にした」を言葉でなく数字で示す = docs/56 §1b）
	float HeroPortraitW = 0.f, HeroPortraitH = 0.f, HeroPortraitAR = 0.f;
	float HeroGlyphR = 0.f;
	float HeroSrcW = 0.f, HeroSrcH = 0.f;
	FString HeroKeyDbg;
	float HeroRectX = 0.f, HeroRectY = 0.f;   // v118 §2: 画素側の検査が見る矩形
	float StoreInfoUsedH = 0.f;   // v116: 説明ブロックが実際に使った高さ[px]
	// 🔴 v113: ストアは**全画面だが最前面ではない**。DrawStore(1304 行) の**後**に
	//   HP パネル / セッションバー / レーダー / アクション列 / ゲージが重ねて描かれる。
	//   → 「ストア内だけ」を測る検査は**Ric が見る量を測れていない**（docs/40 §0 と同型）。
	//   実際 v113 の初回実写で「試合は進行中」の帯がレーダーに重なっていたのに
	//   ストア内の重なりは 0 件だった。**常設 HUD も障害物として測る。**
	//   各描画関数が自分の外形を Next へ入れ、フレーム末に確定させる
	//   （DrawStore は 1 フレーム前の確定値を読む = 幾何は静的なので一致する）。
	TArray<FXGearUiBox> HudBlockBoxes, HudBlockNext;
	// 🔴 v196 §2 census: STAGE 窓（v165）の窓・セルの矩形と、確認部屋のボタン列の矩形。
	//   「クリックが効かない」を推測で直さず、**どの矩形の上を押して誰が受けたか**を測る計器。
	TArray<FXGearUiBox> StageCellBoxes;
	FXGearUiBox StageWinBox;
	FXGearUiBox PracColBox;
	bool bPracColLogged = false;
	void NoteHudBlock(float X, float Y, float W, float H, const TCHAR* Tag);
	// 🔴 v195 §1: 時計ブロックの実幅（板 260px と下 2 行の文字幅の最大）。矩形は実寸で控える
	float SessionBlockW = 260.f;
	float LastCanvasW = 0.f, LastCanvasH = 0.f;   // v195 §1: 直前に描いた canvas 寸法（[HUD-RECT] 用）

public:
	// 🔴 v195 §1: 残った常設 HUD の実矩形を [HUD-RECT] として出す（計器の除外矩形の真実源）
	void LogHudRects(const TCHAR* Why);
	// 🔴 v196 §2 census: (X,Y) が STAGE 窓のどのセルの上か（-1 = どのセルでもない）。
	int32 StageCensusAt(float X, float Y, bool& bInWin) const;
	// 🔴 v196 §2 census リグ: 押す点（画面比）= セル1 の左 1/4（列と重なる側）/ 右 3/4 / 以降は各セル中央
	int32 StageCensusPoints(TArray<FVector2D>& Out) const;

private:

	// レーダー座標変換（ワールド cm → レーダー内 px。自機の向きが常に上）
	bool RadarProject(const FVector& WorldCm, const FVector& SelfCm, float SelfYaw,
	                  float CX, float CY, float& OutX, float& OutY) const;

	bool bUiLogged = false;   // 起動時に 1 度だけ [UI] 構成ログを出す（無人ランの突合用）
	float UiLogT = 0.f;       // [UI検証] を毎秒 1 行出すためのタイマ
	// v41 §3: 機体選択の SceneCapture プレビュー（暗所ステージで実機メッシュを回して撮る actor）。
	//   選択画面を描くフレームだけ Ping する（表示中だけキャプチャ = PERFW 配慮）。
	TWeakObjectPtr<class AXGearGearPreview> GearPreview;
	bool bGearSelLogged = false;
	bool bPrevGearClick = false;   // クリック選択のエッジ検出（押しっぱなしで ApplyProfile を連打しない）
	bool bGearHeroMissLogged = false;   // v42 §2: ヒーロー画像欠落の 🔴 を 1 度だけ出す（silent にしない）
	// ---- 🔴 v43 §6b HUD 統一（docs/43 §6b）----
	float GaugeNeedleDisp = 0.f;    // 針の表示値（イージング = 実値へ 12/s で追従）
	bool bGaugePrevRed = false;     // 過熱閾値の跨ぎ検出（跨いだ瞬間 = 赤フラッシュ）
	float GaugeRedFlashT = 0.f;     // 赤フラッシュの残り
	float ScoreDisp = -1.f;         // スコアのカウントアップ表示値（獲得が「動いて」見える）
	float ScorePopT = 0.f;          // 獲得ポップ（+N の一瞬の拡大）
	// 🔴 v42.1 F-2: 機体選択の UMG widget（HUD 本体は Canvas 維持・機体選択のみ UMG）。
	TWeakObjectPtr<class UXGearGearSelectWidget> GearSelWidget;

public:
	// v48.1 不具合54 リグ用: 選択ウィジェットへの読み口（実経路のフォーカス窃取再現）
	class UXGearGearSelectWidget* GetSelectWidget() const { return GearSelWidget.Get(); }

private:
	bool bUmgFeatLogged = false;   // [FEAT] UI 実在検査のログ（不具合27 型退行防止）を 1 度出す
};
