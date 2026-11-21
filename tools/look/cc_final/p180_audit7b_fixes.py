# -*- coding: utf-8 -*-
"""p180 — 監査 段 7 b（net_audit_stage7b.md）の答えの直しと計器。
   D-2: 撃破の印の見通しの門の証人を作る試しの口 xgear.CCHudKillMarkAny（1 = 味方の撃破も印の決めに入れる = 見通しの無い敵の撃破が起きる場面を作る / 0 = 既定）。
        門のコード（画面の内か → 見通し → 板）は同じ行を通る。
   D-3: 消えかけを外した数を、誘導の的と巻き戻しの箱で分けて数える（[CC-RULE7]）。
   L-3: ロールごとの区間 = 外からロールが替わったとき（人が bot のロールを取った）も閉じる・途中で付けた bot の始まり = 付けた時刻・機体が消えた bot は数えない。
   L-4: チームの縁の光の強さに上限（0〜2.5）。
   L-5: 縁の光の材を強い参照で持つ（1 つのプロセスで試合を続けても読み直せる）。
   L-6: 注を実装に合わせる（巡回の向きの既定 = 並びの番号）。
   台帳: 影分身の行と KillFeed の行の注（段 7）。
   py -3 -X utf8 tools/look/cc_final/p180_audit7b_fixes.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(path):
    raw = open(path, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs):
        p = os.path.join(X, name)
        crlf, s = load(p)
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    # ---- D-3: 数を分ける ----
    cpp("XGearCCCombat.cpp", [
        ("\t\t\t\tif (Et->IsActorBeingDestroyed()) { if (GXGearCCSkipDying != 0) { ++DyingSkipped; continue; } ++DyingKept; }",
         "\t\t\t\tif (Et->IsActorBeingDestroyed()) { if (GXGearCCSkipDying != 0) { ++DyingSkipped; ++DyingSkippedRew; continue; } ++DyingKept; ++DyingKeptRew; }"),
    ])
    cpp("XGearCCRules.h", [
        ("\tint32 DyingSkipped = 0, DyingKept = 0;", "\tint32 DyingSkippedRew = 0, DyingKeptRew = 0;   // 監査 段 7 b D-3: そのうち巻き戻しの箱の枝（残り = 誘導の的の枝）\n\tint32 DyingSkipped = 0, DyingKept = 0;"),
    ])
    cpp("XGearCCRules.cpp", [
        ("・消えかけの機体を的から外した %d・外さなかった %d（xgear.CCSkipDying 0 の陰性対照）・数の調整 xgear.CCBalance %d\"), DecoyGoneWithOwner, ContestMajoritySec, GXGearCCContestMajorityK, DyingSkipped, DyingKept, XGearCCCfg::Balance());",
         "・消えかけの機体を的から外した %d（うち巻き戻しの箱 %d・残り = 誘導の的）・外さなかった %d（うち巻き戻しの箱 %d・xgear.CCSkipDying 0 の陰性対照）・数の調整 xgear.CCBalance %d\"), DecoyGoneWithOwner, ContestMajoritySec, GXGearCCContestMajorityK, DyingSkipped, DyingSkippedRew, DyingKept, DyingKeptRew, XGearCCCfg::Balance());"),
    ])

    # ---- L-3: 区間 ----
    cpp("XGearCCBots.cpp", [
        ("\t\tB.SegRole = P->RoleIdx; B.SegT0 = 0.f; SegSnap(P, B.Seg0);   // 段 7: ロールごとの区間の頭\n",
         "\t\t{\n\t\t\t// 段 7: ロールごとの区間の頭（監査 段 7 b L-3: 途中で付けた bot = 付けた時刻から）\n"
         "\t\t\tconst AXGearCCGameState* GSa = AXGearCCGameState::Get(W);\n"
         "\t\t\tB.SegRole = P->RoleIdx; B.SegT0 = GSa ? FMath::Max(0.f, GSa->Elapsed()) : 0.f; SegSnap(P, B.Seg0);\n\t\t}\n"),
        ("\t\tconst int32 Obj0 = B.Mem.Objective;\n",
         "\t\tif (B.SegRole >= 0 && int32(P->RoleIdx) != B.SegRole)\n"
         "\t\t{\n"
         "\t\t\t// 🔴 監査 段 7 b L-3: 外からロールが替わった（人がこの bot のロールを取った = AssignRole が書き換える）= 前のロールの区間を閉じる\n"
         "\t\t\tSegClose(B, P, GS->Elapsed());\n"
         "\t\t\tB.SegRole = P->RoleIdx; B.SegT0 = GS->Elapsed(); SegSnap(P, B.Seg0);\n"
         "\t\t}\n"
         "\t\tconst int32 Obj0 = B.Mem.Objective;\n"),
        ("\t\tfor (FBot& Bm : Bots) { if (const AXGearCCPawn* Pm = Bm.P.Get()) { SegClose(Bm, Pm, GS->Elapsed()); Segs += Bm.SegRows; } }\n",
         "\t\tint32 NBotSeg = 0;\n"
         "\t\tfor (FBot& Bm : Bots) { if (const AXGearCCPawn* Pm = Bm.P.Get()) { SegClose(Bm, Pm, GS->Elapsed()); Segs += Bm.SegRows; ++NBotSeg; } }\n"),
        ("TEXT(\"[CC-BOT-SEG] ロールごとの区間 %d（機体 %d・乗り換え %d 回）｜%s\"), NSeg, Bots.Num(), RoleSwaps, *Segs);",
         "TEXT(\"[CC-BOT-SEG] ロールごとの区間 %d（機体 %d・乗り換え %d 回）｜%s\"), NSeg, NBotSeg, RoleSwaps, *Segs);"),
    ])

    # ---- L-4・L-5: 縁の光 ----
    cpp("XGearCCPawn.cpp", [
        ("\tstatic TWeakObjectPtr<UMaterialInterface> Cache;\n\tstatic bool bTried = false;\n\tif (!Cache.IsValid() && !bTried)\n\t{\n\t\tbTried = true;\n\t\tCache = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/Materials/M_CC_TeamRim.M_CC_TeamRim\"));\n",
         "\tstatic TWeakObjectPtr<UMaterialInterface> Cache;\n\tstatic bool bTried = false;\n\tif (!Cache.IsValid() && !bTried)\n\t{\n\t\tbTried = true;\n\t\tCache = LoadObject<UMaterialInterface>(nullptr, TEXT(\"/Game/XGear/Materials/M_CC_TeamRim.M_CC_TeamRim\"));\n"
         "\t\tif (Cache.IsValid()) { Cache->AddToRoot(); }   // 🔴 監査 段 7 b L-5: 強い参照で持つ（持つ機体が全部消えても回収されない = 次の試合でも出る）\n"),
        ("\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Intensity\"), GXGearCCTeamRimK);",
         "\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Intensity\"), FMath::Clamp(GXGearCCTeamRimK, 0.f, 2.5f));   // 監査 段 7 b L-4: 上限（敵の輪郭だけを強く光らせない）"),
        ("TEXT(\"CC 段 7: チームの縁の光の強さ（既定 1.2）\"));", "TEXT(\"CC 段 7: チームの縁の光の強さ（既定 1.2・0〜2.5 に切る）\"));"),
    ])

    # ---- L-6: 注 ----
    cpp("XGearCCBot.h", [
        ("// 🔴 段 7: 巡回の輪を回る向きを決める番号（偶奇）。回す役が入れる = 既定はチームの中の並び（どちらのチームも 2 機ずつ）",
         "// 🔴 段 7: 巡回の輪を回る向きを決める番号（偶奇）。回す役が入れる = 既定は並びの番号（前の作りと同じ値）・xgear.CCBotPatrolDir 1 でチームの中の並び"),
    ])
    cpp("XGearCCBotBrain.cpp", [
        ("   // 🔴 段 7: 向き = チームの中の並びの偶奇（前 = 並びの番号 = チームごとに全機同じ向き）",
         "   // 段 7: 向きの番号は回す役が入れる（既定 = 並びの番号 = 前と同じ・xgear.CCBotPatrolDir）"),
    ])

    # ---- D-2: 撃破の印の門の証人を作る試しの口 ----
    cpp("XGearCCHUD.cpp", [
        ("static int32 GXGearCCHudKillMarkLos = 1;\n",
         "static int32 GXGearCCHudKillMarkAny = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCHudKillMarkAny(TEXT(\"xgear.CCHudKillMarkAny\"), GXGearCCHudKillMarkAny,\n"
         "\tTEXT(\"CC の試し（監査 段 7 b D-2）: 1 = 味方の撃破も『撃破の印』の決めに入れる（見通しの無い敵の撃破が画面の内で起きる場面を作る = 見通しの門の証人）/ 0 = 既定 = 自分の撃破だけ\"));\n"
         "static int32 GXGearCCHudKillMarkLos = 1;\n"),
        ("\t\t\tif (LookIsList() && GXGearCCHudKillMark != 0 && Me->KillFlashT > 0.f)\n",
         "\t\t\tif (LookIsList() && GXGearCCHudKillMark != 0 && (Me->KillFlashT > 0.f || GXGearCCHudKillMarkAny != 0))\n"),
        ("if (GSk->KillFeed[i].Killer == Me->NameTag && GSk->Now() - GSk->KillFeed[i].Time < 3.f)",
         "if ((GSk->KillFeed[i].Killer == Me->NameTag || (GXGearCCHudKillMarkAny != 0 && int32(GSk->KillFeed[i].KillerTeam) == int32(Me->Team))) && GSk->Now() - GSk->KillFeed[i].Time < 3.f)"),
    ])

    # ---- 台帳の注 ----
    pj = os.path.join(REPO, "data", "cc_net_registry.json")
    crlf, s = load(pj)
    a = "書くのは規則の Kill だけ\"\n"
    s = rep(s, a, "書くのは規則の Kill だけ・段 7: HUD の撃破の印（XGearCCHUD.cpp）が Killer・Victim・Time を読む = 倒れている機体（bDead）の位置に、見通しのある時だけ出す（分身は bDead にならない = 印は本物の撃破にしか付かない）\"\n", "registry KillFeed")
    i = s.index("\"name\": \"AXGearCCPawn（影分身 = 同じクラスの機体を規則が出す）\"")
    j = s.index("\"note\": \"", i)
    k = s.index("\"\n", j + 9)
    add = "・段 7: 本物が倒れた刻み（UXGearCCRules::Kill）に同じ刻みで Destroy = 送る直前の比べに「本物は倒れた・分身は生きている」が写らない（前 bHidden・bDead 各 1,075 → 0・証人 = [CC-RULE7] の消した分身）"
    if "本物が倒れた刻み（UXGearCCRules::Kill）" not in s:
        s = s[:k] + add + s[k:]
    jobs.append((pj, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
