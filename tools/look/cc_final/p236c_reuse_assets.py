# -*- coding: utf-8 -*-
"""p236c — content 22 が最後に落ちた（Fatal: A FRenderResource was deleted without being released first! Owner = SM_CC_VfxShard）:
   メモリに読まれている同じ名前のメッシュ・絵の上に NewObject で作り直すと、前の描画の資源が放されないまま壊される。
   → 在る物は見つけて使い回す（メッシュ = 描画の資源を放して待ってから建て直す / 絵 = 中身を入れ替える）。
   py -3 -X utf8 tools/look/cc_final/p236c_reuse_assets.py"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
p = "C:/Users/佐藤　陸/prismfall/prismfall/tools/ue/cpp_src/XGear/XGearCCVfxBuild.cpp"
raw = open(p, "rb").read(); crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
def rep(a, b, n=1):
    global s
    assert s.count(a) == n, (s.count(a), a[:80])
    s = s.replace(a, b)
# 絵
rep("\t\tUTexture2D* Tex = NewObject<UTexture2D>(Pkg, Name, RF_Public | RF_Standalone | RF_Transactional);\n",
    "\t\tUTexture2D* Tex = FindObject<UTexture2D>(Pkg, Name);   // p236c: 在る物は使い回す（上から作り直さない）\n"
    "\t\tif (!Tex) { Tex = NewObject<UTexture2D>(Pkg, Name, RF_Public | RF_Standalone | RF_Transactional); }\n")
# 部品のメッシュ
rep("\t\t\t\tUStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);\n",
    "\t\t\t\tUStaticMesh* SM = FindObject<UStaticMesh>(Pkg, *Name);   // p236c: 在る物は描画の資源を放して待ってから建て直す\n"
    "\t\t\t\tif (SM) { SM->ReleaseResources(); SM->ReleaseResourcesFence.Wait(); SM->GetStaticMaterials().Reset(); SM->Sockets.Reset(); }\n"
    "\t\t\t\telse { SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional); }\n")
# 欠片のメッシュ（前からの作り）
rep("\tUStaticMesh* SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional);\n\tFMeshDescription MD;\n",
    "\tUStaticMesh* SM = FindObject<UStaticMesh>(Pkg, *Name);   // p236c: 在る物は描画の資源を放して待ってから建て直す（上から作り直すと落ちた）\n"
    "\tif (SM) { SM->ReleaseResources(); SM->ReleaseResourcesFence.Wait(); SM->GetStaticMaterials().Reset(); }\n"
    "\telse { SM = NewObject<UStaticMesh>(Pkg, *Name, RF_Public | RF_Standalone | RF_Transactional); }\n\tFMeshDescription MD;\n")
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p236c ok")
