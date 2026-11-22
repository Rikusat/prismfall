# -*- coding: utf-8 -*-
"""p195 — docs/93 P0-6: 出荷の構成（エディタなし）でコンパイルが通らなかった所を、動きを変えずに直す（この PC で Shipping を回したのは初めて）。
   ・AActor::GetActorLabel（エディタだけ）→ GetActorNameOrLabel（エディタでは同じ名札・エディタなしではオブジェクトの名前）= 記録の文字だけ
   ・USkeletalMesh::GetNaniteSettings().bEnabled（エディタだけ）→ IsNaniteEnabled()（エンジンの中身は同じ欄を返す）
   ・XGearPawn.cpp: 自分のヘッダを最初に読む（UBT の決まり）
   py -3 -X utf8 tools/look/cc_final/p195_shipping_compile.py"""
import os
import re
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
n_lab = n_nan = 0
for fn in sorted(os.listdir(X)):
    if not fn.endswith((".cpp", ".h")):
        continue
    p = os.path.join(X, fn)
    raw = open(p, "rb").read()
    s = raw.decode("utf-8")
    t = s
    a = t.count("->GetActorLabel()")
    t = t.replace("->GetActorLabel()", "->GetActorNameOrLabel()")
    b = len(re.findall(r"GetNaniteSettings\(\)\.bEnabled", t))
    t = re.sub(r"GetNaniteSettings\(\)\.bEnabled", "IsNaniteEnabled()", t)
    if fn == "XGearPawn.cpp":
        head = '#include "GameFramework/PlayerInput.h"\r\n#include "XGearGTProbe.h"\r\n#include "XGearPawn.h"\r\n'
        nl = "\r\n"
        if head not in t:
            head = head.replace("\r\n", "\n"); nl = "\n"
        if head not in t:
            raise SystemExit("XGearPawn.cpp の頭が予想と違う")
        t = t.replace(head, '#include "XGearPawn.h"' + nl + '#include "GameFramework/PlayerInput.h"' + nl + '#include "XGearGTProbe.h"' + nl, 1)
    if t != s:
        open(p, "wb").write(t.encode("utf-8"))
        n_lab += a; n_nan += b
        print("ok %s（名札 %d・Nanite %d）" % (fn, a, b))
left = sum(open(os.path.join(X, f), encoding="utf-8").read().count("GetActorLabel()") + open(os.path.join(X, f), encoding="utf-8").read().count("GetNaniteSettings()") for f in os.listdir(X) if f.endswith((".cpp", ".h")))
print("置き換え: 名札 %d・Nanite %d ｜ 残り %d" % (n_lab, n_nan, left))
