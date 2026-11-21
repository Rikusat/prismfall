# -*- coding: utf-8 -*-
"""p161 — 監査 段 6 c / d（net_audit_stage6cd.md）の直し。
   B-1: 状態の効果が、見通しの無い敵の上にも出る → 敵の分だけ、頭上の印と同じ条件（印つき or 船体の箱の中の点への見通し）を掛ける。
        切り替え xgear.CCVfxFoeLos（1 = 既定 = 条件を掛ける / 0 = 前の作り = 陰性対照）。
        計器 [CC-VFX-LOS] = 敵に出した状態の効果のうち「見通しが在った」数・「船体の点が全部塞がれていた」数（0 であるべき）。
   C-3: 区画の効果は種類 1〜3 だけ（4 = レイの前触れ・5 = 衝撃の輪には出さない）。
   C-5: [CC-VFX] の「ほか」を 状態・区画・スキルの光 に分ける。
   C-8: 消えた機体の鍵を掃除する。C-2: 注の直し。
   py -3 -X utf8 tools/look/cc_final/p161_audit6cd_fixes.py"""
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


def main():
    jobs = []
    p, crlf, s = load("XGearCCCombatView.cpp")
    n = "CombatView.cpp"
    if "GXGearCCVfxFoeLos" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "void AXGearCCCombatView::Tick(float DeltaSeconds)\n{\n",
            "static int32 GXGearCCVfxFoeLos = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCVfxFoeLos(TEXT(\"xgear.CCVfxFoeLos\"), GXGearCCVfxFoeLos,\n"
            "\tTEXT(\"CC: 敵の機体の上の状態の効果に、頭上の印と同じ条件（印つき or 船体の点への見通し）を掛ける（1 = 既定 / 0 = 前の作り = 条件なし = 監査 段 6 c B-1 の陰性対照）\"));\n\n"
            "void AXGearCCCombatView::Tick(float DeltaSeconds)\n{\n", n)
    s = rep(s, "\t\t\tfloat& Nx = VfxStatusNext.FindOrAdd(Pv);\n\t\t\tif (Tn < Nx) { continue; }\n\t\t\tNx = Tn + 0.4f;\n",
            "\t\t\tfloat& Nx = VfxStatusNext.FindOrAdd(Pv);\n\t\t\tif (Tn < Nx) { continue; }\n\t\t\tNx = Tn + 0.4f;\n"
            "\t\t\tif (Pv->Team != Ltv)\n"
            "\t\t\t{\n"
            "\t\t\t\t// 🔴 監査 段 6 c B-1: 敵 = 頭上の印と同じ条件（印つき or カメラから船体の箱の中の点が見える）。見通しの無い敵の上に効果を出すと、壁越しに位置と状態が分かる\n"
            "\t\t\t\tbool bSeen = false;\n"
            "\t\t\t\tconst AXGearCCTeamState* Tsv = AXGearCCTeamState::Get(Wv, Ltv);\n"
            "\t\t\t\tconst AXGearCCGameState* Gsv = AXGearCCGameState::Get(Wv);\n"
            "\t\t\t\tif (Tsv && Gsv && Tsv->IsMarked(Pv, Gsv->Now())) { bSeen = true; }\n"
            "\t\t\t\tif (!bSeen)\n"
            "\t\t\t\t{\n"
            "\t\t\t\t\tFVector CamPv = FVector::ZeroVector; FRotator CamRv = FRotator::ZeroRotator;\n"
            "\t\t\t\t\tif (APlayerController* PCv = Wv->GetFirstPlayerController()) { PCv->GetPlayerViewPoint(CamPv, CamRv); }\n"
            "\t\t\t\t\tFCollisionObjectQueryParams ObjV;\n"
            "\t\t\t\t\tObjV.AddObjectTypesToQuery(ECC_WorldStatic);\n"
            "\t\t\t\t\tconst FCollisionQueryParams Qv(SCENE_QUERY_STAT(XGearCCVfxLos), false);\n"
            "\t\t\t\t\tFHitResult Hv;\n"
            "\t\t\t\t\tconst float TopZ = Pv->Hull ? FMath::Max(4.f, float(Pv->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;\n"
            "\t\t\t\t\tfor (const float Zo : { 60.f, 0.f, TopZ })\n"
            "\t\t\t\t\t{\n"
            "\t\t\t\t\t\tif (!Wv->LineTraceSingleByObjectType(Hv, CamPv, Pv->GetActorLocation() + FVector(0.f, 0.f, Zo), ObjV, Qv)) { bSeen = true; break; }\n"
            "\t\t\t\t\t}\n"
            "\t\t\t\t}\n"
            "\t\t\t\tif (bSeen) { ++VfxFoeSeenN; } else { ++VfxFoeHiddenN; }\n"
            "\t\t\t\tif (!bSeen && GXGearCCVfxFoeLos != 0) { ++VfxFoeSkippedN; continue; }\n"
            "\t\t\t\tif (!bSeen) { ++VfxFoeHiddenShownN; }\n"
            "\t\t\t}\n", n)
    s = rep(s, "\t\t\t\tif (VfxSeenFields.Contains(Key) || GSf->Now() >= Fd.EndTime) { continue; }\n",
            "\t\t\t\tif (Fd.Kind < 1 || Fd.Kind > 3) { continue; }   // 監査 段 6 c C-3: 効果は 回復・アンカー・天蓋 だけ（4 = レイの前触れ・5 = 衝撃の輪には出さない）\n"
            "\t\t\t\tif (VfxSeenFields.Contains(Key) || GSf->Now() >= Fd.EndTime) { continue; }\n", n)
    s = rep(s, "\t\tif (const AXGearCCGameState* GSf = AXGearCCGameState::Get(Wv))\n\t\t{\n\t\t\tfor (const FXGearCCField& Fd : GSf->Fields)\n",
            "\t\tif (Tn - VfxLosLogT >= 10.f)\n"
            "\t\t{\n"
            "\t\t\tVfxLosLogT = Tn;\n"
            "\t\t\tfor (auto Itk = VfxStatusNext.CreateIterator(); Itk; ++Itk) { if (!Itk.Key().IsValid()) { Itk.RemoveCurrent(); } }   // 監査 段 6 c C-8: 消えた機体の鍵を掃除\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX-LOS] 敵の状態の効果（xgear.CCVfxFoeLos %d）: 出す機会 = 見通しが在った %d・船体の点が全部塞がれていた %d ｜ 塞がれていたのに出した %d（0 であるべき）・見送った %d\"),\n"
            "\t\t\t       GXGearCCVfxFoeLos, VfxFoeSeenN, VfxFoeHiddenN, VfxFoeHiddenShownN, VfxFoeSkippedN);\n"
            "\t\t}\n"
            "\t\tif (const AXGearCCGameState* GSf = AXGearCCGameState::Get(Wv))\n\t\t{\n\t\t\tfor (const FXGearCCField& Fd : GSf->Fields)\n", n)
    if "Components/BoxComponent.h" not in s:
        s = rep(s, "#include \"XGearCCVfx.h\"   // 🔴 段 6 c: Niagara の効果の層\n", "#include \"XGearCCVfx.h\"   // 🔴 段 6 c: Niagara の効果の層\n#include \"Components/BoxComponent.h\"\n", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCCombatView.h")
    s = rep(s, "\tTSet<uint32> VfxSeenFields;\n",
            "\tTSet<uint32> VfxSeenFields;\n"
            "\tint32 VfxFoeSeenN = 0, VfxFoeHiddenN = 0, VfxFoeHiddenShownN = 0, VfxFoeSkippedN = 0;   // 監査 段 6 c B-1 の計器\n"
            "\tfloat VfxLosLogT = -99.f;\n", "CombatView.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCVfx.cpp")
    n = "Vfx.cpp"
    s = rep(s, "\tint32 NSpawn[4] = { 0, 0, 0, 0 };      // 砲口・当たり・撃破・ほか\n", "\tint32 NSpawn[6] = { 0, 0, 0, 0, 0, 0 };      // 砲口・当たり・撃破・状態・区画・スキルの光（監査 段 6 c C-5: 分けて数える）\n", n)
    s = rep(s, "\t\t++NSpawn[FMath::Clamp(Kind, 0, 3)];\n", "\t\t++NSpawn[FMath::Clamp(Kind, 0, 5)];\n", n)
    s = rep(s, "\tSpawn(W, Load(P, TEXT(\"\")), Pos + FVector(0.f, 0.f, 80.f), FRotator(90.f, 0.f, 0.f), FMath::Clamp(RadiusM / 14.f, 0.4f, 1.6f), 3);\n",
            "\tSpawn(W, Load(P, TEXT(\"\")), Pos + FVector(0.f, 0.f, 80.f), FRotator(90.f, 0.f, 0.f), FMath::Clamp(RadiusM / 14.f, 0.4f, 1.6f), 4);\n", n)
    s = rep(s, "\tSpawn(W, Load(GameP(TEXT(\"Cast\"), Team, LocalTeam), TEXT(\"\")), Pos, FRotator(90.f, 0.f, 0.f), 1.f, 3);\n",
            "\tSpawn(W, Load(GameP(TEXT(\"Cast\"), Team, LocalTeam), TEXT(\"\")), Pos, FRotator(90.f, 0.f, 0.f), 1.f, 5);\n", n)
    s = rep(s, "TEXT(\"[CC-VFX] 出した: 砲口 %d・当たり %d・撃破 %d・ほか %d ｜", "TEXT(\"[CC-VFX] 出した: 砲口 %d・当たり %d・撃破 %d・状態 %d・区画 %d・スキルの光 %d ｜", n)
    s = rep(s, "\t       NSpawn[0], NSpawn[1], NSpawn[2], NSpawn[3], NNull,", "\t       NSpawn[0], NSpawn[1], NSpawn[2], NSpawn[3], NSpawn[4], NSpawn[5], NNull,", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCPawn.cpp")
    s = rep(s, "\t// 🔴 段 6 c（docs/92 §6.3）: 倒れた = 砕ける（見えだけ・試合が始まった後・影分身も本物と同じ見え = 敵に見分けの手掛かりを渡さない）\n",
            "\t// 🔴 段 6 c（docs/92 §6.3）: 倒れた = 砕ける（見えだけ・試合が始まった後）。影分身はここを通らない（割れても消えても Destroy = 監査 段 6 c C-2。割れた事は撃破の列で元から分かる）\n", "Pawn.cpp")
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
