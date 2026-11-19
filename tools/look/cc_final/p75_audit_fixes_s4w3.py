# -*- coding: utf-8 -*-
"""監査役の段 4 波 3 の報告（tools/look/cc_final/net_audit_stage4_w3.md = 直してから 4 件・全部 飛行の枝）の直し。
   B-4 飛行の境界が盤面の既定の四角を読んでいた（param bounds は Board の WalkMin / WalkMax に入る。BoundsMin / Max は書く所が無い = 盤面 B で y ±115 m で止まっていた）
       → WalkMin / WalkMax を読む
   B-1 着地の指定: 余白の無い点を狙うと 40 m の確かめの前に返っていた・敵の拠点の区画と境界を見ていなかった
       → 距離 → 狙った面 → 余白（無ければ周り 4 m）→ 行ってよい点（コアの円・境界・敵の拠点の区画）の順に全部通す。自動で探す点も同じ確かめ
       + 自動着地に出口: 8 秒 着かなければ、やめて探し直す（状態の欄 FlyAutoT）
   B-2 猶予 5 秒が入るたびに張り直されていた（EN 0 のまま飛び続けられる）→ 猶予は 1 回の飛行に 1 度（状態の欄 bFlyGraced）。2 度目からはすぐ自動で探す
   B-3 安全の網（落下が長い → 飛行へ戻す）がコアの円の内でも働いていた（落とし口の降下を飛行に変えて、円の縁へ置き直す）→ 円の内では働かない
   + 照合: 飛行の EN も比べる（1.5 より離れたら切り替え）
   + 道具: 味方だけに配るアクタの見張り（台帳の team_only_actors = 関係の関数が在る・全員に配る設定が無い）+ 陰性対照
   + 形 A の試し: 台本 12（人の機体を周回の道の 1 点に横向きに置く）・xgear.CCNetAutoSkill 4（飛ぶ → 空洞の上で切る → 猶予 → 自動着地）・手元の行に着地の予定の数"""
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


def rep(s, old, new, rel, n=1):
    c = s.count(old)
    if c != n:
        raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (rel, n, c, old[:90]))
    return s.replace(old, new)


# ---- 運動 ----
rel = os.path.join(X, "XGearCCMovement.cpp")
p, crlf, s = load(rel)
a = s.index("bool UXGearCCMovement::FlyDesignate(const FVector& From, FVector2D& Out) const\n")
b = s.index("UXGearCCMovement::FFloor UXGearCCMovement::SampleFloor(const FVector& C, float YawDeg) const\n")
# FlyFindLanding の後ろにコメントが在るかもしれない = SampleFloor の直前の「// 🔴」で始まる行は無い前提（FlyFloorBelow の注は FlyFloorBelow の前）
NEW = '''bool UXGearCCMovement::FlyPointAllowed(const FVector2D& P) const
{
	// 降りに行ってよい点: コアの円の外・盤面の境界の内・敵の拠点の区画の外
	if (bNoFlyOn && FVector2D::DistSquared(P, NoFlyCm) < NoFlyRCm * NoFlyRCm) { return false; }
	if (bBoundsOn && (P.X < BoundsMinCm.X || P.X > BoundsMaxCm.X || P.Y < BoundsMinCm.Y || P.Y > BoundsMaxCm.Y)) { return false; }
	if (bZonesOn)
	{
		for (int32 Zi = 0; Zi < NEnemyBase && Zi < 2; ++Zi) { if (FVector2D::DistSquared(P, EnemyBaseCm[Zi]) < FMath::Square(EnemyBaseRCm + 300.f)) { return false; } }
	}
	return true;
}

bool UXGearCCMovement::FlyDesignate(const FVector& From, FVector2D& Out) const
{
	// 🔴 監査 段 4 波 3 の B-1: 確かめの順 = 狙った面（床・動く物でない・壁でない）→ 距離 40 m → 余白（無ければ周り 4 m の 8 点）→ 行ってよい点。全部を通った点だけ返す
	const UWorld* W = GetWorld();
	if (!W) { return false; }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCFlyAim), false, GetOwner());
	const FVector Eye = From + FVector(0.f, 0.f, 30.f), Dir = FRotator(FirePitchDeg, FireYawDeg, 0.f).Vector();
	FHitResult H;
	if (!W->LineTraceSingleByObjectType(H, Eye, Eye + Dir * 12000.f, Obj, Q)) { return false; }
	if (H.ImpactNormal.Z < 0.5f) { return false; }   // 壁の面は指せない
	if (H.GetActor() && H.GetActor()->ActorHasTag(TEXT("CCWall"))) { return false; }
	if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }
	const FVector2D Pt(H.ImpactPoint.X, H.ImpactPoint.Y);
	if (FVector2D::Distance(Pt, FVector2D(From.X, From.Y)) > XGearCC::Skill::FlyDesignateM * 100.f) { return false; }
	float Zc = 0.f;
	if (FlyPointAllowed(Pt) && FlyClearAt(FVector(Pt.X, Pt.Y, From.Z), 0.f, Zc)) { Out = Pt; return true; }
	for (int32 k = 0; k < 8; ++k)
	{
		const float A = 6.2831853f * float(k) / 8.f;
		const FVector2D Q2(Pt.X + FMath::Cos(A) * 400.f, Pt.Y + FMath::Sin(A) * 400.f);
		if (FVector2D::Distance(Q2, FVector2D(From.X, From.Y)) > XGearCC::Skill::FlyDesignateM * 100.f) { continue; }
		if (FlyPointAllowed(Q2) && FlyClearAt(FVector(Q2.X, Q2.Y, From.Z), 0.f, Zc)) { Out = Q2; return true; }
	}
	return false;
}

bool UXGearCCMovement::FlyFindLanding(const FVector& From, FVector2D& Out) const
{
	// 近い輪から順に 16 方向（5 m 刻み・80 m まで）。最初に「行ってよい・余白の在る床」が在った点
	for (int32 r = 1; r <= 16; ++r)
	{
		for (int32 k = 0; k < 16; ++k)
		{
			const float A = 6.2831853f * float(k) / 16.f;
			const FVector P(From.X + FMath::Cos(A) * float(r) * 500.f, From.Y + FMath::Sin(A) * float(r) * 500.f, From.Z);
			if (!FlyPointAllowed(FVector2D(P.X, P.Y))) { continue; }
			float Z = 0.f;
			if (FlyClearAt(P, 0.f, Z)) { Out = FVector2D(P.X, P.Y); return true; }
		}
	}
	return false;
}

'''
s = s[:a] + NEW + s[b:]
# 猶予は 1 回の飛行に 1 度
s = rep(s, "					if (!bAutoLand) { FlyGraceT = Skill::FlyGraceSec; }\n", "					if (!bAutoLand) { FlyGraceT = bFlyGraced ? 0.05f : Skill::FlyGraceSec; bFlyGraced = true; }   // 🔴 監査 B-2: 猶予は 1 回の飛行に 1 度\n", rel)
s = rep(s, "				else { FlyGraceT = Skill::FlyGraceSec; }   // 下が空洞・縁・柵の上 = 猶予（指すか、自動で探す）\n", "				else { FlyGraceT = bFlyGraced ? 0.05f : Skill::FlyGraceSec; bFlyGraced = true; }   // 下が空洞・縁・柵の上 = 猶予（1 回の飛行に 1 度。2 度目からはすぐ自動で探す）\n", rel)
s = rep(s, "{ bFlying = true; bAutoLand = false; bFlyDesc = false; FlyGraceT = 0.f; FlyBaseZCm = FloorZCm; ++FlyStarts; }", "{ bFlying = true; bAutoLand = false; bFlyDesc = false; bFlyGraced = false; FlyAutoT = 0.f; FlyGraceT = 0.f; FlyBaseZCm = FloorZCm; ++FlyStarts; }", rel)
# 安全の網はコアの円の内では働かない
s = rep(s, "		FlyStuckT = (!bFlying && bDropping && (bFallSupported || DropT > 2.5f)) ? (FlyStuckT + Dt) : 0.f;", "		FlyStuckT = (!bFlying && !bInNoFly && bDropping && (bFallSupported || DropT > 2.5f)) ? (FlyStuckT + Dt) : 0.f;   // 🔴 監査 B-3: コアの円の内（落とし口の降下）では働かない", rel)
s = rep(s, "			FlyStuckT = 0.f;\n			bFlying = true;\n			bAutoLand = false;\n			bFlyDesc = false;\n", "			FlyStuckT = 0.f;\n			bFlying = true;\n			bAutoLand = false;\n			bFlyDesc = false;\n			bFlyGraced = true;\n			FlyAutoT = 0.f;\n", rel)
# 自動着地の出口
s = rep(s, "			else if (bAutoLand)\n			{\n				const FVector2D To(LandXCm - Cur.X, LandYCm - Cur.Y);\n				const float Dl = float(To.Size());\n",
        "			else if (bAutoLand)\n			{\n				const FVector2D To(LandXCm - Cur.X, LandYCm - Cur.Y);\n				const float Dl = float(To.Size());\n"
        "				FlyAutoT += Dt;\n"
        "				if (FlyAutoT > 8.f) { bAutoLand = false; FlyAutoT = 0.f; FlyGraceT = 0.05f; ++FlyAutoGiveUps; }   // 🔴 監査 B-1: 着けない点へ向かい続けない（壁に止められた等）= やめて探し直す\n"
        "				else\n", rel)
s = rep(s, "						if (FlyFindLanding(Cur, Pt)) { bAutoLand = true; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyAutoFinds; }\n", "						if (FlyFindLanding(Cur, Pt)) { bAutoLand = true; FlyAutoT = 0.f; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyAutoFinds; }\n", rel)
s = rep(s, "				if (FlyDesignate(Cur, Pt)) { bAutoLand = true; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyDesignates; }\n", "				if (FlyDesignate(Cur, Pt)) { bAutoLand = true; FlyAutoT = 0.f; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyDesignates; }\n", rel)
# 照合: 飛行の EN
s = rep(s, "&& (Mine.bSilence == ((S.Flags2 & 16) != 0))\n" if "bSilence == ((S.Flags2 & 16)" in s else "&& (Mine.bFlyDesc == ((S.Flags2 & 8) != 0));",
        ("&& (Mine.bSilence == ((S.Flags2 & 16) != 0)) && (FMath::Abs(Mine.FlyEN - S.FlyEN) < 1.5f)\n" if "bSilence == ((S.Flags2 & 16)" in s else "&& (Mine.bFlyDesc == ((S.Flags2 & 8) != 0)) && (FMath::Abs(Mine.FlyEN - S.FlyEN) < 1.5f);"), rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCMovement.h")
p, crlf, s = load(rel)
s = rep(s, "X(float, LandXCm) X(float, LandYCm) X(float, FlyStuckT)", "X(float, LandXCm) X(float, LandYCm) X(float, FlyStuckT) X(float, FlyAutoT)", rel)
s = rep(s, "X(bool, bFlying) X(bool, bAutoLand) X(bool, bFlyDesc)", "X(bool, bFlying) X(bool, bAutoLand) X(bool, bFlyDesc) X(bool, bFlyGraced)", rel)
s = rep(s, "	bool bFlyDesc = false;                     // 降下している（飛行のまま高さを下げる = 床を確かめながら）\n",
        "	bool bFlyDesc = false;                     // 降下している（飛行のまま高さを下げる = 床を確かめながら）\n"
        "	bool bFlyGraced = false;                   // この飛行で猶予を使った（猶予は 1 回の飛行に 1 度）\n"
        "	float FlyAutoT = 0.f;                      // 自動着地へ向かっている秒（8 秒で やめて探し直す）\n"
        "	int32 FlyAutoGiveUps = 0;                  // 証人\n"
        "	bool FlyPointAllowed(const FVector2D& P) const;   // 降りに行ってよい点（コアの円・境界・敵の拠点の区画）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "			Move->BoundsMinCm = FVector2D((Bf->BoundsMin.X + 5.f) * 100.f, -(Bf->BoundsMax.Y - 5.f) * 100.f);\n			Move->BoundsMaxCm = FVector2D((Bf->BoundsMax.X - 5.f) * 100.f, -(Bf->BoundsMin.Y + 5.f) * 100.f);\n",
        "			// 🔴 監査 段 4 波 3 の B-4: param bounds が入るのは WalkMin / WalkMax（BoundsMin / Max は既定の四角のまま = 盤面 B で y ±115 m で止まっていた）\n"
        "			const bool bWalk = Bf->WalkMin.X < Bf->WalkMax.X && Bf->WalkMin.Y < Bf->WalkMax.Y;\n"
        "			const FVector2D Bmin = bWalk ? Bf->WalkMin : Bf->BoundsMin, Bmax = bWalk ? Bf->WalkMax : Bf->BoundsMax;\n"
        "			Move->BoundsMinCm = FVector2D((Bmin.X + 5.f) * 100.f, -(Bmax.Y - 5.f) * 100.f);\n"
        "			Move->BoundsMaxCm = FVector2D((Bmax.X - 5.f) * 100.f, -(Bmin.Y + 5.f) * 100.f);\n", rel)
s = rep(s, "	if (XGearCCSimStat::NetAutoSkillMode() == 2)\n",
        "	if (XGearCCSimStat::NetAutoSkillMode() == 4)\n"
        "	{\n"
        "		// 試し（段 4 波 3・形 A）: 30 秒の周期。1 秒 = 飛ぶ・前へ全開 → 7 秒 = 切る（空洞の上なら猶予）→ 指さない = 猶予が切れて自動着地\n"
        "		const AXGearCCGameState* GS4 = AXGearCCGameState::Get(GetWorld());\n"
        "		const float C4 = (GS4 && GS4->MatchStartTime >= 0.f) ? FMath::Fmod(GS4->Elapsed(), 30.f) : -1.f;\n"
        "		Move->bSkillQ = false; Move->bSkillE = false; Move->bSkillF = false;\n"
        "		Move->bSkillAlt = (C4 >= 1.f && C4 < 1.1f) || (C4 >= 7.f && C4 < 7.1f);\n"
        "		Move->Throttle = (C4 >= 1.5f && C4 < 7.f) ? 1.f : 0.f;\n"
        "		Move->Steer = 0.f;\n"
        "		Move->bBrake = !(C4 >= 1.5f && C4 < 7.f);\n"
        "		Move->bAimSteer = false;\n"
        "	}\n"
        "	if (XGearCCSimStat::NetAutoSkillMode() == 2)\n", rel)
s = rep(s, "			for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) == Team) { ++TsOwn; TsMarks += Ti->Marks.Num(); } else { ++TsFoe; } }\n",
        "			int32 TsLands = 0;\n			for (TActorIterator<AXGearCCTeamState> Ti(GetWorld()); Ti; ++Ti) { if (int32(Ti->Team) == Team) { ++TsOwn; TsMarks += Ti->Marks.Num(); TsLands += Ti->Lands.Num(); } else { ++TsFoe; } }\n", rel)
s = rep(s, "・自動 %d・始めた %d・降りた %d\"),", "・自動 %d・始めた %d・降りた %d・着地の予定 %d・探した %d\"),", rel)
s = rep(s, "Move->bAutoLand ? 1 : 0, Move->FlyStarts, Move->FlyLands);\n", "Move->bAutoLand ? 1 : 0, Move->FlyStarts, Move->FlyLands, TsLands, Move->FlyAutoFinds);\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---- 台本 12（サーバー）: 人の機体を周回の道の 1 点に横向きに置く（30 秒ごと）----
rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCDrone.h\"\n", "#include \"XGearCCDrone.h\"\n#include \"XGearCCBoard.h\"\n", rel)
s = rep(s, "	// ---- 2. 機体ごとのスキル ----\n",
        "	// ---- 試し（台本 12 = 形 A の飛行・空洞の上）: 30 秒ごとに、人の機体を周回の道の 1 点へ道の横向きに置く（手元は xgear.CCNetAutoSkill 4）----\n"
        "	if (RuleTestMode() == 12 && InPlay())\n"
        "	{\n"
        "		const int32 Cyc = FMath::FloorToInt(GS->Elapsed() / 30.f) + 200;\n"
        "		const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);\n"
        "		if (Cyc != SkillTestPh && Bd && Bd->Loops.Num() > 0 && Bd->Loops[0].Pts.Num() >= 2)\n"
        "		{\n"
        "			for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
        "			{\n"
        "				if (!It->IsPlayerControlled() || It->bDead || !It->Move || It->MaxHP <= 0.f) { continue; }\n"
        "				SkillTestPh = Cyc;\n"
        "				const FVector2D S0 = Bd->Loops[0].Pts[0], S1 = Bd->Loops[0].Pts[1];\n"
        "				const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(S1.Y - S0.Y, S1.X - S0.X)) - 90.f;\n"
        "				It->Move->bFlying = false; It->Move->bAutoLand = false; It->Move->bFlyDesc = false; It->Move->FlyGraceT = 0.f; It->Move->FlyEN = 100.f;\n"
        "				It->PlaceAt(S0, Yaw);\n"
        "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 12: %s を周回の道の 1 点へ横向きに置いた\"), MatchT(), *It->GetName());\n"
        "				break;\n"
        "			}\n"
        "		}\n"
        "	}\n"
        "	// ---- 2. 機体ごとのスキル ----\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---- 台帳と道具 ----
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {e["name"] for e in reg["server_only_writes"]}
ADD = [
    {"name": "飛行の状態（運動の状態の欄）", "pattern": "(->|\\.)(bFlying|bAutoLand|bFlyDesc|bFlyGraced|FlyGraceT|FlyEN|FlyIdleT|FlyBaseZCm|LandXCm|LandYCm|FlyStuckT|FlyAutoT)\\s*(=[^=]|\\+=|-=)",
     "allow_files": ["XGearCCMovement\\.cpp", "XGearCCRules\\.cpp", "XGearCCSkills\\.cpp", "XGearCCPawn\\.cpp"]},
    {"name": "飛行の設定（機体が毎フレーム入れる = 両側で同じ）", "pattern": "(->|\\.)(bFlightRole|bNoFlyOn|NoFlyCm|NoFlyRCm|bBoundsOn|BoundsMinCm|BoundsMaxCm)\\s*=[^=]", "allow_files": ["XGearCCPawn\\.cpp"]},
    {"name": "追尾ドローンのサーバーの側の欄", "pattern": "(->|\\.)(bAttached|ChaseT|AttachT|Owner0)\\s*(=[^=]|\\+=)", "allow_files": ["XGearCCSkills\\.cpp"]},
]
for e in ADD:
    if e["name"] not in names:
        reg["server_only_writes"].append(e)
for e in reg["server_only_writes"]:
    if e["name"] in ("見えている敵の印（Marks）", "着地の予定（Lands）"):
        e["pattern"] = e["pattern"].replace("(Add|Emplace|Insert|RemoveAt|Reset|Empty)", "(Add|Emplace|Insert|RemoveAt|RemoveAtSwap|Reset|Empty|SetNum)")
reg["team_only_actors"] = [{
    "class": "AXGearCCTeamState", "file": "XGearCCTeamState.cpp", "members": ["Team", "Marks", "Lands"],
    "must": ["bool AXGearCCTeamState::IsNetRelevantFor\\(", "bAlwaysRelevant\\s*=\\s*false", "static int32 GXGearCCTeamStateAll\\s*=\\s*0\\s*;", "VP->Team == int32\\(Team\\)"],
    "must_not": ["bAlwaysRelevant\\s*=\\s*true", "bOnlyRelevantToOwner\\s*=\\s*true", "Super::IsNetRelevantFor"]}]
if not any(r.get("name", "").startswith("AXGearCCDrone（AActor") for r in reg.get("inherited", [])):
    reg.setdefault("inherited", []).append({"name": "AXGearCCDrone（AActor の既定の動きの複製）", "to": "全員", "rate": "動いている間・上限 30 /s（ctor = SetReplicatingMovement(true)・SetNetUpdateFrequency(30)）",
                                            "note": "追尾ドローンの位置（サーバーが SetActorLocation で動かす）。最長 8 + 4 秒・同時に出るのはオペレーターの数まで"})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "猶予は 1 回の飛行に 1 度" not in r["checks"]:
        r["checks"] += " ｜ 飛行の着地の指定の確かめの順 = 狙った面（床・動く物と壁でない）→ 40 m → 余白（無ければ周り 4 m）→ 行ってよい点（コアの円・盤面の境界・敵の拠点の区画の外）。猶予は 1 回の飛行に 1 度・自動着地は 8 秒で探し直す"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")

rel = "tools/net/xgear_net_audit.py"
p, crlf, s = load(rel)
s = rep(s, "    # ---- サーバーだけが書く値（N-1）\n",
        "    # ---- 味方だけに配るアクタ（N-10）: 関係の関数が在る・全員に配る設定が無い（複製の条件ではなくアクタの関係で守っている物 = 名前の表では見張れない）\n"
        "    bad = []\n"
        "    for ent in reg.get(\"team_only_actors\", []):\n"
        "        src_t = F.get(ent[\"file\"], \"\")\n"
        "        if not src_t:\n"
        "            bad.append(\"%s: ファイルが無い\" % ent[\"file\"])\n"
        "            continue\n"
        "        for pat in ent.get(\"must\", []):\n"
        "            if not re.search(pat, src_t):\n"
        "                bad.append(\"%s: 要る行が無い /%s/\" % (ent[\"file\"], pat))\n"
        "        for pat in ent.get(\"must_not\", []):\n"
        "            if re.search(pat, src_t):\n"
        "                bad.append(\"%s: 在ってはいけない行 /%s/\" % (ent[\"file\"], pat))\n"
        "    rows.append({\"key\": \"n10_team_only_actor\", \"rule\": \"N-10・N-16\", \"n\": len(bad), \"limit\": 0, \"ok\": not bad, \"what\": \"味方だけに配るアクタの関係の守りが外れている\", \"where\": bad[:6]})\n"
        "    # ---- サーバーだけが書く値（N-1）\n", rel)
s = rep(s, "            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\",", "            (\"n10_team_only_actor\", \"XGearCCTeamState.cpp\", \"\\nvoid _T9(AXGearCCTeamState* T) { T->bAlwaysRelevant = true; }\\n\"),\n            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\",", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p75")
