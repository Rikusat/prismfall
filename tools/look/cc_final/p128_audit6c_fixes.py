# -*- coding: utf-8 -*-
"""監査 段 6 の 3 回目（net_audit_stage6_c.md）の「段 6 の中で」3 件。
   B-1 台帳の「誰に」を実装に合わせる（PlayerState の 7 行・名札の注・口の確かめの文・エンジンの名前の行 + 改名の口の新しい行）= 報告の JSON をそのまま当てる
   C-1 被弾の向きの源が機体の近くの点になり、手元の自機が動くと弧が撃った方向を指さない（ドローンは水平 0）
        → 向きはサーバーで当たった時に出し、その向きの 30 m 先の点を配る（源が水平 2 m 未満 = 撃った機体の向き）
        + 計器: [CC-HIT] 配った向きと撃った機体への方位の差（サーバー・1 秒に 1 回）/ [CC-HUD] 手元の弧が 1 秒の間に回った角
        + 台本: xgear.CCHitTestNear 1（被弾の台本の源を弾のように 3 m 手前に置く）・xgear.CCHitMoveTest 1（当たったら自機が 1.2 秒前へ走る = 実キーの口の W）
        + 陰性対照: xgear.CCHitSrcOld 1（前の作り = 近い源をそのまま配る）
   C-2 入ってきた人の「空いているロール」を確かめる: 行に自分のチームのロールの重なりの数・空きが無ければ 🔴・置いた行は決めたロールを出す
        + 陰性対照: xgear.CCJoinNoFree 1（空きを探さない = 前の作り）"""
import io
import json
import os
import re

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


# ---------------------------------------------------------------- B-1: 台帳（報告の JSON）
rep_path = os.path.join(REPO, "tools", "look", "cc_final", "net_audit_stage6_c.md")
md = io.open(rep_path, encoding="utf-8").read()
sec = md[md.index("## 台帳に足す行"):md.index("## 読んだ範囲")]
blocks = []
kind = None
for m in re.finditer(r"`(replicated|rpcs|inherited)`[^\n]*\n|```json\n(.*?)\n```", sec, re.S):
    if m.group(1):
        kind = m.group(1)   # 見出しの種類（見出しの無い塊は直前の見出しを引き継ぐ）
    elif kind:
        blocks.append((kind, json.loads(m.group(2))))
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
n_rep = n_add = 0
for kind, obj in blocks:
    rows = obj if isinstance(obj, list) else [obj]
    for row in rows:
        lst = reg[kind]
        hit = [i for i, r in enumerate(lst) if r.get("name") == row["name"]]
        if hit:
            lst[hit[0]] = row
            n_rep += 1
        else:
            lst.append(row)
            n_add += 1
for r in reg["replicated"]:
    if r["name"] == "AXGearCCPawn::HitFrom":
        r["note"] = ("🔴 段 6 ③: 被弾の向き。🔴 監査 段 6 c C-1 = 向きはサーバーで当たった時に出し、その向きの 30 m 先の点を配る（源 = 弾の来た所・爆風の中心・レイの中心・ドローン。"
                     "源が水平 2 m 未満 = 撃った機体の向き）= 手元の自機が動いても弧の向きは変わらない。書くのは規則の ApplyDamage だけ（源は呼ぶ側が SetHitSource で置く）。陰性対照 xgear.CCHitSrcOld 1")
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry（置き換え %d・足した %d・塊 %d）" % (n_rep, n_add, len(blocks)))
if len(blocks) < 5:
    raise SystemExit("PATCH FAIL: 報告の JSON の塊が少ない %d" % len(blocks))

# ---------------------------------------------------------------- C-1: 被弾の向き（規則）
edit("XGearCCRules.cpp", [
    ("static float GXGearCCHitTestDmg = 50.f;\n",
     "static int32 GXGearCCHitSrcOld = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCHitSrcOld(TEXT(\"xgear.CCHitSrcOld\"), GXGearCCHitSrcOld,\n"
     "	TEXT(\"CC 監査 段 6 c C-1 の陰性対照: 1 = 前の作り（当たりの源の近い点をそのまま配る = 手元の自機が動くと弧がずれる）。既定 0\"));\n"
     "static int32 GXGearCCHitTestNear = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCHitTestNear(TEXT(\"xgear.CCHitTestNear\"), GXGearCCHitTestNear,\n"
     "	TEXT(\"CC 監査 段 6 c C-1 の台本: 1 = 被弾の台本の当たりの源を弾のように 3 m 手前（撃った機体の側）に置く\"));\n"
     "static float GXGearCCHitTestDmg = 50.f;\n"),
    ("		Target->HitFrom.Origin = bSrc ? Src : From->GetActorLocation();\n		Target->HitFrom.Serial += 1;\n		Target->HitFromT = Now();\n",
     "		// 🔴 監査 段 6 c C-1: 向きはサーバーで当たった時に出し、その向きの 30 m 先の点を配る（源が水平 2 m 未満 = 撃った機体の向き）\n"
     "		const FVector Tl = Target->GetActorLocation();\n"
     "		const FVector S0 = bSrc ? Src : From->GetActorLocation();\n"
     "		FVector Dv = S0 - Tl;\n"
     "		Dv.Z = 0.f;\n"
     "		const TCHAR* SrcKind = bSrc ? TEXT(\"当たりの源\") : TEXT(\"撃った機体\");\n"
     "		if (Dv.SizeSquared() < FMath::Square(200.f)) { Dv = From->GetActorLocation() - Tl; Dv.Z = 0.f; SrcKind = TEXT(\"源が 2 m 未満 = 撃った機体\"); }\n"
     "		Target->HitFrom.Origin = (GXGearCCHitSrcOld != 0) ? S0 : (Tl + Dv.GetSafeNormal() * 3000.f);\n"
     "		Target->HitFrom.Serial += 1;\n"
     "		Target->HitFromT = Now();\n"
     "		if (Now() - HitLogT >= 1.f)\n"
     "		{\n"
     "			HitLogT = Now();\n"
     "			FVector Df = From->GetActorLocation() - Tl;\n"
     "			Df.Z = 0.f;\n"
     "			const float Ang = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(float(FVector::DotProduct(Dv.GetSafeNormal(), Df.GetSafeNormal())), -1.f, 1.f)));\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-HIT] t=%.2f 被弾の向き %s ← %s（%s）: 配った向きと撃った機体への方位の差 %.0f°・配った点まで %.0f m%s\"), MatchT(), *Target->NameTag, *From->NameTag, SrcKind, Ang,\n"
     "			       float(FVector::Dist2D(Target->HitFrom.Origin, Tl)) / 100.f, GXGearCCHitSrcOld != 0 ? TEXT(\"（xgear.CCHitSrcOld = 前の作り）\") : TEXT(\"\"));\n"
     "		}\n"),
    ("		if (Hm && En) { Hm->PlaceAt(FVector2D(-30.f, 0.f), 0.f); En->PlaceAt(FVector2D(30.f, 0.f), 180.f); Bd = FMath::Square(6000.f); }",
     "		if (Hm && En) { Hm->PlaceAt(FVector2D(-30.f, 0.f), 0.f); En->PlaceAt(FVector2D(30.f, 0.f), 180.f); Bd = FMath::Square(6000.f); }\n"
     "		if (Hm && En && GXGearCCHitTestNear != 0) { SetHitSource(Hm->GetActorLocation() + FVector(300.f, 0.f, 0.f)); }   // 🔴 監査 段 6 c C-1 の台本: 弾のように 3 m 手前が源"),
])
edit("XGearCCRules.h", [("	bool bPendingHitSrc = false;\n", "	bool bPendingHitSrc = false;\n	float HitLogT = -9.f;   // [CC-HIT] は 1 秒に 1 回\n")])

# ---------------------------------------------------------------- C-1: 手元の弧が回った角（HUD）
edit("XGearCCHUD.h", [("	float HitLogT = -9.f, TabLogT = -9.f;\n",
                       "	float HitLogT = -9.f, TabLogT = -9.f;\n	float HitBear0 = 0.f;      // 監査 段 6 c C-1: 弧の最初の向き（世界の方位）\n	FVector HitMe0 = FVector::ZeroVector;\n	bool bHitRotLogged = true;\n")])
edit("XGearCCHUD.cpp", [
    ("		HitDirFrom = Me->HitFrom.Origin;\n",
     "		HitDirFrom = Me->HitFrom.Origin;\n"
     "		{ const FVector D0 = HitDirFrom - Me->GetActorLocation(); HitBear0 = FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)); HitMe0 = Me->GetActorLocation(); bHitRotLogged = false; }\n"),
    ("	if (GetWorld()->GetTimeSeconds() - HitDirT < 1.f)\n	{\n",
     "	if (!bHitRotLogged && GetWorld()->GetTimeSeconds() - HitDirT >= 0.9f)\n"
     "	{\n"
     "		// 🔴 監査 段 6 c C-1 の計器: 弧の向き（世界の方位）が 0.9 秒の間に回った角 = 手元の自機が動いてもずれないか\n"
     "		bHitRotLogged = true;\n"
     "		const FVector D1 = HitDirFrom - Me->GetActorLocation();\n"
     "		const float B1 = FMath::RadiansToDegrees(FMath::Atan2(D1.Y, D1.X));\n"
     "		const float Rot = FMath::Abs(FMath::FindDeltaAngleDegrees(HitBear0, B1));\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 被弾の向きの弧: 0.9 秒の間に回った角 %.0f°（自機が動いた %.1f m・配った点まで %.0f m）\"), Rot, float(FVector::Dist2D(Me->GetActorLocation(), HitMe0)) / 100.f, float(FVector::Dist2D(HitDirFrom, HitMe0)) / 100.f);\n"
     "	}\n"
     "	if (GetWorld()->GetTimeSeconds() - HitDirT < 1.f)\n	{\n"),
])

# ---------------------------------------------------------------- C-1 の台本: 当たったら 1.2 秒前へ（GameMode = 実キーの口の W）・C-2: 入ってきた人の重なり
edit("XGearCCGameMode.cpp", [
    ("static float GXGearCCHudShot = 0.f;\n",
     "static int32 GXGearCCHitMoveTest = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCHitMoveTest(TEXT(\"xgear.CCHitMoveTest\"), GXGearCCHitMoveTest,\n"
     "	TEXT(\"CC 監査 段 6 c C-1 の台本: 1 = 自機が当たったら 1.2 秒 W を押す（弧が動いてもずれないかを [CC-HUD] で見る）\"));\n"
     "static int32 GXGearCCJoinNoFree = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCJoinNoFree(TEXT(\"xgear.CCJoinNoFree\"), GXGearCCJoinNoFree,\n"
     "	TEXT(\"CC 監査 段 6 c C-2 の陰性対照: 1 = 入ってきた人の空いているロールを探さない（前の作り = 重なる）\"));\n"
     "static float GXGearCCHudShot = 0.f;\n"),
    ("	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n",
     "	TickRoleRequests();       // 🔴 段 6 ②: ネット越しのロールの依頼\n"
     "	if (GXGearCCHitMoveTest != 0)\n"
     "	{\n"
     "		// 🔴 監査 段 6 c C-1 の台本: 自機が当たったら 1.2 秒前へ走る（実キーの口の W）\n"
     "		if (AXGearCCPawn* Mh = PlayerPawn())\n"
     "		{\n"
     "			const float Tn = GetWorld()->GetTimeSeconds();\n"
     "			if (!bHitMoveInit) { bHitMoveInit = true; HitMoveSerial = Mh->HitFrom.Serial; }\n"
     "			if (Mh->HitFrom.Serial != HitMoveSerial && HitMoveUntil < 0.f) { HitMoveSerial = Mh->HitFrom.Serial; HitMoveUntil = Tn + 1.2f; KeyInject(EKeys::W, true); UE_LOG(LogTemp, Warning, TEXT(\"[CC-HIT] 台本: 当たった → 1.2 秒 W\")); }\n"
     "			if (HitMoveUntil > 0.f && Tn >= HitMoveUntil) { HitMoveUntil = 0.f; KeyInject(EKeys::W, false); }\n"
     "		}\n"
     "	}\n"),
    ("				if (Used.Contains(RoleJoin)) { for (int32 r = 0; r < RoleCount(); ++r) { if (!Used.Contains(r)) { RoleJoin = r; break; } } }\n",
     "				if (Used.Contains(RoleJoin) && GXGearCCJoinNoFree == 0) { for (int32 r = 0; r < RoleCount(); ++r) { if (!Used.Contains(r)) { RoleJoin = r; break; } } }\n"
     "				bJoinNoFree = Used.Contains(RoleJoin);   // 空きが無かった（か陰性対照で探さなかった）\n"),
    ("			UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 入ってきた持ち主の機体を置いた %s ｜ チーム %d・役割 %s ｜ 位置 (%.1f, %.1f)\"), *NP->GetName(), PlayerTeam, Roles[RoleSel].Name, NP->MapXY().X, NP->MapXY().Y);",
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET] 入ってきた持ち主の機体を置いた %s ｜ チーム %d・役割 %s ｜ 位置 (%.1f, %.1f)\"), *NP->GetName(), PlayerTeam, Roles[RoleJoin].Name, NP->MapXY().X, NP->MapXY().Y);"),
])
# 入ってきた行に重なりの数（行の全体を置き換える）
p = os.path.join(X, "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
L = s.split("\n")
h = [i for i, l in enumerate(L) if l.startswith("			UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 入ってきた: %s = %s（希望 %s%s）\")")]
if len(h) != 1:
    raise SystemExit("PATCH FAIL join line %d" % len(h))
L[h[0]] = ("			{\n"
           "				int32 DupJ = 0;\n"
           "				TSet<int32> SeenJ;\n"
           "				for (TActorIterator<AXGearCCPawn> Jt(GetWorld()); Jt; ++Jt) { if (Jt->Team == PlayerTeam && !Jt->bIsDecoy) { if (SeenJ.Contains(Jt->RoleIdx)) { ++DupJ; } SeenJ.Add(Jt->RoleIdx); } }\n"
           "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-ROLE] 入ってきた: %s = %s（希望 %s%s）｜ 自分のチームのロールの重なり %d%s\"), *NP->NameTag, Roles[RoleJoin].Name, Roles[RoleSel].Name,\n"
           "				       RoleJoin != RoleSel ? TEXT(\" は使われていた = 空いているロール\") : TEXT(\"\"), DupJ,\n"
           "				       bJoinNoFree ? (GXGearCCJoinNoFree != 0 ? TEXT(\" 🔴 空きを探さない（xgear.CCJoinNoFree の陰性対照）\") : TEXT(\" 🔴 空いているロールが無い（観戦・bot を外す = 後で）\")) : TEXT(\"\"));\n"
           "			}")
s = "\n".join(L)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok join line")
edit("XGearCCGameMode.h", [("	int32 RoleSwapStep = 0;      // xgear.CCRoleSwapTest（docs/78 §5l-1）\n",
                            "	int32 RoleSwapStep = 0;      // xgear.CCRoleSwapTest（docs/78 §5l-1）\n"
                            "	bool bJoinNoFree = false;    // 監査 段 6 c C-2\n"
                            "	bool bHitMoveInit = false;   // xgear.CCHitMoveTest（監査 段 6 c C-1）\n"
                            "	uint8 HitMoveSerial = 0;\n"
                            "	float HitMoveUntil = -1.f;\n")])

# docs/86 §6 と XGearCCNet.h の文言（C-1）
p = os.path.join(REPO, "docs", "86_CC_Network_Design.md")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "| 被弾の向き | 🔴 段 6 ③ = 持ち主だけ（機体の HitFrom = 撃った機体の今の位置・番号）。見通しで位置を絞る版では絞りの対象 |"
if s.count(a) == 1:
    s = s.replace(a, "| 被弾の向き | 🔴 段 6 ③ = 持ち主だけ（機体の HitFrom）。🔴 監査 段 6 c C-1 = 向きはサーバーで当たった時に出し、その向きの 30 m 先の点を配る（源 = 弾の来た所・爆風・レイ・ドローン・2 m 未満なら撃った機体）= 手元の自機が動いても弧の向きは変わらない |")
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok docs86")
else:
    raise SystemExit("PATCH FAIL docs86 %d" % s.count(a))
edit("XGearCCNet.h", [("	UPROPERTY() FVector_NetQuantize Origin = FVector::ZeroVector;   // 撃った機体の位置\n",
                       "	UPROPERTY() FVector_NetQuantize Origin = FVector::ZeroVector;   // 向きの点（サーバーで当たった時の向きの 30 m 先 = 監査 段 6 c C-1）\n")])
print("ok p128")
