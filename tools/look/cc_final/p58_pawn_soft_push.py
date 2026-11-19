# -*- coding: utf-8 -*-
"""段 4（波 2 の頭）: 機体どうしの当たり = 掃きで止めない・重なりの深さに比例して離す（docs/86 N-9「予測の掃きは他機を無視・押し合いはサーバー」の実装）。
   名指し（形 A・遅れ 100 ms・出撃点で味方の機体に当たり続ける）= 40 秒で戻し 173 回・最大 56.1 cm。
     サーバー = 機体どうしが掃きで止まり、重なった側が自分の刻みで外へ出る（両方が動く）/ クライアント = 他機は届いた姿を置くだけ（動かない）= 自機だけが外へ出る。
   直し: 船体の箱は Pawn のチャンネルを無視（掃きで止めない）。運動の刻みの中で、他機の位置（サーバー = 本当の位置 / クライアント = 届いた姿）との
         重なりの深さ × PushPerSec（上限 PushCapMps）の速さを、離れる向きに足す = 両側が同じ式。
   戻す = xgear.CCPawnPush 0（前の「掃きで止まる」）。倒れている機体は押さない・押されない。"""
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


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("	constexpr float ViewHdrK = 16.f;",
     "	constexpr float PushPerSec = 8.f;      // 機体どうしの押し合い: 重なりの深さ（m）× これ = 離す速さ m/s\n"
     "	constexpr float PushCapMps = 8.f;      // その上限\n"
     "	constexpr float ViewHdrK = 16.f;"),
])
fix(os.path.join(X, "XGearCCMovement.h"), [
    ("	int32 ZoneHits = 0;            // 区画の縁で押し戻された刻み（累計・証人）\n",
     "	int32 ZoneHits = 0;            // 区画の縁で押し戻された刻み（累計・証人）\n"
     "	// 🔴 段 4（docs/86 N-9）: 他機との押し合い。機体が毎フレーム入れる（サーバー = 本当の位置 / クライアント = 届いた姿）。掃きは他機で止まらない\n"
     "	bool bPushOn = false;\n"
     "	int32 NOthers = 0;\n"
     "	FVector2D OtherCm[8];\n"
     "	float OtherRCm[8] = { 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f, 0.f };\n"
     "	float PushRCm = 150.f;         // 自分の半径（船体の箱の半分の長さと幅の平均）\n"
     "	int32 PushSteps = 0;           // 押された刻み（累計・証人）\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	const FVector Cur = UpdatedComponent->GetComponentLocation();\n	FVector Delta = Velocity * Dt;\n",
     "	const FVector Cur = UpdatedComponent->GetComponentLocation();\n	FVector Delta = Velocity * Dt;\n"
     "	if (bPushOn && !bFrozen && NOthers > 0)\n"
     "	{\n"
     "		// 🔴 段 4: 他機との重なりを離す（両側で同じ式。壁は下の掃きが止める）\n"
     "		FVector2D Push(0.f, 0.f);\n"
     "		for (int32 i = 0; i < NOthers; ++i)\n"
     "		{\n"
     "			const FVector2D D(Cur.X - OtherCm[i].X, Cur.Y - OtherCm[i].Y);\n"
     "			const float Dist = float(D.Size()), Sum = PushRCm + OtherRCm[i];\n"
     "			if (Dist >= Sum) { continue; }\n"
     "			const float Yr = FMath::DegreesToRadians(float(UpdatedComponent->GetComponentRotation().Yaw));\n"
     "			const FVector2D N = (Dist > 1.f) ? (D / Dist) : FVector2D(-FMath::Sin(Yr), FMath::Cos(Yr));   // 真上に重なったら自分の右へ\n"
     "			Push += N * FMath::Min(XGearCC::PushCapMps * 100.f, (Sum - Dist) * XGearCC::PushPerSec);\n"
     "		}\n"
     "		if (!Push.IsNearlyZero())\n"
     "		{\n"
     "			const float Sz = float(Push.Size());\n"
     "			if (Sz > XGearCC::PushCapMps * 100.f) { Push *= XGearCC::PushCapMps * 100.f / Sz; }\n"
     "			Delta.X += Push.X * Dt;\n"
     "			Delta.Y += Push.Y * Dt;\n"
     "			++PushSteps;\n"
     "		}\n"
     "	}\n"),
])
fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	float SkillProbeT = 0.f;", "	int8 PushApplied = -1;            // 船体の箱の Pawn のチャンネルの応答を切り替えた印（−1 = まだ）\n	float SkillProbeT = 0.f;"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網 ════\n",
     "// 🔴 段 4（docs/86 N-9）: 機体どうしの当たり。1 = 掃きで止めず、重なりを離す（既定）/ 0 = 前（掃きで止まる）\n"
     "static int32 GXGearCCPawnPush = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCPawnPush(TEXT(\"xgear.CCPawnPush\"), GXGearCCPawnPush,\n"
     "	TEXT(\"CC 機体どうしの当たり（完成フェーズ 段 4）: 1 = 掃きで止めず、重なりの深さに比例して離す（サーバーとクライアントが同じ式）/ 0 = 前（掃きで止まる）。サーバーとクライアントで同じ値にする\"));\n"
     "\n"
     "// ════ 🔴 完成フェーズ 段 2（docs/86 §3）: 網 ════\n"),
    ("	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる\n	if (Move)\n	{\n",
     "	// 🔴 段 4: 他機の位置を運動へ入れる（押し合い）。倒れている機体・別の階（高さ 3 m 超）は入れない\n"
     "	if (Move && Hull)\n"
     "	{\n"
     "		const bool bPush = GXGearCCPawnPush != 0;\n"
     "		if (PushApplied != (bPush ? 1 : 0))\n"
     "		{\n"
     "			PushApplied = bPush ? 1 : 0;\n"
     "			Hull->SetCollisionResponseToChannel(ECC_Pawn, bPush ? ECR_Ignore : ECR_Block);\n"
     "		}\n"
     "		Move->bPushOn = bPush && !bDead;\n"
     "		Move->NOthers = 0;\n"
     "		const FVector Em = Hull->GetScaledBoxExtent();\n"
     "		Move->PushRCm = 0.5f * float(Em.X + Em.Y);\n"
     "		if (Move->bPushOn)\n"
     "		{\n"
     "			const FVector Here = Hull->GetComponentLocation();\n"
     "			for (TActorIterator<AXGearCCPawn> It(GetWorld()); It && Move->NOthers < 8; ++It)\n"
     "			{\n"
     "				if (*It == this || It->bDead || !It->Hull) { continue; }\n"
     "				const FVector Op = It->Hull->GetComponentLocation();\n"
     "				if (FMath::Abs(Op.Z - Here.Z) > 300.f) { continue; }\n"
     "				const FVector Eo = It->Hull->GetScaledBoxExtent();\n"
     "				Move->OtherCm[Move->NOthers] = FVector2D(Op.X, Op.Y);\n"
     "				Move->OtherRCm[Move->NOthers] = 0.5f * float(Eo.X + Eo.Y);\n"
     "				++Move->NOthers;\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	// 🔴 段 3: 相手の拠点の区画を運動へ入れる（盤面の表 + 自分のチーム = 両側で同じ）。試合のとき（HP の上限が配られている）だけ効かせる\n	if (Move)\n	{\n"),
    ("｜ 押し Q%d E%d F%d ｜ 上り %d B/s・下り %d B/s\"),", "｜ 押し Q%d E%d F%d ｜ 上り %d B/s・下り %d B/s ｜ 他機に押された刻み %d\"),"),
    ("(ND && ND->ServerConnection) ? int32(ND->ServerConnection->InBytesPerSecond) : -1);\n", "(ND && ND->ServerConnection) ? int32(ND->ServerConnection->InBytesPerSecond) : -1, Move->PushSteps);\n"),
])
print("ok p58")
