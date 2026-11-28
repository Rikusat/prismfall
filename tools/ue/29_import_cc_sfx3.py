"""
29_import_cc_sfx3 — CORE CONQUEST の音の第 3 段（残りの音 46 個 + 芯の練り直し・docs/78 §5z-5・Ric 2026-11-29）を取り込む。

入力 = assets/audio/cc/new3/<名前>.wav（+ 版 <名前>_b.wav・<名前>_c.wav・git に入れない = tools/audio/xgear_sfx_render3.py が書き出す）
     + data/audio/cc_sfx_manifest3.json（sounds.<名前>.files[] = file・sha256・loop）
     + data/audio/cc_sfx_specs3.json（設計 = 音の名前・版の数・ループ。C++ の名前の表 XGearCCSoundGen.h と同じ出どころ）
作る物（/Game/XGear/Audio/CC3/<名前>・<名前>_b・<名前>_c の SoundWave・git には入れない）。C++ の XGearCCSound が口 xgear.CCSfxSet 3 の時に LoadObject で読む。
🔴 第 1 段（/Game/XGear/Audio/CC）・第 2 段（/Game/XGear/Audio/CC2）には触らない（Ric が口 1 つで第 2 段 ↔ 第 3 段を聴き比べる）。
🔴 設計に pick の無い音（設計役がまだ返していない）は取り込まない = 数に出す（黙って飛ばさない）。pick が在るのに WAV・表が合わない = 例外で止める。
🔴 content 22 / 25 / 27 / 28 の決まり: 在る資産を同じ名前で建て直して保存すると UE が落ちる = 中身が同じなら触らない（WAV の sha を資産の印に持つ）・違えば先に消す。
🔴 0 件の ✅ を出さない。表に無い音の資産はこの置き場から消す（名指しで印字）。
🔴 一発の音 = 圧縮しない PCM + 中身を資産に入れる（ForceInline・27 / 28 と同じ理由 = 鳴らす時の解きで 135 ms 遅れた）/ ループ = 圧縮のまま + ループの印（27 と同じ）。
"""
import hashlib
import json
import os
import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "audio", "cc", "new3")
MAN = os.path.join(REPO, "data", "audio", "cc_sfx_manifest3.json")
SPECS3 = os.path.join(REPO, "data", "audio", "cc_sfx_specs3.json")
DST = "/Game/XGear/Audio/CC3"
TAG = "XGearSrcSha"
VER = "v1"   # v1（2026-11-29）: 一発 = PCM + ForceInline・ループ = 圧縮 + ループの印
VAR_SUFFIX = ["", "_b", "_c"]

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


if not os.path.isfile(SPECS3):
    raise RuntimeError("[SFX3-IMPORT] 🔴 設計が無い: %s（まとめ = py -3 -X utf8 tools/audio/xgear_sfx_merge3.py）" % SPECS3)
specs = json.load(open(SPECS3, encoding="utf-8"))["sounds"]
man = (json.load(open(MAN, encoding="utf-8")).get("sounds") or {}) if os.path.isfile(MAN) else {}
picked = [s for s in specs if s.get("pick") and s["pick"] in (s.get("cands") or {})]
nopick = [s["name"] for s in specs if s not in picked]
if picked and not man:
    raise RuntimeError("[SFX3-IMPORT] 🔴 設計に pick が在るのに表が空（data/audio/cc_sfx_manifest3.json）= 書き出し = py -3 -X utf8 tools/audio/xgear_sfx_render3.py")

items = []
bad = []
for s in picked:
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
            items.append((name + VAR_SUFFIX[v], p, fm["sha256"], bool(s.get("loop"))))
extra = sorted(set(man) - set(s["name"] for s in picked))
if extra:
    bad.append("表に在って設計（pick）に無い音: %s" % extra[:8])
if bad:
    raise RuntimeError("[SFX3-IMPORT] 🔴 設計・表・WAV が合わない %d 件 = 止める（作り直し = py -3 -X utf8 tools/audio/xgear_sfx_render3.py）: %s" % (len(bad), bad[:12]))

n_new = n_same = n_re = 0
for aname, wav, sha, loop in items:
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
        raise RuntimeError(f"[SFX3-IMPORT] 🔴 取り込めない: {aname}（{a}）")
    if loop:
        a.set_editor_property("looping", True)   # ループ = 圧縮のまま（遅れは関係ない・配る版を小さく）
    else:
        a.set_editor_property("sound_asset_compression_type", unreal.SoundAssetCompressionType.PCM)
        a.set_editor_property("loading_behavior", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
    eal.set_metadata_tag(a, TAG, mark)
    eal.save_loaded_asset(a)

want_names = set(n for n, _, _, _ in items)
gone = []
if eal.does_directory_exist(DST):
    for p in eal.list_assets(DST, recursive=False, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if nm not in want_names:
            eal.delete_asset(p.split(".")[0])
            gone.append(nm)

miss = []
for aname, _, _, loop in items:
    a = eal.load_asset(f"{DST}/{aname}")
    if not a or not isinstance(a, unreal.SoundWave):
        miss.append(aname)
        continue
    if bool(a.get_editor_property("looping")) != loop:
        miss.append(aname + "（ループの印が設計と違う）")
    if not loop and a.get_editor_property("sound_asset_compression_type") != unreal.SoundAssetCompressionType.PCM:
        miss.append(aname + "（PCM でない）")
if miss:
    raise RuntimeError("[SFX3-IMPORT] 🔴 読み戻しが合わない: %s" % miss[:12])
unreal.log_warning("[SFX3-IMPORT] %s 音 %d 個（pick が在る）・WAV %d 本（ループ %d）（新しく %d・入れ直し %d・同じで触らない %d）・表に無くて消した %d %s ｜ pick がまだ無い音 %d %s" % (
    "✅" if items else "…", len(picked), len(items), sum(1 for it in items if it[3]), n_new, n_re, n_same, len(gone), gone[:8], len(nopick), nopick[:12]))
unreal.log_warning("=== 29_import_cc_sfx3 %s END（正常終了・保存済み）===" % VER)
