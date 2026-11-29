# -*- coding: utf-8 -*-
"""m3d_lib.py — UE の中（-game の Python）で使う共通の道具（docs/98 の書き出し）。

- 世界の全部のアクタと部品を数える（census）。位置は UE の生の数（cm・Z 上・左手系）。
- 書き出しの JSON の形はこの台本が決める（README_MUSE.md に同じ説明を書く）。
"""
import json
import os
import time
import traceback

import unreal

WORK = "C:/xgear_tools/map3d/work"
MAP_OBJ = "/Game/XGear/Maps/XGear_CCK_HaloB.XGear_CCK_HaloB"
ERRS = []
_LOGF = None


def set_log(path):
    global _LOGF
    _LOGF = path
    os.makedirs(os.path.dirname(path), exist_ok=True)


def log(s):
    unreal.log_warning("[MAP3D] " + s)
    if _LOGF:
        with open(_LOGF, "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + s + "\n")


def err(where, e=None):
    msg = "%s: %s" % (where, (repr(e) if e is not None else traceback.format_exc().splitlines()[-1]))
    if len(ERRS) < 400:
        ERRS.append(msg)


def r3(x):
    return round(float(x), 4)


def vec(v):
    return [r3(v.x), r3(v.y), r3(v.z)]


def rot(r):
    return [r3(r.pitch), r3(r.yaw), r3(r.roll)]


def quat(q):
    return [round(float(q.x), 7), round(float(q.y), 7), round(float(q.z), 7), round(float(q.w), 7)]


def xf(t):
    return {"loc": vec(t.translation), "rot_pyr": rot(t.rotation.rotator()), "quat_xyzw": quat(t.rotation), "scale": vec(t.scale3d)}


def lin(c):
    return [r3(c.r), r3(c.g), r3(c.b), r3(c.a)]


def col8(c):
    return [int(c.r), int(c.g), int(c.b), int(c.a)]


def gp(obj, name, default=None):
    try:
        return obj.get_editor_property(name)
    except Exception:  # noqa: BLE001
        return default


def find_world():
    w = unreal.find_object(None, MAP_OBJ)
    if w:
        return w
    try:
        for o in unreal.ObjectIterator(unreal.World):
            if o.get_name() == "XGear_CCK_HaloB":
                return o
    except Exception:  # noqa: BLE001
        pass
    return None


def path_of(o):
    try:
        return o.get_path_name() if o else None
    except Exception:  # noqa: BLE001
        return None


# ---------------------------------------------------------------- 材
MATS = {}       # path -> info
TEXS = {}       # path -> info
MESHES = {}     # path -> info


def tex_info(t):
    p = path_of(t)
    if not p or p in TEXS:
        return p
    d = {"cls": t.get_class().get_name()}
    for k in ("srgb", "compression_settings", "lod_group", "address_x", "address_y"):
        v = gp(t, k)
        if v is not None:
            d[k] = str(v)
    try:
        d["size"] = [int(t.blueprint_get_size_x()), int(t.blueprint_get_size_y())]
    except Exception:  # noqa: BLE001
        pass
    TEXS[p] = d
    return p


def mat_info(m):
    p = path_of(m)
    if not p:
        return None
    if p in MATS:
        return p
    d = {"cls": m.get_class().get_name(), "name": m.get_name()}
    MATS[p] = d
    try:
        parent = gp(m, "parent")
        d["parent"] = path_of(parent)
        if parent:
            mat_info(parent)
    except Exception as e:  # noqa: BLE001
        err("mat parent " + p, e)
    try:
        bm = m.get_base_material()
        d["base"] = path_of(bm)
        if bm and path_of(bm) != p:
            mat_info(bm)
    except Exception as e:  # noqa: BLE001
        err("mat base " + p, e)
    try:
        d["blend"] = str(m.get_blend_mode())
    except Exception:  # noqa: BLE001
        d["blend"] = str(gp(m, "blend_mode"))
    for k in ("shading_model", "two_sided", "material_domain", "translucency_lighting_mode", "opacity_mask_clip_value", "dithered_lod_transition"):
        v = gp(m, k)
        if v is not None:
            d[k] = str(v) if not isinstance(v, (bool, int, float)) else v
    # インスタンスが上書きした値（MIC・MID とも同じ配列）
    sp = gp(m, "scalar_parameter_values")
    if sp:
        d["scalars"] = {str(x.parameter_info.name): r3(x.parameter_value) for x in sp}
    vp = gp(m, "vector_parameter_values")
    if vp:
        d["vectors"] = {str(x.parameter_info.name): lin(x.parameter_value) for x in vp}
    tp = gp(m, "texture_parameter_values")
    if tp:
        d["textures"] = {str(x.parameter_info.name): tex_info(x.parameter_value) for x in tp if x.parameter_value}
    return p


def mesh_info(sm):
    p = path_of(sm)
    if not p or p in MESHES:
        return p
    d = {}
    MESHES[p] = d
    try:
        d["lods"] = int(sm.get_num_lods())
    except Exception as e:  # noqa: BLE001
        err("mesh lods " + p, e)
    try:
        d["tris_lod0"] = int(sm.get_num_triangles(0))
    except Exception as e:  # noqa: BLE001
        err("mesh tris " + p, e)
    try:
        d["verts_lod0"] = int(sm.get_num_vertices(0))
    except Exception as e:  # noqa: BLE001
        err("mesh verts " + p, e)
    try:
        d["sections_lod0"] = int(sm.get_num_sections(0))
    except Exception as e:  # noqa: BLE001
        err("mesh sections " + p, e)
    try:
        b = sm.get_bounding_box()
        d["bbox_cm"] = [vec(b.min), vec(b.max)]
    except Exception as e:  # noqa: BLE001
        err("mesh bbox " + p, e)
    try:
        ns = gp(sm, "nanite_settings")
        d["nanite"] = bool(ns.enabled) if ns is not None else None
    except Exception as e:  # noqa: BLE001
        err("mesh nanite " + p, e)
    try:
        d["nanite_tris"] = int(sm.get_num_nanite_triangles())
    except Exception:  # noqa: BLE001
        pass
    try:
        sl = []
        for s in sm.static_materials:
            sl.append({"slot": str(s.material_slot_name), "mat": mat_info(s.material_interface)})
        d["slots"] = sl
    except Exception as e:  # noqa: BLE001
        err("mesh slots " + p, e)
    return p


# ---------------------------------------------------------------- 部品
LIGHT_KEYS = ("intensity", "light_color", "attenuation_radius", "source_radius", "soft_source_radius", "source_length",
              "intensity_units", "use_temperature", "temperature", "cast_shadows", "affects_world", "inner_cone_angle",
              "outer_cone_angle", "light_source_angle", "light_source_soft_angle", "indirect_lighting_intensity",
              "volumetric_scattering_intensity", "use_inverse_squared_falloff", "light_falloff_exponent",
              "atmosphere_sun_light", "atmosphere_sun_light_index", "source_type", "lower_hemisphere_color",
              "lower_hemisphere_is_black", "real_time_capture", "sky_distance_threshold", "cubemap", "source_cubemap_angle",
              "lighting_channels", "specular_scale")
FOG_KEYS = ("fog_density", "fog_height_falloff", "second_fog_data", "fog_inscattering_luminance", "fog_inscattering_color",
            "directional_inscattering_luminance", "directional_inscattering_color", "directional_inscattering_exponent",
            "directional_inscattering_start_distance", "fog_max_opacity", "start_distance", "end_distance", "fog_cutoff_distance",
            "volumetric_fog", "volumetric_fog_scattering_distribution", "volumetric_fog_albedo", "volumetric_fog_emissive",
            "volumetric_fog_extinction_scale", "volumetric_fog_distance", "sky_atmosphere_ambient_contribution_color_scale",
            "inscattering_color_cubemap", "inscattering_texture_tint", "holdout", "render_in_main_pass")
ATMO_KEYS = ("transform_mode", "bottom_radius", "ground_albedo", "atmosphere_height", "multi_scattering_factor",
             "rayleigh_scattering_scale", "rayleigh_scattering", "rayleigh_exponential_distribution", "mie_scattering_scale",
             "mie_scattering", "mie_absorption_scale", "mie_absorption", "mie_anisotropy", "mie_exponential_distribution",
             "other_absorption_scale", "other_absorption", "sky_luminance_factor", "sky_and_aerial_perspective_luminance_factor",
             "aerial_perspective_view_distance_scale", "height_fog_contribution", "transmittance_min_light_elevation_angle",
             "aerial_perspective_start_depth")


def to_jsonable(v, depth=0):
    if v is None or isinstance(v, (bool, int, float, str)):
        return r3(v) if isinstance(v, float) else v
    if isinstance(v, unreal.LinearColor):
        return lin(v)
    if isinstance(v, unreal.Color):
        return col8(v)
    if isinstance(v, unreal.Vector):
        return vec(v)
    if isinstance(v, unreal.Rotator):
        return rot(v)
    if isinstance(v, unreal.Object):
        return path_of(v)
    if isinstance(v, (list, tuple)) and depth < 2:
        return [to_jsonable(x, depth + 1) for x in v]
    if isinstance(v, unreal.StructBase) and depth < 2:
        out = {}
        for k in dir(v):
            if k.startswith("_"):
                continue
            try:
                x = getattr(v, k)
            except Exception:  # noqa: BLE001
                continue
            if callable(x):
                continue
            out[k] = to_jsonable(x, depth + 1)
        return out
    return str(v)


def props(obj, keys):
    out = {}
    for k in keys:
        try:
            v = obj.get_editor_property(k)
        except Exception:  # noqa: BLE001
            continue
        out[k] = to_jsonable(v)
    return out


def comp_info(c, want_inst=True):
    d = {"cls": c.get_class().get_name(), "name": c.get_name()}
    try:
        d["visible"] = bool(c.is_visible())
    except Exception:  # noqa: BLE001
        d["visible"] = bool(gp(c, "visible", True))
    d["hidden_in_game"] = bool(gp(c, "hidden_in_game", False))
    try:
        d["xf"] = xf(c.get_world_transform())
    except Exception as e:  # noqa: BLE001
        err("comp xf " + c.get_name(), e)
    try:
        par = c.get_attach_parent()
        d["parent"] = par.get_name() if par else None
    except Exception:  # noqa: BLE001
        pass
    if isinstance(c, unreal.PrimitiveComponent):
        try:
            o, e, rr = unreal.SystemLibrary.get_component_bounds(c)
            d["bounds_cm"] = {"origin": vec(o), "extent": vec(e)}
        except Exception as ex:  # noqa: BLE001
            err("comp bounds " + c.get_name(), ex)
        d["cast_shadow"] = bool(gp(c, "cast_shadow", False))
        try:
            d["mats"] = [mat_info(m) for m in c.get_materials()]
        except Exception as ex:  # noqa: BLE001
            err("comp mats " + c.get_name(), ex)
        try:
            d["collision"] = str(c.get_collision_enabled())
        except Exception:  # noqa: BLE001
            pass
    if isinstance(c, unreal.StaticMeshComponent):
        sm = gp(c, "static_mesh")
        d["mesh"] = mesh_info(sm) if sm else None
    if isinstance(c, unreal.InstancedStaticMeshComponent):
        try:
            n = int(c.get_instance_count())
            d["n_inst"] = n
            if want_inst:
                L = []
                for i in range(n):
                    r = c.get_instance_transform(i, True)
                    t = r[1] if isinstance(r, tuple) else r
                    L.append(xf(t))
                d["inst_world"] = L
        except Exception as ex:  # noqa: BLE001
            err("ism " + c.get_name(), ex)
    if isinstance(c, unreal.LightComponentBase):
        d["light"] = props(c, LIGHT_KEYS)
    if isinstance(c, unreal.ExponentialHeightFogComponent):
        d["fog"] = props(c, FOG_KEYS)
    if isinstance(c, unreal.SkyAtmosphereComponent):
        d["atmo"] = props(c, ATMO_KEYS)
    cn = d["cls"]
    if "Niagara" in cn:
        d["niagara"] = path_of(gp(c, "asset"))
    if cn == "TextRenderComponent":
        d["text"] = str(gp(c, "text", ""))
    if cn == "DecalComponent":
        d["decal_mat"] = mat_info(gp(c, "decal_material"))
        d["decal_size"] = to_jsonable(gp(c, "decal_size"))
    return d


def census(world, want_inst=True):
    actors = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.Actor)
    out = []
    for a in actors:
        try:
            d = {"cls": a.get_class().get_name(), "name": a.get_name()}
            try:
                d["label"] = a.get_actor_label()
            except Exception:  # noqa: BLE001
                pass
            d["tags"] = [str(t) for t in (gp(a, "tags") or [])]
            d["hidden"] = bool(gp(a, "hidden", False))
            d["is_pawn"] = isinstance(a, unreal.Pawn)
            try:
                d["xf"] = xf(a.get_actor_transform())
            except Exception as e:  # noqa: BLE001
                err("actor xf " + d["name"], e)
            try:
                own = a.get_owner()
                d["owner"] = own.get_name() if own else None
            except Exception:  # noqa: BLE001
                pass
            try:
                d["level"] = path_of(a.get_outer())
            except Exception:  # noqa: BLE001
                pass
            comps = []
            for c in a.get_components_by_class(unreal.SceneComponent):
                try:
                    comps.append(comp_info(c, want_inst))
                except Exception as e:  # noqa: BLE001
                    err("comp " + d["name"], e)
            d["comps"] = comps
            out.append(d)
        except Exception as e:  # noqa: BLE001
            err("actor", e)
    return out


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def console(world, cmd):
    unreal.SystemLibrary.execute_console_command(world, cmd)


def game_time(world):
    try:
        return float(unreal.GameplayStatics.get_time_seconds(world))
    except Exception:  # noqa: BLE001
        return -1.0


class Stepper:
    """slate の後の刻みで、時刻ごとの段を順に回す（UE の -game の中で待つ = time.sleep をしない）。"""

    def __init__(self, steps, hard_timeout=1500.0):
        self.steps = steps          # [(待つ秒 = 前の段からの実時間, 関数(world)), ...]
        self.i = 0
        self.t_last = None
        self.t0 = time.time()
        self.hard = hard_timeout
        self.handle = None
        self.world = None
        self.busy = False

    def start(self):
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        log("stepper 開始・段 %d" % len(self.steps))

    def stop(self):
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None

    def tick(self, dt):
        if self.busy:
            return
        now = time.time()
        if now - self.t0 > self.hard:
            log("🔴 全体の時間切れ = 止める")
            self.stop()
            self.finish()
            return
        if self.world is None:
            self.world = find_world()
            if self.world is None:
                return
            log("world を見つけた: %s（実 %.1f 秒）" % (path_of(self.world), now - self.t0))
            self.t_last = now
            return
        if self.i >= len(self.steps):
            self.stop()
            self.finish()
            return
        wait, fn = self.steps[self.i]
        if now - self.t_last < wait:
            return
        self.busy = True
        try:
            log("段 %d / %d を始める（実 %.1f 秒・ゲーム %.1f 秒）" % (self.i + 1, len(self.steps), now - self.t0, game_time(self.world)))
            fn(self.world)
        except Exception:  # noqa: BLE001
            log("🔴 段 %d で例外: %s" % (self.i + 1, traceback.format_exc()))
        finally:
            self.busy = False
            self.i += 1
            self.t_last = time.time()

    def finish(self):
        try:
            with open(WORK + "/_ue_done.txt", "w", encoding="utf-8") as f:
                f.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
        except Exception:  # noqa: BLE001
            pass
        log("おわり → quit")
        try:
            console(self.world, "quit")
        except Exception:  # noqa: BLE001
            unreal.SystemLibrary.quit_game(None, None, unreal.QuitPreference.QUIT, False)
