# -*- coding: utf-8 -*-
"""段 6 ④-c の続き: 導線の台本（xgear.CCFlowRig 1）で、ロール選択・秒読み・試合の中・リザルトを HUD 込みで撮る（CC の盤面では時刻の枚が撮れない = 前のランは 4 枚ともタイトル）。
   + 台本の文字の誤り: キー 4 = オペレーター（カードは 1 アサルト・2 ディフェンダー・3 サポート・4 オペレーター・5 ジャマー）。押すのは 5（ジャマー）に替える（ジャマーは味方に居ない = 譲る bot が無い場合の確かめ）"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
pairs = [
    ("		if (R < 0 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && FlowT >= 2.f) { bFlowRigRoleDone = true; RigPress(EKeys::Four, TEXT(\"4（ジャマー）\")); }\n",
     "		if (GXGearCCFlowRig != 0 && FlowT >= 1.f && FlowShotMask == 0) { FlowShotMask |= 1; FlowShot(TEXT(\"flow_1_role\")); }\n"
     "		if (R < 0 && GXGearCCFlowRig != 0 && !bFlowRigRoleDone && FlowT >= 2.f) { bFlowRigRoleDone = true; RigPress(GXGearCCFlowRig == 2 ? EKeys::Four : EKeys::Five, GXGearCCFlowRig == 2 ? TEXT(\"4（オペレーター = 味方の bot が譲る）\") : TEXT(\"5（ジャマー）\")); }\n"),
    ("	case EStage::Live:\n		if (GSf && GSf->Phase == EXGearCCPhase::Ended)\n",
     "	case EStage::Live:\n"
     "		if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::PreMatch && (FlowShotMask & 2) == 0 && FlowT >= 1.5f) { FlowShotMask |= 2; FlowShot(TEXT(\"flow_2_count\")); }\n"
     "		if (GXGearCCFlowRig != 0 && GSf && GSf->Phase == EXGearCCPhase::Playing && (FlowShotMask & 4) == 0 && GSf->Elapsed() >= 3.f) { FlowShotMask |= 4; FlowShot(TEXT(\"flow_3_match\")); }\n"
     "		if (GSf && GSf->Phase == EXGearCCPhase::Ended)\n"),
    ("		if (GXGearCCFlowRig != 0 && !bFlowRigResultDone && FlowT >= 3.f) { bFlowRigResultDone = true; RigPress(EKeys::Three, TEXT(\"3（タイトルへ）\")); }\n",
     "		if (GXGearCCFlowRig != 0 && (FlowShotMask & 8) == 0 && FlowT >= 1.5f) { FlowShotMask |= 8; FlowShot(TEXT(\"flow_4_result\")); }\n"
     "		if (GXGearCCFlowRig != 0 && !bFlowRigResultDone && FlowT >= 3.f) { bFlowRigResultDone = true; RigPress(EKeys::Three, TEXT(\"3（タイトルへ）\")); }\n"),
    ("void AXGearCCGameMode::StartFlowMatch(int32 R)\n",
     "void AXGearCCGameMode::FlowShot(const TCHAR* Name)\n"
     "{\n"
     "	const FString File = FPaths::ProjectSavedDir() / FString::Printf(TEXT(\"Screenshots/XGearAuto/%s.png\"), Name);\n"
     "	FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);\n"
     "	UE_LOG(LogTemp, Warning, TEXT(\"[CC-FLOW-RIG] 枚 %s（HUD 込み）\"), *File);\n"
     "}\n"
     "\n"
     "void AXGearCCGameMode::StartFlowMatch(int32 R)\n"),
]
for a, b in pairs:
    c = s.count(a)
    if c != 1:
        raise SystemExit("PATCH FAIL %d :: %r" % (c, a[:80]))
    s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
p2 = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.h")
raw = open(p2, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "	bool bFlowRigRoleDone = false, bFlowRigResultDone = false;\n"
assert s.count(a) == 1
s = s.replace(a, a + "	int32 FlowShotMask = 0;           // 台本の枚（1 ロール選択・2 秒読み・4 試合・8 リザルト）\n	void FlowShot(const TCHAR* Name);\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p2, "wb").write(s.encode("utf-8"))
print("ok p102")
