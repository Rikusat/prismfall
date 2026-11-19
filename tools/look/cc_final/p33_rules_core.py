# -*- coding: utf-8 -*-
"""完成フェーズ 段 3 の最初の塊（tools/look/cc_final/s3_plan.md §1 の 1〜3・5・7 と §0 の 1・8）:
   規則の器 UXGearCCRules（XGearCCRules.h / .cpp = 新しいファイル）を規則の側に繋ぐ・ロールの HP の表・機体の HP / 撃破（複製）・
   「動けない」を刻みの中の状態（bFrozen）に・最小の HUD（時計・得点・コア・HP）・コアの灯の色を GameState の持ち主から（試合のとき）。
   既定 xgear.CCMatch 0 = 規則なし = 今のゲートは変わらない。"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 0.787f, 0.748f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n",
     "	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 0.787f, 0.748f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n"
     "	// 🔴 完成フェーズ 段 3（docs/89 §2・§13.2）: ロールの HP。A / D / S / O / J\n"
     "	inline const float RoleHP[] = { 800.f, 1600.f, 1100.f, 1400.f, 1150.f };\n"),
])

fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(bool, bSimPrevValid)", "X(bool, bSimPrevValid) X(bool, bFrozen)"),
    ("	bool bHeadingLock = false;", "	bool bFrozen = false;          // 🔴 段 3: 動けない（出撃の秒読み・撃破・終了）= 規則が書く・刻みの中で入力を捨ててブレーキ（状態の欄 = 配る）\n	bool bHeadingLock = false;"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("\nvoid UXGearCCMovement::StepOnce(float Dt)\n{\n",
     "\nvoid UXGearCCMovement::StepOnce(float Dt)\n{\n"
     "	if (bFrozen) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }   // 🔴 段 3: 動けない = 入力を捨ててブレーキ（サーバーも予測も同じ）\n"),
    ("		B.bWedgeSlide = (S.Flags & 32) != 0;\n", "		B.bWedgeSlide = (S.Flags & 32) != 0;\n		B.bFrozen = (S.Flags & 64) != 0;\n"),
])

fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	bool bSpawnPlaced = false;        // 規則の側が出撃点へ置いた（入ってきた持ち主の機体を 1 回だけ置く）\n",
     "	bool bSpawnPlaced = false;        // 規則の側が出撃点へ置いた（入ってきた持ち主の機体を 1 回だけ置く）\n"
     "	// ---- 🔴 段 3: HP と撃破。書くのはサーバーの規則（UXGearCCRules）だけ・クライアントは読むだけ ----\n"
     "	UPROPERTY(Replicated) float HP = 0.f;\n"
     "	UPROPERTY(Replicated) float MaxHP = 0.f;     // 0 = 規則が動いていない（確認部屋）\n"
     "	UPROPERTY(ReplicatedUsing = OnRep_Dead) bool bDead = false;\n"
     "	UFUNCTION() void OnRep_Dead();\n"
     "	void SetDead(bool bIn);           // 姿を隠して当たりを切る / 戻す\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("	DOREPLIFETIME(AXGearCCPawn, NetPose);\n", "	DOREPLIFETIME(AXGearCCPawn, NetPose);\n	DOREPLIFETIME(AXGearCCPawn, HP);\n	DOREPLIFETIME(AXGearCCPawn, MaxHP);\n	DOREPLIFETIME(AXGearCCPawn, bDead);\n"),
    ("void AXGearCCPawn::OnRep_Config()\n{\n",
     "void AXGearCCPawn::SetDead(bool bIn)\n"
     "{\n"
     "	bDead = bIn;\n"
     "	OnRep_Dead();\n"
     "}\n"
     "\n"
     "void AXGearCCPawn::OnRep_Dead()\n"
     "{\n"
     "	SetActorHiddenInGame(bDead);       // 胴体・灯・光の尾ごと隠す\n"
     "	SetActorEnableCollision(!bDead);   // 倒れた機体は当たらない（弾も通る）\n"
     "}\n"
     "\n"
     "void AXGearCCPawn::OnRep_Config()\n{\n"),
    ("| (Move->bWedgeSlide ? 32 : 0);\n", "| (Move->bWedgeSlide ? 32 : 0) | (Move->bFrozen ? 64 : 0);\n"),
])

fix(os.path.join(X, "XGearCCGameMode.h"), [
    ("	UPROPERTY() TObjectPtr<AXGearCCBoardView> View;", "	UPROPERTY() TObjectPtr<class UXGearCCRules> Rules;   // 🔴 完成フェーズ 段 3: 規則（xgear.CCMatch 1 のときだけ動く）\n	UPROPERTY() TObjectPtr<AXGearCCBoardView> View;"),
])
fix(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("#include \"XGearCCSimStat.h\"    // 🔴 完成フェーズ 段 1: 刻みの計器（[CC-SIMCOST]・[CC-STATE]・[CC-SCRIPT]）\n",
     "#include \"XGearCCSimStat.h\"    // 🔴 完成フェーズ 段 1: 刻みの計器（[CC-SIMCOST]・[CC-STATE]・[CC-SCRIPT]）\n#include \"XGearCCRules.h\"      // 🔴 完成フェーズ 段 3: 規則\n"),
    ("	// 🔴 完成フェーズ 段 1: 刻みの計器（既定は全部 切）\n	XGearCCSimStat::Report(GetWorld());\n",
     "	// 🔴 完成フェーズ 段 3: 規則（既定 切 = xgear.CCMatch 0）。機体を置き終えた後（最初の Tick の後）に始める\n"
     "	if (UXGearCCRules::MatchWanted())\n"
     "	{\n"
     "		if (!Rules) { Rules = NewObject<UXGearCCRules>(this); Rules->Begin(); }\n"
     "		Rules->Tick(DeltaSeconds);\n"
     "	}\n"
     "	// 🔴 完成フェーズ 段 1: 刻みの計器（既定は全部 切）\n	XGearCCSimStat::Report(GetWorld());\n"),
    # 規則が動いているときは、規則が GameState を直に書く = 確認部屋の写しで上書きしない
    ("	AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());\n	check(GS);\n",
     "	AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());\n	check(GS);\n	if (Rules) { return; }   // 🔴 段 3: 規則が動いている = 規則が GameState を直に書く（確認部屋の写しで上書きしない）\n"),
])

# ---- コアの灯の色: 試合のとき（GameState に時計が在る）は配られた持ち主から・確認部屋は下見の cvar のまま（監査の段 1 の D-1）
fix(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("FLinearColor AXGearCCBoardView::CoreColor() const\n{\n",
     "FLinearColor AXGearCCBoardView::CoreColor() const\n{\n"
     "	// 🔴 段 3: 試合が動いている（出撃の秒読みの後）= 配られた持ち主（GameState）から。確認部屋 = 下の下見の cvar のまま\n"
     "	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld()))\n"
     "	{\n"
     "		if (GS->MatchStartTime >= 0.f) { return (GS->CoreOwner < 0) ? FLinearColor(1.f, 1.f, 1.f) : TeamColor(GS->CoreOwner); }\n"
     "	}\n"),
])

# ---- 最小の HUD（試合のときだけ・上の中央）
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("#include \"XGearCCHUD.h\"\n", "#include \"XGearCCHUD.h\"\n#include \"XGearCCGameState.h\"   // 🔴 段 3: 試合の状態（配られた物）\n"),
    ("	UFont* F = GEngine->GetSmallFont();\n	const float H = Canvas->ClipY, W = Canvas->ClipX;\n",
     "	UFont* F = GEngine->GetSmallFont();\n	const float H = Canvas->ClipY, W = Canvas->ClipX;\n"
     "	// 🔴 段 3: 試合の最小の表示（上の中央）= 配られた試合の状態（GameState）と自機の HP だけを読む。形は段 6 で作り直す\n"
     "	if (const AXGearCCGameState* GSm = AXGearCCGameState::Get(GetWorld()))\n"
     "	{\n"
     "		if (Me->MaxHP > 0.f)\n"
     "		{\n"
     "			const float ScM = FMath::Max(1.f, H / 720.f) * 1.4f;\n"
     "			auto Mid = [&](float YK, const FString& S, const FLinearColor& C)\n"
     "			{\n"
     "				double TW = 0.0, TH = 0.0;\n"
     "				Canvas->StrLen(F, S, TW, TH);\n"
     "				FCanvasTextItem T(FVector2D(W * 0.5f - float(TW) * ScM * 0.5f, H * YK), FText::FromString(S), F, C);\n"
     "				T.Scale = FVector2D(ScM, ScM);\n"
     "				T.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.9f));\n"
     "				Canvas->DrawItem(T);\n"
     "			};\n"
     "			const int32 Mine = Me->Team, Theirs = 1 - Me->Team;\n"
     "			const float Rem = (GSm->MatchStartTime >= 0.f) ? GSm->Remaining() : GSm->MatchLengthSec;\n"
     "			const TCHAR* Ph = GSm->Phase == EXGearCCPhase::PreMatch ? TEXT(\"出撃の準備\") : (GSm->Phase == EXGearCCPhase::Endgame ? TEXT(\"終盤\") : (GSm->Phase == EXGearCCPhase::Overtime ? TEXT(\"延長\") :\n"
     "			                  (GSm->Phase == EXGearCCPhase::Ended ? (GSm->Winner == Mine ? TEXT(\"勝ち\") : (GSm->Winner == Theirs ? TEXT(\"負け\") : TEXT(\"引き分け\"))) : TEXT(\"\"))));\n"
     "			Mid(0.02f, FString::Printf(TEXT(\"味方 %d   %d:%02d   %d 相手   %s\"), FMath::FloorToInt(GSm->Score(Mine)), FMath::FloorToInt(Rem) / 60, FMath::FloorToInt(Rem) % 60,\n"
     "			                           FMath::FloorToInt(GSm->Score(Theirs)), Ph), FLinearColor::White);\n"
     "			const FString CoreS = GSm->bCoreContested ? FString(TEXT(\"コア: 争奪\")) :\n"
     "				(GSm->CoreCapTeam >= 0 ? FString::Printf(TEXT(\"コア: %s が制圧中 %d%%\"), GSm->CoreCapTeam == Mine ? TEXT(\"味方\") : TEXT(\"相手\"), FMath::RoundToInt(GSm->CoreProgress * 100.f)) :\n"
     "				 (GSm->CoreOwner < 0 ? FString(TEXT(\"コア: 中立\")) : FString::Printf(TEXT(\"コア: %s が保持\"), GSm->CoreOwner == Mine ? TEXT(\"味方\") : TEXT(\"相手\"))));\n"
     "			Mid(0.055f, CoreS, GSm->bCoreContested ? FLinearColor(1.f, 0.85f, 0.3f) : FLinearColor(0.85f, 0.9f, 1.f));\n"
     "			Mid(0.92f, Me->bDead ? FString(TEXT(\"撃破された — 復帰を待っている\")) : FString::Printf(TEXT(\"HP %d / %d\"), FMath::CeilToInt(Me->HP), FMath::RoundToInt(Me->MaxHP)),\n"
     "			    Me->bDead ? FLinearColor(1.f, 0.4f, 0.35f) : FLinearColor::White);\n"
     "		}\n"
     "	}\n"),
])

# ---- 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
for n, note in (("HP", "機体の HP（全員 = バーに要る）= サーバーの規則だけが書く"), ("MaxHP", "ロールの HP の上限（0 = 規則が動いていない）"), ("bDead", "撃破された（届いたら姿を隠して当たりを切る）")):
    k = "AXGearCCPawn::" + n
    if k not in have:
        reg["replicated"].append({"name": k, "to": "全員", "rate": "変わったとき（エンジンの上限 120 /s）", "note": note})
for e in reg["server_only_writes"]:
    if e["name"] == "HP" and "XGearCCPawn\\.h" not in e["allow_files"]:
        pass
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p33")
