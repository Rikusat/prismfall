# -*- coding: utf-8 -*-
# tune8 3 回目: 区画の所の 1 行の証人をビットで比べる。
#   使い方: py -3 -X utf8 t8_zbits.py <外したビルドの server.log> <入れたビルドの server.log> [--allow-nostamp]（札の無い t8_4b より前のログと比べる時だけ）
#   読む行 = [CC-SCRIPT-ZBITS] step=<刻み> hits=<押し戻された数> bits=<速度 X・Y と位置 X・Y の倍精度のビット>
#   フレームの切れ目はランごとに違う = 行が出る刻みはランごとに違う。両方に在る刻みどうしで、hits とビットが同じかを見る。
#   陰性対照 = 入れた側の写しの 1 行の、速度 X の一番下のビットを 1 つ変える → 名指しできるか。
#   版の札（[CC-SCRIPT-BUILD]・t8_4b から）: 2 つのログの札が同じなら赤 = 同じバイナリを 2 回の空振り（陰性対照 = 同じログを 2 回渡す）。
import io
import re
import sys

PAT_B = re.compile(r"\[CC-SCRIPT-BUILD\] .*= (.+?)（")   # 🔴 監査 r4b 軽い 7 (iii): 版の札（運動のファイルをコンパイルした日時）
PAT = re.compile(r"\[CC-SCRIPT-ZBITS\] step=(\d+) hits=(\d+) bits=([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{16})")


def read(p):
    d = {}
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = PAT.search(l)
        if m:
            d[int(m.group(1))] = (int(m.group(2)),) + tuple(m.group(i) for i in range(3, 7))
    return d


def stamp(p):
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = PAT_B.search(l)
        if m:
            return m.group(1).strip()
    return None


def cmp(a, b):
    common = sorted(set(a) & set(b))
    bad = [k for k in common if a[k] != b[k]]
    return common, bad


def main():
    allow_nostamp = "--allow-nostamp" in sys.argv[3:]   # 🔴 監査 r4b の続き 軽い ①: 札の無い前のログと比べる時だけ明示で許す
    sa, sb = stamp(sys.argv[1]), stamp(sys.argv[2])
    same_bin = sa is not None and sa == sb
    no_stamp = (sa is None or sb is None) and not allow_nostamp
    print("[ZBITS] 版の札（運動のファイルをコンパイルした日時）: 前 = %s ｜ 後 = %s ｜ %s" % (sa or "札なし（前のビルドのログ）", sb or "札なし（前のビルドのログ）",
          "NG 同じ札 = 同じバイナリを 2 回走らせた恐れ（比べにならない）" if same_bin else ("OK 違う札" if (sa and sb) else ("札なしを許した（--allow-nostamp）= 目で突き合わせる" if allow_nostamp else "NG 片方か両方に札なし = 証人の行が来ていない恐れ（前のログと比べる時だけ --allow-nostamp）"))))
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
    return 0 if (ok and not same_bin and not no_stamp) else 1


if __name__ == "__main__":
    sys.exit(main())
