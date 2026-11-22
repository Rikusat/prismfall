# -*- coding: utf-8 -*-
"""p200 — docs/93 P1 1 ラウンド目の直し 2（r1b の近くの枚を見た物）:
   ・弾の帯: LocationBasedRibbon は 1 本も描かれなかった（世界の座標・部品は動かしている = 原因は雛形の中 = 欄からは直せない）
       → 動いている火花と同じ作りへ = 速度に沿って伸びる粒 1 つ（DirectionalBurst・弾と同じ速さで自分で飛ぶ）。弾が止まったら部品ごと即座に消す。
         誘導ダート（曲がる）は粒が真っすぐ飛ぶので、この版では帯を出さない（前の四角のまま）。
   ・残骸と写しの材は、撃破の瞬間でなく器の最初の Tick で読む（最初の 1 回だけ既定の材で茶色に写った）
   ・色: チームの色の 3 乗を最大の成分でならす = 濃い色（味方の青が白く飛んでいた）・芯は細く・メッシュの欠片の白い照り返しを弱く
   py -3 -X utf8 tools/look/cc_final/p200_vfx_p1_tune2.py"""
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
        ("\tFEm Ribbon(float WidthCm, float Life)\n\t{\n",
         "\t// 弾の筋（速度に沿って伸びる粒 1 つ）= DirectionalBurst + 材「TracerS」。弾と同じ速さで自分で飛ぶ（部品を毎フレーム動かさない）\n"
         "\t//   長さ・幅 = 画に出る大きさ cm（雛形は速い粒を 幅 × 1.2・長さ × 3.3 へ伸ばす = その分を割って入れる）\n"
         "\tFEm TracerSprite(float SpeedCmS, float Life, float WidthCm, float LenCm)\n"
         "\t{\n"
         "\t\tFEm E; E.Template = TEXT(\"DirectionalBurst\"); E.Mat = TEXT(\"TracerS\");\n"
         "\t\tE.Ov = { OI(TEXT(\"SpawnBurst_Instantaneous.Spawn Count\"), 1), OF(TEXT(\"InitializeParticle.Lifetime Min\"), Life), OF(TEXT(\"InitializeParticle.Lifetime Max\"), Life),\n"
         "\t\t         OF(TEXT(\"RandomRangeFloat001.Minimum\"), SpeedCmS), OF(TEXT(\"RandomRangeFloat001.Maximum\"), SpeedCmS), OF(TEXT(\"AddVelocity.Cone Angle\"), 0.01f),\n"
         "\t\t         OF(TEXT(\"AddVelocity.Speed Falloff From Cone Axis\"), 0.f),\n"
         "\t\t         O2(TEXT(\"InitializeParticle.Sprite Size Min\"), WidthCm / 1.2f, LenCm / 3.3f), O2(TEXT(\"InitializeParticle.Sprite Size Max\"), WidthCm / 1.2f, LenCm / 3.3f),\n"
         "\t\t         O3(TEXT(\"GravityForce.Gravity\"), 0.f, 0.f, 0.f), OF(TEXT(\"EmitterState.Loop Duration\"), Life + 0.05f),\n"
         "\t\t         OF(TEXT(\"SolveForcesAndVelocity.Speed Limit\"), 40000.f) };\n"
         "\t\treturn E;\n"
         "\t}\n"
         "\t[[maybe_unused]] FEm Ribbon(float WidthCm, float Life)   // 🔴 p200: この雛形の帯は 1 本も描かれなかった（記録として残す・表では使わない）\n\t{\n"),
        ("\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1500.f, 0.20f), SparksT(30, 0.32f, 0.75f, 1400.f, 3800.f, 170.f, 40.f, 120.f, 80.f, 260.f, -500.f),\n",
         "\t\tAdd(TEXT(\"Kill2\"),      { FlashT(1300.f, 0.20f), SparksT(26, 0.32f, 0.75f, 1400.f, 3800.f, 170.f, 26.f, 110.f, 52.f, 230.f, -500.f),\n"),
        ("\t\t                          SparksT(10, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 46.f, 300.f, 80.f, 600.f, 0.f) });\n",
         "\t\t                          SparksT(8, 0.50f, 0.95f, 1600.f, 4200.f, 6.f, 30.f, 300.f, 56.f, 600.f, 0.f) });\n"),
        ("\t\tAdd(TEXT(\"Tracer_Pulse\"),  { Ribbon(46.f, 0.060f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { Ribbon(90.f, 0.130f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { Ribbon(22.f, 0.110f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Dart\"),   { Ribbon(36.f, 0.320f) });\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { Ribbon(26.f, 0.045f) });\n",
         "\t\t//   速さ = XGearCCTuning の主射撃の表（m/s × 100）・寿命 = 射程 ÷ 速さ × 1.6（飛んでいる間は薄れ切らない・止まったら部品ごと消す）\n"
         "\t\tAdd(TEXT(\"Tracer_Pulse\"),  { TracerSprite(17000.f, 1.04f, 44.f, 620.f) });    // 短く明るい・間が詰まる\n"
         "\t\tAdd(TEXT(\"Tracer_Heavy\"),  { TracerSprite(11000.f, 1.31f, 90.f, 900.f) });    // 太い 1 発\n"
         "\t\tAdd(TEXT(\"Tracer_Needle\"), { TracerSprite(19000.f, 0.84f, 20.f, 1500.f) });   // 髪の毛ほどの長い線\n"
         "\t\tAdd(TEXT(\"Tracer_Arc\"),    { TracerSprite(22000.f, 0.33f, 26.f, 380.f) });    // 短い火花の筋（6 粒）\n"),
    ])
    cpp("XGearCCVfx.cpp", [
        ("\tif (!On(W) || (XGearCCCfg::FxP1() & 2) == 0) { return nullptr; }\n",
         "\tif (!On(W) || (XGearCCCfg::FxP1() & 2) == 0) { return nullptr; }\n"
         "\tif (Weapon == 3) { return nullptr; }   // 誘導ダート = 曲がる（粒は真っすぐ飛ぶ = 道がずれる）= この版では帯を出さない\n"),
        ("\tC->Deactivate();   // 新しい粒を止める（残った帯は寿命で消える）\n\tFRetire R; R.C = C; R.At = W->GetTimeSeconds() + 0.6f;\n",
         "\tC->DeactivateImmediate();   // 弾が止まった = 筋の粒も即座に消す（当たった先へ突き抜けて見えない）\n\tFRetire R; R.C = C; R.At = W->GetTimeSeconds() + 0.05f;\n"),
    ])
    cpp("XGearCCCombatView.h", [
        ("\tvoid TickWreck(float Dt);\n", "\tvoid TickWreck(float Dt);\n\tvoid LoadWreckAssets();   // 器の最初の Tick で読む（撃破の瞬間に読むと、最初の 1 回だけ既定の材で写る）\n\tvoid AddWreckAt(const AXGearCCPawn* Victim, int32 LocalTeam, const FVector& Ctr);\n"),
    ])
    cpp("XGearCCCombatView.cpp", [
        ("\tTickWreck(DeltaSeconds);   // docs/93 P1 ①\n",
         "\tif (!bWreckLoaded && XGearCCVfx::On(W)) { LoadWreckAssets(); }\n\tTickWreck(DeltaSeconds);   // docs/93 P1 ①\n"),
        ("\t\tif (T.Fx.IsValid()) { T.Fx->SetWorldLocation(B2); XGearCCVfx::TracerEnd(W, T.Fx.Get()); }\n", "\t\t\tif (T.Fx.IsValid()) { XGearCCVfx::TracerEnd(W, T.Fx.Get()); }\n"),
        ("\t\t\tif (T.Fx.IsValid()) { T.Fx->SetWorldLocation(Hit.ImpactPoint); }\n", ""),
        ("\t\t\tif (T.Fx.IsValid()) { T.Fx->SetWorldLocation(B); }   // docs/93 P1 ②: 帯は部品が動いた道に残る\n", ""),
        ("\tif (!bWreckLoaded)\n\t{\n\t\tbWreckLoaded = true;\n",
         "\tLoadWreckAssets();\n"
         "\tconst FVector Ctr = Victim->GetActorLocation();\n"
         "\tAddWreckAt(Victim, LocalTeam, Ctr);\n"
         "}\n\n"
         "void AXGearCCCombatView::LoadWreckAssets()\n"
         "{\n"
         "\tif (bWreckLoaded) { return; }\n"
         "\t{\n\t\tbWreckLoaded = true;\n"),
        ("\t\t\tUE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 残骸の資産が無い（メッシュ %d・材 味方 %d・材 相手 %d・白 %d）= content の工程 22 を回す\"), WreckMesh ? 1 : 0, WreckMatA ? 1 : 0, WreckMatF ? 1 : 0, GhostMat ? 1 : 0);\n\t\t}\n\t}\n\tconst FVector Ctr = Victim->GetActorLocation();\n",
         "\t\t\tUE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 残骸の資産が無い（メッシュ %d・材 味方 %d・材 相手 %d・写し %d / %d）= content の工程 22 を回す\"), WreckMesh ? 1 : 0, WreckMatA ? 1 : 0, WreckMatF ? 1 : 0, GhostMat ? 1 : 0, GhostMatF ? 1 : 0);\n\t\t}\n\t}\n"
         "}\n\n"
         "void AXGearCCCombatView::AddWreckAt(const AXGearCCPawn* Victim, int32 LocalTeam, const FVector& Ctr)\n"
         "{\n"
         "\tUWorld* W = GetWorld();\n"
         "\tif (!W || !Victim) { return; }\n"),
    ])
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))

    P = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
    s = io.open(P, encoding="utf-8").read()

    def r2(a, b, n=1):
        nonlocal s
        if s.count(a) != n:
            raise SystemExit("anchor %d in 22: %s" % (s.count(a), a[:70]))
        s = s.replace(a, b)

    r2('VER = "v7"', 'VER = "v8"')
    # 濃い色 = チームの色の 3 乗を、最大の成分でならす（赤 = ほぼ純色・青 = 深い空色）
    SATF = "float3 t3 = Team * Team * Team; float3 sat = t3 / max(max(t3.r, t3.g), max(t3.b, 0.001));"
    r2(" float3 sat = Team * Team * 1.25; float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);", " " + SATF + " float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, core);", 3)
    r2('" float m = pow(ac, 1.6) * sqrt(al); float core = pow(ac, 5.0) * al;"', '" float m = pow(ac, 1.6) * sqrt(al); float core = pow(ac, 9.0) * al;"')
    r2('P1_GC = {"StreakT": 22.0, "FlareT": 24.0, "Tracer": 22.0}', 'P1_GC = {"StreakT": 16.0, "FlareT": 20.0, "Tracer": 16.0, "TracerS": 18.0}')
    r2('P1_GB = {"StreakT": 6.5, "FlareT": 6.5, "Tracer": 6.5}', 'P1_GB = {"StreakT": 6.5, "FlareT": 6.5, "Tracer": 6.5, "TracerS": 7.0}')
    r2('P1_GB = {', '''P1_HLSL["TracerS"] = (
    # 弾の筋（粒）: x = 幅・y = 長さ。白い芯（幅の 3 分の 1）+ 濃い色の帯・両端は細く薄く
    "float2 p = UV - 0.5; float v = abs(p.x) * 2.0; float w = saturate(1.0 - abs(p.y) * 2.0);"
    " float taper = sqrt(w); float core = pow(saturate(1.0 - v * 3.0 / max(taper, 0.05)), 1.5) * w;"
    " float band = (1.0 - smoothstep(0.50, 1.0, v / max(taper, 0.05))) * saturate(w * 5.0);"
    " ''' + SATF + ''' float3 col = lerp(sat * GB, float3(1.0, 1.0, 1.0) * GC, saturate(core * 1.5));"
    " return float4(col, saturate(max(core, band * 0.92)) * PC.a);")
P1_GB = {''')
    r2('" float3 sat = Team * Team * 1.2;"\n                   " return sat * (4.5 + 9.0 * f) + float3(1.0, 1.0, 1.0) * (g * 14.0 + pow(f, 6.0) * 12.0);")',
       '" ' + SATF + '"\n                   " return sat * (3.2 + 6.0 * f) + float3(1.0, 1.0, 1.0) * (g * 3.0 + pow(f, 6.0) * 3.0);")')
    r2('\'              " float3 sat = Team * Team * 1.25; return sat * 9.0 + float3(1.0, 1.0, 1.0) * (fr * 16.0);")',
       '\'              " ' + SATF + ' return sat * 9.0 + float3(1.0, 1.0, 1.0) * (fr * 10.0);")')
    r2('for shape in ("StreakT", "FlareT", "Tracer") for team in ("A", "F")]', 'for shape in ("StreakT", "FlareT", "Tracer", "TracerS") for team in ("A", "F")]')
    io.open(P, "w", encoding="utf-8", newline="\n").write(s)
    print("ok 22 → v8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
