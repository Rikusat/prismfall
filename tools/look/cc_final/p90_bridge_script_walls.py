# -*- coding: utf-8 -*-
"""段 4 波 4 その 3 の直し 3（台本 16 の 3 本目で名指しした、台本の側の 2 つ）:
   ① 「余白の最小 −179.8 m」= 軸から 4 m の点で、立っている葉の根元に機体を置いて、葉の頂まで持ち上げられた読み（床ではない）。
      → 余白 < −3 m の点は「立った葉に乗った読み」として別に数え、最小と「葉が降りてくる床」の数から外す。葉が降りてくる床（−3〜4 m）は一覧で出す。
   ② 壁の読みが 3 つとも 0 = 橋の下の床は背骨を横切る道（背骨の向きへ 8 m 先には床が無い）。→ 道の向き（背骨の横）から、縦置きで足跡をまたぐ壁を読む:
      足跡の中 = 横 8 m の外から中心へ（壁の中心 = 背骨の上）/ 足跡の縁 = 横 14 m から（壁の中心 = 縁の 1 m 外・節の一部が内）。機体を置く前に読む。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
rel = os.path.join("tools", "ue", "cpp_src", "XGear", "XGearCCSkills.cpp")
p = os.path.join(REPO, rel)
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(old, new):
    global s
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:90]))
    s = s.replace(old, new)


def cut(start, end, new):
    global s
    if s.count(start) != 1:
        raise SystemExit("PATCH FAIL start %d :: %r" % (s.count(start), start[:80]))
    a = s.index(start)
    b = s.index(end, a + len(start))
    s = s[:a] + new + s[b:]


rep("			int32 NFloor = 0, NLow = 0;\n", "			int32 NFloor = 0, NLow = 0, NOnLeaf = 0;\n			FString LowList;\n")
rep("					++NFloor;\n					if (C <= Skill::BridgePushEndM * 100.f) { ++NLow; }\n",
    "					if (C < -300.f) { ++NOnLeaf; continue; }   // 立っている葉の根元に乗った読み（床ではない）\n"
    "					++NFloor;\n"
    "					if (C <= Skill::BridgePushEndM * 100.f) { ++NLow; if (NLow <= 6) { LowList += FString::Printf(TEXT(\" (%.0f,%.0f):%.1f\"), U / 100.f, V / 100.f, C / 100.f); } }\n")
NEW_TAIL = '''			bool bOp = false, bG = false, bX = false;
			float Vx = 0.f;
			const float Ux = FMath::Max(Uf, 600.f);
			for (int32 k = 0; k < 2 && !bX; ++k) { Vx = (k == 0 ? 1.f : -1.f) * (Hw + 900.f); bX = PutL(Xo, Pt(Ux, Vx), Ux); }
			// ---- 壁と着地点（機体を置く前に読む）= 同じ姿勢で、決まりを 1（足跡の全部）・2（高さで決める）・0（切る）で読む（同じランの中の A / B）----
			const int32 Old = XGearCCExt::FallRule();
			const float Sgn = (Vx >= 0.f) ? 1.f : -1.f;
			const float YawIn = FMath::RadiansToDegrees(FMath::Atan2(-Sgn * Sd.Y, -Sgn * Sd.X));   // 横から背骨へ向く
			auto Try = [&](AXGearCCPawn* P, int32 Rule) -> int32
			{
				XGearCCExt::SetFallRule(Rule);
				FVector C; float Y2 = 0.f; uint8 Mk = 0;
				const bool b = AXGearCCWall::FindPlace(W, P, YawIn, -25.f, true, C, Y2, Mk);   // 縦置き = 照準の向きに並ぶ = 足跡をまたぐ
				XGearCCExt::SetFallRule(Old);
				return b ? int32(FMath::CountBits(uint64(Mk))) : 0;
			};
			int32 In1 = -1, In2 = -1, In0 = -1, Ed1 = -1, Ed0 = -1;
			bool bLand1 = false, bLand0 = false;
			PutL(G, Pt(Ux, -Sgn * (Hw + 2500.f)), Ux);   // 走査に使った機体を、壁の読みの邪魔にならない所へ
			if (bX)
			{
				if (PutL(Xo, Pt(Ux, Sgn * Skill::WallRangeMinM * 100.f), Ux)) { In1 = Try(Xo, Old); In2 = Try(Xo, 2); In0 = Try(Xo, 0); }   // 壁の中心 = 背骨の上
				PutL(Xo, Pt(Ux, Vx), Ux);
				Ed1 = Try(Xo, Old); Ed0 = Try(Xo, 0);                                                                                          // 壁の中心 = 縁の 1 m 外
				const FVector2D Cw = Pt(Ux, 0.f);
				bLand1 = Xo->Move->FlyPointAllowed(Cw);
				XGearCCExt::SetFallRule(0);
				bLand0 = Xo->Move->FlyPointAllowed(Cw);
				XGearCCExt::SetFallRule(Old);
			}
			if (Op && Uf >= 0.f) { bOp = PutL(Op, Pt(Uf, Vf), Uf); }
			if (Ug >= 0.f) { bG = PutL(G, Pt(Ug, Vg), Ug); }
			TestBr[0] = Op ? Op : G; TestBr[1] = Xo; TestBr[2] = G;
			for (int32 i = 0; i < 3; ++i) { TestBrAt[i] = TestBr[i]->GetActorLocation(); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16: 橋 0 の足跡の床 = %d 点（2 m 刻み）・倒れ切った葉までの余白の最小 %.1f m（軸から %.0f m・横 %.0f m）・葉が降りてくる床（余白 %.0f m 以下）%d 点%s・立った葉に乗った読み %d 点 ｜ 飛ぶ機体 Op = %s（床 %d・軸から %.0f m・地上での余白 %.1f m）・地上の対照 G = %s（床 %d・軸から %.0f m・余白 %.1f m）・外の対照 X = %s（横 %.0f m・床 %d）"),
			       MatchT(), NFloor, Cmin / 100.f, Umin / 100.f, Vmin / 100.f, Skill::BridgePushEndM, NLow, *LowList, NOnLeaf, Op ? *Op->GetName() : TEXT("無い"), bOp ? 1 : 0, Uf / 100.f, Cf / 100.f, *G->GetName(), bG ? 1 : 0, Ug / 100.f, Cg / 100.f, *Xo->GetName(), Vx / 100.f, bX ? 1 : 0);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16 の壁: 中心が足跡の中 = 決まり %d で節 %d・高さで決める形（2）で %d・切る（0）と %d ｜ 中心が縁の外（節の一部が内）= 節 %d（切ると %d）｜ 足跡の中を着地点に選べる %d（切ると %d）"),
			       MatchT(), Old, In1, In2, In0, Ed1, Ed0, bLand1 ? 1 : 0, bLand0 ? 1 : 0);
		}
'''
cut("			bool bOp = false, bG = false, bX = false;\n			float Vx = 0.f;\n			if (Op && Uf >= 0.f) { bOp = PutL(Op, Pt(Uf, Vf), Uf); }\n",
    "		if (SkillTestPh == 316 && TestBr[0].IsValid() && TestBr[1].IsValid() && TestBr[2].IsValid())\n", NEW_TAIL)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p90")
