# -*- coding: utf-8 -*-
# C-2P 段 1（実走 slope2b の続き）:
#   1. 落とし口の縁で 1 刻み沈む（坂の上で前の列が穴の上へ出ると「いちばん高い床」が中の列へ替わる = 葉の先 3.8° で 10.6cm・継ぎ目の超過 4.4cm）
#      → 穴の上の標本（当たりはあるが 1m 以上 下）には、残った標本から当てはめた面の高さを置く（xgear.CCDropEdgeHold・0 = 前の作り = 陰性対照）
#   2. 経路の到達 = 前は「原点から zone_r の内」。増築の経路（自陣側サブへ・相手側サブへ・橋の根元へ）はコアで終わらない
#      → 配置ファイルが param route_arrive = end を持つ盤面は「経路の終点から 3m の内」
#   3. 橋の経路（出撃点 → 根元 → 葉 → 落とし口 → 内部）= route bridge_core。走る間だけ可動橋を倒した姿にし、到達 = 落とし口を降りて着地
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


M = r"tools\ue\cpp_src\XGear\XGearCCMovement.cpp"
sub(M,
    "static FAutoConsoleVariableRef CVarXGearCCFallMin(TEXT(\"xgear.CCFallMin\"), GXGearCCFallMin, TEXT(\"CC 床: 落下に切り替わる段差 m（既定 1.0）\"));\n",
    "static FAutoConsoleVariableRef CVarXGearCCFallMin(TEXT(\"xgear.CCFallMin\"), GXGearCCFallMin, TEXT(\"CC 床: 落下に切り替わる段差 m（既定 1.0）\"));\n"
    "static int32 GXGearCCDropEdgeHold = 1;\n"
    "static FAutoConsoleVariableRef CVarXGearCCDropEdgeHold(TEXT(\"xgear.CCDropEdgeHold\"), GXGearCCDropEdgeHold,\n"
    "\tTEXT(\"CC 床: 落とし口の縁で高さを保つ（既定 1）。足元の標本の一部が 1m 以上 下の床（穴の底）を見ている間、その標本には残りの標本の面の高さを置く。0 = 前の作り（坂の上の穴の縁で 1 刻み沈む = 陰性対照）\"));\n")
sub(M,
    "\tOut.N = (FVector::UpVector - Fwd * dL - Right * dW).GetSafeNormal();\n\treturn Out;\n",
    "\tOut.N = (FVector::UpVector - Fwd * dL - Right * dW).GetSafeNormal();\n"
    "\t// 🔴 C-2P: 落とし口の縁（坂の上）。前の列が穴の上へ出ると「いちばん高い床」が前の列 → 中の列へ替わり、1 刻みで 半長 × 傾き ぶん沈む\n"
    "\t//    （葉の先 3.8° で 10.6cm = 継ぎ目の超過 4.4cm・落ちる直前の 1 刻み = 実走 slope2b）。穴の上の標本（当たりはあるが落下の段差より下）には\n"
    "\t//    残った標本から当てはめた面の高さを置く = 中心が穴に掛かるまで同じ高さで進む\n"
    "\tif (GXGearCCDropEdgeHold != 0 && Ok[1][1])\n\t{\n"
    "\t\tconst float Deep = FMath::Max(GXGearCCFallMin, 0.2f) * 100.f;\n"
    "\t\tfor (int32 i = 0; i < 3; ++i)\n\t\t{\n"
    "\t\t\tfor (int32 j = 0; j < 3; ++j)\n\t\t\t{\n"
    "\t\t\t\tif (Ok[i][j] && Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep)\n\t\t\t\t{\n"
    "\t\t\t\t\tconst float Est = Z[1][1] + float(i - 1) * HalfLenCm * dL + float(j - 1) * HalfWidCm * dW;\n"
    "\t\t\t\t\tif (Est > Out.Z) { Out.Z = Est; ++Out.NHeld; }\n"
    "\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n"
    "\treturn Out;\n")
sub(M, "\t\tFloorSamplesHit = F.NHit;\n\t\tif (F.NHit > 0)\n",
    "\t\tFloorSamplesHit = F.NHit;\n\t\tif (F.NHeld > 0) { ++DropEdgeHoldTicks; }\n\t\tif (F.NHit > 0)\n")
MH = r"tools\ue\cpp_src\XGear\XGearCCMovement.h"
sub(MH, "\tstruct FFloor { float Z = 0.f; FVector N = FVector::UpVector; int32 NHit = 0; };\n",
    "\tstruct FFloor { float Z = 0.f; FVector N = FVector::UpVector; int32 NHit = 0; int32 NHeld = 0; };   // NHeld = 落とし口の縁で面の高さを置いた標本の数\n")
sub(MH, "\tint32 FloorSamplesHit = 0;     // 直近の足元の標本で床に数えた数（0〜9）\n",
    "\tint32 FloorSamplesHit = 0;     // 直近の足元の標本で床に数えた数（0〜9）\n"
    "\tint32 DropEdgeHoldTicks = 0;   // 🔴 C-2P: 落とし口の縁で高さを保った刻みの数（証人 = [CC-DROP] の行）\n")

G = r"tools\ue\cpp_src\XGear\XGearCCGameMode.cpp"
sub(G, "\tZoneRM = PF(TEXT(\"zone_r\"), 20.f);\n",
    "\tZoneRM = PF(TEXT(\"zone_r\"), 20.f);\n"
    "\tbRouteArriveEnd = (Params.FindRef(TEXT(\"route_arrive\")) == TEXT(\"end\"));   // 🔴 C-2P: 経路の到達 = 終点から 3m の内（増築の経路はコアで終わらない物がある）\n")
sub(G, "\treturn Pos.Size() <= ZoneRM;\n}\n",
    "\tif (bRouteArriveEnd && R.Pts.Num() > 0)\n\t{\n"
    "\t\treturn FVector2D::Distance(Pos, R.Pts.Last()) <= 3.f;\n\t}\n"
    "\treturn Pos.Size() <= ZoneRM;\n}\n")
sub(G,
    "\t\t\t\tP->ApplyRole(0);\n"
    "\t\t\t\tconst FVector2D D0 = (R.Pts.Num() > 1) ? (R.Pts[1] - R.Pts[0]) : FVector2D(1.f, 0.f);\n"
    "\t\t\t\tP->PlaceAt(R.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)));\n",
    "\t\t\t\tP->ApplyRole(0);\n"
    "\t\t\t\tconst FVector2D D0 = (R.Pts.Num() > 1) ? (R.Pts[1] - R.Pts[0]) : FVector2D(1.f, 0.f);\n"
    "\t\t\t\t// 🔴 C-2P: 橋の経路（bridge_core = 出撃点 → 根元 → 葉 → 落とし口 → 内部）= 走る間だけ可動橋を倒した姿にする（終わりに戻す）\n"
    "\t\t\t\tif (R.Name.StartsWith(TEXT(\"bridge_core\")))\n\t\t\t\t{\n"
    "\t\t\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\")))\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tRigBridgeWas = CvBr->GetInt();\n"
    "\t\t\t\t\t\tCvBr->SetWithCurrentPriority(1);\n"
    "\t\t\t\t\t}\n\t\t\t\t}\n"
    "\t\t\t\tRigDrop0 = P->Move->DropCount;\n"
    "\t\t\t\tP->PlaceAt(R.Pts[0], FMath::RadiansToDegrees(FMath::Atan2(D0.Y, D0.X)));\n")
sub(G,
    "\t\t\t\tconst bool bIn = RigFollow(P, R, Dt);\n"
    "\t\t\t\tRigDist += FVector2D::Distance(RigPrevP, Pos);\n",
    "\t\t\t\tconst bool bBrRoute = R.Name.StartsWith(TEXT(\"bridge_core\"));\n"
    "\t\t\t\t// 橋の経路の到達 = 終点（落とし口の中心）の 3m の内 かつ 落とし口を降りて着地した（葉の上で終点の真上に居る間は到達に数えない）\n"
    "\t\t\t\tconst bool bIn = RigFollow(P, R, Dt) && (!bBrRoute || (P->Move->DropCount > RigDrop0 && !P->Move->bDropping));\n"
    "\t\t\t\tRigDist += FVector2D::Distance(RigPrevP, Pos);\n")
sub(G,
    "\t\t\t\t\t       RigDist / FMath::Max(RigT, 0.01f), P->Move->WallHits - RigWall0, Roles[P->RoleIdx].Key, P->Move->VMaxMps);\n"
    "\t\t\t\t\t++RigSub; RigPhase = 0; RigT = 0.f;\n",
    "\t\t\t\t\t       RigDist / FMath::Max(RigT, 0.01f), P->Move->WallHits - RigWall0, Roles[P->RoleIdx].Key, P->Move->VMaxMps);\n"
    "\t\t\t\t\tif (bBrRoute)\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-DROP] 経路 %s team=%s: 落とし口の降下 %d 回・落差 %.1fm を %.2f 秒 ｜ 着地の高さ %.2fm ｜ 可動橋を元の姿へ（xgear.CCBridge %d）\"),\n"
    "\t\t\t\t\t\t       *R.Name, R.Team == 0 ? TEXT(\"A\") : TEXT(\"B\"), P->Move->DropCount - RigDrop0, P->Move->LastDropM, P->Move->LastDropSec,\n"
    "\t\t\t\t\t\t       float(P->GetActorLocation().Z) / M2Cm, RigBridgeWas);\n"
    "\t\t\t\t\t\tif (IConsoleVariable* CvBr = IConsoleManager::Get().FindConsoleVariable(TEXT(\"xgear.CCBridge\")))\n\t\t\t\t\t\t{\n"
    "\t\t\t\t\t\t\tCvBr->SetWithCurrentPriority(RigBridgeWas);\n"
    "\t\t\t\t\t\t}\n\t\t\t\t\t}\n"
    "\t\t\t\t\t++RigSub; RigPhase = 0; RigT = 0.f;\n")
# 坂の周回の機体ごとの [CC-DROP] に、縁で高さを保った刻みの数（証人）
sub(G,
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-DROP] 機体 %s 周回 %s ｜ 落とし口の降下 %d 回・直近 %.1fm を %.2f 秒（重力・着地の損傷なし）\"),\n"
    "\t\t\t\t       *P->GetName(), *Loops[SlopeLoop[k]].Name, P->Move->DropCount, P->Move->LastDropM, P->Move->LastDropSec);\n",
    "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-DROP] 機体 %s 周回 %s ｜ 落とし口の降下 %d 回・直近 %.1fm を %.2f 秒（重力・着地の損傷なし）｜ 落とし口の縁で高さを保った刻み %d\"),\n"
    "\t\t\t\t       *P->GetName(), *Loops[SlopeLoop[k]].Name, P->Move->DropCount, P->Move->LastDropM, P->Move->LastDropSec, P->Move->DropEdgeHoldTicks);\n")
sub(G, "\t\t\tP->ResetSlopeStats();\n\t\t\tP->Move->DropCount = 0;\n",
    "\t\t\tP->ResetSlopeStats();\n\t\t\tP->Move->DropCount = 0;\n\t\t\tP->Move->DropEdgeHoldTicks = 0;\n")
GH = r"tools\ue\cpp_src\XGear\XGearCCGameMode.h"
sub(GH, "\tint32 SlopeBridgeWas = -1;              // 2 回目（段 13）の前の xgear.CCBridge\n",
    "\tint32 SlopeBridgeWas = -1;              // 2 回目（段 13）の前の xgear.CCBridge\n"
    "\tbool bRouteArriveEnd = false;           // 🔴 C-2P: param route_arrive = end → 経路の到達 = 終点から 3m の内（無ければ前のまま = 原点から zone_r の内）\n"
    "\tint32 RigBridgeWas = -1, RigDrop0 = 0;  // 橋の経路（bridge_core）の前の xgear.CCBridge・降下の数\n")

# ---- 書き出し: param route_arrive と route bridge_core ----
E = r"tools\c2n\kit\export_ue.py"
sub(E,
    "    loops = getattr(B, \"loops\", None)\n    if not loops and spokes:\n",
    "    # 🔴 C-2P: 橋の経路 = 根元までの経路（bridge_root）+ 葉の上（周回 bridge_<A の橋> の落ちる点まで）。葉の上は経路の道具で書けない（走れる面の格子の外）\n"
    "    ex_ = {lp[\"name\"]: lp for lp in (getattr(B, \"loops_extra\", None) or [])}\n"
    "    br_root = next((r for r in B.routes if r[\"team\"] == \"A\" and r[\"name\"] == \"bridge_root\"), None)\n"
    "    for b in getattr(B, \"bridges\", None) or []:\n"
    "        lp = ex_.get(\"bridge_%s\" % b[\"name\"])\n"
    "        if b.get(\"team\") != \"A\" or br_root is None or lp is None or not lp.get(\"drops\"):\n"
    "            continue\n"
    "        kd = lp[\"drops\"][0]\n"
    "        pts_ = list(br_root[\"pts\"]) + [tuple(p) for p in lp[\"pts\"][:kd + 1]]\n"
    "        L.append(\"route | bridge_core | %s\" % \";\".join(\"%.2f,%.2f\" % (p[0], p[1]) for p in pts_))\n"
    "    if getattr(B, \"route_arrive\", None):\n"
    "        L.append(\"param | route_arrive | %s\" % B.route_arrive)\n"
    "    loops = getattr(B, \"loops\", None)\n    if not loops and spokes:\n")
D = r"tools\c2n\designer\design_c2p.py"
sub(D,
    "    B.loop_fillet_r = (12.0, 10.0, 8.0)\n",
    "    B.loop_fillet_r = (12.0, 10.0, 8.0)\n"
    "    # 🔴 実装役: 経路の到達 = 終点から 3m の内（前 = 原点から zone_r の内。自陣側サブへ・相手側サブへ・橋の根元へ の経路はコアで終わらない）\n"
    "    B.route_arrive = \"end\"\n")
print("all ok")
