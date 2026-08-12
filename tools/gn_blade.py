"""
PRISMFALL A-1 — GN_Blade_Parametric ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/gn_blade.py

単一の Geometry Nodes ツリーで 36 形状すべてを生成する。
仕様: docs/05_BlenderAssetSpec.md A-1 / docs/00_ArtDirection.md §5b-1.2

  Length    L1=0.15 / L2=0.225 / L3=0.30 / L4=0.40 [m]  露出長(ソケット→先端)
  Thickness T1=0.02 / T2=0.04  / T3=0.06            [m]  Z方向の厚み
  Facets    F1=4    / F2=6     / F3=8               断面の面数(無次元)
  W_root = 0.45 * Length   根元幅
  原点 = 根元(ソケット接続面) / +Y が外向き

ツリー構造:
    Curve Line(0 → +Y*Length) → Resample(Segments+1)
      → Curve to Mesh(Profile = N-gon Circle, Scale = テーパー場, Fill Caps)
      → Transform(X=W_root/2, Z=Thickness/2)   ← 断面を「平たいブレード」に潰す
      → Merge by Distance(先端の頂点を1点に集約) → Flat Shading → Set Material
    テーパー場: (1 - splineFactor) ^ TaperExp     TaperExp<1 で先端側が痩せる紡錘形

このスクリプトは**冪等**。実行するたびにツリーを作り直す。
"""

import bpy

TREE_NAME = "GN_Blade_Parametric"
MAT_NAME = "BLADE_CRYSTAL"          # スロット名のみ(中身は UE / CLAUDE.md §5)
PREVIEW_COLLECTION = "PF_BLADE_PREVIEW"

# docs/00 §5b-1.2 の確定値（v0.8.1 再較正: 全幅 = √3·R_tip であって 2·R_tip ではない）
L = {"L1": 0.20, "L2": 0.30, "L3": 0.40, "L4": 0.55}
T = {"T1": 0.02, "T2": 0.04, "T3": 0.06}
F = {"F1": 4, "F2": 6, "F3": 8}

W_ROOT_RATIO = 0.45      # W_root = 0.45 * Length
TAPER_EXP = 0.75         # 肩→先端のテーパー指数(1.0=直線的, <1=ふくらんで尖る)
SHOULDER_POS = 0.35      # 肩の位置(0=根元, 1=先端)
SHOULDER_WIDTH = 1.30    # 肩での幅倍率(W_root 比)。根元は肩の 77% = モデルシートの菱形に対応
SEGMENTS = 10            # 長さ方向の分割数(肩の折れを解像するため 8 → 10)
MERGE_DIST = 0.0005      # 先端頂点の集約距離


# --------------------------------------------------------------------------- #
# ノードツリー構築
# --------------------------------------------------------------------------- #

def _clear(name):
    ng = bpy.data.node_groups.get(name)
    if ng:
        bpy.data.node_groups.remove(ng)


def _material():
    mat = bpy.data.materials.get(MAT_NAME)
    if mat is None:
        mat = bpy.data.materials.new(MAT_NAME)   # 中身は作らない。スロット名だけ
    return mat


def build_tree():
    _clear(TREE_NAME)
    ng = bpy.data.node_groups.new(TREE_NAME, "GeometryNodeTree")
    itf, nodes, links = ng.interface, ng.nodes, ng.links

    itf.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def fin(name, default, lo, hi):
        s = itf.new_socket(name=name, in_out="INPUT", socket_type="NodeSocketFloat")
        s.default_value, s.min_value, s.max_value = default, lo, hi
        return s

    def iin(name, default, lo, hi):
        s = itf.new_socket(name=name, in_out="INPUT", socket_type="NodeSocketInt")
        s.default_value, s.min_value, s.max_value = default, lo, hi
        return s

    fin("Length", L["L3"], 0.01, 2.0)
    fin("Thickness", T["T2"], 0.001, 0.5)
    iin("Facets", F["F2"], 3, 16)
    # 0.0 = 肩なし（v0.7.1 初版の単調テーパー (1-t)^Exp に厳密一致する参照形状）
    fin("Shoulder Pos", SHOULDER_POS, 0.0, 0.90)
    # 下限 1.0 は不変条件の担保: SW<1 だと min() 合成が壊れ、根元→肩が「維持〜微増」でなくなる
    fin("Shoulder Width", SHOULDER_WIDTH, 1.0, 1.6)
    fin("Taper Exp", TAPER_EXP, 0.1, 4.0)
    iin("Segments", SEGMENTS, 2, 64)

    gin = nodes.new("NodeGroupInput");  gin.location = (-1220, 0)
    gout = nodes.new("NodeGroupOutput"); gout.location = (1580, 180)

    def n(t, loc):
        node = nodes.new(t)
        node.location = loc
        return node

    def math(op, loc, a=None, b=None):
        m = n("ShaderNodeMath", loc)
        m.operation = op
        if a is not None:
            m.inputs[0].default_value = a
        if b is not None:
            m.inputs[1].default_value = b
        return m

    # --- 芯線: (0,0,0) → (0, Length, 0)。原点は根元、+Y が外向き
    end_v = n("ShaderNodeCombineXYZ", (-1000, 320))
    links.new(gin.outputs["Length"], end_v.inputs["Y"])

    line = n("GeometryNodeCurvePrimitiveLine", (-840, 320))
    links.new(end_v.outputs["Vector"], line.inputs["End"])

    seg_plus = math("ADD", (-1000, 180), b=1.0)     # Resample は「点数」なので +1
    links.new(gin.outputs["Segments"], seg_plus.inputs[0])

    resample = n("GeometryNodeResampleCurve", (-660, 320))
    resample.inputs["Mode"].default_value = "Count"   # 5.1: mode は property から MENU ソケットへ移行
    links.new(line.outputs["Curve"], resample.inputs["Curve"])
    links.new(seg_plus.outputs["Value"], resample.inputs["Count"])

    # --- テーパー場（肩を経由する2段プロファイル）
    #
    #   w(t) = 根元1.0 →(肩 P)→ SW →(先端)→ 0
    #     seg1  w1 = 1 + (SW-1) * min(t/P, 1)                根元→肩: 維持〜微増
    #     seg2  w2 = SW * clamp(1 - (t-P)/(1-P), 0, 1)^Exp   肩→先端: 加速して尖る
    #     w  = min(w1, w2)      … t<P では w1、t>P では w2 が選ばれる（分岐ノード不要）
    #     wn = w / max(SW, 1)   … 最大幅を必ず 1.0 に正規化 ⇒ bbox が仕様値のまま
    #
    #   P → 0 の極限で wn = (1-t)^Exp となり、肩なし（v0.7.1 初版）の形状に一致する。
    spar = n("GeometryNodeSplineParameter", (-820, -140))
    t_out = spar.outputs["Factor"]

    # 肩位置をリング(Resample の分割点)へスナップする。
    #   理由: 肩のピーク値 SW は t=P ちょうどでしか出ない。P がリング間に落ちると
    #   最大幅がサンプリングされず、正規化後の bbox が仕様を下回る(SW=1.15 で -1.9%)。
    #   スナップすればピークが必ず頂点リング上に乗り、bbox が厳密に一致する。
    #   副次効果として肩の折れが1リングに集中し、稜線がくっきり出る(結晶らしさ)。
    #     P_eff = clamp(round(P * Segments), 1, Segments-1) / Segments
    sp_scaled = math("MULTIPLY", (-1060, -420))
    links.new(gin.outputs["Shoulder Pos"], sp_scaled.inputs[0])
    links.new(gin.outputs["Segments"], sp_scaled.inputs[1])
    sp_round = math("ROUND", (-920, -420))
    links.new(sp_scaled.outputs["Value"], sp_round.inputs[0])
    sp_lo = math("MAXIMUM", (-780, -420), b=0.0)   # 0 リング = 肩なし を許す
    links.new(sp_round.outputs["Value"], sp_lo.inputs[0])
    seg_minus = math("SUBTRACT", (-920, -540), b=1.0)
    links.new(gin.outputs["Segments"], seg_minus.inputs[0])
    sp_hi = math("MINIMUM", (-640, -420))
    links.new(sp_lo.outputs["Value"], sp_hi.inputs[0])
    links.new(seg_minus.outputs["Value"], sp_hi.inputs[1])
    p_eff_node = math("DIVIDE", (-500, -420))
    links.new(sp_hi.outputs["Value"], p_eff_node.inputs[0])
    links.new(gin.outputs["Segments"], p_eff_node.inputs[1])
    p_eff = p_eff_node.outputs["Value"]

    # seg1: 根元 → 肩
    u1 = math("DIVIDE", (-660, -60))
    links.new(t_out, u1.inputs[0])
    links.new(p_eff, u1.inputs[1])
    u1c = math("MINIMUM", (-520, -60), b=1.0)
    links.new(u1.outputs["Value"], u1c.inputs[0])
    sw_m1 = math("SUBTRACT", (-660, 60), b=1.0)
    links.new(gin.outputs["Shoulder Width"], sw_m1.inputs[0])
    grow = math("MULTIPLY", (-380, -60))
    links.new(u1c.outputs["Value"], grow.inputs[0])
    links.new(sw_m1.outputs["Value"], grow.inputs[1])
    w1 = math("ADD", (-240, -60), b=1.0)
    links.new(grow.outputs["Value"], w1.inputs[0])

    # seg2: 肩 → 先端
    t_minus_p = math("SUBTRACT", (-360, -220))
    links.new(t_out, t_minus_p.inputs[0])
    links.new(p_eff, t_minus_p.inputs[1])
    one_minus_p = math("SUBTRACT", (-360, -330), a=1.0)
    links.new(p_eff, one_minus_p.inputs[1])
    u2 = math("DIVIDE", (-220, -220))
    links.new(t_minus_p.outputs["Value"], u2.inputs[0])
    links.new(one_minus_p.outputs["Value"], u2.inputs[1])
    r = math("SUBTRACT", (-80, -220), a=1.0)
    links.new(u2.outputs["Value"], r.inputs[1])
    rc_hi = math("MINIMUM", (60, -220), b=1.0)
    links.new(r.outputs["Value"], rc_hi.inputs[0])
    rc = math("MAXIMUM", (180, -220), b=0.0)
    links.new(rc_hi.outputs["Value"], rc.inputs[0])
    tip = math("POWER", (300, -220))
    links.new(rc.outputs["Value"], tip.inputs[0])
    links.new(gin.outputs["Taper Exp"], tip.inputs[1])
    w2 = math("MULTIPLY", (440, -220))
    links.new(tip.outputs["Value"], w2.inputs[0])
    links.new(gin.outputs["Shoulder Width"], w2.inputs[1])

    # 合成 + 正規化（最大幅を 1.0 に固定 = bbox 不変条件）
    #   w の最大値は  肩あり(P_eff>0): w(P_eff) = SW
    #                 肩なし(P_eff=0): min(1, SW) = 1
    #   ⇒ nrm = 1 + (SW-1) * gate,  gate = min(リング数, 1) ∈ {0, 1}
    #   （SW で一律に割ると肩なし時に bbox が 1/SW に縮む。分岐なしで両対応させる）
    w = math("MINIMUM", (580, -120))
    links.new(w1.outputs["Value"], w.inputs[0])
    links.new(w2.outputs["Value"], w.inputs[1])
    gate = math("MINIMUM", (-640, -560), b=1.0)
    links.new(sp_hi.outputs["Value"], gate.inputs[0])
    nrm_mul = math("MULTIPLY", (440, -20))
    links.new(sw_m1.outputs["Value"], nrm_mul.inputs[0])
    links.new(gate.outputs["Value"], nrm_mul.inputs[1])
    nrm = math("ADD", (580, -20), b=1.0)
    links.new(nrm_mul.outputs["Value"], nrm.inputs[0])
    taper = math("DIVIDE", (720, -120))
    links.new(w.outputs["Value"], taper.inputs[0])
    links.new(nrm.outputs["Value"], taper.inputs[1])

    # --- 断面: 半径1の N 角形(Facets が面数を決める)
    circle = n("GeometryNodeCurvePrimitiveCircle", (400, 320))
    circle.mode = "RADIUS"
    circle.inputs["Radius"].default_value = 1.0
    links.new(gin.outputs["Facets"], circle.inputs["Resolution"])

    ctm = n("GeometryNodeCurveToMesh", (580, 180))
    ctm.inputs["Fill Caps"].default_value = True
    links.new(resample.outputs["Curve"], ctm.inputs["Curve"])
    links.new(circle.outputs["Curve"], ctm.inputs["Profile Curve"])
    links.new(taper.outputs["Value"], ctm.inputs["Scale"])

    # --- 断面を平たく潰す: X = W_root/2 (= 0.225*L) / Z = Thickness/2
    half_w = math("MULTIPLY", (400, -420), b=W_ROOT_RATIO * 0.5)
    links.new(gin.outputs["Length"], half_w.inputs[0])
    half_t_raw = math("MULTIPLY", (400, -540), b=0.5)
    links.new(gin.outputs["Thickness"], half_t_raw.inputs[0])

    # N角形の頂点は角度 2πk/N に置かれる。X 方向は必ず頂点(角度0)が来るので
    # 半径=半幅だが、Z 方向は N が4の倍数でないと頂点が真上に来ず内接になる
    # (N=6 → 0.866倍)。Thickness は durability_base に直結する実寸なので、
    # 「Z方向の最大 |sin|」で割り戻して**外接**させ、バウンディングボックスを仕様に一致させる。
    #     zfix = sin( 2π * round(N/4) / N )      N=4,8 → 1.0 ／ N=6 → 0.866
    quarter = math("DIVIDE", (-240, -760), b=4.0)
    links.new(gin.outputs["Facets"], quarter.inputs[0])
    kr = math("ROUND", (-100, -760))
    links.new(quarter.outputs["Value"], kr.inputs[0])
    kfrac = math("DIVIDE", (40, -760))
    links.new(kr.outputs["Value"], kfrac.inputs[0])
    links.new(gin.outputs["Facets"], kfrac.inputs[1])
    ang = math("MULTIPLY", (180, -760), b=6.283185307179586)
    links.new(kfrac.outputs["Value"], ang.inputs[0])
    zfix = math("SINE", (320, -760))
    links.new(ang.outputs["Value"], zfix.inputs[0])

    half_t = math("DIVIDE", (560, -560))
    links.new(half_t_raw.outputs["Value"], half_t.inputs[0])
    links.new(zfix.outputs["Value"], half_t.inputs[1])

    scale_v = n("ShaderNodeCombineXYZ", (720, -460))
    scale_v.inputs["Y"].default_value = 1.0
    links.new(half_w.outputs["Value"], scale_v.inputs["X"])
    links.new(half_t.outputs["Value"], scale_v.inputs["Z"])

    xform = n("GeometryNodeTransform", (900, 180))
    links.new(ctm.outputs["Mesh"], xform.inputs["Geometry"])
    links.new(scale_v.outputs["Vector"], xform.inputs["Scale"])

    # --- 先端の同一点を1頂点に集約(鋭い頂点を作る)
    merge = n("GeometryNodeMergeByDistance", (1080, 180))
    merge.inputs["Mode"].default_value = "All"
    merge.inputs["Distance"].default_value = MERGE_DIST
    links.new(xform.outputs["Geometry"], merge.inputs["Geometry"])

    # --- ガラス/結晶なのでフラットシェーディング(面の切り替わりを見せる = 破砕映え)
    flat = n("GeometryNodeSetShadeSmooth", (1240, 180))
    flat.inputs["Shade Smooth"].default_value = False
    links.new(merge.outputs["Geometry"], flat.inputs["Mesh"])

    setmat = n("GeometryNodeSetMaterial", (1400, 180))
    setmat.inputs["Material"].default_value = _material()
    links.new(flat.outputs["Mesh"], setmat.inputs["Geometry"])
    links.new(setmat.outputs["Geometry"], gout.inputs[0])

    return ng


def socket_ids(ng):
    """インターフェース名 → modifier キー(Socket_N)。"""
    out = {}
    for item in ng.interface.items_tree:
        if getattr(item, "item_type", "") == "SOCKET" and item.in_out == "INPUT":
            out[item.name] = item.identifier
    return out


# --------------------------------------------------------------------------- #
# ブレード生成
# --------------------------------------------------------------------------- #

def _collection():
    col = bpy.data.collections.get(PREVIEW_COLLECTION)
    if col is None:
        col = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(col)
    return col


def apply_params(mod, ids, lk, tk, fk, shoulder_pos=None, shoulder_width=None):
    mod[ids["Length"]] = L[lk]
    mod[ids["Thickness"]] = T[tk]
    mod[ids["Facets"]] = F[fk]
    mod[ids["Shoulder Pos"]] = SHOULDER_POS if shoulder_pos is None else shoulder_pos
    mod[ids["Shoulder Width"]] = SHOULDER_WIDTH if shoulder_width is None else shoulder_width
    mod[ids["Taper Exp"]] = TAPER_EXP
    mod[ids["Segments"]] = SEGMENTS


def make_blade(ng, ids, lk, tk, fk, location=(0, 0, 0), name=None, **kw):
    key = name or "BLADE_%s_%s_%s" % (lk, tk, fk)
    old = bpy.data.objects.get(key)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    obj = bpy.data.objects.new(key, bpy.data.meshes.new(key))
    _collection().objects.link(obj)
    obj.location = location

    mod = obj.modifiers.new(name="GN_Blade", type="NODES")
    mod.node_group = ng
    apply_params(mod, ids, lk, tk, fk, **kw)
    return obj, key


def measure(obj):
    """GN 適用後の実測値を返す(仕様との突き合わせ用)。"""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        if not me.vertices:
            return {"error": "empty mesh"}
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        return {
            "verts": len(me.vertices),
            "faces": len(me.polygons),
            "tris": sum(max(0, len(p.vertices) - 2) for p in me.polygons),
            "width_x_m": round(max(xs) - min(xs), 5),
            "length_y_m": round(max(ys) - min(ys), 5),
            "thick_z_m": round(max(zs) - min(zs), 5),
            "root_y_m": round(min(ys), 5),
            "material_slots": [m.name if m else None for m in ev.data.materials],
        }
    finally:
        ev.to_mesh_clear()


# --------------------------------------------------------------------------- #

ng = build_tree()
ids = socket_ids(ng)

def check(m, lk, tk, fk):
    m["expected"] = {
        "length_y_m": L[lk],
        "thick_z_m": T[tk],
        "width_x_m": round(W_ROOT_RATIO * L[lk], 5),
        "facets": F[fk],
    }
    m["match"] = (
        abs(m.get("length_y_m", -1) - L[lk]) < 1e-4
        and abs(m.get("thick_z_m", -1) - T[tk]) < 1e-4
        and abs(m.get("width_x_m", -1) - W_ROOT_RATIO * L[lk]) < 1e-4
    )
    return m


# --- 代表3形状(KICKOFF【2】): 最小 / 中庸 / 最大 ── オブジェクトとして残す
SAMPLES = [("L1", "T1", "F1"), ("L3", "T2", "F2"), ("L4", "T3", "F3")]
report = {}
for i, (lk, tk, fk) in enumerate(SAMPLES):
    obj, key = make_blade(ng, ids, lk, tk, fk, location=(i * 0.25, 0, 0))
    report[key] = check(measure(obj), lk, tk, fk)

# --- 全36形状の寸法検証（オブジェクトは残さない = 量産はツリー承認後）
probe = bpy.data.objects.new("__pf_probe", bpy.data.meshes.new("__pf_probe"))
bpy.context.scene.collection.objects.link(probe)
pmod = probe.modifiers.new(name="GN_Blade", type="NODES")
pmod.node_group = ng

failures, tri_min, tri_max, total_tris = [], 10 ** 9, 0, 0
for lk in sorted(L):
    for tk in sorted(T):
        for fk in sorted(F):
            apply_params(pmod, ids, lk, tk, fk)
            probe.update_tag()
            m = check(measure(probe), lk, tk, fk)
            if not m["match"]:
                failures.append({"key": "BLADE_%s_%s_%s" % (lk, tk, fk),
                                 "got": [m["width_x_m"], m["length_y_m"], m["thick_z_m"]],
                                 "want": m["expected"]})
            tri_min = min(tri_min, m["tris"])
            tri_max = max(tri_max, m["tris"])
            total_tris += m["tris"]

# --- 不変条件の追加検証: 肩パラメータを振っても bbox が動かないこと
sweep = []
for sp, sw in [(0.0, 1.0), (0.0, 1.30), (0.10, 1.0), (0.20, 1.0), (0.30, 1.0),
               (0.35, 1.0), (0.50, 1.0), (0.35, 1.15), (0.35, 1.30),
               (0.35, 1.60), (0.50, 1.30), (0.90, 1.0)]:
    apply_params(pmod, ids, "L3", "T2", "F2", shoulder_pos=sp, shoulder_width=sw)
    probe.update_tag()
    m = check(measure(probe), "L3", "T2", "F2")
    sweep.append({"shoulder_pos": sp,
                  "shoulder_pos_effective": max(0, min(SEGMENTS - 1, round(sp * SEGMENTS))) / SEGMENTS,
                  "shoulder_width": sw,
                  "bbox": [m["width_x_m"], m["length_y_m"], m["thick_z_m"]],
                  "tris": m["tris"], "bbox_ok": m["match"]})

bpy.data.objects.remove(probe, do_unlink=True)

result = {
    "tree": ng.name,
    "inputs": list(ids.keys()),
    "defaults": {"shoulder_pos": SHOULDER_POS, "shoulder_width": SHOULDER_WIDTH,
                 "taper_exp": TAPER_EXP, "segments": SEGMENTS},
    "preview_samples": report,
    "validation_36": {
        "checked": 36,
        "failures": failures,
        "all_match": not failures,
        "tris_min": tri_min,
        "tris_max": tri_max,
        "tris_total_if_all_36": total_tris,
    },
    "shoulder_sweep_bbox_invariance": {
        "all_ok": all(s["bbox_ok"] for s in sweep),
        "rows": sweep,
    },
}
