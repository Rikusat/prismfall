# -*- coding: utf-8 -*-
"""m3d_jobs.py — 本番のジョブ（UE の -game の中の Python）。docs/98・Ric 2026-11-29 の判定:
   - 焼き付けは Simple（材ごとに 1 回・平らな板）。部品ごと（UseMeshData）は使わない（GPU を長く占める = ブルースクリーンの最中だった）。
   - 1 本のジョブは 10 分前後まで。1 本ごとに書き出しを保存する（後の処理・コミット・push は外の道具）。
   - 起動の口 = xgear.CCMatch 1（試合の規則）・CCBots 0（bot なし = 中立の見えのまま）・CCSkyT（空の時刻の固定）。
"""
import json
import os
import time

import unreal

import m3d_lib as L

OUTROOT = "C:/xgear_tools/map3d/out"
PLAZA_MAT = "/Game/XGear/CC/KitMaterials/M_CCK_halo_b_PLAZA_LB.M_CCK_halo_b_PLAZA_LB"
MPCS = ("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit", "/Game/XGear/CC/Materials/MPC_XGearCC.MPC_XGearCC",
        "/Game/XGear/CC/Sky/MPC_XGearCCSky.MPC_XGearCCSky", "/Game/XGear/Look/MPC_XGearLook.MPC_XGearLook")
MARKER_CLS = {"GLOW_A", "GLOW_B", "ZONE", "MARK", "MARK2", "MARKER"}
SKIP_CLASSES = {"PlayerStart", "CameraActor", "SceneCapture2D", "ChaosDebugDrawActor", "WorldSettings", "GameplayDebuggerPlayerManager",
                "AbstractNavData", "ParticleEventManager", "GameplayDebuggerCategoryReplicator", "XGearCCBoardView", "XGearCCCombatView"}


def tags_of(a):
    return [str(t) for t in (L.gp(a, "tags") or [])]


def cls_list(tags):
    return [t[8:] for t in tags if t.startswith("CCK_CLS_")]


def is_bridge_tags(tags):
    return any(t.startswith(("CCK_MOVE_", "CCK_CLS_BR_", "CCK_LEAFMERGE", "CCK_BRIDGE_CABLE", "CCK_AKEY_CC_TB_", "CCK_SLOT_S5_", "CCK_SLOT_S6_"))
               or t == "CCK_SLOT_S9_BRIDGE" for t in tags)


def layer_of(a):
    """層の規則（NOTES §3）。上から順に当てる。None = 書き出さない（理由は別に記録）。"""
    cn = a.get_class().get_name()
    tags = tags_of(a)
    cls = cls_list(tags)
    if cn in ("PointLight", "SpotLight", "RectLight"):
        return "lights"
    if any(c in MARKER_CLS or c.startswith("ISL_") for c in cls):
        return "markers"
    if "GLOW_W" in cls:
        return "glow_w"        # 世界（コアの上の輪）と印（床の線）の両方へ = 後で高さで分ける
    if "BASE_A" in cls or "BASE_B" in cls:
        return "base"          # 世界 = 中立の石の材 / 印 = チームの色
    if is_bridge_tags(tags):
        return "bridges"
    if any(c in ("CRYSTAL2", "CORE2", "CRYSTAL", "CRYS_PED", "CORE") or c.startswith("SUBTREE_") for c in cls):
        return "crystals"
    if "CC_KIT_AQUEDUCT" in tags:
        return "halo"
    if "CC_SCN_FAR" in tags:
        return "far"
    if "CLOUD" in cls:
        return "cloudsea"
    if "CC_SCN_RIM" in tags:
        return "rim"
    if "CC_KIT_BOARD" in tags or "CC_KIT_CORE" in tags:
        return "ground"
    return None


def vis_prims(a):
    out = []
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        try:
            if c.is_visible() and not L.gp(c, "hidden_in_game", False):
                out.append(c)
        except Exception:  # noqa: BLE001
            pass
    return out


def all_actors(world):
    return list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor))


def gather(world):
    """層 → アクタ。書き出さない物は理由つきで別に返す。"""
    lay, skipped = {}, []
    for a in all_actors(world):
        cn = a.get_class().get_name()
        if L.gp(a, "hidden", False):
            continue      # 隠れ = 切り替えビットで出していない物（数だけ census に残る）
        if isinstance(a, unreal.Pawn):
            skipped.append((a.get_name(), cn, "機体（Pawn）= 入れない"))
            continue
        if cn in SKIP_CLASSES:
            continue
        k = layer_of(a)
        if k != "lights" and k is not None and not vis_prims(a):
            continue
        if k is None:
            if vis_prims(a) or cn not in ("Actor",):
                skipped.append((a.get_name(), cn, "層の規則に当たらない（空の球・後処理・空気の部品など = 空の画と光の表で渡す）"))
            continue
        lay.setdefault(k, []).append(a)
    return lay, skipped


def prep_visibility(world):
    """UE の書き出しは visible を見ない → visible=False の部品へ試合で隠す印を付ける（NOTES §2）。"""
    n = 0
    for a in all_actors(world):
        if L.gp(a, "hidden", False):
            continue
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            try:
                if not c.is_visible() and not L.gp(c, "hidden_in_game", False):
                    c.set_hidden_in_game(True, False)
                    n += 1
            except Exception as e:  # noqa: BLE001
                L.err("prep vis", e)
    L.log("見えない部品を試合で隠す印へ: %d" % n)
    return n


def neutral(world):
    for c in ("xgear.CCMarkState 0", "xgear.CCIsleState 0", "xgear.CCBridgeAngle -1", "xgear.CCBridge -1"):
        L.console(world, c)


def opts(lights=False, size=1024):
    o = unreal.GLTFExportOptions()
    o.set_editor_property("bake_material_inputs", unreal.GLTFMaterialBakeMode.SIMPLE)
    o.set_editor_property("default_material_bake_size", unreal.GLTFMaterialBakeSize(x=size, y=size, auto_detect=False))
    o.set_editor_property("texture_image_format", unreal.GLTFTextureImageFormat.PNG)
    for k, v in (("export_emissive_strength", True), ("export_unlit_materials", True), ("export_clear_coat_materials", True),
                 ("export_lights", lights), ("export_cameras", False), ("export_hidden_in_game", False), ("export_vertex_colors", False),
                 ("export_texture_transforms", True), ("adjust_normalmaps", True), ("include_copyright_notice", False),
                 ("export_level_sequences", False), ("export_animation_sequences", False), ("export_morph_targets", False)):
        try:
            o.set_editor_property(k, v)
        except Exception as e:  # noqa: BLE001
            L.err("opt " + k, e)
    return o


def comp_rows(a):
    rows = []
    for c in a.get_components_by_class(unreal.PrimitiveComponent):
        try:
            if not c.is_visible() or L.gp(c, "hidden_in_game", False):
                continue
            rows.append(L.comp_info(c, want_inst=True))
        except Exception as e:  # noqa: BLE001
            L.err("comp_rows", e)
    return rows


def actor_row(a, layer):
    d = {"name": a.get_name(), "cls": a.get_class().get_name(), "layer": layer, "tags": tags_of(a)}
    try:
        d["label"] = a.get_actor_label()
    except Exception:  # noqa: BLE001
        pass
    d["xf"] = L.xf(a.get_actor_transform())
    d["comps"] = comp_rows(a)
    return d


def export_layer(world, out_dir, name, actors, lights=False, size=1024):
    # 🔴 J2 で踏んだ: 選んだ物が 0 個のとき UE の書き出しは「全部を書き出す」（GLTFExporter.h = An empty set results in the export of all actors）
    if not actors:
        L.log("🔴 書き出し %s: 選んだ物が 0 個 = 書き出さない（空の集合は全部を書き出す動きになる）" % name)
        return False
    os.makedirs(out_dir, exist_ok=True)
    t = time.time()
    r = unreal.GLTFExporter.export_to_gltf(world, "%s/%s.gltf" % (out_dir, name), opts(lights, size), set(actors))
    dt = time.time() - t
    msgs = {}
    if r is not None:
        for k in ("suggestions", "warnings", "errors"):
            msgs[k] = [str(m) for m in (L.gp(r, k) or [])]
    rows = [actor_row(a, name) for a in actors]
    L.write_json("%s/_ue_%s.json" % (out_dir, name), {"layer": name, "ok": r is not None, "sec": round(dt, 2), "messages": msgs,
                                                     "game_time": L.game_time(world), "actors": rows, "errors": L.ERRS[-50:]})
    L.log("書き出し %s: アクタ %d・%s（%.1f 秒）・警告 %d・誤り %d" % (name, len(actors), "ok" if r is not None else "🔴 失敗", dt,
                                                         len(msgs.get("warnings", [])), len(msgs.get("errors", []))))
    return r is not None


def find_capture(world):
    caps = list(unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SceneCapture2D))
    return caps[0] if caps else None


def summon_capture(world):
    L.console(world, "EnableCheats")
    L.console(world, "summon SceneCapture2D")


def player_camera(world):
    pc = unreal.GameplayStatics.get_player_controller(world, 0)
    p = pc.get_controlled_pawn() if pc else None
    if p is None:
        return None
    cams = p.get_components_by_class(unreal.CameraComponent)
    return cams[0] if cams else None


DEF_FLAGS = [("Fog", True), ("VolumetricFog", True), ("Atmosphere", True)]


def shoot(world, a, src, hdr, wh, path, rot, loc, fov=90.0, ortho_w=0.0, show_only=None, hide=None, flags=None, pp=None):
    cap = a.capture_component2d
    w, h = wh
    fmt = unreal.TextureRenderTargetFormat.RTF_RGBA16F if hdr else unreal.TextureRenderTargetFormat.RTF_RGBA8
    rt = unreal.RenderingLibrary.create_render_target2d(world, w, h, fmt, unreal.LinearColor(0, 0, 0, 1), False)
    cap.set_editor_property("texture_target", rt)
    cap.set_editor_property("capture_source", src)
    cap.set_editor_property("capture_every_frame", False)
    cap.set_editor_property("capture_on_movement", False)
    if ortho_w > 0:
        cap.set_editor_property("projection_type", unreal.CameraProjectionMode.ORTHOGRAPHIC)
        cap.set_editor_property("ortho_width", ortho_w)
    else:
        cap.set_editor_property("projection_type", unreal.CameraProjectionMode.PERSPECTIVE)
        cap.set_editor_property("fov_angle", fov)
    cap.clear_show_only_components()
    cap.clear_hidden_components()
    if show_only is not None:
        cap.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
        for x in show_only:
            cap.show_only_actor_components(x, False)
    else:
        cap.set_editor_property("primitive_render_mode", unreal.SceneCapturePrimitiveRenderMode.PRM_RENDER_SCENE_PRIMITIVES)
    for x in (hide or []):
        cap.hide_actor_components(x, False)
    fl = dict(DEF_FLAGS)
    fl.update(dict(flags or []))
    cap.set_editor_property("show_flag_settings", [unreal.EngineShowFlagsSetting(show_flag_name=k, enabled=v) for k, v in fl.items()])
    if pp is not None:
        cap.set_editor_property("post_process_settings", pp)
        cap.set_editor_property("post_process_blend_weight", 1.0)
    else:
        cap.set_editor_property("post_process_settings", unreal.PostProcessSettings())
    a.set_actor_location(loc, False, False)
    a.set_actor_rotation(rot, False)
    cap.capture_scene()
    d, fn = os.path.split(path)
    os.makedirs(d, exist_ok=True)
    unreal.RenderingLibrary.export_render_target(world, rt, d, fn)


CUBE = [("px", 0.0, 0.0), ("nx", 0.0, 180.0), ("py", 0.0, 90.0), ("ny", 0.0, -90.0), ("pz", 90.0, 0.0), ("nz", -90.0, 0.0)]   # 名, ピッチ, ヨー（UE）


def _val(r):
    """(値, 見つかったか) の組から値を取る（J0b: 組の最後は bool = 前の版はそれを値として読んでいた）。"""
    if isinstance(r, tuple):
        for x in r:
            if not isinstance(x, bool):
                return x
        return None
    return r


def mpc_values(world):
    out = {}
    for p in MPCS:
        m = unreal.load_object(None, p)
        if not m:
            continue
        d = {"scalars": {}, "vectors": {}}
        for n in m.get_scalar_parameter_names():
            dv = _val(m.get_scalar_parameter_default_value(n))
            d["scalars"][str(n)] = {"default": L.r3(dv), "now": L.r3(unreal.MaterialLibrary.get_scalar_parameter_value(world, m, n))}
        for n in m.get_vector_parameter_names():
            dv = _val(m.get_vector_parameter_default_value(n))
            vv = unreal.MaterialLibrary.get_vector_parameter_value(world, m, n)
            d["vectors"][str(n)] = {"default": L.lin(dv) if hasattr(dv, "r") else str(dv), "now": L.lin(vv)}
        out[p] = d
    return out
