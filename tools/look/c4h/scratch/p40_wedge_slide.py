# -*- coding: utf-8 -*-
"""C-4H 段 3 の追い（2026-11-17・盤面 B 全段 run1 = 落とし口の入り方 44 / 45）:
  試し 39 NE#1 内向き 5 m/s で、降下の途中に機体が縁に埋まって浮いたまま 7 秒（挟まりの見張りが 26 回 水平の速さを 0 にしても動かない）。
  同じ形 = 時間切れの 1 本の試し 16 SE#1 4 m/s・build 25 h_final の NE#0 4 m/s（高さ 19.56m・支えた物 = 当たり無し = 掃く前から重なっている）。
  直し: 挟まったら（0.25 秒 2cm 未満）、当たりを掃かずに落とし口の中心へ水平に滑らせる（口の中 = 開いた空間へ向かうだけ）。
    1m 下へ落ちたか、中心から 30cm に入ったら止める。滑らせている間は支えに数えない（重力を止めない）。
    xgear.CCWedgeSlide（m/s・既定 4 / 0 = 前の作り = 水平の速さを 0 にするだけ）。[CC-FALL] 挟まりから口の中心へ滑らせた の行が証人。
全部の置換が「ちょうど 1 回」当たることを先に確かめ、1 つでも外れたら何も書かない。"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SRC = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"
MC = os.path.join(SRC, "XGearCCMovement.cpp")
MH = os.path.join(SRC, "XGearCCMovement.h")
PC = os.path.join(SRC, "XGearCCPawn.cpp")
PH = os.path.join(SRC, "XGearCCPawn.h")

EDITS = {
    MC: [
        # cvar
        ("static float GXGearCCTipMps = 3.f;\n",
         "static float GXGearCCWedgeSlide = 4.f;   // 🔴 段 3 の追い（2026-11-17・盤面 B 全段 run1 の 39/45 = 縁に埋まって浮いたまま 7 秒）\n"
         "static FAutoConsoleVariableRef CVarXGearCCWedgeSlide(TEXT(\"xgear.CCWedgeSlide\"), GXGearCCWedgeSlide,\n"
         "\tTEXT(\"CC 段 3: 降下の途中で挟まった（0.25 秒 2cm 未満 = 縁に埋まって浮いたまま）ら、当たりを掃かずに落とし口の中心へ水平に滑らせる m/s（既定 4 / 0 = 前の作り = 水平の速さを 0 にするだけ）\"));\n"
         "float UXGearCCMovement::WedgeSlideMps() { return GXGearCCWedgeSlide; }\n"
         "static float GXGearCCTipMps = 3.f;\n"),
        # BeginFall のリセット
        ("\tFallTipSub = 0;\n\tWedgeRefPos = Cur;\n\tWedgeT = 0.f;\n}\n",
         "\tFallTipSub = 0;\n\tWedgeRefPos = Cur;\n\tWedgeT = 0.f;\n\tbWedgeSlide = false;\n\tbFallHatchKnown = false;   // 機体が落ち始めの行で入れ直す\n}\n"),
        # 着地で終わり
        ("\t\t\t\t\tbDropping = false;\n\t\t\t\t\tbFallSupported = false;\n",
         "\t\t\t\t\tbDropping = false;\n\t\t\t\t\tbFallSupported = false;\n\t\t\t\t\tbWedgeSlide = false;\n"),
        # 見張りが鳴ったら滑らせ始める + 滑らせる
        ("\t\t\t\t\tVelocity.X = 0.f; Velocity.Y = 0.f;\n\t\t\t\t\tWedgeT = 0.f;\n\t\t\t\t\t++FallUnwedges;\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n\tVelocity.Z = 0.f;\n}\n",
         "\t\t\t\t\tVelocity.X = 0.f; Velocity.Y = 0.f;\n\t\t\t\t\tWedgeT = 0.f;\n\t\t\t\t\t++FallUnwedges;\n"
         "\t\t\t\t\tif (GXGearCCWedgeSlide > 0.f && bFallHatchKnown && !bWedgeSlide)\n"
         "\t\t\t\t\t{\n"
         "\t\t\t\t\t\t// 🔴 段 3 の追い: 速さを 0 にするだけでは縁に埋まったまま（run1 の試し 39 = 26 回解いても位置が 1cm も動かない）→ 口の中心へ滑らせる\n"
         "\t\t\t\t\t\tbWedgeSlide = true;\n"
         "\t\t\t\t\t\tWedgeSlideZ0 = NowL.Z;\n"
         "\t\t\t\t\t\t++FallSlides;\n"
         "\t\t\t\t\t}\n"
         "\t\t\t\t}\n\t\t\t}\n\t\t}\n"
         "\t\t// 🔴 段 3 の追い: 挟まりから落とし口の中心へ滑らせる。当たりを掃かない = 埋まった縁の当たりに止められない（向かう先は口の中 = 開いた空間）。\n"
         "\t\t//   1m 下へ落ちた（抜けた）か、中心から 30cm に入ったら止める。滑らせている間は支えに数えない（重力を止めない）・縁の押しも止める\n"
         "\t\tif (bWedgeSlide)\n"
         "\t\t{\n"
         "\t\t\tconst FVector NowL = UpdatedComponent->GetComponentLocation();\n"
         "\t\t\tconst FVector2D ToC(FallHatchCenterW.X - NowL.X, FallHatchCenterW.Y - NowL.Y);\n"
         "\t\t\tconst float Dist = ToC.Size();\n"
         "\t\t\tif (Dist > 30.f && NowL.Z > WedgeSlideZ0 - 100.f)\n"
         "\t\t\t{\n"
         "\t\t\t\tconst float S = FMath::Min(GXGearCCWedgeSlide * M2Cm * Dt, Dist - 30.f);\n"
         "\t\t\t\tUpdatedComponent->SetWorldLocation(NowL + FVector(ToC.X / Dist * S, ToC.Y / Dist * S, 0.f), false, nullptr, ETeleportType::TeleportPhysics);\n"
         "\t\t\t}\n"
         "\t\t\telse { bWedgeSlide = false; }\n"
         "\t\t\tVelocity.X = 0.f; Velocity.Y = 0.f;\n"
         "\t\t\tbFallSupported = false;\n"
         "\t\t\tbFallTipping = false;\n"
         "\t\t}\n"
         "\t}\n\tVelocity.Z = 0.f;\n}\n"),
    ],
    MH: [
        ("\tint32 FallUnwedges = 0;        // 累計（機体が [CC-FALL] に出す）\n",
         "\tint32 FallUnwedges = 0;        // 累計（機体が [CC-FALL] に出す）\n"
         "\t// 🔴 段 3 の追い（2026-11-17）: 挟まったら口の中心へ当たりを掃かずに滑らせる（xgear.CCWedgeSlide）\n"
         "\tFVector FallHatchCenterW = FVector::ZeroVector;   // 降下している落とし口の中心（世界・機体が落ち始めの行で入れる）\n"
         "\tbool bFallHatchKnown = false;\n"
         "\tbool bWedgeSlide = false;      // いま滑らせている\n"
         "\tfloat WedgeSlideZ0 = 0.f;      // 滑らせ始めの高さ（1m 下へ落ちたら終わり）\n"
         "\tint32 FallSlides = 0;          // 累計（機体が [CC-FALL] に出す）\n"
         "\tstatic float WedgeSlideMps();  // xgear.CCWedgeSlide\n"),
    ],
    PC: [
        ("\t\tFallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);\n\t\tFallBlockLogged = 0;\n",
         "\t\tFallHatchIdx = XGearCCExt::HatchAt(S, 1.0f);\n\t\tFallBlockLogged = 0;\n"
         "\t\t{   // 🔴 段 3 の追い: 落とし口の中心を降下に渡す（挟まったら当たりを掃かずにここへ滑らせる = xgear.CCWedgeSlide）\n"
         "\t\t\tFVector2D HC0 = FVector2D::ZeroVector; float HZT0 = 0.f, HZF0 = 0.f, HS0 = 0.f;\n"
         "\t\t\tMove->bFallHatchKnown = (FallHatchIdx >= 0) && XGearCCExt::GetHatch(FallHatchIdx, HC0, HZT0, HZF0, HS0);\n"
         "\t\t\tif (Move->bFallHatchKnown) { Move->FallHatchCenterW = AXGearCCGameMode::MapToWorld(HC0); }\n"
         "\t\t}\n"),
        ("\tif (Move->LipReturns != FallLipSeen)\n",
         "\tif (Move->FallSlides != FallSlideSeen)\n"
         "\t{\n"
         "\t\tFallSlideSeen = Move->FallSlides;\n"
         "\t\tconst FVector2D Q = MapXY();\n"
         "\t\tconst FVector2D QC = AXGearCCGameMode::WorldToMap(Move->FallHatchCenterW);\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-FALL] 挟まりから口の中心へ滑らせた %s ｜ 位置 (%.2f, %.2f) 高さ %.2fm ｜ 落とし口 %s（中心 (%.2f, %.2f)・%.2fm 先）｜ xgear.CCWedgeSlide %.1f m/s ｜ 累計 %d 回\"),\n"
         "\t\t       *GetName(), Q.X, Q.Y, GetActorLocation().Z / M2Cm, FallHatchIdx >= 0 ? *XGearCCExt::HatchName(FallHatchIdx) : TEXT(\"外\"), QC.X, QC.Y,\n"
         "\t\t       FVector2D::Distance(Q, QC), UXGearCCMovement::WedgeSlideMps(), Move->FallSlides);\n"
         "\t}\n"
         "\tif (Move->LipReturns != FallLipSeen)\n"),
    ],
    PH: [
        ("\tint32 FallUnwedgeSeen = 0;\n",
         "\tint32 FallUnwedgeSeen = 0;\n\tint32 FallSlideSeen = 0;   // 🔴 段 3 の追い: [CC-FALL] 挟まりから口の中心へ滑らせた\n"),
    ],
}

out, bad = {}, []
for path, pairs in EDITS.items():
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            bad.append("%s: %d hits for %r" % (os.path.basename(path), n, old[:70]))
            continue
        s = s.replace(old, new)
    out[path] = (s, crlf)
if bad:
    print("ABORT (nothing written):")
    for b in bad:
        print("  ", b)
    sys.exit(1)
for path, (s, crlf) in out.items():
    with open(path, "wb") as fh:
        fh.write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    print("wrote", os.path.basename(path), "(CRLF)" if crlf else "(LF)")
print("ok")
