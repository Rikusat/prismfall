// XGearShell — v54 §1: フロントエンドの状態機械（正典 = docs/53 §1）
//
//   Boot → TITLE → MODE_SELECT → LOBBY(疑似マッチ) → GEAR_SELECT → MATCH(既存) → RESULT → TITLE
//
// 🔴 設計上の約束（docs/53 §1）:
//   ・遷移は **`Transition()` の 1 箇所だけ**が状態を書き換える（暗黙のフラグで遷移しない）。
//     どの遷移も理由つきで [SHELL] に出るので、後から「なぜここに来たか」が読める。
//   ・**Esc = 一段戻る**。MATCH 中は既存の挙動に触らない（§0a 不可侵）。
//   ・全画面で **フォーカスの取得と返還**（docs/13 §21）。返さない UI は WASD を殺す（不具合54）。
//
// 🔴 §0b 開発フローの保護（最重要）:
//   `xgear.Shell 0` / `ready --nomenu` で **シェルを丸ごと飛ばして直接試合へ入る**。
//   Ric は検証のたびに ready を走らせるので、毎回 4 画面をクリックさせない。
//   既存の無人リグ（smoke / lookdev / econ / bench）も **既定で Shell 0** にしてある
//   （そうしないと v53 までに積み上げた 30 以上の検証が全部止まる）。
//
// 🔴 §0a 不可侵: 試合そのものには触れない。シェルが試合に対してすることは 2 つだけ —
//   ① 試合が始まるまで**セッション時計を進めない**（6:00 をメニューで焼かない）
//   ② シェル表示中は**機体を凍結**（既存 `bSessionFrozen` の再利用 = 新しい概念を作らない）
//   経済・判定・生態・王・巣・profile は 1 行も触っていない。
#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "XGearShell.generated.h"

class UXGearShellScreen;
class UXGearTitleScreen;
class UXGearModeSelectScreen;
class UXGearLobbyScreen;
class UXGearResultScreen;
class UXGearSettingsScreen;

UENUM()
enum class EXGearShellState : uint8
{
	Boot,
	Title,
	ModeSelect,
	Lobby,
	GearSelect,
	Match,
	Result,
	Settings,
	// 🔴 v123 / docs/66: 確認部屋（PRACTICE RANGE）。
	//   **試合には入らない**。Match ではないので `IsMatchLive()` は false のままで、
	//   `IsSessionHeld()` が真 = **セッション時計は t=0 で止まる**。
	//   → 幕 1 の暗さが既定になり、**試合と同じレベル・同じライトのまま**になる
	//     （docs/66 §1「本番と同じ見え」を、作り直さずに**構造で**満たす）。
	Practice,
	// ══════ 🔴 v181 / docs/68 §0b: モデル確認コンソール（INSPECT）══════
	//   Ric「機体の確認を PRACTICE 部屋で行うのは限界がありました」
	//   **試合にも確認部屋にも入らない**。Practice と同じく `IsSessionHeld()` 真 =
	//   セッション時計は t=0 で止まる → 幕 1 の暗さが既定（試合と同じライトのまま）。
	//   🔴 照明を複製しない（docs/68 §3.3）。幕の切替は既存の `xgear.PracticeT` を使う。
	Inspect,
	// ══════ 🔴 v196 §2: PRACTICE のステージ選択（門）══════
	//   Ric 裁定: タイトル → PRACTICE → **ステージ選択画面**（過去資産の一覧 = data/stages.txt）→ 入室。
	//   部屋の中でステージを変えない。部屋のボタン列は出さない（全画面・自前の入力フォーカス）。
	//   v165 の「部屋の窓」は描くだけで入力段が無く（v196 census = StageSel を書く所 0）、
	//   さらに列と 22% 重なって左側のクリックは列が受けていた（マッシュが発動）。
	//   enum の末尾に足す（xgear.ShellGoto の番号を動かさない / 10 = STAGE_SELECT）。
	StageSelect,
};

// モードの registry（docs/53 §3b:「将来の追加が 1 行で済む registry 方式」）
struct FXGearModeDef
{
	const TCHAR* Id;
	const TCHAR* Name;
	const TCHAR* Blurb;      // 一行説明
	const TCHAR* Players;    // プレイ人数
	const TCHAR* Duration;   // 想定時間
	bool bAvailable;         // false = COMING SOON（製品感のための枠）
};

// ══════ 🔴 v165 §2 → v196 §2: 過去ステージの登録簿（data/stages.txt が唯一の真実）══════
//   v196 で HUD（部屋の窓）からシェル（選択画面）へ移した。**二重に持たない**。
//   件数をコードにべた書きしない（docs/65 §1.2）。合成 N = `xgear.StageListN`。
struct FXGearStageRow
{
	FString Key, Kind, Name, Path, Note;
	// 🔴 v197 §1（v196 [F] の裁定）: 入室時の xgear.PracticeT（6 列目 light。-1 = 無し = 0 = 幕1 の暗さ）
	float LightT = -1.f;
	// 🔴 C-2: 7 列目 = そのステージの GameMode（クラスのパス）。空 = 従来どおり XGearF1GameMode。
	//   CORE CONQUEST の盤面は自分の GameMode（XGearCCGameMode）で開く = PRISMFALL の規則を実体化しない。
	FString Game;
};
const TArray<FXGearStageRow>& XGearStages();       // 登録簿の全行（stage + tool）
TArray<FXGearStageRow> XGearStagesShown();         // 一覧に出す行（stage のみ / 合成 N で水増し）
// 🔴 v196: この世界は「ステージ選択」で意図して開いた非正典マップか（[FEAT] レベル名検査が読む）
bool XGearPracStageOpened();
// 🔴 C-2: 「ステージ選択から来た」ことにする口。TITLE を持たない GameMode（CORE CONQUEST）が、
//   自分のマップへ直に起動されたときに呼ぶ → シェルの初回 Tick が TITLE を経ずに確認部屋へ入る
//   （TITLE は王の蓋を建てる = PRISMFALL のクラス。CC のマップで建てさせない）。
void XGearShellSetPendingStage(const FString& Key, bool bOpenedNonCanon);
FString XGearShellPendingStage();
// 🔴 段 6（CORE CONQUEST の導線）: モードの CORE CONQUEST・リザルトの「もう一度」で盤面へ向かっている（着いた世界の GameMode が読む・シェルの到着で消える）
bool XGearShellCCMatchPending();
// 🔴 Ric 2026-11-24（指示 9）: CC のタイトルで着いた（CC の GameMode が置く）= シェルの初回 Tick は TITLE（PRISMFALL の画面・王の蓋）を出さずに MATCH へ
//   （タイトル・試合の用意・ロール選択は CC の画面 = HUD が描く）
void XGearShellSetCCFront();
// 🔴 監査 2 巡目 B（2026-11-24）: このプロセスで CC のタイトルを出したか = CC の入口の振る舞い（部屋の Esc・リザルトの「タイトルへ」）の条件
bool XGearShellCCFrontSession();

UCLASS()
class XGEAR5_API AXGearShell : public AActor
{
	GENERATED_BODY()

public:
	AXGearShell();
	virtual void Tick(float Dt) override;
	virtual void EndPlay(const EEndPlayReason::Type R) override;

	// ---- 試合側が見る唯一の窓（これ以外でシェルの内部状態を参照しない）----
	// MATCH に入っているか。false の間は HUD を出さず、セッション時計も進めない。
	bool IsMatchLive() const { return State == EXGearShellState::Match; }
	// 🔴 v123: 確認部屋が生きているか（HUD / GameMode が見る）
	bool IsPracticeLive() const { return State == EXGearShellState::Practice; }
	// 🔴 v181 / docs/68 §0b: INSPECT（モデル確認コンソール）が開いているか。
	//   HUD はこの 1 本を見て描く（状態を 2 箇所に持たない / §5.28）。
	bool IsInspectLive() const { return State == EXGearShellState::Inspect; }
	bool IsGearSelectState() const { return State == EXGearShellState::GearSelect; }
	// 🔴 v56 §5（不具合61）: **「機体選択の窓が開いているか」の唯一の判定**。
	//   これまで HUD・描画・入力の 3 箇所が独立に `GetTimeSeconds() < 8` を持っていた。
	//   シェル導入前は「起動 = 試合開始」だったので偶然正しかったが、
	//   シェルが試合開始を 20〜30 秒先へずらした結果、**3 つとも同時に false** になり
	//   「画面も出ない・キーも効かない」= 導線が切れた。
	//   時刻ではなく**状態**で判定する（同じ前提を 3 箇所に書かない）。
	static bool GearSelectOpen(const UWorld* W);
	// 🔴 v56 §1c: タイトル背景 = **王の蓋を真下から見上げた構図**。
	//   v55 で 3 案を作ったのに Ric のタイトルが変わらなかった真因はここ:
	//   蓋は**王のスケジュール（試合 t=60）**が生む一方、シェルは MATCH まで
	//   セッション時計を止めている（v54 §0a）。つまりタイトルでは**時計が動かない =
	//   蓋が永久に生まれない**。`xgear.LidPreset` は存在しない蓋の見えを変えていた。
	//   → タイトル専用に蓋を建て、離れるときに畳む（試合側の蓋には触らない）。
	void EnsureTitleLid();
	void DropTitleLid();
	TWeakObjectPtr<class AXGearKingLid> TitleLid;
	// v58 §4a: タイトルのガーディアン横切り（周期 25〜40s・CFG）
	TWeakObjectPtr<class AActor> TitleCrosser;
	float TitleCrossT = 12.f;      // 初回は早めに 1 度見せる
	FVector TitleCrossDir = FVector::ZeroVector;
	FRandomStream TitleRand = FRandomStream(11);
	void TickTitleCross(float Dt);
	// ══════ 🔴 v180 §2: タイトルの「神の祭壇」— アングル候補を撮る ══════
	//   docs/71 = 王はその地に棲みつく**神**。祭壇はその依り代として置く。
	//   🔴 本版は**候補を出すところまで**。採用の 1 枚は Ric が選ぶ。
	void TickTitleAngles(float Dt);
	void EnsureTitleAltar();   // 🔴 v182 §3a: 案 C の祭壇（タイトル専用）
	TWeakObjectPtr<class AActor> TitleAltar;
	double TitleAngT0 = -1.0;
	int32  TitleAngStep = -1;
	FVector TitleCamSave = FVector::ZeroVector;
	bool bTitleCamSaved = false;
	// シェルが有効か（xgear.Shell 0 なら false = 従来どおり最初から試合）
	static bool ShellEnabled();

	// ---- 画面からのコールバック（各画面は「何が起きたか」だけを伝える）----
	void RequestStart();            // TITLE: START
	void RequestSettings();
	void RequestPractice();   // v123 / docs/66 §2 → v196: ステージ選択画面へ
	// 🔴 v196 §2: ステージ選択画面のボタン = **唯一の入室経路**（人のクリックもリグもここ）
	void RequestStage(int32 Idx);
	bool IsCanonMap() const;        // いまのマップが正典（XGear_F2）か
	void RequestInspect();    // 🔴 v181 / docs/68 §0b.1（タイトルから直接飛ぶ）
	bool bPracEntryDone = false;
	bool bInspectEntryDone = false;   // 🔴 v181: INSPECT 実クリックリグ         // TITLE: SETTINGS
	float PracCamLogT = -1.f;         // 🔴 v197 §1 census: 入室後 1s / 3s に [PRAC-CAM]（-1 = 停止）
	int32 PracCamLogN = 0;
	void RequestQuit();             // TITLE: QUIT
	void RequestMode(int32 Idx);    // MODE_SELECT: カード選択
	void RequestBack();             // Esc / 戻る
	void RequestRematch();          // RESULT: もう一度
	void RequestToTitle();          // RESULT: タイトルへ
	void RequestCCMatch(const TCHAR* Why);      // 🔴 段 6: CORE CONQUEST の試合へ（盤面 B を読む → 到着で MATCH・ロール選択は CC の画面）
	void RequestToCanonTitle(const TCHAR* Why); // 🔴 段 6: 正典のマップ（XGear_F2）を読んで TITLE へ（CC の盤面から戻る）
	// 🔴 試合が一度終わったら、次の試合は**レベル再読込**でしか作れない（§4 の実測）。
	//   bToLobby = true で再読込後に LOBBY から、false で TITLE から。
	void ReloadForNextMatch(bool bToLobby, const TCHAR* Why);
	// 🔴 v196: 任意のマップへ再読込（ステージ選択 / 正典へ戻す）。ReloadForNextMatch もここを通る。
	void ReloadToMap(const FString& MapPath, const FString& Options, bool bToLobby, const TCHAR* Why);
	// 🔴 v196: 入室 = **この 1 箇所**だけが [PRAC-STAGE] 入室 を出す（観測量 = 入室したステージ名）
	void EnterPracticeStage(const FXGearStageRow& Row, const TCHAR* Why);
	void NotifyMatchEnded();        // 試合側から: 6:00 終了 → RESULT へ

	static const TArray<FXGearModeDef>& Modes();
	int32 SelectedMode() const { return ModeIdx; }

	// 🔴 検証リグ（docs/53 §4）: 全画面を実クリック経路で叩き、試合で WASD が生きるかを機械証明する。
	//   xgear.ShellFocusTest <秒> で武装（v48.1 の RespawnWasdTest と同じ思想 = 合成でなく実経路）。
	void RigClickAllScreens();
	// 🔴 v196 §2 census (c): いま出ている UMG 画面のボタン数（-1 = 画面なし）。部屋では -1 のはず。
	int32 ScreenButtonCount() const;

private:
	// ---- 状態機械（Enter/Tick/Exit を状態ごとに分ける = 明示的な状態クラス相当）----
	void Transition(EXGearShellState To, const TCHAR* Why);
	void EnterState(EXGearShellState S);
	void ExitState(EXGearShellState S);
	void TickState(EXGearShellState S, float Dt);
	static const TCHAR* StateName(EXGearShellState S);

	// ---- 画面の生成/破棄（C++ 構築 UMG・.uasset なし = v42.1 の方式）----
	template <typename T> T* ShowScreen(TSubclassOf<UXGearShellScreen> Cls, int32 Z);
	void HideScreen();

	// ---- 試合側への最小の作用（§0a を守るための 2 つだけ）----
	void SetPawnsFrozen(bool bFrozen);
	void BeginMatch();

	// 🔴 docs/13 §21: 画面を閉じた／操作した直後にフォーカスをビューポートへ返す。
	void ReturnFocusToViewport(const TCHAR* Why);

	UPROPERTY() TObjectPtr<UXGearShellScreen> Screen = nullptr;

	EXGearShellState State = EXGearShellState::Boot;
	int32 ModeIdx = 0;
	float StateT = 0.f;
	float CountdownT = -1.f;      // LOBBY: MATCH FOUND → 3 秒
	bool bArmed = false;          // 初回 Tick で武装（-ExecCmds は BeginPlay より後 = 既知の罠）
	bool bEscLatch = false;
	int32 RigPhase = -1;
	int32 CCTestStep = 0;             // 🔴 段 6: xgear.ShellCCTest（CORE CONQUEST の導線の台本）
	int32 SetTestStep = 0;            // 🔴 段 6: xgear.ShellSettingsTest（設定の保存の台本）
	float SetTestT = 0.f;
	float CCTestT = 0.f;
	float RigT = 0.f;
	float RigWasdT = -1.f;   // MATCH 到達後の W 合成計時（>=0 = 計測中）
	bool bRigDone = false;
	bool bWasdArmed = false;   // v56: 静止を確認してから測る（慣性の混入を断つ）
	// §4「どの画面からでも試合に入れる」の最後の 1 本 = RESULT の「もう一度」。
	//   遷移ログだけでは**死んだ試合**に入っても ✅ に見えるので、再入場後に
	//   セッション時計が実際に進むかを測る（silent pass を作らない）。
	// §5 probe（不具合61）: 機体選択が**効いたか**を測る
	int32 GearProbePhase = -1;
	float GearProbeT = 0.f;
	int32 GearProbeBefore = -1;
	int32 GearProbeWant = -1;
	int32 RematchPhase = -1;
	float RematchT = 0.f;
	float RematchT0 = -1.f;
	int32 MatchEntries = 0;   // リグは一度きり（再武装させない）
};
