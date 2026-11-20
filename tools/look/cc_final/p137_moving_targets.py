# -*- coding: utf-8 -*-
"""p137 — 段 5 で一緒に測る物: 動く的の T3（往復 100 ms・「手元で当たり・サーバーで外れ」≤ 5%）。
   的 = 頭の無い bot（xgear.CCBotDummy 1 = コアの内部の輪を回るだけ・撃たない・スキルを使わない・退かない）。
   人（クライアント）= 規則の側が内部の真ん中へ置く（xgear.CCMoveTargets 1・的の HP は満のまま = 倒れて標本が減らない）。
   手元の自動射撃 xgear.CCNetAutoFire 2 = 届いた速度で偏差を付けて撃つ（1 = 今までどおり、今の位置を狙う）。
   py -3 -X utf8 tools/look/cc_final/p137_moving_targets.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(name, reps):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def main():
    if "bDummy" in io.open(os.path.join(X, "XGearCCBot.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch("XGearCCBot.h", [
        ("\t\tbool bInit = false, bRetreating = false;\n",
         "\t\tbool bInit = false, bRetreating = false;\n\t\tbool bDummy = false;                    // 頭の無い的（xgear.CCBotDummy）= コアの内部の輪を回るだけ\n"),
    ])
    patch("XGearCCBotBrain.cpp", [
        ("\t\tconst float HpK = (Me.HpMax > 0.f) ? Me.Hp / Me.HpMax : 1.f;\n\t\t// 退く: HP が線を切ったら入り、",
         "\t\tif (M.bDummy) { return (Me.bInCore && W.CoreOwn == 1) ? int32(OHold) : int32(OCore); }   // 頭の無い的 = 内部を回るだけ\n"
         "\t\tconst float HpK = (Me.HpMax > 0.f) ? Me.Hp / Me.HpMax : 1.f;\n\t\t// 退く: HP が線を切ったら入り、"),
    ])
    patch("XGearCCBots.cpp", [
        ("static int32 GXGearCCBotFreeze = -1;\n",
         "static int32 GXGearCCBotDummy = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCBotDummy(TEXT(\"xgear.CCBotDummy\"), GXGearCCBotDummy,\n"
         "\tTEXT(\"CC bot の試し（動く的の T3）: 1 = bot は頭の無い的（コアの内部の輪を回るだけ・撃たない・スキルを使わない）・人の味方の bot は動かない。既定 0\"));\n"
         "static int32 GXGearCCBotFreeze = -1;\n"),
        ("\t\tconst int32 Stuck0 = B.Mem.StuckN;\n\t\tif (GXGearCCBotFreeze == P->Team) { B.Cmd = FCmd(); B.Cmd.bBrake = true; }\n\t\telse { Think(B.View, Nav.Get(), B.Par, B.Mem, Dt, B.Cmd); }\n",
         "\t\tconst int32 Stuck0 = B.Mem.StuckN;\n"
         "\t\tB.Mem.bDummy = GXGearCCBotDummy != 0;\n"
         "\t\tif (GXGearCCBotFreeze == P->Team || (GXGearCCBotDummy != 0 && P->Team == HumanTeam)) { B.Cmd = FCmd(); B.Cmd.bBrake = true; }\n"
         "\t\telse { Think(B.View, Nav.Get(), B.Par, B.Mem, Dt, B.Cmd); }\n"
         "\t\tif (GXGearCCBotDummy != 0) { B.Cmd.bFire = false; B.Cmd.bQ = false; B.Cmd.bE = false; B.Cmd.bF = false; B.Cmd.bAlt = false; B.Cmd.WantRole = -1; }\n"),
        ("\t// 頭 → 入力\n\tfor (FBot& B : Bots)\n\t{\n",
         "\tint32 HumanTeam = -1;\n"
         "\tfor (int32 hi = 0; hi < Rules->NumHomes(); ++hi) { const AXGearCCPawn* Hp = Rules->HomePawn(hi); if (Hp && Hp->IsPlayerControlled()) { HumanTeam = Hp->Team; } }\n"
         "\t// 頭 → 入力\n\tfor (FBot& B : Bots)\n\t{\n"),
    ])
    patch("XGearCCRules.h", [
        ("\tFString EndWhy;                              // 試合の終わり方（時間切れ・勝利の点・延長…）= 記録の行\n",
         "\tFString EndWhy;                              // 試合の終わり方（時間切れ・勝利の点・延長…）= 記録の行\n"
         "\tbool bMoveTgtPlaced = false;                 // xgear.CCMoveTargets（動く的の T3）: 人を内部の真ん中へ置いた\n"),
    ])
    patch("XGearCCRules.cpp", [
        ("void UXGearCCRules::TickTest()\n{\n",
         "// 🔴 段 5（動く的の T3）: 人（クライアント）を内部の真ん中へ 1 回置き、相手のチームの HP を満のままにする（倒れて標本が減らない）。的の動きは bot の側（xgear.CCBotDummy 1）\n"
         "static int32 GXGearCCMoveTargets = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCMoveTargets(TEXT(\"xgear.CCMoveTargets\"), GXGearCCMoveTargets,\n"
         "\tTEXT(\"CC 規則の試し（動く的の T3）: 1 = 人の機体を内部の真ん中へ置き、相手のチームの機体の HP を満のままにする。既定 0\"));\n"
         "\n"
         "void UXGearCCRules::TickTest()\n{\n"
         "\tif (GXGearCCMoveTargets != 0 && InPlay())\n"
         "\t{\n"
         "\t\tAXGearCCPawn* Hm = nullptr;\n"
         "\t\tfor (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hm = P; } } }\n"
         "\t\tif (Hm)\n"
         "\t\t{\n"
         "\t\t\tif (!bMoveTgtPlaced)\n"
         "\t\t\t{\n"
         "\t\t\t\tbMoveTgtPlaced = true;\n"
         "\t\t\t\tfloat ZF = 0.f;\n"
         "\t\t\t\tif (Hm->InteriorFloorZM(ZF)) { Hm->PlaceAtLevel(FVector2D(0.f, 0.f), 0.f, ZF); } else { Hm->PlaceAt(FVector2D(0.f, 0.f), 0.f); }\n"
         "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 動く的の台本: 人の機体 %s を内部の真ん中へ置いた（的 = 相手のチームの bot・HP は満のまま）\"), MatchT(), *Hm->NameTag);\n"
         "\t\t\t}\n"
         "\t\t\tHm->HP = Hm->MaxHP;\n"
         "\t\t\tfor (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Team != Hm->Team && !P->bDead) { P->HP = P->MaxHP; } } }\n"
         "\t\t}\n"
         "\t}\n"),
    ])
    patch("XGearCCSimStat.h", [
        ("\tbool NetAutoFire();                  // xgear.CCNetAutoFire（1 = 自機がいちばん近い敵を自動で狙って撃つ = T3）\n",
         "\tbool NetAutoFire();                  // xgear.CCNetAutoFire（1 = 自機がいちばん近い敵を自動で狙って撃つ = T3）\n"
         "\tint32 NetAutoFireMode();             // 2 = 届いた速度で偏差を付けて撃つ（動く的の T3・段 5）\n"),
    ])
    patch("XGearCCSimStat.cpp", [
        ("bool XGearCCSimStat::NetAutoFire() { return GXGearCCNetAutoFire != 0; }\n",
         "bool XGearCCSimStat::NetAutoFire() { return GXGearCCNetAutoFire != 0; }\nint32 XGearCCSimStat::NetAutoFireMode() { return GXGearCCNetAutoFire; }\n"),
    ])
    patch("XGearCCPawn.cpp", [
        ("\t\t\tif (D < Best) { Best = D; Target = It->GetActorLocation(); bWant = true; }\n",
         "\t\t\tif (D < Best)\n"
         "\t\t\t{\n"
         "\t\t\t\tBest = D; Target = It->GetActorLocation(); bWant = true;\n"
         "\t\t\t\t// 🔴 段 5（動く的の T3）: 届いた速度 × 弾が届くまでの秒 だけ先を狙う\n"
         "\t\t\t\tif (XGearCCSimStat::NetAutoFireMode() >= 2) { Target += It->NetPose.Vel * (D / FMath::Max(Weapons[FMath::Clamp(RoleIdx, 0, RoleCount() - 1)].SpeedMps * 100.f, 1.f)); }\n"
         "\t\t\t}\n"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
