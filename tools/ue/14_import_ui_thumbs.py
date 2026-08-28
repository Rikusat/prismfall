"""14_import_ui_thumbs.py — v42 §2: 機体選択のヒーロー画像を UI テクスチャとして取り込む（冪等）。

原本 = assets/ui/gear_select/<KEY>.png（tools/make_gear_ui_thumbs.py が生成した 512² 縮小版）。
取込先 = /Game/XGear/UI/GearSelect/T_<KEY>（UI 用 = sRGB / UserInterface2D 圧縮）。
HUD（DrawGearSelect）が profile の画像キーからこのパスを LoadObject して描画する。
欠落は silent にしない = 取込 0 のキーは 🔴 ログ（HUD 側はライブ描画へフォールバック）。
"""
import os
import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "ui", "gear_select")
DST = "/Game/XGear/UI/GearSelect"

unreal.log_warning("=== 14_import_ui_thumbs START ===")
at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
n_ok = 0
n_bad = 0
if not os.path.isdir(SRC):
    unreal.log_error(f"[UI] 🔴 原本フォルダなし: {SRC} — tools/make_gear_ui_thumbs.py を先に")
else:
    for fn in sorted(os.listdir(SRC)):
        if not fn.lower().endswith((".png", ".jpg")):   # v45 §5: 1024² は JPEG 90（1MiB 規約）
            continue
        key = os.path.splitext(fn)[0]
        dst_obj = f"{DST}/T_{key}"
        try:
            # 🔴 v46 §2（不具合51 = SPRINTER ガビガビの真因）: 旧実装は「存在しない時だけ取込む」
            #   ため、旧 512 時代と同名のキー（SPRINTER / GUNNER）だけ**永遠に古いテクスチャが残った**
            #   （新英語名の 5 機は新規取込で鮮明 = 症状が SPRINTER に出た理由）。
            #   → 常に取込む（replace_existing が上書きする。「冪等」は「更新しない」ではない）
            task = unreal.AssetImportTask()
            task.filename = os.path.join(SRC, fn)
            task.destination_path = DST
            task.destination_name = f"T_{key}"
            task.automated = True
            task.save = True
            task.replace_existing = True
            at.import_asset_tasks([task])
            tex = eal.load_asset(dst_obj)
            if tex:
                # UI 用: sRGB オン / UserInterface2D 圧縮（透明度保持・非タイル）
                tex.set_editor_property("srgb", True)
                tex.set_editor_property("compression_settings",
                                        unreal.TextureCompressionSettings.TC_EDITOR_ICON)
                tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
                eal.save_loaded_asset(tex)
                n_ok += 1
                # v46 §2: 取込後の**実寸**をログ（1024 = 新・512 = 旧の取り残し。機械判別）
                try:
                    sx, sy = tex.blueprint_get_size_x(), tex.blueprint_get_size_y()
                except Exception:  # noqa: BLE001
                    sx = sy = -1
                unreal.log_warning(f"[UI] T_{key} OK {sx}x{sy}"
                                   + ("" if sx >= 1024 else " 🔴 旧解像度の残存（上書き失敗）"))
            else:
                n_bad += 1
                unreal.log_error(f"[UI] 🔴 取込失敗: {fn}")
        except Exception as e:  # noqa: BLE001
            n_bad += 1
            unreal.log_error(f"[UI] 🔴 {fn} 例外: {e!r}")
unreal.log_warning(f"=== 14_import_ui_thumbs END（正常終了）OK={n_ok} 🔴={n_bad} ===")
