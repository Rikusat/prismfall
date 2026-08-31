#include "XGearShell.h"

#include "Blueprint/UserWidget.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "XGearPawn.h"
#include "XGearPlatform.h"
#include "XGearShellWidgets.h"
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
static int32 GXGearShellGoto = -1;
static FAutoConsoleVariableRef CVarXGearShellGoto(
	TEXT("xgear.ShellGoto"), GXGearShellGoto,
	TEXT("v54: 指定の画面へ直接遷移（1=TITLE 2=MODE_SELECT 3=LOBBY 4=GEAR_SELECT "
	     "5=MATCH 6=RESULT 7=SETTINGS / -1=使わない）。実写と目視確認のため"), ECVF_Cheat);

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
		{TEXT("SURVIVAL_RUSH"), TEXT("SURVIVAL RUSH"),
		 TEXT("光る獲物を狩り、奪い、王の刻を生き残る"), TEXT("7 PLAYERS"), TEXT("6:00"), true},
		{TEXT("TIME_ATTACK"), TEXT("TIME ATTACK"),
		 TEXT("単独走行での最速記録"), TEXT("1 PLAYER"), TEXT("--:--"), false},
		{TEXT("SQUAD"), TEXT("SQUAD"),
		 TEXT("徒党を組んで縄張りを争う"), TEXT("2 x 4"), TEXT("--:--"), false},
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
		//   試合中のリスポーン選択は**現行のまま**なので、ここでは HUD に「試合前選択」を出させる。
		HideScreen();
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
	default:
		break;
	}
}

void AXGearShell::ExitState(EXGearShellState S)
{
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
		if (StateT >= 16.f)
		{
			Transition(EXGearShellState::Match, TEXT("機体選択の制限時間"));
		}
	}
}

// ---------------------------------------------------------------- Tick
void AXGearShell::Tick(float Dt)
{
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
		Transition(EXGearShellState::Title, TEXT("起動"));
	}

	// 実写・目視用の直行（毎 Tick 監視。同じ値のまま置いても Transition が同状態を弾く）
	if (GXGearShellGoto >= 0 && GXGearShellGoto <= 7)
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
		if (bEsc && !bEscLatch)
		{
			RequestBack();
		}
		bEscLatch = bEsc;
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
			RigWasdT += Dt;
			if (RigWasdT >= 1.5f)
			{
				if (FSlateApplication::IsInitialized())
				{
					FKeyEvent KE(EKeys::W, FModifierKeysState(), 0, false, 0x57, 0x11);
					FSlateApplication::Get().ProcessKeyUpEvent(KE);
				}
				float Sp = 0.f;
				if (APlayerController* WPC = GetWorld()->GetFirstPlayerController())
				{
					if (APawn* WP = WPC->GetPawn()) { Sp = WP->GetVelocity().Size2D() / 100.f; }
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[FEAT] v54 シェル通過後の移動入力: 1.5s 後速度 %.1f m/s %s"
				            "（全画面をクリック経路で通過 → 試合。docs/13 §21 の全画面適用）"),
				       Sp, Sp > 1.f ? TEXT("✅ 走れる") : TEXT("🔴 WASD 死亡（不具合54 型の再来）"));
				RigWasdT = -1.f;
				RigPhase = -1;
				bRigDone = true;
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
				if (FSlateApplication::IsInitialized())
				{
					FKeyEvent KE(EKeys::W, FModifierKeysState(), 0, false, 0x57, 0x11);
					FSlateApplication::Get().ProcessKeyDownEvent(KE);
				}
				UE_LOG(LogTemp, Warning,
				       TEXT("[SHELL-RIG] MATCH 到達 → W を合成（Slate 実経路）。1.5s 後の速度で判定"));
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
	GXGearShellRematchPending = bToLobby;
	const FString LevelName = W->GetName();
	UE_LOG(LogTemp, Warning,
	       TEXT("[SHELL] %s → レベル再読込（%s）→ 再開は %s。"
	            "試合の規則には触らず、起動時と同じ道を走らせる"),
	       Why, *LevelName, bToLobby ? TEXT("LOBBY") : TEXT("TITLE"));
	UGameplayStatics::OpenLevel(W, FName(*LevelName));
}

void AXGearShell::RequestRematch() { ReloadForNextMatch(true, TEXT("もう一度")); }

// 🔴 「タイトルへ」も再読込が要る。**同じ欠陥が両方のボタンにある**:
//   終わった試合は bFinalized のままなので、TITLE から START し直しても
//   時計の止まった死んだ試合に入る（もう一度 で実測した型と同一）。
void AXGearShell::RequestToTitle() { ReloadForNextMatch(false, TEXT("タイトルへ")); }
