# -*- coding: utf-8 -*-
"""Ric 2026-11-20 ②: ネット越しに参加した人のロール選択（被らない・人が優先・bot が譲る）を形 A で通す。
   ・口 = AXGearCCPawn::ServerRequestRole(uint8 R)（Server・Reliable・0.5 秒に 1 回まで・番号の範囲）。届いた依頼は機体のサーバーだけの欄（PendingRoleReq）へ。
     🔴 N-2 = GameMode を読めるのはサーバーだけのファイル → 確かめるのは GameMode の TickRoleRequests（次の回り）。
   ・確かめ（AssignRole）: 試合中は倒れている間だけ（出撃の秒読み・試合の前は何時でも）/ 同じチームの人どうしは被らない（被れば退ける）/
     同じロールの味方の bot は、依頼した人の前のロールへ移る（人が優先）/ 規則が動いていれば HP の上限とスキルの状態を新しいロールへ。
   ・入ってきた人も同じ確かめを通す（bot と被れば bot が譲る）。
   ・手元: 台本 xgear.CCRoleReq <r>（クライアントで 8 秒に 1 回だけ頼む）・自機のロールが届いたら [CC-ROLE] 手元 の行。
   ・陰性対照 = サーバーの xgear.CCRoleHumanHold <r+1>（そのロールの味方の bot を「人」と見なす）→ 依頼は退けられる。"""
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


# ---------------------------------------------------------------- 機体: 口・サーバーだけの欄・手元の台本
rel = os.path.join(X, "XGearCCPawn.h")
p, crlf, s = load(rel)
s = rep(s, "	UFUNCTION(Server, Unreliable) void ServerMove(const FXGearCCNetInputPack& Pack);",
        "	UFUNCTION(Server, Reliable) void ServerRequestRole(uint8 R);   // 🔴 段 6 ②: ロールの依頼（確かめ = GameMode の AssignRole・data/cc_net_registry.json）\n"
        "	int32 PendingRoleReq = -1;     // サーバーだけ（配らない）: 届いたロールの依頼（GameMode が次の回りで確かめる）\n"
        "	float LastRoleReqT = -9.f;     // サーバーだけ: 0.5 秒に 1 回まで\n"
        "	bool bRoleReqSent = false;     // 手元の台本 xgear.CCRoleReq（1 回だけ）\n"
        "	UFUNCTION(Server, Unreliable) void ServerMove(const FXGearCCNetInputPack& Pack);", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "void AXGearCCPawn::OnRep_Config()\n{\n",
        "// 🔴 段 6 ②: ロールの依頼の口（サーバー）= 番号の範囲と回数だけここで見て、残りの確かめは GameMode（N-2 = 機体は GameMode を読まない）\n"
        "static int32 GXGearCCRoleReq = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCRoleReq(TEXT(\"xgear.CCRoleReq\"), GXGearCCRoleReq,\n"
        "	TEXT(\"CC 段 6 ② の台本（クライアント）: 0〜4 = 8 秒にそのロールを 1 回だけ頼む（ServerRequestRole）。既定 -1\"));\n"
        "void AXGearCCPawn::ServerRequestRole_Implementation(uint8 R)\n"
        "{\n"
        "	const float T = GetWorld()->GetTimeSeconds();\n"
        "	if (T - LastRoleReqT < 0.5f || int32(R) >= RoleCount())\n"
        "	{\n"
        "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 依頼を退けた %s（%s・番号 %d）\"), *GetName(), int32(R) >= RoleCount() ? TEXT(\"番号の外\") : TEXT(\"0.5 秒に 1 回まで\"), int32(R));\n"
        "		return;\n"
        "	}\n"
        "	LastRoleReqT = T;\n"
        "	PendingRoleReq = int32(R);\n"
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 依頼が届いた %s → %s（確かめは GameMode）\"), *GetName(), Roles[int32(R)].Name);\n"
        "}\n"
        "\n"
        "void AXGearCCPawn::OnRep_Config()\n{\n", rel)
s = rep(s, "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 設定が届いた %s ｜ チーム %d・役割 %s・鍵 %s・版 %d\"),",
        "	if (IsLocallyControlled() && GetNetMode() == NM_Client) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 手元: 自機のロール = %s（チーム %d）\"), Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name, Team); }   // 🔴 段 6 ②\n"
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 設定が届いた %s ｜ チーム %d・役割 %s・鍵 %s・版 %d\"),", rel)
s = rep(s, "void AXGearCCPawn::Tick(float DeltaSeconds)\n{\n",
        "void AXGearCCPawn::Tick(float DeltaSeconds)\n{\n"
        "	// 🔴 段 6 ② の台本（クライアント）: xgear.CCRoleReq <r> = 設定が届いた後の 8 秒に 1 回だけ頼む\n"
        "	if (GXGearCCRoleReq >= 0 && !bRoleReqSent && GetNetMode() == NM_Client && IsLocallyControlled() && ConfigSerial > 0 && GetWorld()->GetTimeSeconds() >= 8.f)\n"
        "	{\n"
        "		bRoleReqSent = true;\n"
        "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 手元: ロールを頼んだ → %s（今 %s）\"), Roles[FMath::Clamp(GXGearCCRoleReq, 0, RoleCount() - 1)].Name, Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name);\n"
        "		ServerRequestRole(uint8(FMath::Clamp(GXGearCCRoleReq, 0, RoleCount() - 1)));\n"
        "	}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 規則: ロールが変わったときの HP とスキル
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	int64 ShotsFired = 0, ShotsHit = 0;         // 弾（サーバー）: 撃った数・敵の機体に当たった数\n",
        "	int64 ShotsFired = 0, ShotsHit = 0;         // 弾（サーバー）: 撃った数・敵の機体に当たった数\n"
        "	void OnRoleChanged(AXGearCCPawn* P);        // 🔴 段 6 ②: ロールが変わった = HP の上限とスキルの状態を新しいロールへ\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = s.rstrip("\n") + "\n" + r'''
// 🔴 段 6 ②: ロールが変わった（出撃の秒読み・倒れている間）= HP の上限とスキルの状態を新しいロールへ
void UXGearCCRules::OnRoleChanged(AXGearCCPawn* P)
{
	if (!P || P->bIsDecoy) { return; }
	P->MaxHP = RoleHP[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)];
	if (!P->bDead) { P->HP = P->MaxHP; }
	ResetSkill(P, false);
}
'''
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- GameMode: 確かめと当てる
rel = os.path.join(X, "XGearCCGameMode.h")
p, crlf, s = load(rel)
s = rep(s, "	void TickFlow(float Dt);\n",
        "	void TickFlow(float Dt);\n"
        "	// 🔴 段 6 ②: ロールの依頼（人どうしは被らない・人が優先 = bot が譲る・試合中は倒れている間だけ）\n"
        "	void TickRoleRequests();\n"
        "	bool AssignRole(class AXGearCCPawn* P, int32 R, const TCHAR* Why, bool bForce);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
s = rep(s, "static int32 GXGearCCFlowRig = 0;\n",
        "static int32 GXGearCCRoleHumanHold = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCRoleHumanHold(TEXT(\"xgear.CCRoleHumanHold\"), GXGearCCRoleHumanHold,\n"
        "	TEXT(\"CC 段 6 ② の陰性対照: ロール番号 + 1（1〜5）= そのロールの味方の bot を「人」と見なす → そのロールの依頼は退けられる。既定 0\"));\n"
        "static int32 GXGearCCFlowRig = 0;\n", rel)
s = rep(s, "	TickFlow(DeltaSeconds);   // 🔴 段 6: CORE CONQUEST の導線（規則の口の前 = ロールを当ててから始める）\n",
        "	TickFlow(DeltaSeconds);   // 🔴 段 6: CORE CONQUEST の導線（規則の口の前 = ロールを当ててから始める）\n	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n", rel)
s = rep(s, "			NP->NameTag = ((*It)->PlayerState",
        "			AssignRole(NP, RoleSel, TEXT(\"入ってきた\"), true);   // 🔴 段 6 ②: 入ってきた人も被らない（同じロールの味方の bot が譲る）\n"
        "			NP->NameTag = ((*It)->PlayerState", rel)
IMPL = r'''
// ════ 🔴 段 6 ②: ロールの依頼（サーバー）════
void AXGearCCGameMode::TickRoleRequests()
{
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		if (It->PendingRoleReq < 0) { continue; }
		const int32 R = It->PendingRoleReq;
		It->PendingRoleReq = -1;
		AssignRole(*It, R, TEXT("依頼（ServerRequestRole）"), false);
	}
}

bool AXGearCCGameMode::AssignRole(AXGearCCPawn* P, int32 R, const TCHAR* Why, bool bForce)
{
	if (!P || P->bIsDecoy) { return false; }
	R = FMath::Clamp(R, 0, RoleCount() - 1);
	const int32 Old = P->RoleIdx;
	const AXGearCCGameState* G = AXGearCCGameState::Get(GetWorld());
	if (!bForce && G && G->MatchStartTime >= 0.f && G->Phase != EXGearCCPhase::PreMatch && !P->bDead)
	{
		UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 退けた %s → %s（試合中は倒れている間 = 復帰の画面でだけ）"), Why, *P->NameTag, Roles[R].Name);
		return false;
	}
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* O = *It;
		if (O == P || O->bIsDecoy || O->Team != P->Team || O->RoleIdx != R) { continue; }
		const bool bHuman = O->IsPlayerControlled() || (GXGearCCRoleHumanHold == R + 1);   // 陰性対照 = その bot を人と見なす
		if (bHuman)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 退けた %s → %s（同じチームの人 %s が使っている%s）"), Why, *P->NameTag, Roles[R].Name, *O->NameTag,
			       O->IsPlayerControlled() ? TEXT("") : TEXT("・xgear.CCRoleHumanHold の陰性対照"));
			return false;
		}
	}
	FString Yield = TEXT("なし");
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)
	{
		AXGearCCPawn* D = *It;
		if (D == P || D->bIsDecoy || D->IsPlayerControlled() || D->Team != P->Team || D->RoleIdx != R || R == Old) { continue; }
		D->RoleIdx = Old;   // 人が優先 = bot は依頼した人の前のロールへ移る
		D->GearKey = GearKeyForRole(Old);
		D->ApplyGear(D->GearKey);
		D->ApplyRole(Old);
		D->ApplyTeamLook();
		if (Rules) { Rules->OnRoleChanged(D); }
		Yield = FString::Printf(TEXT("%s（%s → %s）"), *D->NameTag, Roles[R].Name, Roles[Old].Name);
	}
	P->Configure(P->Team, R, GearKeyForRole(R));
	if (Rules) { Rules->OnRoleChanged(P); }
	int32 Dup = 0;
	TSet<int32> Seen;
	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->Team == P->Team && !It->bIsDecoy) { if (Seen.Contains(It->RoleIdx)) { ++Dup; } Seen.Add(It->RoleIdx); } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-ROLE] %s: 認めた %s %s → %s ｜ 譲った bot = %s ｜ 自分のチームのロールの重なり %d"), Why, *P->NameTag, Roles[FMath::Clamp(Old, 0, RoleCount() - 1)].Name, Roles[R].Name, *Yield, Dup);
	return true;
}
'''
s = s.rstrip("\n") + "\n" + IMPL
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
if "ServerRequestRole" not in {r["name"] for r in reg["rpcs"]}:
    reg["rpcs"].append({"name": "ServerRequestRole", "class": "AXGearCCPawn", "dir": "Server", "reliable": True,
                        "rate": "人の操作のとき（ロール選択・復帰の画面）= 0.5 秒に 1 回まで",
                        "checks": "口 = 番号の範囲（0〜4）・0.5 秒に 1 回（越えたら [CC-ROLE] 依頼を退けた）。GameMode の AssignRole = 試合中は倒れている間だけ・同じチームの人どうしは被らない（被れば退ける）・同じロールの味方の bot は依頼した人の前のロールへ移る（人が優先）・規則の HP の上限とスキルを新しいロールへ。🔴 N-2 = 機体は依頼をサーバーだけの欄 PendingRoleReq に留めるだけ"})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p121")
