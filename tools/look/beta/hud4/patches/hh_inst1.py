# -*- coding: utf-8 -*-
"""HUD4h 計器 1（Ric 2026-12-17: 測って原因を特定してから直す）: 対戦の形でクライアントの HUD の時計がサーバーより遅れる件の測り。
  xgear.CCClockLog <秒>（製品では無い・既定 0 = 出さない）:
  ① [CC-CLOCK] = サーバー（GameMode の Tick）とクライアント（HUD の描き）が <秒> ごとに 1 行:
     壁の時計（FPlatformTime::Seconds = 同じ PC の 2 つのプロセスで同じ物差し）・世界の時計・Now()（= 世界 + 差し）・差し（ServerWorldTimeSecondsDelta）・
     最後に配られたサーバーの世界の時刻・標本の平均と数・「壁 − 世界」の進みの差（= 世界の時計が実時間から遅れた秒）・0.4 秒を越えたフレームの数と最長
  ② [CC-CLOCK-RESP] = クライアントの復帰の残り秒（0.5 秒ごと）と、倒れが終わったのを見た時
  ③ [CC-CLOCK-FEED] = クライアントの撃破の札（8 秒の窓）の行の数が変わった時
  読むだけ（配る物・型・口は足さない）。サーバーの倒れと復帰は前からの [CC-RULE] の行（UE のログの時刻）を使う"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after  # noqa: E402

H = load("XGearCCGameState.h")
H = rep(H, "\tfloat Now() const { return GetServerWorldTimeSeconds(); }\n",
        "\tfloat Now() const { return GetServerWorldTimeSeconds(); }\n"
        "\t// 🔴 HUD4h（計器）: 時計の中身を読むだけ（エンジンの保護された欄 = 差し・最後に配られた世界の時刻・標本の和と数）。配る物・型は足さない\n"
        "\tvoid ClockProbe(double& OutDelta, double& OutRep, double& OutSum, uint32& OutNum) const { OutDelta = ServerWorldTimeSecondsDelta; OutRep = ReplicatedWorldTimeSecondsDouble; OutSum = SumServerWorldTimeSecondsDelta; OutNum = NumServerWorldTimeSecondsDeltas; }\n")
H = H.rstrip("\n") + "\n\n// 🔴 HUD4h（計器・製品では無い）: 時計の行 [CC-CLOCK]（Role 0 = サーバー・1 = クライアントの HUD）。毎フレーム呼ぶ = xgear.CCClockLog 秒ごとに 1 行\nvoid XGearCCClockTick(const UWorld* W, int32 Role);\nfloat XGearCCClockLogSec();\n"
save("XGearCCGameState.h", H)

C = load("XGearCCGameState.cpp")
C = C.rstrip("\n") + """

// ════ 🔴 HUD4h（計器・製品では無い）: 時計の行 ════
#if !UE_BUILD_SHIPPING
static float GXGearCCClockLog = 0.f;
static FAutoConsoleVariableRef CVarXGearCCClockLog(TEXT("xgear.CCClockLog"), GXGearCCClockLog, TEXT("CC HUD4h（計器）: 時計の行 [CC-CLOCK] を出す間隔（秒・既定 0 = 出さない・製品では無い）。サーバーとクライアントで同じ壁の時計（FPlatformTime）と世界の時計・Now()・差しを並べる"), ECVF_Cheat);
#endif
float XGearCCClockLogSec()
{
#if !UE_BUILD_SHIPPING
	return GXGearCCClockLog;
#else
	return 0.f;
#endif
}
void XGearCCClockTick(const UWorld* W, int32 Role)
{
#if !UE_BUILD_SHIPPING
	if (GXGearCCClockLog <= 0.f || !W) { return; }
	const AXGearCCGameState* G = AXGearCCGameState::Get(W);
	if (!G) { return; }
	struct FClockSt { const UWorld* World = nullptr; double Real0 = 0., World0 = 0., LastReal = 0., LastLog = -1e9, MaxFrame = 0.; int32 Frames = 0, LongFrames = 0; };
	static FClockSt St[2];
	FClockSt& S = St[Role & 1];
	const double Real = FPlatformTime::Seconds(), Wt = W->GetTimeSeconds();
	if (S.World != W) { S = FClockSt(); S.World = W; S.Real0 = Real; S.World0 = Wt; S.LastReal = Real; }   // 世界ごとに始める
	const double Fr = Real - S.LastReal;
	S.LastReal = Real;
	++S.Frames;
	if (Fr > S.MaxFrame) { S.MaxFrame = Fr; }
	if (Fr > 0.4)
	{
		++S.LongFrames;
		UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK] 🔴 長いフレーム（%s）: 実 %.3f 秒（世界の時計は 1 フレームに 0.4 秒までしか進まない）｜ 壁 %.3f・世界 %.3f"), Role == 0 ? TEXT("サーバー") : TEXT("クライアント"), Fr, Real, Wt);
	}
	if (Real - S.LastLog < double(GXGearCCClockLog)) { return; }
	S.LastLog = Real;
	double Dl = 0., Rp = 0., Sm = 0.; uint32 Nm = 0;
	G->ClockProbe(Dl, Rp, Sm, Nm);
	UE_LOG(LogTemp, Warning, TEXT("[CC-CLOCK] 役 %s（%s）｜ 壁 %.3f ｜ 世界 %.3f ｜ Now %.3f ｜ 差し %.4f ｜ 配られた世界 %.3f ｜ 標本の平均 %.4f（数 %u）｜ 世界の遅れ %.3f 秒（壁の進み − 世界の進み）｜ 長いフレーム %d・最長 %.3f ｜ フレーム %d"),
	       Role == 0 ? TEXT("サーバー") : TEXT("クライアント"), W->GetNetMode() == NM_Client ? TEXT("クライアントの世界") : (W->GetNetMode() == NM_DedicatedServer ? TEXT("専用サーバー") : TEXT("1 人 / 親")),
	       Real, Wt, double(G->Now()), Dl, Rp, Nm > 0 ? Sm / double(Nm) : 0., Nm, (Real - S.Real0) - (Wt - S.World0), S.LongFrames, S.MaxFrame, S.Frames);
#endif
}
"""
save("XGearCCGameState.cpp", C)

M = load("XGearCCGameMode.cpp")
assert '#include "XGearCCGameState.h"' in M
M = rep(M, "\t\t\tRules->Tick(DeltaSeconds);\n", "\t\t\tRules->Tick(DeltaSeconds);\n\t\t\tXGearCCClockTick(GetWorld(), 0);   // 🔴 HUD4h（計器・製品では無い・既定は何もしない）\n")
save("XGearCCGameMode.cpp", M)

U = load("XGearCCHUD.cpp")
U = rep(U, "\tXGearCCCfg::SyncBlueTeam(GetWorld());   // 🔴 docs/100 §7.1: 青のチームの番号（サーバーが配る）を写す\n",
        "\tXGearCCCfg::SyncBlueTeam(GetWorld());   // 🔴 docs/100 §7.1: 青のチームの番号（サーバーが配る）を写す\n"
        "\tXGearCCClockTick(GetWorld(), 1);   // 🔴 HUD4h（計器・製品では無い・既定は何もしない）\n")
save("XGearCCHUD.cpp", U)

L = load("XGearCCHUDLook.cpp")
L = rep(L, "\telse if (Me->bDead) { Rem = FMath::Max(0.f, Me->NetSkill.RespawnAt - G->Now()); if (Rem > LookRespawnTot) { LookRespawnTot = Rem; } Tot = LookRespawnTot; RespRemKeep = Rem; RespTotKeep = Tot; }\n",
        "\telse if (Me->bDead) { Rem = FMath::Max(0.f, Me->NetSkill.RespawnAt - G->Now()); if (Rem > LookRespawnTot) { LookRespawnTot = Rem; } Tot = LookRespawnTot; RespRemKeep = Rem; RespTotKeep = Tot; }\n"
        "\t{\n"
        "\t\t// 🔴 HUD4h（計器・製品では無い）: 復帰の残り秒（0.5 秒ごと）と、倒れが終わったのを見た時\n"
        "\t\tstatic double ClkRespT = -1e9; static bool bClkDead = false;\n"
        "\t\tif (XGearCCClockLogSec() > 0.f && !bMock3)\n"
        "\t\t{\n"
        "\t\t\tconst double Rw = FPlatformTime::Seconds();\n"
        "\t\t\tif (Me->bDead && (Rw - ClkRespT >= 0.5 || !bClkDead)) { ClkRespT = Rw; UE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK-RESP] 残り %.3f 秒（復帰の時刻 %.3f − Now %.3f）｜ 壁 %.3f\"), Me->NetSkill.RespawnAt - G->Now(), Me->NetSkill.RespawnAt, G->Now(), Rw); }\n"
        "\t\t\tif (!Me->bDead && bClkDead) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK-RESP] 倒れが終わったのを見た（復帰）｜ Now %.3f ｜ 壁 %.3f\"), G->Now(), Rw); }\n"
        "\t\t\tbClkDead = Me->bDead;\n"
        "\t\t}\n"
        "\t}\n")
L = rep(L, "\t\t\tif (Now - K.Time <= 8.f) { Rows.Add({ K.Killer, K.Victim, int32(K.KillerTeam), int32(K.VictimTeam), RoleOf(K.Killer), RoleOf(K.Victim) }); }\n"
           "\t\t}\n",
        "\t\t\tif (Now - K.Time <= 8.f) { Rows.Add({ K.Killer, K.Victim, int32(K.KillerTeam), int32(K.VictimTeam), RoleOf(K.Killer), RoleOf(K.Victim) }); }\n"
        "\t\t}\n"
        "\t\t{\n"
        "\t\t\t// 🔴 HUD4h（計器・製品では無い）: 撃破の札の行の数が変わった時（出た・消えた）\n"
        "\t\t\tstatic int32 ClkFeedN = 0;\n"
        "\t\t\tif (XGearCCClockLogSec() > 0.f && Rows.Num() != ClkFeedN)\n"
        "\t\t\t{\n"
        "\t\t\t\tfloat Told = -1.f, Tnew = -1.f;\n"
        "\t\t\t\tfor (const FXGearCCKillRow& Kq : G->KillFeed) { if (Now - Kq.Time <= 8.f) { if (Told < 0.f) { Told = Kq.Time; } Tnew = Kq.Time; } }\n"
        "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-CLOCK-FEED] 撃破の札の行 %d → %d ｜ 出ている行の時刻 古い %.3f・新しい %.3f ｜ Now %.3f ｜ 壁 %.3f\"), ClkFeedN, Rows.Num(), Told, Tnew, Now, FPlatformTime::Seconds());\n"
        "\t\t\t\tClkFeedN = Rows.Num();\n"
        "\t\t\t}\n"
        "\t\t}\n")
assert '#include "XGearCCGameState.h"' in L
save("XGearCCHUDLook.cpp", L)
commit()
print("OK hh inst1")
