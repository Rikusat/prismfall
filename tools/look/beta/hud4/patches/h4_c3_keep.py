# -*- coding: utf-8 -*-
"""HUD4 段 C の直し: 残す HUD（上の得点・左上の味方の列と撃破の札・右上のストア）= 不透明度 0.86（依頼の重ねる順・respawn_v1 の layout.json の keep）。
   前 = 100 % で描いていた。→ 上の層に足した部品（板・折れ線・線・線の上の板・字）の不透明度を、その描きの終わりにまとめて 1 − 0.14 × 入りの濃さ（GH4RespK）倍する（FKeepDim）。
   R で開いたストアの画面は除く（触っている画面 = 100 %）"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

L = "XGearCCHUDLook.cpp"
s = load(L)
s = rep(s, "\tfloat GH4RespDim = 0.f;    // その間の残す HUD のすりガラスへ足す暗さ（板の濃さ）\n",
        "\tfloat GH4RespDim = 0.f;    // その間の残す HUD のすりガラスへ足す暗さ（板の濃さ）\n"
        "\tfloat GH4RespK = 0.f;      // 🔴 段 C: リスポーン待ちの入りの濃さ（0〜1）= 残す HUD の不透明度 1 − 0.14 × これ\n"
        "\t// 🔴 段 C: 残す HUD = 不透明度 0.86。作った時から後に一覧へ足した部品の不透明度を、Apply（か終わり）で K 倍する\n"
        "\tstruct FKeepDim\n"
        "\t{\n"
        "\t\tFXGearCCHudList* L = nullptr; int32 N0[5] = { 0, 0, 0, 0, 0 }; float K = 1.f; bool bDone = false;\n"
        "\t\tFKeepDim(FXGearCCHudList* InL, float InK) : L(InL), K(InK) { if (L) { N0[0] = L->Plates.Num(); N0[1] = L->Polys.Num(); N0[2] = L->Lines.Num(); N0[3] = L->Over.Num(); N0[4] = L->Texts.Num(); } }\n"
        "\t\tvoid Apply()\n"
        "\t\t{\n"
        "\t\t\tif (bDone) { return; }\n"
        "\t\t\tbDone = true;\n"
        "\t\t\tif (!L || K >= 0.999f) { return; }\n"
        "\t\t\tfor (int32 i = N0[0]; i < L->Plates.Num(); ++i) { L->Plates[i].Tint.A *= K; }\n"
        "\t\t\tfor (int32 i = N0[1]; i < L->Polys.Num(); ++i) { L->Polys[i].Col.A *= K; }\n"
        "\t\t\tfor (int32 i = N0[2]; i < L->Lines.Num(); ++i) { L->Lines[i].Col.A *= K; }\n"
        "\t\t\tfor (int32 i = N0[3]; i < L->Over.Num(); ++i) { L->Over[i].Tint.A *= K; }\n"
        "\t\t\tfor (int32 i = N0[4]; i < L->Texts.Num(); ++i) { L->Texts[i].Col.A *= K; }\n"
        "\t\t}\n"
        "\t\t~FKeepDim() { Apply(); }\n"
        "\t};\n")
s = rep(s, "\tGH4RespTop = false;   // 🔴 HUD4 段 C\n\tGH4RespDim = 0.f;\n", "\tGH4RespTop = false;   // 🔴 HUD4 段 C\n\tGH4RespDim = 0.f;\n\tGH4RespK = 0.f;\n")
s = rep(s, "\tGH4RespDim = FMath::Clamp(0.62f * PlateK * Kbg, 0.f, 0.95f);",
        "\tGH4RespK = Kbg;   // 🔴 残す HUD の不透明度 1 − 0.14 × これ\n\tGH4RespDim = FMath::Clamp(0.62f * PlateK * Kbg, 0.f, 0.95f);")
OLD = "\tFTopLayer TlResp(GH4RespTop ? &HudListTop : nullptr);   // 🔴 HUD4 段 C: リスポーン待ちの間は上の層（暗い板の上）\n\tFDimScope DsResp(GH4RespTop ? GH4RespDim : 0.f);\n"
assert s.count(OLD) == 3, s.count(OLD)
s = s.replace(OLD, OLD + "\tFKeepDim KdResp(GH4RespTop ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);   // 🔴 段 C: 残す HUD = 0.86\n")
s = rep(s, "\t// ④ 右上のストア（ガワ）\n\tDrawH4Store(Me, G);\n",
        "\t// ④ 右上のストア（ガワ）\n\tKdResp.Apply();   // 🔴 段 C: ここまでの上の得点 = 0.86（ストアは自分で決める = R の画面は 100 %）\n\tDrawH4Store(Me, G);\n")
s = rep(s, "\tconst bool bShowRsv = bOpen || Rsv.Num() > 0;",
        "\tFKeepDim KdStore((GH4RespTop && !bOpen) ? &HudListTop : nullptr, 1.f - 0.14f * GH4RespK);   // 🔴 段 C: リスポーン待ちの間の閉じたストア = 0.86（開いた R の画面は 100 %）\n"
        "\tconst bool bShowRsv = bOpen || Rsv.Num() > 0;")
save(L, s)
commit()
print("OK c3 keep 0.86")
