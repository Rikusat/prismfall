# -*- coding: utf-8 -*-
"""判定の後 3 回目（controls.md §5-5）: 盾に当たった時の光を材の数（パラメータ）にする + C++ の表で切り替える（今後の調整 = C++ だけ）+ 候補 5 つを撮る組"""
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


# ---- 材: 口の段（HitMode）をやめて 6 つの数にする。既定（1・1・1・120・1.35・0）= 素材の回と同じ数
edit("tools/vfx/x2_shaders.py", [
    ('    # 締める回の判定の後（docs/78 §5z-13 判定 5）: HitMode 0 = 素材の回のまま（面も白く光る）/ 1 以上 = 面は全く光らせない（目の線と縁だけ光る・白熱は半径 70 cm）\n'
     '    #   🔴 2 回目（controls.md §5-4）: 面に重み 0.12 を残すと、行き先が白 × 5.1（HDR）= 面が白っぽくなり後ろの相手を隠した → 面は 0・線の行き先もチームの色へ寄せて HDR を下げる\n'
     '    " float hm = step(0.5, HitMode);"\n'
     '    " float frad = lerp(120.0, 70.0, hm);"\n'
     '    " float hf = max(max(G.flash(Wp, Hit0, Tm, frad), G.flash(Wp, Hit1, Tm, frad)), max(G.flash(Wp, Hit2, Tm, frad), G.flash(Wp, Hit3, Tm, frad)));"\n',
     '    # 締める回の判定の後（docs/78 §5z-13 判定 5・controls.md §5）: 盾に当たった時の光 = 材の 6 つの数（C++ の表 xgear.CCFxShieldHit が書く）。\n'
     '    #   HitFace = 面の光の重み / HitLine = 目の線と縁の光の重み / HitFlash = 当たった点の白熱の重み / HitRad = 白熱の半径 cm / HitHot = 光の行き先（白 × GC × これ）/\n'
     '    #   HitHole = 当たった点から この半径 cm の内は面を光らせない（盾ごしの相手を隠さない）。既定 = 1・1・1・120・1.35・0 = 素材の回と同じ数。\n'
     '    " float hf = max(max(G.flash(Wp, Hit0, Tm, HitRad), G.flash(Wp, Hit1, Tm, HitRad)), max(G.flash(Wp, Hit2, Tm, HitRad), G.flash(Wp, Hit3, Tm, HitRad)));"\n'
     '    " float hon = step(1.0, HitHole);"\n'
     '    " float hole = min(min(lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit0.xyz)), hon * step(0.0, Tm - Hit0.w) * step(Tm - Hit0.w, 0.65)),"\n'
     '    "  lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit1.xyz)), hon * step(0.0, Tm - Hit1.w) * step(Tm - Hit1.w, 0.65))),"\n'
     '    "  min(lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit2.xyz)), hon * step(0.0, Tm - Hit2.w) * step(Tm - Hit2.w, 0.65)),"\n'
     '    "  lerp(1.0, smoothstep(HitHole * 0.6, HitHole + 1.0, length(Wp - Hit3.xyz)), hon * step(0.0, Tm - Hit3.w) * step(Tm - Hit3.w, 0.65))));"\n'),
    ('    " float3 hot = lerp(" + WHITE + " * (GC * 1.35), lerp(sat * (GB * 1.4), " + WHITE + " * (GC * 0.8), 0.5), hm);"\n'
     '    " col = lerp(col, hot, saturate(hr * lerp(0.30 + 0.70 * lines, lines, hm) + hf * lerp(0.85, 0.90 * lines, hm)));"\n'
     '    " al = saturate(al + hr * lerp(0.22 + 0.65 * lines, 0.85 * lines, hm) + hf * lerp(0.60, 0.55 * lines, hm));"\n',
     '    " float fw = (1.0 - lines) * HitFace * hole;"\n'
     '    " float lw = lines * HitLine;"\n'
     '    " col = lerp(col, " + WHITE + " * (GC * HitHot), saturate(fw * (hr * 0.30 + hf * HitFlash * 0.85) + lw * (hr * 1.00 + hf * HitFlash * 0.85)));"\n'
     '    " al = saturate(al + fw * (hr * 0.22 + hf * HitFlash * 0.60) + lw * (hr * 0.87 + hf * HitFlash * 0.60));"\n'),
    ('params={"Open": 1.0, "OwnK": 1.0, "HitMode": 0.0}, vparams=dict(HITS),',
     'params={"Open": 1.0, "OwnK": 1.0, "HitFace": 1.0, "HitLine": 1.0, "HitFlash": 1.0, "HitRad": 120.0, "HitHot": 1.35, "HitHole": 0.0}, vparams=dict(HITS),'),
    ('VER = "x2-v32"', 'VER = "x2-v33"'),
])

# ---- C++: 口 = 表の行
edit("tools/ue/cpp_src/XGear/XGearCCFx2.h", [
    ("\tint32 ShieldHitMode();",
     "\tstruct FShieldHitLook { float Face, Line, Flash, Rad, Hot, Hole; int32 Cap; const TCHAR* Name; };   // 盾に当たった時の光（材の 6 つの数 + 破裂の重さの上限）\n"
     "\tconst FShieldHitLook& ShieldHitLook();         // xgear.CCFxShieldHit の行（docs/78 §5z-13・controls.md §5）\n"
     "\tint32 ShieldHitMode();"),
])
edit("tools/ue/cpp_src/XGear/XGearCCFx2.cpp", [
    ("int32 ShieldHitMode() { return FMath::Clamp(GFxShieldHit, 0, 2); }\n",
     "// 盾に当たった時の光の表（docs/78 §5z-13 判定 5・controls.md §5）。0 = 素材の回のまま。材の数 = tools/vfx/x2_shaders.py の HEX_SHELL\n"
     "//   Face 面の光 / Line 線と縁の光 / Flash 当たった点の白熱 / Rad 白熱の半径 cm / Hot 光の行き先（白 × 3.8 × これ）/ Hole この半径 cm の内は面を光らせない / Cap 盾に当たった破裂の重さの上限（2 = 重い版まで・1 = 軽い版・0 = いちばん小さい版）\n"
     "static const XGearCCFx2::FShieldHitLook GShieldHitTbl[] = {\n"
     "\t{ 1.0f, 1.f, 1.f, 120.f, 1.35f,   0.f, 2, TEXT(\"素材の回のまま（面も白く光る・重い破裂）\") },\n"
     "\t{ 0.0f, 1.f, 0.f, 120.f, 1.35f,   0.f, 1, TEXT(\"線だけの輪（面と白熱なし）+ 軽い破裂\") },\n"
     "\t{ 1.0f, 1.f, 0.f, 120.f, 1.35f,  80.f, 1, TEXT(\"面と線の輪・相手の周り 80 cm は面を光らせない + 軽い破裂\") },\n"
     "\t{ 1.0f, 1.f, 1.f,  45.f, 1.35f,  80.f, 1, TEXT(\"2 + 当たった点の線だけ白熱（半径 45 cm）\") },\n"
     "\t{ 0.6f, 1.f, 0.f, 120.f, 1.00f,  80.f, 1, TEXT(\"2 を弱く（面 0.6・白 × 3.8）\") },\n"
     "\t{ 1.0f, 1.f, 0.f, 120.f, 1.35f, 120.f, 1, TEXT(\"2 の穴を 120 cm に\") },\n"
     "};\n"
     "int32 ShieldHitMode() { return FMath::Clamp(GFxShieldHit, 0, int32(UE_ARRAY_COUNT(GShieldHitTbl)) - 1); }\n"
     "const FShieldHitLook& ShieldHitLook() { return GShieldHitTbl[ShieldHitMode()]; }\n"),
    ("0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1 = 面は光らせない（目の線と縁だけ・チームの色）+ 盾に当たった破裂 = 軽い版 / 2 = 1 + 破裂 = いちばん小さい版（後ろの相手が見え続ける）",
     "0 = 素材の回のまま（板の面も白く光る・重い当たりは大きい破裂）/ 1〜5 = 候補（表 = XGearCCFx2.cpp の GShieldHitTbl・controls.md §5）"),
])
edit("tools/ue/cpp_src/XGear/XGearCCCombatView5.cpp", [
    ("\t\t\tM->SetScalarParameterValue(TEXT(\"HitMode\"), float(XGearCCFx2::ShieldHitMode()));   // docs/78 §5z-13: 当たった時に面を白くするか\n",
     "\t\t\t{   // docs/78 §5z-13: 盾に当たった時の光 = 表の行（材の 6 つの数）\n"
     "\t\t\t\tconst XGearCCFx2::FShieldHitLook& Lk = XGearCCFx2::ShieldHitLook();\n"
     "\t\t\t\tM->SetScalarParameterValue(TEXT(\"HitFace\"), Lk.Face); M->SetScalarParameterValue(TEXT(\"HitLine\"), Lk.Line); M->SetScalarParameterValue(TEXT(\"HitFlash\"), Lk.Flash);\n"
     "\t\t\t\tM->SetScalarParameterValue(TEXT(\"HitRad\"), Lk.Rad); M->SetScalarParameterValue(TEXT(\"HitHot\"), Lk.Hot); M->SetScalarParameterValue(TEXT(\"HitHole\"), Lk.Hole);\n"
     "\t\t\t}\n"),
])
edit("tools/ue/cpp_src/XGear/XGearCCCombatView.cpp", [
    ("\t\t\t\tconst int32 Shm = (P && Surf == XGearCCFx2::Shield && XGearCCFx2::DefMesh(W)) ? XGearCCFx2::ShieldHitMode() : 0;\n"
     "\t\t\t\tif (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, FMath::Min(bMineHit ? 1 : 2, Shm >= 2 ? 0 : (Shm >= 1 ? 1 : 2))); }",
     "\t\t\t\tconst int32 ShCap = (P && Surf == XGearCCFx2::Shield && XGearCCFx2::DefMesh(W)) ? XGearCCFx2::ShieldHitLook().Cap : 2;\n"
     "\t\t\t\tif (bShow) { XGearCCFx2::Impact(W, HitPos, HitN, T.Team, Ltv, T.Weapon, Surf, ShTeam, FMath::Min(bMineHit ? 1 : 2, ShCap)); }"),
])
# ---- 撮る組: 候補 5 つ + 今 + 切の対照 2 つ（1 周・同じラン）
edit("tools/look/beta/vfx_s1/run_s1.py", [
    ("               for _j in range(2) for (_r, _m) in ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2))]\n",
     "               for _j in range(2) for (_r, _m) in ((0, 0), (1, 0), (1, 1), (1, 2), (0, 2))]\n"
     "# 3 回目（controls.md §5-5）: 候補を 1 周で比べる = 切・重い破裂（口 0）/ 今（0）/ 口 1〜5 / 切・軽い破裂（口 1）\n"
     "SETS[\"shx\"] = [(\"x%d%d\" % (_r, _m), \"xgear.CCFxRipple %d|xgear.CCFxShieldHit %d|\" % (_r, _m) + D + \"foeskill:alt:1:3.0|xgear.CCFeelLog 1|\" + D + \"fire:1:foe:1.6\", 0.55, \"\", 16, 3, \"90\", 9)\n"
     "               for (_r, _m) in ((0, 0), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (0, 1))]\n"),
])
print("ok")
