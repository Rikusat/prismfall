# ④-1 の後始末: GameMode.cpp の CCDataDir の転送は使う所が無くなった（使っていたのは EnsureLayout と GearYawFix = Board へ移った）= 消す
from common import rd, wr
s = rd("XGearCCGameMode.cpp")
old = "\nstatic FString CCDataDir() { return UXGearCCBoard::CCDataDir(); }\n"
assert s.count(old) == 1
s = s.replace(old, "\n", 1)
assert "CCDataDir" not in s
wr("XGearCCGameMode.cpp", s)
print("消した")
