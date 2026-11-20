# -*- coding: utf-8 -*-
"""p131 — 段 5 波 2: 道の網・7 つの目的・修理点（docs/89 §2 の【決】が実装から抜けていた）・終わり方の記録。
   先に当てた物: XGearCCBot.h の網の構造体・XGearCCBotNav.cpp・XGearCCBotBrain.cpp（書き直し）・盤面の表の印（Marks）。
   py -3 -X utf8 tools/look/cc_final/p131_bots_wave2.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


class F:
    def __init__(self, name):
        self.p = os.path.join(X, name)
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")
        self.name = name

    def rep(self, a, b, n=1):
        c = self.s.count(a)
        if c != n:
            raise SystemExit("🔴 %s: 錨が %d 個（期待 %d）: %s" % (self.name, c, n, a[:70]))
        self.s = self.s.replace(a, b)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", self.name)


def main():
    if "RetreatBelowK" in io.open(os.path.join(X, "XGearCCTuning.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    f = F("XGearCCTuning.h")
    f.rep("\t\tconstexpr float OrbitRM = 14.f;        // コアの内部の巡回の半径\n",
          "\t\tinline const float OrbitRM[] = { 12.f, 8.f, 16.f, 20.f, 12.f };   // コアの内部の巡回の半径（A・D・S・O・J）\n"
          "\t\t// 目的の重み（ロールごと = A・D・S・O・J）。点 = 重み × 状況 × 個性 × 今の目的の粘り\n"
          "\t\tinline const float WCore[]   = { 1.10f, 1.20f, 1.00f, 0.90f, 1.00f };\n"
          "\t\tinline const float WOwnSub[] = { 0.76f, 0.43f, 0.48f, 1.19f, 1.09f };\n"
          "\t\tinline const float WFoeSub[] = { 0.60f, 0.15f, 0.15f, 0.65f, 0.70f };\n"
          "\t\tinline const float WEscort[] = { 0.00f, 0.00f, 1.50f, 0.00f, 0.30f };\n"
          "\t\tinline const float WBridge[] = { 1.05f, 0.30f, 0.25f, 0.40f, 0.95f };\n"
          "\t\tconstexpr float DecideSec = 0.5f;      // 目的を選び直す間隔\n"
          "\t\tconstexpr float StickK = 1.15f;        // 今の目的の粘り\n"
          "\t\tconstexpr float PersonaK = 0.10f;      // 機体ごとの個性（重みに ± この割合・種から）\n"
          "\t\tconstexpr float RetreatBelowK = 0.35f, RetreatUntilK = 0.85f;   // 退く: HP の割合がこれ未満で入り、ここまで戻ったら出る\n")
    f.rep("\tconstexpr float BaseHealPerSec = 200.f;   // 自陣の拠点の区画での回復 HP/s（docs/89 §2）\n",
          "\tconstexpr float BaseHealPerSec = 200.f;   // 自陣の拠点の区画での回復 HP/s（docs/89 §2）\n"
          "\t// 🔴 段 5（docs/89 §2 の【決】が実装から抜けていた）: 修理点（資源点 res 4 か所）= 2 秒被弾が無ければ 120 HP/s + EN の回復。どちらのチームも使える\n"
          "\tconstexpr float RepairRM = 9.f, RepairDelaySec = 2.f, RepairHPPerSec = 120.f, RepairENPerSec = 20.f;\n")
    f.save()
    # ---- 目: 修理点と内部の床 ----
    f = F("XGearCCBotEye.cpp")
    f.rep("\t\t\telse if (S.Kind == TEXT(\"base\") && S.Team == 1 - Team) { Out.BaseFoe = S.P; }\n",
          "\t\t\telse if (S.Kind == TEXT(\"base\") && S.Team == 1 - Team) { Out.BaseFoe = S.P; }\n"
          "\t\t\telse if (S.Kind == TEXT(\"res\") && Out.NRes < 4) { Out.ResXY[Out.NRes++] = S.P; }\n")
    f.rep("\t// 橋（全員に配られた時刻から）: 倒れ始めた時刻 + 倒れる秒 = 渡れる\n",
          "\t{\n"
          "\t\tFVector2D Hc; float Zt = 0.f, Zf = 0.f, Sz = 0.f;\n"
          "\t\tif (XGearCCExt::NumHatches() > 0 && XGearCCExt::GetHatch(0, Hc, Zt, Zf, Sz)) { Out.InteriorZ = Zf; }\n"
          "\t}\n"
          "\t// 橋（全員に配られた時刻から）: 倒れ始めた時刻 + 倒れる秒 = 渡れる\n")
    f.save()
    # ---- 回す役: 網・到達の行・動けない所・結果の欄 ----
    f = F("XGearCCBots.cpp")
    f.rep("\tSeed = (GXGearCCBotSeed >= 0) ? GXGearCCBotSeed : XGearCCSimStat::EntropySeed();\n\tBots.Reset();\n\tAttach();\n",
          "\tSeed = (GXGearCCBotSeed >= 0) ? GXGearCCBotSeed : XGearCCSimStat::EntropySeed();\n\tBots.Reset();\n"
          "\t// 道の網（盤面の経路と周回の折れ線から・試合の頭で 1 回）+ 到達の行\n"
          "\tif (const UXGearCCBoard* Bd = UXGearCCBoard::Get(GetWorld()))\n"
          "\t{\n"
          "\t\tNav = MakeShared<FNav>();\n"
          "\t\tBuildNav(GetWorld(), *Bd, *Nav);\n"
          "\t\tfloat Zi = 0.f;\n"
          "\t\t{ FVector2D Hc; float Zt = 0.f, Sz = 0.f; if (XGearCCExt::NumHatches() > 0) { XGearCCExt::GetHatch(0, Hc, Zt, Zi, Sz); } }\n"
          "\t\tTArray<FWallSeg, TInlineAllocator<4>> NoWalls;\n"
          "\t\tfor (int32 t = 0; t < 2; ++t)\n"
          "\t\t{\n"
          "\t\t\tFVector2D Sp = FVector2D::ZeroVector, Base = FVector2D::ZeroVector;\n"
          "\t\t\tfor (const FXGearCCSpawn& S : Bd->Spawns) { if (S.Team == t) { Sp = S.P; break; } }\n"
          "\t\t\tFString Row;\n"
          "\t\t\tauto Reach = [&](const TCHAR* Name, const FVector2D& To, float ToZ, bool bBridge)\n"
          "\t\t\t{\n"
          "\t\t\t\tTArray<FVector2D> Pth; float Len = 0.f;\n"
          "\t\t\t\tconst bool bOk = Nav->Path(Sp, 0.f, To, ToZ, bBridge, bBridge, NoWalls, Pth, Len);\n"
          "\t\t\t\tconst float End = (bOk && Pth.Num() > 0) ? float(FVector2D::Distance(Pth.Last(), To)) : -1.f;\n"
          "\t\t\t\tRow += FString::Printf(TEXT(\" %s %s %.0f m（終わりの節から %.1f m）\"), Name, bOk ? TEXT(\"届く\") : TEXT(\"🔴 届かない\"), Len, End);\n"
          "\t\t\t};\n"
          "\t\t\tReach(TEXT(\"コアの内部\"), Sp.GetSafeNormal() * 22.f, Zi, false);\n"
          "\t\t\tint32 Ks = 0;\n"
          "\t\t\tfor (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT(\"sub\")) { Reach(*FString::Printf(TEXT(\"｜ サブ %d\"), Ks++), S.P, 0.f, false); } }\n"
          "\t\t\tint32 Kr = 0;\n"
          "\t\t\tfor (const FXGearCCSite& S : Bd->Sites) { if (S.Kind == TEXT(\"res\")) { Reach(*FString::Printf(TEXT(\"｜ 修理点 %d\"), Kr++), S.P, 0.f, false); } }\n"
          "\t\t\tReach(TEXT(\"｜ 橋 → 落とし口 → 内部\"), FVector2D(22.f, 0.f), Zi, true);\n"
          "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NAV] 到達（チーム %s の出撃点から）:%s\"), t == 0 ? TEXT(\"A\") : TEXT(\"B\"), *Row);\n"
          "\t\t}\n"
          "\t}\n"
          "\tAttach();\n")
    f.rep('#include "XGearCCTuning.h"\n#include "EngineUtils.h"\n', '#include "XGearCCTuning.h"\n#include "XGearCCExt.h"\n#include "EngineUtils.h"\n')
    f.rep("\t\t// 波 1 の道 = チームの経路（中央・左右の脇）を機体の並びで割り当てる\n"
          "\t\tif (Brd)\n"
          "\t\t{\n"
          "\t\t\tstatic const TCHAR* Names[] = { TEXT(\"center\"), TEXT(\"flank_W\"), TEXT(\"flank_E\") };\n"
          "\t\t\tconst FString Want = Names[Slot % 3];\n"
          "\t\t\tfor (const FXGearCCRoute& R : Brd->Routes) { if (R.Team == P->Team && R.Name == Want) { B.Mem.Path = R.Pts; break; } }\n"
          "\t\t}\n", "")
    f.rep("\tconst UXGearCCBoard* Brd = UXGearCCBoard::Get(W);\n\tif (!W || !Rules) { return; }\n", "\tif (!W || !Rules) { return; }\n")
    f.rep("\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 付けた: 番号 %d = %s（チーム %s・%s・強さ %d）・道の点 %d\"), Slot, *P->NameTag, P->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"),\n"
          "\t\t       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, Lv, B.Mem.Path.Num());\n",
          "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] 付けた: 番号 %d = %s（チーム %s・%s・強さ %d）\"), Slot, *P->NameTag, P->Team == 0 ? TEXT(\"A\") : TEXT(\"B\"),\n"
          "\t\t       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, Lv);\n")
    f.rep("\t\tif (GXGearCCBotFreeze == P->Team) { B.Cmd = FCmd(); B.Cmd.bBrake = true; }\n"
          "\t\telse { Think(B.View, Nav.Get(), B.Par, B.Mem, Dt, B.Cmd); }\n",
          "\t\tconst int32 Stuck0 = B.Mem.StuckN;\n"
          "\t\tif (GXGearCCBotFreeze == P->Team) { B.Cmd = FCmd(); B.Cmd.bBrake = true; }\n"
          "\t\telse { Think(B.View, Nav.Get(), B.Par, B.Mem, Dt, B.Cmd); }\n"
          "\t\tif (B.Mem.StuckN != Stuck0 && StuckLogged < 40)\n"
          "\t\t{\n"
          "\t\t\t++StuckLogged;\n"
          "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT] t=%.2f 動けない: %s（%s）位置 (%.1f, %.1f) 高さ %.1f・目的 %d → 後退して道を取り直す\"), GS->Elapsed(), *P->NameTag,\n"
          "\t\t\t       Roles[FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1)].Name, B.Mem.LastStuckXY.X, B.Mem.LastStuckXY.Y, B.View.Me.Z, B.Mem.Objective);\n"
          "\t\t}\n"
          "\t\t// 計器: 行った所（1 コアの内部 / 2 自陣のサブ / 4 敵のサブ / 8 橋の上）\n"
          "\t\tif (!P->bDead)\n"
          "\t\t{\n"
          "\t\t\tif (B.View.Me.bInCore) { B.Visit |= 1; }\n"
          "\t\t\tfor (int32 s = 0; s < B.View.W.NSub; ++s)\n"
          "\t\t\t{\n"
          "\t\t\t\tif (FVector2D::Distance(B.View.Me.Pos, B.View.W.SubXY[s]) > 18.f) { continue; }\n"
          "\t\t\t\tconst bool bOwn = FVector2D::DistSquared(B.View.W.SubXY[s], B.View.W.BaseMine) <= FVector2D::DistSquared(B.View.W.SubXY[1 - s], B.View.W.BaseMine);\n"
          "\t\t\t\tB.Visit |= bOwn ? 2 : 4;\n"
          "\t\t\t}\n"
          "\t\t\tif (B.View.Me.Z > 10.f && !B.View.Me.bFlying && XGearCCExt::InBridgeFall(FVector2D(P->GetActorLocation().X, P->GetActorLocation().Y), 0.f)) { B.Visit |= 8; }\n"
          "\t\t}\n")
    f.rep("\t\tRows += FString::Printf(TEXT(\" bot=%s,%d,%d,%d,%d,%d,%.0f,%.0f,%.0f,%d,%.1f,%.1f,%.0f\"), *P->NameTag, P->Team, P->RoleIdx, int32(P->CCStats.Kills), int32(P->CCStats.Assists), int32(P->CCStats.Deaths),\n"
          "\t\t                        P->CCStats.Damage, P->StatHealAcc, P->StatCapAcc, B.Mem.StuckN, B.Mem.IdleSec, B.Mem.AliveSec, B.Mem.DistM);\n",
          "\t\tRows += FString::Printf(TEXT(\" bot=%s,%d,%d,%d,%d,%d,%.0f,%.0f,%.0f,%d,%.1f,%.1f,%.0f,%d,%d,%.0f/%.0f/%.0f/%.0f/%.0f/%.0f/%.0f\"), *P->NameTag, P->Team, P->RoleIdx, int32(P->CCStats.Kills), int32(P->CCStats.Assists), int32(P->CCStats.Deaths),\n"
          "\t\t                        P->CCStats.Damage, P->StatHealAcc, P->StatCapAcc, B.Mem.StuckN, B.Mem.IdleSec, B.Mem.AliveSec, B.Mem.DistM, int32(B.Visit), B.Mem.NoPathN,\n"
          "\t\t                        B.Mem.ObjSec[0], B.Mem.ObjSec[1], B.Mem.ObjSec[2], B.Mem.ObjSec[3], B.Mem.ObjSec[4], B.Mem.ObjSec[5], B.Mem.ObjSec[6]);\n")
    f.rep("coreOwner=%d sub0=%d sub1=%d fixed=%d ｜%s\"),", "coreOwner=%d sub0=%d sub1=%d fixed=%d why=%s ｜%s\"),")
    f.rep("\t       int32(GS->CoreOwner), int32(GS->SubOwner0), int32(GS->SubOwner1), FApp::UseFixedTimeStep() ? 1 : 0, *Rows);\n",
          "\t       int32(GS->CoreOwner), int32(GS->SubOwner0), int32(GS->SubOwner1), FApp::UseFixedTimeStep() ? 1 : 0, *Rules->EndWhy.Replace(TEXT(\" \"), TEXT(\"_\")), *Rows);\n")
    f.save()
    f = F("XGearCCBot.h")
    f.rep("\t\tFVector2D PrevXY = FVector2D::ZeroVector;\n\t\tbool bPrevXY = false;\n\t};\n",
          "\t\tFVector2D PrevXY = FVector2D::ZeroVector;\n\t\tbool bPrevXY = false;\n\t\tuint8 Visit = 0;   // 計器: 行った所（1 コアの内部 / 2 自陣のサブ / 4 敵のサブ / 8 橋の上）\n\t};\n")
    f.rep("\tint32 DigestN = 0;\n", "\tint32 DigestN = 0, StuckLogged = 0;\n")
    f.save()
    # ---- 規則: 終わり方・修理点 ----
    f = F("XGearCCRules.h")
    f.rep("\tfloat ScanAt[2] = { -1000.f, -1000.f };\n",
          "\tfloat ScanAt[2] = { -1000.f, -1000.f };\n"
          "\tFString EndWhy;                              // 試合の終わり方（時間切れ・勝利の点・延長…）= 記録の行\n"
          "\tTArray<FVector2D> RepairXY;                  // 🔴 段 5（docs/89 §2）: 修理点（配置ファイルの res）\n"
          "\tdouble RepairHealed = 0.0;                   // 証人: 修理点で戻した HP の合計\n")
    f.save()
    f = F("XGearCCRules.cpp")
    f.rep("\tGS->Phase = EXGearCCPhase::Ended;\n\tGS->EndedTime = Now();\n", "\tGS->Phase = EXGearCCPhase::Ended;\n\tGS->EndedTime = Now();\n\tEndWhy = Why;\n")
    f.rep("\t\tfor (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT(\"base\") && S.Team >= 0 && S.Team < 2) { BaseXY[S.Team] = S.P; bBase[S.Team] = true; } }\n",
          "\t\tfor (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT(\"base\") && S.Team >= 0 && S.Team < 2) { BaseXY[S.Team] = S.P; bBase[S.Team] = true; } }\n"
          "\t\tRepairXY.Reset();\n"
          "\t\tfor (const FXGearCCSite& S : B->Sites) { if (S.Kind == TEXT(\"res\")) { RepairXY.Add(S.P); } }\n")
    f.rep("\t\tif (P->bDead || P->HP >= P->MaxHP || !InBase(P->Team, P->MapXY())) { continue; }\n\t\tP->HP = FMath::Min(P->MaxHP, P->HP + BaseHealPerSec * Dt);\n\t}\n",
          "\t\tif (P->bDead || P->HP >= P->MaxHP || !InBase(P->Team, P->MapXY())) { continue; }\n\t\tP->HP = FMath::Min(P->MaxHP, P->HP + BaseHealPerSec * Dt);\n\t}\n"
          "\t// 🔴 段 5（docs/89 §2）: 修理点（資源点）= 2 秒被弾が無ければ 120 HP/s + EN の回復。どちらのチームも使える・影分身は数えない\n"
          "\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n"
          "\t{\n"
          "\t\tAXGearCCPawn* P = *It;\n"
          "\t\tif (P->bDead || P->bIsDecoy || P->MaxHP <= 0.f || Now() - P->Sk.LastHurtTime < RepairDelaySec) { continue; }\n"
          "\t\tconst FVector2D XY = P->MapXY();\n"
          "\t\tbool bAt = false;\n"
          "\t\tfor (const FVector2D& R : RepairXY) { if (FVector2D::DistSquared(XY, R) <= RepairRM * RepairRM) { bAt = true; break; } }\n"
          "\t\tif (!bAt) { continue; }\n"
          "\t\tconst float H0 = P->HP;\n"
          "\t\tP->HP = FMath::Min(P->MaxHP, P->HP + RepairHPPerSec * Dt);\n"
          "\t\tRepairHealed += double(P->HP - H0);\n"
          "\t\tP->Sk.EN = FMath::Min(100.f, P->Sk.EN + RepairENPerSec * Dt);\n"
          "\t}\n")
    f.save()
    return 0


if __name__ == "__main__":
    sys.exit(main())
