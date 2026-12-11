# -*- coding: utf-8 -*-
# tune7 段 B: 撮るリグの実キーの一覧に 右クリック（rmb）・Q・E・F を足す（ロールの動きと試作の重なりを実キーの道で試す）。出荷の版には入らない
import os
import sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches")))
import tp  # noqa: E402

s = tp.load("XGearCCPawn.cpp")
s = tp.rep(s, 'static const TCHAR* Names[] = { TEXT("w"), TEXT("s"), TEXT("a"), TEXT("d"), TEXT("space"), TEXT("shift"), TEXT("ctrl"), TEXT("b"), TEXT("lmb") };',
           'static const TCHAR* Names[] = { TEXT("w"), TEXT("s"), TEXT("a"), TEXT("d"), TEXT("space"), TEXT("shift"), TEXT("ctrl"), TEXT("b"), TEXT("lmb"), TEXT("rmb"), TEXT("q"), TEXT("e"), TEXT("f") };')
s = tp.rep(s, 'const FKey Keys[] = { EKeys::W, EKeys::S, EKeys::A, EKeys::D, EKeys::SpaceBar, EKeys::LeftShift, EKeys::LeftControl, EKeys::B, EKeys::LeftMouseButton };',
           'const FKey Keys[] = { EKeys::W, EKeys::S, EKeys::A, EKeys::D, EKeys::SpaceBar, EKeys::LeftShift, EKeys::LeftControl, EKeys::B, EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::Q, EKeys::E, EKeys::F };')
tp.save("XGearCCPawn.cpp", s)
tp.commit()
print("b5 ok")
