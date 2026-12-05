# -*- coding: utf-8 -*-
"""判定の後 2 回目（controls.md §5-4）: 口 1・2 の作り直し = 面は全く光らせない・線の光の HDR を下げてチームの色へ / 破裂 1 = 軽い版・2 = いちばん小さい版"""
import io, sys
sys.stdout.reconfigure(encoding="utf-8")
R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def edit(rel, pairs):
    p = R + rel
    s = io.open(p, encoding="utf-8").read()
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:90])
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


edit("tools/vfx/x2_shaders.py", [
    ('    # 締める回の判定の後（docs/78 §5z-13 判定 5）: HitMode 0 = 素材の回のまま（面も白く光る）/ 1 以上 = 面は白くしない（目の線と縁だけ光る・白熱は半径 70 cm）\n',
     '    # 締める回の判定の後（docs/78 §5z-13 判定 5）: HitMode 0 = 素材の回のまま（面も白く光る）/ 1 以上 = 面は全く光らせない（目の線と縁だけ光る・白熱は半径 70 cm）\n'
     '    #   🔴 2 回目（controls.md §5-4）: 面に重み 0.12 を残すと、行き先が白 × 5.1（HDR）= 面が白っぽくなり後ろの相手を隠した → 面は 0・線の行き先もチームの色へ寄せて HDR を下げる\n'),
    ('    " col = lerp(col, " + WHITE + " * (GC * 1.35), saturate(hr * lerp(0.30 + 0.70 * lines, 0.04 + 0.96 * lines, hm) + hf * lerp(0.85, 0.12 + 0.80 * lines, hm)));"\n'
     '    " al = saturate(al + hr * lerp(0.22 + 0.65 * lines, 0.02 + 0.85 * lines, hm) + hf * lerp(0.60, 0.05 + 0.55 * lines, hm));"\n',
     '    " float3 hot = lerp(" + WHITE + " * (GC * 1.35), lerp(sat * (GB * 1.4), " + WHITE + " * (GC * 0.8), 0.5), hm);"\n'
     '    " col = lerp(col, hot, saturate(hr * lerp(0.30 + 0.70 * lines, lines, hm) + hf * lerp(0.85, 0.90 * lines, hm)));"\n'
     '    " al = saturate(al + hr * lerp(0.22 + 0.65 * lines, 0.85 * lines, hm) + hf * lerp(0.60, 0.55 * lines, hm));"\n'),
    ('VER = "x2-v31"', 'VER = "x2-v32"'),
])
edit("tools/ue/cpp_src/XGear/XGearCCFx2.cpp", [
    ("0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1 = 面は白くしない（目の線と縁だけ光る）/ 2 = 1 + 盾に当たった破裂を軽い版に（後ろの相手が見え続ける）",
     "0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1 = 面は光らせない（目の線と縁だけ・チームの色）+ 盾に当たった破裂 = 軽い版 / 2 = 1 + 破裂 = いちばん小さい版（後ろの相手が見え続ける）"),
])
edit("tools/ue/cpp_src/XGear/XGearCCFx2.h", [
    ("// xgear.CCFxShieldHit: 盾に当たった時の光 0 = 素材の回のまま / 1 = 面は白くしない / 2 = 1 + 破裂を軽い版に（docs/78 §5z-13）",
     "// xgear.CCFxShieldHit: 盾に当たった時の光 0 = 素材の回のまま / 1 = 面は光らせない + 破裂 = 軽い版 / 2 = 1 + 破裂 = いちばん小さい版（docs/78 §5z-13）"),
])
edit("tools/ue/cpp_src/XGear/XGearCCCombatView.cpp", [
    ("\t\t\t\tconst bool bBarrierLite = P && Surf == XGearCCFx2::Shield && XGearCCFx2::ShieldHitMode() >= 2 && XGearCCFx2::DefMesh(W);   // docs/78 §5z-13: 盾ごしの相手を破裂で隠さない（盾に当たった破裂 = 軽い版まで）\n"
     "\t\t\t\tif (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, (bMineHit || bBarrierLite) ? 1 : 2); }",
     "\t\t\t\t// docs/78 §5z-13: 盾ごしの相手を破裂で隠さない = 盾に当たった破裂の重さの上限（口 1 = 軽い版 / 2 = いちばん小さい版）。当たった点 = 相手の真ん中（controls.md §5-4）\n"
     "\t\t\t\tconst int32 Shm = (P && Surf == XGearCCFx2::Shield && XGearCCFx2::DefMesh(W)) ? XGearCCFx2::ShieldHitMode() : 0;\n"
     "\t\t\t\tif (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, FMath::Min(bMineHit ? 1 : 2, Shm >= 2 ? 0 : (Shm >= 1 ? 1 : 2))); }"),
])
print("ok")
