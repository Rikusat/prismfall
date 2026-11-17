# -*- coding: utf-8 -*-
"""C-4H 段 5: 縮めてもカメラを「前のまま」にする 2 つ目 = 注視点の床からの高さ。
機体の根（当たりの箱の中心）は床 + 浮き + 箱の半高 = 箱を縮めると根が下がる（ASSAULT ×0.75 で 0.43 → 0.32 m = 11 cm）→ 根に付いたカメラも 11 cm 下がっていた。
注視点の高さ = 既定 0.45 m + (倍率の前の箱の半高 − 今の箱の半高) = 床から見て前と同じ所。アームの長さ（p53）と合わせて、カメラの位置と向きは縮める前と同じ。"""
import io

ROOT = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def patch(fn, pairs):
    p = ROOT + "\\" + fn
    s = io.open(p, encoding="utf-8").read()
    for old, new in pairs:
        n = s.count(old)
        assert n == 1, "%s: %d 個 = %s" % (fn, n, old[:90])
        s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("ok", fn)


patch("XGearCCPawn.h", [(
    """	float NomHullLenM = 3.2f, NomHullWidM = 2.0f;   // 🔴 C-4H 段 5: 倍率を掛ける前の船体（カメラのアームはこれで決める = 前のまま）
""",
    """	float NomHullLenM = 3.2f, NomHullWidM = 2.0f;   // 🔴 C-4H 段 5: 倍率を掛ける前の船体（カメラのアームはこれで決める = 前のまま）
	float NomBoxHCm = 43.f;                          // 🔴 C-4H 段 5: 倍率を掛ける前の当たりの箱の半高（注視点を床から前と同じ高さに置く）
""")])
patch("XGearCCPawn.cpp", [
    ("""	NomHullWidM = HullWidM / FMath::Max(HK, 0.01f);
""",
     """	NomHullWidM = HullWidM / FMath::Max(HK, 0.01f);
	NomBoxHCm = FMath::Max(ExH / FMath::Max(HK, 0.01f), HullMinHalfHM * M2Cm);   // 🔴 C-4H 段 5: 倍率の前の箱の半高
"""),
    ("""	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm));
""",
     """	// 🔴 C-4H 段 5: 根（箱の中心）は箱を縮めた分だけ床へ下がる = 注視点を (前の半高 − 今の半高) だけ上げる = 床から見て前と同じ高さ（カメラは前のまま）
	const float PivotLiftCm = FMath::Max(0.f, NomBoxHCm - (Move ? Move->HalfHeightCm : NomBoxHCm));
	Arm->SetRelativeLocation(FVector(0.f, 0.f, HgtM * M2Cm + PivotLiftCm));
"""),
    ("""		       TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm / ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f"),
		       Arm->TargetArmLength / M2Cm, ArmK, NomHullWidM, NomHullLenM, HgtM, Pitch, Fov, GXGearCCCamCollide, AppliedHullK);""",
     """		       TEXT("[CC-CAM] アーム %.2fm（= %.2f × max(船幅 %.2f, 0.6 × 船長 %.2f)・倍率の前の船体）/ 注視点の高さ %.2fm（+ 縮めた箱の分 %.2fm = 床から前と同じ）/ ピッチ %.1f° / 画角 %.1f° / 壁で止まる=%d ｜ 船体の倍率 ×%.3f"),
		       Arm->TargetArmLength / M2Cm, ArmK, NomHullWidM, NomHullLenM, HgtM, PivotLiftCm / M2Cm, Pitch, Fov, GXGearCCCamCollide, AppliedHullK);"""),
])
print("done")
