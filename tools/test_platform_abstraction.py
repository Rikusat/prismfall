#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""test_platform_abstraction.py — v54 §4: **抽象層が抽象のままであること**の機械検証。

docs/53 §4 の要求:
  「IXGearPlatform / IXGearSession が**インターフェース越しにのみ**呼ばれていること
    （直接実装参照が無いことを grep で証明）」

なぜ検査が要るか:
  抽象層は**書いた日には必ず守られている**。壊れるのは半年後、誰かが
  「ここだけ FXGearLocalSession を直接触れば早い」と書いた瞬間で、
  そのとき Steam 実装は**差し替えでは載らなくなる**（それが分かるのは載せる日）。
  → 破れた瞬間に落ちる検査を今つくる。docs/13 §22 と同じ思想
    （規律を人に任せず、構造と検査で守る）。

検査:
  ① 具象クラス名（FXGearLocalPlatform / FXGearLocalSession / FXGearLocalSettingsStore）が
     **実装ファイル以外**に現れないこと
  ② Steamworks の痕跡が無いこと（docs/53 §2「今は SDK を入れない」）
  ③ 使う側は必ずアクセサ（XGearPlatform() / XGearSession() / XGearSettingsStore()）経由
  ④ 陰性対照: 具象名を仕込んだ偽の行を検査に通すと**落ちる**こと（検出力の証明）

  py -3 tools/test_platform_abstraction.py
"""
from __future__ import annotations

import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")

# 具象実装が現れてよい唯一の場所
IMPL_FILE = "XGearPlatform.cpp"
CONCRETE = ["FXGearLocalPlatform", "FXGearLocalSession", "FXGearLocalSettingsStore"]
# docs/53 §2:「今は Steamworks SDK を入れない」
STEAM_TOKENS = ["steam_api", "SteamAPI_", "ISteamUser", "ISteamFriends", "SteamUtils",
                "OnlineSubsystemSteam"]
ACCESSORS = ["XGearPlatform()", "XGearSession()", "XGearSettingsStore()"]


def cpp_files():
    for f in sorted(os.listdir(SRC)):
        if f.endswith((".h", ".cpp")):
            yield f, os.path.join(SRC, f)


def strip_comments(text: str) -> str:
    """コメント内の言及は違反ではない（説明で名前を書くのは普通）。"""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


def main() -> int:
    fails: list[str] = []

    # ---- ① 具象クラスの漏れ出し -------------------------------------------------------
    leaks = []
    for name, path in cpp_files():
        if name == IMPL_FILE:
            continue
        body = strip_comments(io.open(path, encoding="utf-8", errors="replace").read())
        for c in CONCRETE:
            if c in body:
                leaks.append(f"{name}: {c}")
    if leaks:
        fails.append("具象クラスが実装ファイルの外に漏れている: " + " / ".join(leaks))
    print(f"[ABS] ① 具象クラスの隔離: {'✅ 漏れなし' if not leaks else '🔴 ' + str(leaks)}"
          f"（{IMPL_FILE} 以外に {', '.join(CONCRETE)} が出ないこと）")

    # ---- ② Steamworks 未導入 ---------------------------------------------------------
    steam = []
    for name, path in cpp_files():
        body = strip_comments(io.open(path, encoding="utf-8", errors="replace").read())
        for t in STEAM_TOKENS:
            if t in body:
                steam.append(f"{name}: {t}")
    bcs = os.path.join(os.path.dirname(SRC), "XGear5.Build.cs")
    if os.path.exists(bcs):
        # 🔴 Build.cs も**コメントを外してから**見る。UE のテンプレートには
        #    「OnlineSubsystemSteam を使うなら uproject に足せ」という説明コメントが最初から
        #    入っており、素の grep だと必ず誤検出する（実測で踏んだ = docs/13 §12 ②「偽陽性なし」）。
        b = strip_comments(io.open(bcs, encoding="utf-8", errors="replace").read())
        if "Steam" in b:
            steam.append("XGear5.Build.cs: Steam モジュール依存")
    if steam:
        fails.append("Steamworks の痕跡がある（docs/53 §2: 今は入れない）: " + " / ".join(steam))
    print(f"[ABS] ② Steamworks 未導入: {'✅ 痕跡なし' if not steam else '🔴 ' + str(steam)}")

    # ---- ③ 使う側はアクセサ経由 -------------------------------------------------------
    users = []
    for name, path in cpp_files():
        if name in (IMPL_FILE, "XGearPlatform.h"):
            continue
        body = io.open(path, encoding="utf-8", errors="replace").read()
        if any(a in body for a in ACCESSORS):
            users.append(name)
    if not users:
        fails.append("アクセサの利用箇所が 0 — 抽象層が誰にも使われていない（配線漏れ）")
    print(f"[ABS] ③ アクセサ経由の利用: {'✅' if users else '🔴'} {len(users)} ファイル"
          f"（{', '.join(users)}）")

    # ---- ④ 陰性対照: 検出力の証明 -----------------------------------------------------
    probe = "class FXGearLocalSession* p = nullptr;   // 仕込み"
    detected = any(c in strip_comments(probe) for c in CONCRETE)
    if not detected:
        fails.append("陰性対照が機能していない（具象名を仕込んでも検出できない）")
    print(f"[ABS] ④ 陰性対照: {'✅ 仕込んだ具象名を検出できる' if detected else '🔴'}")

    # ---- 実績・統計 ID の一覧（後日 Steam へ登録する材料）-------------------------------
    hdr = io.open(os.path.join(SRC, "XGearPlatform.h"), encoding="utf-8", errors="replace").read()
    ach = re.findall(r'TEXT\("(ACH_[A-Z_]+)"\)', hdr)
    stat = re.findall(r'TEXT\("(STAT_[A-Z_]+)"\)', hdr)
    print(f"[ABS] 実績 {len(ach)} 件 / 統計 {len(stat)} 件（後日 Steam へ登録）")
    print("       " + " ".join(ach))
    print("       " + " ".join(stat))
    if not ach or not stat:
        fails.append("実績/統計 ID が定義されていない（docs/53 §2a）")

    if fails:
        print("\n🔴 FAIL:")
        for f in fails:
            print("  - " + f)
        return 1
    print("\n✅ 抽象層 ALL PASS — Steam 実装は XGearPlatform.cpp の差し替えだけで載る")
    return 0


if __name__ == "__main__":
    sys.exit(main())
