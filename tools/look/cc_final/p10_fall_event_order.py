# -*- coding: utf-8 -*-
"""完成フェーズ 段 1: 降下の記録の順番（盤面 B の「降下は落とし口から」の行が外れた = 2026-11-19 18:14 のラン）。
   名指し: 固定の刻み 120 Hz では 1 フレームに 2 刻み入る → 「縁へ戻った」（刻み n）と次の「落ち始め」（刻み n+1）が同じフレームに起きる。
   機体の記録（TickFallLog・フレームごと）は「落ち始め → … → 縁へ戻った」の決まった順で出すので、ログの順が起きた順と逆になった
   （ゲートは順に対にする = 着地しない落ち始め 1・落ち始めの無い着地 1）。動きは同じ・計器の順だけ。
   直し: 運動が出来事に通し番号（EvSeq）を振り、機体は「縁へ戻った」の番号が「落ち始め」より小さいとき先に出す。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def rw(name, fn):
    p = os.path.join(X, name)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = fn(raw.decode("utf-8").replace("\r\n", "\n"))
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", name)


def one(s, old, new):
    c = s.count(old)
    if c != 1:
        raise SystemExit("PATCH FAIL expected 1 found %d :: %r" % (c, old[:80]))
    return s.replace(old, new)


def mv_h(s):
    return one(s, "	int32 FallStarts = 0;\n",
               "	int32 FallStarts = 0;\n"
               "	// 🔴 完成フェーズ 段 1: 出来事の通し番号（刻みの順）。1 フレームに 2 刻み入ると「縁へ戻った」と次の「落ち始め」が同じフレームに起きる = 機体は番号の順に出す\n"
               "	int64 EvSeq = 0, FallStartSeq = 0, LipReturnSeq = 0;\n")


def mv_cpp(s):
    s = one(s, "	++FallStarts;\n", "	++FallStarts;\n	FallStartSeq = ++EvSeq;\n")
    i = s.index("++LipReturns;")
    j = s.index("\n", i)
    ind = s[s.rfind("\n", 0, i) + 1:i]
    return s[:j + 1] + ind + "LipReturnSeq = ++EvSeq;\n" + s[j + 1:]


def pawn(s):
    L = s.split("\n")
    a = next(i for i, l in enumerate(L) if l == "	if (Move->LipReturns != FallLipSeen)")
    b = next(i for i in range(a + 1, len(L)) if L[i] == "	}")
    body = L[a + 1:b + 1]              # 「{ … }」
    assert body[0] == "	{", body[0]
    lam = ["	// 🔴 完成フェーズ 段 1: 「縁へ戻った」の行（下の 2 か所から呼ぶ = 出来事の番号の順に出すため）",
           "	auto LogLipReturn = [this]()"] + body[:-1] + ["	};"]
    call_late = ["	if (Move->LipReturns != FallLipSeen) { LogLipReturn(); }"]
    L[a:b + 1] = call_late
    st = next(i for i, l in enumerate(L) if l == "	if (Move->FallStarts != FallStartsSeen)")
    early = lam + ["	// 同じフレームに「縁へ戻った」→「落ち始め」の順で起きた = 先に「縁へ戻った」を出す（起きた順）",
                   "	if (Move->LipReturns != FallLipSeen && Move->FallStarts != FallStartsSeen && Move->LipReturnSeq < Move->FallStartSeq) { LogLipReturn(); }"]
    L[st:st] = early
    return "\n".join(L)


rw("XGearCCMovement.h", mv_h)
rw("XGearCCMovement.cpp", mv_cpp)
rw("XGearCCPawn.cpp", pawn)
print("ok p10")
