# -*- coding: utf-8 -*-
"""31_import_cc_voice.py — Ric が用意した声・アナウンスの原本（ElevenLabs ほか）→ /Game/XGear/Audio/Voice（Ric 2026-12-08・docs/78 §5z-18）。

入力 = assets/audio/cc/voice/<名前>.wav（Ric の原本・git に入れる）+ 表 data/audio/cc_voice_manifest.json（sounds[] = name・file・sha256・slot）
      表を書く = py -3 -I -X utf8 tools/audio/xgear_voice_check.py --write（受け入れの数つき）

🔴 Ric の決まり（2026-12-08）: 置かれるまでは何も鳴らさない（落ちない）= 表の sha256 が空（未着）の音は取り込まず、名指しで「未着」と出す（黙って飛ばさない）。
🔴 表に sha256 が在る（= 一度 受け入れた）のに WAV が無い・中身が違う = 例外で止める（CLAUDE.md §8 = 資産の欠落は中断）。
🔴 content 22 / 25 / 27〜29 の決まり: 在る資産を同じ名前で建て直して保存すると UE が落ちる = 中身が同じなら触らない（WAV の sha を資産の印に持つ）・違えば先に消す。
一発の音 = 圧縮しない PCM + 中身を資産に入れる（ForceInline・29 と同じ = 鳴らす時の解きの遅れを作らない）。
"""
import hashlib
import json
import os
import wave
import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "audio", "cc", "voice")
MAN = os.path.join(REPO, "data", "audio", "cc_voice_manifest.json")
DST = "/Game/XGear/Audio/Voice"
TAG = "XGearSrcSha"
VER = "v1"
# 🔴 tune4 の 2 つ目の追記（docs/78 §5z-26）: 表の mono = L（左の ch だけ）/ M（左右を足して 2 で割る）の行 = 作業の場所で 1 本を作り、<名前>_L / <名前>_M として取り込む（原本は触らない = 環境音の content 32 と同じ作り）
TMP = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_intermediate_dir()), "XGearVoice")

def to_mono(src, dst, how):
    """ステレオの WAV を 1 本の WAV に（16 bit・L = 左の標本をそのまま / M = (L + R) / 2 を丸める）。"""
    w = wave.open(src, "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if ch != 2 or sw != 2:
        raise RuntimeError("[VOICE-IMPORT] 🔴 1 本にできない（%d ch・%d bit）: %s" % (ch, sw * 8, src))
    mv = memoryview(raw).cast("h")
    if how == "L":
        out = mv[0::2].tobytes()
    elif how == "D":
        import array
        a = array.array("h", mv[0::2])
        d = array.array("h", [0]) * (2 * len(a))
        d[0::2] = a; d[1::2] = a
        out = d.tobytes()
    else:
        import array
        a = array.array("h", mv[0::2]); b = array.array("h", mv[1::2])
        out = array.array("h", (int(round((x + y) / 2.0)) for x, y in zip(a, b))).tobytes()
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    o = wave.open(dst, "wb")
    o.setnchannels(2 if how == "D" else 1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(out)
    o.close()

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


if not os.path.isfile(MAN):
    raise RuntimeError("[VOICE-IMPORT] 🔴 表が無い: %s（書く = py -3 -I -X utf8 tools/audio/xgear_voice_check.py --write）" % MAN)
doc = json.load(open(MAN, encoding="utf-8"))
rows = doc.get("sounds", [])
if not rows:
    raise RuntimeError("[VOICE-IMPORT] 🔴 表が空（data/audio/cc_voice_manifest.json の sounds）")

items, pending, bad = [], [], []
for r in rows:
    name, sha = r["name"], r.get("sha256")
    wav = os.path.join(SRC, r.get("file") or (name + ".wav"))
    if not sha:
        pending.append(name)      # 未着（Ric がまだ置いていない）= 取り込まない・名指しで出す
        continue
    if not os.path.isfile(wav):
        bad.append(name + ": 表に sha が在るのに WAV が無い")
        continue
    got = sha256(wav)
    if got != sha:
        bad.append(name + ": WAV の中身が表と違う（置き直した = 受け入れをやり直す: xgear_voice_check.py --write）")
        continue
    mono = r.get("mono") or ""
    items.append((name + ("_" + mono if mono in ("L", "M", "D", "S") else ""), wav, sha + mono))
if bad:
    raise RuntimeError("[VOICE-IMPORT] 🔴 表と WAV が合わない %d 件 = 止める: %s" % (len(bad), bad))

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
    src = wav
    if aname.endswith("_S"):
        src = os.path.join(TMP, aname + ".wav")
        os.makedirs(TMP, exist_ok=True)
        import shutil
        shutil.copyfile(wav, src)   # 🔴 S = ステレオのまま（名前だけ替えて取り込む = 原本は触らない）
    elif aname.endswith("_L") or aname.endswith("_M") or aname.endswith("_D"):
        src = os.path.join(TMP, aname + ".wav")
        to_mono(wav, src, aname[-1])
    t = unreal.AssetImportTask()
    t.filename = src
    t.destination_path = DST
    t.destination_name = aname
    t.automated = True
    t.replace_existing = True
    t.save = False
    at.import_asset_tasks([t])
    a = eal.load_asset(path)
    if not a or not isinstance(a, unreal.SoundWave):
        raise RuntimeError(f"[VOICE-IMPORT] 🔴 取り込めない: {aname}（{a}）")
    a.set_editor_property("sound_asset_compression_type", unreal.SoundAssetCompressionType.PCM)
    a.set_editor_property("loading_behavior", unreal.SoundWaveLoadingBehavior.FORCE_INLINE)
    if "_loop_" in aname:
        a.set_editor_property("looping", True)   # 🔴 tune4 の 2 つ目の追記: 名前に _loop_ = 輪で作った物（ループで鳴らす）
    eal.set_metadata_tag(a, TAG, mark)
    eal.save_loaded_asset(a)

# 表に無い資産はこの置き場から消す（名指し）
want = set(n for n, _, _ in items)
gone = []
if eal.does_directory_exist(DST):
    for p in eal.list_assets(DST, recursive=False, include_folder=False):
        nm = p.split("/")[-1].split(".")[0]
        if nm not in want:
            eal.delete_asset(p.split(".")[0])
            gone.append(nm)

miss = []
for aname, _, _ in items:
    a = eal.load_asset(f"{DST}/{aname}")
    if not a or not isinstance(a, unreal.SoundWave):
        miss.append(aname)
    elif "_loop_" in aname and not bool(a.get_editor_property("looping")):
        miss.append(aname + "（ループでない）")
    elif (aname.endswith("_L") or aname.endswith("_M")) and int(a.get_editor_property("num_channels")) != 1:
        miss.append(aname + "（1 本でない）")
    elif (aname.endswith("_D") or aname.endswith("_S")) and int(a.get_editor_property("num_channels")) != 2:
        miss.append(aname + "（2 ch でない）")
    elif a.get_editor_property("sound_asset_compression_type") != unreal.SoundAssetCompressionType.PCM:
        miss.append(aname + "（PCM でない）")
if miss:
    raise RuntimeError("[VOICE-IMPORT] 🔴 読み戻しが合わない: %s" % miss)
unreal.log_warning("[VOICE-IMPORT] %s 声 %d 本（新しく %d・入れ直し %d・同じで触らない %d）・表に無くて消した %d %s ｜ 未着 %d 本 %s（未着 = 鳴らさないだけ・在る音で代わりに鳴らす）" % (
    "✅" if items else "⚠ 取り込んだ声が 0 本", len(items), n_new, n_re, n_same, len(gone), gone, len(pending), pending))
unreal.log_warning("=== 31_import_cc_voice %s END（正常終了・保存済み）===" % VER)
