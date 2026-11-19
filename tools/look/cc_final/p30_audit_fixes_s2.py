# -*- coding: utf-8 -*-
"""監査役の段 2 の報告（tools/look/cc_final/net_audit_stage2.md）の直し:
   B-1 サーバーの入力の使い方の歯止め（遅い側）: 待てる合計 = 貸し 12 刻み（0.1 秒）まで・貸しは追い付きでだけ減る・越えたら待たずに当て推量で踏む /
       遅い時計の許し = 1 秒に 1 つ（上限 2）を別に数える / 追い付きは 1 刻みの枠に 1 つまで / 始まりの溜めは 1 秒で打ち切り /
       番号の抜けの埋めも 30 刻みまで（越えた抜けは時間を取らずに飛ばす）/ 退けた数を [CC-NET-REJECT] に
   B-2 照合と跳びで、正解が「降下中」・控えが「降下していない」なら、連れの欄（落とし口の中心・見張り）を正解の位置から作り直す
   B-3 台帳の ServerMove の確かめの文を実装に合わせる
   D-1 姿を配る回数 = 実測 20 /s だった（上限 30 がサーバーの回り 60 の切れ目で 3 回に 1 回）→ 上限 40 = 2 回に 1 回 = 30 /s
   D-4・N-10 姿を 2 つに分ける: NetPose（全員 = 位置・向き・速度・見えの旗・置き直しの番号）/ NetOwn（持ち主だけ = 番号・舵の利き・頭打ち・ブースト・落下の欄）。使っていない T は外す"""
import io
import json
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rw(name, fn):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = fn(raw.decode("utf-8").replace("\r\n", "\n"))
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def rep(s, pairs):
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
        s = s.replace(old, new)
    return s


# ══════════ 構造体 ══════════
def net_h(s):
    s = rep(s, [("	UPROPERTY() float T = 0.f;        // サーバーの世界の時刻 秒（補間の物差し）\n", "")])
    s = rep(s, [("USTRUCT()\nstruct FXGearCCNetState\n",
                 "// 全員に配る姿（他機の補間に要る物だけ）\n"
                 "USTRUCT()\n"
                 "struct FXGearCCNetPose\n"
                 "{\n"
                 "	GENERATED_BODY()\n"
                 "	UPROPERTY() FVector Pos = FVector::ZeroVector;\n"
                 "	UPROPERTY() float Yaw = 0.f;\n"
                 "	UPROPERTY() FVector Vel = FVector::ZeroVector;\n"
                 "	UPROPERTY() uint8 Flags = 0;      // 見えに要る旗だけ: 1 点火中 / 4 降下中\n"
                 "	UPROPERTY() uint8 Serial = 0;     // 置き直しの番号\n"
                 "};\n"
                 "\n"
                 "// 持ち主だけに配る欄（照合に要る物。🔴 敵には配らない = ブーストの残量・入力の番号 = N-10）\n"
                 "USTRUCT()\n"
                 "struct FXGearCCNetOwn\n"
                 "{\n"
                 "	GENERATED_BODY()\n"
                 "	UPROPERTY() uint32 Seq = 0;\n"
                 "	UPROPERTY() uint8 Rep = 0;\n"
                 "	UPROPERTY() float YawRate = 0.f;\n"
                 "	UPROPERTY() float EnvMps = 0.f;\n"
                 "	UPROPERTY() float BoostMeter = 1.f;\n"
                 "	UPROPERTY() float BoostIdleT = 0.f;\n"
                 "	UPROPERTY() float FallVz = 0.f;\n"
                 "	UPROPERTY() float DropT = 0.f;\n"
                 "	UPROPERTY() uint8 Flags = 0;      // 1 点火中 / 2 ブーストの鍵 / 4 降下中 / 8 支えられている / 16 縁から滑っている / 32 挟まりの滑らせ\n"
                 "};\n"
                 "\n"
                 "// 上の 2 つを合わせた形（運動の口 Reconcile・SnapToNet が受ける。これ自体は配らない）\n"
                 "USTRUCT()\nstruct FXGearCCNetState\n")])
    return s


rw("XGearCCNet.h", net_h)


# ══════════ 運動 ══════════
def mv_h(s):
    return rep(s, [
        ("	int32 DebtRegen = 0;                              // 貸しが 1 つ戻るまでの刻み（120 = 1 秒）\n",
         "	int32 ClockRegen = 0, ClockAllow = 0;             // 遅い時計の許し: 1 秒に 1 つ（上限 2）= 待った貸しとは別\n"
         "	int32 RebufferWait = 0;                           // 始まりの溜めを待った刻み（120 = 1 秒で打ち切り）\n"
         "	bool bExtraStep = false;                          // この刻みの枠で追い付きを 1 つ使った（続けて使わない）\n"
         "	int64 NetGapJump = 0;                             // 30 刻みを越える抜けを飛ばした回数\n"),
        ("	void SnapToNet(const FXGearCCNetState& S);   // 正解へ跳ぶ（控えを捨てる）\n",
         "	void SnapToNet(const FXGearCCNetState& S);   // 正解へ跳ぶ（控えを捨てる）\n"
         "	void AdoptNetFall(bool bMineDropping, const FXGearCCNetState& S);   // 正解だけが降下中 = 連れの欄を正解の位置から作り直す（監査 B-2）\n"),
    ])


rw("XGearCCMovement.h", mv_h)

NEW_SERVER = r'''void UXGearCCMovement::ConsumeServerInput()
{
	// ServerPlan が「踏む」と決めた刻みだけ来る
	if (!bGuess && InQueue.Num() > 0 && AckSeq > 0 && InQueue[0].Seq > AckSeq + 1)
	{
		// 🔴 番号の抜け（包みが続けて欠けた）= その番号は前の入力で踏む（刻みの数を持ち主と合わせる）。30 刻みを越える抜けは時間を取らずに飛ばす（監査 B-1 c）
		if (RepSince < CCNetRepeatMax)
		{
			ApplyInput(LastIn);
			++AckSeq;
			++RepSince;
			++NetGapFill;
			return;
		}
		AckSeq = InQueue[0].Seq - 1;
		++NetGapJump;
	}
	if (!bGuess && InQueue.Num() > 0)
	{
		const FCCInput In = InQueue[0];
		InQueue.RemoveAt(0);
		ApplyInput(In);
		LastIn = In;
		AckSeq = In.Seq;
		RepSince = 0;
		++NetUsed;
		return;
	}
	// 当て推量: 前の入力で踏み、番号も 1 つ進める（その番号が遅れて届いたら捨てる）。上限を越えたら入力なしで踏む（番号は進めない = 持ち主が戻ったら続きから）
	if (RepSince < CCNetRepeatMax) { ApplyInput(LastIn); ++AckSeq; }
	else { ApplyInput(FCCInput()); }
	if (RepSince < 255) { ++RepSince; }
	++NetStarve;
}

int32 UXGearCCMovement::ServerPlan()
{
	// 🔴 機体の時間 = サーバーの時間（± 貸し 12 刻み = 0.1 秒 + 遅い時計の許し 1 秒に 1 つ）。持ち主が入力を止めても、待てる合計は貸しの上限まで（監査 B-1）
	while (InQueue.Num() > 0 && InQueue[0].Seq <= AckSeq) { InQueue.RemoveAt(0); ++NetLate; }   // 当て推量で済ませた番号が遅れて届いた
	bGuess = false;
	const bool bWasExtra = bExtraStep;   // 直前の回が「追い付き」だった = この回は同じ刻みの枠の 2 つ目
	bExtraStep = false;
	if (!bWasExtra && ++ClockRegen >= 120) { ClockRegen = 0; if (ClockAllow < 2) { ++ClockAllow; } }
	if (bRebuffer)
	{
		if (InQueue.Num() < CCNetBufTarget && ++RebufferWait < 120) { return 0; }   // 始まり: 溜めの数に届くまで踏まない（上限 1 秒）
		bRebuffer = false;
	}
	if (InQueue.Num() > 0)
	{
		SkipRun = 0;
		if (!bWasExtra && InQueue.Num() > CCNetHighWater && (SkipDebt > 0 || ClockAllow > 0))
		{
			if (SkipDebt > 0) { --SkipDebt; } else { --ClockAllow; }
			++NetCatchUp;
			bExtraStep = true;
			return 2;   // 1 刻みの枠に 1 つだけ追い付く
		}
		return 1;
	}
	if (SkipRun < CCNetSkipMax && SkipDebt < CCNetQueueMax)
	{
		++SkipRun;
		++SkipDebt;
		++NetSkip;
		return 0;   // 列が空 = 踏まずに待つ（食い違いを作らない）。貸しが上限なら待たない
	}
	bGuess = true;
	return 1;
}

void UXGearCCMovement::AdoptNetFall(bool bMineDropping, const FXGearCCNetState& S)
{
	// 🔴 監査 B-2: 落ち始めの刻みが両側で食い違った（正解 = 降下中・控え = 降下していない）= 旗だけ上書きすると、落とし口の中心と見張りの欄が前の降下の物のまま。
	//    正解の位置から落ち始めと同じ式で作り直し、正解の欄を掛け直す
	if ((S.Flags & 4) == 0 || bMineDropping) { return; }
	bDropping = false;
	BeginFall(S.Pos, S.Yaw);
	FallVz = S.FallVz;
	DropT = S.DropT;
	bFallSupported = (S.Flags & 8) != 0;
	bFallTipping = (S.Flags & 16) != 0;
	bWedgeSlide = (S.Flags & 32) != 0;
	if (bWedgeSlide) { WedgeSlideZ0 = float(S.Pos.Z); }
}

'''


def mv_cpp(s):
    a = s.index("void UXGearCCMovement::ConsumeServerInput()\n{\n")
    b = s.index("void UXGearCCMovement::SnapToNet(const FXGearCCNetState& S)\n")
    s = s[:a] + NEW_SERVER + s[b:]
    s = rep(s, [
        ("	InSeq = 0; AckSeq = 0; LastQueuedSeq = 0; RepSince = 0; SkipRun = 0; SkipDebt = 0; bGuess = false;\n",
         "	InSeq = 0; AckSeq = 0; LastQueuedSeq = 0; RepSince = 0; SkipRun = 0; SkipDebt = 0; bGuess = false;\n"
         "	ClockRegen = 0; ClockAllow = 0; RebufferWait = 0; bExtraStep = false;\n"),
        ("	FCCMoveState B;\n	CaptureState(B);\n	CCApplyNet(B, S);\n	RestoreState(B);\n",
         "	FCCMoveState B;\n	CaptureState(B);\n	const bool bMineDropping = B.bDropping;\n	CCApplyNet(B, S);\n	RestoreState(B);\n	AdoptNetFall(bMineDropping, S);\n"),
        ("	RestoreState(Base.After);\n	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);\n	for (const FCCSaved& R : Rest)\n",
         "	RestoreState(Base.After);\n"
         "	AdoptNetFall(Mine.bDropping, S);\n"
         "	if ((S.Flags & 4) != 0 && !Mine.bDropping) { CaptureState(History[0].After); }   // 作り直した連れの欄を、番号のときの控えにも入れる\n"
         "	const float Dt = (FixedDt > 0.f) ? FixedDt : (1.f / XGearCC::SimHzDefault);\n	for (const FCCSaved& R : Rest)\n"),
    ])
    return s


rw("XGearCCMovement.cpp", mv_cpp)


# ══════════ 機体 ══════════
def pawn_h(s):
    return rep(s, [
        ("	UPROPERTY(ReplicatedUsing = OnRep_NetState) FXGearCCNetState NetState;   // サーバーが毎フレーム書く・30 /s で配る\n",
         "	UPROPERTY(ReplicatedUsing = OnRep_NetPose) FXGearCCNetPose NetPose;   // 全員へ（位置・向き・速度・見えの旗）。サーバーが毎フレーム書く・30 /s で配る\n"
         "	UPROPERTY(ReplicatedUsing = OnRep_NetOwn) FXGearCCNetOwn NetOwn;      // 🔴 持ち主だけへ（番号・ブースト・落下の欄 = 敵に配らない）\n"
         "	FXGearCCNetState NetState;        // 上の 2 つを合わせた形（配らない。サーバー = 書く元 / クライアント = 届いた物を写す）\n"
         "	UFUNCTION() void OnRep_NetPose();\n"
         "	UFUNCTION() void OnRep_NetOwn();\n"),
        ("	UFUNCTION() void OnRep_NetState();\n", ""),
        ("	int64 NetPackets = 0, NetInputsSent = 0, NetSnapsRecv = 0, NetHardSnaps = 0, NetPacketsRecv = 0;\n",
         "	int64 NetPackets = 0, NetInputsSent = 0, NetSnapsRecv = 0, NetHardSnaps = 0, NetPacketsRecv = 0, NetOver16 = 0;\n"),
    ])


rw("XGearCCPawn.h", pawn_h)


def pawn_cpp(s):
    s = rep(s, [
        ("	DOREPLIFETIME(AXGearCCPawn, NetState);\n",
         "	DOREPLIFETIME(AXGearCCPawn, NetPose);\n	DOREPLIFETIME_CONDITION(AXGearCCPawn, NetOwn, COND_OwnerOnly);   // 🔴 持ち主だけ（N-10）\n"),
        ("	SetNetUpdateFrequency(30.f);\n", "	SetNetUpdateFrequency(40.f);   // 🔴 監査 D-1: 上限 30 はサーバーの回り 60 /s の切れ目で 3 回に 1 回 = 実測 20 /s だった → 上限 40 = 2 回に 1 回 = 30 /s\n"),
        ("	if (!Move || Ins.Num() > 16) { return; }\n", "	if (!Move) { return; }\n	if (Ins.Num() > 16) { ++NetOver16; return; }   // 退けた数は [CC-NET-REJECT] に出す\n"),
        ("void AXGearCCPawn::OnRep_NetState()\n{\n	bNetStateSeen = true;\n	++NetSnapsRecv;\n",
         "void AXGearCCPawn::OnRep_NetPose()\n{\n"
         "	NetState.Pos = NetPose.Pos; NetState.Yaw = NetPose.Yaw; NetState.Vel = NetPose.Vel; NetState.Serial = NetPose.Serial;\n"
         "	if (!IsLocallyControlled()) { NetState.Flags = NetPose.Flags; }\n"
         "	bNetStateSeen = true;\n	++NetSnapsRecv;\n"),
        ("	if (Snaps.Num() > 40) { Snaps.RemoveAt(0, Snaps.Num() - 40); }\n	if (Move && bNetReady && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn)\n	{\n",
         "	if (Snaps.Num() > 40) { Snaps.RemoveAt(0, Snaps.Num() - 40); }\n"
         "}\n"
         "\n"
         "void AXGearCCPawn::OnRep_NetOwn()\n"
         "{\n"
         "	// 持ち主だけに届く欄（番号つき）= 照合。同じ包みの NetPose はもう入っている（RepNotify は全部の欄を書いた後に呼ばれる）\n"
         "	NetState.Pos = NetPose.Pos; NetState.Yaw = NetPose.Yaw; NetState.Vel = NetPose.Vel; NetState.Serial = NetPose.Serial;\n"
         "	NetState.Seq = NetOwn.Seq; NetState.Rep = NetOwn.Rep; NetState.YawRate = NetOwn.YawRate; NetState.EnvMps = NetOwn.EnvMps;\n"
         "	NetState.BoostMeter = NetOwn.BoostMeter; NetState.BoostIdleT = NetOwn.BoostIdleT; NetState.FallVz = NetOwn.FallVz; NetState.DropT = NetOwn.DropT;\n"
         "	NetState.Flags = NetOwn.Flags;\n"
         "	if (Move && bNetReady && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn)\n	{\n"),
        ("		NetState.T = GetWorld()->GetTimeSeconds();\n", ""),
        ("		NetState.Serial = Move->PlaceSerial;\n	}\n",
         "		NetState.Serial = Move->PlaceSerial;\n"
         "		// 配る形へ写す: 全員 = 姿と見えの旗だけ / 持ち主だけ = 番号と照合の欄\n"
         "		NetPose.Pos = NetState.Pos; NetPose.Yaw = NetState.Yaw; NetPose.Vel = NetState.Vel; NetPose.Flags = NetState.Flags & (1 | 4); NetPose.Serial = NetState.Serial;\n"
         "		NetOwn.Seq = NetState.Seq; NetOwn.Rep = NetState.Rep; NetOwn.YawRate = NetState.YawRate; NetOwn.EnvMps = NetState.EnvMps;\n"
         "		NetOwn.BoostMeter = NetState.BoostMeter; NetOwn.BoostIdleT = NetState.BoostIdleT; NetOwn.FallVz = NetState.FallVz; NetOwn.DropT = NetState.DropT;\n"
         "		NetOwn.Flags = NetState.Flags;\n"
         "	}\n"),
        ("Move->AckSeq, Move->NetSkip, Move->NetCatchUp, Move->NetLate, Move->NetGapFill);\n",
         "Move->AckSeq, Move->NetSkip, Move->NetCatchUp, Move->NetLate, Move->NetGapFill);\n"
         "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-NET-REJECT] サーバー %s ｜ 退けた物（累計）: 16 を越えた包み %lld・重なり %lld・溢れて捨てた入力 %lld・遅れて届いて捨てた入力 %lld・飛ばした抜け %lld 回 ｜ 貸し %d / 12・遅い時計の許し %d / 2\"),\n"
         "			       *GetName(), NetOver16, Move->NetDup, Move->NetDropOver, Move->NetLate, Move->NetGapJump, Move->SkipDebt, Move->ClockAllow);\n"),
    ])
    return s


rw("XGearCCPawn.cpp", pawn_cpp)

# ══════════ 台帳 ══════════
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
reg["replicated"] = [r for r in reg["replicated"] if r["name"] != "AXGearCCPawn::NetState"]
RATE = "変わったとき・上限 40 /s（AXGearCCPawn の ctor）= 描かないサーバー（60 /s）では 30 /s・リッスンの親では最大 40 /s"
for r in reg["replicated"]:
    if r["name"].startswith("AXGearCCPawn::"):
        r["rate"] = RATE
reg["replicated"].append({"name": "AXGearCCPawn::NetPose", "to": "全員", "rate": RATE, "note": "機体の姿 = 位置・向き・速度・見えの旗（点火中・降下中）・置き直しの番号。他機の補間。小数は float / FVector のまま（大きさは未測定）"})
reg["replicated"].append({"name": "AXGearCCPawn::NetOwn", "to": "持ち主だけ（COND_OwnerOnly）", "rate": RATE, "note": "照合の欄 = 使った入力の番号・くり返し・舵の利き・頭打ち・ブーストの残量と待ち・落下の欄。🔴 敵に配らない（N-10）"})
for r in reg["rpcs"]:
    if r["name"] == "ServerMove":
        r["checks"] = ("1 包み 16 入力まで（越えたら包みごと退ける = [CC-NET-REJECT]）・番号は増える方だけ（重なりと、当て推量で済ませた番号は捨てる）・値は型で範囲の内（int8・uint16・uint8。舵と前後は刻みが ±1 に切る）"
                       "・サーバーは 1 刻みに 1 つ使う ｜ 速い側: 列の上限 12（越えた分は古い方から捨てて番号を飛ばす）・追い付き（1 刻みに 2 つ）は 1 刻みの枠に 1 つまで・待った貸し（上限 12）か、遅い時計の許し（1 秒に 1 つ・上限 2）が在るときだけ"
                       " ｜ 遅い側: 列が空でも待てるのは続けて 6 刻み・合計は貸し 12 刻み（0.1 秒）まで = 越えたら前の入力で踏んで番号も進める（30 刻みまで → 入力なし）・始まりの溜め（4 つ）は 1 秒で打ち切り・番号の抜けは前の入力で埋める（30 刻みまで → 残りは飛ばす）"
                       " ｜ まだ無い確かめ: 1 秒あたりの包みの数（列の上限が代わり）")
reg["team_only"] = sorted(set(reg["team_only"]) | {"NetOwn", "BoostMeter", "BoostIdle"})
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p30")
