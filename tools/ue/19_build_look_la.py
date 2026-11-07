# -*- coding: utf-8 -*-
"""19_build_look_la.py — 🔴 L-A ビット 2（docs/80 §6.3）: LUT の取り込み（CORE CONQUEST と PRISMFALL の両方の列で走る = 資産は共通）

  data/look/LUT_CC_v1.png → /Game/XGear/Look/T_LA_LUT_CC（盤面 B）
  data/look/LUT_PF_v1.png → /Game/XGear/Look/T_LA_LUT_PF（PRISMFALL）
  data/look/LUT_ID.png    → /Game/XGear/Look/T_LA_LUT_ID（恒等 = 陰性対照 = xgear.LAParam LutId=1 で掛けて画素が変わらないこと）
  設定: 色の表の群（ColorLookupTable）・sRGB なし（表の値 = sRGB の数のまま読む）・圧縮なし・mip なし。読み戻して検査する（書いたつもりで終えない）。
  生成 = tools/look/la_lut.py（明るさ L* は動かさない・赤〜橙は守る）
"""
import os

import unreal

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if not os.path.exists(os.path.join(REPO, "data", "look")):
    REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
DEST = "/Game/XGear/Look"
ITEMS = [("LUT_CC_v1.png", "T_LA_LUT_CC"), ("LUT_PF_v1.png", "T_LA_LUT_PF"), ("LUT_ID.png", "T_LA_LUT_ID")]

eal = unreal.EditorAssetLibrary


def main():
    at = unreal.AssetToolsHelpers.get_asset_tools()
    rows = []
    for src, name in ITEMS:
        p = os.path.join(REPO, "data", "look", src)
        assert os.path.exists(p), f"🔴 LUT が無い: {p}（tools/look/la_lut.py を先に）"
        t = unreal.AssetImportTask()
        t.filename = p
        t.destination_path = DEST
        t.destination_name = name
        t.replace_existing = True
        t.automated = True
        t.save = False
        at.import_asset_tasks([t])
        path = f"{DEST}/{name}"
        tex = eal.load_asset(path)
        assert tex, f"🔴 取り込めない: {path}"
        tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE)
        tex.set_editor_property("srgb", False)
        tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
        tex.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        eal.save_asset(path)
        # 読み戻し
        tex2 = eal.load_asset(path)
        sx, sy = tex2.blueprint_get_size_x(), tex2.blueprint_get_size_y()
        ok = (sx == 256 and sy == 16 and tex2.get_editor_property("srgb") is False
              and tex2.get_editor_property("lod_group") == unreal.TextureGroup.TEXTUREGROUP_COLOR_LOOKUP_TABLE)
        rows.append((name, sx, sy, ok))
        unreal.log_warning(f"[19-LUT] {name} ← {src} ｜ {sx}×{sy} ｜ sRGB {tex2.get_editor_property('srgb')} ｜ 群 {tex2.get_editor_property('lod_group')} ｜ {'✅' if ok else '🔴 設定が違う'}")
        assert ok, f"🔴 LUT の設定が違う: {name}"
    unreal.log_warning("[19] LUT %d 枚を取り込んだ（%s）— 正常終了" % (len(rows), " / ".join(r[0] for r in rows)))


main()
