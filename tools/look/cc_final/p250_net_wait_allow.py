# -*- coding: utf-8 -*-
"""p250 — docs/59 C-352 の直し（計器 [CC-NETQ]・p248 で名指しした後）:
   名指し（形 A・同じビルド）:
     fa_q0（content を建て直した直後の 1 本目）= クライアントの長いフレームで入力を 70 刻み作れず → サーバーの待てる貸しが最初の窓で 12 / 12 → 列 平均 1.1・空 30〜45%・
            当て推量 約 200 刻み / 5 秒 = 遅れて捨てた 約 200 個 / 5 秒（1 対 1）・累計 6,492 個・持ち戻し 229 回。
     fa_q1（2 本目）= 作れなかった入力 18 → 貸し 0〜3・列 約 5・遅れて捨てた 28・持ち戻し 3 回。
     fa_q2（わざと 400 ms 止める × 2）= 止めた窓で貸し 12 / 12 → 列 4.6 → 2.2・空 0.2% → 9〜15%・遅れて捨てた 0 → 50〜90 個 / 窓が、次に止めるまで 30 秒 続いた。
   仕組み: 列が空の刻みに、貸しが残っていれば待つ（踏まない）・無ければ当て推量で踏んで番号を 1 つ先へ進める。当て推量の後に届いた本物は「遅れ」として捨てる
          = 当て推量 1 回ごとに列の溜めが 1 つ減ったままになる。貸しは 1 試合で 12 刻みだけで、列が 8 を越えた時しか返らない = 張り付いた後は溜めを戻す力が無い。
   直し: 貸しが上限でも、「遅い時計の許し」（前から在る = 1 秒に 1 つ貯まる・上限 2・今までは追い付きにだけ使っていた）が在れば 1 刻み待つ。
        = 列が空になるたびに 1 秒に 1 刻みまで溜めが戻る。持ち主が入力を止めて機体の時間を遅らせられる上限 = 12 刻み + 1 秒に 1 刻み（0.83%）。
        xgear.CCNetWaitAllow 1（既定）/ 0 = 前。計器 = [CC-NETQ] の「許しで待った」。
   py -3 -X utf8 tools/look/cc_final/p250_net_wait_allow.py"""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
X = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")


def edit(path, pairs):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        if s.count(a) != 1:
            raise SystemExit("anchor %d in %s: %s" % (s.count(a), os.path.basename(path), a[:90]))
        s = s.replace(a, b)
    open(path, "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


edit(os.path.join(X, "XGearCCMovement.h"), [
    ("\tint64 NetGuessRuns = 0;                           // 当て推量の区間の数（累計）\n",
     "\tint64 NetGuessRuns = 0;                           // 当て推量の区間の数（累計）\n"
     "\tint64 NetWaitAllow = 0;                           // p250: 貸しが上限のとき、遅い時計の許しで待った刻み（累計）\n"),
])
edit(os.path.join(X, "XGearCCMovement.cpp"), [
    ("static int32 GXGearCCWallLog = 0;\n",
     "// 🔴 p250（docs/59 C-352 の直し）: 列が空で貸しが上限のとき、遅い時計の許し（1 秒に 1 つ・上限 2）が在れば 1 刻み待つ（1 = 既定 / 0 = 前 = 当て推量で踏む）\n"
     "static int32 GCCNetWaitAllow = 1;\n"
     "static FAutoConsoleVariableRef CVarCCNetWaitAllow(TEXT(\"xgear.CCNetWaitAllow\"), GCCNetWaitAllow, TEXT(\"CC net (C-352): when the input queue is empty and the wait debt is at its cap, wait one step if a slow-clock allowance is left (1 = default / 0 = previous = guess)\"), ECVF_Cheat);\n"
     "static int32 GXGearCCWallLog = 0;\n"),
    ("\t\treturn 0;   // 列が空 = 踏まずに待つ（食い違いを作らない）。貸しが上限なら待たない\n\t}\n",
     "\t\treturn 0;   // 列が空 = 踏まずに待つ（食い違いを作らない）。貸しが上限なら待たない\n\t}\n"
     "\tif (GCCNetWaitAllow != 0 && SkipRun < CCNetSkipMax && ClockAllow > 0)\n"
     "\t{\n"
     "\t\t// 🔴 p250（C-352）: 貸しが上限に張り付いた後も、遅い時計の許し（1 秒に 1 つ）の分だけは待つ = 当て推量 → 遅れて捨てる のくり返しで減った列の溜めが戻る。\n"
     "\t\t//    待てる合計 = 貸し 12 刻み + 1 秒に 1 刻み（前からの「遅い時計の許し」と同じ率・追い付きと同じ財布から払う）\n"
     "\t\t++SkipRun;\n"
     "\t\t--ClockAllow;\n"
     "\t\t++NetSkip;\n"
     "\t\t++QwSkip;\n"
     "\t\t++NetWaitAllow;\n"
     "\t\treturn 0;\n"
     "\t}\n"),
])
edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("｜ 累計: 当て推量の区間 %lld・貸し %d / 12・遅い時計の許し %d / 2\"),\n",
     "｜ 累計: 当て推量の区間 %lld・貸し %d / 12・遅い時計の許し %d / 2・許しで待った %lld\"),\n"),
    ("Move->QwLateMax, Move->NetGuessRuns, Move->SkipDebt, Move->ClockAllow);\n",
     "Move->QwLateMax, Move->NetGuessRuns, Move->SkipDebt, Move->ClockAllow, Move->NetWaitAllow);\n"),
])
edit(os.path.join(REPO, "tools", "look", "beta", "net", "netq_read.py"), [
    ("・貸し (\\d+) / 12・遅い時計の許し (\\d+) / 2\", l)", "・貸し (\\d+) / 12・遅い時計の許し (\\d+) / 2(?:・許しで待った (\\d+))?\", l)"),
    ("\"debt\": int(m.group(13)), \"allow\": int(m.group(14))})", "\"debt\": int(m.group(13)), \"allow\": int(m.group(14)), \"wa\": int(m.group(15) or 0)})"),
    ("    if r[\"cw\"]:\n", "    print(\"  許しで待った（累計・p250）: %d 刻み\" % r[\"win\"][-1].get(\"wa\", 0))\n    if r[\"cw\"]:\n"),
])
print("p250 ok")
