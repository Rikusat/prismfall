# -*- coding: utf-8 -*-
# C-2P 段 1: 状態の読み（外環の 4 点から コア + 光の輪 B の状態が色で読めるか）= 前 93〜97% → 増築の後 73〜89%（L-A の物差し・機体の写らない同じ構図）
#   名指し = 結晶 v2 の材の「芯の光の柱」は、視線が盤面の原点の鉛直の軸のそば（太さ = コアの高さ × 0.197 = 7.9m）を通る画素だけが状態の色で光る作り。
#            コアを中をくり抜いた輪（r 31〜39）にしたので、軸のそばには結晶が無い（入口の向きから見ると、軸の帯はちょうど入口のすき間）= 状態の色の光が輪にほとんど乗らない。
#   直し = 輪の形のコア（設計が core に ring_mid を持つ）では、芯の光を「輪の真ん中の円（半径 ring_mid）からの水平の距離」で配る = 輪の結晶が内側から状態の色で光る。
#          強さ・半径は C++ の既定（XGearTuning::LB::CC::GemHeartK / GemHeartR）と xgear.LBParam GemHeartK= / GemHeartR= / GemHeartMid=（0 = 軸の柱 = 前の作り = 陰性対照）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


K = r"tools\ue\18_build_cc_kit.py"
sub(K,
    "if (Cfg.w > 0.0)\n{\n"
    "    float3 Cb = float3(CamP.x, -CamP.y, CamP.z) * 0.01;\n"
    "    float dl = abs(Cb.x * V.y - Cb.y * V.x) / max(length(V.xy), 0.05);\n"
    "    float hg = saturate(1.0 - dl / Cfg.y);\n",
    "if (Cfg.w > 0.0)\n{\n"
    "    float hg;\n"
    "    float hk = 1.0;\n"
    "    if (Heart.y > 0.5)\n"
    "    {\n"
    "        float rr = length(Pw.xy) * 0.01;\n"
    "        hg = saturate(1.0 - abs(rr - Heart.y) / max(Heart.z, 0.1));\n"
    "        hk = Heart.w;\n"
    "    }\n"
    "    else\n"
    "    {\n"
    "        float3 Cb = float3(CamP.x, -CamP.y, CamP.z) * 0.01;\n"
    "        float dl = abs(Cb.x * V.y - Cb.y * V.x) / max(length(V.xy), 0.05);\n"
    "        hg = saturate(1.0 - dl / Cfg.y);\n"
    "    }\n")
sub(K,
    "    outc += tn3 * ((1.0 - Fr) * hg * hg * hf * Cfg.w * 0.6 * (0.15 + 0.85 * G.h3(float3(j1, seed, 1.0))));\n",
    "    outc += tn3 * ((1.0 - Fr) * hg * hg * hf * Cfg.w * hk * 0.6 * (0.15 + 0.85 * G.h3(float3(j1, seed, 1.0))));\n")
sub(K,
    "             (\"Heart\", _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 960, constant=unreal.LinearColor(hh, 0.0, 0.0, 0.0)))]\n",
    "             (\"Heart\", heart_e if heart_e is not None else _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 960, constant=unreal.LinearColor(hh, 0.0, 0.0, 0.0)))]\n")
sub(K,
    "        cfg = (GEM_ABS_BASE[1], CORE_HEART_R_K * hh, float(co.get(\"z\", -5.9)), CORE_HEART)\n",
    "        cfg = (GEM_ABS_BASE[1], CORE_HEART_R_K * hh, float(co.get(\"z\", -5.9)), CORE_HEART)\n"
    "        # 🔴 C-2P: 輪の形のコア（設計が core に ring_mid を持つ）= 芯の光を輪の真ん中の円からの水平の距離で配る。\n"
    "        #    Heart = (山の高さ m, 輪の真ん中の半径 m〔0 = 軸の柱 = 前の作り〕, 光の届く半径 m, 強さの倍率)。3 つは材のスカラ = C++ が xgear.LBParam で上書きできる\n"
    "        sp_mid = _ex(m, unreal.MaterialExpressionScalarParameter, -1700, 960, parameter_name=\"HeartMid\", default_value=float(co.get(\"ring_mid\", 0.0)))\n"
    "        sp_r = _ex(m, unreal.MaterialExpressionScalarParameter, -1700, 1040, parameter_name=\"HeartR\", default_value=float(co.get(\"ring_r\", 10.0)))\n"
    "        sp_k = _ex(m, unreal.MaterialExpressionScalarParameter, -1700, 1120, parameter_name=\"HeartK\", default_value=float(co.get(\"ring_k\", 1.0)))\n"
    "        heart_e = _app(m, _app(m, _app(m, _k1(m, hh, -1700, 900), sp_mid, -1560, 940), sp_r, -1440, 980), sp_k, -1320, 1020)\n")
sub(K,
    "    to.set_editor_property(\"texture\", tab)\n"
    "    try_props(to, [(\"sampler_type\", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)], name + \".Tab\")\n"
    "    if cid == 1:\n",
    "    to.set_editor_property(\"texture\", tab)\n"
    "    try_props(to, [(\"sampler_type\", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)], name + \".Tab\")\n"
    "    heart_e = None\n"
    "    if cid == 1:\n")

D = r"tools\c2n\designer\design_c2p.py"
sub(D,
    "    B.core = {\"x\": 0.0, \"y\": 0.0, \"z\": Z_ARENA, \"h\": cm[\"apex\"] - Z_ARENA}\n",
    "    # 🔴 実装役（状態の読みの直し）: 輪の形のコア = 芯の光（状態の色）を輪の真ん中の円へ（18 の結晶 v2 の材が読む）。ring_mid が無い設計 = 軸の柱（前の作り）\n"
    "    B.core = {\"x\": 0.0, \"y\": 0.0, \"z\": Z_ARENA, \"h\": cm[\"apex\"] - Z_ARENA, \"ring_mid\": (ri + ro) / 2, \"ring_r\": 10.0, \"ring_k\": 1.0}\n")

G = r"tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
sub(G,
    "\t\t\t\tbGemHasState = Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"State\")), BaseDef)\n"
    "\t\t\t\t            && Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"PulseHold\")), BaseDef);\n",
    "\t\t\t\tbGemHasState = Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"State\")), BaseDef)\n"
    "\t\t\t\t            && Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"PulseHold\")), BaseDef);\n"
    "\t\t\t\t// 🔴 C-2P: 輪の形のコア = 芯の光（状態の色）を輪の真ん中の円からの距離で配る（材 = 18 の GEM_HLSL の Heart）。\n"
    "\t\t\t\t//    輪の半径は材の既定（設計の core.ring_mid）・光の届く半径と強さは XGearTuning の既定。xgear.LBParam GemHeartMid=0 = 軸の柱（前の作り = 陰性対照）\n"
    "\t\t\t\tfloat DMid = 0.f;\n"
    "\t\t\t\tif (Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"HeartMid\")), DMid))\n\t\t\t\t{\n"
    "\t\t\t\t\tGemHeartMid = XGearLookLB::P(TEXT(\"GemHeartMid\"), DMid);\n"
    "\t\t\t\t\tGemHeartR = XGearLookLB::P(TEXT(\"GemHeartR\"), XGearTuning::LB::CC::GemHeartR);\n"
    "\t\t\t\t\tGemHeartK = XGearLookLB::P(TEXT(\"GemHeartK\"), XGearTuning::LB::CC::GemHeartK);\n"
    "\t\t\t\t\tMID->SetScalarParameterValue(TEXT(\"HeartMid\"), GemHeartMid);\n"
    "\t\t\t\t\tMID->SetScalarParameterValue(TEXT(\"HeartR\"), GemHeartR);\n"
    "\t\t\t\t\tMID->SetScalarParameterValue(TEXT(\"HeartK\"), GemHeartK);\n"
    "\t\t\t\t\tbGemHasHeart = true;\n"
    "\t\t\t\t}\n")
sub(G, "\tbool bGemHasState = false;\n",
    "\tbool bGemHasState = false;\n\tbool bGemHasHeart = false;\n\tfloat GemHeartMid = 0.f, GemHeartR = 0.f, GemHeartK = 0.f;\n")
sub(G,
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-KITMARK] xgear.CCKitMark '%s' ｜ 印 %d 類 ｜ xgear.CCMarkState %d（0 中立 / 1 青 / 2 赤 / 3 争奪）= 状態の材 %d 類%s ｜ 元の材 %d 類 ｜ 距離場の照明 入れる %d 類",
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-COREHEART] コアの結晶 v2 の芯の光（状態の色）: %s ｜ 輪の真ん中の半径 %.1fm（0 = 軸の柱 = 前の作り）・光の届く半径 %.1fm・強さ ×%.2f ｜ xgear.LBParam GemHeartMid= / GemHeartR= / GemHeartK=\"),\n"
    "\t       bGemHasHeart ? TEXT(\"材に在る ✅\") : TEXT(\"材に無い（軸の柱のまま）\"), GemHeartMid, GemHeartR, GemHeartK);\n"
    "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-KITMARK] xgear.CCKitMark '%s' ｜ 印 %d 類 ｜ xgear.CCMarkState %d（0 中立 / 1 青 / 2 赤 / 3 争奪）= 状態の材 %d 類%s ｜ 元の材 %d 類 ｜ 距離場の照明 入れる %d 類")
T = r"tools\ue\cpp_src\XGear\XGearTuning.h"
sub(T,
    "\t\t\tconstexpr float RootLightK       = 1.6f;\n",
    "\t\t\tconstexpr float RootLightK       = 1.6f;\n"
    "\t\t\t// C-2P: ring-shaped core (hollow crystal crown) = heart light (state colour) spread from the ring's mid circle. Reach radius m / strength multiplier\n"
    "\t\t\tconstexpr float GemHeartR        = 10.f;\n"
    "\t\t\tconstexpr float GemHeartK        = 1.0f;\n")
print("all ok")
