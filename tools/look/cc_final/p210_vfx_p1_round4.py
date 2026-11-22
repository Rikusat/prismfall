# -*- coding: utf-8 -*-
"""p210 — docs/93 P1（VFX）4 ラウンド目 = 3 ラウンド目の批評（crit/r3_*.md）の共通の指摘を、原因を測ってから直す。
   測った事（r3 の枚の実寸の切り抜き）:
     欠片 = 面ごとに R は 150〜255 で動くが G・B は 22〜85 のまま = 明暗は在るのに「赤 1 色」に写る（3 つの材で同じ指摘 = 光り方でなく色相が原因）
            + 細長い両錐は、どの向きでも菱形の輪郭 = 切り紙に見える
     砲口 = 大きさを行き来していた（r2 76 = 「照準の所の棘の星」4 / 4・r3 54 = 「砲口の光が無い」と「星が大きい」が両方）
            → 分けるのは大きさでなく、カメラから近い（自機 = 後ろから見る）か遠い（横から見る）か
   直す事:
   1. 欠片の材 = 面の向きで色相が動く（陰 = 深い紫寄り → 中 = チームの色 → 明 = 白へ寄る淡い色）+ 1 つの向きの面だけ白く照る
   2. 欠片の形 = 六角柱のかけら（片方は尖った先・片方は斜めに折れた面）= 盤面の結晶と同じ形の言葉。22 面
   3. 弾の筋 = 槍の形（頭は尖る・尾へ細る・明るさは頭から尾へ落ちる）= 近い側（尾）が細い = 自機の前を塞がない
   4. 砲口 = カメラから 12 m より近い砲口は小さい版（Muzzle2o）・遠い砲口は前の大きさ（r2）へ戻す
   5. 倒れた後 = ゆっくり昇る小さい火の粉（1.6 秒後に残る光）・散弾の筋を短く太く
   py -3 -X utf8 tools/look/cc_final/p210_vfx_p1_round4.py"""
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


def cut(t, a, b, new, name):
    """a で始まり b の直前で終わる範囲を new に置き換える（範囲に他の定義が混じっていないかを行数で確かめる）"""
    if t.count(a) != 1 or t.count(b) != 1:
        raise SystemExit("cut の鍵 %d・%d in %s" % (t.count(a), t.count(b), name))
    a0, a1 = t.index(a), t.index(b)
    old = t[a0:a1]
    print("  置き換える範囲 %s: %d 行（頭 = %s）" % (name, old.count("\n"), old.split("\n")[0][:60]))
    return t[:a0] + new + t[a1:], old


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    t = io.open(P22, encoding="utf-8").read()
    t = rep(t, 'VER = "v14"', 'VER = "v15"', "22")
    t, old = cut(t, 'P1_HLSL["TracerS"] = (', "P1_GB = {", '''P1_HLSL["TracerS"] = (
    # 弾の筋（粒）= 槍の形: x = 幅・y = 長さ（0 = 頭 = 粒の位置・1 = 尾）。頭は尖り、尾へ細る。白い芯は頭の側だけ・帯の外側に濃い縁
    "float y = saturate(UV.y); float v = abs(UV.x - 0.5) * 2.0;"
    " float tip = smoothstep(0.0, 0.07, y); float hw = max(tip * lerp(1.0, 0.05, pow(y, 0.6)), 0.02); float vv = v / hw;"
    " float along = pow(1.0 - y, 0.5); float core = pow(saturate(1.0 - vv * 3.4), 1.5) * pow(1.0 - y, 1.6) * tip;"
    " float band = (1.0 - smoothstep(0.80, 1.0, vv)) * along; float rim = smoothstep(0.45, 0.78, vv);"
    " float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 col = lerp(lerp(sat * GB, sat * 0.30, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"
    " return float4(col, saturate(max(core, band * 0.95)) * PC.a);")
''', "TracerS")
    if old.count("\n") > 9:
        raise SystemExit("TracerS の範囲が長い（他の定義が混じった）")
    t = rep(t, '"TracerS": 9.0}', '"TracerS": 6.5}', "22")
    t, old = cut(t, "def make_mat_shard_mesh(team, mpc):", "def make_mat_ghost(team, mpc):", '''SHARD_MESH_HLSL2 = (
    # N = 法線（世界）・Team。面の向きで色相が動く: 陰 = 深い紫寄り → 中 = チームの色 → 明 = 白へ寄る淡い色（盤面の結晶の淡さへ寄せる）
    "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    " float3 n = normalize(N); float f = saturate(dot(n, normalize(float3(0.35, 0.25, 0.90))) * 0.5 + 0.5);"
    " float g = pow(saturate(dot(n, normalize(float3(-0.55, 0.60, 0.40)))), 6.0);"
    " float3 deep = sat * 0.50 + float3(0.10, 0.02, 0.24);"
    " float3 mid = sat * 3.2;"
    " float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.70) * 7.5;"
    " float3 col = lerp(lerp(deep, mid, smoothstep(0.12, 0.50, f)), pale, smoothstep(0.52, 0.88, f));"
    " return lerp(col, float3(1.0, 1.0, 1.0) * 11.0, saturate(g * 1.4));")


def make_mat_shard_mesh(team, mpc):
    """メッシュの欠片と残骸（不透明・光を受けない = 作った見え・両面）
       r1〜r3 = 「原色のべた塗りの板」（3 つの材で同じ）。測ると面ごとの明暗は在った（R 150〜255）が、G・B が動かない = 赤 1 色に写る
       → 面の向きで色相を動かす（陰 = 深い紫寄り・明 = 白へ寄る淡い色）"""
    name = f"M_CC_Vfx_ShardMesh_{team}"
    path = f"{DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    nw = ex(m, unreal.MaterialExpressionVertexNormalWS, -1300, 0)
    tm = team_node(m, team, mpc, -1500, 320)
    cu = custom(m, SHARD_MESH_HLSL2, unreal.CustomMaterialOutputType.CMOT_FLOAT3, ["N", "Team"], -900, 100, "CCVfxP1ShardMesh2")
    link(nw, "", cu, "N", name)
    link(tm, "", cu, "Team", name)
    if not mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"🔴 {name}: 発光の出力がつながらない")
    mel.set_material_usage(m, unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES)
    mel.recompile_material(m)
    eal.save_asset(path)
    return path


''', "ShardMesh")

    # ── 組み立て（エディタの側）
    pb = os.path.join(X, "XGearCCVfxBuild.cpp")
    crlf_b, s = load(pb)
    s = rep(s, "// docs/93 P1: 結晶の欠片のメッシュ（細長い八面体・8 面・面ごとに頂点を分ける = 面が平らに光る）。長さ 100 cm（Z）・幅 34 × 22 cm",
            "// docs/93 P1: 結晶の欠片のメッシュ（六角柱のかけら = 片方は尖った先・片方は斜めに折れた面・22 面・面ごとに頂点を分ける = 面が平らに光る）。長さ 100 cm（Z）・幅 33 × 22 cm", "Build")
    s, old = cut(s, "\tconst FVector3f P[8] = {", "\tTVertexAttributesRef<FVector3f> Pos = At.GetVertexPositions();",
                 "\t// r3 = 細長い両錐は、どの向きでも菱形の輪郭 = 切り紙に見えた → 六角柱のかけら（0〜5 = 先の側の輪・6〜11 = 折れた側の輪〔斜め〕・12 = 先）\n"
                 "\tconst FVector3f P[13] = { FVector3f(17.f, 0.f, 22.f), FVector3f(8.f, 11.f, 26.f), FVector3f(-9.f, 10.f, 20.f), FVector3f(-16.f, -1.f, 24.f), FVector3f(-8.f, -11.f, 18.f), FVector3f(9.f, -10.f, 23.f),\n"
                 "\t                          FVector3f(15.f, 0.f, -34.f), FVector3f(7.f, 10.f, -30.f), FVector3f(-8.f, 9.f, -38.f), FVector3f(-14.f, -1.f, -46.f), FVector3f(-7.f, -10.f, -50.f), FVector3f(8.f, -9.f, -42.f),\n"
                 "\t                          FVector3f(3.f, -2.f, 50.f) };\n", "欠片の点")
    if old.count("\n") != 2:
        raise SystemExit("欠片の点の範囲が 2 行でない")
    s = rep(s, "\tfor (int32 k = 0; k < 6; ++k) { const int32 a = 2 + k, b = 2 + (k + 1) % 6; Tri(0, a, b); Tri(1, b, a); }\n",
            "\tfor (int32 k = 0; k < 6; ++k)\n\t{\n\t\tconst int32 t0 = k, t1 = (k + 1) % 6, b0 = 6 + k, b1 = 6 + (k + 1) % 6;\n"
            "\t\tTri(b0, b1, t1); Tri(b0, t1, t0);   // 柱の側面\n\t\tTri(12, t0, t1);                    // 先\n\t}\n"
            "\tfor (int32 k = 1; k < 5; ++k) { Tri(6, 6 + k, 7 + k); }   // 折れた面（斜め）\n", "Build")
    s = rep(s, "\treturn bOk && NTri == 12;\n", "\treturn bOk && NTri == 22;\n", "Build")
    for a, b in (
        ("SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f) });",
         "SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),\n"
         "\t\t                          SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });   // ゆっくり昇る小さい火の粉（r3 = 1.6 秒後に残る光が無い）"),
        ("TracerSprite(22000.f, 0.33f, 20.f, 240.f)", "TracerSprite(22000.f, 0.33f, 28.f, 150.f)"),
        # 遠い砲口（横から見る・18 m）= r2 の大きさへ戻す。火花は r3 の少なく短い物のまま
        ('Add(TEXT("Muzzle2_Pulse"),  { FlashT(54.f, 0.07f)', 'Add(TEXT("Muzzle2_Pulse"),  { FlashT(76.f, 0.08f)'),
        ('Add(TEXT("Muzzle2_Heavy"),  { FlashT(96.f, 0.10f)', 'Add(TEXT("Muzzle2_Heavy"),  { FlashT(130.f, 0.12f)'),
        ('Add(TEXT("Muzzle2_Needle"), { FlashT(40.f, 0.06f)', 'Add(TEXT("Muzzle2_Needle"), { FlashT(50.f, 0.07f)'),
        ('Add(TEXT("Muzzle2_Dart"),   { FlashT(50.f, 0.08f)', 'Add(TEXT("Muzzle2_Dart"),   { FlashT(64.f, 0.09f)'),
    ):
        s = rep(s, a, b, "Build")
    s = rep(s, '\t\tAdd(TEXT("Muzzle2_Arc"),    { FlashT(84.f, 0.08f), SparksT(6, 0.05f, 0.12f, 1600.f, 3000.f, 30.f, 8.f, 12.f, 12.f, 28.f, 0.f) });\n',
            '\t\tAdd(TEXT("Muzzle2_Arc"),    { FlashT(120.f, 0.09f), SparksT(6, 0.05f, 0.12f, 1600.f, 3000.f, 30.f, 8.f, 12.f, 12.f, 28.f, 0.f) });\n'
            '\t\t// 近い砲口（カメラから 12 m より近い = 自機を後ろから見る）= 小さい光条 + 前へ出る短い筋だけ（r2・r3 = 照準の所の「棘の星」）\n'
            '\t\tAdd(TEXT("Muzzle2o_Pulse"),  { FlashT(34.f, 0.06f), SparksT(2, 0.05f, 0.09f, 1400.f, 2400.f, 8.f, 6.f, 10.f, 10.f, 22.f, 0.f) });\n'
            '\t\tAdd(TEXT("Muzzle2o_Heavy"),  { FlashT(56.f, 0.08f), SparksT(4, 0.07f, 0.14f, 1200.f, 2600.f, 16.f, 8.f, 14.f, 14.f, 32.f, 0.f) });\n'
            '\t\tAdd(TEXT("Muzzle2o_Needle"), { FlashT(26.f, 0.05f), SparksT(2, 0.05f, 0.08f, 2400.f, 3600.f, 3.f, 5.f, 16.f, 7.f, 32.f, 0.f) });\n'
            '\t\tAdd(TEXT("Muzzle2o_Dart"),   { FlashT(32.f, 0.07f), SparksT(2, 0.07f, 0.12f, 700.f, 1300.f, 30.f, 6.f, 10.f, 10.f, 22.f, 0.f) });\n'
            '\t\tAdd(TEXT("Muzzle2o_Arc"),    { FlashT(52.f, 0.07f), SparksT(4, 0.05f, 0.10f, 1600.f, 3000.f, 26.f, 6.f, 10.f, 10.f, 24.f, 0.f) });\n', "Build")

    # ── 実行時（見えだけ = 判定に触れない）: 砲口の系を、カメラからの距離で選ぶ
    pv = os.path.join(X, "XGearCCVfx.cpp")
    crlf_v, v = load(pv)
    v = rep(v, '#include "Engine/World.h"\n', '#include "Engine/World.h"\n#include "GameFramework/PlayerController.h"   // p210: 砲口の系をカメラからの距離で選ぶ\n', "Vfx")
    v = rep(v, '\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT("%s_%s"), (XGearCCCfg::FxP1() & 2) ? TEXT("Muzzle2") : TEXT("Muzzle"), WeaponKey(Weapon)), Team, LocalTeam),',
            '\t// p210: カメラから 12 m より近い砲口（= 自機を後ろから見る）は小さい版。r2 = 76 で「照準の所の棘の星」・r3 = 54 で「砲口の光が無い」= 分けるのは大きさでなく近さ\n'
            '\tconst TCHAR* MuzzleKey = TEXT("Muzzle");\n'
            '\tif (XGearCCCfg::FxP1() & 2)\n\t{\n\t\tMuzzleKey = TEXT("Muzzle2");\n'
            '\t\tif (const APlayerController* PC = W->GetFirstPlayerController())\n\t\t{\n\t\t\tFVector Cp; FRotator Cr; PC->GetPlayerViewPoint(Cp, Cr);\n'
            '\t\t\tif (FVector::DistSquared(Cp, Pos) < FMath::Square(1200.0)) { MuzzleKey = TEXT("Muzzle2o"); }\n\t\t}\n\t}\n'
            '\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT("%s_%s"), MuzzleKey, WeaponKey(Weapon)), Team, LocalTeam),', "Vfx")
    v = rep(v, '\t                                TEXT("Muzzle2_Pulse"), TEXT("Muzzle2_Heavy"), TEXT("Muzzle2_Needle"), TEXT("Muzzle2_Dart"), TEXT("Muzzle2_Arc"),\n',
            '\t                                TEXT("Muzzle2_Pulse"), TEXT("Muzzle2_Heavy"), TEXT("Muzzle2_Needle"), TEXT("Muzzle2_Dart"), TEXT("Muzzle2_Arc"),\n'
            '\t                                TEXT("Muzzle2o_Pulse"), TEXT("Muzzle2o_Heavy"), TEXT("Muzzle2o_Needle"), TEXT("Muzzle2o_Dart"), TEXT("Muzzle2o_Arc"),\n', "Vfx")

    for p, crlf, body in ((pb, crlf_b, s), (pv, crlf_v, v)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    io.open(P22, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 22 → v15")
    return 0


if __name__ == "__main__":
    sys.exit(main())
