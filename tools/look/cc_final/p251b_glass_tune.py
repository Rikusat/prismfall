# -*- coding: utf-8 -*-
"""p251b — p251 の 1 回目の枚（C:/xgear_tools/vfx/g1）で見えた事の直し:
   1. 薄い半透明の破片が、白い結晶の前でほとんど見えなかった（体が淡く光って白へ溶けた）
      → 透ける感じは「真ん中が透けて、縁の帯が濃く鮮やか」で出す: 縁のいちばん外 = 暗い線・その内の帯 = 鮮やかなチームの色（不透明度 0.95）・真ん中 = 透けた色（0.38）。
        幅を 1.5 倍（剥片の幅 23 → 34 cm = 前の六角柱の幅と同じ）= 粒は描き手のメッシュの倍率・残骸は部品の倍率。
   2. 衝撃の輪の絵（Boom2）: 出た直後が「赤い箱」に見えた（多角形の塗り）・0.3 秒では輪が細く淡い
      → 面ごとの半径の差を大きく（とげのある星形）・塗りを薄く早く抜く・輪を太く・消え始めを遅く。絵の中身が変わる = content 22 が古い絵を消して作り直す道を通る。
   content の工程 22 = v28。
   py -3 -X utf8 tools/look/cc_final/p251b_glass_tune.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ('VER = "v27"   # v27 = ', 'VER = "v28"   # v28 = p251b（破片の縁の帯を濃く・衝撃の輪をとげの星形に）/ v27 = '),
    ('    " float edge = 1.0 - smoothstep(0.0, 0.24, UV.x);"\n'
     '    " float3 L = normalize(float3(-0.55, 0.60, 0.40)); float g = pow(abs(dot(n, L)), 14.0);"\n'
     '    " float3 deep = sat * 0.55 + float3(0.06, 0.01, 0.16);"\n'
     '    " float3 body = sat * 2.2;"\n'
     '    " float3 col = lerp(body, deep, edge * 0.85) + sat * (3.0 * fres) + float3(1.0, 1.0, 1.0) * (6.0 * g);"\n'
     '    " float a = saturate(0.30 + 0.55 * edge + 0.40 * fres + g);"\n',
     '    # p251b: 1 回目 = 白い結晶の前で見えなかった → 縁のいちばん外 = 暗い線（e1）・その内の帯 = 鮮やかな色で不透明（e2）・真ん中 = 透ける\n'
     '    " float e1 = 1.0 - smoothstep(0.05, 0.11, UV.x); float e2 = 1.0 - smoothstep(0.30, 0.44, UV.x);"\n'
     '    " float3 L = normalize(float3(-0.55, 0.60, 0.40)); float g = pow(abs(dot(n, L)), 14.0);"\n'
     '    " float3 col = lerp(sat * 2.4, sat * 3.4, e2); col = lerp(col, sat * 0.70 + float3(0.05, 0.01, 0.12), e1);"\n'
     '    " col += sat * (2.0 * fres) + float3(1.0, 1.0, 1.0) * (6.0 * g);"\n'
     '    " float a = saturate(0.38 + 0.57 * e2 + 0.35 * fres + g);"\n'),
])
edit(os.path.join(X, "XGearCCVfxBuild.cpp"), [
    # 粒: 描き手のメッシュの倍率（幅 × 1.5）
    ("\t\t\t\t\tMr->Meshes[0].Mesh = Sm;\n",
     "\t\t\t\t\tMr->Meshes[0].Mesh = Sm;\n"
     "\t\t\t\t\tMr->Meshes[0].Scale = E.Mesh.IsEmpty() ? FVector(1.0, 1.0, 1.0) : FVector(1.5, 1.0, 1.0);   // p251b: 薄い剥片 = 幅を 1.5 倍（34 cm）\n"),
    # 衝撃の輪の絵
    ("\t\tconst float Nf = 11.f, TwoPi = 6.2831853f;\n", "\t\tconst float Nf = 13.f, TwoPi = 6.2831853f;   // p251b: 11 → 13 面\n"),
    ("\t\t\tconst float Fo = 1.f - XgSs(0.58f, 1.f, F);\n", "\t\t\tconst float Fo = 1.f - XgSs(0.72f, 1.f, F);   // p251b: 消え始めを遅く\n"),
    ("\t\t\t\t\tconst float Rk = R * (0.80f + 0.30f * H1);                                             // 面ごとに輪の半径が違う = 欠けた輪\n",
     "\t\t\t\t\tconst float Rk = R * (0.62f + 0.62f * H1);                                             // p251b: 面ごとの半径の差を大きく = とげのある星形（前 0.80〜1.10 = 箱に見えた）\n"),
    ("\t\t\t\t\tconst float Wd = FMath::Lerp(0.085f, 0.024f, F) * (0.7f + 0.6f * H2v);\n",
     "\t\t\t\t\tconst float Wd = FMath::Lerp(0.110f, 0.045f, F) * (0.7f + 0.6f * H2v);   // p251b: 輪を太く\n"),
    ("XgSs(0.25f, 0.95f, Poly / FMath::Max(Rk, 0.01f)), XgSs(0.05f, 0.5f, F));   // 進むほど真ん中が抜ける\n",
     "XgSs(0.25f, 0.95f, Poly / FMath::Max(Rk, 0.01f)), XgSs(0.0f, 0.28f, F));   // 進むほど真ん中が抜ける（p251b: 早く）\n"),
    ("\t\t\t\t\tconst float Body = In * FMath::Pow(1.f - F, 1.7f) * (0.30f + 0.70f * H2v) * Hollow;\n",
     "\t\t\t\t\tconst float Body = In * FMath::Pow(1.f - F, 1.7f) * (0.18f + 0.50f * H2v) * Hollow;   // p251b: 塗りを薄く\n"),
    ("\t\tAdd(TEXT(\"Kill3\"),      { BoomT(760.f, 0.50f), BoomT(420.f, 0.30f),", "\t\tAdd(TEXT(\"Kill3\"),      { BoomT(900.f, 0.58f), BoomT(460.f, 0.34f),"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\t\t\tC->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);\n\t\t\tC->SetWorldScale3D(FVector(Ck.Scale));\n\t\t\tC->SetVisibility(true);\n\t\t\tChunks.Add(Ck);\n\t\t\t++NChunks;\n",
     "\t\t\tif (bGlass) { Ck.Scale3 = FVector(Ck.Scale * 1.5f, Ck.Scale, Ck.Scale); Ck.bWide = true; }   // p251b: 薄い剥片 = 幅を 1.5 倍\n"
     "\t\t\tC->SetWorldLocationAndRotation(Ck.Pos, Ck.Rot);\n\t\t\tC->SetWorldScale3D(bGlass ? Ck.Scale3 : FVector(Ck.Scale));\n\t\t\tC->SetVisibility(true);\n\t\t\tChunks.Add(Ck);\n\t\t\t++NChunks;\n"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\t\tconst float Half = K.bPart ? K.HalfCm : 11.f * K.Scale;",
     "\t\tconst float Half = K.bPart ? K.HalfCm : (K.bWide ? 3.f : 11.f) * K.Scale;   // p251b: 薄い剥片は厚さ 5 cm"),
    ("\t\tC->SetWorldScale3D(K.bPart ? K.Scale3 * Fade : FVector(K.Scale * Fade));",
     "\t\tC->SetWorldScale3D((K.bPart || K.bWide) ? K.Scale3 * Fade : FVector(K.Scale * Fade));"),
])
edit(os.path.join(X, "XGearCCCombatView.h"), [
    ("\t                bool bPart = false; float HalfCm = 11.f; FVector Scale3 = FVector::OneVector; };",
     "\t                bool bPart = false; float HalfCm = 11.f; FVector Scale3 = FVector::OneVector; bool bWide = false; };   // bWide = p251b: 薄い剥片（幅 × 1.5・Scale3 で拡縮）"),
])
print("p251b ok")
