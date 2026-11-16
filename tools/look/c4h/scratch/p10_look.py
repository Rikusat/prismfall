# -*- coding: utf-8 -*-
# C-4H p10: リグの先読みの伸ばし = 新盤面（kit）だけ。盤面 A の経路は遮蔽のジグザグ（点の間 12m・横 ±5.5m）= 伸ばすと切り込む（実走 a2w = 南の経路で遮蔽の面を 130 回 擦った）
from patchlib import rd, wr, rep
s, crlf, P = rd("XGearCCGameMode.cpp")
s = rep(s, '''	if (!P || !P->Move || P->Move->bLegacy) { return 1.f; }
	return FMath::Clamp(P->SpeedMps() / 11.f, 1.f, 2.2f);
''', '''	if (GXGearCCRigLookK > 0.f) { return GXGearCCRigLookK; }
	if (!P || !P->Move || P->Move->bLegacy || !IsKitBoard()) { return 1.f; }   // 盤面 A = 伸ばさない（遮蔽のジグザグを切り込む = 実走 a2w）
	return FMath::Clamp(P->SpeedMps() / 11.f, 1.f, 2.2f);
''')
s = rep(s, '''bool AXGearCCGameMode::RigBoostOn() { return GXGearCCRigBoost != 0; }
''', '''bool AXGearCCGameMode::RigBoostOn() { return GXGearCCRigBoost != 0; }
static float GXGearCCRigLookK = -1.f;
static FAutoConsoleVariableRef CVarXGearCCRigLookK(TEXT("xgear.CCRigLookK"), GXGearCCRigLookK,
	TEXT("CC C-4H 計測: リグの先読みの倍率（-1 = 既定: 新盤面 = 速さ ÷ 11・上限 2.2 / 盤面 A と挙動の組 0 = 1）"));
''')
wr(P, s, crlf)
print("ok")
