# -*- coding: utf-8 -*-
"""p213 — docs/93 P1（VFX）5 ラウンド目（最後の 1 回）= 4 ラウンド目の批評（crit/r4_summary.md）と敵役（crit/r4_adversary.md）の指摘を直す。
   4 ラウンド目で落ちた物 = V4（敵味方）: 欠片の明るい面と青い筋が白へ寄り、白い結晶の前でチームの色が弱くなった。
   1. 欠片の材 = 明るい面を白へ寄せない（チームの色のまま明るく）・白く照る面を狭く弱く。色相の動きは 陰（深い紫寄り）→ 中 → 明 のまま
   2. 弾の帯 = 色を濃く（色の 2 乗 = 白の上でも青が青のまま）・細い針と誘導ダートを太く
   3. 近い砲口（自機）= 小さくしすぎた（3 / 3「砲口に光が無い」）→ 2 ラウンド目の星（76）と 4 ラウンド目（34）の間へ
   4. 当たり = 光条と欠片を大きく（当たりと外れが見分けられない 3 / 3）
   5. 倒れた後 = 火の粉を大きく・上へ抜ける筋が画面の上端まで伸びない速さに
   6. 残骸 = 太さと長さをばらつかせる（そろいすぎ = 積み木）〔実行時・見えだけ〕
   py -3 -X utf8 tools/look/cc_final/p213_vfx_p1_round5.py"""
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


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def main():
    t = io.open(P22, encoding="utf-8").read()
    for a, b in (
        ('VER = "v17"', 'VER = "v18"'),
        ('" float3 pale = lerp(sat, float3(1.0, 1.0, 1.0), 0.20) * 4.6;"', '" float3 pale = sat * 3.8 + float3(0.14, 0.14, 0.14);"'),
        ('" float g = pow(saturate(dot(n, normalize(float3(-0.55, 0.60, 0.40)))), 6.0);"', '" float g = pow(saturate(dot(n, normalize(float3(-0.55, 0.60, 0.40)))), 12.0);"'),
        ('" return lerp(col, float3(1.0, 1.0, 1.0) * 8.0, saturate(g * 1.0));")', '" return lerp(col, sat * 3.0 + float3(1.0, 1.0, 1.0) * 3.0, saturate(g));")'),
        ('" float3 mid = sat * 3.2;"', '" float3 mid = sat * 2.4;"'),
        # 弾の帯 = 色の 2 乗（白の上でも青が青のまま）
        ('" float3 col = lerp(lerp(sat * GB, sat * 0.30, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"\n    " return float4(col, saturate(max(core, band * 0.95)) * PC.a);")\nP1_GB',
         '" float3 s2 = sat * sat; float3 col = lerp(lerp(s2 * GB, s2 * 0.22, rim), float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.4));"\n    " return float4(col, saturate(max(core, band * 0.97)) * PC.a);")\nP1_GB'),
        ('"TracerS": 2.4}', '"TracerS": 2.8}'),
    ):
        t = rep(t, a, b, "22")

    pb = os.path.join(X, "XGearCCVfxBuild.cpp")
    crlf_b, s = load(pb)
    for a, b in (
        ("TracerSprite(19000.f, 0.84f, 16.f, 900.f)", "TracerSprite(19000.f, 0.84f, 24.f, 900.f)"),
        ("TracerSprite(9000.f, 0.14f, 24.f, 640.f)", "TracerSprite(9000.f, 0.14f, 30.f, 640.f)"),
        ('Add(TEXT("Muzzle2o_Pulse"),  { FlashT(34.f, 0.06f)', 'Add(TEXT("Muzzle2o_Pulse"),  { FlashT(48.f, 0.07f)'),
        ('Add(TEXT("Muzzle2o_Heavy"),  { FlashT(56.f, 0.08f)', 'Add(TEXT("Muzzle2o_Heavy"),  { FlashT(74.f, 0.09f)'),
        ('Add(TEXT("Muzzle2o_Needle"), { FlashT(26.f, 0.05f)', 'Add(TEXT("Muzzle2o_Needle"), { FlashT(36.f, 0.06f)'),
        ('Add(TEXT("Muzzle2o_Dart"),   { FlashT(32.f, 0.07f)', 'Add(TEXT("Muzzle2o_Dart"),   { FlashT(44.f, 0.08f)'),
        ('Add(TEXT("Muzzle2o_Arc"),    { FlashT(52.f, 0.07f)', 'Add(TEXT("Muzzle2o_Arc"),    { FlashT(66.f, 0.08f)'),
        ("{ FlashT(120.f, 0.08f), SparksT(12, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(6, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.10f, 0.20f, -980.f, 0.6f) });",
         "{ FlashT(170.f, 0.09f), SparksT(12, 0.20f, 0.42f, 700.f, 2000.f, 75.f, 12.f, 22.f, 22.f, 60.f, -700.f), MeshShards(8, 0.50f, 0.95f, 250.f, 650.f, 65.f, 0.16f, 0.32f, -980.f, 0.6f) });"),
        ("MeshShards(16, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.16f, 0.38f, -980.f, 0.6f) });", "MeshShards(16, 0.70f, 1.30f, 500.f, 1400.f, 70.f, 0.22f, 0.50f, -980.f, 0.6f) });"),
        ("{ FlashT(80.f, 0.07f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(3, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.08f, 0.14f, -980.f, 0.6f) });",
         "{ FlashT(120.f, 0.08f), SparksT(6, 0.14f, 0.26f, 1100.f, 2200.f, 30.f, 8.f, 30.f, 14.f, 70.f, 0.f), MeshShards(5, 0.40f, 0.75f, 250.f, 600.f, 55.f, 0.14f, 0.26f, -980.f, 0.6f) });"),
        ("{ FlashT(110.f, 0.09f), SparksT(9, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(6, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.10f, 0.20f, -980.f, 0.6f) });",
         "{ FlashT(150.f, 0.09f), SparksT(9, 0.18f, 0.34f, 600.f, 1600.f, 72.f, 12.f, 20.f, 20.f, 54.f, -500.f), MeshShards(8, 0.50f, 0.90f, 300.f, 800.f, 60.f, 0.16f, 0.30f, -980.f, 0.6f) });"),
        ("{ FlashT(90.f, 0.07f), SparksT(9, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(3, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.08f, 0.14f, -980.f, 0.6f) });",
         "{ FlashT(110.f, 0.08f), SparksT(9, 0.16f, 0.30f, 1000.f, 2600.f, 75.f, 10.f, 18.f, 18.f, 50.f, -800.f), MeshShards(4, 0.40f, 0.70f, 250.f, 600.f, 60.f, 0.12f, 0.22f, -980.f, 0.6f) });"),
        ("SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),", "SparksT(3, 0.50f, 0.95f, 900.f, 2200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),"),
        ("SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });", "SparksT(14, 1.40f, 2.80f, 60.f, 260.f, 70.f, 18.f, 14.f, 32.f, 26.f, 140.f) });"),
    ):
        s = rep(s, a, b, "Build")

    # 実行時（見えだけ）: 残骸の太さと長さをばらつかせる
    pc = os.path.join(X, "XGearCCCombatView.cpp")
    crlf_c, c = load(pc)
    c = rep(c, "\t\t\tCk.Scale = Rs.FRandRange(1.0f, 1.9f);\n",
            "\t\t\tCk.Scale = Rs.FRandRange(0.7f, 1.9f);\n"
            "\t\t\tCk.Shape = FVector(Rs.FRandRange(0.55f, 1.5f), Rs.FRandRange(0.5f, 1.4f), Rs.FRandRange(0.45f, 1.3f));   // p213: 太さと長さをばらつかせる（r4 = そろいすぎ = 積み木）\n", "View")
    c = rep(c, "\t\t\tC->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);\n\t\t\tC->SetWorldScale3D(FVector(Ck.Scale));\n\t\t\tC->SetVisibility(true);\n\t\t\tChunks.Add(Ck);\n\t\t\t++NChunks;\n",
            "\t\t\tC->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);\n\t\t\tC->SetWorldScale3D(Ck.Shape * Ck.Scale);\n\t\t\tC->SetVisibility(true);\n\t\t\tChunks.Add(Ck);\n\t\t\t++NChunks;\n", "View")
    c = rep(c, "\t\tC->SetWorldScale3D(FVector(K.Scale * Fade));\n", "\t\tC->SetWorldScale3D(K.Shape * (K.Scale * Fade));\n", "View")
    ph = os.path.join(X, "XGearCCCombatView.h")
    crlf_h, h = load(ph)
    h = rep(h, "FRotator Rot = FRotator::ZeroRotator, Spin = FRotator::ZeroRotator;\n", "FRotator Rot = FRotator::ZeroRotator, Spin = FRotator::ZeroRotator; FVector Shape = FVector::OneVector;\n", "View.h")

    for p, crlf, body in ((pb, crlf_b, s), (pc, crlf_c, c), (ph, crlf_h, h)):
        if crlf:
            body = body.replace("\n", "\r\n")
        open(p, "wb").write(body.encode("utf-8"))
        print("ok", os.path.basename(p))
    io.open(P22, "w", encoding="utf-8", newline="\n").write(t)
    print("ok 22 → v18")
    return 0


if __name__ == "__main__":
    sys.exit(main())
