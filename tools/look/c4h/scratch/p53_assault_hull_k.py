# -*- coding: utf-8 -*-
"""C-4H 段 5（Ric 2026-11-18）: ① アサルトを小さくする = 役割ごとの船体の倍率（見た目と当たりの箱を一緒に・カメラのアームは倍率の前の船体 = 前のまま）
② 測る用の口 xgear.CCShipHide（自機の胴体を隠す = 同じ框の出す / 隠すの差で胴体の画素を数える）
③ 葉の道の面を床の材（xgear.CCBridgeLook ビット 8 = 18 が作る M_CCK_<盤面>_<類>_FLR へ差し替える・回る葉に付いて動く）"""
import io

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def patch(fn, pairs):
    p = ROOT + "\\" + fn
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        n = s.count(old)
        assert n == 1, "%s: %d 個 = %s" % (fn, n, old[:90])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", fn)


# ---------------------------------------------------------------- Tuning
patch("XGearCCTuning.h", [(
    """	constexpr float HullMinHalfHM = 0.30f;  // 当たりの箱の半高の下限（薄い船体でも床の継ぎ目に落ちない）
""",
    """	constexpr float HullMinHalfHM = 0.30f;  // 当たりの箱の半高の下限（薄い船体でも床の継ぎ目に落ちない）
	// 🔴 C-4H 段 5（Ric 2026-11-18「アサルトの機体が、乗っているとき画面で大きく感じる。オペレーターと同じくらいまで縮小」）:
	//   役割ごとの船体の倍率 = 最長辺 HullLongestM × これ。見た目と当たりの箱を一緒に縮める（見た目 = 判定）。
	//   🔴 カメラのアームは倍率を掛ける前の船体から決める（= アームは前のまま）。アームが船体に付いて縮むと、乗っている画面で機体が占める大きさは変わらない
	//      （実寸の箱の見積もり: ×0.8 でアームも縮めると画面の幅 1,151 → 1,139 px = 縮めた分がカメラの寄りで打ち消される）。
	//   値 = 乗っているカメラの同じ框で ASSAULT（倍率の掃引）と OPERATOR の幅・高さ・画素の面積を測って決める（REPORT_C4H_5）。xgear.CCAssaultHullK で上書き（1 = 前）。
	//   🔴 当たりが小さくなる分の強さの差は直さない（C-4 の 4 ロールの調整に入れる = Ric 2026-11-18）。
	//      SUPPORT は ASSAULT の資産を代わりに使っているが、役割の倍率は 1（自分の資産が来たときに決める）
	inline const float RoleHullK[] = { 1.00f, 1.00f, 1.00f, 1.00f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR
""")])

# ---------------------------------------------------------------- Pawn.h
patch("XGearCCPawn.h", [(
    """	float HullLenM = 3.2f, HullWidM = 2.0f, HullHgtM = 0.84f;
""",
    """	float HullLenM = 3.2f, HullWidM = 2.0f, HullHgtM = 0.84f;
	float NomHullLenM = 3.2f, NomHullWidM = 2.0f;   // 🔴 C-4H 段 5: 倍率を掛ける前の船体（カメラのアームはこれで決める = 前のまま）
	float AppliedHullK = 1.f;                        // 🔴 C-4H 段 5: いま掛かっている船体の倍率（XGearCC::RoleHullK・xgear.CCAssaultHullK）
	float HullK() const;                             // 🔴 C-4H 段 5: この役割の船体の倍率
	bool bShipHidden = false;                        // 🔴 C-4H 段 5（測る用）: xgear.CCShipHide で胴体を隠している
""")])

# ---------------------------------------------------------------- Pawn.cpp
patch("XGearCCPawn.cpp", [
    ("""	TEXT("CC C-4H: ブースト全開で画角に足す °（-1 = 既定 8 / 0 = 画角を動かさない）。カメラの揺れは無い（docs/80 §8.1）"));
""",
     """	TEXT("CC C-4H: ブースト全開で画角に足す °（-1 = 既定 8 / 0 = 画角を動かさない）。カメラの揺れは無い（docs/80 §8.1）"));
// 🔴 C-4H 段 5（Ric 2026-11-18）: ASSAULT の船体の倍率 = 乗っている画面でオペレーターと同じくらいへ縮める。見た目と当たりの箱が一緒・カメラのアームは前のまま
static float GXGearCCAssaultHullK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCAssaultHullK(TEXT("xgear.CCAssaultHullK"), GXGearCCAssaultHullK,
	TEXT("CC C-4H 段 5: ASSAULT の船体の倍率（-1 = 既定 = XGearCCTuning の RoleHullK / 1 = 縮める前）。見た目と当たりの箱が一緒に縮む・カメラのアームは倍率の前の船体から（= 前のまま）"));
// 🔴 C-4H 段 5（測る用）: 胴体を隠す = 同じ框の「出す / 隠す」の差で、胴体が画面に占める画素を数える（灯・当たり・カメラは変えない）
static int32 GXGearCCShipHide = 0;
static FAutoConsoleVariableRef CVarXGearCCShipHide(TEXT("xgear.CCShipHide"), GXGearCCShipHide,
	TEXT("CC C-4H 段 5（測る用）: 1 = 自機の胴体を隠す / 2 = 全部の機体の胴体を隠す / 0 = 既定。灯・当たり・カメラは変えない = 出す / 隠すの差 = 胴体の画素"));
"""),
    ("""void AXGearCCPawn::ApplyGear(const FString& Key, bool bQuietIfMissing)
{
""",
     """float AXGearCCPawn::HullK() const
{
	static_assert(UE_ARRAY_COUNT(RoleHullK) == UE_ARRAY_COUNT(Roles), "RoleHullK は役割の数だけ");
	const int32 R = FMath::Clamp(RoleIdx, 0, RoleCount() - 1);
	if (R == 0 && GXGearCCAssaultHullK > 0.f) { return FMath::Clamp(GXGearCCAssaultHullK, 0.3f, 2.f); }
	return RoleHullK[R];
}

void AXGearCCPawn::ApplyGear(const FString& Key, bool bQuietIfMissing)
{
	const float HK = HullK();   // 🔴 C-4H 段 5: 役割の船体の倍率（見た目と当たりの箱を一緒に）
"""),
    ("""		const float Sc = HullLongestM * M2Cm / (2.f * FMath::Max3(RX, RY, EZ));
""",
     """		const float Sc = HullLongestM * HK * M2Cm / (2.f * FMath::Max3(RX, RY, EZ));
"""),
    ("""		ExL = HullLongestM * M2Cm * 0.5f; ExW = ExL * (0.625f / 0.983f); ExH = ExL * (0.263f / 0.983f);
""",
     """		ExL = HullLongestM * HK * M2Cm * 0.5f; ExW = ExL * (0.625f / 0.983f); ExH = ExL * (0.263f / 0.983f);
"""),
    ("""	HullHgtM = 2.f * ExH / M2Cm;
	Move->HalfHeightCm = BoxH;
""",
     """	HullHgtM = 2.f * ExH / M2Cm;
	AppliedHullK = HK;
	NomHullLenM = HullLenM / FMath::Max(HK, 0.01f);   // 🔴 C-4H 段 5: カメラのアームはこの（倍率の前の）船体で決める
	NomHullWidM = HullWidM / FMath::Max(HK, 0.01f);
	Move->HalfHeightCm = BoxH;
"""),
    ("""	       TEXT("[CC-GEAR] %s 役割=%s 鍵=%s%s ｜ メッシュ=%s ｜ 機首の補正 %.0f°%s ｜ 船体 長 %.2f × 幅 %.2f × 高 %.2f m（最長辺 %.1fm へ等倍 ×%.3f）")
	       TEXT(" ｜ 当たりの箱 半 %.2f × %.2f × %.2f m ｜ 胴体の相対ヨー %.1f°（動かさない = 自転なし）"),
	       *GetName(), Roles[RoleIdx].Key, K.IsEmpty() ? TEXT("(無し)") : *K,
	       bSub ? TEXT("（🔴 この役割の資産が無い → ASSAULT の資産で代用）") : TEXT(""),
	       M ? *M->GetName() : TEXT("🔴 無い（仮の箱）"), YawFix,
	       (M && !bHaveFix) ? TEXT("（🔴 cc_gears.txt に無い = 0 と置いた）") : TEXT(""),
	       HullLenM, HullWidM, HullHgtM, HullLongestM, Scale3.X, ExL / M2Cm, ExW / M2Cm, BoxH / M2Cm,
	       BodyRelYawDeg());""",
     """	       TEXT("[CC-GEAR] %s 役割=%s 鍵=%s%s ｜ メッシュ=%s ｜ 機首の補正 %.0f°%s ｜ 船体 長 %.2f × 幅 %.2f × 高 %.2f m（最長辺 %.2fm へ等倍 ×%.3f）")
	       TEXT(" ｜ 当たりの箱 半 %.2f × %.2f × %.2f m ｜ 胴体の相対ヨー %.1f°（動かさない = 自転なし）")
	       TEXT(" ｜ 船体の倍率 ×%.3f（%s）・倍率の前 長 %.2f × 幅 %.2f m（カメラのアームはこちら）"),
	       *GetName(), Roles[RoleIdx].Key, K.IsEmpty() ? TEXT("(無し)") : *K,
	       bSub ? TEXT("（🔴 この役割の資産が無い → ASSAULT の資産で代用）") : TEXT(""),
	       M ? *M->GetName() : TEXT("🔴 無い（仮の箱）"), YawFix,
	       (M && !bHaveFix) ? TEXT("（🔴 cc_gears.txt に無い = 0 と置いた）") : TEXT(""),
	       HullLenM, HullWidM, HullHgtM, HullLongestM * HK, Scale3.X, ExL / M2Cm, ExW / M2Cm, BoxH / M2Cm,
	       BodyRelYawDeg(), HK, (RoleIdx == 0 && GXGearCCAssaultHullK > 0.f) ? TEXT("xgear.CCAssaultHullK") : TEXT("役割の表 RoleHullK"),
	       NomHullLenM, NomHullWidM);"""),
    ("""	Arm->TargetArmLength = ArmK * FMath::Max(HullWidM, 0.6f * HullLenM) * M2Cm;
""",
     """	Arm->TargetArmLength = ArmK * FMath::Max(NomHullWidM, 0.6f * NomHullLenM) * M2Cm;   // 🔴 C-4H 段 5: 倍率の前の船体 = 縮めてもアームは前のまま
"""),
    ("""		       TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)）/ 注視点の高さ %.2fm / ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d"),
		       Arm->TargetArmLength / M2Cm, ArmK, HullWidM, HullLenM, HgtM, Pitch, Fov, GXGearCCCamCollide);""",
     """		       TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm / ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f"),
		       Arm->TargetArmLength / M2Cm, ArmK, NomHullWidM, NomHullLenM, HgtM, Pitch, Fov, GXGearCCCamCollide, AppliedHullK);"""),
    ("""	if (CamCfgSeen != GXGearCCCamCfgSerial)
	{
		ApplyCameraCfg();
	}
""",
     """	if (CamCfgSeen != GXGearCCCamCfgSerial)
	{
		ApplyCameraCfg();
	}
	// 🔴 C-4H 段 5: 船体の倍率（xgear.CCAssaultHullK・役割の表）が変わった = 形と当たりの箱を置き直す（カメラのアームは倍率の前の船体 = 変わらない）
	if (!FMath::IsNearlyEqual(HullK(), AppliedHullK, 1e-4f))
	{
		ApplyGear(GearKey, true);
	}
	// 🔴 C-4H 段 5（測る用）: xgear.CCShipHide = 胴体だけ隠す（灯・当たり・カメラはそのまま）
	{
		const bool bHide = (GXGearCCShipHide == 2) || (GXGearCCShipHide == 1 && IsPlayerControlled());
		if (bHide != bShipHidden)
		{
			Body->SetVisibility(!bHide, true);
			bShipHidden = bHide;
			UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体を%s（xgear.CCShipHide %d・測る用）"), *GetName(), bHide ? TEXT("隠した") : TEXT("出した"), GXGearCCShipHide);
		}
	}
"""),
])

# ---------------------------------------------------------------- Ext（葉の道の面 = 床の材）
patch("XGearCCExt.cpp", [
    ("""#include "XGearCCTuning.h"
""",
     """#include "XGearCCTuning.h"
#include "XGearLookLB.h"
"""),
    ("""static int32 GXGearCCBridgeLook = 7;   // 🔴 C-4H 段 4: 可動橋の見えの監査の磨き（docs/81 §2-E.1 の組 B・組 W + 葉の縞を部品の座標で）""",
     """static int32 GXGearCCBridgeLook = 15;  // 🔴 C-4H 段 4: 可動橋の見えの監査の磨き（docs/81 §2-E.1 の組 B・組 W + 葉の縞を部品の座標で）+ 段 5: 葉の道の面 = 床の材（Ric 2026-11-18）"""),
    ("""	     "2 = 腕の内の端から葉の横の面へ吊りの索 / 4 = 葉の仮の形の縞を部品の座標で引く（回る葉の上を模様が滑らない）/ 7 = 全部（既定）/ 0 = 磨く前。"
	     "資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索も縞の差し替えも出さない = 組み込み前の画素は変わらない"));""",
     """	     "2 = 腕の内の端から葉の横の面へ吊りの索 / 4 = 葉の仮の形の縞を部品の座標で引く（回る葉の上を模様が滑らない）/ "
	     "8 = 葉の道の面（上を向いた面）を床の材（盤面の床 v2 = 走る面と同じ式・部品の座標で描く = 倒れた姿で周りの道とつながる・側は縞のまま・C-4H 段 5）/ "
	     "15 = 全部（既定）/ 7 = 段 4 の既定（床の材の前）/ 0 = 磨く前。"
	     "資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索も縞・床の材の差し替えも出さない = 組み込み前の画素は変わらない。床の材は xgear.LB の床 v2（ビット 16）が入っているときだけ"));"""),
    ("""		TArray<TWeakObjectPtr<UMaterialInterface>> LeafM0, LeafMLoc;     // 元の材（世界の座標の縞）/ 写し（_LOC = 部品の座標）
""",
     """		TArray<TWeakObjectPtr<UMaterialInterface>> LeafM0, LeafMLoc;     // 元の材（世界の座標の縞）/ 写し（_LOC = 部品の座標）
		TArray<TWeakObjectPtr<UMaterialInterface>> LeafMFlr;             // 🔴 C-4H 段 5: 葉の道の面 = 床の材（_FLR = 走れる類だけ・無ければ空）
		int32 LeafFlrApplied = -1;
"""),
    ("""		Br.LeafComp.Reset();
		Br.LeafM0.Reset();
		Br.LeafMLoc.Reset();
		// 葉の類の元の材""",
     """		Br.LeafComp.Reset();
		Br.LeafM0.Reset();
		Br.LeafMLoc.Reset();
		Br.LeafMFlr.Reset();
		Br.LeafFlrApplied = -1;
		// 葉の類の元の材"""),
    ("""			Br.LeafComp.Add(C);
			Br.LeafM0.Add(M0);
			Br.LeafMLoc.Add(ML);
		}""",
     """			// 🔴 C-4H 段 5: 葉の道の面 = 床の材（18 が走れる葉の類だけに作る = 葉の飾り LEAFV には無い = 空のまま）
			const FString NF = M0->GetName() + TEXT("_FLR");
			UMaterialInterface* MF = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *NF, *NF));
			Br.LeafComp.Add(C);
			Br.LeafM0.Add(M0);
			Br.LeafMLoc.Add(ML);
			Br.LeafMFlr.Add(MF);
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉の類 %s ｜ 縞の写し %s ✅ ｜ 床の材の写し %s"), *Br.Name, *Cls, *N,
			       MF ? *FString::Printf(TEXT("%s ✅"), *NF) : (Cls.EndsWith(TEXT("_LEAF")) ? TEXT("🔴 無い（18 を建て直す）= 縞のまま") : TEXT("無し（走れない類 = 作らない）")));
		}"""),
    ("""		const int32 WantLoc = ((Look & 4) && bArmVis) ? 1 : 0;
		int32 NLoc = 0;
		for (int32 i = 0; i < Br.LeafComp.Num(); ++i)
		{
			UStaticMeshComponent* C = Br.LeafComp[i].Get();
			UMaterialInterface* M0 = Br.LeafM0[i].Get();
			UMaterialInterface* ML = Br.LeafMLoc[i].Get();
			if (!C || !M0 || !ML) { continue; }
			UMaterialInterface* Cur = C->GetMaterial(0);
			if (WantLoc && Cur == M0) { C->SetMaterial(0, ML); Cur = ML; }
			else if (!WantLoc && Cur == ML) { C->SetMaterial(0, M0); Cur = M0; }
			NLoc += (Cur == ML) ? 1 : 0;
		}
		if (WantLoc != Br.LeafLocApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉の縞 = %s（部品の座標の類 %d / 差し替えられる類 %d / 葉の類 %d）"), *Br.Name,
			       WantLoc ? TEXT("部品の座標（回る葉に付いて動く）") : TEXT("世界の座標（前）"), NLoc, Br.LeafComp.Num(), Br.Leaf.Num());
			Br.LeafLocApplied = WantLoc;
		}""",
     """		const int32 WantLoc = ((Look & 4) && bArmVis) ? 1 : 0;
		// 🔴 C-4H 段 5: 葉の道の面 = 床の材（盤面の床 v2 が入っているとき = 走る面と同じ見え）
		const int32 WantFlr = ((Look & 8) && bArmVis && XGearLookLB::On(XGearLookLB::Floor)) ? 1 : 0;
		int32 NLoc = 0, NFlr = 0, NFlrCls = 0;
		for (int32 i = 0; i < Br.LeafComp.Num(); ++i)
		{
			UStaticMeshComponent* C = Br.LeafComp[i].Get();
			UMaterialInterface* M0 = Br.LeafM0[i].Get();
			UMaterialInterface* ML = Br.LeafMLoc[i].Get();
			UMaterialInterface* MF = Br.LeafMFlr.IsValidIndex(i) ? Br.LeafMFlr[i].Get() : nullptr;
			if (!C || !M0 || !ML) { continue; }
			NFlrCls += MF ? 1 : 0;
			UMaterialInterface* Cur = C->GetMaterial(0);
			if (Cur != M0 && Cur != ML && (!MF || Cur != MF)) { continue; }   // 他の切り替え（類の印・計測の材）が掛けた材は触らない
			UMaterialInterface* Want = (WantFlr && MF) ? MF : (WantLoc ? ML : M0);
			if (Cur != Want) { C->SetMaterial(0, Want); Cur = Want; }
			NLoc += (Cur == ML) ? 1 : 0;
			NFlr += (MF && Cur == MF) ? 1 : 0;
		}
		if (WantLoc != Br.LeafLocApplied || WantFlr != Br.LeafFlrApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s: 葉の縞 = %s（部品の座標の類 %d / 差し替えられる類 %d / 葉の類 %d）｜ 葉の道の面 = %s（床の材の類 %d / 写しのある類 %d）"), *Br.Name,
			       WantLoc ? TEXT("部品の座標（回る葉に付いて動く）") : TEXT("世界の座標（前）"), NLoc, Br.LeafComp.Num(), Br.Leaf.Num(),
			       WantFlr ? TEXT("床の材（上を向いた面・部品の座標）") : TEXT("縞のまま（前）"), NFlr, NFlrCls);
			Br.LeafLocApplied = WantLoc;
			Br.LeafFlrApplied = WantFlr;
		}"""),
    ("""			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の磨き xgear.CCBridgeLook %d: 腕と重り = %s・吊りの索 = %s（見えている索 %d / 腕 %d）・葉の縞 = %s・葉 %.1f° → 腕 %.1f°"),
			       *Br.Name, Look, (Look & 1) ? TEXT("葉と一緒に動く") : TEXT("倒れた姿の向きで固定"), (Look & 2) ? TEXT("出す") : TEXT("出さない"),
			       NCable, Br.Arms.Num(), (Look & 4) ? TEXT("部品の座標") : TEXT("世界の座標"), Ang, Dlt);""",
     """			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の磨き xgear.CCBridgeLook %d: 腕と重り = %s・吊りの索 = %s（見えている索 %d / 腕 %d）・葉の縞 = %s・葉の道の面 = %s・葉 %.1f° → 腕 %.1f°"),
			       *Br.Name, Look, (Look & 1) ? TEXT("葉と一緒に動く") : TEXT("倒れた姿の向きで固定"), (Look & 2) ? TEXT("出す") : TEXT("出さない"),
			       NCable, Br.Arms.Num(), (Look & 4) ? TEXT("部品の座標") : TEXT("世界の座標"), (Look & 8) ? TEXT("床の材") : TEXT("縞"), Ang, Dlt);"""),
])
print("done")
