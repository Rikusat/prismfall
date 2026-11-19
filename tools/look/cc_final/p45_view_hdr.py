# -*- coding: utf-8 -*-
"""段 4 波 1: 見えの器（弾・帯・区画）の光り方。
   見つけた事: 手続きメッシュの頂点色は 8 ビット = 1.0 で頭打ち。材（M_XG_VertexEmissive）の EmissiveMul が 1 のままだったので、どの色も発光 1.0 止まり
     = 明るい場面（コアの内部）では、帯が黒い面に見えた（枚 s4_script4e）。段 3 で見せ弾の光の強さを 2 倍にしたのも、実は効いていなかった。
   直し: 材の EmissiveMul = ViewHdrK（16）・頂点色は「光の強さ ÷ 16」で入れる（不透明度は 1 で頭打ち）。
   + 区画の輪は、床に埋まらない立った帯（高さ 0.5 m）にする。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join("tools", "ue", "cpp_src", "XGear")


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix(os.path.join(X, "XGearCCTuning.h"), [
    ("	// 🔴 完成フェーズ 段 4（docs/89 §4）: スキルの数。",
     "	constexpr float ViewHdrK = 16.f;   // 見えの器（弾・帯・区画）の材の発光の倍率。頂点色は 8 ビット = 1.0 で頭打ちなので、光の強さ ÷ この数で入れる\n"
     "	// 🔴 完成フェーズ 段 4（docs/89 §4）: スキルの数。"),
])
fix(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("			Mid->SetScalarParameterValue(TEXT(\"EmissiveMul\"), 1.f);\n", "			Mid->SetScalarParameterValue(TEXT(\"EmissiveMul\"), ViewHdrK);   // 🔴 段 4: 頂点色（1.0 で頭打ち）× この倍率 = 本当の光の強さ\n"),
    ("		Col.Add(C0); Col.Add(C0); Col.Add(C1); Col.Add(C1);\n",
     "		// 🔴 段 4: 色 × 光の強さ（1 より上）で渡された物を、材の倍率で割って入れる（不透明度は 1 で頭打ち）\n"
     "		const FLinearColor A0(C0.R / ViewHdrK, C0.G / ViewHdrK, C0.B / ViewHdrK, FMath::Min(C0.A, 1.f)), A1(C1.R / ViewHdrK, C1.G / ViewHdrK, C1.B / ViewHdrK, FMath::Min(C1.A, 1.f));\n"
     "		Col.Add(A0); Col.Add(A0); Col.Add(A1); Col.Add(A1);\n"),
    ("				const FVector Ct = FVector(Fd.Pos) - FVector(0.f, 0.f, 80.f);\n", "				const FVector Ct = FVector(Fd.Pos) - FVector(0.f, 0.f, 30.f);   // 機体の原点の少し下 = 床の上に立つ帯（高さ 0.5 m）\n"),
    ("					Quad(Prev, Cur, FVector(FMath::Cos(A), FMath::Sin(A), 0.f) * 18.f, C, C);\n", "					Quad(Prev, Cur, FVector(0.f, 0.f, 25.f), C, C);\n"),
])
print("ok p45")
