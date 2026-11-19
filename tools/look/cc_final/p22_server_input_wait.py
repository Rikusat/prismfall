# -*- coding: utf-8 -*-
"""段 2: T2 の 1 本目が名指しした所（遅れ 100 ms + 欠け 2% = 戻し 10 秒に 5.7 回・サーバーのくり返し 46 刻み）。
   前の作り: 入力が無い刻み = 前の入力で踏む（番号は進めない）→ 遅れて届いた入力も後で使う = サーバーが 1 歩余計に進む = 必ず食い違う。
   直し（サーバーの入力の使い方）:
     ① 列が空 = その刻みは **踏まずに待つ**（最大 6 刻み = 50 ms）。待った数を貸しに数える（上限 12）
     ② 列が 8 を越えていて貸しが在る = その刻みは 2 つ使って追い付く（貸しを 1 つ返す）= 待った分だけ = 速さの水増しにならない
     ③ 6 刻み待っても来ない = 当て推量（前の入力）で踏み、**番号も 1 つ進める**（その番号が遅れて届いたら捨てる）。30 刻みまで。その後は入力なしで踏む（番号は進めない）
   クライアント: 「くり返しが在れば必ず戻す」を外す（番号のときの状態を比べるだけ）。"""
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


fix("XGearCCMovement.h", [
    ("	int64 NetUsed = 0, NetStarve = 0, NetDropOver = 0, NetRebuffers = 0, NetDup = 0;\n",
     "	int64 NetUsed = 0, NetStarve = 0, NetDropOver = 0, NetRebuffers = 0, NetDup = 0;\n"
     "	int64 NetSkip = 0, NetCatchUp = 0, NetLate = 0;   // 待った刻み・追い付いた刻み・遅れて届いて捨てた入力\n"
     "	int32 SkipRun = 0, SkipDebt = 0;                  // 続けて待った刻み・待った貸し（追い付ける数）\n"
     "	bool bGuess = false;                              // この刻みは当て推量（前の入力）で踏む\n"),
    ("	void ConsumeServerInput();     // 🔴 段 2: サーバーが 1 刻みに入力を 1 つだけ使う\n",
     "	void ConsumeServerInput();     // 🔴 段 2: サーバーが 1 刻みに入力を 1 つだけ使う\n"
     "	int32 ServerPlan();            // 0 = この刻みは踏まない（待つ）/ 1 = 踏む / 2 = 踏んで、もう 1 つ追い付く\n"),
])

OLD_CONSUME_HEAD = "void UXGearCCMovement::ConsumeServerInput()\n{\n"
fix("XGearCCMovement.cpp", [
    ("	constexpr int32 CCNetRepeatMax = 30;   // 来ない間、最後の入力をくり返す上限（0.25 秒）。その後は入力なし\n",
     "	constexpr int32 CCNetRepeatMax = 30;   // 来ない間、最後の入力をくり返す上限（0.25 秒）。その後は入力なし\n"
     "	constexpr int32 CCNetSkipMax = 6;      // 列が空のとき、踏まずに待つ上限（50 ms）。越えたら当て推量で踏む\n"
     "	constexpr int32 CCNetHighWater = 8;    // 列がこれを越えていて貸しが在れば、1 刻みに 2 つ使って追い付く\n"),
    ("	if (bRebuffer && InQueue.Num() >= CCNetBufTarget) { bRebuffer = false; }\n"
     "	if (!bRebuffer && InQueue.Num() > 0)\n"
     "	{\n"
     "		const FCCInput In = InQueue[0];\n"
     "		InQueue.RemoveAt(0);\n"
     "		ApplyInput(In);\n"
     "		LastIn = In;\n"
     "		AckSeq = In.Seq;\n"
     "		RepSince = 0;\n"
     "		++NetUsed;\n"
     "		return;\n"
     "	}\n"
     "	// 入力が無い刻み: 最後の入力をくり返す（上限まで）→ 入力なし\n"
     "	if (!bRebuffer && AckSeq > 0) { bRebuffer = true; ++NetRebuffers; }\n"
     "	ApplyInput((RepSince < CCNetRepeatMax) ? LastIn : FCCInput());\n"
     "	if (RepSince < 255) { ++RepSince; }\n"
     "	if (AckSeq > 0) { ++NetStarve; }\n"
     "}\n",
     "	// ServerPlan が「踏む」と決めた刻みだけ来る\n"
     "	if (!bGuess && InQueue.Num() > 0)\n"
     "	{\n"
     "		const FCCInput In = InQueue[0];\n"
     "		InQueue.RemoveAt(0);\n"
     "		ApplyInput(In);\n"
     "		LastIn = In;\n"
     "		AckSeq = In.Seq;\n"
     "		RepSince = 0;\n"
     "		++NetUsed;\n"
     "		return;\n"
     "	}\n"
     "	// 当て推量: 前の入力で踏み、番号も 1 つ進める（その番号が遅れて届いたら捨てる）。上限を越えたら入力なしで踏む（番号は進めない = 持ち主が戻ったら続きから）\n"
     "	if (RepSince < CCNetRepeatMax) { ApplyInput(LastIn); ++AckSeq; }\n"
     "	else { ApplyInput(FCCInput()); }\n"
     "	if (RepSince < 255) { ++RepSince; }\n"
     "	++NetStarve;\n"
     "}\n"
     "\n"
     "int32 UXGearCCMovement::ServerPlan()\n"
     "{\n"
     "	while (InQueue.Num() > 0 && InQueue[0].Seq <= AckSeq) { InQueue.RemoveAt(0); ++NetLate; }   // 当て推量で済ませた番号が遅れて届いた\n"
     "	bGuess = false;\n"
     "	if (bRebuffer)\n"
     "	{\n"
     "		if (InQueue.Num() < CCNetBufTarget) { return 0; }   // 始まり: 溜めの数に届くまで踏まない（機体は止まっている）\n"
     "		bRebuffer = false;\n"
     "	}\n"
     "	if (InQueue.Num() > 0)\n"
     "	{\n"
     "		SkipRun = 0;\n"
     "		if (SkipDebt > 0 && InQueue.Num() > CCNetHighWater) { --SkipDebt; ++NetCatchUp; return 2; }   // 待った分だけ追い付く（水増しにならない）\n"
     "		return 1;\n"
     "	}\n"
     "	if (SkipRun < CCNetSkipMax)\n"
     "	{\n"
     "		++SkipRun;\n"
     "		if (SkipDebt < CCNetQueueMax) { ++SkipDebt; }\n"
     "		++NetSkip;\n"
     "		return 0;   // 列が空 = 踏まずに待つ（食い違いを作らない）\n"
     "	}\n"
     "	bGuess = true;\n"
     "	return 1;\n"
     "}\n"),
    ("	InSeq = 0; AckSeq = 0; LastQueuedSeq = 0; RepSince = 0;\n", "	InSeq = 0; AckSeq = 0; LastQueuedSeq = 0; RepSince = 0; SkipRun = 0; SkipDebt = 0; bGuess = false;\n"),
    ("	if (S.Rep == 0 && PosErr <= 5.f && YawErr <= 0.5f)\n", "	if (PosErr <= 5.f && YawErr <= 0.5f)   // 🔴 番号のときの状態を比べるだけ（サーバーが当て推量で踏んだ刻みも、入力が同じなら合う）\n"),
    ("			PrevSimPos = UpdatedComponent->GetComponentLocation();\n			PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;\n			bSimPrevValid = true;\n			FCCInput NetIn;\n",
     "			if (NetMode == ECCNetMode::ServerRemote)\n"
     "			{\n"
     "				const int32 Plan = ServerPlan();   // 🔴 段 2: 入力の列の使い方（待つ / 踏む / 追い付く）\n"
     "				if (Plan == 0) { continue; }\n"
     "				if (Plan == 2) { --Sub; }           // この刻みは踏み、もう 1 回ぶん回す\n"
     "			}\n"
     "			PrevSimPos = UpdatedComponent->GetComponentLocation();\n			PrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;\n			bSimPrevValid = true;\n			FCCInput NetIn;\n"),
])
fix("XGearCCPawn.cpp", [
    ("｜ 列 %d・最後に使った番号 %u\"),", "｜ 列 %d・最後に使った番号 %u ｜ 待った刻み %lld・追い付いた刻み %lld・遅れて届いて捨てた %lld\"),"),
    ("Move->NetDropOver, Move->NetDup, Move->InQueue.Num(), Move->AckSeq);", "Move->NetDropOver, Move->NetDup, Move->InQueue.Num(), Move->AckSeq, Move->NetSkip, Move->NetCatchUp, Move->NetLate);"),
])
print("ok p22")
