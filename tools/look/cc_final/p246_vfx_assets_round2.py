# -*- coding: utf-8 -*-
"""p246 — 素材つきの版（xgear.CCFxP1 のビット 16）の 1 回目の枚（C:/xgear_tools/board/v23a_kill.jpg）を見ての直し:
   見えた事 = ① 爆発のコマ送りが、白い結晶の前で薄いピンクの丸いもやに見える（淡い・輪郭が無い・長く居すわる）
             ② 機体の部品が暗くて小さい・どちらのチームが倒れたかが読めない（機体の材だけ = チームの色が消える = 監査 2 巡目 L-8）
             ③ 既定（結晶の赤い欠片 7 個）の方が読める
   直し = ① 爆発: 外側の体を濃いチームの色へ（白い背景で沈む色）・不透明度を上げる・短く（0.80 → 0.50 秒・0.50 → 0.30 秒）・小さく
          ② 部品: 倒れた機体の色の殻の材（TeamRimMID）を重ね描きに（部品は Nanite でない = 重ね描きが描かれる）
          ③ 部品 7 個 + 結晶の欠片 4 個（混ぜる）・Kill3 の小さい欠片の粒 10 → 16
   py -3 -X utf8 tools/look/cc_final/p246_vfx_assets_round2.py"""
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
    ('VER = "v25"', 'VER = "v26"'),
    ('" float3 deep = sat * 0.55 + float3(0.07, 0.02, 0.16); float3 mid = sat * GB;',
     '" float3 deep = sat * 0.22 + float3(0.02, 0.005, 0.05); float3 mid = sat * GB;'),
    ('" return float4(col, saturate(s.a * 1.2) * PC.a);",\n    "TracerS2"',
     '" return float4(col, saturate(s.a * 2.6) * PC.a);",\n    "TracerS2"'),
    ('P2_GB = {"Boom": 4.2,', 'P2_GB = {"Boom": 3.0,'),
])
edit(os.path.join(X, "XGearCCVfxBuild.cpp"), [
    ("Add(TEXT(\"Kill3\"),      { BoomT(980.f, 0.80f), BoomT(560.f, 0.50f), FlashT(520.f, 0.12f),",
     "Add(TEXT(\"Kill3\"),      { BoomT(760.f, 0.50f), BoomT(420.f, 0.30f), FlashT(520.f, 0.12f),"),
    ("\t\t                          MeshShards(10, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.30f, 0.70f, -980.f, 0.6f),\n\t\t                          SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),\n\t\t                          SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });\n\t\tAdd(TEXT(\"Hit3_Pulse\")",
     "\t\t                          MeshShards(16, 1.1f, 2.0f, 500.f, 1500.f, 75.f, 0.30f, 0.70f, -980.f, 0.6f),\n\t\t                          SparksT(3, 0.50f, 0.95f, 1600.f, 4200.f, 4.f, 40.f, 120.f, 70.f, 240.f, 0.f),\n\t\t                          SparksT(10, 1.40f, 2.60f, 80.f, 320.f, 60.f, 10.f, 6.f, 18.f, 12.f, 160.f) });\n\t\tAdd(TEXT(\"Hit3_Pulse\")"),
])
edit(os.path.join(X, "XGearCCCombatView.cpp"), [
    ("\t\t\t\tfor (int32 m = 0; m < C->GetNumMaterials(); ++m) { C->SetMaterial(m, Victim->Body->GetMaterial(0)); }\n",
     "\t\t\t\tfor (int32 m = 0; m < C->GetNumMaterials(); ++m) { C->SetMaterial(m, Victim->Body->GetMaterial(0)); }\n"
     "\t\t\t\tC->SetOverlayMaterial(Victim->TeamRimMID);   // p246: 倒れた機体の色の殻を部品にも（どちらのチームが倒れたかが残る・部品は Nanite でない = 重ね描きが描かれる）\n"),
    ("\tif (!bParts && WreckMesh && WreckMatA && WreckMatF)\n",
     "\tif (WreckMesh && WreckMatA && WreckMatF)   // p246: 部品が出る時も、結晶の欠片を 4 個 混ぜる（部品だけでは暗くて読めなかった）\n"),
    ("\t\tfor (int32 k = 0; k < 7; ++k)\n\t\t{\n\t\t\tint32 Ci = -1;\n\t\t\tUStaticMeshComponent* C = TakeComp(ChunkPool, Ci, 28);\n\t\t\tif (!C) { break; }\n\t\t\tC->SetStaticMesh(WreckMesh);\n",
     "\t\tfor (int32 k = 0; k < (bParts ? 4 : 7); ++k)\n\t\t{\n\t\t\tint32 Ci = -1;\n\t\t\tUStaticMeshComponent* C = TakeComp(ChunkPool, Ci, 28);\n\t\t\tif (!C) { break; }\n\t\t\tC->SetStaticMesh(WreckMesh);\n\t\t\tC->SetOverlayMaterial(nullptr);\n"),
])
print("p246 ok")
