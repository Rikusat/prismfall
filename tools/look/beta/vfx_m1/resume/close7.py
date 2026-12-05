# -*- coding: utf-8 -*-
"""締める回の判定の後（docs/78 §5z-13 判定 5）: 盾に当たった時の白い光を下げた版 2 通り（口 xgear.CCFxShieldHit 0 / 1 / 2）+ 撮る組"""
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


# ---- 材の式（HEX_SHELL だけ・HEX_SHIELD は使っていないので触らない）。HitMode 0 = 前の式と同じ数になる
p = R + "tools/vfx/x2_shaders.py"
s = io.open(p, encoding="utf-8").read()
i0 = s.index("HEX_SHELL = (")
i1 = s.index("HEX_SHELL_WPO = (")
blk = s[i0:i1]
old_hf = '    " float hf = max(max(G.flash(Wp, Hit0, Tm, 120.0), G.flash(Wp, Hit1, Tm, 120.0)), max(G.flash(Wp, Hit2, Tm, 120.0), G.flash(Wp, Hit3, Tm, 120.0)));"\n'
assert blk.count(old_hf) == 1
blk = blk.replace(old_hf,
    '    # 締める回の判定の後（docs/78 §5z-13 判定 5）: HitMode 0 = 素材の回のまま（面も白く光る）/ 1 以上 = 面は白くしない（目の線と縁だけ光る・白熱は半径 70 cm）\n'
    '    " float hm = step(0.5, HitMode);"\n'
    '    " float frad = lerp(120.0, 70.0, hm);"\n'
    '    " float hf = max(max(G.flash(Wp, Hit0, Tm, frad), G.flash(Wp, Hit1, Tm, frad)), max(G.flash(Wp, Hit2, Tm, frad), G.flash(Wp, Hit3, Tm, frad)));"\n')
old_c = '    " col = lerp(col, " + WHITE + " * (GC * 1.35), saturate(hr * (0.30 + 0.70 * lines) + hf * 0.85));"\n    " al = saturate(al + hr * (0.22 + 0.65 * lines) + hf * 0.60);"\n'
assert blk.count(old_c) == 1
blk = blk.replace(old_c,
    '    " col = lerp(col, " + WHITE + " * (GC * 1.35), saturate(hr * lerp(0.30 + 0.70 * lines, 0.04 + 0.96 * lines, hm) + hf * lerp(0.85, 0.12 + 0.80 * lines, hm)));"\n'
    '    " al = saturate(al + hr * lerp(0.22 + 0.65 * lines, 0.02 + 0.85 * lines, hm) + hf * lerp(0.60, 0.05 + 0.55 * lines, hm));"\n')
s = s[:i0] + blk + s[i1:]
a = '"HexShell": dict(code=sub(HEX_SHELL, GB=3.0, GC=3.8), inputs=["UV", "UV1", "N", "V", "Wp", "Tm", "Team"], tex=["Noise"],\n                     params={"Open": 1.0, "OwnK": 1.0}, vparams=dict(HITS),'
assert s.count(a) == 1
s = s.replace(a, '"HexShell": dict(code=sub(HEX_SHELL, GB=3.0, GC=3.8), inputs=["UV", "UV1", "N", "V", "Wp", "Tm", "Team"], tex=["Noise"],\n                     params={"Open": 1.0, "OwnK": 1.0, "HitMode": 0.0}, vparams=dict(HITS),')
assert s.count('VER = "x2-v30"') == 1
s = s.replace('VER = "x2-v30"', 'VER = "x2-v31"')
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

# ---- 口
edit("tools/ue/cpp_src/XGear/XGearCCFx2.cpp", [
    ("\tint32 GFxRipple = 1;\n",
     "\tint32 GFxRipple = 1;\n"
     "\tint32 GFxShieldHit = 0;\n"
     "\tFAutoConsoleVariableRef CVarFxShieldHit(TEXT(\"xgear.CCFxShieldHit\"), GFxShieldHit, TEXT(\"CC 盾（ディフェンダーの右クリック）に当たった時の光（docs/78 §5z-13・新しい盾 = xgear.CCFxDefMesh の時だけ）: 0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1 = 面は白くしない（目の線と縁だけ光る）/ 2 = 1 + 盾に当たった破裂を軽い版に（後ろの相手が見え続ける）\"));\n"),
    ("int32 ShieldForm() { return GFxShieldForm; }\n", "int32 ShieldForm() { return GFxShieldForm; }\nint32 ShieldHitMode() { return FMath::Clamp(GFxShieldHit, 0, 2); }\n"),
])
edit("tools/ue/cpp_src/XGear/XGearCCFx2.h", [
    ("\tint32 ShieldForm();", "\tint32 ShieldHitMode();                         // xgear.CCFxShieldHit: 盾に当たった時の光 0 = 素材の回のまま / 1 = 面は白くしない / 2 = 1 + 破裂を軽い版に（docs/78 §5z-13）\n\tint32 ShieldForm();"),
])
edit("tools/ue/cpp_src/XGear/XGearCCCombatView5.cpp", [
    ("\t\t\tM->SetScalarParameterValue(TEXT(\"OwnK\"), S.bOwn ? 0.42f : 1.f);",
     "\t\t\tM->SetScalarParameterValue(TEXT(\"HitMode\"), float(XGearCCFx2::ShieldHitMode()));   // docs/78 §5z-13: 当たった時に面を白くするか\n\t\t\tM->SetScalarParameterValue(TEXT(\"OwnK\"), S.bOwn ? 0.42f : 1.f);"),
])
edit("tools/ue/cpp_src/XGear/XGearCCCombatView.cpp", [
    ("\t\t\t\tif (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, bMineHit ? 1 : 2); }",
     "\t\t\t\tconst bool bBarrierLite = P && Surf == XGearCCFx2::Shield && XGearCCFx2::ShieldHitMode() >= 2 && XGearCCFx2::DefMesh(W);   // docs/78 §5z-13: 盾ごしの相手を破裂で隠さない（盾に当たった破裂 = 軽い版まで）\n"
     "\t\t\t\tif (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, (bMineHit || bBarrierLite) ? 1 : 2); }"),
])

# ---- 撮る組
edit("tools/look/beta/vfx_s1/run_s1.py", [
    ('    LOOKS[_k] += "|xgear.CCFeelPoseK %s|xgear.CCFeelLog 0|xgear.CCFeelRigFire 0|xgear.CCFxDefMiss 0|xgear.CCFeelShake 1" % (',
     '    LOOKS[_k] += "|xgear.CCFxShieldHit 0|xgear.CCFeelPoseK %s|xgear.CCFeelLog 0|xgear.CCFeelRigFire 0|xgear.CCFxDefMiss 0|xgear.CCFeelShake 1" % ('),
    ('SETS["rip2h"] = [sc for sc in SETS["rip2"] if sc[0].startswith("h")]\n',
     'SETS["rip2h"] = [sc for sc in SETS["rip2"] if sc[0].startswith("h")]\n'
     '# 締める回の判定の後（docs/78 §5z-13 判定 5）: 盾に当たった時の光 = 今（口 0）・A（1）・B（2）と、波紋を切った対照（破裂 重い = 口 0・軽い = 口 2）を 2 周（同じラン）。\n'
     '#   場面の名前 = s<周><波紋><口>。2 発目（場面の頭から約 0.75 秒）を撮る = 0.55 秒から 16 コマ・4 刻みおき（1 コマ = 33 ms）\n'
     'SETS["shh"] = [("s%d%d%d" % (_j, _r, _m), "xgear.CCFxRipple %d|xgear.CCFxShieldHit %d|" % (_r, _m) + D + "foeskill:alt:1:3.0|xgear.CCFeelLog 1|" + D + "fire:1:foe:1.6", 0.55, "", 16, 3, "90", 9)\n'
     '               for _j in range(2) for (_r, _m) in ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2))]\n'),
])
print("ok")
