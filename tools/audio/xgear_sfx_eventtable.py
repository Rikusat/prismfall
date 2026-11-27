# -*- coding: utf-8 -*-
"""出来事の表（Ric 追記 2026-11-28 05:59 の A）= 音ごとに「どの出来事の何 ms に合わせたか」+ お手本の見え（06:16）。
   設計（data/audio/cc_sfx_specs.json）+ お手本の見え（data/audio/cc_sfx_reflook.json）+ 測った数（<round>/metrics.csv）から作る = 手で写さない。

  py -3 -X utf8 tools/audio/xgear_sfx_eventtable.py --round r1 [--md 出力]
"""
import argparse
import csv
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--md")
    a = ap.parse_args()
    D = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_specs.json"), encoding="utf-8"))
    specs = D["sounds"]
    first = D.get("listen_first", [])
    rl = json.load(open(os.path.join(ROOT, "data", "audio", "cc_sfx_reflook.json"), encoding="utf-8"))
    rmap = {n: k for k, ns in rl["map"].items() for n in ns}
    mp = os.path.join(ROOT, "tools", "look", "beta", "sfx", a.round, "metrics.csv")
    M = {r["name"]: r for r in csv.DictReader(open(mp, encoding="utf-8"))}
    by = {s["name"]: s for s in specs}
    order = [by[x] for x in first] + [s for s in sorted(specs, key=lambda s: (int(s["pri"]), specs.index(s))) if s["name"] not in set(first)]   # 聴く順（聴き比べ・聴く用のフォルダと同じ）
    L = ["| 聴く順 | 名前 | 日本語の名 | 鳴らすコードの出来事 | 頭 ms | 溜め ms（コード）| 前打ち ms（お手本の溜め）| 長さ 設計 ms | 長さ 実際 ms | 山 ms | お手本の見え（全体 ms・山 ms）| 前の版の音 |",
         "|---:|---|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for i, s in enumerate(order, 1):
        m = M.get(s["name"], {})
        lk = rl["looks"].get(rmap.get(s["name"])) if rmap.get(s["name"]) else None
        lks = (f"{lk['label'].split('（')[0]}（{lk['total_ms']}・{lk['peak_ms']}）" if lk and lk.get("total_ms") else (lk["label"].split("（")[0] + "（持続）" if lk else "—"))
        oa = s.get("old_as")
        old = (f"`{oa['name']}` × {oa['gain']}" if oa else ("同じ名前" if i and s["name"] in {"shot_assault", "shot_defender", "shot_support", "shot_operator", "shot_jammer", "hit_dealt", "hit_taken", "kill", "killed", "crystal_grow", "crystal_break", "beam_repair", "beam_stun", "stunned", "scan", "drone", "decoy_out", "decoy_pop", "sealed", "rush", "impact", "ray_warn", "ray_land", "boost", "cap_tick", "cap_taken", "cap_lost", "endgame_warn", "bridge", "countdown", "win", "lose", "confirm"} else "無し（新しく足した）"))
        f = lambda v: "—" if v in (None, "") else f"{float(v):.0f}"
        L.append(f"| {i} | `{s['name']}` | {s['label']} | {s['event']} | {s.get('head_ms', 0)} | {s.get('windup_ms', 0)} | {s.get('pre_ms', 0)} | {s.get('len_ms', '—（ループ）')} | {f(m.get('audible_ms'))} | {f(m.get('peak_ms'))} | {lks} | {old} |")
    out = "\n".join(L)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(out + "\n")
    print(out[:800])
    print(f"... {len(order)} 行")
    return 0


if __name__ == "__main__":
    sys.exit(main())
