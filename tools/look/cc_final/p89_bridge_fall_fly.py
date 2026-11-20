# -*- coding: utf-8 -*-
"""段 4 波 4 その 3 の直し 2（台本 16 の 2 本目で名指し）:
   盤面 B では、橋の背骨の上の床は倒れ切った葉から 7.7 m 以上離れている = 地上の機体には葉が届かない。葉が通るのは「飛んでいる機体」（床 + 12 m）。
   → ① 押す相手に飛んでいる機体を入れる（前は外していた）・葉がもう下へ通り過ぎた機体は押さない。
     ② 壁の決まり = 既定 1 は書いてあるとおり（足跡の全部で置けない）。2 = 高さで決める（倒れ切った葉が壁の頂 + 1 m より高い所は置ける）。
     ③ 台本 16 を書き直す: 足跡の全部を 2 m 刻みで歩いて床と余白を数える・飛んでいるオペレーター（押される）・同じ足跡の地上の機体（押されない = 対照）・外の機体（対照）・壁・着地点。
        台本 17（人の機体）は外す（飛ぶ入力はクライアントから来る = サーバーの台本では作れない。押しの戻しは波 4 その 1 で測った物と同じ口）。"""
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


def cut(s, start, end, new, rel):
    if s.count(start) != 1:
        raise SystemExit("PATCH FAIL %s start %d :: %r" % (rel, s.count(start), start[:80]))
    a = s.index(start)
    b = s.index(end, a + len(start))
    return s[:a] + new + s[b:]


rel = os.path.join(X, "XGearCCExt.h")
p, crlf, s = load(rel)
s = rep(s, "	int32 FallRule();                                     // xgear.CCBridgeFallRule（既定 1・0 = 足跡の決まりを切る = 陰性対照）\n",
        "	int32 FallRule();                                     // xgear.CCBridgeFallRule（既定 1・0 = 足跡の決まりを切る = 陰性対照・2 = 壁は高さで決める）\n"
        "	// 壁の節をこの床の点に生やせないか（1 = 足跡の内は全部 / 2 = 倒れ切った葉の下面が、壁の頂 + 1 m より低い所だけ）\n"
        "	bool BridgeBlocksWall(const FVector& FloorPt, float WallHCm);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCExt.cpp")
p, crlf, s = load(rel)
s = rep(s, "bool XGearCCExt::InBridgeFall(const FVector2D& P, float MarginCm, int32* OutIndex, FVector2D* OutSide, float* OutAlongCm)\n{\n",
        "bool XGearCCExt::BridgeBlocksWall(const FVector& FloorPt, float WallHCm)\n"
        "{\n"
        "	int32 Bi = -1;\n"
        "	float Al = 0.f;\n"
        "	if (!InBridgeFall(FVector2D(FloorPt.X, FloorPt.Y), 0.f, &Bi, nullptr, &Al)) { return false; }\n"
        "	if (GXGearCCBridgeFallRule == 2) { return BridgeLeafZCm(Bi, Al, 0.f) - float(FloorPt.Z) < WallHCm + 100.f; }\n"
        "	return true;\n"
        "}\n"
        "\n"
        "bool XGearCCExt::InBridgeFall(const FVector2D& P, float MarginCm, int32* OutIndex, FVector2D* OutSide, float* OutAlongCm)\n{\n", rel)
s = rep(s, "TEXT(\"CC 可動橋が倒れてくる先の決まり（docs/89 §13.4-16・17）: 1 = 入れる（既定・下の機体を外へ押す・壁を置けない・着地点に選べない）/ 0 = 切る（陰性対照）\"));",
        "TEXT(\"CC 可動橋が倒れてくる先の決まり（docs/89 §13.4-16・17）: 1 = 入れる（既定・葉が通る所の機体を外へ押す・足跡の内に壁を置けない・着地点に選べない）/ 2 = 壁は高さで決める（倒れ切った葉が壁の頂 + 1 m より高い所は置ける）/ 0 = 切る（陰性対照）\"));", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCWall.cpp")
p, crlf, s = load(rel)
s = rep(s, "	if (XGearCCExt::InBridgeFall(FVector2D(H.ImpactPoint.X, H.ImpactPoint.Y), 0.f)) { return false; }   // 🔴 橋が倒れてくる先には置けない（docs/89 §13.4-16）\n",
        "	if (XGearCCExt::BridgeBlocksWall(H.ImpactPoint, Skill::WallHeightM * 100.f)) { return false; }   // 🔴 橋が倒れてくる先には置けない（docs/89 §13.4-16）\n", rel)
s = rep(s, "		if (XGearCCExt::InBridgeFall(FVector2D(C.X, C.Y), 0.f)) { continue; }   // 橋が倒れてくる先の節は生えない\n",
        "		if (XGearCCExt::BridgeBlocksWall(Hn.ImpactPoint, Skill::WallHeightM * 100.f)) { continue; }   // 橋が倒れてくる先の節は生えない\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
s = rep(s, "		if (P->bDead || !P->Move || P->Move->bFlying || P->Move->ExtT > 0.f) { continue; }\n		const FVector L = P->GetActorLocation();\n		int32 Bi = -1;\n",
        "		if (P->bDead || !P->Move || P->Move->ExtT > 0.f) { continue; }   // 🔴 飛んでいる機体も押す（盤面 B で葉が通るのは、床 + 12 m を飛ぶ機体）\n		const FVector L = P->GetActorLocation();\n		int32 Bi = -1;\n", rel)
s = rep(s, "		if (ClrEnd > Skill::BridgePushEndM * 100.f || ClrNow > Skill::BridgePushLeafM * 100.f) { continue; }\n",
        "		if (ClrEnd > Skill::BridgePushEndM * 100.f || ClrNow > Skill::BridgePushLeafM * 100.f) { continue; }\n"
        "		if (ClrNow < -Skill::BridgePushPastM * 100.f) { continue; }   // 葉はもう下へ通り過ぎた\n", rel)
NEW_SCRIPT = '''	// ---- 試し（台本 16 = 倒れる橋。xgear.CCEndgameSec 10 と一緒に）----
	//   3 秒: 橋 0 の足跡を 2 m 刻みで歩いて床と「倒れ切った葉までの余白」を数える → 飛ぶ機体 Op（葉が通る）・同じ足跡の地上の機体 G（葉が届かない = 対照）・外の機体 X（対照）を置く
	//   22 秒: Op が飛ぶ（床 + 12 m）→ 葉が降りてくる → 外へ押される
	if (RuleTestMode() == 16 && InPlay() && XGearCCExt::NumBridges() > 0)
	{
		TArray<AXGearCCPawn*> Np;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It) { if (!It->bIsDecoy && It->Move && !It->IsPlayerControlled()) { Np.Add(*It); } }
		Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetName() < B.GetName(); });
		FVector2D Pv, Sp;
		float Len = 0.f, Hw = 0.f;
		const bool bFrame = XGearCCExt::BridgeFallFrame(0, Pv, Sp, Len, Hw);
		const FVector2D Sd(-Sp.Y, Sp.X);
		auto Pt = [&](float U, float V) { return Pv + Sp * U + Sd * V; };
		auto InFoot = [&](const FVector& L, float& OutU) { const FVector2D D = FVector2D(L.X, L.Y) - Pv; OutU = float(FVector2D::DotProduct(D, Sp)); return OutU >= 0.f && OutU <= Len && FMath::Abs(float(FVector2D::DotProduct(D, Sd))) <= Hw; };
		if (SkillTestPh != 316 && GS->Elapsed() >= 3.f && bFrame && Np.Num() >= 4)
		{
			SkillTestPh = 316;
			AXGearCCPawn* Op = nullptr;
			TArray<AXGearCCPawn*> Gd;
			for (AXGearCCPawn* P : Np) { if (!Op && P->RoleIdx == 3) { Op = P; } else { Gd.Add(P); } }
			AXGearCCPawn* G = Gd[0];
			AXGearCCPawn* Xo = Gd[1];
			// 置く = 倒れ切った葉の下面の 2 m 上から床を探す（= 橋の下の一番上の床）。床が在れば true
			auto PutL = [&](AXGearCCPawn* P, const FVector2D& Wc, float U) -> bool
			{
				P->PlaceAtLevel(FVector2D(Wc.X / 100.f, -Wc.Y / 100.f), 0.f, XGearCCExt::BridgeLeafZCm(0, FMath::Clamp(U, 0.f, Len), 0.f) / 100.f - 1.f);
				float Zf = 0.f;
				const FVector L = P->GetActorLocation();
				return P->Move->FlyFloorBelow(L, 0.f, Zf) && FMath::Abs(float(L.Z) - Zf) < 400.f;
			};
			int32 NFloor = 0, NLow = 0;
			float Cmin = 1.e9f, Umin = 0.f, Vmin = 0.f, Uf = -1.f, Vf = 0.f, Cf = 0.f, Ug = -1.f, Vg = 0.f, Cg = 0.f;
			for (float U = 200.f; U < Len - 100.f; U += 200.f)
			{
				for (float V = -400.f; V <= 400.f; V += 200.f)
				{
					if (!PutL(G, Pt(U, V), U)) { continue; }
					const float C = XGearCCExt::BridgeLeafZCm(0, U, 0.f) - float(G->GetActorLocation().Z);
					++NFloor;
					if (C <= Skill::BridgePushEndM * 100.f) { ++NLow; }
					if (C < Cmin) { Cmin = C; Umin = U; Vmin = V; }
					// 飛ぶ機体の場所 = 地上での余白が 5〜16 m（床 + 12 m を飛ぶと葉が通る）・背骨の上。地上の対照 = 同じ条件で、そこから 6 m 以上離れた所
					if (C >= 500.f && C <= 1600.f && FMath::Abs(V) < 1.f && Uf < 0.f) { Uf = U; Vf = V; Cf = C; }
					else if (C >= 500.f && Uf >= 0.f && Ug < 0.f && FVector2D(U - Uf, V - Vf).Size() >= 600.f) { Ug = U; Vg = V; Cg = C; }
				}
			}
			bool bOp = false, bG = false, bX = false;
			float Vx = 0.f;
			if (Op && Uf >= 0.f) { bOp = PutL(Op, Pt(Uf, Vf), Uf); }
			if (Ug >= 0.f) { bG = PutL(G, Pt(Ug, Vg), Ug); } else { PutL(G, Pt(FMath::Max(Uf, 600.f), -(Hw + 1500.f)), FMath::Max(Uf, 600.f)); }
			for (int32 k = 0; k < 2 && !bX; ++k) { Vx = (k == 0 ? 1.f : -1.f) * (Hw + 900.f); bX = PutL(Xo, Pt(FMath::Max(Uf, 600.f), Vx), FMath::Max(Uf, 600.f)); }
			TestBr[0] = Op ? Op : G; TestBr[1] = Xo; TestBr[2] = G;
			for (int32 i = 0; i < 3; ++i) { TestBrAt[i] = TestBr[i]->GetActorLocation(); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16: 橋 0 の足跡の床 = %d 点（2 m 刻み）・倒れ切った葉までの余白の最小 %.1f m（軸から %.0f m・横 %.0f m）・余白 %.0f m 以下の点 %d ｜ 飛ぶ機体 Op = %s（床 %d・軸から %.0f m・地上での余白 %.1f m）・地上の対照 G = %s（床 %d・軸から %.0f m・余白 %.1f m）・外の対照 X = %s（横 %.0f m・床 %d）"),
			       MatchT(), NFloor, Cmin / 100.f, Umin / 100.f, Vmin / 100.f, Skill::BridgePushEndM, NLow, Op ? *Op->GetName() : TEXT("無い"), bOp ? 1 : 0, Uf / 100.f, Cf / 100.f, *G->GetName(), bG ? 1 : 0, Ug / 100.f, Cg / 100.f, *Xo->GetName(), Vx / 100.f, bX ? 1 : 0);
			if (bG)
			{
				// 壁と着地点 = 同じ姿勢で、決まりを 1（足跡の全部）・2（高さで決める）・0（切る）で読む（同じランの中の A / B）
				const int32 Old = XGearCCExt::FallRule();
				const float YawSp = FMath::RadiansToDegrees(FMath::Atan2(Sp.Y, Sp.X));
				auto Try = [&](AXGearCCPawn* P, float Yaw, bool bVert, int32 Rule) -> int32
				{
					XGearCCExt::SetFallRule(Rule);
					FVector C; float Y2 = 0.f; uint8 Mk = 0;
					const bool b = AXGearCCWall::FindPlace(W, P, Yaw, -25.f, bVert, C, Y2, Mk);
					XGearCCExt::SetFallRule(Old);
					return b ? int32(FMath::CountBits(uint64(Mk))) : 0;
				};
				// 足跡の中: G から背骨の向きへ（前か後ろ = 決まりを切った読みで節が生える方）
				int32 In1 = 0, In2 = 0, In0 = 0;
				float YawIn = YawSp;
				for (int32 k = 0; k < 2 && In0 == 0; ++k) { YawIn = YawSp + 180.f * k; In0 = Try(G, YawIn, false, 0); }
				In1 = Try(G, YawIn, false, Old); In2 = Try(G, YawIn, false, 2);
				// 足跡の外: X から同じ向き
				const int32 Out1 = Try(Xo, YawSp, false, Old), Out0 = Try(Xo, YawSp, false, 0);
				const FVector Lg = G->GetActorLocation();
				const bool bLand1 = G->Move->FlyPointAllowed(FVector2D(Lg.X, Lg.Y));
				XGearCCExt::SetFallRule(0);
				const bool bLand0 = G->Move->FlyPointAllowed(FVector2D(Lg.X, Lg.Y));
				XGearCCExt::SetFallRule(Old);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16 の壁: 足跡の中の節 = 決まり %d で %d・高さで決める形（2）で %d・切る（0）と %d ｜ 足跡の外の節 = %d（切ると %d）｜ 足跡の中を着地点に選べる %d（切ると %d）"),
				       MatchT(), Old, In1, In2, In0, Out1, Out0, bLand1 ? 1 : 0, bLand0 ? 1 : 0);
			}
		}
		if (SkillTestPh == 316 && TestBr[0].IsValid() && TestBr[1].IsValid() && TestBr[2].IsValid())
		{
			const float El = GS->Elapsed();
			if (TestBr[0]->Move->bFlightRole) { TestBr[0]->Move->bSkillAlt = (El >= 22.f && El < 22.1f); }
			const int32 Slot = FMath::FloorToInt(El);
			if (Slot != TestSlot && El >= 4.f)
			{
				TestSlot = Slot;
				const FVector L0 = TestBr[0]->GetActorLocation(), L1 = TestBr[1]->GetActorLocation(), L2 = TestBr[2]->GetActorLocation();
				float Ua = 0.f, Ub = 0.f;
				const bool bIn0 = InFoot(L0, Ua), bIn2 = InFoot(L2, Ub);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 橋: 立ち具合 %.3f ｜ Op 飛行 %d・足跡の内 %d・動いた %.2f m・HP %.0f / %.0f・落下中 %d・葉までの余白 %.1f m ｜ X 動いた %.2f m ｜ G 足跡の内 %d・動いた %.2f m・葉までの余白 %.1f m ｜ 押した %d 回"),
				       MatchT(), XGearCCExt::BridgeUpFrac(0), TestBr[0]->Move->bFlying ? 1 : 0, bIn0 ? 1 : 0, float(FVector::Dist2D(L0, TestBrAt[0])) / 100.f, TestBr[0]->HP, TestBr[0]->MaxHP, TestBr[0]->Move->bDropping ? 1 : 0,
				       bIn0 ? FMath::Min((XGearCCExt::BridgeLeafZCm(0, Ua, -1.f) - float(L0.Z)) / 100.f, 999.f) : 999.f, float(FVector::Dist2D(L1, TestBrAt[1])) / 100.f,
				       bIn2 ? 1 : 0, float(FVector::Dist2D(L2, TestBrAt[2])) / 100.f, bIn2 ? FMath::Min((XGearCCExt::BridgeLeafZCm(0, Ub, -1.f) - float(L2.Z)) / 100.f, 999.f) : 999.f, BridgePushes);
			}
		}
	}
'''
s = cut(s, "	// ---- 試し（台本 16・17 = 倒れる橋。", "	// ---- 2. 機体ごとのスキル ----\n", NEW_SCRIPT, rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCTuning.h")
p, crlf, s = load(rel)
s = rep(s, "		constexpr float BridgePushEndM = 4.f, BridgePushLeafM = 10.f, BridgePushMps = 14.f, BridgePushSec = 0.5f;",
        "		constexpr float BridgePushPastM = 3.f;   // 葉の下面がその機体より 3 m 以上 下 = もう通り過ぎた（押さない）\n"
        "		constexpr float BridgePushEndM = 4.f, BridgePushLeafM = 10.f, BridgePushMps = 14.f, BridgePushSec = 0.5f;", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p89")
