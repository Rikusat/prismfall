# -*- coding: utf-8 -*-
# C-2P 段 1（実走 slope13a）: 落とし口の縁で高さを保つ = 面の当てはめを最小二乗へ
#   前（p13）= 前後の列・左右の列の平均の差から面を出す → 穴へ斜めに入ると、標本が左右で片寄って欠け、列の平均がずれる
#   （葉の先 3.8°・機体は穴の辺に対して 51° = 継ぎ目の超過 4.4 → 3.3cm まで減ったが 0 にならなかった）
#   → 床に数えた標本の全部を通る面 z = a + b·x + c·y を最小二乗で出す（平らな床なら、どの標本が欠けても同じ面）。標本が 1 列だけ（解けない）のときは前の作り
import io
p = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear\XGearCCMovement.cpp"
s = io.open(p, encoding="utf-8", newline="").read()
a = s.index("\tif (GXGearCCDropEdgeHold != 0 && Ok[1][1])\n")
b = s.index("\treturn Out;\n", a)
new = (
    "\tif (GXGearCCDropEdgeHold != 0 && Ok[1][1])\n\t{\n"
    "\t\tconst float Deep = FMath::Max(GXGearCCFallMin, 0.2f) * 100.f;\n"
    "\t\t// 床に数えた標本を通る面 z = a + b·x + c·y の最小二乗（x = 前後 cm・y = 左右 cm・z = 基準からの高さ）。\n"
    "\t\t//   列の平均の差（dL・dW）は、標本が左右で片寄って欠けるとずれる（穴へ斜めに入るとき = 実走 slope13a の 3.3cm）\n"
    "\t\tdouble Sn = 0, Sx = 0, Sy = 0, Sz = 0, Sxx = 0, Syy = 0, Sxy = 0, Sxz = 0, Syz = 0;\n"
    "\t\tbool bAnyDeep = false;\n"
    "\t\tfor (int32 i = 0; i < 3; ++i)\n\t\t{\n"
    "\t\t\tfor (int32 j = 0; j < 3; ++j)\n\t\t\t{\n"
    "\t\t\t\tif (!Ok[i][j]) { continue; }\n"
    "\t\t\t\tif (Z[i][j] <= Ref + Step && Z[i][j] >= Ref - Step)\n\t\t\t\t{\n"
    "\t\t\t\t\tconst double X = double(i - 1) * HalfLenCm, Y = double(j - 1) * HalfWidCm, Zr = double(Z[i][j] - Ref);\n"
    "\t\t\t\t\tSn += 1; Sx += X; Sy += Y; Sz += Zr; Sxx += X * X; Syy += Y * Y; Sxy += X * Y; Sxz += X * Zr; Syz += Y * Zr;\n"
    "\t\t\t\t}\n"
    "\t\t\t\telse if (Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep) { bAnyDeep = true; }\n"
    "\t\t\t}\n\t\t}\n"
    "\t\tif (bAnyDeep)\n\t\t{\n"
    "\t\t\tconst double D = Sn * (Sxx * Syy - Sxy * Sxy) - Sx * (Sx * Syy - Sxy * Sy) + Sy * (Sx * Sxy - Sxx * Sy);\n"
    "\t\t\tconst bool bFit = (Sn >= 3) && FMath::Abs(D) > 1e-6 * (Sn * Sxx * Syy + 1.0);\n"
    "\t\t\tdouble Pa = 0, Pb = 0, Pc = 0;\n"
    "\t\t\tif (bFit)\n\t\t\t{\n"
    "\t\t\t\tPa = (Sz * (Sxx * Syy - Sxy * Sxy) - Sx * (Sxz * Syy - Sxy * Syz) + Sy * (Sxz * Sxy - Sxx * Syz)) / D;\n"
    "\t\t\t\tPb = (Sn * (Sxz * Syy - Sxy * Syz) - Sz * (Sx * Syy - Sxy * Sy) + Sy * (Sx * Syz - Sxz * Sy)) / D;\n"
    "\t\t\t\tPc = (Sn * (Sxx * Syz - Sxz * Sxy) - Sx * (Sx * Syz - Sxz * Sy) + Sz * (Sx * Sxy - Sxx * Sy)) / D;\n"
    "\t\t\t}\n"
    "\t\t\tfor (int32 i = 0; i < 3; ++i)\n\t\t\t{\n"
    "\t\t\t\tfor (int32 j = 0; j < 3; ++j)\n\t\t\t\t{\n"
    "\t\t\t\t\tif (Ok[i][j] && Z[i][j] < Ref - Step && Z[i][j] < Ref - Deep)\n\t\t\t\t\t{\n"
    "\t\t\t\t\t\tconst float X = float(i - 1) * HalfLenCm, Y = float(j - 1) * HalfWidCm;\n"
    "\t\t\t\t\t\tconst float Est = bFit ? float(double(Ref) + Pa + Pb * X + Pc * Y) : (Z[1][1] + X * dL + Y * dW);\n"
    "\t\t\t\t\t\tif (Est > Out.Z) { Out.Z = Est; ++Out.NHeld; }\n"
    "\t\t\t\t\t}\n\t\t\t\t}\n\t\t\t}\n\t\t}\n\t}\n")
s = s[:a] + new + s[b:]
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
