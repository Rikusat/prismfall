# -*- coding: utf-8 -*-
"""段 4 波 1: 戻しの見え。麻痺が旋回の途中で掛かると、手元は遅れの分（約 0.3 秒）だけ曲がり続けている → 戻しは位置 0.7〜0.9 m + 向き十数度。
   位置は VisOffset で 0.1 秒かけて寄せていたが、向きは一瞬で跳んでいた。
   直し: 向きの段差 VisYawOff も同じ形で寄せる。段差が大きい間（30 cm 超 / 3° 超）は少しゆっくり（寄せる速さ 10 → 6）。
   判定・当たり・刻みは変えない（見えの根 VisRoot だけ）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCPawn.h"), [
    ("	FVector VisOffset = FVector::ZeroVector;", "	float VisYawOff = 0.f;                     // 戻したときの見えの向きの段差（度）\n	FVector VisOffset = FVector::ZeroVector;"),
])
fix(os.path.join(X, "XGearCCPawn.cpp"), [
    ("			VisOffset = FVector::ZeroVector;\n			++NetHardSnaps;\n", "			VisOffset = FVector::ZeroVector;\n			VisYawOff = 0.f;\n			++NetHardSnaps;\n"),
    ("		const FVector Before = Hull->GetComponentLocation();\n		float Err = 0.f, Shift = 0.f;\n",
     "		const FVector Before = Hull->GetComponentLocation();\n		const float BeforeYaw = Hull->GetComponentRotation().Yaw;\n		float Err = 0.f, Shift = 0.f;\n"),
    ("			VisOffset = (Shift < 300.f) ? (VisOffset + Before - Hull->GetComponentLocation()) : FVector::ZeroVector;   // 3 m 超は即座に置く\n",
     "			VisOffset = (Shift < 300.f) ? (VisOffset + Before - Hull->GetComponentLocation()) : FVector::ZeroVector;   // 3 m 超は即座に置く\n"
     "			VisYawOff = (Shift < 300.f) ? FMath::Clamp(VisYawOff + FMath::FindDeltaAngleDegrees(Hull->GetComponentRotation().Yaw, BeforeYaw), -45.f, 45.f) : 0.f;   // 🔴 段 4: 向きの段差も寄せる\n"),
    ("		VisOffset = FMath::VInterpTo(VisOffset, FVector::ZeroVector, Dt, 10.f);   // 0.1 秒で寄せる\n",
     "		{\n"
     "			const float VisK = (VisOffset.SizeSquared() > 900.f || FMath::Abs(VisYawOff) > 3.f) ? 6.f : 10.f;   // 🔴 段 4: 大きい段差（サーバーが決めた切り替え）は少しゆっくり寄せる\n"
     "			VisOffset = FMath::VInterpTo(VisOffset, FVector::ZeroVector, Dt, VisK);   // 0.1 秒で寄せる\n"
     "			VisYawOff = FMath::FInterpTo(VisYawOff, 0.f, Dt, VisK);\n"
     "		}\n"),
    ("			VisRoot->SetWorldLocationAndRotation(FMath::Lerp(Move->PrevSimPos, CurP, A) + VisOffset, FRotator(0.f, Y, 0.f));",
     "			VisRoot->SetWorldLocationAndRotation(FMath::Lerp(Move->PrevSimPos, CurP, A) + VisOffset, FRotator(0.f, Y + VisYawOff, 0.f));"),
])
print("ok p53")
