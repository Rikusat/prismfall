# -*- coding: utf-8 -*-
"""段 4 波 3: 飛行の着地点。台本 10 の 2 本目 = 着地点が道の縁に近く、降りた機体が縁の柵の上に乗って「落下中・支えられている」のまま動かなかった（基準の床から 3.13 m）。
   直し:
   1. 降りてよい床 = 余白の在る床（FlyClearAt: その点の足元 9 点が全部床 + 前後左右 3 m の 4 点も床で、高さの差が 0.6 m の内）= 縁と柵から離れた所
      ・自分で切る / 猶予の間に床の上へ来た = 余白の在る床の上のときだけ降りる（無ければ猶予 = 指すか、自動で探す）
      ・着地の指定 = 指した点に余白が無ければ、周り 4 m の 8 点から探す。無ければ指せない
      ・自動で探す = 余白の在る点だけ
   2. 安全の網: 飛べる役が、飛んでいないのに「落下中・支えられている」が 0.7 秒 続いた = 何かの上に引っ掛かった → 飛行に戻って、近い余白の在る床へ自動で降り直す（状態の欄 FlyStuckT）"""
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


fix(os.path.join(X, "XGearCCMovement.h"), [
    ("X(float, LandXCm) X(float, LandYCm)", "X(float, LandXCm) X(float, LandYCm) X(float, FlyStuckT)"),
    ("	bool bFlyFloor = false;                    // 最後の刻みで下に床が在った（計器）\n",
     "	bool bFlyFloor = false;                    // 最後の刻みで下に床が在った（計器）\n"
     "	float FlyStuckT = 0.f;                     // 飛んでいないのに「落下中・支えられている」が続いた秒（状態の欄）\n"
     "	int32 FlyUnstucks = 0;                     // 引っ掛かりから飛行へ戻した数（証人）\n"
     "	bool FlyClearAt(const FVector& P, float YawDeg, float& OutZ) const;   // 余白の在る床（縁と柵から離れた、降りてよい所）\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("bool UXGearCCMovement::FlyDesignate(const FVector& From, FVector2D& Out) const\n{\n",
     "bool UXGearCCMovement::FlyClearAt(const FVector& P, float YawDeg, float& OutZ) const\n"
     "{\n"
     "	// その点の足元 9 点が全部床 + 前後左右 3 m の 4 点も床で、高さの差が 0.6 m の内\n"
     "	const FFloor F = SampleFloor(P, YawDeg);\n"
     "	if (F.NHit < 9 || F.Z > P.Z) { return false; }\n"
     "	static const float Off[4][2] = { { 300.f, 0.f }, { -300.f, 0.f }, { 0.f, 300.f }, { 0.f, -300.f } };\n"
     "	for (int32 i = 0; i < 4; ++i)\n"
     "	{\n"
     "		const FFloor G = SampleFloor(P + FVector(Off[i][0], Off[i][1], 0.f), YawDeg);\n"
     "		if (G.NHit < 5 || FMath::Abs(G.Z - F.Z) > 60.f) { return false; }\n"
     "	}\n"
     "	OutZ = F.Z;\n"
     "	return true;\n"
     "}\n"
     "\n"
     "bool UXGearCCMovement::FlyDesignate(const FVector& From, FVector2D& Out) const\n{\n"),
    ("	{ float Zc = 0.f; if (!FlyFloorBelow(FVector(Pt.X, Pt.Y, From.Z), 0.f, Zc)) { return false; } }   // 降りられる床か（地上の運動と同じ読み）\n",
     "	{\n"
     "		// 指した点に余白が無ければ、周り 4 m の 8 点から探す（縁の近くを指しても、少し内側へ降りる）\n"
     "		float Zc = 0.f;\n"
     "		if (!FlyClearAt(FVector(Pt.X, Pt.Y, From.Z), 0.f, Zc))\n"
     "		{\n"
     "			bool bFound = false;\n"
     "			for (int32 k = 0; k < 8 && !bFound; ++k)\n"
     "			{\n"
     "				const float A = 6.2831853f * float(k) / 8.f;\n"
     "				const FVector2D Q2(Pt.X + FMath::Cos(A) * 400.f, Pt.Y + FMath::Sin(A) * 400.f);\n"
     "				if (bNoFlyOn && FVector2D::DistSquared(Q2, NoFlyCm) < NoFlyRCm * NoFlyRCm) { continue; }\n"
     "				if (FlyClearAt(FVector(Q2.X, Q2.Y, From.Z), 0.f, Zc)) { Out = Q2; bFound = true; }\n"
     "			}\n"
     "			return bFound;\n"
     "		}\n"
     "	}\n"),
    ("			if (FlyFloorBelow(P, 0.f, Z)) { Out = FVector2D(P.X, P.Y); return true; }\n", "			if (FlyClearAt(P, 0.f, Z)) { Out = FVector2D(P.X, P.Y); return true; }\n"),
    ("			const bool bFloor = bAnyFloor && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;\n",
     "			const bool bFloor = bAnyFloor && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;\n"
     "			float Zcl = 0.f;\n"
     "			const bool bClear = bFloor && FlyClearAt(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw, Zcl);   // 降りてよい床（縁と柵から離れている）\n"),
    ("				if (bFloor) { bFlying = false; FlyGraceT = 0.f; ++FlyLands; }   // 猶予の間に床の上へ来た = 降りる\n", "				if (bClear) { bFlying = false; FlyGraceT = 0.f; ++FlyLands; }   // 猶予の間に、降りてよい床の上へ来た = 降りる\n"),
    ("				if (bFloor) { bFlying = false; ++FlyLands; }\n				else { FlyGraceT = Skill::FlyGraceSec; }\n", "				if (bClear) { bFlying = false; ++FlyLands; }\n				else { FlyGraceT = Skill::FlyGraceSec; }   // 下が空洞・縁・柵の上 = 猶予（指すか、自動で探す）\n"),
    ("		if (bFlying && FlyGraceT <= 0.f)\n		{\n			FlyEN = FMath::Max(0.f, FlyEN - Skill::FlyEnPerSec * Dt);\n",
     "		// 安全の網: 飛んでいないのに「落下中・支えられている」が続く = 柵や縁の上に引っ掛かった → 飛行へ戻して、近い降りてよい床へ降り直す\n"
     "		FlyStuckT = (!bFlying && bDropping && bFallSupported) ? (FlyStuckT + Dt) : 0.f;\n"
     "		if (FlyStuckT >= 0.7f)\n"
     "		{\n"
     "			FlyStuckT = 0.f;\n"
     "			bFlying = true;\n"
     "			bAutoLand = false;\n"
     "			FlyGraceT = 0.05f;   // すぐ自動で探す（EN は使わない）\n"
     "			bDropping = false;\n"
     "			bFallSupported = false;\n"
     "			++FlyUnstucks;\n"
     "		}\n"
     "		if (bFlying && FlyGraceT <= 0.f)\n		{\n			FlyEN = FMath::Max(0.f, FlyEN - Skill::FlyEnPerSec * Dt);\n"),
])
fix(os.path.join(X, "XGearCCRules.cpp"), [
    ("・落下中 %d ｜ 始めた %d・降りた %d・指した %d・自動で探した %d・HP %.0f\"), T,", "・落下中 %d ｜ 始めた %d・降りた %d・指した %d・自動で探した %d・引っ掛かりから戻した %d・HP %.0f\"), T,"),
    ("M->FlyStarts, M->FlyLands, M->FlyDesignates, M->FlyAutoFinds, O->HP);", "M->FlyStarts, M->FlyLands, M->FlyDesignates, M->FlyAutoFinds, M->FlyUnstucks, O->HP);"),
])
print("ok p71")
