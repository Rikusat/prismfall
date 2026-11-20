# -*- coding: utf-8 -*-
"""段 6 の bot に依らない部分 ④-b: 倒れる橋の警告（Ric の追記 17 項の 17 = docs/89 §13.4-17「倒れる前に警告（4:40 の予告 + 倒れてくる先の床の印）」）
   + 中央上の知らせの行（docs/89 §7.2 = 2.5 秒: コアを取った / 取られた・サブ拠点・終盤の予告・橋が倒れる・あと 100 P・延長）。
   ① 知らせの行（HUD）: 配られた試合の状態の変わり目を手元で拾って 2.5 秒ずつ順に出す。機械の読み = [CC-EVENT] の行（手元のログ）
   ② 床の印（見えの器）: 終盤の 20 秒前（4:40）から、橋が倒れ切るまで、倒れてくる先の外形（盤面の表 = 葉の幅 + 先の頭）を床に沿って琥珀の線で描く。
      外形の点 = 4 m ごとに下へ線を引いて、動かない床の面に置く（立った葉・倒れる葉は動く部品 = 飛ばす）。出した時に 1 回 [CC-EVENT] の行
   🔴 見やすさ（大きさ・色・並び）は決めない = 段 6 の残り（Fable）。色は今の警告の色（麻痺の線と同じ琥珀）"""
import os
import re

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


# ================================================================ XGearCCExt（外形）
rel = os.path.join(X, "XGearCCExt.h")
p, crlf, s = load(rel)
s = rep(s, "	float BridgeLeafZCm(int32 Index, float AlongCm, float AngleDeg);\n",
        "	float BridgeLeafZCm(int32 Index, float AlongCm, float AngleDeg);\n"
        "	// 🔴 段 6（17 項の 17）: 倒れてくる先の外形（世界の XY・cm・時計回りの 8 点 = 葉の幅 + 先の頭）。InBridgeFall と同じ数\n"
        "	bool BridgeFallOutline(int32 Index, TArray<FVector2D>& OutPoly);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCExt.cpp")
p, crlf, s = load(rel)
s = rep(s, "bool XGearCCExt::BridgeBlocksWall(const FVector& FloorPt, float WallHCm)\n",
        "bool XGearCCExt::BridgeFallOutline(int32 Index, TArray<FVector2D>& OutPoly)\n"
        "{\n"
        "	OutPoly.Reset();\n"
        "	FVector2D A, Sp;\n"
        "	float L = 0.f, Hw = 0.f;\n"
        "	if (!BridgeFallFrame(Index, A, Sp, L, Hw)) { return false; }\n"
        "	const FVector2D Sd(-Sp.Y, Sp.X);\n"
        "	const float Uh = FMath::Max(0.f, L - GBrHeadLenCm - 200.f), Hh = GBrHeadWCm * 0.5f;   // 先の頭（InBridgeFall と同じ境）\n"
        "	auto P = [&](float U, float V) { OutPoly.Add(A + Sp * U + Sd * V); };\n"
        "	P(0.f, -Hw); P(Uh, -Hw); P(Uh, -Hh); P(L, -Hh); P(L, Hh); P(Uh, Hh); P(Uh, Hw); P(0.f, Hw);\n"
        "	return true;\n"
        "}\n"
        "\n"
        "bool XGearCCExt::BridgeBlocksWall(const FVector& FloorPt, float WallHCm)\n", rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ 見えの器（床の印）
rel = os.path.join(X, "XGearCCCombatView.h")
p, crlf, s = load(rel)
s = rep(s, "	bool bHadGeom = false;\n};\n",
        "	bool bHadGeom = false;\n"
        "	TArray<TArray<FVector>> BridgeMarkPts;   // 🔴 段 6（17 項の 17）: 倒れてくる先の床の印の点（橋ごと・1 回だけ作る）\n"
        "	bool bBridgeMarkBuilt = false, bBridgeMarkLogged = false;\n"
        "};\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCCombatView.cpp")
p, crlf, s = load(rel)
s = rep(s, "#include \"XGearCCTuning.h\"\n", "#include \"XGearCCTuning.h\"\n#include \"XGearCCExt.h\"   // 🔴 段 6: 倒れてくる先の外形\n", rel)
s = rep(s, "	if (GSv && GSv->Fields.Num() > 0) { bSkillGeom = true; }\n",
        "	if (GSv && GSv->Fields.Num() > 0) { bSkillGeom = true; }\n"
        "	// 🔴 段 6（17 項の 17）: 倒れる橋の床の印 = 終盤の 20 秒前（4:40）から、橋が倒れ切るまで\n"
        "	bool bBridgeMark = false;\n"
        "	if (GSv && GSv->MatchStartTime >= 0.f && XGearCCExt::NumBridges() > 0 && XGearCCExt::FallRule() != 0 && GSv->Phase != EXGearCCPhase::Ended)\n"
        "	{\n"
        "		const float El = GSv->Elapsed();\n"
        "		bool bAnyUp = false;\n"
        "		for (int32 b = 0; b < XGearCCExt::NumBridges(); ++b) { if (XGearCCExt::BridgeUpFrac(b) > 0.01f) { bAnyUp = true; } }\n"
        "		bBridgeMark = (El >= GSv->EndgameAtSec - 20.f) && bAnyUp;\n"
        "		if (bBridgeMark) { bSkillGeom = true; }\n"
        "	}\n", rel)
MARK = r'''	// 🔴 段 6（17 項の 17）: 倒れる橋の床の印（倒れてくる先の外形を床に沿って = 4 m ごとに下へ線を引き、動かない床の面に置く）
	if (bBridgeMark)
	{
		if (!bBridgeMarkBuilt)
		{
			bBridgeMarkBuilt = true;
			BridgeMarkPts.Reset();
			FCollisionObjectQueryParams Ob;
			Ob.AddObjectTypesToQuery(ECC_WorldStatic);
			FCollisionQueryParams Qb(SCENE_QUERY_STAT(XGearCCBridgeMark), false);
			int32 NPt = 0, NMiss = 0;
			for (int32 b = 0; b < XGearCCExt::NumBridges(); ++b)
			{
				TArray<FVector2D> Poly;
				TArray<FVector> Pts;
				FVector2D Pv0, Sp0;
				float L0 = 0.f, Hw0 = 0.f;
				if (!XGearCCExt::BridgeFallOutline(b, Poly) || !XGearCCExt::BridgeFallFrame(b, Pv0, Sp0, L0, Hw0)) { BridgeMarkPts.Add(Pts); continue; }
				const float Zt = XGearCCExt::BridgeLeafZCm(b, 0.f, 0.f) + 3000.f;   // 倒れ切った葉の高さ + 30 m から下へ
				for (int32 k = 0; k < Poly.Num(); ++k)
				{
					const FVector2D Pa = Poly[k], Pb = Poly[(k + 1) % Poly.Num()];
					const int32 Ns = FMath::Max(1, FMath::CeilToInt(float(FVector2D::Distance(Pa, Pb)) / 400.f));
					for (int32 j = 0; j < Ns; ++j)
					{
						const FVector2D Q = FMath::Lerp(Pa, Pb, float(j) / float(Ns));
						TArray<FHitResult> Hs;
						W->LineTraceMultiByObjectType(Hs, FVector(Q.X, Q.Y, Zt), FVector(Q.X, Q.Y, Zt - 12000.f), Ob, Qb);
						bool bGot = false;
						for (const FHitResult& Hb : Hs)
						{
							if (Hb.GetComponent() && Hb.GetComponent()->Mobility == EComponentMobility::Movable) { continue; }   // 立った葉・倒れる葉は飛ばす
							Pts.Add(Hb.ImpactPoint + FVector(0.f, 0.f, 15.f));
							bGot = true;
							break;
						}
						if (bGot) { ++NPt; } else { ++NMiss; Pts.Add(FVector(Q.X, Q.Y, -1.e7f)); }   // 床が無い（空洞）= 線を切る印
					}
				}
				BridgeMarkPts.Add(Pts);
			}
			UE_LOG(LogTemp, Warning, TEXT("[CC-EVENT] 倒れる橋の床の印を作った（橋 %d・床の点 %d・床の無い点 %d）"), BridgeMarkPts.Num(), NPt, NMiss);
		}
		if (!bBridgeMarkLogged && GSv)
		{
			bBridgeMarkLogged = true;
			UE_LOG(LogTemp, Warning, TEXT("[CC-EVENT] t=%.2f 倒れる橋の床の印を出した（終盤まで %.1f 秒）"), GSv->Elapsed(), GSv->EndgameAtSec - GSv->Elapsed());
		}
		const FLinearColor Cm = FLinearColor(1.f, 0.72f, 0.25f, 1.f) * 7.f;   // 警告の色（麻痺の線と同じ琥珀）
		for (const TArray<FVector>& Pts : BridgeMarkPts)
		{
			for (int32 k = 0; k < Pts.Num(); ++k)
			{
				const FVector Pa = Pts[k], Pb = Pts[(k + 1) % Pts.Num()];
				if (Pa.Z < -1.e6f || Pb.Z < -1.e6f || FMath::Abs(Pa.Z - Pb.Z) > 300.f) { continue; }   // 床が無い・段がある所は線を引かない
				const FVector Sd = FVector::CrossProduct((Pb - Pa).GetSafeNormal(), FVector::UpVector).GetSafeNormal() * 18.f;
				Quad(Pa, Pb, Sd, Cm, Cm);
			}
		}
	}
	// 🔴 段 4 波 3: 着地の予定（味方だけに届く器）= 床の輪 + 機体からの線
'''
s = rep(s, "	// 🔴 段 4 波 3: 着地の予定（味方だけに届く器）= 床の輪 + 機体からの線\n", MARK, rel)
save(p, crlf, s)
print("ok", rel)

# ================================================================ HUD（知らせの行）
rel = os.path.join(X, "XGearCCHUD.h")
p, crlf, s = load(rel)
s = rep(s, "public:\n	virtual void DrawHUD() override;\n};\n",
        "public:\n	virtual void DrawHUD() override;\n"
        "private:\n"
        "	// 🔴 段 6（docs/89 §7.2）: 中央上の知らせの行（2.5 秒ずつ順に）。配られた試合の状態の変わり目を手元で拾う\n"
        "	TArray<TPair<FString, float>> EventQ;\n"
        "	int8 SeenCoreOwner = -2, SeenSub[2] = { -2, -2 };\n"
        "	uint8 SeenPhase = 255;\n"
        "	bool bSeenBridgeWarn = false, bSeenBridge = false, bSeen100[2] = { false, false };\n"
        "};\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCHUD.cpp")
p, crlf, s = load(rel)
EV = r'''			// ---- 🔴 段 6（docs/89 §7.2・17 項の 17）: 中央上の知らせの行（2.5 秒ずつ順に）= 変わり目を手元で拾う。機械の読み = [CC-EVENT] ----
			{
				auto Push = [&](const FString& Sx)
				{
					EventQ.Add(TPair<FString, float>(Sx, 2.5f));
					UE_LOG(LogTemp, Warning, TEXT("[CC-EVENT] t=%.2f %s"), GSm->Elapsed(), *Sx);
				};
				if (GSm->MatchStartTime >= 0.f)
				{
					if (SeenCoreOwner != -2 && GSm->CoreOwner != SeenCoreOwner)
					{
						Push(GSm->CoreOwner < 0 ? FString(TEXT("コアが中立に戻った")) : (GSm->CoreOwner == Mine ? FString(TEXT("コアを取った")) : FString(TEXT("コアを取られた"))));
					}
					SeenCoreOwner = GSm->CoreOwner;
					const int8 SubNow[2] = { GSm->SubOwner0, GSm->SubOwner1 };
					for (int32 k = 0; k < 2; ++k)
					{
						if (SeenSub[k] != -2 && SubNow[k] != SeenSub[k] && SubNow[k] >= 0)
						{
							Push(FString::Printf(TEXT("サブ拠点 %d を%s"), k + 1, SubNow[k] == Mine ? TEXT("取った") : TEXT("取られた")));
						}
						SeenSub[k] = SubNow[k];
					}
					if (!bSeenBridgeWarn && GSm->Elapsed() >= GSm->EndgameAtSec - 20.f && GSm->Elapsed() < GSm->EndgameAtSec && GSm->Phase != EXGearCCPhase::Ended)
					{
						bSeenBridgeWarn = true;
						Push(TEXT("終盤まで 20 秒 — 可動橋が倒れる（床の印の内から離れて）"));
					}
					if (SeenPhase != 255 && uint8(GSm->Phase) != SeenPhase)
					{
						if (GSm->Phase == EXGearCCPhase::Endgame) { Push(TEXT("終盤 — 橋 → 落とし口 → コアの内部へ降りられる")); }
						if (GSm->Phase == EXGearCCPhase::Overtime) { Push(TEXT("延長")); }
					}
					SeenPhase = uint8(GSm->Phase);
					if (!bSeenBridge && GSm->BridgeFallTime >= 0.f)
					{
						bSeenBridge = true;
						Push(TEXT("可動橋が倒れる — 下に居ると外へ押し出される"));
					}
					for (int32 t = 0; t < 2; ++t)
					{
						if (!bSeen100[t] && GSm->TargetScore > 100.f && GSm->Score(t) >= GSm->TargetScore - 100.f)
						{
							bSeen100[t] = true;
							Push(t == Mine ? FString(TEXT("味方 あと 100 P")) : FString(TEXT("相手 あと 100 P")));
						}
					}
				}
				if (EventQ.Num() > 0)
				{
					EventQ[0].Value -= GetWorld()->GetDeltaSeconds();
					if (EventQ[0].Value <= 0.f) { EventQ.RemoveAt(0); }
					else { Mid(0.09f, EventQ[0].Key, FLinearColor(1.f, 0.92f, 0.6f, FMath::Clamp(EventQ[0].Value / 0.4f, 0.f, 1.f))); }
				}
			}
'''
s = rep(s, "			Mid(0.055f, CoreS, GSm->bCoreContested ? FLinearColor(1.f, 0.85f, 0.3f) : FLinearColor(0.85f, 0.9f, 1.f));\n",
        "			Mid(0.055f, CoreS, GSm->bCoreContested ? FLinearColor(1.f, 0.85f, 0.3f) : FLinearColor(0.85f, 0.9f, 1.f));\n" + EV, rel)
save(p, crlf, s)
print("ok", rel)
print("ok p100")
