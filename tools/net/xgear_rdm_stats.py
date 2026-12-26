# -*- coding: utf-8 -*-
"""RI1 段 4: ストアの 60 秒ごとの記録 [CC-RDM-M] を読んで、お金の式を確かめる。UE なし。
  py -3 -X utf8 tools/net/xgear_rdm_stats.py <server.log か ue.log> [--price 鍵=値 …] [--selftest]
  行（どれも記録の 1 かたまり = 同じ見出しと時刻の行の組ごと）:
    a 1 人ずつ: 入り + 試しの口で足した − 出 = 残り
    b まとめの行 = 1 人ずつの和（機体の数・入り・出・残り・買えた回数）
    c 1 人ずつ: 出 = 買った数 × 値段（値段の組はまとめの行から・表は下の PRICE）
    d 1 人ずつ: その場で使った + ポーチへ入れた = 買った数の和
    e 入りは 1 人 50 /秒（生きている秒 + 倒れている秒）から ±100 の内
    f かたまりをまたいで、入りと出は減らない
  --selftest = 陰性対照: 行ごとに、記録の数を 1 つ書き換えた写しで、その行が 🔴 になるかを見る（6 本）
"""
import io
import re
import sys

PRICE = {"cond": 3000, "mega": 8000, "hglass": 12000, "t_now": 6000, "t_v": 6000, "brk": 6000, "kit": 6000, "pan": 6000, "sen": 6000, "bea": 6000}   # 🔴 段 5a: ロール専用アイテム 5 つ   # 10 倍の組（1 倍の組 = ÷ 10）
ONE = re.compile(r"\[CC-RDM-M\] (.+?) t=(\d+) ｜ (.+?)（チーム (\d+)・役 (\d+)・(人|bot)）｜ M1 入り (-?\d+)・出 (-?\d+)・残り (-?\d+)（試しの口で足した (-?\d+)）｜ M2 買った: (.+?) ｜ M3 届いていない秒: 生きている ([\d.]+) / ([\d.]+)・倒れている ([\d.]+) / ([\d.]+) ｜ M8 ポーチに残り (\d+) .*?｜ M12 埋まっていて買えない (\d+)・自動で働いた (\d+)・V で使った (\d+)・その場で使った (\d+)・ポーチへ入れた (\d+) ｜ 退けた: (.+)$")
SUM = re.compile(r"\[CC-RDM-M\] (.+?) t=(\d+) まとめ（口 (\d+)・値段の組 (\d+)）: 機体 (\d+) ｜ 入り (-?\d+)・出 (-?\d+)・残り (-?\d+) ｜ 買えた (\d+) 回・退けた (\d+) 回・自動で働いた (\d+) 回（うち砂時計が効いた (\d+) 回）")


def parse(text):
    blocks, cur = [], None
    for ln in text.splitlines():
        if "[CC-RDM-M]" not in ln:
            continue
        ln = ln[ln.index("[CC-RDM-M]"):].rstrip()
        m = SUM.search(ln)
        if m:
            if cur is None:
                cur = {"head": m.group(1), "t": int(m.group(2)), "ones": []}
            cur.update(ri=int(m.group(3)), cfg=int(m.group(4)), n=int(m.group(5)), inc=int(m.group(6)), out=int(m.group(7)), rest=int(m.group(8)), buy=int(m.group(9)), deny=int(m.group(10)), auto=int(m.group(11)), hg=int(m.group(12)))
            mg = re.search(r"長押しが満ちた (\d+) 回.*?刻みの数が 96 に届いた (\d+) 回(?:（「満ちた」\+ 捨てた留め (\d+) 回 と同じはず・留めが埋まっていて足さなかった (\d+) 回)?", ln)
            cur.update(full=int(mg.group(1)) if mg else None, reach=int(mg.group(2)) if mg else None, drop=int(mg.group(3) or 0) if mg else 0, busy=int(mg.group(4) or 0) if mg else 0)
            blocks.append(cur)
            cur = None
            continue
        m = ONE.search(ln)
        if not m:
            blocks.append({"bad": ln[:120]})
            continue
        if cur is None or cur["head"] != m.group(1) or cur["t"] != int(m.group(2)):
            cur = {"head": m.group(1), "t": int(m.group(2)), "ones": []}
        bought = {k: int(v) for k, v in re.findall(r"(\w+) (\d+)", m.group(11))}
        cur["ones"].append(dict(name=m.group(3), team=int(m.group(4)), role=int(m.group(5)), human=(m.group(6) == "人"), inc=int(m.group(7)), out=int(m.group(8)), rest=int(m.group(9)), give=int(m.group(10)), bought=bought,
                                alive=float(m.group(13)), dead=float(m.group(15)), pouch=int(m.group(16)), full=int(m.group(17)), auto=int(m.group(18)), v=int(m.group(19)), now=int(m.group(20)), to_pouch=int(m.group(21))))
    return blocks


def check(text, price):
    bl = parse(text)
    bad = {k: [] for k in "abcdefg"}
    n_one = 0
    unread = [b["bad"] for b in bl if "bad" in b]
    bl = [b for b in bl if "bad" not in b]
    last = {}
    for b in bl:
        tag = "%s t=%d" % (b["head"], b["t"])
        div = 10 if (b["cfg"] & 1) else 1
        for o in b["ones"]:
            n_one += 1
            if o["inc"] + o["give"] - o["out"] != o["rest"]:
                bad["a"].append("%s %s: %d + %d − %d ≠ %d" % (tag, o["name"], o["inc"], o["give"], o["out"], o["rest"]))
            want = sum(c * (price.get(k, 0) // div) for k, c in o["bought"].items())
            if any(k not in price for k in o["bought"]):
                bad["c"].append("%s %s: 表に無い品 %s" % (tag, o["name"], [k for k in o["bought"] if k not in price]))
            elif want != o["out"]:
                bad["c"].append("%s %s: 出 %d ≠ 買った数 × 値段 %d" % (tag, o["name"], o["out"], want))
            if o["now"] + o["to_pouch"] != sum(o["bought"].values()):
                bad["d"].append("%s %s: その場 %d + ポーチへ %d ≠ 買った %d" % (tag, o["name"], o["now"], o["to_pouch"], sum(o["bought"].values())))
            if abs(o["inc"] - 50.0 * (o["alive"] + o["dead"])) > 100.0:
                bad["e"].append("%s %s: 入り %d ｜ 50 × （%.1f + %.1f）= %.0f" % (tag, o["name"], o["inc"], o["alive"], o["dead"], 50.0 * (o["alive"] + o["dead"])))
            p = last.get((b["head"], o["name"]))
            if p and (o["inc"] < p[0] or o["out"] < p[1]):
                bad["f"].append("%s %s: 入り %d → %d・出 %d → %d" % (tag, o["name"], p[0], o["inc"], p[1], o["out"]))
            last[(b["head"], o["name"])] = (o["inc"], o["out"])
        s = (len(b["ones"]), sum(o["inc"] for o in b["ones"]), sum(o["out"] for o in b["ones"]), sum(o["rest"] for o in b["ones"]), sum(sum(o["bought"].values()) for o in b["ones"]))
        if b["head"].startswith("台本"):
            b["reach"] = None   # 規則の台本は「満ちた」の留めを直に置く（運動の数え RdmCountStep を通らない）= 行 g は見ない。数えの道は形 A のランで見る
        if b.get("reach") is not None and b["reach"] != b["full"] + b["drop"]:
            bad["g"].append("%s: 刻みの数が 96 に届いた %d 回 ≠ 長押しが満ちた %d 回 + 捨てた留め %d 回（届いたのに決まらなかった = 買えも退けもしない）" % (tag, b["reach"], b["full"], b["drop"]))
        if s != (b["n"], b["inc"], b["out"], b["rest"], b["buy"]):
            bad["b"].append("%s: 1 人ずつの和（機体・入り・出・残り・買えた）%s ≠ まとめ %s" % (tag, s, (b["n"], b["inc"], b["out"], b["rest"], b["buy"])))
    return bl, bad, n_one, unread


NAMES = {"a": "1 人ずつ 入り + 足した − 出 = 残り", "b": "まとめ = 1 人ずつの和", "c": "出 = 買った数 × 値段", "d": "その場 + ポーチへ = 買った数", "e": "入りは 50 /秒（生きている + 倒れている秒）", "f": "入りと出は減らない", "g": "刻みが 96 に届いた回数 = 長押しが満ちた回数 + 捨てた留め（網の監査 2 巡目 破り 1・まとめの行は 60 秒ごと = 最後のまとめより後の長押しは [CC-RDM] の行で見る）"}


def report(text, price, quiet=False):
    bl, bad, n_one, unread = check(text, price)
    ok = bool(bl) and n_one > 0 and not unread and not any(bad.values())
    if quiet:
        return ok, bad
    print("[RDM-STATS] かたまり %d・1 人の行 %d・読めない行 %d" % (len(bl), n_one, len(unread)))
    for u in unread[:3]:
        print("  🔴 読めない行: %s" % u)
    if not bl:
        print("  🔴 [CC-RDM-M] のまとめの行が 0 = 空振り（口 16 が切か、60 秒に届いていない）")
    gw = [(b["reach"], b["full"], b["drop"], b["busy"]) for b in bl if b.get("reach") is not None]
    for k in "abcdefg":
        if k == "g" and not gw:
            print("  — g %s: この記録に「届いた」の数が無い（ビルド s4n より前か、規則の台本のかたまりだけ）= 見ていない" % NAMES[k])
            continue
        if k == "g":
            print("     g の証人: 最後のかたまりで 届いた %d 回・満ちた %d 回・捨てた留め %d 回・埋まっていて足さなかった %d 回" % gw[-1])
            if gw[-1][0] == 0 and not bad[k]:   # 3 巡目 気づき 5: 1 度も届いていない記録を ✅ と書かない
                print("  — g %s: 届いた 0 回 = この記録では長押しが 1 度も満ちていない = 空振り（見ていない）" % NAMES[k])
                continue
        print("  %s %s %s%s" % ("✅" if not bad[k] else "🔴", k, NAMES[k], "" if not bad[k] else " ← %d 件: %s" % (len(bad[k]), " / ".join(bad[k][:2]))))
    if bl:
        b = bl[-1]
        print("  最後のかたまり（%s t=%d・口 %d・値段の組 %d）: 機体 %d ｜ 入り %d・出 %d・残り %d ｜ 買えた %d・退けた %d・自動 %d（砂時計 %d）" % (b["head"], b["t"], b["ri"], b["cfg"], b["n"], b["inc"], b["out"], b["rest"], b["buy"], b["deny"], b["auto"], b["hg"]))
        tot = {}
        for o in b["ones"]:
            for k, c in o["bought"].items():
                tot[k] = tot.get(k, 0) + c
        print("  買った数（品ごと・全員）: %s ｜ ポーチに残り %d・埋まっていて買えない %d" % ("・".join("%s %d" % kv for kv in tot.items()), sum(o["pouch"] for o in b["ones"]), sum(o["full"] for o in b["ones"])))
    g_void = bool(gw) and gw[-1][0] == 0 or not gw   # 4 巡目: 行 g が空振り（見ていない）の時は、終わりの行にも書く
    g_busy = sum(1 for x in gw if x[3] > 0)
    if g_busy:
        print("  🔸 留めが埋まっていて足さなかった長押しが在るかたまり %d つ = 規則が回らない間（秒読み・口の切）に 2 本 満ちた（買えも退けもしない・行 g は見ない）" % g_busy)
    print("[RDM-STATS] %s%s" % ("✅ 全部の式が合う" if ok else "🔴 合わない式がある", "（行 g は空振り = 見ていない）" if (ok and g_void) else ""))
    return ok, bad


def selftest(text, price):
    ok0, _ = report(text, price, quiet=True)
    if not ok0:
        print("[RDM-STATS] 🔴 自己試験の元の記録が ✅ でない = 陰性対照にならない")
        return 1
    m = ONE.search(next(ln for ln in text.splitlines() if "[CC-RDM-M]" in ln and "まとめ" not in ln and re.search(r"M2 買った: .*?\b[1-9]", ln)) if any("[CC-RDM-M]" in ln and "まとめ" not in ln and re.search(r"M2 買った: .*?\b[1-9]", ln) for ln in text.splitlines()) else "")
    if not m:
        print("[RDM-STATS] 🔴 自己試験: 何かを買った 1 人の行が無い = 陰性対照が作れない")
        return 1
    line = m.group(0)

    def sub(pat, fn, src=line):
        return text.replace(src, re.sub(pat, fn, src, count=1), 1)
    sm = next(ln[ln.index("[CC-RDM-M]"):].rstrip() for ln in text.splitlines() if "[CC-RDM-M]" in ln and "まとめ" in ln and ("t=%s " % m.group(2)) in ln)
    cases = [
        ("a", sub(r"残り (-?\d+)（", lambda x: "残り %d（" % (int(x.group(1)) + 1))),
        ("b", sub(r"｜ 入り (-?\d+)・", lambda x: "｜ 入り %d・" % (int(x.group(1)) + 50), sm)),
        ("c", sub(r"M2 買った: (\w+) (\d+)", lambda x: "M2 買った: %s %d" % (x.group(1), int(x.group(2)) + 1))),
        ("d", sub(r"ポーチへ入れた (\d+)", lambda x: "ポーチへ入れた %d" % (int(x.group(1)) + 1))),
        ("e", sub(r"生きている ([\d.]+) / ([\d.]+)", lambda x: "生きている %s / %.1f" % (x.group(1), float(x.group(2)) + 9.0))),
    ]
    # f: 同じ見出しの後ろのかたまりに、入りを減らした写しを足す
    later = line.replace("t=%s " % m.group(2), "t=%d " % (int(m.group(2)) + 60), 1)
    later = re.sub(r"M1 入り (-?\d+)・出 (-?\d+)・残り (-?\d+)", lambda x: "M1 入り %d・出 %s・残り %d" % (int(x.group(1)) - 50, x.group(2), int(x.group(3)) - 50), later, count=1)
    sm2 = re.sub(r"t=\d+ まとめ", "t=%d まとめ" % (int(m.group(2)) + 60), sm, count=1)
    sm2 = re.sub(r"機体 \d+ ｜ 入り -?\d+・出 -?\d+・残り -?\d+ ｜ 買えた \d+", "機体 1 ｜ 入り %d・出 %s・残り %d ｜ 買えた %d" % (int(m.group(7)) - 50, m.group(8), int(m.group(9)) - 50, sum(int(v) for _, v in re.findall(r"(\w+) (\d+)", m.group(11)))), sm2, count=1)
    cases.append(("f", text + "\n" + later + "\n" + sm2 + "\n"))
    if "刻みの数が 96 に届いた" in sm:
        cases.append(("g", sub(r"刻みの数が 96 に届いた (\d+) 回", lambda x: "刻みの数が 96 に届いた %d 回" % (int(x.group(1)) + 1), sm)))
        if "捨てた留め" in sm:   # 4 巡目: 「+ 捨てた」の項の陰性対照（捨てた留めを 1 増やす = 届いた ≠ 満ちた + 捨てた）
            cases.append(("g", sub(r"捨てた留め (\d+) 回", lambda x: "捨てた留め %d 回" % (int(x.group(1)) + 1), sm)))
    hit = 0
    for k, t2 in cases:
        if t2 == text:
            print("  🔴 %s: 写しが元と同じ（書き換えが当たっていない）" % k)
            continue
        _, bad = report(t2, price, quiet=True)
        red = [x for x in "abcdefg" if bad[x]]
        good = (k in red)
        hit += 1 if good else 0
        print("  %s 陰性対照 %s（%s）: 🔴 になった行 = %s" % ("✅" if good else "🔴", k, NAMES[k], "・".join(red) or "無し"))
    print("[RDM-STATS] 自己試験 %d / %d" % (hit, len(cases)))
    return 0 if hit == len(cases) else 1


def main():
    a = sys.argv[1:]
    price = dict(PRICE)
    st = "--selftest" in a
    a = [x for x in a if x != "--selftest"]
    while "--price" in a:
        i = a.index("--price")
        k, v = a[i + 1].split("=")
        price[k] = int(v)
        a = a[:i] + a[i + 2:]
    if len(a) != 1:
        print(__doc__)
        return 2
    text = io.open(a[0], encoding="utf-8", errors="replace").read()
    if st:
        return selftest(text, price)
    ok, _ = report(text, price)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
