# -*- coding: utf-8 -*-
"""HUD4 段 B の直し（実キーのリグが導線の中で見つけた）: Esc でストアを閉じた同じ押しで「タイトルへ戻る？」も開いた。
   原因 = 入力の届く順。HUD（描く時）が Esc を読んでストアを閉じた後に、流れ（GameMode の Tick・WasInputKeyJustPressed）が同じ押しを次のフレームで読み、
   その時はもう「開いていない」= 戻る？を出した。ストアの外の段（試合を直に始める起動）では流れが試合の段でないので出なかった。
   → ストアが Esc を食べたフレームを覚え（3 フレーム）、流れの試合の Esc と確認部屋の Esc（シェルの一段戻る）はその間の Esc を読まない"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCCfg.h"
h = load(H)
h = rep(h, "\tbool StoreOpen();                   // R のストアの画面が開いている（HUD が毎フレーム置く・2 フレーム置かれなければ切れる）= 照準と射撃を止める・カーソルを出す\n",
        "\tbool StoreOpen();                   // R のストアの画面が開いている（HUD が毎フレーム置く・2 フレーム置かれなければ切れる）= 照準と射撃を止める・カーソルを出す\n"
        "\tvoid SetStoreEscEaten();            // ストアが Esc を食べた（閉じた）= このフレームから 3 フレームの間、流れと確認部屋の Esc は同じ押しを読まない\n"
        "\tbool StoreEscEaten();\n")
save(H, h)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static uint64 GXGearCCStoreOpenFrame = 0;\n", "static uint64 GXGearCCStoreOpenFrame = 0;\nstatic uint64 GXGearCCStoreEscFrame = 0;\n")
c = rep(c, "bool StoreOpen() { return GXGearCCStoreOpenFrame != 0 && GFrameCounter - GXGearCCStoreOpenFrame <= 2; }\n",
        "bool StoreOpen() { return GXGearCCStoreOpenFrame != 0 && GFrameCounter - GXGearCCStoreOpenFrame <= 2; }\n"
        "void SetStoreEscEaten() { GXGearCCStoreEscFrame = FMath::Max<uint64>(GFrameCounter, 1); }\n"
        "bool StoreEscEaten() { return GXGearCCStoreEscFrame != 0 && GFrameCounter - GXGearCCStoreEscFrame <= 3; }\n")
save(C, c)

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\telse if (Pr[5] && bStOpen) { bStOpen = false; ++StLogN[0]; UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE] Esc = 画面を閉じた\")); }",
        "\telse if (Pr[5] && bStOpen) { bStOpen = false; XGearCCCfg::SetStoreEscEaten(); ++StLogN[0]; UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE] Esc = 画面を閉じた\")); }")
save(L, s)

G = "XGearCCGameMode.cpp"
g = load(G)
g = rep(g, "\t\telse if (Pressed(EKeys::Escape) && !XGearCCCfg::StoreOpen()) {",
        "\t\telse if (Pressed(EKeys::Escape) && !XGearCCCfg::StoreOpen() && !XGearCCCfg::StoreEscEaten()) {")
save(G, g)

S = "XGearShell.cpp"
sh = load(S)
sh = rep(sh, "\t\tif (bEsc && !bEscLatch && !XGearCCCfg::StoreOpen())",
         "\t\tif (bEsc && !bEscLatch && !XGearCCCfg::StoreOpen() && !XGearCCCfg::StoreEscEaten())")
save(S, sh)
commit()
print("OK esc race")
