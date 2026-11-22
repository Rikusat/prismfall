# -*- coding: utf-8 -*-
"""p207 - docs/93 P1: (1) xgear.CCFxP1 default 0 -> 3 (kill look + tracer / hit / muzzle look). Round-1 blind critique: before 2-3 -> now 6 (4 critics).
   (2) audit beta P1a follow-ups: L-2 preload key (no second load), L-4 heavy script spawns wrecks only while bit 1 is on (so the A-B-A includes them),
       D-8 / L-3 tracer components do not eat the live-effect cap (96), L-9 / L-10 comments and cvar help.
   py -3 -X utf8 tools/look/cc_final/p207_vfx_p1_default_and_audit.py"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


edit("XGearCCCfg.cpp", [
    ("static int32 GXGearCCFxP1 = 0;\n", "static int32 GXGearCCFxP1 = 3;   // p207: 既定 3（1 ラウンド目の批評 = 前 2〜3 → 今 6・4 人）。戻す = 0\n"),
    ("\tTEXT(\"CC docs/93 P1: 効果のビット 1 = 倒れる絵 / 2 = 弾の筋 / 4 = 機体の色分け / 8 = スキルごとの効果。0 = P1 の前の見え（xgear.CCFxLook 2 のときだけ効く）\"));\n",
     "\tTEXT(\"CC docs/93 P1: 効果のビット 1 = 倒れる絵（写し・Kill2・床の残骸）/ 2 = 弾の筋・当たり・砲口・当たった機体の白い光。既定 3 / 0 = P1 の前の見え（xgear.CCFxLook 2 のときだけ効く・ビット 4・8 はまだ無い）\"));\n"),
])
edit("XGearCCVfx.h", [
    ("\t// docs/93 P1 ②: 弾の帯（xgear.CCFxP1 のビット 2）。部品は呼んだ側が毎フレーム動かし、消えたら TracerEnd で返す（描かない所・資産なし = nullptr）\n",
     "\t// docs/93 P1 ②: 弾の筋（xgear.CCFxP1 のビット 2）= 弾と同じ速さで自分で飛ぶ粒。呼んだ側は、弾が消えたら TracerEnd で返す（描かない所・資産なし = nullptr）\n"
     "\t//   🔴 速さは資産に焼いてある（XGearCCVfxBuild.cpp の Tracer_* = 主射撃の表の写し）= 表を変えたら content の工程 22 も回す\n"),
])
edit("XGearCCVfx.cpp", [
    ("\t\tconst FString Key = GamePath + TEXT(\"|\") + EnginePath + (GSrc != 0 ? TEXT(\"|1\") : TEXT(\"|0\"));\n",
     "\t\t// 監査 β P1a L-2: 既定の出どころ（X-GEAR の物）では鍵に雛形の道を入れない = 先読みと使う所で同じ鍵（2 度 読まない）\n"
     "\t\tconst FString Key = (GSrc != 0) ? (GamePath + TEXT(\"|1\")) : (GamePath + TEXT(\"|\") + EnginePath + TEXT(\"|0\"));\n"),
    ("\tif (!bOnPawn && SplashRM <= 0.f && LiveCount(W) >= GMaxLive) { ++NCapped; return; }",
     "\tif (!bOnPawn && SplashRM <= 0.f && LiveCount(W) - FMath::Max(0, NTracerFx - NTracerEnd) >= GMaxLive) { ++NCapped; return; }   // 監査 β P1a D-8: 飛んでいる弾の筋は上限に数えない"),
    ("\t\t\t\tif (Cycle % 8 == 0) { if (const AXGearCCPawn* MeP = Cast<AXGearCCPawn>(PC->GetPawn())) { CV->AddWreck(MeP, (Cycle / 8) % 2 == 0 ? Lt : 1 - Lt); } }\n",
     "\t\t\t\tif (Cycle % 8 == 0 && (XGearCCCfg::FxP1() & 1) != 0) { if (const AXGearCCPawn* MeP = Cast<AXGearCCPawn>(PC->GetPawn())) { CV->AddWreck(MeP, (Cycle / 8) % 2 == 0 ? Lt : 1 - Lt); } }   // 監査 L-4: 口のビット 1 が入っている間だけ\n"),
])
