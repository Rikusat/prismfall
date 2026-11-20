# -*- coding: utf-8 -*-
"""p151 — 段 6 b: 撮った枚を見て決めた直し 2 つ（新しい見えの側だけ = xgear.CCHudLook 1）。
   ① 撃破の字が自機に重なる（画面の 0.575）→ 照準の上（0.385）へ。
   ② 目の前に居る敵に印が出ない枚が在った（b_m_180）= 見通しの線を機体の低い 1 点（+0.6 m）だけへ引いていて、床の縁に当たる
      → 低い点と高い点（+2.0 m）の 2 本・どちらかが通れば「見えている」（画面に上半分が写っている機体に印が付く）。
   py -3 -X utf8 tools/look/cc_final/p151_hud_look2.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def main():
    p = os.path.join(X, "XGearCCHUD.cpp")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "LosHi" in s:
        print("もう当たっている")
        return 0
    reps = [
        ("H * 0.575f - H * 0.004f, float(TWk) * Sk + H * 0.028f", "H * 0.385f - H * 0.004f, float(TWk) * Sk + H * 0.028f"),
        ("FCanvasTextItem Tk(FVector2D(Cx - float(TWk) * Sk * 0.5f, H * 0.575f)", "FCanvasTextItem Tk(FVector2D(Cx - float(TWk) * Sk * 0.5f, H * 0.385f)"),
        ("\t\t\t\t\t\tif (GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 60.f), ObjW, Qv)) { continue; }\n",
         "\t\t\t\t\t\tconst bool bLosLo = !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 60.f), ObjW, Qv);\n"
         "\t\t\t\t\t\t// 🔴 段 6 b: 新しい見え = 高い点（+2.0 m）へも引く。画面に上半分が写っている機体（床の縁の向こう）に印が付く\n"
         "\t\t\t\t\t\tconst bool bLosHi = bV2 && !bLosLo && !GetWorld()->LineTraceSingleByObjectType(Hv, CamP, Ot->GetActorLocation() + FVector(0.f, 0.f, 200.f), ObjW, Qv);\n"
         "\t\t\t\t\t\tif (!bLosLo && !bLosHi) { continue; }\n"
         "\t\t\t\t\t\tif (bLosHi) { ++LookLosHiN; }\n"),
    ]
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 錨が %d 個: %s" % (s.count(a), a[:80]))
    for a, b in reps:
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    p2 = os.path.join(X, "XGearCCHUD.h")
    raw = open(p2, "rb").read()
    crlf = b"\r\n" in raw
    h = raw.decode("utf-8").replace("\r\n", "\n")
    a = "\tuint8 LookSeenPhase = 255;\n"
    if h.count(a) != 1:
        raise SystemExit("🔴 ヘッダの錨")
    h = h.replace(a, a + "\tint32 LookLosHiN = 0;      // 段 6 b: 高い点の見通しで印が付いた回数（計器）\n")
    if crlf:
        h = h.replace("\n", "\r\n")
    open(p2, "wb").write(h.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
