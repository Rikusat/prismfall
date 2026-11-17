# -*- coding: utf-8 -*-
"""C-4H 段 5（Ric 2026-11-18 の問い 5 = 推しどおり「葉の道の面を床の材にする（この版で）」）:
18 が走れる葉の類（movable かつ walk = BR_<n>_LEAF）に写し M_CCK_<盤面>_<類>_FLR を作る。
  上を向いた面（部品の座標で法線 z > 0.65）= 床 v2（走る面 ROAD と同じ式 LB_FLOOR_HLSL・同じ色 = LA_FLOOR_HUE × ROAD の輝度・同じ MPC）
  ほかの面（側・桁・底）= 仮の形の縞（部品の座標）= まだ資産の来ていない所は「仮」と分かるまま
  🔴 位置も法線も部品の座標 = 回る葉に付いて動く。葉のアクタは原点・回転なし（倒れた姿）で建つ = 部品の座標 = 倒れた姿の世界の座標
     → 倒れた姿で周りの道（ROAD の床 v2 = 世界の座標の極座標の敷石）と目地がつながる。C++ が xgear.CCBridgeLook ビット 8 で差し替える（p53）"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\18_build_cc_kit.py"
s = io.open(P, encoding="utf-8").read()


def sub(old, new):
    global s
    assert s.count(old) == 1, old[:90]
    s = s.replace(old, new)


FUNC = '''

def make_leaf_floor_mat(name, c_road, c_leaf, mpc):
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
    # 側の縞（部品の座標・仮の形の材と同じ周期 2.4m・暗い帯 = 色 × 0.45）
    d = _op(m, unreal.MaterialExpressionDotProduct, pl, _k3(m, [1.0 / 240.0, 1.0 / 240.0, 1.0 / 240.0], -1400, -560), -1200, -520)
    fr = _un(m, unreal.MaterialExpressionFrac, d, -1050, -520)
    st = _un(m, unreal.MaterialExpressionSaturate,
             _mul(m, _op(m, unreal.MaterialExpressionSubtract, fr, _k1(m, 0.5, -1050, -440), -900, -500), _k1(m, 40.0, -900, -420), -760, -480), -620, -480)
    scol = _lerp(m, _k3(m, sb, -620, -640), _k3(m, [sb[0] * 0.45, sb[1] * 0.45, sb[2] * 0.45], -620, -560), st, -460, -580)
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
'''

sub('''    mel.recompile_material(m)
    eal.save_asset(path)
    return m


# ================================================================ L-B 段 1: 結晶 v2 の材''',
    '''    mel.recompile_material(m)
    eal.save_asset(path)
    return m
''' + FUNC + '''

# ================================================================ L-B 段 1: 結晶 v2 の材''')

sub('''            if c.get("movable"):
                make_placeholder_mat(f"M_CCK_{name}_{cls}_LOC", c, local=True)   # 🔴 C-4H 段 4: 動く葉の縞を部品の座標で（C++ が xgear.CCBridgeLook 4 で差し替える）
                rep["placeholder_loc_mats"] = rep.get("placeholder_loc_mats", 0) + 1
''',
    '''            if c.get("movable"):
                make_placeholder_mat(f"M_CCK_{name}_{cls}_LOC", c, local=True)   # 🔴 C-4H 段 4: 動く葉の縞を部品の座標で（C++ が xgear.CCBridgeLook 4 で差し替える）
                rep["placeholder_loc_mats"] = rep.get("placeholder_loc_mats", 0) + 1
                if c.get("walk"):
                    # 🔴 C-4H 段 5（Ric 2026-11-18）: 葉の道の面 = 床の材（走る面 ROAD と同じ式・同じ色・部品の座標）。C++ が xgear.CCBridgeLook 8 で差し替える
                    road_c = js["classes"].get("ROAD")
                    assert road_c, f"🔴 {cls}: 床の材の色の元（ROAD の類）が建材に無い"
                    make_leaf_floor_mat(f"M_CCK_{name}_{cls}_FLR", road_c, c, mpc)
                    rep["leaf_floor_mats"] = rep.get("leaf_floor_mats", 0) + 1
                    unreal.log_warning(f"[CC-KIT] 葉の道の面 = 床の材の写し M_CCK_{name}_{cls}_FLR（ROAD の色・床 v2 の式・部品の座標 = 回る葉に付いて動く・側は縞）")
''')
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
