# -*- coding: utf-8 -*-
"""段 2 A-5（監査 ④・R-4）: 落とし口の中心（挟まりの滑らせの行き先）を刻みの中（BeginFall）で入れる。
   前: 機体のフレームの記録の関数（TickFallLog）が入れていた = 予測の踏み直しの途中で落ち始めると入らない（30 刻みの挟まりの滑らせが効かない）。
   値は同じ式（落ち始めの位置 → XGearCCExt::HatchAt（余白 1.0 m）→ GetHatch の中心）。機体の側の書き込みは外す（記録の行に使う番号 FallHatchIdx はそのまま）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCMovement.cpp", [
    ("#include \"XGearCCNet.h\"       // 🔴 段 2: 網で配る姿\n", "#include \"XGearCCNet.h\"       // 🔴 段 2: 網で配る姿\n#include \"XGearCCExt.h\"       // 🔴 段 2: 落とし口の表（落ち始めの刻みで中心を入れる）\n"),
    ("	bFallHatchKnown = false;   // 機体が落ち始めの行で入れ直す\n",
     "	// 🔴 段 2（監査 ④・R-4）: 落とし口の中心は刻みの中で入れる（前は機体のフレームの記録の関数 = 踏み直しの途中で外れた）。式は前と同じ\n"
     "	{\n"
     "		FVector2D HC = FVector2D::ZeroVector;\n"
     "		float HZTop = 0.f, HZFloor = 0.f, HSize = 0.f;\n"
     "		const int32 HI = XGearCCExt::HatchAt(FVector2D(Cur.X / 100.f, -Cur.Y / 100.f), 1.0f);\n"
     "		bFallHatchKnown = (HI >= 0) && XGearCCExt::GetHatch(HI, HC, HZTop, HZFloor, HSize);\n"
     "		if (bFallHatchKnown) { FallHatchCenterW = FVector(HC.X * 100.f, -HC.Y * 100.f, 0.f); }\n"
     "	}\n"),
])
fix("XGearCCPawn.cpp", [
    ("			FVector2D HC0 = FVector2D::ZeroVector; float HZT0 = 0.f, HZF0 = 0.f, HS0 = 0.f;\n"
     "			Move->bFallHatchKnown = (FallHatchIdx >= 0) && XGearCCExt::GetHatch(FallHatchIdx, HC0, HZT0, HZF0, HS0);\n"
     "			if (Move->bFallHatchKnown) { Move->FallHatchCenterW = UXGearCCBoard::MapToWorld(HC0); }\n",
     "			// 🔴 段 2: 中心は運動の刻み（BeginFall）が入れる = ここでは書かない（機体のフレームの関数が運動の状態を書かない）\n"),
])
print("ok p27")
