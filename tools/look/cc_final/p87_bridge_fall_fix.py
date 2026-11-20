# -*- coding: utf-8 -*-
"""段 4 波 4 その 3 の直し（台本 16 の 1 本目で名指しした 2 つ）:
   ① 足跡の幅が 40 m と出た = 葉のアクタの箱（世界の軸に沿った箱）を軸の向きへ映していた → 斜めの長い葉で大きく出る。
      → 幅は設計の数を配置ファイルの param で配る（bridge_w 10・bridge_head_w 18・bridge_head_len 9・bridge_thick 1.6）。足跡の背骨 = 軸に垂直な水平の向き。
   ② 押す条件が「軸の点からの高さ」だった = 橋のずっと下の床に居る機体（葉が届かない）も押していた。
      → 葉の下面までの余白で決める: 倒れ切ったときの余白が 4 m 以下（= 葉が降りてくる所）で、今の余白が 10 m 以下。
   + 陰性対照の口 xgear.CCBridgeFallRule 0（足跡の決まりを全部切る = 押さない・壁を置ける）。台本 16 を書き直す（葉が降りてくる所 M0・横の対照 M1・高い橋の下の対照 M2・壁・着地点）。
   + 台本 17 = 同じ台本で M0 を人の機体にする（形 A）。"""
import io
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


# ---------------------------------------------------------------- Ext
rel = os.path.join(X, "XGearCCExt.h")
p, crlf, s = load(rel)
s = rep(s, "	float BridgeAngleDeg(int32 Index);                    // 今の角（倒れた姿 = 0）。橋が無ければ -1\n",
        "	float BridgeAngleDeg(int32 Index);                    // 今の角（倒れた姿 = 0）。橋が無ければ -1\n"
        "	// 足跡の枠: 軸の点（世界の XY・cm）・先への向き（軸に垂直・水平）・水平の長さ・幅の半分（主部）\n"
        "	bool BridgeFallFrame(int32 Index, FVector2D& OutPivot, FVector2D& OutDir, float& OutLenCm, float& OutHalfWCm);\n"
        "	// 葉の下面の高さ（世界の Z・cm）= 軸の点 → 先の直線で近似。AngleDeg < 0 = 今の角。葉が届いていない所 = 大きい数\n"
        "	float BridgeLeafZCm(int32 Index, float AlongCm, float AngleDeg);\n"
        "	int32 FallRule();                                     // xgear.CCBridgeFallRule（既定 1・0 = 足跡の決まりを切る = 陰性対照）\n"
        "	void SetFallRule(int32 V);\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCExt.cpp")
p, crlf, s = load(rel)
s = rep(s, "		float HalfWCm = -1.f;        // 葉の幅の半分（軸の向きへの広がり・葉のアクタから 1 回だけ測る）\n", "", rel)
NEW_FALL = '''namespace
{
	// 🔴 段 4 波 4: 足跡の数 = 配置ファイルの param（bridge_w・bridge_head_w・bridge_head_len・bridge_thick）。Tick が読む。無ければこの既定（盤面 B の設計の数）
	float GBrWCm = 1000.f, GBrHeadWCm = 1800.f, GBrHeadLenCm = 900.f, GBrThickCm = 160.f;
	bool GBrParamLogged = false;
	int32 GXGearCCBridgeFallRule = 1;
	FAutoConsoleVariableRef CVarXGearCCBridgeFallRule(TEXT("xgear.CCBridgeFallRule"), GXGearCCBridgeFallRule,
		TEXT("CC 可動橋が倒れてくる先の決まり（docs/89 §13.4-16・17）: 1 = 入れる（既定・下の機体を外へ押す・壁を置けない・着地点に選べない）/ 0 = 切る（陰性対照）"));
}

int32 XGearCCExt::FallRule() { return GXGearCCBridgeFallRule; }
void XGearCCExt::SetFallRule(int32 V) { GXGearCCBridgeFallRule = V; }

bool XGearCCExt::BridgeFallFrame(int32 Index, FVector2D& OutPivot, FVector2D& OutDir, float& OutLenCm, float& OutHalfWCm)
{
	if (!GBridges.IsValidIndex(Index)) { return false; }
	const FBridge& Br = GBridges[Index];
	FVector2D Ax(Br.AxisUE.X, Br.AxisUE.Y);
	if (!Ax.Normalize()) { return false; }
	FVector2D Sp(-Ax.Y, Ax.X);
	float L = float(FVector2D::DotProduct(FVector2D(Br.TipDownUE.X - Br.PivotUE.X, Br.TipDownUE.Y - Br.PivotUE.Y), Sp));
	if (L < 0.f) { Sp = -Sp; L = -L; }
	if (L < 100.f) { return false; }
	OutPivot = FVector2D(Br.PivotUE.X, Br.PivotUE.Y);
	OutDir = Sp;
	OutLenCm = L;
	OutHalfWCm = GBrWCm * 0.5f;
	return true;
}

float XGearCCExt::BridgeLeafZCm(int32 Index, float AlongCm, float AngleDeg)
{
	FVector2D Pv, Sp;
	float L = 0.f, Hw = 0.f;
	if (!BridgeFallFrame(Index, Pv, Sp, L, Hw)) { return 1.e9f; }
	const FBridge& Br = GBridges[Index];
	const float Elev0 = FMath::Atan2(float(Br.TipDownUE.Z - Br.PivotUE.Z), L);
	const float A = FMath::DegreesToRadians((AngleDeg >= 0.f) ? AngleDeg : ((Br.Angle >= 0.f) ? Br.Angle : Br.UpDeg));
	const float El = FMath::Min(Elev0 + A, FMath::DegreesToRadians(89.5f));
	const float Len3 = L / FMath::Max(FMath::Cos(Elev0), 0.01f);
	if (AlongCm > Len3 * FMath::Cos(El) + 100.f) { return 1.e9f; }   // 立ち上がった葉の影の外
	return float(Br.PivotUE.Z) + FMath::Max(AlongCm, 0.f) * FMath::Tan(El) - GBrThickCm;
}

bool XGearCCExt::InBridgeFall(const FVector2D& P, float MarginCm, int32* OutIndex, FVector2D* OutSide, float* OutAlongCm)
{
	if (GXGearCCBridgeFallRule == 0) { return false; }
	for (int32 i = 0; i < GBridges.Num(); ++i)
	{
		FVector2D A, Sp;
		float L = 0.f, Hw = 0.f;
		if (!BridgeFallFrame(i, A, Sp, L, Hw)) { continue; }
		const FVector2D Sd(-Sp.Y, Sp.X);
		const FVector2D D = P - A;
		const float U = float(FVector2D::DotProduct(D, Sp)), V = float(FVector2D::DotProduct(D, Sd));
		const float HwU = (U >= L - GBrHeadLenCm - 200.f) ? (GBrHeadWCm * 0.5f) : Hw;   // 先の頭（落とし口のまわり）は広い
		if (U >= -MarginCm && U <= L + MarginCm && FMath::Abs(V) <= HwU + MarginCm)
		{
			if (OutIndex) { *OutIndex = i; }
			if (OutSide) { *OutSide = Sd * ((V >= 0.f) ? 1.f : -1.f); }
			if (OutAlongCm) { *OutAlongCm = U; }
			return true;
		}
	}
	return false;
}
'''
s = cut(s, "bool XGearCCExt::InBridgeFall(const FVector2D& P, float MarginCm, int32* OutIndex, FVector2D* OutSide, float* OutAlongCm)\n", "	return false;\n}\n", NEW_FALL, rel)
# cut は終わりの印の手前までを替える = 残った「return false; }」を落とす
s = rep(s, NEW_FALL + "	return false;\n}\n", NEW_FALL, rel)
s = rep(s, "void XGearCCExt::Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params)\n{\n",
        "void XGearCCExt::Tick(UWorld* W, float Dt, const TMap<FString, FString>& Params)\n{\n"
        "	if (GBridges.Num() > 0 && !GBrParamLogged)\n"
        "	{\n"
        "		GBrParamLogged = true;\n"
        "		int32 NRead = 0;\n"
        "		auto Rd = [&](const TCHAR* Key, float& OutCm) { if (const FString* S = Params.Find(Key)) { const float V = FCString::Atof(**S); if (V > 0.f) { OutCm = V * 100.f; ++NRead; } } };\n"
        "		Rd(TEXT(\"bridge_w\"), GBrWCm); Rd(TEXT(\"bridge_head_w\"), GBrHeadWCm); Rd(TEXT(\"bridge_head_len\"), GBrHeadLenCm); Rd(TEXT(\"bridge_thick\"), GBrThickCm);\n"
        "		FVector2D Pv, Sp;\n"
        "		float L = 0.f, Hw = 0.f;\n"
        "		if (BridgeFallFrame(0, Pv, Sp, L, Hw))\n"
        "		{\n"
        "			UE_LOG(LogTemp, Warning, TEXT(\"[CC-EXT] 橋が倒れてくる先（足跡）= 軸の点から水平 %.1f m・幅 %.1f m（先の頭 %.1f m × %.1f m）・葉の厚み %.1f m ｜ 配置ファイルから読んだ数 %d / 4 ｜ 決まり xgear.CCBridgeFallRule = %d\"),\n"
        "			       L / 100.f, GBrWCm / 100.f, GBrHeadWCm / 100.f, GBrHeadLenCm / 100.f, GBrThickCm / 100.f, NRead, GXGearCCBridgeFallRule);\n"
        "		}\n"
        "	}\n", rel)
s = rep(s, "	GBridges.Reset();\n", "	GBridges.Reset();\n	GBrParamLogged = false;\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 定数
rel = os.path.join(X, "XGearCCTuning.h")
p, crlf, s = load(rel)
s = rep(s, "		constexpr float BridgePushUpFrac = 0.45f, BridgePushLeafM = 10.f, BridgePushMps = 14.f, BridgePushSec = 0.5f;   // 立ち具合がこれより下・葉がその機体の上 10 m より低い → 横へ 3.5 m ずつ\n",
        "		constexpr float BridgePushEndM = 4.f, BridgePushLeafM = 10.f, BridgePushMps = 14.f, BridgePushSec = 0.5f;   // 倒れ切った葉までの余白が 4 m 以下の所で、今の余白が 10 m 以下 → 横へ 3.5 m ずつ\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 規則
rel = os.path.join(X, "XGearCCRules.h")
p, crlf, s = load(rel)
s = rep(s, "	int32 BridgePushes = 0;      // 証人\n", "	int32 BridgePushes = 0;      // 証人\n	TWeakObjectPtr<class AXGearCCPawn> TestBr[3];   // 台本 16・17: M0（葉が降りてくる所）・M1（横の対照）・M2（高い橋の下の対照）\n	FVector TestBrAt[3] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };\n", rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join(X, "XGearCCSkills.cpp")
p, crlf, s = load(rel)
NEW_PUSH = '''void UXGearCCRules::TickBridgePush()
{
	// 🔴 docs/89 §13.4-17: 倒れてくる橋の下に居た機体は外へ押し出される・無傷。倒れている途中だけ（立っている・倒れ切った橋は押さない）
	//    押すのは「葉が降りてくる所」= 倒れ切った葉の下面までの余白が BridgePushEndM 以下の所だけ（高い橋のずっと下の床は、葉が届かない = 押さない）
	if (!GS || GS->BridgeFallTime < 0.f) { return; }
	UWorld* W = GetWorld();
	for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
	{
		AXGearCCPawn* P = *It;
		if (P->bDead || !P->Move || P->Move->bFlying || P->Move->ExtT > 0.f) { continue; }
		const FVector L = P->GetActorLocation();
		int32 Bi = -1;
		FVector2D Side = FVector2D::ZeroVector;
		float Along = 0.f;
		if (!XGearCCExt::InBridgeFall(FVector2D(L.X, L.Y), P->Move->PushRCm, &Bi, &Side, &Along)) { continue; }
		const float Up = XGearCCExt::BridgeUpFrac(Bi);
		if (Up <= 0.002f || Up >= 0.999f) { continue; }
		const float ClrEnd = XGearCCExt::BridgeLeafZCm(Bi, Along, 0.f) - float(L.Z);
		const float ClrNow = XGearCCExt::BridgeLeafZCm(Bi, Along, -1.f) - float(L.Z);
		if (ClrEnd > Skill::BridgePushEndM * 100.f || ClrNow > Skill::BridgePushLeafM * 100.f) { continue; }
		P->Move->AddPush(Side, Skill::BridgePushMps * 100.f, Skill::BridgePushSec);
		++BridgePushes;
		UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 倒れてくる橋の下の %s を外へ押した（橋 %d・立ち具合 %.2f・葉までの余白 今 %.1f m / 倒れ切ると %.1f m）"), MatchT(), *P->GetName(), Bi, Up, ClrNow / 100.f, ClrEnd / 100.f);
	}
}

'''
s = cut(s, "void UXGearCCRules::TickBridgePush()\n", "void UXGearCCRules::EnsureTeamStates()\n", NEW_PUSH, rel)
NEW_SCRIPT = '''	// ---- 試し（台本 16・17 = 倒れる橋。xgear.CCEndgameSec 10 と一緒に）: 3 秒 = 橋 0 の背骨の上を歩いて、葉が降りてくる所（M0）・その横（M1 = 対照）・高い橋の下（M2 = 対照）へ置く ----
	//      台本 17 = M0 を人の機体にする（形 A = 押されたクライアントの戻し）
	if ((RuleTestMode() == 16 || RuleTestMode() == 17) && InPlay() && XGearCCExt::NumBridges() > 0)
	{
		TArray<AXGearCCPawn*> Np;
		AXGearCCPawn* Hu = nullptr;
		for (TActorIterator<AXGearCCPawn> It(W); It; ++It)
		{
			if (It->bIsDecoy || !It->Move) { continue; }
			if (It->IsPlayerControlled()) { if (!Hu) { Hu = *It; } }
			else { Np.Add(*It); }
		}
		Np.Sort([](const AXGearCCPawn& A, const AXGearCCPawn& B) { return A.GetName() < B.GetName(); });
		FVector2D Pv, Sp;
		float Len = 0.f, Hw = 0.f;
		const bool bFrame = XGearCCExt::BridgeFallFrame(0, Pv, Sp, Len, Hw);
		const FVector2D Sd(-Sp.Y, Sp.X);
		auto Pt = [&](float U, float V) { return Pv + Sp * U + Sd * V; };
		auto InFoot = [&](const FVector& L, float& OutU) { const FVector2D D = FVector2D(L.X, L.Y) - Pv; OutU = float(FVector2D::DotProduct(D, Sp)); return OutU >= 0.f && OutU <= Len && FMath::Abs(float(FVector2D::DotProduct(D, Sd))) <= Hw; };
		AXGearCCPawn* M0c = (RuleTestMode() == 17) ? Hu : (Np.Num() > 0 ? Np[0] : nullptr);
		if (SkillTestPh != 316 && GS->Elapsed() >= 3.f && bFrame && M0c && Np.Num() >= 3)
		{
			SkillTestPh = 316;
			AXGearCCPawn* M1 = Np[1];
			AXGearCCPawn* M2 = Np[2];
			// 置く = 倒れ切った葉の下面の 2 m 上から床を探す（= 橋の下の一番上の床）。床が在れば true
			auto PutL = [&](AXGearCCPawn* P, const FVector2D& Wc, float U) -> bool
			{
				P->PlaceAtLevel(FVector2D(Wc.X / 100.f, -Wc.Y / 100.f), 0.f, XGearCCExt::BridgeLeafZCm(0, U, 0.f) / 100.f - 1.f);
				float Zf = 0.f;
				const FVector L = P->GetActorLocation();
				return P->Move->FlyFloorBelow(L, 0.f, Zf) && FMath::Abs(float(L.Z) - Zf) < 400.f;
			};
			float U0 = -1.f, C0 = 0.f, U2 = -1.f, C2 = 0.f;
			FString Scan;
			for (float U = 600.f; U < Len - 200.f; U += 200.f)
			{
				const bool bF = PutL(M2, Pt(U, 0.f), U);
				const float C = XGearCCExt::BridgeLeafZCm(0, U, 0.f) - float(M2->GetActorLocation().Z);
				if (FMath::Fmod(U - 600.f, 2000.f) < 1.f) { Scan += bF ? FString::Printf(TEXT(" %.0f:%.1f"), U / 100.f, C / 100.f) : FString::Printf(TEXT(" %.0f:-"), U / 100.f); }
				if (bF && U0 < 0.f && C >= -100.f && C <= 300.f) { U0 = U; C0 = C; }
				if (bF && U2 < 0.f && C >= 700.f && C <= 4000.f) { U2 = U; C2 = C; }
			}
			bool bM0 = false, bM1 = false, bM2 = false;
			if (U0 >= 0.f) { bM0 = PutL(M0c, Pt(U0, 0.f), U0); bM1 = PutL(M1, Pt(U0, Hw + 900.f), U0); }
			if (U2 >= 0.f) { bM2 = PutL(M2, Pt(U2, 0.f), U2); }
			else { PutL(M2, Pt(FMath::Max(U0, 600.f), -(Hw + 900.f)), FMath::Max(U0, 600.f)); }
			TestBr[0] = M0c; TestBr[1] = M1; TestBr[2] = M2;
			for (int32 i = 0; i < 3; ++i) { TestBrAt[i] = TestBr[i]->GetActorLocation(); }
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16: 橋 0 の背骨の上の床（軸からの m:倒れ切った葉までの余白 m）=%s ｜ M0 = %s（床 %d・軸から %.0f m・余白 %.1f m）・M1 = %s（横 %.0f m・床 %d）・M2 = %s（床 %d・軸から %.0f m・余白 %.1f m）"),
			       MatchT(), *Scan, *M0c->GetName(), bM0 ? 1 : 0, U0 / 100.f, C0 / 100.f, *M1->GetName(), (Hw + 900.f) / 100.f, bM1 ? 1 : 0, *M2->GetName(), bM2 ? 1 : 0, U2 / 100.f, C2 / 100.f);
			if (bM0)
			{
				// 壁と着地点 = 同じ姿勢で、決まりを入れた読みと切った読みを並べる（同じランの中の A / B）
				const int32 Old = XGearCCExt::FallRule();
				const float YawSp = FMath::RadiansToDegrees(FMath::Atan2(Sp.Y, Sp.X));
				auto Try = [&](AXGearCCPawn* P, float Yaw, bool bVert, int32 Rule, int32& OutN) -> bool
				{
					XGearCCExt::SetFallRule(Rule);
					FVector C; float Y2 = 0.f; uint8 Mk = 0;
					const bool b = AXGearCCWall::FindPlace(W, P, Yaw, -25.f, bVert, C, Y2, Mk);
					OutN = b ? int32(FMath::CountBits(uint64(Mk))) : 0;
					XGearCCExt::SetFallRule(Old);
					return b;
				};
				int32 nOn = 0, nOff = 0;
				bool bOnIn = false, bOffIn = false;
				for (int32 k = 0; k < 2 && !bOffIn; ++k)
				{
					bOnIn = Try(M0c, YawSp + 180.f * k, false, Old, nOn);
					bOffIn = Try(M0c, YawSp + 180.f * k, false, 0, nOff);
				}
				// 足跡の縁（中心は外・節の一部が内）: M1 を縁の 2 m 外へ置いて、背骨の向きと、その直角の 2 通り
				PutL(M1, Pt(U0, Hw + 200.f), U0);
				int32 eOn[2] = { 0, 0 }, eOff[2] = { 0, 0 };
				for (int32 k = 0; k < 2; ++k) { Try(M1, YawSp, k == 1, Old, eOn[k]); Try(M1, YawSp, k == 1, 0, eOff[k]); }
				PutL(M1, Pt(U0, Hw + 900.f), U0);
				TestBrAt[1] = M1->GetActorLocation();
				int32 oOn = 0, oOff = 0;
				const bool bOutOn = Try(M1, YawSp, false, Old, oOn);
				Try(M1, YawSp, false, 0, oOff);
				const FVector L0 = M0c->GetActorLocation();
				const bool bLandOn = M0c->Move->FlyPointAllowed(FVector2D(L0.X, L0.Y));
				XGearCCExt::SetFallRule(0);
				const bool bLandOff = M0c->Move->FlyPointAllowed(FVector2D(L0.X, L0.Y));
				XGearCCExt::SetFallRule(Old);
				UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 台本 16 の壁: 足跡の中 = 置ける %d（決まりを切ると %d・節 %d）｜ 足跡の縁 = 節 %d と %d（切ると %d と %d）｜ 足跡の外 = 置ける %d・節 %d（切ると %d）｜ 着地点に選べる %d（切ると %d）｜ 決まり %d"),
				       MatchT(), bOnIn ? 1 : 0, bOffIn ? 1 : 0, nOff, eOn[0], eOn[1], eOff[0], eOff[1], bOutOn ? 1 : 0, oOn, oOff, bLandOn ? 1 : 0, bLandOff ? 1 : 0, Old);
			}
		}
		const int32 Slot = FMath::FloorToInt(GS->Elapsed());
		if (SkillTestPh == 316 && Slot != TestSlot && GS->Elapsed() >= 4.f && TestBr[0].IsValid() && TestBr[1].IsValid() && TestBr[2].IsValid())
		{
			TestSlot = Slot;
			const FVector L0 = TestBr[0]->GetActorLocation(), L1 = TestBr[1]->GetActorLocation(), L2 = TestBr[2]->GetActorLocation();
			float Ua = 0.f, Ub = 0.f;
			const bool bIn0 = InFoot(L0, Ua), bIn2 = InFoot(L2, Ub);
			UE_LOG(LogTemp, Warning, TEXT("[CC-SKILL] t=%.2f 橋: 立ち具合 %.3f ｜ M0 足跡の内 %d・動いた %.2f m・HP %.0f / %.0f・落下中 %d・葉までの余白 %.1f m ｜ M1 動いた %.2f m ｜ M2 足跡の内 %d・動いた %.2f m・葉までの余白 %.1f m ｜ 押した %d 回"),
			       MatchT(), XGearCCExt::BridgeUpFrac(0), bIn0 ? 1 : 0, float(FVector::Dist2D(L0, TestBrAt[0])) / 100.f, TestBr[0]->HP, TestBr[0]->MaxHP, TestBr[0]->Move->bDropping ? 1 : 0,
			       bIn0 ? FMath::Min((XGearCCExt::BridgeLeafZCm(0, Ua, -1.f) - float(L0.Z)) / 100.f, 999.f) : 999.f, float(FVector::Dist2D(L1, TestBrAt[1])) / 100.f,
			       bIn2 ? 1 : 0, float(FVector::Dist2D(L2, TestBrAt[2])) / 100.f, bIn2 ? FMath::Min((XGearCCExt::BridgeLeafZCm(0, Ub, -1.f) - float(L2.Z)) / 100.f, 999.f) : 999.f, BridgePushes);
		}
	}
'''
s = cut(s, "	// ---- 試し（台本 16 = 倒れる橋。", "	// ---- 2. 機体ごとのスキル ----\n", NEW_SCRIPT, rel)
if "#include \"XGearCCWall.h\"" not in s:
    s = rep(s, "#include \"XGearCCExt.h\"\n", "#include \"XGearCCExt.h\"\n#include \"XGearCCWall.h\"\n", rel)
save(p, crlf, s)
print("ok", rel)

# ---------------------------------------------------------------- 配置ファイル（書く道具 + 今のファイル = 同じ行）
rel = os.path.join("tools", "c2n", "kit", "export_ue.py")
p, crlf, s = load(rel)
s = rep(s, '         "param | bridge_default | %s" % getattr(B, "bridge_default", "up")]\n',
        '         "param | bridge_default | %s" % getattr(B, "bridge_default", "up")]\n'
        '    if br:\n'
        '        # 🔴 完成フェーズ 段 4 波 4: 橋が倒れてくる先（足跡）の数（XGearCCExt::InBridgeFall が読む = 壁を置けない・下の機体を外へ押す）\n'
        '        hd = br[0].get("head") or {}\n'
        '        L += ["# 橋が倒れてくる先（足跡）= 葉の幅・先の頭の幅と長さ・葉の厚み（m）",\n'
        '              "param | bridge_w | %.1f" % float(br[0].get("width", 10.0)),\n'
        '              "param | bridge_head_w | %.1f" % float(hd.get("tangent", 18.0)),\n'
        '              "param | bridge_head_len | %.1f" % (float(hd.get("r1", 29.0)) - float(hd.get("r0", 20.0))),\n'
        '              "param | bridge_thick | %.1f" % float(br[0].get("thick", 1.6))]\n', rel)
save(p, crlf, s)
print("ok", rel)

rel = os.path.join("data", "cc_halo_b.txt")
p, crlf, s = load(rel)
s = rep(s, "param | bridge_default | up\n",
        "param | bridge_default | up\n"
        "# 橋が倒れてくる先（足跡）= 葉の幅・先の頭の幅と長さ・葉の厚み（m）\n"
        "param | bridge_w | 10.0\n"
        "param | bridge_head_w | 18.0\n"
        "param | bridge_head_len | 9.0\n"
        "param | bridge_thick | 1.6\n", rel)
save(p, crlf, s)
print("ok", rel)
print("ok p87")
