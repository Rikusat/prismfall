# -*- coding: utf-8 -*-
# tune8 3 回目: 区画の所の 1 行の証人をビットで比べる。
#   使い方: py -3 -X utf8 t8_zbits.py <外したビルドの server.log> <入れたビルドの server.log>
#   読む行 = [CC-SCRIPT-ZBITS] step=<刻み> hits=<押し戻された数> bits=<速度 X・Y と位置 X・Y の倍精度のビット>
#   フレームの切れ目はランごとに違う = 行が出る刻みはランごとに違う。両方に在る刻みどうしで、hits とビットが同じかを見る。
#   陰性対照 = 入れた側の写しの 1 行の、速度 X の一番下のビットを 1 つ変える → 名指しできるか。
import io
import re
import sys

PAT = re.compile(r"\[CC-SCRIPT-ZBITS\] step=(\d+) hits=(\d+) bits=([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})")


def read(p):
    d = {}
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = PAT.search(l)
        if m:
            d[int(m.group(1))] = (int(m.group(2)),) + tuple(m.group(i) for i in range(3, 7))
    return d


def cmp(a, b):
    common = sorted(set(a) & set(b))
    bad = [k for k in common if a[k] != b[k]]
    return common, bad


def main():
    a, b = read(sys.argv[1]), read(sys.argv[2])
    common, bad = cmp(a, b)
    print("[ZBITS] 行: 外した側 %d・入れた側 %d ｜ 両方に在る刻み %d（刻み %s〜%s）" % (len(a), len(b), len(common), common[0] if common else "-", common[-1] if common else "-"))
    if common:
        k = common[-1]
        print("[ZBITS] 最後の共通の刻み %d: 押し戻された数 %d ｜ ビット %s" % (k, a[k][0], " ".join(a[k][1:])))
    ok = bool(common) and len(common) >= 20 and not bad
    print("[ZBITS] %s 両方に在る刻み %d 個のうち、押し戻された数とビット（速度 X・Y・位置 X・Y）が違う %d 個%s" % (
        "OK" if ok else "NG", len(common), len(bad), "" if common and len(common) >= 20 else " ｜ 共通の刻みが 20 個より少ない = 証拠にしない"))
    for k in bad[:5]:
        print("   違い 刻み %d: %s ｜ %s" % (k, a[k], b[k]))
    # 陰性対照
    if common:
        k = common[len(common) // 2]
        c = dict(b)
        v = c[k]
        flipped = "%016x" % (int(v[1], 16) ^ 1)
        c[k] = (v[0], flipped) + v[2:]
        _, bad2 = cmp(a, c)
        print("[ZBITS] 陰性対照（刻み %d の速度 X の一番下のビットを 1 つ変えた写し）: %s" % (k, "OK 名指しした（違う %d 個）" % len(bad2) if bad2 == [k] else "NG 名指しできない"))
        ok = ok and bad2 == [k]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
