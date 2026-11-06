# -*- coding: utf-8 -*-
"""
17_build_cc_basin.py — CORE CONQUEST の盤面を手続き生成する（C-2 / 盤面 A = 平坦・並行 3 レーン）

  一方向工程: data/cc_<名前>.txt（真実源）→ tools/cc_layout.py --emit → data/cc_<名前>.build.json（生成物）→ このスクリプト
  🔴 入力は生成物の JSON だけ。配置の数をここに書かない（盤面を足す = 配置ファイルを足す）。data/cc_*.build.json を全部建てる。
  🔴 PRISMFALL の住人（XGearWarden / XGearMob / XGearPickup）を 1 体も置かない。GameMode = XGearCCGameMode。
     10_build_f2.py は Warden と Mob をレベルに置く（:1367-1410）= CC のレベルに無いことが保証の一部（REPORT_C1 §2.2 ④）。
  🔴 資産（炉座・遮蔽・標・結晶）は Ric が生成中 = 届くまでは手続き生成の仮の形（箱と柱。球・円盤は使わない）。
     当たり（箱）は配置ファイルの寸法そのもの。資産が届いたら見た目だけ差し替える（当たりは変えない = R-3）。
  空・霧・露出は 10_build_f2.py と同じ値（世界の見え = 全モード共通）。材は /Game/XGear/CC/Materials/M_CC_*（F-2 の材に触らない）。

  ついでに機体を測る: /Game/XGear/AI/CC_* のメッシュの頂点から機首の向きを出し、Content/XGear/Data/cc_gears.gen.txt に書く
  （C++ の機体が読む。取込のあとの UE の中の向きを、推測でなく実測で渡す）。
"""
import glob
import json
import math
import os
import traceback

import unreal

VER = "C-2"
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
TEMPLATE = "/Engine/Maps/Templates/Template_Default"
MAT_DIR = "/Game/XGear/CC/Materials"
AI_ROOT = "/Game/XGear/AI"
GM_CLASS = "/Script/XGear5.XGearCCGameMode"
M2CM = 100.0
PFX = "CC_"

# 空・霧・露出 = 10_build_f2.py の SKY と同じ値（世界の見え）。太陽 0・環境光 0.20・手動露出 EV 1.0
SKY = dict(sun_intensity=0.0, skylight_intensity=0.20, fog_density=0.007, fog_color=(0.10, 0.06, 0.24),
           fog_height_falloff=0.22, exposure_ev=1.0, bloom=1.5, exposure_ev_physical_fallback=10.5)
NEUTRAL = (0.85, 0.88, 1.00)
LAMP_CD = 300.0        # 道標の灯（無彩色・弱い）。カンデラ。1,200（F-2 の道標と同じ量）は高さ 7m だと床の照り返しが白飛びした = 実写で確認
LAMP_RADIUS_M = 22.0
ZONE_LINE_N = 72       # 制圧エリアの縁の線（細い線 = docs/13 §25.1 の対象外）
RELIC_H_M = 8.0        # コアの芯（RELIC_01）の高さ

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning(f"=== 17_build_cc_basin {VER} START ===")


def make_simple_mat(name, base_rgb, rough, metal=0.0, emis_rgb=None, emis_k=0.0):
    """単色の材（10_build_f2.py の make_simple_mat と同じ作り。毎回作り直す = 値の改訂が必ず反映される）"""
    path = f"{MAT_DIR}/{name}"
    if eal.does_asset_exist(path):
        eal.delete_asset(path)
    m = at.create_asset(name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    c = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, -200)
    c.set_editor_property("constant", unreal.LinearColor(*base_rgb, 1.0))
    mel.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 0)
    r.set_editor_property("r", rough)
    mel.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mt = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 100)
    mt.set_editor_property("r", metal)
    mel.connect_material_property(mt, "", unreal.MaterialProperty.MP_METALLIC)
    if emis_rgb:
        e = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 250)
        e.set_editor_property("constant", unreal.LinearColor(emis_rgb[0] * emis_k, emis_rgb[1] * emis_k,
                                                            emis_rgb[2] * emis_k, 1.0))
        mel.connect_material_property(e, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    eal.save_asset(path)
    return m


def try_props(obj, pairs, label):
    for nm, v in pairs:
        try:
            obj.set_editor_property(nm, v)
        except Exception as e:  # noqa: BLE001
            unreal.log_warning(f"{label}.{nm} 設定不可: {e!r}")


def ue_xyz(x, y, z_m):
    """盤面の座標（m・x 東・y 北）→ UE（cm）。X = x / Y = −y（上から見て図と同じ向き）"""
    return unreal.Vector(x * M2CM, -y * M2CM, z_m * M2CM)


def spawn_box(label, mesh, x, y, z_m, scale, yaw_map=0.0, mat=None, hidden=False, tags=None, collide=True):
    # ⚠ unreal.Rotator の位置引数は (roll, pitch, yaw)。キーワードで渡す
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, ue_xyz(x, y, z_m),
                                   unreal.Rotator(roll=0.0, pitch=0.0, yaw=-yaw_map))
    a.set_actor_label(label)
    a.static_mesh_component.set_static_mesh(mesh)
    a.set_actor_scale3d(unreal.Vector(*scale))
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    if mat:
        a.static_mesh_component.set_material(0, mat)
    if hidden:
        a.set_actor_hidden_in_game(True)
    if tags:
        a.set_editor_property("tags", [unreal.Name(t) for t in tags])
    if not collide:
        a.set_actor_enable_collision(False)
    return a


def mesh_points(mesh):
    """メッシュの頂点（UE のローカル座標 cm）。取れなければ None"""
    try:
        res = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(mesh, 0, 0)
        verts = res[0]
        if verts and len(verts) > 100:
            return [(v.x, v.y, v.z) for v in verts]
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[17] ProceduralMeshLibrary で頂点を取れない: {e!r}")
    try:
        smd = mesh.get_static_mesh_description(0)
        n = smd.get_vertex_count()
        out = []
        for i in range(n):
            vid = unreal.VertexID()
            vid.set_editor_property("id_value", i)
            p = smd.get_vertex_position(vid)
            out.append((p.x, p.y, p.z))
        if len(out) > 100:
            return out
    except Exception as e:  # noqa: BLE001
        unreal.log_warning(f"[17] StaticMeshDescription で頂点を取れない: {e!r}")
    return None


def measure_gear(mesh):
    """機首の向き（UE のローカル）を形から出す。tools/cc_gear_intake.py と同じ測り方（左右対称の面 → 長手 → 細く低い端）"""
    P = mesh_points(mesh)
    bb = mesh.get_bounding_box()
    ext = ((bb.max.x - bb.min.x), (bb.max.y - bb.min.y), (bb.max.z - bb.min.z))
    if not P:
        return None, ext
    cx, cy = (bb.max.x + bb.min.x) / 2, (bb.max.y + bb.min.y) / 2
    Q = [(p[0] - cx, p[1] - cy, p[2]) for p in P]
    n = 64
    half = max(ext[0], ext[1]) / 2 * 1.02
    occ = set((min(n - 1, max(0, int((x / half * 0.5 + 0.5) * n))), min(n - 1, max(0, int((y / half * 0.5 + 0.5) * n))))
              for x, y, _z in Q)
    mx = set((n - 1 - u, v) for u, v in occ)
    my = set((u, n - 1 - v) for u, v in occ)
    sx = len(occ & mx) / max(1, len(occ | mx))      # 面 X = 0 で鏡映 → 一致するなら長手 = Y
    sy = len(occ & my) / max(1, len(occ | my))      # 面 Y = 0 で鏡映 → 一致するなら長手 = X
    ax = 1 if sx >= sy else 0
    other = 0 if ax == 1 else 1
    L = ext[ax]

    def end(side):
        E = [q for q in Q if (q[ax] <= -L / 2 + 0.15 * L if side < 0 else q[ax] >= L / 2 - 0.15 * L)]
        if not E:
            return 1e9
        return (max(e[other] for e in E) - min(e[other] for e in E)) * (max(e[2] for e in E) - min(e[2] for e in E))

    am, ap = end(-1), end(+1)
    nose = ("+" if ap < am else "-") + "XY"[ax]
    ratio = max(am, ap) / max(min(am, ap), 1e-9)
    return {"nose": nose, "ratio": ratio, "sym_x": sx, "sym_y": sy, "n": len(Q)}, ext


YAW_FIX = {"+X": 0.0, "+Y": -90.0, "-X": 180.0, "-Y": 90.0}   # 機首を +X へ向けるヨー（UE: +X → +Y が正）


def build_one(js_path):
    js = json.load(open(js_path, encoding="utf-8"))
    level = js["level"]
    rep = {}
    if eal.does_asset_exist(level):
        les.load_level(level)
        removed = 0
        for a in list(eas.get_all_level_actors()):
            if a.get_actor_label().startswith(PFX):
                eas.destroy_actor(a)
                removed += 1
        unreal.log(f"既存レベルを再構築（{PFX} アクタ {removed} 体を削除）: {level}")
    else:
        assert les.new_level_from_template(level, TEMPLATE), "テンプレートからのレベル作成に失敗"
        for a in list(eas.get_all_level_actors()):
            if a.get_actor_label() == "Floor":
                eas.destroy_actor(a)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

    m_floor = make_simple_mat("M_CC_Floor", (0.055, 0.052, 0.075), 0.28, metal=0.45)
    m_wall = make_simple_mat("M_CC_Wall", (0.030, 0.028, 0.042), 0.60, metal=0.20)
    m_cover = make_simple_mat("M_CC_Cover", (0.105, 0.100, 0.135), 0.50, metal=0.30)
    m_mark = make_simple_mat("M_CC_Mark", (0.130, 0.125, 0.160), 0.45, metal=0.40)
    m_rib = make_simple_mat("M_CC_CradleTemp", (0.060, 0.055, 0.080), 0.40, metal=0.55)
    m_line = make_simple_mat("M_CC_ZoneLine", (0.02, 0.02, 0.03), 0.3, emis_rgb=NEUTRAL, emis_k=1.6)
    # 制圧エリアの床 = 拡散の板（発光しない）。走る面（M_CC_Floor）は鏡に近く、当たった光が面として読めない
    #   （照り返しが光源の鏡像の位置に出る = 実写で確認）。コアの灯の届く範囲を床で読ませるため、ここだけ粗い非金属にする。
    #   🔴 光る面を貼るのではない（docs/13 §25.3: 光源が在る・縁は減衰でぼける・遮蔽で欠ける）。
    m_zone = make_simple_mat("M_CC_ZoneFloor", (0.150, 0.150, 0.165), 0.80, metal=0.0)
    CUBE = eal.load_asset("/Engine/BasicShapes/Cube")
    CYL = eal.load_asset("/Engine/BasicShapes/Cylinder")
    P = js["params"]
    zone_r, spire_r, spire_h = float(P["zone_r"]), float(P["spire_r"]), float(P.get("spire_h", 18))
    x0, x1, y0, y1 = js["bounds"]

    # ---- 床（1 枚・上面 z = 0・XG_DECK）----
    pad = 14.0
    spawn_box(PFX + "FLOOR", CUBE, (x0 + x1) / 2, (y0 + y1) / 2, -0.30,
              ((x1 - x0) + 2 * pad, (y1 - y0) + 2 * pad, 0.6), mat=m_floor, tags=["XG_DECK"])
    # ---- 壁（境界の線分ごとの箱）----
    for i, w in enumerate(js["walls"]):
        spawn_box(f"{PFX}WALL_{i:03d}", CUBE, w["cx"], w["cy"], w["h"] / 2, (w["len"], w["thick"], w["h"]),
                  yaw_map=w["yaw"], mat=m_wall, tags=["XG_WALL"])
    rep["walls"] = len(js["walls"])
    # ---- 外周の保険（見えない壁）----
    for label, cx, cy, sx, sy in (("N", (x0 + x1) / 2, y1 + pad, (x1 - x0) + 2 * pad + 2, 1.0),
                                  ("S", (x0 + x1) / 2, y0 - pad, (x1 - x0) + 2 * pad + 2, 1.0),
                                  ("E", x1 + pad, (y0 + y1) / 2, 1.0, (y1 - y0) + 2 * pad + 2),
                                  ("W", x0 - pad, (y0 + y1) / 2, 1.0, (y1 - y0) + 2 * pad + 2)):
        spawn_box(f"{PFX}OUTER_{label}", CUBE, cx, cy, 10.0, (sx, sy, 20.0), hidden=True, tags=["XG_WALL"])
    # ---- 遮蔽 ----
    n_cov = 0
    for c in js["covers"]:
        if c["kind"] == "box":
            spawn_box(f"{PFX}COVER_{c['name']}", CUBE, c["cx"], c["cy"], c["h"] / 2, (c["len"], c["thick"], c["h"]),
                      yaw_map=c["yaw"], mat=m_cover, tags=["XG_COVER", "CC_ASSET_" + c["asset"]])
        else:
            # コアの炉座: 当たりは見えない円柱（半径 = spire_r）。見えは下の仮の肋（箱）
            spawn_box(f"{PFX}COVER_{c['name']}", CYL, c["cx"], c["cy"], c["h"] / 2, (2 * c["r"], 2 * c["r"], c["h"]),
                      hidden=True, tags=["XG_COVER", "CC_ASSET_" + c["asset"]])
        n_cov += 1
    rep["covers"] = n_cov
    # ---- コアの見え（資産が届くまでの仮 = 肋 5 本 + 台。球・円盤・輪ではない）+ 芯の RELIC ----
    core = [s for s in js["sites"] if s["kind"] == "core"][0]
    spawn_box(PFX + "CORE_BASE", CUBE, core["x"], core["y"], 0.6, (2 * spire_r * 0.92, 2 * spire_r * 0.92, 1.2),
              yaw_map=22.5, mat=m_rib, collide=False)
    for k, hh in enumerate((spire_h, spire_h * 0.80, spire_h * 0.93, spire_h * 0.74, spire_h * 0.87)):
        a = math.radians(18 + 72 * k)
        spawn_box(f"{PFX}CORE_RIB_{k}", CUBE, core["x"] + spire_r * 0.78 * math.cos(a), core["y"] + spire_r * 0.78 * math.sin(a),
                  hh / 2, (1.5, 0.9, hh), yaw_map=math.degrees(a), mat=m_rib, collide=False)
    relic = None
    for p in (eal.list_assets(AI_ROOT + "/RELIC_01", recursive=True) or []):
        if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
            relic = eal.load_asset(p)
            break
    assert relic, "RELIC_01 のメッシュが無い（02_import_ai_assets の後に走らせる）"
    rb = relic.get_bounding_box()
    r_h = max(rb.max.z - rb.min.z, 1.0)
    r_s = RELIC_H_M * M2CM / r_h
    ra = eas.spawn_actor_from_class(unreal.StaticMeshActor,
                                    unreal.Vector(core["x"] * M2CM - (rb.max.x + rb.min.x) / 2 * r_s,
                                                  -core["y"] * M2CM - (rb.max.y + rb.min.y) / 2 * r_s,
                                                  3.0 * M2CM - rb.min.z * r_s),
                                    unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
    ra.set_actor_label(PFX + "CORE_RELIC")
    ra.static_mesh_component.set_static_mesh(relic)
    ra.set_actor_scale3d(unreal.Vector(r_s, r_s, r_s))
    ra.static_mesh_component.set_mobility(unreal.ComponentMobility.STATIC)
    ra.set_actor_enable_collision(False)
    rep["relic"] = f"RELIC_01 高さ {RELIC_H_M}m（等倍 ×{r_s:.2f}）"
    # ---- 制圧エリアの床（拡散の板・厚さ 2cm・当たりなし）----
    spawn_box(PFX + "ZONE_FLOOR", CYL, core["x"], core["y"], 0.01, (2 * zone_r, 2 * zone_r, 0.02), mat=m_zone, collide=False)
    # ---- 制圧エリアの縁（細い線。灯の届く範囲と同じ半径 = R-3）----
    seg = 2 * math.pi * zone_r / ZONE_LINE_N
    for k in range(ZONE_LINE_N):
        a = 2 * math.pi * (k + 0.5) / ZONE_LINE_N
        spawn_box(f"{PFX}ZONE_{k:02d}", CUBE, core["x"] + zone_r * math.cos(a), core["y"] + zone_r * math.sin(a), 0.02,
                  (seg * 1.03, 0.15, 0.05), yaw_map=math.degrees(a) + 90.0, mat=m_line, collide=False)
    # ---- 標（資産が届くまでの仮 = 柱）----
    for mk in js["marks"]:
        spawn_box(f"{PFX}MARK_{mk['name']}", CUBE, mk["x"], mk["y"], mk["h"] / 2, (mk["w"], mk["w"], mk["h"]),
                  yaw_map=45.0, mat=m_mark, tags=["XG_COVER", "CC_ASSET_" + mk["asset"]])
    rep["marks"] = len(js["marks"])
    # ---- 道標の灯（無彩色・弱い）----
    for lp in js["lamps"]:
        li = eas.spawn_actor_from_class(unreal.PointLight, ue_xyz(lp["x"], lp["y"], lp["h"]), unreal.Rotator(0, 0, 0))
        li.set_actor_label(f"{PFX}LAMP_{lp['name']}")
        lc = li.get_editor_property("point_light_component")
        try_props(lc, [("intensity_units", unreal.LightUnits.CANDELAS), ("intensity", LAMP_CD),
                       ("light_color", unreal.Color(r=int(NEUTRAL[0] * 255), g=int(NEUTRAL[1] * 255),
                                                    b=int(NEUTRAL[2] * 255), a=255)),
                       ("attenuation_radius", LAMP_RADIUS_M * M2CM), ("cast_shadows", False)], lp["name"])
    rep["lamps"] = len(js["lamps"])

    # ---- 空・霧・露出（10_build_f2.py :985-1045 と同じ）----
    for a in list(eas.get_all_level_actors()):
        cls = a.get_class().get_name()
        if cls == "VolumetricCloud":
            eas.destroy_actor(a)
        elif cls == "DirectionalLight":
            try_props(a.get_editor_property("light_component"), [("intensity", SKY["sun_intensity"])], "Sun")
        elif cls == "SkyLight":
            c = a.get_editor_property("light_component")
            try_props(c, [("intensity", SKY["skylight_intensity"])], "SkyLight")
            try:
                c.recapture_sky()
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"SkyLight recapture 不可: {e!r}")
        elif cls == "ExponentialHeightFog":
            try_props(a.get_editor_property("component"),
                      [("fog_density", SKY["fog_density"]), ("fog_height_falloff", SKY["fog_height_falloff"]),
                       ("fog_inscattering_luminance", unreal.LinearColor(*SKY["fog_color"], 1.0)),
                       ("enable_volumetric_fog", False)], "Fog")
        elif cls == "PostProcessVolume" and a.get_actor_label().startswith(PFX):
            eas.destroy_actor(a)
    ppv = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    ppv.set_actor_label(PFX + "PPV")
    ppv.set_editor_property("unbound", True)
    s = ppv.settings
    s.override_auto_exposure_method = True
    s.auto_exposure_method = unreal.AutoExposureMethod.AEM_MANUAL
    s.override_auto_exposure_bias = True
    s.override_bloom_intensity = True
    s.bloom_intensity = SKY["bloom"]
    ev = SKY["exposure_ev"]
    try:
        s.override_auto_exposure_apply_physical_camera_exposure = True
        s.auto_exposure_apply_physical_camera_exposure = False
    except Exception as e:  # noqa: BLE001
        ev = SKY["exposure_ev_physical_fallback"]
        unreal.log_warning(f"apply_physical_camera_exposure 設定不可（{e!r}）→ EV {ev}")
    s.auto_exposure_bias = ev
    ppv.settings = s

    # ---- GameMode / PlayerStart（チーム A の 1 番機の出撃点）----
    gm_cls = unreal.load_class(None, GM_CLASS)
    assert gm_cls, f"{GM_CLASS} がロードできない — cpp_src をビルドしてから実行"
    ws = unreal.GameplayStatics.get_actor_of_class(world, unreal.WorldSettings)
    ws.set_editor_property("default_game_mode", gm_cls)
    sp = [q for q in js["spawns"] if q["team"] == "A"][0]
    loc = ue_xyz(sp["x"], sp["y"], 1.5)
    rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=-sp["yaw"])
    starts = [a for a in eas.get_all_level_actors() if isinstance(a, unreal.PlayerStart)]
    if starts:
        starts[0].set_actor_location_and_rotation(loc, rot, False, False)
        for extra in starts[1:]:
            eas.destroy_actor(extra)
    else:
        eas.spawn_actor_from_class(unreal.PlayerStart, loc, rot)

    # ---- 🔴 PRISMFALL の住人が居ないこと（保証の一部）----
    bad = {}
    n_all = 0
    for a in eas.get_all_level_actors():
        n_all += 1
        cn = a.get_class().get_name()
        if cn.startswith("XGear"):
            bad[cn] = bad.get(cn, 0) + 1
    assert not bad, f"🔴 CC のレベルに XGear* のアクタが置かれている: {bad}"
    les.save_current_level()
    unreal.log_warning(f"[17] {level}: 壁 {rep['walls']} / 遮蔽 {rep['covers']} / 標 {rep['marks']} / 道標の灯 {rep['lamps']} / "
                       f"縁の線 {ZONE_LINE_N} / {rep['relic']} ｜ 全アクタ {n_all} ｜ XGear* のアクタ 0 体 ✅ ｜ GameMode = {GM_CLASS}")
    return rep


def measure_gears():
    """/Game/XGear/AI/CC_* の機体を測って Content/XGear/Data/cc_gears.gen.txt に書く"""
    rows, bad = [], []
    keys = sorted({p.split("/")[4] for p in (eal.list_assets(AI_ROOT, recursive=True) or []) if p.startswith(AI_ROOT + "/CC_")})
    for key in keys:
        mesh = None
        for p in (eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []):
            if eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh":
                mesh = eal.load_asset(p)
                break
        if not mesh:
            continue
        m, ext = measure_gear(mesh)
        if not m:
            bad.append(f"{key}: 頂点を取れない")
            continue
        fix = YAW_FIX[m["nose"]]
        rows.append((key, fix, ext, m))
        unreal.log_warning(f"[CC-GEAR-MEASURE] {key}: UE のローカルで 寸法 X {ext[0]:.1f} / Y {ext[1]:.1f} / Z {ext[2]:.1f} cm ｜ "
                           f"対称の一致率 面X=0 {m['sym_x']:.2f}・面Y=0 {m['sym_y']:.2f} ｜ 機首 = {m['nose']}"
                           f"（両端の断面の比 {m['ratio']:.1f} 倍{'' if m['ratio'] >= 4 else ' = 🔴 差が小さい'}）→ 機首を +X へ向ける回転 {fix:+.0f}° ｜ 頂点 {m['n']}")
    assert rows, "🔴 CC の機体が 1 機も取り込まれていない（/Game/XGear/AI/CC_*）— tools/cc_gear_intake.py → 02_import_ai_assets"
    assert not bad, f"🔴 機体を測れない: {bad}"
    fixes = sorted({r[1] for r in rows})
    if len(fixes) > 1:
        # 受け入れ（cc_gear_intake）は全機の機首を glTF の +Z にそろえている。UE の中で割れたら、どちらかの判定が違う
        unreal.log_warning(f"[CC-GEAR-MEASURE] 🔴 機首の補正が機体ごとに違う（{fixes}）= 受け入れの判定と UE の中の判定が合っていない。確認部屋で前後を見る")
    out_dir = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "XGear", "Data")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "cc_gears.gen.txt")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# 生成物（17_build_cc_basin.py が UE の中でメッシュを測って書く）。手で直さない\n")
        fh.write("# 鍵 | 機首を +X へ向ける回転° | 寸法 X cm | Y cm | Z cm | 機首（UE のローカル）| 両端の断面の比\n")
        for key, fix, ext, m in rows:
            fh.write(f"{key}|{fix:.0f}|{ext[0]:.1f}|{ext[1]:.1f}|{ext[2]:.1f}|{m['nose']}|{m['ratio']:.1f}\n")
    unreal.log_warning(f"[CC-GEAR-MEASURE] {len(rows)} 機 → {out}")
    return len(rows)


build_error = None
try:
    jsons = sorted(glob.glob(os.path.join(REPO, "data", "cc_*.build.json")))
    assert jsons, "data/cc_*.build.json が無い（tools/cc_layout.py --emit を先に）"
    n_gear = measure_gears()
    for jp in jsons:
        build_one(jp)
except Exception:  # noqa: BLE001
    build_error = traceback.format_exc()
    unreal.log_error("🔴 構築中に例外:\n" + build_error)
finally:
    if build_error:
        unreal.log_error(f"=== 17_build_cc_basin {VER} END（🔴 例外あり — トレースバックを CC へ） ===")
    else:
        unreal.log_warning(f"=== 17_build_cc_basin {VER} END（正常終了・保存済み） ===")
