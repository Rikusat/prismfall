# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-c: CORE CONQUEST の導線（docs/89 §5・§8）
   タイトル → モード（CORE CONQUEST）→ 盤面 B へ着く → ロール選択（1〜5・被らない・人が優先 = 味方の bot が譲る）→ 秒読み 5 秒 → 試合
   → リザルト（勝敗・点の推移・個人の表）→ 1 もう一度（同じロール）/ 2 ロールを変えて / 3 タイトル。試合の途中の Esc =「抜ける？」→ Enter でタイトル。
   🔴 共有のシェル（XGearShell）は最小: モードの行（COMING SOON の SQUAD 枠を CORE CONQUEST へ = PRISMFALL の番号は動かない）・
      CC の試合の意図（保留の旗）・到着で MATCH・「CC の試合へ」「正典のタイトルへ」の口・導線の台本の口（xgear.ShellCCTest）。
   🔴 規則は変えない（得点・時計・相）。秒読み = 規則の PreMatch（xgear.CCPreSec 5）。手元に秒読みの終わりの時刻を配る（GameState::PreEndTime）。
   🔴 キーを読むのは GameMode（親の機械）・描くのは HUD（XGearCCFlow の段を読む = GameMode を読まない）。マウスのクリックは無い（キーだけ = 段 6 の残り）。
   + 導線の台本（xgear.CCFlowRig 1）: ロール選択で 2 秒後に 4（ジャマー）・リザルトで 3 秒後に 3（タイトル）を実キーの口で押す。"""
import io
import json
import os
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


def rep_line(s, prefix, new_line, rel):
    hits = [m for m in re.finditer(r"(?m)^" + re.escape(prefix) + r"[^\n]*\n", s)]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL %s line-prefix expected 1 found %d :: %r" % (rel, len(hits), prefix[:90]))
    m = hits[0]
    return s[:m.start()] + new_line + s[m.end():]


def insert_before_line(s, prefix, block, rel):
    hits = [m for m in re.finditer(r"(?m)^" + re.escape(prefix), s)]
    if len(hits) != 1:
        raise SystemExit("PATCH FAIL %s insert-before expected 1 found %d :: %r" % (rel, len(hits), prefix[:90]))
    i = hits[0].start()
    return s[:i] + block + s[i:]


# ================================================================ シェル（共有 = 最小）
rel = os.path.join(X, "XGearShell.h")
p, crlf, s = load(rel)
s = rep(s, "FString XGearShellPendingStage();\n",
        "FString XGearShellPendingStage();\n"
        "// 🔴 段 6（CORE CONQUEST の導線）: モードの CORE CONQUEST・リザルトの「もう一度」で盤面へ向かっている（着いた世界の GameMode が読む・シェルの到着で消える）\n"
        "bool XGearShellCCMatchPending();\n", rel)
s = rep(s, "	void RequestToTitle();          // RESULT: タイトルへ\n",
        "	void RequestToTitle();          // RESULT: タイトルへ\n"
        "	void RequestCCMatch(const TCHAR* Why);      // 🔴 段 6: CORE CONQUEST の試合へ（盤面 B を読む → 到着で MATCH・ロール選択は CC の画面）\n"
        "	void RequestToCanonTitle(const TCHAR* Why); // 🔴 段 6: 正典のマップ（XGear_F2）を読んで TITLE へ（CC の盤面から戻る）\n", rel)
s = rep(s, "	int32 RigPhase = -1;\n", "	int32 RigPhase = -1;\n	int32 CCTestStep = 0;             // 🔴 段 6: xgear.ShellCCTest（CORE CONQUEST の導線の台本）\n	float CCTestT = 0.f;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearShell.cpp")
p, crlf, s = load(rel)
s = rep(s, "static FString GXGearPracStagePendingKey;\n",
        "static FString GXGearPracStagePendingKey;\n"
        "// 🔴 段 6（CORE CONQUEST の導線）: 盤面 B へ「試合として」向かっている（GameMode が読む・シェルの到着で消す）。台本 = xgear.ShellCCTest\n"
        "static bool GXGearCCMatchPending = false;\n"
        "static bool GXGearShellCCTestDone = false;\n"
        "static float GXGearShellCCTest = 0.f;\n"
        "static FAutoConsoleVariableRef CVarXGearShellCCTest(\n"
        "	TEXT(\"xgear.ShellCCTest\"), GXGearShellCCTest,\n"
        "	TEXT(\"段 6: <秒> に TITLE の START → MODE_SELECT の CORE CONQUEST を実クリック（1 回だけ = 戻ってきたタイトルでは押さない）。CORE CONQUEST の導線の台本\"), ECVF_Cheat);\n", rel)
s = rep(s, "FString XGearShellPendingStage() { return GXGearPracStagePendingKey; }\n",
        "FString XGearShellPendingStage() { return GXGearPracStagePendingKey; }\n"
        "bool XGearShellCCMatchPending() { return GXGearCCMatchPending; }\n", rel)
s = rep(s, "		{TEXT(\"SQUAD\"), TEXT(\"SQUAD\"),\n		 TEXT(\"徒党を組んで縄張りを争う\"), TEXT(\"2 x 4\"), TEXT(\"--:--\"), false},\n",
        "		// 🔴 段 6（docs/89 §8）: CORE CONQUEST（COMING SOON の SQUAD 枠 = 2 × 4 のチーム戦の空き枠を使う = PRISMFALL と TIME ATTACK の番号は動かさない）\n"
        "		{TEXT(\"CORE_CONQUEST\"), TEXT(\"CORE CONQUEST\"),\n		 TEXT(\"コアを取り合う 4 対 4 の拠点戦\"), TEXT(\"4 vs 4\"), TEXT(\"8:00\"), true},\n", rel)
s = rep(s, "	ModeIdx = Idx;\n	Transition(EXGearShellState::Lobby, TEXT(\"モード選択\"));\n",
        "	ModeIdx = Idx;\n"
        "	if (FCString::Strcmp(M[Idx].Id, TEXT(\"CORE_CONQUEST\")) == 0) { RequestCCMatch(TEXT(\"モード選択\")); return; }   // 🔴 段 6: CC は自分の盤面へ（LOBBY と機体選択は PRISMFALL の物）\n"
        "	Transition(EXGearShellState::Lobby, TEXT(\"モード選択\"));\n", rel)
s = rep(s, "void AXGearShell::RequestToTitle() { ReloadForNextMatch(false, TEXT(\"タイトルへ\")); }\n",
        "void AXGearShell::RequestToTitle() { ReloadForNextMatch(false, TEXT(\"タイトルへ\")); }\n"
        "\n"
        "// 🔴 段 6（CORE CONQUEST の導線）: 盤面 B を CC の GameMode で読む → 到着したシェルは MATCH へ（ロール選択・リザルトは CC の画面）\n"
        "void AXGearShell::RequestCCMatch(const TCHAR* Why)\n"
        "{\n"
        "	const FXGearStageRow* Rw = XGearStages().FindByPredicate([](const FXGearStageRow& Q) { return Q.Key == TEXT(\"XGear_CCK_HaloB\"); });\n"
        "	if (!Rw || !FPackageName::DoesPackageExist(Rw->Path))\n"
        "	{\n"
        "		UE_LOG(LogTemp, Error, TEXT(\"[SHELL] 🔴 CORE CONQUEST の盤面 B（XGear_CCK_HaloB）が登録簿に無い・またはマップが無い = 遷移しない\"));\n"
        "		return;\n"
        "	}\n"
        "	GXGearCCMatchPending = true;\n"
        "	GXGearPracStageOpened = true;   // 正典でないマップ\n"
        "	const FString GameOpt = Rw->Game.IsEmpty() ? FString(XGearPracGameModeOpt) : FString::Printf(TEXT(\"game=%s\"), *Rw->Game);\n"
        "	UE_LOG(LogTemp, Warning, TEXT(\"[SHELL] CORE CONQUEST の試合へ（%s）→ %s を ?%s で読む → 到着後は MATCH（ロール選択は CC の画面）\"), Why, *Rw->Path, *GameOpt);\n"
        "	UGameplayStatics::OpenLevel(GetWorld(), FName(*Rw->Path), true, GameOpt);\n"
        "}\n"
        "\n"
        "void AXGearShell::RequestToCanonTitle(const TCHAR* Why) { ReloadToMap(XGearCanonMapPath, TEXT(\"\"), false, Why); }\n", rel)
ARRIVE = r'''		// ══════ 🔴 段 6（CORE CONQUEST）: モードの CORE CONQUEST・リザルトの「もう一度 / ロールを変えて」で着いた = MATCH（ロール選択は CC の画面）══════
		if (GXGearCCMatchPending)
		{
			GXGearCCMatchPending = false;
			for (int32 i = 0; i < Modes().Num(); ++i) { if (FCString::Strcmp(Modes()[i].Id, TEXT("CORE_CONQUEST")) == 0) { ModeIdx = i; } }
			Transition(EXGearShellState::Match, TEXT("CORE CONQUEST の試合（到着 = ロール選択は CC の画面）"));
			return;
		}
'''
s = insert_before_line(s, "		// ══════ 🔴 v196 §2: ステージ選択からの再読込で到着した", ARRIVE, rel)
RIG = r'''	// 🔴 段 6（CORE CONQUEST の導線の台本 = 実クリックの経路）: xgear.ShellCCTest <秒> = TITLE の START → MODE_SELECT の CORE CONQUEST（1 回だけ）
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
'''
s = insert_before_line(s, "	if (GXGearShellFocusTest > 0.f && RigPhase < 0 && !bRigDone", RIG, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ GameState（秒読みの終わり）
rel = os.path.join(X, "XGearCCGameState.h")
p, crlf, s = load(rel)
s = rep_line(s, "	UPROPERTY(Replicated) float MatchStartTime = -1.f;",
             "	UPROPERTY(Replicated) float MatchStartTime = -1.f;     // 試合が始まった時刻（< 0 = まだ）\n"
             "	UPROPERTY(Replicated) float PreEndTime = -1.f;         // 🔴 段 6: 出撃の秒読みが終わるサーバーの時刻（HUD の秒読み = docs/89 §8）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCGameState, Winner);\n", "	DOREPLIFETIME(AXGearCCGameState, Winner);\n	DOREPLIFETIME(AXGearCCGameState, PreEndTime);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "	PreEndTime = Now() + GXGearCCPreSec;\n", "	PreEndTime = Now() + GXGearCCPreSec;\n	GS->PreEndTime = PreEndTime;   // 🔴 段 6: 手元の秒読み\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 機体（ロール選択とリザルトの間は止める）
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCPawn.h\"\n", "#include \"XGearCCPawn.h\"\n#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段（ロール選択とリザルトの間は止める）\n", rel)
s = rep(s, "	// シェルが居るなら、確認部屋か試合のときだけ動く（選択画面・終了画面では止まる）。\n",
        "	// 🔴 段 6: CORE CONQUEST の導線のロール選択とリザルトの間は止まる（手元の段 = 親の機械だけ・離れたクライアントは導線の外 = Off）\n"
        "	if (XGearCCFlow::Stage() == XGearCCFlow::EStage::RoleSelect || XGearCCFlow::Stage() == XGearCCFlow::EStage::Result) { return true; }\n"
        "	// シェルが居るなら、確認部屋か試合のときだけ動く（選択画面・終了画面では止まる）。\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ GameMode（キー・ロール・試合の始まり・リザルト・台本）
rel = os.path.join(X, "XGearCCGameMode.h")
p, crlf, s = load(rel)
s = rep(s, "	void TickPracticeKeys(float Dt);\n",
        "	void TickPracticeKeys(float Dt);\n"
        "	// 🔴 段 6: CORE CONQUEST の導線（docs/89 §5・§8）= キーを読む・ロールを当てる（味方の bot が譲る）・試合を始める・リザルト\n"
        "	void TickFlow(float Dt);\n"
        "	void StartFlowMatch(int32 R);\n"
        "	void LeaveFlowToTitle(const TCHAR* Why);\n"
        "	float FlowT = 0.f;\n"
        "	float FlowRigUpAt = -1.f;\n"
        "	FKey FlowRigKey;\n"
        "	bool bFlowRigRoleDone = false, bFlowRigResultDone = false;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCGameMode.h\"\n", "#include \"XGearCCGameMode.h\"\n#include \"XGearCCFlow.h\"   // 🔴 段 6: CORE CONQUEST の導線\n", rel)
s = rep(s, "static int32 GXGearCCRole = -1;\n",
        "static int32 GXGearCCRole = -1;\n"
        "// 🔴 段 6: 導線の台本（実キーの口）: 1 = ロール選択で 2 秒後に 4（ジャマー）・リザルトで 3 秒後に 3（タイトル）を押す\n"
        "static int32 GXGearCCFlowRig = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFlowRig(TEXT(\"xgear.CCFlowRig\"), GXGearCCFlowRig,\n"
        "	TEXT(\"CC 段 6: 導線の台本（1 = ロール選択で 2 秒後に 4・リザルトで 3 秒後に 3 を実キーの口で押す）。既定 0\"));\n"
        "static void CCSetCvarInt(const TCHAR* Name, int32 V)\n"
        "{\n"
        "	if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(Name)) { Cv->Set(V, ECVF_SetByConsole); }\n"
        "}\n", rel)
s = rep(s, "			if (XGearShellPendingStage().IsEmpty())\n			{\n				XGearShellSetPendingStage(MyKey, true);\n",
        "			if (XGearShellCCMatchPending())\n"
        "			{\n"
        "				// 🔴 段 6: モードの CORE CONQUEST・リザルトの「もう一度」で着いた = ロール選択（確認部屋へ行かない）。規則はロールを選んでから始める\n"
        "				CCSetCvarInt(TEXT(\"xgear.CCMatch\"), 0);\n"
        "				XGearCCFlow::SetFlowSetMatch(true);\n"
        "				FlowT = 0.f;\n"
        "				XGearCCFlow::SetStage(XGearCCFlow::EStage::RoleSelect, XGearCCFlow::KeptRole() >= 0 ? TEXT(\"到着（もう一度 = 同じロール）\") : TEXT(\"到着\"));\n"
        "			}\n"
        "			else if (XGearShellPendingStage().IsEmpty())\n			{\n				XGearShellSetPendingStage(MyKey, true);\n", rel)
s = rep(s, "	if (AXGearShell::ShellEnabled())\n	{\n		const FString MapShort = CCMapShort(GetWorld());\n",
        "	// 🔴 段 6: 導線の外の入り方（確認部屋・無人のリグ）で着いた = 導線が立てた試合の旗を戻す（-ExecCmds の xgear.CCMatch はそのまま）\n"
        "	if (!XGearShellCCMatchPending() && XGearCCFlow::FlowSetMatch())\n"
        "	{\n"
        "		CCSetCvarInt(TEXT(\"xgear.CCMatch\"), 0);\n"
        "		XGearCCFlow::SetFlowSetMatch(false);\n"
        "	}\n"
        "	if (!XGearShellCCMatchPending()) { XGearCCFlow::SetStage(XGearCCFlow::EStage::Off, TEXT(\"導線の外の入り方\")); }\n"
        "	if (AXGearShell::ShellEnabled())\n	{\n		const FString MapShort = CCMapShort(GetWorld());\n", rel)
s = rep(s, "	TickPracticeKeys(DeltaSeconds);\n	TickRig(DeltaSeconds);\n",
        "	TickPracticeKeys(DeltaSeconds);\n	TickFlow(DeltaSeconds);   // 🔴 段 6: CORE CONQUEST の導線（規則の口の前 = ロールを当ててから始める）\n	TickRig(DeltaSeconds);\n", rel)
FLOW = r'''// ════ 🔴 段 6: CORE CONQUEST の導線（docs/89 §5・§8）════
//   キーを読むのはここ（親の機械）。描くのは HUD（XGearCCFlow の段を読む）。規則は変えない（得点・時計・相）。
void AXGearCCGameMode::TickFlow(float Dt)
{
	using namespace XGearCCFlow;
	if (Stage() == EStage::Off) { return; }
	FlowT += Dt;
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	auto Pressed = [&](const FKey& K) { return PC && PC->WasInputKeyJustPressed(K); };
	// 台本の実キー: 押した 0.15 秒後に離す
	if (FlowRigUpAt >= 0.f && FlowT >= FlowRigUpAt) { KeyInject(FlowRigKey, false); FlowRigUpAt = -1.f; }
	auto RigPress = [&](const FKey& K, const TCHAR* What)
	{
		KeyInject(K, true);
		FlowRigKey = K;
		FlowRigUpAt = FlowT + 0.15f;
		UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW-RIG] %s で %s を実キーの口で押した"), StageName(Stage()), What);
	};
	const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());
	switch (Stage())
	{
	case EStage::RoleSelect:
	{
		int32 R = -1;
		static const FKey RK[] = { EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five };
		for (int32 i = 0; i < 5; ++i) { if (Pressed(RK[i])) { R = i; } }
		if (R < 0 && KeptRole() >= 0 && FlowT >= 0.5f) { R = KeptRole(); }   // もう一度 = 同じロール（選択の画面は一瞬だけ）
		if (R < 0 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && FlowT >= 2.f) { bFlowRigRoleDone = true; RigPress(EKeys::Four, TEXT("4（ジャマー）")); }
		if (R >= 0) { StartFlowMatch(R); }
		else if (Pressed(EKeys::Escape)) { LeaveFlowToTitle(TEXT("ロール選択の Esc")); }
		break;
	}
	case EStage::Live:
		if (GSf && GSf->Phase == EXGearCCPhase::Ended)
		{
			FlowT = 0.f;
			SetStage(EStage::Result, TEXT("試合が終わった"));
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] リザルト: 勝ち %d（%s）・点 A %.0f / B %.0f・点の推移 %d 点"), int32(GSf->Winner), GSf->Winner == PlayerTeam ? TEXT("自分のチーム") : TEXT("相手 / 引き分け"),
			       GSf->ScoreA, GSf->ScoreB, GSf->ScoreHistA.Num());
			break;
		}
		if (LeaveConfirm())
		{
			if (Pressed(EKeys::Enter)) { LeaveFlowToTitle(TEXT("試合の途中で抜けた")); }
			else if (Pressed(EKeys::Escape)) { SetLeaveConfirm(false); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 抜けるのをやめた（試合を続ける）")); }
		}
		else if (Pressed(EKeys::Escape)) { SetLeaveConfirm(true); UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] 試合の途中の Esc =「タイトルへ戻る？」を出した")); }
		break;
	case EStage::Result:
	{
		if (GXGearCCFlowRig != 0 && !bFlowRigResultDone && FlowT >= 3.f) { bFlowRigResultDone = true; RigPress(EKeys::Three, TEXT("3（タイトルへ）")); }
		const AXGearCCPawn* Me = PlayerPawn();
		if (Pressed(EKeys::One))
		{
			SetKeptRole(Me ? Me->RoleIdx : -1);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] リザルトの 1 = もう一度（同じロール %d）"), Me ? Me->RoleIdx : -1);
			if (ShellActor) { ShellActor->RequestCCMatch(TEXT("リザルトの もう一度")); }
		}
		else if (Pressed(EKeys::Two))
		{
			SetKeptRole(-1);
			UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] リザルトの 2 = ロールを変えて"));
			if (ShellActor) { ShellActor->RequestCCMatch(TEXT("リザルトの ロールを変えて")); }
		}
		else if (Pressed(EKeys::Three) || Pressed(EKeys::Escape)) { LeaveFlowToTitle(TEXT("リザルトの タイトルへ")); }
		break;
	}
	default: break;
	}
}

void AXGearCCGameMode::StartFlowMatch(int32 R)
{
	R = FMath::Clamp(R, 0, RoleCount() - 1);
	// 🔴 ロールは 1 チームで被らない・人が優先（docs/89 §5・§13.1）: 選んだロールを持つ味方の bot は、自機の出撃点の役（既定 = アサルト）へ譲る
	const int32 HumanDefault = 0;
	FString Yield = TEXT("なし");
	if (R != HumanDefault)
	{
		for (AXGearCCPawn* D : Dummies)
		{
			if (D && D->Team == PlayerTeam && D->RoleIdx == R)
			{
				D->RoleIdx = HumanDefault;
				D->GearKey = GearKeyForRole(HumanDefault);
				D->ApplyGear(D->GearKey);
				D->ApplyRole(HumanDefault);
				D->ApplyTeamLook();
				Yield = FString::Printf(TEXT("%s（%s → %s）"), *D->NameTag, Roles[R].Name, Roles[HumanDefault].Name);
			}
		}
	}
	GXGearCCRole = R;
	LastRole = R;   // 下の配り直しの口を二度通さない（ここで当てる = 規則が始まる前に HP の上限が役に合う）
	if (AXGearCCPawn* Me = PlayerPawn()) { Me->Configure(PlayerTeam, R, GearKeyForRole(R)); }
	CCSetCvarInt(TEXT("xgear.CCMatch"), 1);
	XGearCCFlow::SetFlowSetMatch(true);
	XGearCCFlow::SetKeptRole(-1);
	XGearCCFlow::SetStage(XGearCCFlow::EStage::Live, TEXT("ロールを選んだ"));
	int32 Dup = 0;
	TSet<int32> Seen;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == PlayerTeam && !It->bIsDecoy) { if (Seen.Contains(It->RoleIdx)) { ++Dup; } Seen.Add(It->RoleIdx); } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] ロール = %s ｜ 譲った味方の bot = %s ｜ 自分のチームのロールの重なり %d ｜ 秒読みの後に試合"), Roles[R].Name, *Yield, Dup);
}

void AXGearCCGameMode::LeaveFlowToTitle(const TCHAR* Why)
{
	XGearCCFlow::SetKeptRole(-1);
	XGearCCFlow::SetStage(XGearCCFlow::EStage::Off, Why);
	CCSetCvarInt(TEXT("xgear.CCMatch"), 0);
	XGearCCFlow::SetFlowSetMatch(false);
	UE_LOG(LogTemp, Warning, TEXT("[CC-FLOW] タイトルへ（%s）"), Why);
	if (ShellActor) { ShellActor->RequestToCanonTitle(Why); }
}

'''
s = insert_before_line(s, "void AXGearCCGameMode::TickPracticeKeys(float Dt)", FLOW, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ HUD（ロール選択・秒読み・抜ける確認・リザルト）
rel = os.path.join(X, "XGearCCHUD.h")
p, crlf, s = load(rel)
s = rep(s, "private:\n", "private:\n	void DrawFlowOverlay(class AXGearCCPawn* Me);   // 🔴 段 6: CORE CONQUEST の導線の画面（XGearCCFlow の段を読む）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearShell.h\"\n", "#include \"XGearShell.h\"\n#include \"XGearCCFlow.h\"   // 🔴 段 6: 導線の段\n#include \"Misc/ScopeExit.h\"\n", rel)
s = rep(s, "	// シェルが居るなら確認部屋のときだけ描く（選択画面の上に重ねない）\n	for (TActorIterator<AXGearShell> It(GetWorld()); It; ++It)\n	{\n		if (!It->IsPracticeLive() && !It->IsMatchLive()) { return; }\n		break;\n	}\n",
        "	// シェルが居るなら確認部屋のときだけ描く（選択画面の上に重ねない）\n	for (TActorIterator<AXGearShell> It(GetWorld()); It; ++It)\n	{\n		if (!It->IsPracticeLive() && !It->IsMatchLive()) { return; }\n		break;\n	}\n"
        "	ON_SCOPE_EXIT { DrawFlowOverlay(Me); };   // 🔴 段 6: 導線の画面はいちばん上（途中の return でも描く）\n", rel)
s = rep(s, "		if (Me->MaxHP > 0.f) { return; }   // 🔴 段 3: 試合のときは確認部屋の文字（左上）を出さない\n",
        "		if (Me->MaxHP > 0.f || XGearCCFlow::Stage() != XGearCCFlow::EStage::Off) { return; }   // 🔴 段 3: 試合のとき・🔴 段 6: 導線の間は確認部屋の文字（左上）を出さない\n", rel)
OVER = r'''
// ════ 🔴 段 6: CORE CONQUEST の導線の画面（docs/89 §5・§8）= ロール選択・秒読み・抜ける確認・リザルト ════
//   🔴 見やすさ（大きさ・色・並び）は決めない = 段 6 の残り。寸法は画面の比（docs/64）。キーを読むのは GameMode。
void AXGearCCHUD::DrawFlowOverlay(AXGearCCPawn* Me)
{
	using namespace XGearCCFlow;
	const EStage St = Stage();
	if (St == EStage::Off || !Canvas || !Me || !GEngine) { return; }
	UFont* F = GEngine->GetSmallFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sc = FMath::Max(1.f, H / 720.f);
	const FLinearColor Wt(0.95f, 0.96f, 0.98f), Dim(0.70f, 0.74f, 0.80f), Acc(1.f, 0.85f, 0.45f);
	auto Text = [&](float X, float Y, const FString& S, const FLinearColor& C, float K, bool bCenter)
	{
		FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc * K, Sc * K);
		T.bCentreX = bCenter;
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
	};
	auto Box = [&](float X, float Y, float Bw, float Bh, const FLinearColor& C)
	{
		FCanvasTileItem Ti(FVector2D(X, Y), FVector2D(Bw, Bh), C);
		Ti.BlendMode = SE_BLEND_Translucent;
		Canvas->DrawItem(Ti);
	};
	const AXGearCCGameState* GSf = AXGearCCGameState::Get(GetWorld());
	const int32 Mine = Me->Team;
	if (St == EStage::RoleSelect)
	{
		Box(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.72f));
		Text(W * 0.5f, H * 0.08f, TEXT("ロールを選ぶ（1〜5）"), Wt, 1.6f, true);
		Text(W * 0.5f, H * 0.15f, TEXT("同じチームでロールは被らない ・ 選んだロールを持つ味方の bot は、空いた役へ譲る"), Dim, 1.f, true);
		const float Cw = W * 0.17f, Ch = H * 0.56f, Gap = W * 0.012f;
		const float X0 = W * 0.5f - (5.f * Cw + 4.f * Gap) * 0.5f, Y0 = H * 0.22f;
		static const TCHAR* Lab[4] = { TEXT("火力"), TEXT("耐久"), TEXT("機動"), TEXT("支援") };
		for (int32 r = 0; r < 5; ++r)
		{
			const float Xc = X0 + float(r) * (Cw + Gap);
			Box(Xc, Y0, Cw, Ch, FLinearColor(0.08f, 0.10f, 0.14f, 0.92f));
			Text(Xc + Cw * 0.5f, Y0 + H * 0.012f, FString::Printf(TEXT("%d"), r + 1), Acc, 1.6f, true);
			Text(Xc + Cw * 0.5f, Y0 + H * 0.065f, Roles[r].Name, Wt, 1.25f, true);
			Text(Xc + Cw * 0.5f, Y0 + H * 0.105f, RoleLine(r), Dim, 1.f, true);
			static const TCHAR* Keys[3] = { TEXT("Q"), TEXT("E"), TEXT("F") };
			for (int32 k = 0; k < 3; ++k) { Text(Xc + Cw * 0.07f, Y0 + H * (0.155f + 0.038f * float(k)), FString::Printf(TEXT("%s  %s"), Keys[k], RoleSkill(r, k)), Wt, 0.92f, false); }
			Text(Xc + Cw * 0.07f, Y0 + H * 0.27f, FString::Printf(TEXT("特性  %s"), RoleTrait(r)), Dim, 0.88f, false);
			const float Vals[4] = { Roles[r].Fire, Roles[r].Dur, Roles[r].Mob, Roles[r].Sup };
			for (int32 k = 0; k < 4; ++k)
			{
				const float By = Y0 + H * (0.33f + 0.04f * float(k));
				Text(Xc + Cw * 0.07f, By, Lab[k], Dim, 0.88f, false);
				const float Bx = Xc + Cw * 0.34f, Bw = Cw * 0.58f;
				Box(Bx, By + H * 0.007f, Bw, H * 0.012f, FLinearColor(0.20f, 0.22f, 0.26f, 0.9f));
				Box(Bx, By + H * 0.007f, Bw * FMath::Clamp(Vals[k] / 1.6f, 0.f, 1.f), H * 0.012f, FLinearColor(0.55f, 0.75f, 1.f, 0.95f));
			}
			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
			{
				if (*It != Me && !It->IsPlayerControlled() && It->Team == Mine && It->RoleIdx == r)
				{
					Text(Xc + Cw * 0.5f, Y0 + Ch - H * 0.045f, FString::Printf(TEXT("選ぶと %s（bot）が譲る"), *It->NameTag), Dim, 0.85f, true);
					break;
				}
			}
		}
		Text(W * 0.5f, H * 0.82f, KeptRole() >= 0 ? FString(TEXT("同じロールで出撃する…")) : FString(TEXT("1〜5 = 選んで出撃（秒読み 5 秒）  ／  Esc = タイトルへ")), Dim, 1.f, true);
		return;
	}
	if (St == EStage::Live && GSf)
	{
		if (GSf->Phase == EXGearCCPhase::PreMatch && GSf->PreEndTime > 0.f)
		{
			const int32 N = FMath::Max(1, FMath::CeilToInt(GSf->PreEndTime - GSf->Now()));
			Text(W * 0.5f, H * 0.30f, FString::Printf(TEXT("%d"), N), Wt, 4.f, true);
			Text(W * 0.5f, H * 0.47f, FString::Printf(TEXT("出撃まで ・ %s"), Roles[FMath::Clamp(int32(Me->RoleIdx), 0, RoleCount() - 1)].Name), Dim, 1.2f, true);
		}
		if (LeaveConfirm())
		{
			Box(W * 0.30f, H * 0.38f, W * 0.40f, H * 0.18f, FLinearColor(0.03f, 0.04f, 0.06f, 0.92f));
			Text(W * 0.5f, H * 0.41f, TEXT("試合を抜けてタイトルへ戻る？"), Wt, 1.3f, true);
			Text(W * 0.5f, H * 0.48f, TEXT("Enter = 抜ける  ／  Esc = 続ける"), Dim, 1.f, true);
		}
		return;
	}
	if (St == EStage::Result && GSf)
	{
		Box(0.f, 0.f, W, H, FLinearColor(0.02f, 0.03f, 0.05f, 0.82f));
		const TCHAR* Res = (GSf->Winner == Mine) ? TEXT("勝ち") : ((GSf->Winner == 1 - Mine) ? TEXT("負け") : TEXT("引き分け"));
		Text(W * 0.5f, H * 0.05f, Res, GSf->Winner == Mine ? Acc : Wt, 2.4f, true);
		Text(W * 0.5f, H * 0.15f, FString::Printf(TEXT("味方 %d  —  %d 相手"), FMath::FloorToInt(GSf->Score(Mine)), FMath::FloorToInt(GSf->Score(1 - Mine))), Wt, 1.3f, true);
		// 点の推移（10 秒ごと = GameState::ScoreHistA / B）
		const float Gx = W * 0.06f, Gy = H * 0.24f, Gw = W * 0.36f, Gh = H * 0.34f;
		Box(Gx, Gy, Gw, Gh, FLinearColor(0.06f, 0.07f, 0.10f, 0.9f));
		Text(Gx, Gy - H * 0.035f, TEXT("点の推移（10 秒ごと）"), Dim, 0.95f, false);
		const TArray<uint16>* Hs[2] = { &GSf->ScoreHistA, &GSf->ScoreHistB };
		float Mx = FMath::Max(100.f, GSf->TargetScore);
		for (int32 t = 0; t < 2; ++t) { for (uint16 V : *Hs[t]) { Mx = FMath::Max(Mx, float(V)); } }
		const int32 NS = FMath::Max(GSf->ScoreHistA.Num(), GSf->ScoreHistB.Num());
		for (int32 t = 0; t < 2; ++t)
		{
			const TArray<uint16>& Hv = *Hs[t];
			const FLinearColor Lc = XGearCCCfg::TeamColor(t, Mine);
			for (int32 k = 1; k < Hv.Num(); ++k)
			{
				const float X1 = Gx + Gw * float(k - 1) / float(FMath::Max(1, NS - 1)), X2 = Gx + Gw * float(k) / float(FMath::Max(1, NS - 1));
				const float Y1 = Gy + Gh * (1.f - float(Hv[k - 1]) / Mx), Y2 = Gy + Gh * (1.f - float(Hv[k]) / Mx);
				DrawLine(X1, Y1, X2, Y2, Lc, 2.5f);
			}
		}
		// 個人の表（8 機 = 機体の成績 CCStats）
		const float Tx = W * 0.46f, Ty = H * 0.24f, Rh = H * 0.034f;
		static const float Cx[8] = { 0.f, 0.11f, 0.20f, 0.25f, 0.30f, 0.36f, 0.42f, 0.48f };
		static const TCHAR* Hd[8] = { TEXT("名前"), TEXT("ロール"), TEXT("撃破"), TEXT("アシ"), TEXT("被撃"), TEXT("制圧 s"), TEXT("与ダメ"), TEXT("回復") };
		for (int32 c = 0; c < 8; ++c) { Text(Tx + W * Cx[c], Ty - H * 0.035f, Hd[c], Dim, 0.9f, false); }
		TArray<const AXGearCCPawn*> Ps;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->MaxHP > 0.f && !It->bIsDecoy) { Ps.Add(*It); } }
		Ps.Sort([Mine](const AXGearCCPawn& A, const AXGearCCPawn& B) { if ((A.Team == Mine) != (B.Team == Mine)) { return A.Team == Mine; } return A.NameTag < B.NameTag; });
		for (int32 i = 0; i < Ps.Num(); ++i)
		{
			const AXGearCCPawn* P = Ps[i];
			const float Ry = Ty + Rh * float(i);
			const FLinearColor Tc = XGearCCCfg::TeamColor(P->Team, Mine);
			const FXGearCCStats& St2 = P->CCStats;
			const FString Cells[8] = { P == Me ? FString::Printf(TEXT("%s（自分）"), *P->NameTag) : P->NameTag, Roles[FMath::Clamp(int32(P->RoleIdx), 0, RoleCount() - 1)].Name,
			                           FString::FromInt(St2.Kills), FString::FromInt(St2.Assists), FString::FromInt(St2.Deaths), FString::FromInt(FMath::RoundToInt(St2.CaptureSec)),
			                           FString::FromInt(FMath::RoundToInt(St2.Damage)), FString::FromInt(FMath::RoundToInt(St2.Healing)) };
			for (int32 c = 0; c < 8; ++c) { Text(Tx + W * Cx[c], Ry, Cells[c], c == 0 ? Tc : Wt, 0.9f, false); }
		}
		Text(W * 0.5f, H * 0.86f, TEXT("1 = もう一度（同じロール）   ／   2 = ロールを変えて   ／   3 = タイトルへ"), Acc, 1.15f, true);
	}
}
'''
s = s.rstrip("\n") + "\n" + OVER
save(p, crlf, s)
print("ok", rel)

# ================================================================ 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
if "AXGearCCGameState::PreEndTime" not in {r["name"] for r in reg["replicated"]}:
    reg["replicated"].append({"name": "AXGearCCGameState::PreEndTime", "to": "全員", "rate": "試合の始まりに 1 回",
                              "note": "🔴 段 6: 出撃の秒読みが終わるサーバーの時刻（HUD の秒読み = docs/89 §8）。書くのは規則の Begin だけ"})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p101")
