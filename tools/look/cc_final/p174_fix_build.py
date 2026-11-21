# -*- coding: utf-8 -*-
"""p174 — p172 のビルドの直し 2 つ。
   ① XGearCCVfx.h: 名前空間の中の `class AXGearCCPawn` は XGearCCVfx::AXGearCCPawn を宣言してしまう → 前方宣言を名前空間の外へ
   ② XGearCCPawn.cpp: 置き換えた行の行末のコメントが、同じ行の閉じ括弧を消していた → コメントを前の行へ
   py -3 -X utf8 tools/look/cc_final/p174_fix_build.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


def main():
    jobs = []
    p, crlf, s = load("XGearCCVfx.h")
    s = rep(s, "namespace XGearCCVfx\n{\n", "class AXGearCCPawn;\n\nnamespace XGearCCVfx\n{\n", "Vfx.h")
    s = rep(s, "\tbool FoeSeen(class UWorld* W, const class AXGearCCPawn* P, int32 LocalTeam);", "\tbool FoeSeen(class UWorld* W, const AXGearCCPawn* P, int32 LocalTeam);", "Vfx.h")
    s = rep(s, "\tvoid KillPawn(class UWorld* W, const class AXGearCCPawn* Victim, int32 LocalTeam);", "\tvoid KillPawn(class UWorld* W, const AXGearCCPawn* Victim, int32 LocalTeam);", "Vfx.h")
    jobs.append((p, crlf, s))
    p, crlf, s = load("XGearCCPawn.cpp")
    a = "XGearCCVfx::KillPawn(GetWorld(), this, XGearCCCfg::LocalTeam(GetWorld()));   // 🔴 段 7（Ric の判定 §5m-4）: 敵 = 見通しのある時だけ }\n"
    if s.count(a) != 1:
        raise SystemExit("🔴 Pawn.cpp: 錨が %d 個" % s.count(a))
    i = s.index(a)
    ls = s.rfind("\n", 0, i) + 1
    line = s[ls:i + len(a)]
    indent = line[:len(line) - len(line.lstrip("\t"))]
    new_line = indent + "// 🔴 段 7（Ric の判定 docs/78 §5m-4）: 敵の撃破の効果 = 見通しのある時だけ（XGearCCVfx::KillPawn が物差しを通す）\n" + \
        line.replace("XGearCCVfx::KillPawn(GetWorld(), this, XGearCCCfg::LocalTeam(GetWorld()));   // 🔴 段 7（Ric の判定 §5m-4）: 敵 = 見通しのある時だけ }",
                     "XGearCCVfx::KillPawn(GetWorld(), this, XGearCCCfg::LocalTeam(GetWorld())); }")
    s = s[:ls] + new_line + s[i + len(a):]
    jobs.append((p, crlf, s))
    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
