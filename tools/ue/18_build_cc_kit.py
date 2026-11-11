# -*- coding: utf-8 -*-
"""
18_build_cc_kit.py — CORE CONQUEST の盤面を「設計の道具の形そのまま」で建てる（C-2N-B / 新盤面 = N1R の外環 + N2 のクレーター）

  一方向工程: tools/c2n/designer/<design>.py（真実源）→ tools/c2n/kit/export_ue.py
             → data/cc_<名前>.txt（配置 = C++ が読む）+ data/cc_<名前>.build.json（建材）+ glb（Saved/XGearGen/cc_kit/<名前>/）→ このスクリプト
  🔴 入力は建材の JSON（builder = kit）だけ。形は設計の道具が書いた glb をそのまま取り込む = 描いた絵と建てた物が同じ形（C-2N の罠の再発防止）。
  🔴 材は設計の材の表（MATS）の値をそのまま（描く値 = 発注の言葉 = UE の値・REPORT_C2N §12.3）。発光 = 色 × ek × MPC の EmisK（実行時に合わせられる）。
  🔴 点光は置かない（REPORT_C2N §7.9）。光 = 太陽（平行光・影あり）+ 空の光（実時間の取り込み）+ 霧 + 手動の露出。
  🔴 当たり: 走れる面の類と、走れる面の上・脇に立つ類（遮蔽・胸壁・コア・標）だけ = 複雑な当たり（坂が段にならない）。
     走れる面と当たりの類は Nanite を切る（docs/56 §5.122 = Nanite は間引いた代わりのメッシュで当たりを読む）。景色は Nanite。
  🔴 柵: 設計の絵には無い（道は空洞の上の土手道）。建材の fences = 見えない箱（機体だけを止める = 見通し〔Visibility〕とカメラは素通り）。
  🔴 PRISMFALL の住人（XGear* のアクタ）を 1 体も置かない。GameMode = XGearCCGameMode。盤面 A（17）には触らない。
"""
import glob
import json
import math
import os
import traceback

import unreal

VER = "C-2N-G"
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
MAT_DIR = "/Game/XGear/CC/KitMaterials"
MESH_ROOT = "/Game/XGear/CC/Kit"
GM_CLASS = "/Script/XGear5.XGearCCGameMode"
M2CM = 100.0
PFX = "CCK_"
CUBE_PATH = "/Engine/BasicShapes/Cube.Cube"
MPC_NAME = "MPC_XGearCCKit"
# 光の尺（UE の単位）: 太陽 SUN_LUX ルクス。発光の倍率 EmisK = 日向の水平面（反射率 18%）の輝度 ÷ 道具の L18（0.2080）
#   UE の L18 ≒ 0.18 × (太陽の水平面照度 + 空の水平面照度) / π。空 ≒ 太陽の法線照度 × 0.35（設計の仮定・REPORT_C2N §7）
SUN_LUX = 10.0
EXPOSURE_EV = -1.4     # 手動の露出（AutoExposureBias）。🔴 規則 = 真上の框の日向の道 L* 45 ± 3（設計の描画 47.2）を守る範囲で、描いた絵と類ごとに合わせた値
EMIS_CAL = 0.72       # 発光の尺の較正（単位の換算 = 材の表の値は変えない・1 つの倍率で全部の発光に掛ける = 類ごとに変えない）
SKY_INT = 2.5         # 空の光（SkyLight・実時間キャプチャ）の強さ。描いた絵は空の式が強い菫の環境光 = UE の物理の空だと日向が赤〜橙へ寄った（色相の差 道 41°）
SKY_LUM = 1.7         # 大気の空の明るさ（SkyAtmosphere の SkyLuminanceFactor）= 露出を下げても空を暗くしすぎない（空の光のキャプチャにも効く）
#   🔴 C-2N-B の較正（同じランの A/B × 3 回・6〜7 框・設計の描画の型抜きで類ごとに比べた = REPORT_C2NB §3.4）:
#     ① 太陽の色の写し忘れを直した後: EV 0 → 真上の道 60.8・類の差 道 +12.6 / 構造物 +7.1 / 発光 +15〜+20
#     ② EV −0.8・発光 ×0.6: 真上の道 47.4 ✅・道 +1.4 / 構造物 −5.8 / 遠景 −6.9 / 空 −6.8・🔴 色相の差 道 41° / 構造物 27°（日向が赤〜橙 = 設計は菫）
#     ③ 空の光 ×2.5・空の明るさ ×1.7・EV −1.2: 色相の差 道 14° / 構造物 9°（真上の道 50.9 = 規則の外）→ EV −1.4 で規則の内（見込み 47.7）・発光 ×1.2（= 0.72）
BLOOM = 1.0

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning(f"=== 18_build_cc_kit {VER} START ===")


def try_props(obj, pairs, label):
    for nm, v in pairs:
        try:
            obj.set_editor_property(nm, v)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{label}.{nm} 設定不可: {e!r}")


def ue_xyz(x, y, z_m):
    """盤面の座標（m・x 東・y 北）→ UE（cm）。X = x / Y = −y"""
    return unreal.Vector(x * M2CM, -y * M2CM, z_m * M2CM)


def ensure_mpc(emis_k, moss=None):
    path = f"{MAT_DIR}/{MPC_NAME}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    mpc = at.create_asset(MPC_NAME, MAT_DIR, unreal.MaterialParameterCollection, unreal.MaterialParameterCollectionFactoryNew())
    p = unreal.CollectionScalarParameter()
    p.set_editor_property("parameter_name", "EmisK")
    p.set_editor_property("default_value", float(emis_k))
    ps = [p]
    # 🔴 L-A §1（C-168）: 濡れた床の粗さの斑の下限 / 上限 = 実行時に C++ が書く（XGearTuning::LA::CC::FloorRoughLo / Hi・xgear.LAParam FloorRoughLo=…）。既定 = 合格した見え
    # 🔴 C-2N-D: 縁の岩の苔の強さ（表の MOSS の sat・val = 既定）= 実行時に C++ が書く（xgear.CCKitMoss "sat,val" = 同じランの A/B）
    mo = moss or {}
    for nm, dv in (("LAFloorRoughLo", LA_FLOOR_ROUGH[0]), ("LAFloorRoughHi", LA_FLOOR_ROUGH[1]), ("LAFloorSunCut", 1.0),
                   ("MossSat", float(mo.get("sat", 1.0) if mo.get("sat") is not None else 1.0)),
                   ("MossVal", float(mo.get("val", 1.0) if mo.get("val") is not None else 1.0)),
                   ("MossMix", 1.0), ("RockTint", 1.0)):
        q = unreal.CollectionScalarParameter()
        q.set_editor_property("parameter_name", nm)
        q.set_editor_property("default_value", float(dv))
        ps.append(q)
    mpc.set_editor_property("scalar_parameters", ps)
    # 🔴 C-2N-E（C-176）: 苔の目標の色（材の表 MOSS.base ÷ 輝度 = 実行時に C++ が書ける = xgear.CCKitMoss の 5〜7 番目の値で同じランの A/B）
    v = unreal.CollectionVectorParameter()
    v.set_editor_property("parameter_name", "MossTint")
    base_m = mo.get("base") or [0.22, 0.20, 0.10]
    lm = _lum(base_m)
    v.set_editor_property("default_value", unreal.LinearColor(base_m[0] / lm, base_m[1] / lm, base_m[2] / lm, 1.0))
    mpc.set_editor_property("vector_parameters", [v])
    eal.save_asset(path)
    return mpc


def make_mat(name, c, mpc):
    """材の表の 1 行 → 単色の材（毎回作り直す）。発光 = 色 × ek × MPC.EmisK"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    base = c.get("base") or [0.4, 0.4, 0.45]
    k = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, -200)
    k.set_editor_property("constant", unreal.LinearColor(base[0], base[1], base[2], 1.0))
    mel.connect_material_property(k, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 0)
    r.set_editor_property("r", float(c.get("rough") if c.get("rough") is not None else 0.6))
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mt = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 100)
    mt.set_editor_property("r", float(c.get("metal") or 0.0))
    mel.connect_material_property(mt, "", unreal.MaterialProperty.MP_METALLIC)
    sp = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -600, 180)
    sp.set_editor_property("r", 0.4)       # Specular 0.4（REPORT_C2N §3b.1・§9 = 白い点の照り返しを出さない）
    mel.connect_material_property(sp, "", unreal.MaterialProperty.MP_SPECULAR)
    if c.get("emis") and c.get("ek"):
        e = c["emis"]
        ek = float(c["ek"])
        col = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -800, 300)
        col.set_editor_property("constant", unreal.LinearColor(e[0] * ek, e[1] * ek, e[2] * ek, 1.0))
        cp = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -800, 420)
        cp.set_editor_property("collection", mpc)
        cp.set_editor_property("parameter_name", "EmisK")
        mul = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -500, 340)
        mel.connect_material_expressions(col, "", mul, "A")
        mel.connect_material_expressions(cp, "", mul, "B")
        mel.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ C-2N-C: 結晶とコアの材（手続き生成の結晶を磨く・Ric 裁定 2026-11-07）
#   群生（CRYSTAL）: 面ごとの明るさ（面の法線の hash）・菫 ↔ 青菫のゆるい揺らぎ（世界の位置）・縁が明るい（フレネル）
#   コア（CORE）: 無色の澄んだ結晶に見せる = (b) 不透明 + 縁の光 + 内側の光（既定）/ (a) 本物の半透明（屈折・xgear.CCCoreLook 1 で比べる）
#                 制圧の状態 = 材のスカラ「State」（0 中立 = 無色 / 1 青 / 2 赤 / 3 争奪 = 2 色が脈打つ）= C++ が xgear.CCMarkState から書く
#   🔴 艶（白い照り返しの点を出さない = v201）: specular は下げない（docs/13 §26 = 0.4 = この盤面の他の材と同じ）。
#      roughness に床 0.35 を同じ式で掛ける（§26.5 = Lerp(0.35, 1, 表の値)）= 群生 0.15 → 0.45・コア 0.30 → 0.55
#   🔴 線は必ずつながったことを確かめる（つながらない線は黙って既定の値になる = 書いたつもり / docs/56 類型 B）
CRYS_COL_A = (0.48, 0.27, 1.0)    # 青菫（Lab の色相 307°・チームの青 277.5° から 30°）
CRYS_COL_B = (0.62, 0.24, 1.0)    # 菫（315°）
CORE_STATE_PULSE_HZ = 0.5         # 争奪の脈打ち（2 秒で 1 往復）
CORE_PULSE_EDGE = (0.3, 0.7)      # 脈打ちの形 = smoothstep → 両端（青・赤）に留まる（1 周の 74%）。線形の補間は中間で菫 = 群生の色に見える
ROUGH_FLOOR = 0.35
CORE_HEART_R_K = 1500.0 / 7600.0  # 芯の光の柱の太さ ÷ コアの高さ（C-2N-C = 15m ÷ 76m）。🔴 L-A §0: コアを縮めたら柱も同じ比で細く（固定の 15m のままだと縮めた山の 7 割が柱になる）
CORE_BODY = (0.12, 0.60)          # 体の発光 = (0.12 + 0.60 × 面) × 段（面ごとの明るさの差 = 屈折の見せかけ。🔴 敵対的レビュー 1・7 = 面の明暗が浅い → 幅を 0.34 → 0.60・平均は同じ 0.42）
CORE_HEART_FACET = (0.25, 1.50)   # 🔴 芯の光の柱 × min(1, 0.25 + 1.5 × 面) = 面ごとに透ける光の量が違う（敵対的レビュー 2:「面も稜線も無い滑らかな白い円柱」）
                                  #    7 回目: 6 回目は上限なし（最大 1.75 倍）= 細い面が白い縦の筋になった（再点検 N2・d6 で 960 画素 ≥ 0.93）→ 1 倍を超えない = 暗くするだけ
CORE_RIM = 1.4                    # 縁の光（フレネル 指数 2.5）
CORE_HEART = 2.2                  # 芯の光の柱
CRYS_GRAD = (0.45, 0.55)          # 🔴 docs/80 §7.3「下が暗く上が明るい」= 根元 0.45 → 先端 1.0（頂点の色 R = crystal_gen が書く根元 → 先端の段）
CRYS_WHITE = 0.07                 # 群生のかすかな白い芯（正面ほど = 1 − 縁）= docs/80 §7.3「白い芯 + 色の縁」・依頼 §3「群生はかすか」
CORE_GRAD = (0.55, 0.65)          # コアの体の段（根元 0.55 → 先端 1.2）
CORE_TRANS_OP = (0.22, 0.50)      # (a) の不透明度の土台: 中立 0.22（澄んで透ける）→ 制圧中 0.50（チームの光で満ちる = 背景で色が薄まらない）
KIT_SPECULAR = 0.4
CRYSTAL_LOOK_DEFAULT = 1          # 🔴 C-2N-G: 結晶の見せ方の既定 = (a) 不透明のまま偽装（タグ CCK_CRYSTALLOOK_1 = xgear.CCCrystalLook −1 の読み先）


def _rough(v):
    return ROUGH_FLOOR + (1.0 - ROUGH_FLOOR) * float(v)


def _ex(m, cls_, x, y, **props):
    e = mel.create_material_expression(m, cls_, x, y)
    for k_, v_ in props.items():
        e.set_editor_property(k_, v_)
    return e


def _link(src, dst, pin):
    if not mel.connect_material_expressions(src, "", dst, pin):
        raise RuntimeError(f"🔴 材の線がつながらない: {src.get_class().get_name()} → {dst.get_class().get_name()}.{pin or '(既定の入力)'}")


_ATTR_SINK = {}      # 🔴 C-2N-G: 材の名前 → MakeMaterialAttributes。クリアコート（EMaterialProperty の MP_CustomData0 / 1 = UMETA(Hidden) = Python に無い）は属性ノード経由でしかつなげない
_ATTR_PIN = {}       # MaterialProperty → 属性ノードの入力の名前（遅く作る = unreal は UE の中でしか読めない）


def _attr_pins():
    if not _ATTR_PIN:
        P = unreal.MaterialProperty
        _ATTR_PIN.update({P.MP_BASE_COLOR: "BaseColor", P.MP_METALLIC: "Metallic", P.MP_SPECULAR: "Specular", P.MP_ROUGHNESS: "Roughness",
                          P.MP_EMISSIVE_COLOR: "EmissiveColor", P.MP_OPACITY: "Opacity", P.MP_REFRACTION: "Refraction", P.MP_NORMAL: "Normal",
                          P.MP_AMBIENT_OCCLUSION: "AmbientOcclusion"})
    return _ATTR_PIN


def _attrs_begin(m, x, y):
    """この材の出力を属性ノード（MakeMaterialAttributes）へまとめる（以後の _out は属性ノードの入力へ）。use_material_attributes = True"""
    mma = _ex(m, unreal.MaterialExpressionMakeMaterialAttributes, x, y)
    m.set_editor_property("use_material_attributes", True)
    if not mel.connect_material_property(mma, "", unreal.MaterialProperty.MP_MATERIAL_ATTRIBUTES):
        raise RuntimeError("🔴 属性ノードが材の MaterialAttributes につながらない")
    _ATTR_SINK[m.get_name()] = mma
    return mma


def _out(src, prop):
    mma = _ATTR_SINK.get(src.get_outer().get_name()) if src.get_outer() else None
    if mma is not None:
        pin = _attr_pins().get(prop)
        if pin is None:
            raise RuntimeError(f"🔴 属性ノードに {prop} の入力の対応が無い")
        _link(src, mma, pin)
        return
    if not mel.connect_material_property(src, "", prop):
        raise RuntimeError(f"🔴 材の出力がつながらない: {src.get_class().get_name()} → {prop}")


def _k1(m, v, x, y):
    return _ex(m, unreal.MaterialExpressionConstant, x, y, r=float(v))


def _k3(m, rgb, x, y):
    return _ex(m, unreal.MaterialExpressionConstant3Vector, x, y, constant=unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))


def _op(m, cls_, lhs, rhs, x, y):
    e = mel.create_material_expression(m, cls_, x, y)
    _link(lhs, e, "A")
    _link(rhs, e, "B")
    return e


def _un(m, cls_, src, x, y, **props):
    e = _ex(m, cls_, x, y, **props)
    _link(src, e, "")
    return e


def _mask(m, src, x, y, rr=False, gg=False, bb=False, aa=False):
    return _un(m, unreal.MaterialExpressionComponentMask, src, x, y, r=rr, g=gg, b=bb, a=aa)


def _app(m, a, b, x, y):
    """AppendVector（C-2N-G）"""
    e = mel.create_material_expression(m, unreal.MaterialExpressionAppendVector, x, y)
    _link(a, e, "A")
    _link(b, e, "B")
    return e


def _uv(m, idx, x, y):
    """頂点の座標の組 idx（C-2N-G = 結晶の芯の軸: 0 = (o.x, o.y) / 1 = (o.z, 軸の長さ)・盤面の座標 m）"""
    return _ex(m, unreal.MaterialExpressionTextureCoordinate, x, y, coordinate_index=int(idx), u_tiling=1.0, v_tiling=1.0)


def _lerp(m, lo, hi, t, x, y):
    e = mel.create_material_expression(m, unreal.MaterialExpressionLinearInterpolate, x, y)
    _link(lo, e, "A")
    _link(hi, e, "B")
    _link(t, e, "Alpha")
    return e


def _mul(m, lhs, rhs, x, y):
    return _op(m, unreal.MaterialExpressionMultiply, lhs, rhs, x, y)


def _add(m, lhs, rhs, x, y):
    return _op(m, unreal.MaterialExpressionAdd, lhs, rhs, x, y)


def _facet(m, x, y, k=(12.9898, 78.233, 37.719), mul=0.37):
    """面ごとの値 0〜1（面の法線 = 平らな面なら面ごとに一定）= frac(法線 · k × 0.37)。
       🔴 4 回目の框: frac(sin(法線 · k) × 43758) は、面の中の法線の補間の誤差（1e-7 程度）を 4 千万倍して画素ごとの粒にした
          （コアの暗い面に塩胡椒の粒・拡大で確かめた）→ 増幅の小さい式へ（隣の面どうしは法線が 0.1 以上違う = 値はばらける）
       C-2N-G: k・mul を変えると別の並びの面ごとの値（粗さと艶の層を別々に散らす）"""
    n = _ex(m, unreal.MaterialExpressionVertexNormalWS, x, y)
    d = _op(m, unreal.MaterialExpressionDotProduct, n, _k3(m, k, x, y + 60), x + 160, y)
    return _un(m, unreal.MaterialExpressionFrac, _mul(m, d, _k1(m, mul, x + 300, y + 60), x + 440, y), x + 580, y)


def _fresnel(m, x, y, expo=3.5):
    return _ex(m, unreal.MaterialExpressionFresnel, x, y, exponent=float(expo), base_reflect_fraction=0.04)


def _emis_k(m, mpc, x, y):
    cp = _ex(m, unreal.MaterialExpressionCollectionParameter, x, y)
    cp.set_editor_property("collection", mpc)
    cp.set_editor_property("parameter_name", "EmisK")
    return cp


def _new_mat(name):
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    return at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew()), path


def make_mist_mat(name, c, mist):
    """🔴 C-2N-F: 盤面の下の霧の層（雲の海）= 半透明・無灯火・両面。手続きのノイズ 2 層（世界の位置 + 時間の流れ）で表の 2 色（emis = 暗い側・base = 明るい側）を混ぜ、
       不透明度 = 0.55 + 0.4 × ノイズ・円の縁（r − fade_r）で薄く・奥行きで溶ける（DepthFade = 橋脚・円柱・結晶の根元が霧へ沈む）。Nanite でない面（export が nanite False）"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    r_m = float(mist.get("r", 232.0))
    fade_r = float(mist.get("fade_r", 8.0))
    fade_d = float(mist.get("fade_depth", 6.0))
    sp = mist.get("speed") or [0.006, 0.0045]
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -2200, 0)
    t = _ex(m, unreal.MaterialExpressionTime, -2200, 300)

    def noise_layer(period_m, vx, vy, y):
        """位置（cm）+ 時間 × 流れ（m/s → cm/s）→ 手続きのノイズ（周期 = period_m・0〜1）"""
        drift = _mul(m, t, _k3(m, (vx * M2CM, vy * M2CM, 0.0), -2000, y + 80), -1800, y)
        pos = _add(m, wp, drift, -1600, y)
        n_ = _ex(m, unreal.MaterialExpressionNoise, -1400, y, scale=1.0 / (period_m * M2CM), quality=2, levels=3, output_min=0.0, output_max=1.0,
                 noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX, turbulence=False, level_scale=2.2)
        _link(pos, n_, "")      # 🔴 入力の名前 "Position" では線がつながらなかった（build1）= 最初の入力（= Position）へ
        return n_
    # 周期 60m の大きな雲 + 18m の小さな雲（流れの向きは直交）
    n1 = noise_layer(60.0, sp[0], sp[1], 0)
    n2 = noise_layer(18.0, -sp[1], sp[0], 400)
    n_raw = _add(m, _mul(m, n1, _k1(m, 0.65, -1200, 60), -1100, 0), _mul(m, n2, _k1(m, 0.35, -1200, 460), -1100, 400), -900, 200)
    # 🔴 f1 / f2 の枚: ノイズの値は中央に寄る（対比が出ない）→ 対比を伸ばす n = saturate((n_raw − 0.30) × 2.5)
    n = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, n_raw, _k1(m, 0.30, -900, 300), -800, 220),
                                                       _k1(m, 2.5, -800, 300), -700, 220), -600, 220)
    dark = c.get("emis") or [0.56, 0.51, 0.74]
    light = c.get("base") or [0.92, 0.90, 0.97]
    col = _lerp(m, _k3(m, dark, -800, -200), _k3(m, light, -800, -100), n, -500, -100)
    _out(col, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    # 不透明度 = (0.88 + 0.12 × n) × 円の縁の薄れ × 奥行き（🔴 0.55〜0.95 では下の雲海の影が透けた）
    op = _add(m, _k1(m, 0.88, -800, 300 + 200), _mul(m, n, _k1(m, 0.12, -800, 380 + 200), -700, 540), -600, 520)
    # 🔴 build2: 2 成分（LWC）と float3 の Distance は型が合わない → 世界の位置（3 成分）と面の中心 (0, 0, z) の距離 = 面は水平なので水平の半径に等しい
    z_m = float(mist.get("z", -14.05))
    dist = _op(m, unreal.MaterialExpressionDistance, wp, _k3(m, (0.0, 0.0, z_m * M2CM), -2000, 800), -1800, 700)
    edge = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, _k1(m, r_m * M2CM, -1700, 800), dist, -1600, 760),
                                                          _k1(m, 1.0 / (fade_r * M2CM), -1600, 860), -1500, 800), -1400, 800)
    op2 = _mul(m, op, edge, -500, 500)
    df = _ex(m, unreal.MaterialExpressionDepthFade, -300, 500, fade_distance_default=fade_d * M2CM)
    _link(op2, df, "")      # 最初の入力 = InOpacity
    _out(df, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    unreal.log_warning(f"[CC-KIT] 霧の面の材 {name}: 半透明・無灯火・両面 ｜ ノイズ 2 層（周期 60m / 18m・流れ {sp[0]:.4f} / {sp[1]:.4f} m/s）｜ 円 r {r_m:.0f}m・縁の薄れ {fade_r:.0f}m・奥行きの溶け {fade_d:.0f}m")
    return name


def _surface(m, base, rough, h, x, y, kb=(0.75, 0.5)):
    """体の色（面ごとに kb[0] + kb[1] × 面）・粗さ（床を掛ける）・specular（下げない）・金属 0"""
    bc = _mul(m, _k3(m, base, x, y - 60), _add(m, _k1(m, kb[0], x - 240, y), _mul(m, h, _k1(m, kb[1], x - 240, y + 60), x - 120, y + 30), x - 60, y), x + 120, y)
    _out(bc, unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_k1(m, _rough(rough), x + 120, y + 120), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, KIT_SPECULAR, x + 120, y + 200), unreal.MaterialProperty.MP_SPECULAR)
    _out(_k1(m, 0.0, x + 120, y + 280), unreal.MaterialProperty.MP_METALLIC)


# ================================================================ L-A（docs/80 §7・Ric 裁定 2026-11-07「夕暮れ」= docs/80 §13.5）
#   類ごとの材の写し M_CCK_<盤面>_<類>_LA を作る（元の材は残す）。xgear.LA のビット 4（床）/ 8（材）で C++ が差し替える = 切れば元の材。
#   🔴 明るさ（輝度）は元の材のまま: Ric「確認部屋で暗くて確認できないことは起こさない（暗い東の p10 ≥ 37）」が docs/80 §7 の推定
#      （床 = 紺黒 sRGB 10〜20・金属 = L* 15〜25）より優先 = 参照動画（夜のネオン）からは**質感の仕組み**だけを採る
#      （濡れた床の映り込み = 粗さの低い斑・主色の色相・発光の縁・白い照り返しを出さない）。
LA_FLOOR = ("ROAD", "PLAZA", "ARENA")                                   # 走る面（C-94 = 粗さの床を掛けない = 濡れた艶のまま）
LA_METAL = ("WALL", "COVER", "TRIM", "BRIDGE", "PIER", "CRADLE")         # 構造物（岩・崖・遠景は石 = 触らない）
LA_FLOOR_HUE = (0.55, 0.62, 1.0)      # 紺〜藍（色相 ≈ 228° = 参照動画の主色の山 232°）
LA_METAL_HUE = (0.80, 0.80, 1.0)      # 藍に寄せたガンメタ
LA_FLOOR_ROUGH = (0.08, 0.25)         # 濡れた斑（docs/80 §7.1）
LA_FLOOR_METAL = 0.12
LA_FLOOR_SPEC = 0.5
LA_SUN_CONE = (35.0, 12.0)            # L-A §1（C-168）: 太陽の鏡の向きの円錐（外 35° で 0 → 内 12° で 1）= 照り返しの広がり（粗さ 0.08〜0.25 + 太陽の光源の柔らかさ 14.5°）
LA_SEAM_M = 4.0                       # パネルの目地の間隔（m）
LA_SEAM_HALF = 0.012                  # 目地の半幅（パネルの割合 = 4.8cm）
LA_SEAM_COL = (0.30, 0.48, 1.0)       # 主色（青〜藍）
LA_SEAM_EK = 0.45                     # 目地の発光（× EmisK）= 面全体は光らせない・合図の線（制圧の線 2.2・チームの線 1.6）より十分に弱い
LA_METAL_LUM = 0.88                   # 金属の輝度 = 元の材 × これ（わずかに締める）
LA_METAL_METALLIC = 0.35
LA_METAL_ROUGH = 0.42                 # 白い点の照り返しを出さない（docs/80 §7.2 0.35〜0.5）
LA_RIM_COL = (0.45, 0.36, 1.0)        # 縁の光（菫〜藍）
LA_RIM_EK = 0.30


def _lum(rgb):
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def _hue_at_lum(hue, lum):
    k = lum / max(1e-6, _lum(hue))
    return [min(1.0, hue[0] * k), min(1.0, hue[1] * k), min(1.0, hue[2] * k)]


def make_la_floor_mat(name, c, mpc):
    """L-A 床: 紺〜藍（輝度は元の材）・濡れた斑（粗さ 0.08〜0.25 を世界の位置の波で揺らす）・主色の目地（4m のパネル）"""
    m, path = _new_mat(name)
    base = _hue_at_lum(LA_FLOOR_HUE, _lum(c.get("base") or [0.2, 0.2, 0.24]))
    _out(_k3(m, base, -400, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1600, 0)
    wx = _mask(m, wp, -1440, -40, rr=True)
    wy = _mask(m, wp, -1440, 40, gg=True)
    # 斑 = sin(x/5.3m)·sin(y/4.1m) + 0.5·sin((x+y)/2.3m) → 0〜1（雑音の節より安い・決まった形）
    s1 = _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, wx, _k1(m, 1.0 / 530.0, -1300, -120), -1180, -80), -1060, -80, period=6.2831853),
              _un(m, unreal.MaterialExpressionSine, _mul(m, wy, _k1(m, 1.0 / 410.0, -1300, 0), -1180, 0), -1060, 0, period=6.2831853), -920, -40)
    s2 = _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, _add(m, wx, wy, -1300, 120), _k1(m, 1.0 / 230.0, -1300, 200), -1180, 140), -1060, 140, period=6.2831853),
              _k1(m, 0.5, -1060, 220), -920, 160)
    t = _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, _add(m, s1, s2, -800, 40), _k1(m, 0.33, -800, 120), -680, 60), _k1(m, 0.5, -680, 140), -560, 80), -440, 80)
    rlo = _ex(m, unreal.MaterialExpressionCollectionParameter, -440, -60)
    rlo.set_editor_property("collection", mpc)
    rlo.set_editor_property("parameter_name", "LAFloorRoughLo")
    rhi = _ex(m, unreal.MaterialExpressionCollectionParameter, -440, 0)
    rhi.set_editor_property("collection", mpc)
    rhi.set_editor_property("parameter_name", "LAFloorRoughHi")
    _out(_lerp(m, rlo, rhi, t, -300, 20), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, LA_FLOOR_METAL, -300, 160), unreal.MaterialProperty.MP_METALLIC)
    # 🔴 L-A §1（C-168）: 太陽の鏡の向きの円錐だけ specular を下げる = 太陽の照り返しを床で受けない（ほかの向きの映り込み = 発光・空は残す）
    rv = _ex(m, unreal.MaterialExpressionReflectionVectorWS, -1100, 700)
    sd = _ex(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -1100, 780, light_index=0)
    dd = _op(m, unreal.MaterialExpressionDotProduct, rv, sd, -960, 740)
    c0, c1 = math.cos(math.radians(LA_SUN_CONE[0])), math.cos(math.radians(LA_SUN_CONE[1]))
    ww = _un(m, unreal.MaterialExpressionSaturate,
             _mul(m, _op(m, unreal.MaterialExpressionSubtract, dd, _k1(m, c0, -960, 800), -840, 760), _k1(m, 1.0 / (c1 - c0), -840, 820), -720, 780), -600, 780)
    ws = _mul(m, ww, ww, -500, 780)
    ws = _mul(m, ws, _op(m, unreal.MaterialExpressionSubtract, _k1(m, 3.0, -500, 840), _mul(m, ww, _k1(m, 2.0, -500, 880), -400, 860), -300, 850), -200, 800)   # smoothstep
    cut = _ex(m, unreal.MaterialExpressionCollectionParameter, -600, 900)
    cut.set_editor_property("collection", mpc)
    cut.set_editor_property("parameter_name", "LAFloorSunCut")
    _out(_mul(m, _k1(m, LA_FLOOR_SPEC, -300, 220), _lerp(m, _k1(m, 1.0, -200, 900), cut, ws, -100, 880), 0, 300), unreal.MaterialProperty.MP_SPECULAR)
    # 目地: 線までの距離 d = min(frac(u), 1 − frac(u)) → 線 = saturate(1 − d / 半幅)
    def _line(w, y):
        f = _un(m, unreal.MaterialExpressionFrac, _mul(m, w, _k1(m, 1.0 / (LA_SEAM_M * M2CM), -1300, y + 40), -1180, y), -1060, y)
        d = _op(m, unreal.MaterialExpressionMin, f, _op(m, unreal.MaterialExpressionSubtract, _k1(m, 1.0, -1060, y + 60), f, -940, y + 40), -820, y)
        return _un(m, unreal.MaterialExpressionSaturate,
                   _op(m, unreal.MaterialExpressionSubtract, _k1(m, 1.0, -700, y + 40), _mul(m, d, _k1(m, 1.0 / LA_SEAM_HALF, -700, y + 80), -580, y), -460, y), -340, y)
    seam = _op(m, unreal.MaterialExpressionMax, _line(wx, 400), _line(wy, 560), -200, 480)
    col = _k3(m, [LA_SEAM_COL[0] * LA_SEAM_EK, LA_SEAM_COL[1] * LA_SEAM_EK, LA_SEAM_COL[2] * LA_SEAM_EK], -200, 600)
    _out(_mul(m, _mul(m, seam, col, -60, 520), _emis_k(m, mpc, -60, 640), 80, 560), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_la_metal_mat(name, c, mpc):
    """L-A 金属の構造物: 藍に寄せたガンメタ（輝度 = 元の材 × 0.88）・金属 0.35・粗さ 0.42・縁の菫の光（フレネル）"""
    m, path = _new_mat(name)
    base = _hue_at_lum(LA_METAL_HUE, LA_METAL_LUM * _lum(c.get("base") or [0.42, 0.4, 0.48]))
    _out(_k3(m, base, -400, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_k1(m, LA_METAL_ROUGH, -400, -180), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, LA_METAL_METALLIC, -400, -100), unreal.MaterialProperty.MP_METALLIC)
    _out(_k1(m, KIT_SPECULAR, -400, -20), unreal.MaterialProperty.MP_SPECULAR)
    rim = _fresnel(m, -800, 200, expo=4.0)
    col = _k3(m, [LA_RIM_COL[0] * LA_RIM_EK, LA_RIM_COL[1] * LA_RIM_EK, LA_RIM_COL[2] * LA_RIM_EK], -800, 320)
    _out(_mul(m, _mul(m, rim, col, -600, 240), _emis_k(m, mpc, -600, 380), -400, 300), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ 🔴 C-2N-D: 置く物（資産のインスタンス）と見えの仮の形（ディレクター裁定 2026-11-08）
#   資産 = 20 が取り込んだ /Game/XGear/CC/KitAssets/<鍵>/。置き方 = build.json の instances（設計の slots = 真実源 → export_ue / cc_slots が解く）。
#   見え: xgear.CCKitAsset（ビット = 種類）で 資産 ↔ 手続き生成の仮の形（PX）を切り替える。PXA = 資産のときだけ見える手続きの形（柱の石の台・門の足）。
#   当たり: 当たりの類（遮蔽・柱と門）は前と同じ頂点のまま（CCK_COLLIDE_ONLY = 隠す・当たりだけ）。資産・PX・PXA は当たりなし。
#   🔴 材 = 材の表（描く値 = 発注の言葉 = UE の値）: 資産のテクスチャの「形と明暗の揺れ」だけを使い、平均の色は表の類の色へ合わせる
#      （基本色 = テクスチャ × 表の色 ÷ テクスチャの平均）。L-A のビット 8（材）では表の色を L-A の金属（藍のガンメタ）へ = 類の _LA と同じ変換。
#      縁の岩 = 石は表の ROCK の色へ・苔は表の MOSS（低彩度の黄土・オリーブ）へ（Ric 指摘: 苔の橙が鮮やか）。苔の強さ = MPC（xgear.CCKitMoss で A/B）
ASSET_ROOT = "/Game/XGear/CC/KitAssets"
LUMW = (0.2126, 0.7152, 0.0722)


def _tex_classify(name):
    n = name.lower()
    if "normal" in n:
        return "Normal"
    if "orm" in n or "roughness" in n or "metallic" in n or "occlusion" in n:
        return "ORM"
    if "color" in n or "albedo" in n or "diffuse" in n or "basecolor" in n:
        return "Color"
    return None


def make_asset_mat(name, texs, am, mpc, la):
    m, path = _new_mat(name)
    tc = _ex(m, unreal.MaterialExpressionTextureSample, -2000, -300, texture=texs["Color"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    to = _ex(m, unreal.MaterialExpressionTextureSample, -2000, 200, texture=texs["ORM"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    tn = _ex(m, unreal.MaterialExpressionTextureSample, -2000, 500, texture=texs["Normal"], sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    c = _mask(m, tc, -1800, -300, rr=True, gg=True, bb=True)
    base = list(am.get("base") or [0.42, 0.40, 0.48])
    if la:
        base = _hue_at_lum(LA_METAL_HUE, LA_METAL_LUM * _lum(base))
    mo = am.get("moss")
    ref = am.get("stone_mean") if mo else am.get("tex_mean")
    ref = ref or [0.3, 0.3, 0.3]
    K = [base[i] / max(1e-4, ref[i]) for i in range(3)]
    main = _mul(m, c, _k3(m, K, -1700, -200), -1560, -260)
    if mo:
        # 🔴 C-2N-D ラン 1（同じ画素で測った）: 各軸の倍率（石の平均 → 表の ROCK・赤 ×4・青 ×7）は苔の橙の画素を赤〜橙へ増幅した
        #    = 苔を落とすと色相が 58° → 26°（相手の赤 351° へ寄る）・紛れやすい画素（ΔE < 20）8% → 24%。
        #    → 縁の岩は「表の色相 × テクスチャの輝度」で塗る（石 = ROCK の色相・苔 = MOSS の色相）= テクスチャ自身の色相を増幅しない。
        #       明暗・法線・AO はテクスチャのまま。MPC RockTint（既定 1）= 0 で資産の色のまま（輝度だけ表へ）= 前と比べる口
        k_l = _lum(base) / max(1e-4, _lum(ref))
        Yr = _mul(m, _op(m, unreal.MaterialExpressionDotProduct, c, _k3(m, LUMW, -1900, -100), -1780, -80), _k1(m, k_l, -1780, -20), -1660, -60)
        stone_n = [v / max(1e-4, _lum(base)) for v in base]
        tinted = _mul(m, Yr, _k3(m, stone_n, -1660, 20), -1540, -20)
        orig = _mul(m, c, _k1(m, k_l, -1660, 100), -1540, 80)
        rt = _ex(m, unreal.MaterialExpressionCollectionParameter, -1540, 160)
        rt.set_editor_property("collection", mpc)
        rt.set_editor_property("parameter_name", "RockTint")
        main = _lerp(m, orig, tinted, rt, -1400, 40)
        # 苔の重み w = saturate((R − B − t0) / (t1 − t0))・輝度 Y = テクスチャの輝度 × 石の倍率（明暗はテクスチャのまま）
        rr_ = _mask(m, c, -1700, -520, rr=True)
        bb_ = _mask(m, c, -1700, -460, bb=True)
        d = _op(m, unreal.MaterialExpressionSubtract, _op(m, unreal.MaterialExpressionSubtract, rr_, bb_, -1560, -500), _k1(m, mo["t0"], -1560, -440), -1440, -480)
        w = _un(m, unreal.MaterialExpressionSaturate, _mul(m, d, _k1(m, 1.0 / (mo["t1"] - mo["t0"]), -1440, -420), -1320, -470), -1200, -470)
        # 苔を落とす量（MPC MossMix・既定 1 = 落とす / 0 = 資産の苔のまま = 前後を同じランで比べる口 = xgear.CCKitMoss の 3 つ目）
        mix = _ex(m, unreal.MaterialExpressionCollectionParameter, -1200, -400)
        mix.set_editor_property("collection", mpc)
        mix.set_editor_property("parameter_name", "MossMix")
        w = _mul(m, w, mix, -1080, -440)
        k_lum = _lum(base) / max(1e-4, _lum(ref))
        Y = _mul(m, _op(m, unreal.MaterialExpressionDotProduct, c, _k3(m, LUMW, -1700, -640), -1560, -620), _k1(m, k_lum, -1560, -680), -1440, -640)
        # 🔴 C-2N-E（C-176）: 苔の目標の色 = 材の表 MOSS → MPC MossTint（実行時に xgear.CCKitMoss で動かせる = 同じランの A/B）
        tv = _ex(m, unreal.MaterialExpressionCollectionParameter, -1560, -720)
        tv.set_editor_property("collection", mpc)
        tv.set_editor_property("parameter_name", "MossTint")
        tgt = _mul(m, Y, _mask(m, tv, -1440, -720, rr=True, gg=True, bb=True), -1320, -680)
        sat = _ex(m, unreal.MaterialExpressionCollectionParameter, -1320, -780)
        sat.set_editor_property("collection", mpc)
        sat.set_editor_property("parameter_name", "MossSat")
        val = _ex(m, unreal.MaterialExpressionCollectionParameter, -1200, -820)
        val.set_editor_property("collection", mpc)
        val.set_editor_property("parameter_name", "MossVal")
        adj = _mul(m, _add(m, Y, _mul(m, _op(m, unreal.MaterialExpressionSubtract, tgt, Y, -1200, -700), sat, -1080, -720), -960, -700), val, -840, -720)
        main = _lerp(m, main, adj, w, -700, -400)
    _out(main, unreal.MaterialProperty.MP_BASE_COLOR)
    _out(tn, unreal.MaterialProperty.MP_NORMAL)
    _out(_mask(m, to, -1800, 200, rr=True), unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    _out(_k1(m, LA_METAL_ROUGH if la else float(am.get("rough") if am.get("rough") is not None else 0.6), -400, 0), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, LA_METAL_METALLIC if la else float(am.get("metal") or 0.0), -400, 80), unreal.MaterialProperty.MP_METALLIC)
    _out(_k1(m, KIT_SPECULAR, -400, 160), unreal.MaterialProperty.MP_SPECULAR)
    if la:
        rim = _fresnel(m, -800, 300, expo=4.0)
        col = _k3(m, [LA_RIM_COL[0] * LA_RIM_EK, LA_RIM_COL[1] * LA_RIM_EK, LA_RIM_COL[2] * LA_RIM_EK], -800, 420)
        _out(_mul(m, _mul(m, rim, col, -600, 340), _emis_k(m, mpc, -600, 480), -400, 400), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def _slot_tags(js, kind, src, extra):
    bit = int(js["slot_kinds"][kind]["bit"])
    grp = js["slot_kinds"][kind].get("tag") or (js["classes"].get(src) or {}).get("tag", "CC_KIT_BOARD")
    # 🔴 C-2N-E: CCK_DEFMASK_<n> = 既定（xgear.CCKitAsset −1）のときの種類のビットの和（真実源 = cc_slots.KINDS → build.json の default_mask）
    tags = [unreal.Name("CC_KIT"), unreal.Name(grp), unreal.Name("CCK_CLS_" + src), unreal.Name("CCK_SLOT_" + kind.upper()),
            unreal.Name("CCK_SLOTBIT_%d" % bit), unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))] + [unreal.Name(t) for t in extra]
    if grp.startswith("CC_SCN_"):
        tags.append(unreal.Name("CC_SCN"))
    return tags


def place_px(js, name, cls, c, m):
    """見えの仮の形（PX = 手続き生成の見え / PXA = 資産のときだけ見える手続きの形）= 当たりなし・元の類の材・元の類の群れ"""
    src = c["mat_cls"]
    mat = eal.load_asset(f"{MAT_DIR}/M_CCK_{name}_{src}")
    assert mat, f"🔴 元の類の材が無い: M_CCK_{name}_{src}"
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    a.set_actor_label(f"{PFX}{cls}")
    smc = a.static_mesh_component
    smc.set_static_mesh(m)
    smc.set_mobility(unreal.ComponentMobility.STATIC)
    smc.set_material(0, mat)
    try_props(smc, [("cast_shadow", bool(c["shadow"])), ("affect_distance_field_lighting", False)], cls)
    a.set_actor_enable_collision(False)
    extra = ["CCK_" + c["px"]]
    if src == "CRYSTAL":
        # 🔴 C-2N-G: 仮の形の結晶（PXD = 門の頭・柱の冠 = 資産と重なる飾り）も結晶の見せ方（xgear.CCCrystalLook）に従う
        extra.append("CCK_CRYSTALLOOK_%d" % CRYSTAL_LOOK_DEFAULT)
        try_props(smc, [("sort_triangles", False)], cls)
        if int(c.get("uvs") or 0) > 0:
            _uv_setup(m, cls, 2)
    a.set_editor_property("tags", _slot_tags(js, c["slot_kind"], src, extra))
    on = (int(js.get("default_mask", 0)) & int(js["slot_kinds"][c["slot_kind"]]["bit"])) != 0      # 既定でこの種類は資産 / 手続きの足し物を見せるか（🔴 真実源 = cc_slots.KINDS）
    # 🔴 C-2N-G: PXD = 資産にすでにある意匠と重なる手続きの飾り = 既定で出さない（C++ の xgear.CCCrystalDup 1 で前後を比べる）
    a.set_actor_hidden_in_game(True if c["px"] == "PXD" else (on if c["px"] == "PX" else (not on)))
    return a


def place_assets(js, name, mpc):
    inst = js.get("instances") or []
    out = {"n": 0}
    if not inst:
        return out
    A = js["assets"]
    amats = js["asset_mats"]
    meshes, mats, axis_log = {}, {}, []
    for key in sorted({i["key"] for i in inst}):
        d = f"{ASSET_ROOT}/{key}"
        found = eal.list_assets(d, recursive=True) or []
        sm = [q for q in found if eal.find_asset_data(q).asset_class_path.asset_name == "StaticMesh"]
        assert sm, f"🔴 {key} の StaticMesh が無い（{d}・20_import_cc_kit を先に）"
        mesh = eal.load_asset(sm[0])
        # 🔴 glTF → UE の軸の写像を推測で終えない: 取り込んだメッシュのバウンズ = 資産の寸法（L・T・H の m）× 100 が UE の X・Y・Z に来て、底 = 0
        bb = mesh.get_bounding_box()
        ext = (bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z)
        want = (A[key]["L"] * M2CM, A[key]["T"] * M2CM, A[key]["H"] * M2CM)
        ok = all(abs(e - w_) <= 0.02 * max(want) for e, w_ in zip(ext, want)) and abs(bb.min.z) <= 0.02 * want[2]
        axis_log.append(f"{key} X {ext[0]:.1f}/{want[0]:.1f} Y {ext[1]:.1f}/{want[1]:.1f} Z {ext[2]:.1f}/{want[2]:.1f} 底 {bb.min.z:.2f}{'' if ok else ' 🔴'}")
        unreal.log_warning(f"[CC-KITASSET] 軸: {key} のバウンズ UE X {ext[0]:.1f} × Y {ext[1]:.1f} × Z {ext[2]:.1f} cm（底 {bb.min.z:.2f}）｜ 期待（L・T・H × 100）"
                           f"{want[0]:.1f} × {want[1]:.1f} × {want[2]:.1f} → {'✅ 写像 = (L→X, T→Y, H→Z)・底 = 原点' if ok else '🔴 軸が合わない'}")
        assert ok, f"🔴 {key} の軸の写像が想定と違う（置く向き・倍率がずれる）"
        texs = {}
        for q in found:
            ad = eal.find_asset_data(q)
            if ad.asset_class_path.asset_name == "Texture2D":
                s_ = _tex_classify(str(ad.asset_name))
                if s_ and s_ not in texs:
                    texs[s_] = eal.load_asset(q)
        assert all(s_ in texs for s_ in ("Color", "ORM", "Normal")), f"🔴 {key} のテクスチャが 3 種そろわない（{sorted(texs)}）"
        meshes[key] = mesh
        am = amats[key]
        mats[key] = make_asset_mat(f"M_CCK_{name}_A_{key}", texs, am, mpc, la=False)
        if am["cls"] in LA_METAL:
            make_asset_mat(f"M_CCK_{name}_A_{key}_LA", texs, am, mpc, la=True)
            out["la_mats"] = out.get("la_mats", 0) + 1
        nsec = mesh.get_num_sections(0)
        if nsec != 1:
            unreal.log_warning(f"[CC-KITASSET] ⚠ {key} の材の区画 {nsec}（1 を想定）= 区画 0 だけに表の材を掛ける")
    by_kind = {}
    for k_i, i in enumerate(inst):
        kind, key = i["kind"], i["key"]
        src = js["slot_kinds"][kind]["cls"]
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(i["x"], i["y"], i["z"]), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-float(i["yaw"])))
        a.set_actor_label(f"{PFX}A_{kind.upper()}_{k_i:03d}")
        smc = a.static_mesh_component
        smc.set_static_mesh(meshes[key])
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        for s_ in range(max(1, meshes[key].get_num_sections(0))):
            smc.set_material(s_, mats[key])
        a.set_actor_scale3d(unreal.Vector(float(i["sx"]), float(i["sy"]), float(i["sz"])))
        a.set_actor_enable_collision(False)
        try_props(smc, [("cast_shadow", True), ("affect_distance_field_lighting", False)], f"A_{kind}")
        a.set_editor_property("tags", _slot_tags(js, kind, src, ["CCK_ASSET", "CCK_AKEY_" + key]))
        a.set_actor_hidden_in_game(not ((int(js.get("default_mask", 0)) & int(js["slot_kinds"][kind]["bit"])) != 0))
        by_kind[kind] = by_kind.get(kind, 0) + 1
    out.update({"n": len(inst), "by_kind": by_kind, "keys": sorted(meshes), "axis": axis_log})
    unreal.log_warning(f"[CC-KITASSET] 置いた資産 {len(inst)}（{', '.join('%s %d' % kv for kv in sorted(by_kind.items()))}）・材 {len(mats)} 類 + L-A {out.get('la_mats', 0)} 類")
    return out


def make_geom_mats():
    """L-A §3（書き出しの作法）: ジオメトリ表示の材 = ① 類ごとの単色（無灯火・ベクトルのパラメタ Col = C++ が類ごとに配る）② 世界の法線の色（無灯火）。
       稜線 = UE が描いた ① の色の境目 + ② の法線の折れ目（tools/look/la_export.py）= 隠れ線は描画が消す"""
    out = []
    for nm, kind in (("M_CCK_GEOM_ID", "id"), ("M_CCK_GEOM_N", "n")):
        m, path = _new_mat(nm)
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        if kind == "id":
            v = _ex(m, unreal.MaterialExpressionVectorParameter, -400, 0, parameter_name="Col", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
            _out(v, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        else:
            n = _ex(m, unreal.MaterialExpressionVertexNormalWS, -600, 0)
            _out(_add(m, _mul(m, n, _k1(m, 0.5, -600, 80), -440, 20), _k1(m, 0.5, -440, 100), -300, 40), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(m)
        eal.save_asset(path)
        out.append(nm)
    return out


def make_crystal_mat(name, c, mpc):
    """群生の材（C-2N-C）"""
    m, path = _new_mat(name)
    h = _facet(m, -1400, -300)
    # 菫 ↔ 青菫: 世界の位置のゆるい波（周期 x 53m・y 37m = 群れの大きさより広い = 群れごとに色がずれる）
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 100)
    ph = _add(m, _mul(m, _mask(m, wp, -1240, 60, rr=True), _k1(m, 1.0 / 5300.0, -1100, 20), -1000, 60),
              _mul(m, _mask(m, wp, -1240, 140, gg=True), _k1(m, 1.0 / 3700.0, -1100, 180), -1000, 140), -880, 100)
    wave = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, ph, -760, 100), _k1(m, 0.5, -760, 160), -640, 100), _k1(m, 0.5, -640, 180), -520, 100)
    col = _lerp(m, _k3(m, CRYS_COL_A, -520, 220), _k3(m, CRYS_COL_B, -520, 300), wave, -380, 220)
    _surface(m, c.get("base") or [0.2, 0.11, 0.4], c.get("rough") if c.get("rough") is not None else 0.15, h, -380, -360)
    # 発光 = (色 × (段 × (0.9 + 0.4 × 面) + 1.1 × 縁) + 白 × CRYS_WHITE × (1 − 縁)) × ek × EmisK
    #   段 = 0.45 + 0.55 × 頂点の色 R（根元 → 先端）= docs/80 §7.3「下が暗く上が明るい」。面の平均と合わせて ≒ 0.93（C-2N-B の較正の明るさを保つ）
    vc = _ex(m, unreal.MaterialExpressionVertexColor, -1400, 560)
    g = _add(m, _k1(m, CRYS_GRAD[0], -1240, 620), _mul(m, _mask(m, vc, -1240, 560, rr=True), _k1(m, CRYS_GRAD[1], -1240, 680), -1120, 580), -1000, 600)
    fr = _fresnel(m, -760, 420)
    body = _mul(m, g, _add(m, _k1(m, 0.9, -880, 640), _mul(m, h, _k1(m, 0.4, -880, 700), -760, 660), -640, 650), -520, 620)
    w = _add(m, body, _mul(m, fr, _k1(m, 1.1, -640, 480), -520, 450), -400, 520)
    wc = _mul(m, _k3(m, (1.0, 1.0, 1.0), -400, 700), _mul(m, _un(m, unreal.MaterialExpressionOneMinus, fr, -520, 740), _k1(m, CRYS_WHITE, -520, 800), -400, 760), -280, 720)
    em = _mul(m, _add(m, _mul(m, col, w, -200, 300), wc, -120, 500), _mul(m, _k1(m, float(c.get("ek") or 1.25), -200, 420), _emis_k(m, mpc, -360, 520), -120, 460), -40, 380)
    _out(em, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ C-2N-G: 結晶の質感（docs/80 §7.3 改訂・Ric 2026-11-11「透明感と輝きが無い。リアルな結晶感を」）
#   目標 = 奥行きのある透け（内側に芯が見える）・面ごとの強い鏡面の煌めき・縁の屈折。
#   (a) 不透明のまま偽装（既定・look 1）= クリアコート（面ごとの艶の差 = 太陽の煌めき）+ 面ごとの粗さの差 + 芯のパララックス（頂点の軸のデータから視線と軸の距離を解く）
#       + 内部の筋（視線の奥でノイズを読む = 視点で動く）+ 縁の屈折の見せかけ（色ごとに指数の違うフレネル = 縁に色のにじみ）
#   (b) 半透明（look 2）= 本物の半透明（屈折 IOR・前方シェーディングの鏡面・画素ごとの光）+ 同じ芯と縁。三角形の並びの順 = 固定（生成の順 = 大 → 中 → 小）、
#       案の内で UE の「三角形ソート」（r.OIT.SortedTriangles = 既定 1・部品の Sort Triangles）を xgear.CCCrystalSort で入 / 切（ソートの破綻を数で比べる）
#   計測（look 3 / 4）= 奥行きを色に焼く材（不透明 IDO / 半透明 IDT・不透明度 1）: 同じ框の 2 枚で「最後に描かれた面」と「最も手前の面」の奥行きを比べる
#       = ずれた画素 = ソートの破綻（結晶どうしの重なりで裏が見える）。B = 類（群生 0 / コア 0.15）
#   🔴 粗さの床（docs/13 §26.5 = 0.35）を結晶は割る = Ric 裁定（2026-11-11・docs/80 §7.3 改訂「面ごとの強い鏡面の煌めき」）の例外。白い点の数は ue_crystal_checks ② で測る
CRYS_A_BASE = (0.10, 0.05, 0.24)      # (a) 体の色（暗い = 奥行きを見せる。拡散が明るいと白い漆喰に見える = C-2N-C の 1 回目）
CRYS_A_ROUGH = (0.12, 0.42)           # (a) 面ごとの粗さ（床 0.35 を割る = 例外）
CRYS_A_CC_ROUGH = (0.03, 0.10)        # (a) クリアコートの粗さ（面ごと = 太陽の煌めきの鋭さが面で違う）
CRYS_A_SPEC = 0.6
CRYS_A_BODY = (0.30, 0.25)            # (a) 体の発光 = (0.30 + 0.25 × 面) × 段（C-2N-C の 0.9 + 0.4 × 面 より暗い = 芯と縁が担う）
CRYS_RIM_EXPO = (3.4, 4.0, 4.8)       # 縁のフレネルの指数（R / G / B）= 縁に色のにじみ（屈折の見せかけ）
CRYS_RIM_COL = (1.00, 0.86, 1.25)
CRYS_RIM_K = 1.1
CRYS_HEART_COL = (1.00, 0.93, 1.00)   # 芯 = 白菫
CRYS_HEART_K = 1.6
CRYS_HEART_R_K = 0.55                 # 芯の太さ ÷ 根元の太さ r0
CRYS_HEART_TAPER = 0.70               # 先端へ向けて芯を細く（1 − 0.7 × 位置）
CRYS_HEART_FADE = 0.40                # 先端へ向けて芯を暗く（1 − 0.4 × 位置）
CRYS_VEIN_DEPTH_CM = (60.0, 140.0)    # 内部の筋 = 視線の奥（面から 0.6m / 1.4m）でノイズを読む
CRYS_VEIN_PERIOD_CM = (150.0, 80.0)
CRYS_VEIN_K = (0.55, 0.30)
CRYS_B_BASE = (0.30, 0.16, 0.55)      # (b) 拡散（光を受ける = 前方シェーディング）
CRYS_B_ROUGH = (0.06, 0.28)
CRYS_B_SPEC = 0.9
CRYS_B_OPACITY = (0.30, 0.50, 0.15)   # 不透明度 = 0.30 + 0.50 × フレネル + 0.15 × (1 − 段)（根元ほど濁る）
CRYS_B_IOR = 1.3
CRYS_B_EM_K = (0.6, 0.6, 1.0, 0.4)    # (b) の発光の倍率（体 / 縁 / 芯 / 筋）= 半透明は発光 ÷ 不透明度で重なる（コアと同じ作法）


def _crys_col(m, x, y):
    """群生の色 = 菫 ↔ 青菫の世界の位置のゆるい波（make_crystal_mat と同じ）"""
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, x, y)
    ph = _add(m, _mul(m, _mask(m, wp, x + 160, y - 40, rr=True), _k1(m, 1.0 / 5300.0, x + 300, y - 80), x + 400, y - 40),
              _mul(m, _mask(m, wp, x + 160, y + 40, gg=True), _k1(m, 1.0 / 3700.0, x + 300, y + 80), x + 400, y + 40), x + 520, y)
    wave = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, ph, x + 640, y), _k1(m, 0.5, x + 640, y + 60), x + 760, y), _k1(m, 0.5, x + 760, y + 80), x + 880, y)
    return _lerp(m, _k3(m, CRYS_COL_A, x + 880, y + 120), _k3(m, CRYS_COL_B, x + 880, y + 200), wave, x + 1020, y + 120)


def _grad(m, x, y):
    """段 = 0.45 + 0.55 × 頂点の色 R（根元 → 先端）"""
    vc = _ex(m, unreal.MaterialExpressionVertexColor, x, y)
    return _add(m, _k1(m, CRYS_GRAD[0], x + 160, y + 60), _mul(m, _mask(m, vc, x + 160, y, rr=True), _k1(m, CRYS_GRAD[1], x + 160, y + 120), x + 280, y + 20), x + 400, y + 40)


def _heart(m, x, y):
    """芯のパララックス（C-2N-G）: 頂点の座標の組 = 軸へのずれ o（盤面 m）・軸の長さ L / 頂点の色 G, B = 軸の向き（yaw, pitch・盤面）・A = 根元の太さ r0 ÷ 8m。
       画素ごとに視線（カメラ → この画素の面）と軸の線分の最短距離を解く → 芯 = (1 − 距離 ÷ 芯の太さ)²（先端へ細く・暗く）。
       視線の最近点は面より奥に限る（面の手前に芯を描かない）= 斜めから見ると芯は面の奥で細く暗くなる = 奥行き。
       盤面 → UE の軸 = (x, −y, z)（export の写像と同じ）。戻り = 0〜1 のスカラ"""
    uv0 = _uv(m, 0, x, y)
    uv1 = _uv(m, 1, x, y + 100)
    cm = _k1(m, M2CM, x + 160, y + 200)
    ox = _mask(m, uv0, x + 160, y, rr=True)
    oy = _mul(m, _mask(m, uv0, x + 160, y + 50, gg=True), _k1(m, -1.0, x + 280, y + 70), x + 360, y + 50)
    oz = _mask(m, uv1, x + 160, y + 100, rr=True)
    o3 = _mul(m, _app(m, _app(m, ox, oy, x + 480, y), oz, x + 600, y), cm, x + 720, y)
    Lcm = _op(m, unreal.MaterialExpressionMax, _mul(m, _mask(m, uv1, x + 160, y + 150, gg=True), cm, x + 300, y + 150), _k1(m, 1.0, x + 300, y + 200), x + 440, y + 160)
    vc = _ex(m, unreal.MaterialExpressionVertexColor, x, y + 260)
    g_ = _mask(m, vc, x + 160, y + 260, gg=True)
    b_ = _mask(m, vc, x + 160, y + 320, bb=True)
    # 🔴 build3: VertexColor の既定の出力は float3（RGB）= マスク 0001 が「成分が足りない」で落ちた → A は出力ピン "A" から取る
    a_ = _ex(m, unreal.MaterialExpressionMultiply, x + 300, y + 480)
    if not mel.connect_material_expressions(vc, "A", a_, "A"):
        raise RuntimeError("🔴 VertexColor の A がつながらない")
    _link(_k1(m, 1.0, x + 160, y + 440), a_, "B")
    # d（盤面）= (cos p cos y, cos p sin y, sin p): y = 2πG → Sine/Cosine 周期 1 / p = πB − π/2 → cos p = sin(πB)・sin p = −cos(πB) = 周期 2
    cy = _un(m, unreal.MaterialExpressionCosine, g_, x + 300, y + 240, period=1.0)
    sy = _un(m, unreal.MaterialExpressionSine, g_, x + 300, y + 290, period=1.0)
    cp = _un(m, unreal.MaterialExpressionSine, b_, x + 300, y + 340, period=2.0)
    sp = _mul(m, _un(m, unreal.MaterialExpressionCosine, b_, x + 300, y + 390, period=2.0), _k1(m, -1.0, x + 300, y + 440), x + 420, y + 400)
    dx = _mul(m, cp, cy, x + 440, y + 250)
    dy = _mul(m, _mul(m, cp, sy, x + 440, y + 300), _k1(m, -1.0, x + 440, y + 350), x + 540, y + 310)    # UE の y = −盤面の y
    d3 = _un(m, unreal.MaterialExpressionNormalize, _app(m, _app(m, dx, dy, x + 640, y + 280), sp, x + 740, y + 300), x + 840, y + 300)
    r0 = _mul(m, a_, _k1(m, 800.0, x + 300, y + 480), x + 440, y + 470)          # cm
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, x, y + 560)
    cam = _ex(m, unreal.MaterialExpressionCameraPositionWS, x, y + 620)
    v = _op(m, unreal.MaterialExpressionSubtract, wp, cam, x + 160, y + 580)
    u = _un(m, unreal.MaterialExpressionNormalize, v, x + 300, y + 580)
    ds = _un(m, unreal.MaterialExpressionLength, v, x + 300, y + 640)
    apt = _add(m, wp, o3, x + 860, y + 100)
    w0 = _op(m, unreal.MaterialExpressionSubtract, cam, apt, x + 1000, y + 300)
    bb = _op(m, unreal.MaterialExpressionDotProduct, u, d3, x + 1000, y + 400)
    dd = _op(m, unreal.MaterialExpressionDotProduct, u, w0, x + 1000, y + 460)
    ee = _op(m, unreal.MaterialExpressionDotProduct, d3, w0, x + 1000, y + 520)
    den = _op(m, unreal.MaterialExpressionMax, _un(m, unreal.MaterialExpressionOneMinus, _mul(m, bb, bb, x + 1140, y + 400), x + 1260, y + 400),
              _k1(m, 0.002, x + 1260, y + 450), x + 1380, y + 420)
    sc = _op(m, unreal.MaterialExpressionDivide, _op(m, unreal.MaterialExpressionSubtract, _mul(m, bb, ee, x + 1140, y + 480), dd, x + 1260, y + 490), den, x + 1500, y + 480)
    tc = _op(m, unreal.MaterialExpressionDivide, _op(m, unreal.MaterialExpressionSubtract, ee, _mul(m, bb, dd, x + 1140, y + 560), x + 1260, y + 560), den, x + 1500, y + 560)
    sc2 = _op(m, unreal.MaterialExpressionMax, sc, ds, x + 1620, y + 500)                                                     # 面より奥
    tcc = _op(m, unreal.MaterialExpressionMin, _op(m, unreal.MaterialExpressionMax, tc, _k1(m, 0.0, x + 1500, y + 620), x + 1620, y + 580), Lcm, x + 1740, y + 580)
    P = _add(m, cam, _mul(m, u, sc2, x + 1740, y + 480), x + 1860, y + 480)
    Q = _add(m, apt, _mul(m, d3, tcc, x + 1860, y + 580), x + 1980, y + 560)
    dist = _un(m, unreal.MaterialExpressionLength, _op(m, unreal.MaterialExpressionSubtract, P, Q, x + 2100, y + 520), x + 2220, y + 520)
    ft = _op(m, unreal.MaterialExpressionDivide, tcc, Lcm, x + 1860, y + 660)
    rad = _op(m, unreal.MaterialExpressionMax,
              _mul(m, _mul(m, r0, _un(m, unreal.MaterialExpressionOneMinus, _mul(m, ft, _k1(m, CRYS_HEART_TAPER, x + 1980, y + 700), x + 2100, y + 680), x + 2220, y + 680), x + 2340, y + 660),
                   _k1(m, CRYS_HEART_R_K, x + 2340, y + 720), x + 2460, y + 680),
              _k1(m, 5.0, x + 2460, y + 740), x + 2580, y + 700)
    h = _un(m, unreal.MaterialExpressionSaturate, _un(m, unreal.MaterialExpressionOneMinus, _op(m, unreal.MaterialExpressionDivide, dist, rad, x + 2700, y + 560), x + 2820, y + 560), x + 2940, y + 560)
    fade = _un(m, unreal.MaterialExpressionOneMinus, _mul(m, ft, _k1(m, CRYS_HEART_FADE, x + 2700, y + 700), x + 2820, y + 700), x + 2940, y + 700)
    return _mul(m, _mul(m, h, h, x + 3060, y + 560), fade, x + 3180, y + 600)


def _veins(m, col, x, y):
    """内部の筋（C-2N-G）: 視線の奥（面から CRYS_VEIN_DEPTH_CM）の世界の位置でノイズを読む = 面の中で視点とともに動く（奥行きの見せかけ）。戻り = 色"""
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, x, y)
    cam = _ex(m, unreal.MaterialExpressionCameraPositionWS, x, y + 60)
    u = _un(m, unreal.MaterialExpressionNormalize, _op(m, unreal.MaterialExpressionSubtract, wp, cam, x + 160, y + 20), x + 300, y + 20)
    acc = None
    for k_, (dep, per, kk) in enumerate(zip(CRYS_VEIN_DEPTH_CM, CRYS_VEIN_PERIOD_CM, CRYS_VEIN_K)):
        yy = y + 160 + k_ * 260
        pos = _add(m, wp, _mul(m, u, _k1(m, dep, x + 300, yy), x + 440, yy), x + 560, yy)
        n_ = _ex(m, unreal.MaterialExpressionNoise, x + 700, yy, scale=1.0 / per, quality=2, levels=2, output_min=0.0, output_max=1.0,
                 noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX, turbulence=True, level_scale=2.0)
        _link(pos, n_, "")
        vv = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, n_, _k1(m, 0.52, x + 860, yy + 60), x + 980, yy),
                                                           _k1(m, 3.0, x + 980, yy + 60), x + 1100, yy), x + 1220, yy)
        t_ = _mul(m, vv, _k1(m, kk, x + 1220, yy + 60), x + 1340, yy)
        acc = t_ if acc is None else _add(m, acc, t_, x + 1460, yy)
    return _mul(m, col, acc, x + 1600, y + 300)


def _rim(m, x, y):
    """縁の屈折の見せかけ = 色ごとに指数の違うフレネル（縁に色のにじみ）× CRYS_RIM_COL × CRYS_RIM_K。戻り = 色"""
    fr = [_fresnel(m, x, y + 80 * k_, expo=e_) for k_, e_ in enumerate(CRYS_RIM_EXPO)]
    rgb = _app(m, _app(m, fr[0], fr[1], x + 200, y), fr[2], x + 320, y + 40)
    return _mul(m, _mul(m, rgb, _k3(m, CRYS_RIM_COL, x + 320, y + 160), x + 460, y + 80), _k1(m, CRYS_RIM_K, x + 460, y + 200), x + 580, y + 100)


def _polish_surface(m, h, h2, x, y, base, rough, spec, clear_coat):
    """(a)/(b) の面: 体の色 × (0.55 + 0.6 × 面)・面ごとの粗さ（🔴 床を掛けない = 例外）・specular・金属 0・クリアコート（不透明だけ）
       🔴 クリアコートは隠れた属性（MP_CustomData0 / 1）= 属性ノード（MakeMaterialAttributes）経由。これを呼んだ後の _out は全部その属性ノードへ入る（発光も）
          = 発光の _out より先に呼ぶこと"""
    mma = _attrs_begin(m, x + 900, y + 200) if clear_coat else None
    bc = _mul(m, _k3(m, base, x, y), _add(m, _k1(m, 0.55, x, y + 70), _mul(m, h, _k1(m, 0.6, x, y + 130), x + 140, y + 100), x + 260, y + 80), x + 400, y + 40)
    _out(bc, unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_lerp(m, _k1(m, rough[0], x, y + 200), _k1(m, rough[1], x, y + 260), h2, x + 200, y + 220), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, spec, x + 200, y + 320), unreal.MaterialProperty.MP_SPECULAR)
    _out(_k1(m, 0.0, x + 200, y + 380), unreal.MaterialProperty.MP_METALLIC)
    if clear_coat:
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_CLEAR_COAT)
        _link(_k1(m, 1.0, x + 200, y + 440), mma, "ClearCoat")
        _link(_lerp(m, _k1(m, CRYS_A_CC_ROUGH[0], x, y + 500), _k1(m, CRYS_A_CC_ROUGH[1], x, y + 560), h, x + 200, y + 520), mma, "ClearCoatRoughness")


def _set_translucent_surface(m, label):
    """(b) の半透明の設定（屈折 IOR・前方シェーディング = 画素ごとの光と鏡面・SSR・影は型抜き）。設定できた名前を [CC-KIT] に印字（書いたつもりで終えない）"""
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    pairs = [("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING),
             ("refraction_method", unreal.RefractionMode.RM_INDEX_OF_REFRACTION),
             ("screen_space_reflections", True), ("cast_dynamic_shadow_as_masked", True), ("opacity_mask_clip_value", 0.2)]
    ok, ng = [], []
    for nm, v in pairs:
        try:
            m.set_editor_property(nm, v)
            ok.append(nm)
        except Exception as e:  # noqa: BLE001
            ng.append(f"{nm}({e!r})")
    unreal.log_warning(f"[CC-KIT] 半透明の設定 {label}: 書けた {', '.join(ok)}{'・🔴 書けない ' + ', '.join(ng) if ng else ''}")
    return not ng


def make_crystal_mat_a(name, c, mpc):
    """(a) 不透明のまま偽装（C-2N-G・既定 look 1）"""
    m, path = _new_mat(name)
    h = _facet(m, -3400, -600)
    h2 = _facet(m, -3400, -400, k=(41.123, 17.771, 63.389), mul=0.29)
    _polish_surface(m, h, h2, -2600, -700, CRYS_A_BASE, CRYS_A_ROUGH, CRYS_A_SPEC, clear_coat=True)
    col = _crys_col(m, -3400, 0)
    g = _grad(m, -3400, 300)
    body = _mul(m, _mul(m, col, g, -2000, 100), _add(m, _k1(m, CRYS_A_BODY[0], -2300, 220), _mul(m, h, _k1(m, CRYS_A_BODY[1], -2300, 280), -2180, 250), -2060, 230), -1880, 150)
    rim = _rim(m, -2600, 500)
    heart = _mul(m, _k3(m, CRYS_HEART_COL, -1600, 1000), _mul(m, _heart(m, -5200, 1200), _k1(m, CRYS_HEART_K, -1700, 1100), -1600, 1080), -1480, 1020)
    veins = _veins(m, col, -3400, 2200)
    em0 = _add(m, _add(m, body, rim, -1300, 300), _add(m, heart, veins, -1300, 900), -1100, 500)
    em = _mul(m, em0, _mul(m, _k1(m, float(c.get("ek") or 1.25), -1100, 700), _emis_k(m, mpc, -1250, 760), -960, 720), -800, 560)
    _out(em, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_crystal_mat_b(name, c, mpc):
    """(b) 本物の半透明（C-2N-G・look 2）。発光 ÷ 不透明度 = 光の量を (a) と揃える（コアの (a′) と同じ作法）"""
    m, path = _new_mat(name)
    ok = _set_translucent_surface(m, name)
    h = _facet(m, -3400, -600)
    h2 = _facet(m, -3400, -400, k=(41.123, 17.771, 63.389), mul=0.29)
    _polish_surface(m, h, h2, -2600, -700, CRYS_B_BASE, CRYS_B_ROUGH, CRYS_B_SPEC, clear_coat=False)
    col = _crys_col(m, -3400, 0)
    g = _grad(m, -3400, 300)
    fr = _fresnel(m, -2600, 1500, expo=3.0)
    op = _un(m, unreal.MaterialExpressionSaturate,
             _add(m, _add(m, _k1(m, CRYS_B_OPACITY[0], -2400, 1500), _mul(m, fr, _k1(m, CRYS_B_OPACITY[1], -2400, 1560), -2280, 1530), -2160, 1510),
                  _mul(m, _un(m, unreal.MaterialExpressionOneMinus, g, -2400, 1640), _k1(m, CRYS_B_OPACITY[2], -2400, 1700), -2280, 1660), -2040, 1560), -1900, 1560)
    _out(op, unreal.MaterialProperty.MP_OPACITY)
    _out(_k1(m, CRYS_B_IOR, -1900, 1700), unreal.MaterialProperty.MP_REFRACTION)
    kb, kr, kh, kv = CRYS_B_EM_K
    body = _mul(m, _mul(m, col, g, -2000, 100), _add(m, _k1(m, CRYS_A_BODY[0] * kb, -2300, 220), _mul(m, h, _k1(m, CRYS_A_BODY[1] * kb, -2300, 280), -2180, 250), -2060, 230), -1880, 150)
    rim = _mul(m, _rim(m, -2600, 500), _k1(m, kr, -2000, 640), -1900, 560)
    heart = _mul(m, _k3(m, CRYS_HEART_COL, -1600, 1000), _mul(m, _heart(m, -5200, 1200), _k1(m, CRYS_HEART_K * kh, -1700, 1100), -1600, 1080), -1480, 1020)
    veins = _mul(m, _veins(m, col, -3400, 2200), _k1(m, kv, -1700, 2400), -1600, 2300)
    em0 = _add(m, _add(m, body, rim, -1300, 300), _add(m, heart, veins, -1300, 900), -1100, 500)
    em = _mul(m, em0, _mul(m, _k1(m, float(c.get("ek") or 1.25), -1100, 700), _emis_k(m, mpc, -1250, 760), -960, 720), -800, 560)
    em = _op(m, unreal.MaterialExpressionDivide, em, op, -700, 620)
    _out(em, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    assert ok, f"🔴 {name}: 半透明の設定を書けなかった（上の [CC-KIT] 行）= 案 (b) が (b) でない"
    return m


def make_depth_id_mats(name, cls, b_val):
    """計測の材（C-2N-G・look 3 / 4）: 発光 = (frac(奥行き cm ÷ 300), frac(奥行き ÷ 5000), 類)・無灯火。IDO = 不透明 / IDT = 半透明（不透明度 1・(b) と同じ並びで描かれる）。
       同じ框の 2 枚の差 = 「最後に描かれた面」≠「最も手前の面」= ソートの破綻の画素（tools/c2n/kit/ue_sort_check.py）"""
    out = []
    for sfx, trans in (("IDO", False), ("IDT", True)):
        m, path = _new_mat(f"M_CCK_{name}_{cls}_{sfx}")
        m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        if trans:
            m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
            _out(_k1(m, 1.0, -400, 400), unreal.MaterialProperty.MP_OPACITY)
        pd = _ex(m, unreal.MaterialExpressionPixelDepth, -1000, 0)
        r = _un(m, unreal.MaterialExpressionFrac, _op(m, unreal.MaterialExpressionDivide, pd, _k1(m, 300.0, -900, 80), -780, 20), -640, 20)
        g = _un(m, unreal.MaterialExpressionFrac, _op(m, unreal.MaterialExpressionDivide, pd, _k1(m, 5000.0, -900, 200), -780, 140), -640, 140)
        rgb = _app(m, _app(m, r, g, -500, 60), _k1(m, float(b_val), -640, 260), -380, 120)
        _out(rgb, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(m)
        eal.save_asset(path)
        out.append(path)
    return out


def _uv_setup(m, cls, want):
    """C-2N-G: 結晶の芯の軸（TEXCOORD_0 / 1）を取り込みで失わない = ライトマップの UV を作らない・UV を全精度に。数を読み戻して確かめる（docs/56 類型 D）"""
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    bs = sms.get_lod_build_settings(m, 0)
    try_props(bs, [("generate_lightmap_u_vs", False), ("use_full_precision_u_vs", True)], f"{cls}.build")
    sms.set_lod_build_settings(m, 0, bs)
    n = int(sms.get_num_uv_channels(m, 0))
    unreal.log_warning(f"[CC-KIT] 頂点の座標の組（芯の軸）: {cls} = {n} 組（{'✅' if n >= want else '🔴 足りない'}・書き出し {want} 組）")
    assert n >= want, f"🔴 {cls} の UV が {n} 組（{want} 組が要る = 芯のパララックスが効かない）= 取り込みで落ちた"
    return n


def _core_graph(m, c, mpc, states, translucent, core, polish=False):
    """コアの材の中身: 状態の色（State 0〜3）× (内側の光 + 縁 + 面)。translucent = 本物の半透明（屈折・不透明度）"""
    h = _facet(m, -1600, -420)
    st = _ex(m, unreal.MaterialExpressionScalarParameter, -1600, 0, parameter_name="State", default_value=0.0)
    hold = _ex(m, unreal.MaterialExpressionScalarParameter, -1600, 460, parameter_name="PulseHold", default_value=-1.0)
    neu = c.get("emis") or [0.88, 0.90, 0.94]
    blue = states.get("blue", {}).get("emis", [0.10, 0.35, 1.0])
    red = states.get("red", {}).get("emis", [1.0, 0.10, 0.25])

    def wgt(center, y):
        d = _op(m, unreal.MaterialExpressionSubtract, st, _k1(m, center, -1440, y + 30), -1300, y)
        return _un(m, unreal.MaterialExpressionSaturate, _un(m, unreal.MaterialExpressionOneMinus, _un(m, unreal.MaterialExpressionAbs, d, -1180, y), -1060, y), -940, y)
    wN, wB, wR, wC = wgt(0.0, -40), wgt(1.0, 40), wgt(2.0, 120), wgt(3.0, 200)
    # 争奪の脈打ち: p = 0.5 + 0.5 sin(2π f t)（Sine の周期 1 = 入力 1 で 1 周）→ smoothstep(0.3, 0.7, p) = 両端に留まる
    t = _ex(m, unreal.MaterialExpressionTime, -1600, 300)
    p = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, t, _k1(m, CORE_STATE_PULSE_HZ, -1600, 360), -1440, 320), -1320, 320),
                     _k1(m, 0.5, -1320, 380), -1200, 330), _k1(m, 0.5, -1200, 390), -1080, 340)
    e0, e1 = CORE_PULSE_EDGE
    u = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, p, _k1(m, e0, -1080, 400), -960, 340),
                                                       _k1(m, 1.0 / (e1 - e0), -960, 400), -840, 350), -720, 350)
    live = _mul(m, _mul(m, u, u, -600, 330), _op(m, unreal.MaterialExpressionSubtract, _k1(m, 3.0, -720, 420), _mul(m, u, _k1(m, 2.0, -720, 470), -600, 440), -480, 420), -360, 360)
    # 測る口: PulseHold ≥ 0 = その相で止める（0 = 青の端 / 1 = 赤の端）・既定 −1 = 脈打つ（xgear.CCCorePulse）
    on = _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, hold, _k1(m, 1000.0, -1440, 520), -1320, 480), _k1(m, 1.0, -1320, 540), -1200, 500), -1080, 500)
    pulse = _lerp(m, live, _un(m, unreal.MaterialExpressionSaturate, hold, -1080, 560), on, -240, 420)
    kB, kR = _k3(m, blue, -360, 520), _k3(m, red, -360, 600)
    cC = _lerp(m, kB, kR, pulse, -120, 520)
    acc = _mul(m, _k3(m, neu, -800, -80), wN, -660, -60)
    acc = _add(m, acc, _mul(m, kB, wB, -660, 40), -520, -20)
    acc = _add(m, acc, _mul(m, kR, wR, -660, 140), -400, 20)
    col = _add(m, acc, _mul(m, cC, wC, 0, 240), 60, 60)
    # 🔴 C-2N-C の 1 回目の框: 体が一様に光り、体の色（明るい拡散）が日向で白く飛んで「白い漆喰の山」に見えた（澄んだ結晶に見えない）
    #    → 体は暗い色（拡散を抜く）+ 面ごとの明るさ + 縁の光 + 「芯の光の柱」（下）。見せかけの透明 = 内に光る芯が、どの面を通しても透けて見える
    # 芯の光の柱 = 視線（カメラ → この画素）が山の軸（鉛直・盤面の原点）のそばを通るほど明るい
    #   d = |Cx·vy − Cy·vx| ÷ |v.xy|（視線と鉛直の軸の水平の距離）・明るさ = (1 − d ÷ R)²・高さで弱める（足元 1 → 頂 0.15）
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1600, 700)
    cam = _ex(m, unreal.MaterialExpressionCameraPositionWS, -1600, 780)
    v = _un(m, unreal.MaterialExpressionNormalize, _op(m, unreal.MaterialExpressionSubtract, wp, cam, -1460, 740), -1340, 740)
    vx, vy = _mask(m, v, -1220, 700, rr=True), _mask(m, v, -1220, 760, gg=True)
    cx, cy = _mask(m, cam, -1220, 820, rr=True), _mask(m, cam, -1220, 880, gg=True)
    num = _un(m, unreal.MaterialExpressionAbs, _op(m, unreal.MaterialExpressionSubtract, _mul(m, cx, vy, -1100, 760), _mul(m, cy, vx, -1100, 840), -980, 800), -860, 800)
    den = _op(m, unreal.MaterialExpressionMax, _un(m, unreal.MaterialExpressionLength, _mask(m, v, -1100, 900, rr=True, gg=True), -980, 900), _k1(m, 0.05, -980, 960), -860, 920)
    dl = _op(m, unreal.MaterialExpressionDivide, num, den, -740, 840)
    heart_r_cm = CORE_HEART_R_K * float(core.get("h", 76.0)) * 100.0
    hg0 = _un(m, unreal.MaterialExpressionSaturate, _un(m, unreal.MaterialExpressionOneMinus, _mul(m, dl, _k1(m, 1.0 / heart_r_cm, -740, 900), -620, 860), -500, 860), -380, 860)
    hg = _mul(m, hg0, hg0, -260, 860)
    zf, hh = float(core.get("z", -5.9)) * 100.0, float(core.get("h", 76.0)) * 100.0
    pz = _mask(m, wp, -1100, 1000, bb=True)
    hf = _op(m, unreal.MaterialExpressionSubtract, _k1(m, 1.0, -980, 1060),
             _mul(m, _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, pz, _k1(m, zf, -980, 1000), -860, 1000),
                                                                  _k1(m, 1.0 / hh, -860, 1060), -740, 1020), -620, 1020), _k1(m, 0.55, -620, 1080), -500, 1040), -380, 1040)
    fr = _fresnel(m, -920, 1120, expo=2.5)
    vc = _ex(m, unreal.MaterialExpressionVertexColor, -1600, 1240)
    cg = _add(m, _k1(m, CORE_GRAD[0], -1440, 1300), _mul(m, _mask(m, vc, -1440, 1240, rr=True), _k1(m, CORE_GRAD[1], -1440, 1360), -1320, 1260), -1200, 1280)
    # 🔴 L-A ビット 256（コアの作り直し (b2)）: 面の土台・縁・芯の倍率（既定 1 = C-2N-C の (b)・C++ がビットで書く）
    la_body = _ex(m, unreal.MaterialExpressionScalarParameter, -560, 1240, parameter_name="LABody", default_value=1.0)
    la_rim = _ex(m, unreal.MaterialExpressionScalarParameter, -980, 1240, parameter_name="LARim", default_value=1.0)
    la_heart = _ex(m, unreal.MaterialExpressionScalarParameter, -300, 960, parameter_name="LAHeart", default_value=1.0)
    w = _mul(m, _add(m, _mul(m, _k1(m, CORE_BODY[0], -380, 1120), la_body, -440, 1120), _mul(m, h, _k1(m, CORE_BODY[1], -380, 1180), -260, 1150), -140, 1130), cg, -80, 1200)
    w = _add(m, w, _mul(m, _mul(m, fr, _k1(m, CORE_RIM, -800, 1180), -680, 1160), la_rim, -560, 1180), -20, 1100)
    hface = _op(m, unreal.MaterialExpressionMin,
                _add(m, _k1(m, CORE_HEART_FACET[0], -260, 1060), _mul(m, h, _k1(m, CORE_HEART_FACET[1], -260, 1120), -140, 1090), -20, 1080),
                _k1(m, 1.0, -20, 1140), 40, 1100)
    w = _add(m, w, _mul(m, _mul(m, _mul(m, _mul(m, hg, hf, -140, 980), _k1(m, CORE_HEART, -140, 1040), -20, 1000), la_heart, 20, 1000), hface, 60, 1040), 100, 1000)
    if polish:
        # 🔴 C-2N-G: 結晶ごとの芯（頂点の軸のデータ・パララックス）+ 縁の色のにじみ + 内部の筋 = 群生の (a)/(b) と同じ部品
        w = _add(m, w, _mul(m, _heart(m, -5400, 1600), _k1(m, CORE_HEART2, 2200, 1600), 2300, 1560), 180, 1060)
    em = _mul(m, _mul(m, col, w, 160, 300), _mul(m, _k1(m, float(c.get("ek") or 1.2), 160, 420), _emis_k(m, mpc, 0, 520), 240, 460), 320, 380)
    if polish:
        em = _add(m, em, _mul(m, _add(m, _rim(m, 400, 1300), _veins(m, col, 400, 2000), 1100, 1500), _mul(m, _k1(m, float(c.get("ek") or 1.2), 1100, 1700), _emis_k(m, mpc, 1000, 1780), 1220, 1740), 1340, 1600), 1460, 900)
    if translucent:
        # 不透明度 = 0.22 + 0.6 × 縁（正面ほど透ける）。🔴 半透明の色は × 不透明度で重なる（BasePassPixelShader.usf = Color × Opacity + 背景 × (1 − Opacity)）
        #    → 発光 ÷ 不透明度 = 光の量を (b) と揃える（違いは「透ける」と「屈折」だけ = 公平な A/B）
        top = CORE_B_OP if polish else CORE_TRANS_OP     # 🔴 C-2N-G: 磨いた半透明（CORE_B）は f1 で白く飛んだ（xcc）= 不透明度の土台を上げる（÷ 不透明度の倍率が下がる）
        op0 = _lerp(m, _k1(m, top[1], -760, 980), _k1(m, top[0], -760, 940), wN, -640, 960)   # 中立の重み 1 = 0.22 / 0 = 0.50
        op = _un(m, unreal.MaterialExpressionSaturate, _add(m, op0, _mul(m, _fresnel(m, -760, 1060, expo=3.0), _k1(m, 0.6, -760, 1120), -640, 1080), -520, 1040), -400, 1040)
        _out(op, unreal.MaterialProperty.MP_OPACITY)
        _out(_k1(m, 1.45, -400, 1160), unreal.MaterialProperty.MP_REFRACTION)
        em = _op(m, unreal.MaterialExpressionDivide, em, op, 440, 420)
        if polish:
            em = _mul(m, em, _k1(m, CORE_B_EM_K, 440, 480), 520, 440)   # 🔴 C-2N-G: CORE_B の白飛び（f1 の xcc）→ 発光を落とす
    if polish:
        # 🔴 面の設定（クリアコート = 属性ノード）を発光の出力より先に（属性ノードを作った後の _out は全部そこへ入る）
        h2 = _facet(m, -1600, -620, k=(41.123, 17.771, 63.389), mul=0.29)
        _polish_surface(m, h, h2, -380, -360, c.get("base") or [0.72, 0.73, 0.76], CRYS_A_ROUGH if not translucent else CORE_B_ROUGH,
                        CRYS_A_SPEC if not translucent else CRYS_B_SPEC, clear_coat=not translucent)
    else:
        _surface(m, c.get("base") or [0.72, 0.73, 0.76], c.get("rough") if c.get("rough") is not None else 0.3, h, -380, -360, kb=(0.6, 0.4))
    _out(em, unreal.MaterialProperty.MP_EMISSIVE_COLOR)


CORE_B_OP = (0.40, 0.60)   # C-2N-G: CORE_B の不透明度の土台（中立 0.40 → 制圧中 0.60）= CORE_TRANS の (0.22, 0.50) より濁る（白飛びを抑える）
CORE_B_EM_K = 0.5          # C-2N-G: CORE_B の発光の倍率（f1 の xcc = 山が白い塊に飛んだ → 半分）
CORE_B_ROUGH = (0.15, 0.35)
CORE_HEART2 = 0.9   # C-2N-G: コアの結晶ごとの芯（軸のパララックス）の倍率（芯の光の柱 CORE_HEART 2.2 とは別・足す）


def make_core_mats(name, c, mpc, states, core):
    """(b) 不透明 + 縁 + 内側の光（既定の材 = 類の材）/ (a′) 本物の半透明（xgear.CCCoreLook 1）
       🔴 C-2N-G: + _CORE_A（磨いた不透明 = look 1・既定）/ _CORE_B（磨いた半透明 + 屈折 = look 2）/ _CORE_IDO・_CORE_IDT（計測）。前の 2 つは変えない（look 0 = C-2N-C の見え）"""
    m, path = _new_mat(f"M_CCK_{name}_CORE")
    _core_graph(m, c, mpc, states, translucent=False, core=core)
    mel.recompile_material(m)
    eal.save_asset(path)
    mt, path_t = _new_mat(f"M_CCK_{name}_CORE_TRANS")
    mt.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    try_props(mt, [("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING),
                   ("cast_dynamic_shadow_as_masked", True), ("opacity_mask_clip_value", 0.2)], "CORE_TRANS")
    _core_graph(mt, c, mpc, states, translucent=True, core=core)
    mel.recompile_material(mt)
    eal.save_asset(path_t)
    unreal.log_warning(f"[CC-KIT] コアの材: {path}（不透明 = 案 b・look 0）/ {path_t}（半透明 = 案 a′・look 0 + xgear.CCCoreLook 1・"
                       f"blend {mt.get_editor_property('blend_mode')}）｜ 群生と分ける色 = 無色 {list(c.get('emis') or [])}")
    ma, path_a = _new_mat(f"M_CCK_{name}_CORE_A")
    _core_graph(ma, c, mpc, states, translucent=False, core=core, polish=True)
    mel.recompile_material(ma)
    eal.save_asset(path_a)
    mb, path_b = _new_mat(f"M_CCK_{name}_CORE_B")
    okb = _set_translucent_surface(mb, f"M_CCK_{name}_CORE_B")
    _core_graph(mb, c, mpc, states, translucent=True, core=core, polish=True)
    mel.recompile_material(mb)
    eal.save_asset(path_b)
    assert okb, "🔴 CORE_B: 半透明の設定を書けなかった"
    ids = make_depth_id_mats(name, "CORE", 0.15)
    unreal.log_warning(f"[CC-KIT] コアの材（C-2N-G）: {path_a}（磨いた不透明 = look 1・既定）/ {path_b}（磨いた半透明 + 屈折 = look 2）/ 計測 {', '.join(ids)}")
    return m


def make_mark_mat():
    """印の材（C-2N-B）: 光を受けない一色（マゼンタ）。xgear.CCKitMark <類> が同じランの A/B で差し替え、
       画面に写っている画素だけを数える（外環から沈んだ広場の床・制圧の光が何 % 写るか = 建てた物で測る）。"""
    name = "M_CCK_MARK"
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    k = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -600, 0)
    k.set_editor_property("constant", unreal.LinearColor(4.0, 0.0, 4.0, 1.0))
    mel.connect_material_property(k, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def points(mesh, min_n=1):
    try:
        smd = mesh.get_static_mesh_description(0)
        out = []
        for i in range(smd.get_vertex_count()):
            vid = unreal.VertexID()
            vid.set_editor_property("id_value", i)
            p = smd.get_vertex_position(vid)
            out.append((p.x, p.y, p.z))
        if len(out) >= min_n:
            return out
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[18] 頂点を読めない: {e!r}")
    return None


def import_glb(glb, dest, nanite, complex_collision):
    for q in (eal.list_assets(dest, recursive=True) or []):
        eal.delete_asset(q)
    task = unreal.AssetImportTask()
    task.filename = glb
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    at.import_asset_tasks([task])
    found = [q for q in (eal.list_assets(dest, recursive=True) or [])
             if eal.find_asset_data(q).asset_class_path.asset_name == "StaticMesh"]
    assert found, f"🔴 取り込みに失敗（{glb}）"
    m = eal.load_asset(found[0])
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ns = m.get_editor_property("nanite_settings")
    if bool(ns.get_editor_property("enabled")) != bool(nanite):
        ns.set_editor_property("enabled", bool(nanite))
        sms.set_nanite_settings(m, ns, True)
    if complex_collision:
        bs = m.get_editor_property("body_setup")
        if bs:
            bs.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    eal.save_loaded_asset(m)
    return m


def build_one(js_path):
    js = json.load(open(js_path, encoding="utf-8"))
    level, name = js["level"], js["name"]
    rep = {"name": name}
    if eal.does_asset_exist(level):
        les.load_level(level)
        removed = 0
        for a in list(eas.get_all_level_actors()):
            if a.get_actor_label().startswith(PFX):
                eas.destroy_actor(a)
                removed += 1
        unreal.log(f"既存レベルを再構築（{PFX} アクタ {removed} 体を削除）: {level}")
    else:
        assert les.new_level_from_template(level, TEMPLATE), "テンプレートからのレベル作成に失敗"
        for a in list(eas.get_all_level_actors()):
            if a.get_actor_label() == "Floor":
                eas.destroy_actor(a)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    # ---- 材（設計の材の表）と発光の尺 ----
    el = math.radians(float(js["look"].get("sun_el", 32.0)))
    l18 = 0.18 * (SUN_LUX * math.sin(el) + 0.35 * SUN_LUX) / math.pi
    emis_k = l18 / 0.2080 * EMIS_CAL
    # 🔴 C-2N-D: 苔の強さの既定 = 材の表の MOSS（縁の岩の資産の材が読む）
    _moss = next((v.get("moss") for v in (js.get("asset_mats") or {}).values() if v.get("moss")), None)
    mpc = ensure_mpc(emis_k, _moss)
    make_mark_mat()   # 印の材（xgear.CCKitMark）
    rep["geom_mats"] = make_geom_mats()   # L-A §3: ジオメトリ表示（xgear.CCKitGeom）
    # 制圧の光の状態の材（C-2N-B・確認部屋の見本 xgear.CCMarkState）= 青 / 赤 × 高い印 / 床の線。値 = 設計の STATE_COL・STATE_EK・ZONE_EK（材の表と同じ作法 = 色 × ek × EmisK）
    n_state = 0
    for st, v in (js.get("states") or {}).items():
        for kind, ek in (("MARK", v["mark_ek"]), ("ZONE", v["zone_ek"])):
            make_mat(f"M_CCK_{name}_ST_{st.upper()}_{kind}", {"base": [0.0, 0.0, 0.0], "emis": v["emis"], "ek": ek, "rough": 1.0, "metal": 0.0}, mpc)
            n_state += 1
    rep["state_mats"] = n_state
    # 🔴 C-2N-E: 本体の無い類（GUNMETAL・縁の岩を全部 PX へ出した ROCK）の材だけ作る = PX の元の類の材
    for src_, c_ in (js.get("mat_only") or {}).items():
        if c_.get("mist"):
            rep["mist_mat"] = make_mist_mat(f"M_CCK_{name}_{src_}", c_, js.get("mist") or {})   # 🔴 C-2N-F: 霧の面 = 半透明の雲の材
        else:
            make_mat(f"M_CCK_{name}_{src_}", c_, mpc)
    gen = js["gen_dir"]
    n_mesh = n_col = n_tri = 0
    # 🔴 C-2N-D: 見えの仮の形（PX_ / PXA_）は元の類の材を使う = 元の類を先に作る（並びの最後へ回す）
    for cls, c in sorted(js["classes"].items(), key=lambda kv: (1 if kv[1].get("px") else 0, kv[0])):
        glb = os.path.join(gen, c["file"])
        assert os.path.exists(glb), f"🔴 glb が無い: {glb}（export_ue.py --build を先に）"
        m = import_glb(glb, f"{MESH_ROOT}/{name}/{cls}", c["nanite"], c["collide"])
        if c.get("px"):
            place_px(js, name, cls, c, m)
            n_mesh += 1
            n_tri += int(c["tris"])
            continue
        if cls == "MARKER":
            # 🔴 glTF → UE の軸の写像を推測で終えない: 印（盤面の座標 marker）の頂点が (x, −y, z)·100 に来ていること
            P = points(m)
            assert P, "🔴 印の頂点を読めない = 軸を検査できない"
            mx, my, mz = js["marker"]
            cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P); cz = sum(p[2] for p in P) / len(P)
            ok = abs(cx - mx * M2CM) < 500 and abs(cy + my * M2CM) < 500 and abs(cz - mz * M2CM) < 500
            unreal.log_warning(f"[CC-KIT] 軸: 印の重心 UE ({cx:.0f}, {cy:.0f}, {cz:.0f}) cm ｜ 期待 ({mx * M2CM:.0f}, {-my * M2CM:.0f}, {mz * M2CM:.0f}) ｜ "
                               f"{'✅ 写像 = (x, −y, z)' if ok else '🔴 軸が合わない'}")
            assert ok, "🔴 glTF → UE の軸の写像が想定と違う"
            continue
        if cls in ("CRYSTAL", "CORE"):
            # 🔴 C-2N-C: 材が頂点の色（根元 → 先端の段）を読む = 取り込みで色が落ちたら全部の結晶が先端の明るさで光る（黙って違う絵）→ 確かめて止める
            sms_ = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            hv = None
            for fn in ("has_vertex_colors",):
                if hasattr(sms_, fn):
                    hv = bool(getattr(sms_, fn)(m))
            unreal.log_warning(f"[CC-KIT] 頂点の色: {cls} = {'在る ✅' if hv else ('🔴 無い' if hv is False else '確かめる口が無い（StaticMeshEditorSubsystem.has_vertex_colors）')}")
            assert hv is True, f"🔴 {cls} の頂点の色を確かめられない / 取り込まれていない（材の段が効かない）= 確かめられないことも合格にしない（docs/56 類型 D）"
        if cls in ("CRYSTAL", "CORE") and int(c.get("uvs") or 0) > 0:
            _uv_setup(m, cls, 2)      # 🔴 C-2N-G: 芯の軸（TEXCOORD_0 / 1）が取り込まれていること
        if cls == "CRYSTAL":
            mat = make_crystal_mat(f"M_CCK_{name}_{cls}", c, mpc)                       # look 0 = C-2N-C の見え（前）
            make_crystal_mat_a(f"M_CCK_{name}_{cls}_A", c, mpc)                         # look 1 = (a) 不透明のまま偽装（既定）
            make_crystal_mat_b(f"M_CCK_{name}_{cls}_B", c, mpc)                         # look 2 = (b) 半透明
            rep["crystal_id_mats"] = make_depth_id_mats(name, cls, 0.0)                 # look 3 / 4 = 計測
        elif cls == "CORE":
            mat = make_core_mats(name, c, mpc, js.get("states") or {}, js.get("core") or {})
        else:
            mat = make_mat(f"M_CCK_{name}_{cls}", c, mpc)
        # L-A（docs/80 §7）: 類の材の写し（xgear.LA 4 = 床 / 8 = 材で C++ が差し替える）
        if cls in LA_FLOOR:
            make_la_floor_mat(f"M_CCK_{name}_{cls}_LA", c, mpc)
            rep["la_mats"] = rep.get("la_mats", 0) + 1
        elif cls in LA_METAL:
            make_la_metal_mat(f"M_CCK_{name}_{cls}_LA", c, mpc)
            rep["la_mats"] = rep.get("la_mats", 0) + 1
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        a.set_actor_label(f"{PFX}{cls}")
        smc = a.static_mesh_component
        smc.set_static_mesh(m)
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        smc.set_material(0, mat)
        try_props(smc, [("cast_shadow", bool(c["shadow"])),
                        # 🔴 C-2N-B: 類ごとにまとめた形は盤面いっぱいに広い = 距離場が粗く、柱の頭に黒い帯・床板の下に黒いしみ・すすが出た
                        #    （敵対的レビュー §4・同じランの A/B = xgear.CCKitSDF 0 で消えた）→ 距離場の照明に入れない（xgear.CCKitSDF 1 で戻せる）
                        ("affect_distance_field_lighting", False)], cls)
        if c["collide"]:
            smc.set_collision_profile_name("BlockAll")
            n_col += 1
        else:
            a.set_actor_enable_collision(False)
        tags = [unreal.Name("CC_KIT"), unreal.Name(c["tag"]), unreal.Name("CCK_CLS_" + cls)]   # 類の印 = xgear.CCKitMark が類ごとに印の材へ差し替える
        if cls in ("CRYSTAL", "CORE"):
            # 🔴 C-2N-G: 結晶の見せ方の既定（xgear.CCCrystalLook −1 = このタグ = 1 = (a) 不透明のまま偽装）。三角形ソートは C++ が look 2 / 4 で入れる
            tags.append(unreal.Name("CCK_CRYSTALLOOK_%d" % CRYSTAL_LOOK_DEFAULT))
            try_props(smc, [("sort_triangles", False)], cls)
        if c["walk"]:
            tags.append(unreal.Name("XG_DECK"))
        if c["tag"].startswith("CC_SCN_"):
            tags.append(unreal.Name("CC_SCN"))
        if c.get("render") is False:
            # 🔴 C-2N-D: 当たりだけの類（遮蔽・柱と門 = 三角形が全部 置く物）= 見えは仮の形（PX）か資産が持つ。当たりは前と同じ頂点のまま
            tags.append(unreal.Name("CCK_COLLIDE_ONLY"))
            a.set_actor_hidden_in_game(True)
            try_props(smc, [("cast_shadow", False)], cls)
            rep["collide_only"] = rep.get("collide_only", []) + [cls]
        a.set_editor_property("tags", tags)
        n_mesh += 1
        n_tri += int(c["tris"])
    rep["meshes"], rep["collide"], rep["tris"] = n_mesh, n_col, n_tri
    # ---- 🔴 C-2N-D: 置く物 = 資産のインスタンス（20 が取り込んだ CC/KitAssets/<鍵>）
    rep["assets"] = place_assets(js, name, mpc)

    # ---- 柵（見えない箱 = 機体だけを止める）----
    cube = eal.load_asset(CUBE_PATH)
    for k, f in enumerate(js["fences"]):
        zc = (f["z0"] + f["z1"]) / 2
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(f["cx"], f["cy"], zc),
                                       unreal.Rotator(roll=0.0, pitch=0.0, yaw=-f["yaw"]))
        a.set_actor_label(f"{PFX}FENCE_{k:04d}")
        smc = a.static_mesh_component
        smc.set_static_mesh(cube)
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        a.set_actor_scale3d(unreal.Vector(f["len"], f["thick"], f["z1"] - f["z0"]))
        smc.set_collision_profile_name("BlockAll")
        smc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_IGNORE)
        smc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_CAMERA, unreal.CollisionResponseType.ECR_IGNORE)
        try_props(smc, [("cast_shadow", False)], "fence")
        a.set_actor_hidden_in_game(True)
        smc.set_visibility(False)
        # 🔴 C-2N-F: 外環の柵の背の高い箱に印（C++ がビット 512 = 腰壁のとき当たりを切り、腰壁の箱へ替える）
        ftags = [unreal.Name("CC_KIT"), unreal.Name("CC_FENCE")]
        if f.get("outer"):
            ftags += [unreal.Name("CCK_FENCE_TALL_OUTER"), unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))]
        a.set_editor_property("tags", ftags)
    rep["fences"] = len(js["fences"])
    # ---- 🔴 C-2N-F（L5 の比較・腰壁）: 外環の柵の「壁の形に一致する当たり」= 床 −0.3〜+1.2m の箱。既定は当たり無効（C++ がビット 512 のとき有効にする）。
    #    カメラを止める（BlockAll）。🔴 C-2N-G（Ric 判定 M5）: 射線（Visibility）も止める = 壁の面に当たる弾は止まり、壁の上（床 +1.2m より上）を越える弾は通る
    #    （背の高い箱は前のまま = 射線を通す）。射線の計器 [CC-SIGHT] の目は床 +1.5m = 壁の上 → 署名は幾何で変わらない = 壁の検算は [CC-WALLPROBE]（C++）
    for k, f in enumerate(js.get("fence_waist") or []):
        zc = (f["z0"] + f["z1"]) / 2
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(f["cx"], f["cy"], zc),
                                       unreal.Rotator(roll=0.0, pitch=0.0, yaw=-f["yaw"]))
        a.set_actor_label(f"{PFX}WAIST_{k:04d}")
        smc = a.static_mesh_component
        smc.set_static_mesh(cube)
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        a.set_actor_scale3d(unreal.Vector(f["len"], f["thick"], f["z1"] - f["z0"]))
        smc.set_collision_profile_name("BlockAll")
        smc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_VISIBILITY, unreal.CollisionResponseType.ECR_BLOCK)
        try_props(smc, [("cast_shadow", False)], "waist")
        a.set_actor_hidden_in_game(True)
        smc.set_visibility(False)
        a.set_actor_enable_collision(False)
        a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CC_FENCE"), unreal.Name("CCK_FENCE_WAIST"),
                                       unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))])
    rep["fence_waist"] = len(js.get("fence_waist") or [])
    unreal.log_warning(f"[CC-KIT] 柵の箱 {rep['fences']}（外環の背の高い箱 {sum(1 for f in js['fences'] if f.get('outer'))} に印）+ 腰壁の箱 {rep['fence_waist']}（既定 = 当たり無効・ビット 512 で有効）")

    # ---- 空・太陽・霧・露出（設計の空と光 = REPORT_C2N §7。点光は置かない）----
    lk = js["look"]
    az = math.radians(float(lk.get("sun_az", 180.0)))       # 盤面の方位（x 東 = 0・反時計回り）。光の進む向き = 太陽の反対
    sun_rot = unreal.Rotator(roll=0.0, pitch=-float(lk.get("sun_el", 32.0)),
                             yaw=math.degrees(math.atan2(math.sin(az), -math.cos(az))))
    sc = lk.get("sun_color", [1.0, 0.82, 0.73])
    # 🔴 C-2N-B: 設計の表の色は線形（Blender の灯の色 = 線形）。UE の灯の色は sRGB の FColor で持つ = 線形 → sRGB に直してから 0〜255 に。
    #    （直す前は線形の数をそのまま sRGB のバイトに入れていた = UE の太陽が線形 1.000,0.638,0.491 = 描いた色 1.0,0.82,0.73 より赤い。
    #     [CC-KITLOOK] の読み戻しで見つけた = 描く値 = 発注の言葉 = UE の値 の破れ）
    def _srgb8(v):
        v = max(0.0, min(1.0, float(v)))
        s_ = 12.92 * v if v <= 0.0031308 else 1.055 * (v ** (1.0 / 2.4)) - 0.055
        return int(round(max(0.0, min(1.0, s_)) * 255))
    for a in list(eas.get_all_level_actors()):
        cls = a.get_class().get_name()
        if cls == "DirectionalLight":
            a.set_actor_rotation(sun_rot, False)
            try_props(a.get_editor_property("light_component"),
                      [("intensity", SUN_LUX), ("light_color", unreal.Color(r=_srgb8(sc[0]), g=_srgb8(sc[1]), b=_srgb8(sc[2]), a=255)),
                       ("cast_shadows", True), ("atmosphere_sun_light", True)], "Sun")
        elif cls == "SkyLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY_INT), ("real_time_capture", True)], "SkyLight")
        elif cls == "VolumetricCloud":
            # 🔴 C-2N-B: 空の雲（テンプレートの体積雲）は描いた空に無い = 合格の天候の絵（晴れた菫の靄 + 下の雲海）と違う（敵対的レビュー 1-3「曇天」）
            #    → ゲームの中で隠す（消さない = xgear.CCKitAtmos 3 で戻せる）。🔴 校正のための一時的な除外ではない（雲は日向の色の偏りの原因ではなかった = REPORT_C2NB §3.4）
            a.set_actor_hidden_in_game(True)
            rep["sky_cloud_hidden"] = rep.get("sky_cloud_hidden", 0) + 1
        elif cls == "SkyAtmosphere":
            for sa in a.get_components_by_class(unreal.SkyAtmosphereComponent):
                try_props(sa, [("sky_luminance_factor", unreal.LinearColor(SKY_LUM, SKY_LUM, SKY_LUM, 1.0))], "SkyAtmosphere")
        elif cls == "ExponentialHeightFog":
            fc = lk.get("fog_color", [0.6, 0.57, 0.8])
            try_props(a.get_editor_property("component"),
                      [("fog_density", 10.0 * float(lk.get("fog_density", 0.00022))), ("fog_height_falloff", 0.0167),
                       ("fog_inscattering_luminance", unreal.LinearColor(fc[0], fc[1], fc[2], 1.0)),
                       ("start_distance", float(lk.get("fog_start", 80.0)) * M2CM),
                       ("fog_max_opacity", float(lk.get("fog_max", 0.85))), ("enable_volumetric_fog", False)], "Fog")
        elif cls == "PostProcessVolume" and a.get_actor_label().startswith(PFX):
            eas.destroy_actor(a)
    if not rep.get("sky_cloud_hidden"):
        # 前の建て直し（C-2N-B の途中）で雲のアクタを消していた = 置き直して隠す（戻せる形にそろえる）
        vc = eas.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        vc.set_actor_hidden_in_game(True)
        rep["sky_cloud_hidden"] = 1
        rep["sky_cloud_respawned"] = 1
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label(PFX + "PPV")
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    s.override_auto_exposure_method = True
    s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
    s.override_auto_exposure_bias = True
    s.override_bloom_intensity = True
    s.bloom_intensity = BLOOM
    try:
        s.override_auto_exposure_apply_physical_camera_exposure = True
        s.auto_exposure_apply_physical_camera_exposure = False
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"apply_physical_camera_exposure 設定不可（{e!r}）")
    s.auto_exposure_bias = EXPOSURE_EV
    ppv.settings = s

    # ---- GameMode / PlayerStart（青の 1 番機の出撃点）----
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    sp = js["spawn_a"]
    loc = ue_xyz(sp["x"], sp["y"], sp["z"] + 1.5)
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=-sp["yaw"])
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location_and_rotation(loc, rot, False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, loc, rot)

    # ---- 🔴 PRISMFALL の住人が居ないこと ----
    bad = {}
    n_all = 0
    for a in eas.get_all_level_actors():
        n_all += 1
        cn = a.get_class().get_name()
        if cn.startswith("XGear"):
            bad[cn] = bad.get(cn, 0) + 1
    assert not bad, f"🔴 CC のレベルに XGear* のアクタが置かれている: {bad}"
    les.save_current_level()
    unreal.log_warning(f"[18] {level}: 形 {n_mesh} 類（計 {n_tri} 三角形・当たり {n_col} 類）・柵 {rep['fences']} 枚 ｜ 太陽 {SUN_LUX} lx・"
                       f"方位 {lk.get('sun_az')}°・仰角 {lk.get('sun_el')}° ｜ 発光の尺 EmisK {emis_k:.3f}（L18 {l18:.3f}）｜ 露出 EV {EXPOSURE_EV} ｜ "
                       f"全アクタ {n_all} ｜ XGear* のアクタ 0 体 ✅ ｜ 点光 0 ｜ GameMode = {GM_CLASS}")
    return rep


def main():
    paths = []
    for p in sorted(glob.glob(os.path.join(REPO, "data", "cc_*.build.json"))):
        try:
            if json.load(open(p, encoding="utf-8")).get("builder") == "kit":
                paths.append(p)
        except Exception:  # noqa: BLE001
            pass
    assert paths, "🔴 builder = kit の建材（data/cc_*.build.json）が無い — export_ue.py --build を先に"
    for p in paths:
        build_one(p)
    unreal.log_warning(f"=== 18_build_cc_kit {VER} END（正常終了・保存済み・{len(paths)} 盤面）===")


try:
    main()
except Exception:  # noqa: BLE001
    unreal.log_error("🔴 18_build_cc_kit 失敗:\n" + traceback.format_exc())
    raise
