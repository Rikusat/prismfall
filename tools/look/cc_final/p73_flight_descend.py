# -*- coding: utf-8 -*-
"""段 4 波 3: 飛行の着地を「降下」にする。
   名指し（形 A・周回しながら 12 秒ごとに飛んで切る）: 切った瞬間に飛行を終えて自由落下していた = 20 m/s で走りながら切ると、落ちる 1.5 秒の間に前へ 30 m 進み、
     「降りてよい床」の外（縁・柵・空洞）に落ちる → 2 回目の着地の後、機体が止まったまま動かなかった。
   直し: 切る = 降下に入る（状態の欄 bFlyDesc）。飛行のまま、高さの目標を床の高さへ 10 m/s で下げる。毎刻み「降りてよい床の上か」を確かめ、
         外れたら降下をやめて上がり直し、猶予に入る。床に着いたら飛行を終える（地上の運動へそのまま渡る = 落下の枝を通らない）。
         降下の間の右クリック = 降下をやめる。自動着地は、着いた点で止まって降下する。
   + 安全の網を広げる: 飛べる役の落下が 2.5 秒を越えた = 飛行へ戻して降り直す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def load(rel):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))


def rep(s, old, new, rel):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
    return s.replace(old, new)


# ---- 運動 ----
rel = os.path.join(X, "XGearCCMovement.cpp")
p, crlf, s = load(rel)
a = s.index("		if (bFlying)\n		{\n			float Zf = 0.f;\n")
b = s.index("		if (bFlying)\n		{\n			WantZ = FMath::FInterpConstantTo(")
NEW = '''		if (bFlying)
		{
			float Zf = 0.f;
			const bool bAnyFloor = FlyFloorBelow(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw, Zf);
			const bool bFloor = bAnyFloor && Zf >= FlyBaseZCm - Skill::FlyBaseDropCm;
			float Zcl = 0.f;
			const bool bClear = bFloor && FlyClearAt(Cur + FVector(Delta.X, Delta.Y, 0.f), NewRot.Yaw, Zcl);   // 降りてよい床（縁と柵から離れている）
			bFlyFloor = bFloor;
			if (bFloor) { FlyBaseZCm = Zf; }
			if (bFlyDesc)
			{
				// 🔴 降下: 飛行のまま高さを下げる。降りてよい床から外れたら、やめて上がり直す
				if (bAutoLand) { Delta.X = 0.f; Delta.Y = 0.f; }
				if (!(bAutoLand ? bAnyFloor : bClear))
				{
					bFlyDesc = false;
					if (!bAutoLand) { FlyGraceT = Skill::FlyGraceSec; }
					else { bAutoLand = false; FlyGraceT = 0.5f; }
				}
				else if (Cur.Z <= FlyBaseZCm + HoverCm() + HalfHeightCm + 6.f)
				{
					bFlying = false; bFlyDesc = false; bAutoLand = false; FlyGraceT = 0.f; ++FlyLands;
				}
			}
			else if (bAutoLand)
			{
				const FVector2D To(LandXCm - Cur.X, LandYCm - Cur.Y);
				const float Dl = float(To.Size());
				if (Dl <= 100.f)
				{
					Delta.X = 0.f; Delta.Y = 0.f;
					if (bAnyFloor) { FlyBaseZCm = Zf; bFlyDesc = true; }   // 自動の着地は、低い床でも降りる
					else { bAutoLand = false; FlyGraceT = 0.5f; }   // 着いたのに床が無い = 探し直す
				}
				else
				{
					const FVector2D St = To / Dl * FMath::Min(Dl, Skill::FlyAutoMps * 100.f * Dt);
					Delta.X = St.X;
					Delta.Y = St.Y;
				}
			}
			else if (FlyGraceT > 0.f)
			{
				if (bClear) { bFlyDesc = true; FlyGraceT = 0.f; }   // 猶予の間に、降りてよい床の上へ来た = 降下に入る
				else
				{
					FlyGraceT -= Dt;
					if (FlyGraceT <= 0.f)
					{
						FVector2D Pt;
						if (FlyFindLanding(Cur, Pt)) { bAutoLand = true; LandXCm = float(Pt.X); LandYCm = float(Pt.Y); ++FlyAutoFinds; }
						FlyGraceT = 0.5f;   // 自動で降りる間も猶予の中（EN は減らない）。見つからなければ 0.5 秒ごとに探し直す
					}
				}
			}
			else if (bWantLand)
			{
				if (bClear) { bFlyDesc = true; }
				else { FlyGraceT = Skill::FlyGraceSec; }   // 下が空洞・縁・柵の上 = 猶予（指すか、自動で探す）
			}
		}
'''
s = s[:a] + NEW + s[b:]
s = rep(s, "			WantZ = FMath::FInterpConstantTo(float(Cur.Z), FlyBaseZCm + Skill::FlyHeightM * 100.f + HoverCm() + HalfHeightCm, Dt, Skill::FlyClimbMps * 100.f);\n",
        "			WantZ = FMath::FInterpConstantTo(float(Cur.Z), FlyBaseZCm + (bFlyDesc ? 0.f : Skill::FlyHeightM * 100.f) + HoverCm() + HalfHeightCm, Dt, Skill::FlyClimbMps * 100.f);\n", rel)
s = rep(s, "			else if (!bAutoLand) { bWantLand = true; }\n", "			else if (bFlyDesc && !bAutoLand) { bFlyDesc = false; }   // 降下の間の右クリック = 降下をやめる\n			else if (!bAutoLand) { bWantLand = true; }\n", rel)
s = rep(s, "				if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping) { bFlying = true; bAutoLand = false; FlyGraceT = 0.f; FlyBaseZCm = FloorZCm; ++FlyStarts; }\n",
        "				if (FlyEN > Skill::FlyStartEN && !bInNoFly && !bDropping) { bFlying = true; bAutoLand = false; bFlyDesc = false; FlyGraceT = 0.f; FlyBaseZCm = FloorZCm; ++FlyStarts; }\n", rel)
s = rep(s, "		FlyStuckT = (!bFlying && bDropping && bFallSupported) ? (FlyStuckT + Dt) : 0.f;\n		if (FlyStuckT >= 0.7f)\n		{\n			FlyStuckT = 0.f;\n			bFlying = true;\n			bAutoLand = false;\n",
        "		FlyStuckT = (!bFlying && bDropping && (bFallSupported || DropT > 2.5f)) ? (FlyStuckT + Dt) : 0.f;   // 支えられたまま 0.7 秒・または落下が 2.5 秒を越えた\n		if (FlyStuckT >= 0.7f)\n		{\n			FlyStuckT = 0.f;\n			bFlying = true;\n			bAutoLand = false;\n			bFlyDesc = false;\n", rel)
s = rep(s, "		B.bAutoLand = (S.Flags2 & 4) != 0;\n", "		B.bAutoLand = (S.Flags2 & 4) != 0;\n		B.bFlyDesc = (S.Flags2 & 8) != 0;\n", rel)
s = rep(s, "&& (Mine.bAutoLand == ((S.Flags2 & 4) != 0));", "&& (Mine.bAutoLand == ((S.Flags2 & 4) != 0)) && (Mine.bFlyDesc == ((S.Flags2 & 8) != 0));", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCMovement.h")
p, crlf, s = load(rel)
s = rep(s, "X(bool, bFlying) X(bool, bAutoLand)", "X(bool, bFlying) X(bool, bAutoLand) X(bool, bFlyDesc)", rel)
s = rep(s, "	bool bFlying = false, bAutoLand = false;   // 状態の欄\n", "	bool bFlying = false, bAutoLand = false;   // 状態の欄\n	bool bFlyDesc = false;                     // 降下している（飛行のまま高さを下げる = 床を確かめながら）\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCPawn.cpp")
p, crlf, s = load(rel)
s = rep(s, "		NetState.Flags2 = (Move->bNoBoost ? 1 : 0) | (Move->bFlying ? 2 : 0) | (Move->bAutoLand ? 4 : 0);\n", "		NetState.Flags2 = (Move->bNoBoost ? 1 : 0) | (Move->bFlying ? 2 : 0) | (Move->bAutoLand ? 4 : 0) | (Move->bFlyDesc ? 8 : 0);\n", rel)
s = rep(s, "		if (!Move->bFlightRole && Move->bFlying && HasAuthority()) { Move->bFlying = false; Move->bAutoLand = false; }\n", "		if (!Move->bFlightRole && Move->bFlying && HasAuthority()) { Move->bFlying = false; Move->bAutoLand = false; Move->bFlyDesc = false; }\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCRules.cpp")
p, crlf, s = load(rel)
s = rep(s, "Target->Move->bFlying = false; Target->Move->bAutoLand = false; Target->Move->FlyGraceT = 0.f; }\n", "Target->Move->bFlying = false; Target->Move->bAutoLand = false; Target->Move->bFlyDesc = false; Target->Move->FlyGraceT = 0.f; }\n", rel)
s = rep(s, "			if (P->Move) { P->Move->bFlying = false; P->Move->bAutoLand = false; P->Move->FlyGraceT = 0.f; }\n", "			if (P->Move) { P->Move->bFlying = false; P->Move->bAutoLand = false; P->Move->bFlyDesc = false; P->Move->FlyGraceT = 0.f; }\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p73")
