# -*- coding: utf-8 -*-
# C-4H 段 2 p25: エイムのリグに HUD 入りの枚（自由アングルで振り向いた所・戻りの途中）。xgear.CCAimShot 1 のときだけ（既定 0 = ゲートのランは撮らない）
from patchlib import rd, wr, rep

s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, "static int32 GXGearCCFreeLookToggle = -1;\n",
        "static int32 GXGearCCAimShot = 0;\n"
        "static FAutoConsoleVariableRef CVarXGearCCAimShot(TEXT(\"xgear.CCAimShot\"), GXGearCCAimShot,\n"
        "\tTEXT(\"CC C-4H 段 2: エイムのリグで HUD 入りの枚を 2 枚撮る（自由アングルで振り向いた所・離した直後の戻りの途中）。確認用 = 既定 0\"));\n"
        "static int32 GXGearCCFreeLookToggle = -1;\n", name="s1")
s = rep(s, '''		if (bHold && AimSub == 1) { AimSub = 2; AimHull0b = Hull; }''',
        '''		if (bHold && AimSub == 1) { AimSub = 2; AimHull0b = Hull; }
		if (GXGearCCAimShot != 0 && AimSub == 2 && AimT >= 1.95f)
		{
			AimSub = 3;
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/XGearAuto/aimrig_freelook_back.png"), /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 枚: 自由アングルで振り向いた所（カメラ − 船首 %+.1f°・上下 %+.1f°・速さ %.1f m/s・HUD 入り）"), Rel, P->ViewPitch - P->BasePitch(), P->SpeedMps());
		}''', name="s2")
s = rep(s, '''		KW = (AimT < 0.25f);
		KD = (AimT < 0.2f);
		KB = (AimT >= 0.3f);''', '''		KW = (AimT < 0.25f);
		KD = (AimT < 0.2f);
		KB = (AimT >= 0.3f);
		if (GXGearCCAimShot != 0 && AimT >= 0.10f && AimT - Dt < 0.10f)
		{
			FScreenshotRequest::RequestScreenshot(FPaths::ProjectSavedDir() / TEXT("Screenshots/XGearAuto/aimrig_freelook_return.png"), /*bInShowUI=*/true, /*bAddFilenameSuffix=*/false);
			UE_LOG(LogTemp, Warning, TEXT("[CC-AIM-RIG] 枚: 離した直後の戻りの途中（カメラ − 船首 %+.1f°・状態 %s・HUD 入り）"), Rel, P->FreeLookStateName());
		}''', name="s3")
wr(P, s, crlf)
print("ok")
