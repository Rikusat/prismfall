# -*- coding: utf-8 -*-
"""監査役の段 1 の報告（tools/look/cc_final/net_audit_stage1.md）のうち、今 直す物:
   B-1 CoreInsideA / CoreInsideB を全員向けから外す（分身を数えない数 = 見えている数と引き算すると分身が分かる）→ 配るのは「争奪か」の 1 ビット
   B-2 台帳の頻度を実装から読んだ値に + 持ち主の状態（PlayerState）は 10 /s に上げる（既定 1 /s = チーム・ロール・復帰の時刻が最長 1 秒遅れる）
   T-1 サーバーだけが書く値の型を新しい器の名前に（試合の状態・持ち主の状態）
   D-2 継いだ複製（APawn の既定の動きの複製）を台帳に書く（鍵 inherited・道具はまだ読まない）
   + 敵に配らない名前に CoreInside"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCGameState.h", [
    ("	UPROPERTY(Replicated) uint8 CoreInsideA = 0;           // 内部に居る数（床から 2.5 m 以内・飛行と分身は数えない）\n"
     "	UPROPERTY(Replicated) uint8 CoreInsideB = 0;\n",
     "	// 🔴 監査役 B-1（N-10）: 内部に居る数は配らない（分身を数えない数 = 敵は「見えている数」と引き算して分身の有無を推せる）。配るのは「争奪か」の 1 ビットだけ。\n"
     "	//    数そのものはサーバーの規則が持つ（複製しない = クライアントでは既定の 0 のまま・読まない）\n"
     "	UPROPERTY(Replicated) bool bCoreContested = false;     // 争奪（両チームの本物が内部に居る）\n"
     "	uint8 CoreInsideCountA = 0, CoreInsideCountB = 0;      // サーバーだけ（床から 2.5 m 以内・飛行と分身は数えない）\n"),
    ("	bool IsContested() const { return CoreInsideA > 0 && CoreInsideB > 0; }\n", "	bool IsContested() const { return bCoreContested; }\n"),
    ("	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;\n	UPROPERTY(Replicated) int8 Team = 0;",
     "	AXGearCCPlayerState();   // 🔴 監査役 B-2: 配る上限を 10 /s に（エンジンの既定は 1 /s = チーム・ロール・復帰の時刻が最長 1 秒遅れる）\n"
     "	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;\n	UPROPERTY(Replicated) int8 Team = 0;"),
])
fix("XGearCCGameState.cpp", [
    ("	DOREPLIFETIME(AXGearCCGameState, CoreInsideA);\n	DOREPLIFETIME(AXGearCCGameState, CoreInsideB);\n",
     "	DOREPLIFETIME(AXGearCCGameState, bCoreContested);\n"),
    ("void AXGearCCPlayerState::GetLifetimeReplicatedProps(",
     "AXGearCCPlayerState::AXGearCCPlayerState()\n{\n	SetNetUpdateFrequency(10.f);   // 台帳（data/cc_net_registry.json）の頻度と同じ数\n}\n\nvoid AXGearCCPlayerState::GetLifetimeReplicatedProps("),
])

rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
rows = [r for r in reg["replicated"] if r["name"] not in ("AXGearCCGameState::CoreInsideA", "AXGearCCGameState::CoreInsideB")]
rows.append({"name": "AXGearCCGameState::bCoreContested", "to": "全員", "rate": "", "note": "争奪か（1 ビット）。内部に居る数そのものは配らない（N-10 = 分身の有無を推せる）"})
for r in rows:
    if r["name"].startswith("AXGearCCGameState::"):
        r["rate"] = "変わったとき・上限 10 /s（AInfo の既定 = コードで未指定）"
    elif r["name"].startswith("AXGearCCPlayerState::"):
        r["rate"] = "変わったとき・上限 10 /s（AXGearCCPlayerState の ctor = SetNetUpdateFrequency(10)）"
reg["replicated"] = rows
if "CoreInside" not in reg["team_only"]:
    reg["team_only"].append("CoreInside")
names = {e["name"] for e in reg["server_only_writes"]}
if "試合の状態（GameState の欄）" not in names:
    reg["server_only_writes"].append({
        "name": "試合の状態（GameState の欄）",
        "pattern": "(->|\\.)(Phase|MatchStartTime|MatchLengthSec|EndgameAtSec|EndedTime|ScoreA|ScoreB|TargetScore|CoreCapTeam|bCoreContested|CoreInsideCount[AB]|SubCapTeam[01]|SubProgress[01]|Winner)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
        "allow_files": ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp"]})
    reg["server_only_writes"].append({
        "name": "持ち主の状態（PlayerState の欄）",
        "pattern": "(->|\\.)(Kills|Assists|Deaths|CaptureSec|DamageDealt|HealingDone|RespawnAtTime|bIsBot)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
        "allow_files": ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCCombat\\.cpp"]})
reg["inherited"] = [{
    "name": "AXGearCCPawn（APawn の既定 = bReplicates・動きの複製）",
    "to": "全員",
    "rate": "上限 100 /s（APawn の既定・サーバーの回る回数まで）",
    "note": "コードで切っていない = 生きている（監査役 D-2）。段 2 で「切って自前の状態を配る」と決めて、この行を書き直す。大きさは未測定。🔴 道具はこの鍵をまだ読まない"}]
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry rows=%d" % len(rows))
print("ok p18")
