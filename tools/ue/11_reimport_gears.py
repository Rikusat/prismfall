"""
11_reimport_gears.py — v10.2: 軸正規化済み機体の再インポート + 発光マスク材の適用（UE エディタで実行・冪等）

前提: `py -3 tools/conform_gear_axis.py`（軸正規化）と `py -3 tools/gen_emissive_mask.py`（マスク生成）
      を実行済み。ready の f2 コンテンツ列で 10_build_f2.py の**後**に走らせる。

やること:
  ① assets/ai_processed/GM_*_ai.glb を **replace_existing で再インポート**（軸正規化を UE 資産へ反映）
  ② emissive_masks/*_emask.png を Texture2D として取り込み（sRGB off / Grayscale）
  ③ マスター材 `M_XG_GearMask`（emissive = BaseColor × Mask × GearEmissiveMul）を作り、
     機体ごとの MIC を割り当てる（案D = docs/16 §8h）。PE/Guardian の彩度キー材には触らない
"""

import os
import traceback

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
PROC = os.path.join(REPO, "assets", "ai_processed")
MASKS = os.path.join(PROC, "emissive_masks")
AI_ROOT = "/Game/XGear/AI"
MAT_DIR = "/Game/XGear/Materials"

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()
mel = unreal.MaterialEditingLibrary

unreal.log_warning("=== 11_reimport_gears v1 START（軸正規化の反映 + 発光マスク材） ===")
err = None
try:
    # 🔴 v111 §2 の真因: ここが `GM_` で始まる名だけを拾っていたため、
    #   **GEAR_08 の発光 MIC（MI_GearMask4_GEAR_08）が生成されず**、
    #   実行時に `LoadPackage: SkipPackage: … does not exist` → **常に消灯**になっていた。
    #   🔴 係数（v108 の ×0.35）が原因ではない — **適用先そのものが無かった**。
    #   機体の命名は GM_* と GEAR_* が混在するので、**両方を拾う**。
    # 🔴 v182: **4 度目の同型事故**（v111 / v115 / v119 / v182）。
    #   前方一致をここに書くのをやめ、判定を data/evo_models.txt + 旧命名の
    #   1 本（tools/xgear_gear_keys.py と同じ規則）へ寄せる。
    #   新しい家族（LEVIATHAN* / INFINITY*_SLP / DISASTAR*_SLP）は命名が違うので
    #   前方一致から漏れ、**MIC が作られず親材の既定マスク（他機のマスク）を着ていた**
    #   = Ric 実走「infinity / disastar が leviathan と同じ光」の正体。
    LEGACY_PREFIXES = ("GM_", "GEAR_")
    _reg = set()
    _regpath = os.path.join(REPO, "data", "evo_models.txt")
    if os.path.exists(_regpath):
        for _line in open(_regpath, encoding="utf-8", errors="replace"):
            _s = _line.strip()
            _cand = _s.startswith("#") and "|" in _s
            if _cand:
                _s = _s[1:].strip()
            elif not _s or _s.startswith("#"):
                continue
            _f = _s.split("|")
            if len(_f) < 3 or not _f[2].strip().endswith(".glb"):
                continue
            _reg.add(os.path.splitext(_f[2].strip())[0].upper().replace("-", "_"))
    _all = sorted(f.replace("_ai.glb", "") for f in os.listdir(PROC) if f.endswith("_ai.glb"))
    keys = [k for k in _all if k.startswith(LEGACY_PREFIXES) or k in _reg]
    _skipped = [k for k in _all if k not in keys]
    unreal.log_warning(f"[GEAR] 対象 {len(keys)} 機: {', '.join(keys)}")
    # 🔴 対象外は**必ず名前で列挙する**（silent skip の禁止 / docs/13 §12）
    unreal.log_warning(f"[GEAR] 🔴 機体として扱わなかったもの {len(_skipped)} 件: "
                       f"{', '.join(_skipped) if _skipped else '（無し）'}")

    # ---- ① 機体 glb の再インポート（軸正規化済み・**冪等**） ---------------------------
    # 🔴 罠（実測 2026-08-17）: 既取込の資産へ同一セッションで再インポートを重ねると
    #    テクスチャが "exists but was not able to be loaded" になり材の割当が全滅する。
    #    → **glb が変わった時だけ**再取込する（環境変数 XG_REIMPORT=1 で強制）。
    force_re = os.environ.get("XG_REIMPORT", "") == "1"
    # 🔴 v119: **強制再取込を鍵で絞れる**ようにする。
    #   理由 = 上の罠（同一セッションで全機を再取込するとテクスチャが
    #   "exists but was not able to be loaded" になり材の割当が全滅する）を v119 で実際に踏んだ。
    #   向きを直したのは GEAR_08 / GEAR_09 の 2 機だけなので、**2 機だけ**入れ替えれば足りる。
    #   例: `XG_REIMPORT=1 XG_REIMPORT_KEYS=GEAR_08,GEAR_09`
    force_keys = [k.strip() for k in os.environ.get("XG_REIMPORT_KEYS", "").split(",") if k.strip()]
    n_re, n_skip = 0, 0
    for key in keys:
        has_mesh = any(eal.find_asset_data(p).asset_class_path.asset_name == "StaticMesh"
                       for p in (eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []))
        want_force = force_re and (not force_keys or key in force_keys)
        if has_mesh and not want_force:
            n_skip += 1
            continue
        src = os.path.join(PROC, f"{key}_ai.glb")
        task = unreal.AssetImportTask()
        task.filename = src
        task.destination_path = f"{AI_ROOT}/{key}"
        task.automated = True
        task.save = True
        task.replace_existing = True
        at.import_asset_tasks([task])
        n_re += 1
    unreal.log_warning(f"[11] 機体 glb 取込 {n_re} 件 / スキップ {n_skip} 件"
                       f"（既取込は XG_REIMPORT=1 で強制再取込）")

    # ---- ② 発光マスク PNG の取り込み ---------------------------------------------------
    mask_tex = {}
    for key in keys:
        png = os.path.join(MASKS, f"{key}_emask.png")
        if not os.path.exists(png):
            # 🔴 v115: Warning → **Error**。マスクが無い機体は MIC の EmissiveMask が未設定になり、
            #   **親材の既定（= 先頭機体のマスク）を着る**。つまり「光らない」ではなく
            #   「**他機のマスクで光る**」という、目視では気づきにくい壊れ方をする。
            #   GEAR_08 が実際にこの状態で v107〜v114 を通過していた。
            unreal.log_error(f"[11] 🔴 {key}: **発光マスクが無い** → MIC は親材の既定マスク"
                             f"（= 他機のマスク）を着る。`py -3 tools/gen_emissive_mask.py` を走らせること")
            continue
        dest = f"{AI_ROOT}/{key}/masks"
        asset_path = f"{dest}/{key}_emask"
        if not eal.does_asset_exist(asset_path):
            t = unreal.AssetImportTask()
            t.filename = png
            t.destination_path = dest
            t.automated = True
            t.save = True
            t.replace_existing = True
            at.import_asset_tasks([t])
        if eal.does_asset_exist(asset_path):
            tex = eal.load_asset(asset_path)
            try:
                tex.set_editor_property("srgb", False)
                tex.set_editor_property("compression_settings",
                                        unreal.TextureCompressionSettings.TC_GRAYSCALE)
                eal.save_loaded_asset(tex)
            except Exception as e:  # noqa: BLE001
                unreal.log_warning(f"[11] {key} マスク設定調整不可: {e!r}")
            mask_tex[key] = tex
    unreal.log_warning(f"[11] 発光マスク取り込み {len(mask_tex)}/{len(keys)}")

    # ---- ③ マスター材 M_XG_GearMask（v10.2 修正: 既定テクスチャ + サンプラー型を実物に合わせる）
    # 🔴 罠（実測 2026-08-17）: TextureSampleParameter2D に既定テクスチャを与えないと
    #    /Engine/.../DefaultTexture(Color) が入り、Normal 宣言と型が食い違って
    #    **マテリアル全体がコンパイル失敗**する（＝機体が発光しない真因だった）。
    def find_tex(key):
        base = orm = nrm = mask = None
        for tp in (eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []):
            if eal.find_asset_data(tp).asset_class_path.asset_name != "Texture2D":
                continue
            nm = tp.rsplit("/", 1)[-1].lower()
            try:
                # 🔴 罠（真因 / 実測 2026-08-17）: "NormalGL_..." は "orm" を部分一致で含む
                #    （n-ORM-algl）→ 法線が ORM スロットに入り、サンプラー型不整合で
                #    **材が Default Material に落ちていた**。normal を先に判定する
                if "emask" in nm:
                    mask = eal.load_asset(tp)
                elif "normal" in nm and nrm is None:
                    nrm = eal.load_asset(tp)
                elif "orm" in nm and orm is None:
                    orm = eal.load_asset(tp)
                elif "color" in nm and base is None:
                    base = eal.load_asset(tp)
            except Exception as e:  # noqa: BLE001  ロード失敗は致命化させない
                unreal.log_warning(f"[11] {key} テクスチャ読込失敗 {nm}: {e!r}")
        return base, orm, nrm, mask

    def sampler_of(tex, prefer_linear=False, grayscale=False):
        S = unreal.MaterialSamplerType
        try:
            srgb = tex.get_editor_property("srgb")
        except Exception:  # noqa: BLE001
            srgb = True
        if grayscale:
            return S.SAMPLERTYPE_GRAYSCALE if srgb else S.SAMPLERTYPE_LINEAR_GRAYSCALE
        if prefer_linear and not srgb:
            return S.SAMPLERTYPE_LINEAR_COLOR
        return S.SAMPLERTYPE_COLOR

    proto = None
    for k in keys:
        b, o, n, mk = find_tex(k)
        if b is not None:
            proto = (b, o, n, mk)
            break
    assert proto, "既定用テクスチャが見つからない（機体の再インポートに失敗？）"
    pb, po, pn, pm = proto

    mask_mat_path = f"{MAT_DIR}/M_XG_GearMask4"      # 名前冪等の罠回避 = 新名で作り直す
    # 🔴 不具合25: 既存のマスク材にも Nanite 使用フラグを後付けする（無いと実行時に既定材へ落ちる）
    if eal.does_asset_exist(mask_mat_path):
        try:
            _m = eal.load_asset(mask_mat_path)
            if not _m.get_editor_property("used_with_nanite"):
                _m.set_editor_property("used_with_nanite", True)
                eal.save_loaded_asset(_m)
                unreal.log_warning("[11] マスク材に used_with_nanite を後付け（既定材落ち防止）")
        except Exception as _e:  # noqa: BLE001
            unreal.log_warning(f"[11] used_with_nanite 後付け不可: {_e!r}")
    if not eal.does_asset_exist(mask_mat_path):
        cm = at.create_asset("M_XG_GearMask4", MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
        try:
            # 🔴 不具合25 の追加所見: Nanite メッシュに使う材は used_with_nanite が必須。
            #    無いと実走ログに「Default Material will be used in game」が出て既定材に落ちる
            cm.set_editor_property("used_with_nanite", True)
        except Exception as _e:  # noqa: BLE001
            unreal.log_warning(f"used_with_nanite 設定不可: {_e!r}")

        def tex_param(name, y, tex, **kw):
            e = mel.create_material_expression(cm, unreal.MaterialExpressionTextureSampleParameter2D,
                                               -800, y)
            e.set_editor_property("parameter_name", name)
            if tex is not None:
                e.set_editor_property("texture", tex)
                try:
                    e.set_editor_property("sampler_type", sampler_of(tex, **kw))
                except Exception as ex:  # noqa: BLE001
                    unreal.log_warning(f"[11] {name} サンプラー型設定不可: {ex!r}")
            return e

        tb = tex_param("BaseTex", -300, pb)
        mel.connect_material_property(tb, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        if po is not None:
            to = tex_param("ORMTex", 0, po, prefer_linear=True)
            mel.connect_material_property(to, "G", unreal.MaterialProperty.MP_ROUGHNESS)
            mel.connect_material_property(to, "B", unreal.MaterialProperty.MP_METALLIC)
        if pn is not None:
            # 🔴 実測（2026-08-17）: サンプラー型が Normal にならないと材ごとコンパイル失敗し
            #    **Default Material に落ちる**（= 機体が光らない真因だった）。
            #    設定 → **読み戻して検証** → 一致しなければ法線を接続しない（compile-safe に退避）
            tn = mel.create_material_expression(cm, unreal.MaterialExpressionTextureSampleParameter2D,
                                                -800, 300)
            tn.set_editor_property("parameter_name", "NormalTex")
            ok_n = False
            try:
                tn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
                tn.set_editor_property("texture", pn)
                tn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
                ok_n = "NORMAL" in str(tn.get_editor_property("sampler_type")).upper()
            except Exception as ex:  # noqa: BLE001
                unreal.log_warning(f"[11] NormalTex 設定不可: {ex!r}")
            if ok_n:
                mel.connect_material_property(tn, "RGB", unreal.MaterialProperty.MP_NORMAL)
                unreal.log("[11] 法線マップ 接続（sampler=Normal 検証済み）")
            else:
                unreal.log_warning("[11] 🔴 法線サンプラーを Normal にできず → **法線は非接続**で退避"
                                   "（材のコンパイル失敗を回避。slot 分離モデル導入時に再検討 = docs/16 §8h）")
        tm = tex_param("EmissiveMask", 600, pm if pm is not None else pb, grayscale=pm is not None)
        mul1 = mel.create_material_expression(cm, unreal.MaterialExpressionMultiply, -420, -350)
        mel.connect_material_expressions(tb, "RGB", mul1, "A")
        mel.connect_material_expressions(tm, "R", mul1, "B")
        emul = mel.create_material_expression(cm, unreal.MaterialExpressionScalarParameter, -420, -180)
        emul.set_editor_property("parameter_name", "GearEmissiveMul")
        emul.set_editor_property("default_value", 5.0)   # Ric 暫定値（v10.2・方式改修後に再確認）
        mul2 = mel.create_material_expression(cm, unreal.MaterialExpressionMultiply, -200, -300)
        mel.connect_material_expressions(mul1, "", mul2, "A")
        mel.connect_material_expressions(emul, "", mul2, "B")
        mel.connect_material_property(mul2, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        mel.recompile_material(cm)
        eal.save_asset(mask_mat_path)
        unreal.log_warning("[11] M_XG_GearMask4 作成（既定テクスチャ + 型整合）")
    mask_mat = eal.load_asset(mask_mat_path)

    # ---- 機体メッシュへ MIC 割り当て ----------------------------------------------------
    n_mic = 0
    for key in keys:
        mesh_path = None
        for p in (eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []):
            ad = eal.find_asset_data(p)
            if ad.asset_class_path.asset_name == "StaticMesh":
                mesh_path = p
                break
        if not mesh_path:
            unreal.log_warning(f"[11] {key}: StaticMesh が見つからない")
            continue
        mesh = eal.load_asset(mesh_path)
        base = orm = nrm = None
        for tp in (eal.list_assets(f"{AI_ROOT}/{key}", recursive=True) or []):
            td = eal.find_asset_data(tp)
            if td.asset_class_path.asset_name != "Texture2D":
                continue
            nm = tp.rsplit("/", 1)[-1].lower()
            if "emask" in nm:
                continue
            if "normal" in nm and nrm is None:      # 🔴 "orm" 部分一致より先に判定（真因）
                nrm = eal.load_asset(tp)
            elif "orm" in nm and orm is None:
                orm = eal.load_asset(tp)
            elif "color" in nm and base is None:
                base = eal.load_asset(tp)
        if not base:
            unreal.log_warning(f"[11] {key}: BaseColor テクスチャなし → スキップ")
            continue
        mi_path = f"{MAT_DIR}/MI_GearMask4_{key}"
        mi = (eal.load_asset(mi_path) if eal.does_asset_exist(mi_path)
              else at.create_asset(f"MI_GearMask4_{key}", MAT_DIR,
                                   unreal.MaterialInstanceConstant,
                                   unreal.MaterialInstanceConstantFactoryNew()))
        mi.set_editor_property("parent", mask_mat)
        mel.set_material_instance_texture_parameter_value(mi, "BaseTex", base)
        if orm:
            mel.set_material_instance_texture_parameter_value(mi, "ORMTex", orm)
        if nrm:
            mel.set_material_instance_texture_parameter_value(mi, "NormalTex", nrm)
        if key in mask_tex:
            mel.set_material_instance_texture_parameter_value(mi, "EmissiveMask", mask_tex[key])
        eal.save_loaded_asset(mi)
        # アセット側への割当も試みる（環境で効かないことがある = v10.3 実測）。
        # 実効は **ランタイムのコンポーネント割当**（XGearPawn が MI_GearMask4_* をロード）が担う
        sm = mesh.get_editor_property("static_materials")
        applied_asset = False
        if sm:
            m0 = sm[0]
            m0.set_editor_property("material_interface", mi)
            sm[0] = m0
            mesh.set_editor_property("static_materials", sm)
            eal.save_loaded_asset(mesh)
            sm2 = mesh.get_editor_property("static_materials")
            applied_asset = bool(sm2) and sm2[0].get_editor_property("material_interface") == mi
            n_mic += 1
        unreal.log_warning(f"[11] {key} MIC={mi.get_name()} アセット割当="
                           f"{'成功' if applied_asset else '🔴 効かず（ランタイム割当で担保）'}")
        b = mesh.get_bounds().box_extent
        unreal.log(f"[11] {key} 反映（bounds={b.x * 2 / 100:.2f}×{b.y * 2 / 100:.2f}×{b.z * 2 / 100:.2f}m"
                   f" / mask={'有' if key in mask_tex else '無'}）")
    unreal.log_warning(f"[11] 発光マスク MIC 適用 {n_mic}/{len(keys)}")

except Exception:  # noqa: BLE001
    err = traceback.format_exc()
    unreal.log_error("🔴 11 で例外:\n" + err)
finally:
    if err:
        unreal.log_error("=== 11_reimport_gears END（🔴 例外あり） ===")
    else:
        unreal.log_warning("=== 11_reimport_gears END（正常終了） ===")
