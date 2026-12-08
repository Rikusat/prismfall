# -*- coding: utf-8 -*-
# tune3 段 3（docs/78 §5z-20・Ric 04:39「再使用時間を短くするのみにしてください」）: ジャマーの分身（E）の再使用 16 → 12 秒。
#   口 = xgear.CCTuneB のビット 8（既定 7 → 15・xgear.CCTune の 128 が入の時だけ）。数の上書き = xgear.CC5tP CloneCdSec=。束は回さない（Ric）
import tp

n = "XGearCCTuning.h"
s = tp.load(n)
s = tp.ins_after(s, "constexpr float CloneShotUp = 0.15f;", [
    "// 🔴 tune3（docs/78 §5z-20・Ric 2026-12-09 04:39）: 分身（E）の再使用 16 → 12 秒。xgear.CCTuneB のビット 8",
    "constexpr float CloneCdSecShort = 12.f;",
])
tp.save(n, s)
n = "XGearCCCfg.cpp"
s = tp.load(n)
s = tp.rep(s, "static int32 GXGearCCTuneB = 7;   /* 🔴 tune2: 4 = ジャマーの分身の撃つ量 + 0.15（3 = tune1 の最後の形）*/",
           "static int32 GXGearCCTuneB = 15;   /* 🔴 tune2: 4 = ジャマーの分身の撃つ量 + 0.15（3 = tune1 の最後の形）/ tune3: 8 = 分身の再使用 16 → 12 秒（7 = tune2 の最後の形）*/")
s = tp.rep(s, "/ 4 = ジャマーの分身の撃つ量 + 0.15（tune2）。既定 7\"), ECVF_Cheat);", "/ 4 = ジャマーの分身の撃つ量 + 0.15（tune2）/ 8 = ジャマーの分身の再使用 16 → 12 秒（tune3）。既定 15\"), ECVF_Cheat);")
s = tp.ins_before(s, "// 🔴 tune2: 分身の弾の倍率（本物 × これ）。", [
    "// 🔴 tune3: 分身（E）の再使用の秒。ビットが切 = 前の定数そのまま（同じ種の一致を崩さない）。数の上書き = xgear.CC5tP CloneCdSec=",
    "float CloneCdSecOf(int32 TuneBits)",
    "{",
    "\tif ((TuneBits & 128) != 0 && (GXGearCCTuneB & 8) != 0) { return AltP(TEXT(\"CloneCdSec\"), XGearCC::Tune::CloneCdSecShort); }",
    "\treturn XGearCC::Skill::CloneCdSec;",
    "}",
])
tp.save(n, s)
n = "XGearCCCfg.h"
s = tp.load(n)
s = tp.ins_after(s, "float CloneShotKOf(int32 TuneBits, bool bUlt);", ["float CloneCdSecOf(int32 TuneBits);   // 🔴 tune3: 分身（E）の再使用の秒（xgear.CCTuneB のビット 8 で 16 → 12）"])
tp.save(n, s)
n = "XGearCCSkills.cpp"
s = tp.load(n)
s = tp.rep(s, "K.CloneReadyAt = Now() + Skill::CloneCdSec;", "K.CloneReadyAt = Now() + XGearCCCfg::CloneCdSecOf(RTune);   // 🔴 tune3: 16 → 12 秒（口が切 = 前の定数）")
tp.save(n, s)
tp.commit()
print("p3 OK")
