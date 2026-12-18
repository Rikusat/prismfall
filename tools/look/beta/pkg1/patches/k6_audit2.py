# -*- coding: utf-8 -*-
"""PKG1 計器 6 = 網の監査 pkg1c（tools/look/cc_final/net_audit_pkg1c.md）の直し。
  破-1: 前の VFX の道（xgear.CCFxSet 0）の「当たった機体の白い写し」（AddHitFlash）に透明の門が無かった（見通しの門は中に在る）。
        = カメラから見通しの在る透明の敵に味方の見せ弾が当たると、機体の形の白い写しが 0.07 秒出る。直し = 透明の機体には出さない（戻す口は xgear.CCVfxOldHitGate を共用）。
  計器: [CC-VFX-OLDHIT] に門の外の理由ごとの数（倒れた・透明・見通し）と、白い写しを透明の機体に出した・止めた数を足す。同じフレームに何行も出た所（float の比べ）を直す。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

P = load("XGearCCCombatView.cpp")
P = rep(P, "static int32 GCCOldHitPawn = 0, GCCOldHitOut = 0, GCCOldHitShownOut = 0, GCCOldHitHeld = 0;\nstatic float GCCOldHitLogT = -99.f;",
        "static int32 GCCOldHitPawn = 0, GCCOldHitOut = 0, GCCOldHitShownOut = 0, GCCOldHitHeld = 0;\n"
        "static int32 GCCOldHitWhy[3] = { 0, 0, 0 };            // 門の外の理由: 倒れた・透明・見通し（透明を先に数える）\n"
        "static int32 GCCOldFlashGoneShown = 0, GCCOldFlashGoneHeld = 0;   // 白い写し（AddHitFlash）を透明の機体に 出した・止めた（監査 pkg1c 破-1）\n"
        "static double GCCOldHitLogT = -99.;")
A = "\t\t\tif (P && !P->bDead && !bFx2h && (XGearCCCfg::FxP1() & 2) != 0 && XGearCCVfx::On(W)) { AddHitFlash(P); }   // docs/93 P1 ②: 当たった機体が一瞬 白く光る\n"
assert P.count(A) == 1
P = P.replace(A,
              "\t\t\tif (P && !P->bDead && !bFx2h && (XGearCCCfg::FxP1() & 2) != 0 && XGearCCVfx::On(W))   // docs/93 P1 ②: 当たった機体が一瞬 白く光る\n"
              "\t\t\t{\n"
              "\t\t\t\t// 🔴 PKG1（網の監査 pkg1c 破-1・N-10 の目・docs/86 §6「敵の手元は機体を描かない」）: 透明の機体には白い写しを出さない（見通しの門は AddHitFlash の中に在る・透明の門が無かった）\n"
              "\t\t\t\tif (P->IsLookGone())\n"
              "\t\t\t\t{\n"
              "\t\t\t\t\tif (GXGearCCVfxOldHitGate != 0) { ++GCCOldFlashGoneHeld; } else { ++GCCOldFlashGoneShown; AddHitFlash(P); }\n"
              "\t\t\t\t}\n"
              "\t\t\t\telse { AddHitFlash(P); }\n"
              "\t\t\t}\n")
A = "\t\t\t\t\tif (!bIn) { ++GCCOldHitOut; if (GXGearCCVfxOldHitGate != 0) { bOldShow = false; ++GCCOldHitHeld; } else { ++GCCOldHitShownOut; } }\n"
assert P.count(A) == 1
P = P.replace(A, "\t\t\t\t\tif (!bIn) { ++GCCOldHitOut; ++GCCOldHitWhy[P->bDead ? 0 : (P->IsLookGone() ? 1 : 2)]; if (GXGearCCVfxOldHitGate != 0) { bOldShow = false; ++GCCOldHitHeld; } else { ++GCCOldHitShownOut; } }\n")
A = ("\t\t\t\t\tif (W->GetTimeSeconds() - GCCOldHitLogT > 5.f || W->GetTimeSeconds() < GCCOldHitLogT)\n"
     "\t\t\t\t\t{\n"
     "\t\t\t\t\t\tGCCOldHitLogT = W->GetTimeSeconds();\n")
assert P.count(A) == 1
P = P.replace(A,
              "\t\t\t\t\tconst double NowOh = W->GetTimeSeconds();\n"
              "\t\t\t\t\tif (NowOh - GCCOldHitLogT > 5.0 || NowOh < GCCOldHitLogT - 1.0)   // 5 秒に 1 行（世界が替わって時刻が戻った時も出す）\n"
              "\t\t\t\t\t{\n"
              "\t\t\t\t\t\tGCCOldHitLogT = NowOh;\n")
A = "TEXT(\"[CC-VFX-OLDHIT] 前の VFX の道: 機体への当たり %d・門の外 %d（門の外で出した %d・止めた %d）｜ xgear.CCVfxOldHitGate %d\"), GCCOldHitPawn, GCCOldHitOut, GCCOldHitShownOut, GCCOldHitHeld, GXGearCCVfxOldHitGate);"
assert P.count(A) == 1
P = P.replace(A, "TEXT(\"[CC-VFX-OLDHIT] 前の VFX の道: 機体への当たり %d・門の外 %d（倒れた %d・透明 %d・見通し %d ｜ 門の外で出した %d・止めた %d）｜ 白い写し: 透明の機体に出した %d・止めた %d ｜ xgear.CCVfxOldHitGate %d\"), GCCOldHitPawn, GCCOldHitOut, GCCOldHitWhy[0], GCCOldHitWhy[1], GCCOldHitWhy[2], GCCOldHitShownOut, GCCOldHitHeld, GCCOldFlashGoneShown, GCCOldFlashGoneHeld, GXGearCCVfxOldHitGate);")
P = rep(P, "//    計器 [CC-VFX-OLDHIT] = 前の道で機体に当たった数・門の外の数・出した数・止めた数。0 = 前の作り（門なし = 再現用・Cheat の印 = 配る版では置けない）",
        "//    計器 [CC-VFX-OLDHIT] = 前の道で機体に当たった数・門の外の数（理由ごと）・出した数・止めた数。0 = 前の作り（門なし = 再現用・Cheat の印 = 配る版では置けない）\n"
        "//    + 監査 pkg1c 破-1: 同じ前の道の「当たった機体の白い写し」（AddHitFlash）にも透明の門（見通しの門は AddHitFlash の中に前から在る）")
save("XGearCCCombatView.cpp", P)
commit()
print("OK k6 audit2")
