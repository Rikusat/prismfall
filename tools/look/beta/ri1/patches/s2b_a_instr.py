# -*- coding: utf-8 -*-
"""RI1 段 2b の A = 計器だけ（規則・運動の式は 1 字も変えない）。1 回だけ当てる（文字の置き換え = 1 か所に 1 つを確かめる）。
  1. [CC-SPD]（刻みごと）と [CC-PROTO]（0.5 秒ごと）に 場の内か・中心からの距離・場の倍率・遅さの残り を足す。1 台の人の機体も [CC-SPD]（側 H）を出す
  2. xgear.CCProtoKeysAt に「m秒」= 試合の秒 の形
  3. オーバードライブの証人の行（効き目の終わり・過熱の終わり = 弾の数と 1 秒あたり・押す前の 1 秒・防御崩しが出ていないか）
  4. 台本 75（確認部屋）: 相手のディフェンダーを走る線の横 5 m へ・流れたら F の前に置き直す・間隔 12 → 9 秒
  5. 台本 76 = 場の外と中の速さ（人の実キー・場なし 3 回 + 場あり 3 回）
使い方: py -3 -X utf8 tools/look/beta/ri1/patches/s2b_a_instr.py
"""
import io
import os
import sys

R = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", ".."))
S = os.path.join(R, "tools", "ue", "cpp_src", "XGear")


def sub(fn, pairs):
    p = os.path.join(S, fn)
    with io.open(p, "r", encoding="utf-8", newline="") as f:
        t = f.read()
    crlf = "\r\n" in t
    t = t.replace("\r\n", "\n")
    for a, b in pairs:
        n = t.count(a)
        if n != 1:
            print("🔴 %s: 当たる所が %d（1 のはず）: %s" % (fn, n, a[:90]))
            sys.exit(2)
        t = t.replace(a, b)
    if crlf:
        t = t.replace("\n", "\r\n")
    with io.open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)
    print("OK", fn, len(pairs))


# ---- 1. 運動の計器 ----
sub("XGearCCMovement.h", [
    ("	float StakeKStep = 1.f;        // 計器: 最後の刻みの杭の倍率\n",
     "	float StakeKStep = 1.f;        // 計器: 最後の刻みの杭の倍率\n"
     "	int32 StakeGeoDiag(float& OutDistM) const;   // 🔴 RI1 段 2b の計器（読むだけ）: 場の円の内に居るか（場ごとのビット・置いてから終わりまで）と、いちばん近い場の中心までの m（場が無い = −1）\n"),
])
sub("XGearCCMovement.cpp", [
    ("FORCENOINLINE void UXGearCCMovement::LogSpdStep(uint32 Seq)\n{\n",
     "//   🔴 RI1 段 2b: 側 H = 1 台の人の機体。後ろの 5 欄 = 場の倍率（最後の刻み）・場の円の内か（ビット）・中心から m（−1 = 場なし）・遅さの残り 秒・刻みの時計\n"
     "FORCENOINLINE int32 UXGearCCMovement::StakeGeoDiag(float& OutDistM) const\n{\n"
     "	OutDistM = -1.f;\n"
     "	if (!UpdatedComponent || NStake <= 0) { return 0; }\n"
     "	const FVector L = UpdatedComponent->GetComponentLocation();\n"
     "	const double Tc = (ClkStep > 0 && FixedDt > 0.f) ? double(ClkStep) * double(FixedDt) : double(ClkNowS);\n"
     "	int32 In = 0;\n"
     "	for (int32 i = 0; i < NStake; ++i)\n"
     "	{\n"
     "		const float D = float(FVector::Dist2D(L, StakePosCm[i])) / 100.f;\n"
     "		if (OutDistM < 0.f || D < OutDistM) { OutDistM = D; }\n"
     "		if (D <= StakeRm[i] && Tc >= double(StakeT0S[i]) && Tc < double(StakeEndS[i])) { In |= (1 << i); }\n"
     "	}\n"
     "	return In;\n"
     "}\n\n"
     "FORCENOINLINE void UXGearCCMovement::LogSpdStep(uint32 Seq)\n{\n"),
    ("((NetMode == ECCNetMode::ClientOwn) ? TEXT(\"C\") : TEXT(\"L\"));\n",
     "((NetMode == ECCNetMode::ClientOwn) ? TEXT(\"C\") : (bScript ? TEXT(\"L\") : TEXT(\"H\")));\n"
     "	float StkD = -1.f;\n"
     "	const int32 StkIn = StakeGeoDiag(StkD);\n"),
    ("x=%.3f y=%.3f yaw=%.3f k=%d fly=%d dash=%d\"),\n",
     "x=%.3f y=%.3f yaw=%.3f k=%d fly=%d dash=%d stk=%.2f in=%d fd=%.2f left=%.2f clk=%d\"),\n"),
    ("float(UpdatedComponent->GetComponentRotation().Yaw), int32(MoveKind), bFlying ? 1 : 0, (DashT > 0.f) ? 1 : 0);\n",
     "float(UpdatedComponent->GetComponentRotation().Yaw), int32(MoveKind), bFlying ? 1 : 0, (DashT > 0.f) ? 1 : 0, StakeKStep, StkIn, StkD, StakeSlowLeftSec(), ClkStep);\n"),
])
# ---- 1・2. 機体 ----
sub("XGearCCPawn.cpp", [
    ("Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn || Move->bScript)) ? GXGearCCSpdLog : 0;",
     "Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn || Move->bScript || (Move->NetMode == UXGearCCMovement::ECCNetMode::Local && bMe && IsPlayerControlled() && !Move->bBotIn))) ? GXGearCCSpdLog : 0;"),
    ("高さ %.2f m ｜ 計器 %.2f・点火 %d・押す力 %.1f m/s²・上限 %.1f m/s\"),\n",
     "高さ %.2f m ｜ 計器 %.2f・点火 %d・押す力 %.1f m/s²・上限 %.1f m/s ｜ 場の円の内 %d（中心から %.1f m・−1 = 場なし）・場の倍率 × %.2f・遅さの残り %.2f 秒\"),\n"),
    ("Move->BoostMeter, Move->BoostStarts, Move->bProtoBoost ? Move->ProtoLastPushMps2 : 0.f, Move->ProtoCapMps);\n",
     "Move->BoostMeter, Move->BoostStarts, Move->bProtoBoost ? Move->ProtoLastPushMps2 : 0.f, Move->ProtoCapMps, StkInP, StkDp, Move->StakeKStep, Move->StakeSlowLeftSec());\n"),
    ("			const FVector2D Mp = MapXY();\n			UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 速さ",
     "			const FVector2D Mp = MapXY();\n"
     "			float StkDp = -1.f;\n"
     "			const int32 StkInP = Move->StakeGeoDiag(StkDp) != 0 ? 1 : 0;   // 🔴 RI1 段 2b: スローフィールドの円の内か・倍率・残り（速さが付いて来たかを、倍率が立ったかと別の欄で見る）\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO] 速さ"),
    ("					else if (Ts.StartsWith(TEXT(\"+\"))) { bGoK = RelK >=",
     "					else if (Ts.StartsWith(TEXT(\"m\"))) { bGoK = TeK >= FCString::Atof(*Ts.Mid(1)); }   // 🔴 RI1 段 2b: 「m秒」= 試合の秒（台本 76 = サーバーの台本と同じ時計）\n"
     "					else if (Ts.StartsWith(TEXT(\"+\"))) { bGoK = RelK >="),
    ("「s秒」= 手元の予測で杭の遅さの残りがその秒を切った時（場を離れた後）\"), ECVF_Cheat);",
     "「s秒」= 手元の予測で杭の遅さの残りがその秒を切った時（場を離れた後）/「m秒」= 試合の秒\"), ECVF_Cheat);"),
])
# ---- 3. オーバードライブの証人 ----
sub("XGearCCPawn.h", [
    ("	TWeakObjectPtr<class AXGearCCPawn> StakeDmgFrom;\n};\n",
     "	TWeakObjectPtr<class AXGearCCPawn> StakeDmgFrom;\n"
     "	// 🔴 RI1 段 2b の計器（規則は見ない・口 1 のアサルトだけ書く）: オーバードライブの証人の行 = 弾の時刻の輪・押し続けている秒・効き目と過熱の間の弾と押していた秒\n"
     "	float OdwShotT[16] = {}; int32 OdwShotN = 0; float OdwHoldT = 0.f, OdwUntil = 0.f; uint8 OdwPh = 0;\n"
     "	int32 OdwPre = 0, OdwN[2] = { 0, 0 }; float OdwPreHold = 0.f, OdwHold[2] = { 0.f, 0.f };\n"
     "};\n"),
])
sub("XGearCCSkillsRi.cpp", [
    ("// ---- 1. オーバードライブ（アサルトの E）: 4 秒・",
     "// 🔴 RI1 段 2b の計器（読むだけ）: オーバードライブ 1 回ごとに 2 行 = 効き目の終わり / 過熱の終わり。弾 = FireFrom を呼んだ数・押していた = 撃てる条件（左クリック・麻痺でない・拠点の外）が続いた秒\n"
     "static FORCENOINLINE void OdWitness(AXGearCCPawn* P, float Tn, float Dt, bool bCan, int32 NShot, float T)\n{\n"
     "	FXGearCCSkillState& K = P->Sk;\n"
     "	if (K.OdUntil != K.OdwUntil)\n"
     "	{\n"
     "		K.OdwUntil = K.OdUntil;\n"
     "		const float S0 = K.OdUntil - Ri::OdSec;\n"
     "		K.OdwPre = 0;\n"
     "		for (int32 i = 0; i < FMath::Min(K.OdwShotN, 16); ++i) { if (K.OdwShotT[i] >= S0 - 1.f && K.OdwShotT[i] < S0) { ++K.OdwPre; } }\n"
     "		K.OdwPreHold = FMath::Min(K.OdwHoldT, 1.f);\n"
     "		K.OdwN[0] = K.OdwN[1] = 0; K.OdwHold[0] = K.OdwHold[1] = 0.f;\n"
     "		K.OdwPh = (Tn < K.HeatUntil) ? 1 : 0;\n"
     "	}\n"
     "	K.OdwHoldT = bCan ? K.OdwHoldT + Dt : 0.f;\n"
     "	for (int32 i = 0; i < NShot; ++i) { K.OdwShotT[K.OdwShotN % 16] = Tn; ++K.OdwShotN; }\n"
     "	if (K.OdwPh == 0) { return; }\n"
     "	if (K.OdwPh == 1 && Tn >= K.OdUntil)\n"
     "	{\n"
     "		K.OdwPh = 2;\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RI] t=%.2f オーバードライブの弾 %s: 押す前の 1 秒 %d 発（撃ち続けていた %.2f 秒）→ 効き目の %.2f 秒に %d 発 = %.2f /秒（撃っていた %.2f 秒）｜ 前の技: 防御崩しの残り %.2f 秒・旗 16 %d\"),\n"
     "		       T, *P->GetName(), K.OdwPre, K.OdwPreHold, Ri::OdSec, K.OdwN[0], (K.OdwHold[0] > 0.01f) ? float(K.OdwN[0]) / K.OdwHold[0] : 0.f, K.OdwHold[0], FMath::Max(K.BreakBuffUntil - Tn, 0.f), (P->StatusBits & 16) ? 1 : 0);\n"
     "	}\n"
     "	if (K.OdwPh == 2 && Tn >= K.HeatUntil)\n"
     "	{\n"
     "		K.OdwPh = 0;\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RI] t=%.2f 過熱の弾 %s: %.2f 秒に %d 発（左クリックを押していた %.2f 秒）・次に使えるまで あと %.2f 秒（押してから %.0f 秒）\"),\n"
     "		       T, *P->GetName(), Ri::HeatSec, K.OdwN[1], K.OdwHold[1], K.OdReadyAt - Tn, Ri::OdCdSec);\n"
     "		return;\n"
     "	}\n"
     "	const int32 I = K.OdwPh - 1;\n"
     "	K.OdwN[I] += NShot;\n"
     "	if (bCan) { K.OdwHold[I] += Dt; }\n"
     "}\n\n"
     "// ---- 1. オーバードライブ（アサルトの E）: 4 秒・"),
    ("	for (int32 Guard = 0; bFire && P->FireCredit >= Iv && Guard < 4; ++Guard)\n	{\n		P->FireCredit -= Iv;\n		FireFrom(P);\n		if (bOd) { RiOdShots += 1.0; }\n	}\n}\n",
     "	int32 NShotW = 0;\n"
     "	for (int32 Guard = 0; bFire && P->FireCredit >= Iv && Guard < 4; ++Guard)\n	{\n		P->FireCredit -= Iv;\n		FireFrom(P);\n		++NShotW;\n		if (bOd) { RiOdShots += 1.0; }\n	}\n"
     "	OdWitness(P, Tn, Dt, bCan, NShotW, MatchT());   // 🔴 RI1 段 2b の計器\n}\n"),
])
# ---- 4・5. 台本 ----
sub("XGearCCTestRi.cpp", [
    ("	if (Mode < 70 || Mode > 75) { return false; }\n",
     "	if (Mode < 70 || Mode > 76) { return false; }\n"),
    ("// ---- 形 A の 3 行（§14.14）の手元の行",
     "static float GXGearCCRiFieldT0 = 8.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRiFieldT0(TEXT(\"xgear.CCRiFieldT0\"), GXGearCCRiFieldT0,\n"
     "	TEXT(\"CC RI1 段 2b の台本 76（場の外と中の速さ）: 1 回目を始める試合の秒（形 A = クライアントが入った後 = 28）。1 回 13 秒 × 6 回（場なし W・W+Space・無操作 → 場あり 同じ 3 つ）。キー = xgear.CCProtoKeysAt の m秒\"), ECVF_Cheat);\n"
     "// ---- 形 A の 3 行（§14.14）の手元の行"),
    ("		FVector Start75 = FVector::ZeroVector; float Next75 = 0.f, AFull75 = -1.f; int32 N75 = 0; bool bPlace75 = false;\n",
     "		FVector Start75 = FVector::ZeroVector; float Next75 = 0.f, AFull75 = -1.f; int32 N75 = 0; bool bPlace75 = false; float Lane75 = 0.f; int32 Drift75 = 0;\n"
     "		// 76（場の外と中の速さ）\n"
     "		int32 Cyc76 = -1; bool bCast76 = false;\n"),
    ("}\n\nbool UXGearCCRules::TickTestRi()\n{\n",
     "	// 🔴 RI1 段 2b: 走る線を横へ Off m ずらした帯も平らで物が無いか（RiTFindSite の線と同じ見方）\n"
     "	bool RiTLaneOk(UWorld* W, const FVector& C, float YawDeg, float OffM, float BackM, float FwdM)\n"
     "	{\n"
     "		const UXGearCCBoard* B = UXGearCCBoard::Get(W);\n"
     "		if (!W || !B) { return false; }\n"
     "		FCollisionObjectQueryParams Obj;\n"
     "		Obj.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "		FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCRiTestLane), false);\n"
     "		const FVector D = FRotator(0.f, YawDeg, 0.f).Vector();\n"
     "		const FVector Rt(-D.Y, D.X, 0.f);\n"
     "		for (float s = -BackM; s <= FwdM + 0.1f; s += 4.f)\n"
     "		{\n"
     "			const FVector P = C + D * (s * 100.f) + Rt * (OffM * 100.f);\n"
     "			if (RiTBadSpot(B, UXGearCCBoard::WorldToMap(P))) { return false; }\n"
     "			FHitResult H;\n"
     "			if (!W->LineTraceSingleByObjectType(H, FVector(P.X, P.Y, C.Z + 600.f), FVector(P.X, P.Y, C.Z - 400.f), Obj, Q)) { return false; }\n"
     "			if (H.GetComponent() && H.GetComponent()->Mobility == EComponentMobility::Movable) { return false; }\n"
     "			if (FMath::Abs(float(H.ImpactPoint.Z) - float(C.Z)) > 40.f) { return false; }\n"
     "			if (W->OverlapAnyTestByObjectType(FVector(P.X, P.Y, C.Z + 140.f), FQuat(FRotator(0.f, YawDeg, 0.f)), Obj, FCollisionShape::MakeBox(FVector(220.f, 260.f, 80.f)), Q)) { return false; }\n"
     "		}\n"
     "		return true;\n"
     "	}\n"
     "}\n\nbool UXGearCCRules::TickTestRi()\n{\n"),
    # 75: 人の線を横 5 m へ（相手のディフェンダーは場の真ん中のまま = 人とぶつからない・押されて場が動かない）
    ("			GRi.Start75 = GRi.C - FRotator(0.f, GRi.Yaw, 0.f).Vector() * (FMath::Min(GRi.LineBack, 22.f) * 100.f);\n",
     "			GRi.Lane75 = 0.f;\n"
     "			if (H->RoleIdx != 2) { for (const float Of : { 5.f, -5.f }) { if (RiTLaneOk(W, GRi.C, GRi.Yaw, Of, FMath::Min(GRi.LineBack, 24.f), FMath::Min(GRi.LineFwd, 30.f))) { GRi.Lane75 = Of; break; } } }   // 🔴 RI1 段 2b: 人の線 = 横 5 m（真ん中の線だと、牛歩でも相手のディフェンダーを押して場ごと動かした = 段 2 の窓 room_s2b）\n"
     "			{ const FVector F7 = FRotator(0.f, GRi.Yaw, 0.f).Vector(); GRi.Start75 = GRi.C - F7 * (FMath::Min(GRi.LineBack, 22.f) * 100.f) + FVector(-F7.Y, F7.X, 0.f) * (GRi.Lane75 * 100.f); }\n"),
    ("向き %.0f°（走る線 後ろ %.0f m）｜ %s %s\"),\n			       T, RRi, *Nm(H), *MapS(GRi.C), GRi.Yaw, GRi.LineBack,",
     "向き %.0f°（走る線 後ろ %.0f m・横 %+.0f m）｜ %s %s\"),\n			       T, RRi, *Nm(H), *MapS(GRi.C), GRi.Yaw, GRi.LineBack, GRi.Lane75,"),
    ("			if (T >= GRi.Next75)\n			{\n				D->Sk.Ult = 100.f;\n",
     "			if (T >= GRi.Next75 && !D->Move->bSkillF && FVector::Dist2D(D->GetActorLocation(), GRi.C) > 150.f)   // 🔴 RI1 段 2b: 押されて流れていたら、F の前に真ん中へ置き直す（場の位置 = 毎回同じ）\n"
     "			{\n"
     "				++GRi.Drift75;\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-RITEST] t=%.2f 台本 75: 相手のディフェンダーが %.1f m 流れていた = 真ん中へ置き直した（%d 回目）\"), T, float(FVector::Dist2D(D->GetActorLocation(), GRi.C)) / 100.f, GRi.Drift75);\n"
     "				Put(D, GRi.C, GRi.Yaw + 180.f);\n"
     "			}\n"
     "			if (T >= GRi.Next75)\n			{\n				D->Sk.Ult = 100.f;\n"),
    ("D->Move->bSkillF = false; GRi.Next75 = T + 12.f; ++GRi.N75;\n",
     "D->Move->bSkillF = false; GRi.Next75 = T + 9.f; ++GRi.N75;   // 🔴 RI1 段 2b: 12 → 9 秒（場 8 秒 + 片付け 0.5 秒 = 場の無い間を短く）\n"),
    # 76
    ("	// ════ 台本 75 確認部屋（Ric が窓で触る・測らない・終わらない）════\n",
     "	// ════ 台本 76 場の外と中の速さ（RI1 段 2b・人の実キー・測るのは [CC-SPD] の行 = tools/net/xgear_ri_field_speed.py）════\n"
     "	//   1 回 13 秒 × 6 回 = 場なし（W・W + Space・無操作）→ 場あり（同じ 3 つ）。回の始め Tc = xgear.CCRiFieldT0 + 13 × 回\n"
     "	//   Tc + 0.0 人 H を線の始めへ（W・Space = 中心の 34.5 m 手前・無操作 = 型 1 は 16 m・型 0 は 24 m 手前）/ + 0.4 敵のディフェンダー E が中心で F（場あり）→ 置かれたら E を出撃点へ / + 2.2 キー（xgear.CCProtoKeysAt の m秒）/ + 9.2 ブレーキ\n"
     "	if (Mode == 76)\n"
     "	{\n"
     "		AXGearCCPawn* H = GRi.H.Get();\n"
     "		if (GRi.Step == 0)\n"
     "		{\n"
     "			if (!H) { for (const FHome& Hm : Homes) { if (AXGearCCPawn* P = Hm.P.Get()) { if (P->IsPlayerControlled() && P->Move && !P->bIsDecoy && !P->bDead) { H = P; break; } } } }\n"
     "			HoldOthers();\n"
     "			if (!H) { if (T > GXGearCCRiFieldT0) { Fail(TEXT(\"人の機体が居ない\")); } return true; }\n"
     "			GRi.H = H;\n"
     "			if (T < GXGearCCRiFieldT0 - 2.f) { return true; }\n"
     "			int64 Tr0 = 0; bool bSite = false;\n"
     "			const float Lines[2][2] = { { 45.f, 55.f }, { 35.f, 45.f } };\n"
     "			for (int32 Li = 0; Li < 2 && !bSite; ++Li) { bSite = RiTFindSite(W, 13.f, Lines[Li][0], Lines[Li][1], GRi.C, GRi.Yaw, Tr0); if (bSite) { GRi.LineBack = Lines[Li][0]; GRi.LineFwd = Lines[Li][1]; } }\n"
     "			if (!bSite) { Fail(TEXT(\"走る線（後ろ 35 m・前 45 m）が見つからない\")); return true; }\n"
     "			AXGearCCPawn* E = Pick(1, 1 - H->Team, {});\n"
     "			if (!E) { Fail(TEXT(\"相手のディフェンダーが居ない\")); return true; }\n"
     "			GRi.E = E; GRi.Step = 1;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-RITEST] t=%.2f 台本 76（口 %d・型 %d）: 人 %s・敵のディフェンダー %s・中心 %s（世界 %.0f, %.0f）・向き %.0f°（走る線 後ろ %.0f m・前 %.0f m）・1 回目 = 試合 %.1f 秒\"),\n"
     "			       T, RRi, int32(H->Move->MoveKind), *Nm(H), *Nm(E), *MapS(GRi.C), GRi.C.X, GRi.C.Y, GRi.Yaw, GRi.LineBack, GRi.LineFwd, GXGearCCRiFieldT0);\n"
     "			return true;\n"
     "		}\n"
     "		AXGearCCPawn* E = GRi.E.Get();\n"
     "		if (!H || !H->Move || !E || !E->Move) { Fail(TEXT(\"台本の機体が居なくなった\")); return true; }\n"
     "		HoldOthers();\n"
     "		if (H->HP < 400.f && !H->bDead) { Heal(H, H->MaxHP - H->HP, nullptr); }\n"
     "		if (GRi.Step >= 9) { return true; }\n"
     "		const float Tr = T - GXGearCCRiFieldT0;\n"
     "		const int32 C6 = (Tr >= 0.f) ? FMath::FloorToInt(Tr / 13.f) : -1;\n"
     "		if (C6 >= 6)\n"
     "		{\n"
     "			GRi.Step = 9;\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-RITEST] t=%.2f 台本 76 の終わり（6 回）\"), T);\n"
     "			LogRi(TEXT(\"台本 76 の終わり\"));\n"
     "			return true;\n"
     "		}\n"
     "		if (C6 < 0) { return true; }\n"
     "		const float Tl6 = Tr - 13.f * float(C6);\n"
     "		const int32 Kd6 = C6 % 3;   // 0 W / 1 W + Space / 2 無操作\n"
     "		if (C6 != GRi.Cyc76)\n"
     "		{\n"
     "			GRi.Cyc76 = C6; GRi.bCast76 = false;\n"
     "			const FVector F6 = FRotator(0.f, GRi.Yaw, 0.f).Vector();\n"
     "			const float Bk = (Kd6 == 2) ? ((H->Move->MoveKind == 1) ? 16.f : 24.f) : FMath::Min(GRi.LineBack - 0.5f, 44.f);\n"
     "			Put(H, GRi.C - F6 * (Bk * 100.f), GRi.Yaw);\n"
     "			if (C6 >= 3) { Put(E, GRi.C, GRi.Yaw + 180.f); }\n"
     "			static const TCHAR* const Kn[3] = { TEXT(\"W\"), TEXT(\"W + Space\"), TEXT(\"無操作\") };\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-RITEST] t=%.2f 台本 76 回 %d: 種類 %d（%s）・場 %d・始め %.1f m 手前・サーバーの時刻 %.3f\"), T, C6, Kd6, Kn[Kd6], C6 >= 3 ? 1 : 0, Bk, Tn);\n"
     "		}\n"
     "		if (C6 >= 3 && !GRi.bCast76)\n"
     "		{\n"
     "			E->Sk.Ult = 100.f;\n"
     "			E->Move->bSkillF = (Tl6 >= 0.4f && Tl6 < 0.55f);\n"
     "			for (int32 i = 0; i < GS->Fields.Num(); ++i)\n"
     "			{\n"
     "				if (!FieldOwners.IsValidIndex(i) || FieldOwners[i].Get() != E || GS->Fields[i].Kind != 8 || GS->Fields[i].StartTime < Tn - 1.f) { continue; }\n"
     "				GRi.bCast76 = true;\n"
     "				for (const FHome& Hm : Homes) { if (Hm.P.Get() == E) { E->PlaceAt(Hm.XY, Hm.Yaw); E->SetDrive(0.f, 0.f, true); Quiet(E); break; } }   // 線の上から退ける（出撃点へ）\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-RITEST] t=%.2f 台本 76 回 %d: 場が置かれた 中心 %.0f, %.0f・半径 %.1f m・始め %.3f・終わり %.3f\"), T, C6, GS->Fields[i].Pos.X, GS->Fields[i].Pos.Y, GS->Fields[i].R, GS->Fields[i].StartTime, GS->Fields[i].EndTime);\n"
     "				break;\n"
     "			}\n"
     "			if (!GRi.bCast76 && Tl6 > 1.5f) { Fail(TEXT(\"場が置かれない\")); }\n"
     "		}\n"
     "		return true;\n"
     "	}\n\n"
     "	// ════ 台本 75 確認部屋（Ric が窓で触る・測らない・終わらない）════\n"),
])
print("当てた")
