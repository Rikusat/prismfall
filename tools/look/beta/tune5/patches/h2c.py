# -*- coding: utf-8 -*-
# Ric 2026-12-10（試合中の HUD の部品）: 1 回目の枚（hud_a1）を見た直し。
#   ① 明るい盤面（白い石の床）で、絵の光（半透明の水色・桃色）が白に沈む = 前の線の形に在った暗い下敷きが無い → 同じ絵を暗い一色で少し大きく先に描く（影）。口 xgear.CCHudPartShadow（既定 0.80・0 = 影なし）
#   ② 遠い敵（62 m）の印が小さすぎて役の印が読めない（絵の幅 0.038 H = 900p で 34 px）→ 近い 0.080 H 〜 遠い 0.050 H（下限）
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

NL, T = tp.NL, tp.TAB
s = tp.load("XGearCCHUD.cpp")

s = tp.ins_before(s, "static int32 GXGearCCHudMatchN[4] = { 0, 0, 0, 0 };", [
    "static float GXGearCCHudPartShadow = 0.80f;",
    "static FAutoConsoleVariableRef CVarXGearCCHudPartShadow(TEXT(\"xgear.CCHudPartShadow\"), GXGearCCHudPartShadow, TEXT(\"CC Ric 2026-12-10: 部品の照準と敵の印の暗い下敷き（同じ絵を暗い一色で少し大きく先に描く = 明るい床の上で沈まない）の濃さ。既定 0.80・0 = 下敷きなし\"));",
])
# 影つきで描く手（影 = 同じ絵・暗い一色・Grow 画素ずつ外へ）
lines = s.split(NL)
i0 = [i for i, l in enumerate(lines) if l.startswith("static void XGearCCHudTexTile(UCanvas* C, UTexture2D* Tx")]
assert len(i0) == 1
j = i0[0]
while lines[j] != "}":
    j += 1
lines[j + 1:j + 1] = [
    "// 影つき（Ric 2026-12-10・1 回目の枚の直し）: 同じ絵を暗い一色で Grow 画素ずつ外へ広げて先に描く → 絵を描く",
    "static void XGearCCHudTexTileSh(UCanvas* C, UTexture2D* Tx, float X, float Y, float Wd, float Ht, float U0, float V0, float U1, float V1, const FLinearColor& Col, float Grow)",
    "{",
    T + "const float Ka = FMath::Clamp(GXGearCCHudPartShadow, 0.f, 1.f) * Col.A;",
    T + "if (Ka > 0.01f && Wd > 0.f && Ht > 0.f)",
    T + "{",
    T + T + "const FLinearColor Sc(0.f, 0.f, 0.03f, Ka);",
    T + T + "XGearCCHudTexTile(C, Tx, X - Grow, Y - Grow, Wd + Grow * 2.f, Ht + Grow * 2.f, U0, V0, U1, V1, Sc);",
    T + T + "XGearCCHudTexTile(C, Tx, X, Y + FMath::Max(1.f, Grow * 0.5f), Wd, Ht, U0, V0, U1, V1, Sc);   // 少し下へずらしたもう 1 枚 = 線の芯の下にも暗さが入る",
    T + "}",
    T + "XGearCCHudTexTile(C, Tx, X, Y, Wd, Ht, U0, V0, U1, V1, Col);",
    "}",
]
s = NL.join(lines)

# 敵の印の大きさ
s = tp.rep(s, "const float MkW = H * FMath::Clamp(0.064f * 40.f / FMath::Max(DistM, 20.f), 0.038f, 0.064f) * FMath::Clamp(GXGearCCHudMarkK, 0.3f, 3.f);   // 絵の幅（画素）",
           "const float MkW = H * FMath::Clamp(0.080f * 40.f / FMath::Max(DistM, 20.f), 0.050f, 0.080f) * FMath::Clamp(GXGearCCHudMarkK, 0.3f, 3.f);   // 絵の幅（画素）= 40 m の内 0.080 H・64 m から先 0.050 H（下限 = 役の印が読める大きさ）")
s = tp.rep(s, "大きさ = 距離で変える（40 m の内 = 絵の幅 0.064 H・遠く = 0.038 H が下限）", "大きさ = 距離で変える（40 m の内 = 絵の幅 0.080 H・遠く = 0.050 H が下限）")
s = tp.rep(s, "（既定 1.0 = 絵の幅が画面の高さの 0.064〔40 m の内〕〜 0.038〔遠く〕）", "（既定 1.0 = 絵の幅が画面の高さの 0.080〔40 m の内〕〜 0.050〔遠く〕）")
# 影つきへ
s = tp.rep(s, "XGearCCHudTexTile(Canvas, MkTex, float(Sp.X) - Sd * (Bx4[0] + Bx4[2]) * 0.5f / 256.f, ArtCy - Sd * (Bx4[1] + Bx4[3]) * 0.5f / 256.f, Sd, Sd, 0.f, 0.f, 1.f, 1.f, FLinearColor::White);",
           "XGearCCHudTexTileSh(Canvas, MkTex, float(Sp.X) - Sd * (Bx4[0] + Bx4[2]) * 0.5f / 256.f, ArtCy - Sd * (Bx4[1] + Bx4[3]) * 0.5f / 256.f, Sd, Sd, 0.f, 0.f, 1.f, 1.f, FLinearColor::White, FMath::Max(1.5f, H / 540.f));")
s = tp.rep(s, "XGearCCHudTexTile(Canvas, MkBar, BX0, BY0, MkBarS, BHt, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.35f, 0.35f, 0.40f, 0.55f));",
           "XGearCCHudTexTile(Canvas, MkBar, BX0 - 1.5f, BY0 - 1.5f, MkBarS + 3.f, BHt + 3.f, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.f, 0.f, 0.03f, FMath::Clamp(GXGearCCHudPartShadow, 0.f, 1.f)));   // 暗い下敷き" + NL +
           T * 6 + "XGearCCHudTexTile(Canvas, MkBar, BX0, BY0, MkBarS, BHt, 0.f, 0.f, 1.f, 1.f, FLinearColor(0.35f, 0.35f, 0.40f, 0.55f));")
s = tp.rep(s, "XGearCCHudTexTile(Canvas, TxX, Cx - Sx * 0.5f, Cy - Sx * 0.5f, Sx, Sx, 0.f, 0.f, 1.f, 1.f, FLinearColor(1.f, 1.f, 1.f, 0.95f));",
           "XGearCCHudTexTileSh(Canvas, TxX, Cx - Sx * 0.5f, Cy - Sx * 0.5f, Sx, Sx, 0.f, 0.f, 1.f, 1.f, FLinearColor::White, FMath::Max(1.f, FMath::RoundToFloat(H / 720.f)));")
tp.save("XGearCCHUD.cpp", s)
tp.commit()
