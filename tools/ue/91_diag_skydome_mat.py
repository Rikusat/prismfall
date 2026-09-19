# -*- coding: utf-8 -*-
"""91_diag_skydome_mat.py — 🔴 診断専用（読むだけ）: 「月」の描画元を 1 つに絞る

90 番で候補が 2 つに絞れた:
  ① `SM_SkySphere`（実寸 32768m）の材 `M_SimpleSkyDome`
  ② `SkyAtmosphere`（太陽ディスクを描きうる。ただし DirectionalLight は intensity 0）

本スクリプトは **①の材が何を描いているか**をパラメータとノード種別で出す。
「丸い光源」を描く材なら、Sun/Moon/Disk 系のパラメータかテクスチャを持つはず。

🔴 レベルも材も変更しない。
"""
import unreal

LEVEL = "/Game/XGear/Maps/XGear_F2"
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary


def log(s):
    unreal.log_warning("[SKYMAT] " + s)


def dump_material(mat, tag):
    log("%s = %s (class=%s / path=%s)" % (tag, mat.get_name(), mat.get_class().get_name(),
                                          mat.get_path_name()))
    base = mat
    if isinstance(mat, unreal.MaterialInstance):
        try:
            base = mat.get_editor_property("parent")
            log("   親マテリアル = %s" % (base.get_name() if base else "None"))
        except Exception as e:  # noqa: BLE001
            log("   親取得不可 %r" % (e,))
    # スカラー / ベクター / テクスチャのパラメータ名を全部出す
    for kind, fn in (("scalar", unreal.MaterialEditingLibrary.get_scalar_parameter_names),
                     ("vector", unreal.MaterialEditingLibrary.get_vector_parameter_names),
                     ("texture", unreal.MaterialEditingLibrary.get_texture_parameter_names)):
        try:
            names = fn(base)
        except Exception as e:  # noqa: BLE001
            log("   %s パラメータ取得不可 %r" % (kind, e))
            continue
        for n in names:
            v = "?"
            try:
                if kind == "scalar":
                    v = unreal.MaterialEditingLibrary.get_material_default_scalar_parameter_value(base, n)
                elif kind == "vector":
                    v = unreal.MaterialEditingLibrary.get_material_default_vector_parameter_value(base, n)
                else:
                    t = unreal.MaterialEditingLibrary.get_material_default_texture_parameter_value(base, n)
                    v = t.get_name() if t else "None"
            except Exception:  # noqa: BLE001
                pass
            log("   %-8s %-34s = %s" % (kind, n, v))


def run():
    les.load_level(LEVEL)
    # ---- ① スカイスフィアの材 ----
    for a in eas.get_all_level_actors():
        if a.get_actor_label() != "SM_SkySphere":
            continue
        comp = a.static_mesh_component
        log("SM_SkySphere 位置=%s 回転=%s" % (a.get_actor_location(), a.get_actor_rotation()))
        for i in range(comp.get_num_materials()):
            m = comp.get_material(i)
            if m:
                dump_material(m, "スロット%d" % i)
    # ---- ② SkyAtmosphere と DirectionalLight の「ディスク」関連 ----
    for a in eas.get_all_level_actors():
        cls = a.get_class().get_name()
        if cls == "DirectionalLight":
            c = a.get_editor_property("light_component")
            for p in ("intensity", "atmosphere_sun_light", "atmosphere_sun_disk_color_scale",
                      "forward_shading_priority", "cast_shadows",
                      "atmosphere_sun_light_index", "per_pixel_atmosphere_transmittance"):
                try:
                    log("DirectionalLight.%s = %s" % (p, c.get_editor_property(p)))
                except Exception:  # noqa: BLE001
                    log("DirectionalLight.%s = (プロパティ無し)" % p)
    log("診断おわり")


run()
