# -*- coding: utf-8 -*-
"""p236d — content 22 の最後の落ち（保存の時に「SM_CC_VfxShard の LOD0 の描画の資源が放されないまま消された」）への手当て:
   ① 欠片のメッシュは形が変わらない = 在って面の数が合っていれば建て直さない（資源を触らない）
   ② 素材と効果を作った後、資産のコンパイルと描画の命令を全部 流し切ってから返す（保存の最中に後ろのスレッドが資源を作り直さない）
   py -3 -X utf8 tools/look/cc_final/p236d_shard_reuse_flush.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCVfxBuild.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")


def rep(a, b, n=1):
    global s
    if s.count(a) != n:
        raise SystemExit("anchor %d: %s" % (s.count(a), a[:90]))
    s = s.replace(a, b)


rep('#include "Modules/ModuleManager.h"\n',
    '#include "Modules/ModuleManager.h"\n'
    '#include "AssetCompilingManager.h"   // p236d: 資産のコンパイルを流し切る\n'
    '#include "RenderingThread.h"          // p236d: 描画の命令を流し切る\n')
rep('\tconst FString Name = TEXT("SM_CC_VfxShard");\n',
    '\tconst FString Name = TEXT("SM_CC_VfxShard");\n'
    '\t// p236d: 形が変わらない資産 = 在って面の数が合っていれば建て直さない（建て直して保存する時に、描画の資源の放し忘れで落ちた）\n'
    '\tif (UStaticMesh* Old = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/XGear/VFX/SM_CC_VfxShard.SM_CC_VfxShard"), nullptr, LOAD_NoWarn | LOAD_Quiet))\n'
    '\t{\n'
    '\t\tif (Old->GetNumTriangles(0) == 22)\n'
    '\t\t{\n'
    '\t\t\tconst FBoxSphereBounds Bo = Old->GetBounds();\n'
    '\t\t\tLine = FString::Printf(TEXT("✅ SM_CC_VfxShard: 面 22・外形 %.0f × %.0f × %.0f cm（在る物を使った = 建て直さない）"), Bo.BoxExtent.X * 2.f, Bo.BoxExtent.Y * 2.f, Bo.BoxExtent.Z * 2.f);\n'
    '\t\t\treturn true;\n'
    '\t\t}\n'
    '\t}\n')
rep('\tconst int32 NParts = XgBuildParts(Rep, Ng);\n',
    '\tconst int32 NParts = XgBuildParts(Rep, Ng);\n'
    '\tFAssetCompilingManager::Get().FinishAllCompilation();   // p236d\n'
    '\tFlushRenderingCommands();\n')
rep('\treturn FString::Printf(TEXT("%s 作った %d・落ちた %d\\n"), NNg == 0 && NOk > 0 ? TEXT("OK") : TEXT("NG"), NOk, NNg) + Rep;\n',
    '\tFAssetCompilingManager::Get().FinishAllCompilation();   // p236d: 保存の前に流し切る\n'
    '\tFlushRenderingCommands();\n'
    '\treturn FString::Printf(TEXT("%s 作った %d・落ちた %d\\n"), NNg == 0 && NOk > 0 ? TEXT("OK") : TEXT("NG"), NOk, NNg) + Rep;\n')
open(p, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
print("p236d ok")
