# -*- coding: utf-8 -*-
"""音の名前の表（C++）を設計の JSON から作る = tools/ue/cpp_src/XGear/XGearCCSoundGen.h（生成物・手で直さない）。

- 並び: 前の 33 個 = XGearCCSound.cpp の前の合成の表 GR[] と同じ並び（前の合成の添字が変わらない）→ その後に新しい音を設計の並びで。
- 1 行 = X(列挙の名, 名前, 日本語の名, 種類 0 効果 / 1 知らせ, 大事さ, ループ, 頭 秒, 近 m, 遠 m, ピッチの揺らし %, 音量の揺らし dB, 同時の数, 長さ 秒)
使い方: py -3 -X utf8 tools/audio/xgear_sfx_cpp.py [--check]（--check = 生成物が設計と合っているかだけ見る）
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPECS = os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json")
SRC = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCSound.cpp")
OUT = os.path.join(ROOT, "tools", "ue", "cpp_src", "XGear", "XGearCCSoundGen.h")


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
    order = old + [s["name"] for s in specs if s["name"] not in old]
    idx = {n: i for i, n in enumerate(order)}
    L = ["// XGearCCSoundGen.h — 🔴 生成物（tools/audio/xgear_sfx_cpp.py が data/audio/cc_sfx_specs.json から作る・手で直さない）",
         "//   並び = 前の 33 個（XGearCCSound.cpp の前の合成の表 GR[] と同じ）→ 新しい音（設計の並び）。",
         "//   X(列挙の名, 名前, 日本語の名, 種類 0 効果 / 1 知らせ, 大事さ 1〜5, ループ, 頭 秒, 近 m, 遠 m（0 = 自機 = 2D・距離なし）, ピッチの揺らし %, 音量の揺らし dB, 同時の数, 長さ 秒, 前の音の添字（−1 = 前は鳴っていなかった）, 前の倍率, 大事な音 = 基準 C7 の 9 つ〔下げない組・ダッキング・距離の下限〕)",
         "//   XGEAR_CC_SOUND_LISTEN = 聴き比べの順（大事さの順 → 設計の並び = 影響度の高い音から・RUNBOOK と聴く用のフォルダと同じ）",
         "#pragma once", "", f"#define XGEAR_CC_SOUND_OLD_COUNT {len(old)}", "", "#define XGEAR_CC_SOUND_LIST(X) \\"]
    for n in order:
        s = by[n]
        w = s.get("world") or {}
        j = s.get("jitter") or {}
        lab = s["label"].replace('"', "'")
        L.append(f'\tX({camel(n)}, "{n}", "{lab}", {int(s["cat"])}, {int(s["pri"])}, {1 if s.get("loop") else 0}, '
                 f'{(s.get("head_ms", 0) or 0) / 1000:.3f}f, {float(w.get("near_m", 0)):.1f}f, {float(w.get("far_m", 0)):.1f}f, '
                 f'{float(j.get("pitch_pct", 0)):.2f}f, {float(j.get("vol_db", 0)):.2f}f, {int(s.get("max_conc", 2))}, {(s.get("len_ms", 0) or 0) / 1000:.3f}f, '
                 f'{old_index(n, s, idx, len(old))}, {old_gain(n, s, len(old), idx):.2f}f, {1 if n in imp else 0}) \\')
    L.append("")
    L.append("#define XGEAR_CC_SOUND_LISTEN(X) \\")
    for n in listen_order(specs, D.get("listen_first", [])):
        L.append(f"\tX({camel(n)}) \\")
    L.append("")
    return "\n".join(L) + "\n", len(order)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    text, n = build()
    if a.check:
        cur = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        ok = cur == text
        print(f"[SFX-CPP] 生成物 {'✅ 設計と同じ' if ok else '🔴 設計と違う = py -3 -X utf8 tools/audio/xgear_sfx_cpp.py で作り直す'}（{n} 行）")
        return 0 if ok else 1
    open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print(f"[SFX-CPP] ✅ {OUT}（{n} 行）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
