# -*- coding: utf-8 -*-
# C-2P 段 1: 費用の帰属の計器 = xgear.CCKitHide（類の名前を : か , で並べる・その類の物を描かない。当たりは変えない）
#   結晶が 147 → 366 本に増えた分・縁石・可動橋の費用を「その類を隠したラン」との差で読む。既定 = 空（何も隠さない）
import io
R = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\ue\cpp_src\XGear"


def sub(rel, old, new, count=1):
    p = R + "\\" + rel
    s = io.open(p, encoding="utf-8", newline="").read()
    assert s.count(old) == count, (rel, old[:70], s.count(old))
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("ok", rel, "|", old[:50].replace("\n", " ").replace("\t", " "))


G = "XGearCCGameMode.cpp"
sub(G, "static float GXGearCCRouteLook = -1.f;\n",
    "static FString GXGearCCKitHide;\n"
    "static FAutoConsoleVariableRef CVarXGearCCKitHide(TEXT(\"xgear.CCKitHide\"), GXGearCCKitHide,\n"
    "\tTEXT(\"CC 新盤面（C-2P・費用の帰属の計器）: 類の名前（: か , 区切り・前方一致は末尾に *）の物を描かない（当たりは変えない）。- か空 = 戻す（既定）。例 CORE:CORE2 / BR_* / KERB\"));\n"
    "static float GXGearCCRouteLook = -1.f;\n")
sub(G,
    "\tXGearCCExt::Tick(GetWorld(), DeltaSeconds, Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック\n",
    "\tXGearCCExt::Tick(GetWorld(), DeltaSeconds, Params);   // 🔴 C-2P: 可動橋の姿・宙に浮くレリック\n"
    "\tif (LastKitHide != GXGearCCKitHide)\n\t{\n"
    "\t\t// 🔴 C-2P: 費用の帰属の計器（xgear.CCKitHide）。前に隠した物を戻してから、今の一覧の類を隠す\n"
    "\t\tLastKitHide = GXGearCCKitHide;\n"
    "\t\tfor (const TWeakObjectPtr<AActor>& A : KitHidden) { if (A.IsValid()) { A->SetActorHiddenInGame(false); } }\n"
    "\t\tKitHidden.Reset();\n"
    "\t\tTArray<FString> Want;\n"
    "\t\tFString Src = GXGearCCKitHide.Replace(TEXT(\",\"), TEXT(\":\"));\n"
    "\t\tSrc.ParseIntoArray(Want, TEXT(\":\"), true);\n"
    "\t\tint32 NAct = 0;\n"
    "\t\tif (!(Want.Num() == 1 && Want[0] == TEXT(\"-\")))\n\t\t{\n"
    "\t\t\tfor (TActorIterator<AActor> It(GetWorld()); It; ++It)\n\t\t\t{\n"
    "\t\t\t\tif (It->IsHidden()) { continue; }      // 元から隠れている物（切ってある類・立った姿のときの鎖の筒）には触らない\n"
    "\t\t\t\tFString Cls;\n"
    "\t\t\t\tfor (const FName& T : It->Tags)\n\t\t\t\t{\n"
    "\t\t\t\t\tconst FString TS = T.ToString();\n"
    "\t\t\t\t\tif (TS.StartsWith(TEXT(\"CCK_CLS_\"))) { Cls = TS.RightChop(8); break; }\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (Cls.IsEmpty()) { continue; }\n"
    "\t\t\t\tbool bHit = false;\n"
    "\t\t\t\tfor (const FString& W : Want)\n\t\t\t\t{\n"
    "\t\t\t\t\tif (W.EndsWith(TEXT(\"*\")) ? Cls.StartsWith(W.LeftChop(1)) : (Cls == W)) { bHit = true; break; }\n"
    "\t\t\t\t}\n"
    "\t\t\t\tif (bHit) { It->SetActorHiddenInGame(true); KitHidden.Add(*It); ++NAct; }\n"
    "\t\t\t}\n\t\t}\n"
    "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-KITHIDE] xgear.CCKitHide \\\"%s\\\" → 隠した物 %d 個（描かないだけ・当たりは変えない）\"), *GXGearCCKitHide, NAct);\n"
    "\t}\n")
sub("XGearCCGameMode.h",
    "\tbool bSlopeBridgeArmed = false;         // 2 回目: 橋を倒す指示を出した（0.5 秒待ってから機体を置く）\n",
    "\tbool bSlopeBridgeArmed = false;         // 2 回目: 橋を倒す指示を出した（0.5 秒待ってから機体を置く）\n"
    "\tFString LastKitHide;                    // 🔴 C-2P: xgear.CCKitHide（費用の帰属の計器）\n"
    "\tTArray<TWeakObjectPtr<AActor>> KitHidden;\n")
print("all ok")
