# -*- coding: utf-8 -*-
"""C-4H 段 4（可動橋の見えの監査の磨き 2 回目）: 葉の縞が葉の上を滑る（敵対役 r1 の次点 2・批評役 C2 r1）を直す。
仮の形の材の縞は世界の座標で引いている = 回る葉の上を模様が這う。動く類（BR_*_LEAF・LEAFV = movable）に部品の座標の写し（_LOC）を 18 で作り、
C++ が xgear.CCBridgeLook のビット 4 で差し替える（資産の腕が見えている時だけ = 組み込み前 29323511 では前の材 = 画素は変わらない）。
倒れた姿（葉のアクタ = 原点・回転なし）では部品の座標 = 世界の座標 = 縞は同じ所に出る。前例 = tools/ue/13_build_king_gate_mat.py（World → Local）。
🔴 ApplyKitMaterials は見えの cvar が変わるたびに類の材を元へ配り直す = 差し替えは毎フレーム確かめる（今の材が元の縞 → 写し / 写しで目的が外れた → 元）。
   それ以外の材（類の単色・印などの計測の材）が掛かっている時は触らない。"""
import io
import os

REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
K18 = os.path.join(REPO, r"tools\ue\18_build_cc_kit.py")
EXT = os.path.join(REPO, r"tools\ue\cpp_src\XGear\XGearCCExt.cpp")


def sub(s, old, new, n=1):
    c = s.count(old)
    assert c == n, (c, old[:90])
    return s.replace(old, new)


# ---------------------------------------------------------------- 18
s = io.open(K18, encoding="utf-8").read()
s = sub(s, '''def make_placeholder_mat(name, c):
    """🔴 C-2P（Ric 2026-11-15）: 仮の形の材 = 材の表の色 + 斜めの縞（世界の座標・周期 2.4m・暗い帯 = 色 × 0.45）=「仮」と分かる印。発光なし"""
    m, path = _new_mat(name)
    base = list(c.get("base") or [0.5, 0.48, 0.55])
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)''', '''def make_placeholder_mat(name, c, local=False):
    """🔴 C-2P（Ric 2026-11-15）: 仮の形の材 = 材の表の色 + 斜めの縞（世界の座標・周期 2.4m・暗い帯 = 色 × 0.45）=「仮」と分かる印。発光なし
       🔴 C-4H 段 4: local = 部品の座標で縞を引く写し（動く葉の上を模様が滑らない）= (WorldPosition − ObjectPositionWS) を World → Local へ回す
       （前例 13_build_king_gate_mat.py）。葉のアクタが原点・回転なし（倒れた姿）なら世界の座標と同じ値"""
    m, path = _new_mat(name)
    base = list(c.get("base") or [0.5, 0.48, 0.55])
    wp = _ex(m, unreal.MaterialExpressionWorldPosition, -1400, 0)
    if local:
        op = _ex(m, unreal.MaterialExpressionObjectPositionWS, -1600, 120)
        dif = _op(m, unreal.MaterialExpressionSubtract, wp, op, -1500, 40)
        tr = _ex(m, unreal.MaterialExpressionTransform, -1450, 0)
        tr.set_editor_property("transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_WORLD)
        tr.set_editor_property("transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_LOCAL)
        if not mel.connect_material_expressions(dif, "", tr, ""):
            raise RuntimeError(f"🔴 仮の形の材（部品の座標）{name}: 変換のノードがつながらない")
        wp = tr''')
s = sub(s, '''        elif c.get("placeholder"):
            mat = make_placeholder_mat(f"M_CCK_{name}_{cls}", c)      # 🔴 C-2P: 仮の形 = 斜めの縞（「仮」と分かる印）
            rep["placeholder_mats"] = rep.get("placeholder_mats", 0) + 1''', '''        elif c.get("placeholder"):
            mat = make_placeholder_mat(f"M_CCK_{name}_{cls}", c)      # 🔴 C-2P: 仮の形 = 斜めの縞（「仮」と分かる印）
            rep["placeholder_mats"] = rep.get("placeholder_mats", 0) + 1
            if c.get("movable"):
                make_placeholder_mat(f"M_CCK_{name}_{cls}_LOC", c, local=True)   # 🔴 C-4H 段 4: 動く葉の縞を部品の座標で（C++ が xgear.CCBridgeLook 4 で差し替える）
                rep["placeholder_loc_mats"] = rep.get("placeholder_loc_mats", 0) + 1''')
io.open(K18, "w", encoding="utf-8", newline="\n").write(s)

# ---------------------------------------------------------------- C++
e = io.open(EXT, encoding="utf-8").read()
e = sub(e, '''static int32 GXGearCCBridgeLook = 3;   // 🔴 C-4H 段 4: 可動橋の見えの監査の磨き（docs/81 §2-E.1 の組 B・組 W）''',
        '''static int32 GXGearCCBridgeLook = 7;   // 🔴 C-4H 段 4: 可動橋の見えの監査の磨き（docs/81 §2-E.1 の組 B・組 W + 葉の縞を部品の座標で）''')
e = sub(e, '''	     "2 = 腕の内の端から葉の横の面へ吊りの索 / 3 = 両方（既定）/ 0 = 磨く前（腕と重りは倒れた姿の向きで固定・索なし）。"
	     "資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索を出さない"));''',
        '''	     "2 = 腕の内の端から葉の横の面へ吊りの索 / 4 = 葉の仮の形の縞を部品の座標で引く（回る葉の上を模様が滑らない）/ 7 = 全部（既定）/ 0 = 磨く前。"
	     "資産の腕が隠れているとき（xgear.CCKitAsset 29323511 = 組み込み前）は索も縞の差し替えも出さない = 組み込み前の画素は変わらない"));''')
e = sub(e, '''		TArray<FArm> Arms;                 // 🔴 C-4H 段 4
		float ArmApplied = -999.f;
		int32 ArmLookApplied = -1;''', '''		TArray<FArm> Arms;                 // 🔴 C-4H 段 4
		float ArmApplied = -999.f;
		int32 ArmLookApplied = -1;
		int32 LeafLocApplied = -1;
		TArray<TWeakObjectPtr<UStaticMeshComponent>> LeafComp;          // 葉の類の網（縞の差し替え）
		TArray<TWeakObjectPtr<UMaterialInterface>> LeafM0, LeafMLoc;     // 元の材（世界の座標の縞）/ 写し（_LOC = 部品の座標）''')
e = sub(e, '''		Br.Arms.Reset();
		Br.ArmApplied = -999.f;
		Br.ArmLookApplied = -1;''', '''		Br.Arms.Reset();
		Br.ArmApplied = -999.f;
		Br.ArmLookApplied = -1;
		Br.LeafLocApplied = -1;
		Br.LeafComp.Reset();
		Br.LeafM0.Reset();
		Br.LeafMLoc.Reset();
		// 葉の類の元の材（名前 = M_CCK_<盤面>_<類> で確かめる = 計測の材が掛かっている時に拾わない）と写し（_LOC）
		for (const TWeakObjectPtr<AActor>& LW : Br.Leaf)
		{
			AStaticMeshActor* LA = Cast<AStaticMeshActor>(LW.Get());
			UStaticMeshComponent* C = LA ? LA->GetStaticMeshComponent() : nullptr;
			UMaterialInterface* M0 = C ? C->GetMaterial(0) : nullptr;
			FString Cls;
			for (const FName& T : (LA ? LA->Tags : TArray<FName>()))
			{
				if (T.ToString().StartsWith(TEXT("CCK_CLS_"))) { Cls = T.ToString().RightChop(8); break; }
			}
			if (!M0 || Cls.IsEmpty() || !M0->GetName().EndsWith(TEXT("_") + Cls))
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 🔴 可動橋 %s: 葉の類 %s の元の材 %s が仮の形の材でない = 縞を差し替えない"), *Br.Name, *Cls, M0 ? *M0->GetName() : TEXT("無い"));
				continue;
			}
			const FString N = M0->GetName() + TEXT("_LOC");
			UMaterialInterface* ML = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N));
			if (!ML)
			{
				UE_LOG(LogTemp, Error, TEXT("[CC-EXT] 🔴 可動橋 %s: 葉の縞の写し %s が無い（18 を建て直す）= 前の材のまま"), *Br.Name, *N);
				continue;
			}
			Br.LeafComp.Add(C);
			Br.LeafM0.Add(M0);
			Br.LeafMLoc.Add(ML);
		}''')
e = sub(e, '''		if (Look != Br.ArmLookApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の磨き xgear.CCBridgeLook %d: 腕と重り = %s・吊りの索 = %s（見えている索 %d / 腕 %d）・葉 %.1f° → 腕 %.1f°"),
			       *Br.Name, Look, (Look & 1) ? TEXT("葉と一緒に動く") : TEXT("倒れた姿の向きで固定"), (Look & 2) ? TEXT("出す") : TEXT("出さない"),
			       NCable, Br.Arms.Num(), Ang, Dlt);
		}''', '''		// 葉の縞 = 部品の座標の写し（ビット 4・資産の腕が見えている時だけ）。毎フレーム確かめる（ApplyKitMaterials が元へ配り直すため）
		bool bArmVis = false;
		for (const FArm& Arm : Br.Arms)
		{
			const AActor* B0 = Arm.Beam.Num() > 0 ? Arm.Beam[0].Get() : nullptr;
			bArmVis |= (B0 && !B0->IsHidden());
		}
		const int32 WantLoc = ((Look & 4) && bArmVis) ? 1 : 0;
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
		}
		if (Look != Br.ArmLookApplied)
		{
			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 可動橋 %s の磨き xgear.CCBridgeLook %d: 腕と重り = %s・吊りの索 = %s（見えている索 %d / 腕 %d）・葉の縞 = %s・葉 %.1f° → 腕 %.1f°"),
			       *Br.Name, Look, (Look & 1) ? TEXT("葉と一緒に動く") : TEXT("倒れた姿の向きで固定"), (Look & 2) ? TEXT("出す") : TEXT("出さない"),
			       NCable, Br.Arms.Num(), (Look & 4) ? TEXT("部品の座標") : TEXT("世界の座標"), Ang, Dlt);
		}''')
io.open(EXT, "w", encoding="utf-8", newline="\n").write(e)
print("ok")
