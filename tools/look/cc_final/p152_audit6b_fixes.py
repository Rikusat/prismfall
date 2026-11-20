# -*- coding: utf-8 -*-
"""p152 — 監査 段 6 b（net_audit_stage6b.md）の直し。
   A-1: 敵の印の見通しの「高い点」が船体の上の空中（+2.0 m）だった = 全身が隠れた敵にも印が付く。
        → 船体の箱の中の 2 点（中心・上端の少し下）へ引く。切り替え xgear.CCHudLosHi（1 = 既定 = 船体の中 / 2 = 前の作り +2.0 m = 陰性対照 / 0 = 低い点だけ）。
        計器 = 「空中の点だけが通った（船体の中の点は全部塞がれている）」回数 = 前の作りで > 0・直した後は印に使わない。塞いだ物の名前も出す（名指し）。
   C-4: Net.h の注（破甲は当たるたびに書く）。
   C-6: 試しの口 = 区切りの枚（s_）は xgear.CCShotPair か CCShotEvent のときだけ・cvar は撮る前の値へ戻す。
   py -3 -X utf8 tools/look/cc_final/p152_audit6b_fixes.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:90]))
    return s.replace(a, b)


def main():
    jobs = []
    # ---- HUD.cpp ----
    p, crlf, s = load("XGearCCHUD.cpp")
    if "GXGearCCHudLosHi" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "static int32 GXGearCCHud = 1;\n",
            "static int32 GXGearCCHudLosHi = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCHudLosHi(TEXT(\"xgear.CCHudLosHi\"), GXGearCCHudLosHi,\n"
            "\tTEXT(\"CC: 敵の印の見通しの 2 本目（新しい見えだけ）: 1 = 既定 = 船体の箱の中の点（中心・上端の少し下）/ 2 = 前の作り = 機体の +2.0 m の空中（監査 段 6 b A-1 の陰性対照）/ 0 = 低い点だけ\"));\n"
            "static int32 GXGearCCHud = 1;\n", "HUD.cpp")
    s = rep(s,
            "\t\t\t\t\t\tconst bool bLosHi = bV2 && !bLosLo && !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 200.f), ObjW, Qv);\n"
            "\t\t\t\t\t\tif (!bLosLo && !bLosHi) { continue; }\n"
            "\t\t\t\t\t\tif (bLosHi) { ++LookLosHiN; }\n",
            "\t\t\t\t\t\t// 🔴 監査 段 6 b A-1: 2 本目は船体の箱の中の点へ（中心・上端の少し下）。+2.0 m の空中は船体の外 = 全身が隠れた敵にも印が付いた\n"
            "\t\t\t\t\t\tbool bLosHi = false;\n"
            "\t\t\t\t\t\tif (bV2 && !bLosLo && GXGearCCHudLosHi != 0)\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tconst FHitResult HvLo = Hv;   // 低い点を塞いだ物（名指し）\n"
            "\t\t\t\t\t\t\tconst float TopZ = Ot->Hull ? FMath::Max(4.f, float(Ot->Hull->GetScaledBoxExtent().Z) - 6.f) : 30.f;\n"
            "\t\t\t\t\t\t\tconst bool bMid = !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation(), ObjW, Qv);\n"
            "\t\t\t\t\t\t\tconst bool bTop = bMid || !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, TopZ), ObjW, Qv);\n"
            "\t\t\t\t\t\t\tconst bool bAir = !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 200.f), ObjW, Qv);\n"
            "\t\t\t\t\t\t\tif (bTop) { ++LookLosHiN; }\n"
            "\t\t\t\t\t\t\tif (bAir && !bTop)\n"
            "\t\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\t\t++LookLosAirOnlyN;   // 船体の中の点は全部塞がれているのに、上の空中だけが通った = 前の作りはここで印を付けた\n"
            "\t\t\t\t\t\t\t\tconst FString Bn = FString::Printf(TEXT(\"%s / %s\"), HvLo.GetActor() ? *HvLo.GetActor()->GetName() : TEXT(\"—\"), HvLo.GetComponent() ? *HvLo.GetComponent()->GetName() : TEXT(\"—\"));\n"
            "\t\t\t\t\t\t\t\tif (LookLosBlockers.Num() < 6) { LookLosBlockers.AddUnique(Bn); }\n"
            "\t\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\t\tbLosHi = (GXGearCCHudLosHi == 2) ? bAir : bTop;\n"
            "\t\t\t\t\t\t\tif (bLosHi && !bTop) { ++LookLosAirMarkN; }\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\tif (!bLosLo && !bLosHi) { continue; }\n", "HUD.cpp")
    s = rep(s,
            "TEXT(\"[CC-HUD] 印の見通し: 高い点（+2.0 m）だけが通って印が付いた %d 回（累計）\"), LookLosHiN); }\n",
            "TEXT(\"[CC-HUD] 印の見通し（2 本目 = %s）: 船体の中の点が通って印が付いた %d 回・空中の点（+2.0 m）だけが通った %d 回・そのうち印を付けた %d 回（全身が隠れた敵への印 = 0 であるべき）｜ 塞いだ物: %s\"),\n"
            "\t\tGXGearCCHudLosHi == 2 ? TEXT(\"前の作り +2.0 m\") : (GXGearCCHudLosHi == 0 ? TEXT(\"低い点だけ\") : TEXT(\"船体の中\")), LookLosHiN, LookLosAirOnlyN, LookLosAirMarkN, LookLosBlockers.Num() ? *FString::Join(LookLosBlockers, TEXT(\"・\")) : TEXT(\"—\")); }\n", "HUD.cpp")
    jobs.append((p, crlf, s))
    # ---- HUD.h ----
    p, crlf, s = load("XGearCCHUD.h")
    s = rep(s, "\tint32 LookLosHiN = 0;      // 段 6 b: 高い点の見通しで印が付いた回数（計器）\n",
            "\tint32 LookLosHiN = 0;      // 段 6 b: 2 本目の見通し（船体の中の点）で印が付いた回数（計器）\n"
            "\tint32 LookLosAirOnlyN = 0, LookLosAirMarkN = 0;   // 監査 段 6 b A-1: 空中の点だけが通った回数・そのうち印を付けた回数\n"
            "\tTArray<FString> LookLosBlockers;                  // 低い点を塞いだ物の名前（6 つまで）\n", "HUD.h")
    jobs.append((p, crlf, s))
    # ---- Net.h（C-4）----
    p, crlf, s = load("XGearCCNet.h")
    s = rep(s, "掛かった時と解けた時だけ変わる = 送るのはその 2 回\n",
            "封印・麻痺・復帰 = 掛かった時と解けた時だけ変わる（差が 0.08 秒を越えたとき）/ 破甲 = 破甲の弾が当たるたびに終わりが延びる = そのたび（監査 段 6 b C-4）\n", "Net.h")
    jobs.append((p, crlf, s))
    # ---- GameMode（C-6）----
    p, crlf, s = load("XGearCCGameMode.cpp")
    s = rep(s,
            "\t\t\tcase 1: SetCv(TEXT(\"xgear.CCHudLook\"), 0); SetCv(TEXT(\"xgear.CCFxLook\"), 0); break;\n",
            "\t\t\tcase 1: ShotPrevCv[0] = GetCv(TEXT(\"xgear.CCHudLook\")); ShotPrevCv[1] = GetCv(TEXT(\"xgear.CCFxLook\")); ShotPrevCv[2] = GetCv(TEXT(\"xgear.CCHud\"));   // 監査 段 6 b C-6: 撮る前の値を控える\n"
            "\t\t\t        SetCv(TEXT(\"xgear.CCHudLook\"), 0); SetCv(TEXT(\"xgear.CCFxLook\"), 0); break;\n", "GameMode.cpp")
    s = rep(s,
            "\t\t\tdefault: SetCv(TEXT(\"xgear.CCHud\"), 1); break;\n",
            "\t\t\tdefault: SetCv(TEXT(\"xgear.CCHudLook\"), ShotPrevCv[0]); SetCv(TEXT(\"xgear.CCFxLook\"), ShotPrevCv[1]); SetCv(TEXT(\"xgear.CCHud\"), ShotPrevCv[2]); break;   // 撮る前の値へ戻す\n", "GameMode.cpp")
    s = rep(s,
            "\t\tauto SetCv = [](const TCHAR* N, int32 Vv) { if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(N)) { Cv->Set(Vv, ECVF_SetByConsole); } };\n",
            "\t\tauto SetCv = [](const TCHAR* N, int32 Vv) { if (IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(N)) { Cv->Set(Vv, ECVF_SetByConsole); } };\n"
            "\t\tauto GetCv = [](const TCHAR* N) { IConsoleVariable* Cv = IConsoleManager::Get().FindConsoleVariable(N); return Cv ? Cv->GetInt() : 1; };\n", "GameMode.cpp")
    s = rep(s,
            "\t\t\telse if (!(ShotMask & 1) && Gs2->Phase == EXGearCCPhase::Playing && El >= 1.0f) { ShotMask |= 1; Nm = TEXT(\"s_1_start\"); }\n",
            "\t\t\telse if (GXGearCCShotPair == 0 && GXGearCCShotEvent == 0) { }   // 監査 段 6 b C-6: 区切りの枚・出来事の枚は、口を入れたときだけ（xgear.CCShotEvery だけ = 前と同じ定期の枚だけ）\n"
            "\t\t\telse if (!(ShotMask & 1) && Gs2->Phase == EXGearCCPhase::Playing && El >= 1.0f) { ShotMask |= 1; Nm = TEXT(\"s_1_start\"); }\n", "GameMode.cpp")
    jobs.append((p, crlf, s))
    p, crlf, s = load("XGearCCGameMode.h")
    s = rep(s, "\tint32 ShotStep = 0, ShotMask = 0, ShotEvN[4] = { 0, 0, 0, 0 };\n",
            "\tint32 ShotStep = 0, ShotMask = 0, ShotEvN[4] = { 0, 0, 0, 0 }, ShotPrevCv[3] = { 1, 1, 1 };\n", "GameMode.h")
    jobs.append((p, crlf, s))
    for p, crlf, s in jobs:
        save(p, crlf, s)
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
