# -*- coding: utf-8 -*-
"""Ric 2026-11-20 ②: ④ の残り（網に触る物）= 監査 段 6 a / b の「後で」のうち判断の要らない物を閉じる。
   a-C-5 設定は GameMode からしか当たらなかった → 自機が手元に来たとき（クライアント）にも当てる（1 回）
   b-C-5 ロールの依頼を退けた数を [CC-NET-REJECT] に足す・1 回ごとの行は最初の 3 回だけ（連打でログを膨らませない）
   b-C-7 PlayerState の成績の欄（書く所 0・全員へ）→ 持ち主だけ（COND_OwnerOnly）+ 台帳の味方だけの名前に CaptureSec・DamageDealt・HealingDone
   b-C-8 製品でも毎回り回る計器 → Shipping では回さない（#if !UE_BUILD_SHIPPING = 開発とテストの構成だけ）
   b-C-4 被弾の向き = 撃った機体の今の位置だった → 当たりの源（ドローン・レイの中心・爆風の中心・弾の来た所）・番号は 10 回/秒まで・手元の行は 1 秒に 1 回まで
   D-1（形 A の証拠）= クライアントの手元の得点表の行 [CC-TAB] 手元（10 秒ごと = 敵の行の制圧・与ダメ・回復の合計・味方だけの行・撃破の列・見えている敵）"""
import io
import json
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


# ---- a-C-5・b-C-5（機体）
edit("XGearCCPawn.h", [("	bool bRoleReqSent = false;     // 手元の台本 xgear.CCRoleReq（1 回だけ）\n",
                        "	bool bRoleReqSent = false;     // 手元の台本 xgear.CCRoleReq（1 回だけ）\n"
                        "	int64 NetRoleRej = 0;          // サーバーだけ: 口で退けたロールの依頼（[CC-NET-REJECT] に出す = 監査 段 6 b C-5）\n"
                        "	bool bSettingsApplied = false; // 手元: 保存した設定を当てた（クライアント = 監査 段 6 a C-5）\n"
                        "	float HitFromT = -9.f;         // サーバーだけ: 被弾の向きの番号を進めた時刻（10 回/秒まで）\n")])
edit("XGearCCPawn.cpp", [
    ("	if (T - LastRoleReqT < 0.5f || int32(R) >= RoleCount())\n	{\n		UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 依頼を退けた %s（%s・番号 %d）\"), *GetName(), int32(R) >= RoleCount() ? TEXT(\"番号の外\") : TEXT(\"0.5 秒に 1 回まで\"), int32(R));\n		return;\n	}\n",
     "	if (T - LastRoleReqT < 0.5f || int32(R) >= RoleCount())\n	{\n		++NetRoleRej;   // [CC-NET-REJECT] に出す（監査 段 6 b C-5）\n"
     "		if (NetRoleRej <= 3) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 依頼を退けた %s（%s・番号 %d）%s\"), *GetName(), int32(R) >= RoleCount() ? TEXT(\"番号の外\") : TEXT(\"0.5 秒に 1 回まで\"), int32(R), NetRoleRej == 3 ? TEXT(\"・以後は [CC-NET-REJECT] の数だけ\") : TEXT(\"\")); }\n"
     "		return;\n	}\n"),
    ("	if (IsLocallyControlled() && GetNetMode() == NM_Client) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 手元: 自機のロール = %s（チーム %d）\"), Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name, Team); }   // 🔴 段 6 ②\n",
     "	if (IsLocallyControlled() && GetNetMode() == NM_Client) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 手元: 自機のロール = %s（チーム %d）\"), Roles[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].Name, Team); }   // 🔴 段 6 ②\n"
     "	if (IsLocallyControlled() && GetNetMode() == NM_Client && !bSettingsApplied) { bSettingsApplied = true; XGearCCCfg::ApplySettings(TEXT(\"自機が手元に来た（クライアント）\")); }   // 🔴 監査 段 6 a C-5\n"),
    ("退けた物（累計）: 16 を越えた包み %lld・重なり %lld・溢れて捨てた入力 %lld・遅れて届いて捨てた入力 %lld・飛ばした抜け %lld",
     "退けた物（累計）: ロールの依頼 %lld・16 を越えた包み %lld・重なり %lld・溢れて捨てた入力 %lld・遅れて届いて捨てた入力 %lld・飛ばした抜け %lld"),
    ("			       *GetName(), NetOver16, Move->NetDup, Move->NetDropOver, Move->NetLate, Move->NetGapJump, Move->SkipDebt, Move->ClockAllow);\n",
     "			       *GetName(), NetRoleRej, NetOver16, Move->NetDup, Move->NetDropOver, Move->NetLate, Move->NetGapJump, Move->SkipDebt, Move->ClockAllow);\n"),
])

# ---- b-C-7（PlayerState の成績の欄 = 持ち主だけ）
p = os.path.join(X, "XGearCCGameState.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
for f in ("Kills", "Assists", "Deaths", "CaptureSec", "DamageDealt", "HealingDone", "RespawnAtTime"):
    a = "	DOREPLIFETIME(AXGearCCPlayerState, %s);\n" % f
    assert s.count(a) == 1, f
    s = s.replace(a, "	DOREPLIFETIME_CONDITION(AXGearCCPlayerState, %s, COND_OwnerOnly);   // 🔴 監査 段 6 b C-7: 書く所 0 の欄 = 全員へ配らない（人ごとの成績は TabRows / FinalRows）\n" % f)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok XGearCCGameState.cpp")

# ---- b-C-8・b-C-4（規則）
edit("XGearCCRules.h", [("	bool bHitTestDone = false;   // xgear.CCHitTest\n",
                         "	bool bHitTestDone = false;   // xgear.CCHitTest\n"
                         "	FVector PendingHitSrc = FVector::ZeroVector;   // 🔴 監査 段 6 b C-4: 次の ApplyDamage の当たりの源（呼ぶ側が置く）\n"
                         "	bool bPendingHitSrc = false;\n"
                         "public:\n"
                         "	void SetHitSource(const FVector& Src) { PendingHitSrc = Src; bPendingHitSrc = true; }\n"
                         "private:\n")])
edit("XGearCCRules.cpp", [
    ("	if (!InPlay() || !Target || Target->bDead || Amount <= 0.f) { return 0.f; }\n",
     "	const bool bSrc = bPendingHitSrc;   // 🔴 監査 段 6 b C-4: 当たりの源（呼ぶ側が置いた物は 1 回だけ使う）\n"
     "	const FVector Src = PendingHitSrc;\n"
     "	bPendingHitSrc = false;\n"
     "	if (!InPlay() || !Target || Target->bDead || Amount <= 0.f) { return 0.f; }\n"),
    ("	if (From && From != Target && Dealt > 0.f) { Target->HitFrom.Origin = From->GetActorLocation(); Target->HitFrom.Serial += 1; }   // 🔴 段 6 ③: 被弾の向き（持ち主だけ）\n",
     "	if (From && From != Target && Dealt > 0.f && Now() - Target->HitFromT >= 0.1f)   // 🔴 段 6 ③: 被弾の向き（持ち主だけ）・監査 段 6 b C-4 = 当たりの源・10 回/秒まで\n"
     "	{\n"
     "		Target->HitFrom.Origin = bSrc ? Src : From->GetActorLocation();\n"
     "		Target->HitFrom.Serial += 1;\n"
     "		Target->HitFromT = Now();\n"
     "	}\n"),
    ("	AuditDecoyRepSend();   // 🔴 監査 段 6 B-1: 送る直前に毎回り比べる\n",
     "#if !UE_BUILD_SHIPPING\n	AuditDecoyRepSend();   // 🔴 監査 段 6 B-1: 送る直前に毎回り比べる（🔴 監査 段 6 b C-8 = 製品では回さない）\n#endif\n"),
    ("	// 計器: 敵の手元に届く行（Pub）だけで分身を見分けようとする者\n	for (const FXGearCCFinalRow& R : Pub)\n",
     "#if !UE_BUILD_SHIPPING\n	// 計器: 敵の手元に届く行（Pub）だけで分身を見分けようとする者（🔴 監査 段 6 b C-8 = 製品では回さない）\n	for (const FXGearCCFinalRow& R : Pub)\n"),
])
# 計器の for の閉じに #endif を足す（TickTabRows の最後 = 関数の閉じの直前）
p = os.path.join(X, "XGearCCRules.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "		if (NSame < 2) { continue; }   // 分身が居ない\n"
assert s.count(a) == 1
i = s.index(a)
j = s.index("\n}\n", i)   # TickTabRows の閉じ
s = s[:j] + "\n#endif" + s[j:]
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok endif")

edit("XGearCCSkills.cpp", [
    ("			ApplyDamage(Tg, Skill::DroneDps * Dt, D->Owner0.Get(), TEXT(\"ドローン\"));\n",
     "			SetHitSource(D->GetActorLocation());   // 🔴 監査 段 6 b C-4: 当たりの源 = ドローン\n"
     "			ApplyDamage(Tg, Skill::DroneDps * Dt, D->Owner0.Get(), TEXT(\"ドローン\"));\n"),
    ("					const float Dm = ApplyDamage(T2, Skill::RayDamage * FMath::Lerp(1.f, Skill::RayEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT(\"サテライトレイ\")",
     "					SetHitSource(FVector(Fd.Pos));   // 🔴 監査 段 6 b C-4: 当たりの源 = レイの中心\n"
     "					const float Dm = ApplyDamage(T2, Skill::RayDamage * FMath::Lerp(1.f, Skill::RayEdgeK, D2 / FMath::Max(Fd.R, 0.1f)), Ow, TEXT(\"サテライトレイ\")"),
])
edit("XGearCCCombat.cpp", [
    ("			const float D = ApplyDamage(T, W.Damage * W.SplashK, Pr.Owner.Get(), W.Name);\n",
     "			SetHitSource(At);   // 🔴 監査 段 6 b C-4: 当たりの源 = 爆風の中心\n"
     "			const float D = ApplyDamage(T, W.Damage * W.SplashK, Pr.Owner.Get(), W.Name);\n"),
    ("				const float D = ApplyDamage(T, Wp.Damage * K * OverK, Pr.Owner.Get(), Wp.Name);\n",
     "				SetHitSource(A);   // 🔴 監査 段 6 b C-4: 当たりの源 = 弾の来た所（この刻みの始まりの位置）\n"
     "				const float D = ApplyDamage(T, Wp.Damage * K * OverK, Pr.Owner.Get(), Wp.Name);\n"),
])

# ---- HUD: 被弾の向きの行は 1 秒に 1 回まで・手元の得点表の行（形 A の証拠）
edit("XGearCCHUD.h", [("	int32 ExtrasLogged = 0;\n", "	int32 ExtrasLogged = 0;\n	float HitLogT = -9.f, TabLogT = -9.f;\n")])
edit("XGearCCHUD.cpp", [
    ("	if (Me->HitFrom.Serial != HitSerialSeen) { HitSerialSeen = Me->HitFrom.Serial; HitDirT = GetWorld()->GetTimeSeconds(); HitDirFrom = Me->HitFrom.Origin; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 被弾の向き（持ち主だけ）= 撃った機体の位置 (%.0f, %.0f)\"), HitDirFrom.X / 100.f, HitDirFrom.Y / 100.f); }\n",
     "	if (Me->HitFrom.Serial != HitSerialSeen)\n"
     "	{\n"
     "		HitSerialSeen = Me->HitFrom.Serial;\n"
     "		HitDirT = GetWorld()->GetTimeSeconds();\n"
     "		HitDirFrom = Me->HitFrom.Origin;\n"
     "		if (HitDirT - HitLogT >= 1.f) { HitLogT = HitDirT; UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 被弾の向き（持ち主だけ）= 当たりの源 (%.0f, %.0f)\"), HitDirFrom.X / 100.f, HitDirFrom.Y / 100.f); }   // 1 秒に 1 回まで（監査 段 6 b C-4）\n"
     "	}\n"),
    ("	if (++ExtrasLogged % 600 == 1) {",
     "	if (GetWorld()->GetTimeSeconds() - TabLogT >= 10.f)\n"
     "	{\n"
     "		// 🔴 形 A の証拠（監査 段 6 D-1）: 手元に届いた得点表 = 敵の行の制圧・与ダメ・回復の合計（0 であるべき）・味方だけの行（全部の欄）\n"
     "		TabLogT = GetWorld()->GetTimeSeconds();\n"
     "		float EnSum = 0.f, AlCap = 0.f;\n"
     "		int32 NEn = 0, NAl = 0;\n"
     "		for (const FXGearCCFinalRow& R : G->TabRows) { if (R.Team != Mine) { ++NEn; EnSum += R.Stats.CaptureSec + R.Stats.Damage + R.Stats.Healing; } }\n"
     "		for (TActorIterator<AXGearCCTeamState> It(GetWorld()); It; ++It) { if (It->Team == Mine) { NAl = It->AllyTabRows.Num(); for (const FXGearCCFinalRow& R : It->AllyTabRows) { AlCap += R.Stats.CaptureSec + R.Stats.Damage + R.Stats.Healing; } } }\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-TAB] 手元（%s）: 全員の行 %d（敵の行 %d・その制圧・与ダメ・回復の合計 %.0f）・味方だけの行 %d（全部の欄の合計 %.0f）・撃破の列 %d 行・見えている敵 %d\"),\n"
     "		       GetNetMode() == NM_Client ? TEXT(\"クライアント\") : TEXT(\"親\"), G->TabRows.Num(), NEn, EnSum, NAl, AlCap, G->KillFeed.Num(), NSpot);\n"
     "	}\n"
     "	if (++ExtrasLogged % 600 == 1) {"),
])

# ---- 台帳: 味方だけの名前（PlayerState の成績の欄）・HitFrom の注
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
for nm in ("^CaptureSec$", "^DamageDealt$", "^HealingDone$"):
    if nm not in reg["team_only"]:
        reg["team_only"].append(nm)
for r in reg["replicated"]:
    if r["name"] == "AXGearCCPawn::HitFrom":
        r["rate"] = "当たるたび・10 回/秒まで（ドローンの張り付きの間も 10 回/秒）"
        r["note"] = "🔴 段 6 ③: 被弾の向き（当たりの源 = ドローン・レイの中心・爆風の中心・弾の来た所 = 監査 段 6 b C-4・番号）。書くのは規則の ApplyDamage だけ（源は呼ぶ側が SetHitSource で置く）。見通しで位置を絞る版では絞りの対象"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p127")
