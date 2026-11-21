# -*- coding: utf-8 -*-
"""p160 — 批評役の 4 ラウンド目の共通の指摘への直し（UMG の版の側だけ・見えだけ）。
   ① 機体の体にチームの色が無い・印が機体から離れて浮く → 機体を囲む四隅の枠（チームの色・見通しの在る機体だけ = 印と同じ条件）+ 印を枠のすぐ上へ。
   ② 当たりの数が画面の中央に固定 = 何に当たった数か分からない → 当てた相手が画面に居るときは、その相手の印の横に出す（中央の板は出さない）。
   ③ 倒した相手が壊れる絵が枚に入らない → 撃破の効果に、上へ抜ける長い光の筋（0.5〜0.9 秒）を足す（効果の表 = content の工程 22 が作り直す）。
   ④ コアの札が同じ「争奪」で色が違う → 争奪の間は札の地を琥珀に統一。
   ⑤ 状態の札が小さくて目に入らない → 字を大きく + 画面の左右の縁に状態の色の細い帯。HP が 25% を切ったら赤い帯。
   ⑥ 「^」の印が何か書かれていない →「機首」の字を添える。被弾の向きの弧に暗い下線。
   py -3 -X utf8 tools/look/cc_final/p160_round4_fixes.py"""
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
        raise SystemExit("🔴 %s: 錨が %d 個: %s" % (name, s.count(a), a[:100]))
    return s.replace(a, b)


def main():
    jobs = []
    # ════ HUD.cpp ════
    p, crlf, s = load("XGearCCHUD.cpp")
    n = "HUD.cpp"
    if "LookBracket" in s:
        print("もう当たっている")
        return 0
    # ① 枠 + 印を枠の上へ: 印の位置（Sp）を決めた直後に、船体の箱の 8 隅を画面へ写して四隅の枠を描く
    s = rep(s, "\t\t\t\t\tconst FVector Sp = Project(Top);\n\t\t\t\t\tif (Sp.Z <= 0.f || Sp.X < 0.f || Sp.X > W || Sp.Y < 0.f || Sp.Y > H) { continue; }\n",
            "\t\t\t\t\tFVector Sp = Project(Top);\n\t\t\t\t\tif (Sp.Z <= 0.f || Sp.X < 0.f || Sp.X > W || Sp.Y < 0.f || Sp.Y > H) { continue; }\n"
            "\t\t\t\t\tif (LookIsList() && Ot->Hull)\n"
            "\t\t\t\t\t{\n"
            "\t\t\t\t\t\t// 🔴 批評役 4 ラウンド目（LookBracket）: 機体を囲む四隅の枠 = チームの色を機体に付ける（機体の材は触らない）。印は枠のすぐ上へ = 機体から離れて浮かない\n"
            "\t\t\t\t\t\tconst FVector Ex = Ot->Hull->GetScaledBoxExtent();\n"
            "\t\t\t\t\t\tconst FTransform Tf = Ot->Hull->GetComponentTransform();\n"
            "\t\t\t\t\t\tfloat X0 = 1e9f, Y0 = 1e9f, X1 = -1e9f, Y1 = -1e9f;\n"
            "\t\t\t\t\t\tbool bAll = true;\n"
            "\t\t\t\t\t\tfor (int32 c = 0; c < 8; ++c)\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tconst FVector Pc = Project(Tf.TransformPosition(FVector((c & 1) ? Ex.X : -Ex.X, (c & 2) ? Ex.Y : -Ex.Y, (c & 4) ? Ex.Z : -Ex.Z)));\n"
            "\t\t\t\t\t\t\tif (Pc.Z <= 0.f) { bAll = false; break; }\n"
            "\t\t\t\t\t\t\tX0 = FMath::Min(X0, float(Pc.X)); X1 = FMath::Max(X1, float(Pc.X)); Y0 = FMath::Min(Y0, float(Pc.Y)); Y1 = FMath::Max(Y1, float(Pc.Y));\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\tif (bAll && X1 - X0 > H * 0.012f && X1 - X0 < W * 0.6f)\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tconst float Pad = H * 0.006f;\n"
            "\t\t\t\t\t\t\tX0 -= Pad; X1 += Pad; Y0 -= Pad; Y1 += Pad;\n"
            "\t\t\t\t\t\t\tconst float Lx = FMath::Clamp((X1 - X0) * 0.22f, H * 0.006f, H * 0.035f), Ly = FMath::Clamp((Y1 - Y0) * 0.30f, H * 0.005f, H * 0.030f);\n"
            "\t\t\t\t\t\t\tconst FLinearColor Bc = XGearCCCfg::TeamColor(Ot->Team, Me->Team);\n"
            "\t\t\t\t\t\t\tfor (int32 Pass = 0; Pass < 2; ++Pass)\n"
            "\t\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\t\tconst FLinearColor Cc = Pass == 0 ? FLinearColor(0.f, 0.f, 0.02f, 0.6f) : Bc;\n"
            "\t\t\t\t\t\t\t\tconst float Th = Pass == 0 ? 5.f : 2.5f;\n"
            "\t\t\t\t\t\t\t\tDrawLine(X0, Y0, X0 + Lx, Y0, Cc, Th); DrawLine(X0, Y0, X0, Y0 + Ly, Cc, Th);\n"
            "\t\t\t\t\t\t\t\tDrawLine(X1, Y0, X1 - Lx, Y0, Cc, Th); DrawLine(X1, Y0, X1, Y0 + Ly, Cc, Th);\n"
            "\t\t\t\t\t\t\t\tDrawLine(X0, Y1, X0 + Lx, Y1, Cc, Th); DrawLine(X0, Y1, X0, Y1 - Ly, Cc, Th);\n"
            "\t\t\t\t\t\t\t\tDrawLine(X1, Y1, X1 - Lx, Y1, Cc, Th); DrawLine(X1, Y1, X1, Y1 - Ly, Cc, Th);\n"
            "\t\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\t\tSp.X = (X0 + X1) * 0.5f;\n"
            "\t\t\t\t\t\t\tSp.Y = FMath::Max(Y0 - H * 0.022f, H * 0.02f);   // 印 = 枠の上の辺のすぐ上\n"
            "\t\t\t\t\t\t\t++LookBracketN;\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t}\n", n)
    # ② 当たりの数を相手の印の横へ（当てた直後 0.7 秒・相手が画面に居るとき）
    s = rep(s, "\t\t\t\t\tif (bV2 && !bAlly)\n\t\t\t\t\t{\n\t\t\t\t\t\t// 🔴 段 6 b: 当てた直後（0.25 秒）= 印が白く大きく（当たった相手の側に出る手応え）\n",
            "\t\t\t\t\tif (LookIsList() && !bAlly && Me->HitNumT > 0.f)\n"
            "\t\t\t\t\t{\n"
            "\t\t\t\t\t\t// 🔴 批評役 4 ラウンド目: 当たりの数は当てた相手の横に出す（何に当たった数かが分かる）。中央の板はこのフレームは出さない\n"
            "\t\t\t\t\t\tif (const FVector2f* Hs3 = Me->HitSeen.Find(const_cast<AXGearCCPawn*>(Ot)))\n"
            "\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\tif (Hs3->X > 1.3f && !bLookHitAtTarget)\n"
            "\t\t\t\t\t\t\t{\n"
            "\t\t\t\t\t\t\t\tbLookHitAtTarget = true;\n"
            "\t\t\t\t\t\t\t\tLookTextAt(Sp.X + R * 1.8f, Sp.Y - R * 1.2f, FString::Printf(TEXT(\"%d\"), FMath::RoundToInt(Me->HitNum)), FLinearColor(1.f, 0.93f, 0.5f, FMath::Min(1.f, Me->HitNumT * 2.f)), 2.4f * H / 900.f, 0);\n"
            "\t\t\t\t\t\t\t}\n"
            "\t\t\t\t\t\t}\n"
            "\t\t\t\t\t}\n"
            "\t\t\t\t\tif (bV2 && !bAlly)\n\t\t\t\t\t{\n\t\t\t\t\t\t// 🔴 段 6 b: 当てた直後（0.25 秒）= 印が白く大きく（当たった相手の側に出る手応え）\n", n)
    s = rep(s, "\t\t\t\t\t\tif (LookIsList())\n\t\t\t\t\t\t{\n\t\t\t\t\t\t\tLookTileAt(Cx + H * 0.030f, Cy - H * 0.074f,",
            "\t\t\t\t\t\tif (LookIsList() && bLookHitAtTarget) { }   // 相手の横に出した\n"
            "\t\t\t\t\t\telse if (LookIsList())\n\t\t\t\t\t\t{\n\t\t\t\t\t\t\tLookTileAt(Cx + H * 0.030f, Cy - H * 0.074f,", n)
    s = rep(s, "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && Me->MaxHP > 0.f);   // 🔴 段 6 b: UMG の版 = この後の新しい見えの描きは一覧へ\n",
            "\tLookFrameBegin(XGearCCCfg::HudLook() >= 2 && Me->MaxHP > 0.f);   // 🔴 段 6 b: UMG の版 = この後の新しい見えの描きは一覧へ\n\tbLookHitAtTarget = false;\n", n)
    # ⑥ 「機首」の字
    s = rep(s, "\t\t\t\tSeg(Nx - S2, Ny + S2, Nx, Ny, Ret, Th); Seg(Nx, Ny, Nx + S2, Ny + S2, Ret, Th);\n",
            "\t\t\t\tSeg(Nx - S2, Ny + S2, Nx, Ny, Ret, Th); Seg(Nx, Ny, Nx + S2, Ny + S2, Ret, Th);\n"
            "\t\t\t\tif (LookIsList()) { LookTextAt(Nx, Ny + S2 * 1.4f, TEXT(\"機首\"), FLinearColor(0.92f, 0.95f, 1.f, 0.9f), 1.f, 1); }   // 批評役 4 ラウンド目: 何の印かを書く\n", n)
    s = rep(s, "\tif (ExtrasLogged % 600 == 0 && bV2) {", "\tif (ExtrasLogged % 600 == 0 && bV2) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-HUD] 機体を囲む枠: 描いた %d 回（累計・見通しの在る機体だけ）\"), LookBracketN); }\n\tif (ExtrasLogged % 600 == 0 && bV2) {", n)
    jobs.append((p, crlf, s))

    p, crlf, s = load("XGearCCHUD.h")
    s = rep(s, "\tFXGearCCHudList HudList;\n", "\tFXGearCCHudList HudList;\n\tint32 LookBracketN = 0;\n\tbool bLookHitAtTarget = false;       // このフレーム、当たりの数を相手の横に出した\n", "HUD.h")
    jobs.append((p, crlf, s))

    # ════ Look.cpp ════
    p, crlf, s = load("XGearCCHUDLook.cpp")
    n = "Look.cpp"
    # ④ 争奪 = 札の地を琥珀に統一
    s = rep(s, "\t\tconst bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !(GL && bContest);",
            "\t\tconst FLinearColor BaseC = (GL && bContest) ? FLinearColor(0.42f, 0.30f, 0.06f, 0.88f) : Base;   // 争奪 = 札の地は琥珀（持ち主の色を混ぜない = 批評役 4 ラウンド目）\n"
            "\t\tconst bool bCap = Cap >= 0 && Own != Cap && Pg > 0.f && !(GL && bContest);", n)
    s = rep(s, "\t\tLPlate(Canvas, X0, Yc, Wc, Hc, Base, FLinearColor(Ec.R, Ec.G, Ec.B, 0.9f), 0.30f,", "\t\tLPlate(Canvas, X0, Yc, Wc, Hc, BaseC, FLinearColor(Ec.R, Ec.G, Ec.B, 0.9f), 0.30f,", n)
    # ⑦ コントラストの計器（hud_contrast.py）: スキルの枠の字 2.9〜3.8・拠点の札 3.8〜4.8 = 線 4.5 を切る → 小さい板は濃くする（大きい板の 65% の線は面積の話）
    s = rep(s, "const FLinearColor Tint = bUltReady ? FLinearColor(0.30f, 0.24f, 0.06f, 0.82f) : (bReady ? FLinearColor(0.05f, 0.08f, 0.13f, 0.74f) : FLinearColor(0.02f, 0.03f, 0.05f, 0.58f));",
            "const FLinearColor Tint = bUltReady ? FLinearColor(0.20f, 0.155f, 0.03f, 0.90f) : (bReady ? FLinearColor(0.025f, 0.045f, 0.085f, 0.86f) : FLinearColor(0.012f, 0.02f, 0.04f, 0.80f));", n)
    s = rep(s, "const FLinearColor Base = Own == Mine ? FLinearColor(CM.R * 0.55f, CM.G * 0.55f, CM.B * 0.55f, 0.85f) : (Own == Theirs ? FLinearColor(CT.R * 0.55f, CT.G * 0.55f, CT.B * 0.55f, 0.85f) : FLinearColor(0.20f, 0.21f, 0.25f, 0.80f));",
            "const float Kc = GL ? 0.38f : 0.55f;\n"
            "\t\tconst FLinearColor Base = Own == Mine ? FLinearColor(CM.R * Kc, CM.G * Kc, CM.B * Kc, GL ? 0.92f : 0.85f) : (Own == Theirs ? FLinearColor(CT.R * Kc, CT.G * Kc, CT.B * Kc, GL ? 0.92f : 0.85f) : (GL ? FLinearColor(0.09f, 0.10f, 0.13f, 0.90f) : FLinearColor(0.20f, 0.21f, 0.25f, 0.80f)));", n)
    # ⑤ 状態の札を大きく + 画面の縁の帯
    s = rep(s, "\t\tconst float Sc = Sb * (b2 ? 1.1f : 1.25f), Th = LTextH(Canvas, F, Sc);\n", "\t\tconst float Sc = Sb * (b2 ? 1.45f : 1.25f), Th = LTextH(Canvas, F, Sc);\n", n)
    s = rep(s, "\t\t\tconst float Yr = H * 0.862f;\n",
            "\t\t\tconst float Yr = H * 0.842f;\n"
            "\t\t\t// 画面の左右の縁に、いちばん重い状態の色の細い帯（撃たれている最中でも目の端に入る・中央は覆わない）\n"
            "\t\t\tif (Rows.Num() > 0)\n"
            "\t\t\t{\n"
            "\t\t\t\tconst FLinearColor Ce = StatCol[Rows[0].Kind];\n"
            "\t\t\t\tconst float Pu = 0.55f + 0.25f * FMath::Sin(Rt * 6.f);\n"
            "\t\t\t\tLTile(Canvas, 0.f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));\n"
            "\t\t\t\tLTile(Canvas, W * 0.994f, H * 0.20f, W * 0.006f, H * 0.60f, FLinearColor(Ce.R, Ce.G, Ce.B, Pu));\n"
            "\t\t\t}\n", n)
    # ⑤ HP が 25% を切ったら赤い帯（状態の帯の外側の上下）
    s = rep(s, "\t\t\tLGauge(Canvas, X0, Y0 + H * 0.080f, W * 0.192f, H * 0.016f, K, HpCol(K), LookHpGhost);\n",
            "\t\t\tLGauge(Canvas, X0, Y0 + H * 0.080f, W * 0.192f, H * 0.016f, K, HpCol(K), LookHpGhost);\n"
            "\t\t\tif (b2 && K < 0.25f)\n"
            "\t\t\t{\n"
            "\t\t\t\t// 危険（docs/92 §2）: 画面の下の縁に赤い帯・1 秒に 2 回の明滅\n"
            "\t\t\t\tconst float Pu = 0.35f + 0.30f * (0.5f + 0.5f * FMath::Sin(Rt * 12.57f));\n"
            "\t\t\t\tLTile(Canvas, 0.f, H * 0.992f, W, H * 0.008f, FLinearColor(1.f, 0.30f, 0.25f, Pu));\n"
            "\t\t\t\tLTile(Canvas, 0.f, 0.f, W, H * 0.006f, FLinearColor(1.f, 0.30f, 0.25f, Pu * 0.8f));\n"
            "\t\t\t}\n", n)
    # ⑥ 被弾の向きの弧に暗い下線
    s = rep(s, "\tfor (int32 Layer = 0; Layer < 2; ++Layer)\n\t{\n\t\tconst float Rr = R + float(Layer) * H * 0.014f, Hf = Half * (Layer == 0 ? 1.f : 0.6f);\n",
            "\tif (GL)\n"
            "\t{\n"
            "\t\t// 白い結晶の前でも沈まない: 暗い下線を先に引く\n"
            "\t\tfor (int32 k = 0; k < 8; ++k)\n"
            "\t\t{\n"
            "\t\t\tconst float A0 = RelRad - Half + 2.f * Half * float(k) / 8.f, A1 = RelRad - Half + 2.f * Half * float(k + 1) / 8.f;\n"
            "\t\t\tLLine(Canvas, Cn.X + FMath::Sin(A0) * R, Cn.Y - FMath::Cos(A0) * R, Cn.X + FMath::Sin(A1) * R, Cn.Y - FMath::Cos(A1) * R, FLinearColor(0.05f, 0.f, 0.f, 0.55f * A), H * 0.018f);\n"
            "\t\t}\n"
            "\t}\n"
            "\tfor (int32 Layer = 0; Layer < 2; ++Layer)\n\t{\n\t\tconst float Rr = R + float(Layer) * H * 0.014f, Hf = Half * (Layer == 0 ? 1.f : 0.6f);\n", n)
    jobs.append((p, crlf, s))

    # ════ 効果の表: 撃破に上へ抜ける光の筋 ════
    p, crlf, s = load("XGearCCVfxBuild.cpp")
    a = "Shards(40, 0.70f, 1.40f, 600.f, 1900.f, 22.f, 60.f, 80.f, -800.f) });\n"
    s = rep(s, a, "Shards(40, 0.70f, 1.40f, 600.f, 1900.f, 22.f, 60.f, 80.f, -800.f),\n"
                  "\t\t                          Sparks(16, 0.50f, 0.90f, 1600.f, 4200.f, 6.f, 22.f, 220.f, 36.f, 460.f, 0.f) });   // 上へ抜ける長い光の筋（遠くからも・物陰からも見える）\n", "Build.cpp")
    jobs.append((p, crlf, s))

    for p, crlf, s in jobs:
        if crlf:
            s = s.replace("\n", "\r\n")
        open(p, "wb").write(s.encode("utf-8"))
        print("ok", os.path.basename(p))
    return 0


if __name__ == "__main__":
    sys.exit(main())
