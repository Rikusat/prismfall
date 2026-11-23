# -*- coding: utf-8 -*-
# p273 試し（使い捨て・コミットしない）: 見え 6 = 見え 5 のガラスの板を「ぼかしだけの角の丸い四角 + 切り子の板の材（M_CC_UI_Plate = 対角の 2 隅を落とす・縁の光）」へ替える
#   = Ric の追記 3「UI のマテリアルで届くか」の判定の材料。撮る口 5 で xgear.CCShotLookA 5 / B 6 = 同じ瞬間に 平らなガラス ↔ 材のガラス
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
("""	bool G5 = false;                 // 🔴 β P2（§5v + お手本の配置）: このフレームは見え 5""",
 """	bool G5 = false;                 // 🔴 β P2（§5v + お手本の配置）: このフレームは見え 5
	bool G6 = false;                 // 試し（p273）: 見え 6 = 見え 5 + 材のガラス"""),
("""	G5 = G4 && XGearCCCfg::HudLook() >= 5;      // 🔴 β P2（§5v + お手本の配置）""",
 """	G5 = G4 && XGearCCCfg::HudLook() >= 5;      // 🔴 β P2（§5v + お手本の配置）
	G6 = G5 && XGearCCCfg::HudLook() >= 6;      // 試し（p273）"""),
("""		if (!GL || W <= 0.f || H <= 0.f) { return; }
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 6;
		P.Tint = FLinearColor(Base.R, Base.G, Base.B, A >= 0.f ? A : GlassA());""",
 """		if (!GL || W <= 0.f || H <= 0.f) { return; }
		if (G6 && Rad < FMath::Min(W, H) * 0.45f)   // 試し（p273）: 丸い物（円・帯の丸）は前のまま
		{
			// ぼかしだけ（角の丸い四角・角の半径 = 材の落としの 1.75 倍 = 落とした角の外へぼかしが出ない）+ 切り子の板の材（対角の 2 隅を落とす・縁の光）
			const float Chf = H <= 60.f ? 0.32f : 0.14f;   // 小さい板は落としを深く
			const float ChPx = Chf * H;
			FXGearCCHudPlate Pb; Pb.Pos = FVector2f(X, Y); Pb.Size = FVector2f(W, H); Pb.Style = 6;
			Pb.Tint = FLinearColor(0.f, 0.f, 0.f, 0.f); Pb.EdgeCol = FLinearColor(0.f, 0.f, 0.f, 0.f); Pb.Chamfer = FMath::Max(Rad, ChPx * 1.75f); Pb.EdgeW = 1.f;
			Pb.Ghost = (bBlur && UXGearCCHudWidget::BlurOn()) ? 0.f : 1.f;
			GL->Plates.Add(Pb);
			FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 1;
			P.Tint = FLinearColor(Base.R, Base.G, Base.B, A >= 0.f ? A : GlassA());
			P.EdgeCol = FLinearColor(FMath::Min(1.f, Edge.R * 1.1f), FMath::Min(1.f, Edge.G * 1.1f), FMath::Min(1.f, Edge.B * 1.1f), FMath::Min(1.f, Edge.A * 1.25f + 0.10f));
			P.Chamfer = Chf; P.Sweep = -1.f; P.Rainbow = 0.f; P.Fill = 0.f;
			P.EdgeW = FMath::Clamp(2.4f / FMath::Max(H, 1.f), 0.02f, 0.25f);
			GL->Plates.Add(P);
			return;
		}
		FXGearCCHudPlate P; P.Pos = FVector2f(X, Y); P.Size = FVector2f(W, H); P.Style = 6;
		P.Tint = FLinearColor(Base.R, Base.G, Base.B, A >= 0.f ? A : GlassA());"""),
])
print("ok")
