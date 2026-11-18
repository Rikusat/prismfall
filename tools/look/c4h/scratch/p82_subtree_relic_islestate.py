# -*- coding: utf-8 -*-
"""C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5 = サブ拠点はレリックではなく結晶）: C++ の口 3 つ。
  ① xgear.CCRelic の既定 1 → 0（RELIC_01 を CORE CONQUEST から外す = docs/70 の決まり: 資産もコードも残す・CFG で戻す）。0 の間は生成もしない（1 / 2 にしたら生成する）。
  ② xgear.CCSubTree（樹の大きさの段）= 18 が焼いたタグ CCK_SUBTREE_<n> の物を n == 段のときだけ見せる（0 = 樹なし = 前の見え。CCK_SUBTREE_0 = 樹を出さないときだけ見せる物）。
     ShowKitActor の結晶 v2（CCK_CRYS2）の規則より先に判定する。値が変わったら ApplySubTree が配り直し、段ごとに数えて [CC-SUBTREE] に印字する。
  ③ xgear.CCIsleState（中州の状態の色の試しの口・制圧の規則は C-3）= 類 ISL_*_MARK*（高い印の材）・ISL_*_ZONE*（床の線の材）を状態の材へ。
     0 建てたまま / 1 両方青 / 2 両方赤 / 3 各中州をその側のチームの色（設計の y < 0 = A = 青 = SW）。[CC-ISLESTATE] に数を印字する。
  ④ ジオメトリ表示: 類 SUBTREE_* = サブ拠点（SUB）の色・ISL_*_MARK*/ZONE* は「含む」で読む（段ごとの襟の類 ISL_SW_MARK_T2 など）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
SUBTREE_DEFAULT = 2   # 🔴 仮の既定（設計の役の推しを読んでから決める = STATE に書く）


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


# ---------------------------------------------------------------- ① レリック
e = Patch("XGearCCExt.cpp")
e.rep('static int32 GXGearCCRelic = 1;\n',
      '// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: RELIC_01 を CORE CONQUEST から外す = 既定 0（0 の間は生成もしない）。資産・コード・配置ファイルの relic 行は残す（docs/70 §8 = CFG で戻せる）\n'
      'static int32 GXGearCCRelic = 0;\n')
e.rep('TEXT("CC 中州の宙に浮くレリック: 1 = 置く（既定）/ 0 = 隠す / 2 = 置くが動かさない（撮影用）"));',
      'TEXT("CC 中州の宙に浮くレリック: 0 = 置かない（既定・C-4H 段 7 = Ric 2026-11-18 サブ拠点は結晶）/ 1 = 置く（前の既定）/ 2 = 置くが動かさない（撮影用）"));')
e.rep('	for (FRelic& R : GRelics)\n	{\n		if (!R.bTried)\n		{\n			R.bTried = true;\n',
      '	for (FRelic& R : GRelics)\n	{\n		if (!R.bTried && GXGearCCRelic != 0)   // 🔴 C-4H 段 7: 既定 0 = 生成しない（1 / 2 にしたらその時に生成する）\n		{\n			R.bTried = true;\n')
e.rep('			for (const FPh& H : GPhs)\n			{\n				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 仮の形: %s = %s（発注 %s）・位置 (%.1f, %.1f, %.1f)m"), *H.Key, *H.What, *H.Order,\n',
      '			UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] レリック（RELIC_01）: 配置の行 %d ｜ xgear.CCRelic %d = %s（🔴 C-4H 段 7 = Ric 2026-11-18 docs/78 §5c.5: CORE CONQUEST から外す・資産とコードは残す = docs/70 §8）"),\n'
      '			       GRelics.Num(), GXGearCCRelic, GXGearCCRelic == 0 ? TEXT("置かない（既定）") : (GXGearCCRelic == 2 ? TEXT("置く・動かさない") : TEXT("置く（前の既定）")));\n'
      '			for (const FPh& H : GPhs)\n			{\n				UE_LOG(LogTemp, Warning, TEXT("[CC-EXT] 仮の形: %s = %s（発注 %s）・位置 (%.1f, %.1f, %.1f)m"), *H.Key, *H.What, *H.Order,\n')
e.save()

# ---------------------------------------------------------------- ② ③ ④ GameMode
g = Patch("XGearCCGameMode.cpp")
g.rep('static int32 GXGearCCKitSDF = -1;\n',
      '// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: サブ拠点の結晶の樹の大きさの段（18 が焼いたタグ CCK_SUBTREE_<段>）\n'
      'static int32 GXGearCCSubTree = %d;\n'
      'static FAutoConsoleVariableRef CVarXGearCCSubTree(TEXT("xgear.CCSubTree"), GXGearCCSubTree,\n'
      '	TEXT("CC サブ拠点の結晶の樹（C-4H 段 7）: 0 = 出さない（前 = レリックの中州・xgear.CCRelic 1 と組で前の見え）/ 1・2・3 = 大きさの段（既定 = CC の推し・Ric が部屋で選ぶ）"));\n'
      '// 🔴 C-4H 段 7: 中州の状態の色の試しの口（制圧の規則は C-3）= 外環から状態が読めるかを測る・確認部屋の見本\n'
      'static int32 GXGearCCIsleState = 0;\n'
      'static FAutoConsoleVariableRef CVarXGearCCIsleState(TEXT("xgear.CCIsleState"), GXGearCCIsleState,\n'
      '	TEXT("CC 中州の状態の色の見本（C-4H 段 7・規則は C-3）: 0 建てたまま（中立）/ 1 両方青 / 2 両方赤 / 3 各中州をその側の色（SW = 青・NW = 赤）。類 ISL_*_MARK*・ISL_*_ZONE* の材を状態の材へ"));\n'
      'static int32 GXGearCCKitSDF = -1;\n' % SUBTREE_DEFAULT)
# ShowKitActor: 結晶 v2 の規則より先
g.rep('	// 🔴 L-B 段 1（結晶 v2）: 見せ方 5 = v2 の類（CRYSTAL2・CORE2）を出し、前の類（CRYSTAL・CORE）の見えを隠す（CORE の当たりは残る = 隠しても当たる）\n'
      '	if (A->Tags.Contains(FName(TEXT("CCK_CRYS2")))) { return CrystalLookEff() == 5; }\n',
      '	// 🔴 C-4H 段 7: サブ拠点の結晶の樹（18 が焼いたタグ CCK_SUBTREE_<段>）= xgear.CCSubTree がその段のときだけ見せる（0 = 樹を出さないときだけ見せる物）。結晶 v2 の規則より先\n'
      '	for (const FName& T : A->Tags)\n'
      '	{\n'
      '		const FString TS = T.ToString();\n'
      '		if (TS.StartsWith(TEXT("CCK_SUBTREE_"))) { return GXGearCCSubTree == FCString::Atoi(*TS.RightChop(12)); }\n'
      '	}\n'
      '	// 🔴 L-B 段 1（結晶 v2）: 見せ方 5 = v2 の類（CRYSTAL2・CORE2）を出し、前の類（CRYSTAL・CORE）の見えを隠す（CORE の当たりは残る = 隠しても当たる）\n'
      '	if (A->Tags.Contains(FName(TEXT("CCK_CRYS2")))) { return CrystalLookEff() == 5; }\n')
# Tick: 段が変わったら配り直す
g.rep('	if (LastKitAsset != GXGearCCKitAsset || LastCrystalDup != GXGearCCCrystalDup)\n'
      '	{\n'
      '		LastKitAsset = GXGearCCKitAsset;\n'
      '		LastCrystalDup = GXGearCCCrystalDup;\n'
      '		ApplyKitAssets();\n'
      '	}\n',
      '	if (LastKitAsset != GXGearCCKitAsset || LastCrystalDup != GXGearCCCrystalDup)\n'
      '	{\n'
      '		LastKitAsset = GXGearCCKitAsset;\n'
      '		LastCrystalDup = GXGearCCCrystalDup;\n'
      '		ApplyKitAssets();\n'
      '	}\n'
      '	if (LastSubTree != GXGearCCSubTree)   // 🔴 C-4H 段 7: サブ拠点の結晶の樹の段\n'
      '	{\n'
      '		LastSubTree = GXGearCCSubTree;\n'
      '		ApplySubTree();\n'
      '	}\n')
# ApplySubTree の本体 = ApplyKitAssets の前
g.rep('void AXGearCCGameMode::ApplyKitAssets()\n{\n',
      'void AXGearCCGameMode::ApplySubTree()\n'
      '{\n'
      '	// 🔴 C-4H 段 7（Ric 2026-11-18・docs/78 §5c.5）: サブ拠点の結晶の樹 = タグ CCK_SUBTREE_<段> の物を ShowKitActor の規則で配り、段ごとに数えて印字する\n'
      '	//    （「切り替えた」と書いて重なっている / 消えているを作らない = ApplyKitAssets と同じ作法）\n'
      '	int32 NBy[4] = { 0, 0, 0, 0 }, NShownBy[4] = { 0, 0, 0, 0 }, NBad = 0;\n'
      '	for (TActorIterator<AActor> It(GetWorld()); It; ++It)\n'
      '	{\n'
      '		int32 Tier = -1;\n'
      '		for (const FName& T : It->Tags)\n'
      '		{\n'
      '			const FString TS = T.ToString();\n'
      '			if (TS.StartsWith(TEXT("CCK_SUBTREE_"))) { Tier = FCString::Atoi(*TS.RightChop(12)); break; }\n'
      '		}\n'
      '		if (Tier < 0) { continue; }\n'
      '		const bool bShow = ShowKitActor(*It);\n'
      '		It->SetActorHiddenInGame(!bShow);\n'
      '		if (Tier > 3) { ++NBad; continue; }\n'
      '		++NBy[Tier];\n'
      '		NShownBy[Tier] += bShow ? 1 : 0;\n'
      '	}\n'
      '	UE_LOG(LogTemp, Warning, TEXT("[CC-SUBTREE] サブ拠点の結晶の樹 xgear.CCSubTree %d ｜ 樹を出さないときの物 %d/%d・段 1 %d/%d・段 2 %d/%d・段 3 %d/%d（出している/在る）%s"),\n'
      '	       GXGearCCSubTree, NShownBy[0], NBy[0], NShownBy[1], NBy[1], NShownBy[2], NBy[2], NShownBy[3], NBy[3],\n'
      '	       NBad > 0 ? *FString::Printf(TEXT("・🔴 段の番号が 0〜3 の外 %d 個"), NBad) : TEXT(""));\n'
      '}\n\n'
      'void AXGearCCGameMode::ApplyKitAssets()\n{\n')
# 材の配り直しの鍵に中州の状態を足す
g.rep('	if (bFirstTickDone && (LastKitMark != GXGearCCKitMark || LastMarkState != GXGearCCMarkState || LastKitSDF != GXGearCCKitSDF\n',
      '	if (bFirstTickDone && (LastKitMark != GXGearCCKitMark || LastMarkState != GXGearCCMarkState || LastKitSDF != GXGearCCKitSDF || LastIsleState != GXGearCCIsleState\n')
g.rep('		LastMarkState = GXGearCCMarkState;\n',
      '		LastMarkState = GXGearCCMarkState;\n'
      '		LastIsleState = GXGearCCIsleState;   // 🔴 C-4H 段 7\n')
# 材の分岐: 中州の印と床の線
g.rep('	int32 NMarked = 0, NState = 0, NStateMiss = 0, NOrig = 0, NSdfOn = 0, NSdfOff = 0;\n',
      '	int32 NMarked = 0, NState = 0, NStateMiss = 0, NOrig = 0, NSdfOn = 0, NSdfOff = 0;\n'
      '	int32 NIsleBlue = 0, NIsleRed = 0, NIsleMiss = 0;   // 🔴 C-4H 段 7: 中州の状態の色の見本（xgear.CCIsleState）\n')
g.rep('			if (Use) { ++NState; } else { ++NStateMiss; }\n		}\n',
      '			if (Use) { ++NState; } else { ++NStateMiss; }\n		}\n'
      '		else if (GXGearCCIsleState > 0 && Cls.StartsWith(TEXT("ISL_")) && (Cls.Contains(TEXT("_MARK")) || Cls.Contains(TEXT("_ZONE"))))\n'
      '		{\n'
      '			// 🔴 C-4H 段 7: 中州の状態の色の見本（制圧の規則は C-3）。3 = 各中州をその側の色: 設計の y < 0（UE の Y > 0）= A = 青 = SW\n'
      '			const bool bZone = Cls.Contains(TEXT("_ZONE"));\n'
      '			const bool bBlue = (GXGearCCIsleState == 1) || (GXGearCCIsleState == 3 && It->GetComponentsBoundingBox().GetCenter().Y > 0.0);\n'
      '			Use = StateMat(bBlue ? TEXT("BLUE") : TEXT("RED"), bZone ? TEXT("ZONE") : TEXT("MARK"));\n'
      '			if (!Use) { ++NIsleMiss; } else if (bBlue) { ++NIsleBlue; } else { ++NIsleRed; }\n'
      '		}\n')
g.rep('	// C-2N-C: コアの見せ方と状態の読み戻し（材から読む = 書いたつもりで終えない）\n',
      '	UE_LOG(LogTemp, Warning, TEXT("[CC-ISLESTATE] xgear.CCIsleState %d（0 中立 / 1 両方青 / 2 両方赤 / 3 SW 青・NW 赤）｜ 中州の印と床の線: 青 %d・赤 %d%s"),\n'
      '	       GXGearCCIsleState, NIsleBlue, NIsleRed, NIsleMiss > 0 ? *FString::Printf(TEXT("・🔴 状態の材が無い %d（18 を建て直す）"), NIsleMiss) : TEXT(""));\n'
      '	// C-2N-C: コアの見せ方と状態の読み戻し（材から読む = 書いたつもりで終えない）\n')
# ジオメトリ表示
g.rep('			else if (GCls.StartsWith(TEXT("ISL_")) && GCls.EndsWith(TEXT("_MARK"))) { GUse = TEXT("MARK"); }\n'
      '			else if (GCls.StartsWith(TEXT("ISL_")) && GCls.EndsWith(TEXT("_ZONE"))) { GUse = TEXT("ZONE"); }\n',
      '			else if (GCls.StartsWith(TEXT("ISL_")) && GCls.Contains(TEXT("_MARK"))) { GUse = TEXT("MARK"); }   // 🔴 C-4H 段 7: 段ごとの襟（ISL_SW_MARK_T2 など）も\n'
      '			else if (GCls.StartsWith(TEXT("ISL_")) && GCls.Contains(TEXT("_ZONE"))) { GUse = TEXT("ZONE"); }\n'
      '			else if (GCls.StartsWith(TEXT("SUBTREE_"))) { GUse = TEXT("SUB"); }   // 🔴 C-4H 段 7: サブ拠点の結晶の樹 = サブ拠点の色\n')
g.save()

h = Patch("XGearCCGameMode.h")
h.rep('	void ApplyKitAssets();\n',
      '	void ApplyKitAssets();\n'
      '	void ApplySubTree();                // 🔴 C-4H 段 7: サブ拠点の結晶の樹（xgear.CCSubTree）\n'
      '	int32 LastSubTree = -999;\n'
      '	int32 LastIsleState = -999;         // 🔴 C-4H 段 7: xgear.CCIsleState（中州の状態の色の見本）\n')
h.save()
print("ok p82")
