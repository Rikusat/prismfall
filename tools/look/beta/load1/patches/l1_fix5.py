# -*- coding: utf-8 -*-
"""LOAD1 直し 5: 入りの暗い画面の上限は「準備を待った時間」で数える（長いフレームそのものは上限に数えない）。
  測り（build_l6・開発の版・rec_e7）: 上限の時計を板を置いた時から数えていた = 同じフレームの中の先読み（開発の版 26.8 秒）で上限 4 秒を越え、
  最初の Tick で「上限で明けた」→ 世界が始まる長いフレーム（773 ms・3522 ms）が画の後に出た。
  → 上限 = Tick ごとに min(フレームの長さ, 0.1 秒) を足した合計が 4 秒を越えた時（= なめらかに回っているのに準備が整わない時だけ明ける）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402
P = load("XGearCCPreload.cpp")
P = rep(P, "\t\tdouble T0 = 0., LastT = 0., FadeT0 = -1.;\n", "\t\tdouble T0 = 0., LastT = 0., FadeT0 = -1., Waited = 0.;   // Waited = 直し 5: 準備を待った時間（長いフレームは 0.1 秒までしか数えない）\n\t\tbool bTicked = false;\n")
P = rep(P, "\t\tconst double N = FPlatformTime::Seconds();\n\t\tconst double Dt = N - GCover.LastT;\n\t\tGCover.LastT = N;\n\t\tUWorld* W = GCover.World.Get();\n",
        "\t\tconst double N = FPlatformTime::Seconds();\n\t\tconst double Dt = GCover.bTicked ? N - GCover.LastT : 1.0;   // 最初の Tick = 板を置いたフレーム（読み込み・先読み）の後 = 長いフレームとして扱う\n\t\tGCover.bTicked = true;\n\t\tGCover.LastT = N;\n\t\tGCover.Waited += FMath::Min(Dt, 0.1);\n\t\tUWorld* W = GCover.World.Get();\n")
P = rep(P, "\t\t\tconst bool bTimeout = N - GCover.T0 > double(FMath::Max(0.2f, GXGearCCEntryCoverMax));\n", "\t\t\tconst bool bTimeout = GCover.Waited > double(FMath::Max(0.2f, GXGearCCEntryCoverMax));\n")
save("XGearCCPreload.cpp", P)
commit()
print("OK l1 fix5")
