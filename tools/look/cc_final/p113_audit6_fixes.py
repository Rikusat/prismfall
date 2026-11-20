# -*- coding: utf-8 -*-
"""監査 段 6 の直し（net_audit_stage6_a.md）。直す前の再現 = p112 の計器: 送る直前に CCStats が 1363 / 1363 回違う（B-1）・
   相手の居ない E を 3 秒でスタンビームの音 311 回（C-1）。
   B-1【直してから進む】成績（CCStats）を持ち主だけへ（COND_OwnerOnly）・分身への写しを消す。リザルトの個人の表は、規則が試合の終わりに 1 回
        GameState に書く最終の行（FinalRows = 名札・チーム・ロール・成績・分身は入れない）から描く（親でも離れたクライアントでも同じ）。
   B-2 制圧の秒と回復は、サーバーの手元の float で数え、配る欄は整数に丸めて書く（変わるのは 1 秒に 1 回程度）。
   C-1 スタンビームの「使った回数」は、繋がったとき・押した瞬間だけ（波括弧の外に出ていた = p107 の差し込みの誤り）。
   C-2 HUD の「ブースト %」と音は手元の運動（Move->BoostMeter = 前からの棒と同じ）を読む（NetOwn は親 = Standalone では書かれない）。
   C-3 HUD はサーバーだけの欄 bIsDecoy を読まない = 味方の列と分身が割れる音は味方だけに届く器（TeamState::Decoys）から。リザルトは FinalRows。
   C-9 台帳の見張りの形（後置・素の書き込み・PreEndTime・FinalRows）+ 道具の陰性対照の例。"""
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


# ---------------------------------------------------------------- 最終の行の型
rel = os.path.join(X, "XGearCCNet.h")
p, crlf, s = load(rel)
m = re.search(r"struct FXGearCCStats\n\{.*?\n\};\n", s, re.S)
if not m:
    raise SystemExit("PATCH FAIL FXGearCCStats not found")
s = s[:m.end()] + ("\n// 🔴 監査 段 6 B-1: リザルトの個人の表の 1 行（規則が試合の終わりに 1 回 GameState へ書く・分身は入れない）\n"
                   "USTRUCT()\nstruct FXGearCCFinalRow\n{\n	GENERATED_BODY()\n"
                   "	UPROPERTY() FString Name;\n	UPROPERTY() int8 Team = 0;\n	UPROPERTY() uint8 Role = 0;\n	UPROPERTY() FXGearCCStats Stats;\n};\n") + s[m.end():]
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameState.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY(Replicated) TArray<uint16> ScoreHistB;\n",
        "	UPROPERTY(Replicated) TArray<uint16> ScoreHistB;\n"
        "	UPROPERTY(Replicated) TArray<FXGearCCFinalRow> FinalRows;   // 🔴 監査 段 6 B-1: リザルトの個人の表（試合の終わりに 1 回・分身は入れない）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCGameState, PreEndTime);\n", "	DOREPLIFETIME(AXGearCCGameState, PreEndTime);\n	DOREPLIFETIME(AXGearCCGameState, FinalRows);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 機体: 成績は持ち主だけ・丸める前の数（サーバーだけ）
rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCPawn, CCStats);\n",
        "	DOREPLIFETIME_CONDITION(AXGearCCPawn, CCStats, COND_OwnerOnly);   // 🔴 監査 段 6 B-1: 持ち主だけ（全員へ配ると分身が見分けられる = N-10）。リザルトは GameState::FinalRows\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCPawn.h")
p, crlf, s = load(rel)
s = rep(s, "	UPROPERTY(Replicated) FXGearCCStats CCStats; // 🔴 段 6: 成績（全員 = 得点表・リザルト）。影分身は本物の写し（毎回り）\n",
        "	UPROPERTY(Replicated) FXGearCCStats CCStats; // 🔴 段 6: 成績（🔴 監査 段 6 B-1 = 持ち主だけ・分身には写さない・リザルトは GameState::FinalRows）\n"
        "	float StatCapAcc = 0.f, StatHealAcc = 0.f;   // 🔴 監査 段 6 B-2: 制圧の秒・回復の丸める前の数（サーバーだけ・配らない）\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 規則: 制圧の秒（丸めて書く）・最終の行
rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "if (InCore(*It)) { ++N[FMath::Clamp(It->Team, 0, 1)]; It->CCStats.CaptureSec += Dt; } }   // 🔴 段 6: 制圧の秒（成績）",
        "if (InCore(*It)) { ++N[FMath::Clamp(It->Team, 0, 1)]; It->StatCapAcc += Dt; const float Qc = FMath::FloorToFloat(It->StatCapAcc); if (It->CCStats.CaptureSec != Qc) { It->CCStats.CaptureSec = Qc; } } }   // 🔴 段 6: 制圧の秒（成績）・監査 段 6 B-2 = 整数に丸めて書く", rel)
s = rep(s, "	GS->Winner = int8(Win);\n	SetFrozenAll(true);\n",
        "	GS->Winner = int8(Win);\n"
        "	// 🔴 監査 段 6 B-1: リザルトの個人の表 = 最終の行を 1 回だけ書く（分身は入れない・成績は持ち主だけの欄なので、ここで全員へ配る）\n"
        "	GS->FinalRows.Reset();\n"
        "	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n"
        "	{\n"
        "		if (It->bIsDecoy || It->MaxHP <= 0.f) { continue; }\n"
        "		FXGearCCFinalRow& R = GS->FinalRows.AddDefaulted_GetRef();\n"
        "		R.Name = It->NameTag;\n"
        "		R.Team = int8(It->Team);\n"
        "		R.Role = uint8(It->RoleIdx);\n"
        "		R.Stats = It->CCStats;\n"
        "		R.Stats.CaptureSec = FMath::FloorToFloat(It->StatCapAcc);\n"
        "		R.Stats.Healing = FMath::FloorToFloat(It->StatHealAcc);\n"
        "	}\n"
        "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] リザルトの個人の表 = 最終の行 %d（分身は入れない）\"), GS->FinalRows.Num());\n"
        "	SetFrozenAll(true);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- スキル: 分身へ写さない・回復は丸めて書く・スタンビームの括弧
rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "	D->NameTag = Of->NameTag;   // 🔴 段 6: 名札と成績も本物の写し\n	D->CCStats = Of->CCStats;\n",
        "	D->NameTag = Of->NameTag;   // 🔴 段 6: 名札は本物の写し（成績は持ち主だけの欄 = 写さない = 監査 段 6 B-1）\n", rel)
s = rep(s, "			if (Of) { D->CCStats = Of->CCStats; }   // 🔴 段 6: 成績は毎回り写す（本物が撃破を取っても同じ表に見える）\n", "", rel)
s = rep(s, "	if (From) { From->Sk.UltAcc += Done / Skill::UltPerAmount; From->CCStats.Healing += Done; }   // 回復 40 ごとに奥の手 +1・成績\n",
        "	if (From)\n	{\n		From->Sk.UltAcc += Done / Skill::UltPerAmount;   // 回復 40 ごとに奥の手 +1\n"
        "		From->StatHealAcc += Done;   // 成績（🔴 監査 段 6 B-2 = 整数に丸めて書く）\n"
        "		const float Qh = FMath::FloorToFloat(From->StatHealAcc);\n"
        "		if (From->CCStats.Healing != Qh) { From->CCStats.Healing = Qh; }\n	}\n", rel)
s = rep(s, "		if (K.BeamFoe.IsValid() || bEDown)   // 行は、繋がったときと、押した瞬間に相手が居なかったときだけ\n"
           "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f スタンビーム %s → %s\"), T, *P->GetName(), K.BeamFoe.IsValid() ? *K.BeamFoe->GetName() : TEXT(\"（照準の先に敵が居ない）\"));\n"
           "		P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）\n",
        "		if (K.BeamFoe.IsValid() || bEDown)   // 行と「使った」は、繋がったときと、押した瞬間に相手が居なかったときだけ（🔴 監査 段 6 C-1 = 括弧の外で毎刻み増えていた）\n"
        "		{\n"
        "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f スタンビーム %s → %s\"), T, *P->GetName(), K.BeamFoe.IsValid() ? *K.BeamFoe->GetName() : TEXT(\"（照準の先に敵が居ない）\"));\n"
        "			P->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）\n"
        "		}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- HUD: ブースト・分身・リザルト
rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "int32(Me->NetSkill.Ult), FMath::RoundToInt(Me->NetOwn.BoostMeter * 100.f)), FLinearColor(0.8f, 0.9f, 1.f), 0.95f);",
        "int32(Me->NetSkill.Ult), FMath::RoundToInt((Me->Move ? Me->Move->BoostMeter : Me->NetOwn.BoostMeter) * 100.f)), FLinearColor(0.8f, 0.9f, 1.f), 0.95f);   // 🔴 監査 段 6 C-2: 手元の運動", rel)
s = rep(s, "	const float Bm = Me->NetOwn.BoostMeter;\n", "	const float Bm = Me->Move ? Me->Move->BoostMeter : Me->NetOwn.BoostMeter;   // 🔴 監査 段 6 C-2: 手元の運動（NetOwn は親 = Standalone では書かれない）\n", rel)
s = rep(s, "for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !It->bIsDecoy && It->MaxHP > 0.f) { Al.Add(*It); } }",
        "for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (*It != Me && It->Team == Mine && !(MyTs && MyTs->Decoys.Contains(*It)) && It->MaxHP > 0.f) { Al.Add(*It); } }   // 🔴 監査 段 6 C-3: 分身は味方だけの器で見分ける", rel)
s = rep(s, "	for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (It->bIsDecoy && !It->bDead) { ++Decoys; } }\n",
        "	for (TActorIterator<AXGearCCTeamState> It(W); It; ++It) { if (It->Team == Me->Team) { Decoys = It->Decoys.Num(); } }   // 🔴 監査 段 6 C-3: 味方の分身だけ（味方だけに届く器 = 親とクライアントで同じ）\n", rel)
OLD_RES = ("		TArray<const AXGearCCPawn*> Ps;\n"
           "		for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (It->MaxHP > 0.f && !It->bIsDecoy) { Ps.Add(*It); } }\n"
           "		Ps.Sort([Mine](const AXGearCCPawn& A, const AXGearCCPawn& B) { if ((A.Team == Mine) != (B.Team == Mine)) { return A.Team == Mine; } return A.NameTag < B.NameTag; });\n"
           "		for (int32 i = 0; i < Ps.Num(); ++i)\n"
           "		{\n"
           "			const AXGearCCPawn* P = Ps[i];\n"
           "			const float Ry = Ty + Rh * float(i);\n"
           "			const FLinearColor Tc = XGearCCCfg::TeamColor(P->Team, Mine);\n"
           "			const FXGearCCStats& St2 = P->CCStats;\n"
           "			const FString Cells[8] = { P == Me ? FString::Printf(TEXT(\"%s（自分）\"), *P->NameTag) : P->NameTag, Roles[FMath::Clamp(int32(P->RoleIdx), 0, RoleCount() - 1)].Name,\n")
NEW_RES = ("		// 🔴 監査 段 6 B-1・C-3: リザルトの個人の表 = 規則が試合の終わりに 1 回書いた最終の行（GameState::FinalRows = 分身は入れない・親とクライアントで同じ）\n"
           "		TArray<FXGearCCFinalRow> Ps = GSf->FinalRows;\n"
           "		Ps.Sort([Mine](const FXGearCCFinalRow& A, const FXGearCCFinalRow& B) { if ((A.Team == Mine) != (B.Team == Mine)) { return A.Team == Mine; } return A.Name < B.Name; });\n"
           "		if (Ps.Num() == 0) { Text(Tx, Ty, TEXT(\"集計を待っている\"), Dim, 0.9f, false); }\n"
           "		for (int32 i = 0; i < Ps.Num(); ++i)\n"
           "		{\n"
           "			const FXGearCCFinalRow& P = Ps[i];\n"
           "			const float Ry = Ty + Rh * float(i);\n"
           "			const FLinearColor Tc = XGearCCCfg::TeamColor(P.Team, Mine);\n"
           "			const FXGearCCStats& St2 = P.Stats;\n"
           "			const bool bMe = (P.Team == Mine && P.Name == Me->NameTag);\n"
           "			const FString Cells[8] = { bMe ? FString::Printf(TEXT(\"%s（自分）\"), *P.Name) : P.Name, Roles[FMath::Clamp(int32(P.Role), 0, RoleCount() - 1)].Name,\n")
s = rep(s, OLD_RES, NEW_RES, rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 台帳（C-9）
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
for r in reg["replicated"]:
    if r["name"] == "AXGearCCPawn::CCStats":
        r["to"] = "持ち主だけ（COND_OwnerOnly）"
        r["rate"] = "変わったとき（撃破・アシスト・被撃破・与ダメは出来事のとき・制圧の秒と回復は整数に丸めて書く = 1 秒に 1 回程度）"
        r["note"] = "🔴 段 6: 成績。🔴 監査 段 6 B-1 = 全員へ配ると分身が見分けられた（送る直前に 1363 / 1363 回違う）→ 持ち主だけ・分身には写さない。リザルトの表は GameState::FinalRows。書くのはサーバーの規則だけ"
    if r["name"] == "AXGearCCPawn::NetSkill":
        r["note"] = "EN・奥の手・回数・再使用の明ける時刻・🔴 段 6: 使った回数 UseQ / UseE / UseF（uint8・8 ビットで回る・手元の音が変わり目を見る・14 の発動点 = XGearCCSkills.cpp。突進の Q と飛行は運動の状態で見る）。🔴 敵に配らない（N-10）"
if "AXGearCCGameState::FinalRows" not in {r["name"] for r in reg["replicated"]}:
    reg["replicated"].append({"name": "AXGearCCGameState::FinalRows", "to": "全員", "rate": "試合の終わりに 1 回",
                              "note": "🔴 監査 段 6 B-1: リザルトの個人の表（名札・チーム・ロール・成績・分身は入れない）。書くのは規則の EndMatch だけ"})
W = {
    "試合の状態（GameState の欄）": "(->|\\.)(Phase|MatchStartTime|PreEndTime|MatchLengthSec|EndgameAtSec|EndedTime|ScoreA|ScoreB|TargetScore|CoreCapTeam|bCoreContested|CoreInsideCount[AB]|SubCapTeam[01]|SubProgress[01]|Winner|BridgeFallTime)\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
    "成績（CCStats）": "(->|\\.|^|[^\\w>.])CCStats(\\.\\w+)?\\s*(=[^=]|\\+=|-=|\\+\\+|--)|(\\+\\+|--)\\s*[\\w.>()\\-]*CCStats\\.",
    "名札（NameTag）": "(->|\\.|^|[^\\w>.])NameTag\\s*(=[^=]|\\+=)|(->|\\.)NameTag\\.(Append|AppendChars|InsertAt|RemoveAt|Reset|Empty|ReplaceInline)\\w*\\s*\\(",
    "点の推移（ScoreHist）": "(->|\\.)ScoreHist[AB]\\.(Add|AddUnique|AddZeroed|Emplace|Insert|Push|Pop|RemoveAt|RemoveAtSwap|Reset|Empty|SetNum)\\w*\\s*\\(|(->|\\.|^|[^\\w>.])ScoreHist[AB]\\s*(\\[[^\\]]*\\])?\\s*(=[^=]|\\+=|-=|\\+\\+|--)",
}
found = set()
for r in reg["server_only_writes"]:
    if r["name"] in W:
        r["pattern"] = W[r["name"]]
        found.add(r["name"])
if found != set(W):
    raise SystemExit("PATCH FAIL registry names %s" % (set(W) - found))
if "リザルトの最終の行（FinalRows）" not in {r["name"] for r in reg["server_only_writes"]}:
    reg["server_only_writes"].append({"name": "リザルトの最終の行（FinalRows）",
                                      "pattern": "(->|\\.)FinalRows\\.(Add|AddDefaulted|AddUnique|AddZeroed|Emplace|Insert|Push|Pop|RemoveAt|Reset|Empty|SetNum)\\w*\\s*\\(|(->|\\.|^|[^\\w>.])FinalRows\\s*(\\[[^\\]]*\\])?\\s*(=[^=]|\\+=)",
                                      "allow_files": ["XGearCCRules\\.cpp"]})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")

# ---------------------------------------------------------------- 道具の陰性対照の例（C-9）
rel = os.path.join("tools", "net", "xgear_net_audit.py")
p, crlf, s = load(rel)
s = rep(s, "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T5(AXGearCCPawn* P) { P->HP = 9999.f; }\\n\"),\n",
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T5(AXGearCCPawn* P) { P->HP = 9999.f; }\\n\"),\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T12(AXGearCCPawn* P) { P->CCStats.Kills++; }\\n\"),   # 🔴 監査 段 6 C-9: 後置\n"
        "            (\"n1_server_only_writes\", \"XGearCCPawn.cpp\", \"\\nstatic void _T13() { FString NameTag; NameTag = TEXT(\\\"x\\\"); }\\n\"),   # 素の書き込み\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T14(AXGearCCGameState* G) { G->PreEndTime = 0.f; }\\n\"),\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T15(AXGearCCGameState* G) { G->ScoreHistA[0] = 1; }\\n\"),\n"
        "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T16(AXGearCCGameState* G) { G->FinalRows.Reset(); }\\n\"),\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p113")
