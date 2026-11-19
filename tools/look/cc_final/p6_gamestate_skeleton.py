# -*- coding: utf-8 -*-
"""完成フェーズ 段 1 ③-1（docs/86 §2）: 規則の器 = AXGearCCGameState・AXGearCCPlayerState・AXGearCCPlayerController を GameMode に繋ぐ。
   + クラスの許可表（tools/xgear_cc_guard.py）+ 台帳（data/cc_net_registry.json = 複製の変数 30 個）+ 監査の道具（運動のファイルの外の GameState の読みは数えない = そのまま）。"""
import io
import json
import os
import re
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCGameMode.cpp"), [
    ("#include \"XGearCCHUD.h\"\n", "#include \"XGearCCHUD.h\"\n#include \"XGearCCGameState.h\"   // 🔴 完成フェーズ 段 1: 規則の器（全員に配る試合の状態・持ち主の状態・持ち主の口）\n"),
    ("	DefaultPawnClass = AXGearCCPawn::StaticClass();\n	HUDClass = AXGearCCHUD::StaticClass();\n",
     "	DefaultPawnClass = AXGearCCPawn::StaticClass();\n	HUDClass = AXGearCCHUD::StaticClass();\n"
     "	GameStateClass = AXGearCCGameState::StaticClass();               // 🔴 完成フェーズ 段 1（docs/86 §2）\n"
     "	PlayerStateClass = AXGearCCPlayerState::StaticClass();\n"
     "	PlayerControllerClass = AXGearCCPlayerController::StaticClass();\n"),
])
fix("tools/xgear_cc_guard.py", [
    ("CC_CLASSES = {\"XGearCCGameMode\", \"XGearCCPawn\", \"XGearCCHUD\", \"XGearShell\"}",
     "CC_CLASSES = {\"XGearCCGameMode\", \"XGearCCPawn\", \"XGearCCHUD\", \"XGearShell\",\n"
     "              # 🔴 完成フェーズ 段 1（docs/86 §2）: 規則の器と手元の見えの置き場（CC のクラス = 名前が XGearCC で始まる物を 1 つずつ足す）\n"
     "              \"XGearCCGameState\", \"XGearCCPlayerState\", \"XGearCCPlayerController\", \"XGearCCBoardView\"}"),
])
# ---- 台帳: コードの DOREPLIFETIME を写す（誰に = 全員・頻度 = 変わったとき）
src = io.open(os.path.join(REPO, X, "XGearCCGameState.cpp"), encoding="utf-8").read()
rp = os.path.join(REPO, "data", "cc_net_registry.json")
reg = json.load(io.open(rp, encoding="utf-8"))
have = {r["name"] for r in reg["replicated"]}
NOTE = {"AXGearCCGameState": "試合の状態（時計・得点・制圧）= サーバーの規則だけが書く", "AXGearCCPlayerState": "持ち主の状態（チーム・ロール・成績・復帰の時刻）= サーバーだけが書く"}
n = 0
for m in re.finditer(r"DOREPLIFETIME\(\s*(\w+)\s*,\s*(\w+)\s*\)", src):
    name = "%s::%s" % (m.group(1), m.group(2))
    if name not in have:
        reg["replicated"].append({"name": name, "to": "全員", "rate": "変わったとき", "note": NOTE.get(m.group(1), "")})
        n += 1
io.open(rp, "w", encoding="utf-8", newline="\n").write(json.dumps(reg, ensure_ascii=False, indent=1) + "\n")
print("ok registry +%d" % n)
print("ok p6")
