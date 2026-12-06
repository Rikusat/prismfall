# -*- coding: utf-8 -*-
"""判定の後 4 回目（controls.md §5-6）: 盾に当たった時の光の表を 3 行に（0 = 今 / 1 = 線だけの輪 / 2 = 面を弱く）"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCFx2.cpp"
s = io.open(p, encoding="utf-8").read()
i0 = s.index("static const XGearCCFx2::FShieldHitLook GShieldHitTbl[] = {\n")
i1 = s.index("};\n", i0) + 3
new = ("static const XGearCCFx2::FShieldHitLook GShieldHitTbl[] = {\n"
       "\t{ 1.0f, 1.f, 1.f, 120.f, 1.35f,  0.f, 2, TEXT(\"今 = 素材の回のまま（面も白く光る・重い破裂）\") },\n"
       "\t{ 0.0f, 1.f, 0.f, 120.f, 1.35f,  0.f, 1, TEXT(\"線だけの輪（面と白熱なし）+ 軽い破裂\") },\n"
       "\t{ 0.6f, 1.f, 0.f, 120.f, 1.00f, 80.f, 1, TEXT(\"面を弱く（面 0.6・白 × 3.8・相手の周り 80 cm は面を光らせない）+ 軽い破裂\") },\n"
       "};\n")
s = s[:i0] + new + s[i1:]
a = "0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1〜5 = 候補（表 = XGearCCFx2.cpp の GShieldHitTbl・controls.md §5）"
assert s.count(a) == 1
s = s.replace(a, "0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1 = 線だけの輪 + 軽い破裂 / 2 = 面を弱く（相手の周りは光らせない）+ 軽い破裂（表 = GShieldHitTbl・tools/look/beta/vfx_m1/controls.md §5）")
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
