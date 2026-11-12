# -*- coding: utf-8 -*-
"""
20_import_cc_kit.py — CORE CONQUEST の盤面の資産（Ric 配置 2026-11-08 = C-2N-D）を取り込む。CC の列だけ（PRISMFALL の列に足さない）。

  入力   assets/ai_processed/cc_kit/<鍵>_ai.glb（tools/cc_kit_intake.py が conform = 回転と原点だけ・メッシュ不変）
         🔴 入力の集合は置き場の一覧から導く（手書きの列にしない）: 原本 assets/ai_models/core_conquest/<群>/（gears 以外）と突き合わせ、
            conform が済んでいない原本があれば 🔴 で止める（黙ってプロキシのまま建てない = docs/13 §16.5）
  出力   /Game/XGear/CC/KitAssets/<鍵>/（StaticMesh・テクスチャ・Interchange の材）
         Nanite 有効（docs/80 §7.5 = 構造物・遠景は Nanite）・🔴 テクスチャは 2048 に抑える（docs/80 §7.5 = 2K。原本は 4096² × 3 枚 × 9 体）
  🔴 なぜ 02 を使わないか: 02 の入力は assets/ai_processed/*.glb = PRISMFALL の F-2 の列も読む。そこへ置くと
     F-2 の起動で 02 → 10 / 11 / 13 / 16 が走る（CC の資産のために PRISMFALL の建て直し）。CC の資産は CC の列の中で閉じる。
  材は 18 が作る（材の表 = 描く値 = 発注の言葉 = UE の値）。ここは形とテクスチャだけ。
"""
import glob
import hashlib
import os

import unreal

VER = "L-B-1"
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"          # ← 環境が違う場合ここだけ直す
SRC = os.path.join(REPO, "assets", "ai_processed", "cc_kit")
RAW = os.path.join(REPO, "assets", "ai_models", "core_conquest")
DST_ROOT = "/Game/XGear/CC/KitAssets"
TEX_MAX = 2048

at = unreal.AssetToolsHelpers.get_asset_tools()
eal = unreal.EditorAssetLibrary
unreal.log_warning(f"=== 20_import_cc_kit {VER} START ===")


def classify(name):
    # 🔴 判定順は Normal → ORM → Color（"orm" は "n(orm)al" の部分文字列 = 02 と同じ罠）
    n = name.lower()
    if "normal" in n:
        return "Normal"
    if "orm" in n or "roughness" in n or "metallic" in n or "occlusion" in n:
        return "ORM"
    if "color" in n or "albedo" in n or "diffuse" in n or "basecolor" in n:
        return "Color"
    return None


raw_keys = []
for g in sorted(os.listdir(RAW)) if os.path.isdir(RAW) else []:
    d = os.path.join(RAW, g)
    if g == "gears" or not os.path.isdir(d):
        continue
    for f in sorted(os.listdir(d)):
        if f.lower().endswith(".glb"):
            raw_keys.append("".join(ch if ch.isalnum() else "_" for ch in os.path.splitext(f)[0]).upper())
src_keys = sorted(os.path.basename(p)[:-len("_ai.glb")] for p in glob.glob(os.path.join(SRC, "*_ai.glb")))
miss = sorted(set(raw_keys) - set(src_keys))
if miss:
    unreal.log_error(f"[CC-KITASSET] 🔴 conform が済んでいない原本: {', '.join(miss)}（py -3 tools/cc_kit_intake.py を先に）")
    raise SystemExit("20_import_cc_kit: conform の欠け %d 件" % len(miss))
unreal.log_warning(f"[CC-KITASSET] 原本 {len(raw_keys)} 体 = conform 済み {len(src_keys)} 体 ✅（{', '.join(src_keys)}）")

SHA_TAG = "XGSrcSha"


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _verify(dst, sha):
    """取り込み済みの資産が「この原本の取り込み」か = メッシュに焼いた原本の sha256 が一致し、メッシュとテクスチャ 3 種（設定つき）を実際に読めること。
       戻り = (合っているか, 理由)。🔴 存在や日時で判定しない（docs/52 §3 省略の三条件 ①②）"""
    if not eal.does_directory_exist(dst):
        return False, "取り込み先が無い"
    found = eal.list_assets(dst, recursive=True) or []
    meshes = [a for a in found if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"]
    if not meshes:
        return False, "StaticMesh が無い"
    mesh = eal.load_asset(meshes[0])
    if mesh is None:
        return False, "StaticMesh を読めない"
    got = eal.get_metadata_tag(mesh, SHA_TAG)
    if got != sha:
        return False, ("原本の sha256 の印が無い（この版より前の取り込み / 途中で落ちた取り込み）" if not got else f"原本が変わった（印 {got[:12]}… → 今 {sha[:12]}…）")
    if not mesh.get_editor_property("nanite_settings").get_editor_property("enabled"):
        return False, "Nanite が切れている"
    slots = {}
    for a in found:
        ad = eal.find_asset_data(a)
        if ad.asset_class_path.asset_name != "Texture2D":
            continue
        t = eal.load_asset(a)
        slot = classify(str(ad.asset_name))
        if t is None or not slot:
            continue
        if int(t.get_editor_property("max_texture_size")) != TEX_MAX:
            return False, f"テクスチャ {ad.asset_name} の最大が {TEX_MAX} でない"
        slots[slot] = True
    if not all(s_ in slots for s_ in ("Color", "ORM", "Normal")):
        return False, "テクスチャ 3 種がそろわない"
    return True, f"原本の sha256 一致（{sha[:12]}…）・メッシュとテクスチャ 3 種を読んで検査 OK"


rows, bad, n_skip = [], 0, 0
for key in src_keys:
    glb = os.path.join(SRC, key + "_ai.glb")
    dst = f"{DST_ROOT}/{key}"
    # 🔴 L-B 段 1: 資産ごとの省略（docs/52 §3 の三条件 = ① 原本の内容ハッシュ ② 成果物を読んで検査 ③ 理由を印字）。
    #    前は「入力が 1 つでも変わったら 40 体を全部消して入れ直す」= 4096² × 3 枚 × 40 体を 1 つのエディタで読み続け、メモリが尽きて落ちた
    #    （2026-11-12・D3D12 の CreateHeap 失敗 = Out of video memory・11 体を足した回）。変わった資産だけ入れ直し、1 体ごとにメモリを返す
    sha = _sha(glb)
    ok_, why_ = _verify(dst, sha)
    if ok_:
        unreal.log_warning(f"[CC-KITASSET] SKIP {key} — {why_}")
        rows.append(key)
        n_skip += 1
        unreal.SystemLibrary.collect_garbage()
        continue
    unreal.log_warning(f"[CC-KITASSET] 取り込む {key} — 理由: {why_}")
    if eal.does_directory_exist(dst):
        eal.delete_directory(dst)
    task = unreal.AssetImportTask()
    task.filename = glb
    task.destination_path = dst
    task.automated = True
    task.save = True
    task.replace_existing = True
    at.import_asset_tasks([task])
    found = eal.list_assets(dst, recursive=True) or []
    meshes = [a for a in found if eal.find_asset_data(a).asset_class_path.asset_name == "StaticMesh"]
    if not meshes:
        unreal.log_error(f"[CC-KITASSET] 🔴 {key}: StaticMesh が取り込まれていない")
        bad += 1
        continue
    mesh = eal.load_asset(meshes[0])
    sms = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    ns = mesh.get_editor_property("nanite_settings")
    if not ns.get_editor_property("enabled"):
        ns.set_editor_property("enabled", True)
        sms.set_nanite_settings(mesh, ns, True)
    texs = {}
    for a in found:
        ad = eal.find_asset_data(a)
        if ad.asset_class_path.asset_name != "Texture2D":
            continue
        t = eal.load_asset(a)
        slot = classify(str(ad.asset_name))
        if slot and slot not in texs:
            texs[slot] = str(ad.asset_name)
        changed = False
        if int(t.get_editor_property("max_texture_size")) != TEX_MAX:
            t.set_editor_property("max_texture_size", TEX_MAX)
            changed = True
        if slot == "ORM" and t.get_editor_property("srgb"):
            t.set_editor_property("srgb", False)
            changed = True
        if slot == "Normal" and t.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_NORMALMAP:
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            t.set_editor_property("srgb", False)
            changed = True
        if changed:
            eal.save_loaded_asset(t)
    bb = mesh.get_bounding_box()
    ext = (bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z)
    tris = sms.get_number_triangles(mesh, 0) if hasattr(sms, "get_number_triangles") else -1
    ok = all(s in texs for s in ("Color", "ORM", "Normal"))
    bad += 0 if ok else 1
    # 🔴 原本の sha256 の印は、検査を通った最後に焼く（途中で落ちた取り込みには印が無い = 次の回に入れ直す）
    if ok:
        eal.set_metadata_tag(mesh, SHA_TAG, sha)
    eal.save_loaded_asset(mesh)
    unreal.log_warning(f"[CC-KITASSET] {key}: メッシュ {meshes[0].split('/')[-1]}・tris {tris}・Nanite 入・バウンズ X {ext[0]:.1f} × Y {ext[1]:.1f} × Z {ext[2]:.1f} cm"
                       f"（底 Z {bb.min.z:.2f}）・テクスチャ {', '.join('%s=%s' % kv for kv in sorted(texs.items()))}（最大 {TEX_MAX}）{' ✅' if ok else ' 🔴 3 種そろわない'}")
    rows.append(key)
    mesh = None
    unreal.SystemLibrary.collect_garbage()      # 1 体ごとにメモリを返す（テクスチャの元データを抱えたままにしない）
if bad:
    unreal.log_error(f"=== 20_import_cc_kit {VER} 🔴 {bad} 件 ｜ {len(rows)} / {len(src_keys)} 体 ===")
    raise SystemExit("20_import_cc_kit: 🔴 %d 件" % bad)
# ready は「正常終了」の行で完走を確かめる（rc=0 だけでは通さない = v141 の実障害）
unreal.log_warning(f"=== 20_import_cc_kit {VER} END（正常終了・{len(rows)} / {len(src_keys)} 体・うち省略 {n_skip} 体 / 取り込み {len(rows) - n_skip} 体・テクスチャ最大 {TEX_MAX}）===")
