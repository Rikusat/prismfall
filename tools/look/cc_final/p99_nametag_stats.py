# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-a: 名札・成績・点の推移（docs/89 §7.3「味方 = 名札 + HP の棒（常時）・敵 = 2 秒以内に当てた敵・スキャン中の敵だけ」・Tab の得点表・§8 のリザルトの個人の表と点の推移）。
   🔴 名札 = CC の欄（エンジンの PlayerState は段 4 の閉じで持ち主だけにした = 他の人の機体では引けない）。人 = その接続の名前（手元の親 = プラットフォームの名前）/ bot = 名簿。
   🔴 成績 = 機体の欄（bot と分身は PlayerState を持たない = 8 機の表は機体から引く）。影分身は名札も成績も本物の写し（成績は毎回り写す = [CC-DECOY-REP] の名札の欄に入る）。
   点の推移 = 規則が 10 秒ごとに両チームの点を GameState の並びへ（リザルトの線）。"""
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


# ================================================================ XGearCCNet.h（成績の構造体）
rel = os.path.join(X, "XGearCCNet.h")
p, crlf, s = load(rel)
s = rep(s, "USTRUCT()\nstruct FXGearCCNetPose\n{\n",
        "// 🔴 段 6（docs/89 §7.3 の Tab・§8 のリザルト）: 機体ごとの成績（全員に配る = 得点表）。書くのはサーバーの規則だけ\n"
        "USTRUCT()\n"
        "struct FXGearCCStats\n"
        "{\n"
        "	GENERATED_BODY()\n"
        "	UPROPERTY() uint16 Kills = 0;\n"
        "	UPROPERTY() uint16 Assists = 0;\n"
        "	UPROPERTY() uint16 Deaths = 0;\n"
        "	UPROPERTY() float CaptureSec = 0.f;   // コアの制圧に数えられていた秒\n"
        "	UPROPERTY() float Damage = 0.f;       // 敵に入れたダメージ\n"
        "	UPROPERTY() float Healing = 0.f;      // 味方を治した量\n"
        "};\n"
        "\n"
        "USTRUCT()\n"
        "struct FXGearCCNetPose\n{\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ XGearCCPawn.h / .cpp
rel = os.path.join(X, "XGearCCPawn.h")
p, crlf, s = load(rel)
s = rep_line(s, "	UPROPERTY(Replicated) float MaxHP = 0.f;",
             "	UPROPERTY(Replicated) float MaxHP = 0.f;     // 0 = 規則が動いていない（確認部屋）\n"
             "	UPROPERTY(Replicated) FString NameTag;       // 🔴 段 6: 名札（全員 = CC の欄。エンジンの PlayerState は持ち主だけ）。影分身は本物の写し\n"
             "	UPROPERTY(Replicated) FXGearCCStats CCStats; // 🔴 段 6: 成績（全員 = 得点表・リザルト）。影分身は本物の写し（毎回り）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCPawn, MaxHP);\n",
        "	DOREPLIFETIME(AXGearCCPawn, MaxHP);\n	DOREPLIFETIME(AXGearCCPawn, NameTag);\n	DOREPLIFETIME(AXGearCCPawn, CCStats);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ GameState（点の推移）
rel = os.path.join(X, "XGearCCGameState.h")
p, crlf, s = load(rel)
s = rep_line(s, "	UPROPERTY(Replicated) int8 Winner = -1;",
             "	UPROPERTY(Replicated) int8 Winner = -1;                // −1 = 未定 / 0 = A / 1 = B / 2 = 引き分け\n"
             "	UPROPERTY(Replicated) TArray<uint16> ScoreHistA;       // 🔴 段 6: 点の推移（10 秒ごと・リザルトの線 = docs/89 §8）\n"
             "	UPROPERTY(Replicated) TArray<uint16> ScoreHistB;\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCGameState.cpp")
p, crlf, s = load(rel)
s = rep(s, "	DOREPLIFETIME(AXGearCCGameState, Winner);\n",
        "	DOREPLIFETIME(AXGearCCGameState, Winner);\n	DOREPLIFETIME(AXGearCCGameState, ScoreHistA);\n	DOREPLIFETIME(AXGearCCGameState, ScoreHistB);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ GameMode（名札を付ける）
rel = os.path.join(X, "XGearCCGameMode.cpp")
p, crlf, s = load(rel)
if "#include \"XGearPlatform.h\"" not in s:
    s = rep(s, "#include \"XGearCCGameMode.h\"\n", "#include \"XGearCCGameMode.h\"\n#include \"XGearPlatform.h\"   // 🔴 段 6: 名札（手元の親の名前）\n", rel)
s = rep(s, "		D->GearKey = GearKeyForRole(D->RoleIdx);\n		D->FinishSpawning(T);\n",
        "		D->GearKey = GearKeyForRole(D->RoleIdx);\n"
        "		{\n"
        "			// 🔴 段 6: bot の名札（ロビーの名簿と同じ形の名前）\n"
        "			static const TCHAR* BotNames[] = { TEXT(\"VESPER\"), TEXT(\"KLIO\"), TEXT(\"NOX\"), TEXT(\"HARROW\"), TEXT(\"SABLE\"), TEXT(\"ORRERY\"), TEXT(\"QUILL\"), TEXT(\"MIRE\"), TEXT(\"ASHEN\"), TEXT(\"TALON\") };\n"
        "			D->NameTag = BotNames[Dummies.Num() % UE_ARRAY_COUNT(BotNames)];\n"
        "		}\n"
        "		D->FinishSpawning(T);\n", rel)
s = rep(s, "		Me->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n		Me->bSpawnPlaced = true;\n",
        "		Me->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n"
        "		Me->NameTag = XGearPlatform().GetLocalPlayerName();   // 🔴 段 6: 名札（手元の親 = プラットフォームの名前）\n"
        "		Me->bSpawnPlaced = true;\n", rel)
s = rep(s, "			NP->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n",
        "			NP->Configure(PlayerTeam, RoleSel, GearKeyForRole(RoleSel));\n"
        "			NP->NameTag = ((*It)->PlayerState && !(*It)->PlayerState->GetPlayerName().IsEmpty()) ? (*It)->PlayerState->GetPlayerName() : FString(TEXT(\"PLAYER\"));   // 🔴 段 6: 名札（その接続の名前）\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 規則（成績・点の推移）
rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "	if (From && (From == Target || From->Team == Target->Team)) { FFDamage += Dealt; } else if (From) { FoeDamage += Dealt; }   // 🔴 [CC-FF] の数\n",
        "	if (From && (From == Target || From->Team == Target->Team)) { FFDamage += Dealt; } else if (From) { FoeDamage += Dealt; From->CCStats.Damage += Dealt; }   // 🔴 [CC-FF] の数・成績\n", rel)
s = rep(s, "		for (AXGearCCPawn* C : Cred) { if (C->RoleIdx == 0 && C->Move && !C->bDead) { C->Move->DashCdT *= Skill::TailwindK; ++Tailwinds; } }\n",
        "		for (AXGearCCPawn* C : Cred) { if (C->RoleIdx == 0 && C->Move && !C->bDead) { C->Move->DashCdT *= Skill::TailwindK; ++Tailwinds; } }\n"
        "		// 🔴 段 6: 成績（撃破 = とどめ・アシスト = 8 秒以内に当てた味方・被撃破）\n"
        "		if (From && From->Team != Target->Team) { ++From->CCStats.Kills; }\n"
        "		for (AXGearCCPawn* C : Cred) { if (C != From && C->Team != Target->Team) { ++C->CCStats.Assists; } }\n"
        "		++Target->CCStats.Deaths;\n", rel)
s = rep(s, "	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (InCore(*It)) { ++N[FMath::Clamp(It->Team, 0, 1)]; } }\n",
        "	for (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (InCore(*It)) { ++N[FMath::Clamp(It->Team, 0, 1)]; It->CCStats.CaptureSec += Dt; } }   // 🔴 段 6: 制圧の秒（成績）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "	Target->HP += Done;\n	if (From) { From->Sk.UltAcc += Done / Skill::UltPerAmount; }   // 回復 40 ごとに奥の手 +1\n",
        "	Target->HP += Done;\n	if (From) { From->Sk.UltAcc += Done / Skill::UltPerAmount; From->CCStats.Healing += Done; }   // 回復 40 ごとに奥の手 +1・成績\n", rel)
s = rep(s, "	D->ConfigSerial = Of->ConfigSerial;\n",
        "	D->ConfigSerial = Of->ConfigSerial;\n	D->NameTag = Of->NameTag;   // 🔴 段 6: 名札と成績も本物の写し\n	D->CCStats = Of->CCStats;\n", rel)
s = rep(s, "		else if (!D->bDecoyRepChecked && Now() - D->DecoyBornAt >= 0.3f) { D->bDecoyRepChecked = true; CompareDecoyRep(D, Of); }",
        "		else\n		{\n"
        "			if (Of) { D->CCStats = Of->CCStats; }   // 🔴 段 6: 成績は毎回り写す（本物が撃破を取っても同じ表に見える）\n"
        "			if (!D->bDecoyRepChecked && Now() - D->DecoyBornAt >= 0.3f) { D->bDecoyRepChecked = true; CompareDecoyRep(D, Of); }\n"
        "		}", rel)
s = rep(s, "	FFLogT += Dt;\n	if (FFLogT >= 10.f) { FFLogT = 0.f; LogFF(TEXT(\"10 秒ごと\")); }   // 🔴 [CC-FF] 誤射なしの行（無人の試合も同じ行）\n",
        "	FFLogT += Dt;\n	if (FFLogT >= 10.f) { FFLogT = 0.f; LogFF(TEXT(\"10 秒ごと\")); }   // 🔴 [CC-FF] 誤射なしの行（無人の試合も同じ行）\n"
        "	// 🔴 段 6: 点の推移（10 秒ごと・試合の頭から = リザルトの線）\n"
        "	if (InPlay() && GS->Elapsed() >= 10.f * float(GS->ScoreHistA.Num()))\n"
        "	{\n"
        "		GS->ScoreHistA.Add(uint16(FMath::Clamp(FMath::RoundToInt(GS->ScoreA), 0, 65535)));\n"
        "		GS->ScoreHistB.Add(uint16(FMath::Clamp(FMath::RoundToInt(GS->ScoreB), 0, 65535)));\n"
        "	}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ HUD（名札）
rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
s = rep(s, "					if (BarHP < 0.f) { continue; }   // 🔴 敵の棒は「自分が 2 秒以内に当てた敵」と「スキャン中の敵」だけ（docs/89 §7.3）\n",
        "					if (BarHP < 0.f) { continue; }   // 🔴 敵の棒は「自分が 2 秒以内に当てた敵」と「スキャン中の敵」だけ（docs/89 §7.3）\n"
        "					if (!Ot->NameTag.IsEmpty())\n"
        "					{\n"
        "						// 🔴 段 6: 名札（棒の上・棒と同じ出る条件 = 味方は常時・敵は当てた / スキャン中だけ）\n"
        "						FCanvasTextItem Nt(FVector2D(Sp.X, By - Bh * 1.2f - H * 0.016f), FText::FromString(Ot->NameTag), GEngine->GetSmallFont(), Tc);\n"
        "						Nt.bCentreX = true;\n"
        "						Nt.Scale = FVector2D(H / 1080.f, H / 1080.f);\n"
        "						Nt.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.8f));\n"
        "						Canvas->DrawItem(Nt);\n"
        "					}\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 台帳
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {r["name"] for r in reg["replicated"]}
for row in [
    {"name": "AXGearCCPawn::NameTag", "to": "全員", "rate": "変わったとき（出たとき 1 回）", "note": "🔴 段 6: 名札（docs/89 §7.3）。エンジンの PlayerState は持ち主だけ = CC の欄で配る。影分身は本物の写し"},
    {"name": "AXGearCCPawn::CCStats", "to": "全員", "rate": "変わったとき（エンジンの上限 120 /s・中身は撃破・回復・制圧の時だけ動く）", "note": "🔴 段 6: 成績（Tab の得点表・リザルトの個人の表）。書くのはサーバーの規則だけ。影分身は本物の写し（毎回り）"},
    {"name": "AXGearCCGameState::ScoreHistA", "to": "全員", "rate": "10 秒ごとに 1 つ足す", "note": "🔴 段 6: 点の推移（リザルトの線 = docs/89 §8）"},
    {"name": "AXGearCCGameState::ScoreHistB", "to": "全員", "rate": "10 秒ごとに 1 つ足す", "note": "🔴 段 6: 点の推移（B）"},
]:
    if row["name"] not in names:
        reg["replicated"].append(row)
sow = {e["name"] for e in reg["server_only_writes"]}
for e in [
    {"name": "成績（CCStats）", "pattern": r"(->|\.)CCStats(\.\w+)?\s*(=[^=]|\+=|-=)|\+\+\s*\w+->CCStats\.", "allow_files": [r"XGearCCRules\.cpp", r"XGearCCSkills\.cpp"]},
    {"name": "名札（NameTag）", "pattern": r"(->|\.)NameTag\s*=[^=]", "allow_files": [r"XGearCCGameMode\.(cpp|h)", r"XGearCCSkills\.cpp"]},
    {"name": "点の推移（ScoreHist）", "pattern": r"(->|\.)ScoreHist[AB]\.(Add|Emplace|Insert|RemoveAt|Reset|Empty|SetNum)\w*\s*\(", "allow_files": [r"XGearCCSkills\.cpp", r"XGearCCRules\.cpp"]},
]:
    if e["name"] not in sow:
        reg["server_only_writes"].append(e)
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p99")
