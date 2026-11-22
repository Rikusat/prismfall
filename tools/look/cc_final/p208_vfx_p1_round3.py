# -*- coding: utf-8 -*-
"""p208 — docs/93 P1（VFX）3 ラウンド目 = 2 ラウンド目の批評（tools/look/beta/vfx/crit/r2_*.md）の共通の指摘を直す。
   1. 自機の弾が砲口からつながって見えない（中央に「青い棘の束」だけ）:
        弾の筋 = 粒の後ろへ伸びる尾（粒の軸を端へ = 撃った直後は尾が砲口に付いている）・砲口の火花を減らして短く・光条を小さく
   2. 白い結晶の前の青が淡い: 帯の外側に濃い縁（チームの色の暗い側）= 白の上で輪郭が立つ・誘導ダートの筋を長く（破線に見えた）
   3. 欠片が単色の板・玩具: 世界の光を受ける材へ（面ごとの明暗 = 太陽と空・艶）+ 少しの発光。残骸も同じ材
   4. 相手の赤い筋が太く、味方の機体を覆う: 細く・白い芯を細く
   5. 当たりの火花が数画素: 火花と欠片を大きく多く
   6. 倒れた点の丸いぼけ（消え際の光条）をやめる・上へ抜ける筋は本数を減らして太く先細りに
   py -3 -X utf8 tools/look/cc_final/p208_vfx_p1_round3.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
P22 = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:90]))
    return s.replace(a, b)


def main():
    # ── 先に 22 を組み立てる（当たらなければ、何も書かずに止まる）
    t = io.open(P22, encoding="utf-8").read()
    t = rep(t, 'VER = "v12"', 'VER = "v13"', "22")
    # 帯の外側に濃い縁（白い盤面の上で輪郭が立つ）
    t = rep(t, '    " float band = (1.0 - smoothstep(0.50, 1.0, v / taper)) * saturate(w * 5.0);"\n',
            '    " float vv = v / taper; float band = (1.0 - smoothstep(0.78, 1.0, vv)) * saturate(w * 5.0); float rim = smoothstep(0.42, 0.74, vv);"\n', "22")
    t = rep(t, 'float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.5));"\n    " return float4(col, saturate(max(core, band * 0.92)) * PC.a);")',
            'float3 col = lerp(lerp(sat * GB, sat * 0.30, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.5));"\n    " return float4(col, saturate(max(core, band * 0.95)) * PC.a);")', "22")
    t = rep(t, '" float taper = max(sqrt(w), 0.05); float core = pow(saturate(1.0 - v * 4.2 / taper), 1.5) * w;"',
            '" float taper = max(sqrt(w), 0.05); float core = pow(saturate(1.0 - v * 6.0 / taper), 1.5) * w;"', "22")
    t = rep(t, '"TracerS": 2.6}', '"TracerS": 3.2}', "22")
    t = rep(t, '"TracerS": 11.0}', '"TracerS": 9.0}', "22")
    # メッシュの欠片 = 世界の光を受ける材
    a0 = t.index("def make_mat_shard_mesh(team, mpc):")
    a1 = t.index("def make_mat_ghost(team, mpc):")
    new_fn = '''def make_mat_shard_mesh(team, mpc):
    """メッシュの欠片と残骸（不透明・世界の光を受ける = 面ごとの明暗は太陽と空が付ける・艶あり + 少しの発光）
       r2 = 光を受けない単色は「切り紙・玩具の板」に見えた → 盤面の結晶や機体と同じ光の中に置く"""
    name = f"M_CC_Vfx_ShardMesh_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_DEFAULT_LIT)
    m.set_editor_property("two_sided", True)
    tm = team_node(m, team, mpc, -1500, 300)
    cu = custom(m, "float3 t3 = Team * Team * Team; return t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));", unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["Team"], -1000, 300, "CCVfxP1Sat")
    link(tm, "", cu, "Team", name)

    def scaled(k, y):
        c = ex(m, unreal.MaterialExpressionConstant, -760, y + 80)
        c.set_editor_property("r", k)
        mu = ex(m, unreal.MaterialExpressionMultiply, -560, y)
        link(cu, "", mu, "A", name)
        link(c, "", mu, "B", name)
        return mu

    base = scaled(0.62, 100)
    emis = scaled(1.10, 300)
    rough = ex(m, unreal.MaterialExpressionConstant, -560, 520); rough.set_editor_property("r", 0.16)
    spec = ex(m, unreal.MaterialExpressionConstant, -560, 600); spec.set_editor_property("r", 0.65)
    for node, prop, what in ((base, unreal.MaterialProperty.MP_BASE_COLOR, "色"), (emis, unreal.MaterialProperty.MP_EMISSIVE_COLOR, "発光"),
                             (rough, unreal.MaterialProperty.MP_ROUGHNESS, "粗さ"), (spec, unreal.MaterialProperty.MP_SPECULAR, "照り")):
        if not mel.connect_material_property(node, "", prop):
            raise RuntimeError(f"🔴 {name}: {what}の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


'''
    t = t[:a0] + new_fn + t[a1:]

    # ── C++
    jobs = []
    p = os.path.join(X, "XGearCCVfxBuild.cpp")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    s = rep(s, "\tstruct FEm { FString Template, Mat; TArray<FOv> Ov; };",
            "\tstruct FEm { FString Template, Mat; TArray<FOv> Ov; float PivotV = -1.f; };   // PivotV ≥ 0 = 粒の絵の軸（長さの向きの 0〜1）= 弾の筋を粒の後ろへ伸ばす", "Build")
    s = rep(s, "\t\t         OF(TEXT(\"SolveForcesAndVelocity.Speed Limit\"), 40000.f) };\n\t\treturn E;\n",
            "\t\t         OF(TEXT(\"SolveForcesAndVelocity.Speed Limit\"), 40000.f) };\n"
            "\t\tE.PivotV = GXGearTracerPivotV;   // p208: 尾は粒の後ろへ（撃った直後は尾が砲口に付いている = 誰が撃ったかが機体と結び付く）\n\t\treturn E;\n", "Build")
    s = rep(s, "\t// 弾の筋（速度に沿って伸びる粒 1 つ）= DirectionalBurst + 材「TracerS」。",
            "\tfloat GXGearTracerPivotV = 0.f;   // 絵の軸: 0 か 1 = 粒の位置が絵の端（どちらが頭かは枚で確かめた値を書く）\n"
            "\t// 弾の筋（速度に沿って伸びる粒 1 つ）= DirectionalBurst + 材「TracerS」。", "Build")
    s = rep(s, "\t\t\t\tif (UNiagaraSpriteRendererProperties* Sp = Cast<UNiagaraSpriteRendererProperties>(R)) { Sp->Material = Mat; ++NR; }\n",
            "\t\t\t\tif (UNiagaraSpriteRendererProperties* Sp = Cast<UNiagaraSpriteRendererProperties>(R))\n"
            "\t\t\t\t{\n\t\t\t\t\tSp->Material = Mat;\n\t\t\t\t\tif (E.PivotV >= 0.f) { Sp->PivotInUVSpace = FVector2D(0.5, E.PivotV); }\n\t\t\t\t\t++NR;\n\t\t\t\t}\n", "Build")
    # 表: 撃破
    s = rep(s, "\t\t                          SparksT(6, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 26.f, 100.f, 48.f, 220.f, 0.f),\n"
               "\t\t                          FlashT(520.f, 1.30f) });   // 消え際の光（倒れた場所に 1.3 秒 残って薄れる）\n",
            "\t\t                          SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 60.f, 140.f, 100.f, 300.f, 0.f) });   // 上へ抜ける筋 = 少なく太く先細り（r2 = 細い線は安い・消え際の光条は丸いぼけに見えた = やめた）\n", "Build")
    # 表: 弾の筋
    s = rep(s, "TracerSprite(17000.f, 1.04f, 32.f, 480.f)", "TracerSprite(17000.f, 1.04f, 26.f, 520.f)", "Build")
    s = rep(s, "TracerSprite(11000.f, 1.31f, 50.f, 700.f)", "TracerSprite(11000.f, 1.31f, 42.f, 620.f)", "Build")
    s = rep(s, "TracerSprite(9000.f, 0.14f, 26.f, 420.f)", "TracerSprite(9000.f, 0.14f, 24.f, 640.f)", "Build")
    # 表: 砲口（棘の束をやめる = 光条は小さく・火花は少なく短く）
    for a, b in (
        ('Add(TEXT("Muzzle2_Pulse"),  { FlashT(76.f, 0.08f), SparksT(5, 0.07f, 0.14f, 1400.f, 2800.f, 12.f, 12.f, 40.f, 20.f, 80.f, 0.f) });',
         'Add(TEXT("Muzzle2_Pulse"),  { FlashT(54.f, 0.07f), SparksT(3, 0.05f, 0.10f, 1400.f, 2400.f, 10.f, 8.f, 12.f, 12.f, 26.f, 0.f) });'),
        ('Add(TEXT("Muzzle2_Heavy"),  { FlashT(130.f, 0.12f), SparksT(14, 0.12f, 0.26f, 1200.f, 3000.f, 26.f, 20.f, 60.f, 36.f, 140.f, 0.f), MeshShards(5, 0.40f, 0.70f, 300.f, 700.f, 40.f, 0.06f, 0.12f, -980.f, 0.6f) });',
         'Add(TEXT("Muzzle2_Heavy"),  { FlashT(96.f, 0.10f), SparksT(6, 0.08f, 0.18f, 1200.f, 2600.f, 20.f, 10.f, 16.f, 18.f, 40.f, 0.f), MeshShards(3, 0.40f, 0.70f, 300.f, 700.f, 40.f, 0.06f, 0.12f, -980.f, 0.6f) });'),
        ('Add(TEXT("Muzzle2_Needle"), { FlashT(50.f, 0.07f), SparksT(2, 0.06f, 0.10f, 3200.f, 4600.f, 3.f, 8.f, 100.f, 12.f, 170.f, 0.f) });',
         'Add(TEXT("Muzzle2_Needle"), { FlashT(40.f, 0.06f), SparksT(2, 0.05f, 0.09f, 2400.f, 3600.f, 3.f, 6.f, 20.f, 8.f, 40.f, 0.f) });'),
        ('Add(TEXT("Muzzle2_Dart"),   { FlashT(64.f, 0.09f), SparksT(3, 0.12f, 0.20f, 700.f, 1300.f, 42.f, 12.f, 30.f, 20.f, 54.f, 0.f) });',
         'Add(TEXT("Muzzle2_Dart"),   { FlashT(50.f, 0.08f), SparksT(3, 0.08f, 0.14f, 700.f, 1300.f, 36.f, 8.f, 12.f, 12.f, 26.f, 0.f) });'),
        ('Add(TEXT("Muzzle2_Arc"),    { FlashT(120.f, 0.09f), SparksT(14, 0.07f, 0.16f, 1600.f, 3400.f, 36.f, 12.f, 36.f, 20.f, 80.f, 0.f) });',
         'Add(TEXT("Muzzle2_Arc"),    { FlashT(84.f, 0.08f), SparksT(6, 0.05f, 0.12f, 1600.f, 3000.f, 30.f, 8.f, 12.f, 12.f, 28.f, 0.f) });'),
        # 当たり = 火花と欠片を大きく多く
        ('Add(TEXT("Hit2_Pulse"),  { FlashT(100.f, 0.08f), SparksT(9, 0.18f, 0.36f, 700.f, 1900.f, 70.f, 8.f, 14.f, 16.f, 44.f, -700.f), MeshShards(4, 0.50f, 0.90f, 250.f, 600.f, 60.f, 0.07f, 0.14f, -980.f, 0.6f) });',
         'Add(TEXT("Hit2_Pulse"),  { FlashT(120.f, 0.08f), SparksT(12, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(6, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.10f, 0.20f, -980.f, 0.6f) });'),
        ('Add(TEXT("Hit2_Heavy"),  { FlashT(340.f, 0.14f), SparksT(22, 0.28f, 0.60f, 1000.f, 3200.f, 85.f, 12.f, 20.f, 30.f, 90.f, -600.f), MeshShards(14, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.12f, 0.30f, -980.f, 0.6f) });',
         'Add(TEXT("Hit2_Heavy"),  { FlashT(320.f, 0.14f), SparksT(24, 0.30f, 0.65f, 1000.f, 3200.f, 85.f, 16.f, 28.f, 36.f, 110.f, -600.f), MeshShards(16, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.16f, 0.38f, -980.f, 0.6f) });'),
        ('Add(TEXT("Hit2_Needle"), { FlashT(70.f, 0.07f), SparksT(4, 0.12f, 0.20f, 1100.f, 2200.f, 24.f, 6.f, 30.f, 10.f, 70.f, 0.f), MeshShards(2, 0.40f, 0.70f, 250.f, 600.f, 50.f, 0.05f, 0.10f, -980.f, 0.6f) });',
         'Add(TEXT("Hit2_Needle"), { FlashT(80.f, 0.07f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(3, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.08f, 0.14f, -980.f, 0.6f) });'),
        ('Add(TEXT("Hit2_Dart"),   { FlashT(100.f, 0.09f), SparksT(6, 0.14f, 0.28f, 600.f, 1500.f, 70.f, 8.f, 14.f, 16.f, 40.f, -500.f), MeshShards(5, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.07f, 0.16f, -980.f, 0.6f) });',
         'Add(TEXT("Hit2_Dart"),   { FlashT(110.f, 0.09f), SparksT(9, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(6, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.10f, 0.20f, -980.f, 0.6f) });'),
        ('Add(TEXT("Hit2_Arc"),    { FlashT(80.f, 0.07f), SparksT(8, 0.14f, 0.28f, 1000.f, 2600.f, 75.f, 8.f, 14.f, 14.f, 40.f, -800.f), MeshShards(2, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.05f, 0.10f, -980.f, 0.6f) });',
         'Add(TEXT("Hit2_Arc"),    { FlashT(90.f, 0.07f), SparksT(9, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(3, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.08f, 0.14f, -980.f, 0.6f) });'),
    ):
        s = rep(s, a, b, "Build")
    jobs.append((p, crlf, s))
    for p2, crlf2, s2 in jobs:
        if crlf2:
            s2 = s2.replace("\n", "\r\n")
        open(p2, "wb").write(s2.encode("utf-8"))
        print("ok", os.path.basename(p2))
    io.open(P22, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 22 → v13")
    return 0


if __name__ == "__main__":
    sys.exit(main())
