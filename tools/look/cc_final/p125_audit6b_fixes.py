# -*- coding: utf-8 -*-
"""監査 段 6 の 2 回目（net_audit_stage6_b.md）の直し。
   B-1【直してから進む】ロールの依頼で、生きている bot が満タンになり状態が消える（分身が付いていれば本物が割れる）
        → bot が譲るのは「その bot が倒れている間か、試合の前（出撃の秒読み）」だけ。生きて戦っている bot のロールは退ける。
   B-2 同じロールの依頼で再使用と壁が満に戻る → 同じロール = 何もしない。
   D-3（Ric が決めること・推しで進める = 監査役の推し）乗り換えは再使用と回数を持ち越し、奥の手のたまりだけ 0（docs/89 §5【決】）= ResetSkill(P, true) + Ult 0。
   C-1 エンジンの PlayerState の名前に PC の名前が入って全員へ届く → CC の GameMode の InitNewPlayer で名前を決める（この機械の人 = 設定の名前 /
        入ってきた人 = PLAYER n）・ChangeName（試合中の改名）を退ける。名札（NameTag）は PlayerState の名前の写し。UniqueId は Steam の段（後で）。
   C-2 入ってきた人の「被らない」が効いていなかった（設定の後で確かめていた）→ そのチームで空いているロールを先に決めてから設定する。
   C-3 得点表の「分身の行なし」を分身が出る前に数えていた → 分身が居る間の全員の行の数を数える（[CC-DECOY-TAB] に足す）。
   + 台帳（ロールの口の確かめの文・3 行の頻度と注・味方だけの器の members・エンジンが全員に配る名前と ID・ロールと機体の鍵の書き手）と陰性対照の例。
   + 被弾の向きの台本のダメージを cvar に（xgear.CCHitTestDmg = 倒れている人の依頼の陰性対照で使う）。"""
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


# ---------------------------------------------------------------- GameMode
rel = os.path.join(X, "XGearCCGameMode.h")
p, crlf, s = load(rel)
s = rep(s, "	void TickRoleRequests();\n",
        "	void TickRoleRequests();\n"
        "	// 🔴 監査 段 6 b C-1: 名前はログインの中で決める（PC の名前を全員へ配らない）・試合中の改名は退ける\n"
        "	virtual FString InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal = TEXT(\"\")) override;\n"
        "	virtual void ChangeName(AController* Controller, const FString& NewName, bool bNameChange) override;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
L = s.split("\n")
i_rs = [i for i, l in enumerate(L) if l.startswith("			const int32 RoleSel = FMath::Clamp(GXGearCCRole < 0 ? 0 : GXGearCCRole, 0, RoleCount() - 1);")]
i_cf = [i for i, l in enumerate(L) if l.startswith("			NP->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));")]
i_nt = [i for i, l in enumerate(L) if l.startswith("			NP->NameTag = FString::Printf(TEXT(\"PLAYER %d\"), ++JoinSerial);")]
i_ar = [i for i, l in enumerate(L) if l.startswith("			AssignRole(NP, RoleSel, TEXT(\"入ってきた\"), true);")]
if not (len(i_rs) == 1 and len(i_cf) == 1 and len(i_nt) == 1 and len(i_ar) == 1 and i_cf[0] == i_rs[0] + 1 and i_nt[0] == i_cf[0] + 1 and i_ar[0] == i_nt[0] + 1):
    raise SystemExit("PATCH FAIL joiner lines %s %s %s %s" % (i_rs, i_cf, i_nt, i_ar))
k = i_rs[0]
L[k:k + 4] = [
    "			const int32 RoleSel = FMath::Clamp(GXGearCCRole < 0 ? 0 : GXGearCCRole, 0, RoleCount() - 1);",
    "			// 🔴 監査 段 6 b C-2: 入ってきた人は、そのチームで空いているロールを先に決めてから設定する（被らない = docs/89 §13.1）",
    "			int32 RoleJoin = RoleSel;",
    "			{",
    "				TSet<int32> Used;",
    "				for (TActorIterator<AXGearCCPawn> Ut(GetWorld()); Ut; ++Ut) { if (*Ut != NP && Ut->Team == PlayerTeam && !Ut->bIsDecoy) { Used.Add(Ut->RoleIdx); } }",
    "				if (Used.Contains(RoleJoin)) { for (int32 r = 0; r < RoleCount(); ++r) { if (!Used.Contains(r)) { RoleJoin = r; break; } } }",
    "			}",
    "			NP->Configure(PlayerTeam, RoleJoin, GearKeyForRole(RoleJoin));",
    "			NP->NameTag = ((*It)->PlayerState && !(*It)->PlayerState->GetPlayerName().IsEmpty()) ? (*It)->PlayerState->GetPlayerName() : FString(TEXT(\"PLAYER\"));   // 🔴 名札 = PlayerState の名前の写し（ログインの中で PLAYER n に決めた = 監査 段 6 b C-1）",
    "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 入ってきた: %s = %s（希望 %s%s）\"), *NP->NameTag, Roles[RoleJoin].Name, Roles[RoleSel].Name, RoleJoin != RoleSel ? TEXT(\" は使われていた = 空いているロール\") : TEXT(\"\"));",
]
s = "\n".join(L)
s = rep(s, "	if (!P || P->bIsDecoy) { return false; }\n	R = FMath::Clamp(R, 0, RoleCount() - 1);\n	const int32 Old = P->RoleIdx;\n",
        "	if (!P || P->bIsDecoy) { return false; }\n	R = FMath::Clamp(R, 0, RoleCount() - 1);\n	const int32 Old = P->RoleIdx;\n"
        "	if (R == Old)   // 🔴 監査 段 6 b B-2: 同じロール = 何もしない（再使用と壁を満に戻す抜け道を塞ぐ）\n"
        "	{\n"
        "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] %s: 同じロール = 変えない %s（%s）\"), Why, *P->NameTag, Roles[R].Name);\n"
        "		return true;\n"
        "	}\n", rel)
s = rep(s, "	FString Yield = TEXT(\"なし\");\n	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n	{\n		AXGearCCPawn* D = *It;\n		if (D == P || D->bIsDecoy || D->IsPlayerControlled() || D->Team != P->Team || D->RoleIdx != R || R == Old) { continue; }\n",
        "	// 🔴 監査 段 6 b B-1: bot が譲るのは「その bot が倒れている間か、試合の前」だけ（生きて戦っている bot を満タンにしない・状態を消さない・分身の付いた本物の形を変えない）\n"
        "	const bool bPre = !G || G->MatchStartTime < 0.f || G->Phase == EXGearCCPhase::PreMatch;\n"
        "	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n"
        "	{\n"
        "		const AXGearCCPawn* D = *It;\n"
        "		if (D == P || D->bIsDecoy || D->IsPlayerControlled() || D->Team != P->Team || D->RoleIdx != R) { continue; }\n"
        "		if (!bPre && !D->bDead)\n"
        "		{\n"
        "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] %s: 退けた %s → %s（そのロールの bot %s が戦っている = bot が倒れている間か試合の前だけ譲る）\"), Why, *P->NameTag, Roles[R].Name, *D->NameTag);\n"
        "			return false;\n"
        "		}\n"
        "	}\n"
        "	FString Yield = TEXT(\"なし\");\n	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n	{\n		AXGearCCPawn* D = *It;\n		if (D == P || D->bIsDecoy || D->IsPlayerControlled() || D->Team != P->Team || D->RoleIdx != R) { continue; }\n", rel)
s = s.rstrip("\n") + "\n" + r'''
// ════ 🔴 監査 段 6 b C-1: 名前はログインの中で決める = PlayerState の名前に PC の名前（接続の名前）を入れない ════
FString AXGearCCGameMode::InitNewPlayer(APlayerController* NewPlayerController, const FUniqueNetIdRepl& UniqueId, const FString& Options, const FString& Portal)
{
	const FString Err = Super::InitNewPlayer(NewPlayerController, UniqueId, Options, Portal);
	if (NewPlayerController && NewPlayerController->PlayerState)
	{
		const bool bLocal = NewPlayerController->IsLocalController();
		const FString Nm = bLocal ? XGearPlatform().GetLocalPlayerName() : FString::Printf(TEXT("PLAYER %d"), ++JoinSerial);
		NewPlayerController->PlayerState->SetPlayerName(Nm);
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 名前 = %s（%s・接続の名前は配らない）"), *Nm, bLocal ? TEXT("この機械の人 = 設定の名前") : TEXT("入ってきた人"));
	}
	return Err;
}

void AXGearCCGameMode::ChangeName(AController* Controller, const FString& NewName, bool bNameChange)
{
	if (bNameChange)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] 改名を退けた（試合中の改名は受けない・名前は Steam の段で ID から）"));
		return;
	}
	Super::ChangeName(Controller, NewName, bNameChange);
}
'''
s = rep(s, "static float GXGearCCHudShot = 0.f;\n",
        "static float GXGearCCHudShot = 0.f;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 規則: 乗り換え = 持ち越す + 奥の手 0（D-3 の推し）・被弾の台本のダメージ・得点表の行を分身が居る間に数える
rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "	P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];\n	if (!P->bDead) { P->HP = P->MaxHP; }\n	ResetSkill(P, false);\n}\n",
        "	P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];\n	if (!P->bDead) { P->HP = P->MaxHP; }\n"
        "	ResetSkill(P, true);   // 🔴 監査 段 6 b D-3（推し・Ric が決めること）: 乗り換えは再使用と回数を持ち越す（スキルの時刻はロールごとの欄 = 混ざらない）\n"
        "	P->Sk.Ult = 0.f;       // docs/89 §5【決】乗り換えで奥の手のたまりは 0\n}\n", rel)
s = rep(s, "static float GXGearCCHitTest = 0.f;\n",
        "static float GXGearCCHitTestDmg = 50.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHitTestDmg(TEXT(\"xgear.CCHitTestDmg\"), GXGearCCHitTestDmg,\n"
        "	TEXT(\"CC 段 6 ③ の確かめ: xgear.CCHitTest のダメージ（既定 50 / 5000 = 倒す = 倒れている人の依頼の試し）\"));\n"
        "static float GXGearCCHitTest = 0.f;\n", rel)
s = rep(s, "ApplyDamage(Hm, 50.f, En, TEXT(\"台本 被弾の向き\"))", "ApplyDamage(Hm, GXGearCCHitTestDmg, En, TEXT(\"台本 被弾の向き\"))", rel)
s = rep(s, "	if (!bTabLogged && Pub.Num() > 0)\n",
        "	{\n"
        "		// 🔴 監査 段 6 b C-3: 分身が居る間の全員の行の数（分身の行が混ざっていないか = 分身が出る前の 1 行では空振り）\n"
        "		int32 NDec = 0;\n"
        "		for (const TWeakObjectPtr<AXGearCCPawn>& Dw : DecoyList) { if (Dw.IsValid() && !Dw->bDead) { ++NDec; } }\n"
        "		if (NDec > 0) { TabRowsDecMin = (TabRowsDecMin < 0) ? Pub.Num() : FMath::Min(TabRowsDecMin, Pub.Num()); TabRowsDecMax = FMath::Max(TabRowsDecMax, Pub.Num()); TabDecMax = FMath::Max(TabDecMax, NDec); }\n"
        "	}\n"
        "	if (!bTabLogged && Pub.Num() > 0)\n", rel)
s = rep(s, "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-TAB] %s: 敵に見える得点表で分身を見分けた回数 %d（本物を当てた %d）・機会（名札の同じ機体が 2 以上でコアの内部がちょうど 1）%d 回り（名札の同じ機体が 2 以上 %d 回り = 内部 0 が %d・2 以上が %d）｜ 敵の行の欄 = %s\"),\n	       Why, TabHit, TabHitReal, TabOpp, TabMulti, TabIn0, TabIn2,",
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-DECOY-TAB] %s: 敵に見える得点表で分身を見分けた回数 %d（本物を当てた %d）・機会（名札の同じ機体が 2 以上でコアの内部がちょうど 1）%d 回り（名札の同じ機体が 2 以上 %d 回り = 内部 0 が %d・2 以上が %d）｜ 分身が居る間の全員の行 %d〜%d（分身 最大 %d 体）｜ 既定の 0 は構造上の 0（経路が在る事は陰性対照で示す）｜ 敵の行の欄 = %s\"),\n	       Why, TabHit, TabHitReal, TabOpp, TabMulti, TabIn0, TabIn2, TabRowsDecMin, TabRowsDecMax, TabDecMax,", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	int32 TabOpp = 0, TabHit = 0, TabHitReal = 0, TabMulti = 0, TabIn0 = 0, TabIn2 = 0;\n",
        "	int32 TabOpp = 0, TabHit = 0, TabHitReal = 0, TabMulti = 0, TabIn0 = 0, TabIn2 = 0;\n	int32 TabRowsDecMin = -1, TabRowsDecMax = -1, TabDecMax = 0;   // 監査 段 6 b C-3\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 機体: 手元の行に PlayerState の名前
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 手元: ロールを頼んだ → %s（今 %s）\"), Roles[FMath::Clamp(GXGearCCRoleReq, 0, RoleCount() - 1)].Name, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name);\n",
        "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 手元: ロールを頼んだ → %s（今 %s）｜ 手元の PlayerState の名前 = %s\"), Roles[FMath::Clamp(GXGearCCRoleReq, 0, RoleCount() - 1)].Name, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name,\n"
        "		       GetPlayerState() ? *GetPlayerState()->GetPlayerName() : TEXT(\"?\"));\n", rel)
if "#include \"GameFramework/PlayerState.h\"" not in s:
    s = rep(s, "#include \"XGearCCPawn.h\"\n", "#include \"XGearCCPawn.h\"\n#include \"GameFramework/PlayerState.h\"\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
for r in reg["rpcs"]:
    if r["name"] == "ServerRequestRole":
        r["rate"] = "人の操作のとき（ロール選択・復帰の画面）= 0.5 秒に 1 回まで（越えた分は退ける）"
        r["checks"] = ("口 = 番号の範囲（0〜4）・0.5 秒に 1 回（越えたら [CC-ROLE] 依頼を退けた）。GameMode の AssignRole = 同じロールは何もしない（B-2）・試合中は倒れている間だけ（docs/86 §8・docs/89 §5 の「拠点の中」は未実装 = 厳しい側）・"
                       "チームは変えない・同じチームの人どうしは被らない（退ける）・同じロールの味方の bot は依頼した人の前のロールへ移る（人が優先）= ただし bot が倒れている間か試合の前だけ（B-1 = 生きて戦っている bot は満タンにしない・状態を消さない）・"
                       "乗り換え = 再使用と回数を持ち越し、奥の手のたまりだけ 0（D-3 の推し・docs/89 §5【決】）。🔴 N-2 = 機体は依頼をサーバーだけの欄 PendingRoleReq に留めるだけ")
for r in reg["replicated"]:
    if r["name"] == "AXGearCCTeamState::AllyTabRows":
        r["rate"] = "変わったとき・器の上限 10 /s（与ダメは当たるたびに変わる・制圧の秒と回復は整数 = 1 秒に 1 回程度）"
    if r["name"] == "AXGearCCGameState::TabRows":
        r["rate"] = "変わったとき（撃破・アシスト・被撃破の出来事・ロールの乗り換え・人の出入り）"
        r["note"] = r["note"] + "。🔴 計器 [CC-DECOY-TAB] の既定の 0 は構造上の 0（経路が在る事は陰性対照 xgear.CCTabAll 1 で示す）・行の数は分身が居る間に数える"
    if r["name"] == "AXGearCCPawn::HitFrom":
        r["rate"] = "当たるたび（ドローンの張り付きの間は毎刻み・最長 4 秒）"
        r["note"] = "🔴 段 6 ③: 被弾の向き（撃った機体の今の位置・番号）。書くのは規則の ApplyDamage だけ。🔴 監査 段 6 b C-4: 見通しで位置を絞る版では絞りの対象（今の版は全員の位置を配っている = docs/86 §6 の最後の行）"
for a in reg["team_only_actors"]:
    if a.get("class") == "AXGearCCTeamState":
        for m in ("AllyTabRows", "Spotted"):
            if m not in a["members"]:
                a["members"].append(m)
if not any(r["name"].startswith("APlayerState::PlayerNamePrivate") for r in reg["inherited"]):
    reg["inherited"].append({"name": "APlayerState::PlayerNamePrivate・UniqueId（エンジンの複製）",
                             "to": "全員（PlayerState は bAlwaysRelevant・名前 = 条件なし・UniqueId = COND_InitialOnly）",
                             "rate": "名前 = 変わったとき・UniqueId = 最初の 1 回",
                             "note": "🔴 監査 段 6 b C-1: 名前 = CC の GameMode の InitNewPlayer で決める（この機械の人 = 設定の名前・入ってきた人 = PLAYER n = PC の名前を配らない）・ChangeName（試合中の改名）は退ける。🔴 UniqueId（OSS Null では「ホスト名-…」）は Steam の段で SteamID = 後で"})
if not any(r["name"].startswith("ロールと機体の鍵") for r in reg["server_only_writes"]):
    reg["server_only_writes"].append({"name": "ロールと機体の鍵（RoleIdx・GearKey）", "pattern": "(->|\\.)(RoleIdx|GearKey)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
                                      "allow_files": ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCSkills\\.cpp"]})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")

rel = os.path.join("tools", "net", "xgear_net_audit.py")
p, crlf, s = load(rel)
s = rep(s, "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T21(AXGearCCPawn* P) { P->HitFrom.Serial = 0; }\\n\"),\n",
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T21(AXGearCCPawn* P) { P->HitFrom.Serial = 0; }\\n\"),\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T22(AXGearCCPawn* P) { P->RoleIdx = 4; }\\n\"),   # 🔴 監査 段 6 b: ロールの書き手\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p125")
