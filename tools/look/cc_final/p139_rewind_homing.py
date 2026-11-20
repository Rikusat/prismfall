import io
p = "tools/ue/cpp_src/XGear/XGearCCCombat.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)
rep("\t\tconst FWeapon& Wp = Weapons[Pr.Weapon];\n\t\tif (Wp.HomingDegPerSec > 0.f)\n",
    "\t\tconst FWeapon& Wp = Weapons[Pr.Weapon];\n\t\tconst float RewSec = RewindSecOf(Pr.Owner.Get(), Pr.Weapon);\n\t\tif (Wp.HomingDegPerSec > 0.f)\n")
rep("\t\t\t\tconst FVector To = (T->GetActorLocation() - Pr.Pos).GetSafeNormal();\n\t\t\t\tconst float C = FVector::DotProduct(To, Pr.Dir0);\n",
    "\t\t\t\tFVector Tp = T->GetActorLocation();\n\t\t\t\tif (RewSec > 0.f) { FQuat Tq; T->RewAt(NowT - RewSec, Tp, Tq); }\n\t\t\t\tconst FVector To = (Tp - Pr.Pos).GetSafeNormal();\n\t\t\t\tconst float C = FVector::DotProduct(To, Pr.Dir0);\n")
rep("\t\tconst float RewSec = RewindSecOf(Pr.Owner.Get(), Pr.Weapon);\n\t\tif (RewSec > 0.f) { Q.AddIgnoredActors(", "\t\tif (RewSec > 0.f) { Q.AddIgnoredActors(")
if crlf: s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8")); print("ok")
