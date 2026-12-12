# -*- coding: utf-8 -*-
# tune8 3 回目: job_mem.py の出力（ジョブごとの行）を、ジョブの種類ごとの表（報告の §R3-7 用）にまとめる。
#   使い方: py -3 -X utf8 job_mem_table.py <job_mem.py の出力> <mem_gate.log> <始めの時刻 HH:MM:SS> > 表.md
import io
import sys


def kind(tag):
    if tag.startswith("build_ctl6") or tag.startswith("build_r6"):
        return "証人のラン（決まった入力・サーバーだけ）"
    if tag.startswith("proto_shot") or tag.startswith("prot"):
        return "試作の測り（撮るリグ）"
    if tag.startswith("net_wit"):
        return "網の世界の陰性対照（UE 2 つ）"
    if tag.startswith("det_"):
        return "同じ種の試合（4 本ずつ）"
    if tag.startswith("script_") or tag.startswith("zdet"):
        return "証人のラン（決まった入力・サーバーだけ）"
    if tag.startswith("entry"):
        return "入口"
    if tag.startswith("flow"):
        return "導線"
    if tag.startswith("forma"):
        return "形 A（UE 2 つ）"
    if tag.startswith("teamkill"):
        return "チームの撃破（UE 2 つ）"
    if tag.startswith("ship"):
        return "出荷のコンパイル"
    if tag.startswith("cck"):
        return "盤面 B 既定"
    if tag.startswith("fix"):
        return "盤面 B 暗闇固定"
    if tag.startswith("cc"):
        return "盤面 A"
    if tag.startswith("build"):
        return "ビルド"
    return tag


def main():
    ls = [l.rstrip() for l in io.open(sys.argv[1], encoding="utf-8")]
    rows = [l for l in ls if l.startswith("| ") and not l.startswith("| 始め")]
    agg, order = {}, []
    for l in rows:
        c = [x.strip() for x in l.strip("|").split("|")]
        k = kind(c[1])
        if k not in agg:
            agg[k] = [0, 0, 99999.0, [], 0.0]
            order.append(k)
        a = agg[k]
        a[0] += 1
        a[1] += int(c[2])
        a[2] = min(a[2], float(c[3]))
        a[3].append(float(c[4]))
        a[4] = max(a[4], float(c[5]))
    out = ["| ジョブの種類 | 本数 | UE が動いていた秒 | 空きの最小 MB | 空きの中央（本ごとの中央の中央）MB | コミットの最大 MB |", "|---|---:|---:|---:|---:|---:|"]
    for k in order:
        a = agg[k]
        med = sorted(a[3])[len(a[3]) // 2]
        out.append("| %s | %d | %d | %.0f | %.0f | %.0f |" % (k, a[0], a[1], a[2], med, a[4]))
    gates = [l for l in io.open(sys.argv[2], encoding="utf-8") if l[:5] == "12-12" and l[6:14] >= sys.argv[3]]
    bad = [l for l in gates if "✅" not in l]
    out.append("")
    out.append("- %s。メモリの門（UE が無い時・ビルドとジョブの前）は 3 回目の間に %d 回 打って、通らなかった %d 回。" % (ls[-1], len(gates), len(bad)))
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
