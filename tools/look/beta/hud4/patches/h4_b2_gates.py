# -*- coding: utf-8 -*-
"""HUD4 段 B の差し込み 2（docs/100 §9.6・§9.7・store_v1 の README）: ストアのガワの口と、R の画面の間に止める物。
   R の画面 = 移動はできる・照準と射撃は止まる（マウスは選ぶのに使う）= 機体の TickAim でマウスを読まない・TickFireInput の左（射撃）と右（右クリックの技）を止める・カーソルを出す。
   試合中の Esc（タイトルへ戻る？）と確認部屋の Esc（一段戻る）= ストアが開いている間は出さない（Esc はストアを閉じる）。
   確認部屋の練習の口（1・2・3・R・G）= ストアのキーを優先（口 xgear.CCStoreKeysPractice 0 で練習の口へ）。実キーのリグ（練習の口のキーを試す）の間はストアのキーを止める（記録 1 行）。
   状態の口（確認部屋で全部の見え = 購入の仕組みは無い）= 残高・残高の増え・買った後・予約の並び・基金の埋まり・選ぶ品・開く・長押しの満ち・予約の動き（xgear.CCStoreRsvNow）・動きの遅さ。
   🔴 HUD4 のチームの色の口 xgear.CCHud4TeamTone（0 = 既定 = チームの色の候補 = 世界と同じ / 1 = 部品の青と赤）= Ric が決める（批評役 3 回目「青が淡い」）。
   開いているかの印はフレームの番号つき（HUD がそのフレームに描かなかったら 2 フレームで切れる = 画面の段へ移った後に残らない）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCCfg.h"
h = load(H)
h = rep(h, "\tvoid SetHud4Live(bool bLive);       // このフレームは HUD4 で描く（HUD がフレームの頭で置く）\n",
        "\tvoid SetHud4Live(bool bLive);       // このフレームは HUD4 で描く（HUD がフレームの頭で置く）\n"
        "\t// 🔴 HUD4（批評役 3 回目）: HUD4 のチームの色 = xgear.CCHud4TeamTone 0（既定）= TeamColor と同じ / 1 = 部品の青（78, 184, 232）と赤（232, 85, 114）\n"
        "\tint32 Hud4TeamTone();\n"
        "\tFLinearColor Hud4TeamColor(int32 Team, int32 LocalTeam);\n"
        "\t// 🔴 HUD4 段 B（docs/100 §9.6・§9.7）: ストアのガワ（手元だけ・購入の仕組みは無い）\n"
        "\tbool StoreOpen();                   // R のストアの画面が開いている（HUD が毎フレーム置く・2 フレーム置かれなければ切れる）= 照準と射撃を止める・カーソルを出す\n"
        "\tvoid SetStoreOpen(bool bOpen);\n"
        "\tint32 StoreKeysPractice();          // xgear.CCStoreKeysPractice（1 = 確認部屋でも 1・2・3・R・G はストア / 0 = 練習の口）\n"
        "\tbool StoreKeysOff();                // 実キーのリグ（練習の口のキーを試す）の間 = ストアのキーを止める\n"
        "\tvoid SetStoreKeysOff(bool bOff);\n"
        "\tint32 StoreBal();                   // xgear.CCStoreBal（残高の見え・−1 = ガワの既定 0）\n"
        "\tint32 StoreRate();                  // xgear.CCStoreRate（+N/s の見え・0 = 出さない）\n"
        "\tint32 StoreBought();                // xgear.CCStoreBought（買った後の見えのビット 1 = 1 番・2 = 2 番・4 = 3 番・−1 = ガワの状態）\n"
        "\tFString StoreRsv();                 // xgear.CCStoreRsv（予約の並び = 品の番号の字の並び 例 \"21\" = 2 番が #1・1 番が #2 / 空 = ガワの状態）\n"
        "\tint32 StoreFund();                  // xgear.CCStoreFund（基金の帯 = 埋まった区切り 0〜5・−1 = ガワの状態）\n"
        "\tint32 StoreSel();                   // xgear.CCStoreSel（選ぶ品 0〜2・−1 = ガワの状態）\n"
        "\tint32 StoreOpenForce();             // xgear.CCStoreOpen（1 = R の画面を開いたままの見え・0 = ガワの状態）\n"
        "\tfloat StoreHold();                  // xgear.CCStoreHold（長押しの輪の満ちの見え 0〜1・−1 = ガワの状態）\n"
        "\tint32 StoreRsvNow();                // xgear.CCStoreRsvNow（1〜3 = 値が変わった時にその品の予約を足す / 外す = 右長押しと同じ・動きを見る）\n"
        "\tfloat StoreFlySlow();               // xgear.CCStoreFlySlow（予約の動きの長さの倍率・既定 1 = 550 ms・撮る時に遅く）\n")
save(H, h)

C = "XGearCCCfg.cpp"
c = load(C)
c = rep(c, "static bool GXGearCCHud4Live = false;\n",
        "static bool GXGearCCHud4Live = false;\n"
        "static int32 GXGearCCHud4TeamTone = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCHud4TeamTone(TEXT(\"xgear.CCHud4TeamTone\"), GXGearCCHud4TeamTone, TEXT(\"CC HUD4: チームの色の調子。0 = 既定 = チームの色の候補（世界と同じ）/ 1 = HUD4 の部品の青（78, 184, 232）と赤（232, 85, 114）= 棒・得点・制圧の中身・ストアの輪（Ric が決める）\"));\n"
        "// 🔴 HUD4 段 B（Ric 2026-12-14・docs/100 §9.6・§9.7）: ストアのガワの口（確認部屋で全部の見えを見る = 状態を切り替える口・どれも描くだけ）\n"
        "static uint64 GXGearCCStoreOpenFrame = 0;\n"
        "static bool GXGearCCStoreKeysOff = false;\n"
        "static int32 GXGearCCStoreKeysPractice = 1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreKeysPractice(TEXT(\"xgear.CCStoreKeysPractice\"), GXGearCCStoreKeysPractice, TEXT(\"CC HUD4 段 B: 確認部屋の 1・2・3・R・G。1 = 既定 = ストアのキー（練習の口の青の候補・出撃点へ・落とし口の練習は止まる）/ 0 = 練習の口（ストアのキーは止まる）\"));\n"
        "static int32 GXGearCCStoreBal = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreBal(TEXT(\"xgear.CCStoreBal\"), GXGearCCStoreBal, TEXT(\"CC HUD4 段 B: ストアの残高の見え（HSH・−1 = 既定 = ガワの 0 = 3 つとも買えない見え）。描くだけ\"));\n"
        "static int32 GXGearCCStoreRate = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreRate(TEXT(\"xgear.CCStoreRate\"), GXGearCCStoreRate, TEXT(\"CC HUD4 段 B: 残高の増え +N/s の見え（0 = 既定 = 出さない）。描くだけ\"));\n"
        "static int32 GXGearCCStoreBought = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreBought(TEXT(\"xgear.CCStoreBought\"), GXGearCCStoreBought, TEXT(\"CC HUD4 段 B: 買った後の見え（ビット 1 = 1 番・2 = 2 番・4 = 3 番 = チェックの印 + 絵を 35 %・−1 = 既定 = ガワの状態）\"));\n"
        "static FString GXGearCCStoreRsv;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreRsv(TEXT(\"xgear.CCStoreRsv\"), GXGearCCStoreRsv, TEXT(\"CC HUD4 段 B: 予約の並びの見え（品の番号の字の並び 例 21 = 2 番が #1・1 番が #2・空 = 既定 = ガワの状態 = 右長押しで足す）\"));\n"
        "static int32 GXGearCCStoreFund = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreFund(TEXT(\"xgear.CCStoreFund\"), GXGearCCStoreFund, TEXT(\"CC HUD4 段 B: 基金の帯の見え（埋まった区切り 0〜5・−1 = 既定 = ガワの状態 = G 長押しで出る）\"));\n"
        "static int32 GXGearCCStoreSel = -1;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreSel(TEXT(\"xgear.CCStoreSel\"), GXGearCCStoreSel, TEXT(\"CC HUD4 段 B: 選ぶ品の見え（0〜2 = 1〜3 番・−1 = 既定 = ガワの状態）\"));\n"
        "static int32 GXGearCCStoreOpenForce = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreOpenForce(TEXT(\"xgear.CCStoreOpen\"), GXGearCCStoreOpenForce, TEXT(\"CC HUD4 段 B: 1 = R のストアの画面を開いたままの見え（照準と射撃も止まる）・0 = 既定 = R で開く\"));\n"
        "static float GXGearCCStoreHold = -1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreHold(TEXT(\"xgear.CCStoreHold\"), GXGearCCStoreHold, TEXT(\"CC HUD4 段 B: 長押しの輪の満ちの見え（0〜1・選んだ品の上に左長押しの輪・−1 = 既定 = ガワの状態）\"));\n"
        "static int32 GXGearCCStoreRsvNow = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreRsvNow(TEXT(\"xgear.CCStoreRsvNow\"), GXGearCCStoreRsvNow, TEXT(\"CC HUD4 段 B: 1〜3 = 値が変わった時にその品の予約を足す / 外す（右長押しと同じ = 弧で左下の口へ飛ぶ動きを見る）・0 = 既定\"));\n"
        "static float GXGearCCStoreFlySlow = 1.f;\n"
        "static FAutoConsoleVariableRef CVarXGearCCStoreFlySlow(TEXT(\"xgear.CCStoreFlySlow\"), GXGearCCStoreFlySlow, TEXT(\"CC HUD4 段 B: 予約の動きの長さの倍率（1 = 既定 = 浮く 150 ms + 弧 400 ms / 10 = 10 倍遅く = 撮って確かめる）\"));\n")
c = rep(c, "void SetHud4Live(bool bLive) { GXGearCCHud4Live = bLive; }\n",
        "void SetHud4Live(bool bLive) { GXGearCCHud4Live = bLive; }\n"
        "int32 Hud4TeamTone() { return GXGearCCHud4TeamTone; }\n"
        "FLinearColor Hud4TeamColor(int32 Team, int32 LocalTeam)\n"
        "{\n"
        "\tif (GXGearCCHud4TeamTone != 1) { return TeamColor(Team, LocalTeam); }\n"
        "\treturn TeamIsBlue(Team, LocalTeam) ? FLinearColor(0.0739f, 0.4878f, 0.8122f, 1.f) : FLinearColor(0.8122f, 0.0892f, 0.1701f, 1.f);   // 部品の青 (78, 184, 232)・赤 (232, 85, 114) の線形\n"
        "}\n"
        "bool StoreOpen() { return GXGearCCStoreOpenFrame != 0 && GFrameCounter - GXGearCCStoreOpenFrame <= 2; }\n"
        "void SetStoreOpen(bool bOpen) { GXGearCCStoreOpenFrame = bOpen ? FMath::Max<uint64>(GFrameCounter, 1) : 0; }\n"
        "int32 StoreKeysPractice() { return GXGearCCStoreKeysPractice; }\n"
        "bool StoreKeysOff() { return GXGearCCStoreKeysOff; }\n"
        "void SetStoreKeysOff(bool bOff) { GXGearCCStoreKeysOff = bOff; }\n"
        "int32 StoreBal() { return GXGearCCStoreBal; }\n"
        "int32 StoreRate() { return GXGearCCStoreRate; }\n"
        "int32 StoreBought() { return GXGearCCStoreBought; }\n"
        "FString StoreRsv() { return GXGearCCStoreRsv; }\n"
        "int32 StoreFund() { return GXGearCCStoreFund; }\n"
        "int32 StoreSel() { return GXGearCCStoreSel; }\n"
        "int32 StoreOpenForce() { return GXGearCCStoreOpenForce; }\n"
        "float StoreHold() { return GXGearCCStoreHold; }\n"
        "int32 StoreRsvNow() { return GXGearCCStoreRsvNow; }\n"
        "float StoreFlySlow() { return GXGearCCStoreFlySlow; }\n")
save(C, c)

P = "XGearCCPawn.cpp"
p = load(P)
p = rep(p, "\tconst bool bWant = XGearCCCfg::Aim().Mode != 0 && !IsFrozenByShell();\n\tCapRetryT -= GetWorld()->GetDeltaSeconds();",
        "\tconst bool bStore = IsLocallyControlled() && XGearCCCfg::StoreOpen();   // 🔴 HUD4 段 B: R のストアの画面 = マウスは選ぶのに使う（カーソルを出す）\n"
        "\tconst bool bWant = XGearCCCfg::Aim().Mode != 0 && !IsFrozenByShell() && !bStore;\n\tCapRetryT -= GetWorld()->GetDeltaSeconds();")
p = rep(p, "\telse if (!bWant && IsLocallyControlled() && XGearCCFlow::IsMenu() && !PC->bShowMouseCursor)",
        "\telse if (!bWant && IsLocallyControlled() && (XGearCCFlow::IsMenu() || bStore) && !PC->bShowMouseCursor)")
p = rep(p, "\t\tif (PC->PlayerInput)\n\t\t{\n\t\t\tMX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);",
        "\t\tif (PC->PlayerInput && !XGearCCCfg::StoreOpen())   // 🔴 HUD4 段 B: R のストアの画面 = 照準は止まる（今の向きのまま）\n\t\t{\n\t\t\tMX = PC->PlayerInput->GetRawKeyValue(EKeys::MouseX);")
p = rep(p, "\tbool bWant = PC->IsInputKeyDown(EKeys::LeftMouseButton);\n",
        "\tbool bWant = PC->IsInputKeyDown(EKeys::LeftMouseButton) && !XGearCCCfg::StoreOpen();   // 🔴 HUD4 段 B: R のストアの画面 = 射撃は止まる（左長押し = 買う見え）\n")
p = rep(p, "\tMove->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton);\n",
        "\tMove->bSkillAlt = PC->IsInputKeyDown(EKeys::RightMouseButton) && !XGearCCCfg::StoreOpen();   // 🔴 HUD4 段 B: 右長押し = 予約の見え\n")
save(P, p)

G = "XGearCCGameMode.cpp"
g = load(G)
g = rep(g, "\t\telse if (Pressed(EKeys::Escape)) { XGearCCSound::Play(XGearCCSound::EId::UiOpen,",
        "\t\telse if (Pressed(EKeys::Escape) && !XGearCCCfg::StoreOpen()) { XGearCCSound::Play(XGearCCSound::EId::UiOpen,")   # 🔴 HUD4 段 B: Esc = ストアを閉じる
g = rep(g, "\t\tif (!bEdge) { continue; }\n\t\t++KeyEdges[i];\n",
        "\t\tif (!bEdge) { continue; }\n"
        "\t\tif (!XGearCCCfg::StoreKeysOff() && XGearCCCfg::StoreKeysPractice() != 0 && XGearCCCfg::Hud4Live() && (i <= 2 || i == 6 || i == 14)) { continue; }   // 🔴 HUD4 段 B: 1・2・3・R・G = ストアのキー（口 xgear.CCStoreKeysPractice 0 = 練習の口）\n"
        "\t\t++KeyEdges[i];\n")
g = rep(g, "\t\tKeyStep = 0; KeyOk = 0; KeyNg = 0; KeyT = 0.f; bKeyHeld = false; KeyBad.Reset();",
        "\t\tKeyStep = 0; KeyOk = 0; KeyNg = 0; KeyT = 0.f; bKeyHeld = false; KeyBad.Reset();\n"
        "\t\tXGearCCCfg::SetStoreKeysOff(true);   // 🔴 HUD4 段 B: このリグは練習の口のキー（1・2・R・G）を試す = ストアのキーを止める（判定の後に戻す）\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-KEY-RIG] ストアのキーを止めた（リグの間だけ = 練習の口のキーを試す・xgear.CCStoreKeysPractice は触らない）\"));")
g = rep(g, "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-KEY-RIG] 判定 %s 実キーの経路",
        "\t\tXGearCCCfg::SetStoreKeysOff(false);   // 🔴 HUD4 段 B: ストアのキーを戻す\n"
        "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-KEY-RIG] 判定 %s 実キーの経路")
save(G, g)

S = "XGearShell.cpp"
sh = load(S)
sh = rep(sh, "\t\tif (bEsc && !bEscLatch)\n\t\t{\n\t\t\tRequestBack();\n\t\t}",
         "\t\tif (bEsc && !bEscLatch && !XGearCCCfg::StoreOpen())   // 🔴 HUD4 段 B: 確認部屋でストアが開いている = Esc はストアを閉じる（一段戻らない）\n\t\t{\n\t\t\tRequestBack();\n\t\t}")
if "#include \"XGearCCCfg.h\"" not in sh:
    sh = rep(sh, "#include \"GameFramework/PlayerInput.h\"", "#include \"XGearCCCfg.h\"   // 🔴 HUD4 段 B: ストアの画面が開いているか\n#include \"GameFramework/PlayerInput.h\"")
save(S, sh)

L = "XGearCCHUDLook.cpp"
s = load(L)
A0, A1 = "void AXGearCCHUD::DrawH4Top(", "void AXGearCCHUD::H4PostSync()"
i0, i1 = s.index(A0), s.index(A1)
mid = s[i0:i1]
n = mid.count("XGearCCCfg::TeamColor(")
assert n == 7, n   # CM と CT が同じ行に 2 つ
s = s[:i0] + mid.replace("XGearCCCfg::TeamColor(", "XGearCCCfg::Hud4TeamColor(") + s[i1:]
s = rep(s, "const FLinearColor Ksc = bKs ? Lift(XGearCCCfg::TeamColor(LookKillerTeam, Mine), 0.15f) : FLinearColor::White;",
        "const FLinearColor Ksc = bKs ? Lift(XGearCCCfg::Hud4TeamColor(LookKillerTeam, Mine), 0.15f) : FLinearColor::White;")
save(L, s)
commit()
print("OK b2 gates")
