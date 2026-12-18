# -*- coding: utf-8 -*-
"""PKG1 計器 3 = 網の監査 pkg1b（tools/look/cc_final/net_audit_pkg1b.md）の直し。
  破 A-1: 前の VFX の道（xgear.CCFxSet 0）の「見せ弾が機体に当たった所の効果」に、透明の門と見通しの門が無かった（新しい道 CV:322 には在る）。
          = 見えない敵・透明の敵に味方の弾が当たった所が光で分かる。xgear.CCFxSet は Cheat の印の無い口 = 配る版でも ini で届く（計器が開けた道ではない・前から在った穴）。
          直し = 前の道にも同じ門。計器 = [CC-VFX-OLDHIT]（機体への当たり・門の外・出した・止めた）。前の作りへ戻す口 xgear.CCVfxOldHitGate 0（Cheat の印 = 配る版では置けない・許可表にも入れない）
  気づき 2: packages.txt を「今 在る物」から累計へ（GC で消えた物も載る）
  気づき 4: 製品の版の xgear.CCShotPair は 0 と 17 だけ受ける（口 1〜16 は表を通らない固定の口を置く・項目が全部退けられた枚が正しい名前で残る）
  気づき 5: 撮る口 17 の項目の確かめを開発の版でも記録する（置くのは止めない = 開発の版の空走りで「表の外」が S の行に出る）
  問い d : 輪の先読みは、描く一覧（GL）が在る回だけ数える（空の間に 30 回を使い切らない）
  表の文（a-3 の 1〜6）を実際の振る舞いに合わせた。"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep, ins_after, ins_before  # noqa: E402

# ---- XGearCCCombatView.cpp: 破 A-1 ----
P = load("XGearCCCombatView.cpp")
P = ins_before(P, "static int32 GXGearCCVfxFoeLos = 1;", [
    "// 🔴 PKG1（網の監査 pkg1b 破 A-1・N-10 の目）: 前の VFX の道（xgear.CCFxSet 0）の、見せ弾が機体に当たった所の効果にも、新しい道（下の bShow）と同じ門を掛ける。",
    "//    前 = 門なし = 見通しの無い敵・透明の敵に味方の弾が当たった所に効果が出た（位置を光で教える）。xgear.CCFxSet は Cheat の印の無い口 = 配る版でも ini で届く道だった。",
    "//    計器 [CC-VFX-OLDHIT] = 前の道で機体に当たった数・門の外の数・出した数・止めた数。0 = 前の作り（門なし = 再現用・Cheat の印 = 配る版では置けない）",
    "static int32 GXGearCCVfxOldHitGate = 1;",
    "static FAutoConsoleVariableRef CVarXGearCCVfxOldHitGate(TEXT(\"xgear.CCVfxOldHitGate\"), GXGearCCVfxOldHitGate, TEXT(\"CC PKG1（監査 pkg1b 破 A-1）: 前の VFX の道（xgear.CCFxSet 0）の機体への当たりの効果に、透明の門と見通しの門を掛ける。1 = 既定 / 0 = 前の作り（門なし = 再現用）\"), ECVF_Cheat);",
    "static int32 GCCOldHitPawn = 0, GCCOldHitOut = 0, GCCOldHitShownOut = 0, GCCOldHitHeld = 0;",
    "static float GCCOldHitLogT = -99.f;"])
A = "\t\t\tif (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, Hit.ImpactPoint, Hit.ImpactNormal, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, P != nullptr, Wp.SplashRM); } else\n\t\t\tFlashes.Add(F);\n"
assert P.count(A) == 1
P = P.replace(A,
              "\t\t\t{\n"
              "\t\t\t\tbool bOldShow = true;\n"
              "\t\t\t\tif (P)\n"
              "\t\t\t\t{\n"
              "\t\t\t\t\tconst bool bIn = !P->bDead && !P->IsLookGone() && XGearCCVfx::HitFlashGate(W, P, XGearCCCfg::LocalTeam(W));   // 新しい道と同じ門（透明・見通し）\n"
              "\t\t\t\t\t++GCCOldHitPawn;\n"
              "\t\t\t\t\tif (!bIn) { ++GCCOldHitOut; if (GXGearCCVfxOldHitGate != 0) { bOldShow = false; ++GCCOldHitHeld; } else { ++GCCOldHitShownOut; } }\n"
              "\t\t\t\t\tif (W->GetTimeSeconds() - GCCOldHitLogT > 5.f || W->GetTimeSeconds() < GCCOldHitLogT)\n"
              "\t\t\t\t\t{\n"
              "\t\t\t\t\t\tGCCOldHitLogT = W->GetTimeSeconds();\n"
              "\t\t\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-VFX-OLDHIT] 前の VFX の道: 機体への当たり %d・門の外 %d（門の外で出した %d・止めた %d）｜ xgear.CCVfxOldHitGate %d\"), GCCOldHitPawn, GCCOldHitOut, GCCOldHitShownOut, GCCOldHitHeld, GXGearCCVfxOldHitGate);\n"
              "\t\t\t\t\t}\n"
              "\t\t\t\t}\n"
              "\t\t\t\tif (bOldShow)\n"
              "\t\t\t\t{\n"
              "\t\t\t\t\tif (XGearCCVfx::On(W)) { XGearCCVfx::Hit(W, Hit.ImpactPoint, Hit.ImpactNormal, T.Team, XGearCCCfg::LocalTeam(W), T.Weapon, P != nullptr, Wp.SplashRM); } else\n"
              "\t\t\t\t\tFlashes.Add(F);\n"
              "\t\t\t\t}\n"
              "\t\t\t}\n")
save("XGearCCCombatView.cpp", P)

# ---- XGearCCGameMode.cpp: 項目の確かめを開発の版でも記録（置くのは止めない）----
P = load("XGearCCGameMode.cpp")
A = ("#if UE_BUILD_SHIPPING\n"
     "\t\tif (!XGearCCProbe::ShotCvarAllowed(N)) { continue; }")
assert P.count(A) == 1, P.count(A)
P = P.replace(A, "\t\tconst bool bAllowN = XGearCCProbe::ShotCvarAllowed(N);   // 開発の版でも記録する（S の行）= 空走りで表の外が見える。置くのを止めるのは製品の版だけ\n"
                 "\t\t(void)bAllowN;\n"
                 "#if UE_BUILD_SHIPPING\n"
                 "\t\tif (!bAllowN) { continue; }")
save("XGearCCGameMode.cpp", P)

# ---- XGearCCHUDLook.cpp: 先読みは描く一覧が在る回だけ ----
P = load("XGearCCHUDLook.cpp")
P = rep(P, "if (WarmN < GXGearCCH4RadialWarm)", "if (WarmN < GXGearCCH4RadialWarm && GL)   // 描く一覧が無い回は数えない（空の間に使い切らない = 監査 pkg1b 問い d）")
save("XGearCCHUDLook.cpp", P)

# ---- XGearCCProbe.cpp ----
P = load("XGearCCProbe.cpp")
# 表の文を振る舞いに合わせる（監査 pkg1b a-3 の 1〜6）と、注釈
P = rep(P, "//   🔴 入れる前に宣言と読む側を読む（網の監査 判-3）。見通しの門・規則・配る物を変える口（xgear.CCVfxFoeLos・CC5tP・CCTeamStateAll など）は入れない。",
        "//   🔴 入れる前に宣言と読む側を読む（網の監査 判-3）。監査 破-1 が名指しした 17 個（Cheat の印の付いた見通しの門・規則・配る物の口 = xgear.CCVfxFoeLos・CC5tP・CCTeamStateAll など）は入れない。\n"
        "\t//      表に在る規則の口（CCMatch・CCMatchSec・CCPreSec・CCEndgameSec・CCBots・CCBotPlayer・CCRole・CCTeamColor・SmokeSec）は Cheat の印の無い口 = 前から ini でも置ける・読むのは権限の側（1 人の世界か親）だけ（監査 pkg1b 破 A-2）。\n"
        "\t//      表の Cheat の印の口は 5 個（Shell・CCShotPair・CCShotList・CCShotBobT・CCHudMock）= 計器が新しく開ける口はこれだけ。")
P = rep(P, 'TEXT("自機の役割（0〜4）")', 'TEXT("役割（0〜4）。権限の側（1 人の世界か親）で、人が操る機体の全部の役割をこの番号にする・入ってきた人の希望の役にも使う")')
P = rep(P, 'TEXT("撮る口の番号（17 = 時間を止めた同じ瞬間に、項目ごとに見本の口を置いて撮って戻す）")', 'TEXT("撮る口の番号。製品の版は 0 と 17 だけ受ける（17 = 時間を止めた同じ瞬間に、項目ごとに見本の口を置いて撮って戻す）。撮る口が始まるのは 1 人の世界だけ")')
P = rep(P, 'TEXT("撮る口 17 の項目の一覧（名前@口=値）。項目の口もこの表を通る")', 'TEXT("撮る口 17 の項目の一覧（名前@口=値）。項目の口は、製品の版ではこの表（所 = shot）の名前だけ置く。開発の版は置いて、表の外を S の行に記録する")')
P = rep(P, 'TEXT("効果（VFX）の版。0 = 場の粒を止める（撮る間）")', 'TEXT("効果（VFX）の版。0 = 前の VFX の道の全部（場の粒・手触りなし）= 撮る間 世界を静かにする。権限の側の決着の間も読む")')
P = rep(P, 'TEXT("自チームの色（1 = 青 / 2 = 赤）= 手元の描く色だけ")', 'TEXT("チームの色の決め方（1 = 自チーム青 / 2 = 赤）。権限の側（1 人の世界か親）が全員へ配る色を替える。離れたクライアントで置いても何も起きない")')
P = rep(P, 'TEXT("HUD の見本の場面（1 試合の HUD / 2 R のストア / 3 リスポーン / 5 作戦会議）")', 'TEXT("HUD の見本の場面（1 試合の HUD / 2 R のストア / 3 リスポーン / 5 作戦会議）= 固定の数と名前で描く。5 は手元の作戦会議の状態（自分のロール 0）も書く")')
# 製品の版の撮る口は 0 と 17 だけ
A = "\t\t\t\telse if (Args.IsEmpty()) { Res = FString::Printf(TEXT(\"口・値なし = 読んだだけ = %s\"), *V->GetString()); bOk = true; }\n"
assert P.count(A) == 1
P = P.replace(A, A +
              "#if UE_BUILD_SHIPPING\n"
              "\t\t\t\telse if (Name.Equals(TEXT(\"xgear.CCShotPair\"), ESearchCase::IgnoreCase) && FCString::Atoi(*Args) != 0 && FCString::Atoi(*Args) != 17) { Res = TEXT(\"🔴 退けた（製品の版の撮る口は 0 と 17 だけ = 置いていない）\"); }\n"
              "#endif\n")
# packages.txt を累計へ
P = rep(P, "\t\tint32 LastPkN = -1;\n", "\t\tint32 LastPkN = -1;\n\t\tTSet<FString> PkSeen;   // 読んだ /Game のパッケージの累計（GC で消えた物も残す = 監査 pkg1b 気づき 2）\n")
A = ("\t\tTArray<FString> L;\n"
     "\t\tForEachObjectOfClass(UPackage::StaticClass(), [&L](UObject* O) { const FString Nm = O->GetName(); if (Nm.StartsWith(TEXT(\"/Game/\"))) { L.Add(Nm); } }, false);\n"
     "\t\tif (L.Num() == GPr.LastPkN) { return; }\n"
     "\t\tGPr.LastPkN = L.Num();\n"
     "\t\tL.Sort();\n")
assert P.count(A) == 1
P = P.replace(A,
              "\t\tForEachObjectOfClass(UPackage::StaticClass(), [](UObject* O) { const FString Nm = O->GetName(); if (Nm.StartsWith(TEXT(\"/Game/\"))) { GPr.PkSeen.Add(Nm); } }, false);\n"
              "\t\tif (GPr.PkSeen.Num() == GPr.LastPkN) { return; }   // 累計は減らない = 数が同じ = 中身も同じ\n"
              "\t\tGPr.LastPkN = GPr.PkSeen.Num();\n"
              "\t\tTArray<FString> L = GPr.PkSeen.Array();\n"
              "\t\tL.Sort();\n")
P = rep(P, "//     + <置き場>/packages.txt = 読んだ /Game のパッケージの一覧（5 秒ごと・数が変わった時）", "//     + <置き場>/packages.txt = 読んだ /Game のパッケージの累計の一覧（5 秒ごとに数え、増えた時に書き直す）")
# 項目の確かめの記録: 製品の版 = 退けた / 開発の版 = 表の外（置いた）
A = "\t\tconst FString Row = FString::Printf(TEXT(\"S|%s|🔴 退けた（撮る口 17 の項目・許可表の外 = 置いていない）\"), *Name);\n"
assert P.count(A) == 1
P = P.replace(A,
              "#if UE_BUILD_SHIPPING\n" + A +
              "#else\n"
              "\t\tconst FString Row = FString::Printf(TEXT(\"S|%s|🔴 表の外（撮る口の項目。製品の版では退ける = 置かない・開発の版は置いた）\"), *Name);\n"
              "#endif\n")
save("XGearCCProbe.cpp", P)
commit()
print("OK k3 audit")
