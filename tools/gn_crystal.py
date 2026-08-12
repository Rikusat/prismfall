"""
PRISMFALL A-3 — GN_Crystal_Cluster ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/gn_crystal.py

仕様: docs/05_BlenderAssetSpec.md A-3 / 参照 concept/ref/ref_crystal.jpg
出力対象: CRYS_S / CRYS_M / CRYS_L（予算 1,500 tris）

■ 形状方針（ref_crystal.jpg 準拠）
  中心から**放射状に結晶が突き出す群生**。密な小結晶＋数本の長いスパイク。
  母数メッシュ（小球）の面に点を撒き、法線方向へ結晶プリズムをインスタンス化する。

      IcoSphere → Distribute Points on Faces → Instance on Points（Rotation 出力で法線整列）
        ├ 小結晶レイヤー（密・短い）
        └ ヒーロースパイクレイヤー（疎・長い）  ← 参照画像の「突き出す長い結晶」
      → Realize → フラットシェード → Set Material

■ スケールが線形であること（重要）
  すべての寸法を `Size` に比例させてある。したがって
  **Size=1 で1回測れば、目標高さ / 実測高さ で正確な Size が一意に決まる**。
  ビルダーはこれを2パスで自動化する（当て推量で数値を置かない）。

■ マテリアル
  Blender は形のみ。スロット名 `CRYSTAL_NODE` を1枠切るだけ（中身は UE）。
"""

import bpy

TREE = "GN_Crystal_Cluster"
MAT = "CRYSTAL_NODE"
PREVIEW_COLLECTION = "PF_CRYSTAL_PREVIEW"
BUDGET_TRIS = 1500

# 目標の全高[m]（ゲームプレイ由来 / docs/05 A-3.1 に根拠を記載）
TARGETS = {"CRYS_S": 0.30, "CRYS_M": 0.60, "CRYS_L": 1.20}
# サイズごとの密度。Size で正規化済みなので**そのまま本数の指標**になる
# （母数球の表面積 ≈ 0.503 m² @Size=1 なので、おおよそ density×0.5 本）
DENSITY = {"CRYS_S": 250.0, "CRYS_M": 290.0, "CRYS_L": 330.0}
HERO_DENSITY = {"CRYS_S": 11.0, "CRYS_M": 14.0, "CRYS_L": 18.0}


def _clear(name):
    ng = bpy.data.node_groups.get(name)
    if ng:
        bpy.data.node_groups.remove(ng)


def build_tree():
    _clear(TREE)
    ng = bpy.data.node_groups.new(TREE, "GeometryNodeTree")
    itf, nodes, links = ng.interface, ng.nodes, ng.links
    itf.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")

    def fin(name, d, lo, hi):
        s = itf.new_socket(name=name, in_out="INPUT", socket_type="NodeSocketFloat")
        s.default_value, s.min_value, s.max_value = d, lo, hi
        return s

    def iin(name, d, lo, hi):
        s = itf.new_socket(name=name, in_out="INPUT", socket_type="NodeSocketInt")
        s.default_value, s.min_value, s.max_value = d, lo, hi
        return s

    fin("Size", 1.0, 0.01, 10.0)
    fin("Density", 60.0, 1.0, 400.0)
    fin("Hero Density", 9.0, 0.0, 100.0)
    fin("Z Offset", 0.0, -100.0, 100.0)     # 底面を z=0 に合わせる（2パス目で解く）
    iin("Seed", 7, 0, 9999)

    gin = nodes.new("NodeGroupInput");  gin.location = (-1300, 0)
    gout = nodes.new("NodeGroupOutput"); gout.location = (900, 0)

    def n(t, loc):
        x = nodes.new(t)
        x.location = loc
        return x

    def math(op, loc, a=None, b=None):
        m = n("ShaderNodeMath", loc)
        m.operation = op
        if a is not None:
            m.inputs[0].default_value = a
        if b is not None:
            m.inputs[1].default_value = b
        return m

    def scaled(k, loc):
        """Size * k を返す（すべての寸法をこれで作る = スケールが線形になる）"""
        m = math("MULTIPLY", loc, b=k)
        links.new(gin.outputs["Size"], m.inputs[0])
        return m

    # --- 母数メッシュ: 小球（中心の塊。ほぼ結晶に埋もれる）
    r_base = scaled(0.20, (-1100, 260))
    ico = n("GeometryNodeMeshIcoSphere", (-930, 300))
    ico.inputs["Subdivisions"].default_value = 1
    links.new(r_base.outputs["Value"], ico.inputs["Radius"])

    # ⚠ Distribute の Density は「面積あたりの点数」なので、Size を変えると**本数が変わる**。
    #    それだと形状が Size に対して線形でなくなり、2パス正規化が成立しない。
    #    Density / Size^2 を渡して**本数を Size によらず一定**にする。
    size_sq = math("MULTIPLY", (-1100, 60))
    links.new(gin.outputs["Size"], size_sq.inputs[0])
    links.new(gin.outputs["Size"], size_sq.inputs[1])

    def dens(src, loc):
        m = math("DIVIDE", loc)
        links.new(src, m.inputs[0])
        links.new(size_sq.outputs["Value"], m.inputs[1])
        return m.outputs["Value"]

    # --- 結晶プリズム（インスタンス素体）: 6角の先細り = 低ポリ多面体
    def prism(rk, dk, loc):
        c = n("GeometryNodeMeshCone", loc)
        c.inputs["Vertices"].default_value = 6
        c.inputs["Radius Top"].default_value = 0.0
        rr = scaled(rk, (loc[0] - 190, loc[1] - 150))
        dd = scaled(dk, (loc[0] - 190, loc[1] - 260))
        links.new(rr.outputs["Value"], c.inputs["Radius Bottom"])
        links.new(dd.outputs["Value"], c.inputs["Depth"])
        # 根元が母数メッシュに深く刺さるよう +Z へずらす（浅いと中心が空洞に見える）
        off = math("MULTIPLY", (loc[0] + 160, loc[1] - 210), b=0.30)
        links.new(dd.outputs["Value"], off.inputs[0])
        vec = n("ShaderNodeCombineXYZ", (loc[0] + 310, loc[1] - 210))
        links.new(off.outputs["Value"], vec.inputs["Z"])
        tr = n("GeometryNodeTransform", (loc[0] + 460, loc[1]))
        links.new(c.outputs["Mesh"], tr.inputs["Geometry"])
        links.new(vec.outputs["Vector"], tr.inputs["Translation"])
        return tr

    # 参照画像は「針」ではなく**太い柱状結晶が密に重なった塊**。
    # small は 長さ:幅 ≈ 1.5:1 のずんぐり型を**密に重ねて**塊を作り、
    # hero だけ細長い突出スパイクにして参照画像の「突き出す結晶」を再現する。
    small = prism(0.110, 0.32, (-930, -120))
    hero = prism(0.070, 0.78, (-930, -560))

    # --- レイヤー: 点を撒く → 法線方向へインスタンス化
    # ⚠ **地面に置く拾得物なので、下向きの結晶は無駄**（床に埋まる）。
    #    母数球の上半分だけに点を撒き、上へ盛り上がる塊にする。
    #    全方位に撒くと「ウニ」に見え、参照画像の結晶塊にならない。
    nrm = n("GeometryNodeInputNormal", (-1100, -760))
    sep = n("ShaderNodeSeparateXYZ", (-950, -760))
    links.new(nrm.outputs["Normal"], sep.inputs["Vector"])
    up_sel = math("GREATER_THAN", (-800, -760), b=-0.25)
    links.new(sep.outputs["Z"], up_sel.inputs[0])

    def layer(density_socket, inst, seed_offset, sc_min, sc_max, loc):
        dist = n("GeometryNodeDistributePointsOnFaces", loc)
        dist.distribute_method = "RANDOM"
        links.new(ico.outputs["Mesh"], dist.inputs["Mesh"])
        links.new(up_sel.outputs["Value"], dist.inputs["Selection"])
        links.new(density_socket, dist.inputs["Density"])
        sd = math("ADD", (loc[0] - 170, loc[1] - 200), b=float(seed_offset))
        links.new(gin.outputs["Seed"], sd.inputs[0])
        links.new(sd.outputs["Value"], dist.inputs["Seed"])

        rnd = n("FunctionNodeRandomValue", (loc[0] + 180, loc[1] - 240))
        rnd.data_type = "FLOAT_VECTOR"
        rnd.inputs[0].default_value = sc_min
        rnd.inputs[1].default_value = sc_max
        links.new(sd.outputs["Value"], rnd.inputs["Seed"])

        iop = n("GeometryNodeInstanceOnPoints", (loc[0] + 380, loc[1]))
        links.new(dist.outputs["Points"], iop.inputs["Points"])
        links.new(inst.outputs["Geometry"], iop.inputs["Instance"])
        # Distribute の Rotation 出力が法線整列済み = そのまま使える
        links.new(dist.outputs["Rotation"], iop.inputs["Rotation"])
        links.new(rnd.outputs[0], iop.inputs["Scale"])
        return iop

    l_small = layer(dens(gin.outputs["Density"], (-560, 120)), small, 0,
                    (0.55, 0.55, 0.45), (1.15, 1.15, 1.75), (-330, 120))
    l_hero = layer(dens(gin.outputs["Hero Density"], (-560, -400)), hero, 137,
                   (0.55, 0.55, 0.60), (1.05, 1.05, 1.45), (-330, -400))

    join = n("GeometryNodeJoinGeometry", (260, 0))
    for src in (l_hero.outputs["Instances"], l_small.outputs["Instances"], ico.outputs["Mesh"]):
        links.new(src, join.inputs["Geometry"])

    real = n("GeometryNodeRealizeInstances", (420, 0))
    links.new(join.outputs["Geometry"], real.inputs["Geometry"])

    # 底面を z=0 に持ち上げる（地面配置が座標そのままで済む）
    zv = n("ShaderNodeCombineXYZ", (420, -230))
    links.new(gin.outputs["Z Offset"], zv.inputs["Z"])
    shift = n("GeometryNodeTransform", (570, -80))
    links.new(real.outputs["Geometry"], shift.inputs["Geometry"])
    links.new(zv.outputs["Vector"], shift.inputs["Translation"])

    flat = n("GeometryNodeSetShadeSmooth", (720, 0))
    flat.inputs["Shade Smooth"].default_value = False
    links.new(shift.outputs["Geometry"], flat.inputs["Mesh"])

    mat = bpy.data.materials.get(MAT) or bpy.data.materials.new(MAT)
    setmat = n("GeometryNodeSetMaterial", (880, 0))
    setmat.inputs["Material"].default_value = mat
    links.new(flat.outputs["Mesh"], setmat.inputs["Geometry"])
    links.new(setmat.outputs["Geometry"], gout.inputs[0])
    return ng


def socket_ids(ng):
    return {i.name: i.identifier for i in ng.interface.items_tree
            if getattr(i, "item_type", "") == "SOCKET" and i.in_out == "INPUT"}


def _collection():
    c = bpy.data.collections.get(PREVIEW_COLLECTION)
    if c is None:
        c = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def measure(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        if not me.vertices:
            return None
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        return dict(tris=sum(max(0, len(p.vertices) - 2) for p in me.polygons),
                    verts=len(me.vertices),
                    size=[round(max(xs) - min(xs), 5), round(max(ys) - min(ys), 5),
                          round(max(zs) - min(zs), 5)],
                    z=[round(min(zs), 5), round(max(zs), 5)],
                    mats=[m.name if m else None for m in ev.data.materials])
    finally:
        ev.to_mesh_clear()


def make(ng, ids, key, size, density, hero, seed, location=(0, 0, 0)):
    old = bpy.data.objects.get(key)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    for me in list(bpy.data.meshes):
        if (me.name == key or me.name.startswith(key + ".")) and me.users == 0:
            bpy.data.meshes.remove(me)
    mesh = bpy.data.meshes.new(key)
    mesh.name = key
    # 空スロットが slot 0 に残るのを防ぐため、先にマテリアルを1枠だけ持たせる
    mesh.materials.append(bpy.data.materials.get(MAT) or bpy.data.materials.new(MAT))
    obj = bpy.data.objects.new(key, mesh)
    obj.name = key
    obj.location = location
    _collection().objects.link(obj)
    m = obj.modifiers.new(name="GN_Crystal", type="NODES")
    m.node_group = ng
    m[ids["Size"]] = size
    m[ids["Density"]] = density
    m[ids["Hero Density"]] = hero
    m[ids["Seed"]] = seed
    return obj, m


# --------------------------------------------------------------------------- #

ng = build_tree()
ids = socket_ids(ng)

# シードごとに塚の縦横比がばらつくので、**目標比 0.70 に最も近いシードを自動選択**する
# （手で seed を選ぶと「たまたま良かった値」が根拠なく固定される）
TARGET_RATIO = 0.70
SEED_CANDIDATES = [3, 7, 11, 17, 23, 29, 37, 41, 53, 61, 71, 83]

seed_scan = {}
for key in TARGETS:
    best = None
    probe, pmod = make(ng, ids, key + "__probe", 1.0, DENSITY[key], HERO_DENSITY[key], 1)
    for sd in SEED_CANDIDATES:
        pmod[ids["Seed"]] = sd
        probe.update_tag()
        m = measure(probe)
        if not m:
            continue
        ratio = m["size"][2] / max(m["size"][0], m["size"][1])
        if best is None or abs(ratio - TARGET_RATIO) < abs(best[1] - TARGET_RATIO):
            best = (sd, ratio)
    bpy.data.objects.remove(probe, do_unlink=True)
    seed_scan[key] = {"seed": best[0], "ratio": round(best[1], 3)}

SEED = {k: v["seed"] for k, v in seed_scan.items()}

report = {}
for i, (key, target_h) in enumerate(TARGETS.items()):
    # --- パス1: Size=1 で測る（形状は Size に線形なので1回で足りる）
    obj, mod = make(ng, ids, key, 1.0, DENSITY[key], HERO_DENSITY[key], SEED[key],
                    location=(i * 1.6, 0, 0))
    unit = measure(obj)
    # --- パス2: 目標寸法になる Size を計算して入れ直す
    #   放射状の群生なので「高さ」ではなく**最大差し渡し（bbox の最大辺）**を
    #   基準寸法とする。Z が最大とは限らないため。
    size = target_h / max(unit["size"])
    mod[ids["Size"]] = size
    obj.update_tag()
    mid = measure(obj)
    # --- パス3: 底面を z=0 に合わせる（Z Offset はスケール後に決まる）
    mod[ids["Z Offset"]] = -mid["z"][0]
    obj.update_tag()
    got = measure(obj)
    report[key] = {
        "target_extent_m": target_h,
        "solved_size": round(size, 5),
        "unit_extent_at_size1": round(max(unit["size"]), 5),
        "measured_bbox": got["size"],
        "measured_extent": round(max(got["size"]), 5),
        "z_range": got["z"],
        "tris": got["tris"], "verts": got["verts"],
        "materials": got["mats"],
        "checks": {
            "extent_exact": abs(max(got["size"]) - target_h) < 1e-4,
            "base_at_z0": abs(got["z"][0]) < 1e-5,
            "within_budget_1500": got["tris"] <= BUDGET_TRIS,
            # GN プリミティブ由来の空スロットが slot0 に残るが、面は全て CRYSTAL_NODE を指す。
            # 空スロットは glTF 書き出しに含まれない（実ファイルは check_crystal_glb.py で確認）。
            "only_assigned_material_is_crystal": [m for m in got["mats"] if m] == [MAT],
            # 地面に生える塚なので**横に広いのが正しい**（球ではない）。
            # 高さ / 最大水平差し渡し が 0.45〜1.00 に収まることを見る。
            "mound_ratio_ok": 0.45 <= (got["size"][2] / max(got["size"][0], got["size"][1])) <= 1.00,
        },
        "mound_ratio": round(got["size"][2] / max(got["size"][0], got["size"][1]), 3),
        "height_m": got["size"][2],
        "footprint_m": round(max(got["size"][0], got["size"][1]), 5),
    }

result = {
    "tree": TREE,
    "inputs": list(ids),
    "budget_tris": BUDGET_TRIS,
    "seed_scan": seed_scan,
    "crystals": report,
    "all_pass": all(all(r["checks"].values()) for r in report.values()),
}
