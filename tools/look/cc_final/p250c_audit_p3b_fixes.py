# -*- coding: utf-8 -*-
"""p250c — 監査 β P3b（tools/look/cc_final/net_audit_beta_p3b.md）の「破っている」2 件の直し:
   B-1（N-12・N-8）台帳と docs/86 の「遅い側 = 合計は貸し 12 刻み（0.1 秒）まで」が p250 の実装と合わない → 文を差し替える（台帳の checks・docs/86 §3 の表・§3b・§8・運動の注）。
   B-2（N-3・道具の歯止め）p250 の口の変数 GCCNetWaitAllow が運動のファイルに在り、道具の型 \\bGXGearCC\\w+ に入らず線 63 を素通りしていた。
        → ① 口を運動のファイルの外（設定の表 XGearCCCfg）へ移す = 運動は機体が書いた素の欄 bNetWaitAllow だけを読む（運動のファイルの cvar の行は増えない）
          ② 道具の型を \\bG(XGear)?CC[A-Z]\\w+ へ広げ、陰性対照を 1 つ足す（GCC… の名前でも数える）。
        🔴 直す前に、型を広げた道具で赤（66 > 63）になるのを見てから ① を当てる（この台本が順にやる）。
   L-3: 試しの口（止める所）を #if !UE_BUILD_SHIPPING で囲む（読む側が迷わない）。
   py -3 -X utf8 tools/look/cc_final/p250c_audit_p3b_fixes.py"""
import os
import subprocess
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


def audit():
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "net", "xgear_net_audit.py")], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return [l for l in r.stdout.splitlines() if "n3_move_cvar_reads" in l]


# ---- ② 道具の型を広げる（先に）→ 赤になるのを見る
edit(os.path.join(REPO, "tools", "net", "xgear_net_audit.py"), [
    ('    n, w = count(F, mv, r"\\bGXGearCC\\w+")\n',
     '    n, w = count(F, mv, r"\\bG(XGear)?CC[A-Z]\\w+")      # 監査 β P3b B-2: GCC… の名前の cvar の変数も数える（p250 の GCCNetWaitAllow が素通りした）\n'),
    ('            ("n3_move_random", "XGearCCMovement.cpp", "\\nstatic float _T2() { return FMath::FRand(); }\\n"),\n',
     '            ("n3_move_random", "XGearCCMovement.cpp", "\\nstatic float _T2() { return FMath::FRand(); }\\n"),\n'
     '            ("n3_move_cvar_reads", "XGearCCMovement.cpp", "\\nstatic int32 GCCNetTestKnob = 1;\\n"),   # 監査 β P3b B-2: GXGearCC で始まらない名前の cvar の変数\n'),
])
before = audit()
print("直す前（型を広げた道具）:", before[0].strip() if before else "行が無い")
if not before or "🔴" not in before[0]:
    raise SystemExit("🔴 型を広げた道具が、直す前の運動のファイルを赤にしない = 計器が効いていない")

# ---- ① 口を設定の表へ移す
edit(os.path.join(X, "XGearCCMovement.cpp"), [
    ("// 🔴 p250（docs/59 C-352 の直し）: 列が空で貸しが上限のとき、遅い時計の許し（1 秒に 1 つ・上限 2）が在れば 1 刻み待つ（1 = 既定 / 0 = 前 = 当て推量で踏む）\n"
     "static int32 GCCNetWaitAllow = 1;\n"
     "static FAutoConsoleVariableRef CVarCCNetWaitAllow(TEXT(\"xgear.CCNetWaitAllow\"), GCCNetWaitAllow, TEXT(\"CC net (C-352): when the input queue is empty and the wait debt is at its cap, wait one step if a slow-clock allowance is left (1 = default / 0 = previous = guess)\"), ECVF_Cheat);\n",
     ""),
    ("\tif (GCCNetWaitAllow != 0 && SkipRun < CCNetSkipMax && ClockAllow > 0)\n", "\tif (bNetWaitAllow && SkipRun < CCNetSkipMax && ClockAllow > 0)   // 口 = 設定の表（xgear.CCNetWaitAllow）を機体が書いた欄\n"),
    ("\t// 🔴 機体の時間 = サーバーの時間（± 貸し 12 刻み = 0.1 秒 + 遅い時計の許し 1 秒に 1 つ）。持ち主が入力を止めても、待てる合計は貸しの上限まで（監査 B-1）\n",
     "\t// 🔴 機体の時間 = サーバーの時間（± 貸し 12 刻み = 0.1 秒 + 遅い時計の許し 1 秒に 1 つ）。持ち主が入力を止めて待たせられる量 = 貸し 12 刻み + 許し（1 秒に 1 つ・貯め 2 まで）。\n"
     "\t//    p250 から、貸しが上限の間も許しが残っていれば 1 刻み待つ（許しで待った分は貸しに数えない = 追い付きで返らない）= 機体の刻みがサーバーの刻みより少なくなる量は 12 + 経過秒 まで（率 0.83%・監査 β P3b B-1）\n"),
])
edit(os.path.join(X, "XGearCCMovement.h"), [
    ("\tint64 NetWaitAllow = 0;                           // p250: 貸しが上限のとき、遅い時計の許しで待った刻み（累計）\n",
     "\tint64 NetWaitAllow = 0;                           // p250: 貸しが上限のとき、遅い時計の許しで待った刻み（累計）\n"
     "\tbool bNetWaitAllow = true;                        // p250c: 許しで待つ（設定の表 xgear.CCNetWaitAllow を、サーバーの機体が書く。運動は cvar を読まない = 監査 β P3b B-2）\n"),
])
edit(os.path.join(X, "XGearCCCfg.h"), [
    ("\tint32 FxP1();", "\tbool NetWaitAllow();                // p250c: 入力の列が空で貸しが上限のとき、遅い時計の許しで待つ（xgear.CCNetWaitAllow・既定 1・サーバーだけが読む）\n\tint32 FxP1();"),
])
edit(os.path.join(X, "XGearCCCfg.cpp"), [
    ("int32 FxP1() { return GXGearCCFxP1; }",
     "// 🔴 p250（docs/59 C-352 の直し）・p250c（置き場 = 設定の表）: サーバーの、離れた持ち主の機体の入力の列が空で貸しが上限のとき、遅い時計の許し（1 秒に 1 つ・貯め 2）が在れば 1 刻み待つ\n"
     "static int32 GXGearCCNetWaitAllow = 1;\n"
     "static FAutoConsoleVariableRef CVarXGearCCNetWaitAllow(TEXT(\"xgear.CCNetWaitAllow\"), GXGearCCNetWaitAllow,\n"
     "\tTEXT(\"CC net (C-352): when the input queue is empty and the wait debt is at its cap, wait one step if a slow-clock allowance is left (1 = default / 0 = previous = guess)\"), ECVF_Cheat);\n"
     "bool NetWaitAllow() { return GXGearCCNetWaitAllow != 0; }\n"
     "int32 FxP1() { return GXGearCCFxP1; }"),
])
edit(os.path.join(X, "XGearCCPawn.cpp"), [
    ("\t\tif (Want == EM::ServerRemote) { Move->ResetNet(); }\n\t\tMove->NetMode = Want;\n\t}\n",
     "\t\tif (Want == EM::ServerRemote) { Move->ResetNet(); }\n\t\tMove->NetMode = Want;\n\t}\n"
     "\tif (Want == EM::ServerRemote) { Move->bNetWaitAllow = XGearCCCfg::NetWaitAllow(); }   // p250c: 口は設定の表・運動は欄だけ読む\n"),
    ("\tif (GCCNetHitchMs > 0.f && Move && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn && Move->CliHitchDone < GCCNetHitchN\n",
     "#if !UE_BUILD_SHIPPING   // 監査 β P3b L-3: 試しの口のコードは出荷の版に入れない\n"
     "\tif (GCCNetHitchMs > 0.f && Move && Move->NetMode == UXGearCCMovement::ECCNetMode::ClientOwn && Move->CliHitchDone < GCCNetHitchN\n"),
    ("\t\tFPlatformProcess::Sleep(GCCNetHitchMs / 1000.f);\n\t}\n", "\t\tFPlatformProcess::Sleep(GCCNetHitchMs / 1000.f);\n\t}\n#endif\n"),
])
after = audit()
print("直した後:", after[0].strip() if after else "行が無い")
if not after or "✅" not in after[0]:
    raise SystemExit("🔴 直した後も線の外")

# ---- B-1: 台帳と docs/86 の文
edit(os.path.join(REPO, "data", "cc_net_registry.json"), [
    ("遅い側: 列が空でも待てるのは続けて 6 刻み・合計は貸し 12 刻み（0.1 秒）まで = 越えたら前の入力で踏んで番号も進める（30 刻みまで → 入力なし）",
     "遅い側: 列が空でも待てるのは続けて 6 刻み（貸しと許しの合計）・貸しは 12 刻み（0.1 秒）まで・貸しが上限の間は、遅い時計の許し（1 秒に 1 つ・貯め 2 まで・追い付きと同じ財布）が残っていれば 1 刻み待つ（p250・xgear.CCNetWaitAllow 既定 1・Cheat。許しで待った分は貸しに数えない = 追い付きで返らない）= 機体の刻みがサーバーの刻みより少なくなる量は 12 + 経過秒 まで（率 0.83%）= 待てなければ前の入力で踏んで番号も進める（30 刻みまで → 入力なし）"),
])
edit(os.path.join(REPO, "docs", "86_CC_Network_Design.md"), [
    ("列が空 = 踏まずに待つ（続けて 6 刻み・合計は貸し 12 刻み = 0.1 秒まで）→ 後で 1 刻みに 2 つ使って追い付く",
     "列が空 = 踏まずに待つ（続けて 6 刻み・貸しは 12 刻み = 0.1 秒まで・🔴 p250 = 貸しが上限の間も、遅い時計の許し〔1 秒に 1 つ・貯め 2〕が残っていれば 1 刻み待つ = 待たせられる量は 12 刻み + 経過秒・率 0.83%）→ 後で 1 刻みに 2 つ使って追い付く"),
    ("③ 列が 8 を越えて貸しが在る = その刻みは 2 つ使って追い付く（貸しは 1 秒に 1 つ戻る・上限 12 = 水増しは最大 0.8%）",
     "③ 列が 8 を越えて貸しか許しが在る = その刻みは 2 つ使って追い付く（🔴 訂正 = 貸しは時間では戻らない・上限 12。1 秒に 1 つ貯まるのは別の財布「遅い時計の許し」〔貯め 2〕= 水増しは最大 0.83%。p250 から、貸しが上限の間は同じ許しで 1 刻み待つ = docs/59 C-352）"),
    ("・入力を止めて待たせられるのは合計 0.1 秒まで。",
     "・入力を止めて待たせられるのは 貸し 0.1 秒（12 刻み）+ 遅い時計の許し（1 秒に 1 つ・貯め 2 = 率 0.83%・p250。許しで待った分は追い付きで返らない = 累計は 12 + 経過秒 刻みまで）。"),
])
print("p250c ok")
