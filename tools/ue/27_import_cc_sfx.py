"""
27_import_cc_sfx — CORE CONQUEST の新しい効果音（β 音の作り直し・Ric 2026-11-28・docs/78 §5z-3）を取り込む。

入力 = assets/audio/cc/new/<名前>.wav（git に入れない = tools/audio/xgear_sfx_render.py が Lumina SFX で書き出す）
     + data/audio/cc_sfx_manifest.json（名前・sha256・ループか）
作る物（/Game/XGear/Audio/CC/<名前> の SoundWave・git には入れない）。C++ の XGearCCSound が LoadObject で読む。
🔴 表と WAV が合わない（無い・中身が違う）= 例外で止める（黙って飛ばさない = 新しい環境で黙って前の音になる版を作らない）。
🔴 content 22 / 25 の決まり: 在る資産を同じ名前で建て直して保存すると UE が落ちる = 中身が同じなら触らない（WAV の sha を資産の印に持つ）・違えば先に消す。
🔴 0 件の ✅ を出さない。表に無い音の資産はこの置き場から消す（名指しで印字）。
"""
import hashlib
import json
import os
import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "audio", "cc", "new")
MAN = os.path.join(REPO, "data", "audio", "cc_sfx_manifest.json")
DST = "/Game/XGear/Audio/CC"
TAG = "XGearSrcSha"
VER = "v2"   # v2（2026-11-28）: 一発の音 = 圧縮しない PCM + 中身を資産に入れる（ForceInline）= 鳴らす時の解きの遅れ 135 ms を消す（聴き比べの録音で実測・前の合成は 4 ms）

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


man = json.load(open(MAN, encoding="utf-8"))["sounds"]
if not man:
    raise RuntimeError("[SFX-IMPORT] 🔴 表が空（data/audio/cc_sfx_manifest.json）= 0 件の ✅ を出さない")
bad = []
for name, e in man.items():
    p = os.path.join(SRC, name + ".wav")
    if not os.path.exists(p):
        bad.append(f"{name}: WAV が無い")
    elif sha256(p) != e["sha256"]:
        bad.append(f"{name}: 中身が表と違う")
if bad:
    raise RuntimeError("[SFX-IMPORT] 🔴 表と WAV が合わない %d 件 = 止める（作り直し = py -3 -X utf8 tools/audio/xgear_sfx_render.py）: %s" % (len(bad), bad[:12]))

n_new = n_same = n_re = 0
for name, e in man.items():
    path = f"{DST}/{name}"
    mark = e["sha256"][:16] + VER
    if eal.does_asset_exist(path):
        a = eal.load_asset(path)
        if a and eal.get_metadata_tag(a, TAG) == mark:
            n_same += 1
            continue
        eal.delete_asset(path)
        n_re += 1
    else:
        n_new += 1
    t = unreal.AssetImportTask()
    t.filename = os.path.join(SRC, name + ".wav")
    t.destination_path = DST
    t.destination_name = name
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    a = eal.load_asset(path)
    if not a or not isinstance(a, unreal.SoundWave):
        raise RuntimeError(f"[SFX-IMPORT] 🔴 取り込めない: {name}（{a}）")
    if e.get("loop"):
        a.set_editor_property("looping", True)   # ループ = 圧縮のまま（遅れは関係ない・配る版を小さく）
    else:
        # 🔴 一発の音 = 出来事の時刻に頭を合わせる（Ric 追記 05:59 の A）= 鳴らす時に解かない・流さない
        a.set_editor_property("sound_asset_compression_type", unreal.SoundAssetCompressionType.PCM)
        a.set_editor_property("loading_behavior", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
    eal.set_metadata_tag(a, TAG, mark)
    eal.save_loaded_asset(a)

# 表に無い音の資産を消す（名前を変えた・消した音）
gone = []
for p in eal.list_assets(DST, recursive=False, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if nm not in man:
        eal.delete_asset(p.split(".")[0])
        gone.append(nm)

# 読み戻しの確かめ = 全部が SoundWave で、ループの印が表と同じ
nl = 0
miss = []
for name, e in man.items():
    a = eal.load_asset(f"{DST}/{name}")
    if not a:
        miss.append(name)
        continue
    if bool(a.get_editor_property("looping")) != bool(e.get("loop")):
        miss.append(name + "（ループの印）")
    if not e.get("loop") and a.get_editor_property("sound_asset_compression_type") != unreal.SoundAssetCompressionType.PCM:
        miss.append(name + "（PCM でない）")
    nl += 1 if e.get("loop") else 0
if miss:
    raise RuntimeError("[SFX-IMPORT] 🔴 読み戻しが合わない: %s" % miss[:12])
unreal.log_warning("[SFX-IMPORT] ✅ %d 個（新しく %d・入れ直し %d・同じで触らない %d・ループ %d）・表に無くて消した %d %s" % (len(man), n_new, n_re, n_same, nl, len(gone), gone[:8]))
unreal.log_warning("=== 27_import_cc_sfx %s END（正常終了・保存済み）===" % VER)
