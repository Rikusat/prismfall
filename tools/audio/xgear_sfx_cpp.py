# -*- coding: utf-8 -*-
"""音の名前の表（C++）を設計の JSON から作る = tools/ue/cpp_src/XGear/XGearCCSoundGen.h（生成物・手で直さない）。

- 設計 2 つ: 第 1 段 = data/audio/cc_sfx_specs.json（74 個）/ 第 2 段 = data/audio/cc_sfx_specs2.json（芯の音 37 個・docs/78 §5z-4）。
- 並び: 前の 33 個 = XGearCCSound.cpp の前の合成の表 GR[] と同じ並び（前の合成の添字が変わらない）→ その後に第 1 段の新しい音を設計の並びで
        → 🔴 末尾に第 2 段だけの音（specs2 の stage1 = false・specs2 の並び）。第 1 段の 74 行の並びと中身は変えない。
- 1 行 = X(列挙の名, 名前, 日本語の名, 種類 0 効果 / 1 知らせ, 大事さ, ループ, 頭 秒, 近 m, 遠 m, ピッチの揺らし %, 音量の揺らし dB, 同時の数, 長さ 秒,
          前の音の添字, 前の倍率, 大事な音,
          第 2 段の資産が在る音か 0 / 1, 版の数 1〜3, 第 2 段の高さの揺らし %, 第 2 段の音量の揺らし dB, 第 2 段の長さ 秒)
- XGEAR_CC_SOUND_LISTEN = 第 1 段の聴く順（74 個・前と同じ）/ XGEAR_CC_SOUND_LISTEN2 = 第 2 段の聴く順（specs2 の listen_first = 37 個）
- 🔴 第 3 段（cc_sfx_specs3.json）: 行の末尾に 第 3 段の資産が在る音か・版の数・高さの揺らし・音量の揺らし・長さ を足す。第 3 段だけの音（第 1 段・第 2 段に無い = 新しい出来事）は
  第 2 段だけの音の後ろに足す（前の 79 行の並びと中身は変えない）。XGEAR_CC_SOUND_LISTEN3 = 第 3 段の聴く順（聴き比べ 6）・XGEAR_CC_SKY_* = 空の時刻の重ね替え（specs3 の sky_mix）。
使い方: py -3 -X utf8 tools/audio/xgear_sfx_cpp.py [--check]（--check = 生成物が 2 つの設計と合っているかだけ見る）
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPECS = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
SPECS2 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs2.json")
SPECS3 = os.path.join(ROOT, "data", "audio", "cc_sfx_specs3.json")   # 🔴 音の第 3 段（docs/78 §5z-5）= 残りの音 + 芯の練り直し + 新しい出来事（末尾）
SRC = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCSound.cpp")
OUT = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCSoundGen.h")
# 第 2 段でも第 1 段の欄をそのまま使う物（鳴らし方の骨組み）= 2 つの設計で食い違ったら止める（C++ は第 1 段の数で鳴らす = 黙って片方を捨てない）
SAME_KEYS = ("cat", "pri", "head_ms", "world", "max_conc", "loop")


def camel(n):
    return "".join(p[:1].upper() + p[1:] for p in n.split("_"))


def old_names():
    t = open(SRC, encoding="utf-8").read()
    s = t.index("const FRecipe GR[] = {")
    e = t.index("};", s)
    return re.findall(r'\{\s*TEXT\("([a-z0-9_]+)"\)', t[s:e])


def old_index(n, s, idx, nold):
    if idx[n] < nold:
        return idx[n]
    oa = s.get("old_as")
    if oa:
        if idx.get(oa["name"], 999) >= nold:
            raise SystemExit(f"🔴 old_as が前の 33 個でない: {n} → {oa['name']}")
        return idx[oa["name"]]
    return -1


def old_gain(n, s, nold, idx):
    if idx[n] < nold:
        return 1.0
    oa = s.get("old_as")
    return float(oa["gain"]) if oa else 0.0


def listen_order(specs, first=()):
    """聴く順 = 設計の根 listen_first（影響度の高い音 = 大事な音 → 多く鳴る音）→ 残りは 大事さ（1 → 5）→ 設計の並び。"""
    rest = [s["name"] for s in sorted(specs, key=lambda s: (int(s["pri"]), specs.index(s))) if s["name"] not in set(first)]
    return list(first) + rest


def load2(by1):
    """第 2 段の設計を読んで確かめる。返り = (名前 → 行, 第 2 段だけの音の名前〔設計の並び〕, 聴く順)"""
    if not os.path.isfile(SPECS2):
        raise SystemExit(f"🔴 第 2 段の設計が無い: {SPECS2}（作る = py -3 -X utf8 tools/audio/xgear_sfx_merge2.py）")
    D2 = json.load(open(SPECS2, encoding="utf-8"))
    specs2 = D2["sounds"]
    by2 = {s["name"]: s for s in specs2}
    if len(by2) != len(specs2):
        raise SystemExit("🔴 第 2 段の設計に同じ名前が 2 つ在る")
    only2 = []
    for s in specs2:
        n = s["name"]
        nv = int(s.get("variants", 1))
        if nv < 1 or nv > 3:
            raise SystemExit(f"🔴 第 2 段の版の数が 1〜3 でない: {n} = {nv}")
        if s.get("loop"):
            raise SystemExit(f"🔴 第 2 段にループの音: {n}（C++ の第 2 段は一発の音だけ）")
        in1 = n in by1
        if bool(s.get("stage1")) != in1:
            raise SystemExit(f"🔴 第 2 段の stage1 の欄と第 1 段の設計が食い違う: {n}（stage1 = {s.get('stage1')}・第 1 段に{'在る' if in1 else '無い'}）")
        if in1:
            diff = [k for k in SAME_KEYS if (by1[n].get(k) or None) != (s.get(k) or None)]
            if diff:
                raise SystemExit(f"🔴 第 1 段と第 2 段で鳴らし方の骨組みが食い違う: {n} {diff}（C++ は第 1 段の数で鳴らす = どちらかに合わせる）")
        else:
            only2.append(n)
            if s.get("old_as"):
                raise SystemExit(f"🔴 第 2 段だけの音に old_as: {n}（前の版では鳴っていなかった出来事）")
    lf = list(D2.get("listen_first", []))
    if sorted(lf) != sorted(by2):
        raise SystemExit(f"🔴 第 2 段の listen_first が第 2 段の音と同じ集まりでない（聴く順 {len(lf)}・音 {len(by2)}・"
                         f"足りない {sorted(set(by2) - set(lf))}・余り {sorted(set(lf) - set(by2))}）")
    imp2 = set(D2.get("important", []))
    bad_imp = [n for n in only2 if n in imp2]
    if bad_imp:
        raise SystemExit(f"🔴 第 2 段だけの音が大事な音に入っている: {bad_imp}（大事な音は第 1 段の 9 つ）")
    return by2, only2, lf


def load3(by1, by2):
    """第 3 段の設計を読んで確かめる。返り = (名前 → 行, 第 3 段だけの音の名前〔設計の並び〕, 聴く順, sky_mix)。無い = 空（第 3 段の欄は全部 0）"""
    if not os.path.isfile(SPECS3):
        return {}, [], [], {}
    D3 = json.load(open(SPECS3, encoding="utf-8"))
    specs3 = D3["sounds"]
    by3 = {s["name"]: s for s in specs3}
    if len(by3) != len(specs3):
        raise SystemExit("🔴 第 3 段の設計に同じ名前が 2 つ在る")
    only3 = []
    for s in specs3:
        n = s["name"]
        nv = int(s.get("variants", 1))
        if nv < 1 or nv > 3:
            raise SystemExit(f"🔴 第 3 段の版の数が 1〜3 でない: {n} = {nv}")
        base = by2.get(n) if n in by2 else by1.get(n)
        if base is not None:
            ref = by1.get(n) or by2.get(n)   # C++ の骨組み = 第 1 段の行（第 2 段だけの音は第 2 段の行）
            diff = [k for k in SAME_KEYS if (ref.get(k) or None) != (s.get(k) or None)]
            if diff:
                raise SystemExit(f"🔴 第 3 段と前の段で鳴らし方の骨組みが食い違う: {n} {diff}（C++ は前の段の数で鳴らす）")
        else:
            only3.append(n)
            for k in ("cat", "pri", "max_conc"):
                if k not in s:
                    raise SystemExit(f"🔴 第 3 段だけの音に欄が無い: {n}.{k}")
    lf = list(D3.get("listen_first", []))
    if sorted(lf) != sorted(by3):
        raise SystemExit(f"🔴 第 3 段の listen_first が第 3 段の音と同じ集まりでない（足りない {sorted(set(by3) - set(lf))}・余り {sorted(set(lf) - set(by3))}）")
    return by3, only3, lf, D3.get("sky_mix") or {}


def row(n, s, oi, og, im, s2, s3=None):
    """1 行。s = 第 1 段の欄の出どころ（第 2 段だけの音は specs2 の行）・s2 = 第 2 段の行（無い = None）"""
    w = s.get("world") or {}
    j = s.get("jitter") or {}
    lab = s["label"].replace('"', "'")
    len1 = (s.get("len_ms", 0) or 0) / 1000
    if s2 is not None:
        j2 = s2.get("jitter") or {}
        t2 = (1, int(s2.get("variants", 1)), float(j2.get("pitch_pct", 0)), float(j2.get("vol_db", 0)), (s2.get("len_ms", 0) or 0) / 1000)
    else:
        t2 = (0, 1, float(j.get("pitch_pct", 0)), float(j.get("vol_db", 0)), len1)   # 第 2 段に無い音 = 0・1・第 1 段と同じ数
    if s3 is not None:
        j3 = s3.get("jitter") or {}
        t3 = (1, int(s3.get("variants", 1)), float(j3.get("pitch_pct", 0)), float(j3.get("vol_db", 0)), (s3.get("len_ms", 0) or 0) / 1000)
    else:
        t3 = (0, 1, t2[2], t2[3], t2[4])   # 第 3 段に無い音 = 0・1・前の段と同じ数
    return (f'\tX({camel(n)}, "{n}", "{lab}", {int(s["cat"])}, {int(s["pri"])}, {1 if s.get("loop") else 0}, '
            f'{(s.get("head_ms", 0) or 0) / 1000:.3f}f, {float(w.get("near_m", 0)):.1f}f, {float(w.get("far_m", 0)):.1f}f, '
            f'{float(j.get("pitch_pct", 0)):.2f}f, {float(j.get("vol_db", 0)):.2f}f, {int(s.get("max_conc", 2))}, {len1:.3f}f, '
            f'{oi}, {og:.2f}f, {im}, '
            f'{t2[0]}, {t2[1]}, {t2[2]:.2f}f, {t2[3]:.2f}f, {t2[4]:.3f}f, '
            f'{t3[0]}, {t3[1]}, {t3[2]:.2f}f, {t3[3]:.2f}f, {t3[4]:.3f}f) \\')


def build():
    D = json.load(open(SPECS, encoding="utf-8"))
    specs = D["sounds"]
    imp = set(D["important"])
    by = {s["name"]: s for s in specs}
    old = old_names()
    if len(old) != 33:
        raise SystemExit(f"🔴 前の合成の表が 33 行でない: {len(old)}")
    miss = [n for n in old if n not in by]
    if miss:
        raise SystemExit(f"🔴 前の 33 個のうち設計に無い名前: {miss}")
    by2, only2, listen2 = load2(by)
    by3, only3, listen3, sky = load3(by, by2)
    order = old + [s["name"] for s in specs if s["name"] not in old]
    idx = {n: i for i, n in enumerate(order)}
    L = ["// XGearCCSoundGen.h — 🔴 生成物（tools/audio/xgear_sfx_cpp.py が data/audio/cc_sfx_specs.json〔第 1 段〕・cc_sfx_specs2.json〔第 2 段〕・cc_sfx_specs3.json〔第 3 段〕から作る・手で直さない）",
         "//   並び = 前の 33 個（XGearCCSound.cpp の前の合成の表 GR[] と同じ）→ 第 1 段の新しい音（設計の並び）→ 第 2 段だけの音（specs2 の並び）→ 第 3 段だけの音（末尾・specs3 の並び）。",
         "//   X(列挙の名, 名前, 日本語の名, 種類 0 効果 / 1 知らせ, 大事さ 1〜5, ループ, 頭 秒, 近 m, 遠 m（0 = 自機 = 2D・距離なし）, ピッチの揺らし %, 音量の揺らし dB, 同時の数, 長さ 秒, 前の音の添字（−1 = 前は鳴っていなかった）, 前の倍率, 大事な音 = 基準 C7 の 9 つ〔下げない組・ダッキング・距離の下限〕,",
         "//     第 2 段の資産が在る音か 0 / 1, 版の数 1〜3（a・_b・_c）, 第 2 段のピッチの揺らし %, 第 2 段の音量の揺らし dB, 第 2 段の長さ 秒〔第 2 段に無い音 = 0・1・第 1 段と同じ数〕,",
         "//     第 3 段の資産が在る音か 0 / 1, 第 3 段の版の数, 第 3 段のピッチの揺らし %, 第 3 段の音量の揺らし dB, 第 3 段の長さ 秒〔第 3 段に無い音 = 0・1・前の段と同じ数〕)",
         "//   XGEAR_CC_SOUND_LISTEN = 聴き比べの順（大事さの順 → 設計の並び = 影響度の高い音から・RUNBOOK と聴く用のフォルダと同じ・第 1 段の 74 個）",
         "//   XGEAR_CC_SOUND_LISTEN2 = 第 2 段の聴き比べの順（cc_sfx_specs2.json の listen_first）/ XGEAR_CC_SOUND_LISTEN3 = 第 3 段の聴き比べの順（cc_sfx_specs3.json の listen_first = 聴き比べ 6）",
         "//   XGEAR_CC_SKY_* = 空の時刻の重ね替え（cc_sfx_specs3.json の sky_mix = 判定の道具 xgear_sfx_judge3.py の L8 と同じ数）",
         "#pragma once", "", f"#define XGEAR_CC_SOUND_OLD_COUNT {len(old)}", f"#define XGEAR_CC_SOUND_STAGE1_COUNT {len(order)}", f"#define XGEAR_CC_SOUND_STAGE2_COUNT {len(by2)}",
         f"#define XGEAR_CC_SOUND_STAGE2END_COUNT {len(order) + len(only2)}", f"#define XGEAR_CC_SOUND_STAGE3_COUNT {len(by3)}", "",
         "#define XGEAR_CC_SOUND_LIST(X) \\"]
    for n in order:
        s = by[n]
        L.append(row(n, s, old_index(n, s, idx, len(old)), old_gain(n, s, len(old), idx), 1 if n in imp else 0, by2.get(n), by3.get(n)))
    for n in only2:
        if n in idx:
            raise SystemExit(f"🔴 第 2 段だけの音の名前が第 1 段と重なる: {n}")
        L.append(row(n, by2[n], -1, 0.0, 0, by2[n], by3.get(n)))   # 前の音の添字 −1・倍率 0・大事 0・ほかの欄は specs2 の行から
    for n in only3:
        if n in idx or n in by2:
            raise SystemExit(f"🔴 第 3 段だけの音の名前が前の段と重なる: {n}")
        L.append(row(n, by3[n], -1, 0.0, 0, None, by3[n]))   # 第 3 段だけの音 = 第 1 段・第 2 段の資産は無い（口 2 以下では鳴らさない）
    L.append("")
    L.append("#define XGEAR_CC_SOUND_LISTEN(X) \\")
    for n in listen_order(specs, D.get("listen_first", [])):
        L.append(f"	X({camel(n)}) \\")
    L.append("")
    L.append("#define XGEAR_CC_SOUND_LISTEN2(X) \\")
    for n in listen2:
        L.append(f"	X({camel(n)}) \\")
    L.append("")
    L.append("#define XGEAR_CC_SOUND_LISTEN3(X) \\")
    for n in listen3:
        L.append(f"	X({camel(n)}) \\")
    L.append("")
    wk = sky.get("wind_keys") or [[0, 0.0], [300, 0.0]]
    ck = sky.get("crystal_gain_keys") or [[0, 0.0], [300, 0.0]]
    ce = sky.get("crystal_every_s") or [7, 16]
    L.append(f"#define XGEAR_CC_SKY_EQUAL_POWER {1 if sky.get('equal_power', True) else 0}")
    L.append(f"#define XGEAR_CC_SKY_CRYSTAL_MIN_S {float(ce[0]):.2f}f")
    L.append(f"#define XGEAR_CC_SKY_CRYSTAL_MAX_S {float(ce[1]):.2f}f")
    L.append("#define XGEAR_CC_SKY_WIND_KEYS(X) \\")
    for t, w in wk:
        L.append(f"	X({float(t):.1f}f, {float(w):.3f}f) \\")
    L.append("")
    L.append("#define XGEAR_CC_SKY_CRYSTAL_KEYS(X) \\")
    for t, w in ck:
        L.append(f"	X({float(t):.1f}f, {float(w):.3f}f) \\")
    L.append("")
    nv = sum(int(s.get("variants", 1)) for s in by2.values())
    nv3 = sum(int(s.get("variants", 1)) for s in by3.values())
    return "\n".join(L) + "\n", (len(order), len(only2), len(by2), nv, len(only3), len(by3), nv3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text, (n1, n2only, n2, nv, n3only, n3, nv3) = build()
    info = f"{n1 + n2only + n3only} 行 = 第 1 段 {n1} + 第 2 段だけ {n2only} + 第 3 段だけ {n3only}・第 2 段の音 {n2}（版つきで {nv} 本）・第 3 段の音 {n3}（版つきで {nv3} 本）"
    if a.check:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        ok = cur == text
        print(f"[SFX-CPP] 生成物 {'✅ 設計と同じ（第 1 段 cc_sfx_specs.json・第 2 段 cc_sfx_specs2.json・第 3 段 cc_sfx_specs3.json）' if ok else '🔴 設計と違う = py -3 -X utf8 tools/audio/xgear_sfx_cpp.py で作り直す'}（{info}）")
        return 0 if ok else 1
    open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print(f"[SFX-CPP] ✅ {OUT}（{info}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
