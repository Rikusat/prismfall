# -*- coding: utf-8 -*-
# J2c（xgear.CCBridgeMerge 0 = 葉の部品をまとめず元の部品で動かす = 部品の材が正しく出る。J2b はまとめた ISM が網の既定の材 tripo_material で出た）+ J2b（本番・10 分以内・確認部屋 = 試合の規則なし: 試合中は試合の時計が角を決め、開発の口 xgear.CCBridgeAngle は効かない = XGearCCExt.cpp の N-5）: 可動橋（動く物を実測で決める → 倒れた姿・立った姿・動かない物の書き出し + 葉の角 0〜82.5° の刻み）と試合の印
import sys
sys.path.insert(0, "C:/xgear_tools/map3d/work")
import importlib
import math
import os
import unreal
import m3d_lib as L
import m3d_jobs as J
importlib.reload(L)
importlib.reload(J)

OUT = J.OUTROOT + "/j2c"
os.makedirs(OUT, exist_ok=True)
L.set_log(OUT + "/j2c_log.txt")
L.log("J2 読み込み")
S = {"samples": {}}
PIVOTS_UE = [(16137.3, 11299.5), (16137.3, -11299.5)]   # 配置ファイル bridge SE / NE の軸の点（盤面 m → UE cm・y の符号は逆）
ANGLES = [round(2.5 * i, 1) for i in range(34)]            # 0, 2.5, …, 82.5


def near_bridge(a):
    try:
        p = a.get_actor_location()
    except Exception:  # noqa: BLE001
        return False
    return any(math.hypot(p.x - x, p.y - y) < 7500.0 for x, y in PIVOTS_UE)


def snap(world, with_inst=False):
    out = {}
    for a in J.all_actors(world):
        if isinstance(a, unreal.Pawn):
            continue
        tags = J.tags_of(a)
        if not (near_bridge(a) or J.is_bridge_tags(tags)):
            continue
        d = {"xf": L.xf(a.get_actor_transform()), "hidden": bool(L.gp(a, "hidden", False))}
        comps = []
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            try:
                cd = {"name": c.get_name(), "vis": bool(c.is_visible()), "xf": L.xf(c.get_world_transform())}
                if isinstance(c, unreal.InstancedStaticMeshComponent):
                    n = int(c.get_instance_count())
                    cd["n_inst"] = n
                    rng = range(n) if with_inst else range(min(n, 1))
                    cd["inst"] = []
                    for i in rng:
                        r = c.get_instance_transform(i, True)
                        cd["inst"].append(L.xf(r[1] if isinstance(r, tuple) else r))
                comps.append(cd)
            except Exception as e:  # noqa: BLE001
                L.err("snap comp", e)
        d["comps"] = comps
        out[a.get_name()] = d
    return out


def differs(x, y):
    if x is None or y is None:
        return True
    if x["hidden"] != y["hidden"]:
        return True
    for k in ("loc",):
        if max(abs(p - q) for p, q in zip(x["xf"][k], y["xf"][k])) > 0.5:
            return True
    if max(abs(p - q) for p, q in zip(x["xf"]["quat_xyzw"], y["xf"]["quat_xyzw"])) > 1e-4 and \
       max(abs(p + q) for p, q in zip(x["xf"]["quat_xyzw"], y["xf"]["quat_xyzw"])) > 1e-4:
        return True
    if max(abs(p - q) for p, q in zip(x["xf"]["scale"], y["xf"]["scale"])) > 1e-4:
        return True
    for cx, cy in zip(x["comps"], y["comps"]):
        if cx["vis"] != cy["vis"]:
            return True
        if max(abs(p - q) for p, q in zip(cx["xf"]["loc"], cy["xf"]["loc"])) > 0.5:
            return True
        if cx.get("inst") and cy.get("inst") and max(abs(p - q) for p, q in zip(cx["inst"][0]["loc"], cy["inst"][0]["loc"])) > 0.5:
            return True
    return False


def s_setup(world):
    J.neutral(world)
    J.prep_visibility(world)
    lay, skipped = J.gather(world)
    S["lay"] = lay
    S["stand0"] = snap(world, with_inst=True)
    L.log("橋の周りと橋の札のアクタ: %d" % len(S["stand0"]))
    L.console(world, "xgear.CCBridgeAngle 0")


def set_bridge_vis(actors):
    """書き出しの直前に: 選んだアクタの部品の「試合で隠す印」を今の visible に合わせる（C++ が姿で出し隠しする物のため）。"""
    keep = []
    for a in actors:
        for c in a.get_components_by_class(unreal.PrimitiveComponent):
            try:
                keep.append((c, bool(L.gp(c, "hidden_in_game", False))))
                c.set_hidden_in_game(not c.is_visible(), False)
            except Exception as e:  # noqa: BLE001
                L.err("set vis", e)
    return keep


def restore_vis(keep):
    for c, h in keep:
        try:
            c.set_hidden_in_game(h, False)
        except Exception:  # noqa: BLE001
            pass


def actors_by_name(world, names):
    want = set(names)
    return [a for a in J.all_actors(world) if a.get_name() in want]


def s_fallen(world):
    S["fall0"] = snap(world, with_inst=True)
    movers = sorted(k for k in S["stand0"] if differs(S["stand0"][k], S["fall0"].get(k)))
    S["movers"] = movers
    br_all = sorted(set(a.get_name() for a in S["lay"].get("bridges", [])))
    stat = [n for n in br_all if n not in movers]
    out_tag = [n for n in movers if n not in br_all]
    S["static"] = stat
    L.log("動く物（立った姿 ↔ 倒れた姿で違う物）%d・橋の層の動かない物 %d・橋の札が無いのに動いた物 %d %s" % (len(movers), len(stat), len(out_tag), out_tag[:8]))
    acts = [a for a in actors_by_name(world, movers) if not L.gp(a, "hidden", False)]
    keep = set_bridge_vis(acts)
    acts = [a for a in acts if J.vis_prims(a)]
    J.export_layer(world, OUT + "/L06_bridges_fallen", "L06_bridges_fallen", acts)
    restore_vis(keep)
    L.console(world, "xgear.CCBridgeAngle -1")


def s_standing(world):
    S["stand1"] = snap(world, with_inst=True)
    back = [k for k in S["stand0"] if differs(S["stand0"][k], S["stand1"].get(k))]
    L.log("立った姿に戻したときの違い（0 が正しい）: %d %s" % (len(back), back[:8]))
    acts = [a for a in actors_by_name(world, S["movers"]) if not L.gp(a, "hidden", False)]
    keep = set_bridge_vis(acts)
    acts = [a for a in acts if J.vis_prims(a)]
    J.export_layer(world, OUT + "/L05_bridges_standing", "L05_bridges_standing", acts)
    restore_vis(keep)
    st_acts = [a for a in actors_by_name(world, S["static"]) if not L.gp(a, "hidden", False) and J.vis_prims(a)]
    J.export_layer(world, OUT + "/L04_bridges_static", "L04_bridges_static", st_acts)


def s_markers(world):
    lay = S["lay"]
    acts = lay.get("markers", []) + lay.get("glow_w", []) + lay.get("base", [])
    J.export_layer(world, OUT + "/L90_markers", "L90_markers", acts)


def mk_sample(ang):
    def f(world):
        S["samples"][str(ang)] = {k: v for k, v in snap(world, with_inst=False).items() if k in set(S["movers"])}
        nxt = ANGLES[ANGLES.index(ang) + 1] if ang != ANGLES[-1] else None
        L.console(world, "xgear.CCBridgeAngle %s" % (nxt if nxt is not None else -1))
    return f


def s_start_samples(world):
    L.console(world, "xgear.CCBridgeAngle %s" % ANGLES[0])


def s_write(world):
    L.write_json(OUT + "/bridge_samples.json", {"angles_deg": ANGLES, "movers": S["movers"], "static": S["static"],
                                               "standing": {k: S["stand0"][k] for k in S["movers"]},
                                               "fallen": {k: S["fall0"].get(k) for k in S["movers"]},
                                               "samples": S["samples"], "errors": L.ERRS[-50:]})
    L.log("橋の刻み: %d 角・動く物 %d" % (len(S["samples"]), len(S["movers"])))


steps = [(14.0, s_setup), (1.5, s_fallen), (1.5, s_standing), (0.5, s_start_samples)]   # 印は J2（試合の規則あり）で書いた
for ang in ANGLES:
    steps.append((0.6, mk_sample(ang)))
steps += [(1.0, s_write), (0.5, lambda w: None)]
st = L.Stepper(steps, hard_timeout=600)
st.start()
