# -*- coding: utf-8 -*-
from patchlib import rd, wr
import re
s, crlf, P = rd("XGearCCGameMode.cpp")
i0 = s.index("	case 3:   // 旋回半径（役割 × 速さの点 3 つ")
i1 = s.index("	case 5:   // 経路の到達時間")
blk = s[i0:i1]
n = len(re.findall(r"\bRole\b", blk))
blk = re.sub(r"\bRole\b", "RoleI", blk)
s = s[:i0] + blk + s[i1:]
wr(P, s, crlf)
print("renamed", n)
