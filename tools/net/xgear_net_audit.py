#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_net_audit.py — CORE CONQUEST のネットワークの決まり（docs/86 §10 の N-1〜N-16）のうち、機械で見られる部分（UE なし・数秒）。

  使い方（CC の網・規則・スキルに触る変更のたび = 道具 → 監査役 → ゲートの順）:
    py -3 -X utf8 tools/net/xgear_net_audit.py              # 今のコードを見る（終了コード 0 = 全部の行が線の内）
    py -3 -X utf8 tools/net/xgear_net_audit.py --selftest   # 陰性対照: わざと決まりを破った写しを作り、全部を名指しできるか
    py -3 -X utf8 tools/net/xgear_net_audit.py --src <dir>  # 別の場所のコード（写し）を見る

  台帳 = data/cc_net_registry.json:
    budgets    … 「今はまだ残っている違反の数」の上限（減らす方向にだけ動かす = 歯止め）。0 になった行は以後 0 のまま
    rpcs       … サーバー向け / クライアント向けの口（名前・向き・確かめ）。コードに在って台帳に無い口 = 🔴
    replicated … 複製の変数（名前・誰に配るか）。コードに在って台帳に無い変数 = 🔴
    team_only  … 敵に配ってはいけない名前（N-10）。条件なしの複製（DOREPLIFETIME(…)）に出たら 🔴
    server_only_writes … サーバーだけが書く値の書き込みの形と、書いてよいファイル（N-1）
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import shutil
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear")
REG = os.path.join(REPO, "data", "cc_net_registry.json")


def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return "\n".join(l.split("//")[0] if "//" in l and "://" not in l.split("//")[0][-1:] else l for l in s.split("\n"))


def load(src):
    out = {}
    for f in sorted(os.listdir(src)):
        if f.startswith("XGearCC") and f.endswith((".h", ".cpp")):
            out[f] = strip_comments(io.open(os.path.join(src, f), encoding="utf-8", errors="replace").read())
    return out


def count(files, names, pat):
    n, where = 0, []
    for f in names:
        for i, l in enumerate(files.get(f, "").split("\n"), 1):
            if re.search(pat, l):
                n += 1
                where.append("%s:%d" % (f, i))
    return n, where


def audit(src, reg):
    F = load(src)
    B = reg.get("budgets", {})
    rows = []
    # ---- 🔴 tune4 監査 g 軽-g3（N-12）: 台帳の文字の化け = 読んだ後の文字列に 0x20 未満の字（heredoc で \\b が後退の字に化け、正規表現の語の境が消えて見張りが黙った）
    garbled = []

    def _walk(o, path):
        if isinstance(o, str):
            if any(ord(c) < 0x20 and c not in "\n\r\t" for c in o):
                garbled.append(path)
        elif isinstance(o, dict):
            for k, v in o.items():
                _walk(v, path + "." + str(k))
        elif isinstance(o, list):
            for j, v in enumerate(o):
                _walk(v, "%s[%d]" % (path, j))
    _walk(reg, "台帳")
    rows.append({"key": "n12_registry_garbled", "rule": "N-12", "n": len(garbled), "limit": 0, "ok": not garbled, "what": "台帳の文字の化け（読んだ後の 0x20 未満の字 = heredoc の逆斜線など）", "where": garbled[:6]})

    def row(key, rule, n, where, what):
        lim = int(B.get(key, 0))
        rows.append({"key": key, "rule": rule, "n": n, "limit": lim, "ok": n <= lim, "what": what, "where": where[:6]})

    # クライアントで動くファイル = GameMode・規則（サーバーだけ）の外の全部。新しいファイルは足した時点で数えられる
    #   （読みを BoardView へ移すだけでは減らない = 相談役 2026-11-19）
    SERVER_ONLY = ("XGearCCGameMode", "XGearCCRules", "XGearCCCombat.", "XGearCCSkills", "XGearCCBot")   # 🔴 監査の段 3 B-4: XGearCCCombatView はクライアントの手元 = 数える側
    cli = [f for f in F if not f.startswith(SERVER_ONLY)]
    n, w = count(F, cli, r"AXGearCCGameMode::Get\(|\bGM->|GetAuthGameMode|Cast<\s*AXGearCCGameMode\s*>|AXGearCCGameMode\s*\*")
    row("n2_gm_reads", "N-2", n, w, "機体・HUD・運動が GameMode を読む所（クライアントには無い）")
    mv = ["XGearCCMovement.cpp"]
    n, w = count(F, mv, r"IsInputKeyDown|GetRawKeyValue|APlayerController|GetFirstPlayerController|PlayerCameraManager")
    row("n3_move_reads_input", "N-3", n, w, "運動の中で入力の機器・カメラを読む所")
    n, w = count(F, mv, r"GetTimeSeconds\(|GetRealTimeSeconds\(|FPlatformTime::|FDateTime::")
    row("n3_move_reads_clock", "N-3", n, w, "運動の中で手元の時刻を読む所")
    n, w = count(F, mv, r"FMath::(F?Rand|RandRange|VRand|SRand)")
    row("n3_move_random", "N-3", n, w, "運動の中の乱数")
    n, w = count(F, mv, r"\bG(XGear)?CC[A-Z]\w+")      # 監査 β P3b B-2: GCC… の名前の cvar の変数も数える（p250 の GCCNetWaitAllow が素通りした）
    row("n3_move_cvar_reads", "N-3", n, w, "運動のファイルで cvar の変数に触る所（食い違うと壊れる = 表へ移す）")
    n, w = count(F, mv, r"IsLocallyControlled\(|IsPlayerControlled\(")
    row("n14_move_local_branch", "N-14", n, w, "運動を「自分の機体かどうか」で分ける枝")
    # 🔴 tune9 段 1（網の監査 tune9 設計 = net_audit_tune9_design.md の「道具に足す行」）: 刻みの中の役の門（網の役・bot・台本で分ける所）。
    #    型 1 = 刻む機体は全部同じ式（ProtoEnter の門は型 0 の口の試作だけに残る）。線 = 段 1 の数・減る向きだけ（入力の出どころの選び = TickComponent の枝も数える）
    n, w = count(F, mv, r"NetMode\s*[!=]=|!\s*bBotIn\b|!\s*bScript\b")
    row("n14_move_role_gate", "N-14", n, w, "運動の中の役の門（網の役・bot・台本で分ける所 = 減る向きだけ）")
    n, w = count(F, ["XGearCCExt.cpp"], r"\bAnimT\s*\+=|\bGTime\s*\+=")
    row("n5_ext_local_time", "N-5", n, w, "動く盤面を手元の経過時間で進める所（サーバーの時刻の関数へ）")
    n, w = count(F, list(F), r"FMath::(F?Rand|RandRange|VRand|SRand)")
    row("n1_random_any", "N-1", n, w, "CC のコードの乱数（規則に使うならサーバーだけ・種を配る）")
    # 🔴 docs/100 §7.1（網の監査 c1 軽い 2）: チームの色の決め（GameState::BlueTeam と手元の写し）は見えだけ = 規則・運動・bot のファイルが読んだら赤
    n, w = count(F, ["XGearCCRules.cpp", "XGearCCSkills.cpp", "XGearCCCombat.cpp", "XGearCCMovement.cpp", "XGearCCBots.cpp", "XGearCCBotBrain.cpp", "XGearCCBotEye.cpp", "XGearCCBotNav.cpp", "XGearCCTeamState.cpp"],
                 r"\bBlueTeam\b|\bTeamIsBlue\(|\bColorTeam\(|\bBoardSwapAB\(|\bBlueTeamNow\(|\bTeamColorAbs\(|\bTeamColor\(")
    row("n10_color_in_rules", "N-1", n, w, "規則・運動・bot のファイルがチームの色の決めを読む所（色は見えだけ = 0 であるべき）")

    # ---- 口と複製の変数を列挙して台帳と突き合わせる（N-8・N-12）
    rpcs, reps = {}, {}
    for f, s in F.items():
        for m in re.finditer(r"UFUNCTION\(([^)]*\b(Server|Client|NetMulticast)\b[^)]*)\)\s*(?:virtual\s+)?[\w:<>\s\*&]+?\b(\w+)\s*\(", s):
            rpcs[m.group(3)] = {"file": f, "dir": m.group(2), "spec": " ".join(m.group(1).split())}
        for m in re.finditer(r"DOREPLIFETIME(_CONDITION(?:_NOTIFY)?)?\(\s*(\w+)\s*,\s*(\w+)\s*(?:,\s*(\w+))?", s):
            reps["%s::%s" % (m.group(2), m.group(3))] = {"file": f, "cond": m.group(4) or "ALL"}
    r_reg = {r["name"]: r for r in reg.get("rpcs", [])}
    p_reg = {r["name"]: r for r in reg.get("replicated", [])}
    miss = sorted(set(rpcs) - set(r_reg))
    rows.append({"key": "n12_rpc_unregistered", "rule": "N-8・N-12", "n": len(miss), "limit": 0, "ok": not miss, "what": "コードに在って台帳に無い口", "where": miss[:6]})
    gone = sorted(set(r_reg) - set(rpcs))
    rows.append({"key": "n12_rpc_stale", "rule": "N-12", "n": len(gone), "limit": 0, "ok": not gone, "what": "台帳に在ってコードに無い口", "where": gone[:6]})
    noval = sorted(n_ for n_, r in rpcs.items() if r["dir"] == "Server" and not (r_reg.get(n_, {}).get("checks") or "").strip())
    rows.append({"key": "n8_server_rpc_no_checks", "rule": "N-8", "n": len(noval), "limit": 0, "ok": not noval, "what": "サーバー向けの口で、台帳に「確かめ」が書かれていない物", "where": noval[:6]})
    miss = sorted(set(reps) - set(p_reg))
    rows.append({"key": "n12_rep_unregistered", "rule": "N-12", "n": len(miss), "limit": 0, "ok": not miss, "what": "コードに在って台帳に無い複製の変数", "where": miss[:6]})
    gone = sorted(set(p_reg) - set(reps))
    rows.append({"key": "n12_rep_stale", "rule": "N-12", "n": len(gone), "limit": 0, "ok": not gone, "what": "台帳に在ってコードに無い複製の変数", "where": gone[:6]})
    # ---- 敵に配らない名前（N-10）: 条件なしの複製に出ていないか
    guarded = {e["class"] for e in reg.get("team_only_actors", [])}   # 関係の関数で守っているアクタ（下の n10_team_only_actor が見張る）
    bad = sorted(k for k, v in reps.items() if v["cond"] == "ALL" and k.split("::")[0] not in guarded and any(re.search(p, k.split("::")[1]) for p in reg.get("team_only", [])))
    rows.append({"key": "n10_team_only_leak", "rule": "N-10・N-16", "n": len(bad), "limit": 0, "ok": not bad, "what": "敵に配らない名前が条件なしで複製されている", "where": bad[:6]})
    # ---- 味方だけに配るアクタ（N-10）: 関係の関数が在る・全員に配る設定が無い（複製の条件ではなくアクタの関係で守っている物 = 名前の表では見張れない）
    bad = []
    for ent in reg.get("team_only_actors", []):
        src_t = F.get(ent["file"], "")
        if not src_t:
            bad.append("%s: ファイルが無い" % ent["file"])
            continue
        for pat in ent.get("must", []):
            if not re.search(pat, src_t):
                bad.append("%s: 要る行が無い /%s/" % (ent["file"], pat))
        for pat in ent.get("must_not", []):
            if re.search(pat, src_t):
                bad.append("%s: 在ってはいけない行 /%s/" % (ent["file"], pat))
    rows.append({"key": "n10_team_only_actor", "rule": "N-10・N-16", "n": len(bad), "limit": 0, "ok": not bad, "what": "味方だけに配るアクタの関係の守りが外れている", "where": bad[:6]})
    # ---- サーバーだけが書く値（N-1）
    bad = []
    for ent in reg.get("server_only_writes", []):
        for f, s in F.items():
            if any(re.fullmatch(a, f) for a in ent.get("allow_files", [])):
                continue
            for i, l in enumerate(s.split("\n"), 1):
                if re.search(ent["pattern"], l):
                    bad.append("%s:%d（%s）" % (f, i, ent["name"]))
    rows.append({"key": "n1_server_only_writes", "rule": "N-1", "n": len(bad), "limit": 0, "ok": not bad, "what": "サーバーだけが書く値を、許したファイルの外で書いている", "where": bad[:6]})
    # ---- 🔴 段 5（N-6・N-17）: bot の公平 = 頭は機体を知らない・敵を読むのは目の印の間だけ・読む欄は台帳の許可表（bot_eye_foe_fields）
    n, w = count(F, ["XGearCCBotBrain.cpp"], r"XGearCCPawn\.h|AXGearCCPawn|\bUWorld\b|TActorIterator|GetWorld\(|XGearCCRules\.h|XGearCCGameState\.h|XGearCCTeamState\.h|bIsDecoy|DecoyOf")
    # 頭の読み込みは許可表のヘッダだけ（監査 段 5 a の抜け道 6 = 禁じる名前の表より固い）
    inc_ok = set(reg.get("bot_brain_includes", []))
    for i, l in enumerate(F.get("XGearCCBotBrain.cpp", "").split("\n"), 1):
        mi = re.match(r'\s*#\s*include\s*[<"]([^>"]+)[>"]', l)
        if mi and mi.group(1) not in inc_ok and not re.search(r"XGearCC(Pawn|Rules|GameState|TeamState)\.h", l):   # 上の名前の表で数えた行は二重に数えない
            n += 1
            w.append("XGearCCBotBrain.cpp:%d（#include %s は許可表に無い）" % (i, mi.group(1)))
    row("n17_brain_knows_pawn", "N-17", n, w, "bot の頭が機体・世界・規則のクラスに触る所・許可表に無いヘッダを読み込む所（写しだけを読む決まり）")
    bots = sorted(f for f in F if f.startswith("XGearCCBot"))
    n, w = count(F, bots, r"GetTimeSeconds\(|GetRealTimeSeconds\(|FPlatformTime::|FDateTime::|FMath::(F?Rand|RandRange|VRand|SRand)")
    row("n17_bot_clock_random", "N-3・N-17", n, w, "bot のファイルで手元の時刻・種の無い乱数を読む所")
    allow = set(reg.get("bot_eye_foe_fields", []))
    neg_ok = set(reg.get("bot_eye_foe_neg_fields", []))
    calls_ok = set(reg.get("bot_eye_foe_calls", []))

    def raw_lines(f):   # 🔴 印（// [BOT-EYE-…]）はコメントの中 = コメントを落とす前の生の行で見る
        try:
            return io.open(os.path.join(src, f), encoding="utf-8", errors="replace").read().replace("\r\n", "\n").split("\n")
        except OSError:
            return []
    bad, inside, blocks = [], False, 0
    for i, l in enumerate(raw_lines("XGearCCBotEye.cpp"), 1):
        if l.strip() == "// [BOT-EYE-FOE-BEGIN]":
            inside, blocks = True, blocks + 1
            continue
        if l.strip() == "// [BOT-EYE-FOE-END]":
            inside = False
            continue
        code = l.split("//")[0]
        if inside:
            for m in re.finditer(r"\bFoe->(\w+)", code):
                if m.group(1) in neg_ok:
                    # 陰性対照の欄 = 印 [BOT-EYE-NEG] + 同じ行に陰性対照の条件（C.bCheat / C.bHpLive）が要る（監査 段 5 a の抜け道 2）
                    if "[BOT-EYE-NEG]" not in l or not re.search(r"\bC\.b(Cheat|HpLive)\b", code):
                        bad.append("XGearCCBotEye.cpp:%d（Foe->%s を、陰性対照の印と条件なしで読む）" % (i, m.group(1)))
                elif m.group(1) not in allow:
                    bad.append("XGearCCBotEye.cpp:%d（Foe->%s は許可表に無い）" % (i, m.group(1)))
            # 敵を引数に渡す呼び出しは許可表の名前だけ（監査 段 5 a の抜け道 1）
            for m in re.finditer(r"(\w+)\(([^()]*)\)", code):
                if re.search(r"\bFoe\b(?!->)", m.group(2)) and m.group(1) not in calls_ok and m.group(1) not in ("if", "for", "while", "return"):
                    bad.append("XGearCCBotEye.cpp:%d（敵を %s( ) に渡している = 許可表に無い呼び出し）" % (i, m.group(1)))
        elif re.search(r"\bFoe(->|\.)", code):
            bad.append("XGearCCBotEye.cpp:%d（印の外で敵を読む）" % i)
    if "XGearCCBotEye.cpp" in F and blocks != 1:
        bad.append("XGearCCBotEye.cpp: 敵を読む印の組が %d 個（1 個のはず）" % blocks)
    rows.append({"key": "n17_eye_foe_fields", "rule": "N-17", "n": len(bad), "limit": 0, "ok": not bad, "what": "bot の目が、許可表に無い敵の欄を読む・印の外で敵を読む", "where": bad[:6]})
    bad = []
    for f in bots:
        inside = False
        for i, l in enumerate(raw_lines(f), 1):
            if l.strip() == "// [BOT-EYE-FOE-BEGIN]":
                inside = True
            elif l.strip() == "// [BOT-EYE-FOE-END]":
                inside = False
            if not inside and re.search(r"bIsDecoy|DecoyOf", l.split("//")[0]) and not re.search(r"\[BOT-EYE-(OWN|INSTR)\]", l):
                bad.append("%s:%d" % (f, i))
    rows.append({"key": "n17_decoy_read_untagged", "rule": "N-17", "n": len(bad), "limit": 0, "ok": not bad, "what": "bot のファイルで分身の真偽を、印（味方の分身を除く・計器）なしで読む", "where": bad[:6]})
    n, w = count(F, [f for f in F if not f.startswith(("XGearCCGameMode", "XGearCCBot"))], r"NewObject<\s*UXGearCCBots\s*>|\bbBotIn\s*=\s*true|\bBotIn\s*=[^=]")
    row("n6_bot_outside_server", "N-6", n, w, "bot を回す役を作る・bot の入力を置く所が、規則の側と bot のファイルの外に在る")
    return rows, {"rpcs": rpcs, "replicated": reps, "files": len(F)}


def show(rows, info, title):
    print("[NET-AUDIT] %s ｜ CC のファイル %d・口 %d・複製の変数 %d" % (title, info["files"], len(info["rpcs"]), len(info["replicated"])))
    ok = True
    for r in rows:
        ok = ok and r["ok"]
        print("  %s %-9s %-26s %3d（線 ≤ %d）%s%s" % ("✅" if r["ok"] else "🔴", r["rule"], r["key"], r["n"], r["limit"], r["what"],
                                              ("  ← " + " / ".join(r["where"])) if (not r["ok"] and r["where"]) else ""))
    print("[NET-AUDIT] %s" % ("✅ 全部の行が線の内" if ok else "🔴 線を越えた行がある"))
    return ok


def selftest(reg):
    """陰性対照: 写しに決まりを破る行を足し、それぞれの行が 🔴 になるか（5 種）"""
    tmp = tempfile.mkdtemp(prefix="xgear_net_audit_")
    try:
        cases = [
            ("n3_move_reads_input", "XGearCCMovement.cpp", "\nstatic void _T1(APlayerController* PC) { PC->IsInputKeyDown(EKeys::W); }\n"),
            ("n3_move_random", "XGearCCMovement.cpp", "\nstatic float _T2() { return FMath::FRand(); }\n"),
            ("n3_move_cvar_reads", "XGearCCMovement.cpp", "\nstatic int32 GCCNetTestKnob = 1;\n"),   # 監査 β P3b B-2: GXGearCC で始まらない名前の cvar の変数
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T45(UWorld* W) { AXGearCCGameState::Get(W)->MoveKind = 1; }\n"),   # 🔴 tune9 段 1（監査 s1 L4）: 関数の返りから GameState の走行の型を手元のファイルが書く
            ("n14_move_role_gate", "XGearCCMovement.cpp", "\nstatic bool _T44(const UXGearCCMovement* M) { return M->NetMode == UXGearCCMovement::ECCNetMode::Local; }\n"),   # 🔴 tune9 段 1: 刻みの関数に網の役の枝を足す
            ("n12_rpc_unregistered", "XGearCCPawn.h", "\n	UFUNCTION(Server, Unreliable) void ServerCheatSetScore(int32 V);\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T7(AXGearCCPawn* P) { P->Move->bStun = false; }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T8(AXGearCCWall* W) { W->Mask = 31; }\n"),
            ("n10_team_only_actor", "XGearCCTeamState.cpp", "\nvoid _T9(AXGearCCTeamState* T) { T->bAlwaysRelevant = true; }\n"),
            ("n10_team_only_leak", "XGearCCPawn.cpp", "\nvoid _T4() { DOREPLIFETIME(AXGearCCPawn, bIsDecoy); }\n"),
            ("n10_team_only_leak", "XGearCCPawn.cpp", "\nvoid _T10() { DOREPLIFETIME(AXGearCCPawn, HP); }\n"),   # 🔴 docs/78 §5i-3: HP を全員へ戻したら名指しする
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T11(AXGearCCTeamState* T) { T->AllyHP.Reset(); }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T5(AXGearCCPawn* P) { P->HP = 9999.f; }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T12(AXGearCCPawn* P) { P->CCStats.Damage++; }\n"),   # 🔴 監査 段 6 C-9: 後置
            ("n1_server_only_writes", "XGearCCPawn.cpp", "\nstatic void _T13() { FString NameTag; NameTag = TEXT(\"x\"); }\n"),   # 素の書き込み
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T14(AXGearCCGameState* G) { G->PreEndTime = 0.f; }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T15(AXGearCCGameState* G) { G->ScoreHistA[0] = 1; }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T16(AXGearCCGameState* G) { G->FinalRows.Reset(); }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T17(AXGearCCGameState* G) { G->TabRows.Reset(); }\n"),   # 🔴 §5k-3
            ("n10_team_only_leak", "XGearCCPawn.cpp", "\nvoid _T18() { DOREPLIFETIME(AXGearCCGameState, AllyTabRows); }\n"),   # 味方の全部の欄を全員へ
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T35(AXGearCCTeamState* K) { K->KillCallN = 0; }\n"),   # 🔴 tune4: チームの撃破の知らせを手元が書く
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T36(AXGearCCTeamState* K) { ++K->KillCallSeq; }\n"),   # 🔴 tune4: 前置きの ++
            ("n1_server_only_writes", "XGearCCTeamState.h", "\ninline void _T37(AXGearCCTeamState* K) { K->KillCallOn ^= 1; }\n"),   # 🔴 tune4 監査 e 軽-e1: ヘッダの中の書き込み・^=
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T38(AXGearCCTeamState* K) { K->KillCallSeq |= 1; }\n"),   # 🔴 tune4 監査 e 軽-e1: 複合の代入
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T39(AXGearCCPawn* P) { ++P->MisfireN; }\n"),   # 🔴 tune4 監査 f L-3: 分身を割った数を手元が書く（前置きの ++）
            ("n1_server_only_writes", "XGearCCSoundRole.cpp", "\nstatic void _T40(AXGearCCPawn* P) { P->MisfireNextT = 0.f; }\n"),   # 🔴 tune4 監査 f L-3: 次の時刻を手元が書く
            ("n1_server_only_writes", "XGearCCPawn.cpp", "\nvoid AXGearCCPawn::_T41() { MisfireN = 3; }\n"),   # 🔴 tune4 監査 g 軽-g3: 機体の関数の中の素の書き込み
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T19(AXGearCCGameState* G) { G->KillFeed.Reset(); }\n"),   # 🔴 段 6 ③
            ("n10_team_only_leak", "XGearCCPawn.cpp", "\nvoid _T20() { DOREPLIFETIME(AXGearCCGameState, Spotted); }\n"),   # 見えている敵を全員へ
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T21(AXGearCCPawn* P) { P->HitFrom.Serial = 0; }\n"),
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T42(AXGearCCPawn* P) { P->DetSerial = 7; }\n"),   # 🔴 C-381（監査 f1 L-f6）: 同じ種の番号を手元のファイルが書く
            ("n10_color_in_rules", "XGearCCRules.cpp", "\nstatic bool _T43() { return XGearCCCfg::TeamIsBlue(0, 0); }\n"),   # 🔴 docs/100 §7.1: 規則が色の決めを読む
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T22(AXGearCCPawn* P) { P->RoleIdx = 4; }\n"),   # 🔴 監査 段 6 b: ロールの書き手
            ("n2_gm_reads", "XGearCCGameState.cpp", "\nstatic void _T6(UWorld* W) { auto* G = Cast<AXGearCCGameMode>(W->GetAuthGameMode()); (void)G; }\n"),
            # 🔴 段 5（N-6・N-17）: bot の公平
            ("n17_brain_knows_pawn", "XGearCCBotBrain.cpp", "\n#include \"XGearCCPawn.h\"\n"),
            ("n17_bot_clock_random", "XGearCCBotBrain.cpp", "\nstatic double _T23() { return FPlatformTime::Seconds(); }\n"),
            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\nstatic float _T24(const AXGearCCPawn* Foe) { return Foe->Sk.EN; }\n"),   # 印の外で敵を読む
            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\t\tF.HPKnown = Foe->Sk.EN;\n", "\t\tFFoe F;\n"),   # 印の中で、許可表に無い欄（敵の EN）を読む
            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\t\tif (Foe->bIsDecoy) { continue; }\n", "\t\tFFoe F;\n"),   # 印の中で、分身の真偽を陰性対照の印なしで読む
            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\t\tif (Foe->bIsDecoy) { continue; }   // [BOT-EYE-NEG]\n", "\t\tFFoe F;\n"),   # 🔴 監査 段 5 a: 印だけ付けて条件が無い
            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\t\tF.HPKnown = Foe->HP;\n", "\t\tFFoe F;\n"),   # 🔴 監査 段 5 a B-3: 敵の HP を機体から読む
            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\t\tF.bMarked = C.Rules->InCoreOf(Foe);\n", "\t\tFFoe F;\n"),   # 🔴 監査 段 5 a の抜け道 1: 敵を許可表に無い関数へ渡す
            ("n17_brain_knows_pawn", "XGearCCBotBrain.cpp", "\n#include \"XGearCCExt.h\"\n"),   # 🔴 監査 段 5 a の抜け道 6: 禁じる名前の表に無いヘッダ
            ("n17_decoy_read_untagged", "XGearCCBots.cpp", "\nstatic bool _T25(const AXGearCCPawn* P) { return P->bIsDecoy; }\n"),
            ("n6_bot_outside_server", "XGearCCHUD.cpp", "\nstatic void _T26(UObject* O) { NewObject<UXGearCCBots>(O); }\n"),
        ]
        base_rows, _ = audit(SRC, reg)
        base = {r["key"]: r["n"] for r in base_rows}
        allok = True
        for ci, case in enumerate(cases):
            key, fname, inject = case[0], case[1], case[2]
            after = case[3] if len(case) > 3 else None   # 🔴 段 5: 錨の後ろへ差し込む例（印の中の読み）
            d = os.path.join(tmp, "%02d_%s" % (ci, key))   # 同じ鍵の例が 2 つ在ってよい（段 4 波 1）
            shutil.copytree(SRC, d, ignore=lambda _d, names: [n for n in names if not n.startswith("XGearCC")])
            if after is None:
                with io.open(os.path.join(d, fname), "a", encoding="utf-8") as fh:
                    fh.write(inject)
            else:
                txt = io.open(os.path.join(d, fname), encoding="utf-8").read().replace("\r\n", "\n")
                if txt.count(after) != 1:
                    print("  🔴 陰性対照 %s: 錨が %d 個（%s）" % (key, txt.count(after), after.strip()))
                    allok = False
                    continue
                io.open(os.path.join(d, fname), "w", encoding="utf-8", newline="\n").write(txt.replace(after, after + inject))
            rows, _i = audit(d, reg)
            r = next(x for x in rows if x["key"] == key)
            hit = (not r["ok"]) and r["n"] == base[key] + 1
            allok = allok and hit
            print("  %s 陰性対照 %-26s: %d → %d（%s）" % ("✅" if hit else "🔴", key, base[key], r["n"], "名指しした" if hit else "見逃した"))
        # 🔴 tune4 監査 g 軽-g3: 台帳の文字の化けの陰性対照（読んだ台帳の写しの型に後退の字を 1 つ足す）
        import copy
        reg2 = copy.deepcopy(reg)
        reg2["server_only_writes"][0]["pattern"] += chr(8)
        rows, _i = audit(SRC, reg2)
        r = next(x for x in rows if x["key"] == "n12_registry_garbled")
        hit = (not r["ok"]) and r["n"] == base["n12_registry_garbled"] + 1
        allok = allok and hit
        print("  %s 陰性対照 %-26s: %d → %d（%s）" % ("✅" if hit else "🔴", "n12_registry_garbled", base["n12_registry_garbled"], r["n"], "名指しした" if hit else "見逃した"))
        print("[NET-AUDIT] 陰性対照 %s" % (("✅ %d / %d を名指しした" % (len(cases) + 1, len(cases) + 1)) if allok else "🔴 見逃しがある = 道具を信じない"))
        return allok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    reg = json.load(io.open(REG, encoding="utf-8"))
    rows, info = audit(a.src, reg)
    ok = show(rows, info, os.path.relpath(a.src, REPO).replace(os.sep, "/"))
    if a.json:
        json.dump({"rows": rows, "info": info}, io.open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.selftest:
        ok = selftest(reg) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
