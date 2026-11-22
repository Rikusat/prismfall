# -*- coding: utf-8 -*-
"""p239 — 味方の影の既定（xgear.CCAllySil 1 = 手前に機体が重なる間は出さない）が、正面の遮蔽の裏の味方を 1 度も出さなかった:
   重なりを「見えの球の角」で比べていた = 追いカメラの自機（カメラの 3 m 前・球の角 約 25°）が、画面の真ん中の広い範囲を「重なる」にした
   （np6: 影なし ↔ 影あり の差 2〜4 画素・方式 2 は 472 画素・計器「手前に自機か味方」470 / 10 秒）。
   → 重なりは箱の 8 つの角をカメラの座標へ移した「角の矩形」（tan の空間）で比べる。球は粗い前ぶるい（離れていれば矩形を作らない）。
   xgear.CCAllySilRect 1 = 既定 / 0 = 前（球だけ）。
   py -3 -X utf8 tools/look/cc_final/p239_allysil_rect.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCPawn.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b):
    global s
    if s.count(a) != 1:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:90]))
    s = s.replace(a, b)


rep("static int32 GXGearCCAllySilFoeLos = 1;\n",
    "static int32 GXGearCCAllySilFoeLos = 1;\n"
    "// p239: 重なりの比べ方（1 = 箱の角の矩形 = 既定 / 0 = 見えの球だけ = p233 の前の作り・追いカメラの自機が画面の真ん中を全部「重なる」にした）\n"
    "static int32 GXGearCCAllySilRect = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCAllySilRect(TEXT(\"xgear.CCAllySilRect\"), GXGearCCAllySilRect,\n"
    "\tTEXT(\"CC p239: 味方の影の「手前に機体が重なる」の比べ方（1 = 箱の角の矩形 = 既定 / 0 = 見えの球だけ = 前）\"));\n"
    "static int32 GXGearCCSilRectPass = 0;   // 球では重なるが矩形では重ならない = 影を出せた（機体 × フレーム）\n")
rep("\t\tconst double Rs = FMath::Atan2(double(Bs.SphereRadius), FMath::Max(Ds, 1.0));\n",
    "\t\tconst double Rs = FMath::Atan2(double(Bs.SphereRadius), FMath::Max(Ds, 1.0));\n"
    "\t\t// p239: 箱の 8 つの角をカメラの座標へ移した矩形（tan の空間 = 視野に依らない）。角が 1 つでもカメラの後ろ・すぐ前なら作れない = 球で比べる\n"
    "\t\tauto TanRect = [&CamP, &CamR](const FBoxSphereBounds& B, FBox2D& Out) -> bool\n"
    "\t\t{\n"
    "\t\t\tOut = FBox2D(ForceInit);\n"
    "\t\t\tfor (int32 k = 0; k < 8; ++k)\n"
    "\t\t\t{\n"
    "\t\t\t\tconst FVector C = B.Origin + FVector((k & 1) ? B.BoxExtent.X : -B.BoxExtent.X, (k & 2) ? B.BoxExtent.Y : -B.BoxExtent.Y, (k & 4) ? B.BoxExtent.Z : -B.BoxExtent.Z);\n"
    "\t\t\t\tconst FVector V = CamR.UnrotateVector(C - CamP);\n"
    "\t\t\t\tif (V.X <= 10.0) { return false; }\n"
    "\t\t\t\tOut += FVector2D(V.Y / V.X, V.Z / V.X);\n"
    "\t\t\t}\n"
    "\t\t\treturn true;\n"
    "\t\t};\n"
    "\t\tFBox2D RectS(ForceInit);\n"
    "\t\tconst bool bRectS = GXGearCCAllySilRect != 0 && TanRect(Bs, RectS);\n")
rep("\t\t\tif (Ang >= Rs + FMath::Atan2(double(Bq.SphereRadius), FMath::Max(Dq, 1.0))) { continue; }\n",
    "\t\t\tif (Ang >= Rs + FMath::Atan2(double(Bq.SphereRadius), FMath::Max(Dq, 1.0))) { continue; }\n"
    "\t\t\tif (bRectS)\n"
    "\t\t\t{\n"
    "\t\t\t\tFBox2D RectQ(ForceInit);\n"
    "\t\t\t\tif (TanRect(Bq, RectQ) && !RectS.Intersect(RectQ.ExpandBy(0.01))) { ++GXGearCCSilRectPass; continue; }   // 球では重なるが、箱の矩形は重ならない\n"
    "\t\t\t}\n")
rep("\t\tGXGearCCSilFrontAlly = 0; GXGearCCSilFrontSeenFoe = 0; GXGearCCSilFrontUnseenHid = 0; GXGearCCSilFrontUnseenSkip = 0;\n",
    "\t\tif (GXGearCCSilRectPass > 0) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-LOOK] 味方の影（p239・xgear.CCAllySilRect %d）: 球では重なるが箱の矩形では重ならない = 数えなかった %d（この 10 秒の 機体 × フレーム）\"), GXGearCCAllySilRect, GXGearCCSilRectPass); }\n"
    "\t\tGXGearCCSilRectPass = 0;\n"
    "\t\tGXGearCCSilFrontAlly = 0; GXGearCCSilFrontSeenFoe = 0; GXGearCCSilFrontUnseenHid = 0; GXGearCCSilFrontUnseenSkip = 0;\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p239 ok")
