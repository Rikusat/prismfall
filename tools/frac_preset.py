"""
PRISMFALL A-4 — 破砕プリセット ビルダー（Blender 内で実行）

  uv run --no-project python tools/bmcp.py tools/frac_preset.py

仕様: docs/05_BlenderAssetSpec.md A-4 / 参照 concept/ref/ref_fracture.jpg
出力対象: FRAC_blade_{lo,hi} / FRAC_crystal_{lo,hi}

■ R-7「破壊の瞬間を最も美しく」— 本作の VFX 最優先項目
  参照画像の視覚言語:
    ・**薄い三角の平板**が放射状に飛散する（塊ではなく破片）
    ・**縁がネオン発光**（シアン〜マゼンタ）── 発光は UE。Blender は稜線が立つ形を作る
    ・長い슬リバー数枚 + 小片多数 の混合

■ 手法: **衝撃点を通る平面での再帰二分割**
  Voronoi セル分割は「塊」になり参照画像の薄片にならない。
  衝撃点を共有する平面で切ると**放射状のくさび**になり、視覚言語に一致する。
  元メッシュを切り分けるだけなので、**破片群は元の体積・bbox を厳密に再現する**。

■ 元形状は**実際に書き出した glb を読み戻して**使う
  ビルダーの中で作り直すと、出荷物と破片の形がズレる余地が生まれる。

■ I-1（Blender ベイク vs UE 動的破砕）は**未決のまま**
  両パス比較用のプリセットとして用意する。判断材料は docs/05 A-4.2 に整理。
"""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
PREVIEW_COLLECTION = "PF_FRAC_PREVIEW"
MAT_BLADE = "BLADE_CRYSTAL"
MAT_CRYS = "CRYSTAL_NODE"

# key: (元アセットの glb, マテリアル, 破片数, 用途)
SPEC = {
    "FRAC_blade_lo":   ("blades/BLADE_L3_T2_F2.glb",  MAT_BLADE, 8,  "遠景/軽量"),
    "FRAC_blade_hi":   ("blades/BLADE_L3_T2_F2.glb",  MAT_BLADE, 26, "キル演出"),
    # クリスタルは密な結晶群なので、破片数を増やさないと1個が重くなる
    # （大きく切ると内部の結晶を丸ごと抱え込む）。
    "FRAC_crystal_lo": ("crystals/CRYS_M.glb",        MAT_CRYS,  16, "遠景/軽量"),
    "FRAC_crystal_hi": ("crystals/CRYS_M.glb",        MAT_CRYS,  48, "キル演出"),
}
MAX_TRIS_PER_PIECE = 60      # Niagara メッシュパーティクル用の上限


# --- 元形状の読み込み ------------------------------------------------------- #

def load_source(rel):
    """書き出し済みの glb を読み戻して bmesh にする（出荷物と同じ形を使う）。"""
    path = os.path.join(REPO, "assets", *rel.split("/"))
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.gltf(filepath=path)
    new = [bpy.data.objects[n] for n in set(bpy.data.objects.keys()) - before]
    meshes = [o for o in new if o.type == "MESH"]
    bm = bmesh.new()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in meshes:
        me = o.evaluated_get(dg).to_mesh()
        bm.from_mesh(me)
        o.evaluated_get(dg).to_mesh_clear()
    # glTF は Y-up なのでインポート時に回転が乗る。ワールド行列を焼き込む
    if meshes:
        bmesh.ops.transform(bm, matrix=meshes[0].matrix_world, verts=bm.verts)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_bbox(bm):
    if not bm.verts:
        return None
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    return (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs))))


def bm_volume_proxy(bm):
    """厳密な体積ではなく bbox 体積。分割対象の「大きい方」を選ぶ指標に使う。"""
    bb = bm_bbox(bm)
    if bb is None:
        return 0.0
    d = bb[1] - bb[0]
    return max(1e-9, d.x) * max(1e-9, d.y) * max(1e-9, d.z)


# --- 分割 ------------------------------------------------------------------- #

def _half(bm, co, no, keep_positive):
    out = bm.copy()
    geom = out.verts[:] + out.edges[:] + out.faces[:]
    bmesh.ops.bisect_plane(out, geom=geom, dist=1e-6, plane_co=co, plane_no=no,
                           clear_outer=not keep_positive, clear_inner=keep_positive)
    if out.faces:
        bmesh.ops.holes_fill(out, edges=out.edges[:], sides=0)
        bmesh.ops.recalc_face_normals(out, faces=out.faces)
    return out


def shatter(bm, pieces, impact, seed, jitter=0.35):
    """衝撃点を通る平面で再帰二分割し、`pieces` 個の破片に分ける。

    平面は **impact の近傍**を通す → 破片が放射状のくさびになり、
    参照画像の「中心から飛び散る薄片」に一致する。
    """
    rng = random.Random(seed)
    bb = bm_bbox(bm)
    diag = (bb[1] - bb[0]).length
    parts = [bm]
    guard = 0
    while len(parts) < pieces and guard < pieces * 40:
        guard += 1
        parts.sort(key=bm_volume_proxy, reverse=True)
        target = parts[0]
        tb = bm_bbox(target)
        if tb is None:
            parts.pop(0)
            continue
        # 平面は impact 近傍を通す（jitter で単調さを崩す）
        co = Vector(impact) + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1),
                                      rng.uniform(-1, 1))) * diag * jitter
        # 対象の bbox 内に収める（外れると片側が空になり無駄打ちになる）
        co = Vector((min(max(co.x, tb[0].x), tb[1].x),
                     min(max(co.y, tb[0].y), tb[1].y),
                     min(max(co.z, tb[0].z), tb[1].z)))
        no = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
        if no.length < 1e-6:
            continue
        no.normalize()
        a = _half(target, co, no, True)
        b = _half(target, co, no, False)
        if len(a.faces) < 4 or len(b.faces) < 4:
            a.free(); b.free()
            continue
        parts.pop(0)
        target.free()
        parts += [a, b]
    return parts


# --- 組み立て --------------------------------------------------------------- #

def _collection():
    c = bpy.data.collections.get(PREVIEW_COLLECTION)
    if c is None:
        c = bpy.data.collections.new(PREVIEW_COLLECTION)
        bpy.context.scene.collection.children.link(c)
    return c


def build(key, location=(0, 0, 0)):
    rel, mat_name, pieces, _use = SPEC[key]
    for o in list(bpy.data.objects):
        if o.name == key or o.name.startswith(key + "_"):
            bpy.data.objects.remove(o, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.users == 0 and (me.name == key or me.name.startswith(key + "_")):
            bpy.data.meshes.remove(me)

    src = load_source(rel)
    src_bb = bm_bbox(src)
    src_tris = sum(max(0, len(f.verts) - 2) for f in src.faces)
    impact = (src_bb[0] + src_bb[1]) * 0.5

    parts = shatter(src.copy(), pieces, impact, seed=hash(key) & 0xFFFF)
    src.free()

    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(mat_name)
    objs, stats = [], []
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for i, pb in enumerate(sorted(parts, key=bm_volume_proxy, reverse=True)):
        # ★ 参照画像の視覚言語 = 三角の薄片。全面を三角化する（Niagara にも都合がよい）
        bmesh.ops.triangulate(pb, faces=pb.faces[:])
        name = "%s_%02d" % (key, i)
        me = bpy.data.meshes.new(name)
        me.name = name
        pb.to_mesh(me)
        bb = bm_bbox(pb)
        pb.free()
        me.materials.append(mat)
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(name, me)
        ob.name = name
        ob.location = location
        _collection().objects.link(ob)
        # ★ Niagara メッシュパーティクル用の上限を超えたら減数化する。
        #   破片は数百パーティクル分レンダリングされるので、1個の重さが直接効く。
        #   lo は「遠景/軽量」なので簡略化されるのはむしろ正しい（LOD と同じ考え方）。
        if len(me.polygons) > MAX_TRIS_PER_PIECE:
            dec = ob.modifiers.new(name="dec", type="DECIMATE")
            dec.ratio = MAX_TRIS_PER_PIECE / float(len(me.polygons))
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.modifier_apply(modifier=dec.name)
            for p in me.polygons:
                p.use_smooth = False
        objs.append(ob)
        # 減数化後の実寸で測り直す
        xs = [v.co.x for v in me.vertices]
        ys = [v.co.y for v in me.vertices]
        zs = [v.co.z for v in me.vertices]
        if xs:
            bb = (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs))))
        lo = Vector((min(lo.x, bb[0].x), min(lo.y, bb[0].y), min(lo.z, bb[0].z)))
        hi = Vector((max(hi.x, bb[1].x), max(hi.y, bb[1].y), max(hi.z, bb[1].z)))
        d = bb[1] - bb[0]
        ext = sorted([d.x, d.y, d.z])
        stats.append({
            "tris": len(me.polygons),
            "all_tri": all(len(p.vertices) == 3 for p in me.polygons),
            # 薄さ = 最小辺 / 最大辺。参照画像の破片は「板」なので小さいほど正しい
            "flatness": (ext[0] / ext[2]) if ext[2] > 1e-9 else 1.0,
        })
    return objs, stats, (src_bb, (lo, hi), src_tris)


# --------------------------------------------------------------------------- #

XPOS = {"FRAC_blade_lo": 0.0, "FRAC_blade_hi": 0.9,
        "FRAC_crystal_lo": 2.0, "FRAC_crystal_hi": 3.4}

report = {}
for key in SPEC:
    objs, stats, (sbb, ubb, src_tris) = build(key, location=(XPOS[key], 0, 0))
    src_size = [round(v, 5) for v in (sbb[1] - sbb[0])]
    uni_size = [round(v, 5) for v in (ubb[1] - ubb[0])]
    flats = sorted(s["flatness"] for s in stats)
    med_flat = flats[len(flats) // 2] if flats else 1.0
    total = sum(s["tris"] for s in stats)
    report[key] = {
        "use": SPEC[key][3],
        "source": SPEC[key][0],
        "pieces": len(objs),
        "target_pieces": SPEC[key][2],
        "total_tris": total,
        "max_tris_per_piece": max(s["tris"] for s in stats),
        "avg_tris_per_piece": round(total / max(1, len(objs)), 1),
        "source_tris": src_tris,
        "source_bbox": src_size,
        "union_bbox": uni_size,
        "median_flatness": round(med_flat, 3),
        "checks": {
            # ① image1 の視覚言語: 破片は三角形
            "all_faces_triangular": all(s["all_tri"] for s in stats),
            # ② 破片が元の bbox を再現する（体積を持つ / 欠けていない）
            #    許容 2%: 減数化で外殻がわずかに内側へ寄るため
            "bbox_reproduces_source": all(abs(a - b) <= max(2e-3, a * 0.02)
                                          for a, b in zip(src_size, uni_size)),
            # ③ Niagara メッシュパーティクル用に破片1個が軽量
            "piece_light_enough": max(s["tris"] for s in stats) <= MAX_TRIS_PER_PIECE,
            # ④ 参照画像の「薄片」= 板状であること（塊ではない）
            "shards_are_thin": med_flat <= 0.45,
            "piece_count_met": len(objs) >= SPEC[key][2] * 0.9,
        },
    }

# ⑤ lo と hi に明確な差があること（遠景軽量 vs キル演出）
gaps = {}
for src in ("blade", "crystal"):
    lo_k, hi_k = "FRAC_%s_lo" % src, "FRAC_%s_hi" % src
    ratio = report[hi_k]["pieces"] / max(1, report[lo_k]["pieces"])
    gaps[src] = {"lo": report[lo_k]["pieces"], "hi": report[hi_k]["pieces"],
                 "ratio": round(ratio, 2), "ok": ratio >= 2.5}

result = {
    "frac": report,
    "lo_hi_gap": gaps,
    "max_tris_per_piece_budget": MAX_TRIS_PER_PIECE,
    "all_pass": (all(all(r["checks"].values()) for r in report.values())
                 and all(g["ok"] for g in gaps.values())),
}
