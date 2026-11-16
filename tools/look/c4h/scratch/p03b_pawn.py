# -*- coding: utf-8 -*-
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCPawn.cpp")
s = rep(s, '''#include "GameFramework/PlayerController.h"
''', '''#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "GameFramework/InputSettings.h"
#include "Camera/PlayerCameraManager.h"
''')
s = rep(s, '''		PC->GetInputMouseDelta(MX, MY);
''', '''		PC->GetInputMouseDelta(MX, MY);
		// エンジンは軸の値に「軸の感度（DefaultInput.ini の AxisConfig）× 画角の倍率（bEnableFOVScaling）」を掛けて渡す（UPlayerInput::MassageAxisInput）。
		// 割り戻して「カウント」にする = 感度の表（°/カウント）は画角（ブーストで開く）に依らない
		float UX = 1.f, UY = 1.f;
		if (PC->PlayerInput) { UX = PC->PlayerInput->GetMouseSensitivityX(); UY = PC->PlayerInput->GetMouseSensitivityY(); }
		const UInputSettings* IS = GetDefault<UInputSettings>();
		if (IS && IS->bEnableFOVScaling && PC->PlayerCameraManager)
		{
			const float F = IS->FOVScale * PC->PlayerCameraManager->GetFOVAngle();
			UX *= F; UY *= F;
		}
		MX /= FMath::Max(FMath::Abs(UX), 1e-6f);
		MY /= FMath::Max(FMath::Abs(UY), 1e-6f);
''')
s = rep(s, '''TEXT(" ｜ マウスの入力 累計 x %.1f y %.1f（%d フレーム）｜ 感度 %.3f °/入力・追従 %.3f s ｜ 中クリック %d 回 ｜ マウスの捕まえ %d"),''',
 '''TEXT(" ｜ マウスの入力 累計 x %.1f y %.1f カウント（%d フレーム）｜ 感度 %.3f °/カウント・追従 %.3f s ｜ 中クリック %d 回 ｜ マウスの捕まえ %d"),''')
wr(P, s, crlf)
print("ok")
