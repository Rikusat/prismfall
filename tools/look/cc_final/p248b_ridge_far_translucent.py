# -*- coding: utf-8 -*-
"""p248b — 遠景の山を遠くへ下げると霧で淡くなった（rf1 の枚 = 「遠くて小さいが淡い」= Ric の「暗さは保つ」に届かない。不透明の面は霧を切れない）
   → 遠くへ下げた版の影絵の材を、半透明・無灯火・霧を掛けない写し（_SILT）にする = 暗さを距離と別に決められる。
     根元 = 雲の頂の下で不透明度 0（色を雲へ寄せるのでなく、後ろの雲海をそのまま見せる）。輪の重なり = 並べ替えの優先（R3 → R2 → R1 の順に先に描く・ほかの半透明より先）。
     前の置き方（xgear.CCRidgeFar 0）は前の不透明の材 _SIL のまま = 前と同じ見え。
   py -3 -X utf8 tools/look/cc_final/p248b_ridge_far_translucent.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(REPO, "tools", "ue", "18_build_cc_kit.py"), [
    ('VER = "BETA-B4"', 'VER = "BETA-B5"'),
    ("# PV・予告編用だけ（試合では読み込まない = 盤面のアクタから参照しない・C++ が xgear.CCPv 1 のときだけ名前で読む）: 谷の底を流れる水\n",
     "def make_ridge_silt_mat(name, mpc, gain):\n"
     "    \"\"\"p248b: 遠くへ下げた山の影絵（半透明・無灯火・霧を掛けない）= 距離で淡くならない。色 = MPC RidgeCol × RidgeGain の類の成分 / 不透明度 = RidgeGain.a × (1 − 根元の溶け)\"\"\"\n"
     "    m, path = _new_mat(name)\n"
     "    m.set_editor_property(\"blend_mode\", unreal.BlendMode.BLEND_TRANSLUCENT)\n"
     "    m.set_editor_property(\"shading_model\", unreal.MaterialShadingModel.MSM_UNLIT)\n"
     "    try_props(m, [(\"use_translucency_vertex_fog\", False), (\"apply_cloud_fogging\", False)], name)\n"
     "    sea = _custom(m, \"return float4(lerp(Shade.rgb, Lit.rgb, 0.4), 0.5);\", unreal.CustomMaterialOutputType.CMOT_FLOAT4, \"CSeaFlat\",\n"
     "                  [(\"Lit\", _mpc_vec(m, mpc, \"CSeaLit\", -1400, 100)), (\"Shade\", _mpc_vec(m, mpc, \"CSeaShade\", -1400, 200))], -900, 0)\n"
     "    k = _csea_root(m, mpc, sea, -500, 300)\n"
     "    gsel = {\"r\": dict(rr=True), \"g\": dict(gg=True), \"b\": dict(bb=True)}[gain]\n"
     "    rg = _mpc_vec(m, mpc, \"RidgeGain\", -700, -120)\n"
     "    col = _mul(m, _mask(m, _mpc_vec(m, mpc, \"RidgeCol\", -700, -200), -560, -200, rr=True, gg=True, bb=True), _mask(m, rg, -560, -120, **gsel), -420, -180)\n"
     "    _out(col, unreal.MaterialProperty.MP_EMISSIVE_COLOR)\n"
     "    one_minus = _un(m, unreal.MaterialExpressionOneMinus, k, -360, 300)\n"
     "    _out(_mul(m, _mask(m, rg, -560, 60, aa=True), one_minus, -220, 200), unreal.MaterialProperty.MP_OPACITY)\n"
     "    mel.recompile_material(m)\n"
     "    eal.save_asset(path)\n"
     "    return m\n\n\n"
     "# PV・予告編用だけ（試合では読み込まない = 盤面のアクタから参照しない・C++ が xgear.CCPv 1 のときだけ名前で読む）: 谷の底を流れる水\n"),
    ("            rep[\"ridge_sil_mats\"] = rep.get(\"ridge_sil_mats\", 0) + 1\n",
     "            if cls != \"RIDGE1\":      # p248b: 遠くへ下げる類（RIDGE1F・RIDGE2・RIDGE3）だけ = 霧を掛けない写し\n"
     "                make_ridge_silt_mat(f\"M_CCK_{name}_{cls}_SILT\", mpc, {\"RIDGE1F\": \"r\", \"RIDGE2\": \"g\", \"RIDGE3\": \"b\"}[cls])\n"
     "            rep[\"ridge_sil_mats\"] = rep.get(\"ridge_sil_mats\", 0) + 1\n"),
    ('("RidgeGain", (RIDGE_SIL_GAIN["RIDGE1"], RIDGE_SIL_GAIN["RIDGE2"], RIDGE_SIL_GAIN["RIDGE3"], 0.0))):',
     '("RidgeGain", (RIDGE_SIL_GAIN["RIDGE1"], RIDGE_SIL_GAIN["RIDGE2"], RIDGE_SIL_GAIN["RIDGE3"], 1.0))):      # a = 霧を掛けない写しの不透明度'),
])
edit(os.path.join(X, "XGearTuning.h"), [
    ("\t\t\tconstexpr float RidgeFarG2       = 1.20f;\n",
     "\t\t\tconstexpr float RidgeFarG1       = 1.00f;    // p248b: 遠くへ下げた版は霧を掛けない材 = 類ごとの明るさの倍率がそのまま暗さを決める（R1・R2・R3）\n"
     "\t\t\tconstexpr float RidgeFarOp       = 1.00f;    //        不透明度（1 = 影絵そのまま / 下げると後ろの空が透ける）\n"
     "\t\t\tconstexpr float RidgeFarG2       = 1.20f;\n"),
])
edit(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("\t\t\t\t\tKI->SetVectorParameterValue(FName(TEXT(\"RidgeGain\")), FLinearColor(1.f, bFar ? XGearLookLB::P(TEXT(\"RidgeFarG2\"), LBC::RidgeFarG2) : LBC::RidgeNearG2,\n"
     "\t\t\t\t\t                                                                    bFar ? XGearLookLB::P(TEXT(\"RidgeFarG3\"), LBC::RidgeFarG3) : LBC::RidgeNearG3, 0.f));\n",
     "\t\t\t\t\tKI->SetVectorParameterValue(FName(TEXT(\"RidgeGain\")), FLinearColor(bFar ? XGearLookLB::P(TEXT(\"RidgeFarG1\"), LBC::RidgeFarG1) : 1.f, bFar ? XGearLookLB::P(TEXT(\"RidgeFarG2\"), LBC::RidgeFarG2) : LBC::RidgeNearG2,\n"
     "\t\t\t\t\t                                                                    bFar ? XGearLookLB::P(TEXT(\"RidgeFarG3\"), LBC::RidgeFarG3) : LBC::RidgeNearG3,\n"
     "\t\t\t\t\t                                                                    bFar ? FMath::Clamp(XGearLookLB::P(TEXT(\"RidgeFarOp\"), LBC::RidgeFarOp), 0.f, 1.f) : 1.f));\n"),
    ("\t\t\tconst FString N = FString::Printf(TEXT(\"M_CCK_%s_%s_SIL\"), **BoardName, *Cls);\n",
     "\t\t\t// p248b: 遠くへ下げた類（RIDGE1F・RIDGE2・RIDGE3）= 霧を掛けない半透明の写し _SILT（不透明の面は霧で淡くなる = 「暗さを保つ」に届かなかった）。前の置き方は _SIL のまま\n"
     "\t\t\tconst bool bSilT = GXGearCCRidgeFar != 0 && Cls != TEXT(\"RIDGE1\");\n"
     "\t\t\tconst FString N = FString::Printf(TEXT(\"M_CCK_%s_%s_%s\"), **BoardName, *Cls, bSilT ? TEXT(\"SILT\") : TEXT(\"SIL\"));\n"),
    ("\t\tif (C->Mobility != EComponentMobility::Movable) { C->SetMobility(EComponentMobility::Movable); }\n",
     "\t\tif (C->Mobility != EComponentMobility::Movable) { C->SetMobility(EComponentMobility::Movable); }\n"
     "\t\t// p248b: 半透明の写しのとき = Nanite を使わない（半透明は Nanite で描けない）・ほかの半透明（結晶・霧の層）より先に、遠い輪から描く\n"
     "\t\tC->SetForceDisableNanite(bFar);\n"
     "\t\tC->SetTranslucentSortPriority(bFar ? (-90 - Ring) : 0);   // 空の層（-100）より後・霧の層と結晶（0 以上）より先\n"),
])
print("p248b ok")
