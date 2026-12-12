# -*- coding: utf-8 -*-
"""tune8 3 回目: 跳ね返りの表を、ランのログの当たりの行（[CC-PROTO-HIT]）から作る（読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_hits.py <ue.log> [<ue.log> …]

  場面 = 台本の「# 名前」の行は UE に届かない → 台本の置き直しの行（xgear.CCVfxDo me:…）と、その次のキーの行（space / w）で切る。
  場面ごとに、最初の当たり（面へ 1 m/s より速い）= 種類・相手（[CC-WALL] の行の類の札 = 同じフレームの物）・当たる前の速さ・面へ向かう速さ・入る角（面の法線からの角 = 0° が正面）・後の速さ・跳ね返ったか。
  「止まった」= 最初の当たりで跳ね返らず、後の速さが 1 m/s より遅い。2 回目以降の当たり（押し続けた時）は別に数える = 面へ 4 m/s より速いのに跳ね返らなかった数・後の速さが 1 m/s 未満の数。場面の中の当たりの数と、降下の数（記録の行の「降下」の増え）も出す。
"""
import io
import math
import re
import sys

RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 ([0-9.]+) 打つ: (.*)")
RH = re.compile(r"\[CC-PROTO-HIT\] n=(\d+) 種類 (\S+) ｜ 当たる前 ([\-0-9.]+) m/s（面へ ([\-0-9.]+)）→ 後 ([\-0-9.]+) m/s ｜ 跳ね返った (\d)・Space (\d) ｜ 位置 \(([\-0-9.]+), ([\-0-9.]+)\)")
RW = re.compile(r"\[CC-WALL\] \S+ at \(([\-0-9.]+), ([\-0-9.]+), ([\-0-9.]+)\)m vs (\S+) normal")
RP = re.compile(r"\[CC-PROTO\] 速さ ([\-0-9.]+) m/s.*縁 (\d+)・降下 (\d+) ｜ 位置 \(([\-0-9.]+), ([\-0-9.]+)\) 高さ ([\-0-9.]+)")


def read(p):
    segs, cur, place, lastwall = [], None, "", ""
    read.prev_n, read.skipped = None, 0
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RS.search(l)
        if m:
            cmd = m.group(2).strip()
            if "CCVfxDo me:" in cmd:
                place = cmd.split()[-1]
            elif cmd.startswith("xgear.CCProtoKeys") and cmd != "xgear.CCProtoKeys":
                cur = {"place": place, "keys": cmd.split(None, 1)[1], "hits": [], "drop0": None, "drop1": 0, "zmin": 99.0, "edge0": None, "edge1": 0}
                segs.append(cur)
            elif cmd == "xgear.CCProtoKeys":
                cur = None
            continue
        m = RW.search(l)
        if m:
            lastwall = m.group(4)
            continue
        if cur is None:
            continue
        m = RH.search(l)
        if m:
            n_now = int(m.group(1))
            if read.prev_n is not None and n_now > read.prev_n + 1:
                read.skipped += n_now - read.prev_n - 1   # 1 フレームに 2 回以上 当たった = 行は最後の 1 つだけ（番号が跳ぶ）
            read.prev_n = n_now
            kind = m.group(2)
            cur["hits"].append({"kind": kind, "what": lastwall if kind == "壁" else "区画の円", "v0": float(m.group(3)), "into": float(m.group(4)), "v1": float(m.group(5)), "b": m.group(6) == "1", "sp": m.group(7) == "1"})
            continue
        m = RP.search(l)
        if m:
            d, e, z = int(m.group(3)), int(m.group(2)), float(m.group(6))
            if cur["drop0"] is None:
                cur["drop0"], cur["edge0"] = d, e
            cur["drop1"], cur["edge1"] = d, e
            cur["zmin"] = min(cur["zmin"], z)
    return segs


def main():
    tot = stop = later = later_fast_nob = later_stop = 0
    for p in sys.argv[1:]:
        print("== %s" % p.replace("\\", "/").split("/")[-2])
        print("| 置いた点と向き | キー | 最初の当たりの相手 | 当たる前 m/s | 面へ m/s | 入る角 | 後 m/s | 跳ね返った | 止まった | 場面の当たりの数 | 降下 |")
        for s in read(p):
            if not s["hits"]:
                print("| %s | %s | （当たりなし）| — | — | — | — | — | — | 0 | %d |" % (s["place"], s["keys"], (s["drop1"] - (s["drop0"] or 0))))
                continue
            h = s["hits"][0]
            ang = math.degrees(math.acos(max(-1.0, min(1.0, h["into"] / max(h["v0"], 0.01)))))
            st = (not h["b"]) and h["v1"] < 1.0
            tot += 1
            stop += 1 if st else 0
            for h2 in s["hits"][1:]:
                later += 1
                if not h2["b"]:
                    later_fast_nob += 1 if h2["into"] > 4.0 else 0
                    later_stop += 1 if h2["v1"] < 1.0 else 0
            print("| %s | %s | %s（%s）| %.1f | %.1f | %.0f° | %.1f | %s | %s | %d | %d |" % (s["place"], s["keys"], h["kind"], h["what"], h["v0"], h["into"], ang, h["v1"], "はい" if h["b"] else "いいえ",
                                                                                 "🔴 はい" if st else "いいえ", len(s["hits"]), s["drop1"] - (s["drop0"] or 0)))
    print("2 回目以降の当たり（押し続けた時）%d 件・うち面へ 4 m/s より速いのに跳ね返らなかった %d 件・後の速さが 1 m/s 未満（止まった）%d 件" % (later, later_fast_nob, later_stop))
    print("最初の当たり %d 件・止まった %d 件 ｜ 行に出なかった当たり（1 フレームに 2 回以上 = 番号の跳び・最後のランの分）%d" % (tot, stop, read.skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
