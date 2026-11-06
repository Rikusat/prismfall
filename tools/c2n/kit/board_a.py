# -*- coding: utf-8 -*-
"""陰性対照: 盤面 A（C-1 の設計 + C-2R で建てた盤面の外）を同じ道具に写す。
   入力 = data/cc_basin_a.build.json（壁 228・遮蔽 33・標・灯・場所・盤面の外の行）+ data/cc_basin_a.txt（経路）。
   空と光（look）は新しい設計案と同じものを渡す = 違いを「盤面の作り」だけにする（REPORT_C2N §3）。"""
import io
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import c2n_kit as K  # noqa: E402

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
sys.path.insert(0, os.path.join(REPO, "tools"))
import cc_layout as CL  # noqa: E402
import cc_scenery_gen as G  # noqa: E402

LOOK_FROM = os.environ.get("C2N_LOOK_FROM", "")     # 新しい設計の manifest.json（空と光を写す）


def build():
    js = json.load(io.open(os.path.join(REPO, "data", "cc_basin_a.build.json"), encoding="utf-8"))
    L = CL.load(os.path.join(REPO, "data", "cc_basin_a.txt"))
    B = K.Board("board_a", "盤面 A（C-1 の設計 + C-2R の盤面の外）")
    B.team_mirror = "x"
    B.facts = "拠点 A（青）= 西・拠点 B（赤）= 東。"
    x0, x1, y0, y1 = js["bounds"]
    pad = 14.0
    slab = (x0 - pad, x1 + pad, y0 - pad, y1 + pad)
    B.deck_poly("slab", [(slab[0], slab[2]), (slab[1], slab[2]), (slab[1], slab[3]), (slab[0], slab[3])], z=0.0, depth=8.0, mat="FLOOR")
    # 走れる面の目印（拠点の出撃面・広場・制圧エリアの板）
    B.deck_disc("plaza", 0, 0, 44, z=0.02, depth=0.1, mat="PLAZA", walk=False)
    B.deck_poly("baseA_pad", [(-222, -34), (-186, -34), (-186, 34), (-222, 34)], z=0.03, depth=0.1, mat="BASE_A", walk=False)
    B.deck_poly("baseB_pad", [(186, -34), (222, -34), (222, 34), (186, 34)], z=0.03, depth=0.1, mat="BASE_B", walk=False)
    for w in js["walls"]:
        B.box("wall", w["cx"], w["cy"], w["len"], w["thick"], w["h"], w["yaw"], 0.0, "WALL", mirror=False)
    for c in js["covers"]:
        if c["kind"] == "box":
            B.box(c["name"], c["cx"], c["cy"], c["len"], c["thick"], c["h"], c["yaw"], 0.0, "COVER", mirror=False)
    # コア = 炉座（台 + 肋 5 本）+ RELIC（金）
    B.deck_disc("cradle_base", 0, 0, 5.0, z=1.2, depth=1.2, mat="CRADLE", walk=False)
    for k in range(5):
        a = math.radians(18 + 72 * k)
        B.box("rib", 3.9 * math.cos(a), 3.9 * math.sin(a), 0.9, 0.6, 14.4 + 0.9 * k, math.degrees(a) + 90, 0.0, "CRADLE", mirror=False, solid=False)
    G.crystal(B.M["RELIC"], 0.0, 0.0, 4.0, 7.0, 0.9, 0.0, 0.0, sides=6, tip=0.3)
    B.solids.append({"name": "core", "pts": [(5 * math.cos(2 * math.pi * k / 8), 5 * math.sin(2 * math.pi * k / 8)) for k in range(8)], "z0": 0.0, "z1": 18.0, "core": True})
    B.core = {"x": 0.0, "y": 0.0, "z": 0.0, "h": 18.0}
    for m in js["marks"]:
        B.box("mark", m["x"], m["y"], m["w"], m["w"], m["h"], 0.0, 0.0, "TRIM", mirror=False)
    # 灯（盤面 A の値: 道標 300cd・拠点 800cd・コア 1,000cd・サブ拠点 300cd）→ Blender の W（cd × 4π / 683）
    cd2w = 4 * math.pi / 683.0
    for l in js["lamps"]:
        B.light("lamp", l["x"], l["y"], l["h"], (0.85, 0.9, 1.0), 300 * cd2w)
    B.light("baseA", -204, 0, 9, (0.15, 0.45, 1.0), 800 * cd2w)
    B.light("baseB", 204, 0, 9, (1.0, 0.15, 0.3), 800 * cd2w)
    B.light("core", 0, 0, 12, (0.85, 0.9, 1.0), 1000 * cd2w)
    for s in js["sites"]:
        B.sites.append({"name": s["name"], "kind": s["kind"], "x": s["x"], "y": s["y"], "team": s["team"],
                        "label": {"core": "コア", "base": "拠点", "sub": "サブ拠点", "relay": "中継", "res": "資源"}.get(s["kind"], s["kind"])})
    for sp in L["spawns"]:
        B.spawns.append(dict(sp))
    for r in L["routes"]:
        kind = "main" if r["name"] == "center" else "flank"
        B.routes.append({"name": r["name"], "team": r["team"], "pts": [(x, y, 0.0) for x, y in r["pts"]], "kind": kind, "spawn": "base"})
    B.plaza = (0.0, 0.0, 44.0)
    # 走れる面と広場は配置ファイルの格子で数えた値（cc_layout --numbers = 46,291 m² / REPORT_C1 §3.2 の広場 5,696 m²）。床の板は壁で囲った塊も含むので使わない
    B.num_override = {"area": 46291.0, "plaza_area": 5696.0, "note": "走れる面と広場は配置ファイルの 0.5m 格子で数えた値（床の板は壁で囲った走れない塊も含む）"}
    # 盤面の外（17 と同じ生成器・同じ行）
    rows = js.get("scenery") or []
    rim_rows = {}
    for r in rows:
        if r["type"] == "rim_row":
            rim_rows.setdefault(r["name"], []).append({k: (tuple(v) if isinstance(v, list) else v) for k, v in r["p"].items()})
    for r in rows:
        t, nm, q = r["type"], r["name"], r["p"]
        if t == "rim2":
            rules = {k: (tuple(v) if isinstance(v, list) else v) for k, v in q.items()
                     if k in ("base_back_y", "base_back_top", "corner_x", "corner_y", "corner_top", "ew_top", "top_cap", "corner_cap", "edges", "inner_min")}
            m, _cnt, _tops = G.rim_build(nm, slab, rim_rows.get(nm, []), float(q.get("corner_r", 30)), int(q["seed"]), rules)
            if int(q.get("spires", 0)):
                G.corner_spires(m, slab, float(q.get("corner_r", 30)), tuple(q["spire_offset"]), tuple(q["spire_top"]),
                                tuple(q["spire_w"]), tuple(q["spire_d"]), float(q["spire_bot"]), int(q["spire_seed"]))
            _merge(B.M["ROCK"], m)
        elif t == "crystals2":
            rules = {k: (tuple(v) if isinstance(v, list) else v) for k, v in q.items()
                     if k in ("base_back_y", "base_back_top", "corner_x", "corner_y", "corner_top")}
            for kk in ("exclude_ns_x", "exclude_ew_y", "tip_cap", "corner_tip_cap", "axis_min", "ped_top_lo", "ped_top_hi", "ped_bot", "r_lo", "r_hi", "light_min"):
                if kk in q:
                    rules[kk] = q[kk]
            mc, mp, lights, _rec, _bad = G.crystals_build(nm, slab, (x0, x1, y0, y1), float(q["spacing"]), tuple(q["offset"]), float(q.get("corner_r", 30)),
                                                          tuple(int(v) for v in q["n_per"]), tuple(q["h"]), tuple(q["h_corner"]), int(q["seed"]), rules)
            _merge(B.M["CRYSTAL"], mc)
            _merge(B.M["ROCK"], mp)
        elif t == "ring2":
            cls = {"FAR_R1": "RIDGE1", "FAR_R2": "RIDGE2", "FAR_R3": "RIDGE3"}.get(nm, "RIDGE2")
            B.far_ring(nm, float(q["r_in"]), float(q["r_out"]), float(q["base_z"]), float(q["peak_lo"]), float(q["peak_hi"]),
                       int(q["n_theta"]), int(q["n_r"]), int(q["seed"]), cls, notch=True)
        elif t == "cloud2":
            B.cloud(float(q["z"]), float(q["size"]))
    if LOOK_FROM and os.path.exists(LOOK_FROM):
        B.look = json.load(io.open(LOOK_FROM, encoding="utf-8")).get("look", {})
    B.raster()
    v3 = K.fit_oblique(250.0, ry=130.0)
    B.free_cam("v3", v3["loc"], v3["pitch"], v3["yaw"], v3["hfov"], kind="v3")
    B.free_cam("top", (0, 0, 900), -90.0, 90.0, 60.0, kind="aerial", ortho=560.0)
    B.drive_cam("d1", -203.0, 0.0, 0.0, z_floor=0.0, label="拠点 A の出撃点 → 東")
    B.drive_cam("d2", -127.0, 0.0, 0.0, z_floor=0.0, label="中央レーン → 東")
    B.drive_cam("d3", -147.0, 62.0, 0.0, z_floor=0.0, label="北レーン → 東")
    B.labels = [("コア", (0, 0, 24)), ("拠点 A", (-204, 0, 2)), ("拠点 B", (204, 0, 2)), ("サブ拠点 N", (0, 100, 2)), ("サブ拠点 S", (0, -98, 2))]
    return B


def _merge(dst, m):
    k0 = len(dst.P)
    dst.P += m.P
    dst.N += m.N
    dst.I += [i + k0 for i in m.I]
