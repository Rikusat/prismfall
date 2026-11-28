"""
28_import_cc_sfx2 — CORE CONQUEST の音の第 2 段（戦いの芯の音 37 個・docs/78 §5z-4・Ric 2026-11-28）を取り込む。

入力 = assets/audio/cc/new2/<名前>.wav（+ 版 <名前>_b.wav・<名前>_c.wav・git に入れない = tools/audio/xgear_sfx_render2.py が書き出す）
     + data/audio/cc_sfx_manifest2.json（sounds.<名前>.files[] = file・sha256）
     + data/audio/cc_sfx_specs2.json（設計 = 音の名前と版の数。C++ の名前の表 XGearCCSoundGen.h と同じ出どころ）
作る物（/Game/XGear/Audio/CC2/<名前>・<名前>_b・<名前>_c の SoundWave・git には入れない）。C++ の XGearCCSound が口 xgear.CCSfxSet 2 の時に LoadObject で読む。
🔴 第 1 段（/Game/XGear/Audio/CC・27_import_cc_sfx.py）には触らない（Ric が口 1 つで第 1 段 ↔ 第 2 段を聴き比べる）。
🔴 設計・表・WAV が合わない（無い・中身が違う・版が足りない）= 例外で止める（黙って飛ばさない = 新しい環境で黙って第 1 段の音になる版を作らない）。
🔴 content 22 / 25 / 27 の決まり: 在る資産を同じ名前で建て直して保存すると UE が落ちる = 中身が同じなら触らない（WAV の sha を資産の印に持つ）・違えば先に消す。
🔴 0 件の ✅ を出さない。表に無い音の資産はこの置き場から消す（名指しで印字）。
🔴 一発の音 = 圧縮しない PCM + 中身を資産に入れる（ForceInline）= 第 1 段と同じ理由（鳴らす時の解きで 135 ms 遅れた）。第 2 段にループの音は無い。
"""
import hashlib
import json
import os
import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "audio", "cc", "new2")
MAN = os.path.join(REPO, "data", "audio", "cc_sfx_manifest2.json")
SPECS2 = os.path.join(REPO, "data", "audio", "cc_sfx_specs2.json")
DST = "/Game/XGear/Audio/CC2"
TAG = "XGearSrcSha"
VER = "v1"   # v1（2026-11-28）: 一発の音 = PCM + ForceInline（27 の v2 と同じ作り）
VAR_SUFFIX = ["", "_b", "_c"]

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


for _p, _what in ((MAN, "突合の表"), (SPECS2, "設計")):
    if not os.path.isfile(_p):
        raise RuntimeError("[SFX2-IMPORT] 🔴 %s が無い: %s（書き出し = py -3 -X utf8 tools/audio/xgear_sfx_render2.py）" % (_what, _p))
man = json.load(open(MAN, encoding="utf-8")).get("sounds") or {}
specs = json.load(open(SPECS2, encoding="utf-8"))["sounds"]
if not man:
    raise RuntimeError("[SFX2-IMPORT] 🔴 表が空（data/audio/cc_sfx_manifest2.json）= 0 件の ✅ を出さない")

# 取り込む物 = (資産の名前, WAV, sha256)。設計の音ごとに、版の数だけ（a = <名前>・b = <名前>_b・c = <名前>_c）
items = []
bad = []
for s in specs:
    name = s["name"]
    nv = int(s.get("variants", 1))
    e = man.get(name)
    if not e:
        bad.append(f"{name}: 表に無い（書き出していない）")
        continue
    files = e.get("files") or []
    if len(files) < nv:
        bad.append(f"{name}: 版が足りない（設計 {nv}・表 {len(files)}）")
        continue
    for v in range(nv):
        want = name + VAR_SUFFIX[v] + ".wav"
        fm = files[v]
        if fm.get("file") != want:
            bad.append(f"{name}: 表の {v + 1} 本目のファイル名が {fm.get('file')}（{want} のはず）")
            continue
        p = os.path.join(SRC, want)
        if not os.path.exists(p):
            bad.append(f"{want}: WAV が無い")
        elif sha256(p) != fm["sha256"]:
            bad.append(f"{want}: 中身が表と違う")
        else:
            items.append((name + VAR_SUFFIX[v], p, fm["sha256"]))
extra = sorted(set(man) - set(s["name"] for s in specs))
if extra:
    bad.append("表に在って設計に無い音: %s" % extra[:8])
if bad:
    raise RuntimeError("[SFX2-IMPORT] 🔴 設計・表・WAV が合わない %d 件 = 止める（作り直し = py -3 -X utf8 tools/audio/xgear_sfx_render2.py）: %s" % (len(bad), bad[:12]))
if not items:
    raise RuntimeError("[SFX2-IMPORT] 🔴 取り込む WAV が 0 本 = 0 件の ✅ を出さない")

n_new = n_same = n_re = 0
for aname, wav, sha in items:
    path = f"{DST}/{aname}"
    mark = sha[:16] + VER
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
    t.filename = wav
    t.destination_path = DST
    t.destination_name = aname
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    a = eal.load_asset(path)
    if not a or not isinstance(a, unreal.SoundWave):
        raise RuntimeError(f"[SFX2-IMPORT] 🔴 取り込めない: {aname}（{a}）")
    # 🔴 一発の音 = 出来事の時刻に頭を合わせる = 鳴らす時に解かない・流さない（27 と同じ）
    a.set_editor_property("sound_asset_compression_type", unreal.SoundAssetCompressionType.PCM)
    a.set_editor_property("loading_behavior", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
    eal.set_metadata_tag(a, TAG, mark)
    eal.save_loaded_asset(a)

# 表に無い音の資産を消す（名前を変えた・消した音・減らした版）
want_names = set(n for n, _, _ in items)
gone = []
for p in eal.list_assets(DST, recursive=False, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if nm not in want_names:
        eal.delete_asset(p.split(".")[0])
        gone.append(nm)

# 読み戻しの確かめ = 全部が SoundWave・ループでない・PCM
miss = []
for aname, _, _ in items:
    a = eal.load_asset(f"{DST}/{aname}")
    if not a or not isinstance(a, unreal.SoundWave):
        miss.append(aname)
        continue
    if bool(a.get_editor_property("looping")):
        miss.append(aname + "（ループの印）")
    if a.get_editor_property("sound_asset_compression_type") != unreal.SoundAssetCompressionType.PCM:
        miss.append(aname + "（PCM でない）")
if miss:
    raise RuntimeError("[SFX2-IMPORT] 🔴 読み戻しが合わない: %s" % miss[:12])
unreal.log_warning("[SFX2-IMPORT] ✅ 音 %d 個・WAV %d 本（版つき %d 本）（新しく %d・入れ直し %d・同じで触らない %d）・表に無くて消した %d %s" % (
    len(specs), len(items), len(items) - len(specs), n_new, n_re, n_same, len(gone), gone[:8]))
unreal.log_warning("=== 28_import_cc_sfx2 %s END（正常終了・保存済み）===" % VER)
