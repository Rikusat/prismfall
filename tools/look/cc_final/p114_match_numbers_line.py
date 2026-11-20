# -*- coding: utf-8 -*-
"""Ric 2026-11-20「確かめてほしい事」: 配置ファイルの古い数（1 チーム 5 機・600 秒・4000 点）が今の試合で使われていない事を、
   試合の始まりのログの 1 行で見せる = 実際に使う数（機体の数・試合の長さ・勝利点・終盤）と、配置ファイルの表示用の数を並べる。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
p = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCRules.cpp")
raw = open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8").replace("\r\n", "\n")
a = "	PreEndTime = Now() + GXGearCCPreSec;\n	GS->PreEndTime = PreEndTime;   // 🔴 段 6: 手元の秒読み\n"
assert s.count(a) == 1
b = a + (
    "	{\n"
    "		// 🔴 Ric 2026-11-20: 実際に使う数（規則 = GameState に書いた値）と、配置ファイルの表示用の数（使っていない）を 1 行に並べる\n"
    "		int32 Na = 0, Nb = 0;\n"
    "		for (const FHome& H : Homes) { if (H.P.IsValid()) { (H.P->Team == 0 ? Na : Nb) += 1; } }\n"
    "		const UXGearCCBoard* Bn = UXGearCCBoard::Get(GetWorld());\n"
    "		auto Prm = [&](const TCHAR* K) { const FString* V = Bn ? Bn->Params.Find(K) : nullptr; return V ? *V : FString(TEXT(\"?\")); };\n"
    "		UE_LOG(LogTemp, Warning, TEXT(\"[CC-RULE] 試合の数（実際に使う）: %d 対 %d・試合 %.0f 秒・勝利 %.0f P・終盤 %.0f 秒 ｜ 配置ファイルの表示用の数（試合では使っていない）= players_per_team %s・session_sec %s・target_score %s\"),\n"
    "		       Na, Nb, GS->MatchLengthSec, GS->TargetScore, GS->EndgameAtSec, *Prm(TEXT(\"players_per_team\")), *Prm(TEXT(\"session_sec\")), *Prm(TEXT(\"target_score\")));\n"
    "	}\n")
s = s.replace(a, b)
if crlf:
    s = s.replace("\n", "\r\n")
open(p, "wb").write(s.encode("utf-8"))
print("ok p114")
