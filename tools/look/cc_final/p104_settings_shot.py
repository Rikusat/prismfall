# -*- coding: utf-8 -*-
"""段 6 ④-d の続き: 設定の保存の台本の中で、戻る（= 保存）の前に設定の画面を HUD 込みで撮る（lookdev の時刻の枚は盤面ごとに時刻が戻るので撮れていなかった）"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearShell.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
pairs = [
    ("		static const int32 Seq[] = { 6, 6, 7, 9, 10, 3, 4, 2 };\n",
     "		static const int32 Seq[] = { 6, 6, 7, 9, 10, 3, 4, -1, 2 };   // −1 = 枚（戻る = 保存の前）\n"),
    ("			if (B == 2) { GXGearShellSettingsTestDone = true; }\n			UE_LOG(LogTemp, Warning, TEXT(\"[SHELL-RIG] 段 6: SETTINGS のボタン %d（全 %d 個）を実クリック\"), B, Screen->ButtonCount());\n			Screen->RigClick(B);\n",
     "			if (B == 2) { GXGearShellSettingsTestDone = true; }\n"
     "			if (B < 0)\n"
     "			{\n"
     "				const FString File = FPaths::ProjectSavedDir() / TEXT(\"Screenshots/XGearAuto/settings_screen.png\");\n"
     "				FScreenshotRequest::RequestScreenshot(File, /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[SHELL-RIG] 段 6: 設定の画面の枚 %s\"), *File);\n"
     "			}\n"
     "			else\n"
     "			{\n"
     "				UE_LOG(LogTemp, Warning, TEXT(\"[SHELL-RIG] 段 6: SETTINGS のボタン %d（全 %d 個）を実クリック\"), B, Screen->ButtonCount());\n"
     "				Screen->RigClick(B);\n"
     "			}\n"),
]
for a, b in pairs:
    c = s.count(a)
    if c != 1:
        raise SystemExit("PATCH FAIL %d :: %r" % (c, a[:80]))
    s = s.replace(a, b)
if "#include \"UnrealClient.h\"" not in s:
    a = "#include \"XGearShell.h\"\n"
    assert s.count(a) == 1
    s = s.replace(a, a + "#include \"UnrealClient.h\"   // 🔴 段 6: 台本の枚（FScreenshotRequest）\n")
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p104")
