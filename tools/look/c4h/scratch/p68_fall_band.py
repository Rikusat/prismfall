# -*- coding: utf-8 -*-
"""C-4H 段 6（p66 の追い・hatch_k084_b45 の試し 6）: ブーストの斜めで 8.9m 運ばれ、結晶の輪の斜面（内部の床から 4.3m・r 31.7）に着地 →
1.3 秒で床へ滑り降りた（閉じ込めではない）が、段差の帯（高さ 3.5m・r ≤ 内部の半径 + 2m）の外 = 🔴 に数えた。
  帯を「内部の盆の中（r ≤ 内部の半径 + 3m・内部の床から 8m 以内 = 床板 +25.9m・挟まり 19.8m は外）」へ広げる。閉じ込めの見張り（6 秒で内部の床へ戻る）はそのまま。
  ⚪ の着地は落差の 0.9 倍の条件を外す（段差の上へ着地 = 落差は床板 − 段差の高さ）。名前は面で（遮蔽の上 / 結晶の輪の斜面 / 内部の床の外寄り）。
  リグ: 保留が閉じてから 1 秒走って「動いた」を測る（閉じた所から）。上限 8 秒。"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patchlib import rd, wr, rep

s, crlf, p = rd("XGearCCPawn.cpp")
s = rep(s, "static constexpr float FallStepMaxM = 3.5f;    // 内部の床からこの高さ以内 = 内部の段差（遮蔽 1.8m + 機体の箱の中心 0.5〜0.8m）\n"
           "static constexpr float FallRingTolM = 2.0f;    // 内部の半径 + これ = 結晶の輪の根元まで\n",
        "static constexpr float FallStepMaxM = 8.0f;    // 内部の床からこの高さ以内の面 = 内部の段差（遮蔽 1.8m・結晶の輪の斜面 4.3m を見た = hatch_k084_b45 の試し 6）。床板 +25.9m・挟まり 19.8m は外\n"
        "static constexpr float FallRingTolM = 3.0f;    // 内部の半径 + これ = 結晶の輪の根元〜斜面まで（ブーストの斜めは口から 7.5〜8.9m 運ばれて r 30.2〜31.7）\n", name="consts")
s = rep(s, "Move->FallStartPosCm.Z / M2Cm - ZF0 <= FallStepMaxM) { bFallStep = true; }\n",
        "Move->FallStartPosCm.Z / M2Cm - ZF0 <= FallStepMaxM + 1.0f) { bFallStep = true; }   // 落ち始めの高さ = 機体の箱の中心（面 + 0.5〜0.8m）\n", name="start")
old = ("\t\telse if (bHatch && bDropOk && bBand)\n"
       "\t\t{\n"
       "\t\t\tFallPendWhat = FloorWhat.Contains(TEXT(\"COVER\")) ? TEXT(\"内部の遮蔽の上\") : (!bInZone ? TEXT(\"内部の外寄り（結晶の輪の根元）\") : TEXT(\"内部の段差の上\"));\n")
new = ("\t\telse if (bHatch && bBand)   // 段差の上へ着地 = 落差は床板 − 段差の高さ（0.9 倍の条件は掛けない）\n"
       "\t\t{\n"
       "\t\t\tFallPendWhat = FloorWhat.Contains(TEXT(\"COVER\")) ? TEXT(\"内部の遮蔽の上\")\n"
       "\t\t\t             : (FMath::Abs(LandFloorM - ZFi) <= 0.3f ? TEXT(\"内部の床の外寄り（結晶の輪の根元）\")\n"
       "\t\t\t             : (FloorWhat.Contains(TEXT(\"CORE\")) ? TEXT(\"結晶の輪の斜面\") : TEXT(\"内部の段差の上\")));\n")
s = rep(s, old, new, name="pend what")
wr(p, s, crlf)

s, crlf, p = rd("XGearCCGameMode.h")
s = rep(s, "\tint32 HatchBad0 = 0, HatchRet0 = 0, HatchFirstHatch = -1;   // 🔴 C-4H 段 6: 試しの始めの 🔴 の降下の数・戻った数 / 最初の着地の落とし口\n",
        "\tint32 HatchBad0 = 0, HatchRet0 = 0, HatchFirstHatch = -1;   // 🔴 C-4H 段 6: 試しの始めの 🔴 の降下の数・戻った数 / 最初の着地の落とし口\n"
        "\tbool bHatchPendSeen = false; float HatchRetT = -1.f;        // 🔴 C-4H 段 6: この試しで保留を見た / 保留が閉じてからの秒\n", name="gm.h")
wr(p, s, crlf)

s, crlf, p = rd("XGearCCGameMode.cpp")
s = rep(s, "\t\tHatchBad0 = P->FallBad; HatchRet0 = P->FallReturns; HatchFirstHatch = -1;   // 🔴 C-4H 段 6\n",
        "\t\tHatchBad0 = P->FallBad; HatchRet0 = P->FallReturns; HatchFirstHatch = -1; bHatchPendSeen = false; HatchRetT = -1.f;   // 🔴 C-4H 段 6\n", name="phase0")
old = ("\t\tconst bool bPend = (P->FallPend == 1);\n"
       "\t\tif (bPend && GXGearCCHatchRigEscape != 0)\n")
new = ("\t\tconst bool bPend = (P->FallPend == 1);\n"
       "\t\t// 保留が閉じた（戻った / 戻らない）= そこから 1 秒走って「動いた」を測る（閉じた所から）\n"
       "\t\tif (bPend) { bHatchPendSeen = true; HatchRetT = -1.f; }\n"
       "\t\telse if (bHatchPendSeen && HatchRetT < 0.f) { HatchRetT = 0.f; P->FallPostXY = P->MapXY(); }\n"
       "\t\telse if (HatchRetT >= 0.f) { HatchRetT += Dt; }\n"
       "\t\tif ((bPend || bHatchPendSeen) && GXGearCCHatchRigEscape != 0)\n")
s = rep(s, old, new, name="phase4 a")
old = ("\t\tif ((HatchT >= 1.3f && !bPend) || HatchT >= 6.5f) { Done(P->Move->DropCount > HatchDrop0 ? TEXT(\"着地した\") : TEXT(\"縁へ戻った\")); return; }\n")
new = ("\t\tconst bool bAfterRet = !bHatchPendSeen || HatchRetT >= 1.0f;\n"
       "\t\tif ((HatchT >= 1.3f && !bPend && bAfterRet) || HatchT >= 8.0f) { Done(P->Move->DropCount > HatchDrop0 ? TEXT(\"着地した\") : TEXT(\"縁へ戻った\")); return; }\n")
s = rep(s, old, new, name="phase4 b")
s = rep(s, "\t\t// 🔴 C-4H 段 6: 内部の段差に着地（保留）= 内部の床へ戻るまで（≤ 6.5 秒）人のようにコアの中心へ舵を切る（xgear.CCHatchRigEscape 0 = 前と同じ真っ直ぐ）\n",
        "\t\t// 🔴 C-4H 段 6: 内部の段差に着地（保留）= 内部の床へ戻るまで人のようにコアの中心へ舵を切り、戻ってから 1 秒走る（≤ 8 秒・xgear.CCHatchRigEscape 0 = 前と同じ真っ直ぐ）\n", name="phase4 c")
wr(p, s, crlf)
print("ok p68")
