#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_ri_bot_stats.py — RI1 段 2 の bot の試合の数（DESIGN_ri1.md §14.12）を、無人の試合のサーバーのログから表にする。
  入力 = 無人の試合のラン（C:/xgear_tools/s5/batch/<名前>/s00N_c0/server.log）を口ごとに並べる:
    py -3 -X utf8 tools/net/xgear_ri_bot_stats.py --r7 <名前>[,<名前>…] --r0 <名前>[,<名前>…] [--md <書く先.md>]
  読む行:
    [CC-RI] 試合の終わり（口 7 だけ出る）= オーバードライブ・回復の弾・スローフィールド（突き出し 150・毎秒 40・杭に触れた回数・遅くなった回数・遅かった秒）
      🔴 実装の監査 2 巡目 破-3: 杭の数えは本物の機体だけ（分身の遅かった秒は別の欄）。触れた回数 = 触れ始め（前の触れから 0.25 秒より後）・遅くなった回数 = 旗 128 の立ち上がり
  🔴 実装の監査 2 巡目 破-2: --r7 のランが 1 本も無い（--r0 を渡した時は口 0 も）= 🔴 で終わりの値 1（「未測定」だけの表で通さない）
  🔴 3 巡目 気づき 3: 並べた名前のうち 1 つでも無ければ、表を出した後に 🔴 で終わりの値 1
    [CC-TTK] 試合の終わり（どの口でも）= 交戦の始め（5 秒 被弾が無かった後の最初の被弾）から撃破までの秒
    [CC-MATCH] 結果 = 撃破の数（killsA + killsB）・試合の長さ・bot ごとの生きていた秒と被撃破（平均の生存 = 生きていた秒の和 ÷ 被撃破の和）
  🔴 口 7 の試合には防御崩しと加速パネルが無い（段 5 まで）= 数は段 5 より後が正しい（§10.3）。表の頭に注を書く。
  測れなかった数は「未測定」（行が無い）と書く。
  🔴 監査 9 巡目 気づき 3（2026-12-23）: 🔴 の行（突き出しの 1 回ごとの行の数 ≠ 試合の終わりの数）が在れば終わりの値 1・まとめの表は見出しで合わせる（前は zip = 口 7 にだけ行が増えると 1 行ずれて最後の行が黙って落ちた）
  🔴 監査 9 巡目 気づき 4: --kind N = 各ランの server.log の [CC-MOVEKIND] 走行の型が全部 N か（行が無い・N でない = 🔴 で終わりの値 1）。表に「型」の欄（--kind が無くても出す）
  --batch = ランの置き場（既定 C:/xgear_tools/s5/batch・作り物を別の所に置く時だけ）
  🔴 監査 10 巡目 気づき 2: --kind が無くても、[CC-MOVEKIND] の行が無いラン・1 つの表の中で型が混じる = 🔴（頭の行に「--kind 無し = 型の線は引いていない」と書く）
  🔴 監査 10 巡目 気づき 5: ランの口を確かめる = --r7 は [CC-RI] の試合の終わりが口 7（[CC-TTK] が在れば口 7）/ --r0 は [CC-TTK] が口 0 で [CC-RI] の試合の終わりが無い
"""
import argparse
import io
import os
import re
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

BATCH = "C:/xgear_tools/s5/batch"
RE_RI = re.compile(r"\[CC-RI\] 試合の終わり t=([0-9.]+) 口 (\d+) ｜ オーバードライブ 使った (\d+)・退けた (\d+)・その間の弾 (\d+)・過熱で撃てなかった ([0-9.]+) 秒 ｜ "
                   r"回復の弾 撃った (\d+)・届いた (\d+)（回復 (\d+)）・消えた (\d+)・ロック無し (\d+)・退けた (\d+) ｜ "
                   r"スローフィールド 置いた (\d+)・出せない (\d+)・突き出し (\d+) 回（(\d+)）・毎秒 40 の回り (\d+)（(\d+)）・(?:杭に触れた|場に乗った) (\d+) 回（(?:触れ|乗り)始め・本物の機体）・遅くなった (\d+) 回・遅かった機体の秒 ([0-9.]+)（分身 ([0-9.]+) は別）(?:・円の内だが外した秒 宙 ([0-9.]+) / 高さ ([0-9.]+))?")   # 段 2b = 場に乗った・段 2 まで = 杭に触れた
RE_TTK = re.compile(r"\[CC-TTK\] 試合の終わり t=([0-9.]+) 口 (\d+) ｜ 敵による撃破 (\d+)（交戦の始めが無い (\d+)）｜ .*?中央値 ([-0-9.]+) 秒・平均 ([-0-9.]+)・25% ([-0-9.]+)・75% ([-0-9.]+)")
RE_RES = re.compile(r"\[CC-MATCH\] 結果 seed=(\d+) .*? t=([0-9.]+) len=(\d+) killsA=(\d+) killsB=(\d+)")
RE_BURST = re.compile(r"\[CC-RI\] t=([0-9.]+) スローフィールドの突き出し (\S+)（(-?[0-9.]+)）")   # 🔴 監査 8 巡目 気づき 6: 1 回ごと（分身 = ダメージ 0 も数える）
RE_KIND = re.compile(r"\[CC-MOVEKIND\] 走行の型 = (-?\d+)（")   # 🔴 監査 9 巡目 気づき 4
RE_BOT = re.compile(r"bot=([^,]+),(\d+),(\d+),(\d+),(\d+),(\d+),([0-9.]+),([0-9.]+),(\d+),(\d+),([0-9.]+),([0-9.]+),")


MISSING = []   # 🔴 監査 3 巡目 気づき 3: 並べた名前のうち 1 つでも無ければ終わりの値 1


def runs(names, batch=None):
    out = []
    for n in [x for x in (names or "").split(",") if x]:
        d = os.path.join(batch or BATCH, n)
        if not os.path.isdir(d):
            print("🔴 ランが無い: %s" % d); MISSING.append(n); continue
        k = 0
        for s in sorted(os.listdir(d)):
            p = os.path.join(d, s, "server.log")
            if os.path.exists(p):
                out.append((n + "/" + s, p)); k += 1
        print("  ラン %s: server.log %d 本" % (n, k))
        if k == 0:   # 🔴 監査 4 巡目 気づき 5: フォルダは在るのに server.log が 0 本（落ちたラン）= 黙って抜けない
            print("🔴 server.log が 0 本: %s" % d); MISSING.append(n)
    return out


def read(p):
    r = {"ri": None, "ttk": None, "res": None, "alive": 0.0, "deaths": 0, "burst": 0, "burst0": 0, "kind": []}
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RE_KIND.search(l)
        if m:
            r["kind"].append(int(m.group(1)))
        m = RE_RI.search(l)
        if m:
            r["ri"] = m
        m = RE_TTK.search(l)
        if m:
            r["ttk"] = m
        m = RE_BURST.search(l)
        if m:
            r["burst"] += 1
            r["burst0"] += 1 if float(m.group(3)) <= 0.0 else 0
        m = RE_RES.search(l)
        if m:
            r["res"] = m
            for b in RE_BOT.finditer(l):
                r["deaths"] += int(b.group(6)); r["alive"] += float(b.group(12))
    return r


def fmt(v, f="%.1f"):
    return "未測定" if v is None else (f % v)


def summarize(label, rs):
    rows = []
    n = len(rs)
    ok_res = [r for r in rs if r["res"]]
    ok_ri = [r for r in rs if r["ri"]]
    ok_ttk = [r for r in rs if r["ttk"]]
    def per_match(vals):
        return (sum(vals) / len(vals)) if vals else None
    kills = per_match([int(r["res"].group(4)) + int(r["res"].group(5)) for r in ok_res])
    life = per_match([r["alive"] / r["deaths"] for r in ok_res if r["deaths"] > 0])
    ttk_med = per_match([float(r["ttk"].group(5)) for r in ok_ttk if float(r["ttk"].group(5)) >= 0])
    ttk_avg = per_match([float(r["ttk"].group(6)) for r in ok_ttk if float(r["ttk"].group(6)) >= 0])
    g = lambda i, conv=int: per_match([conv(r["ri"].group(i)) for r in ok_ri])
    rows.append(("試合の数（結果の行 / [CC-RI] / [CC-TTK]）", "%d（%d / %d / %d）" % (n, len(ok_res), len(ok_ri), len(ok_ttk))))
    rows.append(("撃破（1 試合・両チームの和）", fmt(kills)))
    rows.append(("撃破までの時間 = 交戦の始めから（中央値の平均・秒）", fmt(ttk_med, "%.2f")))
    rows.append(("撃破までの時間 = 交戦の始めから（平均の平均・秒）", fmt(ttk_avg, "%.2f")))
    rows.append(("平均の生存（生きていた秒の和 ÷ 被撃破）", fmt(life)))
    rows.append(("場に乗った回数（乗り始め・本物の機体・1 試合。段 2 のラン = 杭に触れた回数）", fmt(g(19))))
    rows.append(("遅くなった回数（旗 128 の立ち上がり・1 試合）", fmt(g(20))))
    rows.append(("遅くなっていた機体の秒（本物の機体・1 試合）", fmt(g(21, float))))
    rows.append(("分身の遅かった秒（別の数・1 試合）", fmt(g(22, float))))
    if ok_ri and all(r["ri"].group(23) is not None for r in ok_ri):   # 段 2b: 高さの帯（床の − 1.5〜+ 2.0 m）が、床の上の機体を取りこぼしていないかの証人
        rows.append(("円の内だが外した秒 = 宙に居た / 高さで外れた（1 試合）", "%s / %s" % (fmt(g(23, float)), fmt(g(24, float)))))
    b0 = per_match([r["burst0"] for r in ok_ri])
    rows.append(("突き出しの回数〔うちダメージ 0 = 分身など〕（ダメージの和）", ("%s〔%s〕（%s）" % (fmt(g(15)), fmt(b0), fmt(g(16), "%.0f"))) if ok_ri else "未測定"))
    bad_b = [r for r in ok_ri if r["burst"] != int(r["ri"].group(15))]
    if bad_b:
        rows.append(("🔴 突き出しの 1 回ごとの行の数 ≠ 試合の終わりの数", "・".join("%d ≠ %s" % (r["burst"], r["ri"].group(15)) for r in bad_b)))
    rows.append(("毎秒 40 の回り（ダメージの和）", ("%s（%s）" % (fmt(g(17)), fmt(g(18), "%.0f"))) if ok_ri else "未測定"))
    rows.append(("スローフィールドを置いた（出せない）", ("%s（%s）" % (fmt(g(13)), fmt(g(14)))) if ok_ri else "未測定"))
    rows.append(("回復 250 が届いた（撃った・消えた・ロック無し）", ("%s（%s・%s・%s）" % (fmt(g(8)), fmt(g(7)), fmt(g(10)), fmt(g(11)))) if ok_ri else "未測定"))
    rows.append(("オーバードライブを使った（退けた・その間の弾）", ("%s（%s・%s）" % (fmt(g(3)), fmt(g(4)), fmt(g(5), "%.0f"))) if ok_ri else "未測定"))
    rows.append(("過熱の間に撃てなかった秒（1 試合）", fmt(g(6, float))))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--r7", default="")
    ap.add_argument("--r0", default="")
    ap.add_argument("--md", default="")
    ap.add_argument("--kind", default="")    # 🔴 監査 9 巡目 気づき 4: 走行の型の証人（[CC-MOVEKIND]）を確かめる
    ap.add_argument("--batch", default="")   # 作り物の置き場（既定 = BATCH）
    a = ap.parse_args()
    R7 = [(n, read(p)) for n, p in runs(a.r7, a.batch)]
    R0 = [(n, read(p)) for n, p in runs(a.r0, a.batch)]
    if not R7 or (a.r0 and not R0):   # 🔴 実装の監査 2 巡目 破-2: 0 本で通さない
        print("🔴 ランが無い: 口 7 %d 本（--r7 %s）・口 0 %d 本（--r0 %s）= 何も測っていない" % (len(R7), a.r7 or "なし", len(R0), a.r0 or "なし"))
        return 1
    out = []
    out.append("🔴 口 7 の試合には防御崩しと加速パネルが無い（段 5 まで）= 数は段 5 より後が正しい（§10.3）。数は 1 試合あたりの平均。")
    out.append("🔸 突き出しの回数は分身への突き出し（ダメージ 0）も数える（C++ の数え RiBurstHits）= 〔0 が N〕で分けて出す。場に乗った回数・遅かった秒は本物の機体だけ（監査 8 巡目 気づき 6）。")
    kinds = [(n, r["kind"]) for n, r in R7 + R0]
    allk = sorted(set(x for _, k in kinds for x in k))
    bad_kind = [n for n, k in kinds if not k or (a.kind != "" and any(x != int(a.kind) for x in k))]   # 🔴 10 巡目 気づき 2: 行が無いのは --kind が無くても 🔴
    mixed = a.kind == "" and len(allk) > 1   # 🔴 10 巡目 気づき 2: --kind が無い時も、型が混じる表は 🔴（--kind が在れば bad_kind が拾う）
    if a.kind != "":
        kmsg = " ｜ --kind %s: %s" % (a.kind, ("✅ 全 %d 本" % len(kinds)) if not bad_kind else ("🔴 %d 本が違う / 行が無い" % len(bad_kind)))
    else:
        kmsg = " ｜ --kind 無し = 型の線は引いていない（行が無い・型が混じる だけ確かめた: %s）" % ("✅" if not bad_kind and not mixed else "🔴")
    out.append("🔸 走行の型（server.log の [CC-MOVEKIND]）: %s%s" % ("・".join("%s = %s" % (n.split("/")[0], "/".join(str(x) for x in k) if k else "行が無い") for n, k in kinds), kmsg))
    # 🔴 10 巡目 気づき 5: ランの口（--r7 / --r0 の取り違えを通さない）
    bad_mouth = [n for n, r in R7 if (r["ri"] and r["ri"].group(2) != "7") or (r["ttk"] and r["ttk"].group(2) != "7")] + \
                [n for n, r in R0 if r["ri"] or not r["ttk"] or r["ttk"].group(2) != "0"]
    out.append("")
    out.append("| ラン | 口 | 種 | 型 | 撃破 | 交戦→撃破 中央値 | 平均の生存 | 場に乗った | 遅くなった | 遅かった秒 | 突き出し | 毎秒 40 の回り | 回復が届いた | OD 使った | 過熱で撃てない秒 |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for lab, RR in (("7", R7), ("0", R0)):
        for n, r in RR:
            res, ri, tk = r["res"], r["ri"], r["ttk"]
            na = "—" if lab == "0" else "未測定"
            out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                n, lab, res.group(1) if res else "?", "/".join(str(x) for x in r["kind"]) or "行が無い",
                (int(res.group(4)) + int(res.group(5))) if res else "未測定",
                tk.group(5) if tk else "未測定",
                ("%.1f" % (r["alive"] / r["deaths"])) if (res and r["deaths"]) else "未測定",
                ri.group(19) if ri else ("—（口 0）" if lab == "0" else "未測定"),
                ri.group(20) if ri else ("—" if lab == "0" else "未測定"),
                ri.group(21) if ri else ("—" if lab == "0" else "未測定"),
                ("%s〔0 が %d〕（%s）" % (ri.group(15), r["burst0"], ri.group(16))) if ri else na,
                ("%s（%s）" % (ri.group(17), ri.group(18))) if ri else na,
                ri.group(8) if ri else na, ri.group(3) if ri else na, ri.group(6) if ri else na))
    out.append("")
    S7 = summarize("口 7", [r for _, r in R7])
    S0 = summarize("口 0", [r for _, r in R0])
    out.append("| 数（1 試合の平均）| 口 7 | 口 0 |")
    out.append("|---|---|---|")
    # 🔴 監査 9 巡目 気づき 3: 見出しで合わせる（片方にだけ在る行は、もう片方を「—」）
    d7, d0 = dict(S7), dict(S0)
    keys = [k for k, _ in S7] + [k for k, _ in S0 if k not in d7]
    for k in keys:
        out.append("| %s | %s | %s |" % (k, d7.get(k, "—"), d0.get(k, "—") if R0 else "未測定"))
    txt = "\n".join(out)
    print(txt)
    if a.md:
        with io.open(a.md, "w", encoding="utf-8") as fh:
            fh.write(txt + "\n")
    bad = [n for n, r in R7 if not r["ri"] or not r["res"]]
    if bad:
        print("🔴 口 7 のランに [CC-RI] か結果の行が無い: " + ", ".join(bad))
        return 1
    reds = [k for k in keys if k.startswith("🔴")]
    if reds:   # 🔴 監査 9 巡目 気づき 3: 🔴 の行で終わりの値 1
        print("🔴 表に 🔴 の行 %d: %s" % (len(reds), " / ".join(reds)))
        return 1
    if bad_kind:   # 🔴 監査 9 巡目 気づき 4・10 巡目 気づき 2
        if a.kind != "":
            print("🔴 走行の型が %s でない / [CC-MOVEKIND] の行が無いラン %d 本: %s" % (a.kind, len(bad_kind), ", ".join(bad_kind)))
        else:
            print("🔴 [CC-MOVEKIND] の行が無いラン %d 本（--kind 無しでも通さない）: %s" % (len(bad_kind), ", ".join(bad_kind)))
        return 1
    if mixed:   # 🔴 10 巡目 気づき 2
        print("🔴 1 つの表の中で走行の型が混じる（%s）= --kind 無しでも通さない" % "・".join(str(x) for x in allk))
        return 1
    if bad_mouth:   # 🔴 10 巡目 気づき 5
        print("🔴 ランの口が --r7 / --r0 と合わない %d 本: %s" % (len(bad_mouth), ", ".join(bad_mouth)))
        return 1
    if MISSING:
        print("🔴 並べた名前のうち無いラン %d 本: %s（表は在るランだけ）" % (len(MISSING), ", ".join(MISSING)))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
