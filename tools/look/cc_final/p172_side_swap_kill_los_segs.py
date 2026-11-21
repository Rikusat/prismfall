# -*- coding: utf-8 -*-
"""p172 — 段 7 の 3 つ（Ric 2026-11-21 の再開の指示と追記）。
   A. 出撃の側を入れ替える試しの口 xgear.CCSideSwap（1 = チーム A が今のチーム B の拠点と出撃点から出る / 0 = 既定）。
      盤面の表（UXGearCCBoard）の 出撃点・拠点の site・経路 のチームを入れ替えるだけ = 下流（規則・bot の目・運動の相手の拠点の円）は表を読む。
      🔴 -ExecCmds の cvar は BeginPlay より後に効く = 初回 Tick（仮配置の前）で当てる。見えの側（拠点の点光）は入れ替わらない = 無人の束の試しの口。
      目的 = 赤の有利が「拠点の側」に付いて行くか「色（チームの番号）」に残るかを分ける（Ric の決め手の 1 本）。記録 = [CC-SIDE]。
   B. Ric の判定 4（docs/78 §5m-4）: 撃破の効果（上へ抜ける光の筋）= 見通しのある時だけ。敵の状態の効果（監査 段 6 c B-1）と同じ物差しを 1 つの関数に。
      XGearCCVfx::FoeSeen（印つき or カメラから船体の箱の中の点が見える）・XGearCCVfx::KillPawn（敵 = 物差しを通す / 味方 = そのまま）。
      切り替え xgear.CCVfxKillLos（1 = 既定 / 0 = 前の作り = 陰性対照）。計器 = [CC-VFX-LOS] の 2 行目。
   C. Ric の追記: ロールを乗り換えた試合の記録を、ロールごとの区間（乗っていた時間）で分ける。結果の行（[CC-MATCH]）は変えない = 新しい行 [CC-BOT-SEG]。
   py -3 -X utf8 tools/look/cc_final/p172_side_swap_kill_los_segs.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


BOARD_CPP = '''
// 🔴 段 7（Ric 2026-11-21）: 出撃の側を入れ替える試しの口。赤の有利が「拠点の側」に付くか「チームの番号」に残るかを分ける
static int32 GXGearCCSideSwap = 0;
static FAutoConsoleVariableRef CVarXGearCCSideSwap(TEXT("xgear.CCSideSwap"), GXGearCCSideSwap,
	TEXT("CC の試し（無人の束）: 1 = チーム A とチーム B の出撃点・拠点を入れ替える（盤面の表だけ・見えの側の拠点の光は入れ替わらない）/ 0 = 既定"));

void UXGearCCBoard::SyncSideSwap()
{
	const bool bWant = (GXGearCCSideSwap != 0);
	if (bWant == bSideSwapped) { return; }
	bSideSwapped = bWant;
	int32 NSp = 0, NBase = 0, NRt = 0;
	for (FXGearCCSpawn& S : Spawns) { S.Team = 1 - S.Team; ++NSp; }
	for (FXGearCCSite& S : Sites) { if (S.Kind == TEXT("base") && S.Team >= 0 && S.Team < 2) { S.Team = 1 - S.Team; ++NBase; } }
	for (FXGearCCRoute& R : Routes) { R.Team = 1 - R.Team; ++NRt; }
	FVector2D A0 = FVector2D::ZeroVector, B0 = FVector2D::ZeroVector;
	bool bA = false, bB = false;
	for (const FXGearCCSpawn& S : Spawns) { if (S.Team == 0 && !bA) { A0 = S.P; bA = true; } if (S.Team == 1 && !bB) { B0 = S.P; bB = true; } }
	UE_LOG(LogTemp, Warning, TEXT("[CC-SIDE] 出撃の側 = %s（xgear.CCSideSwap %d）: 出撃点 %d・拠点 %d・経路 %d のチームを入れ替えた ｜ チーム A の最初の出撃点 (%.1f, %.1f)・チーム B (%.1f, %.1f)"),
	       bSideSwapped ? TEXT("入れ替え") : TEXT("既定へ戻した"), GXGearCCSideSwap, NSp, NBase, NRt, A0.X, A0.Y, B0.X, B0.Y);
}
'''

VFX_H_ADD = '''	void Kill(class UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);
	// 🔴 段 7（Ric の判定 docs/78 §5m-4・監査 段 6 c B-1・段 7 a L-7）: 敵の機体の上・位置に出す物の物差し = 1 つ。
	//    印つき（味方のスキャン・ドローン・分身を撃った）か、カメラから船体の箱の中の点が見える。見通しの無い敵の位置を、効果で教えない
	bool FoeSeen(class UWorld* W, const class AXGearCCPawn* P, int32 LocalTeam);
	void KillPawn(class UWorld* W, const class AXGearCCPawn* Victim, int32 LocalTeam);   // 倒れた機体の効果（敵 = 物差しを通す / 味方 = そのまま）
	void KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar);'''

VFX_CPP_ADD = '''
// ════ 段 7: 敵の位置に出す物の物差し（見通し）と、撃破の効果の門 ════
namespace
{
	int32 GKillLos = 1;
	FAutoConsoleVariableRef CVarKillLos(TEXT("xgear.CCVfxKillLos"), GKillLos,
		TEXT("CC: 敵の撃破の効果（上へ抜ける光の筋）に、状態の効果と同じ条件（印つき or 船体の点への見通し）を掛ける（1 = 既定 = Ric の判定 docs/78 §5m-4 / 0 = 前の作り = 陰性対照）"));
	int32 KillFoeSeenN = 0, KillFoeHiddenN = 0, KillFoeHiddenShownN = 0, KillFoeSkippedN = 0;
}

namespace XGearCCVfx
{
bool FoeSeen(UWorld* W, const AXGearCCPawn* P, int32 LocalTeam)
{
	if (!W || !P) { return false; }
	const AXGearCCTeamState* Ts = AXGearCCTeamState::Get(W, LocalTeam);
	const AXGearCCGameState* Gs = AXGearCCGameState::Get(W);
	if (Ts && Gs && Ts->IsMarked(P, Gs->Now())) { return true; }
	FVector CamP = FVector::ZeroVector; FRotator CamR = FRotator::ZeroRotator;
	if (APlayerController* PC = W->GetFirstPlayerController()) { PC->GetPlayerViewPoint(CamP, CamR); }
	FCollisionObjectQueryParams Obj;
	Obj.AddObjectTypesToQuery(ECC_WorldStatic);
	const FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCVfxLos), false);
	FHitResult H;
	const float TopZ = P->Hull ? FMath::Max(4.f, float(P->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
	for (const float Zo : { 60.f, 0.f, TopZ })
	{
		if (!W->LineTraceSingleByObjectType(H, CamP, P->GetActorLocation() + FVector(0.f, 0.f, Zo), Obj, Q)) { return true; }
	}
	return false;
}

void KillPawn(UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam)
{
	if (!On(W) || !Victim) { return; }
	if (Victim->Team != LocalTeam)
	{
		const bool bSeen = FoeSeen(W, Victim, LocalTeam);
		if (bSeen) { ++KillFoeSeenN; } else { ++KillFoeHiddenN; }
		if (!bSeen && GKillLos != 0) { ++KillFoeSkippedN; return; }
		if (!bSeen) { ++KillFoeHiddenShownN; }
	}
	Kill(W, Victim->GetActorLocation(), Victim->Team, LocalTeam);
}

void KillLosStat(int32& OutSeen, int32& OutHidden, int32& OutHiddenShown, int32& OutSkipped, int32& OutCvar)
{
	OutSeen = KillFoeSeenN; OutHidden = KillFoeHiddenN; OutHiddenShown = KillFoeHiddenShownN; OutSkipped = KillFoeSkippedN; OutCvar = GKillLos;
}
}   // namespace XGearCCVfx
'''

CV_OLD = '''				bool bSeen = false;
				const AXGearCCTeamState* Tsv = AXGearCCTeamState::Get(Wv, Ltv);
				const AXGearCCGameState* Gsv = AXGearCCGameState::Get(Wv);
				if (Tsv && Gsv && Tsv->IsMarked(Pv, Gsv->Now())) { bSeen = true; }
				if (!bSeen)
				{
					FVector CamPv = FVector::ZeroVector; FRotator CamRv = FRotator::ZeroRotator;
					if (APlayerController* PCv = Wv->GetFirstPlayerController()) { PCv->GetPlayerViewPoint(CamPv, CamRv); }
					FCollisionObjectQueryParams ObjV;
					ObjV.AddObjectTypesToQuery(ECC_WorldStatic);
					const FCollisionQueryParams Qv(SCENE_QUERY_STAT(XGearCCVfxLos), false);
					FHitResult Hv;
					const float TopZ = Pv->Hull ? FMath::Max(4.f, float(Pv->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;
					for (const float Zo : { 60.f, 0.f, TopZ })
					{
						if (!Wv->LineTraceSingleByObjectType(Hv, CamPv, Pv->GetActorLocation() + FVector(0.f, 0.f, Zo), ObjV, Qv)) { bSeen = true; break; }
					}
				}
'''
CV_NEW = '''				const bool bSeen = XGearCCVfx::FoeSeen(Wv, Pv, Ltv);   // 🔴 段 7: 物差しは 1 つ（撃破の効果・撃破の印と同じ関数）
'''

CV_LOG_OLD = '''			       GXGearCCVfxFoeLos, VfxFoeSeenN, VfxFoeHiddenN, VfxFoeHiddenShownN, VfxFoeSkippedN);
'''
CV_LOG_NEW = '''			       GXGearCCVfxFoeLos, VfxFoeSeenN, VfxFoeHiddenN, VfxFoeHiddenShownN, VfxFoeSkippedN);
			int32 Ks = 0, Kh = 0, Khs = 0, Kk = 0, Kc = 1;
			XGearCCVfx::KillLosStat(Ks, Kh, Khs, Kk, Kc);
			UE_LOG(LogTemp, Warning, TEXT("[CC-VFX-LOS] 敵の撃破の効果（xgear.CCVfxKillLos %d）: 出す機会 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d"),
			       Kc, Ks, Kh, Khs, Kk);
'''

BOT_H_OLD = '''		uint8 Visit = 0;   // 計器: 行った所（1 コアの内部 / 2 自陣のサブ / 4 敵のサブ / 8 橋の上）
	};'''
BOT_H_NEW = '''		uint8 Visit = 0;   // 計器: 行った所（1 コアの内部 / 2 自陣のサブ / 4 敵のサブ / 8 橋の上）
		// 🔴 段 7（Ric 2026-11-21）: ロールごとの区間の記録（乗り換えた試合で、撃破・スキルの数を乗っていたロールに付ける）
		struct FSnap { int32 K = 0, A = 0, D = 0, Dash = 0, Fly = 0; float Dmg = 0.f, Heal = 0.f, Cap = 0.f; uint8 Q = 0, E = 0, F = 0; };
		FSnap Seg0;
		float SegT0 = 0.f;
		int32 SegRole = -1;
		FString SegRows;
	};
	static void SegSnap(const AXGearCCPawn* P, FBot::FSnap& Out);
	void SegClose(FBot& B, const AXGearCCPawn* P, float TNow);'''

BOT_SEG_FUNCS = '''
// 🔴 段 7（Ric 2026-11-21）: ロールごとの区間。結果の行（[CC-MATCH]）は機体の最後のロールに全部を付ける = 乗り換えた試合では役ごとの数が読めない → 区間で分ける
void UXGearCCBots::SegSnap(const AXGearCCPawn* P, FBot::FSnap& Out)
{
	Out = FBot::FSnap();
	if (!P) { return; }
	Out.K = int32(P->CCStats.Kills); Out.A = int32(P->CCStats.Assists); Out.D = int32(P->CCStats.Deaths);
	Out.Dmg = P->CCStats.Damage; Out.Heal = P->StatHealAcc; Out.Cap = P->StatCapAcc;
	Out.Q = P->NetSkill.UseQ; Out.E = P->NetSkill.UseE; Out.F = P->NetSkill.UseF;
	Out.Dash = P->Move ? P->Move->DashStarts : 0; Out.Fly = P->Move ? P->Move->FlyStarts : 0;
}

void UXGearCCBots::SegClose(FBot& B, const AXGearCCPawn* P, float TNow)
{
	if (!P || B.SegRole < 0) { return; }
	FBot::FSnap N;
	SegSnap(P, N);
	const FBot::FSnap& O = B.Seg0;
	// 使った回数は 8 ビットで回る = 差も 8 ビットで取る。アサルトの Q = ダッシュの回数（結果の行と同じ読み）
	const int32 Q = (B.SegRole == 0) ? (N.Dash - O.Dash) : int32(uint8(N.Q - O.Q));
	B.SegRows += FString::Printf(TEXT(" seg=%s,%d,%d,%.1f,%.1f,%d,%d,%d,%.0f,%.0f,%.0f,%d,%d,%d,%d"), *P->NameTag, P->Team, B.SegRole, B.SegT0, TNow,
	                             N.K - O.K, N.A - O.A, N.D - O.D, N.Dmg - O.Dmg, N.Heal - O.Heal, N.Cap - O.Cap, Q, int32(uint8(N.E - O.E)), int32(uint8(N.F - O.F)), N.Fly - O.Fly);
}
'''


def main():
    jobs = []
    # ---- A. 出撃の側 ----
    p, crlf, s = load("XGearCCBoard.h")
    if "SyncSideSwap" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "\tvoid EnsureLayout();\n\tbool bLayoutLoaded = false;\n",
            "\tvoid EnsureLayout();\n\tbool bLayoutLoaded = false;\n"
            "\tvoid SyncSideSwap();             // 段 7 の試しの口: xgear.CCSideSwap に合わせて 出撃点・拠点・経路 のチームを入れ替える（初回 Tick・仮配置の前）\n"
            "\tbool bSideSwapped = false;\n", "Board.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCBoard.cpp")
    if "HAL/IConsoleManager.h" not in s:
        s = rep(s, "#include \"HAL/FileManager.h\"\n", "#include \"HAL/FileManager.h\"\n#include \"HAL/IConsoleManager.h\"\n", "Board.cpp")
    s = s.rstrip("\n") + "\n" + BOARD_CPP
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCGameMode.cpp")
    s = rep(s, "\tStartReal = FPlatformTime::Seconds();\n\tBrd().EnsureLayout();\n",
            "\tStartReal = FPlatformTime::Seconds();\n\tBrd().EnsureLayout();\n"
            "\tBrd().SyncSideSwap();   // 🔴 段 7: 出撃の側の入れ替え（試しの口・-ExecCmds の cvar はここで初めて読める・仮配置と規則の前）\n", "GameMode.cpp")
    jobs.append((p, crlf, s))

    # ---- B. 撃破の効果の見通し ----
    p, crlf, s = load("XGearCCVfx.h")
    s = rep(s, "\tvoid Kill(class UWorld* W, const FVector& Pos, int32 VictimTeam, int32 LocalTeam);", VFX_H_ADD, "Vfx.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCVfx.cpp")
    n = "Vfx.cpp"
    s = rep(s, "#include \"XGearCCCfg.h\"\n",
            "#include \"XGearCCCfg.h\"\n#include \"XGearCCPawn.h\"        // 段 7: 見通しの物差し（船体の箱）\n#include \"XGearCCTeamState.h\"   // 段 7: 印つき\n"
            "#include \"XGearCCGameState.h\"\n#include \"Components/BoxComponent.h\"\n", n)
    s = s.rstrip("\n") + "\n" + VFX_CPP_ADD
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCCombatView.cpp")
    n = "CombatView.cpp"
    s = rep(s, CV_OLD, CV_NEW, n)
    s = rep(s, CV_LOG_OLD, CV_LOG_NEW, n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCPawn.cpp")
    s = rep(s, "XGearCCVfx::Kill(GetWorld(), GetActorLocation(), Team, XGearCCCfg::LocalTeam(GetWorld()));",
            "XGearCCVfx::KillPawn(GetWorld(), this, XGearCCCfg::LocalTeam(GetWorld()));   // 🔴 段 7（Ric の判定 §5m-4）: 敵 = 見通しのある時だけ", "Pawn.cpp")
    jobs.append((p, crlf, s))

    # ---- C. ロールごとの区間 ----
    p, crlf, s = load("XGearCCBot.h")
    s = rep(s, BOT_H_OLD, BOT_H_NEW, "Bot.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCBots.cpp")
    n = "Bots.cpp"
    s = rep(s, "\t\tB.EyeT = float(Slot) * 0.0125f;\n",
            "\t\tB.EyeT = float(Slot) * 0.0125f;\n\t\tB.SegRole = P->RoleIdx; B.SegT0 = 0.f; SegSnap(P, B.Seg0);   // 段 7: ロールごとの区間の頭\n", n)
    s = rep(s, "\t\t\tconst bool bOk = GMr && GMr->AssignRole(P, R1, TEXT(\"bot の乗り換え\"), false);\n",
            "\t\t\tSegClose(B, P, GS->Elapsed());   // 🔴 段 7: 乗り換える前のロールの区間を閉じる（口が退けたら、同じロールの次の区間として続く）\n"
            "\t\t\tconst bool bOk = GMr && GMr->AssignRole(P, R1, TEXT(\"bot の乗り換え\"), false);\n"
            "\t\t\tB.SegRole = P->RoleIdx; B.SegT0 = GS->Elapsed(); SegSnap(P, B.Seg0);\n", n)
    s = rep(s, "void UXGearCCBots::LogDigest(const AXGearCCGameState* GS)\n", BOT_SEG_FUNCS.lstrip("\n") + "\nvoid UXGearCCBots::LogDigest(const AXGearCCGameState* GS)\n", n)
    s = rep(s, "\tint32 K[2] = { 0, 0 };\n\tFString Rows;\n\tfor (const FBot& B : Bots)\n\t{\n",
            "\tint32 K[2] = { 0, 0 };\n\tFString Rows;\n"
            "\t{\n\t\t// 🔴 段 7: ロールごとの区間（最後の区間を閉じて 1 行に）。欄 = 名前,チーム,ロール,始まり,終わり,撃破,アシスト,被撃破,ダメージ,回復,制圧の秒,Q,E,F,飛行\n"
            "\t\tFString Segs;\n\t\tint32 NSeg = 0;\n"
            "\t\tfor (FBot& Bm : Bots) { if (const AXGearCCPawn* Pm = Bm.P.Get()) { SegClose(Bm, Pm, GS->Elapsed()); Segs += Bm.SegRows; } }\n"
            "\t\tfor (int32 i = 0; i < Segs.Len(); ++i) { if (Segs.Mid(i, 5) == TEXT(\" seg=\")) { ++NSeg; } }\n"
            "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-SEG] ロールごとの区間 %d（機体 %d・乗り換え %d 回）｜%s\"), NSeg, Bots.Num(), RoleSwaps, *Segs);\n\t}\n"
            "\tfor (const FBot& B : Bots)\n\t{\n", n)
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
