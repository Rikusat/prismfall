# -*- coding: utf-8 -*-
"""HUD4 段 C の直し（コードを読んで見つけた）: リスポーン待ちの間に R でストアを開くと、ストアの画面（幕・板）と「倒されました」・数が
   同じ上の層（HudListTop）に入る。一覧の中は「板 → 線 → 字」の順に描く = リスポーン待ちの字がストアの幕と板の上に出る。
   → ストアの開いた画面は 3 段目の層（HudListStore = 上の層の更に上）へ。すりガラスの暗さは重ねて合成（1 − (1 − 前)(1 − 0.6)）。
   + 実キーのリグ xgear.CCStoreRig 2 = 自機を倒して（リグの killme）待ちの間に 1 巡（xgear.CCRespawnSec を長くして使う）。
     キーの段ごとに「倒れ中 はい / いいえ」の行を出す（h4_store_check.py --resp で全部「はい」を確かめる）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

W = "XGearCCHudWidget.h"
w = load(W)
w = rep(w, "\tvoid ClearList() { List.Reset(); Top.Reset(); }\n", "\tvoid ClearList() { List.Reset(); Top.Reset(); Store.Reset(); }\n")
w = rep(w, "\tvoid SetTop(FXGearCCHudList&& In) { Top = MoveTemp(In); }",
        "\tvoid SetStore(FXGearCCHudList&& In) { Store = MoveTemp(In); }   // 🔴 HUD4 段 C: 3 段目の層 = R のストアの画面（リスポーン待ちの字より上）\n"
        "\tvoid SetTop(FXGearCCHudList&& In) { Top = MoveTemp(In); }")
w = rep(w, "\tFXGearCCHudList Top;   // 🔴 HUD4 段 B: 上の層\n", "\tFXGearCCHudList Top;   // 🔴 HUD4 段 B: 上の層\n\tFXGearCCHudList Store;   // 🔴 HUD4 段 C: 3 段目の層（R のストアの画面）\n")
save(W, w)

WC = "XGearCCHudWidget.cpp"
wc = load(WC)
wc = rep(wc, "\tif (Top.Num() > 0) { L = PaintList(Top, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }   // 🔴 HUD4 段 B: 上の層 = HUD の字より上\n",
         "\tif (Top.Num() > 0) { L = PaintList(Top, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }   // 🔴 HUD4 段 B: 上の層 = HUD の字より上\n"
         "\tif (Store.Num() > 0) { L = PaintList(Store, G, Out, L + 1, NPlate, NIcon, NSkill, NGlassP); }   // 🔴 HUD4 段 C: 3 段目 = R のストアの画面（リスポーン待ちの字より上）\n")
save(WC, wc)

HH = "XGearCCHUD.h"
hh = load(HH)
hh = rep(hh, "\tFXGearCCHudList HudListTop;", "\tFXGearCCHudList HudListStore;   // 🔴 HUD4 段 C: 3 段目の層（R のストアの画面）= 上の層（リスポーン待ち）の字より上\n\tFXGearCCHudList HudListTop;")
save(HH, hh)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tHudListTop.Reset();   // 🔴 HUD4 段 B: 上の層\n", "\tHudListTop.Reset();   // 🔴 HUD4 段 B: 上の層\n\tHudListStore.Reset();   // 🔴 HUD4 段 C: 3 段目\n")
s = rep(s, "HudW->SetTop(MoveTemp(HudListTop)); }", "HudW->SetTop(MoveTemp(HudListTop)); HudW->SetStore(MoveTemp(HudListStore)); }")
s = rep(s, "\t\tGL = &HudListTop;\n\t\tGH4Dim = FMath::Max(GH4Dim, 0.6f);",
        "\t\tGL = &HudListStore;   // 🔴 HUD4 段 C: 3 段目（リスポーン待ちの「倒されました」・数より上）\n"
        "\t\tGH4Dim = 1.f - (1.f - GH4Dim) * (1.f - 0.6f);   // 🔴 段 C: 重ねて合成（リスポーン待ちの板 0.62 の上 = 0.85）")
save(L, s)

G = "XGearCCGameMode.cpp"
g = load(G)
g = rep(g, "\tTEXT(\"CC HUD4 段 B: 1 = ストアのガワを実キーの経路で 1 巡（R・2・Esc・1 の長押し・R・カーソル・右と左の長押し・G の長押しとタップ・Esc × 3）。HUD4 が描かれてから 3 秒で始める\"), ECVF_Cheat);",
        "\tTEXT(\"CC HUD4 段 B: 1 = ストアのガワを実キーの経路で 1 巡（R・2・Esc・1 の長押し・R・カーソル・右と左の長押し・G の長押しとタップ・Esc × 3）。HUD4 が描かれてから 3 秒で始める / 2 = 段 C: 3 秒で自機を倒し（リグの killme）、1.5 秒後からリスポーン待ちの間に同じ 1 巡（xgear.CCRespawnSec 30 と使う）\"), ECVF_Cheat);")
g = rep(g, "\t\tStoreRigLive = XGearCCCfg::Hud4Live() ? StoreRigLive + Dt : 0.f;\n\t\tif (StoreRigLive < 3.f) { return; }\n",
        "\t\tconst float PrevLive = StoreRigLive;\n"
        "\t\tStoreRigLive = XGearCCCfg::Hud4Live() ? StoreRigLive + Dt : 0.f;\n"
        "\t\tif (GXGearCCStoreRig == 2)   // 🔴 HUD4 段 C: リスポーン待ちの間に 1 巡\n"
        "\t\t{\n"
        "\t\t\tif (PrevLive < 3.f && StoreRigLive >= 3.f) { VfxDo(TEXT(\"killme\")); UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 自機を倒した（リグの killme）・倒れ中 %s\"), P->bDead ? TEXT(\"はい\") : TEXT(\"いいえ\")); }\n"
        "\t\t\tif (StoreRigLive < 4.5f) { return; }\n"
        "\t\t\tif (!P->bDead) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 🔴 倒れていない = 待ちの間の試しにならない（終わる）\")); GXGearCCStoreRig = 0; StoreRigLive = 0.f; return; }\n"
        "\t\t}\n"
        "\t\telse if (StoreRigLive < 3.f) { return; }\n")
g = rep(g, "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] %.1f 秒 %s\"), S.T, S.Name);\n",
        "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] %.1f 秒 %s\"), S.T, S.Name);\n"
        "\t\t\tif (GXGearCCStoreRig == 2) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 倒れ中 %s ｜ %.1f 秒\"), P->bDead ? TEXT(\"はい\") : TEXT(\"いいえ\"), S.T); }   // 🔴 段 C\n")
save(G, g)
commit()
print("OK c4 store layer + rig 2")
