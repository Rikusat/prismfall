# -*- coding: utf-8 -*-
# J7（短い）: 空の流れの割り振りの実測 = 8:00 の試合の秒 0〜360 を 15 秒ごと（25 点）に xgear.CCSkyT で置き、光・霧・大気・露出・MPC・灯を記録
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j7"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j7_log.txt")
TS = list(range(0, 361, 15))
S = {"rows": []}


def row(world, t):
    d = {"t_sec": t}
    for a in J.all_actors(world):
        cn = a.get_class().get_name()
        if cn == "DirectionalLight":
            c = a.light_component
            r = a.get_actor_rotation()
            d["sun_lux"] = L.r3(c.intensity)
            d["sun_color_srgb8"] = L.col8(L.gp(c, "light_color"))
            d["sun_elevation_deg"] = L.r3(-r.pitch)
            d["sun_ue_yaw_deg"] = L.r3(r.yaw)
            d["sun_disk_scale"] = L.lin(L.gp(c, "atmosphere_sun_disk_color_scale"))
        elif cn == "SkyLight":
            c = a.light_component
            d["sky_light_intensity"] = L.r3(c.intensity)
            d["sky_light_color_srgb8"] = L.col8(L.gp(c, "light_color"))
        elif cn == "ExponentialHeightFog":
            c = a.component
            d["fog_density"] = round(float(L.gp(c, "fog_density")), 6)
            for k in ("fog_inscattering_luminance", "directional_inscattering_luminance"):
                v = L.gp(c, k)
                if v is not None:
                    d["fog_" + k] = L.lin(v)
            d["fog_start_m"] = L.r3(L.gp(c, "start_distance") / 100.0)
        elif cn == "SkyAtmosphere":
            c = a.root_component
            for k in ("sky_luminance_factor", "rayleigh_scattering", "mie_scattering", "mie_scattering_scale", "mie_anisotropy"):
                v = L.gp(c, k)
                if v is not None:
                    d["atmo_" + k] = L.to_jsonable(v)
        elif cn == "PostProcessVolume":
            d["exposure_bias_ev"] = L.r3(a.settings.auto_exposure_bias)
        elif cn == "PointLight":
            tags = J.tags_of(a)
            k = next((x for x in tags if x in ("CCK_LANTERN_LIGHT", "CCK_LB_ROOTLIGHT", "CCK_LB_CORELIGHT")), "other")
            c = a.light_component
            dd = d.setdefault("point_lights", {}).setdefault(k, {"n": 0, "on": 0, "intensity_first": None, "color_first_srgb8": None})
            dd["n"] += 1
            dd["on"] += 1 if (c.is_visible() and c.intensity > 0) else 0
            if dd["intensity_first"] is None:
                dd["intensity_first"] = L.r3(c.intensity)
                dd["color_first_srgb8"] = L.col8(L.gp(c, "light_color"))
    m = J.mpc_values(world)
    d["mpc_now"] = {p.split(".")[-1]: {**{k: v["now"] for k, v in x["scalars"].items()}, **{k: v["now"] for k, v in x["vectors"].items()}} for p, x in m.items()}
    return d


def mk(t):
    def f(world):
        if S.get("pending") is not None:
            S["rows"].append(row(world, S["pending"]))
        S["pending"] = t
        if t is not None:
            L.console(world, "xgear.CCSkyT %d" % t)
    return f


steps = [(14.0, lambda w: J.neutral(w))]
for t in TS + [None]:
    steps.append((0.6, mk(t)))
steps += [(0.5, lambda w: L.write_json(OUT + "/sky_flow_samples.json", {"times_sec": TS, "rows": S["rows"],
                                                                        "note": "xgear.CCSkyT で置いた 8:00 の試合の秒。0 = 朝・90 = 昼・180 = 夕焼け・300 = 夜（以後は夜のまま）"})),
          (0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=300)
st.start()
