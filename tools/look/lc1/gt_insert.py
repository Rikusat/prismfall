# -*- coding: utf-8 -*-
"""L-C 段 C: ゲームスレッドの計測の口（XGEAR_GT_SCOPE）を tick の入口と主な関数の入口へ機械で入れる。
   py -3 -X utf8 tools/look/lc1/gt_insert.py [--dry]
   ・対象 = tools/ue/cpp_src/XGear/*.cpp の「[AU]XGear<類>::<関数>(」の定義で、関数名が Tick* / Update* / Draw* / Think* / NativeTick / TickComponent の物
   ・入れる行 = 定義の { の次の行に「\tXGEAR_GT_SCOPE("<類>.<関数>");」。もう入っている所は触らない（何度走らせても同じ）
   ・外す物 = HUD の小さな描画の部品（1 フレームに何十回も呼ばれる = 計器の重さと雑音）"""
import io, os, re, sys, glob

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "ue", "cpp_src", "XGear")
SKIP = {("AXGearHUD", n) for n in ("DrawPanel", "DrawFrameLine", "DrawBar", "DrawRing", "DrawPlate", "DrawVerbGlyph", "DrawActionIcon")}
PAT = re.compile(r"^(?:[A-Za-z_][\w:<>\*&, ]*\s+)?[\*&]?([AU]XGear\w+)::(Tick\w*|Update\w*|Draw\w*|Think\w*|NativeTick|TickComponent)\(")
INC = '#include "XGearGTProbe.h"'
dry = "--dry" in sys.argv
tot = 0
for p in sorted(glob.glob(os.path.join(SRC, "*.cpp"))):
    if os.path.basename(p) == "XGearGTProbe.cpp":
        continue
    L = io.open(p, encoding="utf-8", newline="").read().split("\n")
    out, i, n, missed = [], 0, 0, []
    while i < len(L):
        ln = L[i]
        m = PAT.match(ln)
        out.append(ln)
        if m and (m.group(1), m.group(2)) not in SKIP and not ln.rstrip().endswith(";"):
            j, ok = i + 1, False
            while j < min(len(L), i + 10):
                if L[j].strip() == "{":
                    ok = True
                    break
                if ";" in L[j]:
                    break
                j += 1
            if ok:
                out.extend(L[i + 1:j + 1])
                tag = '\tXGEAR_GT_SCOPE("%s.%s");' % (m.group(1)[6:], m.group(2))
                if not (j + 1 < len(L) and "XGEAR_GT_SCOPE" in L[j + 1]):
                    out.append(tag)
                    n += 1
                i = j + 1
                continue
            missed.append(ln[:90])
        i += 1
    if n:
        if INC not in "\n".join(out):
            for k, ln in enumerate(out):
                if ln.startswith("#include"):
                    out.insert(k + 1, INC)
                    break
        if not dry:
            io.open(p, "w", encoding="utf-8", newline="").write("\n".join(out))
    if n or missed:
        print("%-28s 口 %3d 個%s" % (os.path.basename(p), n, ("  🔴 { が見つからない: " + " | ".join(missed)) if missed else ""))
    tot += n
print("計 %d 個%s" % (tot, "（--dry = 書いていない）" if dry else ""))
