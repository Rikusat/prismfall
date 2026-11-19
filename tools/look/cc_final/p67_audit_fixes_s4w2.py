# -*- coding: utf-8 -*-
"""監査役の段 4 波 2 の報告（tools/look/cc_final/net_audit_stage4_w2.md = 直してから 1 件）の直し。p66（オペレーター）の後に当てる。
   B-1 壁の縦横の切り替えを刻みの中で数える（運動の状態の欄 bSkOptV: Q を押した刻み = 横に戻す・Q を押している刻みに右クリックを押した = 90° 回す）。
       規則と手元の下見の両方がそこを読む（前 = 規則はフレームの最後の入力の bSkillQ を見ていた・下見は手元の別の変数）
   先行分を 1 つの関数に（AXGearCCPawn::NetLeadSec = 控えの数〔上限 60〕× 刻み × xgear.CCLeadK）= 壁とアンカーが同じ物を使う
   復帰で、壁の回数・天蓋 / スキャン / ドローンの再使用を満に戻さない（倒されると得をする形だった）
   アンカーフィールドは高さも見る（上下 6 m の内 = 飛行と、コアの内部の上下の階）
   台帳: 見張り 3 つ・口の確かめの文・陰性対照 1 つ
   台本 6 に足す: 生えている途中の壁の中へ機体を置く → 固まった後に動けるか（監査役の「測っていない所」①）"""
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


fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(bool, bPrevSkAlt)", "X(bool, bPrevSkAlt) X(bool, bSkOptV)"),
    ("	float SkAimYawDeg = 0.f, SkAimPitchDeg = 0.f;",
     "	bool bSkOptV = false;          // 🔴 壁の下見の向き（縦）= 刻みが数える（状態の欄）。Q を押した刻み = 横・下見の間の右クリック = 90° 回す\n"
     "	float SkAimYawDeg = 0.f, SkAimPitchDeg = 0.f;"),
    ("	FVector2D SlowCm[4];\n", "	FVector2D SlowCm[4];\n	float SlowZCm[4] = { 0.f, 0.f, 0.f, 0.f };   // 区画の高さ（上下 6 m の内だけ効く）\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	if (!bSkillQ && bPrevSkQ) { SkillEdge |= 16; }\n",
     "	// 🔴 監査 段 4 波 2 の B-1: 壁の下見の向きは刻みの中で数える（フレームの最後の入力で見ない）\n"
     "	if (bSkillQ && !bPrevSkQ) { bSkOptV = false; }\n"
     "	if (bSkillQ && bSkillAlt && !bPrevSkAlt) { bSkOptV = !bSkOptV; }\n"
     "	if (!bSkillQ && bPrevSkQ) { SkillEdge |= 16; }\n"),
    ("if (FVector2D::DistSquared(FVector2D(L0.X, L0.Y), SlowCm[i]) <= SlowRCm[i] * SlowRCm[i]) { bInSlowField = true; break; }",
     "if (FMath::Abs(float(L0.Z) - SlowZCm[i]) <= 600.f && FVector2D::DistSquared(FVector2D(L0.X, L0.Y), SlowCm[i]) <= SlowRCm[i] * SlowRCm[i]) { bInSlowField = true; break; }"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("	if ((Edge & 1) != 0) { K.bWallVertical = false; }\n	if (P->Move->bSkillQ && (Edge & 8) != 0) { K.bWallVertical = !K.bWallVertical; }\n", ""),
    ("P->Move->SkAimPitchDeg, K.bWallVertical, C, Yaw, Mask))", "P->Move->SkAimPitchDeg, P->Move->bSkOptV, C, Yaw, Mask))"),
    ("				       K.bWallVertical ? TEXT(\"縦\") : TEXT(\"横\"),", "				       P->Move->bSkOptV ? TEXT(\"縦\") : TEXT(\"横\"),"),
    ("	const float U = P->Sk.Ult;\n	P->Sk = FXGearCCSkillState();\n	if (bKeepUlt) { P->Sk.Ult = U; }\n",
     "	const FXGearCCSkillState Old = P->Sk;\n"
     "	P->Sk = FXGearCCSkillState();\n"
     "	if (bKeepUlt)\n"
     "	{\n"
     "		// 復帰: 奥の手のたまりと、回数・再使用は持ち越す（倒されると満に戻る、にしない = 監査 段 4 波 2）\n"
     "		P->Sk.Ult = Old.Ult;\n"
     "		P->Sk.WallCharges = Old.WallCharges; P->Sk.WallRechargeT = Old.WallRechargeT;\n"
     "		P->Sk.CanopyReadyAt = Old.CanopyReadyAt; P->Sk.ScanReadyAt = Old.ScanReadyAt; P->Sk.DroneReadyAt = Old.DroneReadyAt;\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("MeV->Move->FirePitchDeg, MeV->bWallVertLocal, Cw, Yw, Mk))", "MeV->Move->FirePitchDeg, MeV->Move->bSkOptV, Cw, Yw, Mk))"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	bool InOwnBaseZone() const;", "	float NetLeadSec() const;         // 🔴 クライアントの自機がサーバーより先を踏んでいる分（秒）。時刻で入り切りする物（壁・区画）が使う。ほかは 0\n	bool InOwnBaseZone() const;"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("bool AXGearCCPawn::InOwnBaseZone() const\n{\n",
     "float AXGearCCPawn::NetLeadSec() const\n"
     "{\n"
     "	// 控えの数 = サーバーがまだ知らせてこない入力の数 ≈ 行きの遅れ + サーバーの溜め + 帰りの遅れ。手元のサーバーの時刻は帰りの遅れの分だけ古い = 足すとちょうど合う（実測 = docs/86 §4.1）\n"
     "	//   上限 60 刻み（0.5 秒）= 知らせが欠けて控えが伸びたときに、先行分が伸び続けない\n"
     "	if (!Move || Move->NetMode != UXGearCCMovement::ECCNetMode::ClientOwn) { return 0.f; }\n"
     "	return float(FMath::Min(Move->History.Num(), 60)) * Move->FixedDt * XGearCCSimStat::LeadK();\n"
     "}\n"
     "\n"
     "bool AXGearCCPawn::InOwnBaseZone() const\n{\n"),
    ("	// 壁の下見の向き（手元）: Q を押した = 横に戻す・下見の間の右クリック = 90° 回す（サーバーの数え方と同じ）\n"
     "	if (Move->bSkillQ && !bPrevQKey) { bWallVertLocal = false; }\n"
     "	if (Move->bSkillQ && Move->bSkillAlt && !bPrevAltKey) { bWallVertLocal = !bWallVertLocal; }\n"
     "	bPrevQKey = Move->bSkillQ;\n"
     "	bPrevAltKey = Move->bSkillAlt;\n", ""),
    ("			const float LeadF = (Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) ? float(Move->History.Num()) * Move->FixedDt * XGearCCSimStat::LeadK() : 0.f;\n", "			const float LeadF = NetLeadSec();\n"),
    ("				Move->SlowRCm[Move->NSlow] = Fd.R * 100.f;\n", "				Move->SlowRCm[Move->NSlow] = Fd.R * 100.f;\n				Move->SlowZCm[Move->NSlow] = float(Fd.Pos.Z);\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("			if (Me && Me->Move && Me->Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn) { Lead = float(Me->Move->History.Num()) * Me->Move->FixedDt * XGearCCSimStat::LeadK(); }", "			if (Me) { Lead = Me->NetLeadSec(); }"),
])

# ---- 台本 6 に足す: 生えている途中の壁の中へ機体を置く ----
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("#include \"XGearCCTeamState.h\"\n", "#include \"XGearCCTeamState.h\"\n#include \"XGearCCWall.h\"\n"),
    ("		else if (TestStep == 17 && T >= 53.f) { Mark(TEXT(\"台本の終わり\")); }\n",
     "		else if (TestStep == 17 && T >= 55.5f) { PutAll(); Mark(TEXT(\"置き直した（3 枚目の前）\")); }\n"
     "		else if (TestStep >= 18 && TestStep <= 20)\n"
     "		{\n"
     "			// 監査役の「測っていない所」: 生えている途中（節を決めた後・固まる 0.3 秒前）の壁の中心へ B0 を置く → 固まった後に動けるか\n"
     "			AXGearCCWall* Wl = nullptr;\n"
     "			for (TActorIterator<AXGearCCWall> Wt(GetWorld()); Wt; ++Wt) { Wl = *Wt; break; }\n"
     "			auto Where = [&](const TCHAR* What)\n"
     "			{\n"
     "				if (!Wl) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本: 壁の中の B0（%s）= 壁が無い\"), T, What); return; }\n"
     "				const FVector L = Wl->GetActorTransform().InverseTransformPosition(B0->GetActorLocation());\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本: 壁の中の B0（%s）= 壁の中心から 厚さの向き %.2f m・長さの向き %.2f m・速さ %.1f・節のビット %d\"), T, What, float(L.X) / 100.f, float(L.Y) / 100.f,\n"
     "				       B0->Move ? B0->Move->FwdSpeedMps : 0.f, int32(Wl->Mask));\n"
     "			};\n"
     "			if (TestStep == 18 && T >= 57.2f)\n"
     "			{\n"
     "				if (Wl) { const FVector Wp = Wl->GetActorLocation(); Put(B0, float(Wp.X) / 100.f, -float(Wp.Y) / 100.f, 0.f); }\n"
     "				Where(TEXT(\"置いた = 固まる 0.3 秒前\"));\n"
     "				Mark(TEXT(\"B0 を生えている途中の壁の中心へ置いた\"));\n"
     "			}\n"
     "			else if (TestStep == 19 && T >= 58.5f) { Where(TEXT(\"固まって 1 秒後・止まったまま\")); Mark(TEXT(\"固まって 1 秒後\")); }\n"
     "			else if (TestStep == 20 && T >= 60.5f) { Where(TEXT(\"前へ 2 秒 走らせた後\")); Mark(TEXT(\"前へ 2 秒 走らせた後\")); B0->SetDrive(0.f, 0.f, true); }\n"
     "			if (T >= 58.5f && T < 60.5f) { B0->SetDrive(1.f, 0.f, false); }\n"
     "		}\n"
     "		else if (TestStep == 21 && T >= 61.f) { Mark(TEXT(\"台本の終わり\")); }\n"),
    ("		D->Move->bSkillQ = (T >= 4.f && T < 4.5f) || (T >= 20.f && T < 20.5f);\n		if (T >= 3.9f && T < 21.f) { AimD(); }\n",
     "		D->Move->bSkillQ = (T >= 4.f && T < 4.5f) || (T >= 20.f && T < 20.5f) || (T >= 56.f && T < 56.5f);\n		if ((T >= 3.9f && T < 21.f) || (T >= 55.6f && T < 57.f)) { AimD(); }\n"),
])

# ---- 台帳・道具 ----
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
names = {e["name"] for e in reg["server_only_writes"]}
ADD = [
    {"name": "結晶の壁（複製の欄・節の HP）と区画の終わる時刻", "pattern": "(->|\\.)(SolidTime|EndTime|Mask|Hp8|NodeHP|bMaskDecided)(\\[[^\\]]*\\])?\\s*(=[^=]|\\|=|&=|\\+=|-=)",
     "allow_files": ["XGearCCWall\\.cpp", "XGearCCSkills\\.cpp", "XGearCCRules\\.cpp", "XGearCCTeamState\\.cpp"]},
    {"name": "区画の連れの並び（FieldHP・FieldOwners = Fields と同じ並び）", "pattern": "\\bField(HP|Owners)\\.(Add|Emplace|Insert|RemoveAt|RemoveAtSwap|Reset|Empty|SetNum)\\w*\\s*\\(", "allow_files": ["XGearCCSkills\\.cpp"]},
    {"name": "刻みが留めるスキルの向き（SkAim）", "pattern": "(->|\\.)SkAim(Yaw|Pitch)Deg\\s*(=[^=]|\\+=|-=)", "allow_files": ["XGearCCMovement\\.cpp"]},
]
for e in ADD:
    if e["name"] not in names:
        reg["server_only_writes"].append(e)
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "離した瞬間も刻みが留める" not in r["checks"]:
        r["checks"] += (" ｜ 離した瞬間も刻みが留める（SkillEdge の 16〜128）。ディフェンダー: 壁 = 回数（2 回分・12 秒）・置き場はサーバーの FindPlace（照準の向きから 8〜35 m に切る・床が在る・節ごとの床と段差・動く物の上は不可）"
                        "・向きは刻みが留めた SkAimYawDeg / SkAimPitchDeg・縦横は刻みが数えた bSkOptV ｜ 天蓋 = 再使用 20 秒（サーバーの時刻）｜ アンカーフィールド = 奥の手 100・自陣の拠点の区画の中からは出せない"
                        " ｜ オペレーター: スキャン = 再使用 18 秒 ｜ ドローン = 再使用 16 秒・相手はサーバーが選ぶ ｜ レイ = 奥の手 100（終盤は 6 秒の間もう 1 発）・照準の先 80 m 以内の床")
for r in reg["replicated"]:
    if r["name"] == "AXGearCCGameState::Fields":
        r["note"] = "区画（床に出る範囲の技）= 位置・半径・終わる時刻・種類（1 回復 / 2 アンカー = 敵の運動に効く・刻みの中で両側が判定 / 3 天蓋 = 外から入る敵の弾を球の面で止める / 4 サテライトレイの前触れ）・チーム"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
fix("tools/net/xgear_net_audit.py", [
    ("            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\",", "            (\"n1_server_only_writes\", \"XGearCCHUD.cpp\", \"\\nstatic void _T8(AXGearCCWall* W) { W->Mask = 31; }\\n\"),\n            (\"n10_team_only_leak\", \"XGearCCPawn.cpp\","),
])
print("ok p67")
