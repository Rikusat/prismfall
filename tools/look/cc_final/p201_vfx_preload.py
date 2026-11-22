# -*- coding: utf-8 -*-
"""p201 — docs/93 P1: 効果の資産の先読み（最初の 1 回の引っかかりと、既定の材で写るのを消す）。
   名指し（r1b・r1c の近くの枚）: 最初の撃破だけ、残骸が茶色（既定の材）で遠くへ飛んでいて、写しも出ない
     = 効果の資産（Niagara の系・材）を「初めて使う瞬間」に読んでいる = その 1 フレームが長くなる（0.14 秒の写しが 1 フレームで終わる）+ 材の用意が間に合わない。
     前からの効果（砲口・当たり・撃破）も同じ作りだった = 試合で最初に撃った・当てた・倒した瞬間に引っかかる。
   直し: 見せ弾の器の最初の Tick で、効果の系を全部読む（XGearCCVfx::Preload）+ 残骸と写しの材を、カメラの前に見えない大きさで 1 秒描く。
   見えだけ（xgear.CCFxLook 2 のときだけ）。py -3 -X utf8 tools/look/cc_final/p201_vfx_preload.py"""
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

    def cpp(name, pairs):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    cpp("XGearCCVfx.h", [
        ("\tvoid NoteWreck(bool bFloor, int32 NChunks, bool bGhost);",
         "\tint32 Preload(class UWorld* W);   // docs/93 P1: 効果の系を全部読む（最初に使う瞬間の引っかかりを消す）。返り = 読めた数\n"
         "\tvoid NoteWreck(bool bFloor, int32 NChunks, bool bGhost);"),
    ])
    cpp("XGearCCVfx.cpp", [
        ("void NoteWreck(bool bFloor, int32 NChunks, bool bGhost)\n{\n",
         "int32 Preload(UWorld* W)\n"
         "{\n"
         "\tif (!On(W)) { return 0; }\n"
         "\tconst double T0 = FPlatformTime::Seconds();\n"
         "\tint32 N = 0, NMiss0 = NMissing;\n"
         "\tstatic const TCHAR* Team2[] = { TEXT(\"Muzzle_Pulse\"), TEXT(\"Muzzle_Heavy\"), TEXT(\"Muzzle_Needle\"), TEXT(\"Muzzle_Dart\"), TEXT(\"Muzzle_Arc\"),\n"
         "\t                                TEXT(\"Hit_Pulse\"), TEXT(\"Hit_Heavy\"), TEXT(\"Hit_Needle\"), TEXT(\"Hit_Dart\"), TEXT(\"Hit_Arc\"),\n"
         "\t                                TEXT(\"Kill\"), TEXT(\"Kill2\"), TEXT(\"Field_Canopy\"), TEXT(\"Cast\"),\n"
         "\t                                TEXT(\"Tracer_Pulse\"), TEXT(\"Tracer_Heavy\"), TEXT(\"Tracer_Needle\"), TEXT(\"Tracer_Arc\") };\n"
         "\tfor (const TCHAR* Nm : Team2) { for (int32 t = 0; t < 2; ++t) { if (Load(GameP(Nm, t, 0), TEXT(\"\"))) { ++N; } } }\n"
         "\tstatic const TCHAR* Neutral[] = { TEXT(\"Status_Stun\"), TEXT(\"Status_Slow\"), TEXT(\"Status_Seal\"), TEXT(\"Status_Break\"), TEXT(\"Field_Heal\"), TEXT(\"Field_Anchor\") };\n"
         "\tfor (const TCHAR* Nm : Neutral) { if (Load(FString::Printf(TEXT(\"/Game/XGear/VFX/NS_CC_%s_N.NS_CC_%s_N\"), Nm, Nm), TEXT(\"\"))) { ++N; } }\n"
         "\tPushTeamColors(W);\n"
         "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 先読み: 効果の系 %d 個を読んだ（無い %d 種）・%.0f ms\"), N, NMissing - NMiss0, (FPlatformTime::Seconds() - T0) * 1000.0);\n"
         "\treturn N;\n"
         "}\n\n"
         "void NoteWreck(bool bFloor, int32 NChunks, bool bGhost)\n{\n"),
    ])
    cpp("XGearCCCombatView.cpp", [
        ("\tif (!bWreckLoaded && XGearCCVfx::On(W)) { LoadWreckAssets(); }\n",
         "\tif (!bWreckLoaded && XGearCCVfx::On(W))\n"
         "\t{\n"
         "\t\t// docs/93 P1（p201）: 先読み = 効果の系 + 残骸と写しの材。材は、カメラの前に見えない大きさで 1 秒描いて用意させる\n"
         "\t\tXGearCCVfx::Preload(W);\n"
         "\t\tLoadWreckAssets();\n"
         "\t\tFVector Cp = FVector::ZeroVector; FRotator Cr = FRotator::ZeroRotator;\n"
         "\t\tif (APlayerController* PCw = W->GetFirstPlayerController()) { PCw->GetPlayerViewPoint(Cp, Cr); }\n"
         "\t\tconst FVector At = Cp + Cr.Vector() * 600.f;\n"
         "\t\tUMaterialInterface* Wm[4] = { WreckMatA.Get(), WreckMatF.Get(), GhostMat.Get(), GhostMatF.Get() };\n"
         "\t\tfor (int32 k = 0; k < 4 && WreckMesh; ++k)\n"
         "\t\t{\n"
         "\t\t\tint32 Ci = -1;\n"
         "\t\t\tUStaticMeshComponent* C = Wm[k] ? TakeComp(ChunkPool, Ci, 28) : nullptr;\n"
         "\t\t\tif (!C) { continue; }\n"
         "\t\t\tC->SetStaticMesh(WreckMesh);\n"
         "\t\t\tC->SetMaterial(0, Wm[k]);\n"
         "\t\t\tFChunk Ck; Ck.Comp = Ci; Ck.Pos = At + FVector(0.f, 0.f, float(k) * 2.f); Ck.Scale = 0.002f; Ck.Life = 1.0f; Ck.bRest = true;\n"
         "\t\t\tC->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);\n"
         "\t\t\tC->SetWorldScale3D(FVector(Ck.Scale));\n"
         "\t\t\tC->SetVisibility(true);\n"
         "\t\t\tChunks.Add(Ck);\n"
         "\t\t}\n"
         "\t}\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    # 撮る道具: 弾の筋の場面を足す（試合の距離 18 m では 0.105 秒で着く = 0.03・0.06 秒で撮る）
    import io
    q = os.path.join(REPO, "tools", "look", "beta", "vfx", "run_vfx.py")
    s = io.open(q, encoding="utf-8").read()
    a = '("vo005", "xgear.CCVfxDo volley", 0.05), ("vo012", "xgear.CCVfxDo volley", 0.12), ("vf008", "xgear.CCVfxDo volleyfoe", 0.08)]'
    s = rep(s, a, '("vo003", "xgear.CCVfxDo volley", 0.03), ("vo006", "xgear.CCVfxDo volley", 0.06), ("vo012", "xgear.CCVfxDo volley", 0.12),\n'
                  '          ("vf004", "xgear.CCVfxDo volleyfoe", 0.04), ("vf008", "xgear.CCVfxDo volleyfoe", 0.08)]', "run_vfx.py")
    io.open(q, "w", encoding="utf-8", newline="\n").write(s)
    print("ok run_vfx.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
