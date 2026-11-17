# -*- coding: utf-8 -*-
# C-4H p19b: tools/xgear_cc_measure.py の最高速の行に、点（最高速 / ブースト）を役割の名前の後ろに付けて出す（p19 の差し込みが当たらなかった分）
import io, os
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
P = os.path.join(REPO, "tools", "xgear_cc_measure.py")
s = io.open(P, encoding="utf-8").read()
old = '''            print("    %-9s                  | %5s%%  | ×%s | %5.2f m/s | %5.2f m/s               | %5ss | %s  | %s"
                  % (x.group(1), x.group(2), x.group(3), d, a, x.group(6), x.group(8), "✅" if ok else "🔴"))'''
new = '''            _pm = re.search(r"点=(\\S+)", x.string)
            lab = x.group(1) + ((" " + _pm.group(1)) if _pm else "")
            print("    %-18s         | %5s%%  | ×%s | %5.2f m/s | %5.2f m/s               | %5ss | %s  | %s"
                  % (lab, x.group(2), x.group(3), d, a, x.group(6), x.group(8), "✅" if ok else "🔴"))'''
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
