#include "XGearPlatform.h"
#include "XGearCCProbe.h"   // 🔴 DIST1: 旗 XGEAR_WITH_PROBE（配る版 = 0 = 道具の起動の引数を外す）

#include "HAL/IConsoleManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/FileManager.h"

// 🔴 このファイルは**具象実装が現れてよい唯一の場所**（docs/53 §4 の grep 検証の対象外にする）。
//    Steam を載せる日は、ここの 3 つの `Get*()` が返す実体を差し替えるだけで済む。

// ---------------------------------------------------------------- 疑似マッチの bot 名簿
// LOBBY を「本物のマッチメイキングに見える」ようにするための名前（docs/53 §3c）。
// 後で実プレイヤーに変わっても**画面側は変更不要**、が §2b の設計意図。
static const TCHAR* GBotNames[] = {
	TEXT("VESPER"), TEXT("KLIO"), TEXT("NOX"), TEXT("HARROW"),
	TEXT("SABLE"), TEXT("ORRERY"), TEXT("QUILL"), TEXT("MIRE"),
	TEXT("ASHEN"), TEXT("TALON"), TEXT("VYRE"), TEXT("CINDER"),
};

// ---------------------------------------------------------------- §2a ローカル実装
class FXGearLocalPlatform final : public IXGearPlatform
{
public:
	virtual FString GetLocalPlayerName() const override { return XGearSettings().PlayerName; }
	virtual FString GetLocalPlayerAvatarId() const override { return TEXT("AVATAR_DEFAULT"); }

	virtual void UnlockAchievement(const TCHAR* Id) override
	{
		if (Unlocked.Contains(Id))
		{
			return;   // 実績は一度きり（Steam の挙動に合わせておく = 差し替え時に驚かない）
		}
		Unlocked.Add(Id);
		UE_LOG(LogTemp, Warning, TEXT("[PLATFORM] 実績解除 %s（backend=%s / 現在は no-op）"),
		       Id, BackendName());
	}

	virtual void SubmitStat(const TCHAR* Id, float Value) override
	{
		UE_LOG(LogTemp, Warning, TEXT("[PLATFORM] 統計 %s = %.2f（backend=%s / 現在は no-op）"),
		       Id, Value, BackendName());
	}

	virtual void SetRichPresence(const TCHAR* Key, const TCHAR* Value) override
	{
		UE_LOG(LogTemp, Log, TEXT("[PLATFORM] プレゼンス %s=%s（backend=%s / 現在は no-op）"),
		       Key, Value, BackendName());
	}

	// §2d: 現在は常に false。Steam 実装では `SteamUtils()->IsOverlayEnabled()` 等に差し替わる。
	//   呼ぶ側は**今から**「true なら入力を握らない」で書いておく（後から書き足さない）。
	virtual bool IsOverlayActive() const override { return false; }
	virtual const TCHAR* BackendName() const override { return TEXT("LOCAL"); }

private:
	TSet<FString> Unlocked;
};

// ---------------------------------------------------------------- §2b ローカル（疑似）マッチ
class FXGearLocalSession final : public IXGearSession
{
public:
	virtual void RequestMatch(const TCHAR* ModeId) override
	{
		Mode = ModeId;
		Roster.Reset();
		bSearching = true;
		SeatT = 0.f;
		NextSeatAt = 0.35f;
		// 自分は最初から着席している（自分の枠は強調 = docs/53 §3c）
		FXGearRosterEntry Me;
		Me.Name = XGearPlatform().GetLocalPlayerName();
		Me.AvatarId = XGearPlatform().GetLocalPlayerAvatarId();
		Me.bLocal = true;
		Me.bReady = true;
		Roster.Add(Me);
		UE_LOG(LogTemp, Warning,
		       TEXT("[SESSION] マッチ要求 mode=%s（backend=%s / 疑似マッチ = bot 充填 %d 人）"),
		       ModeId, BackendName(), Desired);
	}

	virtual void CancelMatch() override
	{
		bSearching = false;
		Roster.Reset();
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] マッチ取消（backend=%s）"), BackendName());
	}

	virtual void StartMatch() override
	{
		bSearching = false;
		UE_LOG(LogTemp, Warning, TEXT("[SESSION] マッチ開始 roster=%d/%d（backend=%s）"),
		       Roster.Num(), Desired, BackendName());
	}

	// 「1 人ずつ枠に入る（0.4〜0.9s 間隔）」= docs/53 §3c の演出。実装は疑似だが、
	//   Steam ロビーでも「参加通知が来るたびに 1 席増える」で同じ形になる。
	virtual void TickSession(float Dt) override
	{
		if (!bSearching || Roster.Num() >= Desired)
		{
			return;
		}
		SeatT += Dt;
		if (SeatT < NextSeatAt)
		{
			return;
		}
		SeatT = 0.f;
		NextSeatAt = FMath::FRandRange(0.40f, 0.90f);
		FXGearRosterEntry E;
		const int32 Idx = (Roster.Num() - 1) % UE_ARRAY_COUNT(GBotNames);
		E.Name = GBotNames[Idx];
		E.AvatarId = TEXT("AVATAR_DEFAULT");
		E.bReady = true;
		Roster.Add(E);
		UE_LOG(LogTemp, Log, TEXT("[SESSION] 着席 %s（%d/%d）"), *E.Name, Roster.Num(), Desired);
		if (Roster.Num() >= Desired)
		{
			bSearching = false;
			UE_LOG(LogTemp, Warning, TEXT("[SESSION] MATCH FOUND（%d/%d 充足）"), Roster.Num(), Desired);
		}
	}

	virtual const TArray<FXGearRosterEntry>& GetRoster() const override { return Roster; }
	virtual int32 DesiredPlayers() const override { return Desired; }
	virtual bool IsSearching() const override { return bSearching; }
	virtual const TCHAR* BackendName() const override { return TEXT("LOCAL"); }

private:
	TArray<FXGearRosterEntry> Roster;
	FString Mode;
	bool bSearching = false;
	float SeatT = 0.f;
	float NextSeatAt = 0.5f;
	// 7 = F-1 の実プレイ人数（bot 6 + 自分）。試合側の値は触らない（§0a）ので定数で持つ。
	static constexpr int32 Desired = 7;
};

// ---------------------------------------------------------------- §2c ローカル設定ストア
// 🔴 段 6: 置き場の決め方（試しのラン = 指定のファイル / 自動のラン = Saved/XGearSettings_auto.txt / Ric = Saved/XGearSettings.txt）
// 🔴 DIST1 [配る版で外した起動の引数] -XGearNoSavedSettings・-XGearSettingsFile=・-XGearColorRoll（道具のラン = 手元の設定を触らない・前の走行・色を引かない）は
//    配る版（旗 XGEAR_WITH_PROBE = 0）では読まない = 配る版はいつも製品の枝（保存した設定・新しい走行・色を引く）。開発の版・測る版は今のまま。
#if XGEAR_WITH_PROBE
static FString XGearSettingsFileOverride()
{
	FString P;
	return (FParse::Value(FCommandLine::Get(), TEXT("XGearSettingsFile="), P) && !P.IsEmpty()) ? P : FString();
}
bool XGearSettingsAutoRun() { return FParse::Param(FCommandLine::Get(), TEXT("XGearNoSavedSettings")) && XGearSettingsFileOverride().IsEmpty(); }
#else
static FString XGearSettingsFileOverride() { return FString(); }
bool XGearSettingsAutoRun() { return false; }
#endif
static FString XGearSettingsAutoPath() { return FPaths::ProjectSavedDir() / TEXT("XGearSettings_auto.txt"); }

class FXGearLocalSettingsStore final : public IXGearSettingsStore
{
	// 🔴 保存形式は **key=value の素のテキスト**。JSON にしないのは、
	//   ① 設定が 4 項目しかない ② Json モジュール依存を足すと Build.cs が動く
	//   ③ **形式は §2c の関心事ではない**（関心事は「保存先の決め方を抽象の向こうに置く」こと）
	//   から。Steam Cloud 実装でも同じ文字列をそのまま置けばよい。
public:
	virtual bool Load(FXGearSettings& Out) override
	{
		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path()))
		{
			return false;
		}
		TArray<FString> Lines;
		Text.ParseIntoArrayLines(Lines);
		for (const FString& L : Lines)
		{
			FString K, V;
			if (!L.Split(TEXT("="), &K, &V))
			{
				continue;
			}
			K = K.TrimStartAndEnd();
			V = V.TrimStartAndEnd();
			if (K == TEXT("playerName")) { Out.PlayerName = V; }
			else if (K == TEXT("masterVolume")) { Out.MasterVolume = FCString::Atof(*V); }
			else if (K == TEXT("qualityPreset")) { Out.QualityPreset = FCString::Atoi(*V); }
			else if (K == TEXT("borderless")) { Out.bBorderless = (FCString::Atoi(*V) != 0); }
			else if (K == TEXT("aimSens")) { Out.AimSens = FCString::Atof(*V); }
			else if (K == TEXT("freeLookSens")) { Out.FreeLookSens = FCString::Atof(*V); }
			else if (K == TEXT("freeLookToggle")) { Out.FreeLookToggle = FCString::Atoi(*V); }
			else if (K == TEXT("freeLookReturn")) { Out.FreeLookReturn = FCString::Atoi(*V); }
			else if (K == TEXT("sfxVolume")) { Out.SfxVolume = FCString::Atof(*V); }
			else if (K == TEXT("cueVolume")) { Out.CueVolume = FCString::Atof(*V); }
			else if (K == TEXT("shakeAmount")) { Out.ShakeAmount = FMath::Clamp(FCString::Atof(*V), 0.f, 1.f); }
			else if (K == TEXT("botLevelAlly")) { Out.BotLevelAlly = FMath::Clamp(FCString::Atoi(*V), 0, 2); }
			else if (K == TEXT("botLevelFoe")) { Out.BotLevelFoe = FMath::Clamp(FCString::Atoi(*V), 0, 2); }
		}
		return true;
	}

	virtual bool Save(const FXGearSettings& In) override
	{
		const FString NL = TEXT("\n");
		const FString Text =
			TEXT("playerName=") + In.PlayerName + NL
			+ FString::Printf(TEXT("masterVolume=%.3f"), In.MasterVolume) + NL
			+ FString::Printf(TEXT("qualityPreset=%d"), In.QualityPreset) + NL
			+ FString::Printf(TEXT("borderless=%d"), In.bBorderless ? 1 : 0) + NL
			+ FString::Printf(TEXT("aimSens=%.4f"), In.AimSens) + NL
			+ FString::Printf(TEXT("freeLookSens=%.4f"), In.FreeLookSens) + NL
			+ FString::Printf(TEXT("freeLookToggle=%d"), In.FreeLookToggle) + NL
			+ FString::Printf(TEXT("freeLookReturn=%d"), In.FreeLookReturn) + NL
			+ FString::Printf(TEXT("sfxVolume=%.3f"), In.SfxVolume) + NL
			+ FString::Printf(TEXT("cueVolume=%.3f"), In.CueVolume) + NL
			+ FString::Printf(TEXT("shakeAmount=%.3f"), In.ShakeAmount) + NL
			+ FString::Printf(TEXT("botLevelAlly=%d"), In.BotLevelAlly) + NL
			+ FString::Printf(TEXT("botLevelFoe=%d"), In.BotLevelFoe) + NL;
		return FFileHelper::SaveStringToFile(Text, *Path());
	}

	virtual FString DescribeLocation() const override
	{
		return FString::Printf(TEXT("ローカル: %s"), *Path());
	}

private:
	// 🔴 保存先の決定はこの 1 関数に閉じている。Steam Cloud 実装はここを差し替えるだけ。
	static FString Path()
	{
		const FString O = XGearSettingsFileOverride();
		if (!O.IsEmpty()) { return O; }
		return XGearSettingsAutoRun() ? XGearSettingsAutoPath() : FPaths::ProjectSavedDir() / TEXT("XGearSettings.txt");
	}
};

// ---------------------------------------------------------------- 実体とアクセサ
static FXGearLocalPlatform GPlatformImpl;
static FXGearLocalSession GSessionImpl;
static FXGearLocalSettingsStore GStoreImpl;
static FXGearSettings GSettings;
static bool GSettingsLoaded = false;

IXGearPlatform& XGearPlatform() { return GPlatformImpl; }
IXGearSession& XGearSession() { return GSessionImpl; }
IXGearSettingsStore& XGearSettingsStore() { return GStoreImpl; }

FXGearSettings& XGearSettings()
{
	if (!GSettingsLoaded)
	{
		GSettingsLoaded = true;
		if (XGearSettingsAutoRun()) { IFileManager::Get().Delete(*XGearSettingsAutoPath(), false, true, true); }   // 🔴 段 6: 自動のランは既定から始める（前のランの書き残しを読まない）
		const bool bOk = GStoreImpl.Load(GSettings);
		UE_LOG(LogTemp, Warning, TEXT("[PLATFORM] 設定 %s（%s）: name=%s vol=%.2f 画質=%d 枠なし=%d"),
		       bOk ? TEXT("読込") : TEXT("既定を使用"), *GStoreImpl.DescribeLocation(),
		       *GSettings.PlayerName, GSettings.MasterVolume, GSettings.QualityPreset,
		       GSettings.bBorderless ? 1 : 0);
		UE_LOG(LogTemp, Warning, TEXT("[PLATFORM] 設定（CC・段 6）: 照準 %.4f 自由 %.4f 方式 %d 戻り方 %d 効果 %.2f 知らせ %.2f ｜ %s"),
		       GSettings.AimSens, GSettings.FreeLookSens, GSettings.FreeLookToggle, GSettings.FreeLookReturn, GSettings.SfxVolume, GSettings.CueVolume,
		       !XGearSettingsFileOverride().IsEmpty() ? TEXT("試しのラン = 指定のファイル") : (XGearSettingsAutoRun() ? TEXT("自動のラン = Ric の設定を読まない") : TEXT("Ric の設定")));
	}
	return GSettings;
}

void XGearSaveSettings()
{
	const bool bOk = GStoreImpl.Save(XGearSettings());
	UE_LOG(LogTemp, Warning, TEXT("[PLATFORM] 設定 保存 %s（%s）"),
	       bOk ? TEXT("OK") : TEXT("🔴 失敗"), *GStoreImpl.DescribeLocation());
}

void XGearSettingsRoundTripCheck()
{
	IXGearSettingsStore& Store = XGearSettingsStore();
	// 現在値を書き出し、**別の入れ物へ**読み戻して一致を見る。
	// 同じ変数に読み戻すと「何もしなくても一致」= silent pass になるので分ける。
	Store.Save(XGearSettings());
	FXGearSettings Back;
	const bool bLoaded = Store.Load(Back);
	const FXGearSettings& Cur = XGearSettings();
	const bool bSame = bLoaded
		&& Back.PlayerName == Cur.PlayerName
		&& FMath::IsNearlyEqual(Back.MasterVolume, Cur.MasterVolume, 0.001f)
		&& Back.QualityPreset == Cur.QualityPreset
		&& Back.bBorderless == Cur.bBorderless
		&& FMath::IsNearlyEqual(Back.AimSens, Cur.AimSens, 0.0001f) && FMath::IsNearlyEqual(Back.FreeLookSens, Cur.FreeLookSens, 0.0001f)
		&& Back.FreeLookToggle == Cur.FreeLookToggle && Back.FreeLookReturn == Cur.FreeLookReturn
		&& FMath::IsNearlyEqual(Back.SfxVolume, Cur.SfxVolume, 0.001f) && FMath::IsNearlyEqual(Back.CueVolume, Cur.CueVolume, 0.001f)
		&& Back.BotLevelAlly == Cur.BotLevelAlly && Back.BotLevelFoe == Cur.BotLevelFoe;
	UE_LOG(LogTemp, Warning,
	       TEXT("[FEAT] v54 設定の往復: 保存 → 読み戻し %s（name=%s vol=%.2f quality=%d borderless=%d）"
	            " CC=%.4f/%.4f/%d/%d/%.2f/%.2f bot=%d/%d / 保存先 = %s"),
	       bSame ? TEXT("✅ 一致") : TEXT("🔴 不一致（永続化が壊れている）"),
	       *Back.PlayerName, Back.MasterVolume, Back.QualityPreset, Back.bBorderless ? 1 : 0,
	       Back.AimSens, Back.FreeLookSens, Back.FreeLookToggle, Back.FreeLookReturn, Back.SfxVolume, Back.CueVolume, Back.BotLevelAlly, Back.BotLevelFoe,
	       *Store.DescribeLocation());
}


void IXGearPlatform::LogCatalog()
{
	// docs/53 §4:「実績・統計 ID の一覧をログ出力（後日 Steam へ登録するため）」
	static const TCHAR* Ach[] = {
		XGearAch::FirstCapture, XGearAch::FirstSteal, XGearAch::CaptureXL, XGearAch::CaptureGold,
		XGearAch::ComebackWin, XGearAch::SurviveKing, XGearAch::FirstMatch};
	static const TCHAR* Stat[] = {
		XGearStat::Matches, XGearStat::Captures, XGearStat::Steals, XGearStat::Downs,
		XGearStat::BestScore, XGearStat::BestRank};
	FString A, S;
	for (const TCHAR* X : Ach) { A += FString::Printf(TEXT("%s%s"), A.IsEmpty() ? TEXT("") : TEXT(" "), X); }
	for (const TCHAR* X : Stat) { S += FString::Printf(TEXT("%s%s"), S.IsEmpty() ? TEXT("") : TEXT(" "), X); }
	UE_LOG(LogTemp, Warning,
	       TEXT("[PLATFORM] 実績 %d 件: %s"), (int32)UE_ARRAY_COUNT(Ach), *A);
	UE_LOG(LogTemp, Warning,
	       TEXT("[PLATFORM] 統計 %d 件: %s"), (int32)UE_ARRAY_COUNT(Stat), *S);
	UE_LOG(LogTemp, Warning,
	       TEXT("[PLATFORM] backend=%s / session=%s / 設定=%s"
	            " — Steamworks SDK は未導入（docs/53 §2: インターフェースだけ先に切る）"),
	       XGearPlatform().BackendName(), XGearSession().BackendName(),
	       *XGearSettingsStore().DescribeLocation());
}

// 🔴 DIST1 [配る版で外した計器] -XGearCvarWitness=・-XGearCvarWitnessLate=（口の証人 = 測る用）: 配る版（旗 XGEAR_WITH_PROBE = 0）では関数ごと外す
#if XGEAR_WITH_PROBE
// ════ docs/93 P0-6: 出荷の版で試しの口（ECVF_Cheat）が閉じる証人（起動の引数 -XGearCvarWitness=<ファイル>・既定では何もしない）════
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/StringOutputDevice.h"
#include "Misc/Parse.h"

void XGearCvarWitnessRun()
{
	FString Out;
	if (!FParse::Value(FCommandLine::Get(), TEXT("XGearCvarWitness="), Out) || Out.IsEmpty()) { return; }
	IConsoleManager& CM = IConsoleManager::Get();
	TArray<FString> Cheat, Ctrl = { TEXT("xgear.CCTrail"), TEXT("xgear.PFTrail") };
	CM.ForEachConsoleObjectThatStartsWith(FConsoleObjectVisitor::CreateLambda([&](const TCHAR* Name, IConsoleObject* Obj)
	{
		if (Obj && Obj->AsVariable() && Obj->TestFlags(ECVF_Cheat)) { Cheat.Add(Name); }
	}), TEXT("xgear."));
	Cheat.Sort();
	auto Try = [&](const FString& Name, FString& Line) -> int32   // 1 = 変わった / 0 = 変わらない / -1 = 口が無い
	{
		IConsoleVariable* V = CM.FindConsoleVariable(*Name);
		if (!V) { Line = Name + TEXT(" MISSING"); return -1; }
		const FString Before = V->GetString();
		const FString Want = FString::Printf(TEXT("%d"), FCString::Atoi(*Before) + 1);
		FStringOutputDevice Ar;
		CM.ProcessUserConsoleInput(*FString::Printf(TEXT("%s %s"), *Name, *Want), Ar, nullptr);
		const FString After = V->GetString();
		const bool bChanged = (After != Before);
		if (bChanged) { FStringOutputDevice Ar2; CM.ProcessUserConsoleInput(*FString::Printf(TEXT("%s %s"), *Name, *Before), Ar2, nullptr); }
		Line = FString::Printf(TEXT("%s before=%s want=%s after=%s %s enabled=%d"), *Name, *Before, *Want, *After, bChanged ? TEXT("CHANGED") : TEXT("unchanged"), V->IsEnabled() ? 1 : 0);
		return bChanged ? 1 : 0;
	};
	FString Text;
	int32 NCheatChanged = 0, NCtrlChanged = 0;
	for (const FString& N : Cheat) { FString L; if (Try(N, L) == 1) { ++NCheatChanged; } Text += TEXT("cheat ") + L + TEXT("\n"); }
	for (const FString& N : Ctrl) { FString L; if (Try(N, L) == 1) { ++NCtrlChanged; } Text += TEXT("ctrl  ") + L + TEXT("\n"); }
#if UE_BUILD_SHIPPING
	const TCHAR* Cfg = TEXT("Shipping");
#elif UE_BUILD_TEST
	const TCHAR* Cfg = TEXT("Test");
#elif UE_BUILD_DEVELOPMENT
	const TCHAR* Cfg = TEXT("Development");
#else
	const TCHAR* Cfg = TEXT("Debug");
#endif
	const FString Head = FString::Printf(TEXT("[CVAR-WITNESS] config=%s editor=%d disable_cheat_cvars=%d | cheat cvars %d changed %d | control cvars %d changed %d\n"),
	                                     Cfg, WITH_EDITOR ? 1 : 0, DISABLE_CHEAT_CVARS ? 1 : 0, Cheat.Num(), NCheatChanged, Ctrl.Num(), NCtrlChanged);
	FFileHelper::SaveStringToFile(Head + Text, *Out, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	UE_LOG(LogTemp, Warning, TEXT("%s"), *Head);
	FPlatformMisc::RequestExit(false);
}

// ════ 🔴 2026-11-25（監査役の「判断できない」= 出荷の版で撮るリグが退けられる証拠）: -ExecCmds の道の証人 ════
//    起動の引数 -XGearCvarWitnessLate=<ファイル>（既定では何もしない）。試合の世界が始まって 4 秒の後に、-ExecCmds= に書いた口の「置きたい値」と「今の値」・
//    xgear.* の cheat の口の数を書いて終わる。対照 = cheat でない口（例 xgear.CCShotEvery）を同じ -ExecCmds に入れる = その口が変われば -ExecCmds は走った
#include "Containers/Ticker.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
void XGearCvarWitnessLateRun()
{
	FString Out;
	if (!FParse::Value(FCommandLine::Get(), TEXT("XGearCvarWitnessLate="), Out) || Out.IsEmpty()) { return; }
	const double T0 = FPlatformTime::Seconds();
	FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Out, T0](float) -> bool
	{
		UWorld* Wd = nullptr;
		if (GEngine)
		{
			for (const FWorldContext& C : GEngine->GetWorldContexts())
			{
				UWorld* X = C.World();
				if (X && (C.WorldType == EWorldType::Game || C.WorldType == EWorldType::PIE) && X->HasBegunPlay()) { Wd = X; }
			}
		}
		const double El = FPlatformTime::Seconds() - T0;
		if ((!Wd || Wd->GetRealTimeSeconds() < 4.0) && El < 120.0) { return true; }   // まだ = 次の刻みで見る
		IConsoleManager& CM = IConsoleManager::Get();
		FString Cmds;
		FParse::Value(FCommandLine::Get(), TEXT("ExecCmds="), Cmds, false);
		TArray<FString> Parts;
		Cmds.ParseIntoArray(Parts, TEXT(","), true);
		FString Text;
		int32 NCheatWant = 0, NCheatApplied = 0, NCtrlWant = 0, NCtrlApplied = 0;
		for (FString Pt : Parts)
		{
			Pt.TrimStartAndEndInline();
			FString N, V;
			if (!Pt.Split(TEXT(" "), &N, &V)) { continue; }
			V.TrimStartAndEndInline();
			IConsoleVariable* Cv = CM.FindConsoleVariable(*N);
			if (!Cv) { Text += FString::Printf(TEXT("%s MISSING\n"), *N); continue; }
			const bool bCheat = Cv->TestFlags(ECVF_Cheat);
			const FString Now = Cv->GetString();
			const bool bApplied = FMath::IsNearlyEqual(FCString::Atof(*Now), FCString::Atof(*V), 1e-4f);
			(bCheat ? NCheatWant : NCtrlWant)++;
			if (bApplied) { (bCheat ? NCheatApplied : NCtrlApplied)++; }
			Text += FString::Printf(TEXT("%s %s want=%s now=%s %s\n"), bCheat ? TEXT("cheat") : TEXT("ctrl "), *N, *V, *Now, bApplied ? TEXT("APPLIED") : TEXT("not-applied"));
		}
#if UE_BUILD_SHIPPING
		const TCHAR* Cfg = TEXT("Shipping");
#elif UE_BUILD_TEST
		const TCHAR* Cfg = TEXT("Test");
#elif UE_BUILD_DEVELOPMENT
		const TCHAR* Cfg = TEXT("Development");
#else
		const TCHAR* Cfg = TEXT("Debug");
#endif
		const FString Head = FString::Printf(TEXT("[CVAR-WITNESS-LATE] config=%s editor=%d disable_cheat_cvars=%d world=%s waited=%.1fs | -ExecCmds の cheat の口 %d のうち効いた %d | 対照（cheat でない口）%d のうち効いた %d | execcmds=\"%s\"\n"),
		                                     Cfg, WITH_EDITOR ? 1 : 0, DISABLE_CHEAT_CVARS ? 1 : 0, Wd ? *Wd->GetMapName() : TEXT("none"), El, NCheatWant, NCheatApplied, NCtrlWant, NCtrlApplied, *Cmds);
		FFileHelper::SaveStringToFile(Head + Text, *Out, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
		UE_LOG(LogTemp, Warning, TEXT("%s"), *Head);
		FPlatformMisc::RequestExit(false);
		return false;
	}));
}
#endif   // XGEAR_WITH_PROBE（口の証人）
