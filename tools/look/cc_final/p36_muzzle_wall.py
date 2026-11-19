# -*- coding: utf-8 -*-
"""段 3: 枚（match_look2）で見つけた不具合 = 壁に鼻先を付けると、砲口（船体の前 0.6 m）が壁の向こうに出て壁越しに撃てる。
   直し: 船体の中心 → 砲口 の間に世界の物が在れば、その発は出ない（サーバーの弾も見せ弾も同じ確かめ）。見せ弾を太く明るく（枚で細くて見えにくかった）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCPawn.h", [
    ("	FVector MuzzleWorld(const FVector& Dir) const;   // 砲口（船体の中心の少し上・向きへ半長 + 0.6 m）\n",
     "	FVector MuzzleWorld(const FVector& Dir) const;   // 砲口（船体の中心の少し上・向きへ半長 + 0.6 m）\n"
     "	bool MuzzleBlocked(const FVector& Muzzle) const; // 船体の中心 → 砲口 の間に世界の物が在る（壁に鼻先を付けている）= その発は出ない\n"),
])
fix("XGearCCPawn.cpp", [
    ("void AXGearCCPawn::TickFireInput()\n{\n",
     "bool AXGearCCPawn::MuzzleBlocked(const FVector& Muzzle) const\n"
     "{\n"
     "	FCollisionObjectQueryParams Obj;\n"
     "	Obj.AddObjectTypesToQuery(ECC_WorldStatic);\n"
     "	Obj.AddObjectTypesToQuery(ECC_WorldDynamic);\n"
     "	FCollisionQueryParams Q(SCENE_QUERY_STAT(XGearCCMuzzle), false, this);\n"
     "	FHitResult H;\n"
     "	return GetWorld()->LineTraceSingleByObjectType(H, Hull->GetComponentLocation() + FVector(0.f, 0.f, 30.f), Muzzle, Obj, Q);\n"
     "}\n"
     "\n"
     "void AXGearCCPawn::TickFireInput()\n{\n"),
    ("					if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld())) { CV->AddShot(this, MuzzleWorld(D), D, RoleIdx); }\n",
     "					if (!MuzzleBlocked(MuzzleWorld(D))) { if (AXGearCCCombatView* CV = AXGearCCCombatView::Get(GetWorld())) { CV->AddShot(this, MuzzleWorld(D), D, RoleIdx); } }\n"),
])
fix("XGearCCCombat.cpp", [
    ("	const FVector Origin = P->MuzzleWorld(Base.Vector());\n",
     "	const FVector Origin = P->MuzzleWorld(Base.Vector());\n	if (P->MuzzleBlocked(Origin)) { return; }   // 🔴 砲口が壁の向こう = その発は出ない（壁越しに撃てない）\n"),
])
fix("XGearCCTuning.h", [
    ("0.f, 1.f,  0.22f, 0.020f, 14.f },", "0.f, 1.f,  0.40f, 0.022f, 30.f },"),
    ("0.f, 1.f,  0.60f, 0.030f, 18.f },", "0.f, 1.f,  0.90f, 0.030f, 36.f },"),
    ("0.f, 1.f,  0.14f, 0.022f, 12.f },", "0.f, 1.f,  0.28f, 0.022f, 26.f },"),
    ("0.f, 1.f,  0.30f, 0.040f, 14.f },", "0.f, 1.f,  0.50f, 0.040f, 30.f },"),
    ("25.f, 0.4f, 0.12f, 0.012f, 10.f },", "25.f, 0.4f, 0.24f, 0.014f, 24.f },"),
])
print("ok p36")
