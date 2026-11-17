# -*- coding: utf-8 -*-
"""C-4H 段 5（測る用）: xgear.CCShipHide 3 = 自機の胴体を真っ黒の光らない材（エンジンの /Engine/EngineDebugMaterials/BlackUnlitMaterial）で描く。
sweep_b41 で分かった事: 出す / 隠すの差だけでは、背景と色の近い胴体の部分が差に入らない（OPERATOR の高さがしきい値 12 で 320 px・24 で 158 px）
= 形が框としきい値で揺れる。明るい盤面の上の真っ黒の形 = 差が大きく、輪郭がしきい値に依らない。灯・当たり・カメラは変えない。
切ると胴体の材の上書きを消す（EmptyOverrideMaterials = 資産の材へ戻る。CC の胴体は材を上書きしていない = 戻す物は無い）。"""
import io

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def patch(fn, pairs):
    p = ROOT + "\\" + fn
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        assert s.count(old) == 1, "%s: %s" % (fn, old[:90])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", fn)


patch("XGearCCPawn.h", [(
    """	bool bShipHidden = false;                        // 🔴 C-4H 段 5（測る用）: xgear.CCShipHide で胴体を隠している
""",
    """	bool bShipHidden = false;                        // 🔴 C-4H 段 5（測る用）: xgear.CCShipHide で胴体を隠している
	bool bShipBlack = false;                         // 🔴 C-4H 段 5（測る用）: xgear.CCShipHide 3 = 胴体を真っ黒の光らない材で描いている
""")])
patch("XGearCCPawn.cpp", [
    ("""	TEXT("CC C-4H 段 5（測る用）: 1 = 自機の胴体を隠す / 2 = 全部の機体の胴体を隠す / 0 = 既定。灯・当たり・カメラは変えない = 出す / 隠すの差 = 胴体の画素"));""",
     """	TEXT("CC C-4H 段 5（測る用）: 1 = 自機の胴体を隠す / 2 = 全部の機体の胴体を隠す / 3 = 自機の胴体を真っ黒の光らない材で描く（形を切り出す）/ 0 = 既定。灯・当たり・カメラは変えない = 出す / 隠すの差 = 胴体の画素"));"""),
    ("""		if (bHide != bShipHidden)
		{
			Body->SetVisibility(!bHide, true);
			bShipHidden = bHide;
			UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体を%s（xgear.CCShipHide %d・測る用）"), *GetName(), bHide ? TEXT("隠した") : TEXT("出した"), GXGearCCShipHide);
		}
	}""",
     """		if (bHide != bShipHidden)
		{
			Body->SetVisibility(!bHide, true);
			bShipHidden = bHide;
			UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体を%s（xgear.CCShipHide %d・測る用）"), *GetName(), bHide ? TEXT("隠した") : TEXT("出した"), GXGearCCShipHide);
		}
		// 3 = 真っ黒の光らない材（毎フレーム確かめる = 役割・倍率の置き直しで形が替わっても全部の枠を黒に）
		const bool bBlack = (GXGearCCShipHide == 3) && IsPlayerControlled();
		if (bBlack)
		{
			static TWeakObjectPtr<UMaterialInterface> GBlack;
			if (!GBlack.IsValid())
			{
				GBlack = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineDebugMaterials/BlackUnlitMaterial.BlackUnlitMaterial"));
			}
			if (UMaterialInterface* Bk = GBlack.Get())
			{
				for (int32 i = 0; i < Body->GetNumMaterials(); ++i)
				{
					if (Body->GetMaterial(i) != Bk) { Body->SetMaterial(i, Bk); }
				}
			}
			if (!bShipBlack)
			{
				UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体 = 真っ黒の光らない材（xgear.CCShipHide 3・測る用）%s"), *GetName(), GBlack.IsValid() ? TEXT("") : TEXT(" 🔴 材が読めない = 元の材のまま"));
			}
		}
		else if (bShipBlack)
		{
			Body->EmptyOverrideMaterials();   // 資産の材へ戻す（CC の胴体は材を上書きしていない）
			UE_LOG(LogTemp, Warning, TEXT("[CC-GEAR] %s 胴体の材を資産の材へ戻した"), *GetName());
		}
		bShipBlack = bBlack;
	}"""),
])
print("done")
