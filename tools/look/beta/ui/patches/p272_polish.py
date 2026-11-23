# -*- coding: utf-8 -*-
# p272: 最後の批評（見え 5）の安い直し 5 つ = 縁の光を見える濃さに・帯の下の線を板の内へ・得点と時計を大きく（帯 0.046→0.050 H）・壁 0 回の「0」を出さない・右の円に %
import os

X = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def edit(p, pairs):
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (os.path.basename(p), s.count(a), a[:90])
        s = s.replace(a, b)
    open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCHUDLook.cpp"), [
("""	const FLinearColor GlassEdge(0.78f, 0.88f, 1.0f, 0.42f);   // 縁の細い光（冷たい白・薄く）""",
 """	const FLinearColor GlassEdge(0.78f, 0.88f, 1.0f, 0.42f);   // 縁の細い光（冷たい白・薄く）
	const FLinearColor GlassEdge5(0.80f, 0.92f, 1.0f, 0.72f);  // p272: 見え 5 の縁の光（最後の批評 =「縁の無い灰色の箱」= 0.42 では見えなかった）"""),
("""		P.EdgeCol = Edge; P.Chamfer = Rad; P.EdgeW = 1.f; P.Ghost = (bBlur && UXGearCCHudWidget::BlurOn()) ? 0.f : 1.f;""",
 """		P.EdgeCol = (G5 && Edge.Equals(GlassEdge)) ? GlassEdge5 : Edge; P.Chamfer = Rad; P.EdgeW = G5 ? 1.5f : 1.f; P.Ghost = (bBlur && UXGearCCHudWidget::BlurOn()) ? 0.f : 1.f;   // p272: 見え 5 = 縁 1.5 画素・濃く"""),
("""	const float Hb = H * 0.042f;""",
 """	const float Hb = H * 0.050f;   // p272: 0.042 → 0.050（得点と時計を補足の字の 2 倍へ = 点検 1）"""),
("""	LLine(Canvas, W * 0.315f, Hb + 1.f, W * 0.685f, Hb + 1.f, FLinearColor(0.80f, 0.90f, 1.f, 0.35f), 1.f);
	const float Sc = Sb * 2.15f, Ys = Hb * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;""",
 """	LLine(Canvas, W * 0.330f, Hb + 1.f, W * 0.670f, Hb + 1.f, FLinearColor(0.80f, 0.90f, 1.f, 0.35f), 1.f);   // p272: 板の幅の内（0.315〜0.685 は板の外へ約 20 px 出た = 点検 14）
	const float Sc = Sb * 2.35f, Ys = Hb * 0.5f - LTextH(Canvas, F, Sc) * 0.52f;   // p272: 2.15 → 2.35（補足の字の 2.05 倍）"""),
("""		const float Yd = Hb + H * 0.011f, Rd = H * 0.0068f;""",
 """		const float Yd = Hb + H * 0.009f, Rd = H * 0.0068f;"""),
("""	LGlass(W * 0.405f, H * 0.058f, W * 0.190f, H * 0.040f, H * 0.008f);
	const float Yi = H * 0.078f, Is = H * 0.030f, Rr = Is * 0.72f;""",
 """	LGlass(W * 0.405f, H * 0.066f, W * 0.190f, H * 0.040f, H * 0.008f);   // p272: 帯を高くした分だけ下へ（+0.008）
	const float Yi = H * 0.086f, Is = H * 0.030f, Rr = Is * 0.72f;"""),
("""		LGlass(W * 0.345f, H * 0.100f, W * 0.310f, H * 0.033f, H * 0.008f);""",
 """		LGlass(W * 0.345f, H * 0.108f, W * 0.310f, H * 0.033f, H * 0.008f);"""),
("""		const float Bx0 = W * 0.398f, Bx1 = W * 0.602f, By = H * 0.110f, Bh = H * 0.013f, Bl = Bx1 - Bx0;""",
 """		const float Bx0 = W * 0.398f, Bx1 = W * 0.602f, By = H * 0.118f, Bh = H * 0.013f, Bl = Bx1 - Bx0;"""),
("""		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = H * 0.138f, Gr = H * 0.0085f;""",
 """		const float ToEnd = G->EndgameAtSec - G->Elapsed(), Yp = H * 0.146f, Gr = H * 0.0085f;"""),
("""	const float Is = H * (G5 ? 0.028f : 0.032f), Sn = Sb * (G5 ? 1.2f : 1.4f), Ph = H * (G5 ? 0.042f : 0.048f), Yc = H * (G5 ? 0.178f : 0.160f);   // 見え 5 = コアの制圧の棒と相の時計の下""",
 """	const float Is = H * (G5 ? 0.028f : 0.032f), Sn = Sb * (G5 ? 1.2f : 1.4f), Ph = H * (G5 ? 0.042f : 0.048f), Yc = H * (G5 ? 0.198f : 0.160f);   // 見え 5 = コアの制圧の棒と相の時計の下（p272: 0.178 は相の時計と 0.005 H 重なった）"""),
("""			else if (Me->RoleIdx == 1 && k == 0) { bReady = Me->NetSkill.Charges > 0; if (!bReady) { Why = TEXT("0"); bSec = true; } }   // 批評 1: 0 回でも絵が明るい = 押せると読み違える → 暗く + 0""",
 """			else if (Me->RoleIdx == 1 && k == 0) { bReady = Me->NetSkill.Charges > 0; if (!bReady) { Why = G5 ? FString() : FString(TEXT("0")); bSec = true; } }   // 批評 1: 0 回でも絵が明るい = 押せると読み違える → 暗く + 0 / p272: 見え 5 = 「×0」の札と二重 = 真ん中の「0」は出さない"""),
("""		const float Sn5 = Sb * 1.45f;
		LText(Canvas, F, Cx5, Cy5 - LTextH(Canvas, F, Sn5) * 0.50f, FString::Printf(TEXT("%d"), Ult), bUltOk ? FLinearColor(1.f, 0.88f, 0.45f) : FLinearColor::White, Sn5, 1);""",
 """		const float Sn5 = Sb * 1.20f;   // p272: 単位の % を付けた（最後の批評 =「70」に単位が無い）
		LText(Canvas, F, Cx5, Cy5 - LTextH(Canvas, F, Sn5) * 0.50f, FString::Printf(TEXT("%d%%"), Ult), bUltOk ? FLinearColor(1.f, 0.88f, 0.45f) : FLinearColor::White, Sn5, 1);"""),
])
print("ok")
