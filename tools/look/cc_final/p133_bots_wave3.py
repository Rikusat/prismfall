# -*- coding: utf-8 -*-
"""p133 — 段 5 波 3: 交戦（的の選び方・間合い）・スキル 15・飛行・壁・分身の扱い・bot の乗り換え・公平の計器（目）・出撃点の節。
   頭（XGearCCBotBrain.cpp）は書き直してある。ここは、頭が使う欄と、回す役・目・網・数の差し込み。
   py -3 -X utf8 tools/look/cc_final/p133_bots_wave3.py"""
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
    if "bRayFree" in io.open(os.path.join(X, "XGearCCBot.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch("XGearCCBot.h", [
        ("\t\tbool bBeamOn = false;                   // ビームが繋がっている\n",
         "\t\tbool bBeamOn = false;                   // ビームが繋がっている\n"
         "\t\tbool bRayFree = false;                  // サテライトレイの終盤の 2 発目が撃てる（持ち主の HUD に出ている物）\n"),
        ("\tstruct FWallSeg { FVector2D A = FVector2D::ZeroVector, B = FVector2D::ZeroVector; float EndIn = 0.f; };",
         "\tstruct FWallSeg { FVector2D A = FVector2D::ZeroVector, B = FVector2D::ZeroVector; float EndIn = 0.f; bool bMine = false; };"),
        ("\t\tfloat NoiseYaw = 0.f, NoisePitch = 0.f;\n",
         "\t\tfloat NoiseYaw = 0.f, NoisePitch = 0.f;\n"
         "\t\tint32 IgnoreId = -1;                    // 分身と見なした的（強い bot・4 秒）\n"
         "\t\tfloat IgnoreT = 0.f;\n"
         "\t\tbool bIgnoreRolled = false;\n"
         "\t\t// スキル（押しかけの技・狙いの借り）。ロールが変わったら戻す\n"
         "\t\tfloat PQ = 0.f, PE = 0.f, PF = 0.f, PAlt = 0.f, GapT = 0.f;   // 押している残り秒・次の押しまでの間\n"
         "\t\tbool bHoldQ = false, bHoldE = false;\n"
         "\t\tint32 WallPhase = 0;\n"
         "\t\tfloat WallT = 0.f, WallCdT = 0.f;\n"
         "\t\tbool bWallVert = false, bWallAlt = false;\n"
         "\t\tFVector2D WallAt = FVector2D::ZeroVector;\n"
         "\t\tfloat StunHoldT = 0.f, StunCdT = 0.f;\n"
         "\t\tint32 RayPhase = 0, RayId = -1;\n"
         "\t\tfloat RayT = 0.f, FlyT = 0.f, FlyCdT = 0.f;\n"
         "\t\tint32 RoleSeen = -1;\n"
         "\t\t// ロールの乗り換え（回す役が数を入れる。SwapDeaths 0 = 乗り換えない）\n"
         "\t\tbool bSwapped = false;\n"
         "\t\tint32 DeathsAtSwap = 0, SwapDeaths = 3;\n"
         "\t\tfloat SwapDeficit = 60.f;\n"),
        ("\tint32 DigestN = 0, StuckLogged = 0;\n",
         "\tint32 DigestN = 0, StuckLogged = 0;\n"
         "\t// 計器（公平の証人）: 分身が見えていた機会・分身を狙って撃ったフレーム・分身と本物が同時に見えていた回・写しの欄の違い\n"
         "\tint64 EyeDecoySeen = 0, EyeDecoyShot = 0, EyeBoth = 0, EyeDiff = 0;\n"
         "\tFString EyeDiffWhat;\n"
         "\tint32 RoleSwaps = 0, RoleSwapCarried = 0;\n"),
    ])
    patch("XGearCCTuning.h", [
        ("\t\tconstexpr float RetreatBelowK = 0.35f, RetreatUntilK = 0.85f;",
         "\t\tconstexpr float SwapDeficit = 60.f;    // bot の乗り換え: この点差より負けていて\n"
         "\t\tconstexpr int32 SwapDeaths = 3;        // 前の乗り換え（か試合の頭）から、この回数 倒された（復帰の待ちの間・余っているロールへ・1 試合に 1 回）\n"
         "\t\tconstexpr float RetreatBelowK = 0.30f, RetreatUntilK = 0.85f;"),
    ])
    patch("XGearCCBotEye.cpp", [
        ("\tOut.bBeamOn = Me->Sk.BeamAlly.IsValid() || Me->Sk.BeamFoe.IsValid();\n",
         "\tOut.bBeamOn = Me->Sk.BeamAlly.IsValid() || Me->Sk.BeamFoe.IsValid();\n\tOut.bRayFree = C.Now < Me->Sk.RayFreeUntil;\n"),
        ("\t\tS.EndIn = Wl->EndTime - C.Now;\n", "\t\tS.EndIn = Wl->EndTime - C.Now;\n\t\tS.bMine = (int32(Wl->Team) == Team);\n"),
    ])
    patch("XGearCCBotNav.cpp", [
        ("\t\t\t// サブ拠点（中州）の輪 = 台座（r 3）と遮蔽（r 13）の間\n",
         "\t\t\t// 出撃点の節（名指し = 外側の出撃点の機体が、いちばん近い節へ真っすぐ向かって拠点の柱に当たり続けた）= 確かめた辺だけで道へ出る\n"
         "\t\t\tfor (const FXGearCCSpawn& Sp : B.Spawns)\n"
         "\t\t\t{\n"
         "\t\t\t\tfloat Zs = 0.f;\n"
         "\t\t\t\tif (!FloorAt(W, Sp.P, 6.f, Zs)) { continue; }\n"
         "\t\t\t\tint32 Node = FindNear(Sp.P, Zs, MergeM);\n"
         "\t\t\t\tif (Node < 0) { Node = AddNode(Sp.P, Zs, 0, 0); }\n"
         "\t\t\t\tRing.AddUnique(Node);\n"
         "\t\t\t}\n"
         "\t\t\t// サブ拠点（中州）の輪 = 台座（r 3）と遮蔽（r 13）の間\n"),
    ])
    patch("XGearCCBots.cpp", [
        ("static int32 GXGearCCBotFreeze = -1;\n",
         "static int32 GXGearCCBotSwap = 1;\n"
         "static FAutoConsoleVariableRef CVarXGearCCBotSwap(TEXT(\"xgear.CCBotSwap\"), GXGearCCBotSwap,\n"
         "\tTEXT(\"CC bot のロールの乗り換え: 1 = 決まりどおり（60 P 以上負け・3 回倒された・復帰の待ちの間・余っているロール・1 試合に 1 回 = 既定）/ 0 = 乗り換えない / 2 = 台本（1 回倒されたら乗り換える = 持ち越しの証人を起こす）\"));\n"
         "static int32 GXGearCCBotFreeze = -1;\n"),
        ("\t\tB.EyeT = float(Slot) * 0.0125f;\n",
         "\t\tB.EyeT = float(Slot) * 0.0125f;\n"
         "\t\tB.Mem.SwapDeaths = (GXGearCCBotSwap == 0) ? 0 : ((GXGearCCBotSwap == 2) ? 1 : Bot::SwapDeaths);\n"
         "\t\tB.Mem.SwapDeficit = (GXGearCCBotSwap == 2) ? -100000.f : Bot::SwapDeficit;\n"),
        ("\t\tXGearCCBotEye::FillFoes(C, P, B.Mem.bAimInit ? B.Mem.AimYawDeg : P->MapYawDeg(), bTrace, B.View.Foes);\n",
         "\t\tXGearCCBotEye::FillFoes(C, P, B.Mem.bAimInit ? B.Mem.AimYawDeg : P->MapYawDeg(), bTrace, B.View.Foes);\n"
         "\t\tif (bTrace)\n"
         "\t\t{\n"
         "\t\t\t// 計器（公平の証人・頭へは渡さない）: 見えている分身の数・本物と同時に見えていれば写しの欄を比べる・分身を狙って撃っているか\n"
         "\t\t\tfor (const FFoe& F : B.View.Foes)\n"
         "\t\t\t{\n"
         "\t\t\t\tint32 OfId = -1;\n"
         "\t\t\t\tif (!F.bLos || !XGearCCBotEye::IsDecoyId(W, F.Id, &OfId)) { continue; }\n"
         "\t\t\t\t++EyeDecoySeen;\n"
         "\t\t\t\tif (B.Cmd.bFire && B.Mem.TargetId == F.Id) { ++EyeDecoyShot; }\n"
         "\t\t\t\tif (const FFoe* Real = B.View.Foes.FindByPredicate([OfId](const FFoe& X) { return X.Id == OfId; }))\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\t++EyeBoth;\n"
         "\t\t\t\t\tFString What;\n"
         "\t\t\t\t\tconst int32 Nd = XGearCCBotEye::CompareDecoyViews(F, *Real, &What);\n"
         "\t\t\t\t\tif (Nd > 0) { EyeDiff += Nd; if (EyeDiffWhat.IsEmpty()) { EyeDiffWhat = What; } }\n"
         "\t\t\t\t}\n"
         "\t\t\t}\n"
         "\t\t}\n"),
        ("\t\tif (B.Mem.StuckN != Stuck0 && StuckLogged < 40)\n",
         "\t\tif (B.Cmd.WantRole >= 0)\n"
         "\t\t{\n"
         "\t\t\t// 🔴 bot のロールの乗り換え = 人と同じ口（AssignRole）を通す → 再使用の持ち越し・奥の手 0（docs/78 §5l-1）が bot でも守られる\n"
         "\t\t\tauto CdSum = [&C](const FXGearCCSkillState& K)\n"
         "\t\t\t{\n"
         "\t\t\t\tfloat S = 0.f;\n"
         "\t\t\t\tfor (const float T : { K.BreakReadyAt, K.CanopyReadyAt, K.ScanReadyAt, K.DroneReadyAt, K.CloneReadyAt, K.PulseReadyAt }) { S += FMath::Max(0.f, T - C.Now); }\n"
         "\t\t\t\treturn S;\n"
         "\t\t\t};\n"
         "\t\t\tconst float S0 = CdSum(P->Sk), U0 = P->Sk.Ult;\n"
         "\t\t\tconst int32 R0 = FMath::Clamp(P->RoleIdx, 0, RoleCount() - 1), R1 = FMath::Clamp(B.Cmd.WantRole, 0, RoleCount() - 1);\n"
         "\t\t\tAXGearCCGameMode* GMr = AXGearCCGameMode::Get(W);\n"
         "\t\t\tconst bool bOk = GMr && GMr->AssignRole(P, R1, TEXT(\"bot の乗り換え\"), false);\n"
         "\t\t\tconst float S1 = CdSum(P->Sk);\n"
         "\t\t\tconst bool bWit = S0 > 0.5f;\n"
         "\t\t\tconst bool bCarried = bOk && bWit && FMath::Abs(S1 - S0) < 0.2f;\n"
         "\t\t\tif (bOk) { ++RoleSwaps; if (bCarried) { ++RoleSwapCarried; } }\n"
         "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-ROLE] t=%.2f %s: %s → %s %s ｜ 再使用の残りの合計 %.1f 秒 → %.1f 秒（%s）・奥の手 %.0f → %.0f ｜ 点 %.0f 対 %.0f・倒された %d 回\"),\n"
         "\t\t\t       GS->Elapsed(), *P->NameTag, Roles[R0].Name, Roles[R1].Name, bOk ? TEXT(\"認められた\") : TEXT(\"退けられた\"), S0, S1,\n"
         "\t\t\t       !bWit ? TEXT(\"再使用が残っていなかった = 証人にならない\") : (bCarried ? TEXT(\"持ち越した\") : TEXT(\"🔴 持ち越さなかった\")), U0, P->Sk.Ult,\n"
         "\t\t\t       B.View.W.ScoreMine, B.View.W.ScoreFoe, B.View.Me.Deaths);\n"
         "\t\t}\n"
         "\t\tif (B.Mem.StuckN != Stuck0 && StuckLogged < 40)\n"),
        ("\t\tRows += FString::Printf(TEXT(\" bot=%s,%d,%d,%d,%d,%d,%.0f,%.0f,%.0f,%d,%.1f,%.1f,%.0f,%d,%d,%.0f/%.0f/%.0f/%.0f/%.0f/%.0f/%.0f\"),",
         "\t\tRows += FString::Printf(TEXT(\" bot=%s,%d,%d,%d,%d,%d,%.0f,%.0f,%.0f,%d,%.1f,%.1f,%.0f,%d,%d,%.0f/%.0f/%.0f/%.0f/%.0f/%.0f/%.0f,%d,%d,%d,%d\"),"),
        ("\t\t                        B.Mem.ObjSec[0], B.Mem.ObjSec[1], B.Mem.ObjSec[2], B.Mem.ObjSec[3], B.Mem.ObjSec[4], B.Mem.ObjSec[5], B.Mem.ObjSec[6]);\n",
         "\t\t                        B.Mem.ObjSec[0], B.Mem.ObjSec[1], B.Mem.ObjSec[2], B.Mem.ObjSec[3], B.Mem.ObjSec[4], B.Mem.ObjSec[5], B.Mem.ObjSec[6],\n"
         "\t\t                        (P->RoleIdx == 0 && P->Move) ? P->Move->DashStarts : int32(P->NetSkill.UseQ), int32(P->NetSkill.UseE), int32(P->NetSkill.UseF), P->Move ? P->Move->FlyStarts : 0);\n"),
        ("\tconst int32 La = (GXGearCCBotLevelA >= 0) ? GXGearCCBotLevelA : GXGearCCBotLevel, Lb = (GXGearCCBotLevelB >= 0) ? GXGearCCBotLevelB : GXGearCCBotLevel;\n\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MATCH] 結果",
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-EYE] 公平の計器: 分身が見えていた機会 %lld・分身を狙って撃った %lld・分身と本物が同時に見えていた %lld・写しの欄の違い %lld%s%s ｜ 比べた欄 = ロール・HP の上限・陰性対照の旗 / 除いた欄 = 位置・向き・速度・番号・見通し・印・撃った時刻・帯・HP（行動で変わる）｜ 陰性対照 xgear.CCBotCheat %d\"),\n"
         "\t       EyeDecoySeen, EyeDecoyShot, EyeBoth, EyeDiff, EyeDiffWhat.IsEmpty() ? TEXT(\"\") : TEXT(\" =\"), *EyeDiffWhat, GXGearCCBotCheat);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOT-ROLE] 試合の終わり: bot の乗り換え %d 回・うち再使用が残っていて持ち越した %d 回・修理点で戻した HP %.0f\"), RoleSwaps, RoleSwapCarried, Rules->RepairHealed);\n"
         "\tconst int32 La = (GXGearCCBotLevelA >= 0) ? GXGearCCBotLevelA : GXGearCCBotLevel, Lb = (GXGearCCBotLevelB >= 0) ? GXGearCCBotLevelB : GXGearCCBotLevel;\n\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-MATCH] 結果"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
