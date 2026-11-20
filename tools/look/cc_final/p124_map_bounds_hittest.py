# -*- coding: utf-8 -*-
"""段 6 ③ の直しと確かめ:
   ・地図の範囲 = 盤面の歩ける範囲（WalkMin/Max = 配置ファイルの bounds）を使う（BoundsMin/Max は既定の値のまま = 盤面 B では敵の点が枠の外へ出た）。点は枠の内へ収める。
   ・被弾の向きの確かめ = xgear.CCHitTest <秒>: その秒に、人の機体へいちばん近い敵の bot から 50 をダメージの口（ApplyDamage）で当てる（台本 11 の撃破は口を通らない）。"""
import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        c = s.count(a)
        if c != 1:
            raise SystemExit("PATCH FAIL %s %d :: %r" % (name, c, a[:80]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


edit("XGearCCHUD.cpp", [
    ("		const FVector2D Bm = B->BoundsMin, BM = B->BoundsMax, Sz = BM - Bm;\n",
     "		const bool bWalk = B->WalkMin.X < B->WalkMax.X && B->WalkMin.Y < B->WalkMax.Y;   // 盤面の歩ける範囲（配置ファイルの bounds）が在ればそれ\n"
     "		const FVector2D Bm = bWalk ? B->WalkMin : B->BoundsMin, BM = bWalk ? B->WalkMax : B->BoundsMax, Sz = BM - Bm;\n"),
    ("			auto ToMap = [&](const FVector2D& P) { return FVector2D(Mx + Mw * float((P.X - Bm.X) / Sz.X), My + Mh * float(1.0 - (P.Y - Bm.Y) / Sz.Y)); };\n",
     "			auto ToMap = [&](const FVector2D& P) { return FVector2D(Mx + Mw * FMath::Clamp(float((P.X - Bm.X) / Sz.X), 0.f, 1.f), My + Mh * FMath::Clamp(float(1.0 - (P.Y - Bm.Y) / Sz.Y), 0.f, 1.f)); };   // 枠の内へ収める\n"),
])
edit("XGearCCRules.cpp", [
    ("static int32 GXGearCCTabAll = 0;\n",
     "static float GXGearCCHitTest = 0.f;\n"
     "static FAutoConsoleVariableRef CVarXGearCCHitTest(TEXT(\"xgear.CCHitTest\"), GXGearCCHitTest,\n"
     "	TEXT(\"CC 段 6 ③ の確かめ: 試合の頭から <秒> に、人の機体へいちばん近い敵の bot から 50 をダメージの口で当てる（被弾の向き）。既定 0\"));\n"
     "static int32 GXGearCCTabAll = 0;\n"),
    ("	TickSpotted();         // 🔴 段 6 ③: 地図の見えている敵\n",
     "	TickSpotted();         // 🔴 段 6 ③: 地図の見えている敵\n"
     "	if (GXGearCCHitTest > 0.f && !bHitTestDone && InPlay() && MatchT() >= GXGearCCHitTest)\n"
     "	{\n"
     "		bHitTestDone = true;\n"
     "		AXGearCCPawn* Hm = nullptr;\n"
     "		for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->IsPlayerControlled() && !P->bDead) { Hm = P; } } }\n"
     "		AXGearCCPawn* En = nullptr;\n"
     "		float Bd = 1e18f;\n"
     "		if (Hm) { for (const FHome& H : Homes) { if (AXGearCCPawn* P = H.P.Get()) { if (P->Team != Hm->Team && !P->bDead) { const float D2 = FVector::DistSquared(P->GetActorLocation(), Hm->GetActorLocation()); if (D2 < Bd) { Bd = D2; En = P; } } } } }\n"
     "		const float Dd = (Hm && En) ? ApplyDamage(Hm, 50.f, En, TEXT(\"台本 被弾の向き\")) : 0.f;\n"
     "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] t=%.2f 被弾の向きの台本: %s ← %s（%.0f m）に %.0f\"), MatchT(), Hm ? *Hm->NameTag : TEXT(\"—\"), En ? *En->NameTag : TEXT(\"—\"), FMath::Sqrt(Bd) / 100.f, Dd);\n"
     "	}\n"),
])
edit("XGearCCRules.h", [("	float SpotT = 0.f;\n", "	float SpotT = 0.f;\n	bool bHitTestDone = false;   // xgear.CCHitTest\n")])
print("ok p124")
