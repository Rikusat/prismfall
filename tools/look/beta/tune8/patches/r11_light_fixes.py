# -*- coding: utf-8 -*-
# tune8 4 回目の監査（Opus・net_audit_tune8_r4.md）の軽い指摘 4〜6 の直し。どれも試作の口の中か、出荷の版に無い記録の行。StepOnce には触らない。
#   4 (i)  着いた印（bProtoRampDone）の古い値: 前の刻みを試作の式で踏んでいない（口を入れ直した・宙から着地した・自己試験で刻みの番号が戻った）= 印を外す（ProtoEnter）
#   4 (ii) 着いた印を「その時の行き着く速さ」（周期の加速の間 = 上限・ほか = 巡航の速さ）で見る = 巡航 < 1 の組に周期の加速を切った形でも見えが止まる
#   4      見えの出し方 2 の形 0・1 の組 = 1 と同じ（印を読まない = 組を替えた時の古い印に左右されない）
#   5      「入」の行の「ブースト = 押す力・行き着く速さ」に、形 1・2 の組では横すべりの抗力にだけ使う事を書き添える
#   6      証人の版の札: サーバーの側の台本の始めに、運動のファイルをコンパイルした日時の行（[CC-SCRIPT-BUILD]・出荷の版に無い）
#          クライアントの側の台本の置き直し（xgear.CCScriptAt）= 手元の予測の機体だけ = 注意の行（出荷の版に無い）
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB

s = tp.load("XGearCCMovement.cpp")
s = tp.ins_before(s, "ProtoStepMark = bOk ? SimSteps : -1;", [
    "if (bOk && ProtoStepMark != SimSteps - 1) { bProtoRampDone = false; }   // 🔴 tune8 4 回目（監査 r4 軽い 4 (i)）: 前の刻みを試作の式で踏んでいない（口を入れ直した・宙から着地した・刻みの番号が戻った）= 着いた印を外す",
])
s = tp.sub_line(s, "if (SpEnd >= VCap - 0.05f) { bProtoRampDone = true; }", "SpEnd >= VCap - 0.05f", "SpEnd >= Lim - 0.05f")
s = tp.sub_line(s, "else if (SpEnd < 0.9f * VCap) { bProtoRampDone = false; }", "0.9f * VCap", "0.9f * Lim")
s = tp.sub_line(s, "// 🔴 tune8 4 回目: 上限に着いた（見えの出し方 2 の印）", "上限に着いた（見えの出し方 2 の印）", "その時の行き着く速さ（周期の加速の間 = 上限・ほか = 巡航）に着いた（見えの出し方 2 の印・監査 r4 軽い 4 (ii)）")
s = tp.sub_line(s, "const bool bAccelNow = (P.BoostMode == 2 && P.bPulseOn) ? bProtoPulse : !bProtoRampDone;",
                "(P.BoostMode == 2 && P.bPulseOn) ? bProtoPulse : !bProtoRampDone;",
                "(P.BoostMode != 2) ? true : (P.bPulseOn ? bProtoPulse : !bProtoRampDone);")
s = s.rstrip(NL) + NL + NL + NL.join([
    "#if !UE_BUILD_SHIPPING",
    "// 🔴 tune8 4 回目（監査 r3 軽い 3・r4 軽い 6）: 証人のランの版の札 = このファイルをコンパイルした日時（運動の式〔StepOnce・区画の所〕を変えると必ずコンパイルし直す = 札が替わる）。",
    "//    台本の証人（[CC-SCRIPT-ZONE]・[CC-SCRIPT-ZBITS]）を 2 つのビルドで比べる時、ログの中で「同じバイナリを 2 回」の空振りを見分ける",
    "FString XGearCCMoveStamp() { return FString(ANSI_TO_TCHAR(__DATE__ \" \" __TIME__)); }",
    "#endif",
]) + NL
tp.save("XGearCCMovement.cpp", s)

s = tp.load("XGearCCGameMode.cpp")
lines = s.split(NL)
i = tp._idx(lines, "LastScript = XGearCCSimStat::ScriptMode();")
ind = tp._ind(lines[i])
lines[i + 1:i + 1] = [
    "#if !UE_BUILD_SHIPPING",
    ind + "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-BUILD] 運動のファイル（XGearCCMovement.cpp）をコンパイルした日時 = %s（証人の版の札・監査 r3 軽い 3・r4 軽い 6）\"), *XGearCCMoveStamp());",
    "#endif",
]
s = NL.join(lines)
# 宣言 = ファイルの頭の側（最初の「#if !UE_BUILD_SHIPPING」を使う関数より前）。static 関数の前に置く
lines = s.split(NL)
k = next(n for n, l in enumerate(lines) if l.startswith("static ") and n > 10)
lines[k:k] = [
    "#if !UE_BUILD_SHIPPING",
    "FString XGearCCMoveStamp();   // 🔴 tune8 4 回目: 証人の版の札（XGearCCMovement.cpp の末尾）",
    "#endif",
]
s = NL.join(lines)
tp.save("XGearCCGameMode.cpp", s)

s = tp.load("XGearCCPawn.cpp")
s = tp.ins_after(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-AT] %s を台本の始めに (%s, %s) 向き %s° へ置いた\"), *GetName(), *Fa[0], *Fa[1], *Fa[2]);", [
    "UE_LOG(LogTemp, Warning, TEXT(\"[CC-SCRIPT-AT] 🔴 クライアントの側の置き直し = 手元の予測の機体だけ（サーバーは同じ機体を置き直すとは限らない = 照合で戻る）= 形 A の置き場の証人には使わない（監査 r3 軽い 5・r4 軽い 6）\"));",
])
s = tp.sub_line(s, "ブースト = 押す力 %.1f m/s²・行き着く速さ %.1f m/s（× %.2f）", "行き着く速さ %.1f m/s（× %.2f）",
                "行き着く速さ %.1f m/s（× %.2f・形 1・2 の組では横すべりの抗力にだけ使う = 実際の押す力と上限は「入の続き」の行）")
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("r11 ok")
