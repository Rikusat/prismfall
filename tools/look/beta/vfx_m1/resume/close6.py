# -*- coding: utf-8 -*-
"""VFX を締める回 6: のけぞりの既定 2.0 → 1.5（線を機体の実寸で引き直した）・撃破の音 = 機体が替わったコマでは鳴らさない"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "C:/Users/佐藤　陸/prismfall/prismfall/"
def edit(rel, pairs):
    p = R + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (s.count(a), a[:90])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
edit("tools/ue/cpp_src/XGear/XGearCCFx2.cpp", [
    ("\tfloat GFeelPoseK = 2.f;   // 締める回（docs/78 §5z-12 判定 3）: 3 通りを撮って、撮る前に固定した線（tools/look/beta/vfx_m1/controls.md §3）で 2.0 を既定に\n",
     "\tfloat GFeelPoseK = 1.5f;   // 締める回（docs/78 §5z-12 判定 3）: 3 通りを撮って 1.5 を既定に。🔴 最初は 2.0 にした = 線を腕 1.0 m で引いていた（機体の端までの腕は 0.86〜1.69 m）→ 実寸で引き直すと 2.0 は全ロールで線の外（tools/look/beta/vfx_m1/controls.md §4-1b）\n"),
    ("/ 1.5 = 中 / 2.0 = 強（既定）。", "/ 1.5 = 中（既定）/ 2.0 = 強。"),
])
edit("tools/ue/cpp_src/XGear/XGearCCHUD.h", [
    ("\tuint32 SndKillSeq = 0;", "\tTWeakObjectPtr<AXGearCCPawn> SndKillPawn;   // 締める回: 見ている機体が替わったコマでは撃破の音を鳴らさない（数をそろえ直すだけ）\n\tuint32 SndKillSeq = 0;"),
])
edit("tools/ue/cpp_src/XGear/XGearCCHUD.cpp", [
    ("\t\tconst int32 KillUp = (SndPrevKills >= 0) ? FMath::Max(0, int32(Me->CCStats.Kills) - SndPrevKills) : 0;\n",
     "\t\tif (SndKillPawn.Get() != Me) { SndKillPawn = Me; SndKillSeq = Me->KillSeq; SndKillPendT = -1.f; SndKillCredit = 0; SndPrevKills = int32(Me->CCStats.Kills); }   // 機体が替わった（次の試合・観る相手）= 数をそろえ直す\n"
     "\t\tconst int32 KillUp = (SndPrevKills >= 0) ? FMath::Max(0, int32(Me->CCStats.Kills) - SndPrevKills) : 0;\n"),
])
edit("tools/look/beta/vfx_s1/run_s1.py", [
    ('("2.0" if _k in ("def3", "m4", "m5", "m6", "m5r", "m4neg", "m5neg", "m6neg") else "1.0")', '("1.5" if _k in ("def3", "m4", "m5", "m6", "m5r", "m4neg", "m5neg", "m6neg") else "1.0")'),
])
print("ok")
