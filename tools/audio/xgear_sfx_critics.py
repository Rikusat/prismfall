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
    ap.add_argument("--base", default="sfx", help="ラウンドの置き場の親（tools/look/beta/<base>/<round>/key.json）。音の第 2 段 = sfx2")
    ap.add_argument("--key", default="", help="鍵の場所（空 = tools/look/beta/<base>/<round>/key.json）。音の第 2 段の第 2 ラウンドから = リポジトリの外")
    a = ap.parse_args()
    key = json.load(open(a.key or os.path.join(ROOT, "tools", "look", "beta", a.base, a.round, "key.json"), encoding="utf-8"))
    key = {i: v for i, v in key.items() if not i.startswith("_")}   # _sets など（番号でない欄）
    ctrl = {i: v for i, v in key.items() if v.get("control")}
    pos = {i for i, v in key.items() if v.get("positive")}   # 陽性対照（第 2 段）= 平均から外し、点を別に出す
    out = [f"# 批評の集計（{a.round}）", "", "| 役 | 崩しの番号を挙げた（その役が落とすべき物）| 落とせなかった | 採点を使うか | 平均の点（崩した音を除く）| 指摘の数 |", "|---|---|---|---|---:|---:|"]
    detail = []
    summary = {}
    for role in ("A", "B", "C"):
        p = os.path.join(a.dir, f"out_{role}.md")
        if not os.path.exists(p):
            out.append(f"| {role} | 🔴 答えのファイルが無い | — | 使わない | — | — |")
            continue
        t = open(p, encoding="utf-8", errors="replace").read()
        sus, pos_named = set(), set()
        for ln in section(t, "崩した音").splitlines():
            m1 = re.search(r"S\d{3}", ln)
            if m1 and (ln.lstrip().startswith(("-", "|", "*")) or ln.lstrip()[:1].isdigit()):
                if ln.lstrip(" -*|").startswith("陽性"):
                    pos_named |= set(re.findall(r"S\d{3}", ln))   # 🔴 「陽性: S…」の行は崩しの言い当てでない（音の第 2 段 = 前は崩しの誤りに数えていた）
                    continue
                body = re.sub(r"^\d+[.)]\s*", "", ln.lstrip(" -*|\t")).lstrip("*`（( ")
                if not re.match(r"S\d{3}", body):
                    continue   # 🔴 説明の行（「番号の当て方: … = S133」など・行の途中に番号）は崩しの言い当てでない（音の第 2 段 第 3 ラウンド = 前は崩しの誤りに数えていた）
                sus.add(m1.group(0))   # 行の先頭の番号だけ（同じ行の「元 S***」は崩しと数えない）
        mine = {i for i, v in ctrl.items() if role in (v.get("role") or "")}   # 役の欄は 1 文字（第 1 段）か、落とすべき役を並べた文字列（第 2 段の第 2 ラウンドから = "AC" など）
        hit = sorted(mine & sus)
        miss = sorted(mine - sus)
        false_pos = sorted(sus - set(ctrl))
        scores = {}
        for m in re.finditer(r"^\|\s*(S\d{3})\s*\|\s*([0-9]+(?:\.[0-9]+)?)\s*\|", section(t, "音ごとの点"), re.M):
            scores[m.group(1)] = float(m.group(2))
        real = [v for i, v in scores.items() if i not in ctrl and i not in pos]
        if "ver" in next(iter(key.values()), {}):   # 第 2 段: 版ごとの平均（s1 = 第 1 段の音・s2 = 第 2 段の音）と陽性対照の点
            byv = {}
            for i, v in scores.items():
                if i in key and i not in ctrl:
                    byv.setdefault(key[i]["ver"], []).append(v)
            detail.append("- 役 %s: 版ごとの平均 = %s" % (role, "・".join("%s %.2f（%d 個）" % (k, sum(v) / len(v), len(v)) for k, v in sorted(byv.items()))))
            newest = max((k for k in byv if re.fullmatch(r"s\d+", k)), key=lambda k: int(k[1:]), default=None)
            real = byv.get(newest, real)   # 平均の点 = 新しい方の版だけ（第 2 段 = s2・第 3 段 = s3・古い方は比べの土台）。🔴 第 3 段の第 1 ラウンドの集計は s2 を出していた（"s2" の決め打ち）
        avg = sum(real) / len(real) if real else float("nan")
        finds = [ln for ln in section(t, "指摘").splitlines() if ln.startswith("|") and re.search(r"S\d{3}", ln)]
        use = not miss
        pos_key = {i for i, v in key.items() if v.get("positive")}
        summary_pos = {"named": sorted(pos_named), "hit": sorted(pos_named & pos_key), "n_key": len(pos_key)}
        summary[role] = {"pos_named": summary_pos, "n_mine": len(mine), "by_ver": ({k: sum(v) / len(v) for k, v in byv.items()} if "ver" in next(iter(key.values()), {}) else {}), "use": use, "avg": avg, "n_scores": len(real), "hit": hit, "miss": miss, "false_pos": false_pos, "n_find": len(finds)}
        lab = lambda ids: ", ".join("%s（%s）" % (i, ctrl[i]["control"]) for i in ids) or "—"
        fp = ", ".join("%s（%s）" % (i, key[i]["name"]) for i in false_pos) or "無し"
        out.append("| %s | %s | %s | %s | %.2f（%d 個）| %d |" % (role, lab(hit), lab(miss), "✅ 使う" if use else "🔴 使わない（起こし直す）", avg, len(real), len(finds)))
        ctrl_scores = {i: scores.get(i) for i in ctrl}
        detail.append("- 役 %s: 崩した音の点 = %s ｜ 崩しでない物を崩しと言った = %s" % (role, "・".join("%s %s→%s" % (i, ctrl[i]["control"], "—" if v is None else v) for i, v in ctrl_scores.items()), fp))
    out += ["", "## 細部", ""] + detail
    txt = "\n".join(out)
    if a.md:
        open(a.md, "w", encoding="utf-8").write(txt + "\n")
    json.dump(summary, open(os.path.join(a.dir, "critics_summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
