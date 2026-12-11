# -*- coding: utf-8 -*-
# tune8 3 回目: 網の監査（tools/look/cc_final/net_audit_tune8_r3.md =「このまま通してよい」）の軽い指摘の直し。
#   軽い 1 = 「この刻みを試作の式で踏んだ」の旗が、宙の刻み（ProtoEnter を呼ばない）で古い値のまま残り、着地の刻みに 1 回だけ跳ね返る道 → 旗をやめ、刻みの番号（SimSteps）を控えて比べる
#   軽い 2 = 突進を始めた刻み（DashT が立つのは ProtoEnter の後）の壁と区画で跳ね返る道 → 跳ね返りの側に DashT <= 0 を足す
#   軽い 3 = 測りのリグ xgear.CCProtoWrap が、試作の口が切でも・bot が操る機体でも働いた → 試作が掛かっている機体だけ + 入れた時と切った時に 1 行
#   軽い 6 = 古いコメント
#   判断できない 1 の証人 = 同じ種の試合（bot だけ）が「敵の拠点の区画の円」の行を踏んだ数を、10 秒ごとの行の横に別の札で出す（比べる道具は [CC-DIGEST] と [CC-MATCH] だけを読む = 一致の判定には入らない）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

T = tp.TAB
NL = tp.NL

s = tp.load("XGearCCMovement.h")
s = tp.rep(s, T + "bool bProtoPulse = false, bProtoStepThis = false;", T + "bool bProtoPulse = false;" + NL + T + "int64 ProtoStepMark = -1;   // この刻みを試作の式で踏んだ時の刻みの番号（SimSteps）。跳ね返りの側が「今の刻みと同じか」を見る = 宙・飛行の刻みで古い値が効かない")
s = tp.rep(s, "// 🔴 tune8 3 回目: 周期の時計（Space を押してからの秒・離すと 0）・今 周期の加速の中か・この刻みを試作の式で踏むか", "// 🔴 tune8 3 回目: 周期の時計（Space を押してからの秒・離すと 0）・今 周期の加速の中か")
s = tp.rep(s, "// 壁: Space の間だけ跳ね返す（true = 跳ね返した = 前の壁の応答を通らない）", "// 壁: 跳ね返す（組 0〜5 = Space の間だけ・組 6〜8 = Space なしでも。true = 跳ね返した = 前の壁の応答を通らない）")
tp.save("XGearCCMovement.h", s)

s = tp.load("XGearCCMovement.cpp")
a = T + "bProtoStepThis = bOk;   // 🔴 tune8 3 回目: Space なしの跳ね返りの門（宙・飛行・突進の刻みでは偽）"
s = tp.rep(s, a, T + "ProtoStepMark = bOk ? SimSteps : -1;   // 🔴 tune8 3 回目: 跳ね返りの門 = 「この刻みを試作の式で踏んだ」の印（刻みの番号）。宙の刻みはここを通らない = 番号が古いまま = 跳ね返りの側で弾く")
a = T + "const bool bLive = (bProtoBoost || (Proto.bBounceAlways && bProtoStepThis)) && !bDropping && !bFlying;"
assert s.count(a) == 2, s.count(a)
s = s.replace(a, T + "const bool bLive = (bProtoBoost || Proto.bBounceAlways) && ProtoStepMark == SimSteps && !bDropping && !bFlying && DashT <= 0.f;   // この刻みを試作の式で踏んだ時だけ（宙から着地した刻み・突進を始めた刻みは跳ね返さない = 監査 tune8 3 回目 軽い 1・2）")
s = tp.rep(s, T + "// 🔴 tune8 3 回目: Space を押していなくても跳ね返る組（bBounceAlways）= この刻みを試作の式で踏んだ時（宙・飛行・突進の刻みは別）。組 0〜5 = 前のまま（Space の間だけ）",
           T + "// 🔴 tune8 3 回目: Space を押していなくても跳ね返る組（bBounceAlways）。組 0〜5 = Space の間だけ")
s = tp.rep(s, "// 壁（縁の落下止めも）: Space で浮いている間だけ跳ね返る（Ric の答え）。", "// 壁（縁の落下止めも）: 組 0〜5 = Space で浮いている間だけ跳ね返る（Ric の答え）・組 6〜8 = Space なしでも（Ric 2026-12-12）。")
s = tp.rep(s, "// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し、内向きの速度を消す（サーバーも予測も同じ式）",
           "// 🔴 段 3（docs/89 §13.4-15）: 相手の拠点の区画には入れない = 刻みの終わりで区画の縁へ押し戻し、内向きの速度を消す（サーバーも予測も同じ式）。🔴 tune8 3 回目: 操作の試作が掛かっている機体だけ、押し戻した後に「消す」の代わりに跳ね返す")
tp.save("XGearCCMovement.cpp", s)

s = tp.load("XGearCCPawn.cpp")
a = "FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A) { GCCProtoWrap = (A.Num() >= 2) ? (A[0] + TEXT(\":\") + A[1]) : FString(); }));"
assert s.count(a) == 1, s.count(a)
b = ("FConsoleCommandWithArgsDelegate::CreateLambda([](const TArray<FString>& A)" + NL
     + T * 2 + "{" + NL
     + T * 3 + "GCCProtoWrap = (A.Num() >= 2) ? (A[0] + TEXT(\":\") + A[1]) : FString();" + NL
     + T * 3 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-PROTO-WRAP] 測りの踏み車 = %s（試作が掛かっている自機だけ・盤面の y が 2 つ目を越えたら 1 つ目へ戻す）\"), GCCProtoWrap.IsEmpty() ? TEXT(\"切\") : *GCCProtoWrap);" + NL
     + T * 2 + "}));")
s = s.replace(a, b)
s = tp.rep(s, T * 2 + "if (IsLocallyControlled() && !GCCProtoWrap.IsEmpty())", T * 2 + "if (IsLocallyControlled() && Move && Move->bProto && !GCCProtoWrap.IsEmpty())   // 🔴 試作が掛かっている機体だけ（口が切・bot が操る機体・スタンドアロンでない世界では働かない = 監査 軽い 3）")
tp.save("XGearCCPawn.cpp", s)

s = tp.load("XGearCCBots.cpp")
a = (T + T + "S += FString::Printf(TEXT(\" %d:%.2f,%.2f,%.2f,%.3f,%.2f,%d\"), i, L.X, L.Y, L.Z, P->GetActorRotation().Yaw, P->HP, P->bDead ? 1 : 0);" + NL
     + T + "}" + NL
     + T + "UE_LOG(LogTemp, Warning, TEXT(\"%s\"), *S);")
assert s.count(a) == 1, s.count(a)
b = (a + NL
     + T + "// 🔴 tune8 3 回目（監査の証人）: 敵の拠点の区画の円へ押し戻された刻みの数（全機の合計）。同じ種の試合がこの行（運動の刻みの区画の所）を踏んだかの証人。別の札 = 比べる道具（[CC-DIGEST]・[CC-MATCH]）には入らない・読むだけ" + NL
     + T + "{" + NL
     + T * 2 + "int32 ZoneSum = 0, ZoneN = 0;" + NL
     + T * 2 + "for (int32 i = 0; i < Rules->NumHomes(); ++i) { if (const AXGearCCPawn* Pz = Rules->HomePawn(i)) { if (Pz->Move && Pz->Move->ZoneHits > 0) { ZoneSum += Pz->Move->ZoneHits; ++ZoneN; } } }" + NL
     + T * 2 + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-ZONE-WIT] t=%.2f 敵の拠点の区画の円へ押し戻された刻み 合計 %d（%d 機）\"), GS->Elapsed(), ZoneSum, ZoneN);" + NL
     + T + "}")
s = s.replace(a, b)
tp.save("XGearCCBots.cpp", s)
tp.commit()
print("r2 ok")
