# -*- coding: utf-8 -*-
"""p235 — 宿題（docs/78 §5p の文・REPORT_beta_P1 の最後）: 効果と色の殻の明るさを、盤面の露出に合わせる。
   前 = 明るさは盤面 B の露出（手動・偏り −0.75）に合わせた定数 = 露出の違う盤面（盤面 A = 偏り +1.0）では約 3.4 倍 明るく写った（色の殻が強すぎる）。
   後 = 効果の材の発光 × MPC_XGearCCVfx.ExpK・色の殻と味方の影の Glow × ExpK。ExpK = 2 ^（基準の偏り −0.75 − その盤面の偏り）。盤面 B = 1.000（画素は変わらない）。
        偏り = 境界なしの後処理の AutoExposureBias（盤面 A・B とも手動の露出 = 物理カメラの露出は切）。xgear.CCFxExpAuto 0 = 前の定数（ExpK 1）。
   content 22（v24）を建て直す。py -3 -X utf8 tools/look/cc_final/p235_fx_exposure.py"""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs, regex=None):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:100]))
        s = s.replace(a, b)
    if regex:
        pat, rep_, want = regex
        s, n = re.subn(pat, rep_, s)
        if n != want:
            raise SystemExit("regex %d（期待 %d）in %s" % (n, want, os.path.basename(path)))
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ---- content 22: MPC に ExpK・全部の効果の材の発光に掛ける
edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ('VER = "v23"', 'VER = "v24"'),
    ("    mpc.set_editor_property(\"vector_parameters\", vs)\n    eal.save_asset(path)\n    return mpc\n",
     "    mpc.set_editor_property(\"vector_parameters\", vs)\n"
     "    # p235: 効果の明るさを露出に合わせる倍率（C++ が盤面の露出の偏りから書く・盤面 B = 1）\n"
     "    sp = unreal.CollectionScalarParameter()\n"
     "    sp.set_editor_property(\"parameter_name\", \"ExpK\")\n"
     "    sp.set_editor_property(\"default_value\", 1.0)\n"
     "    mpc.set_editor_property(\"scalar_parameters\", [sp])\n"
     "    eal.save_asset(path)\n"
     "    global _MPC_OBJ\n"
     "    _MPC_OBJ = mpc\n"
     "    return mpc\n"),
    ("def link(a, pin, b, name, what):\n",
     "_MPC_OBJ = None\n\n\n"
     "def expk(m, src):\n"
     "    \"\"\"p235: 発光 × MPC.ExpK（露出の違う盤面でも同じ明るさに写す）\"\"\"\n"
     "    cp = ex(m, unreal.MaterialExpressionCollectionParameter, 300, 900)\n"
     "    cp.set_editor_property(\"collection\", _MPC_OBJ)\n"
     "    cp.set_editor_property(\"parameter_name\", \"ExpK\")\n"
     "    mu = ex(m, unreal.MaterialExpressionMultiply, 480, 860)\n"
     "    link(src, \"\", mu, \"A\", \"ExpK\")\n"
     "    link(cp, \"\", mu, \"B\", \"ExpK\")\n"
     "    return mu\n\n\n"
     "def link(a, pin, b, name, what):\n"),
], regex=(r"mel\.connect_material_property\((\w+), \"\", unreal\.MaterialProperty\.MP_EMISSIVE_COLOR\)",
          r'mel.connect_material_property(expk(m, \1), "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)', 5))

# ---- C++
edit(os.path.join(X, "XGearCCTuning.h"), [
    ("\tconstexpr int32 BoardV2Default = 31;\n",
     "\tconstexpr int32 BoardV2Default = 31;\n"
     "\t// p235: 効果・色の殻・味方の影の明るさの定数を合わせた露出の偏り（盤面 B = 手動の露出 −0.75）。ほかの盤面では 2^（これ − その盤面の偏り）を掛ける\n"
     "\tconstexpr float FxRefEV = -0.75f;\n"),
])
edit(os.path.join(X, "XGearCCVfx.h"), [
    ("\tbool On(const class UWorld* W);   // Niagara の効果を出すか（xgear.CCFxLook 2・描く所だけ）\n",
     "\tbool On(const class UWorld* W);   // Niagara の効果を出すか（xgear.CCFxLook 2・描く所だけ）\n"
     "\tfloat ExpK(class UWorld* W);      // p235: 効果の明るさの倍率（盤面の露出の偏りから・盤面 B = 1）。1 秒に 1 回読む\n"
     "\tfloat ExpKLast();                 // 最後に読んだ値（鍵に使う）\n"),
])
edit(os.path.join(X, "XGearCCVfx.cpp"), [
    ("#include \"Engine/World.h\"\n", "#include \"Engine/World.h\"\n#include \"Engine/PostProcessVolume.h\"   // p235: 盤面の露出の偏り\n#include \"XGearCCTuning.h\"\n"),
    ("\tint32 GMaxLive = 96;\n",
     "\tint32 GFxExpAuto = 1;\n"
     "\tFAutoConsoleVariableRef CVarFxExpAuto(TEXT(\"xgear.CCFxExpAuto\"), GFxExpAuto, TEXT(\"CC p235: 効果・色の殻・味方の影の明るさを盤面の露出に合わせる（1 = 既定 = 2^（−0.75 − 露出の偏り）を掛ける・盤面 B = 1 / 0 = 前の定数のまま）\"));\n"
     "\tfloat GExpKCached = 1.f;\n"
     "\tint32 GMaxLive = 96;\n"),
    ("\t// チームの色を材の表（MPC）へ: 青の候補を替えても効果の色が付いて来る\n\tvoid PushTeamColors(UWorld* W)\n",
     "\t// p235: 効果の明るさの倍率 = 2^（基準の偏り − この盤面の偏り）。偏り = 境界なしの後処理の AutoExposureBias（手動の露出）\n"
     "\tfloat ExpK(UWorld* W)\n"
     "\t{\n"
     "\t\tstatic double LastT = -10.0;\n"
     "\t\tstatic TWeakObjectPtr<const UWorld> Wc;\n"
     "\t\tconst double NowT = FPlatformTime::Seconds();\n"
     "\t\tif (Wc.Get() == W && NowT - LastT < 1.0) { return GExpKCached; }\n"
     "\t\tWc = W;\n"
     "\t\tLastT = NowT;\n"
     "\t\tfloat K = 1.f, Bias = XGearCC::FxRefEV;\n"
     "\t\tint32 NPpv = 0;\n"
     "\t\tif (GFxExpAuto != 0 && W)\n"
     "\t\t{\n"
     "\t\t\tfor (TActorIterator<APostProcessVolume> It(W); It; ++It)\n"
     "\t\t\t{\n"
     "\t\t\t\tif (!It->bUnbound || !It->bEnabled || !It->Settings.bOverride_AutoExposureBias) { continue; }\n"
     "\t\t\t\tif (NPpv == 0) { Bias = It->Settings.AutoExposureBias; }\n"
     "\t\t\t\t++NPpv;\n"
     "\t\t\t}\n"
     "\t\t\tK = FMath::Clamp(FMath::Pow(2.f, XGearCC::FxRefEV - Bias), 0.1f, 4.f);\n"
     "\t\t}\n"
     "\t\tstatic bool bLogged = false;\n"
     "\t\tif (!bLogged || !FMath::IsNearlyEqual(K, GExpKCached, 1e-3f))\n"
     "\t\t{\n"
     "\t\t\tbLogged = true;\n"
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 効果の明るさの倍率（p235・xgear.CCFxExpAuto %d）: %.3f（前 %.3f）= 2^（基準の偏り %.2f − この盤面の露出の偏り %.2f）・境界なしの後処理 %d 個\"),\n"
     "\t\t\t       GFxExpAuto, K, GExpKCached, XGearCC::FxRefEV, Bias, NPpv);\n"
     "\t\t}\n"
     "\t\tGExpKCached = K;\n"
     "\t\treturn K;\n"
     "\t}\n"
     "\tfloat ExpKLast() { return GExpKCached; }\n\n"
     "\t// チームの色を材の表（MPC）へ: 青の候補を替えても効果の色が付いて来る\n\tvoid PushTeamColors(UWorld* W)\n"),
    ("\t\tUKismetMaterialLibrary::SetVectorParameterValue(W, Mpc.Get(), TEXT(\"TeamFoe\"), XGearCCCfg::TeamColor(1 - Lt, Lt));\n",
     "\t\tUKismetMaterialLibrary::SetVectorParameterValue(W, Mpc.Get(), TEXT(\"TeamFoe\"), XGearCCCfg::TeamColor(1 - Lt, Lt));\n"
     "\t\tUKismetMaterialLibrary::SetScalarParameterValue(W, Mpc.Get(), TEXT(\"ExpK\"), ExpK(W));   // p235\n"),
])
edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("static float XGearCCTintKey() { return GXGearCCTintWash + GXGearCCTintWashMine * 7.f + GXGearCCTintGlow * 31.f + GXGearCCTintRimPow * 113.f + GXGearCCTintRimOp * 517.f; }",
     "static float XGearCCTintKey() { return GXGearCCTintWash + GXGearCCTintWashMine * 7.f + GXGearCCTintGlow * 31.f + GXGearCCTintRimPow * 113.f + GXGearCCTintRimOp * 517.f + XGearCCVfx::ExpKLast() * 1009.f; }   // p235: 露出の倍率が変わったら塗り直す"),
    ("\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Glow\"), FMath::Clamp(GXGearCCTintGlow, 0.f, 12.f));\n",
     "\t\t\t\tTeamRimMID->SetScalarParameterValue(TEXT(\"Glow\"), FMath::Clamp(GXGearCCTintGlow, 0.f, 12.f) * XGearCCVfx::ExpK(GetWorld()));   // p235: 露出に合わせる\n"),
    ("\t\tAllySilMID->SetScalarParameterValue(TEXT(\"Glow\"), FMath::Clamp(GXGearCCAllySilGlow, 0.f, 12.f));\n",
     "\t\tAllySilMID->SetScalarParameterValue(TEXT(\"Glow\"), FMath::Clamp(GXGearCCAllySilGlow, 0.f, 12.f) * XGearCCVfx::ExpK(W));   // p235\n"),
])
print("p235 ok")
