# -*- coding: utf-8 -*-
"""C-4H 段 4（資産の報告 §11 の 2・3 = 任意）:
  3. xgear.CCColorRowRole = 色見本の列の機体の役割（0 = ASSAULT = 前と同じ / 3 = OPERATOR）。変えたら並べ直す
     = OPERATOR の発光の橙〜金とチーム色（青 / 赤）を、同じ灯・同じ場所で ASSAULT と入れ替えて比べる（框 O-1）。
  2. 仮の形の札: ph 行の発注の鍵（CC_TB_TOWER_01 など）の資産が見えている（タグ CCK_AKEY_<鍵> のアクタが隠れていない）なら札を出さない・数えない。
     ビットで組み込み前に戻すと資産が隠れる = 札も戻る。1 秒ごとに見直す。
全部の置換が 1 回ずつ当たることを先に確かめ、1 つでも外れたら何も書かない。"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SRC = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"
GM = os.path.join(SRC, "XGearCCGameMode.cpp")
EX = os.path.join(SRC, "XGearCCExt.cpp")

EDITS = {
    GM: [
        ('\tTEXT("CC: チーム色の見本を出撃点の前に並べる（0 = 無し / 1 = 並べる / 2 = 並べて自機を止める = 撮影用）"));\n',
         '\tTEXT("CC: チーム色の見本を出撃点の前に並べる（0 = 無し / 1 = 並べる / 2 = 並べて自機を止める = 撮影用）"));\n'
         'static int32 GXGearCCColorRowRole = 0;   // 🔴 C-4H 段 4: 色見本の列の機体の役割（OPERATOR の発光とチーム色の見分けを同じ灯で比べる = 框 O-1）\n'
         'static FAutoConsoleVariableRef CVarXGearCCColorRowRole(TEXT("xgear.CCColorRowRole"), GXGearCCColorRowRole,\n'
         '\tTEXT("CC: 色見本の列の機体の役割（0 = ASSAULT = 既定・前と同じ / 1 DEFENDER / 2 SUPPORT / 3 OPERATOR）。変えると並べ直す"));\n'
         'static int32 GLastColorRowRole = 0;\n'),
        ('\tif ((GXGearCCColorRow != 0) != bColorRow)\n\t{\n\t\tSetColorRow(GXGearCCColorRow != 0);\n\t}\n',
         '\tif ((GXGearCCColorRow != 0) != bColorRow)\n\t{\n\t\tSetColorRow(GXGearCCColorRow != 0);\n\t}\n'
         '\telse if (bColorRow && GXGearCCColorRowRole != GLastColorRowRole)\n\t{\n\t\tSetColorRow(true);   // 🔴 段 4: 列の役割を変えたら並べ直す\n\t}\n'),
        ('void AXGearCCGameMode::SetColorRow(bool bOn)\n{\n\tbColorRow = bOn;\n',
         'void AXGearCCGameMode::SetColorRow(bool bOn)\n{\n\tbColorRow = bOn;\n\tGLastColorRowRole = GXGearCCColorRowRole;\n'),
        ('\t\tD->RoleIdx = 0;\n\t\tD->GearKey = GearKeyForRole(0);\n\t\tD->bHasColorOverride = true;\n',
         '\t\tconst int32 RowRole = FMath::Clamp(GXGearCCColorRowRole, 0, 3);   // 🔴 段 4: 既定 0 = 前と同じ\n'
         '\t\tD->RoleIdx = RowRole;\n\t\tD->GearKey = GearKeyForRole(RowRole);\n\t\tD->bHasColorOverride = true;\n'),
    ],
    EX: [
        # 札の見直し（資産が見えている鍵）
        ('int32 XGearCCExt::NumPlaceholders()\n{\n',
         '// 🔴 C-4H 段 4: 資産へ替わった仮の形の札を出さない。ph 行の発注の文の中の鍵（CC_TB_TOWER_01 など）の資産が見えていれば札を出さない・数えない\n'
         'static TSet<FString> GAssetVisibleKeys;\n'
         'static double GAssetVisT = -1.0;\n'
         'static FString PhAssetKey(const FString& Order)\n'
         '{\n'
         '\tint32 I = Order.Find(TEXT("CC_"));\n'
         '\twhile (I != INDEX_NONE)\n'
         '\t{\n'
         '\t\tint32 J = I;\n'
         '\t\twhile (J < Order.Len() && (FChar::IsUpper(Order[J]) || FChar::IsDigit(Order[J]) || Order[J] == TCHAR(\'_\'))) { ++J; }\n'
         '\t\tconst FString K = Order.Mid(I, J - I);\n'
         '\t\tif (K.Len() >= 6 && FChar::IsDigit(K[K.Len() - 1]) && FChar::IsDigit(K[K.Len() - 2])) { return K; }\n'
         '\t\tI = Order.Find(TEXT("CC_"), ESearchCase::CaseSensitive, ESearchDir::FromStart, J);\n'
         '\t}\n'
         '\treturn FString();\n'
         '}\n'
         'static void RefreshAssetVisible(UWorld* W)\n'
         '{\n'
         '\tif (!W) { return; }\n'
         '\tconst double Now = W->GetTimeSeconds();\n'
         '\tif (GAssetVisT >= 0.0 && Now - GAssetVisT < 1.0) { return; }\n'
         '\tGAssetVisT = Now;\n'
         '\tGAssetVisibleKeys.Reset();\n'
         '\tfor (TActorIterator<AActor> It(W); It; ++It)\n'
         '\t{\n'
         '\t\tif (It->IsHidden()) { continue; }\n'
         '\t\tfor (const FName& T : It->Tags)\n'
         '\t\t{\n'
         '\t\t\tconst FString S = T.ToString();\n'
         '\t\t\tif (S.StartsWith(TEXT("CCK_AKEY_"))) { GAssetVisibleKeys.Add(S.Mid(9)); }\n'
         '\t\t}\n'
         '\t}\n'
         '}\n'
         'static bool PhReplacedByAsset(const FString& Order)\n'
         '{\n'
         '\tconst FString K = PhAssetKey(Order);\n'
         '\treturn !K.IsEmpty() && GAssetVisibleKeys.Contains(K);\n'
         '}\n'
         'int32 XGearCCExt::NumPlaceholders()\n{\n'),
        ('\tfor (const FPh& H : GPhs) { N += (H.Key == TEXT("PH_RELIC") || (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE")))) ? 0 : 1; }\n',
         '\tfor (const FPh& H : GPhs) { N += (H.Key == TEXT("PH_RELIC") || (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE"))) || PhReplacedByAsset(H.Order)) ? 0 : 1; }   // 🔴 段 4: 資産へ替わった札は数えない\n'),
        ('\tconst float MaxCm = GXGearCCPlaceholderM * M2Cm;\n\tint32 NDrawn = 0;\n',
         '\tconst float MaxCm = GXGearCCPlaceholderM * M2Cm;\n\tint32 NDrawn = 0;\n\tRefreshAssetVisible(PC->GetWorld());   // 🔴 段 4\n'),
        ('\t\tif (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE"))) { continue; }   // 🔴 段 3: 筒を撤去 = 札も出さない\n\t\tconst float D = float(FVector::Dist(CamLoc, H.PosUE));\n',
         '\t\tif (GXGearCCHatchFall != 0 && H.Key.EndsWith(TEXT("_CHUTE"))) { continue; }   // 🔴 段 3: 筒を撤去 = 札も出さない\n'
         '\t\tif (PhReplacedByAsset(H.Order)) { continue; }   // 🔴 段 4: 資産へ替わった = 札を出さない\n'
         '\t\tconst float D = float(FVector::Dist(CamLoc, H.PosUE));\n'),
    ],
}

out, bad = {}, []
for path, pairs in EDITS.items():
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            bad.append("%s: %d hits for %r" % (os.path.basename(path), n, old[:70]))
            continue
        s = s.replace(old, new)
    out[path] = (s, crlf)
if bad:
    print("ABORT (nothing written):")
    for b in bad:
        print("  ", b)
    sys.exit(1)
for path, (s, crlf) in out.items():
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    print("wrote", os.path.basename(path), "(CRLF)" if crlf else "(LF)")
print("ok")
