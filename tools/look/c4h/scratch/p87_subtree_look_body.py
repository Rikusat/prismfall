# -*- coding: utf-8 -*-
"""C-4H 段 7（設計の役の報告 subtree_report7.md §13）: C++ の 2 点 + 試しの口 1 つ。
  ① ShowKitActor: CCK_SUBTREE_<n>（n ≥ 1）で CCK_CRYS2 も持つ物（樹の体 = 結晶 v2 の材だけを持つ）は、結晶の見せ方 5（v2）のときだけ見せる
     （前の見せ方 0〜4・計測の材 3 / 4 では群生・コアの v2 と同じく隠す = 計測の枚に樹が写らない）。襟（CCK_CRYS2 無し）と CCK_SUBTREE_0 は段だけ。
  ② D-5（樹の体にも状態の色）: 類 SUBTREE_* の材 = 結晶 v2・色の番号 5（State・PulseHold を持つ = CORE2 と同じ口）→ 中州ごとの MID に
     xgear.CCIsleState の状態を書く（1 両方青 / 2 両方赤 / 3 SW 青・NW 赤 = 部品の見えの範囲の Y > 0 = 青）。xgear.CCIsleBody 0 で体には配らない（襟と床の線だけ = D-5 の比べ）。
     既定（状態 0）は State 0 = 18 が焼いた材の既定と同じ見え。
  ③ [CC-ISLESTATE] に樹の体の数（State を持つ材 / 持たない材）を足す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


class Patch:
    def __init__(self, name):
        self.p = os.path.join(SRC, name)
        raw = open(self.p, "rb").read()
        self.crlf = b"\r\n" in raw
        self.s = raw.decode("utf-8").replace("\r\n", "\n")

    def rep(self, old, new, n=1):
        c = self.s.count(old)
        if c != n:
            raise SystemExit("PATCH FAIL %s expected %d found %d :: %r" % (os.path.basename(self.p), n, c, old[:100]))
        self.s = self.s.replace(old, new)

    def save(self):
        s = self.s.replace("\n", "\r\n") if self.crlf else self.s
        open(self.p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(self.p))


g = Patch("XGearCCGameMode.cpp")
# 試しの口 xgear.CCIsleBody
g.rep('static int32 GXGearCCKitSDF = -1;\n',
      '// 🔴 C-4H 段 7（D-5）: 状態の色の見本を樹の体へも配るか（1 = 配る = 推し / 0 = 襟と床の線だけ）\n'
      'static int32 GXGearCCIsleBody = 1;\n'
      'static FAutoConsoleVariableRef CVarXGearCCIsleBody(TEXT("xgear.CCIsleBody"), GXGearCCIsleBody,\n'
      '	TEXT("CC 中州の状態の色の見本（xgear.CCIsleState）を結晶の樹の体へも配るか（C-4H 段 7・D-5）: 1 = 配る（推し・コアと同じ口 = 材の State）/ 0 = 襟と床の線だけ"));\n'
      'static int32 GXGearCCKitSDF = -1;\n')
# ① ShowKitActor
g.rep('		if (TS.StartsWith(TEXT("CCK_SUBTREE_"))) { return SubTreeEff() == FCString::Atoi(*TS.RightChop(12)); }\n',
      '		if (TS.StartsWith(TEXT("CCK_SUBTREE_")))\n'
      '		{\n'
      '			const int32 Tier = FCString::Atoi(*TS.RightChop(12));\n'
      '			// 🔴 樹の体（結晶 v2 の材だけを持つ = CCK_CRYS2）は結晶の見せ方 5 のときだけ（前の見せ方 0〜4・計測の材では群生・コアの v2 と同じく隠す）\n'
      '			if (Tier > 0 && CrystalLookEff() != 5 && A->Tags.Contains(FName(TEXT("CCK_CRYS2")))) { return false; }\n'
      '			return SubTreeEff() == Tier;\n'
      '		}\n')
# 材の配り直しの鍵
g.rep('|| LastIsleState != GXGearCCIsleState\n',
      '|| LastIsleState != GXGearCCIsleState || LastIsleBody != GXGearCCIsleBody\n')
g.rep('		LastIsleState = GXGearCCIsleState;   // 🔴 C-4H 段 7\n',
      '		LastIsleState = GXGearCCIsleState;   // 🔴 C-4H 段 7\n'
      '		LastIsleBody = GXGearCCIsleBody;\n')
g.rep('	int32 NIsleBlue = 0, NIsleRed = 0, NIsleMiss = 0;   // 🔴 C-4H 段 7: 中州の状態の色の見本（xgear.CCIsleState）\n',
      '	int32 NIsleBlue = 0, NIsleRed = 0, NIsleMiss = 0;   // 🔴 C-4H 段 7: 中州の状態の色の見本（xgear.CCIsleState）\n'
      '	int32 NTreeBlue = 0, NTreeRed = 0, NTreeNeutral = 0, NTreeNoState = 0;   // 🔴 C-4H 段 7（D-5）: 樹の体の State\n')
# ② 樹の体の材（CORE2 の分岐の後）
g.rep('				Use = MID;\n			}\n		}\n		if (!Use) { ++NOrig; }\n',
      '				Use = MID;\n			}\n		}\n'
      '		else if (Cls.StartsWith(TEXT("SUBTREE_")))\n'
      '		{\n'
      '			// 🔴 C-4H 段 7（D-5）: サブ拠点の結晶の樹 = 状態の色の見本（xgear.CCIsleState）を体へ（CORE2 と同じ口 = 材のスカラ State・PulseHold）。\n'
      '			//    中州ごとに MID（類 = 中州と段で別）。左右 = 部品の見えの範囲の Y > 0（設計の y < 0）= A = 青 = SW。状態 0 = State 0 = 18 が焼いた既定の見え\n'
      '			if (UMaterialInterface* Base = Orig.Num() > 0 ? Orig[0].Get() : nullptr)\n'
      '			{\n'
      '				int32 St = 0;\n'
      '				if (GXGearCCIsleState > 0 && GXGearCCIsleBody != 0)\n'
      '				{\n'
      '					const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && C->Bounds.Origin.Y > 0.0);\n'
      '					St = bBlue ? 1 : 2;\n'
      '				}\n'
      '				TObjectPtr<UMaterialInstanceDynamic>& MID = SubTreeMIDs.FindOrAdd(Cls);\n'
      '				if (!MID || MID->Parent != Base) { MID = UMaterialInstanceDynamic::Create(Base, this); }\n'
      '				MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(St));\n'
      '				MID->SetScalarParameterValue(TEXT("PulseHold"), GXGearCCCorePulse);\n'
      '				float BaseDef = -1.f;\n'
      '				if (!Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT("State")), BaseDef)) { ++NTreeNoState; }\n'
      '				else if (St == 1) { ++NTreeBlue; } else if (St == 2) { ++NTreeRed; } else { ++NTreeNeutral; }\n'
      '				Use = MID;\n'
      '			}\n'
      '		}\n'
      '		if (!Use) { ++NOrig; }\n')
# ③ 印字
g.rep('	UE_LOG(LogTemp, Warning, TEXT("[CC-ISLESTATE] xgear.CCIsleState %d（0 中立 / 1 両方青 / 2 両方赤 / 3 SW 青・NW 赤）｜ 中州の印と床の線: 青 %d・赤 %d%s"),\n'
      '	       GXGearCCIsleState, NIsleBlue, NIsleRed, NIsleMiss > 0 ? *FString::Printf(TEXT("・🔴 状態の材が無い %d（18 を建て直す）"), NIsleMiss) : TEXT(""));\n',
      '	UE_LOG(LogTemp, Warning, TEXT("[CC-ISLESTATE] xgear.CCIsleState %d（0 中立 / 1 両方青 / 2 両方赤 / 3 SW 青・NW 赤）｜ 中州の印と床の線: 青 %d・赤 %d%s ｜ 樹の体（xgear.CCIsleBody %d）: 青 %d・赤 %d・中立 %d 類%s"),\n'
      '	       GXGearCCIsleState, NIsleBlue, NIsleRed, NIsleMiss > 0 ? *FString::Printf(TEXT("・🔴 状態の材が無い %d（18 を建て直す）"), NIsleMiss) : TEXT(""),\n'
      '	       GXGearCCIsleBody, NTreeBlue, NTreeRed, NTreeNeutral, NTreeNoState > 0 ? *FString::Printf(TEXT("・🔴 State の無い材 %d 類"), NTreeNoState) : TEXT(""));\n')
g.save()

h = Patch("XGearCCGameMode.h")
h.rep('	int32 LastIsleState = -999;         // 🔴 C-4H 段 7: xgear.CCIsleState（中州の状態の色の見本）\n',
      '	int32 LastIsleState = -999;         // 🔴 C-4H 段 7: xgear.CCIsleState（中州の状態の色の見本）\n'
      '	int32 LastIsleBody = -999;          // 🔴 C-4H 段 7（D-5）: xgear.CCIsleBody\n')
h.rep('	UPROPERTY(Transient) TMap<TObjectPtr<UMaterialInterface>, TObjectPtr<class UMaterialInstanceDynamic>> GemMIDs;',
      '	UPROPERTY(Transient) TMap<FString, TObjectPtr<class UMaterialInstanceDynamic>> SubTreeMIDs;   // 🔴 C-4H 段 7（D-5）: 樹の類ごとの状態（State）\n'
      '	UPROPERTY(Transient) TMap<TObjectPtr<UMaterialInterface>, TObjectPtr<class UMaterialInstanceDynamic>> GemMIDs;')
h.save()
print("ok p87")
