# -*- coding: utf-8 -*-
"""p244 — 試合の制圧の状態だけが変わった時は、状態を読む類（MARK・MARK2・ZONE・CORE・CORE2・ISL_*・SUBTREE_*）だけ材を配る（監査 β P3a 1 巡目 L-5）。
   重さ（測った）: 丸ごと = 1 回 約 10 ms（最初の 1 回 95〜137 ms）→ 状態を読む類だけ = 2.1〜2.4 ms。戻す = xgear.CCLiveFull 1。
   🔴 訂正（2026-11-23）: 最初はこの直しを「形 A でサーバーが遅れた入力を 5,127 個捨てた原因の直し」と書いた = 外れ。
      最後のビルドで xgear.CCLiveFull 1（丸ごと）を入れても 31 個・持ち戻し 3 回 = 再現しない。悪かったのは 1 本だけで、引き金は名指しできていない（docs/59 C-352）。
   py -3 -X utf8 tools/look/cc_final/p244_live_light_pass.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), name, a[:90]))
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit("XGearCCBoardView.h", [
    ("\tFString LastLiveKey = TEXT(\"<init>\");",
     "\tFString LastLiveKey = TEXT(\"<init>\");\n"
     "\tbool bLiveOnlyPass = false;   // p244: 試合の状態だけが変わった回 = 状態を読む類だけ回す\n"
     "\tint32 NLivePass = 0;"),
])
edit("XGearCCBoardView.cpp", [
    ("\t\tif (Cls.IsEmpty()) { continue; }\n\t\tUStaticMeshComponent* C = It->GetStaticMeshComponent();\n\t\tif (!C) { continue; }\n",
     "\t\tif (Cls.IsEmpty()) { continue; }\n\t\tUStaticMeshComponent* C = It->GetStaticMeshComponent();\n\t\tif (!C) { continue; }\n"
     "\t\tif (bLiveOnlyPass)\n"
     "\t\t{\n"
     "\t\t\t// p244: 試合の状態だけが変わった = 状態を読む類だけ回す（丸ごと配り直すとクライアントが一瞬止まり、入力がまとまって届いた）\n"
     "\t\t\tconst bool bStateCls = Cls == TEXT(\"MARK\") || Cls == TEXT(\"MARK2\") || Cls == TEXT(\"ZONE\") || Cls == TEXT(\"CORE\") || Cls == TEXT(\"CORE2\")\n"
     "\t\t\t                       || Cls.StartsWith(TEXT(\"ISL_\")) || Cls.StartsWith(TEXT(\"SUBTREE_\"));\n"
     "\t\t\tif (!bStateCls) { continue; }\n"
     "\t\t\t++NLivePass;\n"
     "\t\t}\n"),
    ("\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-COREHEART] ",
     "\tif (bLiveOnlyPass) { return; }   // p244: まとめの行は丸ごと配った回だけ（状態だけの回の数は、制圧の見えの行に出す）\n"
     "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-COREHEART] "),
    ("\tApplyKitMaterials();\n\t// コアの染める灯",
     "\tconst double LiveT0 = FPlatformTime::Seconds();\n"
     "\tbLiveOnlyPass = !bKey && GXGearCCLiveFull == 0;   // p244: 見えの口が変わった回は丸ごと・試合の状態だけの回は状態を読む類だけ\n"
     "\tNLivePass = 0;\n"
     "\tApplyKitMaterials();\n"
     "\tconst bool bWasLiveOnly = bLiveOnlyPass;\n"
     "\tbLiveOnlyPass = false;\n"
     "\tconst float LiveMs = float((FPlatformTime::Seconds() - LiveT0) * 1000.0);\n"
     "\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-BOARDV2] 材の配り（p244）: %s・%.2f ms・回した部品 %d（xgear.CCLiveFull %d）\"), bWasLiveOnly ? TEXT(\"状態を読む類だけ\") : TEXT(\"丸ごと\"), LiveMs, bWasLiveOnly ? NLivePass : -1, GXGearCCLiveFull);\n"
     "\t// コアの染める灯"),
    ("static int32 GXGearCCCanyon",
     "// p244: 試合の状態が変わった時の材の配り方（0 = 状態を読む類だけ = 既定 / 1 = 丸ごと = 前・陰性対照）\n"
     "static int32 GXGearCCLiveFull = 0;\n"
     "static FAutoConsoleVariableRef CVarXGearCCLiveFull(TEXT(\"xgear.CCLiveFull\"), GXGearCCLiveFull,\n"
     "\tTEXT(\"CC p244: 試合の制圧の状態が変わった時の材の配り方（0 = 状態を読む類だけ = 既定 / 1 = 丸ごと配り直す = 前）\"));\n"
     "static int32 GXGearCCCanyon"),
])
print("p244 ok")
