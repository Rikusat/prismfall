# -*- coding: utf-8 -*-
"""32_import_cc_amb.py — Ric が用意した環境音の原本（ElevenLabs Sound Effects v3）→ /Game/XGear/Audio/Amb（Ric 2026-12-09・docs/78 §5z-21）。

入力 = assets/audio/cc/amb/<名前>.wav（Ric の原本・git に入れる・加工しない）+ 表 data/audio/cc_amb_manifest.json（sounds[] = name・key・kind・mono・sha256）
      表を書く = py -3 -I -X utf8 tools/audio/xgear_amb_check.py --write

資産の名前 = <名前>（ステレオのまま = 土台とコアの中）/ <名前>_L（場所に置く音 = 左の ch だけの 1 本。原本は触らず、取り込みの時に作業の場所へ写しを作る）。
🔴 左の ch だけにする訳: 左右の相関が低い（+0.23〜−0.21）= 足して 1 本にすると 2.3〜2.8 dB 痩せる（表の rms_sum_db・rms_left_db）。
🔴 表に在るのに WAV が無い・中身が違う = 例外で止める（CLAUDE.md §8 = 資産の欠落は中断）。
🔴 在る資産を同じ名前で建て直して保存すると UE が落ちる（content 22 / 25 / 27〜31 の決まり）= 中身が同じなら触らない（WAV の sha を資産の印に持つ）。
ループの音 = looping を立てる・圧縮は既定のまま（27・29 のループと同じ = 配る版を小さく）。
"""
import hashlib
import json
import os
import wave

import unreal

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "assets", "audio", "cc", "amb")
MAN = os.path.join(REPO, "data", "audio", "cc_amb_manifest.json")
TMP = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_intermediate_dir()), "XGearAmb")
DST = "/Game/XGear/Audio/Amb"
TAG = "XGearSrcSha"
VER = "v1"

eal = unreal.EditorAssetLibrary
at = unreal.AssetToolsHelpers.get_asset_tools()


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def left_only(src, dst):
    """ステレオの WAV の左の ch だけを 1 本の WAV に写す（16 bit・標本は変えない）。"""
    w = wave.open(src, "rb")
    ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if ch != 2 or sw != 2:
        raise RuntimeError("[AMB-IMPORT] 🔴 左だけにできない（%d ch・%d bit）: %s" % (ch, sw * 8, src))
    mv = memoryview(raw).cast("h")
    left = mv[0::2].tobytes()
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    o = wave.open(dst, "wb")
    o.setnchannels(1); o.setsampwidth(2); o.setframerate(sr); o.writeframes(left)
    o.close()
    return n


if not os.path.isfile(MAN):
    raise RuntimeError("[AMB-IMPORT] 🔴 表が無い: %s（書く = py -3 -I -X utf8 tools/audio/xgear_amb_check.py --write）" % MAN)
rows = json.load(open(MAN, encoding="utf-8")).get("sounds", [])
if not rows:
    raise RuntimeError("[AMB-IMPORT] 🔴 表が空（data/audio/cc_amb_manifest.json の sounds）")

items, bad = [], []
for r in rows:
    name, sha, mono = r["name"], r.get("sha256"), r.get("mono") or ""
    wav = os.path.join(SRC, r.get("file") or (name + ".wav"))
    if not sha or not os.path.isfile(wav):
        bad.append(name + ": 表に在るのに WAV が無い（か sha が空）")
        continue
    if sha256(wav) != sha:
        bad.append(name + ": WAV の中身が表と違う（置き直した = 受け入れをやり直す: xgear_amb_check.py --write）")
        continue
    items.append((name + ("_L" if mono == "L" else ""), wav, sha, mono))
if bad:
    raise RuntimeError("[AMB-IMPORT] 🔴 表と WAV が合わない %d 件 = 止める: %s" % (len(bad), bad))

if not eal.does_directory_exist(DST):
    eal.make_directory(DST)
n_new = n_same = n_re = 0
for aname, wav, sha, mono in items:
    path = f"{DST}/{aname}"
    mark = sha[:16] + VER + mono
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
    if mono == "L":
        src = os.path.join(TMP, aname + ".wav")
        left_only(wav, src)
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
        raise RuntimeError(f"[AMB-IMPORT] 🔴 取り込めない: {aname}（{a}）")
    a.set_editor_property("looping", True)
    eal.set_metadata_tag(a, TAG, mark)
    eal.save_loaded_asset(a)

want = set(n for n, _, _, _ in items)
gone = []
for p in eal.list_assets(DST, recursive=False, include_folder=False):
    nm = p.split("/")[-1].split(".")[0]
    if nm not in want:
        eal.delete_asset(p.split(".")[0])
        gone.append(nm)

miss = []
for aname, _, _, mono in items:
    a = eal.load_asset(f"{DST}/{aname}")
    if not a or not isinstance(a, unreal.SoundWave):
        miss.append(aname)
        continue
    if not bool(a.get_editor_property("looping")):
        miss.append(aname + "（ループでない）")
    nch = int(a.get_editor_property("num_channels"))
    if nch != (1 if mono == "L" else 2):
        miss.append(aname + "（ch の数 %d）" % nch)
if miss:
    raise RuntimeError("[AMB-IMPORT] 🔴 読み戻しが合わない: %s" % miss)
unreal.log_warning("[AMB-IMPORT] ✅ 環境音 %d 本（新しく %d・入れ直し %d・同じで触らない %d）・表に無くて消した %d %s ｜ 左の ch だけの 1 本 = %s" % (
    len(items), n_new, n_re, n_same, len(gone), gone, [n for n, _, _, m in items if m == "L"]))
unreal.log_warning("=== 32_import_cc_amb %s END（正常終了・保存済み）===" % VER)
