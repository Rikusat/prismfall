# -*- coding: utf-8 -*-
# p4n の直し: 試しの口 RigDroneTick の定義を XGearCCRules.cpp から XGearCCSkills.cpp へ移す（網の道具 N-1 = 追尾ドローンのサーバーの側の欄を書いてよいのは XGearCCSkills.cpp だけ = 見張りを緩めない）。1 回だけ当てる台本
import io

R = "C:\\Users\\佐藤　陸\\prismfall\\prismfall\\tools\\ue\\cpp_src\\XGear\\"


def rd(n):
    t = io.open(R + n, encoding="utf-8", newline="").read()
    return t, ("\r\n" in t)


def wr(n, t, crlf):
    io.open(R + n, "w", encoding="utf-8", newline="").write(t.replace("\r\n", "\n").replace("\n", "\r\n") if crlf else t.replace("\r\n", "\n"))


s, c1 = rd("XGearCCRules.cpp")
s = s.replace("\r\n", "\n")
a = s.index("// 試しの口 xgear.CCRigDroneHuman <秒>")
b = s.index("FORCENOINLINE void UXGearCCRules::RigDroneTick()", a)
e = s.index("\n}\n", b) + len("\n}\n")
blk = s[a:e]
assert blk.count("RigDroneTick") == 1 and "Drones.Add(Dr);" in blk
s = s[:a] + s[e:].lstrip("\n")
assert "UXGearCCRules::RigDroneTick()" not in s
wr("XGearCCRules.cpp", s, c1)

t, c2 = rd("XGearCCSkills.cpp")
t = t.replace("\r\n", "\n")
k = t.index("void UXGearCCRules::PopDecoy(AXGearCCPawn* Decoy, AXGearCCPawn* By)")
t = t[:k] + blk + "\n" + t[k:]
assert t.count("UXGearCCRules::RigDroneTick()") == 1
wr("XGearCCSkills.cpp", t, c2)
print("移した（%d 行）" % blk.count("\n"))
