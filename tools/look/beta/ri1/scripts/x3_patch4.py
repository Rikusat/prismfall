# -*- coding: utf-8 -*-
"""RI1 段 1: 撮り b1 を見ての直し
  ① 広がる先の白い光を強く（見本 = 広がる先の約 1 m が白く光る）
  ② 回復の弾の弧を低く（b1 = 22 m 先へ撃つと弧の頂が 10 m = 画面の外へ出た）
  ③ ロックの印 = 4 つの角の印（見本）へ: カメラへ向いた面の上に、帯 2 本ずつで角を描く（HUD を使わない・見えの器の中だけ）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"
X = R + r"\tools\ue\cpp_src\XGear" + "\\"


def patch(p, pairs):
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (p[-40:], a[:70], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", p[len(R) + 1:], len(pairs))


patch(R + r"\tools\vfx\x2_shaders.py", [
    ('''    " float al = saturate((va * (1.0 + 0.7 * bright) + shim) * thin) * body;"''',
     '''    " float al = saturate((va * (1.0 + 0.7 * bright) + shim) * thin + bright * 0.42) * body;"'''),
    ('''    " col = col + " + WHITE + " * (bright * 0.9 * body);"''', '''    " col = col + " + WHITE + " * (bright * 1.7 * body);"'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    # ② 弧を低く（2 か所 = 本物と、止めた姿の糸の控え）
    ('''	const FVector P1 = H.From + Fw * (Dist * 0.22f) + Up * (0.30f * Dist + 180.f);
	const FVector P2 = To - Fw * (Dist * 0.20f) + Up * (0.34f * Dist + 260.f);''',
     '''	const FVector P1 = H.From + Fw * (Dist * 0.22f) + Up * FMath::Min(0.12f * Dist + 110.f, 380.f);   // 弧 = 高く上がってから相手の上へ降りる（頂は 4.5 m まで = 画面の中に残る）
	const FVector P2 = To - Fw * (Dist * 0.20f) + Up * FMath::Min(0.14f * Dist + 170.f, 450.f);'''),
    ('''			const FVector P1 = X3PinH.From + Fw * (Dist * 0.22f) + Up * (0.30f * Dist + 180.f), P2 = To - Fw * (Dist * 0.20f) + Up * (0.34f * Dist + 260.f), P3 = To + Up * 70.f;''',
     '''			const FVector P1 = X3PinH.From + Fw * (Dist * 0.22f) + Up * FMath::Min(0.12f * Dist + 110.f, 380.f), P2 = To - Fw * (Dist * 0.20f) + Up * FMath::Min(0.14f * Dist + 170.f, 450.f), P3 = To + Up * 70.f;'''),
    # ③ ロックの印 = 4 つの角
    ('''		X2Draw(XK(Obj, 10), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(Face, To, FVector(1.6f + 1.4f * (1.f - X))), FLinearColor(Lime.R, Lime.G, Lime.B, 1.f), 0.f, 0.f, Al * (0.75f + 0.25f * Flash), 0.f);''',
     '''		// 4 つの角の印（外から縮んで合う・合った瞬間に線が太くなる）: カメラへ向いた面の上の帯 2 本ずつ
		const FVector Rt = FRotationMatrix(CamR).GetScaledAxis(EAxis::Y), Uv = FRotationMatrix(CamR).GetScaledAxis(EAxis::Z);
		const float Hx = 250.f + 150.f * (1.f - X), Hy = 140.f + 90.f * (1.f - X), Lg = 75.f, Wd = (LockAge >= 0.25f) ? 9.f + 6.f * Flash : 6.f;
		for (int32 c = 0; c < 4; ++c)
		{
			const float Sx = (c & 1) ? 1.f : -1.f, Sy = (c & 2) ? 1.f : -1.f;
			const FVector Cn = To + Rt * (Sx * Hx) + Uv * (Sy * Hy);
			DrawX2Beam(XK(Obj, 40 + c * 2), Cn, Cn - Rt * (Sx * Lg), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Wd, 0.f, 1.f, 0.f, 0.5f);
			DrawX2Beam(XK(Obj, 41 + c * 2), Cn, Cn - Uv * (Sy * Lg), FLinearColor(Lime.R, Lime.G, Lime.B, Al), Wd, 0.f, 1.f, 0.f, 0.5f);
		}
		if (Flash > 0.02f) { X2Draw(XK(Obj, 10), TEXT("RingThin"), TEXT("FloorRing_N"), FTransform(Face, To, FVector(0.5f + 0.8f * (1.f - Flash))), FLinearColor(1.f, 1.f, 1.f, 1.f), 0.f, 0.f, Flash * 0.8f, 0.f); }   // 合った瞬間の光'''),
    ('''	// ロックの印（押している間 → 当たるまで残る）: 外から縮んで合う輪（0.25 秒・減速）+ ゆっくり回る破線の輪。🔴 仮 = 4 つの角の印（HUD）は段 2''',
     '''	// ロックの印（押している間 → 当たるまで残る）: 外から縮んで合う 4 つの角の印（0.25 秒・減速）+ ゆっくり回る破線の輪（見本 v1）'''),
])
print("ok")
