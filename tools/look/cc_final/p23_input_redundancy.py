# -*- coding: utf-8 -*-
"""段 2: T2 の 2 本目が名指しした所（遅れ 100 + 欠け 2% = 戻し 18 回・差の最大 15.6 cm = ちょうど 1 刻み）。
   名指し: 包みは「前の 2 つ + 新しい分」。新しい分が 3 つの包み（1 フレームに 3 刻み）が欠けると、次の包みの「前の 2 つ」では 1 つ足りない = その入力は永久に届かない
           → サーバーは番号の抜けを黙って飛ばす = 1 刻み少ない = 食い違う。
   直し: ① 重ねて送るのは「前の包みの新しい分の全部」（最大 6）。1 包み 16 入力まで
         ② サーバー: 列の先頭の番号が「次の番号」より先 = 抜け → その番号は当て推量（前の入力）で踏む（刻みの数を合わせる）。抜けの数を数える"""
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
    ("	int64 NetSkip = 0, NetCatchUp = 0, NetLate = 0;", "	int64 NetGapFill = 0;                             // 番号の抜けを当て推量で埋めた刻み\n	int64 NetSkip = 0, NetCatchUp = 0, NetLate = 0;"),
])
fix("XGearCCMovement.cpp", [
    ("	// ServerPlan が「踏む」と決めた刻みだけ来る\n	if (!bGuess && InQueue.Num() > 0)\n	{\n",
     "	// ServerPlan が「踏む」と決めた刻みだけ来る\n"
     "	if (!bGuess && InQueue.Num() > 0 && AckSeq > 0 && InQueue[0].Seq > AckSeq + 1)\n"
     "	{\n"
     "		// 🔴 番号の抜け（包みが続けて欠けた）= その番号は前の入力で踏む（刻みの数を持ち主と合わせる。入力が同じなら食い違わない）\n"
     "		ApplyInput(LastIn);\n"
     "		++AckSeq;\n"
     "		++NetGapFill;\n"
     "		return;\n"
     "	}\n"
     "	if (!bGuess && InQueue.Num() > 0)\n	{\n"),
])
fix("XGearCCPawn.cpp", [
    ("	if (!Move || Ins.Num() > 8) { return; }\n", "	if (!Move || Ins.Num() > 16) { return; }\n"),
    ("	// 確かめ: 1 包みの入力は 8 つまで・", "	// 確かめ: 1 包みの入力は 16 まで・"),
    ("			if (Pack.Num() > 8) { Pack.RemoveAt(0, Pack.Num() - 8); }\n", "			const int32 NewFrom = Pack.Num() - Move->Outbox.Num();   // ここから後ろが新しい分\n			if (Pack.Num() > 16) { Pack.RemoveAt(0, Pack.Num() - 16); }\n"),
    ("			for (int32 i = FMath::Max(0, Pack.Num() - 2); i < Pack.Num(); ++i) { SentTail.Add(Pack[i]); }\n",
     "			// 🔴 次の包みに重ねるのは「この包みの新しい分の全部」（最大 6）= この包みが欠けても次の包みで全部届く\n"
     "			for (int32 i = FMath::Max(FMath::Max(0, NewFrom), Pack.Num() - 6); i < Pack.Num(); ++i) { SentTail.Add(Pack[i]); }\n"),
    ("｜ 待った刻み %lld・追い付いた刻み %lld・遅れて届いて捨てた %lld\"),", "｜ 待った刻み %lld・追い付いた刻み %lld・遅れて届いて捨てた %lld・抜けを埋めた %lld\"),"),
    ("Move->AckSeq, Move->NetSkip, Move->NetCatchUp, Move->NetLate);", "Move->AckSeq, Move->NetSkip, Move->NetCatchUp, Move->NetLate, Move->NetGapFill);"),
])
print("ok p23")
