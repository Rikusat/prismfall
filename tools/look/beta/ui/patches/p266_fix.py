# -*- coding: utf-8 -*-
# p266: 見え 4 の直し 3 つ = 拠点の印の間隔（「47%2」）・味方の一覧の名前を太く・自機の板の数字の余白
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
# 拠点の印の間隔: ±0.068 → ±0.080（コアの制圧の % とサブ 2 の番号が詰まって「47%2」に見えた = b265 の決着の枚）・板を 0.30 → 0.32
("""	const float Pw = W * 0.300f, Ph = H * 0.100f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.010f;
	LGlass(Px, Py, Pw, Ph, H * 0.012f);""",
 """	const float Pw = W * 0.320f, Ph = H * 0.100f, Px = W * 0.5f - Pw * 0.5f, Py = H * 0.010f;   // p266: 0.30 → 0.32（拠点の印の間隔を広げた分）
	LGlass(Px, Py, Pw, Ph, H * 0.012f);"""),
("""	Site(W * 0.5f - W * 0.068f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.5f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.5f + W * 0.068f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);""",
 """	// p266: 間隔 ±0.068 → ±0.080（b265 の決着の枚でコアの「47%」とサブ 2 の番号「2」が詰まって「47%2」に読めた）
	Site(W * 0.5f - W * 0.080f, TEXT("U63"), 1, G->SubOwner0, G->SubCapTeam0, G->SubProgress0, false);
	Site(W * 0.5f, TEXT("U62"), 0, G->CoreOwner, G->CoreCapTeam, G->CoreProgress, G->bCoreContested);
	Site(W * 0.5f + W * 0.080f, TEXT("U63"), 2, G->SubOwner1, G->SubCapTeam1, G->SubProgress1, false);"""),
# 味方の一覧の名前 = 字の太さを上げる（細い字は最も明るい結晶の前で弱かった = b265 の g1_e_status_3）。板は濃くしない
("""		LName(Nx, Yr + Rh * 0.04f, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f), Npx, 0);""",
 """		// p266: 名前 = 斜めの SemiBold（細い Light は最も明るい結晶の前で弱かった = 板を濃くせず字を太く）
		LText(Canvas, XGearCCCfg::HudFont(), Nx, Yr + Rh * 0.02f, A->NameTag, A->bDead ? FLinearColor(0.60f, 0.62f, 0.68f, 1.f) : FLinearColor(0.95f, 0.97f, 1.f, 1.f), Npx / KPx, 0);"""),
# 自機の板の数字: 見え 4 の数字は幅が広い = 右の端を内へ・計器を短く（「100%」が右下の角の飾りと計器の端に触れた）
("""			const float Lw = W * 0.046f, Xg = X0 + Lw, Gw = (Xr - X0) - Lw - W * 0.032f;""",
 """			const float Lw = W * 0.046f, Xg = X0 + Lw, Gw = (Xr - X0) - Lw - W * (G4 ? 0.050f : 0.032f);   // p266: 見え 4 の数字は幅が広い = 計器を短く
			const float Xrn = G4 ? Xr - W * 0.008f : Xr;   // p266: 数字の右の端（見え 4 = 右下の角の飾りから離す）"""),
("""			LText(Canvas, F, Xr, Y0 + H * 0.100f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);""",
 """			LText(Canvas, F, Xrn, Y0 + H * 0.100f, FString::Printf(TEXT("%d"), Meter), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);"""),
("""				LText(Canvas, F, Xr, Y0 + H * 0.126f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);""",
 """				LText(Canvas, F, Xrn, Y0 + H * 0.126f, FString::Printf(TEXT("%d%%"), FMath::RoundToInt(Me->Move->BoostMeter * 100.f)), FLinearColor(0.9f, 0.95f, 1.f), Sb * 0.95f, 2);"""),
])
print("ok")
