# -*- coding: utf-8 -*-
"""p241 — content 22 の 2 回目の実行が落ちた（保存で「SM_CC_Part_OPERATOR_2 の LOD0 の描画の資源が放されないまま消された」= 欠片のメッシュと同じ落ち方）:
   ディスクに在る部品を同じ名前で建て直して保存すると落ちる（1 回目 = ディスクに無い → 通る・読んで変えずに保存 → 通る）。
   → 在る部品 7 個の三角形の和が元の機体と同じなら建て直さない。合わなければ 🔴「古い部品を消してから」→ 工程の側が SM_CC_Part_* を消して作り直す。
   py -3 -X utf8 tools/look/cc_final/p241_parts_reuse.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp"), [
    ("\t\t\tMean /= float(Tris.Num());\n",
     "\t\t\t// p241: 在る部品 7 個の三角形の和が元と同じ = 建て直さない（在る物を同じ名前で建て直して保存すると落ちた）\n"
     "\t\t\t{\n"
     "\t\t\t\tint32 NOld = 0, TriOld = 0;\n"
     "\t\t\t\tfor (int32 s = 0; s < K; ++s)\n"
     "\t\t\t\t{\n"
     "\t\t\t\t\tconst FString Pn = FString::Printf(TEXT(\"/Game/XGear/VFX/SM_CC_Part_%s_%d.SM_CC_Part_%s_%d\"), *Role, s, *Role, s);\n"
     "\t\t\t\t\tif (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, *Pn, nullptr, LOAD_NoWarn | LOAD_Quiet)) { ++NOld; TriOld += Old->GetNumTriangles(0); }\n"
     "\t\t\t\t}\n"
     "\t\t\t\tif (NOld == K && TriOld == Tris.Num())\n"
     "\t\t\t\t{\n"
     "\t\t\t\t\tRep += FString::Printf(TEXT(\"✅ 部品 %s: 在る %d 個を使った（三角形の和 %d = 元 %s と同じ・建て直さない）\\n\"), *Role, K, TriOld, *Src->GetName());\n"
     "\t\t\t\t\tNMade += K;\n"
     "\t\t\t\t\tcontinue;\n"
     "\t\t\t\t}\n"
     "\t\t\t\tif (NOld > 0)\n"
     "\t\t\t\t{\n"
     "\t\t\t\t\tRep += FString::Printf(TEXT(\"🔴 部品 %s: 古い部品を消してから（在る %d 個・三角形の和 %d ≠ 元 %d）\\n\"), *Role, NOld, TriOld, Tris.Num());\n"
     "\t\t\t\t\t++OutNg;\n"
     "\t\t\t\t\tcontinue;\n"
     "\t\t\t\t}\n"
     "\t\t\t}\n"
     "\t\t\tMean /= float(Tris.Num());\n"),
])
edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ("    arep = unreal.XGearCCVfxBuild.build_assets()\n",
     "    arep = unreal.XGearCCVfxBuild.build_assets()\n"
     "    if \"古い部品を消してから\" in arep:\n"
     "        # p241: 元の機体が変わった = 古い部品（SM_CC_Part_*）を消して作り直す（在る物を同じ名前で建て直すと保存で落ちる）\n"
     "        n_old = 0\n"
     "        for p in eal.list_assets(DIR, recursive=False, include_folder=False):\n"
     "            if p.split(\"/\")[-1].startswith(\"SM_CC_Part_\"):\n"
     "                if not eal.delete_asset(p.split(\".\")[0]):\n"
     "                    raise RuntimeError(f\"🔴 古い部品を消せない: {p}\")\n"
     "                n_old += 1\n"
     "        unreal.log_warning(f\"[CC-VFXB] 古い部品を消した {n_old} 個 → 作り直す\")\n"
     "        arep = unreal.XGearCCVfxBuild.build_assets()\n"),
])
print("p241 ok")
