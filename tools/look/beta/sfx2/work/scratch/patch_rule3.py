# -*- coding: utf-8 -*-
"""docs/78 §5z-4 ③: 姿を消したジャマーが E（ジャミングパルス）を使うと右クリックの透明が解ける。"""
import io
import sys

R = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/"


def sub(fn, old, new, n=1):
    p = R + fn
    s = io.open(p, encoding="utf-8", newline="").read()
    c = s.count(old)
    if c != n:
        print("NG", fn, "count", c, "want", n, "::", old[:70])
        sys.exit(1)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", fn, old[:50].replace("\n", " "))


# A. 既定 15 → 47（ビット 32）
sub("XGearCCCfg.cpp", "static int32 GXGearCC5t = 15;", "static int32 GXGearCC5t = 47;   // 🔴 docs/78 §5z-4 ③（Ric 2026-11-28）: 15 → 47 = ビット 32 を既定で入れる")
sub("XGearCCCfg.cpp", "既定 15・0 = b272 の振る舞い（同じ種の試合が z_det_c と同じ）",
    "32 = 姿を消したジャマーが E（ジャミングパルス）を使うと右クリックの透明が解ける（docs/78 §5z-4 ③・ミラージュの透明は解けない・bot は逃げの透明の間 E を控える）。既定 47・15 = §5z-4 ③ の前（同じ種の試合が z_det_g と同じ）・0 = b272 の振る舞い（z_det_h と同じ）")

# B. 規則（サーバー）: E が実際に出た回りだけ
sub("XGearCCSkills.cpp",
    "\t\t\tP->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）\n\t\t}\n\t}\n\t// ---- 🔴 docs/78 §5t: F ミラージュ（作り替え）",
    "\t\t\tP->NetSkill.UseE += 1;   // 🔴 段 6: 使った（手元の音）\n"
    "\t\t\t// 🔴 docs/78 §5z-4 ③（Ric 2026-11-28）: 右クリックの透明の間に E が出た = 透明が解ける（撃った時と同じ形 = 離して押し直すまで入らない・待ちの 3 秒は付けない）。\n"
    "\t\t\t//    ミラージュの透明（MirageCloakUntil の間）は解けない = 全員に見える欄 AltBits は立ったまま。再使用の待ちで出なかった E では解けない（この枝に来ない）\n"
    "\t\t\tif ((R5t & 32) != 0 && K.bCloakOn)\n"
    "\t\t\t{\n"
    "\t\t\t\tK.bCloakOn = false; K.bAltOn = false; K.bAltNeedRelease = true;\n"
    "\t\t\t\t++K.CloakBreaksPulse; ++CloakPulseBreaks;\n"
    "\t\t\t\tif (Now() >= K.MirageCloakUntil) { P->AltBits &= ~uint8(1); }\n"
    "\t\t\t\tif (AltLogN < 600) { ++AltLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-ALT] t=%.2f %s 透明 切（E を使った）%s\"), T, *P->GetName(), Now() < K.MirageCloakUntil ? TEXT(\"・ミラージュの透明は残る\") : TEXT(\"\")); }\n"
    "\t\t\t}\n"
    "\t\t\telse if (K.bCloakOn && PulseKeepLogN < 40) { ++PulseKeepLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-ALT] t=%.2f %s 透明のまま E を使った（xgear.CC5t のビット 32 が切 = 解けない）\"), T, *P->GetName()); }\n"
    "\t\t\telse if (!K.bCloakOn && Now() < K.MirageCloakUntil && PulseKeepLogN < 40) { ++PulseKeepLogN; UE_LOG(LogTemp, Warning, TEXT(\"[CC-ALT] t=%.2f %s ミラージュの透明の間に E を使った（解けない）\"), T, *P->GetName()); }\n"
    "\t\t}\n\t}\n\t// ---- 🔴 docs/78 §5t: F ミラージュ（作り替え）")

# C. 計器
sub("XGearCCPawn.h", "int32 CloakBreaksHit = 0, CloakBreaksFire = 0, CloakStarts = 0;   // 計器",
    "int32 CloakBreaksHit = 0, CloakBreaksFire = 0, CloakStarts = 0, CloakBreaksPulse = 0;   // 計器（Pulse = docs/78 §5z-4 ③）")
sub("XGearCCRules.h", "CloakHitBreaks = 0, CloakFireBreaks = 0, MirageCasts = 0,",
    "CloakHitBreaks = 0, CloakFireBreaks = 0, CloakPulseBreaks = 0, PulseKeepLogN = 0, MirageCasts = 0,")

# D. 終わりの行（束の道具は行ごと拾う = 中身は読まない）
sub("XGearCCSkills.cpp", "・被弾で解けた %d・撃って解けた %d ｜", "・被弾で解けた %d・撃って解けた %d・E で解けた %d ｜")
sub("XGearCCSkills.cpp", "AltStarts[4], AltSec[4], CloakHitBreaks, CloakFireBreaks, CloneShots,", "AltStarts[4], AltSec[4], CloakHitBreaks, CloakFireBreaks, CloakPulseBreaks, CloneShots,")

# E. bot: 逃げの透明の間は E を控える / 寄りの透明は E を不意打ちの始めに使う（解けたら離す）
sub("XGearCCBotBrain.cpp",
    "\t\t\telse if (Me.CdE <= 0.f && NNear13 >= 1) { Press(M.PE, M); }\n\t\t\t// F ミラージュ: 味方 2 機が 28 m の内に居て",
    "\t\t\t// 🔴 docs/78 §5z-4 ③（規則のビット 32）: 右クリックの透明の間に E を使うと透明が解ける = 削れて逃げている間（HP < 45%）は E を控えて隠れ続ける。\n"
    "\t\t\t//    寄りの透明（削れていない）で敵が 13 m の内 = E を不意打ちの始めに使う（解ける → 下で右クリックを離す → 撃てる）\n"
    "\t\t\telse if (Me.CdE <= 0.f && NNear13 >= 1 && !((W.Bits5t & 32) != 0 && bAltB && Me.bAltOn && HpK < 0.45f)) { if (Press(M.PE, M) && (W.Bits5t & 32) != 0 && Me.bAltOn) { M.AltDropT = 0.6f; } }\n"
    "\t\t\t// F ミラージュ: 味方 2 機が 28 m の内に居て")
sub("XGearCCBotBrain.cpp",
    "\t\t\t\tM.bHoldAlt = (bEscape || bSneak) && Me.AltLockIn <= 0.f && Me.EN > (M.bHoldAlt ? 3.f : 30.f);\n",
    "\t\t\t\tM.bHoldAlt = (bEscape || bSneak) && Me.AltLockIn <= 0.f && Me.EN > (M.bHoldAlt ? 3.f : 30.f);\n"
    "\t\t\t\tif (M.AltDropT > 0.f) { M.AltDropT -= Dt; M.bHoldAlt = false; }   // 🔴 §5z-4 ③: 透明から E を使った = 右クリックを離す（規則は「離して押し直すまで入らない」= 押したままだと二度と入らない）\n")
sub("XGearCCBot.h", "\t\tbool bHoldAlt = false;                  // 🔴 §5t: 右クリックを押し続ける（スコープ・バリア・透明）\n",
    "\t\tbool bHoldAlt = false;                  // 🔴 §5t: 右クリックを押し続ける（スコープ・バリア・透明）\n"
    "\t\tfloat AltDropT = 0.f;                   // 🔴 docs/78 §5z-4 ③: 透明から E を使った後、右クリックを離している残り秒\n")
