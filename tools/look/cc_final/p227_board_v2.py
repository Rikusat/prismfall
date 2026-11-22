# -*- coding: utf-8 -*-
"""p227 — β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o・docs/80 13.17）の C++ の側:
   xgear.CCBoardV2（既定 31）= ビット 1 雲海（足場の霧と外の雲を同じ式で）/ 2 遠景の山の影絵 / 4 台地・渓谷・山の根元を雲へ溶かす /
                              8 結晶の内側の光（状態の色は内側だけ・表面の白い透明感は残す）/ 16 試合の制圧の状態を結晶・光の環・床の線へ（前は確認部屋の cvar だけ）
   xgear.CCCanyon（渓谷だけ切る）/ xgear.CCPv（PV 用の水と滝 = 既定 0 = 置かない・材も読まない）/ xgear.CCGlowHold（争奪の揺れを止める = 枚を撮る口）/ xgear.CCSubWobble
   樹の段 4〜6（36・44・54 m = 候補）を数えられるように。
   🔴 見えだけ（試合の数・判定・複製は変えない）。専用サーバーでは何もしない。灯りは足さない（前からのコアの染める灯の色を同じ状態から配るだけ）。
   py -3 -X utf8 tools/look/cc_final/p227_board_v2.py [--root <dir>]"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
if "--root" in sys.argv:
    REPO = os.path.abspath(sys.argv[sys.argv.index("--root") + 1])
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rep(s, a, b, name, n=1):
    if s.count(a) != n:
        raise SystemExit("anchor %d（期待 %d）in %s: %s" % (s.count(a), n, name, a[:110]))
    return s.replace(a, b)


def load(p):
    raw = open(p, "rb").read()
    return (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def save(p, crlf, s):
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


def main():
    out = []
    # ================================================================ XGearCCTuning.h
    p = os.path.join(X, "XGearCCTuning.h")
    cr, s = load(p)
    s = rep(s, "\tconstexpr float SubTreeCamPillarR    = 3.0f;\n",
            "\tconstexpr float SubTreeCamPillarR    = 3.0f;\n"
            "\t// 🔴 β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o）: xgear.CCBoardV2 −1 のときのビット\n"
            "\t//    1 雲海 / 2 遠景の山の影絵 / 4 根元を雲へ溶かす / 8 結晶の内側の光 / 16 試合の制圧の状態を結晶・光の環へ。0 = 前の見え\n"
            "\tconstexpr int32 BoardV2Default = 31;\n", "CCTuning")
    out.append((p, cr, s))
    # ================================================================ XGearTuning.h
    p = os.path.join(X, "XGearTuning.h")
    cr, s = load(p)
    s = rep(s, "\t\t\tconstexpr float GemHeartK        = 2.0f;\n",
            "\t\t\tconstexpr float GemHeartK        = 2.0f;\n"
            "\t\t\t// ── β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o）。xgear.CCBoardV2 のビットで入切・値は xgear.LBParam <名前>=<値> で動かせる（同じランの A/B）\n"
            "\t\t\t//    雲海（18 の CSEA_HLSL が MPC から読む）: うねりの周期の倍率・太陽の側の陰影・流れ m/s・細かい模様 / 明るい側（頂）と暗い側（谷）の色と倍率\n"
            "\t\t\tconstexpr float CSeaScale        = 1.0f;\n"
            "\t\t\tconstexpr float CSeaRelief       = 6.0f;\n"
            "\t\t\tconstexpr float CSeaDrift        = 1.6f;\n"
            "\t\t\tconstexpr float CSeaDetail       = 1.0f;\n"
            "\t\t\tconstexpr float CSeaLitR         = 1.02f;\n"
            "\t\t\tconstexpr float CSeaLitG         = 0.88f;\n"
            "\t\t\tconstexpr float CSeaLitB         = 0.92f;\n"
            "\t\t\tconstexpr float CSeaLitK         = 1.0f;\n"
            "\t\t\tconstexpr float CSeaShadeR       = 0.50f;\n"
            "\t\t\tconstexpr float CSeaShadeG       = 0.46f;\n"
            "\t\t\tconstexpr float CSeaShadeB       = 0.72f;\n"
            "\t\t\tconstexpr float CSeaShadeK       = 1.0f;\n"
            "\t\t\t//    根元を雲へ溶かす（台地・渓谷・山）: 雲の頂 z m・溶ける高さ m・うねりのむら m・量\n"
            "\t\t\tconstexpr float CSeaRootZ        = -46.f;\n"
            "\t\t\tconstexpr float CSeaRootH        = 30.f;\n"
            "\t\t\tconstexpr float CSeaRootN        = 16.f;\n"
            "\t\t\tconstexpr float CSeaRootK        = 1.f;\n"
            "\t\t\t//    遠景の山の影絵の色（暗い菫）と倍率\n"
            "\t\t\tconstexpr float RidgeR           = 0.150f;\n"
            "\t\t\tconstexpr float RidgeG           = 0.125f;\n"
            "\t\t\tconstexpr float RidgeB           = 0.250f;\n"
            "\t\t\tconstexpr float RidgeK           = 1.f;\n"
            "\t\t\t//    結晶の内側の光（コアと樹）: チームの色を濃くする指数 / 中立のとき（芯・中の散乱・心臓・樹の心臓）/ 制圧・争奪のとき\n"
            "\t\t\tconstexpr float GlowSat          = 2.2f;\n"
            "\t\t\tconstexpr float GlowCoreN        = 1.15f;\n"
            "\t\t\tconstexpr float GlowScatN        = 0.f;\n"
            "\t\t\tconstexpr float GlowHeartN       = 1.f;\n"
            "\t\t\tconstexpr float GlowTreeHeartN   = 0.8f;\n"
            "\t\t\tconstexpr float GlowCore         = 3.0f;\n"
            "\t\t\tconstexpr float GlowScat         = 0.5f;\n"
            "\t\t\tconstexpr float GlowHeart        = 2.0f;\n"
            "\t\t\tconstexpr float GlowTreeHeart    = 2.0f;\n", "Tuning")
    out.append((p, cr, s))
    # ================================================================ XGearCCBoardView.h
    p = os.path.join(X, "XGearCCBoardView.h")
    cr, s = load(p)
    s = rep(s, "\tvoid ApplyCoreScale();\n\tvoid ApplyKitMaterials();\n",
            "\tvoid ApplyCoreScale();\n\tvoid ApplyKitMaterials();\n"
            "\t// 🔴 β の盤面の見えの直し（p227・xgear.CCBoardV2）: 雲海・山の影絵・渓谷・結晶の内側の光・試合の状態の配線・PV 用の水\n"
            "\tstruct FCCGlow { FLinearColor A = FLinearColor::White, B = FLinearColor::White; int32 State = 0; bool bWobble = false; };   // State 0 中立 / 1 自分の側 / 2 相手 / 3 争奪\n"
            "\tvoid TickBoardV2();\n"
            "\tvoid ApplyCanyon();\n"
            "\tvoid ApplyPv();\n"
            "\tint32 CoreMarkEff() const;\n"
            "\tFCCGlow CoreGlow() const;\n"
            "\tFCCGlow SubGlow(const FVector& WorldPos) const;\n"
            "\tFLinearColor GlowTeam(int32 Team) const;\n"
            "\tvoid SetGlowParams(class UMaterialInstanceDynamic* MID, const FCCGlow& G, int32 PrevState, bool bTree, const FVector& HeartPos, float HeartRadM) const;\n"
            "\tFString LastBoardV2Key = TEXT(\"<init>\");\n"
            "\tFString LastLiveKey = TEXT(\"<init>\");\n"
            "\tTArray<TWeakObjectPtr<AActor>> PvActors;\n"
            "\tTMap<TObjectPtr<UStaticMeshComponent>, TObjectPtr<UMaterialInterface>> LBMistBuiltMat;\n"
            "\tUPROPERTY(Transient) TArray<TObjectPtr<class UMaterialInstanceDynamic>> PvMIDs;\n", "BoardView.h")
    out.append((p, cr, s))
    # ================================================================ XGearCCBoardView.cpp
    p = os.path.join(X, "XGearCCBoardView.cpp")
    cr, s = load(p)
    # ---- cvar
    s = rep(s, "static int32 GXGearCCCamPillar = 1;\n",
            "// 🔴 β の盤面の見えの直し（p227・Ric 2026-11-22〜23・docs/78 §5o）\n"
            "static int32 GXGearCCBoardV2 = -1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCBoardV2(TEXT(\"xgear.CCBoardV2\"), GXGearCCBoardV2,\n"
            "\tTEXT(\"CC 盤面の見えの直し（β）: −1 = 既定（XGearCC::BoardV2Default = 31）/ ビット 1 = 雲海（足場の霧と外の雲を同じ式で）/ 2 = 遠景の山の影絵 / 4 = 台地・渓谷・山の根元を雲へ溶かす / 8 = 結晶の内側の光（状態の色は内側だけ）/ 16 = 試合の制圧の状態を結晶・光の環・床の線へ。0 = 前の見え\"));\n"
            "static int32 BoardV2Eff() { return (GXGearCCBoardV2 >= 0) ? GXGearCCBoardV2 : XGearCC::BoardV2Default; }\n"
            "static bool BoardV2On(int32 Bit) { return (BoardV2Eff() & Bit) != 0; }\n"
            "static int32 GXGearCCCanyon = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCCanyon(TEXT(\"xgear.CCCanyon\"), GXGearCCCanyon,\n"
            "\tTEXT(\"CC 渓谷（遠景・西・当たり無し・影なし）: 1 = 出す（既定）/ 0 = 出さない（前の見え）\"));\n"
            "static int32 GXGearCCPv = 0;\n"
            "static FAutoConsoleVariableRef CVarXGearCCPv(TEXT(\"xgear.CCPv\"), GXGearCCPv,\n"
            "\tTEXT(\"CC PV・予告編用の物（渓谷の谷底を流れる水と、出口の滝）: 0 = 置かない（既定 = 試合では読み込まない）/ 1 = 置く（撮影のときだけ）\"));\n"
            "static float GXGearCCGlowHold = -1.f;\n"
            "static FAutoConsoleVariableRef CVarXGearCCGlowHold(TEXT(\"xgear.CCGlowHold\"), GXGearCCGlowHold,\n"
            "\tTEXT(\"CC 結晶の内側の光の争奪の揺れ: −1 = 時間で揺れる（既定）/ 0〜1 = 2 色の混ぜ具合を止める（枚を撮る口）\"));\n"
            "static int32 GXGearCCSubWobble = 1;\n"
            "static FAutoConsoleVariableRef CVarXGearCCSubWobble(TEXT(\"xgear.CCSubWobble\"), GXGearCCSubWobble,\n"
            "\tTEXT(\"CC サブ拠点の樹: 相手が制圧を進めている間、内側の光を 2 色の間で揺らす（1 = 既定）/ 0 = 持ち主の色のまま\"));\n"
            "static int32 GXGearCCCamPillar = 1;\n", "BoardView")
    # ---- 見えの規則: 渓谷
    s = rep(s, "\tif (A->Tags.Contains(FName(TEXT(\"CCK_COLLIDE_ONLY\")))) { return false; }   // 当たりだけの類（見えは仮の形か資産が持つ）\n",
            "\tif (A->Tags.Contains(FName(TEXT(\"CCK_COLLIDE_ONLY\")))) { return false; }   // 当たりだけの類（見えは仮の形か資産が持つ）\n"
            "\tif (GXGearCCCanyon == 0 && A->Tags.Contains(FName(TEXT(\"CCK_CANYON\")))) { return false; }   // 🔴 p227: 渓谷だけを切る口（ビットは近い台地と同じ）\n", "BoardView")
    # ---- 足場の雲の層: 雲海の式の写し
    s = rep(s, "\t\tconst FString Key = FString::Printf(TEXT(\"%d|%d|%d|%d|%d|%d\"), XGearLookLB::Generation(), GXGearCCKitGeom, GXGearCCKitAsset, GXGearCCKitParts, GXGearCCScenery, int32(MistDz * 100.f));\n",
            "\t\tconst FString Key = FString::Printf(TEXT(\"%d|%d|%d|%d|%d|%d|V%d\"), XGearLookLB::Generation(), GXGearCCKitGeom, GXGearCCKitAsset, GXGearCCKitParts, GXGearCCScenery, int32(MistDz * 100.f), BoardV2Eff());\n", "BoardView")
    s = rep(s, "\t\t\tint32 NMistOn = 0;\n", "\t\t\tint32 NMistOn = 0, NMistSea = 0, NMistSeaMiss = 0;\n", "BoardView")
    s = rep(s, "\t\t\t\tA->SetActorLocation(L);\n\t\t\t\tNMistOn += bShow ? 1 : 0;\n",
            "\t\t\t\tA->SetActorLocation(L);\n\t\t\t\tNMistOn += bShow ? 1 : 0;\n"
            "\t\t\t\t// 🔴 p227（xgear.CCBoardV2 のビット 1）: 足場の雲の層 = 雲海の式の写し（18 の M_CCK_<盤面>_MISTSEA_<k>）= 外の雲と同じ式。切れば建てた材\n"
            "\t\t\t\tif (AStaticMeshActor* SA = Cast<AStaticMeshActor>(A))\n"
            "\t\t\t\t{\n"
            "\t\t\t\t\tif (UStaticMeshComponent* MC = SA->GetStaticMeshComponent())\n"
            "\t\t\t\t\t{\n"
            "\t\t\t\t\t\tif (!LBMistBuiltMat.Contains(MC)) { LBMistBuiltMat.Add(MC, MC->GetMaterial(0)); KitOrigKeep.AddUnique(MC->GetMaterial(0)); }\n"
            "\t\t\t\t\t\tint32 Kk = -1;\n"
            "\t\t\t\t\t\tfor (const FName& T : A->Tags) { const FString TS = T.ToString(); if (TS.StartsWith(TEXT(\"CCK_LBMISTK_\"))) { Kk = FCString::Atoi(*TS.RightChop(12)); break; } }\n"
            "\t\t\t\t\t\tUMaterialInterface* WantM = LBMistBuiltMat[MC].Get();\n"
            "\t\t\t\t\t\tconst FString* BN = Brd().Params.Find(TEXT(\"name\"));\n"
            "\t\t\t\t\t\tif (BoardV2On(1) && Kk >= 0 && BN)\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tconst FString N = FString::Printf(TEXT(\"M_CCK_%s_MISTSEA_%d\"), **BN, Kk);\n"
            "\t\t\t\t\t\t\tif (UMaterialInterface* Sm = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT(\"/Game/XGear/CC/KitMaterials/%s.%s\"), *N, *N))) { WantM = Sm; ++NMistSea; }\n"
            "\t\t\t\t\t\t\telse { ++NMistSeaMiss; }\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\tif (WantM && MC->GetMaterial(0) != WantM) { MC->SetMaterial(0, WantM); }\n"
            "\t\t\t\t\t}\n"
            "\t\t\t\t}\n", "BoardView")
    s = rep(s, "\t\t\tApplyCloudFog();\n\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[LB-ATMOS]",
            "\t\t\tApplyCloudFog();\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOARDV2] 足場の雲の層: 雲海の式の材 %d 枚 / 在る %d 枚（xgear.CCBoardV2 のビット 1 %s）%s\"), NMistSea, LBMistActors.Num(), BoardV2On(1) ? TEXT(\"入\") : TEXT(\"切\"),\n"
            "\t\t\t       NMistSeaMiss > 0 ? TEXT(\" ｜ 🔴 写しの材が無い（18 を建て直す）\") : TEXT(\"\"));\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[LB-ATMOS]", "BoardView")
    # ---- 樹の段を 6 まで数える
    s = rep(s, "\tint32 NBy[4] = { 0, 0, 0, 0 }, NShownBy[4] = { 0, 0, 0, 0 }, NBad = 0;\n",
            "\tint32 NBy[7] = { 0, 0, 0, 0, 0, 0, 0 }, NShownBy[7] = { 0, 0, 0, 0, 0, 0, 0 }, NBad = 0;   // 🔴 p227: 段 4〜6（36・44・54 m = Ric 2026-11-23 の候補）\n", "BoardView")
    s = rep(s, "\t\tif (Tier > 3) { ++NBad; continue; }\n", "\t\tif (Tier > 6) { ++NBad; continue; }\n", "BoardView")
    s = rep(s, "\t       NBad > 0 ? *FString::Printf(TEXT(\"・🔴 段の番号が 0〜3 の外 %d 個\"), NBad) : TEXT(\"\"));\n\tApplyCamPillars();\n",
            "\t       NBad > 0 ? *FString::Printf(TEXT(\"・🔴 段の番号が 0〜6 の外 %d 個\"), NBad) : TEXT(\"\"));\n"
            "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-SUBTREE] 大きい段（p227）: 段 4 %d/%d・段 5 %d/%d・段 6 %d/%d（出している/在る）\"), NShownBy[4], NBy[4], NShownBy[5], NBy[5], NShownBy[6], NBy[6]);\n"
            "\tApplyCamPillars();\n", "BoardView")
    # ---- ApplyKitMaterials: 制圧の光（MARK・ZONE）= 実効の状態（確認部屋の cvar か、試合の状態）
    s = rep(s, "\tint32 NIsleBlue = 0, NIsleRed = 0, NIsleMiss = 0;   // 🔴 C-4H 段 7: 中州の状態の色の見本（xgear.CCIsleState）\n",
            "\tint32 NIsleBlue = 0, NIsleRed = 0, NIsleMiss = 0;   // 🔴 C-4H 段 7: 中州の状態の色の見本（xgear.CCIsleState）\n"
            "\tconst int32 MarkEff = CoreMarkEff();   // 🔴 p227: 確認部屋の cvar（xgear.CCMarkState > 0）か、試合の状態（xgear.CCBoardV2 のビット 16）。1 = 自分の側（青）/ 2 = 相手（赤）/ 3 = 争奪\n"
            "\tint32 NRidgeSil = 0, NGlowCore = 0, NGlowTree = 0;\n", "BoardView")
    s = rep(s, "\t\telse if (GXGearCCMarkState > 0 && (Cls == TEXT(\"MARK\") || Cls == TEXT(\"MARK2\") || Cls == TEXT(\"ZONE\")))\n",
            "\t\telse if (MarkEff > 0 && (Cls == TEXT(\"MARK\") || Cls == TEXT(\"MARK2\") || Cls == TEXT(\"ZONE\")))\n", "BoardView")
    s = rep(s, "\t\t\tconst TCHAR* St = (GXGearCCMarkState == 1) ? TEXT(\"BLUE\") : (GXGearCCMarkState == 2) ? TEXT(\"RED\")\n",
            "\t\t\tconst TCHAR* St = (MarkEff == 1) ? TEXT(\"BLUE\") : (MarkEff == 2) ? TEXT(\"RED\")\n", "BoardView")
    s = rep(s, "\t\telse if (GXGearCCIsleState > 0 && Cls.StartsWith(TEXT(\"ISL_\")) && (Cls.Contains(TEXT(\"_MARK\")) || Cls.Contains(TEXT(\"_ZONE\"))))\n",
            "\t\telse if (Cls.StartsWith(TEXT(\"ISL_\")) && (Cls.Contains(TEXT(\"_MARK\")) || Cls.Contains(TEXT(\"_ZONE\"))) && SubGlow(C->Bounds.Origin).State > 0)\n", "BoardView")
    s = rep(s, "\t\t\tconst bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && C->Bounds.Origin.Y > 0.0);   // 🔴 部品の見えの範囲",
            "\t\t\tconst bool bBlue = (SubGlow(C->Bounds.Origin).State == 1);   // 🔴 p227: 確認部屋の cvar か、試合の持ち主（自分の側 = 青）。🔴 部品の見えの範囲", "BoardView")
    # ---- 雲海・山の影絵
    s = rep(s, "\t\t\tconst FString N = FString::Printf(TEXT(\"M_CCK_%s_CLOUD_LB\"), **BoardName);\n",
            "\t\t\tconst FString N = FString::Printf(BoardV2On(1) ? TEXT(\"M_CCK_%s_CLOUD_SEA\") : TEXT(\"M_CCK_%s_CLOUD_LB\"), **BoardName);   // 🔴 p227: ビット 1 = 雲海の式\n", "BoardView")
    s = rep(s, "\t\telse if (BoardName && bLBStone && !bAssetActor && InList(Cls, LBStoneCls, 3))\n",
            "\t\telse if (BoardName && IsKitBoard() && BoardV2On(2) && !bAssetActor && !bPxActor && (Cls == TEXT(\"RIDGE1\") || Cls == TEXT(\"RIDGE2\") || Cls == TEXT(\"RIDGE3\") || Cls == TEXT(\"RIDGE1F\")))\n"
            "\t\t{\n"
            "\t\t\t// 🔴 p227（Ric 2026-11-22〜23）: 遠景の山 = 暗い影絵（18 の M_CCK_<盤面>_<類>_SIL = 無灯火の 1 色 = 面の境目が出ない・根元は雲へ）。切れば前の材\n"
            "\t\t\tconst FString N = FString::Printf(TEXT(\"M_CCK_%s_%s_SIL\"), **BoardName, *Cls);\n"
            "\t\t\tUse = LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT(\"/Game/XGear/CC/KitMaterials/%s.%s\"), *N, *N));\n"
            "\t\t\tif (Use) { ++NRidgeSil; } else { ++NLAMiss; }\n"
            "\t\t}\n"
            "\t\telse if (BoardName && bLBStone && !bAssetActor && InList(Cls, LBStoneCls, 3))\n", "BoardView")
    # ---- コアの結晶 v2: 内側の光
    s = rep(s, "\t\t\t\tfloat BaseDef = -1.f;\n\t\t\t\tbGemHasState = Base->GetScalarParameterValue(",
            "\t\t\t\tSetGlowParams(MID, CoreGlow(), MarkEff, false, FVector::ZeroVector, 0.f);   // 🔴 p227: 内側の光（ビット 8）か、前の作り（State）\n"
            "\t\t\t\t++NGlowCore;\n"
            "\t\t\t\tfloat BaseDef = -1.f;\n\t\t\t\tbGemHasState = Base->GetScalarParameterValue(", "BoardView")
    # ---- 樹: 内側の光
    s = rep(s, "\t\t\t\tint32 St = 0;\n"
               "\t\t\t\tif (GXGearCCIsleState > 0 && GXGearCCIsleBody != 0)\n"
               "\t\t\t\t{\n"
               "\t\t\t\t\tconst bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && C->Bounds.Origin.Y > 0.0);\n"
               "\t\t\t\t\tSt = bBlue ? 1 : 2;\n"
               "\t\t\t\t}\n",
            "\t\t\t\tconst FCCGlow TG = SubGlow(C->Bounds.Origin);   // 🔴 p227: 確認部屋の cvar か、試合の持ち主\n"
            "\t\t\t\tconst int32 St = (GXGearCCIsleBody != 0 && TG.State >= 1 && TG.State <= 2) ? TG.State : 0;\n", "BoardView")
    s = rep(s, "\t\t\t\tfloat BaseDef = -1.f;\n\t\t\t\tif (!Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"State\")), BaseDef)) { ++NTreeNoState; }\n",
            "\t\t\t\t{\n"
            "\t\t\t\t\t// 🔴 p227: 樹の心臓（扇の出る所 = 高さの 3 割弱）から光が届く。位置と半径は部品の見えの範囲から（段が変わっても付いて来る）\n"
            "\t\t\t\t\tconst FVector Ho(C->Bounds.Origin.X, C->Bounds.Origin.Y, C->Bounds.Origin.Z - 0.45 * C->Bounds.BoxExtent.Z);\n"
            "\t\t\t\t\tSetGlowParams(MID, (GXGearCCIsleBody != 0) ? TG : FCCGlow(), St, true, Ho, float(C->Bounds.BoxExtent.Z) * 0.01f);\n"
            "\t\t\t\t\t++NGlowTree;\n"
            "\t\t\t\t}\n"
            "\t\t\t\tfloat BaseDef = -1.f;\n\t\t\t\tif (!Base->GetScalarParameterValue(FHashedMaterialParameterInfo(TEXT(\"State\")), BaseDef)) { ++NTreeNoState; }\n", "BoardView")
    # ---- 配った数の証人
    s = rep(s, "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ISLESTATE] xgear.CCIsleState %d",
            "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOARDV2] 材を配った: 山の影絵 %d 類・コアの結晶の内側の光 %d 類・樹の内側の光 %d 類（xgear.CCBoardV2 実効 %d・コアの実効の状態 %d）\"), NRidgeSil, NGlowCore, NGlowTree, BoardV2Eff(), MarkEff);\n"
            "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-ISLESTATE] xgear.CCIsleState %d", "BoardView")
    # ---- コアの染める灯の色 = 同じ実効の状態
    s = rep(s, "\t\t\tif (bCoreL) { LC->SetLightColor(StateCol[FMath::Clamp(GXGearCCMarkState, 0, 3)], /*bSRGB=*/true); }\n",
            "\t\t\tif (bCoreL) { LC->SetLightColor(StateCol[FMath::Clamp(CoreMarkEff(), 0, 3)], /*bSRGB=*/true); }   // 🔴 p227: 確認部屋の cvar か、試合の状態\n", "BoardView")
    # ---- Tick から呼ぶ
    s = rep(s, "\tLBGenNow = LBGen;   // 🔴 ④-2: TickViewLook が同じ値を使う（Poll は 1 フレームに 1 回 = 前と同じ）\n\tApplyLBRender();\n",
            "\tLBGenNow = LBGen;   // 🔴 ④-2: TickViewLook が同じ値を使う（Poll は 1 フレームに 1 回 = 前と同じ）\n\tApplyLBRender();\n\tTickBoardV2();   // 🔴 p227\n", "BoardView")
    # ---- 新しい関数（ApplyCloudFog の前）
    NEW = r'''
// ================================================================ 🔴 p227: β の盤面の見えの直し（Ric 2026-11-22〜23・docs/78 §5o・docs/80 13.17）
//   見えだけ（試合の数・判定・複製は変えない）。読むのは全員に配られている試合の状態（コアの持ち主・争奪の 1 ビット・サブ拠点の持ち主と制圧を進めている側）だけ
//   = HUD の札が前から出している物と同じ（新しい情報を世界の側に出さない）。争奪の揺れは時間だけで動く（進み・内部の数では動かさない = docs/78 §5m-1）。
FLinearColor AXGearCCBoardView::GlowTeam(int32 Team) const
{
	// チームの色（相対色 = 自分の側は青の候補・相手は赤）を濃くして最大の成分でならす = 内側の光の色
	const FLinearColor C = TeamColor(Team);
	const float G = XGearLookLB::P(TEXT("GlowSat"), XGearTuning::LB::CC::GlowSat);
	FLinearColor O(FMath::Pow(FMath::Max(C.R, 0.f), G), FMath::Pow(FMath::Max(C.G, 0.f), G), FMath::Pow(FMath::Max(C.B, 0.f), G), 1.f);
	const float Mx = FMath::Max3(O.R, O.G, O.B);
	if (Mx > 1e-4f) { O.R /= Mx; O.G /= Mx; O.B /= Mx; }
	return O;
}

int32 AXGearCCBoardView::CoreMarkEff() const
{
	if (GXGearCCMarkState > 0) { return FMath::Clamp(GXGearCCMarkState, 0, 3); }   // 確認部屋の見本が先
	if (!IsKitBoard() || !BoardV2On(16) || GetNetMode() == NM_DedicatedServer) { return 0; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	if (!GS || GS->MatchStartTime < 0.f) { return 0; }
	if (GS->bCoreContested) { return 3; }
	if (GS->CoreOwner < 0) { return 0; }
	return (GS->CoreOwner == XGearCCCfg::LocalTeam(GetWorld())) ? 1 : 2;
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::CoreGlow() const
{
	FCCGlow G;
	G.A = G.B = FLinearColor(0.936f, 0.957f, 1.f);
	const int32 M = CoreMarkEff();
	const int32 Local = XGearCCCfg::LocalTeam(GetWorld());
	G.State = M;
	if (M == 1) { G.A = G.B = GlowTeam(Local); }
	else if (M == 2) { G.A = G.B = GlowTeam(1 - Local); }
	else if (M == 3) { G.bWobble = true; G.A = GlowTeam(Local); G.B = GlowTeam(1 - Local); }
	return G;
}

AXGearCCBoardView::FCCGlow AXGearCCBoardView::SubGlow(const FVector& WorldPos) const
{
	FCCGlow G;
	const FLinearColor Neu(0.936f, 0.957f, 1.f);
	G.A = G.B = Neu;
	const int32 Local = XGearCCCfg::LocalTeam(GetWorld());
	if (GXGearCCIsleState > 0)
	{
		// 確認部屋の見本: 1 両方青 / 2 両方赤 / 3 各中州をその側の色（設計の y < 0 = UE の Y > 0 = 南西 = 青）
		const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && WorldPos.Y > 0.0);
		G.State = bBlue ? 1 : 2;
		G.A = G.B = GlowTeam(bBlue ? Local : 1 - Local);
		return G;
	}
	if (!IsKitBoard() || !BoardV2On(16) || GetNetMode() == NM_DedicatedServer) { return G; }
	const AXGearCCGameState* GS = AXGearCCGameState::Get(GetWorld());
	if (!GS || GS->MatchStartTime < 0.f) { return G; }
	// サブ拠点の番号 = 配置の site の sub の順（規則と同じ並び）。この部品にいちばん近い sub
	int32 Idx = -1, k = 0;
	double Best = 1e30;
	for (const FXGearCCSite& S : Brd().Sites)
	{
		if (S.Kind != TEXT("sub")) { continue; }
		const double D = FVector::DistSquared2D(MapToWorld(S.P, 0.f), WorldPos);
		if (D < Best) { Best = D; Idx = k; }
		++k;
	}
	if (Idx < 0 || Idx > 1 || Best > FMath::Square(6000.0)) { return G; }
	const int32 Owner = (Idx == 0) ? int32(GS->SubOwner0) : int32(GS->SubOwner1);
	const int32 Cap = (Idx == 0) ? int32(GS->SubCapTeam0) : int32(GS->SubCapTeam1);
	if (Owner >= 0) { G.State = (Owner == Local) ? 1 : 2; G.A = G.B = GlowTeam(Owner); }
	if (GXGearCCSubWobble != 0 && Cap >= 0 && Cap != Owner) { G.bWobble = true; G.B = GlowTeam(Cap); }   // 相手が制圧を進めている = 今の色と相手の色の間で揺れる
	return G;
}

void AXGearCCBoardView::SetGlowParams(UMaterialInstanceDynamic* MID, const FCCGlow& G, int32 PrevState, bool bTree, const FVector& HeartPos, float HeartRadM) const
{
	if (!MID) { return; }
	namespace LBC = XGearTuning::LB::CC;
	const bool bOn = IsKitBoard() && BoardV2On(8);
	MID->SetScalarParameterValue(TEXT("GlowOn"), bOn ? 1.f : 0.f);
	if (!bOn)
	{
		MID->SetScalarParameterValue(TEXT("State"), static_cast<float>(PrevState));   // 前の作り = 体ごと状態の色
		return;
	}
	MID->SetScalarParameterValue(TEXT("State"), 0.f);   // 体（吸収・乳白・表の反射）は中立のまま = 白い透明感を残す
	const bool bNeutral = (G.State == 0 && !G.bWobble);
	const float KCn = XGearLookLB::P(TEXT("GlowCoreN"), LBC::GlowCoreN), KCo = XGearLookLB::P(TEXT("GlowCore"), LBC::GlowCore);
	const float KC = bNeutral ? KCn : KCo;
	const float KS = bNeutral ? XGearLookLB::P(TEXT("GlowScatN"), LBC::GlowScatN) : XGearLookLB::P(TEXT("GlowScat"), LBC::GlowScat);
	const float KH = bTree ? (bNeutral ? XGearLookLB::P(TEXT("GlowTreeHeartN"), LBC::GlowTreeHeartN) : XGearLookLB::P(TEXT("GlowTreeHeart"), LBC::GlowTreeHeart))
	                       : (bNeutral ? XGearLookLB::P(TEXT("GlowHeartN"), LBC::GlowHeartN) : XGearLookLB::P(TEXT("GlowHeart"), LBC::GlowHeart));
	FLinearColor A = G.A;
	if (G.State == 0 && G.bWobble && KCo > 1e-3f) { const float Kk = KCn / KCo; A.R *= Kk; A.G *= Kk; A.B *= Kk; }   // 中立 ↔ 相手の色の揺れ = 白の側は中立の明るさ
	MID->SetVectorParameterValue(TEXT("GlowA"), A);
	MID->SetVectorParameterValue(TEXT("GlowB"), G.B);
	MID->SetVectorParameterValue(TEXT("GlowPar"), FLinearColor(KC, KS, KH, 1.f));
	MID->SetScalarParameterValue(TEXT("GlowHold"), G.bWobble ? GXGearCCGlowHold : 0.f);
	if (bTree)
	{
		MID->SetVectorParameterValue(TEXT("HeartPos"), FLinearColor(float(HeartPos.X), float(HeartPos.Y), float(HeartPos.Z), 1.f));
		MID->SetScalarParameterValue(TEXT("HeartRad"), HeartRadM);
	}
}

void AXGearCCBoardView::ApplyCanyon()
{
	int32 N = 0, NOn = 0;
	for (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)
	{
		if (!It->Tags.Contains(FName(TEXT("CCK_CANYON")))) { continue; }
		const bool bShow = ShowKitActor(*It);
		It->SetActorHiddenInGame(!bShow);
		++N; NOn += bShow ? 1 : 0;
	}
	UE_LOG(LogTemp, Warning, TEXT("[CC-CANYON] 渓谷（遠景・当たり無し・影なし）xgear.CCCanyon %d: 出している %d / 在る %d%s"), GXGearCCCanyon, NOn, N,
	       N == 0 ? TEXT(" ｜ 🔴 在る 0 = 18 を建て直す") : TEXT(""));
}

void AXGearCCBoardView::ApplyPv()
{
	// 🔴 PV・予告編用だけ（Ric 2026-11-22〜23）: 渓谷の谷底を流れる水と、出口で雲へ落ちる滝。試合では置かない・材も読まない（盤面のアクタは参照しない = xgear.CCPv 1 のときだけ名前で読む）
	UWorld* W = GetWorld();
	if (!W || GetNetMode() == NM_DedicatedServer) { return; }
	const FString* BN = Brd().Params.Find(TEXT("name"));
	const FString* Pp = Brd().Params.Find(TEXT("pv_canyon"));
	auto MatPath = [&](const TCHAR* Sfx)
	{
		const FString N = FString::Printf(TEXT("M_CCK_%s_%s"), BN ? **BN : TEXT("-"), Sfx);
		return FString::Printf(TEXT("/Game/XGear/CC/KitMaterials/%s.%s"), *N, *N);
	};
	if (GXGearCCPv == 0 || !BN || !Pp)
	{
		int32 NKill = 0;
		for (TWeakObjectPtr<AActor>& A : PvActors) { if (AActor* Xa = A.Get()) { Xa->Destroy(); ++NKill; } }
		PvActors.Reset();
		PvMIDs.Reset();
		const bool bW = BN && FindObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_WATER"))) != nullptr;
		const bool bF = BN && FindObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_FALL"))) != nullptr;
		UE_LOG(LogTemp, Warning, TEXT("[CC-PV] 水と滝（PV 用だけ）xgear.CCPv %d = 置かない（消した %d・置いてある 0）｜ 材がメモリに在るか: 水 %s・滝 %s%s"), GXGearCCPv, NKill,
		       bW ? TEXT("在る") : TEXT("無い"), bF ? TEXT("在る") : TEXT("無い"), (NKill == 0 && (bW || bF)) ? TEXT(" ｜ 🔴 置いていないのに材が読まれている") : TEXT(""));
		return;
	}
	if (PvActors.Num() > 0) { return; }
	TArray<FString> F;
	Pp->ParseIntoArray(F, TEXT(","), true);
	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* MW = LoadObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_WATER")));
	UMaterialInterface* MF = LoadObject<UMaterialInterface>(nullptr, *MatPath(TEXT("PV_FALL")));
	if (F.Num() < 7 || !Plane || !MW || !MF)
	{
		UE_LOG(LogTemp, Error, TEXT("[CC-PV] 🔴 置けない: param pv_canyon の値 %d 個（7 が要る）・板 %s・水の材 %s・滝の材 %s（18 を建て直す）"), F.Num(),
		       Plane ? TEXT("在る") : TEXT("無い"), MW ? TEXT("在る") : TEXT("無い"), MF ? TEXT("在る") : TEXT("無い"));
		return;
	}
	const float Az = FCString::Atof(*F[0]), R0 = FCString::Atof(*F[1]), Len = FCString::Atof(*F[2]), Gap0 = FCString::Atof(*F[3]), Gap1 = FCString::Atof(*F[4]);
	const float WaterZ = FCString::Atof(*F[5]), CloudZ = FCString::Atof(*F[6]);
	const float Ca = FMath::Cos(FMath::DegreesToRadians(Az)), Sa = FMath::Sin(FMath::DegreesToRadians(Az));
	const FVector2D Dir(Ca, -Sa);   // 谷の奥へ向かう向き（UE = (x, −y)）
	auto Spawn = [&](const FVector& Loc, const FRotator& Rot, const FVector& Scale, UMaterialInterface* M) -> UStaticMeshComponent*
	{
		FActorSpawnParameters SP;
		SP.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AStaticMeshActor* A = W->SpawnActor<AStaticMeshActor>(Loc, Rot, SP);
		if (!A) { return nullptr; }
		UStaticMeshComponent* C = A->GetStaticMeshComponent();
		C->SetMobility(EComponentMobility::Movable);
		C->SetStaticMesh(Plane);
		C->SetMaterial(0, M);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCastShadow(false);
		A->SetActorEnableCollision(false);
		A->SetActorScale3D(Scale);
		A->Tags.Add(FName(TEXT("CCK_PV")));
		PvActors.Add(A);
		return C;
	};
	// 水: 谷の底の板（口の少し手前から奥まで・幅は壁の下へ入るまで）。流れ = 奥 → 口
	const float Mid = R0 + 0.5f * Len;
	if (UStaticMeshComponent* C = Spawn(FVector(Dir.X * Mid * 100.f, Dir.Y * Mid * 100.f, WaterZ * 100.f), FRotator(0.f, -Az, 0.f), FVector(Len + 8.f, FMath::Max(Gap0, Gap1) + 50.f, 1.f), MW))
	{
		UMaterialInstanceDynamic* MID = UMaterialInstanceDynamic::Create(MW, this);
		MID->SetVectorParameterValue(TEXT("Flow"), FLinearColor(-Dir.X, -Dir.Y, XGearLookLB::P(TEXT("PvFlow"), 9.f), 1.f));
		MID->SetScalarParameterValue(TEXT("FlowGain"), XGearLookLB::P(TEXT("PvWaterGain"), 1.f));
		C->SetMaterial(0, MID);
		PvMIDs.Add(MID);
	}
	// 滝: 口の縦の板（水面 → 雲海の少し下）
	const float FallH = (WaterZ - CloudZ) + 10.f, FallW = Gap0 * 0.72f;
	Spawn(FVector(Dir.X * (R0 - 3.f) * 100.f, Dir.Y * (R0 - 3.f) * 100.f, (WaterZ - 0.5f * FallH) * 100.f), FRotator(90.f, -Az, 0.f), FVector(FallH, FallW, 1.f), MF);
	UE_LOG(LogTemp, Warning, TEXT("[CC-PV] 水と滝（PV 用だけ）xgear.CCPv %d = 置いた %d（水 = 長さ %.0f × 幅 %.0f m・z %.1f / 滝 = 幅 %.0f × 高さ %.0f m・口 = 中心から %.0f m・方位 %.0f°）"),
	       GXGearCCPv, PvActors.Num(), Len + 8.f, FMath::Max(Gap0, Gap1) + 50.f, WaterZ, FallW, FallH, R0, Az);
}

void AXGearCCBoardView::TickBoardV2()
{
	if (!bFirstTickDone || !IsKitBoard() || GetNetMode() == NM_DedicatedServer) { return; }
	UWorld* W = GetWorld();
	if (!W) { return; }
	FString Live = TEXT("-");
	if (const AXGearCCGameState* GS = AXGearCCGameState::Get(W))
	{
		Live = FString::Printf(TEXT("%d|%d|%d|%d|%d|%d|%d|L%d"), GS->MatchStartTime >= 0.f ? 1 : 0, int32(GS->CoreOwner), GS->bCoreContested ? 1 : 0, int32(GS->SubOwner0), int32(GS->SubOwner1),
			(GS->SubCapTeam0 >= 0 && GS->SubCapTeam0 != GS->SubOwner0) ? int32(GS->SubCapTeam0) : -1, (GS->SubCapTeam1 >= 0 && GS->SubCapTeam1 != GS->SubOwner1) ? int32(GS->SubCapTeam1) : -1,
			XGearCCCfg::LocalTeam(W));
	}
	const FString Key = FString::Printf(TEXT("%d|%d|%d|%.3f|%d|G%d|B%d"), BoardV2Eff(), GXGearCCCanyon, GXGearCCPv, GXGearCCGlowHold, GXGearCCSubWobble, LBGenNow, BlueCandIdx());
	const bool bKey = (Key != LastBoardV2Key), bLive = (Live != LastLiveKey);
	if (!bKey && !bLive) { return; }
	LastBoardV2Key = Key;
	LastLiveKey = Live;
	if (bKey)
	{
		namespace LBC = XGearTuning::LB::CC;
		bool bMpc = false;
		FLinearColor RbA(-1.f, -1.f, -1.f, -1.f), RbRoot(-1.f, -1.f, -1.f, -1.f), RbRidge(-1.f, -1.f, -1.f, -1.f);
		if (UMaterialParameterCollection* KM = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/XGear/CC/KitMaterials/MPC_XGearCCKit.MPC_XGearCCKit")))
		{
			if (UMaterialParameterCollectionInstance* KI = W->GetParameterCollectionInstance(KM))
			{
				const float LK = XGearLookLB::P(TEXT("CSeaLitK"), LBC::CSeaLitK), SK = XGearLookLB::P(TEXT("CSeaShadeK"), LBC::CSeaShadeK), RK = XGearLookLB::P(TEXT("RidgeK"), LBC::RidgeK);
				bMpc = KI->SetVectorParameterValue(FName(TEXT("CSeaA")), FLinearColor(XGearLookLB::P(TEXT("CSeaScale"), LBC::CSeaScale), XGearLookLB::P(TEXT("CSeaRelief"), LBC::CSeaRelief),
				                                                                  XGearLookLB::P(TEXT("CSeaDrift"), LBC::CSeaDrift), XGearLookLB::P(TEXT("CSeaDetail"), LBC::CSeaDetail)));
				KI->SetVectorParameterValue(FName(TEXT("CSeaLit")), FLinearColor(XGearLookLB::P(TEXT("CSeaLitR"), LBC::CSeaLitR) * LK, XGearLookLB::P(TEXT("CSeaLitG"), LBC::CSeaLitG) * LK, XGearLookLB::P(TEXT("CSeaLitB"), LBC::CSeaLitB) * LK, 1.f));
				KI->SetVectorParameterValue(FName(TEXT("CSeaShade")), FLinearColor(XGearLookLB::P(TEXT("CSeaShadeR"), LBC::CSeaShadeR) * SK, XGearLookLB::P(TEXT("CSeaShadeG"), LBC::CSeaShadeG) * SK, XGearLookLB::P(TEXT("CSeaShadeB"), LBC::CSeaShadeB) * SK, 1.f));
				KI->SetVectorParameterValue(FName(TEXT("CSeaRoot")), FLinearColor(XGearLookLB::P(TEXT("CSeaRootZ"), LBC::CSeaRootZ), XGearLookLB::P(TEXT("CSeaRootH"), LBC::CSeaRootH), XGearLookLB::P(TEXT("CSeaRootN"), LBC::CSeaRootN),
				                                                                   BoardV2On(4) ? XGearLookLB::P(TEXT("CSeaRootK"), LBC::CSeaRootK) : 0.f));
				KI->SetVectorParameterValue(FName(TEXT("RidgeCol")), FLinearColor(XGearLookLB::P(TEXT("RidgeR"), LBC::RidgeR) * RK, XGearLookLB::P(TEXT("RidgeG"), LBC::RidgeG) * RK, XGearLookLB::P(TEXT("RidgeB"), LBC::RidgeB) * RK, 1.f));
				KI->GetVectorParameterValue(FName(TEXT("CSeaA")), RbA);
				KI->GetVectorParameterValue(FName(TEXT("CSeaRoot")), RbRoot);
				KI->GetVectorParameterValue(FName(TEXT("RidgeCol")), RbRidge);
			}
		}
		UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] xgear.CCBoardV2 %d（実効 %d = 雲海 %s・山の影絵 %s・根元を雲へ %s・結晶の内側の光 %s・試合の状態 %s）｜ MPC から読み戻し: 雲海 尺 %.2f・陰影 %.1f・流れ %.1f m/s ｜ 根元 z %.0f m・高さ %.0f m・むら %.0f m・量 %.2f ｜ 山の色 %.3f, %.3f, %.3f%s"),
		       GXGearCCBoardV2, BoardV2Eff(), BoardV2On(1) ? TEXT("入") : TEXT("切"), BoardV2On(2) ? TEXT("入") : TEXT("切"), BoardV2On(4) ? TEXT("入") : TEXT("切"), BoardV2On(8) ? TEXT("入") : TEXT("切"), BoardV2On(16) ? TEXT("入") : TEXT("切"),
		       RbA.R, RbA.G, RbA.B, RbRoot.R, RbRoot.G, RbRoot.B, RbRoot.A, RbRidge.R, RbRidge.G, RbRidge.B, bMpc ? TEXT("") : TEXT(" ｜ 🔴 MPC に CSeaA が無い（18 を建て直す）"));
		ApplyCanyon();
		ApplyPv();
	}
	ApplyKitMaterials();
	// コアの染める灯（前から在る灯・足さない）の色を同じ状態から
	{
		static const FLinearColor StateCol[4] = { FLinearColor(0.88f, 0.90f, 0.94f), FLinearColor(0.10f, 0.35f, 1.0f), FLinearColor(1.0f, 0.10f, 0.25f), FLinearColor(0.75f, 0.45f, 0.95f) };
		const int32 M = CoreMarkEff();
		for (TActorIterator<APointLight> It(W); It; ++It)
		{
			if (!It->Tags.Contains(FName(TEXT("CCK_LB_CORELIGHT")))) { continue; }
			if (ULightComponent* LC = It->GetLightComponent()) { LC->SetLightColor(StateCol[FMath::Clamp(M, 0, 3)], /*bSRGB=*/true); }
		}
	}
	const FCCGlow CG = CoreGlow();
	UE_LOG(LogTemp, Warning, TEXT("[CC-BOARDV2] 制圧の見え: コア %d（0 中立・1 自分の側・2 相手・3 争奪）%s ｜ 試合の鍵 %s ｜ 内側の光の色 A %.2f, %.2f, %.2f・B %.2f, %.2f, %.2f ｜ 確認部屋の見本 xgear.CCMarkState %d・xgear.CCIsleState %d ｜ 揺れを止める %.2f"),
	       CG.State, CG.bWobble ? TEXT("（揺れる）") : TEXT(""), *Live, CG.A.R, CG.A.G, CG.A.B, CG.B.R, CG.B.G, CG.B.B, GXGearCCMarkState, GXGearCCIsleState, GXGearCCGlowHold);
}

'''
    s = rep(s, "void AXGearCCBoardView::ApplyCloudFog()\n{\n", NEW.lstrip("\n") + "void AXGearCCBoardView::ApplyCloudFog()\n{\n", "BoardView")
    out.append((p, cr, s))
    for p, cr, s in out:
        save(p, cr, s)
    print("p227 ok: %d files" % len(out))


if __name__ == "__main__":
    main()
