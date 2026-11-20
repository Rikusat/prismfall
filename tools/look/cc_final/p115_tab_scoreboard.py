# -*- coding: utf-8 -*-
"""Ric 2026-11-20 docs/78 §5k-3: 試合中の Tab の得点表。敵の行 = 撃破・アシスト・被撃破だけ（制圧の秒・与ダメ・回復は試合中に敵へ配らない =
   影分身を見分けさせない）。リザルトでは全部（FinalRows）。
   器と配り方:
     ・GameState::TabRows（全員）= 人ごとの行（機体ごとでない = 分身の行は無い）。撃破・アシスト・被撃破だけ（ほかの欄は 0）。変わるのは出来事のときだけ
     ・TeamState::AllyTabRows（味方だけ）= 味方の人の行の全部の欄（制圧の秒・与ダメ・回復も = 味方は自分の分身を知っている）
   計器 [CC-DECOY-TAB] = 敵の手元に届く行（TabRows）だけを使って分身を見分けようとする者の数え:
     名札の同じ機体が 2 以上（分身が居る）回りで、コアの内部に居る同じ名札の機体がちょうど 1 なら「機会」。その回りに、その人の
     制圧の秒（敵に届く行の）が増えたら「見分けた」（本物を当てたかも数える）。既定では敵に届く制圧の秒は 0 = 見分けられない。
     陰性対照 = xgear.CCTabAll 1（全部配る版）= 制圧の秒が敵に届く → 見分けられる（本物を当てる）。
   HUD = Tab を押している間、得点表を中央に出す（味方 = 全部の欄 / 敵 = 撃破・アシスト・被撃破・ほかは「—」）。見た目の判断はしない。"""
import io
import json
import os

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


# ---------------------------------------------------------------- 器
rel = os.path.join(X, "XGearCCGameState.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> FinalRows;",
        "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> TabRows;     // 🔴 docs/78 §5k-3: 試合中の得点表（全員・人ごと = 分身の行は無い）= 撃破・アシスト・被撃破だけ（ほかの欄は 0 = 敵へ配らない。xgear.CCTabAll 1 = 陰性対照）\n"
        "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> FinalRows;", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCGameState, FinalRows);\n", "	DOREPLIFETIME(AXGearCCGameState, FinalRows);\n	DOREPLIFETIME(AXGearCCGameState, TabRows);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTeamState.h")
p, crlf, s = load(rel)
s = rep(s, "#include \"GameFramework/Info.h\"\n", "#include \"GameFramework/Info.h\"\n#include \"XGearCCNet.h\"   // 🔴 §5k-3: 得点表の行（FXGearCCFinalRow）\n", rel)
s = rep(s, "	UPROPERTY(Replicated) TArray<FXGearCCTeamHP> AllyHP;",
        "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> AllyTabRows;   // 🔴 docs/78 §5k-3: 味方の得点表（全部の欄・味方だけ = 敵のクライアントにはアクタごと届かない）\n"
        "	UPROPERTY(Replicated) TArray<FXGearCCTeamHP> AllyHP;", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTeamState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCTeamState, AllyHP);\n", "	DOREPLIFETIME(AXGearCCTeamState, AllyHP);\n	DOREPLIFETIME(AXGearCCTeamState, AllyTabRows);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 規則
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	void AuditDecoyRepSend();\n",
        "	void AuditDecoyRepSend();\n"
        "	// 🔴 docs/78 §5k-3: 試合中の得点表（GameState = 全員の撃破・アシスト・被撃破 / TeamState = 味方の全部）+ 分身を見分けようとする者の数え\n"
        "	void TickTabRows();\n"
        "	void LogDecoyTab(const TCHAR* Why);\n"
        "	bool InCoreGeom(const class AXGearCCPawn* P) const;   // 分身も含めた形だけの内部（計器用）\n"
        "	TMap<FString, float> TabPrevCap;\n"
        "	int32 TabOpp = 0, TabHit = 0, TabHitReal = 0;\n"
        "	bool bTabLogged = false;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "static int32 GXGearCCFFTest = 0;\n",
        "static int32 GXGearCCTabAll = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCTabAll(TEXT(\"xgear.CCTabAll\"), GXGearCCTabAll,\n"
        "	TEXT(\"CC 段 6（docs/78 §5k-3）の陰性対照: 1 = 試合中の得点表の敵の行に制圧の秒・与ダメ・回復も配る（= 分身を見分けられる版）。既定 0 = 撃破・アシスト・被撃破だけ\"));\n"
        "static int32 GXGearCCFFTest = 0;\n", rel)
s = rep(s, "	AuditDecoyRepSend();   // 🔴 監査 段 6 B-1: 送る直前に毎回り比べる\n",
        "	AuditDecoyRepSend();   // 🔴 監査 段 6 B-1: 送る直前に毎回り比べる\n	TickTabRows();         // 🔴 docs/78 §5k-3: 試合中の得点表\n", rel)
s = rep(s, "	LogDecoyRepSend(TEXT(\"試合の終わり\"));\n}\n", "	LogDecoyRepSend(TEXT(\"試合の終わり\"));\n	LogDecoyTab(TEXT(\"試合の終わり\"));\n}\n", rel)
IMPL = r'''
// ════ 🔴 docs/78 §5k-3: 試合中の得点表 ════
bool UXGearCCRules::InCoreGeom(const AXGearCCPawn* P) const
{
	const UXGearCCBoard* B = UXGearCCBoard::Get(GetWorld());
	if (!B || !P || P->bDead) { return false; }
	if (P->Move && P->Move->bFlying) { return false; }
	if (P->MapXY().Size() > B->ZoneRM) { return false; }
	float ZF = 0.f;
	if (!P->InteriorFloorZM(ZF)) { ZF = 0.f; }
	const float Z = float(P->GetActorLocation().Z) / 100.f;
	return Z >= ZF - 1.f && Z <= ZF + GXGearCCCoreH + 1.5f;
}

static bool SameTabRows(const TArray<FXGearCCFinalRow>& A, const TArray<FXGearCCFinalRow>& B)
{
	if (A.Num() != B.Num()) { return false; }
	for (int32 i = 0; i < A.Num(); ++i)
	{
		const FXGearCCFinalRow& X = A[i];
		const FXGearCCFinalRow& Y = B[i];
		if (X.Name != Y.Name || X.Team != Y.Team || X.Role != Y.Role || X.Stats.Kills != Y.Stats.Kills || X.Stats.Assists != Y.Stats.Assists || X.Stats.Deaths != Y.Stats.Deaths
		    || X.Stats.CaptureSec != Y.Stats.CaptureSec || X.Stats.Damage != Y.Stats.Damage || X.Stats.Healing != Y.Stats.Healing) { return false; }
	}
	return true;
}

void UXGearCCRules::TickTabRows()
{
	if (!GS) { return; }
	TArray<FXGearCCFinalRow> Pub, Ally[2];
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->bIsDecoy || It->MaxHP <= 0.f) { continue; }
		FXGearCCFinalRow R;
		R.Name = It->NameTag;
		R.Team = int8(It->Team);
		R.Role = uint8(It->RoleIdx);
		R.Stats = It->CCStats;
		R.Stats.Damage = FMath::FloorToFloat(R.Stats.Damage);
		Ally[FMath::Clamp(It->Team, 0, 1)].Add(R);
		if (GXGearCCTabAll == 0) { R.Stats.CaptureSec = 0.f; R.Stats.Damage = 0.f; R.Stats.Healing = 0.f; }   // 🔴 敵に配る行 = 撃破・アシスト・被撃破だけ
		Pub.Add(R);
	}
	auto ByName = [](const FXGearCCFinalRow& A, const FXGearCCFinalRow& B) { return (A.Team != B.Team) ? (A.Team < B.Team) : (A.Name < B.Name); };
	Pub.Sort(ByName);
	Ally[0].Sort(ByName);
	Ally[1].Sort(ByName);
	if (!SameTabRows(GS->TabRows, Pub)) { GS->TabRows = Pub; }
	for (int32 t = 0; t < 2; ++t)
	{
		if (AXGearCCTeamState* Ts = TeamSt[t].Get()) { if (!SameTabRows(Ts->AllyTabRows, Ally[t])) { Ts->AllyTabRows = Ally[t]; } }
	}
	if (!bTabLogged && Pub.Num() > 0)
	{
		bTabLogged = true;
		UE_LOG(LogTemp, Warning, TEXT("[CC-TAB] 得点表 = 全員の行 %d（人ごと・分身の行なし）・敵に配る欄 = %s ｜ 味方だけの行 A %d / B %d（全部の欄）"),
		       Pub.Num(), GXGearCCTabAll == 0 ? TEXT("撃破・アシスト・被撃破") : TEXT("全部（xgear.CCTabAll 1 = 陰性対照）"), Ally[0].Num(), Ally[1].Num());
	}
	// 計器: 敵の手元に届く行（Pub）だけで分身を見分けようとする者
	for (const FXGearCCFinalRow& R : Pub)
	{
		const FString Key = FString::Printf(TEXT("%d:%s"), int32(R.Team), *R.Name);
		float& Prev = TabPrevCap.FindOrAdd(Key);
		const bool bUp = R.Stats.CaptureSec > Prev + 0.5f;
		Prev = R.Stats.CaptureSec;
		int32 NSame = 0, NIn = 0;
		const AXGearCCPawn* In = nullptr;
		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
		{
			if (It->bDead || It->Team != R.Team || It->NameTag != R.Name) { continue; }
			++NSame;
			if (InCoreGeom(*It)) { ++NIn; In = *It; }
		}
		if (NSame < 2 || NIn != 1) { continue; }   // 分身が居ない・内部がちょうど 1 でない = 機会でない
		++TabOpp;
		if (bUp) { ++TabHit; if (In && !In->bIsDecoy) { ++TabHitReal; } }
	}
}

void UXGearCCRules::LogDecoyTab(const TCHAR* Why)
{
	if (TabOpp == 0 && TabHit == 0) { return; }
	UE_LOG(LogTemp, Warning, TEXT("[CC-DECOY-TAB] %s: 敵に見える得点表で分身を見分けた回数 %d（本物を当てた %d）・機会（名札の同じ機体が 2 以上でコアの内部がちょうど 1）%d 回り ｜ 敵の行の欄 = %s"),
	       Why, TabHit, TabHitReal, TabOpp, GXGearCCTabAll == 0 ? TEXT("撃破・アシスト・被撃破（xgear.CCTabAll 0）") : TEXT("全部（xgear.CCTabAll 1 = 陰性対照）"));
}
'''
s = s.rstrip("\n") + "\n" + IMPL
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "			LogDecoyRepSend(TEXT(\"分身が消えた\"));\n", "			LogDecoyRepSend(TEXT(\"分身が消えた\"));\n			LogDecoyTab(TEXT(\"分身が消えた\"));\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- HUD（Tab を押している間）
rel = os.path.join(X, "XGearCCHUD.h")
p, crlf, s = load(rel)
s = rep(s, "	void TickSounds(class AXGearCCPawn* Me);\n",
        "	void TickSounds(class AXGearCCPawn* Me);\n	void DrawTabBoard(class AXGearCCPawn* Me);   // 🔴 docs/78 §5k-3: Tab の得点表（敵の行 = 撃破・アシスト・被撃破）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "	TickSounds(Me);   // 🔴 段 6: 仮の音（docs/89 §9）\n",
        "	TickSounds(Me);   // 🔴 段 6: 仮の音（docs/89 §9）\n	ON_SCOPE_EXIT { DrawTabBoard(Me); };   // 🔴 §5k-3: Tab の得点表（導線の画面の下・ほかの HUD の上）\n", rel)
TAB = r'''
// ════ 🔴 docs/78 §5k-3: Tab の得点表（見た目の判断はしない = 定位置に置くだけ）════
void AXGearCCHUD::DrawTabBoard(AXGearCCPawn* Me)
{
	APlayerController* PCx = GetOwningPlayerController();
	const AXGearCCGameState* GSt = AXGearCCGameState::Get(GetWorld());
	if (!Canvas || !Me || !PCx || !GSt || Me->MaxHP <= 0.f || !PCx->IsInputKeyDown(EKeys::Tab)) { return; }
	if (XGearCCFlow::Stage() == XGearCCFlow::EStage::RoleSelect || XGearCCFlow::Stage() == XGearCCFlow::EStage::Result) { return; }
	UFont* F = XGearCCCfg::HudFont();
	const float H = Canvas->ClipY, W = Canvas->ClipX, Sc = FMath::Max(1.f, H / 720.f);
	const int32 Mine = Me->Team;
	auto Text = [&](float X, float Y, const FString& S, const FLinearColor& C)
	{
		FCanvasTextItem T(FVector2D(X, Y), FText::FromString(S), F, C);
		T.Scale = FVector2D(Sc, Sc);
		T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));
		Canvas->DrawItem(T);
	};
	FCanvasTileItem Bg(FVector2D(W * 0.18f, H * 0.18f), FVector2D(W * 0.64f, H * 0.52f), FLinearColor(0.02f, 0.03f, 0.05f, 0.78f));
	Bg.BlendMode = SE_BLEND_Translucent;
	Canvas->DrawItem(Bg);
	Text(W * 0.2f, H * 0.2f, TEXT("得点表（Tab）  ・  相手の行は 撃破・アシスト・被撃破 だけ（ほかは試合の後のリザルトで）"), FLinearColor(0.85f, 0.88f, 0.95f));
	static const float Cx[8] = { 0.f, 0.12f, 0.22f, 0.27f, 0.32f, 0.38f, 0.45f, 0.52f };
	static const TCHAR* Hd[8] = { TEXT("名前"), TEXT("ロール"), TEXT("撃破"), TEXT("アシ"), TEXT("被撃"), TEXT("制圧 s"), TEXT("与ダメ"), TEXT("回復") };
	const float X0 = W * 0.2f, Y0 = H * 0.25f, Rh = H * 0.04f;
	for (int32 c = 0; c < 8; ++c) { Text(X0 + W * Cx[c], Y0, Hd[c], FLinearColor(0.7f, 0.74f, 0.8f)); }
	// 味方 = 味方だけの器（全部の欄）。届いていなければ全員の行（撃破・アシスト・被撃破）
	TArray<FXGearCCFinalRow> Al;
	for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { Al = It->AllyTabRows; } }
	const bool bAllyFull = Al.Num() > 0;
	if (!bAllyFull) { for (const FXGearCCFinalRow& R : GSt->TabRows) { if (R.Team == Mine) { Al.Add(R); } } }
	TArray<FXGearCCFinalRow> En;
	for (const FXGearCCFinalRow& R : GSt->TabRows) { if (R.Team != Mine) { En.Add(R); } }
	int32 Row = 1;
	auto Line = [&](const FXGearCCFinalRow& R, bool bFull)
	{
		const float Y = Y0 + Rh * float(Row++);
		const FXGearCCStats& St = R.Stats;
		const FString Cells[8] = { (R.Team == Mine && R.Name == Me->NameTag) ? FString::Printf(TEXT("%s（自分）"), *R.Name) : R.Name, Roles[FMath::Clamp(int32(R.Role), 0, RoleCount() - 1)].Name,
		                           FString::FromInt(St.Kills), FString::FromInt(St.Assists), FString::FromInt(St.Deaths),
		                           bFull ? FString::FromInt(FMath::FloorToInt(St.CaptureSec)) : FString(TEXT("—")), bFull ? FString::FromInt(FMath::FloorToInt(St.Damage)) : FString(TEXT("—")),
		                           bFull ? FString::FromInt(FMath::FloorToInt(St.Healing)) : FString(TEXT("—")) };
		for (int32 c = 0; c < 8; ++c) { Text(X0 + W * Cx[c], Y, Cells[c], c == 0 ? XGearCCCfg::TeamColor(R.Team, Mine) : FLinearColor::White); }
	};
	for (const FXGearCCFinalRow& R : Al) { Line(R, bAllyFull); }
	Row += 1;
	for (const FXGearCCFinalRow& R : En) { Line(R, false); }
}
'''
s = s.rstrip("\n") + "\n" + TAB
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {r["name"] for r in reg["replicated"]}
if "AXGearCCGameState::TabRows" not in names:
    reg["replicated"].append({"name": "AXGearCCGameState::TabRows", "to": "全員", "rate": "変わったとき（撃破・アシスト・被撃破の出来事のときだけ）",
                              "note": "🔴 docs/78 §5k-3: 試合中の得点表（人ごと = 分身の行は無い）。敵に配る欄 = 撃破・アシスト・被撃破だけ（制圧の秒・与ダメ・回復は 0）。陰性対照 xgear.CCTabAll 1。書くのは規則の TickTabRows だけ"})
if "AXGearCCTeamState::AllyTabRows" not in names:
    reg["replicated"].append({"name": "AXGearCCTeamState::AllyTabRows", "to": "味方だけ（アクタの IsNetRelevantFor）", "rate": "変わったとき（制圧の秒・回復は整数 = 1 秒に 1 回程度）",
                              "note": "🔴 docs/78 §5k-3: 味方の得点表（全部の欄）。敵のクライアントにはアクタごと届かない（N-10）"})
if "AllyTab" not in reg["team_only"]:
    reg["team_only"].append("AllyTab")
on = {r["name"] for r in reg["server_only_writes"]}
if "得点表（TabRows・AllyTabRows）" not in on:
    reg["server_only_writes"].append({"name": "得点表（TabRows・AllyTabRows）",
                                      "pattern": "(->|\\.)(Ally)?TabRows\\.(Add|AddDefaulted|AddUnique|AddZeroed|Emplace|Insert|Push|Pop|RemoveAt|Reset|Empty|SetNum)\\w*\\s*\\(|(->|\\.|^|[^\\w>.])(Ally)?TabRows\\s*(\\[[^\\]]*\\])?\\s*(=[^=]|\\+=)",
                                      "allow_files": ["XGearCCRules\\.cpp"]})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")

rel = os.path.join("tools", "net", "xgear_net_audit.py")
p, crlf, s = load(rel)
s = rep(s, "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T16(AXGearCCGameState* G) { G->FinalRows.Reset(); }\\n\"),\n",
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T16(AXGearCCGameState* G) { G->FinalRows.Reset(); }\\n\"),\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T17(AXGearCCGameState* G) { G->TabRows.Reset(); }\\n\"),   # 🔴 §5k-3\n"
        "            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\", \"\\nvoid _T18() { DOREPLIFETIME(AXGearCCGameState, AllyTabRows); }\\n\"),   # 味方の全部の欄を全員へ\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p115")
