# -*- coding: utf-8 -*-
"""段 2: T2 の 3 本目（遅れ 100 + 欠け 2% = 戻し 0 だが、サーバーの溢れ 355・抜けの埋め 357）。
   名指し: 溢れ（列 > 12 で古い方から捨てる = 追い付くつもり）と、抜けの埋め（欠けた番号は時間を取る）がぶつかっていた
           = 捨てた番号を「抜け」として当て推量で踏む → 列がまた 12 を越える → また捨てる（12 に張り付いて回り続ける）。
   直し: ① 溢れで捨てたら、番号（AckSeq）も捨てた所まで進める = 時間を取らずに飛ばす（持ち主の予測とは食い違う = 戻しで直る。洪水の罰）
         ② 追い付き（1 刻みに 2 つ使う）の貸しは、待った分に加えて 1 秒に 1 つ戻る（上限 12）= 列が高止まりしない。水増しは最大 0.8%"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def fix(name, pairs):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (name, c, old[:80]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


fix("XGearCCMovement.h", [
    ("	int32 SkipRun = 0, SkipDebt = 0;", "	int32 DebtRegen = 0;                              // 貸しが 1 つ戻るまでの刻み（120 = 1 秒）\n	int32 SkipRun = 0, SkipDebt = 0;"),
])
fix("XGearCCMovement.cpp", [
    ("		const int32 N = InQueue.Num() - CCNetQueueMax;\n		InQueue.RemoveAt(0, N);\n		NetDropOver += N;\n",
     "		const int32 N = InQueue.Num() - CCNetQueueMax;\n"
     "		const uint32 DroppedTo = InQueue[N - 1].Seq;\n"
     "		InQueue.RemoveAt(0, N);\n"
     "		NetDropOver += N;\n"
     "		if (AckSeq > 0 && DroppedTo > AckSeq) { AckSeq = DroppedTo; }   // 🔴 捨てた番号は時間を取らずに飛ばす（抜けとして埋めない）\n"),
    ("	bGuess = false;\n	if (bRebuffer)\n	{\n",
     "	bGuess = false;\n"
     "	if (++DebtRegen >= 120) { DebtRegen = 0; if (SkipDebt < CCNetQueueMax) { ++SkipDebt; } }   // 追い付きの貸しは 1 秒に 1 つ戻る\n"
     "	if (bRebuffer)\n	{\n"),
])
print("ok p24")
