# -*- coding: utf-8 -*-
"""p202 — docs/93 P1 1 ラウンド目の直し 3（r1d = 試合の距離の枚）:
   ・当たり・砲口も半透明の筋 + メッシュの欠片へ（ビット 2 = 弾の筋と一緒）: 前の粒は「輪郭だけの菱形」に写っていた（この盤面の露出で中が暗い）
   ・メッシュの欠片の吹き出す軸 = 効果の前（X）: 撃破（X = 上）・当たり（X = 面の法線）・砲口（X = 撃つ向き）。前は効果の Z = 横へ出ていた
   ・光条の芯を弱く（撃破の 0.06 秒の枚で白い丸に潰れた）・弾の筋を少し細く（カメラの脇を通る弾が太すぎた）
   py -3 -X utf8 tools/look/cc_final/p202_vfx_p1_hit_muzzle.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
    return s.replace(a, b)


def main():
    jobs = []

    def cpp(name, pairs):
        p = os.path.join(X, name)
        raw = open(p, "rb").read()
        crlf = b"\r\n" in raw
        s = raw.decode("utf-8").replace("\r\n", "\n")
        for a, b in pairs:
            s = rep(s, a, b, name)
        jobs.append((p, crlf, s))

    cpp("XGearCCVfxBuild.cpp", [
        ("\t\t         O3(TEXT(\"GravityForce.Gravity\"), 0.f, 0.f, Gz), OF(TEXT(\"Drag.Drag\"), Drag), OF(TEXT(\"EmitterState.Loop Duration\"), L1 + 0.05f),\n",
         "\t\t         O3(TEXT(\"AddVelocity.Cone Axis\"), 1.f, 0.f, 0.f),   // 吹き出す軸 = 効果の前（撃破 = 上・当たり = 面の法線・砲口 = 撃つ向き）\n"
         "\t\t         O3(TEXT(\"GravityForce.Gravity\"), 0.f, 0.f, Gz), OF(TEXT(\"Drag.Drag\"), Drag), OF(TEXT(\"EmitterState.Loop Duration\"), L1 + 0.05f),\n"),
        ("\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1300.f, 0.20f),", "\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1000.f, 0.18f),"),
        ("\t\tAdd(TEXT(\"Tracer_Pulse\"),  { TracerSprite(17000.f, 1.04f, 44.f, 620.f) });    // 短く明るい・間が詰まる\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { TracerSprite(11000.f, 1.31f, 90.f, 900.f) });    // 太い 1 発\n",
         "\t\tAdd(TEXT(\"Tracer_Pulse\"),  { TracerSprite(17000.f, 1.04f, 36.f, 620.f) });    // 短く明るい・間が詰まる\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { TracerSprite(11000.f, 1.31f, 70.f, 900.f) });    // 太い 1 発\n"),
        ("\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n",
         "\t\t// ---- docs/93 P1 ②: 砲口と当たり（ビット 2）= 半透明の光条と筋 + メッシュの欠片（輪郭だけの菱形の粒をやめる）----\n"
         "\t\tAdd(TEXT(\"Muzzle2_Pulse\"),  { FlashT(190.f, 0.09f), SparksT(5, 0.07f, 0.14f, 1400.f, 2800.f, 12.f, 12.f, 40.f, 20.f, 80.f, 0.f) });\n"
         "\t\tAdd(TEXT(\"Muzzle2_Heavy\"),  { FlashT(460.f, 0.14f), SparksT(14, 0.12f, 0.26f, 1200.f, 3000.f, 26.f, 20.f, 60.f, 36.f, 140.f, 0.f), MeshShards(5, 0.40f, 0.70f, 300.f, 700.f, 40.f, 0.06f, 0.12f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Muzzle2_Needle\"), { FlashT(120.f, 0.07f), SparksT(2, 0.06f, 0.10f, 3200.f, 4600.f, 3.f, 8.f, 100.f, 12.f, 170.f, 0.f) });\n"
         "\t\tAdd(TEXT(\"Muzzle2_Dart\"),   { FlashT(160.f, 0.10f), SparksT(3, 0.12f, 0.20f, 700.f, 1300.f, 42.f, 12.f, 30.f, 20.f, 54.f, 0.f) });\n"
         "\t\tAdd(TEXT(\"Muzzle2_Arc\"),    { FlashT(300.f, 0.10f), SparksT(14, 0.07f, 0.16f, 1600.f, 3400.f, 36.f, 12.f, 36.f, 20.f, 80.f, 0.f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Pulse\"),  { FlashT(220.f, 0.10f), SparksT(8, 0.18f, 0.36f, 700.f, 1900.f, 60.f, 12.f, 36.f, 22.f, 80.f, -700.f), MeshShards(3, 0.50f, 0.90f, 250.f, 600.f, 60.f, 0.06f, 0.12f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Heavy\"),  { FlashT(700.f, 0.16f), SparksT(24, 0.28f, 0.60f, 1000.f, 3200.f, 85.f, 20.f, 60.f, 36.f, 150.f, -600.f), MeshShards(14, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.10f, 0.26f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Needle\"), { FlashT(140.f, 0.08f), SparksT(3, 0.12f, 0.20f, 1100.f, 2200.f, 18.f, 8.f, 70.f, 12.f, 120.f, 0.f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Dart\"),   { FlashT(200.f, 0.10f), SparksT(5, 0.14f, 0.28f, 600.f, 1500.f, 70.f, 12.f, 30.f, 20.f, 60.f, -500.f), MeshShards(5, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.06f, 0.14f, -980.f, 0.6f) });\n"
         "\t\tAdd(TEXT(\"Hit2_Arc\"),    { FlashT(160.f, 0.08f), SparksT(8, 0.14f, 0.28f, 1000.f, 2600.f, 75.f, 12.f, 30.f, 20.f, 66.f, -800.f) });\n"
         "\t\t// ---- 状態 4 つ（docs/92 §2 の色・機体の上に 0.4 秒ごとに出す）----\n"),
    ])
    cpp("XGearCCVfx.cpp", [
        ("\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"Muzzle_%s\"), WeaponKey(Weapon)), Team, LocalTeam),",
         "\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"%s_%s\"), (XGearCCCfg::FxP1() & 2) ? TEXT(\"Muzzle2\") : TEXT(\"Muzzle\"), WeaponKey(Weapon)), Team, LocalTeam),"),
        ("\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"Hit_%s\"), WeaponKey(Weapon)), Team, LocalTeam),",
         "\tUNiagaraSystem* S = Load(GameP(*FString::Printf(TEXT(\"%s_%s\"), (XGearCCCfg::FxP1() & 2) ? TEXT(\"Hit2\") : TEXT(\"Hit\"), WeaponKey(Weapon)), Team, LocalTeam),"),
        ("\t                                TEXT(\"Tracer_Pulse\"), TEXT(\"Tracer_Heavy\"), TEXT(\"Tracer_Needle\"), TEXT(\"Tracer_Arc\") };\n",
         "\t                                TEXT(\"Tracer_Pulse\"), TEXT(\"Tracer_Heavy\"), TEXT(\"Tracer_Needle\"), TEXT(\"Tracer_Arc\"),\n"
         "\t                                TEXT(\"Muzzle2_Pulse\"), TEXT(\"Muzzle2_Heavy\"), TEXT(\"Muzzle2_Needle\"), TEXT(\"Muzzle2_Dart\"), TEXT(\"Muzzle2_Arc\"),\n"
         "\t                                TEXT(\"Hit2_Pulse\"), TEXT(\"Hit2_Heavy\"), TEXT(\"Hit2_Needle\"), TEXT(\"Hit2_Dart\"), TEXT(\"Hit2_Arc\") };\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    P = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
    s = io.open(P, encoding="utf-8").read()
    s = rep(s, 'VER = "v8"', 'VER = "v9"', "22")
    s = rep(s, 'P1_GC = {"StreakT": 16.0, "FlareT": 20.0, "Tracer": 16.0, "TracerS": 18.0}', 'P1_GC = {"StreakT": 16.0, "FlareT": 11.0, "Tracer": 16.0, "TracerS": 18.0}   # 光条の芯 20 は白い丸に潰れた（r1d）', "22")
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok 22 → v9")
    return 0


if __name__ == "__main__":
    sys.exit(main())
