# -*- coding: utf-8 -*-
"""p229 — 宿題（docs/93 P1 の報告・Ric 2026-11-23）: 形 A（サーバー + クライアント）で自機の位置の「戻し」に原因の札を付ける。
   🔴 手元の診断だけ = 運動を変えない・複製の変数を足さない・口（RPC）を足さない（読む + 数える + ログ）。設計 = tools/look/beta/net_corr_cause_design.md
   札の順（上が勝つ）: 切り替え（サーバーが決めた旗・スキルの欄が控えと違う = 前からの NetCorrSwitch と同じ条件）→ 入力の欠け（S.Rep > 0）
                      → 接触（押し合いの刻み / 他機の船体が 1 m の内）→ 外力（押しの残り秒 > 0）→ その他。証拠は全部の欄を行に出す = 後から数え直せる。
   足す行（前からの [CC-NET] 自機・[CC-SKILLV] の書式は変えない = tools/net/xgear_net_t2.py・xgear_skillv.py が読む）:
     [CC-NETCAUSE] 戻し t=… 機体=… seq=… cm=… 札=… err=… yaw=… rep=… sw=… push=前/後/踏み直し gap=今/正解 others=… ext=控え/正解 v=… replay=… ev=…
     [CC-NETCAUSE] 集計 t=… <機体> ｜ 戻し N 回 ｜ 切り替え a（cm）・入力の欠け b・接触 c・外力 d・その他 e ｜ 札の和 N ✅ ｜ 切り替えの計器 a ✅ ｜ 行 n / 上限 m
   読む道具 = tools/net/xgear_corr_cause.py（--selftest = 陰性対照）。
   監査の道具の線: 運動のファイルに 手元の時刻（GetTimeSeconds）・cvar の変数（GXGearCC*）・自機かどうかの枝 を足さない = 時刻と上限は機体の側で読む。
   py -3 -X utf8 tools/look/cc_final/p229_net_corr_cause.py [--root <dir>]（--root = 試しの写しの根。既定 = リポジトリ）"""
import argparse
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


H_MEMBERS = '''	// 🔴 p229（宿題 = 形 A の戻しの原因の札）: 手元の診断だけ。運動を変えない・複製しない・口を足さない。読む道具 = tools/net/xgear_corr_cause.py
	//    札の順（上が勝つ）: 0 切り替え（旗・スキルの欄が控えと違う = NetCorrSwitch と同じ条件）/ 1 入力の欠け（S.Rep > 0）/ 2 接触 / 3 外力（押しの残り秒 > 0）/ 4 その他
	struct FCCCorrCause
	{
		uint32 Seq = 0;
		uint8 Cause = 4, Rep = 0;
		uint8 Sw = 0;        // 切り替えの中身: 1 動けない・降下・麻痺の旗 / 2 速さの倍率 / 4 ブースト不可 / 8 飛行の欄 / 16 封印 / 32 押しの残り秒 / 64 突進
		uint8 Ev = 0;        // 証拠: 1 切り替え / 2 入力の欠け / 4 照合の番号までの控えの刻みで押された / 8 その後の控えの刻みで押された / 16 踏み直しの刻みで押された / 32 今の位置で他機が近い / 64 正解の位置で他機が近い / 128 外力
		int32 PushPre = 0, PushPost = 0, PushReplay = 0, Replayed = 0, Others = 0;
		float ErrCm = 0.f, YawErrDeg = 0.f, ShiftCm = 0.f, ExtMine = 0.f, ExtSrv = 0.f, VelMps = 0.f;
		float GapNowCm = 99999.f, GapAckCm = 99999.f;   // いちばん近い他機の船体までのすき間 cm（半径の和を引いた値・負 = 重なり・99999 = 相手の一覧が空）
	};
	FCCCorrCause LastCause;              // 最後の戻しの札と証拠（機体が [CC-NETCAUSE] に出す）
	int64 NetCauseN[5] = { 0, 0, 0, 0, 0 };              // 札ごとの回数（和 = NetCorr）
	double NetCauseCm[5] = { 0.0, 0.0, 0.0, 0.0, 0.0 };  // 札ごとの戻しの合計 cm
	int32 NetCauseLogged = 0;            // 1 回ごとの行を出した数（上限 = xgear.CCNetCauseMax・機体が数える）
'''

CPP_EVIDENCE = '''	// 🔴 p229: 原因の札の証拠（踏み直す前に読む）。手元の診断だけ = 状態にも入力にも書かない
	constexpr float CzGapCm = 100.f;   // 「他機が近い」の線 = 船体のすき間 1 m（他機の位置は手元では補間で遅れている = 0 では拾えない。生の値も行に出す = 道具が線を変えて数え直せる）
	FCCCorrCause Cz;
	Cz.Seq = S.Seq; Cz.Rep = S.Rep; Cz.ErrCm = PosErr; Cz.YawErrDeg = YawErr; Cz.Others = NOthers;
	Cz.ExtMine = Mine.ExtT; Cz.ExtSrv = S.ExtT; Cz.VelMps = float(S.Vel.Size()) * 0.01f;
	Cz.Sw = uint8(((MineFlags != (S.Flags & (64 | 4 | 128))) ? 1 : 0)
		| ((FMath::RoundToInt(Mine.SpeedK * 100.f) != int32(S.SpeedPct)) ? 2 : 0)
		| ((Mine.bNoBoost != ((S.Flags2 & 1) != 0)) ? 4 : 0)
		| ((Mine.bFlying != ((S.Flags2 & 2) != 0) || Mine.bAutoLand != ((S.Flags2 & 4) != 0) || Mine.bFlyDesc != ((S.Flags2 & 8) != 0) || FMath::Abs(Mine.FlyEN - S.FlyEN) >= 1.5f) ? 8 : 0)
		| ((Mine.bSilence != ((S.Flags2 & 16) != 0)) ? 16 : 0)
		| ((FMath::Abs(Mine.ExtT - S.ExtT) >= 0.03f) ? 32 : 0)
		| ((FMath::Abs(Mine.DashCdT - S.DashCdT) >= 0.06f || (Mine.DashT > 0.f) != (S.DashT > 0.f)) ? 64 : 0));
	for (int32 i = 1; i <= Idx; ++i) { Cz.PushPre += History[i].bPush ? 1 : 0; }                  // 前に合った番号（先頭）の後 → 照合の番号まで
	for (int32 i = Idx + 1; i < History.Num(); ++i) { Cz.PushPost += History[i].bPush ? 1 : 0; }   // 照合の番号の後 → 今
	for (int32 i = 0; i < NOthers; ++i)
	{
		const float CzSum = PushRCm + OtherRCm[i];
		Cz.GapNowCm = FMath::Min(Cz.GapNowCm, float(FVector2D::Distance(FVector2D(Before.X, Before.Y), OtherCm[i])) - CzSum);
		Cz.GapAckCm = FMath::Min(Cz.GapAckCm, float(FVector2D::Distance(FVector2D(S.Pos.X, S.Pos.Y), OtherCm[i])) - CzSum);
	}
	const int32 CzPush0 = PushSteps;
'''

CPP_DECIDE = '''	// 🔴 p229: 札を決める（上が勝つ）。重なった証拠は Ev に全部残す
	Cz.PushReplay = PushSteps - CzPush0; Cz.Replayed = Rest.Num(); Cz.ShiftCm = OutShiftCm;
	const bool bCzNear = Cz.GapNowCm < CzGapCm || Cz.GapAckCm < CzGapCm;
	const bool bCzContact = Cz.PushPre > 0 || Cz.PushPost > 0 || Cz.PushReplay > 0 || bCzNear;
	const bool bCzExt = Cz.ExtMine > 0.f || Cz.ExtSrv > 0.f;
	Cz.Ev = uint8((bSwitch ? 1 : 0) | ((S.Rep > 0) ? 2 : 0) | ((Cz.PushPre > 0) ? 4 : 0) | ((Cz.PushPost > 0) ? 8 : 0) | ((Cz.PushReplay > 0) ? 16 : 0)
		| ((Cz.GapNowCm < CzGapCm) ? 32 : 0) | ((Cz.GapAckCm < CzGapCm) ? 64 : 0) | (bCzExt ? 128 : 0));
	Cz.Cause = uint8(bSwitch ? 0 : ((S.Rep > 0) ? 1 : (bCzContact ? 2 : (bCzExt ? 3 : 4))));
	++NetCauseN[Cz.Cause];
	NetCauseCm[Cz.Cause] += OutShiftCm;
	LastCause = Cz;
'''

PAWN_CVAR = '''// 🔴 p229（宿題 = 形 A の戻しの原因の札）: 1 回ごとの行 [CC-NETCAUSE] 戻し の上限（集計の行は上限に関係なく出す）。手元の診断だけ
static int32 GXGearCCNetCauseMax = 400;
static FAutoConsoleVariableRef CVarXGearCCNetCauseMax(TEXT("xgear.CCNetCauseMax"), GXGearCCNetCauseMax,
	TEXT("CC 形 A: 自機の戻しの原因の札 [CC-NETCAUSE] の 1 回ごとの行の上限（既定 400・0 = 集計の行だけ）。札 = 切り替え / 入力の欠け / 接触 / 外力 / その他。読む道具 = tools/net/xgear_corr_cause.py"));

'''

PAWN_ONE = '''			// 🔴 p229: 戻しの原因の札（1 回ごと・上限つき）。🔴 書式は tools/net/xgear_corr_cause.py が読む = 変えたら道具も直す
			if (Move->NetCauseLogged < GXGearCCNetCauseMax)
			{
				++Move->NetCauseLogged;
				const UXGearCCMovement::FCCCorrCause& Cz = Move->LastCause;
				const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
				UE_LOG(LogTemp, Warning, TEXT("[CC-NETCAUSE] 戻し t=%.2f 機体=%s seq=%u cm=%.1f 札=%s err=%.1f yaw=%.2f rep=%d sw=%d push=%d/%d/%d gap=%.0f/%.0f others=%d ext=%.2f/%.2f v=%.1f replay=%d ev=%d"),
				       GSc ? GSc->Elapsed() : 0.f, *GetName(), Cz.Seq, Cz.ShiftCm, (Cz.Cause == 0) ? TEXT("切り替え") : ((Cz.Cause == 1) ? TEXT("入力の欠け") : ((Cz.Cause == 2) ? TEXT("接触") : ((Cz.Cause == 3) ? TEXT("外力") : TEXT("その他")))), Cz.ErrCm, Cz.YawErrDeg, int32(Cz.Rep), int32(Cz.Sw),
				       Cz.PushPre, Cz.PushPost, Cz.PushReplay, Cz.GapNowCm, Cz.GapAckCm, Cz.Others, Cz.ExtMine, Cz.ExtSrv, Cz.VelMps, Cz.Replayed, int32(Cz.Ev));
			}
'''

PAWN_AGG = '''			{
				// 🔴 p229: 戻しの原因の札の集計（札の和 = 戻しの数・切り替えの札 = 前からの計器 NetCorrSwitch を、行の中と道具の両方で確かめる）
				const int64 CzSum = Move->NetCauseN[0] + Move->NetCauseN[1] + Move->NetCauseN[2] + Move->NetCauseN[3] + Move->NetCauseN[4];
				const AXGearCCGameState* GSc = AXGearCCGameState::Get(GetWorld());
				UE_LOG(LogTemp, Warning, TEXT("[CC-NETCAUSE] 集計 t=%.2f %s ｜ 戻し %lld 回 ｜ 切り替え %lld（%.1f cm）・入力の欠け %lld（%.1f cm）・接触 %lld（%.1f cm）・外力 %lld（%.1f cm）・その他 %lld（%.1f cm）｜ 札の和 %lld %s ｜ 切り替えの計器 %lld %s ｜ 行 %d / 上限 %d"),
				       GSc ? GSc->Elapsed() : 0.f, *GetName(), Move->NetCorr,
				       Move->NetCauseN[0], float(Move->NetCauseCm[0]), Move->NetCauseN[1], float(Move->NetCauseCm[1]), Move->NetCauseN[2], float(Move->NetCauseCm[2]),
				       Move->NetCauseN[3], float(Move->NetCauseCm[3]), Move->NetCauseN[4], float(Move->NetCauseCm[4]),
				       CzSum, (CzSum == Move->NetCorr) ? TEXT("✅") : TEXT("🔴"), Move->NetCorrSwitch, (Move->NetCauseN[0] == Move->NetCorrSwitch) ? TEXT("✅") : TEXT("🔴"),
				       Move->NetCauseLogged, GXGearCCNetCauseMax);
			}
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=REPO)
    a = ap.parse_args()
    X = os.path.join(a.root, "tools", "ue", "cpp_src", "XGear")

    # ---- XGearCCMovement.h: 控えの 1 つに「この刻みで押されたか」・札の計器
    ph = os.path.join(X, "XGearCCMovement.h")
    hc, h = load(ph)
    h = rep(h, "\tstruct FCCSaved { uint32 Seq = 0; FCCInput In; FCCMoveState After; };\n",
            "\tstruct FCCSaved { uint32 Seq = 0; FCCInput In; FCCMoveState After; uint8 bPush = 0; };   // p229: bPush = この刻みで他機に押された（診断だけ・運動は読まない）\n", "Movement.h")
    h = rep(h, "\tfloat NetCorrWinMaxCm = 0.f, NetErrWinMaxCm = 0.f;   // この窓（機体が行を出すたびに 0 へ戻す）\n",
            "\tfloat NetCorrWinMaxCm = 0.f, NetErrWinMaxCm = 0.f;   // この窓（機体が行を出すたびに 0 へ戻す）\n" + H_MEMBERS, "Movement.h")
    save(ph, hc, h)

    # ---- XGearCCMovement.cpp
    pm = os.path.join(X, "XGearCCMovement.cpp")
    mc, m = load(pm)
    # 自機の予測の刻み: 踏む前の押された数を控え、控えに旗を書く
    m = rep(m, "\t\t\t{\n\t\t\t\tXGearCCSimStat::FStepScope CostScope;   // 🔴 1 刻みの重さ（xgear.CCSimCost 1 のときだけ測る）\n\t\t\t\tStepOnce(FixedDt);\n\t\t\t}\n",
            "\t\t\tconst int32 PushB4 = PushSteps;   // p229: この刻みで押されたか（診断だけ）\n"
            "\t\t\t{\n\t\t\t\tXGearCCSimStat::FStepScope CostScope;   // 🔴 1 刻みの重さ（xgear.CCSimCost 1 のときだけ測る）\n\t\t\t\tStepOnce(FixedDt);\n\t\t\t}\n", "Movement.cpp（自機の刻み）")
    m = rep(m, "\t\t\t\tH.Seq = NetIn.Seq; H.In = NetIn;\n",
            "\t\t\t\tH.Seq = NetIn.Seq; H.In = NetIn; H.bPush = (PushSteps != PushB4) ? 1 : 0;\n", "Movement.cpp（自機の控え）")
    # 跳ぶとき（SnapToNet）の踏み直し
    m = rep(m, "\t\tPrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;\n\t\tStepOnce(Dt);\n",
            "\t\tPrevSimYaw = UpdatedComponent->GetComponentRotation().Yaw;\n\t\tconst int32 PushB4 = PushSteps;   // p229\n\t\tStepOnce(Dt);\n", "Movement.cpp（SnapToNet）")
    # 戻すとき（Reconcile）の踏み直し
    m = rep(m, "\t\tbSimPrevValid = true;\n\t\tStepOnce(Dt);\n\t\t++SimSteps;\n\t\tFCCSaved& H = History.AddDefaulted_GetRef();\n",
            "\t\tbSimPrevValid = true;\n\t\tconst int32 PushB4 = PushSteps;   // p229\n\t\tStepOnce(Dt);\n\t\t++SimSteps;\n\t\tFCCSaved& H = History.AddDefaulted_GetRef();\n", "Movement.cpp（Reconcile の踏み直し）")
    m = rep(m, "\t\tH.Seq = R.Seq; H.In = R.In;\n", "\t\tH.Seq = R.Seq; H.In = R.In; H.bPush = (PushSteps != PushB4) ? 1 : 0;\n", "Movement.cpp（踏み直しの控え）", n=2)
    # 証拠（踏み直す前）と札（踏み直した後）
    m = rep(m, "\t// 戻す: 番号のときの控えに正解を上書き → 置く → 残りの入力を踏み直す\n\tconst FVector Before = UpdatedComponent->GetComponentLocation();\n",
            "\t// 戻す: 番号のときの控えに正解を上書き → 置く → 残りの入力を踏み直す\n\tconst FVector Before = UpdatedComponent->GetComponentLocation();\n" + CPP_EVIDENCE, "Movement.cpp（証拠）")
    m = rep(m, "\tif (OutShiftCm > 30.f) { ++NetCorrBig; }\n", "\tif (OutShiftCm > 30.f) { ++NetCorrBig; }\n" + CPP_DECIDE, "Movement.cpp（札）")
    save(pm, mc, m)

    # ---- XGearCCPawn.cpp: 上限の口・1 回ごとの行・集計の行
    pp = os.path.join(X, "XGearCCPawn.cpp")
    pc, p = load(pp)
    p = rep(p, "// 🔴 段 4（docs/86 N-9）: 機体どうしの当たり。1 = 掃きで止めず、重なりを離す（既定）/ 0 = 前（掃きで止まる）\nstatic int32 GXGearCCPawnPush = 1;\n",
            PAWN_CVAR + "// 🔴 段 4（docs/86 N-9）: 機体どうしの当たり。1 = 掃きで止めず、重なりを離す（既定）/ 0 = 前（掃きで止まる）\nstatic int32 GXGearCCPawnPush = 1;\n", "Pawn.cpp（口）")
    p = rep(p, "\t\tif (Move->Reconcile(NetState, Err, Shift, Replayed))\n\t\t{\n",
            "\t\tif (Move->Reconcile(NetState, Err, Shift, Replayed))\n\t\t{\n" + PAWN_ONE, "Pawn.cpp（1 回ごとの行）")
    p = rep(p, "\t\t\tif (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld()))\n\t\t\t{\n\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SHOT] 自機 ",
            PAWN_AGG + "\t\t\tif (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld()))\n\t\t\t{\n\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SHOT] 自機 ", "Pawn.cpp（集計の行）")
    save(pp, pc, p)
    print("p229 applied: %s (XGearCCMovement.h / .cpp / XGearCCPawn.cpp)" % X)


if __name__ == "__main__":
    main()
