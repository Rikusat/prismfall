p = "tools/ue/cpp_src/XGear/XGearCCTuning.h"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
rep("\tinline FVector PelletDir(const FWeapon& W, int32 i, const FRotator& Base)\n\t{\n",
    "\tconstexpr float PelletFlatK = 0.25f;   // PELLET-FLAT: ring squashed vertically (1 = round ring as before). Hulls are flat (0.84 m tall): with a round 4 deg ring only 2 of 6 pellets could hit beyond ~7 m\n"
    "\tinline FVector PelletDir(const FWeapon& W, int32 i, const FRotator& Base)\n\t{\n")
rep("\t\treturn FRotator(Base.Pitch + W.SpreadDeg * FMath::Sin(A), Base.Yaw + W.SpreadDeg * FMath::Cos(A), 0.f).Vector();\n",
    "\t\treturn FRotator(Base.Pitch + W.SpreadDeg * PelletFlatK * FMath::Sin(A), Base.Yaw + W.SpreadDeg * FMath::Cos(A), 0.f).Vector();\n")
rep("1.0f,       42.f, 3, 3.f,  90.f, 120.f", "1.0f,       48.f, 3, 3.f,  90.f, 120.f")
rep("0.5f,       19.f, 6, 4.f, 220.f,  45.f, 0.f,  0.f,  0.f,  0.f, 28.f, 0.4f", "0.5f,       14.f, 6, 4.f, 220.f,  45.f, 0.f,  0.f,  0.f,  0.f, 25.f, 0.4f")
if crlf: s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8")); print("ok")
