# -*- coding: utf-8 -*-
"""批評役の答え（critic_A/B/C.md）を集計する = 陰性対照を落とせたか（落とせない役の点は使わない）・役ごとの平均の点（崩した音を除く）・指摘の一覧。

  py -3 -X utf8 tools/audio/xgear_sfx_critics.py --round r1 --dir <批評の置き場>
鍵 = tools/look/beta/sfx/<round>/key.json（番号 → 名前・崩しの種類・どの役が落とすべきか）。
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def section(text, head):
    m = re.search(r"^##\s*" + head + r".*?$(.*?)(?=^##\s|\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--md")
    a = ap.parse_args()
    key = json.load(open(os.path.join(ROOT, "tools", "look", "beta", "sfx", a.round, "key.json"), encoding="utf-8"))
    ctrl = {i: v for i, v in key.items() if v.get("control")}
    out = [f"# 批評の集計（{a.round}）", "", "| 役 | 崩しの番号を挙げた（その役が落とすべき物）| 落とせなかった | 採点を使うか | 平均の点（崩した音を除く）| 指摘の数 |", "|---|---|---|---|---:|---:|"]
    detail = []
    summary = {}
    for role in ("A", "B", "C"):
        p = os.path.join(a.dir, f"out_{role}.md")
        if not os.path.exists(p):
            out.append(f"| {role} | 🔴 答えのファイルが無い | — | 使わない | — | — |")
            continue
        t = open(p, encoding="utf-8", errors="replace").read()
        sus = set(re.findall(r"S\d{3}", section(t, "崩した音")))
        mine = {i for i, v in ctrl.items() if v.get("role") == role}
        hit = sorted(mine & sus)
        miss = sorted(mine - sus)
        false_pos = sorted(sus - set(ctrl))
        scores = {}
        for m in re.finditer(r"^\|\s*(S\d{3})\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|", section(t, "音ごとの点"), re.M):
            scores[m.group(1)] = float(m.group(2))
        real = [v for i, v in scores.items() if i not in ctrl]
        avg = sum(real) / len(real) if real else float("nan")
        finds = [ln for ln in section(t, "指摘").splitlines() if ln.startswith("|") and re.search(r"S\d{3}", ln)]
        use = not miss
        summary[role] = {"use": use, "avg": avg, "n_scores": len(real), "hit": hit, "miss": miss, "false_pos": false_pos, "n_find": len(finds)}
        out.append(f"| {role} | {', '.join(f'{i}（{ctrl[i]['control']}）' for i in hit) or '—'} | {', '.join(f'{i}（{ctrl[i]['control']}）' for i in miss) or '—'} | {'✅ 使う' if use else '🔴 使わない（起こし直す）'} | {avg:.2f}（{len(real)} 個）| {len(finds)} |")
        ctrl_scores = {i: scores.get(i) for i in ctrl}
        detail.append(f"- 役 {role}: 崩した音の点 = " + "・".join(f"{i} {ctrl[i]['control']}→{'—' if v is None else v}" for i, v in ctrl_scores.items()) +
                      f" ｜ 崩しでない物を崩しと言った = {', '.join(f'{i}（{key[i]['name']}）' for i in false_pos) or '無し'}")
    out += ["", "## 細部", ""] + detail
    txt = "\n".join(out)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt + "\n")
    json.dump(summary, open(os.path.join(a.dir, "critics_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
