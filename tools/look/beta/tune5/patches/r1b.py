# -*- coding: utf-8 -*-
# tune5 旧の音の差し替え 1 回目（docs/78 §5z-28）: 足したコード自身の重さを直に測る（Ric の軽さの方針 = 足す物は ms を一緒に）。
#   TickRep の 1 フレームの時間（µs）= 平均・最大（資産を読んだフレームを除く = 読みは [CC-REP] の「資産を読んだ ms」で別に出す）→ 30 秒の [CC-REP] の行の末尾。
#   名前の表の音の差し替え（Play の入口の無音・PlayNewNow の波の差し替え）は表を 1 つ引くだけ = 前からの [CC-SOUND-COST] の内訳に入る。
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tune4", "patches"))
import tp  # noqa: E402

s = tp.load("XGearCCSoundRep.cpp")
s = tp.ins_after(s, "double GRqLoadMs = -1.0;", [
    "double GRqTickSumUs = 0.0, GRqTickMaxUs = 0.0;   // TickRep 自身の 1 フレームの時間（µs・資産を読んだフレームを除く）",
    "int64 GRqTickN = 0;",
])
s = tp.rep(s, "void XGearCCSound::TickRep(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn)" + tp.NL + "{" + tp.NL + tp.TAB + "if (!W) { return; }",
           "void XGearCCSound::TickRep(UWorld* W, AXGearCCPawn* Me, float Dt, bool bOn)" + tp.NL + "{" + tp.NL + tp.TAB + "if (!W) { return; }" + tp.NL
           + tp.TAB + "const uint64 RqC0 = FPlatformTime::Cycles64();" + tp.NL
           + tp.TAB + "const bool bRqWasLoaded = XGearCCSound::Sink() && XGearCCSound::Sink()->bLoadedRep;")
s = tp.ins_after(s, "if (Me) { RqTickCapWarn(W, S, Me, bOn); }", [
    "if (bRqWasLoaded || !(S && S->bLoadedRep))   // 資産を読んだフレーム（世界の始め 1 回）は数えない",
    "{",
    "	const double Us = FPlatformTime::ToMilliseconds64(FPlatformTime::Cycles64() - RqC0) * 1000.0;",
    "	GRqTickSumUs += Us; GRqTickMaxUs = FMath::Max(GRqTickMaxUs, Us); ++GRqTickN;",
    "}",
])
s = tp.rep(s, '資産を読んだ %.1f ms"),', '資産を読んだ %.1f ms ｜ TickRep 平均 %.2f µs・最大 %.1f µs（%lld フレーム・読んだフレームを除く）"),')
s = tp.rep(s, "GRqBridgeIn, GRqBridgeOut, GRqLoadMs);", "GRqBridgeIn, GRqBridgeOut, GRqLoadMs, GRqTickN > 0 ? GRqTickSumUs / double(GRqTickN) : 0.0, GRqTickMaxUs, GRqTickN);")
tp.save("XGearCCSoundRep.cpp", s)
tp.commit()
