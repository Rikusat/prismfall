# -*- coding: utf-8 -*-
"""p155 — 段 6 c: 見本の台の 1 回目の枚を見ての直し = 小さすぎる（9 m 先で数 px）・白く飛んでチームの色が出ない。
   試合の距離（10〜60 m）で読める大きさへ（光条 1.1〜9 m・筋の長さ 0.3〜1.5 m）・筋の速さの上限 1000 → 6000。
   表の行（XGearCCVfxBuild.cpp の Table()）を丸ごと差し替える。
   py -3 -X utf8 tools/look/cc_final/p155_vfx_tune1.py"""
import io
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp")

TABLE = '''		// ---- 砲口（docs/92 §6.2）: 光条 + 前へ出る筋。武器ごとに 本数・長さ・開きを変える（試合の距離 10〜60 m で読める大きさ）----
		Add(TEXT("Muzzle_Pulse"),  { Flash(170.f, 0.09f), Sparks(5, 0.07f, 0.14f, 1400.f, 2800.f, 12.f, 3.f, 30.f, 5.f, 60.f, 0.f) });
		Add(TEXT("Muzzle_Heavy"),  { Flash(420.f, 0.14f), Sparks(14, 0.12f, 0.26f, 1200.f, 3000.f, 26.f, 5.f, 45.f, 9.f, 110.f, 0.f), Shards(6, 0.35f, 0.60f, 300.f, 700.f, 12.f, 24.f, 20.f, -700.f) });
		Add(TEXT("Muzzle_Needle"), { Flash(110.f, 0.07f), Sparks(2, 0.06f, 0.10f, 3200.f, 4600.f, 3.f, 2.f, 80.f, 3.f, 130.f, 0.f) });
		Add(TEXT("Muzzle_Dart"),   { Flash(150.f, 0.10f), Sparks(3, 0.12f, 0.20f, 700.f, 1300.f, 42.f, 3.f, 22.f, 5.f, 40.f, 0.f) });
		Add(TEXT("Muzzle_Arc"),    { Flash(280.f, 0.10f), Sparks(14, 0.07f, 0.16f, 1600.f, 3400.f, 36.f, 3.f, 28.f, 5.f, 60.f, 0.f) });
		// ---- 当たり ----
		Add(TEXT("Hit_Pulse"),  { Flash(200.f, 0.10f), Sparks(10, 0.18f, 0.36f, 700.f, 1900.f, 60.f, 3.f, 28.f, 6.f, 70.f, -700.f), Shards(3, 0.35f, 0.60f, 250.f, 600.f, 10.f, 20.f, 10.f, -800.f) });
		Add(TEXT("Hit_Heavy"),  { Flash(640.f, 0.16f), Sparks(30, 0.28f, 0.60f, 1000.f, 3200.f, 85.f, 5.f, 45.f, 9.f, 120.f, -600.f), Shards(22, 0.60f, 1.00f, 500.f, 1400.f, 16.f, 38.f, 40.f, -800.f) });
		Add(TEXT("Hit_Needle"), { Flash(130.f, 0.08f), Sparks(3, 0.12f, 0.20f, 1100.f, 2200.f, 18.f, 2.f, 55.f, 3.f, 95.f, 0.f) });
		Add(TEXT("Hit_Dart"),   { Flash(180.f, 0.10f), Sparks(5, 0.14f, 0.28f, 600.f, 1500.f, 70.f, 3.f, 22.f, 5.f, 46.f, -500.f), Shards(8, 0.35f, 0.60f, 300.f, 800.f, 10.f, 22.f, 14.f, -800.f) });
		Add(TEXT("Hit_Arc"),    { Flash(150.f, 0.08f), Sparks(8, 0.14f, 0.28f, 1000.f, 2600.f, 75.f, 3.f, 22.f, 5.f, 50.f, -800.f) });
		// ---- 撃破 = 砕ける ----
		Add(TEXT("Kill"),       { Flash(950.f, 0.20f), Sparks(36, 0.35f, 0.80f, 1200.f, 3600.f, 170.f, 5.f, 50.f, 10.f, 140.f, -500.f), Shards(40, 0.70f, 1.40f, 600.f, 1900.f, 22.f, 60.f, 80.f, -800.f) });
'''


def main():
    s = io.open(P, encoding="utf-8").read()
    i = s.index("\t\t// ---- 砲口（docs/92 §6.2）")
    j = s.index("\t\treturn T;\n\t}\n", i)
    s = s[:i] + TABLE + s[j:]
    a = 'O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, Gz), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f) };\n\t\treturn E;\n\t}\n\t// 光条'
    if s.count(a) != 1:
        raise SystemExit("🔴 筋の錨 %d" % s.count(a))
    s = s.replace(a, 'O3(TEXT("GravityForce.Gravity"), 0.f, 0.f, Gz), OF(TEXT("EmitterState.Loop Duration"), L1 + 0.05f),\n'
                     '\t\t         OF(TEXT("SolveForcesAndVelocity.Speed Limit"), 6000.f) };   // 雛形の上限 1000 cm/s では筋が伸びない\n\t\treturn E;\n\t}\n\t// 光条')
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
