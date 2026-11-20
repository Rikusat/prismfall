# -*- coding: utf-8 -*-
"""段 4 波 4 その 3: 倒れる橋（docs/89 §13.4-16・17）+ 台本 16。
   - 橋が倒れてくる先（葉の倒れた姿の足跡 = 軸の点 → 先・葉の幅）を XGearCCExt::InBridgeFall が答える（盤面の表 + 葉のアクタの幅 = 両側で同じ）
   - §13.4-17: 倒れている途中（立ち具合が 45% より下・葉がその機体の上 10 m より低い）に足跡の内に居る機体を、足跡の外へ横に押す（外からの押し・無傷）
   - §13.4-16: 足跡の内には壁を置けない（中心 = 置けない・節 = 生えない）。飛行の着地点にも選べない"""
import io
import json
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


fix(os.path.join(X, "XGearCCExt.h"), [
    ("	void SetBridgeCmd(int32 Cmd);",
     "	// 🔴 段 4 波 4（docs/89 §13.4-16・17）: 橋が倒れてくる先 = 葉の倒れた姿の足跡（軸の点 → 先・葉の幅）。世界の XY（cm）が足跡 + 余白の内か\n"
     "	//   OutSide = 足跡の外へ出る向き（長い辺に垂直・近い側）/ OutAlongCm = 軸の点からの距離（葉の高さの計算に使う）\n"
     "	bool InBridgeFall(const FVector2D& WorldXY, float MarginCm, int32* OutIndex = nullptr, FVector2D* OutSide = nullptr, float* OutAlongCm = nullptr);\n"
     "	float BridgeAngleDeg(int32 Index);                    // 今の角（倒れた姿 = 0）。橋が無ければ -1\n"
     "	void SetBridgeCmd(int32 Cmd);"),
])
fix(os.path.join(X, "XGearCCExt.cpp"), [
    ("		float UpDeg = 82.5f, FallSec = 20.f;\n", "		float UpDeg = 82.5f, FallSec = 20.f;\n		float HalfWCm = -1.f;        // 葉の幅の半分（軸の向きへの広がり・葉のアクタから 1 回だけ測る）\n"),
    ("int32 XGearCCExt::NumBridges() { return GBridges.Num(); }\n",
     "int32 XGearCCExt::NumBridges() { return GBridges.Num(); }\n"
     "\n"
     "float XGearCCExt::BridgeAngleDeg(int32 Index) { return GBridges.IsValidIndex(Index) ? GBridges[Index].Angle : -1.f; }\n"
     "\n"
     "bool XGearCCExt::InBridgeFall(const FVector2D& P, float MarginCm, int32* OutIndex, FVector2D* OutSide, float* OutAlongCm)\n"
     "{\n"
     "	for (int32 i = 0; i < GBridges.Num(); ++i)\n"
     "	{\n"
     "		FBridge& Br = GBridges[i];\n"
     "		const FVector2D A(Br.PivotUE.X, Br.PivotUE.Y), B(Br.TipDownUE.X, Br.TipDownUE.Y);\n"
     "		FVector2D Sp = B - A;\n"
     "		const float L = float(Sp.Size());\n"
     "		if (L < 1.f) { continue; }\n"
     "		Sp /= L;\n"
     "		const FVector2D Sd(-Sp.Y, Sp.X);\n"
     "		if (Br.HalfWCm < 0.f)\n"
     "		{\n"
     "			// 葉の幅 = 葉のアクタの箱を軸の向き（= 幅の向き）へ映した広がり（軸のまわりに回っても変わらない）\n"
     "			float Hw = 0.f;\n"
     "			auto Grow = [&](AActor* Ac)\n"
     "			{\n"
     "				if (!Ac) { return; }\n"
     "				const FBox Bx = Ac->GetComponentsBoundingBox(true);\n"
     "				if (!Bx.IsValid) { return; }\n"
     "				const FVector C = Bx.GetCenter(), E = Bx.GetExtent();\n"
     "				const FVector Ax = FVector(Br.AxisUE.X, Br.AxisUE.Y, 0.f).GetSafeNormal();\n"
     "				Hw = FMath::Max(Hw, float(FMath::Abs(FVector::DotProduct(C - Br.PivotUE, Ax)) + FMath::Abs(E.X * Ax.X) + FMath::Abs(E.Y * Ax.Y)));\n"
     "			};\n"
     "			for (const TWeakObjectPtr<AActor>& Lw : Br.Leaf) { Grow(Lw.Get()); }\n"
     "			for (const TWeakObjectPtr<AActor>& Lw : Br.LeafF) { Grow(Lw.Get()); }\n"
     "			if (Hw <= 0.f) { continue; }   // 葉をまだ集めていない = 次に聞かれたときに測る\n"
     "			Br.HalfWCm = FMath::Clamp(Hw, 200.f, 2000.f);\n"
     "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-EXT] 橋 %s の倒れてくる先 = 軸の点から %.1f m・幅 %.1f m\"), *Br.Name, L / 100.f, Br.HalfWCm * 2.f / 100.f);\n"
     "		}\n"
     "		const FVector2D D = P - A;\n"
     "		const float U = float(FVector2D::DotProduct(D, Sp)), V = float(FVector2D::DotProduct(D, Sd));\n"
     "		if (U >= -MarginCm && U <= L + MarginCm && FMath::Abs(V) <= Br.HalfWCm + MarginCm)\n"
     "		{\n"
     "			if (OutIndex) { *OutIndex = i; }\n"
     "			if (OutSide) { *OutSide = Sd * ((V >= 0.f) ? 1.f : -1.f); }\n"
     "			if (OutAlongCm) { *OutAlongCm = U; }\n"
     "			return true;\n"
     "		}\n"
     "	}\n"
     "	return false;\n"
     "}\n"),
])
fix(os.path.join(X, "XGearCCWall.cpp"), [
    ("#include \"XGearCCSimStat.h\"\n", "#include \"XGearCCSimStat.h\"\n#include \"XGearCCExt.h\"\n"),
    ("	OutCenter = H.ImpactPoint;\n", "	if (XGearCCExt::InBridgeFall(FVector2D(H.ImpactPoint.X, H.ImpactPoint.Y), 0.f)) { return false; }   // 🔴 橋が倒れてくる先には置けない（docs/89 §13.4-16）\n	OutCenter = H.ImpactPoint;\n"),
    ("		if (Hn.GetComponent() && Hn.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }\n", "		if (Hn.GetComponent() && Hn.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }\n		if (XGearCCExt::InBridgeFall(FVector2D(C.X, C.Y), 0.f)) { continue; }   // 橋が倒れてくる先の節は生えない\n"),
])
fix(os.path.join(X, "XGearCCMovement.cpp"), [
    ("	if (bBoundsOn && (P.X < BoundsMinCm.X || P.X > BoundsMaxCm.X || P.Y < BoundsMinCm.Y || P.Y > BoundsMaxCm.Y)) { return false; }\n	if (bZonesOn)\n",
     "	if (bBoundsOn && (P.X < BoundsMinCm.X || P.X > BoundsMaxCm.X || P.Y < BoundsMinCm.Y || P.Y > BoundsMaxCm.Y)) { return false; }\n"
     "	if (XGearCCExt::InBridgeFall(P, 300.f)) { return false; }   // 橋（倒れてくる先・橋の上）へは降りに行かない\n"
     "	if (bZonesOn)\n"),
])
fix(os.path.join(X, "XGearCCRules.h"), [
    ("	void TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n", "	void TickJammer(AXGearCCPawn* P, float Dt, bool bCan, uint8 Edge);\n	void TickBridgePush();       // 倒れてくる橋の下の機体を外へ押す（docs/89 §13.4-17）\n	int32 BridgePushes = 0;      // 証人\n"),
])
fix(os.path.join(X, "XGearCCSkills.cpp"), [
    ("#include \"XGearCCBoard.h\"\n", "#include \"XGearCCBoard.h\"\n#include \"XGearCCExt.h\"\n"),
    ("void UXGearCCRules::EnsureTeamStates()\n",
     "void UXGearCCRules::TickBridgePush()\n"
     "{\n"
     "	// 🔴 docs/89 §13.4-17: 倒れてくる橋の下に居た機体は外へ押し出される・無傷。倒れている途中だけ（立っている・倒れ切った橋は押さない）\n"
     "	if (!GS || GS->BridgeFallTime < 0.f) { return; }\n"
     "	UWorld* W = GetWorld();\n"
     "	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)\n"
     "	{\n"
     "		AXGearCCPawn* P = *It;\n"
     "		if (P->bDead || !P->Move || P->Move->bFlying || P->Move->ExtT > 0.f) { continue; }\n"
     "		const FVector L = P->GetActorLocation();\n"
     "		int32 Bi = -1;\n"
     "		FVector2D Side = FVector2D::ZeroVector;\n"
     "		float Along = 0.f;\n"
     "		if (!XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), P->Move->PushRCm, &Bi, &Side, &Along)) { continue; }\n"
     "		const float Up = XGearCCExt::BridgeUpFrac(Bi), Ang = XGearCCExt::BridgeAngleDeg(Bi);\n"
     "		if (Up <= 0.002f || Up >= Skill::BridgePushUpFrac) { continue; }   // 倒れ切った = 床 / まだ高い = 押さない\n"
     "		const float LeafH = FMath::Max(0.f, Along) * FMath::Tan(FMath::DegreesToRadians(FMath::Clamp(Ang, 0.f, 89.f)));   // その機体の所の葉の高さ（軸の点から）\n"
     "		if (LeafH > Skill::BridgePushLeafM * 100.f) { continue; }\n"
     "		P->Move->AddPush(Side, Skill::BridgePushMps * 100.f, Skill::BridgePushSec);\n"
     "		++BridgePushes;\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 倒れてくる橋の下の %s を外へ押した（橋 %d・立ち具合 %.2f・葉の高さ %.1f m）\"), MatchT(), *P->GetName(), Bi, Up, LeafH / 100.f);\n"
     "	}\n"
     "}\n"
     "\n"
     "void UXGearCCRules::EnsureTeamStates()\n"),
    ("	TickDrones(Dt);\n	TickDecoys();\n", "	TickDrones(Dt);\n	TickDecoys();\n	TickBridgePush();\n"),
    ("	// ---- 2. 機体ごとのスキル ----\n",
     "	// ---- 試し（台本 16 = 倒れる橋。xgear.CCEndgameSec 10 と一緒に）: 3 秒 = 人でない 2 機を、橋 0 の倒れてくる先（M0）と、その横 14 m（M1 = 対照）へ置く ----\n"
     "	if (RuleTestMode() == 16 && InPlay() && XGearCCExt::NumBridges() > 0)\n"
     "	{\n"
     "		TArray<AXGearCCPawn*> Np;\n"
     "		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->IsPlayerControlled() && !It->bIsDecoy && It->Move) { Np.Add(*It); } }\n"
     "		Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetName() < B.GetName(); });\n"
     "		if (Np.Num() >= 2)\n"
     "		{\n"
     "			AXGearCCPawn* M0 = Np[0];\n"
     "			AXGearCCPawn* M1 = Np[1];\n"
     "			const UXGearCCBoard* Bd = UXGearCCBoard::Get(W);\n"
     "			if (SkillTestPh != 316 && GS->Elapsed() >= 3.f && Bd)\n"
     "			{\n"
     "				SkillTestPh = 316;\n"
     "				// 橋 0 の足跡の中を、軸の点から先へ 2 m 刻みで探して、床の在る最初の点（先の側から）へ M0 を置く\n"
     "				FVector2D Found = FVector2D::ZeroVector, Sd = FVector2D::ZeroVector;\n"
     "				bool bGot = false;\n"
     "				for (float Xs = -22000.f; Xs <= 22000.f && !bGot; Xs += 200.f)\n"
     "				{\n"
     "					for (float Ys = -22000.f; Ys <= 22000.f && !bGot; Ys += 200.f)\n"
     "					{\n"
     "						int32 Bi = -1; FVector2D S2; float Al = 0.f;\n"
     "						if (!XGearCCExt::InBridgeFall(FVector2D(Xs, Ys), -100.f, &Bi, &S2, &Al) || Bi != 0) { continue; }\n"
     "						float Zf = 0.f;\n"
     "						if (M0->Move->FlyClearAt(FVector(Xs, Ys, 3000.f), 0.f, Zf) || M0->Move->FlyFloorBelow(FVector(Xs, Ys, 3000.f), 0.f, Zf)) { Found = FVector2D(Xs, Ys); Sd = S2; bGot = true; }\n"
     "					}\n"
     "				}\n"
     "				if (bGot)\n"
     "				{\n"
     "					M0->PlaceAt(FVector2D(Found.X / 100.f, -Found.Y / 100.f), 0.f);\n"
     "					const FVector2D Q1 = Found + Sd * 1400.f;\n"
     "					M1->PlaceAt(FVector2D(Q1.X / 100.f, -Q1.Y / 100.f), 0.f);\n"
     "					TestStartCm = M0->GetActorLocation();\n"
     "					TestFwd = M1->GetActorLocation();\n"
     "				}\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 台本 16: 橋 0 の倒れてくる先に床の在る点 %s → M0 = %s・M1（横 14 m = 対照）= %s\"), MatchT(), bGot ? TEXT(\"在る\") : TEXT(\"無い\"), *M0->GetName(), *M1->GetName());\n"
     "			}\n"
     "			const int32 Slot = FMath::FloorToInt(GS->Elapsed());\n"
     "			if (SkillTestPh == 316 && Slot != TestSlot && GS->Elapsed() >= 4.f)\n"
     "			{\n"
     "				TestSlot = Slot;\n"
     "				const FVector L0 = M0->GetActorLocation(), L1 = M1->GetActorLocation();\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[CC-SKILL] t=%.2f 橋: 立ち具合 %.3f ｜ M0 足跡の内 %d・置いた所から %.2f m・HP %.0f / %.0f・落下中 %d ｜ M1 足跡の内 %d・置いた所から %.2f m ｜ 押した %d 回\"), MatchT(), XGearCCExt::BridgeUpFrac(0),\n"
     "				       XGearCCExt::InBridgeFall(FVector2D(L0.X, L0.Y), 0.f) ? 1 : 0, float(FVector::Dist2D(L0, TestStartCm)) / 100.f, M0->HP, M0->MaxHP, M0->Move->bDropping ? 1 : 0,\n"
     "				       XGearCCExt::InBridgeFall(FVector2D(L1.X, L1.Y), 0.f) ? 1 : 0, float(FVector::Dist2D(L1, TestFwd)) / 100.f, BridgePushes);\n"
     "			}\n"
     "		}\n"
     "	}\n"
     "	// ---- 2. 機体ごとのスキル ----\n"),
])
fix(os.path.join(X, "XGearCCTuning.h"), [
    ("		// アサルト\n",
     "		// 倒れる橋（docs/89 §13.4-17）\n"
     "		constexpr float BridgePushUpFrac = 0.45f, BridgePushLeafM = 10.f, BridgePushMps = 14.f, BridgePushSec = 0.5f;   // 立ち具合がこれより下・葉がその機体の上 10 m より低い → 横へ 3.5 m ずつ\n"
     "		// アサルト\n"),
])
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
for r in reg["rpcs"]:
    if r["name"] == "ServerMove" and "橋が倒れてくる先" not in r["checks"]:
        r["checks"] += " ｜ 壁は橋が倒れてくる先（葉の倒れた姿の足跡）にも置けない・飛行の着地点にも選べない（XGearCCExt::InBridgeFall = 盤面の表 + 葉の幅）"
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry")
print("ok p86")
