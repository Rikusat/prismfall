# -*- coding: utf-8 -*-
"""C-4H 段 4（Ric 2026-11-17 の Y 群の判定 4・5）:
  4. 二重の数えを直す = リグの段 14 / 15 の始めが Move->DropCount を 0 に戻すとき、機体の見た数（FallLandsSeen / LandSinkSeen）も 0 に戻す
     （前の着地をもう一度出さない・沈みを 2 度掛けない = 台帳 C-312）。機体に ResetDropCount() を足し、段の始めはそれを呼ぶ。
  5. 「落ちたのに着地しない」を降下の行に足す（台帳 C-314）= 機体ごとに 落ち始め → 着地 / 縁へ戻った を対にし、
     着地も縁へ戻りもしない落ち始め（ランの終わりの 8 秒より前）と、落ち始めの無い着地（数え違い）を 🔴 にする。
     ランの終わりの 8 秒の内に落ち始めた物は「落ちている途中でランが終わった」= 数えるが不合格にしない。
全部の置換が「ちょうど 1 回」当たることを先に確かめ、1 つでも外れたら何も書かない。"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = r"C:\Users\佐藤　陸\prismfall\prismfall"
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
PH = os.path.join(SRC, "XGearCCPawn.h")
PC = os.path.join(SRC, "XGearCCPawn.cpp")
GM = os.path.join(SRC, "XGearCCGameMode.cpp")
GT = os.path.join(REPO, "tools", "xgear_gate_table.py")

PAIRS_FN = '''
# 🔴 C-4H 段 4（Ric 2026-11-17 の判定 5・台帳 C-314）: 降下を機体ごとに対にする = 落ち始め → 着地 / 縁へ戻った。
#   着地も縁へ戻りもしない落ち始め（次の落ち始め・ランの終わりの 8 秒より前）= 🔴 着地しない（挟まって浮いたまま = 試合なら抜け出せない）。
#   落ち始めの無い着地 = 🔴 数え違い（リグの段の始めの二重の数え = C-312 の型）。ランの終わりの 8 秒の内の落ち始め = 落ちている途中 = 不合格にしない。
_FALL_TS = re.compile(r'^\\[(\\d{4})\\.(\\d\\d)\\.(\\d\\d)-(\\d\\d)\\.(\\d\\d)\\.(\\d\\d):(\\d{3})\\]')
_FALL_EV = re.compile(r'\\[CC-FALL\\] (落ち始め|着地(?= )|縁へ戻った) (\\S+)')


def _fall_ts(l):
    import datetime as _dt
    m = _FALL_TS.match(l)
    if not m:
        return None
    y, mo, d, h, mi, s, ms = (int(x) for x in m.groups())
    return _dt.datetime(y, mo, d, h, mi, s, ms * 1000).timestamp()


def _fall_pairs(lines, inflight_sec=8.0):
    open_, hung, orphan = {}, [], []
    ts_all = []
    for l in lines:
        t = _fall_ts(l)
        if t is not None:
            ts_all.append(t)
        m = _FALL_EV.search(l)
        if not m:
            continue
        kind, who = m.group(1), m.group(2)
        if kind == '落ち始め':
            if who in open_:
                hung.append((who, open_[who]))
            open_[who] = t
        elif who in open_:
            del open_[who]
        else:
            orphan.append((who, t))
    end_t = max(ts_all) if ts_all else None
    inflight = []
    for who, t in open_.items():
        if end_t is not None and t is not None and end_t - t > inflight_sec:
            hung.append((who, t))
        else:
            inflight.append((who, t))
    return hung, orphan, inflight

'''

OLD_RET = """    ok = not outside and not badl and not stuck and (need_drop or not starts)
    return ok, '落ち始め %d 回（落とし口の外 %d）・着地 %d 回（内部の床の外 %d）・着地の 1 秒後に動けない %d・縁へ戻った %d%s' % (
        len(starts), len(outside), len(lands), len(badl), len(stuck), len(lips), '' if need_drop else '（盤面 A = 落とし口が無い = 降下 0 が条件）')
"""
NEW_RET = """    hung, orphan, inflight = _fall_pairs(lines)   # 🔴 段 4: 落ち始めと着地を機体ごとに対にする（C-314）

    def _who(evs):
        return ' / '.join('%s %s' % (w, (__import__('datetime').datetime.fromtimestamp(t).strftime('%H:%M:%S') if t else '?')) for w, t in evs[:3])
    ok = not outside and not badl and not stuck and not hung and not orphan and (need_drop or not starts)
    return ok, '落ち始め %d 回（落とし口の外 %d）・着地 %d 回（内部の床の外 %d）・着地の 1 秒後に動けない %d・縁へ戻った %d ｜ 着地しない落ち始め %d・落ち始めの無い着地 %d%s%s%s%s' % (
        len(starts), len(outside), len(lands), len(badl), len(stuck), len(lips), len(hung), len(orphan),
        ('・落ちている途中でランが終わった %d' % len(inflight)) if inflight else '',
        (' ｜ 🔴 着地しない: ' + _who(hung)) if hung else '', (' ｜ 🔴 落ち始めの無い着地: ' + _who(orphan)) if orphan else '',
        '' if need_drop else '（盤面 A = 落とし口が無い = 降下 0 が条件）')
"""

EDITS = {
    PH: [
        ("\tvoid PlaceAtLevel(const FVector2D& MapXY, float MapYawDeg, float ZM);",
         "\tvoid ResetDropCount();         // 🔴 C-4H 段 4: 降下の数を 0 に戻す + 見た数（FallLandsSeen / LandSinkSeen）もそろえる = 前の着地をもう一度出さない（C-312）\n"
         "\tvoid PlaceAtLevel(const FVector2D& MapXY, float MapYawDeg, float ZM);"),
    ],
    PC: [
        ("void AXGearCCPawn::PlaceAtLevel(",
         "void AXGearCCPawn::ResetDropCount()\n"
         "{\n"
         "\t// 🔴 C-4H 段 4（Ric 2026-11-17 の判定 4・台帳 C-312）: リグの段の始めが降下の数だけを 0 に戻すと、機体の見た数が古いまま残り、\n"
         "\t//   次の刻みで前の着地をもう一度出す（[CC-FALL] 着地 の重複 +3）・着地の沈みも 2 度掛かる（27.6〜30.0cm）。見た数も一緒に戻す。\n"
         "\tif (Move) { Move->DropCount = 0; }\n"
         "\tFallLandsSeen = 0;\n"
         "\tLandSinkSeen = 0;\n"
         "}\n"
         "void AXGearCCPawn::PlaceAtLevel("),
    ],
    GM: [
        ("\t\t\tP->Move->DropCount = 0;\n",
         "\t\t\tP->ResetDropCount();   // 🔴 C-4H 段 4: 見た数も 0 に戻す（前は DropCount だけ = 前の着地をもう一度出していた・C-312）\n"),
    ],
    GT: [
        ("def v_cc_fall(lines, need_drop):\n", PAIRS_FN.lstrip("\n") + "\ndef v_cc_fall(lines, need_drop):\n"),
        (OLD_RET, NEW_RET),
        ("find=r'\\[CC-FALL\\]|\\[CC\\] mode=CoreConquest', verdict=lambda L: v_cc_fall(L, False)),",
         "find=r'\\[CC-FALL\\]|\\[CC\\] mode=CoreConquest|\\[PERFW2\\]|LogExit: Exiting', verdict=lambda L: v_cc_fall(L, False)),"),
        ("find=r'\\[CC-FALL\\]', verdict=lambda L: v_cc_fall(L, True)),",
         "find=r'\\[CC-FALL\\]|\\[PERFW2\\]|LogExit: Exiting', verdict=lambda L: v_cc_fall(L, True)),"),
    ],
}

out, bad = {}, []
for path, pairs in EDITS.items():
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            bad.append("%s: %d hits for %r" % (os.path.basename(path), n, old[:70]))
            continue
        s = s.replace(old, new)
    out[path] = (s, crlf)
if bad:
    print("ABORT (nothing written):")
    for b in bad:
        print("  ", b)
    sys.exit(1)
for path, (s, crlf) in out.items():
    with open(path, "wb") as fh:
        fh.write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))
    print("wrote", os.path.basename(path), "(CRLF)" if crlf else "(LF)")
print("ok")
