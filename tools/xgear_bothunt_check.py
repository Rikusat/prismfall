#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_bothunt_check.py — [BOT-HUNT] テレメトリの読み取り（v62-10 / docs/59 C-16）

🔴 何を見る道具か:
   「bot の狩りが中盤で止まる」を**推測でなく秒で**名指しするために、
   bot ごと毎秒の 1 行（状態 / 目標を決めた**枝** / 獲物選定の除外理由 / 最終 PE 得点 /
   移動距離 / 無狩り連続秒）を集計する。

🔴 この道具が意図的に**しない**こと:
   ・門（距離・状態・級）を書き写して「候補が在るはず」と判定すること。
     候補の可否は**実選定コードが吐いた数**（ログの「獲物選定=」欄）だけを読む。
     ここで門を再実装すると、実装と検査が別々に育って両方が嘘になる（docs/56 類型A）。
   ・0 件を ✅ にすること。「狩っていない」は件数ではなく**秒**で出す（docs/56 §1b）。

使い方:
   py -3 tools/xgear_bothunt_check.py <XGear5.log> [--around 170] [--window 30]
   py -3 tools/xgear_bothunt_check.py <log1> <log2> <log3> --compare   # ラン間のばらつき
"""
from __future__ import annotations

import argparse
import io
import re
import sys
from collections import Counter, defaultdict

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

SEP = "｜"

RE_ROW = re.compile(
    r"\[BOT-HUNT\] t=(?P<t>[\d.]+) wt=(?P<wt>[\d.]+) (?P<name>\S+?)\((?P<arch>[A-Z]+)\) "
    r"状態=(?P<st>\S+) 枝=(?P<src>\S+) 目標=(?P<tgt>.*?) " + SEP + r" 獲物選定=(?P<sel>.*?) " + SEP +
    r" PE生存=(?P<pe>\d+)\(浮上(?P<lev>\d+)\) 最寄PE=(?P<near>-?[\d.]+)m\((?P<nearkey>.*?)\) " + SEP +
    r" 網CD=(?P<netcd>-?[\d.]+)/(?P<botnetcd>-?[\d.]+) ドローン=(?P<drone>\d) " + SEP +
    r" 最終PE得点=(?P<lastpe>\S+) 移動=(?P<mv>[\d.]+)m/s 累積=(?P<cum>[\d.]+)m " + SEP +
    r" 狩=(?P<hunt>\d) 無狩り連続=(?P<nohunt>[\d.]+)s スコア=(?P<score>-?[\d.]+) evo(?P<evo>\d)")

RE_TRANS = re.compile(
    r"\[BOT-HUNT\] 遷移 t=(?P<t>-?[\d.]+) (?P<name>\S+?)\((?P<arch>[A-Z]+)\) "
    r"状態 (?P<sa>\S+)→(?P<sb>\S+) " + SEP + r" 枝 (?P<ga>\S+)→(?P<gb>\S+) " + SEP +
    r" 目標 (?P<tgt>.*?) " + SEP + r" 相手 (?P<rival>\S+)/(?P<rd>-?[\d.]+)m")

RE_CENSUS = re.compile(
    r"\[BOT-HUNT-CENSUS\] t=(?P<t>\d+) 狩っている (?P<nh>\d+)/(?P<nb>\d+) 機 " + SEP +
    r" 無狩り最長連続 (?P<streak>[\d.]+)s\((?P<who>\S+?)\) " + SEP +
    r" PE 在庫 (?P<pe>\d+)\(浮上 (?P<lev>\d+)\) " + SEP + r" 枝の在庫: (?P<hist>.*)")

RE_TOTAL = re.compile(r"\[BOT-HUNT\] 総括 t=(?P<t>[\d.]+)s 機体 (?P<n>\d+) 機"
                      r"(?: BotFix11=(?P<fix>\d))?: "
                      r"狩っている (?P<h>[\d.]+)s \((?P<hp>[\d.]+)%\) / "
                      r"狩っていない (?P<nh>[\d.]+)s \((?P<nhp>[\d.]+)%\)"
                      r" " + SEP + r" 無狩り最長連続 (?P<streak>[\d.]+)s")
RE_SRCSEC = re.compile(r"\[BOT-HUNT\] 枝の占有秒（合算 (?P<tot>[\d.]+)s）: (?P<hist>.*)")

RE_ECON = re.compile(r"\[ECON\] t=(?P<t>\d+) 幕=(?P<act>\d+) 先頭=(?P<lead>\S+) gap12=(?P<gap>[-\d.]+)"
                     r" 撃墜\(bot\)=(?P<sd>\d+) PE密度\(40m\) 1位=(?P<d1>[\d.]+) 他平均=(?P<dr>[\d.]+)"
                     r" \| (?P<row>.*)")
RE_BUILD = re.compile(r"=== (XGear cpp v[\d\-]+)")
RE_SCOREPE = re.compile(r"\[SCORE\] PE (捕獲|撃破) (\S+) (\S+)級 差し渡し ([\d.]+)m → ([\d.]+) 点")
RE_BOTITEM = re.compile(r"\[BOT-ITEM\] 総括")


def load(path):
    rows, trans, census, econ = [], [], [], []
    total, srcsec, build = None, None, None
    peslines = 0
    attract = Counter()
    for ln in io.open(path, encoding="utf-8", errors="replace"):
        if build is None and "=== XGear cpp v" in ln:
            m = RE_BUILD.search(ln)
            if m:
                build = m.group(1)
        if "BOT-HUNT" in ln:
            m = RE_ROW.search(ln)
            if m:
                rows.append(m.groupdict())
                continue
            m = RE_TRANS.search(ln)
            if m:
                trans.append(m.groupdict())
                continue
            m = RE_CENSUS.search(ln)
            if m:
                census.append(m.groupdict())
                continue
            m = RE_TOTAL.search(ln)
            if m:
                total = m.groupdict()
                continue
            m = RE_SRCSEC.search(ln)
            if m:
                srcsec = m.groupdict()
        elif "[ECON] t=" in ln:
            m = RE_ECON.search(ln)
            if m:
                econ.append(m.groupdict())
        elif "[SCORE] PE " in ln and RE_SCOREPE.search(ln):
            peslines += 1
        elif "[EVENT] 吸引 set" in ln:
            m = re.search(r"吸引 set（(.+?)）", ln)
            attract[m.group(1) if m else "?"] += 1
    return dict(rows=rows, trans=trans, census=census, econ=econ, total=total,
                srcsec=srcsec, build=build, pe_score_events=peslines, attract=attract)


def bucket_table(rows, width=30):
    """秒バケットごとの『枝の bot-秒』。1 行 = 1 bot-秒 なので件数がそのまま秒になる。"""
    buckets = defaultdict(Counter)
    hunt = defaultdict(lambda: [0, 0])
    for r in rows:
        b = int(float(r["t"]) // width) * width
        buckets[b][r["src"]] += 1
        hunt[b][0 if r["hunt"] == "0" else 1] += 1
    return buckets, hunt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="+")
    ap.add_argument("--around", type=float, default=170.0)
    ap.add_argument("--window", type=float, default=30.0)
    ap.add_argument("--bucket", type=float, default=30.0)
    ap.add_argument("--tmax", type=float, default=360.0,
                    help="この試合時刻までを解析対象にする（既定 360 = V43::SES_TotalSec）。"
                         "🔴 スモークは試合終了後も走り続け SessionTime は増え続けるので、"
                         "窓を切らないと『試合中の在庫』に場外の秒が混ざる")
    ap.add_argument("--compare", action="store_true")
    a = ap.parse_args()

    datas = []
    for p in a.logs:
        d = load(p)
        d["path"] = p
        n_all = len(d["rows"])
        # 🔴 試合終了後は **SessionTime が上限で飽和する**（t=360 のまま増えない）ので、
        #   t だけで窓を切っても場外の秒が「t=360」として混ざる（実測: 無狩り最長が
        #   271s → 333s に水増しされた）。world 時刻 wt は飽和しないので、
        #   **t が上限に達した最初の瞬間の wt** を境にして切る。
        #   ※ この誤りは engine 側の積分（総括）と 1Hz 標本が食い違ったので見つかった —
        #     独立した 2 通りの測り方を持っていたこと自体が検出力だった。
        if d["rows"]:
            tcap = max(float(r["t"]) for r in d["rows"])
            first = min((float(r["wt"]) for r in d["rows"] if float(r["t"]) >= tcap - 1e-6),
                        default=None)
            if first is not None:
                d["rows"] = [r for r in d["rows"] if float(r["wt"]) <= first + 1.5]
        d["rows"] = [r for r in d["rows"] if float(r["t"]) <= a.tmax]
        d["dropped"] = n_all - len(d["rows"])
        d["trans"] = [r for r in d["trans"] if float(r["t"]) <= a.tmax]
        d["census"] = [c for c in d["census"] if float(c["t"]) <= a.tmax]
        d["econ"] = [e for e in d["econ"] if float(e["t"]) <= a.tmax]
        datas.append(d)

    for d in datas:
        print("=" * 100)
        print(f"■ {d['path']}   BuildTag={d['build']}")
        rows = d["rows"]
        if not rows:
            print("🔴 [BOT-HUNT] 行が 0 — 計器が出ていない（xgear.BotHuntLog / ビルドを疑う）")
            continue
        names = sorted({r["name"] for r in rows})
        ts = [float(r["t"]) for r in rows]
        print(f"  bot {len(names)} 体 / 標本 {len(rows)} bot-秒 / t={min(ts):.0f}〜{max(ts):.0f}s"
              f" / [SCORE] PE 行 {d['pe_score_events']} 件"
              f" / 🔴 試合後（SessionTime 飽和後）として除外 {d['dropped']} bot-秒")

        # ---- ① 枝の占有（バケット別）= 本件の主証拠 ----
        #   ⚠ この表は **1Hz の標本**（bot-秒）であって時間積分ではない。
        #     真の占有秒は engine 側の `[BOT-HUNT] 枝の占有秒`（⑥）を見ること。
        #     ここで見たいのは「その秒に**獲物選定が一度でも走ったか**」の推移である
        #     （選定は 0.6〜1.2s に 1 回しか走らないので、tick 占有で数えると必ず小さく見える）。
        print(f"\n  ---- ① 枝の占有（{a.bucket:.0f}s バケット・1Hz 標本 / 全 bot 合算）----")
        buckets, hunt = bucket_table(rows, a.bucket)
        srcs = [s for s, _ in Counter(r["src"] for r in rows).most_common()]
        head = "   t   " + "".join(f"{s[:13]:>14}" for s in srcs) + "   狩/無狩  選定実行率"
        print(head)
        for b in sorted(buckets):
            sub = [r for r in rows if int(float(r["t"]) // a.bucket) * a.bucket == b]
            ran = sum(1 for r in sub if not (r["sel"].startswith("未実行") or r["sel"].startswith("除外")))
            line = f"{b:>5.0f}  " + "".join(f"{buckets[b][s]:>14d}" for s in srcs)
            h = hunt[b]
            line += f"   {h[1]:>4d}/{h[0]:<4d}  {100.0*ran/max(1,len(sub)):>5.1f}%"
            print(line)

        # ---- ①c 状態の分布（🔴 v62-11 [Q]1 の検収 = 「FLEE を捨てる」だけになったか）----
        #   取り込み（t=190）以降に期待される形:
        #     FLEE = 0（= 逃げなくなる = v21 M-3 の演出が成立）
        #     かつ COLLECT > 0（= 狩りが戻った）
        #   v62-10（= xgear.BotFix11 0）は FLEE=0 だが **COLLECT も 0**（全部 HUNT）。
        #   FLEE=0 だけでは新旧を区別できない —**両方**を並べて初めて判定できる。
        print(f"\n  ---- ①c 状態の分布（{a.bucket:.0f}s バケット・bot-秒）----")
        print("   t      COLLECT    HUNT    FLEE  ｜ 判定（t>190 = 取り込み後）")
        for b in sorted(buckets):
            sub = [r for r in rows if int(float(r["t"]) // a.bucket) * a.bucket == b]
            c = Counter(r["st"] for r in sub)
            verdict = ""
            if b >= 190:
                if c["FLEE"] == 0 and c["COLLECT"] > 0:
                    verdict = "✅ FLEE 破棄 かつ 狩り(COLLECT)が在る"
                elif c["FLEE"] == 0:
                    verdict = "🔴 FLEE 破棄だが COLLECT 0 = HUNT 固定（v62-10 の形）"
                else:
                    verdict = "🔴 FLEE が出ている = 演出が成立していない"
            print(f"{b:>5.0f}  {c['COLLECT']:>9d} {c['HUNT']:>7d} {c['FLEE']:>7d}  ｜ {verdict}")

        # ---- ①b 枝ごとの平均速度（「止まっている」と「走っているが狩らない」を分ける）----
        print("\n  ---- ①b 枝ごとの平均速度 [m/s]（走っているのに狩らない、を見分ける）----")
        spd = defaultdict(list)
        for r in rows:
            spd[r["src"]].append(float(r["mv"]))
        for s in srcs:
            v = spd[s]
            print(f"   {s:<16} n={len(v):>5}  平均 {sum(v)/len(v):>5.1f} m/s"
                  f"  中央 {sorted(v)[len(v)//2]:>5.1f}")

        # ---- ② 獲物選定が走ったか（「未実行」= 枝が到達していない）----
        print("\n  ---- ② 獲物選定コードの到達（実選定が吐いた欄をそのまま数える）----")
        notrun = sum(1 for r in rows if r["sel"].startswith("未実行"))
        flee = sum(1 for r in rows if r["sel"].startswith("除外"))
        ran = len(rows) - notrun - flee
        print(f"   走った {ran} bot-秒 / 🔴未実行(COLLECT 未到達) {notrun} bot-秒（{100.0*notrun/len(rows):.1f}%）"
              f" / 除外(FLEE=設計どおり) {flee} bot-秒（{100.0*flee/len(rows):.1f}%）")
        passes = Counter()
        for r in rows:
            if r["sel"].startswith("未実行") or r["sel"].startswith("除外"):
                continue
            m = re.match(r"通過(\d+) 最寄(-?[\d.]+)m", r["sel"])
            if m:
                passes["通過0" if m.group(1) == "0" else "通過≥1"] += 1
        print(f"   走った秒の内訳: " + " / ".join(f"{k}={v}" for k, v in passes.most_common()))
        blockers = Counter(r["src"] for r in rows if r["sel"].startswith("未実行"))
        print("   未実行だった秒に**目標を決めていた枝**: "
              + " / ".join(f"{k}={v}({100.0*v/max(1,notrun):.0f}%)"
                           for k, v in blockers.most_common()))
        print("   事件吸引 set の内訳（18s 窓 × 140m）: "
              + (" / ".join(f"{k}={v}" for k, v in d["attract"].most_common()) or "0 件"))

        # ---- ③ PE 在庫 vs 最寄り PE（(iv) の検証材料）----
        print("\n  ---- ③ PE 在庫と最寄り距離（bot 視点・独立走査）----")
        for b in sorted(buckets):
            sub = [r for r in rows if int(float(r["t"]) // a.bucket) * a.bucket == b]
            pe = [int(r["pe"]) for r in sub]
            near = [float(r["near"]) for r in sub if float(r["near"]) >= 0]
            near.sort()
            med = near[len(near) // 2] if near else -1
            print(f"   t={b:>4.0f}  PE 在庫 中央 {sorted(pe)[len(pe)//2]:>3d} ｜ "
                  f"最寄 PE 中央 {med:>6.1f}m / 最小 {near[0] if near else -1:>6.1f}m / "
                  f"最大 {near[-1] if near else -1:>6.1f}m")

        # ---- ④ 無狩り連続秒（docs/56 §1b の在庫）----
        print("\n  ---- ④ 無狩り連続秒（持続状態 = 在庫。件数ではなく秒で見る）----")
        for n in names:
            sub = [r for r in rows if r["name"] == n]
            mx = max(float(r["nohunt"]) for r in sub)
            arch = sub[0]["arch"]
            last = sub[-1]
            first_long = next((float(r["t"]) - float(r["nohunt"]) for r in sub
                               if float(r["nohunt"]) >= 60.0), None)
            print(f"   {n:<24}({arch:<9}) 無狩り最長 {mx:>5.0f}s / 最終スコア {float(last['score']):>6.0f}"
                  f" / 累積移動 {float(last['cum']):>6.0f}m"
                  f" / 60s 超の無狩りが始まった t={first_long if first_long is None else round(first_long)}")

        # ---- ④b bot ごとの枝の占有（誰の時間を何が食っているか）----
        print("\n  ---- ④b bot ごとの枝の占有 [bot-秒] ----")
        for n in names:
            sub = [r for r in rows if r["name"] == n]
            c = Counter(r["src"] for r in sub)
            arch = sub[0]["arch"]
            top = " ".join(f"{k}={v}" for k, v in c.most_common(5))
            print(f"   {n:<24}({arch:<9}) {top}")

        # ---- ⑤ t≈around の遷移の時系列 ----
        lo, hi = a.around - a.window, a.around + a.window
        print(f"\n  ---- ⑤ 遷移の時系列 t={lo:.0f}〜{hi:.0f}s ----")
        shown = 0
        for tr in d["trans"]:
            t = float(tr["t"])
            if lo <= t <= hi:
                print(f"   t={t:>6.1f} {tr['name']:<22}({tr['arch']:<9}) "
                      f"状態 {tr['sa']}→{tr['sb']:<8} 枝 {tr['ga']}→{tr['gb']:<16} "
                      f"相手 {tr['rival']}/{tr['rd']}m")
                shown += 1
                if shown >= 60:
                    print("   …（60 行で打ち切り）")
                    break
        if shown == 0:
            print("   （この窓に遷移なし = 枝も状態も固まっている。それ自体が所見）")

        # ---- ⑥ census / 総括 ----
        print("\n  ---- ⑥ census（10s）----")
        for c in d["census"]:
            print(f"   t={int(c['t']):>3d} 狩 {c['nh']}/{c['nb']} ｜ 無狩り最長 {float(c['streak']):>5.1f}s"
                  f"({c['who']}) ｜ PE {c['pe']}(浮上{c['lev']}) ｜ {c['hist'].strip()}")
        if d["total"]:
            tt = d["total"]
            print(f"\n   総括: 狩 {float(tt['h']):.0f}s ({tt['hp']}%) / 無狩り {float(tt['nh']):.0f}s "
                  f"({tt['nhp']}%) / 無狩り最長 {float(tt['streak']):.0f}s")
        if d["srcsec"]:
            print(f"   枝の占有秒: {d['srcsec']['hist']}")

        # ---- ⑦ スコア推移（[ECON] の実行）----
        print("\n  ---- ⑦ スコア推移（[ECON] 10s・**bot と AutoPilot を分けて出す**）----")
        print("       🔴 合算しない（docs/56 類型C）— bot が止まっていても AutoPilot が伸ばせば"
              "「合計」は動いて見える")
        botset = set(names)
        prev_b = prev_p = None
        for e in d["econ"]:
            bsum = psum = 0.0
            for x in (y for y in e["row"].split(",") if y):
                try:
                    nm, sc = x.split(":")[0], float(x.split(":")[1])
                except (IndexError, ValueError):
                    continue
                if nm in botset:
                    bsum += sc
                else:
                    psum += sc
            db = "" if prev_b is None else f"(+{bsum - prev_b:.0f})"
            dp = "" if prev_p is None else f"(+{psum - prev_p:.0f})"
            prev_b, prev_p = bsum, psum
            print(f"   t={int(e['t']):>3d} 幕{e['act']} bot計 {bsum:>7.0f} {db:>9} "
                  f"｜ AutoPilot {psum:>6.0f} {dp:>9} ｜ gap12={float(e['gap']):>6.0f} "
                  f"PE密度(40m) 1位={e['d1']} 他平均={e['dr']}")

    if a.compare and len(datas) > 1:
        print("=" * 100)
        print("■ ラン間のばらつき")
        for d in datas:
            if not d["total"]:
                print(f"  {d['path']}: 総括なし")
                continue
            tt = d["total"]
            rows = d["rows"]
            notrun = sum(1 for r in rows if r["sel"].startswith("未実行")) if rows else 0
            print(f"  {d['path'].split(chr(47))[-1]:<16} 無狩り {tt['nhp']}% / 最長 {float(tt['streak']):.0f}s"
                  f" / 選定未実行 {100.0*notrun/max(1,len(rows)):.1f}% / PE得点 {d['pe_score_events']} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
