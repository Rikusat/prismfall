# -*- coding: utf-8 -*-
import io
p = r"C:\Users\佐藤　陸\AppData\Local\Temp\claude\dc90ace8c32ba409\9275d9ef-9828-4311-8e27-9ea194115cc7\scratchpad\c2p\d81_v5.py"
s = io.open(p, encoding="utf-8").read()
a = s.index("下の個数は段 0 の既定案の数のまま（葉が")
b = s.index("\\n\")", a)
s = s[:a] + "下の個数は段 0 の既定案の数のまま = 🔴 建てた形での数え直しはまだ（資産を置く版で、置く所から数える）。" + s[b:]
io.open(p, "w", encoding="utf-8").write(s)
print("ok")
