# -*- coding: utf-8 -*-
"""完成フェーズ 段 1: 自己試験 [CC-STATE] の 1 本目（statetest1）= 不一致 8,011 / 103,216（7.8%）・最初の不一致 = 向き 125.03182 ≠ 125.03182（印字の桁より下）。
   見立て: 向きを FRotator で控えて戻す → 部品の中は四元数 = 往復で最後の桁がずれる → 踏み直しの出発が 1 ulp 違う。
   直し: 向きは四元数のまま控えて戻す・比べも四元数。不一致の行に差の大きさを出す。"""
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


fix("XGearCCMovement.h", [
    ("		FRotator Rot = FRotator::ZeroRotator;\n", "		FQuat Quat = FQuat::Identity;   // 🔴 向きは四元数のまま（角度で控えると往復で最後の桁がずれる = 自己試験の 1 本目が名指しした）\n"),
])
fix("XGearCCMovement.cpp", [
    ("	Out.Rot = UpdatedComponent ? UpdatedComponent->GetComponentRotation() : FRotator::ZeroRotator;\n",
     "	Out.Quat = UpdatedComponent ? UpdatedComponent->GetComponentQuat() : FQuat::Identity;\n"),
    ("UpdatedComponent->SetWorldLocationAndRotation(In.Pos, In.Rot, false, nullptr, ETeleportType::TeleportPhysics);",
     "UpdatedComponent->SetWorldLocationAndRotation(In.Pos, In.Quat, false, nullptr, ETeleportType::TeleportPhysics);"),
    ("	if (!(A.Rot == B.Rot)) { OutWhy = FString::Printf(TEXT(\"向き %.5f ≠ %.5f\"), A.Rot.Yaw, B.Rot.Yaw); return false; }\n",
     "	if (!(A.Quat == B.Quat)) { OutWhy = FString::Printf(TEXT(\"向き %.5f ≠ %.5f（差 %.3e°）\"), A.Quat.Rotator().Yaw, B.Quat.Rotator().Yaw, FMath::RadiansToDegrees(A.Quat.AngularDistance(B.Quat))); return false; }\n"),
])
print("ok p15")
