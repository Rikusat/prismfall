# -*- coding: utf-8 -*-
# J3（本番・10 分以内）: 材の表（見える部品が使う材の全部 = 作りのたどり・MID の値・使う絵）+ 使っている元の絵を PNG で書き出す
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

OUT = J.OUTROOT + "/j3"
os.makedirs(OUT + "/graphs", exist_ok=True)
os.makedirs(OUT + "/textures", exist_ok=True)
L.set_log(OUT + "/j3_log.txt")
L.log("J3 読み込み")
S = {}
MEL = unreal.MaterialEditingLibrary
PROPS = ["MP_BASE_COLOR", "MP_METALLIC", "MP_SPECULAR", "MP_ROUGHNESS", "MP_ANISOTROPY", "MP_EMISSIVE_COLOR", "MP_OPACITY", "MP_OPACITY_MASK",
         "MP_NORMAL", "MP_TANGENT", "MP_WORLD_POSITION_OFFSET", "MP_SUBSURFACE_COLOR", "MP_CUSTOM_DATA0", "MP_CUSTOM_DATA1",
         "MP_AMBIENT_OCCLUSION", "MP_REFRACTION", "MP_PIXEL_DEPTH_OFFSET", "MP_SHADING_MODEL", "MP_MATERIAL_ATTRIBUTES"]
NODE_PROPS = ["R", "G", "B", "A", "Constant", "DefaultValue", "ParameterName", "Texture", "SamplerType", "CoordinateIndex", "UTiling", "VTiling",
              "Collection", "Code", "OutputType", "Description", "ConstA", "ConstB", "ConstAlpha", "Exponent", "BaseReflectFraction", "ConstExponent",
              "MinDefault", "MaxDefault", "SpeedX", "SpeedY", "Period", "Scale", "Quality", "NoiseFunction", "Levels", "OutputMin", "OutputMax",
              "LevelScale", "bTiling", "RepeatSize", "LuminanceFactors", "MaterialFunction", "Group", "SortPriority", "bClampAlpha",
              "WorldPositionShaderOffset", "ConstCoordinate", "ConstIndex", "bNormalize", "PlaneLength", "ValueAEqualsB", "Threshold"]


def node_info(expr):
    d = {"cls": expr.get_class().get_name().replace("MaterialExpression", "")}
    for k in NODE_PROPS:
        try:
            v = expr.get_editor_property(k)
        except Exception:  # noqa: BLE001
            continue
        if v is None or (isinstance(v, str) and v == ""):
            continue
        d[k] = L.to_jsonable(v)
    try:
        ins = expr.get_editor_property("Inputs")      # Custom の入力の名前
        if ins:
            d["CustomInputs"] = [str(x.input_name) for x in ins]
    except Exception:  # noqa: BLE001
        pass
    return d


def walk(mat, expr, depth, seen):
    if expr is None:
        return None
    k = expr.get_name()
    if k in seen:
        return {"ref": k}
    seen.add(k)
    d = node_info(expr)
    d["id"] = k
    if depth > 60:
        d["cut"] = "深すぎる"
        return d
    try:
        ins = MEL.get_inputs_for_material_expression(mat, expr)
        names = MEL.get_material_expression_input_names(expr)
        kids = []
        for n, e in zip(names, ins):
            if e is not None:
                kids.append({"pin": str(n), "src": walk(mat, e, depth + 1, seen)})
        if kids:
            d["in"] = kids
    except Exception as e:  # noqa: BLE001
        d["in_err"] = repr(e)[:120]
    return d


def flat_summary(tree, acc):
    """たどった木から、表に要る物（定数の色・値の名前・MPC・絵・HLSL の有無・位置や法線や時間の依存）を集める。"""
    if not isinstance(tree, dict) or "ref" in tree:
        return
    c = tree.get("cls", "")
    acc.setdefault("nodes", 0)
    acc["nodes"] += 1
    if c in ("Constant3Vector", "Constant4Vector") and "Constant" in tree:
        acc.setdefault("const_colors", []).append(tree["Constant"])
    if c == "Constant" and "R" in tree:
        acc.setdefault("const_scalars", []).append(tree["R"])
    if c in ("ScalarParameter", "VectorParameter", "StaticSwitchParameter", "TextureSampleParameter2D", "TextureObjectParameter"):
        acc.setdefault("params", {})[str(tree.get("ParameterName"))] = tree.get("DefaultValue", tree.get("Texture"))
    if c == "CollectionParameter":
        acc.setdefault("mpc", set()).add("%s.%s" % (str(tree.get("Collection", "")).split(".")[-1], tree.get("ParameterName")))
    if "Texture" in tree and tree.get("Texture"):
        acc.setdefault("textures", set()).add(tree["Texture"])
    if c == "Custom":
        acc.setdefault("hlsl", []).append({"desc": tree.get("Description"), "inputs": tree.get("CustomInputs"), "chars": len(tree.get("Code") or "")})
    for dep, cl in (("位置（WorldPosition）", ("WorldPosition", "ObjectPositionWS", "ActorPositionWS")), ("法線（PixelNormalWS / VertexNormalWS）", ("PixelNormalWS", "VertexNormalWS")),
                    ("視線（CameraVector / Fresnel）", ("CameraVectorWS", "Fresnel", "CameraPositionWS")), ("時間（Time / Panner）", ("Time", "Panner")),
                    ("頂点の色（VertexColor）", ("VertexColor",)), ("UV", ("TextureCoordinate",))):
        if c in cl:
            acc.setdefault("depends", set()).add(dep)
    for kid in tree.get("in", []):
        flat_summary(kid.get("src"), acc)


def s_setup(world):
    J.neutral(world)
    J.prep_visibility(world)
    lay, skipped = J.gather(world)
    mats = {}
    for k, acts in lay.items():
        if k == "lights":
            continue
        for a in acts:
            for c in J.vis_prims(a):
                try:
                    for m in c.get_materials():
                        p = L.path_of(m)
                        if p:
                            mats.setdefault(p, {"obj": m, "layers": set()})["layers"].add(k)
                except Exception as e:  # noqa: BLE001
                    L.err("mats", e)
    for extra, lk in ((J.PLAZA_MAT, "base（中立の石）"), ("/Game/XGear/CC/Sky/M_CC_SkyCloud.M_CC_SkyCloud", "sky（軽い雲の球）")):
        m = unreal.load_object(None, extra)
        if m:
            mats.setdefault(L.path_of(m), {"obj": m, "layers": set()})["layers"].add(lk)
    for a in J.all_actors(world):
        if a.get_class().get_name() == "StaticMeshActor" and "SkySphere" in (L.path_of(L.gp(a.static_mesh_component, "static_mesh")) or ""):
            for m in a.static_mesh_component.get_materials():
                mats.setdefault(L.path_of(m), {"obj": m, "layers": set()})["layers"].add("sky（空の球）")
    S["mats"] = mats
    L.log("材: %d" % len(mats))


def s_graphs(world):
    t = time.time()
    rows = {}
    tex_all = {}
    for p, d in sorted(S["mats"].items()):
        m = d["obj"]
        L.mat_info(m)                       # 親・元・混ぜ方・MIC/MID の上書きの値（L.MATS へ）
        info = dict(L.MATS.get(p, {}))
        base = m.get_base_material() if hasattr(m, "get_base_material") else m
        graph = {}
        for mp in PROPS:
            try:
                e = MEL.get_material_property_input_node(base, getattr(unreal.MaterialProperty, mp))
            except Exception:  # noqa: BLE001
                e = None
            if e is not None:
                graph[mp] = walk(base, e, 0, set())
        try:
            used = [L.path_of(x) for x in MEL.get_used_textures(m)]
        except Exception as e:  # noqa: BLE001
            used = ["ERR %r" % e]
        acc = {}
        for tr in graph.values():
            flat_summary(tr, acc)
        for k in ("mpc", "textures", "depends"):
            if k in acc:
                acc[k] = sorted(acc[k])
        for tp in used:
            if tp and not tp.startswith("ERR"):
                tex_all.setdefault(tp, set()).add(m.get_name())
        row = {"path": p, "name": m.get_name(), "layers": sorted(d["layers"]), "info": info, "used_textures": used, "summary": acc}
        rows[p] = row
        L.write_json("%s/graphs/%s.json" % (OUT, m.get_name()), dict(row, graph=graph))
    S["tex_all"] = tex_all
    L.write_json(OUT + "/materials_index.json", {"materials": rows, "textures": {k: sorted(v) for k, v in tex_all.items()},
                                                 "mpc_now": J.mpc_values(world), "game_time": L.game_time(world), "errors": L.ERRS[-80:]})
    L.log("材の作り: %d・使う絵 %d（%.1f 秒）" % (len(rows), len(tex_all), time.time() - t))


def tex_name(p):
    # /Game/XGear/CC/KitAssets/<資産>/<資産>_ai/Textures/<種類>_<uuid>.<…> → <資産>__<種類>_<uuid の頭 8>.png
    parts = p.split("/")
    leaf = parts[-1].split(".")[0]
    asset = parts[5] if len(parts) > 6 and parts[3] == "KitAssets" else parts[-2]
    kind = leaf.split("_")[0]
    uid = leaf.split("_")[1][:8] if "_" in leaf else ""
    return "%s__%s_%s.png" % (asset, kind, uid) if uid else "%s__%s.png" % (asset, leaf)


def s_textures(world):
    t = time.time()
    n_ok, n_bad, names = 0, 0, {}
    for p in sorted(S["tex_all"]):
        tx = unreal.load_object(None, p)
        fn = tex_name(p)
        names[p] = fn
        try:
            task = unreal.AssetExportTask()
            task.set_editor_property("object", tx)
            task.set_editor_property("filename", OUT + "/textures/" + fn)
            task.set_editor_property("automated", True)
            task.set_editor_property("prompt", False)
            task.set_editor_property("replace_identical", True)
            ok = unreal.Exporter.run_asset_export_task(task)
            n_ok += 1 if ok else 0
            n_bad += 0 if ok else 1
        except Exception as e:  # noqa: BLE001
            n_bad += 1
            L.err("tex " + p, e)
        if time.time() - t > 420:
            L.log("🔴 絵の書き出しが 7 分を越えた = ここで止める（残りは次のジョブ）")
            break
    L.write_json(OUT + "/textures_index.json", {"names": names, "ok": n_ok, "bad": n_bad})
    L.log("絵の書き出し: 済み %d・だめ %d（%.1f 秒）" % (n_ok, n_bad, time.time() - t))


st = L.Stepper([(14.0, s_setup), (0.5, s_graphs), (0.5, s_textures), (1.0, lambda w: None)], hard_timeout=600)
st.start()
