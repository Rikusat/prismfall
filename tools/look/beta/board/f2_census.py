# -*- coding: utf-8 -*-
"""β ビットの整理: [CC-KITASSET] の行（ビットごとの 資産 出している / 在る・仮の形・資産のときの手続き）を前と後で比べる。
   py -3 -X utf8 f2_census.py <前の XGear5.log> <後の XGear5.log>
   合計（資産・仮の形・手続きの写し の出している数と在る数）が同じ = 畳んでも同じ物が同じだけ出ている。可動橋のビット（前 2^25〜2^29 → 後 2^25）は和で比べる"""
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
RE = re.compile(r"ビット (\d+): 資産 (\d+)/(\d+)・仮の形 (\d+)/(\d+)・資産のときの手続き (\d+)/(\d+)")


def read(p, mask):
    for ln in open(p, encoding="utf-8", errors="replace"):
        if "[CC-KITASSET] xgear.CCKitAsset %s " % mask in ln or ("[CC-KITASSET] xgear.CCKitAsset %s｜" % mask) in ln:
            return {int(m.group(1)): tuple(int(x) for x in m.groups()[1:]) for m in RE.finditer(ln)}
    return None


BR_OLD = (33554432, 67108864, 134217728, 268435456, 536870912)
BR_NEW = (33554432,)
ok = True
for mask in ("-1", "29323511"):
    a, b = read(sys.argv[1], mask), read(sys.argv[2], mask)
    if not a or not b:
        print("🔴 行が無い: xgear.CCKitAsset %s（前 %s / 後 %s）" % (mask, bool(a), bool(b)))
        ok = False
        continue
    tot = lambda d: tuple(sum(v[i] for v in d.values()) for i in range(6))
    ta, tb = tot(a), tot(b)
    sa = tuple(sum(a.get(k, (0,) * 6)[i] for k in BR_OLD) for i in range(6))
    sb = tuple(sum(b.get(k, (0,) * 6)[i] for k in BR_NEW) for i in range(6))
    other = all(a.get(k) == b.get(k) for k in set(a) | set(b) if k not in BR_OLD)
    print("xgear.CCKitAsset %s ｜ 合計（資産 出す/在る・仮の形 出す/在る・手続きの写し 出す/在る）前 %s / 後 %s %s" % (mask, ta, tb, "✅ 同じ" if ta == tb else "🔴 違う"))
    print("   可動橋（前 2^25〜2^29 の和 / 後 2^25）前 %s / 後 %s %s ｜ ほかのビット %s" % (sa, sb, "✅ 同じ" if sa == sb else "🔴 違う", "✅ 全部同じ" if other else "🔴 違うビットが在る"))
    print("   2^30（E16）前 %s / 後 %s ｜ 後の 2^26〜2^29 = %s" % (a.get(1073741824), b.get(1073741824), [b.get(1 << k) for k in (26, 27, 28, 29)]))
    ok = ok and ta == tb and sa == sb and other
print("[F2-CENSUS] %s" % ("✅ 畳む前と後で、出している物の数が同じ" if ok else "🔴 違いが在る"))
