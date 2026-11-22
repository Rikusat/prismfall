# -*- coding: utf-8 -*-
"""p196 — docs/93 P1（VFX）の撮るリグ = 框のリグ（xgear.CCRig 8）の状態の中から、製品の道を起こす。
   ・xgear.CCVfxDo place / killfoe / killally / volley / volleyfoe（コンソールの命令・出荷の版では閉じる = ECVF_Cheat）
       place = 敵と味方の本物の機体（bot の機体）を自機の前に置く（倒れていたら起こす）
       kill* = 製品と同じ道で倒す（SetDead → OnRep_Dead → XGearCCVfx::KillPawn）
       volley* = 製品と同じ道で撃つ（AXGearCCCombatView::AddShot = 砲口の光 + 見せ弾。主射撃 5 種を 1 発ずつ）
   ・xgear.CCFrameABSettleOnce <秒> = その状態だけの「切り替えてから撮るまでの待ち」（起こしてから何秒後の枚か）
   ・xgear.CCFxP1 = P1 の効果のビット（1 倒れる絵 / 2 弾の筋 / 4 機体の色分け / 8 スキル）。この版では口だけ（既定 0 = 前と同じ）
   py -3 -X utf8 tools/look/cc_final/p196_vfx_rig.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs, tail=""):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        if tail:
            s = s.rstrip("\n") + "\n" + tail
        jobs.append((p, crlf, s))

    cpp("XGearCCCfg.h", [("\tint32 FxLook();", "\tint32 FxP1();                       // docs/93 P1: 効果のビット（xgear.CCFxP1・1 倒れる絵 / 2 弾の筋 / 4 機体の色分け / 8 スキル）\n\tint32 FxLook();")])
    cpp("XGearCCCfg.cpp", [], tail=(
        "\n// docs/93 P1（VFX・Ric 2026-11-22）: 効果のビット。0 = P1 の前の見え\n"
        "static int32 GXGearCCFxP1 = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCFxP1(TEXT(\"xgear.CCFxP1\"), GXGearCCFxP1,\n"
        "\tTEXT(\"CC docs/93 P1: 効果のビット 1 = 倒れる絵 / 2 = 弾の筋 / 4 = 機体の色分け / 8 = スキルごとの効果。0 = P1 の前の見え（xgear.CCFxLook 2 のときだけ効く）\"));\n"
        "namespace XGearCCCfg\n{\nint32 FxP1() { return GXGearCCFxP1; }\n}\n"))
    cpp("XGearCCGameMode.h", [
        ("\tvoid RunAbCmds(bool bA, int32 BState = 0);",
         "\tvoid VfxDo(const FString& What);   // docs/93 P1: 撮るリグ（xgear.CCVfxDo）= 製品の道で倒す・撃つ\n\tvoid RunAbCmds(bool bA, int32 BState = 0);"),
    ])
    cpp("XGearCCGameMode.cpp", [
        ("static int32 GXGearCCFlowRigBot = 0;\n",
         "// ════ docs/93 P1（VFX）の撮るリグ: 框のリグの状態の命令の中から、製品の道（倒れる・撃つ）を起こす ════\n"
         "static float GXGearCCFrameABSettleOnce = -1.f;\n"
         "static FAutoConsoleVariableRef CVarXGearCCFrameABSettleOnce(TEXT(\"xgear.CCFrameABSettleOnce\"), GXGearCCFrameABSettleOnce,\n"
         "\tTEXT(\"CC 框の A/B: その状態だけの、切り替えてから撮るまでの待ち（秒）。状態の命令の中に書く（次の状態へ移ると −1 = xgear.CCFrameABSettle へ戻る）\"));\n"
         "static FAutoConsoleCommandWithWorldAndArgs CmdXGearCCVfxDo(TEXT(\"xgear.CCVfxDo\"),\n"
         "\tTEXT(\"CC docs/93 P1 の撮るリグ: place（敵と味方の機体を自機の前に置く・起こす）/ killfoe / killally（製品の道で倒す）/ volley / volleyfoe（製品の道で主射撃 5 種を 1 発ずつ）\"),\n"
         "\tFConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* W)\n"
         "\t{\n"
         "\t\tif (AXGearCCGameMode* GM = AXGearCCGameMode::Get(W)) { GM->VfxDo(Args.Num() > 0 ? Args[0] : FString()); }\n"
         "\t}), ECVF_Cheat);\n"
         "static int32 GXGearCCFlowRigBot = 0;\n"),
        ("void AXGearCCGameMode::RunAbCmds(bool bA, int32 BState)\n{\n",
         "void AXGearCCGameMode::VfxDo(const FString& What)\n"
         "{\n"
         "\tAXGearCCPawn* Me = PlayerPawn();\n"
         "\tif (!Me) { return; }\n"
         "\tAXGearCCPawn* Foe = nullptr; AXGearCCPawn* Ally = nullptr;\n"
         "\tfor (AXGearCCPawn* D : Dummies)\n"
         "\t{\n"
         "\t\tif (!D || D->bIsDecoy) { continue; }\n"
         "\t\tif (D->Team != Me->Team) { if (!Foe) { Foe = D; } } else if (!Ally) { Ally = D; }\n"
         "\t}\n"
         "\tconst FVector Fw = Me->GetActorForwardVector(), Rt = Me->GetActorRightVector(), Up = FVector::UpVector;\n"
         "\tauto Put = [&](AXGearCCPawn* D, float FwdM, float RightM)\n"
         "\t{\n"
         "\t\tif (!D) { return; }\n"
         "\t\tif (D->bDead) { D->SetDead(false); }\n"
         "\t\tD->bRigDriven = true;\n"
         "\t\tD->SetDrive(0.f, 0.f, true);\n"
         "\t\tif (D->Move) { D->Move->StopNow(); }\n"
         "\t\tD->SetActorLocationAndRotation(Me->GetActorLocation() + Fw * (FwdM * M2Cm) + Rt * (RightM * M2Cm), FRotator(0.f, Me->GetActorRotation().Yaw + 180.f, 0.f), false, nullptr, ETeleportType::TeleportPhysics);\n"
         "\t};\n"
         "\tAXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld());\n"
         "\tif (What == TEXT(\"place\")) { Put(Foe, 18.f, -3.5f); Put(Ally, 18.f, 5.f); }\n"
         "\telse if (What == TEXT(\"killfoe\")) { if (Foe && !Foe->bDead) { Foe->SetDead(true); } }\n"
         "\telse if (What == TEXT(\"killally\")) { if (Ally && !Ally->bDead) { Ally->SetDead(true); } }\n"
         "\telse if (What == TEXT(\"volley\") && CV && Foe)\n"
         "\t{\n"
         "\t\t// 自機から敵へ: 主射撃 5 種を 1 発ずつ（高さを少しずつ変える = 枚で 5 本が分かれて見える）\n"
         "\t\tfor (int32 w = 0; w < 5; ++w)\n"
         "\t\t{\n"
         "\t\t\tconst FVector O = Me->GetActorLocation() + Fw * 260.f + Rt * (float(w - 2) * 90.f) + Up * 70.f;\n"
         "\t\t\tconst FVector T = Foe->GetActorLocation() + Rt * (float(w - 2) * 60.f) + Up * 40.f;\n"
         "\t\t\tCV->AddShot(Me, O, (T - O).GetSafeNormal(), w);\n"
         "\t\t}\n"
         "\t}\n"
         "\telse if (What == TEXT(\"volleyfoe\") && CV && Foe)\n"
         "\t{\n"
         "\t\t// 敵から自機の右の脇へ: 画面を斜めに横切る敵の弾（色の見分け）\n"
         "\t\tfor (int32 w = 0; w < 5; ++w)\n"
         "\t\t{\n"
         "\t\t\tconst FVector O = Foe->GetActorLocation() - Fw * 260.f + Up * (60.f + float(w) * 35.f);\n"
         "\t\t\tconst FVector T = Me->GetActorLocation() + Rt * (500.f + float(w) * 60.f) + Up * (80.f + float(w) * 35.f);\n"
         "\t\t\tCV->AddShot(Foe, O, (T - O).GetSafeNormal(), w);\n"
         "\t\t}\n"
         "\t}\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] リグ xgear.CCVfxDo %s ｜ 敵 %s（倒れている %d）・味方 %s（倒れている %d）・xgear.CCFxP1 %d\"), *What,\n"
         "\t       Foe ? *Foe->GetName() : TEXT(\"無し\"), Foe && Foe->bDead ? 1 : 0, Ally ? *Ally->GetName() : TEXT(\"無し\"), Ally && Ally->bDead ? 1 : 0, XGearCCCfg::FxP1());\n"
         "}\n\n"
         "void AXGearCCGameMode::RunAbCmds(bool bA, int32 BState)\n{\n"
         "\tGXGearCCFrameABSettleOnce = -1.f;   // docs/93 P1: 状態ごとの待ちは、その状態の命令が書く\n"),
        ("\t\tif (RigT >= (bAB && FrameAbIdx > 0 ? GXGearCCFrameABSettle : SettleSec))",
         "\t\tif (RigT >= (bAB && FrameAbIdx > 0 ? (GXGearCCFrameABSettleOnce >= 0.f ? GXGearCCFrameABSettleOnce : GXGearCCFrameABSettle) : SettleSec))"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
