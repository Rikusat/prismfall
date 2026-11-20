# -*- coding: utf-8 -*-
"""p132 — 段 5 波 2 の続き: 巡回の輪（遮蔽に当たらない事を確かめた節の並び = コアの内部 2 本・サブ拠点 2 つ）・橋を使う道（根元 → 葉 → 落とし口）・着いたら止まる。
   名指し（1 本目のラン w2_a）: サポートが内部の遮蔽（r 17 の対角）に・オペレーターとジャマーが中州の遮蔽に当たり続けた = その場の巡回が形を知らなかった。
   py -3 -X utf8 tools/look/cc_final/p132_bots_rings.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def patch(name, reps):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def main():
    if "CoreRingOut" in io.open(os.path.join(X, "XGearCCBot.h"), encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch("XGearCCBot.h", [
        ("\t\tint32 NPolyEdges = 0, NCross = 0, NCrossRej = 0, NMerged = 0;\n",
         "\t\tint32 NPolyEdges = 0, NCross = 0, NCrossRej = 0, NMerged = 0;\n"
         "\t\t// 巡回の輪（遮蔽に当たらない事を確かめた節の並び）: コアの内部の外側（r 24）・内側（r 12）・サブ拠点（r 8.5・配置ファイルの sub の順）\n"
         "\t\tTArray<FVector2D> CoreRingOut, CoreRingIn, SubRing[2];\n"),
    ])
    patch("XGearCCBotNav.cpp", [
        ("\t\t\t\t\tint32 Node = FindNear(P, Zc, MergeM);\n\t\t\t\t\tif (Node < 0) { Node = AddNode(P, Zc, (Zc < -3.f) ? FNav::Interior : 0, 0); }\n\t\t\t\t\tRing.Add(Node);\n",
         "\t\t\t\t\tint32 Node = FindNear(P, Zc, MergeM);\n\t\t\t\t\tif (Node < 0) { Node = AddNode(P, Zc, (Zc < -3.f) ? FNav::Interior : 0, 0); }\n\t\t\t\t\tRing.Add(Node);\n"
         "\t\t\t\t\t((Rr > 20.f) ? Out.CoreRingOut : Out.CoreRingIn).Add(Out.Nodes[Node].P);\n"),
        ("\t\t\tfor (int32 a = 0; a < Ring.Num(); ++a)\n\t\t\t{\n\t\t\t\tfor (int32 i = 0; i < Out.Nodes.Num(); ++i)\n",
         "\t\t\t// サブ拠点（中州）の輪 = 台座（r 3）と遮蔽（r 13）の間\n"
         "\t\t\tint32 Ks = 0;\n"
         "\t\t\tfor (const FXGearCCSite& St : B.Sites)\n"
         "\t\t\t{\n"
         "\t\t\t\tif (St.Kind != TEXT(\"sub\") || Ks >= 2) { continue; }\n"
         "\t\t\t\tfor (int32 k = 0; k < 8; ++k)\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\tconst float A = FMath::DegreesToRadians(45.f * float(k));\n"
         "\t\t\t\t\tconst FVector2D P = St.P + FVector2D(FMath::Cos(A), FMath::Sin(A)) * 8.5f;\n"
         "\t\t\t\t\tfloat Zs = 0.f;\n"
         "\t\t\t\t\tif (!FloorAt(W, P, 6.f, Zs)) { continue; }\n"
         "\t\t\t\t\tint32 Node = FindNear(P, Zs, MergeM);\n"
         "\t\t\t\t\tif (Node < 0) { Node = AddNode(P, Zs, 0, 0); }\n"
         "\t\t\t\t\tRing.Add(Node);\n"
         "\t\t\t\t\tOut.SubRing[Ks].Add(Out.Nodes[Node].P);\n"
         "\t\t\t\t}\n"
         "\t\t\t\t++Ks;\n"
         "\t\t\t}\n"
         "\t\t\tfor (int32 a = 0; a < Ring.Num(); ++a)\n\t\t\t{\n\t\t\t\tfor (int32 i = 0; i < Out.Nodes.Num(); ++i)\n"),
        ("\tOut.Reset();\n\tOutLenM = 0.f;\n\tconst int32 S = Nearest(From, FromZ, FromZ > 10.f), G = Nearest(To, ToZ, false);\n\tif (S < 0 || G < 0) { return false; }\n",
         "\tOut.Reset();\n\tOutLenM = 0.f;\n"
         "\tif (bForceBridge && bBridgeOpen && FromZ <= 10.f)\n"
         "\t{\n"
         "\t\t// 橋を使うと決めた機体: 根元（葉の上の並びの頭）まで地上を行き、葉の並びを落とし口までたどる。近い方の橋を選ぶ\n"
         "\t\tTArray<FVector2D> BestP;\n"
         "\t\tfloat BestL = 1e18f;\n"
         "\t\tfor (int32 r = 0; r < Nodes.Num(); ++r)\n"
         "\t\t{\n"
         "\t\t\tif (!(Nodes[r].Flags & Leaf) || Nodes[r].Seq != 0) { continue; }\n"
         "\t\t\tint32 Gr = -1;\n"
         "\t\t\tfor (int32 j : Nodes[r].Adj) { if (!(Nodes[j].Flags & Leaf)) { Gr = j; break; } }\n"
         "\t\t\tif (Gr < 0) { continue; }\n"
         "\t\t\tTArray<FVector2D> P1;\n"
         "\t\t\tfloat L1 = 0.f;\n"
         "\t\t\tif (!Path(From, FromZ, Nodes[Gr].P, Nodes[Gr].Z, false, false, Walls, P1, L1)) { continue; }\n"
         "\t\t\tint32 Cur = r;\n"
         "\t\t\tfor (int32 Guard = 0; Guard < 64; ++Guard)\n"
         "\t\t\t{\n"
         "\t\t\t\tP1.Add(Nodes[Cur].P);\n"
         "\t\t\t\tint32 Next = -1;\n"
         "\t\t\t\tfor (int32 j : Nodes[Cur].Adj) { if ((Nodes[j].Flags & Leaf) && Nodes[j].Seq > Nodes[Cur].Seq && (Next < 0 || Nodes[j].Seq < Nodes[Next].Seq)) { Next = j; } }\n"
         "\t\t\t\tif (Next < 0)\n"
         "\t\t\t\t{\n"
         "\t\t\t\t\tfor (int32 j : Nodes[Cur].Adj) { if (!(Nodes[j].Flags & Leaf) && (Nodes[Cur].Flags & Hatch)) { P1.Add(Nodes[j].P); break; } }   // 落とし口の先 = 内部\n"
         "\t\t\t\t\tbreak;\n"
         "\t\t\t\t}\n"
         "\t\t\t\tCur = Next;\n"
         "\t\t\t}\n"
         "\t\t\tfloat L = 0.f;\n"
         "\t\t\tfor (int32 k = 1; k < P1.Num(); ++k) { L += float(FVector2D::Distance(P1[k - 1], P1[k])); }\n"
         "\t\t\tif (L < BestL) { BestL = L; BestP = MoveTemp(P1); }\n"
         "\t\t}\n"
         "\t\tif (BestP.Num() > 0) { Out = MoveTemp(BestP); OutLenM = BestL; return true; }\n"
         "\t\treturn false;\n"
         "\t}\n"
         "\tconst int32 S = Nearest(From, FromZ, FromZ > 10.f), G = Nearest(To, ToZ, false);\n\tif (S < 0 || G < 0) { return false; }\n"),
        ("\t\t\tfloat Step = float(FVector2D::Distance(A.P, B.P));\n\t\t\tif (bForceBridge && (bLeafA || bLeafB)) { Step *= 0.2f; }   // 橋を使うと決めた機体 = 葉の上を安く数える\n",
         "\t\t\tconst float Step = float(FVector2D::Distance(A.P, B.P));\n"),
        ("\t\t\t\tHeap.HeapPush(FOpen{ C2 + float(FVector2D::Distance(B.P, Nodes[G].P)) * (bForceBridge ? 0.2f : 1.f), J });\n",
         "\t\t\t\tHeap.HeapPush(FOpen{ C2 + float(FVector2D::Distance(B.P, Nodes[G].P)), J });\n"),
        ("・塊 %d（いちばん大きい塊 = 節 %d）\"),\n\t\t       Out.Nodes.Num(), NLeaf, NHatch, NInt, Out.NMerged, NFloorMiss, Out.NPolyEdges, Out.NCross, Out.NCrossRej, NComp, Big);\n",
         "・塊 %d（いちばん大きい塊 = 節 %d）・巡回の輪: 内部の外 %d / 内 %d・サブ %d / %d\"),\n\t\t       Out.Nodes.Num(), NLeaf, NHatch, NInt, Out.NMerged, NFloorMiss, Out.NPolyEdges, Out.NCross, Out.NCrossRej, NComp, Big,\n"
         "\t\t       Out.CoreRingOut.Num(), Out.CoreRingIn.Num(), Out.SubRing[0].Num(), Out.SubRing[1].Num());\n"),
    ])
    patch("XGearCCBotBrain.cpp", [
        ("\tbool InZone(const FView& V)",
         "\t// 巡回の輪の次の節（着いたら次へ・向きは機体の並びの偶奇）。Idx < 0 = いちばん近い節から。bOutNew = 節が変わった\n"
         "\tFVector2D PatrolGoal(const TArray<FVector2D>& Ring, int32& Idx, int32 Slot, const FVector2D& Pos, bool& bOutNew)\n"
         "\t{\n"
         "\t\tbOutNew = false;\n"
         "\t\tconst int32 N = Ring.Num();\n"
         "\t\tif (N == 0) { return Pos; }\n"
         "\t\tif (Idx < 0 || Idx >= N)\n"
         "\t\t{\n"
         "\t\t\tfloat BestD = 1e18f;\n"
         "\t\t\tfor (int32 i = 0; i < N; ++i) { const float D = Dist(Pos, Ring[i]); if (D < BestD) { BestD = D; Idx = i; } }\n"
         "\t\t\tbOutNew = true;\n"
         "\t\t}\n"
         "\t\tif (Dist(Pos, Ring[Idx]) < 4.5f) { Idx = (Idx + ((Slot & 1) ? 1 : N - 1)) % N; bOutNew = true; }\n"
         "\t\treturn Ring[Idx];\n"
         "\t}\n\n"
         "\tbool InZone(const FView& V)"),
        ("\t\tconst FVector2D Sx = W.SubXY[(M.Objective == OOwnSub) ? Own : Foe];\n\t\tGoal = Sx; GoalZ = Me.Z;\n\t\tif (Dist(Me.Pos, Sx) <= 13.f) { bLocal = true; LocalTo = OrbitPoint(Sx, 8.f, M.OrbitIdx, Me.Slot, Me.Pos); }\n\t\tbreak;\n",
         "\t\tconst int32 Si = (M.Objective == OOwnSub) ? Own : Foe;\n"
         "\t\tconst FVector2D Sx = W.SubXY[Si];\n"
         "\t\tGoal = Sx; GoalZ = Me.Z;\n"
         "\t\tif (Nav && Nav->SubRing[Si].Num() > 0)\n"
         "\t\t{\n"
         "\t\t\t// 区画（r 18）の中の輪を回る（台座と遮蔽の間 = 道の網の確かめた辺だけを走る）\n"
         "\t\t\tif (Dist(Me.Pos, Sx) > 24.f) { M.OrbitIdx = -1; }\n"
         "\t\t\tbool bNew = false;\n"
         "\t\t\tGoal = PatrolGoal(Nav->SubRing[Si], M.OrbitIdx, Me.Slot, Me.Pos, bNew);\n"
         "\t\t\tif (bNew) { M.bHasGoal = false; }\n"
         "\t\t}\n"
         "\t\telse if (Dist(Me.Pos, Sx) <= 13.f) { bLocal = true; LocalTo = OrbitPoint(Sx, 8.f, M.OrbitIdx, Me.Slot, Me.Pos); }\n"
         "\t\tbreak;\n"),
        ("\t\tif (Dist(Me.Pos, Goal) <= 7.f) { bLocal = true; LocalTo = OrbitPoint(Goal, 4.5f, M.OrbitIdx, Me.Slot, Me.Pos); }\n\t\tbreak;\n",
         "\t\tif (Dist(Me.Pos, Goal) <= 6.f) { bHold = true; }   // 着いた = 止まって直す（撃つのは続ける）\n\t\tbreak;\n"),
        ("\t\t\tif (Dist(Me.Pos, A->Pos) <= 14.f && A->bLos) { bLocal = true; LocalTo = OrbitPoint(A->Pos, 9.f, M.OrbitIdx, Me.Slot, Me.Pos); }\n",
         "\t\t\tif (Dist(Me.Pos, A->Pos) <= 10.f && A->bLos) { bHold = true; }   // 付いた = 近くで止まる（付いて行く相手が動けば、また道を取る）\n"),
        ("\t\tif (bZone)\n\t\t{\n\t\t\tbLocal = true;\n\t\t\tLocalTo = OrbitPoint(FVector2D::ZeroVector, Bot::OrbitRM[FMath::Clamp(Me.Role, 0, 4)], M.OrbitIdx, Me.Slot, Me.Pos);\n\t\t}\n",
         "\t\tif (bZone && Nav && Nav->CoreRingOut.Num() > 0)\n"
         "\t\t{\n"
         "\t\t\t// 内部の輪を回る（遮蔽に当たらない事を確かめた節の並び）。ディフェンダーとジャマーは内側の輪\n"
         "\t\t\tconst bool bIn = (Me.Role == 1 || Me.Role == 4) && Nav->CoreRingIn.Num() > 0;\n"
         "\t\t\tbool bNew = false;\n"
         "\t\t\tGoal = PatrolGoal(bIn ? Nav->CoreRingIn : Nav->CoreRingOut, M.OrbitIdx, Me.Slot, Me.Pos, bNew);\n"
         "\t\t\tGoalZ = W.InteriorZ + 1.f;\n"
         "\t\t\tif (bNew) { M.bHasGoal = false; }\n"
         "\t\t}\n"
         "\t\telse if (bZone)\n\t\t{\n\t\t\tbLocal = true;\n\t\t\tLocalTo = OrbitPoint(FVector2D::ZeroVector, Bot::OrbitRM[FMath::Clamp(Me.Role, 0, 4)], M.OrbitIdx, Me.Slot, Me.Pos);\n\t\t}\n"),
        ("\t\telse\n\t\t{\n\t\t\t// 内部の、自分の側の点へ（橋を使う機体は落とし口の側 = 東）\n",
         "\t\telse\n\t\t{\n\t\t\tM.OrbitIdx = -1;\n\t\t\t// 内部の、自分の側の点へ（橋を使う機体は落とし口の側 = 東）\n"),
        ("\tbool bLocal = false;      // 道を使わず、その場の動き（巡回）\n",
         "\tbool bLocal = false;      // 道を使わず、その場の動き（巡回）\n\tbool bHold = false;       // 着いた = わざと止まる（動けないに数えない）\n"),
        ("\tfloat Err = 0.f;\n\tfloat LeftM = 0.f;\n\tif (bLocal)\n",
         "\tfloat Err = 0.f;\n\tfloat LeftM = 0.f;\n\tif (bHold)\n\t{\n\t\tOut.Throttle = 0.f; Out.Steer = 0.f; Out.bBrake = true;\n\t}\n\telse if (bLocal)\n"),
        ("\telse if (Me.SpeedMps < 1.f && !Me.bStun && !Me.bDropping)\n", "\telse if (Me.SpeedMps < 1.f && !Me.bStun && !Me.bDropping && !bHold)\n"),
        ("\tif (M.bWasDead) { M.bWasDead = false; M.bHasGoal = false; M.bRetreating = false; M.OrbitIdx = 0;",
         "\tif (M.bWasDead) { M.bWasDead = false; M.bHasGoal = false; M.bRetreating = false; M.OrbitIdx = -1;"),
        ("\t\tif (!bSameTrip) { M.bHasGoal = false; }\n", "\t\tif (!bSameTrip) { M.bHasGoal = false; M.OrbitIdx = -1; }\n"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
