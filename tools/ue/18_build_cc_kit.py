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

VER = "BETA-F3"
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


def ensure_mpc(emis_k, moss=None, look=None):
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
                   ("MossMix", 1.0), ("RockTint", 1.0),
                   # 🔴 L-B 段 1: 発光の線の倍率（ビット 32・C++ が書く・切れば 1）/ 床 v2 の水たまりの閾値（ビット 16）
                   ("LBLineK", 1.0), ("LBPuddleThr", LB_PUDDLE_THR),
                   # 🔴 L-B 段 1 続き（Ric 2026-11-12 19:09）: 床 v2 の明るさの補い（暗い東の下限への床の寄与を 0 以上へ）・濡れた石の暗さ / 空の層（ビット 8）の尺・高い雲の量・星
                   ("LBFloorGain", LB_FLOOR_GAIN), ("LBWetDark", LB_FLOOR_WET_DARK), ("LBSkyK", 1.0), ("LBCirrus", 1.0), ("LBStarK", 1.0),
                   # 🔴 L-B 段 2: 資産の上を向く面の埃（ビット 512・0 = 無し）/ 桁の側面の石積み（ビット 1024・0 = 無し = 床 v2 の側面は前のまま）
                   ("LBDust", 0.0), ("LBStone", 0.0), ("LBFloorGrain", 1.0)):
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
    # 🔴 L-B 段 1（結晶 v2）: 結晶の材が読む太陽の向き（盤面の座標・単位）と色（最大 = 1）・部品の値。実行時に C++ が書く（太陽を動かしたら追う・xgear.LBParam Gem*）
    lk_ = look or {}
    az_, el_ = math.radians(float(lk_.get("sun_az", 180.0))), math.radians(float(lk_.get("sun_el", 22.0)))
    sc_ = lk_.get("sun_color", [1.0, 0.82, 0.73])
    mx_ = max(sc_) or 1.0
    vs = [v]
    for nm, val in (("GemSunDir", (math.cos(el_) * math.cos(az_), math.cos(el_) * math.sin(az_), math.sin(el_), 0.0)),
                    ("GemSunCol", (sc_[0] / mx_, sc_[1] / mx_, sc_[2] / mx_, 1.0)),
                    ("GemPar", GEM_PAR), ("GemPar2", GEM_PAR2), ("GemLo", GEM_LO), ("GemLo2", GEM_LO2), ("GemLo3", GEM_LO3), ("GemHi", GEM_HI),
                    # 🔴 β（Ric 2026-11-22〜23）: 雲海（尺・起伏の陰影・流れ m/s・細かい模様）/ 明るい側・暗い側の色 / 根元を雲へ溶かす（雲の頂 z m・溶ける高さ m・むら m・量 0〜1）/ 遠景の山の影絵の色
                    ("CSeaA", CSEA_A), ("CSeaLit", CSEA_LIT), ("CSeaShade", CSEA_SHADE), ("CSeaRoot", CSEA_ROOT), ("RidgeCol", RIDGE_COL),
                    # p248: 遠景の山の影絵の、類ごとの明るさの倍率（x = R1・y = R2・z = R3）。C++ が書く（山を遠くへ下げたとき、暗さを保つ）
                    ("RidgeGain", (RIDGE_SIL_GAIN["RIDGE1"], RIDGE_SIL_GAIN["RIDGE2"], RIDGE_SIL_GAIN["RIDGE3"], 1.0)),
                    # p253: 制圧中の色の揺れの混ぜ具合（x = コア・y・z = サブ拠点 2 つ・0 = 元の色・0.5 = 間の色・1 = 制圧している側の色）。C++ が毎フレーム書く
                    ("GlowMix", (0.0, 0.0, 0.0, 0.0)),
                    # 🔴 夜（Ric 2026-11-26・docs/80 §13.21）: 空の層の材が読む。NgA = (夜 0〜1・星 0〜1・地平の残照・天の川) / NgB = (空の色の尺・青緑の量・高い雲の残り・きらめく星)。
                    #    既定 = 夜 0（夕暮れ = 前の見え）。C++（AXGearCCBoardView::ApplyNight）がサーバーの試合の時計から書く。
                    #    NgC = (ランタンの点き 0〜1・発光の尺・未使用・未使用)= ランタンの材（段 2）が読む
                    ("NgA", (0.0, 0.0, 1.0, 1.0)), ("NgB", (1.0, 1.0, 0.5, 1.0)), ("NgC", (0.0, 1.0, 0.0, 0.0))):      # a = 霧を掛けない写しの不透明度
        q = unreal.CollectionVectorParameter()
        q.set_editor_property("parameter_name", nm)
        q.set_editor_property("default_value", unreal.LinearColor(float(val[0]), float(val[1]), float(val[2]), float(val[3])))
        vs.append(q)
    mpc.set_editor_property("vector_parameters", vs)
    eal.save_asset(path)
    return mpc


LB_LINE = ("GLOW_W", "GLOW_A", "GLOW_B", "GLOW_V", "ZONE", "MARK", "MARK2", "RINGA")      # L-B ビット 32: 発光の線・輪・印（芯を強く = × MPC.LBLineK）


def make_placeholder_mat(name, c, local=False):
    """🔴 C-2P（Ric 2026-11-15）: 仮の形の材 = 材の表の色 + 斜めの縞（世界の座標・周期 2.4m・暗い帯 = 色 × 0.45）=「仮」と分かる印。発光なし
       🔴 C-4H 段 4: local = 部品の座標で縞を引く写し（動く葉の上を模様が滑らない）= (WorldPosition − ObjectPositionWS) を World → Local へ回す
       （前例 13_build_king_gate_mat.py）。葉のアクタが原点・回転なし（倒れた姿）なら世界の座標と同じ値"""
    m, path = _new_mat(name)
    base = list(c.get("base") or [0.5, 0.48, 0.55])
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)
    if local:
        op = _ex(m, unreal.MaterialExpressionObjectPositionWS, -1600, 120)
        dif = _op(m, unreal.MaterialExpressionSubtract, wp, op, -1500, 40)
        tr = _ex(m, unreal.MaterialExpressionTransform, -1450, 0)
        tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
        tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        if not mel.connect_material_expressions(dif, "", tr, ""):
            raise RuntimeError(f"🔴 仮の形の材（部品の座標）{name}: 変換のノードがつながらない")
        wp = tr
    d = _op(m, unreal.MaterialExpressionDotProduct, wp, _k3(m, [1.0 / 240.0, 1.0 / 240.0, 1.0 / 240.0], -1400, 160), -1200, 60)
    fr = _un(m, unreal.MaterialExpressionFrac, d, -1050, 60)
    st = _un(m, unreal.MaterialExpressionSaturate,
             _mul(m, _op(m, unreal.MaterialExpressionSubtract, fr, _k1(m, 0.5, -1050, 160), -900, 80), _k1(m, 40.0, -900, 180), -760, 100), -620, 100)
    col = _lerp(m, _k3(m, base, -620, -120), _k3(m, [base[0] * 0.45, base[1] * 0.45, base[2] * 0.45], -620, -40), st, -460, -60)
    _out(col, unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_k1(m, 0.85, -400, 0), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, 0.0, -400, 80), unreal.MaterialProperty.MP_METALLIC)
    _out(_k1(m, KIT_SPECULAR, -400, 160), unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_mat(name, c, mpc, line=False):
    """材の表の 1 行 → 単色の材（毎回作り直す）。発光 = 色 × ek × MPC.EmisK（line = 発光の線の類 = さらに × MPC.LBLineK）"""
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
        if line and c.get("neon"):
            # 🔴 批評 1 回目（E・4 体とも「一様な白い帯で芯と減衰の区別が無い」）: 管の中心（視線と法線が揃う所）= 芯 × 2.9・縁 = × 0.30 で菫へ寄る
            fr_ = _ex(m, unreal.MaterialExpressionFresnel, -700, 560, exponent=0.6, base_reflect_fraction=0.0)
            kk_ = _lerp(m, _k3(m, (2.9, 2.9, 2.9), -700, 640), _k3(m, (0.21, 0.165, 0.30), -700, 700), fr_, -560, 620)
            mul3 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -420, 560)
            mel.connect_material_expressions(mul, "", mul3, "A")
            mel.connect_material_expressions(kk_, "", mul3, "B")
            mul = mul3
        if line:
            lk = mel.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -500, 480)
            lk.set_editor_property("collection", mpc)
            lk.set_editor_property("parameter_name", "LBLineK")
            mul2 = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 380)
            mel.connect_material_expressions(mul, "", mul2, "A")
            mel.connect_material_expressions(lk, "", mul2, "B")
            mul = mul2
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


LB_DUST_COL = (0.50, 0.46, 0.62)       # 埃の色（薄紫・線形）
LB_DUST_N0 = 0.55                      # 法線の z がこれより上の面から乗り始める
LB_STONE_HLSL = r"""
struct FSt
{
    float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float vn(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h2(i), h2(i + float2(1, 0)), f.x), lerp(h2(i + float2(0, 1)), h2(i + float2(1, 1)), f.x), f.y);
    }
};
FSt S;

float3 Pm = Pw * 0.01;
float pwm = length(fwidth(Pm));
float2 rd_ = normalize(Pm.xy + 1e-4);
float rr_ = length(Pm.xy);
float radial_ = abs(dot(normalize(Nw.xy + 1e-5), rd_));
float um = (radial_ > 0.7) ? atan2(Pm.y, Pm.x) * rr_ : ((abs(Nw.x) > abs(Nw.y)) ? Pm.y : Pm.x);
float rowm = floor(Pm.z / CourseM);
float uu = um / BlockM + 0.5 * fmod(abs(rowm), 2.0) + 0.37 * frac(sin(rowm * 91.7) * 43758.5453);
float blk = floor(uu);
float fzm = frac(Pm.z / CourseM);
float fum = frac(uu);
float djm = min(min(fzm, 1.0 - fzm) * CourseM, min(fum, 1.0 - fum) * BlockM);
float wjm = max(0.016, 0.75 * pwm);
float jm = saturate(1.0 - djm / wjm) * saturate(0.016 / wjm);
float hm = frac(sin(blk * 127.1 + rowm * 311.7) * 43758.5453);
float top = saturate((Nw.z - 0.70) / 0.2);
if (Mode < 0.5)
{
    // 石積み（橋脚）: 段 CourseM・石の幅 BlockM・石ごとの明暗・目地
    return float4(1.0 + 0.30 * (hm - 0.5), jm * (1.0 - top), top, 0.0);
}
// 岩の層（台地・崖）: 水平の層（起伏でうねる）・層ごとの明暗・層の下端の影の線・縦の浸食の筋・上の面は埃
float w1 = S.vn(Pm.xy / 45.0) * 3.0 + S.vn(Pm.xy / 11.0) * 0.9;
float v = (Pm.z + w1) / CourseM;
float rw = floor(v);
float f = frac(v);
float hr = frac(sin(rw * 78.233) * 43758.5453);
float th = lerp(0.05, 0.12, frac(hr * 7.31));
float fade = saturate(CourseM * 0.10 / max(pwm, 1e-3));
float ledge = smoothstep(th, 0.0, f) * fade;
float fine = 0.5 + 0.5 * sin(v * 25.13 + 3.0 * S.vn(Pm.xy / 6.0));
float streak = S.vn(float2(atan2(Pm.y, Pm.x) * rr_ / 5.0, Pm.z / 18.0));
float val = 1.0 + 0.20 * (hr - 0.5) + 0.06 * (fine - 0.5) * fade + 0.12 * (streak - 0.5);
val = lerp(val, 1.10 + 0.08 * (S.vn(Pm.xy / 7.0) - 0.5), top);
return float4(val, ledge * (1.0 - top), top, 0.0);
"""
LB_STONE_CLS = {"PIER": (0.0, 0.55, 1.25), "CRADLE": (0.0, 0.45, 1.1), "CLIFF": (1.0, 2.4, 1.0),
                "CRYS_PED": (1.0, 2.4, 1.0)}      # 類 → (0 石積み / 1 岩の層, 段 m, 石の幅 m)。🔴 β: 結晶の台の箱 = 前の類 CLIFF と同じ岩の層（xgear.LB 32768 を切った前の見えを前と同じに）


def make_lb_stone_mat(name, c, mpc, cfg):
    """L-B 段 2（ビット 1024）: 無地の橋脚 = 石積みの目地 / 無地の台地・崖 = 岩の層。色は類の色のまま（明暗と目地だけ）"""
    m, path = _new_mat(name)
    cu = _ex(m, unreal.MaterialExpressionCustom, -1300, 0)
    cu.set_editor_property("code", LB_STONE_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "LBStone")
    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1700, 0)), ("Nw", _ex(m, unreal.MaterialExpressionVertexNormalWS, -1700, 80)),
             ("Mode", _k1(m, cfg[0], -1700, 160)), ("CourseM", _k1(m, cfg[1], -1700, 230)), ("BlockM", _k1(m, cfg[2], -1700, 300))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 石の材 {name}: 入力 {nm} がつながらない")
    val = _mask(m, cu, -1000, -60, rr=True)
    joint = _mask(m, cu, -1000, 20, gg=True)
    base = c.get("base") or [0.4, 0.38, 0.45]
    col = _mul(m, _mul(m, _k3(m, base, -1000, -200), val, -820, -140), _lerp(m, _k1(m, 1.0, -820, -40), _k1(m, 0.55, -820, 0), joint, -700, -20), -560, -100)
    _out(col, unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_lerp(m, _k1(m, float(c.get("rough") if c.get("rough") is not None else 0.85), -820, 120), _k1(m, 0.95, -820, 160), joint, -700, 140), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, 0.0, -560, 220), unreal.MaterialProperty.MP_METALLIC)
    _out(_k1(m, KIT_SPECULAR, -560, 280), unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# 🔴 β 橋と撮影: 可動橋の葉と一緒に回る資産（C++ が種類ごとに 1 つのインスタンスの部品へまとめて動かす = xgear.CCBridgeMerge）の材 = 使い道の旗（インスタンスの網）を建てる時に立てる。
#    旗が無い材をインスタンスの網に載せると既定の材に落ちる（実走 p_merge1 = 灰色の腰壁）。C++ は旗の無い材の種類をまとめない（元の部品で出す）= 旗を外しても絵は壊れない
ISM_ASSET_KEYS = ("CC_WAISTWALL_01", "CC_TB_RIB_01", "CC_TB_BUFFER_01", "CC_TB_HATCH_COLLAR_01")


def make_asset_mat(name, texs, am, mpc, la):
    m, path = _new_mat(name)
    if any(k_ in name for k_ in ISM_ASSET_KEYS):
        try_props(m, [("used_with_instanced_static_meshes", True)], name)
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
    far = am.get("far")
    if far:
        # 🔴 L-C 段 C（近い台地 = 霧の中に立つ遠い岩・CC_MESA_*）: 軸ごとの倍率（テクスチャの平均 → 表の RIDGE1）は、暗く青いテクスチャ（MESA_04 の平均 0.07, 0.08, 0.19）の
        #    横縞を濃い青の帯に増幅した（框 xrc・vA = 「青い縞の塔」）。→ 縁の岩と同じ作法 = 表の色相 × テクスチャの輝度（テクスチャ自身の色相を増幅しない）+
        #    輝度の振れを縮める（far.contrast・1 = テクスチャのまま / 0 = 無地。横縞は L-B 段 2 の批評で「走査線」と読まれた = 形は幾何と光で出す）
        k_lf = _lum(base) / max(1e-4, _lum(ref))
        Yt = _mul(m, _op(m, unreal.MaterialExpressionDotProduct, c, _k3(m, LUMW, -1900, -900), -1780, -880), _k1(m, k_lf, -1780, -820), -1660, -860)
        Yc = _lerp(m, _k1(m, _lum(base), -1660, -780), Yt, _k1(m, float(far.get("contrast", 0.5)), -1660, -720), -1540, -800)
        main = _mul(m, Yc, _k3(m, [v / max(1e-4, _lum(base)) for v in base], -1540, -720), -1420, -780)
    # 🔴 L-B 段 2（ビット 512 = 資産の上の層）: 上を向く面に薄紫の埃（参照の雪の役 = 面の向きの情報・資産どうしの色調をそろえる）。量 = MPC LBDust（0 = 無し = 前のまま）
    nz_ = _mask(m, _ex(m, unreal.MaterialExpressionPixelNormalWS, -700, -640), -560, -640, bb=True)
    up_ = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, nz_, _k1(m, LB_DUST_N0, -560, -580), -440, -620),
                                                         _k1(m, 1.0 / (1.0 - LB_DUST_N0), -440, -560), -320, -600), -200, -600)
    main = _lerp(m, main, _k3(m, LB_DUST_COL, -320, -700), _mul(m, _mul(m, up_, up_, -200, -680), _mpc_s(m, mpc, "LBDust", -200, -760), -80, -700), 40, -500)
    root_k = None
    if far and far.get("root"):
        # 🔴 β（Ric 2026-11-22〜23）: 遠い岩（近い台地・渓谷）の根元 = 雲の頂より下を雲海の色へ溶かす（MPC CSeaRoot.w = 0 で前の見え）
        sea_ = _csea_lite(m, mpc, 500, -1400)      # 軽い版（w2: 渓谷 +0.05 ms）
        root_k = _csea_root(m, mpc, sea_, 900, -1200)
        main = _mul(m, main, _un(m, unreal.MaterialExpressionOneMinus, root_k, 1100, -1100), 1250, -900)
        _out(_mul(m, _mask(m, sea_, 900, -1500, rr=True, gg=True, bb=True), root_k, 1100, -1400), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    lamp = am.get("lamp")
    lamp_e = None
    if lamp:
        # 🔴 β 夜 段 2（Ric 2026-11-26・docs/80 §13.21）: ランタン = 珠の部分にだけ発光（籠は光らせない）。部品は 1 枚のテクスチャ = 珠の色の範囲から切り出す:
        #    珠 = 明るく（輝度 > lum0）暖かい（R − B > warm0）画素（籠 = 暗い菫 = どちらも外れる。数 = tools/look/beta/board/n2_lantern_read.py）。色 = 暖かい琥珀（青と赤は使わない = チームの色と紛れる）。
        #    点き = MPC NgC.x（C++ が試合の時計の夜の係数から書く = 暗くなり始める頃にじわっと点く）・尺 = NgC.y。珠の中の模様（輝度）を残す
        lum_ = _op(m, unreal.MaterialExpressionDotProduct, c, _k3(m, LUMW, -1900, 900), -1780, 920)
        w1 = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, lum_, _k1(m, float(lamp["lum0"]), -1780, 1000), -1660, 940),
                                                              _k1(m, float(lamp["lum_k"]), -1660, 1020), -1540, 960), -1420, 960)
        dw = _op(m, unreal.MaterialExpressionSubtract, _op(m, unreal.MaterialExpressionSubtract, _mask(m, c, -1900, 1100, rr=True), _mask(m, c, -1900, 1160, bb=True), -1780, 1120),
                 _k1(m, float(lamp["warm0"]), -1780, 1200), -1660, 1140)
        w2 = _un(m, unreal.MaterialExpressionSaturate, _mul(m, dw, _k1(m, float(lamp["warm_k"]), -1660, 1220), -1540, 1160), -1420, 1160)
        mk = _mul(m, w1, w2, -1300, 1060)
        ngc = _mpc_vec(m, mpc, "NgC", -1300, 1260)
        on = _mul(m, _mask(m, ngc, -1180, 1240, rr=True), _mask(m, ngc, -1180, 1300, gg=True), -1060, 1260)
        body = _add(m, _k1(m, 0.45, -1180, 1120), _mul(m, lum_, _k1(m, 2.6, -1300, 1160), -1180, 1180), -1060, 1140)      # 珠の中の濃淡（暗い筋 0.45 〜 明るい面 ≈ 1.1）
        lamp_e = _mul(m, _mul(m, _k3(m, [float(lamp["gain"]) * v for v in lamp["col"]], -1060, 1020), _mul(m, mk, body, -1060, 1080), -940, 1060), on, -820, 1100)
    _out(main, unreal.MaterialProperty.MP_BASE_COLOR)
    _out(tn, unreal.MaterialProperty.MP_NORMAL)
    _out(_mask(m, to, -1800, 200, rr=True), unreal.MaterialProperty.MP_AMBIENT_OCCLUSION)
    _out(_k1(m, LA_METAL_ROUGH if la else float(am.get("rough") if am.get("rough") is not None else 0.6), -400, 0), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, LA_METAL_METALLIC if la else float(am.get("metal") or 0.0), -400, 80), unreal.MaterialProperty.MP_METALLIC)
    _out(_k1(m, KIT_SPECULAR, -400, 160), unreal.MaterialProperty.MP_SPECULAR)
    if la:
        rim = _fresnel(m, -800, 300, expo=4.0)
        col = _k3(m, [LA_RIM_COL[0] * LA_RIM_EK, LA_RIM_COL[1] * LA_RIM_EK, LA_RIM_COL[2] * LA_RIM_EK], -800, 420)
        rim_e = _mul(m, _mul(m, rim, col, -600, 340), _emis_k(m, mpc, -600, 480), -400, 400)
        _out(_add(m, rim_e, lamp_e, -280, 460) if lamp_e is not None else rim_e, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    elif lamp_e is not None:
        _out(lamp_e, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ L-B 段 1 続き: 大気（ビット 4）= 雲の層 v2 / 空の層（ビット 8）
#   🔴 Ric 2026-11-12 19:09（docs/80 §13.11）: 霧が柱の根元に届いていない（霧の面 −14.05m = 橋脚の下端 −14m のすぐ下 → 切り口と基部〔ハローの柱の基部の上端 = −9.7m〕が見える）。
#      → 雲の層を 3 枚に重ね、上面を −9.3 / −8.7 / −8.1m へ上げる（走れる面のいちばん低い所 = 闘技場の床 −5.9m の 2.2m 下で止める）。
#      下の 1 枚 = ほぼ不透明（基部と切り口を隠す）/ 上の 2 枚 = 切れ間のある雲（切れ間から下の層が見える = 平らな 1 枚の線に見えない）。奥行きの溶けは 6m → 2.2 / 1.8 / 1.5m
#      （浅い角度 6° で見て、面の下 0.25m より深い所は隠れる）。高さの霧の帯（C++・第 2 層）が柱を下へ向かって霞ませる。
LB_MIST_LAYERS = [   # z m・不透明度（下限・上限）・切れ間（雑音の閾値・立ち上がり = ≤ 0 で切れ間なし）・奥行きの溶け m・雑音の周期 m × 2・流れの倍率・雑音のずらし m・明るさ
    {"z": -9.3, "op": (1.00, 1.00), "cut": -1.0, "k": 1.0, "fade": 0.9, "per": (60.0, 18.0), "v": 1.0, "off": 0.0, "gain": 0.88},
    {"z": -8.7, "op": (0.60, 0.92), "cut": 0.46, "k": 6.0, "fade": 1.8, "per": (46.0, 14.0), "v": 1.6, "off": 310.0, "gain": 1.00},
    {"z": -8.1, "op": (0.40, 0.75), "cut": 0.54, "k": 6.0, "fade": 1.5, "per": (34.0, 11.0), "v": 2.3, "off": 730.0, "gain": 1.10},
]


def make_mist_lb_mat(name, c, mist, lay):
    """雲の層 v2 の 1 枚（半透明・無灯火・両面）: 流れる雑音 2 層 → 色（暗い側 ↔ 明るい側）・不透明度 = (下限〜上限) × 切れ間 × 円の縁 × 奥行きの溶け"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    r_m = float(mist.get("r", 232.0))
    fade_r = float(mist.get("fade_r", 8.0))
    sp = mist.get("speed") or [0.006, 0.0045]
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -2400, 0)
    t = _ex(m, unreal.MaterialExpressionTime, -2400, 300)

    def noise_layer(period_m, vx, vy, y, off):
        drift = _mul(m, t, _k3(m, (vx * M2CM, vy * M2CM, 0.0), -2200, y + 80), -2000, y)
        pos = _add(m, _add(m, wp, _k3(m, (off * M2CM, 0.37 * off * M2CM, 0.0), -2200, y + 160), -2000, y + 120), drift, -1800, y)
        n_ = _ex(m, unreal.MaterialExpressionNoise, -1600, y, scale=1.0 / (period_m * M2CM), quality=2, levels=3, output_min=0.0, output_max=1.0,
                 noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX, turbulence=False, level_scale=2.2)
        _link(pos, n_, "")
        return n_
    v_ = float(lay["v"])
    n1 = noise_layer(lay["per"][0], sp[0] * v_, sp[1] * v_, 0, lay["off"])
    n2 = noise_layer(lay["per"][1], -sp[1] * v_, sp[0] * v_, 400, 1.7 * lay["off"])
    n_raw = _add(m, _mul(m, n1, _k1(m, 0.65, -1400, 60), -1300, 0), _mul(m, n2, _k1(m, 0.35, -1400, 460), -1300, 400), -1100, 200)
    nn = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, n_raw, _k1(m, 0.30, -1100, 300), -1000, 220),
                                                        _k1(m, 2.5, -1000, 300), -900, 220), -800, 220)
    dark = c.get("emis") or [0.56, 0.51, 0.74]
    light = c.get("base") or [0.92, 0.90, 0.97]
    g_ = float(lay["gain"])
    col = _lerp(m, _k3(m, [g_ * v for v in dark], -1000, -200), _k3(m, [g_ * v for v in light], -1000, -100), nn, -700, -100)
    _out(col, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = _add(m, _k1(m, lay["op"][0], -1000, 500), _mul(m, nn, _k1(m, lay["op"][1] - lay["op"][0], -1000, 580), -900, 540), -800, 520)
    if lay["cut"] > 0.0:
        cover = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, n_raw, _k1(m, lay["cut"], -1100, 660), -1000, 640),
                                                               _k1(m, lay["k"], -1000, 700), -900, 660), -800, 660)
        op = _mul(m, op, cover, -700, 600)
    dist = _op(m, unreal.MaterialExpressionDistance, wp, _k3(m, (0.0, 0.0, float(lay["z"]) * M2CM), -2200, 900), -2000, 800)
    edge = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, _k1(m, r_m * M2CM, -1900, 900), dist, -1800, 860),
                                                          _k1(m, 1.0 / (fade_r * M2CM), -1800, 960), -1700, 900), -1600, 900)
    op2 = _mul(m, op, edge, -500, 600)
    df = _ex(m, unreal.MaterialExpressionDepthFade, -300, 600, fade_distance_default=float(lay["fade"]) * M2CM)
    _link(op2, df, "")
    _out(df, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_cloud_lb_mat(name, c, mist):
    """L-B ビット 4: 外の雲海 = 無灯火・不透明（影を受けない）。雑音と色 = 雲の層 v2 のいちばん下の 1 枚と同じ（世界の座標 = 内と外がつながる）"""
    m, path = _new_mat(name)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    lay = LB_MIST_LAYERS[0]
    sp = mist.get("speed") or [0.006, 0.0045]
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -2400, 0)
    t = _ex(m, unreal.MaterialExpressionTime, -2400, 300)

    def noise_layer(period_m, vx, vy, y, off):
        drift = _mul(m, t, _k3(m, (vx * M2CM, vy * M2CM, 0.0), -2200, y + 80), -2000, y)
        pos = _add(m, _add(m, wp, _k3(m, (off * M2CM, 0.37 * off * M2CM, 0.0), -2200, y + 160), -2000, y + 120), drift, -1800, y)
        n_ = _ex(m, unreal.MaterialExpressionNoise, -1600, y, scale=1.0 / (period_m * M2CM), quality=2, levels=3, output_min=0.0, output_max=1.0,
                 noise_function=unreal.NoiseFunction.NOISEFUNCTION_GRADIENT_TEX, turbulence=False, level_scale=2.2)
        _link(pos, n_, "")
        return n_
    v_ = float(lay["v"])
    n1 = noise_layer(lay["per"][0], sp[0] * v_, sp[1] * v_, 0, lay["off"])
    n2 = noise_layer(lay["per"][1], -sp[1] * v_, sp[0] * v_, 400, 1.7 * lay["off"])
    n_raw = _add(m, _mul(m, n1, _k1(m, 0.65, -1400, 60), -1300, 0), _mul(m, n2, _k1(m, 0.35, -1400, 460), -1300, 400), -1100, 200)
    nn = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, n_raw, _k1(m, 0.30, -1100, 300), -1000, 220),
                                                        _k1(m, 2.5, -1000, 300), -900, 220), -800, 220)
    dark = c.get("emis") or [0.56, 0.51, 0.74]
    light = c.get("base") or [0.92, 0.90, 0.97]
    g_ = float(lay["gain"])
    _out(_lerp(m, _k3(m, [g_ * v for v in dark], -1000, -200), _k3(m, [g_ * v for v in light], -1000, -100), nn, -700, -100), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, (0.0, 0.0, 0.0), -700, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


LB_SKY_HLSL = r"""
struct FSky
{
    float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float vn(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h2(i), h2(i + float2(1, 0)), f.x), lerp(h2(i + float2(0, 1)), h2(i + float2(1, 1)), f.x), f.y);
    }
    float fbm(float2 p)
    {
        float a = 0.5; float s = 0.0;
        for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.03 + 17.3; a *= 0.5; }
        return s / 0.9375;
    }
};
FSky S;
float3 d = normalize(Pw - CamP);
float z = d.z;
float3 sd = normalize(SunD);
float su = saturate(dot(d, sd));
// 🔴 夜（docs/80 §13.21）: NgA = (夜 0〜1・星 0〜1・地平の残照の強さ・天の川の強さ) / NgB = (空の色の尺・青緑の量・高い雲の残り・きらめく星の強さ)。NgA.x = 0 = 前の式と同じ値
float N = saturate(NgA.x);
float NS = saturate(NgA.y);
float3 C = float3(0.0, 0.0, 0.0);
float A = 0.0;
if (N > 0.001 && z > -0.12)
{
    // 夜の空の色 = 地平の帯（夕日の側だけ残照の橙・ほかは菫）→ 青緑（夕日の側）→ 天頂の濃い藍
    float zz = saturate(z);
    float2 dh = d.xy / max(length(d.xy), 1e-4);
    float2 sh = sd.xy / max(length(sd.xy), 1e-4);
    float az = saturate(dot(dh, sh) * 0.5 + 0.5);
    float w3 = az * az * az;
    float3 zen = float3(0.020, 0.024, 0.085);
    float3 midc = lerp(float3(0.040, 0.050, 0.150), float3(0.030, 0.115, 0.215), w3 * saturate(NgB.y));
    float3 hor = lerp(float3(0.075, 0.065, 0.190), float3(1.30, 0.50, 0.22), saturate(w3 * NgA.z));
    float3 G = lerp(lerp(hor, midc, smoothstep(0.0, 0.26, zz)), zen, smoothstep(0.14, 0.66, zz));
    float aG = N * 0.94;
    C = G * NgB.x * aG;
    A = aG;
}
if (z > 0.0)
{
    // 星（夕暮れ = 天頂と東 = 太陽から遠い側だけ / 夜 = 地平の近くまで・数が増える・瞬く）
    float3 q = d * 230.0;
    float3 ci = floor(q);
    float3 cf = frac(q) - 0.5;
    float h = frac(sin(dot(ci, float3(127.1, 311.7, 74.7))) * 43758.5453);
    float hb = frac(h * 917.3);
    float st = step(lerp(0.9962, 0.9870, NS), h) * saturate(1.0 - length(cf) / (0.16 + 0.22 * hb));
    float tw = lerp(1.0, 0.84 + 0.16 * sin(Tm * (1.7 + 2.3 * hb) + h * 911.0), NS);
    float vis = lerp(saturate((z - 0.10) / 0.35) * saturate(1.0 - 1.5 * su), saturate((z - 0.015) / 0.16) * saturate(1.0 - 0.85 * pow(su, 6.0)), NS);
    float a0 = saturate(st * (0.4 + 1.6 * hb) * vis * StarK * tw);
    float3 sc0 = lerp(float3(0.86, 0.88, 1.0), lerp(float3(0.74, 0.84, 1.0), float3(1.0, 0.90, 0.78), step(0.72, frac(h * 311.7))), NS);
    C = C * (1.0 - a0) + sc0 * 3.0 * a0;
    A = A * (1.0 - a0) + a0;
    if (NS > 0.001)
    {
        // 天の川（南北の地平を通り、天頂から東へ 25° 傾いた大円の帯）: 明るい雲 + 芯の暗い筋 + 帯の中は細かい星が増える
        float3 MWN = float3(0.906, 0.0, -0.423);
        float bd = dot(d, MWN);
        float la = atan2(d.y, d.x * 0.423 + d.z * 0.906);
        float band = exp(-(bd * bd) / 0.0320);
        float horz = saturate((z - 0.02) / 0.22);
        float mw = 0.0;
        // 🔴 軽さ（2026-11-26・同じ試合の A-B-A = 夜 − 夕暮れ +0.99 ms）: 天の川の雑音（fbm 3 つ = 12 回の雑音）は帯の中の画素だけで計算する（空の 8 割は帯の外）・色の雑音は 2 回の雑音へ
        if (band * NgA.w > 0.02)
        {
            float n1 = S.fbm(float2(la * 3.1 + 3.1, bd * 7.0 + 1.7));
            float n2 = 0.62 * S.vn(float2(la * 7.3 + 9.2, bd * 15.0 + 4.4)) + 0.38 * S.vn(float2(la * 15.1 + 2.2, bd * 31.0 + 8.4));
            float lane = smoothstep(0.50, 0.78, 0.62 * S.vn(float2(la * 5.2 + 21.3, bd * 22.0 + 2.9)) + 0.38 * S.vn(float2(la * 10.7 + 3.3, bd * 45.0 + 6.1))) * exp(-(bd * bd) / 0.0040);
            mw = band * (0.30 + 0.70 * smoothstep(0.30, 0.72, n1)) * (1.0 - 0.65 * lane);
            float aM = saturate(mw * NgA.w * NS * horz) * 0.55;
            float3 mwc = lerp(float3(0.20, 0.25, 0.58), float3(0.52, 0.28, 0.58), n2);
            C += mwc * aM * 1.25;
            A = A + aM * (1.0 - A);
        }
        // 細かい星（数を増やす層）
        float3 q2 = d * 380.0;
        float3 ci2 = floor(q2);
        float3 cf2 = frac(q2) - 0.5;
        float h2 = frac(sin(dot(ci2, float3(269.5, 183.3, 246.1))) * 43758.5453);
        float hb2 = frac(h2 * 517.3);
        float st2 = step(lerp(0.9905, 0.9620, saturate(mw * NgA.w)), h2) * saturate(1.0 - length(cf2) / (0.15 + 0.17 * hb2));
        float a02 = saturate(st2 * (0.22 + 0.60 * hb2) * horz * NS * StarK);
        C = C * (1.0 - a02) + float3(0.82, 0.88, 1.0) * 2.2 * a02;
        A = A * (1.0 - a02) + a02;
        // きらめく星（まばら・十字の光条 = 空に対して水平と垂直）
        float3 q3 = d * 34.0;
        float3 ci3 = floor(q3);
        float h3 = frac(sin(dot(ci3, float3(41.3, 289.1, 157.7))) * 43758.5453);
        if (h3 > 0.972)
        {
            float3 jit = float3(frac(h3 * 91.7), frac(h3 * 517.9), frac(h3 * 233.3)) * 0.4 - 0.2;
            float3 e = q3 - (ci3 + 0.5 + jit);
            float3 tu = normalize(cross(float3(0.0, 0.0, 1.0), d) + float3(1e-4, 0.0, 0.0));
            float3 tv = cross(d, tu);
            float ex = dot(e, tu);
            float ey = dot(e, tv);
            float rr = length(float2(ex, ey));
            float core = saturate(1.0 - rr / 0.045);
            float arm = max(saturate(1.0 - abs(ex) / 0.30) * saturate(1.0 - abs(ey) / 0.014), saturate(1.0 - abs(ey) / 0.30) * saturate(1.0 - abs(ex) / 0.014));
            float tw3 = 0.80 + 0.20 * sin(Tm * (1.1 + 1.9 * frac(h3 * 77.7)) + h3 * 400.0);
            float a3s = saturate((core * core * 1.2 + arm * arm * 0.55) * horz * NS * NgB.w * tw3);
            C = C * (1.0 - a3s) + float3(0.92, 0.96, 1.0) * 3.4 * a3s;
            A = A * (1.0 - a3s) + a3s;
        }
    }
    // 太陽の暈（夜は消える）
    float a1 = saturate(0.30 * pow(su, 28.0) + 0.10 * pow(su, 5.0)) * (1.0 - N);
    C = C * (1.0 - a1) + float3(1.9, 1.20, 0.86) * a1;
    A = A * (1.0 - a1) + a1;
    // 高い雲（筋 = 1 方向へ伸びた雑音・地平へ向かって詰まる）
    float2 p = d.xy / (z + 0.10);
    float2 pr = float2(p.x * 0.80 + p.y * 0.60, -p.x * 0.60 + p.y * 0.80);
    float f = S.fbm(float2(pr.x * 0.55, pr.y * 0.95) + Tm * float2(0.0020, 0.0006));
    float f2 = S.fbm(float2(pr.x * 1.3, pr.y * 2.1) + 31.7);
    float cov = smoothstep(0.64 - 0.10 * Cir, 0.88 - 0.06 * Cir, f + 0.18 * (f2 - 0.5));
    float a2 = cov * smoothstep(0.06, 0.24, z) * (1.0 - 0.6 * smoothstep(0.70, 0.95, z)) * 0.48 * saturate(Cir) * lerp(1.0, saturate(NgB.z), N);
    float3 cc = lerp(float3(0.50, 0.44, 0.74), float3(1.50, 0.95, 0.82), pow(su, 2.5)) * (0.80 + 0.45 * f2);
    cc += float3(1.5, 1.0, 0.8) * (pow(su, 10.0) * (1.0 - cov));
    // 夜の高い雲 = 暗い菫の影絵・夕日の側の下面だけ残照
    cc = lerp(cc, lerp(float3(0.050, 0.048, 0.120), float3(0.95, 0.40, 0.26) * saturate(NgA.z), pow(su, 3.0)) * (0.80 + 0.45 * f2), N);
    C = C * (1.0 - a2) + cc * a2;
    A = A * (1.0 - a2) + a2;
    // 霞の筋（地平のすぐ上の水平の帯）
    float2 dn = d.xy / max(length(d.xy), 1e-4);
    float hz = lerp(S.fbm(float2(dn.x * 2.2, z * 9.0) + 7.7), S.fbm(float2(dn.y * 2.2 + 13.0, z * 9.0) + 3.1), dn.x * dn.x);
    float a3 = smoothstep(0.45, 0.80, hz) * smoothstep(0.0, 0.03, z) * (1.0 - smoothstep(0.08, 0.22, z)) * 0.26 * saturate(Cir);
    float3 hc = lerp(float3(0.64, 0.55, 0.84), float3(1.55, 1.02, 0.84), pow(su, 2.0));
    hc = lerp(hc, lerp(float3(0.090, 0.080, 0.210), float3(1.20, 0.52, 0.28) * saturate(NgA.z), pow(su, 2.0)), N);
    C = C * (1.0 - a3) + hc * a3;
    A = A * (1.0 - a3) + a3;
}
return float4(C / max(A, 1e-3) * K, A);
"""


LB_FALL_HLSL = r"""
float3 P = Pw * 0.01;
float u = (P.x + P.y) * 0.7;
float c0 = floor(u / 2.2);
float s0 = frac(sin(c0 * 91.7) * 43758.5453);
float fu = frac(u / 2.2);
float edge = smoothstep(0.0, 0.25, fu) * smoothstep(1.0, 0.75, fu);
float nz = 0.5 + 0.5 * sin(P.z * 0.30 + Tm * 1.3 + s0 * 20.0);
float a = (0.22 + 0.30 * s0) * (0.55 + 0.45 * nz) * (0.5 + 0.5 * edge);
return float4(0.80, 0.79, 0.96, a);
"""



# ================================================================ β（Ric 2026-11-22〜23・docs/78 §5o-4〜6・docs/80 13.17）: 雲海・影絵の山・渓谷の水
#   雲海 = 内（足場の霧の 3 枚）と外（雲の面）を同じ式で描く（世界の座標 = 内と外がつながる）: 大きなうねり（周期 260 m × 尺）+ 太陽の側の陰影 + 細かい模様。
#   色 = 暗い側（霧の色に近い菫）↔ 明るい側（夕日の当たる頂 = 淡い桃）。値は MPC（C++ が書く = xgear.LBParam CSea*）= 同じランで動かせる。
#   根元 = 台地・渓谷・山の材が、雲の頂（CSeaRoot.x ± むら）より下を雲の色へ溶かす = 「根元が透けて見える」を雲で隠す（面を足さない = 重さ 0）。
CSEA_A = (1.0, 12.0, 1.6, 1.0)            # 尺（周期の倍率）/ 太陽の側の陰影の強さ / 流れ m/s / 細かい模様
CSEA_LIT = (1.53, 1.32, 1.38, 1.0)       # 明るい側（頂）
CSEA_SHADE = (0.50, 0.46, 0.72, 1.0)      # 暗い側（谷）
CSEA_ROOT = (-46.0, 30.0, 16.0, 1.0)      # 雲の頂 z m / 溶ける高さ m / むら m / 量（0 = 溶かさない = 前の見え）
RIDGE_COL = (0.150, 0.125, 0.250, 1.0)    # 遠景の山の影絵の色（暗い菫）
RIDGE_SIL_GAIN = {"RIDGE1": 1.0, "RIDGE1F": 1.0, "RIDGE2": 1.35, "RIDGE3": 1.75}     # 遠いほど淡く（空気の遠近は霧も足す）
CSEA_HLSL = r"""
struct FCSea
{
    float h2(float2 p) { return frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453); }
    float vn(float2 p)
    {
        float2 i = floor(p); float2 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        return lerp(lerp(h2(i), h2(i + float2(1.0, 0.0)), f.x), lerp(h2(i + float2(0.0, 1.0)), h2(i + float2(1.0, 1.0)), f.x), f.y);
    }
    float lo(float2 p) { return 0.57 * vn(p) + 0.29 * vn(p * 2.13 + 17.3); }
};
FCSea C;
float2 p = Pw.xy * 0.01;
float sc = max(A.x, 0.05);
float2 w = float2(Tm * A.z, Tm * A.z * 0.55);
float2 q = (p + w) / (260.0 * sc);
float bl = C.lo(q);
float b = bl + 0.14 * C.vn(q * 4.37 + 41.9);
float2 sd = normalize(float2(Sun.x, -Sun.y) + 1e-5);
float rel = saturate(0.5 + (bl - C.lo(q + sd * 0.10)) * A.y);      // 陰影は大きなうねりだけで決める（値の雑音 9 回 → 6 回 = w2 の重さ +0.06 ms への手当て）
float d = C.vn((p + w * 1.7) / (34.0 * sc)) - 0.5;
float h = saturate(b + d * 0.16 * A.w);
float t = smoothstep(0.16, 0.94, 0.48 * h + 0.52 * rel);      // 広い立ち上がり = 柔らかい陰影（狭いと氷の板に見えた = b2）
return float4(lerp(Shade.rgb, Lit.rgb, t), h);
"""
CSEA_LITE_HLSL = r"""
float2 q = Pw.xy * 0.01 / (260.0 * max(A.x, 0.05)) + float2(Tm * A.z, Tm * A.z * 0.55) / (260.0 * max(A.x, 0.05));
float2 f = frac(q); f = f * f * (3.0 - 2.0 * f);
float2 i = floor(q);
float a0 = frac(sin(dot(i, float2(127.1, 311.7))) * 43758.5453);
float a1 = frac(sin(dot(i + float2(1.0, 0.0), float2(127.1, 311.7))) * 43758.5453);
float a2 = frac(sin(dot(i + float2(0.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float a3 = frac(sin(dot(i + float2(1.0, 1.0), float2(127.1, 311.7))) * 43758.5453);
float h = lerp(lerp(a0, a1, f.x), lerp(a2, a3, f.x), f.y);
return float4(lerp(Shade.rgb, Lit.rgb, smoothstep(0.16, 0.94, h)), h);
"""
CSEA_ROOT_HLSL = r"""
float z = Pw.z * 0.01;
float zc = Root.x + Root.z * (Sea.a - 0.5) * 2.0;
return saturate(1.0 - (z - zc) / max(Root.y, 0.1)) * Root.w;
"""


def _custom(m, code, out_type, desc, wires, x, y):
    cu = _ex(m, unreal.MaterialExpressionCustom, x, y)
    cu.set_editor_property("code", code)
    cu.set_editor_property("output_type", out_type)
    cu.set_editor_property("description", desc)
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 {desc}: 入力 {nm} がつながらない")
    return cu


def _csea(m, mpc, x, y):
    """雲海の式（戻り = float4: rgb = 色・a = うねりの高さ 0〜1）"""
    return _custom(m, CSEA_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, "CSea",
                   [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, x - 500, y)), ("Tm", _ex(m, unreal.MaterialExpressionTime, x - 500, y + 100)),
                    ("A", _mpc_vec(m, mpc, "CSeaA", x - 500, y + 200)), ("Sun", _mpc_vec(m, mpc, "GemSunDir", x - 500, y + 300)),
                    ("Lit", _mpc_vec(m, mpc, "CSeaLit", x - 500, y + 400)), ("Shade", _mpc_vec(m, mpc, "CSeaShade", x - 500, y + 500))], x, y)


def _csea_lite(m, mpc, x, y):
    """雲海の式の軽い版（値の雑音 1 回・大きなうねりだけ）= 根元を溶かす遠い岩の材が読む。戻り = float4（rgb = 色・a = うねりの高さ）"""
    return _custom(m, CSEA_LITE_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, "CSeaLite",
                   [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, x - 500, y)), ("Tm", _ex(m, unreal.MaterialExpressionTime, x - 500, y + 100)),
                    ("A", _mpc_vec(m, mpc, "CSeaA", x - 500, y + 200)),
                    ("Lit", _mpc_vec(m, mpc, "CSeaLit", x - 500, y + 400)), ("Shade", _mpc_vec(m, mpc, "CSeaShade", x - 500, y + 500))], x, y)


def _csea_root(m, mpc, sea, x, y):
    """根元を雲へ溶かす量（0〜1）= 雲の頂（MPC CSeaRoot）より下で 1"""
    return _custom(m, CSEA_ROOT_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT1, "CSeaRoot",
                   [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, x - 300, y)), ("Sea", sea), ("Root", _mpc_vec(m, mpc, "CSeaRoot", x - 300, y + 200))], x, y)


def make_cloud_sea_mat(name, mpc):
    """外の雲海（無灯火・不透明）= 雲海の式"""
    m, path = _new_mat(name)
    try_props(m, [("used_with_nanite", True)], name)      # 雲の面は Nanite = 使い道の旗を建てる時に立てる（実行時の作り直しを待たない）
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    sea = _csea(m, mpc, -700, 0)
    _out(_mask(m, sea, -400, 0, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, (0.0, 0.0, 0.0), -400, -200), unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_mist_sea_mat(name, mpc, mist, lay):
    """足場の雲の層（3 枚）を雲海の式で（半透明・無灯火・両面）: 色 = 外と同じ式 / 不透明度 = (下限〜上限) × 切れ間（うねりの高さ）× 円の縁 × 奥行きの溶け"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    r_m = float(mist.get("r", 232.0))
    fade_r = float(mist.get("fade_r", 8.0))
    sea = _csea(m, mpc, -1200, 0)
    hh = _mask(m, sea, -900, 120, aa=True)
    _out(_mul(m, _mask(m, sea, -900, 0, rr=True, gg=True, bb=True), _k1(m, float(lay["gain"]), -900, -80), -700, -40), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    op = _add(m, _k1(m, lay["op"][0], -900, 300), _mul(m, hh, _k1(m, lay["op"][1] - lay["op"][0], -900, 380), -800, 340), -700, 320)
    if lay["cut"] > 0.0:
        cover = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, hh, _k1(m, lay["cut"], -900, 460), -800, 440),
                                                               _k1(m, lay["k"], -800, 500), -700, 460), -600, 460)
        op = _mul(m, op, cover, -500, 400)
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 700)
    dist = _op(m, unreal.MaterialExpressionDistance, wp, _k3(m, (0.0, 0.0, float(lay["z"]) * M2CM), -1400, 800), -1200, 740)
    edge = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, _k1(m, r_m * M2CM, -1200, 840), dist, -1100, 800),
                                                          _k1(m, 1.0 / (fade_r * M2CM), -1100, 900), -1000, 840), -900, 840)
    df = _ex(m, unreal.MaterialExpressionDepthFade, -200, 500, fade_distance_default=float(lay["fade"]) * M2CM)
    _link(_mul(m, op, edge, -400, 500), df, "")
    _out(df, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_ridge_sil_mat(name, mpc, gain):
    """遠景の山の影絵（無灯火・不透明）: 暗い 1 色（MPC RidgeCol × 遠さの倍率）= 面の境目が出ない。根元は雲の色へ溶ける"""
    m, path = _new_mat(name)
    try_props(m, [("used_with_nanite", True)], name)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    # 🔴 w2（重さ）: 雲海の式を読むと山の材が前より重くなった（+0.05 ms）→ 雑音なし = 高さだけで雲の色（暗い側と明るい側の間）へ溶かす = 前の灯火の材より軽い
    sea = _custom(m, "return float4(lerp(Shade.rgb, Lit.rgb, 0.4), 0.5);", unreal.CustomMaterialOutputType.CMOT_FLOAT4, "CSeaFlat",
                  [("Lit", _mpc_vec(m, mpc, "CSeaLit", -1400, 100)), ("Shade", _mpc_vec(m, mpc, "CSeaShade", -1400, 200))], -900, 0)
    k = _csea_root(m, mpc, sea, -500, 300)
    # p248: 倍率 = 材の表（MPC RidgeGain）の、この類の成分（焼いた定数ではない = 実行時に動かせる）
    gsel = {"r": dict(rr=True), "g": dict(gg=True), "b": dict(bb=True)}[gain]
    col = _mul(m, _mask(m, _mpc_vec(m, mpc, "RidgeCol", -700, -200), -560, -200, rr=True, gg=True, bb=True), _mask(m, _mpc_vec(m, mpc, "RidgeGain", -700, -120), -560, -120, **gsel), -420, -180)
    _out(_lerp(m, col, _mask(m, sea, -560, 0, rr=True, gg=True, bb=True), k, -260, -60), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, (0.0, 0.0, 0.0), -260, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_ridge_silt_mat(name, mpc, gain):
    """p248b: 遠くへ下げた山の影絵（半透明・無灯火・霧を掛けない）= 距離で淡くならない。色 = MPC RidgeCol × RidgeGain の類の成分 / 不透明度 = RidgeGain.a × (1 − 根元の溶け)"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    try_props(m, [("use_translucency_vertex_fog", False), ("apply_cloud_fogging", False)], name)
    sea = _custom(m, "return float4(lerp(Shade.rgb, Lit.rgb, 0.4), 0.5);", unreal.CustomMaterialOutputType.CMOT_FLOAT4, "CSeaFlat",
                  [("Lit", _mpc_vec(m, mpc, "CSeaLit", -1400, 100)), ("Shade", _mpc_vec(m, mpc, "CSeaShade", -1400, 200))], -900, 0)
    k = _csea_root(m, mpc, sea, -500, 300)
    gsel = {"r": dict(rr=True), "g": dict(gg=True), "b": dict(bb=True)}[gain]
    rg = _mpc_vec(m, mpc, "RidgeGain", -700, -120)
    col = _mul(m, _mask(m, _mpc_vec(m, mpc, "RidgeCol", -700, -200), -560, -200, rr=True, gg=True, bb=True), _mask(m, rg, -560, -120, **gsel), -420, -180)
    _out(col, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    one_minus = _un(m, unreal.MaterialExpressionOneMinus, k, -360, 300)
    # p248c: 雲の頂（CSeaRoot.x m）から上へ RidgeCol.a m かけて 0 → 1（なめらか）= 根元が硬い線で切れない
    fade = _custom(m, "float f = saturate((Pw.z * 0.01 - Root.x) / max(1.0, Col.a)); return f * f * (3.0 - 2.0 * f);", unreal.CustomMaterialOutputType.CMOT_FLOAT1, "RidgeFade",
                   [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -900, 500)), ("Root", _mpc_vec(m, mpc, "CSeaRoot", -900, 600)), ("Col", _mpc_vec(m, mpc, "RidgeCol", -900, 700))], -560, 560)
    _out(_mul(m, _mul(m, _mask(m, rg, -560, 60, aa=True), one_minus, -220, 200), fade, -80, 300), unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# PV・予告編用だけ（試合では読み込まない = 盤面のアクタから参照しない・C++ が xgear.CCPv 1 のときだけ名前で読む）: 谷の底を流れる水
PV_WATER_HLSL = r"""
float2 p = Pw.xy * 0.01;
float2 fd = normalize(Flow.xy + 1e-5);
float u = dot(p, fd);
float v = dot(p, float2(-fd.y, fd.x));
float s1 = sin(v * 0.55 + sin(u * 0.045 + 1.3) * 2.2) * 0.5 + 0.5;
float s2 = sin((u - Tm * Flow.z) * 0.21 + v * 0.9 + sin(v * 0.33) * 3.0) * 0.5 + 0.5;
float s3 = sin((u - Tm * Flow.z * 1.7) * 0.63 + v * 2.3) * 0.5 + 0.5;
float foam = smoothstep(0.80, 0.98, 0.5 * s2 + 0.3 * s3 + 0.2 * s1);
float3 deep = float3(0.10, 0.20, 0.42);
float3 lite = float3(0.42, 0.62, 0.88);
float3 col = lerp(deep, lite, 0.35 * s1 + 0.25 * s2) + float3(1.05, 0.95, 1.0) * foam * 0.9;
return float4(col * Flow.w, 0.90);
"""


def make_pv_water_mat(name):
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    fl = _ex(m, unreal.MaterialExpressionVectorParameter, -1400, 200, parameter_name="Flow", default_value=unreal.LinearColor(1.0, 0.0, 9.0, 1.0))      # 流れの向き x, y（UE）・速さ m/s
    fg = _ex(m, unreal.MaterialExpressionScalarParameter, -1400, 320, parameter_name="FlowGain", default_value=1.0)
    fl4 = _app(m, fl, fg, -1100, 240)
    cu = _custom(m, PV_WATER_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT4, "PvWater",
                 [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1400, 100)), ("Flow", fl4)], -900, 0)
    _out(_mask(m, cu, -500, -40, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    df = _ex(m, unreal.MaterialExpressionDepthFade, -300, 120, fade_distance_default=6.0 * M2CM)
    _link(_mask(m, cu, -500, 80, aa=True), df, "")
    _out(df, unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ tune6 段 2（Ric 2026-12-11・docs/78 §5z-31）: コアを囲む電光の輪（ネオン管）
#   形 = 輪の軸のまわりの太い管（殻・設計の類 NEON_A / NEON_B）。材 = 加算の半透明・無灯火。
#   光り方 = 視線と輪の軸（その画素にいちばん近い所の接線）の最短の距離 d で決める = 管の面の向きや角の数に依らない:
#     白く飛んだ細い芯 = exp(−(d ÷ 芯の半径)²) / 色のにじみ = exp(−(d ÷ 殻の半径 ÷ 幅)²) + 遠くまで残る裾 (1 − d ÷ 殻の半径)^p / 殻の縁で 0 へ（硬い縁を出さない）。
#     管に沿って見るほど厚い（1 ÷ |視線 × 接線|・上限 2.2）。遠くでは芯を 1 画素より細くしない（点に割れない）。
#   色 = 3 点（NeonA → NeonMid → NeonB）を、結晶の内側の光と同じ混ぜ具合（MPC GlowMix の場所の成分・NeonHold ≥ 0 = その値で止める）で混ぜる。rgb は強さを含む（中立 = 白い弱い光）。
#   C++ が配る欄: NeonA / NeonMid / NeonB / NeonSite / NeonHold / NeonGain / NeonShape = (芯の強さ, にじみの強さ, 裾の強さ)・NeonHaloW = にじみの幅 / NeonDim = (殻 m, 芯 m, 裾の指数)・NeonPixK = 芯の画素の下限
NEON_HLSL = r"""
float3 V = normalize(Pw - Cam);
float2 dxy = Pw.xy - RC.xy;
float2 rad = dxy / max(length(dxy), 1.0);
float3 Ax = float3(RC.xy + rad * RC.w, RC.z);
float3 T = float3(-rad.y, rad.x, 0.0);
float3 Cx = cross(V, T);
float cl = max(length(Cx), 0.05);
float d = abs(dot(Pw - Ax, Cx)) / cl;
float shell = max(Dim.x, 0.05) * 100.0;
float core = max(Dim.y, 0.01) * 100.0;
float s = saturate(d / shell);
float win = saturate((0.94 - s) / 0.94);
win = win * win * (3.0 - 2.0 * win);
float dist = length(Pw - Cam);
float sc = max(core, dist * PixK);
float ct = exp(-(d * d) / (sc * sc)) * sqrt(core / sc);
float hw = max(HaloW, 0.02);
float hl = exp(-(s * s) / (hw * hw));
float tl = pow(1.0 - s, max(Dim.z, 0.5));
float thick = min(1.0 / cl, 2.2);
float mm = 0.0;
if (Hold >= 0.0) { mm = saturate(Hold); }
else if (Site > -0.5) { mm = saturate((Site < 0.5) ? Mix.x : ((Site < 1.5) ? Mix.y : Mix.z)); }
else if (WobF > 0.0) { mm = 0.5 - 0.5 * cos(6.2831853 * Tm * WobF); }
float3 col = (mm < 0.5) ? lerp(A.rgb, Mid.rgb, mm * 2.0) : lerp(Mid.rgb, B.rgb, mm * 2.0 - 1.0);
float I = max(max(col.r, col.g), max(col.b, 1e-4));
float3 hue = col / I;
float3 hot = saturate(hue * 0.30 + 0.74) * I;
return (hot * (Shape.x * ct) + col * (Shape.y * hl + Shape.z * tl)) * (win * thick);
"""


def make_neon_ring_mat(name, c, mpc):
    nr = c["neon_ring"]
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", False)
    V = unreal.MaterialExpressionVectorParameter
    S = unreal.MaterialExpressionScalarParameter
    e0 = c.get("emis") or [0.28, 0.63, 0.99]
    a_ = _ex(m, V, -1500, -400, parameter_name="NeonA", default_value=unreal.LinearColor(e0[0], e0[1], e0[2], 1.0))
    md = _ex(m, V, -1500, -200, parameter_name="NeonMid", default_value=unreal.LinearColor(e0[0], e0[1], e0[2], 1.0))
    b_ = _ex(m, V, -1500, 0, parameter_name="NeonB", default_value=unreal.LinearColor(e0[0], e0[1], e0[2], 1.0))
    site = _ex(m, S, -1500, 200, parameter_name="NeonSite", default_value=-1.0)
    hold = _ex(m, S, -1500, 280, parameter_name="NeonHold", default_value=-1.0)
    shp = _ex(m, V, -1500, 360, parameter_name="NeonShape", default_value=unreal.LinearColor(14.0, 2.6, 0.55, 1.0))
    hw_ = _ex(m, S, -1500, 460, parameter_name="NeonHaloW", default_value=0.22)
    pk_ = _ex(m, S, -1500, 680, parameter_name="NeonPixK", default_value=0.0009)
    wf_ = _ex(m, S, -1500, 1000, parameter_name="NeonWobF", default_value=0.0)      # 確認部屋の見本（場所の値が無い時）= 時間の正弦の 1 秒あたりの往復
    dim = _ex(m, V, -1500, 560, parameter_name="NeonDim", default_value=unreal.LinearColor(float(nr["shell"]), float(nr["core"]), 2.2, 1.0))
    rc = _ex(m, unreal.MaterialExpressionConstant4Vector, -1500, 760, constant=unreal.LinearColor(0.0, 0.0, float(nr["z"]) * M2CM, float(nr["R"]) * M2CM))
    cu = _custom(m, NEON_HLSL, unreal.CustomMaterialOutputType.CMOT_FLOAT3, "NeonRing",
                 [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1500, -700)), ("Cam", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, -600)),
                  ("RC", rc), ("Dim", dim), ("PixK", pk_),
                  ("Shape", shp), ("HaloW", hw_),
                  ("A", a_), ("Mid", md), ("B", b_), ("Site", site), ("Hold", hold), ("Mix", _mpc_vec(m, mpc, "GlowMix", -1500, 900)), ("WobF", wf_), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1500, 1080))], -800, 0)
    gain = _ex(m, S, -800, 300, parameter_name="NeonGain", default_value=1.0)
    out = _mul(m, _mul(m, cu, _mpc_vec(m, mpc, "EmisK", -800, 400), -500, 100), gain, -300, 100)
    _out(out, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k1(m, 1.0, -300, 300), unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    unreal.log_warning(f"[CC-KIT] 電光の輪の材 {name}: 輪 {nr['ring']}（半径 {nr['R']} m・高さ {nr['z']} m）・殻 {nr['shell']} m・芯 {nr['core']} m・加算の半透明（tune6 段 2）")
    return m


def make_fall_mat(name):
    """滝（台地の側面の板）= 半透明・無灯火の霞の筋（縦に流れる）"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    cu = _ex(m, unreal.MaterialExpressionCustom, -900, 0)
    cu.set_editor_property("code", LB_FALL_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "LBFall")
    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)), ("Tm", _ex(m, unreal.MaterialExpressionTime, -1400, 100))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 滝の材 {name}: 入力 {nm} がつながらない")
    _out(_mask(m, cu, -500, -40, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_mask(m, cu, -500, 80, aa=True), unreal.MaterialProperty.MP_OPACITY)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def make_lb_sky_mat(name, mpc):
    """L-B ビット 8（空の層）: 半透明・無灯火・両面の球の内側に、星・太陽の暈・高い雲の筋・霞の筋を描く（空そのもの = SkyAtmosphere は変えない）"""
    m, path = _new_mat(name)
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property("two_sided", True)
    try_props(m, [("use_translucency_vertex_fog", False), ("apply_cloud_fogging", False)], name)
    cu = _ex(m, unreal.MaterialExpressionCustom, -900, 0)
    cu.set_editor_property("code", LB_SKY_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "LBSky")
    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1500, 0)), ("CamP", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1500, 80)),
             ("SunD", _ex(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -1500, 160, light_index=0)),
             ("Tm", _ex(m, unreal.MaterialExpressionTime, -1500, 240)),
             ("K", _mpc_s(m, mpc, "LBSkyK", -1500, 320)), ("Cir", _mpc_s(m, mpc, "LBCirrus", -1500, 400)), ("StarK", _mpc_s(m, mpc, "LBStarK", -1500, 480)),
             ("NgA", _mpc_vec(m, mpc, "NgA", -1500, 560)), ("NgB", _mpc_vec(m, mpc, "NgB", -1500, 640))]      # 🔴 夜（docs/80 §13.21）= C++ が試合の時計から書く（既定 0 = 夕暮れ）
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 空の層の材 {name}: 入力 {nm} がつながらない")
    _out(_mask(m, cu, -500, -40, rr=True, gg=True, bb=True), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_mask(m, cu, -500, 80, aa=True), unreal.MaterialProperty.MP_OPACITY)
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
    if cls in ((js.get("lb2") or {}).get("x_classes") or {}):
        extra = list(extra) + ["CCK_LB2X_%d" % int(js["lb2"]["x_classes"][cls])]      # 🔴 L-B 段 2 が置き換える見え（腰壁・遮蔽の手続きの形）
    # 🔴 C-4H 段 6: 葉と動く残りの写し = CCK_MOVE_<名>_LEAF + CCK_PXOF_<元の類>（C++ が _LOC・_FLR の材をこの名で探す）・動かせる /
    #    CCK_PXOFF_<ビット> = そのビットが入なら隠す（C++ の ShowKitActor = assets_report6.md §C++。読まない C++ = 前と同じ）
    off_ = [int(js["slot_kinds"][k_]["bit"]) for k_ in (c.get("pxoff") or [])]
    if c.get("move"):
        extra = list(extra) + ["CCK_MOVE_" + c["move"], "CCK_PXOF_" + str(c.get("pxof") or src)]
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
    if off_:
        extra = list(extra) + ["CCK_PXOFF_%d" % b_ for b_ in off_]
    a.set_editor_property("tags", _slot_tags(js, c["slot_kind"], src, extra))
    on = (int(js.get("default_mask", 0)) & int(js["slot_kinds"][c["slot_kind"]]["bit"])) != 0      # 既定でこの種類は資産 / 手続きの足し物を見せるか（🔴 真実源 = cc_slots.KINDS）
    # 🔴 C-2N-G: PXD = 資産にすでにある意匠と重なる手続きの飾り = 既定で出さない（C++ の xgear.CCCrystalDup 1 で前後を比べる）
    hid_ = True if c["px"] == "PXD" else (on if c["px"] == "PX" else (not on))
    if any((int(js.get("default_mask", 0)) & b_) != 0 for b_ in off_):
        hid_ = True
    a.set_actor_hidden_in_game(hid_)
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
        # 🔴 C-4H 段 4: 傾けて置く資産（可動橋の腕 = 倒れた姿の向き）は pitch・roll を持つ（UE の度・tools/c2n/kit/cc_stage5.inst_axes）。持たない物は前と同じ 0
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(i["x"], i["y"], i["z"]),
                                       unreal.Rotator(roll=float(i.get("roll", 0.0)), pitch=float(i.get("pitch", 0.0)), yaw=-float(i["yaw"])))
        a.set_actor_label(f"{PFX}A_{kind.upper()}_{k_i:03d}")
        smc = a.static_mesh_component
        smc.set_static_mesh(meshes[key])
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        for s_ in range(max(1, meshes[key].get_num_sections(0))):
            smc.set_material(s_, mats[key])
        a.set_actor_scale3d(unreal.Vector(float(i["sx"]), float(i["sy"]), float(i["sz"])))
        a.set_actor_enable_collision(False)
        try_props(smc, [("cast_shadow", True), ("affect_distance_field_lighting", False)], f"A_{kind}")
        lb2 = js.get("lb2") or {}
        ex_ = ["CCK_ASSET", "CCK_AKEY_" + key]
        if i.get("move"):
            # 🔴 C-4H 段 6: 葉（<名>_LEAF）・腕（<名>_ARM）と一緒に動く資産 = 倒れた姿の世界の座標に置いた（C++ が集めて動かす = assets_report6.md §C++）
            ex_.append("CCK_MOVE_" + i["move"])
            smc.set_mobility(unreal.ComponentMobility.MOVABLE)
        if kind in (lb2.get("kinds") or {}):
            ex_.append("CCK_LB2_%d" % int(lb2["kinds"][kind]))        # 🔴 L-B 段 2 の物 = xgear.LB のそのビットが入のときだけ出す
            if kind in ("s2_rock", "s3_mesa", "s4_mesa", "s8_reef"):      # 🔴 C-4H: 新しい割り当て（s4_mesa）も同じ / 🔴 β: 雲の中の群れの根元の岩（s8_reef）= 母岩と同じ影なし
                try_props(smc, [("cast_shadow", False)], kind)      # 🔴 L-C 段 C: 近い台地の資産は影を落とさない（前の手続きの台地 = 類 RIDGE1 も影なし）
        if kind == "s7_canyon":
            ex_.append("CCK_CANYON")      # 🔴 β: 渓谷 = C++ の xgear.CCCanyon（1 = 出す = 既定）で単独に切れる（ビットは s4_mesa と同じ）
            try_props(smc, [("cast_shadow", False)], kind)      # 近い台地と同じ = 影を落とさない（光の公平 [CC-SHADE] を変えない）
        if kind in (lb2.get("x_kinds") or {}):
            ex_.append("CCK_LB2X_%d" % int(lb2["x_kinds"][kind]))     # 段 2 が置き換える段 1 の見え = そのビットが入のとき隠す
        pxo = [int(b_) for b_ in (i.get("pxoff") or [])]
        ex_ += ["CCK_PXOFF_%d" % b_ for b_ in pxo]                    # 🔴 β F3: 新しい種類のビットが入なら隠す（前の柱 = s9_halo が入なら隠す・C++ ShowKitActor の CCK_PXOFF）
        a.set_editor_property("tags", _slot_tags(js, kind, src, ex_))
        dm_ = int(js.get("default_mask", 0))
        a.set_actor_hidden_in_game(not ((dm_ & int(js["slot_kinds"][kind]["bit"])) != 0) or any((dm_ & b_) != 0 for b_ in pxo))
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


# ================================================================ L-B 段 1 ビット 16: 床 v2 = 磨いた石畳 + 水たまり（docs/82 §4.3・Ric 2026-11-12 = 推奨どおり）
#   当たりの面は変えない（材だけ）。目地は盤面の原点のまわりの環と放射に沿う（幅 2m の環の帯・帯の中は約 3m の敷石・帯ごとに半分ずらす）= 4m の方眼をやめる。
#   敷石ごとの明暗 ±6%。水たまり = 面積の 3 割だけ鋭く映る（粗さ 0.10〜0.20）/ ほかは 0.35〜0.50（乾いた磨き石）。目地は細い暗い溝（水たまりの中では水に沈む）。
#   色（輝度）= L-A の床と同じ決め方（紺〜藍・輝度は元の材）= 暗い側の下限を材で動かさない。太陽の鏡の向きの円錐で specular を下げる（C-168）は L-A のまま。
LB_FLOOR_BAND_M = 2.0
LB_FLOOR_SLAB_M = 3.0
LB_FLOOR_JOINT_M = 0.018
LB_FLOOR_VAL = 0.06                    # 敷石ごとの明暗 ±
LB_FLOOR_ROUGH_DRY = (0.35, 0.50)
LB_FLOOR_ROUGH_WET = (0.10, 0.20)
LB_FLOOR_WET_DARK = 0.86               # 濡れた石は暗い（🔴 段 1 続き: 0.80 → 0.86 + 全体 × LB_FLOOR_GAIN = 暗い東の下限への床の寄与 −1.0 を 0 以上へ・値は MPC = xgear.LBParam WetDark / FloorGain）
LB_FLOOR_GAIN = 1.20                  # 🔴 h2・h3: 床の寄与（光と影の組 → + 床 v2）= 1.05 −0.8 / 1.10 −0.4 / 1.15 −0.1 / 1.20 +0.3・0.0 = 0 以上になる最小
LB_FLOOR_JOINT_DARK = 0.55
LB_PUDDLE_THR = 0.5884                 # 雑音の 70 百分位 = 面積の 30%（盤面 ±230m の 40 万点で数えた・幅 ±0.04 の滑らかな縁）
LB_FLOOR_HLSL = r"""
float2 p = float2(Pw.x, -Pw.y) * 0.01;
float pw = length(fwidth(p));
float r = length(p);
float band = floor(r / BandM);
float rm = (band + 0.5) * BandM;
float n = max(6.0, floor(6.28318 * rm / SlabM + 0.5));
float u = (atan2(p.y, p.x) / 6.28318 + 0.5) * n + 0.5 * fmod(band, 2.0);
float k = fmod(floor(u), n);
float fu = frac(u);
float dt = min(fu, 1.0 - fu) * (6.28318 * max(r, 0.5) / n);
float fr_ = frac(r / BandM);
float dr = min(fr_, 1.0 - fr_) * BandM;
float w = max(JointM, 0.75 * pw);
float joint = saturate(1.0 - min(dt, dr) / w) * saturate(JointM / w);
float h = frac(sin(band * 127.1 + k * 311.7) * 43758.5453);
float2 q1 = p / 7.0;
float2 q2 = p / 2.7 + 13.1;
float2 i1 = floor(q1); float2 f1 = frac(q1); f1 = f1 * f1 * (3.0 - 2.0 * f1);
float2 i2 = floor(q2); float2 f2 = frac(q2); f2 = f2 * f2 * (3.0 - 2.0 * f2);
#define H2(v) frac(sin((v).x * 127.1 + (v).y * 311.7) * 43758.5453)
float n1 = lerp(lerp(H2(i1), H2(i1 + float2(1, 0)), f1.x), lerp(H2(i1 + float2(0, 1)), H2(i1 + float2(1, 1)), f1.x), f1.y);
float n2 = lerp(lerp(H2(i2), H2(i2 + float2(1, 0)), f2.x), lerp(H2(i2 + float2(0, 1)), H2(i2 + float2(1, 1)), f2.x), f2.y);
float2 q3 = p / 0.45 + 31.7;
float2 q4 = p / 0.11 + 7.3;
float2 i3 = floor(q3); float2 f3 = frac(q3); f3 = f3 * f3 * (3.0 - 2.0 * f3);
float2 i4 = floor(q4); float2 f4 = frac(q4); f4 = f4 * f4 * (3.0 - 2.0 * f4);
float g1 = lerp(lerp(H2(i3), H2(i3 + float2(1, 0)), f3.x), lerp(H2(i3 + float2(0, 1)), H2(i3 + float2(1, 1)), f3.x), f3.y);
float g2 = lerp(lerp(H2(i4), H2(i4 + float2(1, 0)), f4.x), lerp(H2(i4 + float2(0, 1)), H2(i4 + float2(1, 1)), f4.x), f4.y);
#undef H2
float pn = 0.65 * n1 + 0.35 * n2;
// 石の肌理: 大きな斑（7m・2.7m）・中の斑（0.45m）・細かな粒（0.11m・遠くでは消す）・目地の際の汚れ（22cm の帯）・板の中央の摩耗（明るい）
float band2 = floor(r / (0.5 * BandM));
float rm2 = (band2 + 0.5) * 0.5 * BandM;
float n2s = max(12.0, 2.0 * n);
float u2 = (atan2(p.y, p.x) / 6.28318 + 0.5) * n2s + 0.5 * fmod(band2, 2.0) + 0.25 * fmod(band, 2.0);
float fu2 = frac(u2);
float dt2 = min(fu2, 1.0 - fu2) * (6.28318 * max(r, 0.5) / n2s);
float fr2 = frac(r / (0.5 * BandM));
float dr2 = min(fr2, 1.0 - fr2) * 0.5 * BandM;
float w2 = max(0.6 * JointM, 0.75 * pw);
float joint2 = saturate(1.0 - min(dt2, dr2) / w2) * saturate(0.6 * JointM / w2);
joint = max(joint, 0.45 * joint2 * saturate(Grain));
h = h + 0.35 * saturate(Grain) * (frac(sin(band2 * 57.3 + floor(u2) * 131.9) * 43758.5453) - 0.5);
float dj_ = min(dt, dr);
float dirt = saturate(1.0 - dj_ / 0.22);
float wear = saturate(dj_ / 0.9);
float det = 1.1 * (pn - 0.5) + 0.8 * (g1 - 0.5) + 0.6 * (g2 - 0.5) * saturate(0.11 / max(2.0 * pw, 1e-4)) - 0.9 * dirt * dirt + 0.25 * wear;
h = h + Grain * det;
float pud = smoothstep(Thr - 0.04, Thr + 0.04, pn);
float side = step(abs(Nw.z), 0.5) * step(0.5, Stone);

float3 Pm = Pw * 0.01;
float pwm = length(fwidth(Pm));
float2 rd_ = normalize(Pm.xy + 1e-4);
float rr_ = length(Pm.xy);
float radial_ = abs(dot(normalize(Nw.xy + 1e-5), rd_));
float um = (radial_ > 0.7) ? atan2(Pm.y, Pm.x) * rr_ : ((abs(Nw.x) > abs(Nw.y)) ? Pm.y : Pm.x);
float rowm = floor(Pm.z / 0.55);
float uu = um / 1.25 + 0.5 * fmod(abs(rowm), 2.0) + 0.37 * frac(sin(rowm * 91.7) * 43758.5453);
float blk = floor(uu);
float fzm = frac(Pm.z / 0.55);
float fum = frac(uu);
float djm = min(min(fzm, 1.0 - fzm) * 0.55, min(fum, 1.0 - fum) * 1.25);
float wjm = max(0.016, 0.75 * pwm);
float jm = saturate(1.0 - djm / wjm) * saturate(0.016 / wjm);
float hm = frac(sin(blk * 127.1 + rowm * 311.7) * 43758.5453);
if (side > 0.5) { h = hm; joint = jm; pud = 0.0; }
return float4(h, joint, pud, side);
"""


def _mpc_s(m, mpc, pname, x, y):
    cp = _ex(m, unreal.MaterialExpressionCollectionParameter, x, y)
    cp.set_editor_property("collection", mpc)
    cp.set_editor_property("parameter_name", pname)
    return cp


def make_lb_floor_mat(name, c, mpc, keep_hue=False):
    """L-B 床 v2（ビット 16）: 極座標の敷石・敷石ごとの明暗・水たまり 3 割・目地の溝。keep_hue = 類の色のまま（拠点の床 = チームの色）"""
    m, path = _new_mat(name)
    base = list(c.get("base") or [0.2, 0.2, 0.24]) if keep_hue else _hue_at_lum(LA_FLOOR_HUE, _lum(c.get("base") or [0.2, 0.2, 0.24]))
    cu = _ex(m, unreal.MaterialExpressionCustom, -1500, 0)
    cu.set_editor_property("code", LB_FLOOR_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "LBFloor")
    thr = _ex(m, unreal.MaterialExpressionCollectionParameter, -1900, 300)
    thr.set_editor_property("collection", mpc)
    thr.set_editor_property("parameter_name", "LBPuddleThr")
    wires = [("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1900, 0)), ("BandM", _k1(m, LB_FLOOR_BAND_M, -1900, 80)), ("SlabM", _k1(m, LB_FLOOR_SLAB_M, -1900, 150)),
             ("JointM", _k1(m, LB_FLOOR_JOINT_M, -1900, 220)), ("Thr", thr),
             ("Nw", _ex(m, unreal.MaterialExpressionVertexNormalWS, -1900, 380)), ("Stone", _mpc_s(m, mpc, "LBStone", -1900, 460)),
             ("Grain", _mpc_s(m, mpc, "LBFloorGrain", -1900, 540))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 床 v2 の材 {name}: 入力 {nm} がつながらない")
    h = _mask(m, cu, -1200, -80, rr=True)
    joint = _mask(m, cu, -1200, 0, gg=True)
    pud = _mask(m, cu, -1200, 80, bb=True)
    dry_j = _mul(m, joint, _un(m, unreal.MaterialExpressionOneMinus, pud, -1060, 60), -940, 20)        # 目地（水たまりの外だけ）
    val = _add(m, _k1(m, 1.0 - LB_FLOOR_VAL, -1060, -200), _mul(m, h, _k1(m, 2.0 * LB_FLOOR_VAL, -1060, -140), -940, -160), -820, -180)
    val = _mul(m, val, _lerp(m, _k1(m, 1.0, -940, -80), _mpc_s(m, mpc, "LBWetDark", -940, -40), pud, -820, -60), -700, -140)
    val = _mul(m, val, _lerp(m, _k1(m, 1.0, -820, 20), _k1(m, LB_FLOOR_JOINT_DARK, -820, 60), dry_j, -700, 20), -580, -80)
    _out(_mul(m, _mul(m, _k3(m, base, -700, -300), val, -440, -220), _mpc_s(m, mpc, "LBFloorGain", -440, -320), -300, -260), unreal.MaterialProperty.MP_BASE_COLOR)
    rd = _lerp(m, _k1(m, LB_FLOOR_ROUGH_DRY[0], -1060, 200), _k1(m, LB_FLOOR_ROUGH_DRY[1], -1060, 240), h, -940, 200)
    rw = _lerp(m, _k1(m, LB_FLOOR_ROUGH_WET[0], -1060, 300), _k1(m, LB_FLOOR_ROUGH_WET[1], -1060, 340), h, -940, 300)
    rr = _lerp(m, _lerp(m, rd, rw, pud, -820, 240), _k1(m, 0.70, -820, 320), dry_j, -700, 260)
    _out(rr, unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, 0.0, -440, 160), unreal.MaterialProperty.MP_METALLIC)
    rv = _ex(m, unreal.MaterialExpressionReflectionVectorWS, -1100, 700)
    sd = _ex(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -1100, 780, light_index=0)
    dd = _op(m, unreal.MaterialExpressionDotProduct, rv, sd, -960, 740)
    c0, c1 = math.cos(math.radians(LA_SUN_CONE[0])), math.cos(math.radians(LA_SUN_CONE[1]))
    ww = _un(m, unreal.MaterialExpressionSaturate,
             _mul(m, _op(m, unreal.MaterialExpressionSubtract, dd, _k1(m, c0, -960, 800), -840, 760), _k1(m, 1.0 / (c1 - c0), -840, 820), -720, 780), -600, 780)
    ws = _mul(m, ww, ww, -500, 780)
    ws = _mul(m, ws, _op(m, unreal.MaterialExpressionSubtract, _k1(m, 3.0, -500, 840), _mul(m, ww, _k1(m, 2.0, -500, 880), -400, 860), -300, 850), -200, 800)
    cut = _ex(m, unreal.MaterialExpressionCollectionParameter, -600, 900)
    cut.set_editor_property("collection", mpc)
    cut.set_editor_property("parameter_name", "LAFloorSunCut")
    _out(_mul(m, _k1(m, LA_FLOOR_SPEC, -300, 220), _lerp(m, _k1(m, 1.0, -200, 900), cut, ws, -100, 880), 0, 300), unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# 🔴 β 橋と撮影（Ric 2026-11-27「現在橋は完成していません。縞模様がまだあります」）: 葉の床板の箱の、上を向いた面のほか（側面・端の面・落とし口の内の面・下面）= 石。
#    座標 = 葉の部品の座標（倒れた姿の世界の座標）を、葉の向き（主部 U・先の部 U2）・幅の向き V・板の法線 N（N2）へ分ける = 目地が葉の縁に沿う（立った姿でも斜めにならない）。
#    側と端 = 石積み（段 0.533 m × 3 段 = 床板の厚み 1.6 m・1 個 1.25 m・段ごとに半分ずらす）+ 頂の 0.22 m は笠石の帯（明るい・目地なし）/ 下面 = 2.5 m 角の板石（肋 E8 の 5 m の間に 2 枚）。
#    返り = (明るさの倍率, 目地, 下面, 笠石)
LEAF_STONE_HLSL = r"""
float3 Pm = Pl * 0.01;
float3 d = Pm - float3(%(hx).5f, %(hy).5f, %(hz).5f);
float3 U = float3(%(ux).6f, %(uy).6f, %(uz).6f);
float3 V = float3(%(vx).6f, %(vy).6f, %(vz).6f);
float3 N = float3(%(nx).6f, %(ny).6f, %(nz).6f);
float a = dot(d, U);
float c = dot(d, N);
float3 uu = U;
float3 nn = N;
if (a > %(l1).5f)
{
    float3 d2 = Pm - float3(%(kx).5f, %(ky).5f, %(kz).5f);
    uu = float3(%(u2x).6f, %(u2y).6f, %(u2z).6f);
    nn = float3(%(n2x).6f, %(n2y).6f, %(n2z).6f);
    a = %(l1).5f + dot(d2, uu);
    c = dot(d2, nn);
}
float b = dot(d, V);
float3 Nn = normalize(Nl);
float under = step(0.6, -dot(Nn, nn));
float endf = step(abs(dot(Nn, V)), abs(dot(Nn, uu)));
float2 q = (under > 0.5) ? float2(a, b) : ((endf > 0.5) ? float2(b, c) : float2(a, c));
float rowH = (under > 0.5) ? 2.5 : 0.53333;
float blkL = (under > 0.5) ? 2.5 : 1.25;
float row = floor(q.y / rowH);
float u_ = q.x / blkL + 0.5 * fmod(abs(row), 2.0) + ((under > 0.5) ? 0.0 : 0.37 * frac(sin(row * 91.7) * 43758.5453));
float blk = floor(u_);
float fy = frac(q.y / rowH);
float fx = frac(u_);
float dj = min(min(fy, 1.0 - fy) * rowH, min(fx, 1.0 - fx) * blkL);
float pw = length(fwidth(q));
float wj = max(0.018, 0.75 * pw);
float joint = saturate(1.0 - dj / wj) * saturate(0.018 / wj);
float h = frac(sin(blk * 127.1 + row * 311.7) * 43758.5453);
#define H2(v) frac(sin((v).x * 127.1 + (v).y * 311.7) * 43758.5453)
float2 q3 = q / 0.45 + 31.7;
float2 q4 = q / 0.11 + 7.3;
float2 i3 = floor(q3); float2 f3 = frac(q3); f3 = f3 * f3 * (3.0 - 2.0 * f3);
float2 i4 = floor(q4); float2 f4 = frac(q4); f4 = f4 * f4 * (3.0 - 2.0 * f4);
float g1 = lerp(lerp(H2(i3), H2(i3 + float2(1, 0)), f3.x), lerp(H2(i3 + float2(0, 1)), H2(i3 + float2(1, 1)), f3.x), f3.y);
float g2 = lerp(lerp(H2(i4), H2(i4 + float2(1, 0)), f4.x), lerp(H2(i4 + float2(0, 1)), H2(i4 + float2(1, 1)), f4.x), f4.y);
#undef H2
float grain = 0.8 * (g1 - 0.5) + 0.6 * (g2 - 0.5) * saturate(0.11 / max(2.0 * pw, 1e-4));
float dirt = saturate(1.0 - dj / 0.10);
float cap = (1.0 - under) * smoothstep(-0.26, -0.20, c);
float val = 0.84 + 0.30 * (h - 0.5) + 0.22 * grain - 0.16 * dirt * dirt;
val = lerp(val, 1.05 + 0.10 * grain, cap);
val *= lerp(1.0, 0.50, joint * (1.0 - 0.7 * cap));
val *= lerp(1.0, 0.82, under);
return float4(val, joint, under, cap);
"""


def _leaf_axes(br):
    """可動橋の建材の行（ext.bridges）→ 葉の向きの数（UE の座標 = y を反転・位置は m）。path = [台, 軸, 折れ目, 採取台の真ん中]（どれも床板の上面）"""
    def ue(v):
        return (float(v[0]), -float(v[1]), float(v[2]))

    def sub(p_, q_):
        return tuple(p_[k] - q_[k] for k in range(3))

    def nrm(v):
        ln = math.sqrt(sum(x * x for x in v))
        return tuple(x / ln for x in v)

    def cross(p_, q_):
        return (p_[1] * q_[2] - p_[2] * q_[1], p_[2] * q_[0] - p_[0] * q_[2], p_[0] * q_[1] - p_[1] * q_[0])
    hinge, kink, head = ue(br["path"][1]), ue(br["path"][2]), ue(br["path"][3])
    v = nrm(ue(br["axis"]))
    u = nrm(sub(kink, hinge))
    u2 = nrm(sub(head, kink))
    n = nrm(cross(u, v))
    n = n if n[2] > 0 else tuple(-x for x in n)
    n2 = nrm(cross(u2, v))
    n2 = n2 if n2[2] > 0 else tuple(-x for x in n2)
    l1 = math.sqrt(sum(x * x for x in sub(kink, hinge)))
    assert abs(sum(u[k] * v[k] for k in range(3))) < 1e-3, "🔴 葉の向きと軸が直交していない"
    return dict(hx=hinge[0], hy=hinge[1], hz=hinge[2], kx=kink[0], ky=kink[1], kz=kink[2], l1=l1,
                ux=u[0], uy=u[1], uz=u[2], vx=v[0], vy=v[1], vz=v[2], nx=n[0], ny=n[1], nz=n[2],
                u2x=u2[0], u2y=u2[1], u2z=u2[2], n2x=n2[0], n2y=n2[1], n2z=n2[2])


def make_leaf_floor_mat(name, c_road, c_leaf, mpc, br=None):
    """🔴 C-4H 段 5（Ric 2026-11-18「葉の道の面を床の材にする」）: 走れる葉の類の写し。
       上を向いた面（部品の座標の法線 z > 0.65）= 床 v2（走る面 ROAD と同じ式・同じ色・同じ MPC）/ ほかの面 = 仮の形の縞（部品の座標）。
       位置 = (WorldPosition − ActorPositionWS) を World → Local へ回す・法線も World → Local = 回る葉に付いて動く。
       葉のアクタは原点・回転なし（倒れた姿）で建つ = 部品の座標 = 倒れた姿の世界の座標 → 倒れた姿で周りの道の敷石とつながる"""
    m, path = _new_mat(name)
    base = _hue_at_lum(LA_FLOOR_HUE, _lum(c_road.get("base") or [0.2, 0.2, 0.24]))
    sb = list(c_leaf.get("base") or [0.5, 0.48, 0.55])
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -2400, 0)
    ap = _ex(m, unreal.MaterialExpressionActorPositionWS, -2400, 100)
    dif = _op(m, unreal.MaterialExpressionSubtract, wp, ap, -2250, 40)
    pl = _ex(m, unreal.MaterialExpressionTransform, -2100, 0)
    pl.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    pl.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    if not mel.connect_material_expressions(dif, "", pl, ""):
        raise RuntimeError(f"🔴 葉の床の材 {name}: 位置の変換がつながらない")
    nw = _ex(m, unreal.MaterialExpressionVertexNormalWS, -2400, 380)
    nl = _ex(m, unreal.MaterialExpressionTransform, -2100, 380)
    nl.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
    nl.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
    if not mel.connect_material_expressions(nw, "", nl, ""):
        raise RuntimeError(f"🔴 葉の床の材 {name}: 法線の変換がつながらない")
    cu = _ex(m, unreal.MaterialExpressionCustom, -1500, 0)
    cu.set_editor_property("code", LB_FLOOR_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
    cu.set_editor_property("description", "LBFloorLeaf")
    thr = _ex(m, unreal.MaterialExpressionCollectionParameter, -1900, 300)
    thr.set_editor_property("collection", mpc)
    thr.set_editor_property("parameter_name", "LBPuddleThr")
    wires = [("Pw", pl), ("BandM", _k1(m, LB_FLOOR_BAND_M, -1900, 80)), ("SlabM", _k1(m, LB_FLOOR_SLAB_M, -1900, 150)),
             ("JointM", _k1(m, LB_FLOOR_JOINT_M, -1900, 220)), ("Thr", thr),
             ("Nw", nl), ("Stone", _k1(m, 0.0, -1900, 460)),            # 側の石積みの枝は使わない（側は縞）
             ("Grain", _mpc_s(m, mpc, "LBFloorGrain", -1900, 540))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 葉の床の材 {name}: 入力 {nm} がつながらない")
    h = _mask(m, cu, -1200, -80, rr=True)
    joint = _mask(m, cu, -1200, 0, gg=True)
    pud = _mask(m, cu, -1200, 80, bb=True)
    dry_j = _mul(m, joint, _un(m, unreal.MaterialExpressionOneMinus, pud, -1060, 60), -940, 20)
    val = _add(m, _k1(m, 1.0 - LB_FLOOR_VAL, -1060, -200), _mul(m, h, _k1(m, 2.0 * LB_FLOOR_VAL, -1060, -140), -940, -160), -820, -180)
    val = _mul(m, val, _lerp(m, _k1(m, 1.0, -940, -80), _mpc_s(m, mpc, "LBWetDark", -940, -40), pud, -820, -60), -700, -140)
    val = _mul(m, val, _lerp(m, _k1(m, 1.0, -820, 20), _k1(m, LB_FLOOR_JOINT_DARK, -820, 60), dry_j, -700, 20), -580, -80)
    fcol = _mul(m, _mul(m, _k3(m, base, -700, -300), val, -440, -220), _mpc_s(m, mpc, "LBFloorGain", -440, -320), -300, -260)
    rd = _lerp(m, _k1(m, LB_FLOOR_ROUGH_DRY[0], -1060, 200), _k1(m, LB_FLOOR_ROUGH_DRY[1], -1060, 240), h, -940, 200)
    rw = _lerp(m, _k1(m, LB_FLOOR_ROUGH_WET[0], -1060, 300), _k1(m, LB_FLOOR_ROUGH_WET[1], -1060, 340), h, -940, 300)
    frr = _lerp(m, _lerp(m, rd, rw, pud, -820, 240), _k1(m, 0.70, -820, 320), dry_j, -700, 260)
    rv = _ex(m, unreal.MaterialExpressionReflectionVectorWS, -1100, 700)
    sd = _ex(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -1100, 780, light_index=0)
    dd = _op(m, unreal.MaterialExpressionDotProduct, rv, sd, -960, 740)
    c0, c1 = math.cos(math.radians(LA_SUN_CONE[0])), math.cos(math.radians(LA_SUN_CONE[1]))
    ww = _un(m, unreal.MaterialExpressionSaturate,
             _mul(m, _op(m, unreal.MaterialExpressionSubtract, dd, _k1(m, c0, -960, 800), -840, 760), _k1(m, 1.0 / (c1 - c0), -840, 820), -720, 780), -600, 780)
    ws = _mul(m, ww, ww, -500, 780)
    ws = _mul(m, ws, _op(m, unreal.MaterialExpressionSubtract, _k1(m, 3.0, -500, 840), _mul(m, ww, _k1(m, 2.0, -500, 880), -400, 860), -300, 850), -200, 800)
    cut = _ex(m, unreal.MaterialExpressionCollectionParameter, -600, 900)
    cut.set_editor_property("collection", mpc)
    cut.set_editor_property("parameter_name", "LAFloorSunCut")
    fsp = _mul(m, _k1(m, LA_FLOOR_SPEC, -300, 220), _lerp(m, _k1(m, 1.0, -200, 900), cut, ws, -100, 880), 0, 300)
    if br is None:
        # 前の見え（可動橋の行が無い盤面）= 側の縞（部品の座標・仮の形の材と同じ周期 2.4m・暗い帯 = 色 × 0.45）
        d = _op(m, unreal.MaterialExpressionDotProduct, pl, _k3(m, [1.0 / 240.0, 1.0 / 240.0, 1.0 / 240.0], -1400, -560), -1200, -520)
        fr = _un(m, unreal.MaterialExpressionFrac, d, -1050, -520)
        st = _un(m, unreal.MaterialExpressionSaturate,
                 _mul(m, _op(m, unreal.MaterialExpressionSubtract, fr, _k1(m, 0.5, -1050, -440), -900, -500), _k1(m, 40.0, -900, -420), -760, -480), -620, -480)
        scol = _lerp(m, _k3(m, sb, -620, -640), _k3(m, [sb[0] * 0.45, sb[1] * 0.45, sb[2] * 0.45], -620, -560), st, -460, -580)
    else:
        # 🔴 β 橋と撮影: 側・端・下面 = 石（LEAF_STONE_HLSL）。色 = 葉の類の石の色（可動橋の資産と同じ類の色）× 明るさの倍率
        cs = _ex(m, unreal.MaterialExpressionCustom, -1500, -620)
        cs.set_editor_property("code", LEAF_STONE_HLSL % _leaf_axes(br))
        cs.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT4)
        cs.set_editor_property("description", "LeafStone")
        ins_s = []
        for nm_ in ("Pl", "Nl"):
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", nm_)
            ins_s.append(ci)
        cs.set_editor_property("inputs", ins_s)
        for nm_, e_ in (("Pl", pl), ("Nl", nl)):
            if not mel.connect_material_expressions(e_, "", cs, nm_):
                raise RuntimeError(f"🔴 葉の床の材 {name}: 石の式の入力 {nm_} がつながらない")
        scol = _mul(m, _k3(m, sb, -1200, -700), _mask(m, cs, -1200, -620, rr=True), -1000, -660)
    # 上を向いた面（部品の座標の法線 z）= 床・ほか = 縞（0.55 → 0.65 で切り替える）
    nz = _mask(m, nl, -1900, 640, bb=True)
    up = _un(m, unreal.MaterialExpressionSaturate,
             _mul(m, _op(m, unreal.MaterialExpressionSubtract, nz, _k1(m, 0.55, -1750, 700), -1650, 660), _k1(m, 10.0, -1650, 740), -1500, 680), -1350, 680)
    _out(_lerp(m, scol, fcol, up, -150, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_lerp(m, _k1(m, 0.85, -300, 120), frr, up, -150, 160), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, 0.0, -150, 240), unreal.MaterialProperty.MP_METALLIC)
    _out(_lerp(m, _k1(m, KIT_SPECULAR, -150, 380), fsp, up, 100, 340), unreal.MaterialProperty.MP_SPECULAR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ L-B 段 1: 結晶 v2 の材（docs/82 §5.3 = 不透明のまま、中を解く）
#   結晶 1 本 = 凸の多面体・面の式は「面の表」（CRYSTAB = 1 本 1 行・16 面）にある。頂点は (O − 頂点)〔盤面 m〕と行の番号を持つ（TEXCOORD_0 / 1）。
#   画素ごとに: 表の面で屈折（屈折率 1.55）→ 裏の面 = 各面までの距離の最小 → 全反射なら折り返す（最大 4 回）・抜けるなら「結晶に映る環境」を拾う
#   + 通った長さの吸収（色）+ 芯の光（道と軸の距離）+ 根元の乳白 + 内部の割れ目 3 枚 + 柱の面の横筋 + 縁の面取り + 微小な面のきらめき + 表の反射。
#   🔴 結晶に映る環境 = 盤面の空そのものではなく、明暗のある手続きの環境（暗い天頂・明るい地平・暗い下・夕日の芯と暈・シアン / 菫 / マゼンタの窓）。
#      窓は y の鏡映で対称（|d.y| で読む）= 青と赤から同じに見える。太陽の向きと色は MPC（C++ が盤面の太陽から書く）。
#   発光 = 解いた色 × GemPar2.x（尺）× EmisK。体の色（拡散）は暗く・鏡面 0（表の反射は式の中 = エンジンの空の映り込みで薄紫に埋めない）。
GEM_PAR = (4.0, 1.0, 1.0, 0.0)        # 折り返しの回数 / きらめき（⑨）入 / 明暗のある環境（③）入〔0 = 一様な薄紫 = 対照〕/ 検査（0 通常・1 表の残差・2 行を 1 つずらす = 陽性対照）
GEM_PAR2 = (1.3, 1.0, 1.0, 1.0)       # 尺（上限）/ 割れ目（⑦）入 / 横筋と面取り（⑧）入 / 芯の光（⑥）の倍率
# 🔴 中の濃淡（Ric 2026-11-12）: 結晶ごとの値 rich（面の表の 18 番の画素の A・crystal_gen.richness = 場所で決まる）で 下限 ↔ 上限 を補間する。
#    上限（rich 1）= 試作 v2 そのまま（濃い紫・内部の層がはっきり）/ 下限（rich 0）= 試作の「明暗のある環境を抜いた」見え（淡いラベンダー・内部が柔らかい）を材の値で:
#      中の濃さ（吸収の倍率）・層のコントラスト（中から見える環境の明暗をどれだけ通すか = 0 で一様な薄紫へ）・彩度・乳白の倍率 / 表の反射の明暗・きらめきの強さ。
#    🔴 環境（G.env）は全部の結晶で同じ（変えない）。下限は「中がかすんで環境の明暗が通らない結晶」= 材の値。値は実行時に C++ が書く（XGearTuning::LB::CC::Gem*Lo・xgear.LBParam）
GEM_LO = (0.60, 0.08, 1.30, 1.30)     # 下限の 中の濃さ / 層のコントラスト / 彩度 / 乳白の倍率
GEM_LO2 = (0.40, 0.50, -1.0, 0.77)    # 下限の 表の反射の明暗 / きらめきの強さ / 濃淡の強制（−1 = 表の値・0〜1 = 全部の結晶をその値に = 上限と下限を並べる框）/ 下限の尺 ÷ 上限の尺
# 🔴 段 1 続き: 中の散乱（通った長さに比例して色の光が乗る = 暗い画素 20% → 5〜15% へ・暗い東の下限への結晶の寄与を 0 以上へ）/ きらめきの面の傾きの広がり（rad）/ きらめきの芯の幅（度）
GEM_LO3 = (0.10, 0.24, 1.7, 0.0)       # .w = 縁の光（Ric 2026-11-13）
# 🔴 Ric 2026-11-13（docs/80 §13.12）: 結晶が濃すぎる = 上限（rich 1）の材の値を下げる（下限はそのまま）。上限の 中の濃さ / 層のコントラスト / 彩度 / 乳白 = C++ が書く（XGearTuning::LB::CC::Gem*Hi）
GEM_HI = (1.0, 1.0, 1.0, 1.0)
GEM_BASE = (0.020, 0.015, 0.035)
LB_ROOT_MAX = 28
LANTERN_CD = 260.0       # ランタンの点の光（カンデラ）= 9 m 下の道で 3.2 lx（夜の鍵の光 2 lx より少し強い = 道に暖かい溜まり）
LANTERN_LIGHT_R = 15.0   # 届く半径 m（道と梁の下面まで）
LB_ROOT_CD = 45.0        # 根の灯（大きさ 8m の群れ・カンデラ）= 3m 先の床で 5 lx（太陽の水平面 15 lx の +0.4 段）。× (大きさ ÷ 8)²
LB_CORE_R = 30.0         # コアの染める灯: 軸からの距離 m
LB_CORE_CD = 4000.0      # カンデラ（30m 先で 4.4 lx）
GLOW_WOBBLE_SEC = 2.4      # 🔴 p248（Ric 2026-11-23「往復を遅く」）: 争奪 = 2 色の間をゆっくり揺れる。1 往復の秒（材の欄 GlowWobbleF = 1 / 秒 を C++ が書く = xgear.LBParam GlowWobbleSec）
#   🔴 前の版は「3.6 秒」と書いて 2π / 3.6 を掛けていたが、UE の Sine ノードは周期 1（sin(2π x)）= 実際は 3.6 / 2π = 約 0.57 秒で 1 往復だった（枚の時系列でも 3.6 秒の成分は無し）
GEM_ABS_BASE = {0: 0.02, 1: 0.05}     # 色の番号（0 群生 / 1 コア）→ 吸収の土台（無彩色）
GEM_HLSL = r"""
struct FGem
{
    float h3(float3 p) { return frac(sin(dot(p, float3(127.1, 311.7, 74.7))) * 43758.5453); }
    float vn(float3 p)
    {
        float3 i = floor(p); float3 f = frac(p); f = f * f * (3.0 - 2.0 * f);
        float a = h3(i), b = h3(i + float3(1, 0, 0)), c = h3(i + float3(0, 1, 0)), d = h3(i + float3(1, 1, 0));
        float e = h3(i + float3(0, 0, 1)), g = h3(i + float3(1, 0, 1)), h = h3(i + float3(0, 1, 1)), k = h3(i + float3(1, 1, 1));
        return lerp(lerp(lerp(a, b, f.x), lerp(c, d, f.x), f.y), lerp(lerp(e, g, f.x), lerp(h, k, f.x), f.y), f.z);
    }
    float lb(float3 d, float3 dir, float deg)
    {
        float q = acos(clamp(dot(d, dir), -1.0, 1.0)) * 57.29578 / deg;
        return exp(-q * q);
    }
    float3 env(float3 d, float3 sd, float3 sc, float k)
    {
        if (k < 0.5) { return float3(0.62, 0.52, 0.80); }
        float z = d.z;
        float3 sky = (z < 0.14) ? lerp(float3(1.35, 0.86, 1.02), float3(0.42, 0.30, 0.70), saturate(z / 0.14))
                                : lerp(float3(0.42, 0.30, 0.70), float3(0.055, 0.04, 0.17), pow(saturate((z - 0.14) / 0.5), 0.7));
        float3 low = lerp(float3(0.50, 0.42, 0.74), float3(0.028, 0.022, 0.065), saturate(-z / 0.10));
        float3 col = (z >= 0.0) ? sky : low;
        col += sc * (70.0 * lb(d, sd, 2.6) + 5.0 * lb(d, sd, 15.0));
        float3 dm = float3(d.x, abs(d.y), d.z);
        col += float3(0.45, 1.25, 1.9) * (2.4 * lb(dm, float3(0.8548, 0.3520, 0.3821), 10.0));
        col += float3(1.1, 0.75, 1.9) * (2.0 * lb(dm, float3(0.1466, 0.5374, 0.8305), 9.0));
        col += float3(1.9, 0.6, 1.5) * (1.8 * lb(dm, float3(-0.4659, 0.8282, 0.3106), 8.0));
        return col;
    }
};
FGem G;
float3 Rel = -float3(UV0.x, UV0.y, UV1.x);
int row = (int)floor(UV1.y + 0.5);
float dbg = Par.w;
if (dbg > 1.5) { row += 1; }
float3 V = normalize(float3(-CamV.x, CamV.y, -CamV.z));
float3 sd = normalize(SunDir.xyz);
float3 sc = SunCol.xyz;
float kEnv = Par.z;
float4 i16 = Tab.Load(int3(16, row, 0));
float4 i17 = Tab.Load(int3(17, row, 0));
float4 i18 = Tab.Load(int3(18, row, 0));
int np = (int)(i18.x * 16.0 + 0.5);
int ns = (int)(i18.y * 16.0 + 0.5);
float3 ax = normalize(i16.xyz * 2.0 - 1.0);
float s = max(i16.w * 8.0, 0.01);
float L = max(i17.x * 64.0, 0.01);
float seed = i17.y * 255.0;
float rich = (Lo2.z >= 0.0) ? saturate(Lo2.z) : i18.w;
float kDens = lerp(Lo.x, Hi.x, rich);
float kLayer = lerp(Lo.y, Hi.y, rich);
float kSat = lerp(Lo.z, Hi.z, rich);
float kMilk = lerp(Lo.w, Hi.w, rich);
float kGloss = lerp(Lo2.x, 1.0, rich);
float kGlit = lerp(Lo2.y, 1.0, rich);
float kScat = Lo3.x;
float3 FlatC = float3(0.62, 0.52, 0.80);
float pw = length(fwidth(Rel));
float zl = dot(Rel, ax) / s;
float fzl = fwidth(zl);
float4 Pl[16];
float d1 = 1e9; float d2 = 1e9; int j1 = 0; int j2 = 0;
for (int i = 0; i < 16; i++)
{
    float4 t = Tab.Load(int3(i, row, 0));
    float3 n = normalize(t.xyz * 2.0 - 1.0);
    Pl[i] = float4(n, t.w * 64.0);
    if (i < np)
    {
        float dist = abs(Pl[i].w - dot(n, Rel));
        if (dist < d1) { d2 = d1; j2 = j1; d1 = dist; j1 = i; }
        else if (dist < d2) { d2 = dist; j2 = i; }
    }
}
if (dbg > 0.5) { return float3(saturate(d1 / 0.02), (np >= 7 && np <= 16) ? 0.0 : 1.0, 0.25); }
float3 n0 = Pl[j1].xyz;
float3 Nf = n0;
float wgt = 0.0;
if (Par2.z > 0.5)
{
    if (j1 < ns)
    {
        float ph = seed * 0.37;
        float lam = 0.21;
        float fade = saturate(1.0 - fzl / (0.5 * lam));
        float gn = 0.35 + 0.65 * abs(sin(j1 * 2.399 + ph));
        float w = (0.012 * sin(6.28318 * zl / lam + ph) + 0.009 * sin(6.28318 * zl / (lam * 2.3) + 1.7 * ph)) * gn * fade;
        Nf = normalize(n0 + w * ax);
    }
    float bw = 0.045 * s;
    wgt = saturate(1.0 - d2 / max(bw, pw)) * 0.5 * sqrt(saturate(bw / max(pw, 1e-4)));
    Nf = normalize(Nf + wgt * Pl[j2].xyz);
}
float cosv = saturate(-dot(V, Nf));
float F0 = 0.0465;
float Fr = F0 + (1.0 - F0) * pow(1.0 - cosv, 5.0);
float3 col = Fr * lerp(FlatC, G.env(V + 2.0 * cosv * Nf, sd, sc, kEnv), kGloss);
col *= max(Par2.z, 1.0);      // 表の反射の倍率（GemSurf ≥ 1 = 面のきらめきを強く・濃さを落とした分を補う）
col += float3(0.92, 0.88, 1.0) * (Lo3.w * pow(1.0 - cosv, 3.0));      // 縁の光（輪郭と面の縁が明るい = ガラスの縁）
if (Par.y > 0.5 && kEnv > 0.5)
{
    float cs = 0.0125 * exp2(ceil(log2(max(1.0, 2.0 * pw / 0.0125))));      // 升 = 画面で 2〜4 画素（下限 1.25cm）= 近くても遠くても同じ密度で瞬く
    float3 cell = floor(Rel / cs) + seed;
    float r1 = G.h3(cell + 3.1) * 2.0 - 1.0;
    float r2 = G.h3(cell + 17.7) * 2.0 - 1.0;
    float r3 = G.h3(cell + 41.3);
    float3 t1 = normalize(cross(n0, ax) + 1e-6);
    float3 t2 = cross(n0, t1);
    float3 nm = normalize(Nf + Lo3.y * (r1 * t1 + r2 * t2));
    float cm = saturate(-dot(V, nm));
    float q = acos(clamp(dot(V + 2.0 * cm * nm, sd), -1.0, 1.0)) * 57.29578 / max(Lo3.z, 0.2);
    col += sc * (60.0 * kGlit * exp(-q * q) * step(0.2, r3));
    col += sc * (9.0 * kGlit * pow(saturate(dot(Nf, normalize(sd - V))), 900.0) * step(0.02, wgt));
}
float eta = 1.0 / 1.55;
float kk = 1.0 - eta * eta * (1.0 - cosv * cosv);
float3 T = normalize(eta * V + (eta * cosv - sqrt(max(kk, 0.0))) * Nf);
float3 thr = float3(1.0, 1.0, 1.0) * (1.0 - Fr);
float3 acc = float3(0.0, 0.0, 0.0);
float3 Pc = Rel - 1e-3 * n0;
float alive = 1.0;
float3 tn3 = Tint.rgb / max(max(Tint.r, max(Tint.g, Tint.b)), 1e-3);
float3 Absorb = (0.6 * (1.0 - tn3) + Cfg.x) * kDens;
float gm = Glow.a;
float3 gc = Glow.rgb;
float3 CoreCol = (gm > 0.5) ? gc * Glow2.x : lerp(float3(1.0, 1.0, 1.0), tn3, 0.25) * 1.15;
float3 MilkCol = lerp(float3(1.0, 1.0, 1.0), tn3, 0.2) * 0.95;
int nb = (int)(Par.x + 0.5);
for (int b = 0; b < 4; b++)
{
    if (b < nb && alive > 0.5)
    {
        float tt = 1e9; int jj = 0;
        for (int i2 = 0; i2 < 16; i2++)
        {
            if (i2 < np)
            {
                float den = dot(T, Pl[i2].xyz);
                if (den > 1e-6)
                {
                    float tq = (Pl[i2].w - dot(Pc, Pl[i2].xyz)) / den;
                    if (tq < tt) { tt = tq; jj = i2; }
                }
            }
        }
        tt = clamp(tt, 0.0, 200.0);
        float3 Pn = Pc + tt * T;
        float tn = tt / s;
        acc += thr * lerp(FlatC, tn3, 0.5 + 0.5 * kLayer) * (kScat * (1.0 - exp(-0.55 * tn)));
        if (gm > 0.5) { acc += thr * gc * (Glow2.y * (1.0 - exp(-0.55 * tn))); }
        thr *= exp(-Absorb * tn);
        float b_ = dot(T, ax);
        float d_ = dot(T, Pc);
        float e_ = dot(Pc, ax);
        float sc_ = clamp((b_ * e_ - d_) / max(1.0 - b_ * b_, 1e-6), 0.0, tt);
        float3 Pm = Pc + sc_ * T;
        float axt = clamp(dot(Pm, ax), -0.3 * s, 0.92 * L);
        float dm_ = length(Pm - axt * ax) / s;
        float core = exp(-(dm_ / 0.22) * (dm_ / 0.22)) * (0.25 + 0.75 * (1.0 - saturate(axt / L))) * Par2.w;
        acc += thr * CoreCol * (core * 0.55);
        float3 Pmid = (Pc + Pn) * 0.5;
        float zm = saturate(dot(Pmid, ax) / L);
        float dens = saturate(0.9 - 3.6 * zm) * (0.25 + 0.75 * G.vn(Pmid / s * 2.3 + seed * 7.0)) * kMilk;
        float am = 1.0 - exp(-1.7 * dens * tn);
        acc += thr * MilkCol * (am * 0.55);
        thr *= (1.0 - am);
        if (Par2.y > 0.5 && b < 2)
        {
            for (int vi = 0; vi < 3; vi++)
            {
                float3 vnn = normalize(float3(sin(seed * 1.7 + vi * 2.1), cos(seed * 0.9 + vi * 1.3), 0.35 * sin(seed + vi)));
                float vd = dot(ax * (L * (0.25 + 0.22 * vi)), vnn);
                float dn = dot(T, vnn);
                float tv = (vd - dot(Pc, vnn)) / (abs(dn) > 1e-5 ? dn : 1e-5);
                if (tv > 0.0 && tv < tt)
                {
                    float3 Pv = Pc + tv * T;
                    float msk = saturate(G.vn(Pv / s * 3.1 + vi * 11.0 + seed) * 2.4 - 1.0);
                    acc += thr * (msk * 0.22) * lerp(FlatC, G.env(normalize(T - 2.0 * dn * vnn), sd, sc, kEnv), kLayer);
                    thr *= (1.0 - 0.25 * msk * kLayer);
                }
            }
        }
        float3 nrm = Pl[jj].xyz;
        float cosi = saturate(dot(T, nrm));
        if (i18.z > 0.5 && jj == np - 1)
        {
            acc += thr * lerp(FlatC * 0.80, tn3 * (0.75 * 0.55), kLayer);      // 根元（埋めた端）= 下限では淡い（濃い青の帯が出ていた）
            alive = 0.0;
        }
        else
        {
            float sin2 = 1.55 * 1.55 * (1.0 - cosi * cosi);
            float Fi = 1.0;
            if (sin2 < 1.0)
            {
                float cost = sqrt(max(1.0 - sin2, 0.0));
                float rs = (1.55 * cosi - cost) / max(1.55 * cosi + cost, 1e-6);
                float rp = (cosi - 1.55 * cost) / max(cosi + 1.55 * cost, 1e-6);
                Fi = 0.5 * (rs * rs + rp * rp);
                float3 o;
                if (b == 0)
                {
                    float nn_[3] = { 1.538, 1.55, 1.564 };
                    float oc[3];
                    for (int ch = 0; ch < 3; ch++)
                    {
                        float s2 = nn_[ch] * nn_[ch] * (1.0 - cosi * cosi);
                        float ct = sqrt(max(1.0 - s2, 0.0));
                        float3 E = normalize(nn_[ch] * T + (ct - nn_[ch] * cosi) * nrm);
                        float3 ev = G.env(E, sd, sc, kEnv);
                        oc[ch] = (ch == 0) ? ev.r : ((ch == 1) ? ev.g : ev.b);
                    }
                    o = float3(oc[0], oc[1], oc[2]);
                }
                else
                {
                    o = G.env(normalize(1.55 * T + (cost - 1.55 * cosi) * nrm), sd, sc, kEnv);
                }
                acc += thr * (1.0 - Fi) * lerp(FlatC, o, kLayer);
            }
            thr *= Fi;
            T = normalize(T - 2.0 * cosi * nrm);
            Pc = Pn - 1e-3 * nrm;
        }
    }
}
acc += thr * lerp(FlatC * 0.60, tn3 * 0.3, kLayer) * alive;
float3 outc = col + acc;
outc = lerp(float3(1.0, 1.0, 1.0) * dot(outc, float3(0.2126, 0.7152, 0.0722)), outc, kSat);
if (Cfg.w > 0.0)
{
    float hg;
    float hk = 1.0;
    if (Heart.y > 0.5)
    {
        float rr = length(Pw.xy) * 0.01;
        hg = saturate(1.0 - abs(rr - Heart.y) / max(Heart.z, 0.1));
        hk = Heart.w;
    }
    else
    {
        float3 Cb = float3(CamP.x, -CamP.y, CamP.z) * 0.01;
        float dl = abs(Cb.x * V.y - Cb.y * V.x) / max(length(V.xy), 0.05);
        hg = saturate(1.0 - dl / Cfg.y);
    }
    float hf = 1.0 - 0.55 * saturate((Pw.z * 0.01 - Cfg.z) / max(Heart.x, 1.0));
    float3 hc = (gm > 0.5) ? gc * Glow2.z : tn3;
    if (gm > 0.5) { hf = pow(saturate(1.0 - (Pw.z * 0.01 - Cfg.z) / max(Heart.x, 1.0)), max(Glow2.w, 0.01)); }      // 内側の光 = 上（先）ほど白く残す
    outc += hc * ((1.0 - Fr) * hg * hg * hf * Cfg.w * hk * 0.6 * (0.15 + 0.85 * G.h3(float3(j1, seed, 1.0))));
}
if (gm > 0.5 && HPos.w > 0.0)
{
    float hd = length(Pw - HPos.xyz) * 0.01 / HPos.w;
    float hg2 = saturate(1.0 - hd);
    outc += gc * ((1.0 - Fr) * hg2 * hg2 * Glow2.z * (0.35 + 0.65 * G.h3(float3(j1, seed, 1.0))));
}
return outc * (Par2.x * lerp(Lo2.w, 1.0, rich));
"""


def import_table(png, dest):
    """面の表（16 ビット RGBA の PNG）→ 線形・圧縮なし（RGBA32F）・ミップ無し・最近傍のテクスチャ。🔴 取り込めた設定を [CC-KIT] に印字"""
    for q in (eal.list_assets(dest, recursive=True) or []):
        eal.delete_asset(q)
    task = unreal.AssetImportTask()
    task.filename = png
    task.destination_path = dest
    task.automated = True
    task.save = True
    task.replace_existing = True
    at.import_asset_tasks([task])
    found = [q for q in (eal.list_assets(dest, recursive=True) or []) if eal.find_asset_data(q).asset_class_path.asset_name == "Texture2D"]
    assert found, f"🔴 面の表の取り込みに失敗（{png}）"
    t = eal.load_asset(found[0])
    TC = unreal.TextureCompressionSettings
    comp = getattr(TC, "TC_HDR_F32", None) or getattr(TC, "TC_HDR", None)
    try_props(t, [("srgb", False), ("compression_settings", comp), ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS),
                  ("filter", unreal.TextureFilter.TF_NEAREST), ("never_stream", True),
                  ("address_x", unreal.TextureAddress.TA_CLAMP), ("address_y", unreal.TextureAddress.TA_CLAMP)], "CRYSTAB")
    eal.save_loaded_asset(t)
    sx, sy = int(t.blueprint_get_size_x()), int(t.blueprint_get_size_y())
    unreal.log_warning(f"[CC-KIT] 面の表: {found[0]} = {sx} × {sy} 画素・圧縮 {t.get_editor_property('compression_settings')}・sRGB {t.get_editor_property('srgb')}・"
                       f"ミップ {t.get_editor_property('mip_gen_settings')}・補間 {t.get_editor_property('filter')}")
    return t, (sx, sy)


def _state_color(m, c, states, x, y):
    """コアの状態の色（State 0 中立 / 1 青 / 2 赤 / 3 争奪 = 2 色が脈打つ・PulseHold）= _core_graph と同じ式。戻り = 色のノード"""
    st = _ex(m, unreal.MaterialExpressionScalarParameter, x, y, parameter_name="State", default_value=0.0)
    hold = _ex(m, unreal.MaterialExpressionScalarParameter, x, y + 460, parameter_name="PulseHold", default_value=-1.0)
    neu = c.get("emis") or [0.88, 0.90, 0.94]
    blue = states.get("blue", {}).get("emis", [0.10, 0.35, 1.0])
    red = states.get("red", {}).get("emis", [1.0, 0.10, 0.25])

    def wgt(center, yy):
        d = _op(m, unreal.MaterialExpressionSubtract, st, _k1(m, center, x + 160, yy + 30), x + 300, yy)
        return _un(m, unreal.MaterialExpressionSaturate, _un(m, unreal.MaterialExpressionOneMinus, _un(m, unreal.MaterialExpressionAbs, d, x + 420, yy), x + 540, yy), x + 660, yy)
    wN, wB, wR, wC = wgt(0.0, y - 40), wgt(1.0, y + 40), wgt(2.0, y + 120), wgt(3.0, y + 200)
    t = _ex(m, unreal.MaterialExpressionTime, x, y + 300)
    p = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, t, _k1(m, CORE_STATE_PULSE_HZ, x, y + 360), x + 160, y + 320), x + 280, y + 320),
                     _k1(m, 0.5, x + 280, y + 380), x + 400, y + 330), _k1(m, 0.5, x + 400, y + 390), x + 520, y + 340)
    e0, e1 = CORE_PULSE_EDGE
    u = _un(m, unreal.MaterialExpressionSaturate, _mul(m, _op(m, unreal.MaterialExpressionSubtract, p, _k1(m, e0, x + 520, y + 400), x + 640, y + 340),
                                                       _k1(m, 1.0 / (e1 - e0), x + 640, y + 400), x + 760, y + 350), x + 880, y + 350)
    live = _mul(m, _mul(m, u, u, x + 1000, y + 330), _op(m, unreal.MaterialExpressionSubtract, _k1(m, 3.0, x + 880, y + 420), _mul(m, u, _k1(m, 2.0, x + 880, y + 470), x + 1000, y + 440), x + 1120, y + 420), x + 1240, y + 360)
    on = _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, hold, _k1(m, 1000.0, x + 160, y + 520), x + 280, y + 480), _k1(m, 1.0, x + 280, y + 540), x + 400, y + 500), x + 520, y + 500)
    pulse = _lerp(m, live, _un(m, unreal.MaterialExpressionSaturate, hold, x + 520, y + 560), on, x + 1360, y + 420)
    kB, kR = _k3(m, blue, x + 1240, y + 520), _k3(m, red, x + 1240, y + 600)
    cC = _lerp(m, kB, kR, pulse, x + 1480, y + 520)
    acc = _mul(m, _k3(m, neu, x + 800, y - 80), wN, x + 940, y - 60)
    acc = _add(m, acc, _mul(m, kB, wB, x + 940, y + 40), x + 1080, y - 20)
    acc = _add(m, acc, _mul(m, kR, wR, x + 940, y + 140), x + 1200, y + 20)
    return _add(m, acc, _mul(m, cC, wC, x + 1600, y + 240), x + 1720, y + 60)


def _mpc_vec(m, mpc, name, x, y):
    cp = _ex(m, unreal.MaterialExpressionCollectionParameter, x, y)
    cp.set_editor_property("collection", mpc)
    cp.set_editor_property("parameter_name", name)
    return cp


def make_gem_mat(name, c, mpc, tab, cid, states=None, core=None):
    """結晶 v2 の材（群生 cid 0 = 菫の波 / コア cid 1 = 状態の色 + 芯の光の柱）"""
    m, path = _new_mat(name)
    cu = _ex(m, unreal.MaterialExpressionCustom, -700, 0)
    cu.set_editor_property("code", GEM_HLSL)
    cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    cu.set_editor_property("description", "GemSolve")
    to = _ex(m, unreal.MaterialExpressionTextureObject, -1300, 420)
    to.set_editor_property("texture", tab)
    try_props(to, [("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)], name + ".Tab")
    heart_e = None
    if cid == 1:
        tint = _state_color(m, c, states or {}, -3400, 900)
        co = core or {}
        hh = float(co.get("h", 76.0))
        # Cfg = (吸収の土台, 芯の光の柱の太さ m, 床の高さ m, 柱の倍率) / Heart.x = 山の高さ m
        cfg = (GEM_ABS_BASE[1], CORE_HEART_R_K * hh, float(co.get("z", -5.9)), CORE_HEART)
        # 🔴 C-2P: 輪の形のコア（設計が core に ring_mid を持つ）= 芯の光を輪の真ん中の円からの水平の距離で配る。
        #    Heart = (山の高さ m, 輪の真ん中の半径 m〔0 = 軸の柱 = 前の作り〕, 光の届く半径 m, 強さの倍率)。3 つは材のスカラ = C++ が xgear.LBParam で上書きできる
        sp_mid = _ex(m, unreal.MaterialExpressionScalarParameter, -1700, 960, parameter_name="HeartMid", default_value=float(co.get("ring_mid", 0.0)))
        sp_r = _ex(m, unreal.MaterialExpressionScalarParameter, -1700, 1040, parameter_name="HeartR", default_value=float(co.get("ring_r", 10.0)))
        sp_k = _ex(m, unreal.MaterialExpressionScalarParameter, -1700, 1120, parameter_name="HeartK", default_value=float(co.get("ring_k", 1.0)))
        heart_e = _app(m, _app(m, _app(m, _k1(m, hh, -1700, 900), sp_mid, -1560, 940), sp_r, -1440, 980), sp_k, -1320, 1020)
    elif cid == 5:
        # 🔴 C-4H 段 7: サブ拠点の結晶の樹 = コアの結晶の作り（状態の色 State / PulseHold・吸収の土台 = コア）。芯の光の柱は無し（コアの Heart は盤面の軸の物）
        tint = _state_color(m, c, states or {}, -3400, 900)
        hh = 1.0
        cfg = (GEM_ABS_BASE[1], 1.0, 0.0, 0.0)
    elif cid >= 2:
        e_ = c.get("emis") or [0.6, 0.5, 1.0]
        mx_ = max(e_) or 1.0
        tint = _k3(m, [v / mx_ for v in e_], -2600, 900)
        hh = 1.0
        cfg = (GEM_ABS_BASE[0], 1.0, 0.0, 0.0)
    else:
        tint = _crys_col(m, -2600, 900)
        hh = 1.0
        cfg = (GEM_ABS_BASE[0], 1.0, 0.0, 0.0)
    if cid in (1, 5):
        # 🔴 β（Ric 2026-11-22〜23・docs/78 §5o-2）: 内側の光 = GlowA ↔ GlowB（争奪 = 2 色の間をゆっくり揺れる・同じ色なら揺れない）・GlowPar = (芯の光, 中の散乱, 心臓の光)・GlowOn = 入 0 / 1・HeartPos / HeartRad = 樹の心臓の位置（UE cm）と届く半径 m
        #    GlowHold（−1 = 時間で揺れる / 0〜1 = その混ぜ具合で止める = 枚を撮る口）。表の反射・縁の光・きらめき・吸収（白い透明感）は状態で変えない（C++ が State 0 を書く）
        ga = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 1800, parameter_name="GlowA", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        gb = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2000, parameter_name="GlowB", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        gp = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2200, parameter_name="GlowPar", default_value=unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
        gon = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2300, parameter_name="GlowOn", default_value=0.0)
        gh = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2400, parameter_name="GlowHold", default_value=-1.0)
        gt = _ex(m, unreal.MaterialExpressionTime, -3400, 2500)
        gwf = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2580, parameter_name="GlowWobbleF", default_value=1.0 / GLOW_WOBBLE_SEC)      # p248: 1 秒あたりの往復の数（Sine の周期 1）
        live = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, gt, gwf, -3240, 2520), -3100, 2520),
                            _k1(m, 0.5, -3100, 2600), -2960, 2540), _k1(m, 0.5, -2960, 2620), -2820, 2560)
        on_ = _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, gh, _k1(m, 1000.0, -3240, 2400), -3100, 2400), _k1(m, 1.0, -3100, 2460), -2960, 2420), -2820, 2420)
        mix0_ = _lerp(m, live, _un(m, unreal.MaterialExpressionSaturate, gh, -2960, 2340), on_, -2660, 2460)
        # p253（Ric 2026-11-23・docs/78 §5r）: 混ぜ具合 = 止めた値（GlowHold ≥ 0）> 場所の値（GlowSite 0 / 1 / 2 = MPC GlowMix の成分・C++ が位相を積む）> 時間の正弦。
        #   色 = 3 点（GlowA → GlowMid → GlowB）: 取り返し = 既制圧の色 → 紫 → 取り返す側の色 / 無制圧から = 白 → 間 → 制圧している側の色
        gsite = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2900, parameter_name="GlowSite", default_value=-1.0)
        gmid = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2100, parameter_name="GlowMid", default_value=unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        mix_ = _custom(m, "float mm = Old; if (Site > -0.5 && Gh < 0.0) { mm = (Site < 0.5) ? Mix.x : ((Site < 1.5) ? Mix.y : Mix.z); } return saturate(mm);",
                       unreal.CustomMaterialOutputType.CMOT_FLOAT1, "GlowMixSel",
                       [("Old", mix0_), ("Site", gsite), ("Gh", gh), ("Mix", _mpc_vec(m, mpc, "GlowMix", -3400, 3000))], -2660, 2700)
        c1_ = _lerp(m, ga, gmid, _un(m, unreal.MaterialExpressionSaturate, _mul(m, mix_, _k1(m, 2.0, -2600, 2000), -2560, 2000), -2520, 2000), -2500, 1960)
        gcol = _lerp(m, c1_, gb, _un(m, unreal.MaterialExpressionSaturate, _add(m, _mul(m, mix_, _k1(m, 2.0, -2600, 2080), -2560, 2080), _k1(m, -1.0, -2560, 2140), -2520, 2100), -2480, 2100), -2440, 1900)
        glow_e = _app(m, gcol, gon, -2340, 1960)
        gtip = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2360, parameter_name="GlowTip", default_value=1.0)      # 心臓の光の高さの減り方（大きい = 先が白く残る）
        glow2_e = _app(m, gp, gtip, -3100, 2220)
        hp_ = _ex(m, unreal.MaterialExpressionVectorParameter, -3400, 2700, parameter_name="HeartPos", default_value=unreal.LinearColor(0.0, 0.0, 0.0, 1.0))
        hr_ = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2800, parameter_name="HeartRad", default_value=0.0)
        hpos_e = _app(m, hp_, hr_, -3100, 2740)
    else:
        glow_e = _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 1400, constant=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
        glow2_e = _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 1480, constant=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
        hpos_e = _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 1560, constant=unreal.LinearColor(0.0, 0.0, 0.0, 0.0))
    wires = [("UV0", _uv(m, 0, -1300, -300)), ("UV1", _uv(m, 1, -1300, -200)),
             ("Glow", glow_e), ("Glow2", glow2_e), ("HPos", hpos_e),
             ("CamV", _ex(m, unreal.MaterialExpressionCameraVectorWS, -1300, -100)),
             ("Pw", _ex(m, unreal.MaterialExpressionWorldPosition, -1300, 0)),
             ("CamP", _ex(m, unreal.MaterialExpressionCameraPositionWS, -1300, 100)),
             ("Tab", to),
             ("SunDir", _mpc_vec(m, mpc, "GemSunDir", -1300, 560)), ("SunCol", _mpc_vec(m, mpc, "GemSunCol", -1300, 640)),
             ("Tint", tint),
             ("Par", _mpc_vec(m, mpc, "GemPar", -1300, 720)), ("Par2", _mpc_vec(m, mpc, "GemPar2", -1300, 800)),
             ("Lo", _mpc_vec(m, mpc, "GemLo", -1300, 1040)), ("Lo2", _mpc_vec(m, mpc, "GemLo2", -1300, 1120)), ("Lo3", _mpc_vec(m, mpc, "GemLo3", -1300, 1200)), ("Hi", _mpc_vec(m, mpc, "GemHi", -1300, 1280)),
             ("Cfg", _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 880, constant=unreal.LinearColor(cfg[0], cfg[1], cfg[2], cfg[3]))),
             ("Heart", heart_e if heart_e is not None else _ex(m, unreal.MaterialExpressionConstant4Vector, -1300, 960, constant=unreal.LinearColor(hh, 0.0, 0.0, 0.0)))]
    ins = []
    for nm, _e in wires:
        ci = unreal.CustomInput()
        ci.set_editor_property("input_name", nm)
        ins.append(ci)
    cu.set_editor_property("inputs", ins)
    for nm, e in wires:
        if not mel.connect_material_expressions(e, "", cu, nm):
            raise RuntimeError(f"🔴 結晶 v2 の材 {name}: 入力 {nm} がつながらない")
    _out(_mul(m, cu, _emis_k(m, mpc, -500, 200), -300, 60), unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    _out(_k3(m, GEM_BASE, -300, -300), unreal.MaterialProperty.MP_BASE_COLOR)
    _out(_k1(m, 0.6, -300, -220), unreal.MaterialProperty.MP_ROUGHNESS)
    _out(_k1(m, 0.0, -300, -160), unreal.MaterialProperty.MP_SPECULAR)
    _out(_k1(m, 0.0, -300, -100), unreal.MaterialProperty.MP_METALLIC)
    mel.recompile_material(m)
    eal.save_asset(path)
    unreal.log_warning(f"[CC-KIT] 結晶 v2 の材: {path}（色の番号 {cid}・式 {len(GEM_HLSL)} 文字・入力 {len(wires)}・Cfg {cfg}）")
    return m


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
    mpc = ensure_mpc(emis_k, _moss, js.get("look"))
    make_mark_mat()   # 印の材（xgear.CCKitMark）
    rep["geom_mats"] = make_geom_mats()   # L-A §3: ジオメトリ表示（xgear.CCKitGeom）
    # 制圧の光の状態の材（C-2N-B・確認部屋の見本 xgear.CCMarkState）= 青 / 赤 × 高い印 / 床の線。値 = 設計の STATE_COL・STATE_EK・ZONE_EK（材の表と同じ作法 = 色 × ek × EmisK）
    n_state = 0
    for st, v in (js.get("states") or {}).items():
        for kind, ek in (("MARK", v["mark_ek"]), ("ZONE", v["zone_ek"])):
            make_mat(f"M_CCK_{name}_ST_{st.upper()}_{kind}", {"base": [0.0, 0.0, 0.0], "emis": v["emis"], "ek": ek, "rough": 1.0, "metal": 0.0, "neon": kind == "MARK"}, mpc, line=True)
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
    # 🔴 L-B 段 1（結晶 v2）: 面の式の表（export_ue が書いた CRYSTAB.png）
    c2 = js.get("crystal2") or {}
    gem_tab = None
    if c2.get("file"):
        png = os.path.join(gen, c2["file"])
        assert os.path.exists(png), f"🔴 面の表が無い: {png}（export_ue.py --build を先に）"
        gem_tab, tsz = import_table(png, f"{MESH_ROOT}/{name}/_CRYSTAB")
        assert tsz == (int(c2["w"]), int(c2["rows"])), f"🔴 面の表の大きさ {tsz} ≠ 書き出し ({c2['w']}, {c2['rows']})"
        rep["gem_tab"] = list(tsz)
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
        is_gem2 = bool(c.get("crystal2_of"))
        if cls in ("CRYSTAL", "CORE") or is_gem2:
            # 🔴 C-2N-C: 材が頂点の色（根元 → 先端の段）を読む = 取り込みで色が落ちたら全部の結晶が先端の明るさで光る（黙って違う絵）→ 確かめて止める
            sms_ = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            hv = None
            for fn in ("has_vertex_colors",):
                if hasattr(sms_, fn):
                    hv = bool(getattr(sms_, fn)(m))
            unreal.log_warning(f"[CC-KIT] 頂点の色: {cls} = {'在る ✅' if hv else ('🔴 無い' if hv is False else '確かめる口が無い（StaticMeshEditorSubsystem.has_vertex_colors）')}")
            assert hv is True, f"🔴 {cls} の頂点の色を確かめられない / 取り込まれていない（材の段が効かない）= 確かめられないことも合格にしない（docs/56 類型 D）"
        if (cls in ("CRYSTAL", "CORE") or is_gem2) and int(c.get("uvs") or 0) > 0:
            _uv_setup(m, cls, 2)      # 🔴 C-2N-G: 芯の軸（TEXCOORD_0 / 1）が取り込まれていること（L-B: v2 = (O − 頂点) と表の行）
        if is_gem2:
            assert int(c.get("uvs") or 0) > 0 and gem_tab is not None, f"🔴 {cls}: 面の表か頂点の座標の組が無い（結晶 v2 の材が解けない）"
        if cls == "CRYSTAL":
            mat = make_crystal_mat(f"M_CCK_{name}_{cls}", c, mpc)                       # look 0 = C-2N-C の見え（前）
            make_crystal_mat_a(f"M_CCK_{name}_{cls}_A", c, mpc)                         # look 1 = (a) 不透明のまま偽装（既定）
            make_crystal_mat_b(f"M_CCK_{name}_{cls}_B", c, mpc)                         # look 2 = (b) 半透明
            rep["crystal_id_mats"] = make_depth_id_mats(name, cls, 0.0)                 # look 3 / 4 = 計測
        elif cls == "CORE":
            mat = make_core_mats(name, c, mpc, js.get("states") or {}, js.get("core") or {})
        elif cls == "CRYSTAL2" or (is_gem2 and c.get("slot_on") and int(c.get("crystal2_cid") or 0) == 0):
            mat = make_gem_mat(f"M_CCK_{name}_{cls}", c, mpc, gem_tab, 0)      # 🔴 β F3: 途切れ目の上の結晶（S9_CRYS2）= 群生と同じ色の番号 0（下の `or 2` は 0 を 2 にする = 通さない）
        elif cls == "CORE2":
            mat = make_gem_mat(f"M_CCK_{name}_{cls}", c, mpc, gem_tab, 1, js.get("states") or {}, js.get("core") or {})
        elif is_gem2:
            mat = make_gem_mat(f"M_CCK_{name}_{cls}", c, mpc, gem_tab, int(c.get("crystal2_cid") or 2), js.get("states") or {})      # 標の結晶 = 類の発光の色 / 🔴 C-4H 段 7: 樹（色の番号 5）= 状態の色
        elif c.get("placeholder"):
            mat = make_placeholder_mat(f"M_CCK_{name}_{cls}", c)      # 🔴 C-2P: 仮の形 = 斜めの縞（「仮」と分かる印）
            rep["placeholder_mats"] = rep.get("placeholder_mats", 0) + 1
            if c.get("movable"):
                make_placeholder_mat(f"M_CCK_{name}_{cls}_LOC", c, local=True)   # 🔴 C-4H 段 4: 動く葉の縞を部品の座標で（C++ が xgear.CCBridgeLook 4 で差し替える）
                rep["placeholder_loc_mats"] = rep.get("placeholder_loc_mats", 0) + 1
                if c.get("walk"):
                    # 🔴 C-4H 段 5（Ric 2026-11-18）: 葉の道の面 = 床の材（走る面 ROAD と同じ式・同じ色・部品の座標）。C++ が xgear.CCBridgeLook 8 で差し替える
                    road_c = js["classes"].get("ROAD")
                    assert road_c, f"🔴 {cls}: 床の材の色の元（ROAD の類）が建材に無い"
                    br_ = next((q_ for q_ in ((js.get("ext") or {}).get("bridges") or []) if cls in (q_.get("leaf") or [])), None)
                    # 🔴 β 橋と撮影: _FLR = 前の写し（側と下面は縞）をそのまま残す / _FLS = 側面・端・下面が石の写し（C++ が xgear.CCBridgeLook のビット 16 で差し替える = 既定）。
                    #    名前で分ける = 部品の洗い出し（xgear.CCPartCensus → p_census.py）が「縞の材」を名前で数えられる・口 1 つで前へ戻せる
                    make_leaf_floor_mat(f"M_CCK_{name}_{cls}_FLR", road_c, c, mpc)
                    rep["leaf_floor_mats"] = rep.get("leaf_floor_mats", 0) + 1
                    if br_:
                        make_leaf_floor_mat(f"M_CCK_{name}_{cls}_FLS", road_c, c, mpc, br=br_)
                        rep["leaf_stone_mats"] = rep.get("leaf_stone_mats", 0) + 1
                    unreal.log_warning(f"[CC-KIT] 葉の道の面 = 床の材の写し M_CCK_{name}_{cls}_FLR（ROAD の色・床 v2 の式・部品の座標 = 回る葉に付いて動く・側は縞）+ "
                                       + ("側面と下面が石の写し _FLS（可動橋 %s の葉の向きに沿う）✅" % br_["name"] if br_ else "🔴 石の写し無し（建材に可動橋の行が無い）"))
        elif c.get("neon_ring"):
            mat = make_neon_ring_mat(f"M_CCK_{name}_{cls}", c, mpc)      # 🔴 tune6 段 2: コアを囲む電光の輪の殻（C++ が色と強さを配る・xgear.CCCoreRing）
            rep["neon_ring_mats"] = rep.get("neon_ring_mats", 0) + 1
        elif cls == "WATER":
            mat = make_fall_mat(f"M_CCK_{name}_{cls}")      # 🔴 不具合（C-207「台地の白い面」）: 滝 = 白い無地の板 → 半透明の霞の筋
        else:
            mat = make_mat(f"M_CCK_{name}_{cls}", dict(c, neon=(cls in ("MARK", "MARK2"))), mpc, line=(cls in LB_LINE))
        if cls in RIDGE_SIL_GAIN:
            make_ridge_sil_mat(f"M_CCK_{name}_{cls}_SIL", mpc, {"RIDGE1": "r", "RIDGE1F": "r", "RIDGE2": "g", "RIDGE3": "b"}[cls])      # 🔴 β: 遠景の山の影絵（C++ が xgear.CCBoardV2 のビット 2 で差し替える）
            if cls != "RIDGE1":      # p248b: 遠くへ下げる類（RIDGE1F・RIDGE2・RIDGE3）だけ = 霧を掛けない写し
                make_ridge_silt_mat(f"M_CCK_{name}_{cls}_SILT", mpc, {"RIDGE1F": "r", "RIDGE2": "g", "RIDGE3": "b"}[cls])
            rep["ridge_sil_mats"] = rep.get("ridge_sil_mats", 0) + 1
        if cls == "CLOUD":
            make_cloud_sea_mat(f"M_CCK_{name}_{cls}_SEA", mpc)      # 🔴 β: 外の雲海 = 雲海の式（C++ が xgear.CCBoardV2 のビット 1 で差し替える）
            make_pv_water_mat(f"M_CCK_{name}_PV_WATER")           # 🔴 β: PV 用だけ（盤面のアクタは参照しない）
            make_fall_mat(f"M_CCK_{name}_PV_FALL")
        if cls == "CLOUD":
            make_cloud_lb_mat(f"M_CCK_{name}_{cls}_LB", (js.get("mat_only") or {}).get("MIST") or {}, js.get("mist") or {})      # 🔴 敵対役 1 位: 外の雲海を無灯火へ
        if cls in ("BASE_A", "BASE_B"):
            make_lb_floor_mat(f"M_CCK_{name}_{cls}_LB", c, mpc, keep_hue=True)      # 🔴 批評 1 回目（P）: 拠点の無地の円盤 → 床 v2（チームの色のまま）
        if cls in LB_STONE_CLS:
            make_lb_stone_mat(f"M_CCK_{name}_{cls}_LBS", c, mpc, LB_STONE_CLS[cls])      # 🔴 L-B 段 2（ビット 1024）: C++ が差し替える
            rep["lb_stone_mats"] = rep.get("lb_stone_mats", 0) + 1
        # L-A（docs/80 §7）: 類の材の写し（xgear.LA 4 = 床 / 8 = 材で C++ が差し替える）
        if cls in LA_FLOOR:
            make_la_floor_mat(f"M_CCK_{name}_{cls}_LA", c, mpc)
            rep["la_mats"] = rep.get("la_mats", 0) + 1
            make_lb_floor_mat(f"M_CCK_{name}_{cls}_LB", c, mpc)      # 🔴 L-B ビット 16: 床 v2（C++ が xgear.LB で差し替える・切れば L-A の床）
            rep["lb_floor_mats"] = rep.get("lb_floor_mats", 0) + 1
        elif cls in LA_METAL:
            make_la_metal_mat(f"M_CCK_{name}_{cls}_LA", c, mpc)
            rep["la_mats"] = rep.get("la_mats", 0) + 1
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        a.set_actor_label(f"{PFX}{cls}")
        smc = a.static_mesh_component
        smc.set_static_mesh(m)
        smc.set_mobility(unreal.ComponentMobility.MOVABLE if c.get("movable") else unreal.ComponentMobility.STATIC)      # 🔴 C-2P: 可動橋の葉 = 動かせる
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
        if c.get("crystal2_of"):
            # 🔴 L-B 段 1: 結晶 v2 の見え（xgear.LB のビット 64 / xgear.CCCrystalLook 5 のとき C++ が出し、前の類の見えを隠す。当たりは前の類のまま）
            tags.append(unreal.Name("CCK_CRYS2"))
            if cls == "CRYSTAL2" or c.get("crys2_cluster"):
                tags.append(unreal.Name("CCK_CRYS2_CLUSTER"))      # 群生 = 影を落とすかを C++ が配る（xgear.LBParam GemShadow）
        if c.get("slot_on"):
            # 🔴 β F3: 種類のビットが入のときだけ出す類（途切れ目の上の結晶 v2 = S9_CRYS2）= CCK_PXA + CCK_SLOTBIT（C++ ShowKitActor の結晶 v2 の規則がビットも見る）
            k_on = c["slot_on"]
            b_on = int(js["slot_kinds"][k_on]["bit"])
            tags += [unreal.Name("CCK_PXA"), unreal.Name("CCK_SLOT_" + k_on.upper()), unreal.Name("CCK_SLOTBIT_%d" % b_on),
                     unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))]
            a.set_actor_hidden_in_game((int(js.get("default_mask", 0)) & b_on) == 0)
        if c.get("crystal2_src"):
            tags.append(unreal.Name("CCK_CRYS2SRC"))               # 標の元の類 = 結晶 v2 を出す間は見えを隠す
        if c.get("subtree_tier") is not None:
            tags.append(unreal.Name("CCK_SUBTREE_%d" % int(c["subtree_tier"])))      # 🔴 C-4H 段 7: 樹と襟 = xgear.CCSubTree がその段のときだけ（C++ ShowKitActor）
        if cls in ((js.get("subtree") or {}).get("tier0") or []):
            tags.append(unreal.Name("CCK_SUBTREE_0"))      # 🔴 C-4H 段 7: 前の光の環（レリックのまわり）= 樹を出さないとき（xgear.CCSubTree 0）だけ
        if cls in ((js.get("lb2") or {}).get("x_classes") or {}):
            tags.append(unreal.Name("CCK_LB2X_%d" % int(js["lb2"]["x_classes"][cls])))      # 🔴 L-B 段 2 が置き換える見え（胸壁の箱）= ビットが入のとき隠す（当たりは残る）
        if cls in ((js.get("lb2") or {}).get("on_classes") or {}):
            tags.append(unreal.Name("CCK_LB2_%d" % int(js["lb2"]["on_classes"][cls])))      # 🔴 L-C 段 C: そのビットが入のときだけ出す類（RIDGE1F = 遠い山塊 R1 だけ）
        if c.get("placeholder"):
            tags.append(unreal.Name("CCK_PH"))                      # 🔴 C-2P: 仮の形（xgear.CCKitMark PH で名指しできる）
        if c.get("px_swap"):
            # 🔴 C-4H: この類の箱を資産へ替える種類（類 PIER = 道の橋脚 = s4_cpier）。xgear.CCKitAsset のそのビットが入 = この類（前の見え・網も材も前のまま）を隠し、
            #    資産 + 残りの写し（PXA_<種類>_<類>）を出す / 切 = この類だけ。🔴 C++ は変えない = ShowKitActor の「CCK_PX + CCK_SLOTBIT_<n> = ビットが切のときだけ出す」をそのまま使う
            k_sw = c["px_swap"]
            b_sw = int(js["slot_kinds"][k_sw]["bit"])
            tags += [unreal.Name("CCK_PX"), unreal.Name("CCK_SLOT_" + k_sw.upper()), unreal.Name("CCK_SLOTBIT_%d" % b_sw),
                     unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))]
            a.set_actor_hidden_in_game((int(js.get("default_mask", 0)) & b_sw) != 0)
        if c.get("pxoff"):
            # 🔴 C-4H 段 6: CCK_PXOFF_<ビット> = そのビットが入なら隠す（受けの塔を資産へ替える s6_support が入 = 類 PH_STONE も隠す。当たりは前のまま）
            b_off = [int(js["slot_kinds"][k_]["bit"]) for k_ in c["pxoff"]]
            tags += [unreal.Name("CCK_PXOFF_%d" % b_) for b_ in b_off]
            if any((int(js.get("default_mask", 0)) & b_) != 0 for b_ in b_off):
                a.set_actor_hidden_in_game(True)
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
    # ---- 🔴 β F3（Ric 2026-11-26「梁と新しい繋ぎに当たりを付ける・単純な箱でよい」）: ハローの梁 48 と繋ぎ 8 の箱（tools/c2n/kit/cc_stage9.py）。
    #    既定は当たり無効（C++ ApplyKitAssets が CCK_COLBIT_<ビット> = xgear.CCKitAsset の 2^27 が入のときだけ有効にする）。見えない（梁と繋ぎの資産が見えを持つ）。
    #    🔴 応答 = 機体だけを止める = カメラの柱（XGearCCBoardView の ApplyCamPillars）と同じ作り: 物の種類 Destructible（CC のどの問い合わせにも入っていない）・
    #       全部 Ignore・Pawn だけ Block。監査役（2026-11-26 X-1）: BlockAll から Visibility と Camera だけを外す作り（外環の柵の背の高い箱）は物の種類が WorldStatic のまま =
    #       物の種類で問う弾（XGearCCCombat の LineTraceSingleByObjectType）・サテライトレイの置き場・見通し・着地の指定・照準の点まで箱で止まる（宣言「弾は抜ける」と違った）
    hb = int(js.get("halo_col_bit") or 0)
    for k, f in enumerate(js.get("halo_col") or []):
        zc = (f["z0"] + f["z1"]) / 2
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(f["cx"], f["cy"], zc), unreal.Rotator(roll=0.0, pitch=0.0, yaw=-f["yaw"]))
        a.set_actor_label(f"{PFX}HALOCOL_{k:03d}")
        smc = a.static_mesh_component
        smc.set_static_mesh(cube)
        smc.set_mobility(unreal.ComponentMobility.STATIC)
        a.set_actor_scale3d(unreal.Vector(f["len"], f["thick"], f["z1"] - f["z0"]))
        smc.set_collision_profile_name("Custom")
        smc.set_collision_object_type(unreal.CollisionChannel.ECC_DESTRUCTIBLE)
        smc.set_collision_response_to_all_channels(unreal.CollisionResponseType.ECR_IGNORE)
        smc.set_collision_response_to_channel(unreal.CollisionChannel.ECC_PAWN, unreal.CollisionResponseType.ECR_BLOCK)
        smc.set_collision_enabled(unreal.CollisionEnabled.QUERY_ONLY)
        try_props(smc, [("cast_shadow", False)], "halocol")
        a.set_actor_hidden_in_game(True)
        smc.set_visibility(False)
        a.set_actor_enable_collision((int(js.get("default_mask", 0)) & hb) != 0)
        a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CC_HALOCOL"), unreal.Name("CCK_CLS_HALOCOL"), unreal.Name("CCK_COLBIT_%d" % hb),
                                       unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))]
                              + ([unreal.Name("CCK_HALOCOL_SPAN")] if str(f.get("name", "")).startswith("span") else []))   # C++ の読み戻しの線を引く箱（道の上 = 他の当たりが無い）
    rep["halo_col"] = len(js.get("halo_col") or [])
    unreal.log_warning(f"[CC-HALOCOL] ハローの当たりの箱 {rep['halo_col']}（延ばした梁・ビット {hb}・既定 {'有効' if (int(js.get('default_mask', 0)) & hb) else '無効'}）")
    # ---- 🔴 L-B 段 1: 結晶の根の灯（ビット 64）とコアの染める灯（ビット 32）= 影なしの点光。既定は消灯（C++ が xgear.LB のビットで点ける = 切れば L-B の前 = 点光 0）
    #    根の灯 = 大きさ 6m 以上の群れ・大きい順に 28 個まで・半径 = 大きさ × 2.2・160m より遠くでは描かない / コアの灯 = 軸のまわり 4 個（x・y の軸の上 = 青と赤で対称）
    n_root = n_core = 0
    rl = sorted(((js.get("crystal2") or {}).get("root_lights") or []), key=lambda q: (-q["size"], q["x"], q["y"]))[:LB_ROOT_MAX]
    for k, q in enumerate(rl):
        a = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(q["x"], q["y"], q["z"] + 0.35 * q["size"]), unreal.Rotator(0, 0, 0))
        a.set_actor_label(f"{PFX}LBROOT_{k:02d}")
        lc = a.get_editor_property("point_light_component")
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", LB_ROOT_CD * (q["size"] / 8.0) ** 2),
                       ("light_color", unreal.Color(r=150, g=110, b=255, a=255)), ("attenuation_radius", 2.2 * q["size"] * M2CM), ("source_radius", 30.0),
                       ("cast_shadows", False), ("max_draw_distance", 160.0 * M2CM), ("max_distance_fade_range", 30.0 * M2CM), ("specular_scale", 0.0)], "LBROOT")
        lc.set_visibility(False)
        a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CCK_LB_ROOTLIGHT")])
        n_root += 1
    # ---- 🔴 β 夜 段 2（docs/80 §13.21）: ランタンの実際の点の光 = 途切れ目ごとに道の真上の 1 つ（cc_stage9.lanterns）。影なし・既定は消灯（C++ が夜の係数で点ける）。
    #      残りのランタンは発光の材だけ。印 = CCK_LANTERN_LIGHT + ハローのビット（切れば出ない）
    n_lan = 0
    for k, q in enumerate(js.get("lantern_lights") or []):
        a = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(q["x"], q["y"], q["z"]), unreal.Rotator(0, 0, 0))
        a.set_actor_label(f"{PFX}LANTERNLIGHT_{k:02d}")
        lc = a.get_editor_property("point_light_component")
        lc.set_mobility(unreal.ComponentMobility.MOVABLE)
        try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", LANTERN_CD),
                       ("light_color", unreal.Color(r=255, g=176, b=92, a=255)), ("attenuation_radius", LANTERN_LIGHT_R * M2CM), ("source_radius", 48.0),
                       ("cast_shadows", False), ("max_draw_distance", 240.0 * M2CM), ("max_distance_fade_range", 40.0 * M2CM), ("specular_scale", 0.25)], "LANTERN")
        lc.set_visibility(False)
        a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CCK_LANTERN_LIGHT"), unreal.Name("CCK_SLOTBIT_%d" % int(js.get("halo_col_bit", 0))),
                                       unreal.Name("CCK_DEFMASK_%d" % int(js.get("default_mask", 0)))])
        n_lan += 1
    rep["lantern_lights"] = n_lan
    unreal.log_warning(f"[CC-KIT] ランタンの点の光 {n_lan} 個（{LANTERN_CD:.0f} cd・半径 {LANTERN_LIGHT_R:.0f} m・影なし・既定 = 消灯 = C++ が夜の係数で点ける）")
    co = js.get("core") or {}
    if co:
        zc = float(co.get("z", 0.0)) + 14.0
        for k, (x_, y_) in enumerate(((LB_CORE_R, 0.0), (-LB_CORE_R, 0.0), (0.0, LB_CORE_R), (0.0, -LB_CORE_R))):
            a = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(x_, y_, zc), unreal.Rotator(0, 0, 0))
            a.set_actor_label(f"{PFX}LBCORE_{k}")
            lc = a.get_editor_property("point_light_component")
            lc.set_mobility(unreal.ComponentMobility.MOVABLE)
            try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", LB_CORE_CD), ("attenuation_radius", 75.0 * M2CM), ("source_radius", 200.0),
                           ("cast_shadows", False), ("specular_scale", 0.0)], "LBCORE")
            lc.set_visibility(False)
            a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CCK_LB_CORELIGHT")])
            n_core += 1
    rep["lb_lights"] = [n_root, n_core]
    # ---- 🔴 L-B 段 1 続き: 雲の層 v2（ビット 4）= 霧の面のメッシュを 3 枚重ねる（既定 = 隠す・C++ が xgear.LB のビット 4 で出し、前の霧の面〔−14.05m〕を隠す）
    n_mistlb = 0
    mist_src = None
    for a0 in eas.get_all_level_actors():
        if isinstance(a0, unreal.StaticMeshActor) and any(str(t) == "CCK_SLOT_MIST" for t in a0.tags):
            mist_src = a0
            break
    if mist_src is not None and js.get("mist"):
        sm0 = mist_src.static_mesh_component.static_mesh
        z0 = float(js["mist"].get("z", -14.05))
        c_m = (js.get("mat_only") or {}).get("MIST") or {}
        for k, lay in enumerate(LB_MIST_LAYERS):
            mm = make_mist_lb_mat(f"M_CCK_{name}_MISTLB_{k}", c_m, js["mist"], lay)
            make_mist_sea_mat(f"M_CCK_{name}_MISTSEA_{k}", mpc, js["mist"], lay)      # 🔴 β: 雲海の式の写し（xgear.CCBoardV2 のビット 1）
            a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, (lay["z"] - z0) * M2CM), unreal.Rotator(0, 0, 0))
            a.set_actor_label(f"{PFX}LBMIST_{k}")
            smc = a.static_mesh_component
            smc.set_static_mesh(sm0)
            smc.set_mobility(unreal.ComponentMobility.MOVABLE)
            smc.set_material(0, mm)
            try_props(smc, [("cast_shadow", False), ("affect_distance_field_lighting", False), ("translucency_sort_priority", k + 1)], "LBMIST")
            a.set_actor_enable_collision(False)
            a.set_actor_hidden_in_game(True)
            a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CCK_LB_MIST"), unreal.Name("CCK_LBMISTZ_%d" % int(round(lay["z"] * 100.0))), unreal.Name("CCK_LBMISTK_%d" % k)])
            n_mistlb += 1
    rep["lb_mist"] = n_mistlb
    # ---- 空の層（ビット 8）= 半径 30km の球の内側（既定 = 隠す）
    n_skylb = 0
    sph = eal.load_asset("/Engine/BasicShapes/Sphere")
    if sph is not None:
        sk = make_lb_sky_mat(f"M_CCK_{name}_SKYLB", mpc)
        a = eas.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        a.set_actor_label(f"{PFX}LBSKY")
        a.set_actor_scale3d(unreal.Vector(60000.0, 60000.0, 60000.0))
        smc = a.static_mesh_component
        smc.set_static_mesh(sph)
        smc.set_mobility(unreal.ComponentMobility.MOVABLE)
        smc.set_material(0, sk)
        try_props(smc, [("cast_shadow", False), ("affect_distance_field_lighting", False), ("translucency_sort_priority", -100)], "LBSKY")
        a.set_actor_enable_collision(False)
        a.set_actor_hidden_in_game(True)
        a.set_editor_property("tags", [unreal.Name("CC_KIT"), unreal.Name("CCK_LB_SKY")])
        n_skylb = 1
    rep["lb_sky"] = n_skylb
    unreal.log_warning(f"[CC-KIT] L-B の大気と空: 雲の層 v2 {n_mistlb} 枚（上面 {' / '.join('%.1f' % l['z'] for l in LB_MIST_LAYERS)} m・既定 = 隠す）・空の層の球 {n_skylb}（半径 30km・既定 = 隠す）"
                       + ("" if n_mistlb == len(LB_MIST_LAYERS) else " 🔴 霧の面のアクタ（CCK_SLOT_MIST）が見つからない = 雲の層 v2 を置けなかった"))
    unreal.log_warning(f"[CC-KIT] L-B の灯: 結晶の根 {n_root} 個（候補 {len((js.get('crystal2') or {}).get('root_lights') or [])} 群・上限 {LB_ROOT_MAX}）・コアの染める灯 {n_core} 個（既定 = 消灯・影なし）")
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
                       f"全アクタ {n_all} ｜ XGear* のアクタ 0 体 ✅ ｜ 点光 = L-B の灯だけ（既定 消灯）｜ GameMode = {GM_CLASS}")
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
