# -*- coding: utf-8 -*-
"""p248 — Ric 2026-11-23（docs/78 §5q）の直し 2 つ + 試合の頭の読み込み + docs/59 C-352 の計器:
   1. 争奪の揺れ: 周期を材の欄 GlowWobbleF（1 秒あたりの往復の数）にして C++ が書く = xgear.LBParam GlowWobbleSec=<秒> で部屋で動かせる。
      🔴 前の「3.6 秒で 1 往復」は実際は約 0.57 秒だった（UE の Sine ノードは周期 1 = sin(2π x)。2π / 3.6 を掛けていた = 1 / 0.573 秒）。
   2. 遠景の山: 遠い山塊（類 RIDGE1F・RIDGE2・RIDGE3）を盤面の原点から外へ（× RidgeFarR）・低く（雲の高さを軸に × RidgeFarZ）。暗さ = 類ごとの倍率を材の表（MPC RidgeGain）へ。
      xgear.CCRidgeFar 1（既定）/ 0 = 前の置き方。面を足さない = 重さは変わらない。
   3. 試合の頭の先読み: 素材つきの版（xgear.CCFxP1 の 16 の位）の効果 22 個と機体の部品 35 個は、16 の位が入のときだけ読む（部屋で入れたらその場で読む）。
   4. C-352 の計器: サーバーの入力の列の窓ごとの数（[CC-NETQ]）・最初の入力が届いた時の進み・クライアントの長いフレーム・わざと止める口（xgear.CCNetHitchMs = 試しの口）。運動は変えない。
   py -3 -X utf8 tools/look/cc_final/p248_wobble_ridge_preload_netq.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ---------------------------------------------------------------- content 18（材）
edit(os.path.join(REPO, "tools", "ue", "18_build_cc_kit.py"), [
    ('VER = "BETA-B3"', 'VER = "BETA-B4"'),
    ("GLOW_WOBBLE_HZ = 2.0 * math.pi / 3.6      # 🔴 β: 争奪 = 2 色の間をゆっくり揺れる（1 往復 3.6 秒）",
     "GLOW_WOBBLE_SEC = 2.4      # 🔴 p248（Ric 2026-11-23「往復を遅く」）: 争奪 = 2 色の間をゆっくり揺れる。1 往復の秒（材の欄 GlowWobbleF = 1 / 秒 を C++ が書く = xgear.LBParam GlowWobbleSec）\n"
     "#   🔴 前の版は「3.6 秒」と書いて 2π / 3.6 を掛けていたが、UE の Sine ノードは周期 1（sin(2π x)）= 実際は 3.6 / 2π = 約 0.57 秒で 1 往復だった（枚の時系列でも 3.6 秒の成分は無し）"),
    ("        live = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, gt, _k1(m, GLOW_WOBBLE_HZ, -3400, 2580), -3240, 2520), -3100, 2520),",
     "        gwf = _ex(m, unreal.MaterialExpressionScalarParameter, -3400, 2580, parameter_name=\"GlowWobbleF\", default_value=1.0 / GLOW_WOBBLE_SEC)      # p248: 1 秒あたりの往復の数（Sine の周期 1）\n"
     "        live = _add(m, _mul(m, _un(m, unreal.MaterialExpressionSine, _mul(m, gt, gwf, -3240, 2520), -3100, 2520),"),
    ('("CSeaA", CSEA_A), ("CSeaLit", CSEA_LIT), ("CSeaShade", CSEA_SHADE), ("CSeaRoot", CSEA_ROOT), ("RidgeCol", RIDGE_COL)):',
     '("CSeaA", CSEA_A), ("CSeaLit", CSEA_LIT), ("CSeaShade", CSEA_SHADE), ("CSeaRoot", CSEA_ROOT), ("RidgeCol", RIDGE_COL),\n'
     '                    # p248: 遠景の山の影絵の、類ごとの明るさの倍率（x = R1・y = R2・z = R3）。C++ が書く（山を遠くへ下げたとき、暗さを保つ）\n'
     '                    ("RidgeGain", (RIDGE_SIL_GAIN["RIDGE1"], RIDGE_SIL_GAIN["RIDGE2"], RIDGE_SIL_GAIN["RIDGE3"], 0.0))):'),
    ("    col = _mul(m, _mask(m, _mpc_vec(m, mpc, \"RidgeCol\", -700, -200), -560, -200, rr=True, gg=True, bb=True), _k1(m, float(gain), -560, -120), -420, -180)",
     "    # p248: 倍率 = 材の表（MPC RidgeGain）の、この類の成分（焼いた定数ではない = 実行時に動かせる）\n"
     "    gsel = {\"r\": dict(rr=True), \"g\": dict(gg=True), \"b\": dict(bb=True)}[gain]\n"
     "    col = _mul(m, _mask(m, _mpc_vec(m, mpc, \"RidgeCol\", -700, -200), -560, -200, rr=True, gg=True, bb=True), _mask(m, _mpc_vec(m, mpc, \"RidgeGain\", -700, -120), -560, -120, **gsel), -420, -180)"),
    ("            make_ridge_sil_mat(f\"M_CCK_{name}_{cls}_SIL\", mpc, RIDGE_SIL_GAIN[cls])",
     "            make_ridge_sil_mat(f\"M_CCK_{name}_{cls}_SIL\", mpc, {\"RIDGE1\": \"r\", \"RIDGE1F\": \"r\", \"RIDGE2\": \"g\", \"RIDGE3\": \"b\"}[cls])"),
])

# ---------------------------------------------------------------- 値
edit(os.path.join(X, "XGearTuning.h"), [
    ("\t\t\tconstexpr float RidgeK           = 1.f;\n",
     "\t\t\tconstexpr float RidgeK           = 1.f;\n"
     "\t\t\t//    p248（Ric 2026-11-23「遠くて小さくて暗い」）: 遠い山塊（R1〜R3）を盤面の原点から外へ（距離の倍率）・低く（雲の高さ RidgeFarZc m を軸にした高さの倍率）。\n"
     "\t\t\t//    暗さ = 類ごとの明るさの倍率（R1 は 1）。距離の倍率の上限 = 2.1（R3 の外の縁 6,500 m × 2.1 = 13,650 m < 雲の円盤 14,000 m）。切る = xgear.CCRidgeFar 0\n"
     "\t\t\tconstexpr float RidgeFarR        = 1.9f;\n"
     "\t\t\tconstexpr float RidgeFarZ        = 0.6f;\n"
     "\t\t\tconstexpr float RidgeFarZ1       = 1.0f;     // R1（いちばん近い山塊）だけに掛ける高さの倍率\n"
     "\t\t\tconstexpr float RidgeFarZc       = -60.f;\n"
     "\t\t\tconstexpr float RidgeFarG2       = 1.20f;\n"
     "\t\t\tconstexpr float RidgeFarG3       = 1.45f;\n"
     "\t\t\tconstexpr float RidgeNearG2      = 1.35f;    // 前の置き方の倍率（18 の RIDGE_SIL_GAIN と同じ値）\n"
     "\t\t\tconstexpr float RidgeNearG3      = 1.75f;\n"
     "\t\t\t//    p248（Ric 2026-11-23「往復を遅く」）: 争奪の揺れ = 1 往復の秒（前 = 約 0.57 秒）\n"
     "\t\t\tconstexpr float GlowWobbleSec    = 2.4f;\n"),
])

# ---------------------------------------------------------------- 盤面の見え
edit(os.path.join(X, "XGearCCBoardView.h"), [
    ("\tvoid ApplyCanyon();\n", "\tvoid ApplyCanyon();\n\tvoid ApplyRidgeFar();   // p248: 遠い山塊を外へ・低く（xgear.CCRidgeFar）\n"),
])
edit(os.path.join(X, "XGearCCBoardView.cpp"), [
    ("static int32 GXGearCCCamPillar = 1;\n",
     "static int32 GXGearCCRidgeFar = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCRidgeFar(TEXT(\"xgear.CCRidgeFar\"), GXGearCCRidgeFar,\n"
     "\tTEXT(\"CC 遠景の山（Ric 2026-11-23）: 1 = 既定 = 遠い山塊を外へ・低く（暗さは保つ）/ 0 = 前の置き方。値 = xgear.LBParam RidgeFarR（距離の倍率・1〜2.1）・RidgeFarZ（高さの倍率）・RidgeFarZ1・RidgeFarG2・RidgeFarG3\"));\n"
     "static int32 GXGearCCCamPillar = 1;\n"),
    ("TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d\"), BoardV2Eff(), GXGearCCCanyon, GXGearCCPv, GXGearCCGlowHold, GXGearCCSubWobble, LBGenNow, BlueCandIdx());",
     "TEXT(\"%d|%d|%d|%.3f|%d|G%d|B%d|R%d\"), BoardV2Eff(), GXGearCCCanyon, GXGearCCPv, GXGearCCGlowHold, GXGearCCSubWobble, LBGenNow, BlueCandIdx(), GXGearCCRidgeFar);"),
    ("\t\t\t\tKI->GetVectorParameterValue(FName(TEXT(\"CSeaA\")), RbA);\n",
     "\t\t\t\t{\n"
     "\t\t\t\t\t// p248: 山の類ごとの明るさの倍率（遠くへ下げたとき = 霧で淡くなる分、遠い輪を暗く寄せる）\n"
     "\t\t\t\t\tconst bool bFar = GXGearCCRidgeFar != 0 && BoardV2On(2);\n"
     "\t\t\t\t\tKI->SetVectorParameterValue(FName(TEXT(\"RidgeGain\")), FLinearColor(1.f, bFar ? XGearLookLB::P(TEXT(\"RidgeFarG2\"), LBC::RidgeFarG2) : LBC::RidgeNearG2,\n"
     "\t\t\t\t\t                                                                    bFar ? XGearLookLB::P(TEXT(\"RidgeFarG3\"), LBC::RidgeFarG3) : LBC::RidgeNearG3, 0.f));\n"
     "\t\t\t\t}\n"
     "\t\t\t\tKI->GetVectorParameterValue(FName(TEXT(\"CSeaA\")), RbA);\n"),
    ("\t\tApplyCanyon();\n\t\tApplyPv();\n\t}\n\tconst double LiveT0 = FPlatformTime::Seconds();",
     "\t\tApplyCanyon();\n\t\tApplyPv();\n\t\tApplyRidgeFar();\n\t}\n\tconst double LiveT0 = FPlatformTime::Seconds();"),
    ("\tMID->SetScalarParameterValue(TEXT(\"GlowHold\"), G.bWobble ? GXGearCCGlowHold : 0.f);\n",
     "\tMID->SetScalarParameterValue(TEXT(\"GlowHold\"), G.bWobble ? GXGearCCGlowHold : 0.f);\n"
     "\tMID->SetScalarParameterValue(TEXT(\"GlowWobbleF\"), 1.f / FMath::Clamp(XGearLookLB::P(TEXT(\"GlowWobbleSec\"), LBC::GlowWobbleSec), 0.2f, 30.f));   // p248: 1 往復の秒（材の Sine は周期 1）\n"),
    ("void AXGearCCBoardView::ApplyCanyon()\n{\n",
     "void AXGearCCBoardView::ApplyRidgeFar()\n"
     "{\n"
     "\t// p248（Ric 2026-11-23「遠くて（小さくて）暗い」）: 遠い山塊の類（RIDGE1F・RIDGE2・RIDGE3 = 18 が盤面の原点に置いた 1 つずつのメッシュ）を、\n"
     "\t//   盤面の原点から外へ（XY の倍率）・雲の高さを軸に低く（Z の倍率）。面は足さない。RIDGE1（山塊 + 手続きの台地 20 か所）は動かさない（台地が動く）\n"
     "\tnamespace LBC = XGearTuning::LB::CC;\n"
     "\tif (!IsKitBoard()) { return; }\n"
     "\tconst bool bFar = GXGearCCRidgeFar != 0 && BoardV2On(2);\n"
     "\tconst float KR = bFar ? FMath::Clamp(XGearLookLB::P(TEXT(\"RidgeFarR\"), LBC::RidgeFarR), 1.f, 2.1f) : 1.f;\n"
     "\tconst float KZ = bFar ? FMath::Clamp(XGearLookLB::P(TEXT(\"RidgeFarZ\"), LBC::RidgeFarZ), 0.15f, 1.5f) : 1.f;\n"
     "\tconst float KZ1 = bFar ? FMath::Clamp(XGearLookLB::P(TEXT(\"RidgeFarZ1\"), LBC::RidgeFarZ1), 0.15f, 1.5f) : 1.f;\n"
     "\tconst float ZcCm = LBC::RidgeFarZc * 100.f;\n"
     "\tint32 N = 0, NOff = 0;\n"
     "\tFString Rows;\n"
     "\tfor (TActorIterator<AStaticMeshActor> It(GetWorld()); It; ++It)\n"
     "\t{\n"
     "\t\tint32 Ring = 0;\n"
     "\t\tif (It->Tags.Contains(FName(TEXT(\"CCK_CLS_RIDGE1F\")))) { Ring = 1; }\n"
     "\t\telse if (It->Tags.Contains(FName(TEXT(\"CCK_CLS_RIDGE2\")))) { Ring = 2; }\n"
     "\t\telse if (It->Tags.Contains(FName(TEXT(\"CCK_CLS_RIDGE3\")))) { Ring = 3; }\n"
     "\t\tif (Ring == 0 || It->Tags.Contains(FName(TEXT(\"CCK_ASSET\")))) { continue; }\n"
     "\t\tUStaticMeshComponent* C = It->GetStaticMeshComponent();\n"
     "\t\tif (!C || !C->GetStaticMesh()) { continue; }\n"
     "\t\tif (!RidgeFarBase.Contains(*It)) { RidgeFarBase.Add(*It, It->GetActorTransform()); }\n"
     "\t\tconst FTransform T0 = RidgeFarBase[*It];\n"
     "\t\tif (!T0.GetLocation().IsNearlyZero(1.f) || !T0.GetScale3D().Equals(FVector::OneVector, 1e-3)) { ++NOff; }   // 18 は原点・倍率 1 で置く（違えば名指し）\n"
     "\t\tconst float Kz = KZ * (Ring == 1 ? KZ1 : 1.f);\n"
     "\t\tif (C->Mobility != EComponentMobility::Movable) { C->SetMobility(EComponentMobility::Movable); }\n"
     "\t\tIt->SetActorScale3D(T0.GetScale3D() * FVector(KR, KR, Kz));\n"
     "\t\tIt->SetActorLocation(T0.GetLocation() + FVector(0.f, 0.f, ZcCm * (1.f - Kz)));\n"
     "\t\tconst FBoxSphereBounds B = C->CalcBounds(C->GetComponentTransform());\n"
     "\t\tconst double RMaxM = FMath::Max(FMath::Abs(B.Origin.X) + B.BoxExtent.X, FMath::Abs(B.Origin.Y) + B.BoxExtent.Y) / 100.0, TopM = (B.Origin.Z + B.BoxExtent.Z) / 100.0, BotM = (B.Origin.Z - B.BoxExtent.Z) / 100.0;\n"
     "\t\tRows += FString::Printf(TEXT(\" ｜ R%d: 外の縁 %.0f m・頂 %.0f m・底 %.0f m\"), Ring, RMaxM, TopM, BotM);\n"
     "\t\t++N;\n"
     "\t}\n"
     "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-RIDGE] 遠景の山（p248・xgear.CCRidgeFar %d・山の影絵 %s）: 遠い山塊 %d 類 = 距離 × %.2f・高さ × %.2f（R1 はさらに × %.2f・軸 = 雲の高さ %.0f m）%s%s\"),\n"
     "\t       GXGearCCRidgeFar, BoardV2On(2) ? TEXT(\"入\") : TEXT(\"切\"), N, KR, KZ, KZ1, LBC::RidgeFarZc, *Rows, NOff > 0 ? TEXT(\" ｜ 🔴 原点・倍率 1 でない類が在る\") : TEXT(\"\"));\n"
     "}\n\n"
     "void AXGearCCBoardView::ApplyCanyon()\n{\n"),
])
edit(os.path.join(X, "XGearCCBoardView.h"), [
    ("\tvoid ApplyRidgeFar();   // p248: 遠い山塊を外へ・低く（xgear.CCRidgeFar）\n",
     "\tvoid ApplyRidgeFar();   // p248: 遠い山塊を外へ・低く（xgear.CCRidgeFar）\n"
     "\tTMap<TWeakObjectPtr<AActor>, FTransform> RidgeFarBase;   // 18 が置いた時の姿（切れば戻す）\n"),
])

# ---------------------------------------------------------------- 試合の頭の先読み（素材つきの版は 16 の位が入のときだけ）
edit(os.path.join(X, "XGearCCVfx.h"), [
    ("\tint32 Preload(class UWorld* W);",
     "\tint32 PreloadP3(class UWorld* W);   // p248: 素材つきの版（xgear.CCFxP1 の 16 の位）の効果だけ。16 の位が入のときだけ呼ぶ（切なら読まない = 試合の頭を重くしない）\n"
     "\tint32 Preload(class UWorld* W);"),
])
edit(os.path.join(X, "XGearCCVfx.cpp"), [
    ("\t                                TEXT(\"Hit2_Pulse\"), TEXT(\"Hit2_Heavy\"), TEXT(\"Hit2_Needle\"), TEXT(\"Hit2_Dart\"), TEXT(\"Hit2_Arc\"),\n"
     "\t                                TEXT(\"Kill3\"), TEXT(\"Hit3_Pulse\"), TEXT(\"Hit3_Heavy\"), TEXT(\"Hit3_Needle\"), TEXT(\"Hit3_Dart\"), TEXT(\"Hit3_Arc\"),   // p237\n"
     "\t                                TEXT(\"Tracer3_Pulse\"), TEXT(\"Tracer3_Heavy\"), TEXT(\"Tracer3_Needle\"), TEXT(\"Tracer3_Dart\"), TEXT(\"Tracer3_Arc\") };\n",
     "\t                                TEXT(\"Hit2_Pulse\"), TEXT(\"Hit2_Heavy\"), TEXT(\"Hit2_Needle\"), TEXT(\"Hit2_Dart\"), TEXT(\"Hit2_Arc\") };   // p248: 素材つきの版（Kill3・Hit3・Tracer3）は PreloadP3 へ\n"),
    ("\tPushTeamColors(W);\n\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 先読み: 効果の系 %d 個を読んだ（無い %d 種）・%.0f ms\"), N, NMissing - NMiss0, (FPlatformTime::Seconds() - T0) * 1000.0);\n\treturn N;\n}\n",
     "\tPushTeamColors(W);\n\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 先読み: 効果の系 %d 個を読んだ（無い %d 種）・%.0f ms\"), N, NMissing - NMiss0, (FPlatformTime::Seconds() - T0) * 1000.0);\n\treturn N;\n}\n\n"
     "int32 PreloadP3(UWorld* W)\n"
     "{\n"
     "\t// p248: 素材つきの版（爆発のコマ送り・当たり・弾の尾の絵）= xgear.CCFxP1 の 16 の位が入のときだけ読む（前は切でも試合の頭で読んでいた = +0.33 秒）\n"
     "\tif (!On(W)) { return 0; }\n"
     "\tconst double T0 = FPlatformTime::Seconds();\n"
     "\tint32 N = 0, NMiss0 = NMissing;\n"
     "\tstatic const TCHAR* Team3[] = { TEXT(\"Kill3\"), TEXT(\"Hit3_Pulse\"), TEXT(\"Hit3_Heavy\"), TEXT(\"Hit3_Needle\"), TEXT(\"Hit3_Dart\"), TEXT(\"Hit3_Arc\"),\n"
     "\t                                TEXT(\"Tracer3_Pulse\"), TEXT(\"Tracer3_Heavy\"), TEXT(\"Tracer3_Needle\"), TEXT(\"Tracer3_Dart\"), TEXT(\"Tracer3_Arc\") };\n"
     "\tfor (const TCHAR* Nm : Team3) { for (int32 t = 0; t < 2; ++t) { if (Load(GameP(Nm, t, 0), TEXT(\"\"))) { ++N; } } }\n"
     "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 先読み（素材つきの版・16 の位）: 効果の系 %d 個を読んだ（無い %d 種）・%.0f ms\"), N, NMissing - NMiss0, (FPlatformTime::Seconds() - T0) * 1000.0);\n"
     "\treturn N;\n"
     "}\n"),
])
edit(os.path.join(X, "XGearCCCombatView.h"), [
    ("\tbool bWreckLoaded = false;\n", "\tbool bWreckLoaded = false;\n\tbool bP3Loaded = false;   // p248: 素材つきの版（16 の位）の効果と機体の部品を読んだ\n\tvoid LoadP3Assets();\n"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\tTickWreck(DeltaSeconds);   // docs/93 P1 ①\n",
     "\tif (bWreckLoaded && !bP3Loaded && (XGearCCCfg::FxP1() & 16) != 0 && XGearCCVfx::On(W)) { LoadP3Assets(); }   // p248: 16 の位が入になった時だけ（試合の頭でも・部屋で入れた時でも）\n"
     "\tTickWreck(DeltaSeconds);   // docs/93 P1 ①\n"),
    ("\t\t// p237: 機体が割れた部品（content 22 の UXGearCCVfxBuild::BuildAssets が作る・ロールごとに 7 個）\n"
     "\t\tPartMeshes.Reset();\n",
     "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n"
     "\t\t{\n"
     "\t\t\tUE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 残骸の資産が無い（メッシュ %d・材 味方 %d・材 相手 %d・写し %d / %d）= content の工程 22 を回す\"), WreckMesh ? 1 : 0, WreckMatA ? 1 : 0, WreckMatF ? 1 : 0, GhostMat ? 1 : 0, GhostMatF ? 1 : 0);\n"
     "\t\t}\n"
     "\t}\n"
     "}\n\n"
     "void AXGearCCCombatView::LoadP3Assets()\n"
     "{\n"
     "\t// p248: 素材つきの版（xgear.CCFxP1 の 16 の位）の物 = 効果 22 個 + 機体が割れた部品。16 の位が切の間は読まない（前は切でも試合の頭で読んでいた）\n"
     "\tif (bP3Loaded) { return; }\n"
     "\t{\n"
     "\t\tbP3Loaded = true;\n"
     "\t\tconst double T0p = FPlatformTime::Seconds();\n"
     "\t\tXGearCCVfx::PreloadP3(GetWorld());\n"
     "\t\t// p237: 機体が割れた部品（content 22 の UXGearCCVfxBuild::BuildAssets が作る・ロールごとに 7 個）\n"
     "\t\tPartMeshes.Reset();\n"),
    ("\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 機体が割れた部品（p237）: 読めた %d 個・無い %d 個（ロール %d × 7）%s\"), PartMeshes.Num(), NPartMiss, XGearCC::RoleCount(),\n"
     "\t\t       NPartMiss > 0 ? TEXT(\" ｜ 🔴 無いロールは前のかけらで出す（content の工程 22 を回す）\") : TEXT(\"\"));\n"
     "\t\tif (!WreckMesh || !WreckMatA || !WreckMatF || !GhostMat || !GhostMatF)\n"
     "\t\t{\n"
     "\t\t\tUE_LOG(LogTemp, Error, TEXT(\"[CC-VFX] 🔴 残骸の資産が無い（メッシュ %d・材 味方 %d・材 相手 %d・写し %d / %d）= content の工程 22 を回す\"), WreckMesh ? 1 : 0, WreckMatA ? 1 : 0, WreckMatF ? 1 : 0, GhostMat ? 1 : 0, GhostMatF ? 1 : 0);\n"
     "\t\t}\n",
     "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX] 機体が割れた部品（p237・p248 = 16 の位が入のときだけ読む）: 読めた %d 個・無い %d 個（ロール %d × 7）・効果と合わせて %.0f ms%s\"), PartMeshes.Num(), NPartMiss, XGearCC::RoleCount(),\n"
     "\t\t       (FPlatformTime::Seconds() - T0p) * 1000.0, NPartMiss > 0 ? TEXT(\" ｜ 🔴 無いロールは前のかけらで出す（content の工程 22 を回す）\") : TEXT(\"\"));\n"),
])

# ---------------------------------------------------------------- docs/59 C-352 の計器（運動は変えない）
edit(os.path.join(X, "XGearCCMovement.h"), [
    ("\tint64 NetGapJump = 0;                             // 30 刻みを越える抜けを飛ばした回数\n",
     "\tint64 NetGapJump = 0;                             // 30 刻みを越える抜けを飛ばした回数\n"
     "\t// 🔴 p248（docs/59 C-352 の計器）: 診断だけ。運動は読まない・複製しない・口を足さない。窓 = 機体が [CC-NETQ] の行を出すたびに 0 へ戻す\n"
     "\tint64 QwN = 0, QwSum = 0, QwEmpty = 0, QwGuess = 0, QwSkip = 0, QwLate = 0, QwLateSum = 0;   // 列の深さを見た回数・深さの和・空だった回数・当て推量の刻み・待った刻み・遅れて捨てた数・その遅れの和（刻み）\n"
     "\tint32 QwMin = 9999, QwMax = 0, QwLateMax = 0, QwGuessRunMax = 0;\n"
     "\tint32 GuessRun = 0;                               // 続けて当て推量で踏んだ刻み（列に入力が戻ったら 0）\n"
     "\tint64 NetGuessRuns = 0;                           // 当て推量の区間の数（累計）\n"
     "\tbool bFirstInSeen = false;                        // 最初の入力が届いた（その時の進みを 1 行出す）\n"
     "\tint32 CliFrameOver50 = 0, CliHitchDone = 0;       // 自機: 50 ms を越えたフレーム（窓）・わざと止めた回数\n"
     "\tfloat CliFrameMaxMs = 0.f;                        // 自機: いちばん長いフレーム（窓）\n"
     "\tvoid ResetNetQWindow() { QwN = QwSum = QwEmpty = QwGuess = QwSkip = QwLate = QwLateSum = 0; QwMin = 9999; QwMax = QwLateMax = QwGuessRunMax = 0; CliFrameOver50 = 0; CliFrameMaxMs = 0.f; }\n"),
])
edit(os.path.join(X, "XGearCCMovement.cpp"), [
    ("static int32 GXGearCCWallLog = 0;\n",
     "// 🔴 p248（docs/59 C-352・試しの口）: クライアントの自機のフレームをわざと止める（ゲームスレッドを眠らせる）= 止まった後にサーバーの入力の列が戻るかを測る。出荷の版では閉じる\n"
     "static float GCCNetHitchMs = 0.f;\n"
     "static FAutoConsoleVariableRef CVarCCNetHitchMs(TEXT(\"xgear.CCNetHitchMs\"), GCCNetHitchMs, TEXT(\"CC test (C-352): stall the owning client's game thread for this many ms (0 = off). With xgear.CCNetHitchAt / CCNetHitchN / CCNetHitchEvery\"), ECVF_Cheat);\n"
     "static float GCCNetHitchAt = 30.f;\n"
     "static FAutoConsoleVariableRef CVarCCNetHitchAt(TEXT(\"xgear.CCNetHitchAt\"), GCCNetHitchAt, TEXT(\"CC test (C-352): client world seconds of the first stall (default 30)\"), ECVF_Cheat);\n"
     "static int32 GCCNetHitchN = 1;\n"
     "static FAutoConsoleVariableRef CVarCCNetHitchN(TEXT(\"xgear.CCNetHitchN\"), GCCNetHitchN, TEXT(\"CC test (C-352): number of stalls (default 1)\"), ECVF_Cheat);\n"
     "static float GCCNetHitchEvery = 10.f;\n"
     "static FAutoConsoleVariableRef CVarCCNetHitchEvery(TEXT(\"xgear.CCNetHitchEvery\"), GCCNetHitchEvery, TEXT(\"CC test (C-352): seconds between stalls (default 10)\"), ECVF_Cheat);\n"
     "static int32 GXGearCCWallLog = 0;\n"),
    ("\tInQueue.Add(In);\n\tif (InQueue.Num() > CCNetQueueMax)\n",
     "\tInQueue.Add(In);\n"
     "\tif (!bFirstInSeen)\n"
     "\t{\n"
     "\t\t// p248（C-352 の計器）: 最初の入力が届いた時、サーバーが当て推量でどこまで先へ進んでいたか（番号 ≤ 最後に使った番号 の入力は遅れとして捨てる）\n"
     "\t\tbFirstInSeen = true;\n"
     "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] サーバー %s: 最初の入力が届いた = 番号 %u ｜ その時: 最後に使った番号 %u（= 当て推量で先へ進んだ刻み）・待った貸し %d / %d・始まりの溜めを待った刻み %d・くり返した刻み %lld・待った刻み %lld\"),\n"
     "\t\t       GetOwner() ? *GetOwner()->GetName() : TEXT(\"?\"), In.Seq, AckSeq, SkipDebt, CCNetQueueMax, RebufferWait, NetStarve, NetSkip);\n"
     "\t}\n"
     "\tif (InQueue.Num() > CCNetQueueMax)\n"),
    ("\twhile (InQueue.Num() > 0 && InQueue[0].Seq <= AckSeq) { InQueue.RemoveAt(0); ++NetLate; }   // 当て推量で済ませた番号が遅れて届いた\n",
     "\twhile (InQueue.Num() > 0 && InQueue[0].Seq <= AckSeq)   // 当て推量で済ませた番号が遅れて届いた\n"
     "\t{\n"
     "\t\tconst int32 LateBy = int32(AckSeq - InQueue[0].Seq);   // p248（計器）: 何刻み遅れたか\n"
     "\t\tInQueue.RemoveAt(0); ++NetLate;\n"
     "\t\t++QwLate; QwLateSum += LateBy; QwLateMax = FMath::Max(QwLateMax, LateBy);\n"
     "\t}\n"
     "\t{ const int32 Qn = InQueue.Num(); ++QwN; QwSum += Qn; QwMin = FMath::Min(QwMin, Qn); QwMax = FMath::Max(QwMax, Qn); if (Qn == 0) { ++QwEmpty; } }   // p248（計器）: 列の深さ\n"),
    ("\t\tSkipRun = 0;\n\t\tif (!bWasExtra && InQueue.Num() > CCNetHighWater",
     "\t\tSkipRun = 0;\n\t\tGuessRun = 0;   // p248（計器）\n\t\tif (!bWasExtra && InQueue.Num() > CCNetHighWater"),
    ("\t\t++NetSkip;\n\t\treturn 0;   // 列が空 = 踏まずに待つ",
     "\t\t++NetSkip;\n\t\t++QwSkip;   // p248（計器）\n\t\treturn 0;   // 列が空 = 踏まずに待つ"),
    ("\tbGuess = true;\n\treturn 1;\n}\n",
     "\tbGuess = true;\n"
     "\t++QwGuess; if (GuessRun++ == 0) { ++NetGuessRuns; } QwGuessRunMax = FMath::Max(QwGuessRunMax, GuessRun);   // p248（計器）\n"
     "\treturn 1;\n}\n"),
    ("\tconst float Total = FMath::Min(DeltaTime, 0.25f);\n",
     "\tif (NetMode == ECCNetMode::ClientOwn)\n"
     "\t{\n"
     "\t\t// p248（C-352 の計器）: 自機の長いフレーム（12 刻み = 0.1 秒を越えた分の入力は作られない = サーバーから見ると入力が止まる）\n"
     "\t\tconst float FrMs = DeltaTime * 1000.f;\n"
     "\t\tCliFrameMaxMs = FMath::Max(CliFrameMaxMs, FrMs);\n"
     "\t\tif (FrMs > 50.f) { ++CliFrameOver50; }\n"
     "\t\tif (GCCNetHitchMs > 0.f && CliHitchDone < GCCNetHitchN && GetWorld() && GetWorld()->GetTimeSeconds() >= GCCNetHitchAt + float(CliHitchDone) * GCCNetHitchEvery)\n"
     "\t\t{\n"
     "\t\t\t++CliHitchDone;\n"
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] 自機 %s: わざと止める %.0f ms（%d / %d 回目・xgear.CCNetHitchMs = 試しの口）｜ t=%.2f・送った入力の番号 %u\"),\n"
     "\t\t\t       GetOwner() ? *GetOwner()->GetName() : TEXT(\"?\"), GCCNetHitchMs, CliHitchDone, GCCNetHitchN, GetWorld()->GetTimeSeconds(), InSeq);\n"
     "\t\t\tFPlatformProcess::Sleep(GCCNetHitchMs / 1000.f);\n"
     "\t\t}\n"
     "\t}\n"
     "\tconst float Total = FMath::Min(DeltaTime, 0.25f);\n"),
])
edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("\t\t\tMove->NetCorrWinMaxCm = 0.f;\n\t\t\tMove->NetErrWinMaxCm = 0.f;\n\t\t}\n\t\telse if (Want == EM::ServerRemote)\n\t\t{\n",
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] 自機 %s ｜ この窓: いちばん長いフレーム %.1f ms・50 ms を越えたフレーム %d ｜ 累計: 1 フレームの上限（12 刻み）を越えて作らなかった入力 %lld・わざと止めた %d 回\"),\n"
     "\t\t\t       *GetName(), Move->CliFrameMaxMs, Move->CliFrameOver50, Move->NetStepCapped, Move->CliHitchDone);\n"
     "\t\t\tMove->ResetNetQWindow();\n"
     "\t\t\tMove->NetCorrWinMaxCm = 0.f;\n\t\t\tMove->NetErrWinMaxCm = 0.f;\n\t\t}\n\t\telse if (Want == EM::ServerRemote)\n\t\t{\n"
     "\t\t\t// 🔴 p248（docs/59 C-352 の計器）: 入力の列の、この窓（5 秒）の数。貸しが上限に張り付いて列が空のまま = 当て推量 → 遅れて捨てる のくり返しを名指す\n"
     "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-NETQ] サーバー %s ｜ この窓: 列の深さ 平均 %.2f（最小 %d・最大 %d）・空だった割合 %.1f%%・当て推量 %lld 刻み（続けて最大 %d）・待った %lld 刻み・遅れて捨てた %lld 個（遅れ 平均 %.1f・最大 %d 刻み）｜ 累計: 当て推量の区間 %lld・貸し %d / 12・遅い時計の許し %d / 2\"),\n"
     "\t\t\t       *GetName(), Move->QwN > 0 ? double(Move->QwSum) / double(Move->QwN) : 0.0, Move->QwMin == 9999 ? 0 : Move->QwMin, Move->QwMax, Move->QwN > 0 ? 100.0 * double(Move->QwEmpty) / double(Move->QwN) : 0.0,\n"
     "\t\t\t       Move->QwGuess, Move->QwGuessRunMax, Move->QwSkip, Move->QwLate, Move->QwLate > 0 ? double(Move->QwLateSum) / double(Move->QwLate) : 0.0, Move->QwLateMax, Move->NetGuessRuns, Move->SkipDebt, Move->ClockAllow);\n"
     "\t\t\tMove->ResetNetQWindow();\n"),
])
print("p248 ok")
