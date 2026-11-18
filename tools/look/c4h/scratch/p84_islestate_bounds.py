# -*- coding: utf-8 -*-
"""C-4H 段 7: p82 の不具合の直し。xgear.CCIsleState 3 の左右の判定に AActor::GetComponentsBoundingBox() を使っていた =
  既定（bNonColliding = false）は当たりのある部品だけを数える = 当たり無しの中州の印・床の線は空の箱（中心 0）= 4 個とも赤（証人のラン build 50 で露見）。
  部品の見えの範囲（UPrimitiveComponent::Bounds）で読む。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
old = "(GXGearCCIsleState == 3 && It->GetComponentsBoundingBox().GetCenter().Y > 0.0);\n"
new = "(GXGearCCIsleState == 3 && C->Bounds.Origin.Y > 0.0);   // 🔴 部品の見えの範囲（GetComponentsBoundingBox の既定は当たりのある部品だけ = 当たり無しの印は空の箱）\n"
assert s.count(old) == 1, s.count(old)
s = s.replace(old, new)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p84")
