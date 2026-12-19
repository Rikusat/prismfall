# -*- coding: utf-8 -*-
"""RI1 段 1: 見本と並べた画 d1 を見ての直し
  ① 氷の板 = 濃さを上げる（赤い床の上で桃色に見えた = 見本は白と水色）・広がる先の白い帯を濃く
  ② 範囲の縁の線 = 自チームの色の線の芯に白を混ぜる（赤い床の上の赤い線が読めなかった）
  ③ クラゲの傘 = 輪郭を暗い黄緑で縁取る + 面を濃く（昼の明るい空で薄い塊に見えた）
  ④ クラゲの糸 = 短く・揺れを大きく（真っ直ぐな線 5 本に見えた）
  ⑤ 口 xgear.CCRiDemoFoe（開発の版だけ）= 見えを相手チームの物として出す / xgear.CCRiDemoFwd = 場を自機の前 N m に出す（縁の全体が画面に入る）"""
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
    ('''    " float va = lerp(0.30, 0.72, h); float dk = lerp(0.52, 1.18, hb);"''',
     '''    " float va = lerp(0.50, 0.88, h); float dk = lerp(0.52, 1.18, hb);"'''),
    ('''    " float al = saturate((va * (1.0 + 0.7 * bright) + shim) * thin + bright * 0.42) * body;"''',
     '''    " float al = saturate((va * (1.0 + 0.7 * bright) + shim) * thin + bright * 0.62) * body;"'''),
    ('''    " col = lerp(col, Rim.rgb * RK, saturate(rl + rg)); al = max(al, max(rl * 0.96, rg));"''',
     '''    " float rc = (1.0 - smoothstep(0.02, 0.07, abs(dd0 - rf))) * rk;"                                   # 線の芯（幅 約 0.1 m）= 白を混ぜる（床が自チームの色でも線が読める）
    " col = lerp(col, lerp(Rim.rgb * RK, " + WHITE + " * WK, rc * 0.65), saturate(rl + rg)); al = max(al, max(rl * 0.96, rg));"'''),
    ('''    " float3 col = lerp(cFace, cEdge, edge) + float3(0.96, 1.0, 0.86) * (scan * 1.2 + accent * 1.6);"
    " float al = lerp(face + scan, lerp(0.78, 0.96, P1), edge);"
    " al = saturate(al + accent * 0.6 + (1.0 - ndv) * 0.10) * (1.0 - saturate(P3));"''',
     '''    " float sil = pow(1.0 - ndv, 2.2) * (1.0 - P1);"                                                       # 輪郭（視線に沿う面）= 外の殻だけ暗い黄緑で縁取る
    " float3 col = lerp(cFace, cEdge, edge) + float3(0.96, 1.0, 0.86) * (scan * 1.2 + accent * 1.6);"
    " col = lerp(col, lime * 0.22, sil * 0.85);"
    " float al = lerp(face + 0.14 + scan, lerp(0.84, 0.96, P1), edge);"
    " al = saturate(al + accent * 0.6 + sil * 0.62) * (1.0 - saturate(P3));"'''),
])

patch(X + "XGearCCCombatView8.cpp", [
    ('''				const float Back = Sz * (55.f + 60.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 2 倍）
				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (5.f + 5.f * float(s));''',
     '''				const float Back = Sz * (26.f + 36.f * float(s + 1));   // 傘の大きさに比べた道のり（糸の長さ = 傘の約 1.3 倍・撮り d1 = 2 倍は真っ直ぐな線に見えた）
				const float Sw = FMath::Sin(Tw * 7.f + float(k) * 1.7f + float(s) * 0.9f) * (9.f + 11.f * float(s));'''),
    ('''	int32 GRiDemoNeg = 0;''',
     '''	int32 GRiDemoFoe = 0;
	FAutoConsoleVariableRef CVarRiDemoFoe(TEXT("xgear.CCRiDemoFoe"), GRiDemoFoe,
		TEXT("CC RI1 段 1（開発の版だけ）: 1 = 口で出すスローフィールドを相手チームの物として出す（範囲の縁の線が相手チームの色）。0 = 既定 = 自チーム"), ECVF_Cheat);
	float GRiDemoFwd = 0.f;
	FAutoConsoleVariableRef CVarRiDemoFwd(TEXT("xgear.CCRiDemoFwd"), GRiDemoFwd,
		TEXT("CC RI1 段 1（開発の版だけ）: 口で出すスローフィールドの中心を自機の前 N m に置く（縁の全体が画面に入る）。0 = 既定 = 自機の足元"), ECVF_Cheat);
	int32 GRiDemoNeg = 0;'''),
    ('''	const int32 GRiDemoNeg = 0;''', '''	const int32 GRiDemoNeg = 0, GRiDemoFoe = 0; const float GRiDemoFwd = 0.f;'''),
    ('''		FX3Field F; F.T0 = Tw; F.Pos = Floor(Me->GetActorLocation()); F.Rm = 14.f; F.Team = Me->Team; F.Life = KFieldLife;''',
     '''		FX3Field F; F.T0 = Tw; F.Pos = Floor(Me->GetActorLocation() + Me->GetActorForwardVector() * (GRiDemoFwd * 100.f)); F.Rm = 14.f; F.Team = GRiDemoFoe ? 1 - Me->Team : Me->Team; F.Life = KFieldLife;'''),
    ('''			X3PinF = FX3Field(); X3PinF.Pos = Floor(Me->GetActorLocation()); X3PinF.Rm = 14.f; X3PinF.Team = Me->Team;''',
     '''			X3PinF = FX3Field(); X3PinF.Pos = Floor(Me->GetActorLocation() + Me->GetActorForwardVector() * (GRiDemoFwd * 100.f)); X3PinF.Rm = 14.f; X3PinF.Team = GRiDemoFoe ? 1 - Me->Team : Me->Team;'''),
])
p = R + r"\tools\net\xgear_pkg_check.py"
s = io.open(p, encoding="utf-8", newline="").read()
a = '("xgear.CCRiDemoNeg", "開発の版だけ", 0),'
assert s.count(a) == 1
s = s.replace(a, a + ' ("xgear.CCRiDemoFoe", "開発の版だけ", 0), ("xgear.CCRiDemoFwd", "開発の版だけ", 0),')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
