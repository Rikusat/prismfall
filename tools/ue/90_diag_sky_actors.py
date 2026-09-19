# -*- coding: utf-8 -*-
"""90_diag_sky_actors.py — 🔴 診断専用（読むだけ・レベルを変更しない）

目的: **「スクショに月が写っている」の正体を推測でなく名指しする**（v62-12 §1）。
太陽（DirectionalLight）は v62-8 §3 で intensity 0 にした。それでも空に丸い光源が見える。
候補は ①別のライト ②SkyLight（0.20）の見え ③SkyAtmosphere の太陽ディスク
④スカイスフィアのマテリアルが描くディスク ⑤削除漏れ — **どれかを実データで決める**。

出すもの（すべて [SKYDIAG] タグ）:
  ・ライト系アクタの全列挙（クラス / 名前 / 強度 / 色 / 回転 / 可視）
  ・SkyAtmosphere / SkyLight / ExponentialHeightFog の有無と主要プロパティ
  ・スカイスフィア相当（巨大な球メッシュ）の列挙とマテリアル名
  ・"sun/moon/sky" を名前に含むアクタの全列挙

🔴 レベルを一切変更しない（set も destroy もしない）。実行しても成果物は出ない。
"""
import unreal

LEVEL = "/Game/XGear/Maps/XGear_F2"

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(s):
    unreal.log_warning("[SKYDIAG] " + s)


def prop(obj, name, default="?"):
    try:
        return obj.get_editor_property(name)
    except Exception:  # noqa: BLE001
        return default


def run():
    # 🔴 診断対象のレベルを明示的に開く（既定マップを測って「F2 にはこうある」と言わない）
    les.load_level(LEVEL)
    log("対象レベル = %s" % LEVEL)
    actors = list(eas.get_all_level_actors())
    log("レベル内アクタ総数 %d" % len(actors))

    # ---- ① ライト系の全列挙 ----
    n_light = 0
    for a in actors:
        cls = a.get_class().get_name()
        if "Light" not in cls:
            continue
        n_light += 1
        comp = prop(a, "light_component", None)
        inten = prop(comp, "intensity", "?") if comp else "?"
        color = prop(comp, "light_color", "?") if comp else "?"
        vis = a.is_hidden_ed() if hasattr(a, "is_hidden_ed") else "?"
        rot = a.get_actor_rotation()
        log("ライト %-26s %-22s 強度=%s 色=%s 回転=(p%.1f y%.1f) hiddenEd=%s"
            % (cls, a.get_actor_label(), inten, color, rot.pitch, rot.yaw, vis))
    log("ライト系アクタ %d 件" % n_light)

    # ---- ② 空系コンポーネント ----
    for a in actors:
        cls = a.get_class().get_name()
        if cls in ("SkyAtmosphere", "SkyLight", "ExponentialHeightFog", "VolumetricCloud",
                   "AtmosphericFog", "PostProcessVolume"):
            log("空系 %-22s %s" % (cls, a.get_actor_label()))
            if cls == "SkyAtmosphere":
                c = prop(a, "component", None)
                if c:
                    # 🔴 太陽ディスクはここが描く。DirectionalLight の intensity 0 でも
                    #    ディスクが残る経路があり得るので、実値を出す。
                    for p in ("multi_scattering_factor", "rayleigh_scattering_scale",
                              "mie_scattering_scale", "sky_luminance_factor"):
                        log("   SkyAtmosphere.%s = %s" % (p, prop(c, p)))

    # ---- ③ スカイスフィア相当（巨大な球メッシュ）----
    for a in actors:
        if not isinstance(a, unreal.StaticMeshActor):
            continue
        comp = a.static_mesh_component
        sm = prop(comp, "static_mesh", None)
        if not sm:
            continue
        try:
            b = a.get_actor_bounds(False)
            size = max(b[1].x, b[1].y, b[1].z) * 2.0 / 100.0   # m
        except Exception:  # noqa: BLE001
            size = -1.0
        name = sm.get_name()
        # 巨大（> 500m）か、名前が空を示すもの
        if size > 500.0 or any(k in name.lower() for k in ("sky", "sun", "moon", "dome")):
            mats = []
            try:
                for i in range(comp.get_num_materials()):
                    m = comp.get_material(i)
                    mats.append(m.get_name() if m else "None")
            except Exception:  # noqa: BLE001
                pass
            log("巨大/空メッシュ %-28s mesh=%-24s 実寸=%.0fm 材=%s"
                % (a.get_actor_label(), name, size, ",".join(mats) or "?"))

    # ---- ④ 名前に sun/moon/sky を含むアクタ ----
    for a in actors:
        lab = a.get_actor_label().lower()
        if any(k in lab for k in ("sun", "moon", "sky", "月")):
            log("名前一致 %-30s class=%s" % (a.get_actor_label(), a.get_class().get_name()))

    log("診断おわり（レベルは変更していない）")


run()
