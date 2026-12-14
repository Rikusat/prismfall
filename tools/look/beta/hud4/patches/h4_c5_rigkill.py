# -*- coding: utf-8 -*-
"""HUD4 段 C の直し（リグ）: xgear.CCStoreRig 2 の killme が効かなかった（shot_Crig1 = 「倒れ中 いいえ」→「倒れていない」で終わった）。
   原因 = 規則の ApplyDamage は試合が始まるまで（InPlay でない間 = 始まる前の 3 秒）何もしない。リグは HUD4 が出てから 3 秒 = 始まる前に 1 回だけ撃っていた。
   → 倒れるまで毎フレーム killme を試す（15 秒まで）。倒れた時刻を控え、その 1.5 秒後から 1 巡を始める。始める前に復帰したら 🔴 で終わる"""
import sys
sys.path.insert(0, "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/tune4/patches")
from tp import load, save, commit, rep  # noqa: E402

H = "XGearCCGameMode.h"
h = load(H)
h = rep(h, "\tfloat StoreRigT = -1.f, StoreRigLive = 0.f, StoreRigHeldUntil = -1.f;",
        "\tfloat StoreRigT = -1.f, StoreRigLive = 0.f, StoreRigHeldUntil = -1.f;\n"
        "\tfloat StoreRigDeadAt = -1.f;   // 🔴 HUD4 段 C: xgear.CCStoreRig 2 = 自機が倒れた時刻（HUD4 が出てからの秒）\n"
        "\tint32 StoreRigKillN = 0;       // killme を試した回数")
save(H, h)

G = "XGearCCGameMode.cpp"
g = load(G)
OLD = ("\t\tif (GXGearCCStoreRig == 2)   // 🔴 HUD4 段 C: リスポーン待ちの間に 1 巡\n"
       "\t\t{\n"
       "\t\t\tif (PrevLive < 3.f && StoreRigLive >= 3.f) { VfxDo(TEXT(\"killme\")); UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 自機を倒した（リグの killme）・倒れ中 %s\"), P->bDead ? TEXT(\"はい\") : TEXT(\"いいえ\")); }\n"
       "\t\t\tif (StoreRigLive < 4.5f) { return; }\n"
       "\t\t\tif (!P->bDead) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 🔴 倒れていない = 待ちの間の試しにならない（終わる）\")); GXGearCCStoreRig = 0; StoreRigLive = 0.f; return; }\n"
       "\t\t}\n")
NEW = ("\t\tif (GXGearCCStoreRig == 2)   // 🔴 HUD4 段 C: リスポーン待ちの間に 1 巡\n"
       "\t\t{\n"
       "\t\t\t(void)PrevLive;\n"
       "\t\t\tif (StoreRigLive < 3.f) { return; }\n"
       "\t\t\tif (!P->bDead)\n"
       "\t\t\t{\n"
       "\t\t\t\tif (StoreRigDeadAt >= 0.f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 🔴 始める前に復帰した = 待ちが短い（xgear.CCRespawnSec 30 と使う・終わる）\")); GXGearCCStoreRig = 0; StoreRigLive = 0.f; StoreRigDeadAt = -1.f; StoreRigKillN = 0; return; }\n"
       "\t\t\t\tif (StoreRigLive > 15.f) { UE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 🔴 15 秒 killme を試しても倒れない（%d 回・終わる）\"), StoreRigKillN); GXGearCCStoreRig = 0; StoreRigLive = 0.f; StoreRigKillN = 0; return; }\n"
       "\t\t\t\t++StoreRigKillN;\n"
       "\t\t\t\tVfxDo(TEXT(\"killme\"));   // 規則は試合が始まるまで（InPlay でない間）当たりを入れない = 倒れるまで毎フレーム試す\n"
       "\t\t\t\tif (!P->bDead) { return; }\n"
       "\t\t\t}\n"
       "\t\t\tif (StoreRigDeadAt < 0.f)\n"
       "\t\t\t{\n"
       "\t\t\t\tStoreRigDeadAt = StoreRigLive;\n"
       "\t\t\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-STORE-RIG] 自機を倒した（リグの killme・%d 回目で倒れた）・倒れ中 はい ｜ HUD4 が出てから %.1f 秒\"), StoreRigKillN, StoreRigLive);\n"
       "\t\t\t}\n"
       "\t\t\tif (StoreRigLive < StoreRigDeadAt + 1.5f) { return; }\n"
       "\t\t}\n")
g = rep(g, OLD, NEW)
g = rep(g, "\t\t\tStoreRigT = -1.f; StoreRigLive = 0.f;\n", "\t\t\tStoreRigT = -1.f; StoreRigLive = 0.f; StoreRigDeadAt = -1.f; StoreRigKillN = 0;\n")
save(G, g)
commit()
print("OK c5 rig kill")
