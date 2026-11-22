# -*- coding: utf-8 -*-
"""p191 — docs/93 P0-1（Ric 2026-11-22・docs/80 13.16）: 黒い三本線を消す = 走行跡（L-A ビット 32 の光の尾 2 本 + 床の筋 1 本）を既定で出さない。
   名指し（tools/look/beta/・REPORT_beta_P0.md §1）: 帯の材 M_XG_VertexEmissive は発光のピンが繋がっていない（段 4 で名指し済み = tools/ue/21 の頭書き）
     = 不透明度だけが効く = 明るい床の上で黒い半透明の帯 3 本（中央の太い帯は機体の影に見える）。
   PRISMFALL（尾 1 本 + 床の筋 1 本）は黒い床の上で見えない（入 / 切の枚で見分けが付かない）= 見えの変わらない軽さとして同じく既定で出さない。
   戻す = xgear.CCTrail 1 / xgear.PFTrail 1（資産もコードも消さない = docs/70 §9）。出さない間は帯の部品（手続きメッシュ）も作らない。
   py -3 -X utf8 tools/look/cc_final/p191_trail_off.py"""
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

    cpp("XGearCCPawn.cpp", [
        ("static int32 GXGearCCShipHide = 0;\n",
         "// 🔴 docs/93 P0-1（Ric 2026-11-22）: 走行跡（光の尾 2 本 + 床の筋）= 既定で出さない。帯の材の発光が繋がっていない = 明るい床の上で黒い帯 3 本に写っていた\n"
         "static int32 GXGearCCTrail = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearCCTrail(TEXT(\"xgear.CCTrail\"), GXGearCCTrail,\n"
         "\tTEXT(\"CC 走行跡（L-A ビット 32 の光の尾 2 本 + 床の筋）: 0 = 出さない（既定・Ric 2026-11-22 = 黒い三本線は不要）/ 1 = 前の形（docs/70 §9）\"));\n"
         "static int32 GXGearCCShipHide = 0;\n"),
        ("\t\t\tif (!bLATrailInit)\n\t\t\t{\n\t\t\t\tbLATrailInit = true;\n\t\t\t\tFXGearLATrailParams T;\n\t\t\t\tT.LifeSec = LAC::TrailLifeSec;",
         "\t\t\tif (!bLATrailInit && GXGearCCTrail != 0)   // 出さない間は帯の部品も作らない\n\t\t\t{\n\t\t\t\tbLATrailInit = true;\n\t\t\t\tFXGearLATrailParams T;\n\t\t\t\tT.LifeSec = LAC::TrailLifeSec;"),
        ("\t\t\tconst bool bLAVfx = XGearLookLA::OnFor(GetWorld(), XGearLookLA::Vfx);\n\t\t\tconst FVector P = GetActorLocation();\n\t\t\tconst float FloorZ = P.Z - Move->HalfHeightCm;",
         "\t\t\tconst bool bLAVfx = GXGearCCTrail != 0 && XGearLookLA::OnFor(GetWorld(), XGearLookLA::Vfx);\n\t\t\tconst FVector P = GetActorLocation();\n\t\t\tconst float FloorZ = P.Z - Move->HalfHeightCm;"),
        ("TEXT(\"[LA-TRAIL] CC 自機 ｜ VFX %s ｜ 速さ %.1f m/s ｜ 光の尾 点 %d/%d（見え %d/%d）・床の筋 点 %d（見え %d）\"),\n\t\t\t\t       bLAVfx ? TEXT(\"入\") : TEXT(\"切\"), Spd,",
         "TEXT(\"[LA-TRAIL] CC 自機 ｜ VFX %s（xgear.CCTrail %d）｜ 速さ %.1f m/s ｜ 光の尾 点 %d/%d（見え %d/%d）・床の筋 点 %d（見え %d）\"),\n\t\t\t\t       bLAVfx ? TEXT(\"入\") : TEXT(\"切\"), GXGearCCTrail, Spd,"),
    ])
    cpp("XGearPawn.cpp", [
        ("void AXGearPawn::TickLATrail(float Dt)\n{\n",
         "// 🔴 docs/93 P0-1（Ric 2026-11-22）: PRISMFALL の走行跡（光の尾 1 本 + 床の筋）= 既定で出さない（黒い床の上で見えない帯 = 見えの変わらない軽さ・CC と同じ材の不具合）\n"
         "static int32 GXGearPFTrail = 0;\n"
         "static FAutoConsoleVariableRef CVarXGearPFTrail(TEXT(\"xgear.PFTrail\"), GXGearPFTrail,\n"
         "\tTEXT(\"PRISMFALL 走行跡（L-A ビット 32 の光の尾 + 床の筋）: 0 = 出さない（既定・Ric 2026-11-22）/ 1 = 前の形（docs/70 §9）\"));\n\n"
         "void AXGearPawn::TickLATrail(float Dt)\n{\n"
         "\tif (GXGearPFTrail == 0 && !bLATrailInit) { return; }   // 出さない間は帯の部品も作らず、毎フレームの仕事もしない\n"),
        ("\tconst bool bOn = XGearLookLA::OnFor(GetWorld(), XGearLookLA::Vfx);\n\tconst FVector V = Movement ? Movement->Velocity : FVector::ZeroVector;",
         "\tconst bool bOn = GXGearPFTrail != 0 && XGearLookLA::OnFor(GetWorld(), XGearLookLA::Vfx);\n\tconst FVector V = Movement ? Movement->Velocity : FVector::ZeroVector;"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
