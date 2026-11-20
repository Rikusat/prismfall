# -*- coding: utf-8 -*-
"""p157 — 段 6 b: UMG の版の 1 回目の枚と計器を見ての直し。
   ① 地図の道の線が 6,554 本（1 本ずつ描く）= ゲームスレッド 5.6 → 9 ms。→ 折れ線のまま一覧へ（1 本の道 = 1 回の描き）+ 間引き（地図の幅の 0.6% より近い点は捨てる）。
   ② 板が白い結晶の前で薄い → 板の暗さ 0.56 → 0.64（docs/92 §3 の線 65% の内）。
   ③ 撃破の字が当たりの数に重なる → 0.385 → 0.325。
   ④ 既定を UMG の版へ（xgear.CCHudLook 2）。
   py -3 -X utf8 tools/look/cc_final/p157_hud_umg2.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def load(name):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    return p, (b"\r\n" in raw), raw.decode("utf-8").replace("\r\n", "\n")


def rep(s, a, b, name):
    if s.count(a) != 1:
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:90]))
    return s.replace(a, b)


def main():
    jobs = []
    p, crlf, s = load("XGearCCHudWidget.h")
    if "FXGearCCHudPoly" in s:
        print("もう当たっている")
        return 0
    s = rep(s, "struct FXGearCCHudList\n{\n",
            "struct FXGearCCHudPoly { TArray<FVector2f> Pts; FLinearColor Col = FLinearColor::White; float Th = 1.f; };   // 折れ線（1 回の描き）\n"
            "struct FXGearCCHudList\n{\n\tTArray<FXGearCCHudPoly> Polys;\n", "Widget.h")
    s = rep(s, "\tvoid Reset() { Plates.Reset(); Texts.Reset(); Lines.Reset(); }\n", "\tvoid Reset() { Plates.Reset(); Texts.Reset(); Lines.Reset(); Polys.Reset(); }\n", "Widget.h")
    s = rep(s, "\tint32 Num() const { return Plates.Num() + Texts.Num() + Lines.Num(); }\n", "\tint32 Num() const { return Plates.Num() + Texts.Num() + Lines.Num() + Polys.Num(); }\n", "Widget.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHudWidget.cpp")
    s = rep(s, "\t// ---- 線 ----\n\t++L;\n",
            "\t// ---- 折れ線（地図の道）----\n\t++L;\n"
            "\tfor (const FXGearCCHudPoly& Pl : List.Polys)\n"
            "\t{\n"
            "\t\tif (Pl.Pts.Num() < 2) { continue; }\n"
            "\t\tTArray<FVector2f> Pts;\n"
            "\t\tPts.Reserve(Pl.Pts.Num());\n"
            "\t\tfor (const FVector2f& Q : Pl.Pts) { Pts.Add(FVector2f(Q.X * Inv, Q.Y * Inv)); }\n"
            "\t\tFSlateDrawElement::MakeLines(Out, L, G.ToPaintGeometry(), Pts, ESlateDrawEffect::None, Pl.Col, true, FMath::Max(1.f, Pl.Th * Inv));\n"
            "\t}\n"
            "\t// ---- 線 ----\n\t++L;\n", "Widget.cpp")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHUDLook.cpp")
    s = rep(s, "\tconst FLinearColor Panel(0.02f, 0.03f, 0.06f, 0.56f);\n", "\tconst FLinearColor Panel(0.015f, 0.025f, 0.055f, 0.64f);   // 板の暗さ（docs/92 §3: 65% まで）\n", "Look.cpp")
    s = rep(s, "\tfor (const FXGearCCRoute& R : B->Routes) { Poly(R.Pts, false); }\n\tfor (const FXGearCCRoute& R : B->Loops) { Poly(R.Pts, true); }\n",
            "\tif (GL)\n"
            "\t{\n"
            "\t\t// 🔴 一覧のとき = 折れ線のまま渡す（1 本の道 = 1 回の描き）。点は間引いて盤面ごとに 1 回だけ作る（0〜1 の地図の座標）\n"
            "\t\tif (LookRoadBoard != B)\n"
            "\t\t{\n"
            "\t\t\tLookRoadBoard = B;\n"
            "\t\t\tLookRoads.Reset();\n"
            "\t\t\tint32 NIn = 0, NOut = 0;\n"
            "\t\t\tauto AddRoad = [&](const TArray<FVector2D>& Pts, bool bClosed)\n"
            "\t\t\t{\n"
            "\t\t\t\tTArray<FVector2f> O;\n"
            "\t\t\t\tfor (int32 i = 0; i < Pts.Num(); ++i)\n"
            "\t\t\t\t{\n"
            "\t\t\t\t\tconst FVector2f Q(FMath::Clamp(float((Pts[i].X - Bm.X) / Sz.X), 0.f, 1.f), FMath::Clamp(float(1.0 - (Pts[i].Y - Bm.Y) / Sz.Y), 0.f, 1.f));\n"
            "\t\t\t\t\t++NIn;\n"
            "\t\t\t\t\tif (O.Num() == 0 || i == Pts.Num() - 1 || FVector2f::Distance(O.Last(), Q) >= 0.006f) { O.Add(Q); }\n"
            "\t\t\t\t}\n"
            "\t\t\t\tif (bClosed && O.Num() > 2) { O.Add(O[0]); }\n"
            "\t\t\t\tNOut += O.Num();\n"
            "\t\t\t\tif (O.Num() >= 2) { LookRoads.Add(MoveTemp(O)); }\n"
            "\t\t\t};\n"
            "\t\t\tfor (const FXGearCCRoute& R : B->Routes) { AddRoad(R.Pts, false); }\n"
            "\t\t\tfor (const FXGearCCRoute& R : B->Loops) { AddRoad(R.Pts, true); }\n"
            "\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 地図の道: 折れ線 %d 本・点 %d → %d（間引いた）\"), LookRoads.Num(), NIn, NOut);\n"
            "\t\t}\n"
            "\t\tfor (const TArray<FVector2f>& Rd : LookRoads)\n"
            "\t\t{\n"
            "\t\t\tFXGearCCHudPoly Pl;\n"
            "\t\t\tPl.Col = Road; Pl.Th = 1.f;\n"
            "\t\t\tPl.Pts.Reserve(Rd.Num());\n"
            "\t\t\tfor (const FVector2f& Q : Rd) { Pl.Pts.Add(FVector2f(Mx + Mw * Q.X, My + Mh * Q.Y)); }\n"
            "\t\t\tGL->Polys.Add(MoveTemp(Pl));\n"
            "\t\t}\n"
            "\t}\n"
            "\telse\n"
            "\t{\n"
            "\t\tfor (const FXGearCCRoute& R : B->Routes) { Poly(R.Pts, false); }\n"
            "\t\tfor (const FXGearCCRoute& R : B->Loops) { Poly(R.Pts, true); }\n"
            "\t}\n", "Look.cpp")
    s = rep(s, "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] UMG: 板 %d・字 %d・線 %d ｜", "UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] UMG: 板 %d・字 %d・線 %d（+ 地図の道の折れ線）｜", "Look.cpp")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHUD.h")
    s = rep(s, "\tFXGearCCHudList HudList;\n",
            "\tFXGearCCHudList HudList;\n"
            "\tTArray<TArray<FVector2f>> LookRoads;                 // 地図の道（間引いた折れ線・0〜1 の地図の座標・盤面ごとに 1 回）\n"
            "\tconst class UXGearCCBoard* LookRoadBoard = nullptr;\n", "HUD.h")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHUD.cpp")
    s = rep(s, "LookTileAt(Cx - Wk2 * 0.5f - H * 0.016f, H * 0.380f,", "LookTileAt(Cx - Wk2 * 0.5f - H * 0.016f, H * 0.320f,", "HUD.cpp")
    s = rep(s, "LookTextAt(Cx, H * 0.385f, Kn,", "LookTextAt(Cx, H * 0.325f, Kn,", "HUD.cpp")
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCCfg.cpp")
    s = rep(s, "static int32 GXGearCCHudLook = 1;\n", "static int32 GXGearCCHudLook = 2;\n", "Cfg.cpp")
    s = rep(s, "TEXT(\"CC: 試合の HUD の見え（1 = 既定 = 段 6 b の見え / 0 = 前の見え = 定位置だけの版）\"));",
            "TEXT(\"CC: 試合の HUD の見え（2 = 既定 = UMG と UI 用の材の版〔docs/92〕/ 1 = 画面に直に描く版 / 0 = 最初の見え = 定位置だけ）\"));", "Cfg.cpp")
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
