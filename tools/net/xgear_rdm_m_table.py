# -*- coding: utf-8 -*-
"""RI1 段 5a（DESIGN_ri1.md §7.2・§16.19 G）: 記録 M1〜M12 の表を、bot の試合のログの束から作る。UE なし。
  py -3 -X utf8 tools/net/xgear_rdm_m_table.py <server.log> [<server.log> …] [--out 表.md]
  読む行（どれも「試合の終わり」の行だけ）: [CC-RDM-M]（機体ごと + まとめ）・[CC-RDM-S] まとめ・[CC-RDM-I]（機体ごと + まとめ）・[CC-SH] M4・[CC-TTK]・[CC-MATCH] 結果
  出す数 = 1 試合ごとの値の 真ん中（中央値）と 幅（最小〜最大）。M7（基金）= 無い（段 6）・M10（下りの通信量）= 形 A の別のラン = この表に無い。
  🔴 読めなかった試合・行が足りない試合は、数に入れずに頭の行に名指しで出す（黙って 0 と数えない）。
  --selftest = 陰性対照: 1 本目のログの写しから [CC-RDM-I] のまとめの行を抜く → その試合が「読めない」と名指しされる事 / 機体ごとの行を 1 つ抜く → 機体の数が合わないと名指しされる事。
"""
import io
import re
import statistics
import sys

ITEMS = ["cond", "mega", "hglass", "brk", "kit", "pan", "sen", "bea"]
ROLE_ITEM = {0: "brk", 1: "kit", 2: "pan", 3: "sen", 4: "bea"}


def num(pat, s, cast=float, default=None):
    m = re.search(pat, s)
    return cast(m.group(1)) if m else default


def items_of(s):
    return {k: int(v) for k, v in re.findall(r"(\w+) (\d+)", s) if k in ITEMS}


def parse(text):
    """1 試合 = dict か、足りない物の名前の並び"""
    R, miss = {"mach": [], "sh": []}, []
    for ln in text.splitlines():
        if "[CC-RDM-M] 試合の終わり" in ln:
            b = ln.split("[CC-RDM-M] ", 1)[1]
            if "まとめ" in b:
                R["m_sum"] = {"口": num(r"口 (\d+)", b, int), "機体": num(r"機体 (\d+)", b, int), "入り": num(r"入り (\d+)", b), "出": num(r"・出 (\d+)", b), "残り": num(r"残り (\d+)", b),
                              "買えた": num(r"買えた (\d+) 回", b, int), "退けた": num(r"退けた (\d+) 回", b, int), "自動": num(r"自動で働いた (\d+) 回", b, int),
                              "砂時計が効いた": num(r"砂時計が効いた (\d+) 回", b, int), "ポーチに残り": num(r"ポーチに残り (\d+)", b, int), "埋まっていて買えない": num(r"埋まっていて買えない (\d+)", b, int)}
            else:
                m = re.search(r"｜ (\S+)（チーム (\d)・役 (\d)・(bot|人)）", b)
                if not m:
                    continue
                seg = b.split("｜")
                buy = next((x for x in seg if "M2 買った" in x), "")
                lv = re.search(r"生きている ([\d.]+) / ([\d.]+)・倒れている ([\d.]+) / ([\d.]+)", b)
                R["mach"].append({"name": m.group(1), "team": int(m.group(2)), "role": int(m.group(3)), "入り": num(r"M1 入り (\d+)", b), "出": num(r"M1 入り \d+・出 (\d+)", b), "残り": num(r"残り (\d+)", b),
                                  "buy": items_of(buy), "届かない": [float(x) for x in lv.groups()] if lv else None,
                                  "ポーチに残り": num(r"M8 ポーチに残り (\d+)", b, int), "埋まっていて買えない": num(r"M12 埋まっていて買えない (\d+)", b, int), "自動": num(r"自動で働いた (\d+)", b, int), "V": num(r"V で使った (\d+)", b, int)})
        elif "[CC-RDM-S] 試合の終わり" in ln and "まとめ" in ln:
            R["s_sum"] = {"空にした": num(r"買って空にした枠 (\d+) 回", ln, int), "出した": num(r"次の品を出した (\d+) 回", ln, int), "枠に出ていない": num(r"枠に出ていない (\d+)", ln, int)}
        elif "[CC-RDM-I] 試合の終わり" in ln:
            b = ln.split("[CC-RDM-I] ", 1)[1]
            if "まとめ" in b:
                seg = b.split("｜")
                R["i_sum"] = {"use": items_of(seg[0]), "M11撃破": num(r"M11 撃破 (\d+)", b, int), "M11被撃破": num(r"M11 撃破 \d+・被撃破 (\d+)", b, int),
                              "ビーコン": [num(r"ビーコン: 置いた (\d+)", b, int), num(r"ビーコン: 置いた \d+・弾で壊れた (\d+)", b, int)],
                              "センサー": [num(r"センサー: 置いた (\d+)", b, int), num(r"センサー: 置いた \d+・弾で壊れた (\d+)", b, int)],
                              "M9": num(r"M9 同時に在った置く物の最大 (\d+)", b, int), "当たった弾": num(r"置く物に当たった弾 (\d+)", b, int),
                              "キット": num(r"キット: 働いた (\d+) 回", b, int), "キットの耐久": num(r"戻した耐久 (\d+)", b), "キットの秒": num(r"延ばした秒 ([\d.]+)", b),
                              "センサーが決めた": num(r"センサーが決めた延べ (\d+)", b, int), "ノイズ": num(r"ノイズの中 延べ ([\d.]+) 秒", b), "消えた": num(r"ロールの替わりで消えた (\d+)", b, int)}
        elif "[CC-SH] M4 " in ln:
            m = re.search(r"シールドが 1 以上あった ([\d.]+) 秒 / 生きていた ([\d.]+) 秒.*?割れた (\d+) 回", ln)
            if m:
                R["sh"].append((float(m.group(1)), float(m.group(2)), int(m.group(3))))
        elif "[CC-TTK] 試合の終わり" in ln:
            R["ttk"] = {"撃破": num(r"敵による撃破 (\d+)", ln, int), "中央値": num(r"中央値 ([\d.]+) 秒", ln), "25": num(r"25% ([\d.]+)", ln), "75": num(r"75% ([\d.]+)", ln)}
        elif "[CC-MATCH] 結果" in ln:
            R["match"] = {"winner": num(r"winner=(-?\d+)", ln, int), "A": num(r"scoreA=([\d.]+)", ln), "B": num(r"scoreB=([\d.]+)", ln), "t": num(r" t=([\d.]+)", ln), "killsA": num(r"killsA=(\d+)", ln, int), "killsB": num(r"killsB=(\d+)", ln, int)}
        elif "[CC-MOVEKIND]" in ln and "kind" not in R:
            R["kind"] = num(r"走行の型 = (\d)", ln, int)
    for k in ("m_sum", "s_sum", "i_sum", "ttk", "match"):
        if k not in R:
            miss.append(k)
    if "m_sum" in R and len(R["mach"]) != (R["m_sum"]["機体"] or -1):
        miss.append("機体ごとの行 %d ≠ まとめの機体 %s" % (len(R["mach"]), R["m_sum"]["機体"]))
    if not R["sh"]:
        miss.append("sh(M4)")
    return R, miss


def mm(vals, f="%.0f"):
    vals = [v for v in vals if v is not None]
    if not vals:
        return "無い"
    return (f + "（" + f + "〜" + f + "）") % (statistics.median(vals), min(vals), max(vals))


def table(runs):
    n = len(runs)
    T = []
    def row(key, what, val):
        T.append("| %s | %s | %s |" % (key, what, val))
    per = lambda fn: [fn(r) for r in runs]
    row("M1", "1 人の入り / 出 / 終わりの残り（機体の平均）", "%s / %s / %s" % (mm(per(lambda r: r["m_sum"]["入り"] / r["m_sum"]["機体"])), mm(per(lambda r: r["m_sum"]["出"] / r["m_sum"]["機体"])), mm(per(lambda r: r["m_sum"]["残り"] / r["m_sum"]["機体"]))))
    row("M2", "買った数（1 試合・8 機の和）", "・".join("%s %s" % (k, mm(per(lambda r, k=k: sum(m["buy"].get(k, 0) for m in r["mach"])))) for k in ITEMS))
    row("M2b", "専用アイテムを使った数（1 試合の和）", "・".join("%s %s" % (k, mm(per(lambda r, k=k: r["i_sum"]["use"].get(k, 0)))) for k in ITEMS[3:]) + " ｜ コンデンサ " + mm(per(lambda r: r["i_sum"]["use"].get("cond", 0))))
    row("M3", "残高が一番安い品に届いていなかった秒の割合（生きている間 / 倒れている間）", "%s %% / %s %%" % (
        mm(per(lambda r: 100.0 * sum(m["届かない"][0] for m in r["mach"]) / max(1e-6, sum(m["届かない"][1] for m in r["mach"]))), "%.1f"),
        mm(per(lambda r: 100.0 * sum(m["届かない"][2] for m in r["mach"]) / max(1e-6, sum(m["届かない"][3] for m in r["mach"]))), "%.1f")))
    row("M4", "シールドが 1 以上あった秒の割合 / 割れた回数（1 試合の和）", "%s %% / %s 回" % (mm(per(lambda r: 100.0 * sum(a for a, b, c in r["sh"]) / max(1e-6, sum(b for a, b, c in r["sh"]))), "%.1f"), mm(per(lambda r: sum(c for a, b, c in r["sh"])))))
    row("M5", "交戦の始めから撃破まで（試合の中央値）/ 敵による撃破の数", "%s 秒 / %s" % (mm(per(lambda r: r["ttk"]["中央値"]), "%.2f"), mm(per(lambda r: r["ttk"]["撃破"]))))
    def m6(r):
        w = r["match"]["winner"]
        if w not in (0, 1):
            return None
        a = sum(m["出"] for m in r["mach"] if m["team"] == w); b = sum(m["出"] for m in r["mach"] if m["team"] != w)
        return a / b if b > 0 else None
    row("M6", "勝った側の出 ÷ 負けた側の出（勝ち負けの付いた試合 %d 本）" % sum(1 for r in runs if m6(r) is not None), mm(per(m6), "%.2f"))
    row("M7", "基金", "無い（段 6）")
    row("M8", "ポーチで使われずに終わった品の数（1 試合の和）", mm(per(lambda r: r["m_sum"]["ポーチに残り"])))
    row("M9", "同時に在った置く物の最大数（盤面 B の最小 fps = ゲート cck の行）", mm(per(lambda r: r["i_sum"]["M9"])))
    row("M10", "下りの通信量", "形 A の別のラン（この表に無い）")
    row("M11", "専用アイテムを使ってから 10 秒の内の 撃破 / 被撃破（1 試合の和）", "%s / %s" % (mm(per(lambda r: r["i_sum"]["M11撃破"])), mm(per(lambda r: r["i_sum"]["M11被撃破"]))))
    row("M12", "ポーチ: 埋まっていて買えなかった回数 / 自動で働いた回数 / V で使った数（1 試合の和）", "%s / %s / %s" % (mm(per(lambda r: r["m_sum"]["埋まっていて買えない"])), mm(per(lambda r: r["m_sum"]["自動"])), mm(per(lambda r: sum(m["V"] or 0 for m in r["mach"])))))
    row("—", "買えた / 退けた（1 試合の和）", "%s / %s" % (mm(per(lambda r: r["m_sum"]["買えた"])), mm(per(lambda r: r["m_sum"]["退けた"]))))
    row("—", "ビーコン 置いた / 弾で壊れた ｜ センサー 置いた / 弾で壊れた ｜ 置く物に当たった弾", "%s / %s ｜ %s / %s ｜ %s" % (mm(per(lambda r: r["i_sum"]["ビーコン"][0])), mm(per(lambda r: r["i_sum"]["ビーコン"][1])), mm(per(lambda r: r["i_sum"]["センサー"][0])), mm(per(lambda r: r["i_sum"]["センサー"][1])), mm(per(lambda r: r["i_sum"]["当たった弾"]))))
    row("—", "補修キット 働いた回数 / 戻した耐久 / 延ばした秒", "%s / %s / %s" % (mm(per(lambda r: r["i_sum"]["キット"])), mm(per(lambda r: r["i_sum"]["キットの耐久"])), mm(per(lambda r: r["i_sum"]["キットの秒"]), "%.1f")))
    row("—", "センサーが決めた延べ（見通しで見えなかった敵を映した回数）/ ノイズの中に居た延べの秒", "%s / %s" % (mm(per(lambda r: r["i_sum"]["センサーが決めた"])), mm(per(lambda r: r["i_sum"]["ノイズ"]), "%.1f")))
    row("—", "勝ち（チーム 0 / 1 / 付かない）・試合の長さ", "%d / %d / %d ・ %s 秒" % (sum(1 for r in runs if r["match"]["winner"] == 0), sum(1 for r in runs if r["match"]["winner"] == 1), sum(1 for r in runs if r["match"]["winner"] not in (0, 1)), mm(per(lambda r: r["match"]["t"]))))
    head = "| 記録 | 何の数 | 真ん中（最小〜最大）・%d 試合 |\n|---|---|---|" % n
    return head + "\n" + "\n".join(T)


def run(paths, texts=None):
    runs, bad = [], []
    for i, p in enumerate(paths):
        t = texts[i] if texts else io.open(p, encoding="utf-8", errors="replace").read()
        R, miss = parse(t)
        if miss:
            bad.append("%s = %s" % (p, "・".join(miss)))
        else:
            runs.append(R)
    out = ["[RDM-M-TABLE] 渡した %d 本 ｜ 読めた %d 本 ｜ 口 %s ｜ 走行の型 %s%s" % (len(paths), len(runs), sorted(set(r["m_sum"]["口"] for r in runs)), sorted(set(str(r.get("kind")) for r in runs)), (" ｜ 🔴 読めない = " + " ／ ".join(bad)) if bad else "")]
    if runs:
        out.append(table(runs))
    return out, runs, bad


def main():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    outp = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ""
    if outp in a:
        a.remove(outp)
    if not a:
        print(__doc__)
        return 2
    if "--selftest" in sys.argv:
        t0 = io.open(a[0], encoding="utf-8", errors="replace").read()
        t1 = "\n".join(l for l in t0.splitlines() if not ("[CC-RDM-I] 試合の終わり" in l and "まとめ" in l))
        first = next(l for l in t0.splitlines() if "[CC-RDM-M] 試合の終わり" in l and "まとめ" not in l)
        t2 = "\n".join(l for l in t0.splitlines() if l != first)
        ok = True
        for nm, t, want in (("まとめの行を抜く", t1, "i_sum"), ("機体ごとの行を 1 つ抜く", t2, "機体ごとの行")):
            _, runs, bad = run(["写し"], [t])
            hit = bool(bad) and want in bad[0] and not runs
            ok = ok and hit
            print("[RDM-M-TABLE] 陰性対照 %s: %s ｜ %s" % (nm, "✅ 名指しで外した" if hit else "🔴 外れなかった", bad[0][:120] if bad else "読めた事になった"))
        _, runs, bad = run([a[0]])
        ok = ok and len(runs) == 1
        print("[RDM-M-TABLE] 元のログ: %s" % ("✅ 読めた" if len(runs) == 1 else "🔴 読めない " + str(bad)))
        return 0 if ok else 1
    out, runs, bad = run(a)
    print("\n".join(out))
    if outp:
        io.open(outp, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return 0 if runs and not bad else 1


if __name__ == "__main__":
    sys.exit(main())
