// XGearCCHUD — CORE CONQUEST の HUD の置き場（C-2 は確認部屋のキー案内と自機の計器だけ）。
//
//   🔴 AXGearHUD（PRISMFALL の HUD）を継がない。CC の HUD の本体（Ric の参照画 = concept/ref/CORE_CONQUEST/hud_core_conquest_ref.png）は C-6。
//   文字は補助。所属・位置は光で読ませる（docs/13 §25y）。寸法は画面の高さに対する比（docs/64 §2: 固定 px を置かない）。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/HUD.h"
#include "XGearCCHudWidget.h"   // 段 6 b: 描く一覧（板・字・線）
#include "XGearCCHUD.generated.h"

UCLASS()
class XGEAR5_API AXGearCCHUD : public AHUD
{
	GENERATED_BODY()

public:
	virtual void DrawHUD() override;
	static void RequestAreaLog(const FString& Tag);   // 🔴 β P2（§5v-2）: 次のフレームの UI の面積を名前つきで記録（撮る口が枚の名前で呼ぶ = GameMode から）
	static const TCHAR* LookRoleMark(int32 R);        // 🔴 Ric 2026-11-24: 役の印の部品（= その役の右クリックの絵 U46〜U50・紋章は撤廃）
	static FName HudMarkPart(int32 Team, int32 LocalTeam, int32 Role);   // 🔴 Ric 2026-12-10: 部品の印（ひし形の枠 + 役の印）の名前 HM_<色>_<役>。色 = xgear.CCHudTeamArt の決まり・無い / xgear.CCHudMatchParts 0 = NAME_None（呼ぶ側は前の印を描く）
private:
	void DrawFlowOverlay(class AXGearCCPawn* Me);   // 🔴 段 6: CORE CONQUEST の導線の画面（XGearCCFlow の段を読む）
	// 🔴 段 6（docs/89 §7.2）: 中央上の知らせの行（2.5 秒ずつ順に）。配られた試合の状態の変わり目を手元で拾う
	TArray<TPair<FString, float>> EventQ;
	int8 SeenCoreOwner = -2, SeenSub[2] = { -2, -2 };
	uint8 SeenPhase = 255;
	bool bSeenBridgeWarn = false, bSeenBridge = false, bSeen100[2] = { false, false };
	// 🔴 段 6（docs/89 §9）: 仮の音 = 配られた値の変わり目を手元で拾って鳴らす（親でも離れたクライアントでも同じ）
	void TickSounds(class AXGearCCPawn* Me);
	void DrawMatchExtras(class AXGearCCPawn* Me);   // 🔴 段 6 ③: 撃破の列・地図・被弾の向き・制圧の輪（定位置だけ）
	uint8 HitSerialSeen = 0;
	bool bHitSerialInit = false;
	float HitDirT = -9.f;
	FVector HitDirFrom = FVector::ZeroVector;
	int32 ExtrasLogged = 0;
	float HitLogT = -9.f, TabLogT = -9.f;
	float HitBear0 = 0.f;      // 監査 段 6 c C-1: 弧の最初の向き（世界の方位）
	FVector HitMe0 = FVector::ZeroVector;
	bool bHitRotLogged = true;
	// 🔴 段 6 b: 試合の HUD の見え（xgear.CCHudLook 1・本体 = XGearCCHUDLook.cpp）
	void DrawLookTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawLookEvent(const FString& S, float Alpha);
	void DrawLookSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	int32 DrawLookMap(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawLookHitArc(float RelRad, float Age);
	static const TCHAR* LookRoleGlyph(int32 R);
	// 🔴 段 6 b（docs/92 §8）: UMG の版（xgear.CCHudLook 2）= 描く一覧を埋めてウィジェットへ渡す
	void LookFrameBegin(bool bList);
	void LookFrameEnd();
	void LookTextAt(float X, float Y, const FString& S, const FLinearColor& Col, float Scale, int32 Align);
	bool LookHitNum(class AXGearCCPawn* Me, float X, float Y, float H, bool bPlate);   // P1 VFX 手触り: 当てた数字の新しい出方（弾けて定位置へ → 読む間 → 縮みながら上へ消える）。前の出方なら false
	float LookTextW(const FString& S, float Scale);
	float LookTextH(float Scale);
	void LookNameAt(float X, float Y, const FString& S, const FLinearColor& Col);   // p228: 名札の字（細い書体・名札だけの大きさ・中央ぞろえ）
	float LookNamePx() const;                                                       // p228: 名札の字の大きさ（この画面の画素・0 = 前の書体と大きさ）
	void LookTileAt(float X, float Y, float W, float H, const FLinearColor& Col, bool bPlate);
	bool LookIsList() const;
	// 🔴 β P2（docs/94・xgear.CCHudLook 3）: Ric の UI の部品で組んだ見え（本体 = XGearCCHUDLook.cpp の DrawParts*）。置く場所は docs/89 §7.1 のまま
	bool LookIsParts() const;
	void DrawPartsTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawPartsSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void LookKillMarkAt(float X, float Y, float R, float Alpha);   // 世界に付く撃破の印（部品 U65）
	// 🔴 Ric 2026-11-24（古い枠の撤廃・枠が要る画面は当面ガラスの板）: 導線の画面（ロール選択・リザルト）を描く一覧へ
	void LookOverlayBegin();   // このフレームの試合の HUD の分を捨てて、上に重なる画面だけを一覧に入れる
	void LookGlassAt(float X, float Y, float W, float H, float Rad, const FLinearColor& Edge, float A = -1.f, bool bBlur = true,
	                 const FLinearColor& Base = FLinearColor(0.010f, 0.016f, 0.045f, 1.f));   // ガラスの板（見え 4 の板）
	void LookLineAt(float X0, float Y0, float X1, float Y1, const FLinearColor& Col, float Th);   // 線を一覧へ（一覧が無い = キャンバス）
	bool bLookOverlayList = false;   // このフレーム、導線の画面が一覧を使った（LookFrameEnd が空にせず渡す）
	void DrawPartsSheet();           // 🔴 確かめ（xgear.CCHudPartSheet 1）: 右クリックの絵を枠に入れた並べ（docs/94 §2.10 の見本 RMB_in_U51C_A4 と同じ並べ）+ スキル 15 枠
	void DrawFrontMenu(int32 Stage, class AXGearCCPawn* Me);   // 🔴 Ric 2026-11-24（指示 9）: CC の入口の画面（タイトル・試合の用意・設定）= ガラスの板の一覧で描く
	// 🔴 β P2（Ric 2026-11-24・docs/78 §5u・xgear.CCHudLook 4）: ガラスの見え（本体 = XGearCCHUDLook.cpp の DrawGlass*）
	bool LookIsGlass() const;
	void DrawGlassTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawGlassAllies(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	int32 DrawGlassFeed(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawGlassEvent(int32 Kind, int32 A, int32 B, float Alpha, int32 Mine);
	void LookTagAt(float Xc, float Yb, int32 RoleI, const FString& Name, const FLinearColor& Col, int32 MarkTeam = -1);   // MarkTeam ≥ 0（味方の札）= 役の印をひし形の部品の印で（docs/100 §7）   // 機体の上の札 = 紋章（役）+ 名前（細い書体・空 = 紋章だけ）。Yb = 札の下の端
	bool LookIconAt(float Cx, float Cy, float S, const TCHAR* Id, const FLinearColor& Col, float TintK, float Alpha, bool bOver);   // 部品の印（無い = false）
	void LookKillPopAt(float Cx, float Cy, const FString& Victim, int32 VictimTeam, int32 Mine);   // 撃破（中央下）= 砕けた結晶 + 倒した相手の紋章
	TArray<FIntVector> EventK;          // §5u-3: 知らせの種類（EventQ と同じ並び）X = 種類・Y / Z = 値
	// 🔴 β P2（Ric 2026-11-24・docs/78 §5v + お手本の配置・xgear.CCHudLook 5）
	bool LookIsGlass5() const;
	void LookBigNum(bool bOn);                                          // 🔴 Ric 2026-11-25（docs/78 §5z）: 次の字を大きな数字の書体（Kanit）で
	void LookInPlateBegin(float X, float Y, float W, float H);          // 🔴 監査: 板の中を開く（W ≤ 0 = 箱なし）
	void LookInPlateEnd();
	bool LookEndPlateAt(int32 Win, float Cx, float Cy, float Wd, float& OutBottom);   // 🔴 見え 6（Ric 2026-11-25）: 決着の帯のガラスの板（U72 勝ち / U73 負け）
	void DrawRefTop(class AXGearCCPawn* Me, const class AXGearCCGameState* G);    // 上 = 得点の帯 + 拠点の印 + コアの制圧の棒（お手本の上中央）
	void DrawGlassSelf(class AXGearCCPawn* Me, const class AXGearCCGameState* G);  // 左下 = 枠を外したガラスの板（お手本の自機の板）
	// 🔴 tune6 段 4（Ric 2026-12-11・docs/94 §2.14）: HUD の全刷新（HUD3 の部品）= 上の中央・味方の列・キルログ・自分のパネル・復帰待ちの輪
	void DrawH3Top(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawH3Allies(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	int32 DrawH3Feed(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawH3Self(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawH3Respawn(class AXGearCCPawn* Me, const class AXGearCCGameState* G, float RemR);
	// 🔴 HUD4（Ric 2026-12-14・docs/94 §2.15〜2.16）: HUD3 の配置のまま見えを HUD4 の部品へ（本体 = XGearCCHUDLook.cpp の DrawH4*・口 xgear.CCHud4）
	void DrawH4Top(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawH4Allies(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	// 🔴 VFX の外しの回 B（Rb 2026-12-28・台帳 C-481）: 秒読みの間は、味方の HP（器の AllyHP）も壁の個数（NetSkill.Charges）もまだ届いていない = 届くまで、手元の HUD が満タンと始めの個数で描く。
	//    配る欄・規則には触らない（読むのは試合の段と届いた値だけ・書くのはこの手元の控えだけ）。口 = xgear.CCHudPreFull（1 = 既定 / 0 = 前の見え = 空と ×0）
	bool PreHold(const class AXGearCCGameState* G);                                       // いま「届くまで」の間か（秒読みの間、または秒読みを見ていた画面の出撃から 1.0 秒まで）
	int32 HudCharges(const class AXGearCCPawn* Me, const class AXGearCCGameState* G);     // 壁の個数（ディフェンダーだけ・届いたら届いた値）
	float HudPreSeenT = -99.f;    // 秒読みを見ていた最後の時刻（手元の世界の時計）。一度も見ていない = 途中で入った人 = 仮の値を出さない
	float HudPreChT = -99.f;      // 壁の個数（1 以上）が届いているのを最後に見た時刻
	int32 HudPreN[6] = { 0, 0, 0, 0, 0, 0 };   // 計器: 描いた回り = 味方 仮〔秒読み・出撃の後〕・味方 空のまま / 個数 仮〔秒読み・出撃の後〕・個数 0 のまま
	uint8 HudPreLog = 0;          // 証人の行を出したか（1 = 味方 / 2 = 個数）
	int32 DrawH4Feed(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	void DrawH4Panel(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 左下の自分のパネル（ブーストの計器は HUD3 の手のまま = DrawH3Self の後半）
	void DrawH4Store(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 右上のストア（ガワ = 購入の仕組みはまだ無い）
	void DrawH4StoreRdm(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 RI1 段 4・ビルド 3: 口 xgear.CCRi の 16 の道（3 枠を表から・ポーチ・R の画面）= 状態は機体の入力の側
	void H4PostSync();                  // xgear.CCHud4Blur 2 の間だけ、post buffer の写し（SPostBufferUpdate）をウィジェットの下に置く
	TSharedPtr<class SWidget> H4PostW;
	float LookH4LogT = -99.f;
	// 🔴 HUD4 段 B（docs/100 §9.6・§9.7・store_v1）: ストアのガワの状態（手元だけ・購入の仕組みは無い）。入力 = H4StoreInput（DrawH4Store の頭で毎フレーム）
	void H4StoreInput(class AXGearCCPawn* Me);
	bool bStOpen = false;                // R のストアの画面
	int32 StSel = -1, StHov = -1;        // 選んだ品 0〜2（−1 = 無し）/ 指す所（0〜2 = 品・10〜12 = 予約の口）
	float StSelT = -99.f;                // 選んだ時刻（画面の外では 10 秒で外れる）
	bool bStKey[8] = { false, false, false, false, false, false, false, false };   // 1 2 3 R G Esc 左 右 の前のフレーム
	float StKeyT[8] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };               // 押した時刻
	FVector4f StItemR[3], StSlotR[3];     // 品の枠・予約の口の線の箱（画面の画素 = マウスの当たり）
	int32 StHoldKind = 0, StHoldAt = -1; // 長押し 1 = 数字・2 = 左・3 = 右・4 = G / 先
	float StHoldT = 0.f;
	bool bStHoldDone = false;
	float StFlashT = -99.f;              // 光った時刻（買った見えの仮）
	int32 StFlashAt = -1;
	TArray<int32> StRsv;                 // 予約の並び（品 0〜2・先頭 = #1）
	float StFlyT0 = -99.f;               // 予約の動き（弧で左下の口へ）
	int32 StFlyItem = -1, StFlySlot = -1;
	bool bStFund = false;                // 基金の帯（G 長押し・20 秒）
	float StFundT0 = -99.f;
	int32 StFundN = 0;
	int32 StLogN[6] = { 0, 0, 0, 0, 0, 0 };   // 記録: 開閉・選んだ・光った・予約・外した・基金
	int32 StRsvNowLast = 0;              // 口 xgear.CCStoreRsvNow の前の値
	float StoreLogT = -99.f;
	// 🔴 HUD4 段 C（docs/94 §2.17）: リスポーン待ちの画面（上の層）
	void DrawH4Respawn(class AXGearCCPawn* Me, const class AXGearCCGameState* G);
	// 🔴 HUD4 段 D（docs/94 §2.18）: 作戦会議の画面（FadeK > 0 = 出撃の後の消える動き）・見本の場面 5・上の層へ描く口
	void DrawH4Meeting(class AXGearCCPawn* Me, float FadeK);
	void DrawH4MeetingOverlay(class AXGearCCPawn* Me);
	void MeetMockFill(class AXGearCCPawn* Me, float NowR);
	// 🔴 HUD4b 段 G（Ric 2026-12-15・docs/94 §2.19）: 動く HUD（本体 = XGearCCHUDLook.cpp の末尾・状態はそのファイルの中）
	void H4BandPush(int32 Kind, const FString& A, const FString& B, bool bOwn);   // 出来事の帯を待ちに足す（同じ種類は古い方を入れ替える・待ちは 2 つまで）
	void DrawH4Band(class AXGearCCPawn* Me, const class AXGearCCGameState* G);    // 出来事の帯（上の真ん中・上の層）
	void DrawH4KillNotice(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 HUD4f: 撃破の知らせ（照準の少し下・入れ替え）
	bool H4BandDraw(float Cy, const FString& A, const FString& B, const FLinearColor& Ca, float T, float Hold, float HalfLine);   // 帯 1 本（T = 始めからの秒）。戻り = まだ描いている
	int32 DrawH4MapV2(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 段 H1: ミニマップ v2（戻り = 見えている敵の数）
	void DrawH4FullMap(class AXGearCCPawn* Me, const class AXGearCCGameState* G);  // 🔴 段 H2: 全体の地図（M を押している間）
	void DrawH4Small(class AXGearCCPawn* Me, const class AXGearCCGameState* G);    // 🔴 段 G4: ダメージの合計・シールドを割った知らせの行・妨害の札・危険の縁
	void H4ShieldBreakPush(const FString& Name, int32 InRole, int32 Team);             // 🔴 段 G4: シールドを割った知らせの行を足す（シールドが入った時に規則から呼ぶ口）
	void H4JamPost();                                                                 // 🔴 段 G4: 妨害の乱れ（フレームの終わりに一覧の塊をずらす）
	bool DrawH4Victory(class AXGearCCPawn* Me, const class AXGearCCGameState* G);   // 🔴 段 G3: 勝利の演出（戻り = 描いている = ほかの HUD は描かない）
	void H4VicCamera(class AXGearCCPawn* Me, bool bOn);                               // 🔴 段 G3: 自分の機体を映すカメラ（入れる / 戻す）
	void H4CenterBand(const FString& A, const FString& B, bool bOwn, float Hold);   // 真ん中の帯（出撃 = 段 G2・同じ作り・いちばん上の層）
	float MeetLogT = -99.f, MeetMockT = -99.f;
	float RespT0 = -1.f, RespEndT = -1.f, RespNumT = -99.f, RespLogT = -99.f;   // 倒れの始め・出撃の時刻（実時間）・数が替わった時刻
	int32 RespLastN = -1, RespKTeam = -1, RespKRole = -1;
	FString RespKName;
	float RespStoreK = 0.f, RespStoreLT = -1.f;   // 🔴 段 C 批評役 2 回目: 待ちの間にストアが開いている濃さ（見出し・倒した敵・下段を消す）
	float RespRemKeep = 0.f, RespTotKeep = 0.f;   // 出撃の後の 250 ms に描く控え
	float LookRespawnTot = 0.f, LookH3LogT = -99.f;   // 復帰待ちの始めの残り秒（輪の満ち = 1 − 残り ÷ これ）・HUD3 の記録の時刻
	// 🔴 tune7: スキルの列の Q の枠の左の端と枠どうしのすき間（前のフレームに置いた所 = 自分のパネルの右の端を決める）・自分を倒した相手（キルログの行から 1 度だけ控える = 新しく配る値は無い）
	float LookSkillX0 = -1.f, LookSkillGap = 0.f;
	float LookPanelRightPx = 0.f;   // 記録: 自分のパネルの板の右の線の位置（画素）
	float LookDeadT = -1.f, LookKillerDt = 99.f, LookRingDrawT = -99.f;   // LookRingDrawT = 控えを取った倒れの復帰の時刻（これが変わったら別の倒れ = 控えを消す・tune8・監査 tune7 軽い 7 → tune8 軽い 5）
	int32 LookKillerTeam = -1, LookKillerRole = -1;
	FString LookKillerName;
	void LookWorldMark(bool bBegin);    // §5v-2: 世界に付く印を描く区間の頭と終わり（UI の面積の計器が定位置と分ける）
	int32 LookWorldIdx[8] = { -1, -1, -1, -1, -1, -1, -1, -1 };
	int32 LookTagClampN = 0, LookTagCrossN = 0;   // §5v-3: 札が画面の端を越える所を内へ寄せた回数・寄せずに切れた回数（xgear.CCHudTagClamp 0 = 陰性対照）
	float LookTagLogT = -99.f, LookAreaLogT = -99.f;
	TSet<FString> LookWordsSeen;        // §5u-4 (c): 初めて出た言葉
	float LookWordsLogT = -99.f;
	int32 PartsLogN = 0;
	float PartsLogT = -99.f;
	FXGearCCHudList HudList;
	FXGearCCHudList HudListStore;   // 🔴 HUD4 段 C: 3 段目の層（R のストアの画面）= 上の層（リスポーン待ち）の字より上
	FXGearCCHudList HudListTop;   // 🔴 HUD4 段 B: 上の層（R のストアの画面・リスポーン待ち・作戦会議）= ウィジェットが HUD の字より上に描く
	FXGearCCHudList HudListWorld;   // 🔴 HUD4c 4: 世界に付く印の層（コアの方向・名札・敵の印・撃破の印）= 定位置の HUD の板の下（ウィジェットが先に描く）
	int32 LookBracketN = 0;
	int32 LookAllyNameN = 0, LookAllyHiddenN = 0, LookAllyDecoyN = 0;   // p228: 味方の名札の計器（描いた・壁越しで描かなかった・分身で描かなかった）
	bool bLookKillAnchored = false;     // 段 7: このフレーム、撃破の印を相手の位置に出した
	int32 LookKillAnchoredN = 0, LookKillMarkHiddenN = 0, LookKillMarkOffN = 0, LookKillMarkSeenN = 0, LookKillMarkHiddenShownN = 0;   // 計器: 撃破の印の決め
	float LookKillMarkLastKt = 99.f;
	FVector LookKillMarkPos = FVector::ZeroVector;   // p182: 倒れた瞬間の位置
	bool bLookKillMarkSeenAtDeath = false;           // p182: 倒れた瞬間の見通し
	bool bLookHitAtTarget = false;       // このフレーム、当たりの数を相手の横に出した
	TArray<TArray<FVector2f>> LookRoads;                 // 地図の道（間引いた折れ線・0〜1 の地図の座標・盤面ごとに 1 回）
	const class UXGearCCBoard* LookRoadBoard = nullptr;
	UPROPERTY() TObjectPtr<class UXGearCCHudWidget> HudW;
	bool bLookFrameOpen = false, bLookBannerOn = false, bLookPrevReady[3] = { false, false, false };
	float LookHpGhost = 1.f, LookCdTotal[3] = { 0.f, 0.f, 0.f }, LookCdPrev[3] = { 0.f, 0.f, 0.f }, LookReadyT[3] = { -9.f, -9.f, -9.f }, LookUmgLogT = -99.f;
	uint8 LookSeenPhase = 255;
	int32 LookLosHiN = 0;      // 段 6 b: 2 本目の見通し（船体の中の点）で印が付いた回数（計器）
	int32 LookLosAirOnlyN = 0, LookLosAirMarkN = 0;   // 監査 段 6 b A-1: 空中の点だけが通った回数・そのうち印を付けた回数
	TArray<FString> LookLosBlockers;                  // 低い点を塞いだ物の名前（6 つまで）
	float LookBannerT = -9.f, LookStatusLogT = -9.f, LookDeadLogT = -9.f;
	FString LookBanner;
	FLinearColor LookBannerC = FLinearColor::White;
	void DrawTabBoard(class AXGearCCPawn* Me);   // 🔴 docs/78 §5k-3: Tab の得点表（敵の行 = 撃破・アシスト・被撃破）
	UPROPERTY() TObjectPtr<class UXGearCCSfxSynth> Sfx;
	TWeakObjectPtr<AXGearCCPawn> SndKillPawn;   // 締める回: 見ている機体が替わったコマでは撃破の音を鳴らさない（数をそろえ直すだけ）
	uint32 SndKillSeq = 0; float SndKillSeqT = -9.f, SndKillPendT = -1.f, SndKillFallT = -9.f; int32 SndKillCredit = 0;   // 締める回（C-360）: 撃破の音 = 撃破の知らせの瞬間（数の欄が先に届いた回は 0.10 秒まで待つ）
	// 🔴 tune4（docs/78 §5z-24）: チームの連続の撃破の知らせ（味方だけに配る器の通し番号）。OwnPendT = 自分の撃破の知らせが届いてチームの知らせを待っている時刻・SelfT = 自分の撃破のチームの知らせが先に届いた時刻
	TWeakObjectPtr<class AXGearCCTeamState> SndKcTs; uint8 SndKcSeq = 0; float SndKcOwnPendT = -1.f, SndKcSelfT = -9.f, SndKcTickT = -9.f; bool bSndKcNoted = false;   // OwnPendT・SelfT・bNoted = 計器だけ（差の ms）。TickT = 前に回った時刻（長く止まった後の古い知らせを鳴らさない）
	uint32 SndHitSeq = 0; float SndHitSeqT = -9.f, SndHitPendT = -1.f;   // P1 VFX（C-360）: 当てた音 = 当たりの知らせの瞬間（数の欄が先に届いた回は 0.10 秒まで待つ）
	float SndPrevHP = -1.f, SndPrevDamage = -1.f, SndHurtT = -9.f, SndHitT = -9.f, SndPrevReadyQ = -1.f, SndPrevReadyE = -1.f;
	float SndBoostPlayT = -99.f;   // ブーストの音を最後に鳴らした時刻（xgear.CCSfxBoostGap）
	float SndPrevBoost = -1.f, SndBoostT = -9.f, SndRayAt = -1.f, SndPrevCoreProg = 0.f, SndTestNext = -1.f, SndPrevDash = 0.f, SndEndLogAt = -1.f;
	int32 SndPrevUse[3] = { -1, -1, -1 };
	int32 SndPrevKills = -1, SndPrevUlt = -1, SndPrevSegs = -1, SndPrevWalls = -1, SndPrevDecoys = -1, SndPrevCount = -1, SndTestIdx = 0;
	uint16 SndPrevStatus = 0; uint8 SndPrevPhase = 255;   // 🔴 RI1 段 2: 旗は uint16
	int8 SndPrevCore = -2, SndPrevSub[2] = { -2, -2 };
	bool bSndPrevDead = false, bSndWarn = false, bSndBridge = false, bSndEnded = false, bSndCueGo = false;   // CueGo = 🔴 docs/78 §5z-25: 0 の合図を鳴らした（時計で・相が替わった時の、先の方）
	// 🔴 β 音の作り直し（2026-11-28）: 新しく拾う出来事の前の値
	uint8 SndPrevAlt = 0, SndPrevSeen = 0, SndPrevUseAlt = 0;
	bool bSndPrevScope = false, bSndPrevFly = false, bSndPrevGrace = false, bSndPrevUltFull = false, bSndInit2 = false;
	bool bSndPrevKey[3] = { false, false, false };
	float SndDenyAt[3] = { -1.f, -1.f, -1.f };
	int32 SndDenyUse[3] = { 0, 0, 0 };
	// 🔴 tune2（docs/78 §5z-19）: 置けない所で Q（サポートの加速パネル）を押した時の合図。手元だけ・1 回の押しに 1 回
	float DenyFxAt[3] = { -10.f, -10.f, -10.f };   // スキルの枠の揺れの始まり（世界の時計）
	int32 PanChkStage = 0;                          // 0 = 無し / 1 = 手元の運動が受けたかを待つ / 2 = サーバーが置いたかを待つ
	float PanChkAt = -1.f, PanChkAt2 = -1.f;
	int32 PanChkStarts = 0, PanChkUse = 0, HudPrevPanStarts = 0;
	int32 JamFPress = 0;   // 🔴 RI1 段 5b A-4: 証人 = ノイズの中で衛星攻撃（F）を押した回数
	int32 PanQPress = 0, PanDenyLocal = 0, PanDenySrv = 0, PanOk = 0, PanCueLogged = 0, PanDropped = 0;   // 証人（PanDropped = 期限で捨てた確かめ）
	float PanWaitS = 0.45f;   // サーバーが置いたかを待つ秒（往復の遅れで伸ばす）
	int32 SndPrevHover = 0;
	float SndMirageT = -9.f;
};
