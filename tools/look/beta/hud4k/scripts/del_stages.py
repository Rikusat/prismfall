# -*- coding: utf-8 -*-
"""HUD4k 手順 1（Ric 2026-12-19・docs/78 §5z-57）: 消してよいと言われた 5 つの置き場だけを消す。
名前の型で消さない = 下の 5 行の道そのものだけ。消す前と後の空き・置き場ごとのファイルの数と大きさを書く。
  使い方: py -3 -X utf8 del_stages.py [--go]   （--go が無ければ数えるだけ）
"""
import os
import shutil
import sys

TARGETS = [
    "C:/xgear_tools/pkg1/stage",
    "C:/xgear_tools/pkg1/stage_dist",
    "C:/xgear_tools/hud4i/stage_c1",
    "C:/xgear_tools/hud4i/stage_c2",
    "C:/xgear_tools/hud4i/stage_d1",
]
KEEP = [
    "C:/xgear_tools/load1/stage",
    "C:/xgear_tools/pkg1/stage_loose",
    "C:/xgear_tools/hud4j/stage",
    "C:/xgear_tools/hud4j/stage_dist_full",
    "C:/xgear_tools/hud4j/stage_dist",
]
OUT = "C:/xgear_tools/hud4k/del_stages.txt"


def free_gb():
    return shutil.disk_usage("C:/").free / 1024 ** 3


def count(d):
    n = 0
    size = 0
    uniq = {}
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            st = os.stat(p)
            n += 1
            size += st.st_size
            uniq[(st.st_dev, st.st_ino)] = (st.st_size, st.st_nlink)
    return n, size, uniq


def main():
    go = "--go" in sys.argv
    lines = []
    f0 = free_gb()
    lines.append("消す前の空き %.2f GB" % f0)
    allu = {}
    for d in TARGETS:
        if not os.path.isdir(d):
            lines.append("  無い: %s" % d)
            continue
        if os.path.islink(d):
            lines.append("  🔴 リンク = 触らない: %s" % d)
            continue
        n, size, uniq = count(d)
        allu.update(uniq)
        lines.append("  %s: %d 個・見かけ %.2f GB" % (d, n, size / 1024 ** 3))
    lines.append("  5 つの和（固いリンクを 1 回だけ数える）%.2f GB・ファイルの実体 %d 個" % (sum(v[0] for v in allu.values()) / 1024 ** 3, len(allu)))
    keep_before = {}
    for d in KEEP:
        if os.path.isdir(d):
            n, size, _ = count(d)
            keep_before[d] = (n, size)
    if go:
        for d in TARGETS:
            if os.path.isdir(d) and not os.path.islink(d):
                shutil.rmtree(d)
                lines.append("  消した: %s（残っている = %s）" % (d, os.path.exists(d)))
        f1 = free_gb()
        lines.append("消した後の空き %.2f GB（差 %+.2f GB）" % (f1, f1 - f0))
        for d in KEEP:
            if d in keep_before:
                n, size, _ = count(d)
                ok = (n, size) == keep_before[d]
                lines.append("  残した置き場 %s: %d 個・%.2f GB %s" % (d, n, size / 1024 ** 3, "✅ 数と大きさは前と同じ" if ok else "🔴 変わった"))
    else:
        lines.append("（数えただけ・--go で消す）")
    txt = "\n".join(lines)
    print(txt)
    if go:
        open(OUT, "w", encoding="utf-8").write(txt + "\n")


main()
