#include "XGearShell.h"
#include "XGearCCProbe.h"   // PKG1（計器）
#include "UnrealClient.h"   // 🔴 段 6: 台本の枚（FScreenshotRequest）
#include "XGearGTProbe.h"

#include "Blueprint/UserWidget.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"     // v196: 登録簿（stages.txt）
#include "Misc/PackageName.h"    // v196: マップの実在（無いものは無いと表示する）
#include "Misc/Paths.h"
#include "XGearPawn.h"
#include "XGearCCFlow.h"         // 2026-11-24: CC の入口（xgear.CCFront）= 確認部屋の Esc の行き先
#include "XGearPlatform.h"
#include "XGearShellWidgets.h"
#include "XGearCCCfg.h"   // 🔴 HUD4 段 B: ストアの画面が開いているか
#include "GameFramework/PlayerInput.h"   // v56 §5: FInputKeyParams（実入力の入口）

#include "XGearTuning.h"

using namespace XGearTuning;
#include "XGearKingLid.h"
#include "XGearVSGameMode.h"   // §4 リマッチ probe: セッション時計が進むかを測る

// ---------------------------------------------------------------- cvar（§0b の逃げ道）
// 🔴 既定 1 = 製品パス（タイトルから）。0 = シェルを飛ばして直接試合（Ric の日常と無人リグ）。
static int32 GXGearShell = 1;
static FAutoConsoleVariableRef CVarXGearShell(
	TEXT("xgear.Shell"), GXGearShell,
	TEXT("v54 §0b: 1=製品パス（TITLE から開始・既定）/ 0=シェルを飛ばして直接試合"
	     "（ready --nomenu / 無人リグは既定でこちら）"), ECVF_Cheat);

// 🔴 レベル再読込を跨ぐ唯一の状態。アクタは travel で作り直されるので、
//    「もう一度で戻ってきた」ことはプロセス寿命の static でしか運べない。
static bool GXGearShellRematchPending = false;
// probe（§4）も travel を跨ぐ。アクタが作り直されるので member では続きが測れない。
static bool GXGearRematchProbeResume = false;
// 🔴 ラッチ。無いと再読込のたびに MatchEntries が 1 に戻って probe が再武装し、
//    「もう一度」を永久に押し続ける（実測で踏んだ）。証明は 1 回で足りる。
static bool GXGearRematchProbeDone = false;

// ══════ 🔴 v196 §2: ステージ選択（門）が再読込を跨いで運ぶもの ══════
//   選んだステージの key。到着した世界の初回 Tick で読み、部屋へ入る（[PRAC-STAGE] 入室）。
static FString GXGearPracStagePendingKey;
// 🔴 段 6（CORE CONQUEST の導線）: 盤面 B へ「試合として」向かっている（GameMode が読む・シェルの到着で消す）。台本 = xgear.ShellCCTest
static bool GXGearCCMatchPending = false;
static bool GXGearShellCCTestDone = false;
static bool GXGearShellSettingsTestDone = false;
static float GXGearShellSettingsTest = 0.f;
static FAutoConsoleVariableRef CVarXGearShellSettingsTest(
	TEXT("xgear.ShellSettingsTest"), GXGearShellSettingsTest,
	TEXT("段 6: <秒> に TITLE の SETTINGS → 照準の感度 + ×2・自由の感度 −・方式・戻り方・効果 +・知らせ + → 戻る（= 保存）を実クリック（1 回だけ）。設定の保存の台本"), ECVF_Cheat);
static float GXGearShellCCTest = 0.f;
static FAutoConsoleVariableRef CVarXGearShellCCTest(
	TEXT("xgear.ShellCCTest"), GXGearShellCCTest,
	TEXT("段 6: <秒> に TITLE の START → MODE_SELECT の CORE CONQUEST を実クリック（1 回だけ = 戻ってきたタイトルでは押さない）。CORE CONQUEST の導線の台本"), ECVF_Cheat);
//   「この世界はステージ選択で意図して開いた非正典マップ」。正典へ戻す再読込で false に戻す。
//   [FEAT] レベル名検査（不具合57 = 無断切替の禁止）が 🔴 ではなく ⚪ を出すために読む。
static bool GXGearPracStageOpened = false;
bool XGearPracStageOpened() { return GXGearPracStageOpened; }
// 🔴 C-2: 保留の鍵を外から置く口（CORE CONQUEST の GameMode が直起動のときに使う。シェルの状態は増やさない）
void XGearShellSetPendingStage(const FString& Key, bool bOpenedNonCanon)
{
	GXGearPracStagePendingKey = Key;
	GXGearPracStageOpened = bOpenedNonCanon;
}
FString XGearShellPendingStage() { return GXGearPracStagePendingKey; }
bool XGearShellCCMatchPending() { return GXGearCCMatchPending; }
// 🔴 Ric 2026-11-24（指示 9）: CC のタイトルで着いた（CC の GameMode が置く・シェルの初回 Tick で消す）
static bool GXGearCCFrontPending = false;
// 🔴 監査 2 巡目 B（N-15・2026-11-24）: このプロセスで CC のタイトルを出したか（立てたら下ろさない）。CC の入口の振る舞い（部屋の Esc・リザルトの「タイトルへ」=
//    CC のタイトルへ）はこれが立っている時だけ = PRISMFALL のタイトルから入った道（ステージ選択 → CC の盤面の部屋 → Esc 等）は前と同じ
static bool GXGearCCFrontSession = false;
void XGearShellSetCCFront() { GXGearCCFrontPending = true; GXGearCCFrontSession = true; }
bool XGearShellCCFrontSession() { return GXGearCCFrontSession; }
// 🔴 正典マップ（docs/25 §2.0b / [FEAT] レベル名検査 v50.1 と同じ値）。
static const TCHAR* XGearCanonMapPath = TEXT("/Game/XGear/Maps/XGear_F2");
// 🔴 どのステージでも**同じ部屋の機構**（シェル / 確認部屋 / HUD の列）が立つよう GameMode を URL で指定する。
//   旧マップの WorldSettings は V0 / VS の GameMode を持つ（04/06 のビルドスクリプト）= そのままでは部屋が無い。
static const TCHAR* XGearPracGameModeOpt = TEXT("game=/Script/XGear5.XGearF1GameMode");

static bool XGearIsCurrentMap(const UWorld* W, const FString& Path)
{
	if (!W) { return false; }
	FString M = W->GetMapName();
	M.RemoveFromStart(W->StreamingLevelsPrefix);
	return M == FPackageName::GetShortName(Path);
}

// 🔴 v196 リグ: STAGE_SELECT のボタンを**実クリック**する（合成遷移ではない = docs/40 §0）
static float GXGearStageEntryTest = 0.f;
// 🔴 リグのラッチは**プロセス寿命**（actor の member は再読込で作り直され、Esc で選択画面へ戻ると 2 度目を押した = v196 p1 実測）
static bool GXGearStageEntryDone = false;
static bool GXGearShellEscDone = false;
static FAutoConsoleVariableRef CVarXGearStageEntryTest(
	TEXT("xgear.StageEntryTest"), GXGearStageEntryTest,
	TEXT("v196 §2: STAGE_SELECT のボタン（xgear.StageEntryIdx）を実クリックする（開始時刻[s]・0=無効）"),
	ECVF_Cheat);
static int32 GXGearStageEntryIdx = 0;
static FAutoConsoleVariableRef CVarXGearStageEntryIdx(
	TEXT("xgear.StageEntryIdx"), GXGearStageEntryIdx,
	TEXT("v196 §2: StageEntryTest が押す一覧の添字（既定 0 = 登録簿の先頭）"), ECVF_Cheat);
// 🔴 v196 リグ: Esc 相当（RequestBack）を 1 回だけ呼ぶ（部屋 → 選択画面へ戻れることの機械証明）
static float GXGearShellEscTest = 0.f;
static FAutoConsoleVariableRef CVarXGearShellEscTest(
	TEXT("xgear.ShellEscTest"), GXGearShellEscTest,
	TEXT("v196 §2: この時刻[s]に Esc 相当（RequestBack）を 1 回呼ぶ（0=無効）"), ECVF_Cheat);

// ══════ 🔴 v165 §2 → v196 §2: 過去ステージの登録簿 ══════
//   🔴 件数をコードにべた書きしない。**data/stages.txt の行数が唯一の真実**（docs/65 §1.2）。
static int32 GXGearStageListN = 0;
static FAutoConsoleVariableRef CVarXGearStageListN(
	TEXT("xgear.StageListN"), GXGearStageListN,
	TEXT("v165 §2: 一覧の件数を合成で水増しして増加耐性を検査（0=実データ / 16 / 32）"));

const TArray<FXGearStageRow>& XGearStages()
{
	static TArray<FXGearStageRow> Rows;
	static bool bLoaded = false;
	if (!bLoaded)
	{
		bLoaded = true;
		TArray<FString> Lines;
		const FString Path = FPaths::ProjectContentDir() / TEXT("XGear/Data/stages.txt");
		if (FFileHelper::LoadFileToStringArray(Lines, *Path))
		{
			for (const FString& L : Lines)
			{
				if (L.IsEmpty() || L.StartsWith(TEXT("#"))) { continue; }
				TArray<FString> F;
				L.ParseIntoArray(F, TEXT("|"), false);
				if (F.Num() < 4) { continue; }
				FXGearStageRow Rw;
				Rw.Key = F[0].TrimStartAndEnd(); Rw.Kind = F[1].TrimStartAndEnd();
				Rw.Name = F[2].TrimStartAndEnd(); Rw.Path = F[3].TrimStartAndEnd();
				Rw.Note = (F.Num() > 4) ? F[4].TrimStartAndEnd() : TEXT("");
				// 🔴 v197 §1: 6 列目 = 入室時の明るさ（xgear.PracticeT）。空 = -1 = 無し（= 0 = 幕1 の暗さ）
				if (F.Num() > 5 && !F[5].TrimStartAndEnd().IsEmpty())
				{
					Rw.LightT = FCString::Atof(*F[5].TrimStartAndEnd());
				}
				// 🔴 C-2: 7 列目 = GameMode のクラス（空 = 従来どおり XGearF1GameMode）
				if (F.Num() > 6) { Rw.Game = F[6].TrimStartAndEnd(); }
				Rows.Add(Rw);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[STAGE-LIST] 登録簿を読んだ: **%d 件**（%s）"), Rows.Num(), *Path);
		if (XGearCCProbe::On()) { XGearCCProbe::Fact(TEXT("stages"), Rows.Num() > 0 ? FString::Printf(TEXT("stages.txt ｜ %d 件"), Rows.Num()) : FString(TEXT("🔴 無い（0 件）"))); }
	}
	return Rows;
}

TArray<FXGearStageRow> XGearStagesShown()
{
	TArray<FXGearStageRow> Out;
	for (const FXGearStageRow& Rw : XGearStages())
	{
		if (Rw.Kind == TEXT("stage")) { Out.Add(Rw); }
	}
	// 🔴 合成データ: 件数だけを増やして**器が壊れないか**を見る（中身は複製で足りる）
	if (GXGearStageListN > 0 && Out.Num() > 0)
	{
		const int32 Base = Out.Num();
		while (Out.Num() < GXGearStageListN)
		{
			FXGearStageRow Rw = Out[Out.Num() % Base];
			Rw.Name = FString::Printf(TEXT("%s #%d"), *Rw.Name, Out.Num() + 1);
			Out.Add(Rw);
		}
		Out.SetNum(GXGearStageListN);
	}
	return Out;
}

// 🔴 v56 §5 probe（不具合61）: GEAR_SELECT で**実際に別の機体へ変わるか**を測る。
//   遷移ログ（LOBBY→GEAR_SELECT→MATCH）は導線が切れていても同じ絵を出す。
//   v54 の RESULT（遷移は正常なのに死んだ試合に入る）と同型なので、
//   「画面が出た」でも「キーを送った」でもなく、**ProfileIdx が変わったか**を主張する。
static int32 GXGearGearPickTest = 0;
static FAutoConsoleVariableRef CVarXGearGearPickTest(
	TEXT("xgear.GearPickTest"), GXGearGearPickTest,
	TEXT("1 = GEAR_SELECT で数字キーを実経路で送り、機体が実際に変わったかを測る（v56 §5）"),
	ECVF_Default);

static int32 GXGearShellRematchTest = 0;
static FAutoConsoleVariableRef CVarXGearShellRematchTest(
	TEXT("xgear.ShellRematchTest"), GXGearShellRematchTest,
	TEXT("1 = RESULT の「もう一度」/ 2 = 「タイトルへ」を押し、"
	     "再入場した試合が**生きている**か測る（v54 §4）"),
	ECVF_Default);

static float GXGearShellFocusTest = 0.f;
static FAutoConsoleVariableRef CVarXGearShellFocusTest(
	TEXT("xgear.ShellFocusTest"), GXGearShellFocusTest,
	TEXT("v54 §4: この実秒から**全画面を実クリック経路で叩き**、試合に入って WASD が生きるかを"
	     "機械証明する（[FOCUS] 番犬の発火 0 が条件）"), ECVF_Cheat);

// 🔴 リグの前進間隔。実写を撮るときは 0.9s では速すぎて画面が写らないので伸ばす。
static float GXGearShellTour = 0.9f;
static FAutoConsoleVariableRef CVarXGearShellTour(
	TEXT("xgear.ShellTour"), GXGearShellTour,
	TEXT("v54 §4: シェルリグの前進間隔[秒]（既定 0.9。実写を撮るときは 5 等に伸ばす）"), ECVF_Cheat);

// 🔴 任意の画面へ直接飛ぶ（実写用 + Ric が任意の画面を見に行くため）。
//   -1 = 使わない。0=Boot 1=TITLE 2=MODE 3=LOBBY 4=GEAR 5=MATCH 6=RESULT 7=SETTINGS
// 🔴 v96 / C-1: 機体選択の窓を **cvar 化**（既定は 16.0 のまま = 挙動は不変）。
//   実測で「実行 → MATCH 40.81s」のうち **16.00s（39%）がこの窓**だと名指しできた
//   （3 ラン全てで 16.00/16.01 = 完全に固定）。
//   🔴 docs/53 §3d は「15〜20s」なので、**既定を動かすのは設計の変更 = 凍結域**。
//      ここでは**レバーを用意するだけ**にし、値の裁定は Ric に委ねる（[Q]）。
static float GXGearGearSelectSec = 16.f;
static FAutoConsoleVariableRef CVarXGearGearSelectSec(
	TEXT("xgear.GearSelectSec"), GXGearGearSelectSec,
	TEXT("v96 / C-1: 機体選択の制限時間[秒]（既定 16 = docs/53 §3d の 15〜20s の内側）"), ECVF_Cheat);

static int32 GXGearShellGoto = -1;
static FAutoConsoleVariableRef CVarXGearShellGoto(
	TEXT("xgear.ShellGoto"), GXGearShellGoto,
	TEXT("v54: 指定の画面へ直接遷移（1=TITLE 2=MODE_SELECT 3=LOBBY 4=GEAR_SELECT "
	     "5=MATCH 6=RESULT 7=SETTINGS 8=PRACTICE 9=INSPECT 10=STAGE_SELECT / -1=使わない）。実写と目視確認のため"),
	ECVF_Cheat);

// 🔴 v123 / docs/66 §2: **TITLE の PRACTICE ボタンを実クリックする**リグ。
//   ShellGoto 8 と分けている理由 = ShellGoto は**合成遷移**で、
//   「ボタンが実際に押せて繋がっている」の証明にならない（docs/40 §0 = 実キー経路）。
//   §2 の受け入れは**このリグ**で取る。
// 🔴 v181 / docs/68 §0b: INSPECT の実クリック入口リグ
// ══════ 🔴 v197 §1（v196 [F] の裁定 = Ric）: ステージ選択で入る部屋の明るさ ══════
//   「ステージ選択から VSlice / v0 に入るときだけ既定 PracticeT=300。F-2 / F-1 は既定のまま。CFG で上書き可。」
//   🔴 どのステージが明るいかはコードにべた書きしない: data/stages.txt の 6 列目（light）が真実源（§5.28）。
//   -1 = 登録簿に従う / 0 以上 = 全ステージをこの値で上書き（陰性対照 = 0 で v196 の暗さ）。
static float GXGearPracStageLightT = -1.f;
static FAutoConsoleVariableRef CVarXGearPracStageLightT(
	TEXT("xgear.PracStageLightT"), GXGearPracStageLightT,
	TEXT("v197 §1: ステージ入室時の xgear.PracticeT（-1 = 登録簿 data/stages.txt の light 列 / 0 以上 = 上書き）"));
// 🔴 v197 §1: ステージ選択で開いた世界は F-2 と同じカメラ経路（HandlingV2 の自動判定）を通す。0 = v196 の挙動（陰性対照）
int32 GXGearPracStageSameCam = 1;
static FAutoConsoleVariableRef CVarXGearPracStageSameCam(
	TEXT("xgear.PracStageSameCam"), GXGearPracStageSameCam,
	TEXT("v197 §1: 1 = ステージ選択で開いた旧マップでもチェイスカメラ（HandlingV2）を立てる（既定）/ 0 = v196 の挙動（-65° 固定 = 陰性対照）"));
static float GXGearInspectEntryTest = 0.f;
static FAutoConsoleVariableRef CVarXGearInspectEntryTest(
	TEXT("xgear.InspectEntryTest"), GXGearInspectEntryTest,
	TEXT("v181/docs68 §0b: TITLE の INSPECT を実クリックする（開始時刻[s]・0=無効）"),
	ECVF_Cheat);

static float GXGearPracEntryTest = 0.f;
static FAutoConsoleVariableRef CVarXGearPracEntryTest(
	TEXT("xgear.PracEntryTest"), GXGearPracEntryTest,
	TEXT("v123/docs66 §2: TITLE の PRACTICE を実クリックする（開始時刻[s]・0=無効）"),
	ECVF_Cheat);

bool AXGearShell::GearSelectOpen(const UWorld* W)
{
	if (!W || !ShellEnabled())
	{
		return false;   // xgear.Shell 0 = シェル無し → 従来の「起動 8 秒窓」に委ねる
	}
	for (TActorIterator<AXGearShell> It(const_cast<UWorld*>(W)); It; ++It)
	{
		return It->IsGearSelectState();
	}
	return false;
}

bool AXGearShell::ShellEnabled()
{
	return GXGearShell != 0;
}

// ---------------------------------------------------------------- モード registry（§3b）
// 🔴「将来の追加が 1 行で済む registry 方式」（docs/53 §3b）。
//    COMING SOON 枠は「製品感が出る」ための任意要素（同 §3b 末尾）。
const TArray<FXGearModeDef>& AXGearShell::Modes()
{
	static TArray<FXGearModeDef> M = {
		// 🔴 v56 §1a: **PRISMFALL はゲームモード名**（タイトルは X-GEAR）。
		{TEXT("PRISMFALL"), TEXT("PRISMFALL"),
		 TEXT("光る獲物を狩り、奪い、王の刻を生き残る"), TEXT("7 PLAYERS"), TEXT("6:00"), true},
		{TEXT("TIME_ATTACK"), TEXT("TIME ATTACK"),
		 TEXT("単独走行での最速記録"), TEXT("1 PLAYER"), TEXT("--:--"), false},
		// 🔴 段 6（docs/89 §8）: CORE CONQUEST（COMING SOON の SQUAD 枠 = 2 × 4 のチーム戦の空き枠を使う = PRISMFALL と TIME ATTACK の番号は動かさない）
		{TEXT("CORE_CONQUEST"), TEXT("CORE CONQUEST"),
		 TEXT("コアを取り合う 4 対 4 の拠点戦"), TEXT("4 vs 4"), TEXT("8:00"), true},
	};
	return M;
}

// ---------------------------------------------------------------- 生成
AXGearShell::AXGearShell()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = true;
	SetActorHiddenInGame(true);
}

const TCHAR* AXGearShell::StateName(EXGearShellState S)
{
	switch (S)
	{
	case EXGearShellState::Boot:       return TEXT("Boot");
	case EXGearShellState::Title:      return TEXT("TITLE");
	case EXGearShellState::ModeSelect: return TEXT("MODE_SELECT");
	case EXGearShellState::Practice:   return TEXT("PRACTICE");
	case EXGearShellState::Inspect:    return TEXT("INSPECT");
	case EXGearShellState::StageSelect: return TEXT("STAGE_SELECT");   // v196 §2
	case EXGearShellState::Lobby:      return TEXT("LOBBY");
	case EXGearShellState::GearSelect: return TEXT("GEAR_SELECT");
	case EXGearShellState::Match:      return TEXT("MATCH");
	case EXGearShellState::Result:     return TEXT("RESULT");
	default:                           return TEXT("SETTINGS");
	}
}

// 🔴 状態を書き換えるのは**この関数だけ**（docs/53 §1「暗黙のフラグで遷移しない」）。
//    理由を必ず添える = 後から「なぜここに来たか」がログで読める。
void AXGearShell::Transition(EXGearShellState To, const TCHAR* Why)
{
	// v56 §1c: タイトルを離れるときは蓋を畳み、カメラと機体を戻す
	if (State == EXGearShellState::Title && To != EXGearShellState::Title)
	{
		DropTitleLid();
	}
	if (To == State)
	{
		return;
	}
	const EXGearShellState From = State;
	ExitState(From);
	State = To;
	StateT = 0.f;
	EnterState(To);
	UE_LOG(LogTemp, Warning, TEXT("[SHELL] %s → %s（%s）"), StateName(From), StateName(To), Why);
	// 遷移ごとに Rich Presence（現在は no-op / docs/53 §1 末尾）
	XGearPlatform().SetRichPresence(TEXT("state"), StateName(To));
}

template <typename T>
T* AXGearShell::ShowScreen(TSubclassOf<UXGearShellScreen> Cls, int32 Z)
{
	HideScreen();
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC)
	{
		return nullptr;
	}
	T* W = CreateWidget<T>(PC, Cls);
	if (!W)
	{
		return nullptr;
	}
	W->Attach(this);
	W->AddToViewport(Z);
	Screen = W;
	// 🔴 docs/53 §4「UI 実在ゲート（[FEAT]）に全画面を追加」。
	//   「生成した」ではなく **「中身が組まれた」** を主張する（v39 §0 実在ゲートの系譜 =
	//   生成ログは出るのに画が無い、を作らない）。ボタン 0 個の画面は操作不能なので 🔴。
	{
		W->ForceLayoutPrepass();   // RebuildWidget を確実に走らせてから数える
		const int32 NB = W->ButtonCount();
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v54 画面実在 %s: ボタン %d 個 / viewport=%d %s"),
		       StateName(State), NB, W->IsInViewport() ? 1 : 0,
		       (NB > 0 && W->IsInViewport()) ? TEXT("✅") : TEXT("🔴 操作できない画面"));
	}
	// シェル表示中はカーソルを出す。§2d: オーバーレイが出ているときは入力を握らない。
	if (!XGearPlatform().IsOverlayActive())
	{
		PC->bShowMouseCursor = true;
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
		PC->SetInputMode(Mode);
	}
	return W;
}

void AXGearShell::HideScreen()
{
	if (Screen)
	{
		Screen->RemoveFromParent();
		Screen = nullptr;
		// 🔴 画面を閉じたら必ず返す（docs/13 §21）。閉じる経路は複数あるのでここに 1 本化。
		ReturnFocusToViewport(TEXT("画面を閉じた"));
	}
}

int32 AXGearShell::ScreenButtonCount() const
{
	return Screen ? Screen->ButtonCount() : -1;
}

void AXGearShell::ReturnFocusToViewport(const TCHAR* Why)
{
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockAlways);
		PC->SetInputMode(Mode);
	}
	UE_LOG(LogTemp, Log, TEXT("[SHELL] フォーカス返還（%s / docs/13 §21）"), Why);
}

// ---------------------------------------------------------------- 試合への最小の作用（§0a）
// v56 §1c: 蓋の案は F1GameMode 側の cvar なので、コンソール変数から読む
//   （static をヘッダへ引き出すより、値の持ち主を 1 つに保つ）
static int32 XGearLidPresetNow()
{
	if (IConsoleVariable* CV = IConsoleManager::Get().FindConsoleVariable(TEXT("xgear.LidPreset")))
	{
		return CV->GetInt();
	}
	return 1;
}

// 🔴 v56 §1c: タイトル背景の「王の顕現」。
//   蓋は本来**王のスケジュール（試合 t=60）**が生むが、シェルは MATCH まで
//   セッション時計を止めているので、タイトルでは永久に生まれない。
//   ここでタイトル専用の蓋を建て、離れるときに畳む（試合側の蓋には触らない = §0a）。
// ---- v58 §4a: タイトルのガーディアン横切り ------------------------------------------------
//   docs/53 の「生きた背景」。SEN の rig が画面手前を横切る = 世界が動いている提示。
//   周期 25〜40s（CFG）。**演出専用アクタ**で、ゲームの Guardian には一切触らない。
// ══════════ 🔴 v180 §2: タイトルの「神の祭壇」— アングル候補 6 枚 ══════════
//   docs/71 = 王は**その地に棲みつく神**。祭壇はその依り代として prismfall の地に置く。
//   🔴 本版は**候補を出すところまで**。採用の 1 枚は Ric が選ぶ。
//
//   🔴 資産の報告（直していない）: Ric が置いた
//      `assets/ai_models/king/kings_title/title_object.glb` は
//      `assets/ai_models/king/CROWNBEARER_01.glb`（中ボス）と **sha256 が一致**する
//      （1969a439… / 9,926,016 bytes / tris 22,970）= **同じファイル**。
//      別の意匠のつもりなら置き直しが要る。ここでは取込済みの同一 uasset を使う
//      （同じ中身を 2 つ取り込まない）。🔴 どちらを引いたかは必ずログに出す。
static float GXGearTitleAngles = 0.f;
static FAutoConsoleVariableRef CVarXGearTitleAngles(
	TEXT("xgear.TitleAngles"), GXGearTitleAngles,
	TEXT("v180 §2: タイトルの祭壇アングル候補を N 実秒後から 6 枚撮る（0=切）"));

// 🔴 v182 §3a: タイトルの祭壇を建てる（v180 のアングルリグと**同じ建て方**を共有）。
//   🔴 資産は取込済みの CROWNBEARER_01（= title_object.glb と同一ファイル）。
//      KINGS_TITLE_01 が取り込まれたらそちらが優先される。どちらを引いたかは必ず出す。
void AXGearShell::EnsureTitleAltar()
{
	if (TitleAltar.IsValid()) { return; }
	UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr,
		TEXT("/Game/XGear/AI/KINGS_TITLE_01/KINGS_TITLE_01_ai/StaticMeshes/"
		     "KINGS_TITLE_01_ai.KINGS_TITLE_01_ai"));
	const TCHAR* Which = TEXT("KINGS_TITLE_01");
	if (!SM)
	{
		SM = LoadObject<UStaticMesh>(nullptr,
			TEXT("/Game/XGear/AI/CROWNBEARER_01/CROWNBEARER_01_ai/StaticMeshes/"
			     "CROWNBEARER_01_ai.CROWNBEARER_01_ai"));
		Which = TEXT("CROWNBEARER_01（= title_object.glb と中身が同一）");
	}
	if (!SM)
	{
		UE_LOG(LogTemp, Error,
		       TEXT("[TITLE-ANG] 🔴 祭壇のメッシュが引けない（黙って続けない）"));
		return;
	}
	AActor* Al = GetWorld()->SpawnActor<AActor>(
		AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
	if (!Al) { return; }
	UStaticMeshComponent* MC = NewObject<UStaticMeshComponent>(Al);
	Al->SetRootComponent(MC);
	MC->RegisterComponent();
	MC->SetStaticMesh(SM);
	MC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	const FBoxSphereBounds B = SM->GetBounds();
	const float Span = FMath::Max(1.f, FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y,
	                                               B.BoxExtent.Z) * 2.f);
	const float S = 14.f * M2CM / Span;
	MC->SetWorldScale3D(FVector(S));
	Al->SetActorLocation(FVector(0.f, 0.f, -(B.Origin.Z - B.BoxExtent.Z) * S));
	TitleAltar = Al;
	UE_LOG(LogTemp, Warning,
	       TEXT("[TITLE-ANG] 🔴 v182 §3a 案 C を採用: 祭壇 **%s** を建てた"
	            "（素寸 %.2fm → ×%.3f = 14.0m / 距離 12m / 仰角 34°）"),
	       Which, Span / M2CM, S);
}

void AXGearShell::TickTitleAngles(float Dt)
{
	XGEAR_GT_SCOPE("Shell.TickTitleAngles");
	if (GXGearTitleAngles <= 0.f) { return; }
	if (State != EXGearShellState::Title) { return; }
	struct FAng { const TCHAR* Name; float Yaw, DistM, HeightM, Pitch, SpanM; };
	static const FAng A[6] = {
		{ TEXT("A_shomen"),  0.f,  22.f,  3.0f,  10.f, 14.f },   // 真正面・見上げ
		{ TEXT("B_naname"), 45.f,  26.f,  2.0f,   6.f, 14.f },   // 斜め 45°・低く
		{ TEXT("C_mashita"), 0.f,  12.f,  1.0f,  34.f, 14.f },   // 真下から・仰角大
		{ TEXT("D_hiki"),   20.f,  55.f,  8.0f,   2.f, 14.f },   // 引き・地平に小さく
		{ TEXT("E_fukan"),  70.f,  30.f, 22.0f, -22.f, 14.f },   // 俯瞰・見下ろす
		{ TEXT("F_yori"),  200.f,  10.f,  4.0f,   8.f, 14.f },   // 寄り・意匠を見せる
	};
	constexpr float StepSec = 1.6f;
	const double Now = FPlatformTime::Seconds();
	if (TitleAngT0 < 0.0)
	{
		static double ArmT = -1.0;
		if (ArmT < 0.0) { ArmT = Now; }
		if (Now - ArmT < double(GXGearTitleAngles)) { return; }
		TitleAngT0 = Now;
		TitleAngStep = 0;
		UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr,
			TEXT("/Game/XGear/AI/KINGS_TITLE_01/KINGS_TITLE_01_ai/StaticMeshes/"
			     "KINGS_TITLE_01_ai.KINGS_TITLE_01_ai"));
		const TCHAR* Which = TEXT("KINGS_TITLE_01");
		if (!SM)
		{
			SM = LoadObject<UStaticMesh>(nullptr,
				TEXT("/Game/XGear/AI/CROWNBEARER_01/CROWNBEARER_01_ai/StaticMeshes/"
				     "CROWNBEARER_01_ai.CROWNBEARER_01_ai"));
			Which = TEXT("CROWNBEARER_01（= title_object.glb と中身が同一）");
		}
		if (!SM)
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[TITLE-ANG] 🔴 祭壇のメッシュが引けない。候補を撮らずに止める"
			            "（黙って続けない）"));
			GXGearTitleAngles = 0.f;
			return;
		}
		AActor* Al = GetWorld()->SpawnActor<AActor>(
			AActor::StaticClass(), FVector::ZeroVector, FRotator::ZeroRotator);
		if (!Al) { GXGearTitleAngles = 0.f; return; }
		UStaticMeshComponent* MC = NewObject<UStaticMeshComponent>(Al);
		Al->SetRootComponent(MC);
		MC->RegisterComponent();
		MC->SetStaticMesh(SM);
		MC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		// 実バウンズから目標 span へ正規化（素寸に依存しない = KING_01 と同法）
		const FBoxSphereBounds B = SM->GetBounds();
		const float Span = FMath::Max(1.f, FMath::Max3(B.BoxExtent.X, B.BoxExtent.Y,
		                                               B.BoxExtent.Z) * 2.f);
		const float S = A[0].SpanM * M2CM / Span;
		MC->SetWorldScale3D(FVector(S));
		Al->SetActorLocation(FVector(0.f, 0.f, -(B.Origin.Z - B.BoxExtent.Z) * S));
		TitleAltar = Al;
		UE_LOG(LogTemp, Warning,
		       TEXT("[TITLE-ANG] 祭壇を建てた: **%s** ｜ 素寸 %.2fm → ×%.3f = %.1fm"
		            " ｜ 6 案を撮る（採用の 1 枚は Ric が選ぶ）"),
		       Which, Span / M2CM, S, A[0].SpanM);
	}
	// 🔴 **向けてから撮る**（同じフレームで向けて撮ると、カメラが前の向きのまま写る）。
	//   1 ラン目は 6 案中 **4 案が祭壇を外した**。外れたのは方位 45/70/200° の案で、
	//   方位 0/20° の案だけ写っていた = **カメラが yaw に追従していない**と分かる。
	//   §1 の色リグで踏んだのと同じ型（置く / 撮るを割る）。
	if (TitleAngStep < 0 || TitleAngStep >= 12) { return; }
	const double El = Now - TitleAngT0 - double(TitleAngStep) * double(StepSec);
	if (El < 0.0) { return; }
	const bool bAimPhase = (TitleAngStep % 2) == 0;
	const FAng& G = A[TitleAngStep / 2];
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P) { return; }
	const float R = FMath::DegreesToRadians(G.Yaw);
	const FVector At(FMath::Cos(R) * G.DistM * M2CM, FMath::Sin(R) * G.DistM * M2CM,
	                 G.HeightM * M2CM);
	P->SetActorLocation(At, false, nullptr, ETeleportType::TeleportPhysics);
	const float LookYaw = FMath::RadiansToDegrees(FMath::Atan2(-At.Y, -At.X));
	P->SetActorRotation(FRotator(0.f, LookYaw, 0.f));
	if (PC) { PC->SetControlRotation(FRotator(0.f, LookYaw, 0.f)); }
	if (GEngine)
	{
		GEngine->Exec(GetWorld(), *FString::Printf(TEXT("xgear.CamPitch %.0f"), G.Pitch));
	}
	if (bAimPhase)
	{
		UE_LOG(LogTemp, Warning,
		       TEXT("[TITLE-ANG] 案 %d/6 **%s** へ向けた（撮るのは %.1fs 後）"),
		       TitleAngStep / 2 + 1, G.Name, StepSec);
		++TitleAngStep;
		return;
	}
	const FString File = FPaths::ProjectSavedDir()
		/ FString::Printf(TEXT("Screenshots/XGearAuto/titleangle_%d_%s.png"),
		                  TitleAngStep / 2, G.Name);
	FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true,
	                                      /*bAddFilenameSuffix=*/false);
	UE_LOG(LogTemp, Warning,
	       TEXT("[TITLE-ANG] 案 %d/6 **%s**（方位 %.0f° / 距離 %.0fm / 高さ %.1fm"
	            " / 仰角 %.0f°）→ %s"),
	       TitleAngStep / 2 + 1, G.Name, G.Yaw, G.DistM, G.HeightM, G.Pitch, *File);
	++TitleAngStep;
}

void AXGearShell::TickTitleCross(float Dt)
{
	XGEAR_GT_SCOPE("Shell.TickTitleCross");
	TickTitleAngles(Dt);   // 🔴 v180 §2（タイトル中のみ動く / 既定は切）
	if (State != EXGearShellState::Title)
	{
		if (AActor* C = TitleCrosser.Get())
		{
			C->Destroy();
		}
		TitleCrosser = nullptr;
		return;
	}
	if (AActor* C = TitleCrosser.Get())
	{
		C->AddActorWorldOffset(TitleCrossDir * V58::TitleCrossSpeedM * M2CM * Dt);
		if (FVector::Dist2D(C->GetActorLocation(), FVector::ZeroVector)
		    > 140.f * M2CM)
		{
			C->Destroy();
			TitleCrosser = nullptr;
			TitleCrossT = TitleRand.FRandRange(V58::TitleCrossMinSec, V58::TitleCrossMaxSec);
		}
		return;
	}
	TitleCrossT -= Dt;
	if (TitleCrossT > 0.f)
	{
		return;
	}
	// プレイヤー（タイトルカメラ）の前方を横切る線分を張る
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* P = PC ? PC->GetPawn() : nullptr;
	if (!P)
	{
		return;
	}
	USkeletalMesh* SK = LoadObject<USkeletalMesh>(nullptr,
		TEXT("/Game/XGear/AI/SEN_CORE_KEEPER/skel/SK_SEN_CORE_KEEPER.SK_SEN_CORE_KEEPER"));
	UAnimSequence* Walk = LoadObject<UAnimSequence>(nullptr,
		TEXT("/Game/XGear/AI/SEN_CORE_KEEPER/skel/A_SEN_CORE_KEEPER_walk.A_SEN_CORE_KEEPER_walk"));
	if (!SK)
	{
		TitleCrossT = 30.f;   // 資産なし → 静かに諦める（タイトルは壊さない）
		return;
	}
	const FVector Base = P->GetActorLocation();
	const FVector Right = FVector(0.f, 1.f, 0.f);
	const FVector At = Base + FVector(V58::TitleCrossDistM * M2CM, -70.f * M2CM, 0.f);
	FActorSpawnParameters SP;
	SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	AActor* C = GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), At, FRotator(0, 90, 0), SP);
	if (!C)
	{
		return;
	}
	USceneComponent* RootC = NewObject<USceneComponent>(C, TEXT("CrossRoot"));
	C->SetRootComponent(RootC);
	RootC->RegisterComponent();
	C->SetActorLocation(At);
	C->SetActorEnableCollision(false);
	USkeletalMeshComponent* SkC = NewObject<USkeletalMeshComponent>(C, TEXT("CrossSkel"));
	SkC->SetupAttachment(RootC);
	SkC->RegisterComponent();
	SkC->SetSkeletalMesh(SK);
	SkC->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SkC->SetCastShadow(false);
	if (Walk)
	{
		SkC->PlayAnimation(Walk, true);
	}
	TitleCrossDir = Right;
	TitleCrosser = C;
	UE_LOG(LogTemp, Log, TEXT("[SHELL] タイトル横切り: SEN_CORE_KEEPER walk（次回まで %0.f〜%.0fs）"),
	       V58::TitleCrossMinSec, V58::TitleCrossMaxSec);
}

void AXGearShell::EnsureTitleLid()
{
	if (TitleLid.IsValid())
	{
		return;
	}
	// 🔴 タイトルは**高度を下げて迫らせる**（試合の 240m のままだと視直径 28° で小さい）。
	//   §1c「画面の大半を蓋の下面が占める」= 130m で約 50°。
	//   これはタイトル専用の見えであり、試合の蓋（240m）には触らない。
	AXGearKingLid* L = AXGearKingLid::SpawnLid(GetWorld(), 130.f);
	if (!L)
	{
		UE_LOG(LogTemp, Error, TEXT("[SHELL] 🔴 タイトルの蓋を建てられない"));
		return;
	}
	TitleLid = L;
	L->SetPreset(XGearLidPresetNow());
	L->SetForceOpen(true);          // 開いた蓋＝奥の眼が見える（§1c「眼を必ず出す」）
	// 真下から見上げる構図: 機体を中心（0,0）へ寄せ、隠し、カメラを上へ向ける。
	//   機体はタイトル中どのみち凍結されているので、動かしても試合に影響しない。
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		if (APawn* P = PC->GetPawn())
		{
			if (!bTitleCamSaved)
			{
				TitleCamSave = P->GetActorLocation();
				bTitleCamSaved = true;
			}
			P->SetActorLocation(FVector(0.f, 0.f, TitleCamSave.Z));
			P->SetActorHiddenInGame(true);
		}
	}
	// ══════ 🔴 v182 §3a: タイトルの構図を **案 C** に確定（Ric 承認・3 版繰り延べ）══════
	//   案 C = 真下から / 距離 12m / 仰角 34°。被写体は **CROWNBEARER_01 のまま**
	//   （v180 で実測: `title_object.glb` は CROWNBEARER_01.glb と sha256 一致 = 同一ファイル）。
	//   🔴 ボタンは増やしていない（C-67: MkButton は 6 個目で壊れる。タイトルは 5 個のまま）。
	//   🔴 これにより **TITLE の凍結は ❌ になる**。理由を明記して再登録する（v152 の作法）:
	//      理由 = 「王の蓋だけ」から「神の祭壇 + 蓋」へ**意図して**構図を変えたため。
	EnsureTitleAltar();
	if (GEngine)
	{
		// 🔴 案 C の仰角。88°（ほぼ真上 = v56 の蓋のみ構図）から 34° へ。
		GEngine->Exec(GetWorld(), TEXT("xgear.CamPitch 34"));
	}
	// 🔴 v200 §2: 案 C の構図はチェイスカメラの v10 の組（アーム 3.2 / 高さ 0.5 / Lift 8.5）の上に載っている。試合の候補から切り離す
	{
		extern int32 GXGearCamShellPreset;
		GXGearCamShellPreset = 0;
	}
	// 🔴 v201: TITLE は Ric 承認済みの凍結ビジュアル（docs/13 §24）。質感の版も切り離す（変更前のまま）
	{
		extern int32 GXGearLookTitlePin;
		GXGearLookTitlePin = 1;
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v56 タイトル背景: 王の蓋を建てて真下から見上げる（案 %d / 青幕なし）"),
	       XGearLidPresetNow());
}

void AXGearShell::DropTitleLid()
{
	if (AXGearKingLid* L = TitleLid.Get())
	{
		L->Destroy();
	}
	TitleLid = nullptr;
	// 🔴 v182 §3a: 祭壇も一緒に畳む（タイトル専用。試合側へ持ち込まない）
	if (AActor* Al = TitleAltar.Get()) { Al->Destroy(); }
	TitleAltar = nullptr;
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		if (APawn* P = PC->GetPawn())
		{
			P->SetActorHiddenInGame(false);
			if (bTitleCamSaved)
			{
				P->SetActorLocation(TitleCamSave);
			}
		}
	}
	bTitleCamSaved = false;
	if (GEngine)
	{
		GEngine->Exec(GetWorld(), TEXT("xgear.CamPitch -999"));   // 撮影上書きを解除
	}
	{
		extern int32 GXGearCamShellPreset;
		GXGearCamShellPreset = -1;   // 🔴 v200 §2: 試合の候補へ戻す
	}
	{
		extern int32 GXGearLookTitlePin;
		GXGearLookTitlePin = 0;      // 🔴 v201: 質感の版も試合の値へ戻す
	}
}

void AXGearShell::SetPawnsFrozen(bool bFrozen)
{
	// 既存の `bSessionFrozen` を再利用する（新しい概念を作らない）。
	// これは終了画面（不具合16）で既に使われている経路で、PE・アイテム・bot が揃って無視する。
	if (!GetWorld())
	{
		return;
	}
	int32 N = 0;
	for (TActorIterator<AXGearPawn> It(GetWorld()); It; ++It)
	{
		It->bSessionFrozen = bFrozen;
		++N;
	}
	UE_LOG(LogTemp, Log, TEXT("[SHELL] 機体の凍結 %s（%d 機）"),
	       bFrozen ? TEXT("ON") : TEXT("OFF"), N);
}

void AXGearShell::BeginMatch()
{
	SetPawnsFrozen(false);
	ReturnFocusToViewport(TEXT("試合開始"));
	XGearSession().StartMatch();
	XGearPlatform().SetRichPresence(TEXT("mode"), Modes()[FMath::Clamp(ModeIdx, 0, Modes().Num() - 1)].Id);
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHELL] === MATCH 開始 === mode=%s（シェル経由 / セッション時計はここから進む）"),
	       Modes()[FMath::Clamp(ModeIdx, 0, Modes().Num() - 1)].Name);
}

// ---------------------------------------------------------------- 状態ごとの Enter / Exit / Tick
void AXGearShell::EnterState(EXGearShellState S)
{
	switch (S)
	{
	case EXGearShellState::Title:
		SetPawnsFrozen(true);
		EnsureTitleLid();   // v56 §1c: 王の顕現（青幕なし・真下から見上げる）
		ShowScreen<UXGearTitleScreen>(UXGearTitleScreen::StaticClass(), 60);
		break;
	case EXGearShellState::ModeSelect:
		ShowScreen<UXGearModeSelectScreen>(UXGearModeSelectScreen::StaticClass(), 60);
		break;
	case EXGearShellState::Lobby:
		CountdownT = -1.f;
		XGearSession().RequestMatch(Modes()[FMath::Clamp(ModeIdx, 0, Modes().Num() - 1)].Id);
		ShowScreen<UXGearLobbyScreen>(UXGearLobbyScreen::StaticClass(), 60);
		break;
	case EXGearShellState::GearSelect:
		// 🔴 既存の機体選択（HUD 側）をフローに組み込む（docs/53 §3d）。
		//   v56 §5: ここは HideScreen するだけで、**実際に出すのは HUD の DrawGearSelect**。
		//   v54 はその接続が無く（HUD が MATCH 以外で早期 return / 描画も入力も「起動 8 秒窓」）、
		//   16 秒何も出ないまま MATCH へ抜けていた = 不具合61。
		//   接続は `AXGearShell::GearSelectOpen()` に一本化した。
		HideScreen();
		GearProbePhase = -1;
		GearProbeT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[FEAT] v56 機体選択の窓を開く（%.0fs / HUD 側が描く / "
		            "判定は時刻ではなく状態 = GearSelectOpen）"), GXGearGearSelectSec);
		break;
	case EXGearShellState::Match:
		HideScreen();
		++MatchEntries;
		BeginMatch();
		break;
	case EXGearShellState::Result:
		SetPawnsFrozen(true);
		ShowScreen<UXGearResultScreen>(UXGearResultScreen::StaticClass(), 60);
		if (GXGearShellRematchTest != 0 && RematchPhase < 0 && MatchEntries == 1
		    && !GXGearRematchProbeDone)
		{
			RematchPhase = 0;
			RematchT = 0.f;
		}
		break;
	case EXGearShellState::Settings:
		ShowScreen<UXGearSettingsScreen>(UXGearSettingsScreen::StaticClass(), 60);
		break;
	// 🔴 v123 / docs/66 §2-§3: 確認部屋。
	//   **BeginMatch() を呼ばない** = 試合に入らない（時計も幕も進まない）。
	//   画面は消して**世界をそのまま見せる**ので、ライティングは試合と同一。
	//   自機は通常どおり操作できる（凍結を解く）。
	// ══════ 🔴 v196 §2: ステージ選択（門）= 全画面の UMG・自前の入力フォーカス ══════
	//   部屋のボタン列は IsPracticeLive() が偽なので描かれない（HUD の門の後ろ）。
	case EXGearShellState::StageSelect:
		SetPawnsFrozen(true);
		ShowScreen<UXGearStageSelectScreen>(UXGearStageSelectScreen::StaticClass(), 60);
		break;
	case EXGearShellState::Practice:
		HideScreen();
		SetPawnsFrozen(false);
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRACTICE] 確認部屋へ（試合には入らない / セッション時計は保留 = 幕1 の暗さ）"));
		break;
	// ══════ 🔴 v181 / docs/68 §0b: INSPECT（モデル確認コンソール）══════
	//   確認部屋と同じ土台に乗せる（BeginMatch を呼ばない = 時計も幕も進まない）。
	//   🔴 照明は**試合の設定をそのまま**（docs/68 §3.3「真実源を二重に持たない」）。
	//      幕の切替は既存の `xgear.PracticeT` を使い、INSPECT 専用の照明を作らない。
	//   画面（一覧・出所・操作列）は **HUD が描く**。
	//   🔴 UMG のボタンにしないのは、基底 `MkButton` が**別々に配線できるのが 6 個まで**で
	//      （index 5 以上が全部 OnBtn5 に落ちる）、18 件の一覧が作れないため。
	//      確認部屋の帯・ストアで実証済みの「格子 + カーソル当たり判定」を使う（§5.32）。
	case EXGearShellState::Inspect:
		HideScreen();
		SetPawnsFrozen(true);   // 被写体は止めて見る（挙動の再生はコンソール側が駆動する）
		// 🔴 被写体を**大きく**見る（docs/68 §0b.1）。
		//   触るのは**カメラの位置と機体の回転だけ**（§3.3「照明は試合の設定のまま」）。
		//   露出・ライト・ポスプロには一切触れていない。
		if (GEngine)
		{
			GEngine->Exec(GetWorld(), TEXT("xgear.CamPitch -6"));
		}
		{
			// 🔴 v200 §2: v181 は `xgear.CamPreset 0` を Exec して戻していなかった = 既定が 0 でなくなると
			//   INSPECT → TITLE → 試合で候補が 0 のまま漏れる。cvar を書き換えず、INSPECT の間だけ固定する
			extern int32 GXGearCamShellPreset;
			GXGearCamShellPreset = 0;
		}
		if (APlayerController* IPC = GetWorld()->GetFirstPlayerController())
		{
			if (APawn* IP = IPC->GetPawn())
			{
				IP->SetActorHiddenInGame(false);   // タイトルで隠していたら戻す
				IPC->SetControlRotation(FRotator(0.f, 0.f, 0.f));
			}
		}
		UE_LOG(LogTemp, Warning,
		       TEXT("[INSPECT] モデル確認コンソールへ（試合にも確認部屋にも入らない"
		            " / セッション時計は保留 = 幕1 の暗さ / 照明は試合の設定のまま）"));
		break;
	default:
		break;
	}
}

void AXGearShell::ExitState(EXGearShellState S)
{
	// v123: 確認部屋を出たら、タイトルの作法どおり凍結へ戻す（EnterState(Title) が再度掛ける）
	if (S == EXGearShellState::Practice) { SetPawnsFrozen(true); }
	if (S == EXGearShellState::Inspect)
	{
		SetPawnsFrozen(true);   // 🔴 v181
		// 🔴 v200 §2: INSPECT の構図（-6° / v10 の組）を外へ持ち出さない。TITLE へ戻るなら EnsureTitleLid が掛け直す
		extern int32 GXGearCamShellPreset;
		GXGearCamShellPreset = -1;
		if (GEngine) { GEngine->Exec(GetWorld(), TEXT("xgear.CamPitch -999")); }
	}
	if (S == EXGearShellState::Lobby)
	{
		if (XGearSession().IsSearching())
		{
			XGearSession().CancelMatch();
		}
	}
	if (S == EXGearShellState::Settings)
	{
		XGearSaveSettings();   // §2c: 出るときに永続化
	}
}

void AXGearShell::TickState(EXGearShellState S, float Dt)
{
	XGEAR_GT_SCOPE("Shell.TickState");
	if (S == EXGearShellState::Lobby)
	{
		XGearSession().TickSession(Dt);
		const bool bFull = XGearSession().GetRoster().Num() >= XGearSession().DesiredPlayers();
		if (bFull && CountdownT < 0.f)
		{
			CountdownT = 3.f;   // MATCH FOUND → 3 秒カウントダウン（docs/53 §3c）
		}
		if (CountdownT >= 0.f)
		{
			CountdownT -= Dt;
			if (UXGearLobbyScreen* L = Cast<UXGearLobbyScreen>(Screen))
			{
				L->SetCountdown(CountdownT);
			}
			if (CountdownT <= 0.f)
			{
				Transition(EXGearShellState::GearSelect, TEXT("カウントダウン完了"));
			}
		}
	}
	else if (S == EXGearShellState::GearSelect)
	{
		// 試合前の機体選択は制限時間つき（docs/53 §3d: 15〜20s / 無選択は前回機体）
		// 🔴 v97 / C-1（Ric 裁定）: **全員が選んだ時点で進む。上限 16s は残す。**
		//   実測で、この窓が「実行 → MATCH 40.81s」の **39%（16.00s 固定）**を占めていた。
		//   ソロで 16s 待つ必然は無い。上限を残すので、将来のマルチでは
		//   「選んでいない人を待つ時間」として docs/27 §15 の意図が保たれる。
		//
		// 🔴 **「全員」の定義 = 人間が操作している pawn のみ**（bot は数えない）。
		//   理由 = bot は UI で選ばず `ApplyProfile` で割り当てられるので、
		//   「選ぶ / 選んでいない」という状態をそもそも持たない。
		//   bot を数えに入れると **永遠に揃わない**（= 上限 16s まで必ず待つ）ことになり、
		//   裁定の意図（ソロなら即座に進む）が実現できない。
		//   判定は `PendingProfileIdx` の**値**ではなく `bGearChosen` の**旗**で行う
		//   （値は既定 4 で初期化されるため、値では「選んだ」と「初期値のまま」を区別できない）。
		int32 NHuman = 0, NChosen = 0;
		for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator();
		     It; ++It)
		{
			if (const APlayerController* PC = It->Get())
			{
				if (const AXGearPawn* GP = Cast<AXGearPawn>(PC->GetPawn()))
				{
					++NHuman;
					if (GP->bGearChosen) { ++NChosen; }
				}
			}
		}
		const bool bAllChosen = (NHuman > 0 && NChosen >= NHuman);
		if (bAllChosen)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHELL] 機体選択: **全員が選んだ**（%d/%d 人）→ 上限 %.0fs を待たずに進む"
			            "（残り %.1fs を短縮）"),
			       NChosen, NHuman, GXGearGearSelectSec,
			       FMath::Max(0.f, GXGearGearSelectSec - StateT));
			Transition(EXGearShellState::Match, TEXT("全員が選んだ"));
		}
		else if (StateT >= GXGearGearSelectSec)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHELL] 機体選択: 上限 %.0fs に到達（選んだ %d/%d 人 = 未選択は前回機体）"),
			       GXGearGearSelectSec, NChosen, NHuman);
			Transition(EXGearShellState::Match, TEXT("機体選択の制限時間"));
		}
	}
}

// ---------------------------------------------------------------- Tick
void AXGearShell::Tick(float Dt)
{
	XGEAR_GT_SCOPE("Shell.Tick");
	Super::Tick(Dt);

	// 🔴 武装は**初回 Tick**（BeginPlay ではない）。-ExecCmds の cvar は BeginPlay より後に
	//    評価されるため、BeginPlay で GXGearShell を読むと常に既定値になる（本作で何度も踏んだ罠）。
	if (!bArmed)
	{
		bArmed = true;
		IXGearPlatform::LogCatalog();
		XGearSettingsRoundTripCheck();   // §2c: 永続化が本当に往復するか（QUIT 経路は無人リグを通らない）
		if (!ShellEnabled())
		{
			// §0b の逃げ道: シェルを飛ばして従来どおり直接試合へ。
			Transition(EXGearShellState::Match, TEXT("xgear.Shell 0 = シェルを飛ばす（§0b）"));
			return;
		}
		if (!GXGearShellRematchPending && GXGearRematchProbeResume)
		{
			// 「タイトルへ」で戻った場合。TITLE から通常フロー（リグが START を押す）で
			// 試合に入り、その試合が**生きている**かを測る。
			GXGearRematchProbeResume = false;
			RematchPhase = 1;
			RematchT = 0.f;
		}
		if (GXGearShellRematchPending)
		{
			// レベル再読込後の再入場。TITLE からやり直させない（押したのは「もう一度」）。
			GXGearShellRematchPending = false;
			if (GXGearRematchProbeResume)
			{
				GXGearRematchProbeResume = false;
				RematchPhase = 1;      // 再入場後の MATCH で時計を測る続き
				RematchT = 0.f;
			}
			Transition(EXGearShellState::Lobby, TEXT("もう一度（レベル再読込 完了）"));
			return;
		}
		// ══════ 🔴 段 6（CORE CONQUEST）: モードの CORE CONQUEST・リザルトの「もう一度 / ロールを変えて」で着いた = MATCH（ロール選択は CC の画面）══════
		if (GXGearCCMatchPending)
		{
			GXGearCCMatchPending = false;
			for (int32 i = 0; i < Modes().Num(); ++i) { if (FCString::Strcmp(Modes()[i].Id, TEXT("CORE_CONQUEST")) == 0) { ModeIdx = i; } }
			Transition(EXGearShellState::Match, TEXT("CORE CONQUEST の試合（到着 = ロール選択は CC の画面）"));
			return;
		}
		// ══════ 🔴 Ric 2026-11-24（指示 9）: CC のタイトルで着いた = MATCH（タイトル・試合の用意・ロール選択は CC の画面）══════
		//   PRISMFALL の TITLE（王の蓋・祭壇・ガーディアンの横切り）を CC のマップで建てない
		if (GXGearCCFrontPending)
		{
			GXGearCCFrontPending = false;
			for (int32 i = 0; i < Modes().Num(); ++i) { if (FCString::Strcmp(Modes()[i].Id, TEXT("CORE_CONQUEST")) == 0) { ModeIdx = i; } }
			Transition(EXGearShellState::Match, TEXT("CORE CONQUEST のタイトル（CC の入口 = タイトル・試合の用意・ロール選択は CC の画面）"));
			return;
		}
		// ══════ 🔴 v196 §2: ステージ選択からの再読込で到着した = TITLE を経ずに部屋へ ══════
		//   観測量は「入室したステージ名」（[PRAC-STAGE] 入室 = EnterPracticeStage の 1 箇所だけが出す）。
		if (!GXGearPracStagePendingKey.IsEmpty())
		{
			const FString Key = GXGearPracStagePendingKey;
			GXGearPracStagePendingKey.Empty();
			const FXGearStageRow* Rw = XGearStages().FindByPredicate(
				[&](const FXGearStageRow& Q) { return Q.Key == Key; });
			if (Rw)
			{
				EnterPracticeStage(*Rw, TEXT("再読込 完了"));
				return;
			}
			UE_LOG(LogTemp, Error,
			       TEXT("[PRAC-STAGE] 🔴 再読込後に登録簿へ key=%s が無い（入室しない → TITLE）"), *Key);
		}
		Transition(EXGearShellState::Title, TEXT("起動"));
	}

	// ══════ 🔴 v197 §1 census: 入室直後のカメラ（+1.0s / +3.0s = 補間が落ち着いた後）══════
	if (PracCamLogT >= 0.f && State == EXGearShellState::Practice)
	{
		PracCamLogT += Dt;
		const float Due = (PracCamLogN == 0) ? 1.0f : 3.0f;
		if (PracCamLogT >= Due)
		{
			if (APlayerController* CPC = GetWorld()->GetFirstPlayerController())
			{
				if (AXGearPawn* CP = Cast<AXGearPawn>(CPC->GetPawn()))
				{
					CP->LogPracticeCamera(PracCamLogN == 0 ? TEXT("入室 +1.0s") : TEXT("入室 +3.0s"));
				}
			}
			if (++PracCamLogN >= 2) { PracCamLogT = -1.f; }
		}
	}
	else if (State != EXGearShellState::Practice)
	{
		PracCamLogT = -1.f;
	}

	// 実写・目視用の直行（毎 Tick 監視。同じ値のまま置いても Transition が同状態を弾く）
	// 🔴 v181: INSPECT（= 9）まで広げた。件数をべた書きしない形が望ましいが、
	//   ここは enum の添字なので上限だけを enum の最後に合わせる。
	if (GXGearShellGoto >= 0 && GXGearShellGoto <= int32(EXGearShellState::StageSelect))
	{
		const EXGearShellState Want = static_cast<EXGearShellState>(GXGearShellGoto);
		if (Want != State)
		{
			Transition(Want, TEXT("xgear.ShellGoto（実写/目視）"));
		}
	}

	StateT += Dt;
	TickState(State, Dt);

	// ---- Esc = 一段戻る（MATCH 中は既存の挙動に触らない = §0a）----
	APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (PC && State != EXGearShellState::Match)
	{
		const bool bEsc = PC->IsInputKeyDown(EKeys::Escape);
		if (bEsc && !bEscLatch && !XGearCCCfg::StoreOpen() && !XGearCCCfg::StoreEscEaten())   // 🔴 HUD4 段 B: 確認部屋でストアが開いている = Esc はストアを閉じる（一段戻らない）
		{
			RequestBack();
		}
		bEscLatch = bEsc;
	}

	TickTitleCross(Dt);   // v58 §4a: タイトルのガーディアン横切り
	// ---- §5 probe: 機体選択が**効いたか** ------------------------------------------------
	if (GXGearGearPickTest != 0 && State == EXGearShellState::GearSelect)
	{
		APlayerController* GPC = GetWorld()->GetFirstPlayerController();
		AXGearPawn* GP = GPC ? Cast<AXGearPawn>(GPC->GetPawn()) : nullptr;
		if (GP)
		{
			GearProbeT += Dt;
			if (GearProbePhase < 0 && GearProbeT >= 1.2f)
			{
				GearProbePhase = 0;
				GearProbeBefore = GP->PendingProfileIdx;
				// **今と違う**機体を狙う（同じ番号を押しても「変わらない」ので検査にならない）
				GearProbeWant = (GearProbeBefore + 1) % FMath::Min(7, XGearProfiles::Num());
				// 🔴 「効かない」の原因を**名指しする**ための計器。
				//   ゲートは 3 つある（状態 / 死亡 / 起動 8 秒窓）ので、どれが閉じているのかと、
				//   そもそもキーが PlayerInput に届いているのかを分けて出す。
				static const FKey Nk2[7] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
				                            EKeys::Five, EKeys::Six, EKeys::Seven};
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHELL-RIG] 機体選択 probe: 現在 %d → キー '%d' を実経路で送信"
				            "（gate: GearSelectOpen=%d / bDying=%d / 起動窓=%d / "
				            "凍結=%d / KeyDown=%d）"),
				       GearProbeBefore, GearProbeWant + 1,
				       AXGearShell::GearSelectOpen(GetWorld()) ? 1 : 0,
				       GP->IsDying() ? 1 : 0,
				       GetWorld()->GetTimeSeconds() < 8.f ? 1 : 0,
				       GP->bSessionFrozen ? 1 : 0,
				       GPC->IsInputKeyDown(Nk2[GearProbeWant]) ? 1 : 0);
			}
			else if (GearProbePhase == 0)
			{
				// 🔴 押しっぱなしにする。1 回だけ InputKey を投げても、
				//   PlayerInput は毎フレーム更新されるので**次の Tick には消えている**
				//   （機体側は IsInputKeyDown で polling している = 押下の瞬間に居合わせない）。
				static const FKey NkH[7] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
				                            EKeys::Five, EKeys::Six, EKeys::Seven};
				GPC->InputKey(FInputKeyParams(NkH[GearProbeWant], IE_Pressed, 1.0, false));
			}
			if (GearProbePhase == 0 && GearProbeT >= 2.2f)
			{
				GearProbePhase = 1;
				{
					static const FKey Nk[7] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four,
					                           EKeys::Five, EKeys::Six, EKeys::Seven};
					GPC->InputKey(FInputKeyParams(Nk[GearProbeWant], IE_Released, 0.0, false));
				}
				const int32 After = GP->PendingProfileIdx;
				const bool bOK = (After == GearProbeWant) && (After != GearProbeBefore);
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v56 機体選択の反映: %d → %d（狙い %d）%s"),
				       GearProbeBefore, After, GearProbeWant,
				       bOK ? TEXT("✅ 選択が効いている")
				           : TEXT("🔴 選択が反映されない（不具合61 未解決）"));
			}
		}
	}

	// ---- §4 リマッチ probe: 「もう一度」が**生きた試合**へ戻すか ----------------------
	//   🔴 遷移ログ（RESULT → LOBBY → … → MATCH）は死んだ試合に入っても同じ絵を出す。
	//      「入れた」ではなく **「時計が進んでいる」** を主張する（silent pass を作らない）。
	if (RematchPhase >= 0)
	{
		RematchT += Dt;
		if (RematchPhase == 0 && State == EXGearShellState::Result && RematchT >= 1.5f)
		{
			// 1 = もう一度（→ LOBBY 再開）/ 2 = タイトルへ（→ TITLE 再開）。
			// **どちらも同じ欠陥を持っていた**ので、両方を実測できるようにする。
			const int32 Btn = (GXGearShellRematchTest >= 2) ? 1 : 0;
			if (Screen && Screen->ButtonCount() > Btn)
			{
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHELL-RIG] RESULT の「%s」を実クリック → 生死を測る"),
				       Btn == 0 ? TEXT("もう一度") : TEXT("タイトルへ"));
				GXGearRematchProbeResume = true;   // 再読込の向こう側で続きを測る
				GXGearRematchProbeDone = true;     // 二度と押さない
				Screen->RigClick(Btn);
				RematchPhase = -1;
				RematchT = 0.f;
			}
		}
		else if (RematchPhase == 1 && State == EXGearShellState::Match)
		{
			if (AXGearVSGameMode* VS = Cast<AXGearVSGameMode>(GetWorld()->GetAuthGameMode()))
			{
				RematchT0 = VS->SessionTime();
				RematchPhase = 2;
				RematchT = 0.f;
			}
		}
		else if (RematchPhase == 2 && RematchT >= 3.0f)
		{
			float T1 = -1.f;
			if (AXGearVSGameMode* VS = Cast<AXGearVSGameMode>(GetWorld()->GetAuthGameMode()))
			{
				T1 = VS->SessionTime();
			}
			const float Adv = T1 - RematchT0;
			UE_LOG(LogTemp, Warning,
			       TEXT("[FEAT] v54 再入場（%s）: 再読込後の MATCH / セッション時計 %.1f→%.1f（3s で +%.1f）%s"),
			       GXGearShellRematchTest >= 2 ? TEXT("タイトルへ") : TEXT("もう一度"),
			       RematchT0, T1, Adv,
			       Adv > 2.0f ? TEXT("✅ 生きた試合") : TEXT("🔴 死んだ試合（時計が進まない）"));
			RematchPhase = -1;
		}
	}

	// ---- リグ（§4）----
	// 🔴 一度きり（bRigDone）。ラッチが無いと RigPhase が -1 に戻るたび再武装して
	//    ログが同じ証明で埋まる（実測で踏んだ）。証明は 1 回で足りる。
	// 🔴 v123 / docs/66 §2: TITLE の **PRACTICE を実クリック**して部屋へ入る。
	//   合成遷移（ShellGoto）ではなく、製品のボタン経路を通す。
	if (GXGearPracEntryTest > 0.f && !bPracEntryDone
	    && GetWorld()->GetTimeSeconds() >= GXGearPracEntryTest
	    && State == EXGearShellState::Title && Screen)
	{
		bPracEntryDone = true;
		const int32 NB = Screen->ButtonCount();
		if (NB > 1)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHELL-RIG] TITLE の **PRACTICE（ボタン%d / 全%d個）を実クリック**"
			            "（合成遷移ではない = docs/40 §0 実キー経路）"), 1, NB);
			Screen->RigClick(1);
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[SHELL-RIG] 🔴 TITLE のボタンが %d 個しかない = PRACTICE が無い"), NB);
		}
	}
	// ══════ 🔴 v196 §2: STAGE_SELECT のボタンを**実クリック**するリグ ══════
	//   入室の観測量（[PRAC-STAGE] 入室 <name>）は、このクリックの先で製品の経路が出す。
	if (GXGearStageEntryTest > 0.f && !GXGearStageEntryDone
	    && GetWorld()->GetTimeSeconds() >= GXGearStageEntryTest
	    && State == EXGearShellState::StageSelect && Screen)
	{
		GXGearStageEntryDone = true;
		const int32 NB = Screen->ButtonCount();
		if (GXGearStageEntryIdx >= 0 && GXGearStageEntryIdx < NB)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHELL-RIG] STAGE_SELECT の **ボタン%d（全%d個）を実クリック**（合成遷移ではない）"),
			       GXGearStageEntryIdx, NB);
			Screen->RigClick(GXGearStageEntryIdx);
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[SHELL-RIG] 🔴 STAGE_SELECT のボタンが %d 個 = 添字 %d は押せない"),
			       NB, GXGearStageEntryIdx);
		}
	}
	// ══════ 🔴 v196 §2: Esc 相当（RequestBack）を 1 回呼ぶリグ ══════
	if (GXGearShellEscTest > 0.f && !GXGearShellEscDone
	    && GetWorld()->GetTimeSeconds() >= GXGearShellEscTest
	    && State != EXGearShellState::Match && State != EXGearShellState::Boot)
	{
		GXGearShellEscDone = true;
		UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] Esc 相当（RequestBack）を %s で呼ぶ"), StateName(State));
		RequestBack();
	}
	// ══════ 🔴 v181 / docs/68 §0b: INSPECT の**実クリック**入口リグ ══════
	//   `xgear.ShellGoto 9` は**合成遷移**なので「ボタンが繋がっている」の証明にならない
	//   （docs/40 §0 = 実キー経路）。確認部屋の PracEntryTest と同じ作法で実クリックする。
	if (GXGearInspectEntryTest > 0.f && !bInspectEntryDone
	    && GetWorld()->GetTimeSeconds() >= GXGearInspectEntryTest
	    && State == EXGearShellState::Title && Screen)
	{
		bInspectEntryDone = true;
		const int32 NB = Screen->ButtonCount();
		if (NB > 2)
		{
			UE_LOG(LogTemp, Warning,
			       TEXT("[SHELL-RIG] TITLE の **INSPECT（ボタン%d / 全%d個）を実クリック**"
			            "（合成遷移ではない = docs/40 §0 実キー経路）"), 2, NB);
			Screen->RigClick(2);
		}
		else
		{
			UE_LOG(LogTemp, Error,
			       TEXT("[SHELL-RIG] 🔴 TITLE のボタンが %d 個しかない = INSPECT が無い"), NB);
		}
	}
	// 🔴 段 6（設定の保存の台本 = 実クリックの経路）: xgear.ShellSettingsTest <秒>（1 回だけ・戻る = 保存）
	if (GXGearShellSettingsTest > 0.f && !GXGearShellSettingsTestDone && GetWorld()->GetTimeSeconds() >= GXGearShellSettingsTest && Screen)
	{
		SetTestT += Dt;
		static const int32 Seq[] = { 6, 6, 7, 9, 10, 3, 4, -1, 2 };   // −1 = 枚（戻る = 保存の前）
		if (State == EXGearShellState::Title && SetTestStep == 0)
		{
			SetTestStep = 1;
			SetTestT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: TITLE の SETTINGS（ボタン 3 / 全 %d 個）を実クリック（設定の保存の台本）"), Screen->ButtonCount());
			Screen->RigClick(3);
		}
		else if (State == EXGearShellState::Settings && SetTestStep >= 1 && SetTestT >= 0.4f && SetTestStep - 1 < int32(UE_ARRAY_COUNT(Seq)))
		{
			const int32 B = Seq[SetTestStep - 1];
			SetTestT = 0.f;
			++SetTestStep;
			if (B == 2) { GXGearShellSettingsTestDone = true; }
			if (B < 0)
			{
				const FString File = FPaths::ProjectSavedDir() / TEXT("Screenshots/XGearAuto/settings_screen.png");
				FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
				UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: 設定の画面の枚 %s"), *File);
			}
			else
			{
				UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: SETTINGS のボタン %d（全 %d 個）を実クリック"), B, Screen->ButtonCount());
				Screen->RigClick(B);
			}
		}
	}
	// 🔴 段 6（CORE CONQUEST の導線の台本 = 実クリックの経路）: xgear.ShellCCTest <秒> = TITLE の START → MODE_SELECT の CORE CONQUEST（1 回だけ）
	if (GXGearShellCCTest > 0.f && !GXGearShellCCTestDone && GetWorld()->GetTimeSeconds() >= GXGearShellCCTest && Screen)
	{
		CCTestT += Dt;
		if (State == EXGearShellState::Title && CCTestStep == 0)
		{
			CCTestStep = 1;
			CCTestT = 0.f;
			UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: TITLE の START（ボタン 0 / 全 %d 個）を実クリック（CORE CONQUEST の導線の台本）"), Screen->ButtonCount());
			Screen->RigClick(0);
		}
		else if (State == EXGearShellState::ModeSelect && CCTestStep == 1 && CCTestT >= FMath::Max(0.5f, GXGearShellTour))
		{
			int32 Ci = -1;
			for (int32 i = 0; i < Modes().Num(); ++i) { if (FCString::Strcmp(Modes()[i].Id, TEXT("CORE_CONQUEST")) == 0) { Ci = i; } }
			GXGearShellCCTestDone = true;
			if (Ci >= 0 && Screen->ButtonCount() > Ci)
			{
				UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] 段 6: MODE_SELECT の CORE CONQUEST（カード %d / 全 %d 個）を実クリック"), Ci, Screen->ButtonCount());
				Screen->RigClick(Ci);
			}
			else
			{
				UE_LOG(LogTemp, Error, TEXT("[SHELL-RIG] 🔴 段 6: MODE_SELECT に CORE CONQUEST のカードが無い（行 %d・ボタン %d）"), Ci, Screen->ButtonCount());
			}
		}
	}
	if (GXGearShellFocusTest > 0.f && RigPhase < 0 && !bRigDone
	    && GetWorld()->GetTimeSeconds() >= GXGearShellFocusTest)
	{
		RigPhase = 0;
		RigT = 0.f;
		UE_LOG(LogTemp, Warning,
		       TEXT("[SHELL-RIG] 開始: 全画面を**実クリック経路**で叩く（合成入力ではない）"));
	}
	if (RigPhase >= 0)
	{
		RigT += Dt;
		if (RigT >= FMath::Max(0.2f, GXGearShellTour))
		{
			RigT = 0.f;
			RigClickAllScreens();
		}
		if (RigWasdT >= 0.f)
		{
			APlayerController* WPC = GetWorld()->GetFirstPlayerController();
			APawn* WP = WPC ? WPC->GetPawn() : nullptr;
			const float SpNow = WP ? WP->GetVelocity().Size2D() / 100.f : 0.f;
			// 🔴 v56: **慣性が混ざらないよう、止まってから押す。**
			//   AutoPilot を切った直後はまだ bot の速度が残っており、
			//   そのまま 1.5s 後を測ると「減衰した bot の速度」を
			//   自分の入力の成果として読んでしまう（実際に 5.0 m/s を ✅ と報告しかけた）。
			if (!bWasdArmed)
			{
				if (SpNow < 0.5f)
				{
					bWasdArmed = true;
					RigWasdT = 0.f;
					UE_LOG(LogTemp, Warning,
					       TEXT("[SHELL-RIG] 静止を確認（%.2f m/s）→ ここから W を実入力"), SpNow);
				}
				else
				{
					RigWasdT = 0.f;   // 止まるまで測り始めない
				}
			}
			else
			{
				RigWasdT += Dt;
				// 実入力の入口で**押し続ける**（1 回では PlayerInput が毎フレーム更新して消える）
				if (WPC)
				{
					WPC->InputKey(FInputKeyParams(EKeys::W, IE_Pressed, 1.0, false));
				}
				if (RigWasdT >= 1.5f)
				{
					if (WPC)
					{
						WPC->InputKey(FInputKeyParams(EKeys::W, IE_Released, 0.0, false));
					}
					UE_LOG(LogTemp, Warning,
					       TEXT("[FEAT] v56 シェル通過後の移動入力: 静止から 1.5s で %.1f m/s %s"
					            "（AutoPilot 0・実入力・慣性なし = 自分の W だけの結果）"),
					       SpNow, SpNow > 1.f ? TEXT("✅ 走れる")
					                          : TEXT("🔴 WASD 死亡（不具合54 型の再来）"));
					RigWasdT = -1.f;
					RigPhase = -1;
					bRigDone = true;
				}
			}
		}
	}
}

// 🔴 各画面のボタンを実クリック相当（Slate フォーカス窃取込み）で叩き、
//    最後に試合へ入る。以後 [FOCUS] 番犬が 1 度も鳴かなければ「全画面が返している」の証明。
void AXGearShell::RigClickAllScreens()
{
	if (State == EXGearShellState::Match)
	{
		// 🔴 到達しただけでは「WASD が生きている」の証明にならない。
		//   v48.1 と同じ流儀で **Slate の実ルーティング**に W を流し、1.5s 後の速度を測る。
		if (RigPhase >= 0)
		{
				if (RigWasdT < 0.f)
				{
					RigWasdT = 0.f;
					// 🔴 v56: **AutoPilot を切ってから測る。**
					//   v54 の「9.8 m/s ✅ 走れる」は **bot AI が動かしていただけ**で、
					//   合成キーは一度も効いていなかった（AutoPilot 0 にすると 0.2 m/s = 🔴）。
					//   計器が自分の入力ではなく**別の駆動源**を測っていた典型。
					if (GEngine)
					{
						GEngine->Exec(GetWorld(), TEXT("xgear.AutoPilot 0"));
					}
					UE_LOG(LogTemp, Warning,
					       TEXT("[SHELL-RIG] MATCH 到達 → AutoPilot 0 にして W を実入力"
					            "（v54 は bot に動かされていた）。1.5s 後の速度で判定"));
				}
		}
		return;
	}
	if (UXGearShellScreen* S = Screen)
	{
		const int32 Adv = S->RigAdvanceButton();
		if (Adv < 0)
		{
			// この画面は自分で進む（LOBBY の着席待ち）。押さずに待つ。
			++RigPhase;
			return;
		}
		if (S->ButtonCount() > Adv)
		{
			UE_LOG(LogTemp, Warning, TEXT("[SHELL-RIG] %s の前進ボタン%d を実クリック"),
			       StateName(State), Adv);
			S->RigClick(Adv);
			++RigPhase;
			return;
		}
	}
	// 画面が無い状態（GEAR_SELECT 等）は前進を待つ
	++RigPhase;
	if (RigPhase > 40)
	{
		UE_LOG(LogTemp, Error, TEXT("[SHELL-RIG] 🔴 40 手で MATCH に到達しない（状態=%s）"),
		       StateName(State));
		RigPhase = -1;
	}
}

void AXGearShell::EndPlay(const EEndPlayReason::Type R)
{
	HideScreen();
	Super::EndPlay(R);
}

// ---------------------------------------------------------------- 画面からのコールバック
void AXGearShell::RequestStart()    { Transition(EXGearShellState::ModeSelect, TEXT("START")); }
void AXGearShell::RequestSettings() { Transition(EXGearShellState::Settings, TEXT("SETTINGS")); }
// 🔴 v196 §2（Ric 裁定）: PRACTICE は**ステージ選択画面**へ。部屋へは選んだステージからしか入らない。
void AXGearShell::RequestPractice() { Transition(EXGearShellState::StageSelect, TEXT("PRACTICE")); }

bool AXGearShell::IsCanonMap() const
{
	return XGearIsCurrentMap(GetWorld(), XGearCanonMapPath);
}

// 🔴 v196 §2: 入室 = ここだけ。観測量は**入室したステージ名**（クリック回数ではない / §5.31）。
void AXGearShell::EnterPracticeStage(const FXGearStageRow& Row, const TCHAR* Why)
{
	UE_LOG(LogTemp, Warning, TEXT("[PRAC-STAGE] 入室 **%s**（key=%s / map=%s / %s）"),
	       *Row.Name, *Row.Key, *Row.Path, Why);
	// ══════ 🔴 v197 §1: 明るさの既定は登録簿（light 列）から / CFG で上書き。入室のたびに書く ══════
	//   cvar はプロセス寿命なので、明るい旧ステージから F-2 へ戻ったら F-2 の既定（0）へ戻す = 「F-2 / F-1 は既定のまま」。
	{
		const float Want = (GXGearPracStageLightT >= 0.f) ? GXGearPracStageLightT
		                 : (Row.LightT >= 0.f ? Row.LightT : 0.f);
		if (GEngine)
		{
			GEngine->Exec(GetWorld(), *FString::Printf(TEXT("xgear.PracticeT %.0f"), Want));
		}
		extern float XGearPracticeLightT();
		UE_LOG(LogTemp, Warning,
		       TEXT("[PRAC-LIGHT] 入室 **%s**: xgear.PracticeT=%.0f（登録簿 light=%s / CFG xgear.PracStageLightT=%.0f = %s）｜ 読み戻し %.0f"),
		       *Row.Name, Want,
		       Row.LightT >= 0.f ? *FString::Printf(TEXT("%.0f"), Row.LightT) : TEXT("無し=0"),
		       GXGearPracStageLightT,
		       GXGearPracStageLightT >= 0.f ? TEXT("CFG が勝つ") : TEXT("登録簿に従う"),
		       XGearPracticeLightT());
	}
	PracCamLogT = 0.f;   // 🔴 v197 §1 census: 入室 1s / 3s 後にカメラを測る（[PRAC-CAM]）
	PracCamLogN = 0;
	Transition(EXGearShellState::Practice, TEXT("ステージ選択"));
}

void AXGearShell::RequestStage(int32 Idx)
{
	const TArray<FXGearStageRow> Rows = XGearStagesShown();
	if (!Rows.IsValidIndex(Idx))
	{
		UE_LOG(LogTemp, Error, TEXT("[STAGE-SELECT] 🔴 添字 %d は一覧（%d 件）の外"), Idx, Rows.Num());
		return;
	}
	const FXGearStageRow& Rw = Rows[Idx];
	const bool bHave = FPackageName::DoesPackageExist(Rw.Path);
	UE_LOG(LogTemp, Warning, TEXT("[STAGE-SELECT] 選択 #%d **%s**（key=%s / map=%s / %s）"),
	       Idx + 1, *Rw.Name, *Rw.Key, *Rw.Path, bHave ? TEXT("マップあり") : TEXT("🔴 未配置 = 入室しない"));
	if (!bHave)
	{
		return;   // 画面にも [未配置] と出している（docs/68 §3.4 = 無いものは無いと表示する）
	}
	UWorld* W = GetWorld();
	if (XGearIsCurrentMap(W, Rw.Path))
	{
		EnterPracticeStage(Rw, TEXT("現在のマップ = 再読込なし"));
		return;
	}
	// 別のマップ = 再読込。到着した世界の初回 Tick（bArmed）で EnterPracticeStage（同じ 1 箇所）を通る。
	GXGearPracStagePendingKey = Rw.Key;
	GXGearPracStageOpened = (Rw.Path != XGearCanonMapPath);
	// 🔴 C-2: GameMode は登録簿の 7 列目から（空 = 従来どおり F1 = どのステージでも同じ部屋の機構が立つ）。
	//   CORE CONQUEST の行は自分の GameMode を指す = PRISMFALL の規則が走らない世界として開く。
	const FString GameOpt = Rw.Game.IsEmpty() ? FString(XGearPracGameModeOpt)
	                                          : FString::Printf(TEXT("game=%s"), *Rw.Game);
	UE_LOG(LogTemp, Warning,
	       TEXT("[STAGE-SELECT] %s へ再読込（?%s = %s）→ 到着後に入室"),
	       *Rw.Path, *GameOpt,
	       Rw.Game.IsEmpty() ? TEXT("どのステージでも同じ部屋の機構が立つ") : TEXT("登録簿の GameMode の列"));
	UGameplayStatics::OpenLevel(W, FName(*Rw.Path), true, GameOpt);
}
// 🔴 v181 / docs/68 §0b.1: タイトルから**直接** INSPECT へ（試合にも確認部屋にも入らない）
void AXGearShell::RequestInspect() { Transition(EXGearShellState::Inspect, TEXT("INSPECT")); }
// 🔴 v181: 「いま INSPECT か」を引く唯一の口（状態を 2 箇所に持たない / §5.28）
bool XGearInspectLive(const UWorld* W)
{
	if (!W) { return false; }
	for (TActorIterator<AXGearShell> It(const_cast<UWorld*>(W)); It; ++It)
	{
		return It->IsInspectLive();
	}
	return false;
}

void AXGearShell::RequestQuit()
{
	UE_LOG(LogTemp, Warning, TEXT("[SHELL] QUIT（終了要求）"));
	if (APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr)
	{
		UKismetSystemLibrary::QuitGame(GetWorld(), PC, EQuitPreference::Quit, false);
	}
}

void AXGearShell::RequestMode(int32 Idx)
{
	const TArray<FXGearModeDef>& M = Modes();
	if (!M.IsValidIndex(Idx) || !M[Idx].bAvailable)
	{
		UE_LOG(LogTemp, Log, TEXT("[SHELL] モード %d は未実装（COMING SOON）— 遷移しない"), Idx);
		return;
	}
	ModeIdx = Idx;
	if (FCString::Strcmp(M[Idx].Id, TEXT("CORE_CONQUEST")) == 0) { RequestCCMatch(TEXT("モード選択")); return; }   // 🔴 段 6: CC は自分の盤面へ（LOBBY と機体選択は PRISMFALL の物）
	Transition(EXGearShellState::Lobby, TEXT("モード選択"));
}

void AXGearShell::RequestBack()
{
	switch (State)
	{
	case EXGearShellState::ModeSelect: Transition(EXGearShellState::Title, TEXT("Esc")); break;
	case EXGearShellState::Lobby:      Transition(EXGearShellState::ModeSelect, TEXT("Esc（キャンセル）")); break;
	case EXGearShellState::Settings:   Transition(EXGearShellState::Title, TEXT("Esc")); break;
	case EXGearShellState::Result:     Transition(EXGearShellState::Title, TEXT("Esc")); break;
	case EXGearShellState::GearSelect: Transition(EXGearShellState::Lobby, TEXT("Esc")); break;
	// 🔴 v123 / docs/66 §2 → v196 §2: 確認部屋は **Esc でステージ選択画面へ戻る**（試合には入っていない）。
	case EXGearShellState::Practice:
		// 🔴 Ric 2026-11-24（指示 7・9）: CC の入口（xgear.CCFront 1）で CC の盤面の確認部屋に居る = Esc で CC のタイトルへ（今の盤面を読み直す = 保留の鍵は入室で消えている）。
		//    PRISMFALL のステージ選択・TITLE を出さない（前は Esc → ステージ選択 → Esc → XGear_F2 を読み直して PRISMFALL の TITLE だった）
		if (GXGearCCFrontSession && XGearCCFlow::Front() && GetWorld() && GetWorld()->GetName().StartsWith(TEXT("XGear_CC")))
		{
			ReloadToMap(GetWorld()->GetName(), TEXT(""), false, TEXT("Esc（確認部屋を出る → CC のタイトルへ）"));
			break;
		}
		Transition(EXGearShellState::StageSelect, TEXT("Esc（確認部屋を出る → ステージ選択へ）")); break;
	// 🔴 v196 §2: 選択画面の Esc = TITLE。非正典マップに居るなら**正典（XGear_F2）へ戻してから** TITLE
	//   （F1 の TITLE から START すると非正典の試合に入る = 不具合57 の型を作らない）。
	case EXGearShellState::StageSelect:
		if (IsCanonMap()) { Transition(EXGearShellState::Title, TEXT("Esc（ステージ選択を出る）")); }
		else { ReloadToMap(XGearCanonMapPath, TEXT(""), false, TEXT("Esc（ステージ選択を出る・正典マップへ戻す）")); }
		break;
	case EXGearShellState::Inspect:    Transition(EXGearShellState::Title, TEXT("Esc（INSPECT を出る）")); break;
	default: break;   // TITLE / MATCH では何もしない（MATCH は §0a で触らない）
	}
}

void AXGearShell::NotifyMatchEnded()
{
	Transition(EXGearShellState::Result, TEXT("試合終了（6:00）"));
}

// 🔴 「もう一度」= **レベルの再読込**。
//   実測（v54 §4 probe）で、単に LOBBY へ戻すと 2 回目の MATCH は
//   `bFinalized` のまま = **セッション時計が 20.0 で止まった死んだ試合**に入った。
//   遷移ログは正常に見えるのに中身が死んでいる = 本作が何度も踏んだ silent pass の形。
//
//   直し方の選択:
//     ✅ 採用 = レベル再読込。試合の規則には**一切触らない**（既存の BeginPlay 経路を
//        もう一度走らせるだけ = 起動時と同じ道）。シェルの責務は「いつ試合が始まるか」であって
//        「試合とは何か」ではない（§0a）。
//     ❌ 却下 = その場でセッションを初期化する案。スコア・PE 生態・王・巣・bot の
//        リセットを書くことになり、**不可侵領域そのもの**に手を入れる。
void AXGearShell::ReloadForNextMatch(bool bToLobby, const TCHAR* Why)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	ReloadToMap(W->GetName(), TEXT(""), bToLobby, Why);
}

// 🔴 v196: 再読込の 1 本化（もう一度 / タイトルへ / ステージ選択の Esc）。
void AXGearShell::ReloadToMap(const FString& MapPath, const FString& Options, bool bToLobby, const TCHAR* Why)
{
	UWorld* W = GetWorld();
	if (!W) { return; }
	GXGearShellRematchPending = bToLobby;
	if (MapPath == XGearCanonMapPath || Options.IsEmpty())
	{
		GXGearPracStageOpened = false;   // 正典（または現在のマップ）へ戻る = 非正典の意図は終わる
	}
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHELL] %s → レベル再読込（%s%s%s）→ 再開は %s。"
	            "試合の規則には触らず、起動時と同じ道を走らせる"),
	       Why, *MapPath, Options.IsEmpty() ? TEXT("") : TEXT(" ?"), *Options,
	       bToLobby ? TEXT("LOBBY") : TEXT("TITLE"));
	UGameplayStatics::OpenLevel(W, FName(*MapPath), true, Options);
}

void AXGearShell::RequestRematch() { ReloadForNextMatch(true, TEXT("もう一度")); }

// 🔴 「タイトルへ」も再読込が要る。**同じ欠陥が両方のボタンにある**:
//   終わった試合は bFinalized のままなので、TITLE から START し直しても
//   時計の止まった死んだ試合に入る（もう一度 で実測した型と同一）。
void AXGearShell::RequestToTitle() { ReloadForNextMatch(false, TEXT("タイトルへ")); }

// 🔴 段 6（CORE CONQUEST の導線）: 盤面 B を CC の GameMode で読む → 到着したシェルは MATCH へ（ロール選択・リザルトは CC の画面）
void AXGearShell::RequestCCMatch(const TCHAR* Why)
{
	const FXGearStageRow* Rw = XGearStages().FindByPredicate([](const FXGearStageRow& Q) { return Q.Key == TEXT("XGear_CCK_HaloB"); });
	if (!Rw || !FPackageName::DoesPackageExist(Rw->Path))
	{
		UE_LOG(LogTemp, Error, TEXT("[SHELL] 🔴 CORE CONQUEST の盤面 B（XGear_CCK_HaloB）が登録簿に無い・またはマップが無い = 遷移しない"));
		return;
	}
	GXGearCCMatchPending = true;
	GXGearPracStageOpened = true;   // 正典でないマップ
	const FString GameOpt = Rw->Game.IsEmpty() ? FString(XGearPracGameModeOpt) : FString::Printf(TEXT("game=%s"), *Rw->Game);
	UE_LOG(LogTemp, Warning, TEXT("[SHELL] CORE CONQUEST の試合へ（%s）→ %s を ?%s で読む → 到着後は MATCH（ロール選択は CC の画面）"), Why, *Rw->Path, *GameOpt);
	UGameplayStatics::OpenLevel(GetWorld(), FName(*Rw->Path), true, GameOpt);
}

void AXGearShell::RequestToCanonTitle(const TCHAR* Why) { ReloadToMap(XGearCanonMapPath, TEXT(""), false, Why); }
