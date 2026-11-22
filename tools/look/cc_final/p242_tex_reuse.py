# -*- coding: utf-8 -*-
"""p242 — content 22 の 2 回目の実行: 在る絵（T_CC_VfxBoom・T_CC_VfxTail）を同じ名前で作り直して保存すると「無効なペイロードでバルクデータを保存しようとしています」で落ちた。
   部品（p241）と同じ決まりへ: 在る絵の元の画素が、今 作った画素と 1 バイトも違わなければ そのまま使う（触らない）。違えば 🔴「古い絵を消してから」→ 工程の側が消して作り直す。
   工程の側 = 素材を作るのを最初へ（効果と材を読む前 = 絵がメモリで参照される前に消せる）。
   py -3 -X utf8 tools/look/cc_final/p242_tex_reuse.py"""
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
    ("\tUTexture2D* XgMakeTex(const TCHAR* Name, int32 W, int32 H, const TArray<FColor>& Px)\n"
     "\t{\n"
     "\t\tUPackage* Pkg = CreatePackage(*(FString(TEXT(\"/Game/XGear/VFX/\")) + Name));\n"
     "\t\tUTexture2D* Tex = FindObject<UTexture2D>(Pkg, Name);   // p236c: 在る物は使い回す（上から作り直さない）\n"
     "\t\tif (!Tex) { Tex = NewObject<UTexture2D>(Pkg, Name, RF_Public | RF_Standalone | RF_Transactional); }\n",
     "\tint32 GXgTexReused = 0, GXgTexStale = 0;\n"
     "\tUTexture2D* XgMakeTex(const TCHAR* Name, int32 W, int32 H, const TArray<FColor>& Px)\n"
     "\t{\n"
     "\t\t// p242: 在る絵の元の画素が同じなら触らない（同じ名前で作り直して保存すると落ちた）。違えば作らずに返す = 工程の側が古い絵を消してから作り直す\n"
     "\t\tconst FString Path = FString::Printf(TEXT(\"/Game/XGear/VFX/%s.%s\"), Name, Name);\n"
     "\t\tif (UTexture2D* Old = LoadObject<UTexture2D>(nullptr, *Path, nullptr, LOAD_NoWarn | LOAD_Quiet))\n"
     "\t\t{\n"
     "\t\t\tTArray64<uint8> OldPx;\n"
     "\t\t\tconst int64 Bytes = int64(W) * int64(H) * 4;\n"
     "\t\t\tconst bool bSame = Old->Source.IsValid() && Old->Source.GetSizeX() == W && Old->Source.GetSizeY() == H && Old->Source.GetFormat() == TSF_BGRA8\n"
     "\t\t\t                   && Old->Source.GetMipData(OldPx, 0) && OldPx.Num() == Bytes && FMemory::Memcmp(OldPx.GetData(), Px.GetData(), Bytes) == 0;\n"
     "\t\t\tif (bSame) { ++GXgTexReused; return Old; }\n"
     "\t\t\t++GXgTexStale;\n"
     "\t\t\treturn nullptr;\n"
     "\t\t}\n"
     "\t\tUPackage* Pkg = CreatePackage(*(FString(TEXT(\"/Game/XGear/VFX/\")) + Name));\n"
     "\t\tUTexture2D* Tex = NewObject<UTexture2D>(Pkg, Name, RF_Public | RF_Standalone | RF_Transactional);\n"),
    ("\tint32 Ng = 0;\n\tconst bool b1 = XgBuildBoom(L1);\n",
     "\tint32 Ng = 0;\n\tGXgTexReused = 0; GXgTexStale = 0;\n\tconst bool b1 = XgBuildBoom(L1);\n"),
    ("\tRep += L1 + TEXT(\"\\n\") + L2 + TEXT(\"\\n\");\n",
     "\tRep += L1 + TEXT(\"\\n\") + L2 + TEXT(\"\\n\");\n"
     "\tRep += FString::Printf(TEXT(\"%s 絵: 在る物をそのまま使った %d 枚・%s\\n\"), GXgTexStale == 0 ? TEXT(\"✅\") : TEXT(\"🔴\"), GXgTexReused,\n"
     "\t                       GXgTexStale == 0 ? TEXT(\"作り直しが要る 0 枚\") : *FString::Printf(TEXT(\"古い絵を消してから（画素が違う %d 枚）\"), GXgTexStale));\n"),
])
edit(os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py"), [
    ("    # 前の効果を消す（表が変わっても古い物が残らない）\n",
     "    # p242: 素材（爆発のコマ送りの絵・弾の尾の絵・機体が割れた部品）を最初に作る = 効果と材を読む前（絵がメモリで参照される前）に、古い物を消せる\n"
     "    arep = unreal.XGearCCVfxBuild.build_assets()\n"
     "    if \"消してから\" in arep:\n"
     "        n_old = 0\n"
     "        for p in eal.list_assets(DIR, recursive=False, include_folder=False):\n"
     "            nm = p.split(\"/\")[-1].split(\".\")[0]\n"
     "            if (nm.startswith(\"SM_CC_Part_\") and \"古い部品を消してから\" in arep) or (nm.startswith(\"T_CC_Vfx\") and \"古い絵を消してから\" in arep):\n"
     "                if not eal.delete_asset(p.split(\".\")[0]):\n"
     "                    raise RuntimeError(f\"🔴 古い素材を消せない: {p}\")\n"
     "                n_old += 1\n"
     "        unreal.log_warning(f\"[CC-VFXB] 古い素材を消した {n_old} 個 → 作り直す\")\n"
     "        arep = unreal.XGearCCVfxBuild.build_assets()\n"
     "    # 前の効果を消す（表が変わっても古い物が残らない）\n"),
])
# 前の置き場（MPC の後）の呼びと p241 の消し直しを外す
p = os.path.join(REPO, "tools", "ue", "22_build_cc_vfx.py")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = s.index("    # p236: 素材（爆発のコマ送りの絵・弾の尾の絵・機体が割れた部品）を先に作る = 材が絵を読む\n")
b = s.index("    for ln in arep.split(\"\\n\"):\n", a)
s = s[:a] + s[b:]
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p242 ok")
