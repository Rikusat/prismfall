# -*- coding: utf-8 -*-
"""監査役の段 3 の報告（tools/look/cc_final/net_audit_stage3.md）の直し:
   B-2 「動けない」: 照合の早い戻りに「旗（動けない・降下中）が控えと同じ」を足す / 刻みは入力の欄を書き潰さない（刻みの間だけ 0 にして、終わりに戻す）
   B-3 拠点の安全地帯: ダメージの口 1 つに確かめ（相手が自陣の区画の中 → 0・撃った側が自陣の区画の中 → 0）= 弾・爆風・これから足すスキルの全部に効く
   B-4 SetDead に権限の確かめ・台帳の見張りの型（bDead・MaxHP・bFrozen）・道具のサーバーだけの組を XGearCCCombat.cpp だけに
   D-1 撃つ間隔: 押している間は余りを持ち越す（回りの倍数に切り上がって 8 /s が 7.45 /s になっていた）= サーバーも見せ弾も
   B-1 敵の HP の棒: HUD は「自分が 2 秒以内に当てた敵」だけに出す（docs/89 §7.3）。🔴 配り方は今の版では全員のまま = 推しで進めた物（docs/86 §6 に名指し）
   + 規則の台本 3（自機を 12 秒ごとに倒す = 撃破 → 復帰の道を形 A で踏む）・区画で押し戻された数を [CC-NET] に"""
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


fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("#include \"Components/PrimitiveComponent.h\"\n", "#include \"Components/PrimitiveComponent.h\"\n#include \"Misc/ScopeExit.h\"\n"),
    ("	if (bFrozen) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }   // 🔴 段 3: 動けない = 入力を捨ててブレーキ（サーバーも予測も同じ）\n",
     "	// 🔴 段 3: 動けない = この刻みの間だけ入力を捨ててブレーキ（サーバーも予測も同じ）。入力の欄そのものは書き潰さない = 刻みの終わりに戻す（監査 B-2:\n"
     "	//    潰すと、クライアントが次の刻みの入力を潰れた欄から作って「前後 0・ブレーキ」を番号つきで送っていた）\n"
     "	const FCCInput FrozenKeep = MakeInput();\n"
     "	const bool bFrozenStep = bFrozen;\n"
     "	if (bFrozenStep) { Throttle = 0.f; Steer = 0.f; bBrake = true; bBoost = false; bAimSteer = false; }\n"
     "	ON_SCOPE_EXIT { if (bFrozenStep) { ApplyInput(FrozenKeep); } };\n"),
    ("	if (PosErr <= 5.f && YawErr <= 0.5f)   // 🔴 番号のときの状態を比べるだけ（サーバーが当て推量で踏んだ刻みも、入力が同じなら合う）\n",
     "	// 🔴 監査 B-2: 位置と向きが合っていても、運動に効く旗（動けない 64・降下中 4）が控えと違えば、正解を土台に踏み直す（置き直しを伴わない切り替え = 出撃・終了）\n"
     "	const uint8 MineFlags = (Mine.bFrozen ? 64 : 0) | (Mine.bDropping ? 4 : 0);\n"
     "	if (PosErr <= 5.f && YawErr <= 0.5f && MineFlags == (S.Flags & (64 | 4)))   // 番号のときの状態を比べるだけ（サーバーが当て推量で踏んだ刻みも、入力が同じなら合う）\n"),
])

fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("	if (From && (From == Target || From->Team == Target->Team)) { return 0.f; }   // 味方への誤射なし・自分の物で自分は傷つかない\n",
     "	if (From && (From == Target || From->Team == Target->Team)) { return 0.f; }   // 味方への誤射なし・自分の物で自分は傷つかない\n"
     "	// 🔴 監査 B-3（docs/89 §13.4-15）: 拠点の安全地帯 = 外からの弾・爆風は中に効かない・中から外へも効かない。ダメージの口はここ 1 つ = スキルにも同じく効く\n"
     "	if (Target->InOwnBaseZone() || (From && From->InOwnBaseZone())) { return 0.f; }\n"),
    ("void UXGearCCRules::TickTest()\n{\n",
     "void UXGearCCRules::TickTest()\n{\n"
     "	if (GXGearCCRuleTest == 3 && InPlay())\n"
     "	{\n"
     "		// 台本 3: 人の機体を 12 秒ごとに倒す（撃破 → 動けない → 復帰の置き直し、の道を形 A で踏む）。拠点の区画の外へ出てから（中は安全）\n"
     "		AXGearCCPawn* Me = nullptr;\n"
     "		AXGearCCPawn* Foe = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled()) { Me = P; } } }\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (Me && P->Team != Me->Team) { Foe = P; break; } } }\n"
     "		const int32 Want = FMath::FloorToInt(GS->Elapsed() / 12.f);\n"
     "		if (Me && Foe && !Me->bDead && Want > TestStep && !Me->InOwnBaseZone())\n"
     "		{\n"
     "			TestStep = Want;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 台本 3: 人の機体 %s を倒す\"), MatchT(), *Me->GetName());\n"
     "			// 口の確かめ（区画・チーム）を通すために、敵の機体からのダメージとして入れる\n"
     "			Me->HP = FMath::Min(Me->HP, 1.f);\n"
     "			ApplyDamage(Me, 99999.f, Foe, TEXT(\"台本\"));\n"
     "		}\n"
     "		return;\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCCombat.cpp"), [
    ("		P->FireCredit = FMath::Min(P->FireCredit + Dt, Wp.Interval);\n"
     "		if (P->Move->bFire && P->FireCredit >= Wp.Interval && !P->InOwnBaseZone())   // 🔴 拠点の区画の中からは撃てない（docs/89 §13.4-15・見せ弾と同じ関数）\n"
     "		{\n"
     "			P->FireCredit -= Wp.Interval;\n"
     "			FireFrom(P);\n"
     "		}\n",
     "		// 🔴 監査 D-1: 押している間は余りを持ち越す（前は撃つたびに 0 に切っていた = 間隔がサーバーの回りの倍数に切り上がり 8 /s が 7.45 /s）。離している間は 1 発ぶんまで溜める\n"
     "		const bool bCan = P->Move->bFire && !P->InOwnBaseZone();   // 拠点の区画の中からは撃てない（docs/89 §13.4-15・見せ弾と同じ関数）\n"
     "		P->FireCredit = bCan ? (P->FireCredit + Dt) : FMath::Min(P->FireCredit + Dt, Wp.Interval);\n"
     "		for (int32 Guard = 0; bCan && P->FireCredit >= Wp.Interval && Guard < 4; ++Guard)\n"
     "		{\n"
     "			P->FireCredit -= Wp.Interval;\n"
     "			FireFrom(P);\n"
     "		}\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	int64 SrvHits = 0;                // サーバーから届いた当たりの数（T3）\n",
     "	int64 SrvHits = 0;                // サーバーから届いた当たりの数（T3）\n"
     "	TMap<TWeakObjectPtr<AXGearCCPawn>, float> HitSeen;   // 自分が当てた敵 → 棒を出す残り秒（docs/89 §7.3 = 2 秒）\n"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("void AXGearCCPawn::SetDead(bool bIn)\n{\n", "void AXGearCCPawn::SetDead(bool bIn)\n{\n	if (!HasAuthority()) { return; }   // 🔴 監査 B-4: 書くのはサーバーの規則だけ（クライアントは OnRep_Dead で受ける）\n"),
    ("	if (bKill) { KillFlashT = 2.5f; }\n", "	if (bKill) { KillFlashT = 2.5f; }\n	if (Target) { HitSeen.Add(Target, 2.f); }   // 当てた敵の棒を 2 秒出す\n"),
    ("	HitFlashT = FMath::Max(0.f, HitFlashT - DeltaSeconds);\n",
     "	for (auto It = HitSeen.CreateIterator(); It; ++It) { It.Value() -= DeltaSeconds; if (It.Value() <= 0.f || !It.Key().IsValid()) { It.RemoveCurrent(); } }\n"
     "	HitFlashT = FMath::Max(0.f, HitFlashT - DeltaSeconds);\n"),
    ("				LocalFireCredit = FMath::Min(LocalFireCredit + Dt, Wp.Interval);\n"
     "				if (Move->bFire && LocalFireCredit >= Wp.Interval && !InOwnBaseZone())   // サーバーの規則と同じ確かめ\n"
     "				{\n",
     "				const bool bCanFire = Move->bFire && !InOwnBaseZone();   // サーバーの規則と同じ確かめ・同じ数え方（余りを持ち越す）\n"
     "				LocalFireCredit = bCanFire ? (LocalFireCredit + Dt) : FMath::Min(LocalFireCredit + Dt, Wp.Interval);\n"
     "				for (int32 Guard = 0; bCanFire && LocalFireCredit >= Wp.Interval && Guard < 4; ++Guard)\n"
     "				{\n"),
    ("｜ 控え %d ｜ 他機 %d 機の刻み %lld（0 が条件）・届いた姿 %lld\"),", "｜ 控え %d ｜ 他機 %d 機の刻み %lld（0 が条件）・届いた姿 %lld ｜ 動けない %d・区画で押し戻された刻み %d\"),"),
    ("float(Move->NetCorrSumCm), Move->History.Num(), NProxy, ProxySteps, ProxySnaps);\n", "float(Move->NetCorrSumCm), Move->History.Num(), NProxy, ProxySteps, ProxySnaps, Move->bFrozen ? 1 : 0, Move->ZoneHits);\n"),
])
fix(os.path.join(X, "XGearCCHUD.cpp"), [
    ("					DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), Bx - 1.f, By - 1.f, Bw + 2.f, Bh + 2.f);\n",
     "					if (!bAlly && !Me->HitSeen.Contains(const_cast<AXGearCCPawn*>(Ot))) { continue; }   // 🔴 敵の棒は「自分が 2 秒以内に当てた敵」だけ（docs/89 §7.3。スキャンは段 4）\n"
     "					DrawRect(FLinearColor(0.f, 0.f, 0.f, 0.55f), Bx - 1.f, By - 1.f, Bw + 2.f, Bh + 2.f);\n"),
])

# ---- 道具: サーバーだけの組を XGearCCCombat.cpp だけに（XGearCCCombatView はクライアントの手元）
fix("tools/net/xgear_net_audit.py", [
    ("    SERVER_ONLY = (\"XGearCCGameMode\", \"XGearCCRules\", \"XGearCCCombat\", \"XGearCCBot\")\n",
     "    SERVER_ONLY = (\"XGearCCGameMode\", \"XGearCCRules\", \"XGearCCCombat.\", \"XGearCCBot\")   # 🔴 監査の段 3 B-4: XGearCCCombatView はクライアントの手元 = 数える側\n"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {e["name"] for e in reg["server_only_writes"]}
SRV = ["XGearCCGameMode\\.(cpp|h)", "XGearCCRules\\.cpp", "XGearCCCombat\\.cpp"]
if "撃破（bDead）" not in names:
    reg["server_only_writes"].append({"name": "撃破（bDead）", "pattern": "(->|\\.)bDead\\s*=[^=]", "allow_files": SRV})
    reg["server_only_writes"].append({"name": "HP の上限（MaxHP）", "pattern": "(->|\\.)MaxHP\\s*=[^=]", "allow_files": SRV})
    reg["server_only_writes"].append({"name": "動けない（bFrozen）", "pattern": "(->|\\.)bFrozen\\s*=[^=]", "allow_files": SRV + ["XGearCCMovement\\.cpp"]})
for r in reg["replicated"]:
    if r["name"] == "AXGearCCPawn::HP":
        r["note"] = "機体の HP = サーバーの規則だけが書く。🔴 この版は全員に配る（敵の正確な HP も届く = 改造したクライアントには壁越しでも見える。位置〔NetPose〕と同じ扱い = 名指しして残す・docs/86 §6）。HUD は「2 秒以内に当てた敵」だけに棒を出す"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p38")
