# -*- coding: utf-8 -*-
# J1（本番・10 分以内）: census（層の印つき）+ 層の書き出し = 盤面・ハロー・結晶とコア・縁・遠景・雲海（Simple 1024）
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import time
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j1"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j1_log.txt")
L.log("J1 読み込み")
S = {}


def s_setup(world):
    J.neutral(world)


def s_census(world):
    J.prep_visibility(world)
    lay, skipped = J.gather(world)
    S["lay"] = lay
    name2layer = {}
    for k, v in lay.items():
        for a in v:
            name2layer[a.get_name()] = k
    c = L.census(world, want_inst=True)
    for d in c:
        d["layer"] = name2layer.get(d["name"])
    L.write_json(OUT + "/census_full.json", {"game_time": L.game_time(world), "actors": c, "materials": L.MATS, "meshes": L.MESHES,
                                             "textures": L.TEXS, "errors": L.ERRS, "skipped": skipped})
    L.write_json(OUT + "/layers_index.json", {"layers": {k: [a.get_name() for a in v] for k, v in lay.items()}, "skipped": skipped})
    L.log("census: アクタ %d・層 %s・入れない %d" % (len(c), ", ".join("%s %d" % (k, len(v)) for k, v in sorted(lay.items())), len(skipped)))


def s_ground(world):
    lay = S["lay"]
    bases = lay.get("base", [])
    plaza = unreal.load_object(None, J.PLAZA_MAT)
    keep = []
    for a in bases:
        c = a.static_mesh_component
        mats = list(c.get_materials())
        keep.append((c, mats))
        for i in range(len(mats)):
            c.set_material(i, plaza)
    L.log("拠点 %d の材を中立の石へ（%s）" % (len(bases), L.path_of(plaza)))
    J.export_layer(world, OUT + "/L01_ground", "L01_ground", lay.get("ground", []) + bases)
    for c, mats in keep:
        for i, m in enumerate(mats):
            c.set_material(i, m)


def s_halo(world):
    J.export_layer(world, OUT + "/L02_halo", "L02_halo", S["lay"].get("halo", []))


def s_crystals(world):
    ring = [a for a in S["lay"].get("glow_w", []) if (L.path_of(L.gp(a.static_mesh_component, "static_mesh")) or "").endswith("/GLOW_W.GLOW_W")]
    L.log("コアの上の輪の元（GLOW_W）: %s" % [a.get_name() for a in ring])
    J.export_layer(world, OUT + "/L03_crystals", "L03_crystals", S["lay"].get("crystals", []) + ring)


def s_rim(world):
    J.export_layer(world, OUT + "/L07_rim", "L07_rim", S["lay"].get("rim", []))


def s_far(world):
    J.export_layer(world, OUT + "/L08_far", "L08_far", S["lay"].get("far", []))


def s_cloud(world):
    J.export_layer(world, OUT + "/L09_cloudsea", "L09_cloudsea", S["lay"].get("cloudsea", []))


st = L.Stepper([(14.0, s_setup), (2.0, s_census), (0.5, s_ground), (0.5, s_halo), (0.5, s_crystals), (0.5, s_rim), (0.5, s_far),
                (0.5, s_cloud), (1.0, lambda w: None)], hard_timeout=600)
st.start()
