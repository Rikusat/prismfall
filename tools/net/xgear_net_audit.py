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
import functools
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


@functools.lru_cache(maxsize=None)
def _hits(pat, text):
    # 行ごとの照らしで当たった行の番号。同じ型・同じ中身は 1 回だけ見る（自己試験 = 例ごとに変わるファイルは 1 つだけ）
    if not re.search(pat, text, re.M):   # 速さだけ: 全文（^ と $ は行ごと）で当たらない = どの行も当たらない
        return ()
    return tuple(i for i, l in enumerate(text.split("\n"), 1) if re.search(pat, l))


@functools.lru_cache(maxsize=None)
def strip_comments(s):
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    return "\n".join(l.split("//")[0] if "//" in l and "://" not in l.split("//")[0][-1:] else l for l in s.split("\n"))


def load(src):
    out = {}
    for f in sorted(os.listdir(src)):
        if f.startswith("XGearCC") and f.endswith((".h", ".cpp")):
            out[f] = strip_comments(io.open(os.path.join(src, f), encoding="utf-8", errors="replace").read())
    return out


# 🔴 RI1 段 5a C: V の道 RdmUseV( の呼び手（ファイルごとの数）= 定義 + 運動の留めを読む所 / 宣言 / 規則の台本 / bot の回す役の 1 行
RD_USEV = {"XGearCCRedeem.cpp": 4, "XGearCCTestRi.cpp": 10, "XGearCCRules.h": 1}   # 🔴 2026-12-29（Rb 2026-12-28 23:27 = 敵も踏める加速パネル）: TestRi 9 → 10 = 台本 82 の「買って V で置く」のラムダ 1 行（出荷の版では空のファイル）   # 🔴 段 5b A-5: TestRi 8 → 9 = 台本 81 の「透明の間の V = 理由 12」の 1 行  #   # Redeem 4 = 定義 + 運動の留めを読む所 + bot の回す役 + 開発の版のリグの動詞 use（確認部屋の台本・#if !UE_BUILD_SHIPPING の中）
# 🔴 Rb 2026-12-28 23:27: 敵も踏める加速パネルの口 PanelAll( = 定義 / 宣言 / 置く 2 か所 + 分身の写しの門 / 規則の台本 82。手元の見え・運動・HUD は 0（配られた FoePct だけを読む）
PAN_ALL = {"XGearCCCfg.cpp": 1, "XGearCCCfg.h": 1, "XGearCCSkills.cpp": 4, "XGearCCTestRi.cpp": 1}
# 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 L）: ノイズの中で手元が止める読み手 = 口 XGearCCJam::（Local・Seen・Marks・SetLocal）を呼ぶ所（ファイルごとの数）。
#    減った = 止めていた読み手が口を通らなくなった / 増えた = 新しい読み手（一覧に足して、止める物が決まりの内かを見てから）。規則・bot・運動のファイルは 0
RD_JAM = {"XGearCCCombatView.cpp": 2, "XGearCCCombatView6.cpp": 3, "XGearCCHUD.cpp": 5, "XGearCCHUDLook.cpp": 9,   # 🔴 段 5b A-4: HUD 4 → 5 = ノイズの中で F を押した時の合図の枝 / HUDLook 8 → 9 = 衛星攻撃の枠の「NO SIGNAL」（どちらも手元の見えだけ・止める側）
          "XGearCCPawn.cpp": 1, "XGearCCSoundRole.cpp": 1, "XGearCCVfx.cpp": 1}   # HUD 3 → 4 = 衛星攻撃の枠（ノイズの中は「対象なし」と言わない・監査 1 巡目 後で 1）
#    味方だけの器の「見えている敵・印」を口を通さずに直に読む所（ファイルごとの数）= 規則・bot の目・器そのもの・台本だけ（手元の見えのファイルは 0 = 全部 口を通る）
RD_SPOT = {"XGearCCBotEye.cpp": 1, "XGearCCRules.cpp": 3, "XGearCCSkills.cpp": 1, "XGearCCTeamState.cpp": 1, "XGearCCTestRi.cpp": 1}
RD_MARK = {"XGearCCPawn.cpp": 2, "XGearCCRules.cpp": 2, "XGearCCSkills.cpp": 3, "XGearCCTeamState.cpp": 1, "XGearCCTestRi.cpp": 2}
# 🔴 RI1 段 5a（§16.19 K）: 置く物の区画（種類 9 ノイズビーコン・10 監視センサー）。センサーが映す道の呼び手 / 置く道の呼び手（ファイルごとの数）
RD_SEES = {"XGearCCRedeem.cpp": 1, "XGearCCRules.cpp": 1, "XGearCCRules.h": 1, "XGearCCTestRi.cpp": 4}
RD_PLACE = {"XGearCCRedeem.cpp": 2, "XGearCCRules.h": 1, "XGearCCSkillsRi.cpp": 1}


def count(files, names, pat):
    n, where = 0, []
    for f in names:
        for i in _hits(pat, files.get(f, "")):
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
    mv = ["XGearCCMovement.cpp", "XGearCCStake.cpp", "XGearCCStake.h"]   # 🔴 RI1 段 2・段 2b（設計の監査 a N-3）: 場の床の上に居るかの判定は運動の刻みが呼ぶ = 運動の一覧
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
            for i in _hits(ent["pattern"], s):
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
    # ---- 🔴 RI1 段 2（DESIGN_ri1.md §14.9・§14.14 a〜c）: 技 3 つ（xgear.CCRi）の網の行
    def body_of(text, sig_re):   # 関数・構造体の本体（最初の { から対の } まで）
        m = re.search(sig_re, text)
        if not m:
            return ""
        i = text.find("{", m.end())
        d = 0
        for j in range(max(i, 0), len(text)):
            if text[j] == "{":
                d += 1
            elif text[j] == "}":
                d -= 1
                if d == 0:
                    return text[i:j + 1]
        return ""

    def struct_ranges(text):   # （名前・始めの行・終わりの行）= 前方の宣言（; で終わる）は除く
        out = []
        for m in re.finditer(r"\b(?:struct|class)\s+(?:\w+_API\s+)?(\w+)[^;{]*\{", text):
            i = m.end() - 1
            d = 0
            for j in range(i, len(text)):
                if text[j] == "{":
                    d += 1
                elif text[j] == "}":
                    d -= 1
                    if d == 0:
                        out.append((m.group(1), text.count("\n", 0, i) + 1, text.count("\n", 0, j) + 1))
                        break
        return out
    n, w = count(F, mv + ["XGearCCMovement.h", "XGearCCStake.h"], r"\bG(XGear)?CCRi\w*\b|\bRiOf\s*\(|\bRuleRi\b|\bBitsRi\b")
    row("n3_ri_move_reads", "N-3", n, w, "運動のファイル（杭の判定を含む）が技の口（xgear.CCRi・RuleRi）を読む所")
    # 杭の減速の運動の状態 2 欄（監査 b N-4）= 状態の一覧・NetState・NetOwn・写し 3 か所・CCApplyNet・照合
    bad = []
    mm = re.search(r"#define\s+XGEAR_CC_MOVE_FIELDS\(X\)((?:[^\n]*\\\n)*[^\n]*)", F.get("XGearCCMovement.h", ""))
    macro = mm.group(1) if mm else ""
    net_h = F.get("XGearCCNet.h", "")
    st_state, st_own = body_of(net_h, r"struct\s+FXGearCCNetState\b"), body_of(net_h, r"struct\s+FXGearCCNetOwn\b")
    pawn_c, mv_c = F.get("XGearCCPawn.cpp", ""), F.get("XGearCCMovement.cpp", "")
    apply_b, recon_b = body_of(mv_c, r"void\s+CCApplyNet\s*\("), body_of(mv_c, r"bool\s+UXGearCCMovement::Reconcile\s*\(")
    for N in ("StakeSlowClk", "StakeSlowPct"):
        cmp_re = (r"Mine\.%s\s*-\s*S\.%s\b|S\.%s\s*-\s*Mine\.%s\b" % (N, N, N, N)) if N.endswith("Clk") else (r"Mine\.%s\s*==\s*(?:int32\(\s*)?S\.%s\b|S\.%s\)?\s*==\s*Mine\.%s\b" % (N, N, N, N))
        for nm, hit in (("状態の一覧 XGEAR_CC_MOVE_FIELDS", re.search(r"X\(\s*\w+\s*,\s*%s\s*\)" % N, macro)),
                        ("NetState の並び", re.search(r"UPROPERTY\([^)]*\)[^;\n]*\b%s\b" % N, st_state)),
                        ("NetOwn の並び", re.search(r"UPROPERTY\([^)]*\)[^;\n]*\b%s\b" % N, st_own)),
                        ("写し NetOwn → NetState", re.search(r"\bNetState\.%s\s*=\s*NetOwn\.%s\b" % (N, N), pawn_c)),
                        ("写し 運動 → NetState", re.search(r"\bNetState\.%s\s*=[^;]*\bMove->%s\b" % (N, N), pawn_c)),
                        ("写し NetState → NetOwn", re.search(r"\bNetOwn\.%s\s*=\s*NetState\.%s\b" % (N, N), pawn_c)),
                        ("CCApplyNet", re.search(r"\bB\.%s\s*=[^;]*\bS\.%s\b" % (N, N), apply_b)),
                        ("照合 Reconcile の比べ", re.search(cmp_re, recon_b))):
            if not hit:
                bad.append("%s が %s に無い" % (N, nm))
    if len(re.findall(r"\bbStakeSame\b", recon_b)) < 2:
        bad.append("照合の結果（bStakeSame）が踏み直しの決めに入っていない")
    rows.append({"key": "n4_ri_stake_state", "rule": "N-4", "n": len(bad), "limit": 0, "ok": not bad, "what": "杭の減速の運動の状態 2 欄が 8 か所（状態の一覧・NetState・NetOwn・写し 3・CCApplyNet・照合）にそろっている", "where": bad[:6]})
    # 持ち主だけの欄（N-10）: オーバードライブ・ロック・自分の場の終わりは NetSkill の中・杭の減速は NetOwn / NetState の中だけ（NetSkill・NetOwn = COND_OwnerOnly・NetState = 配らない）
    bad = []
    own_at = {"OdUntil": ("FXGearCCNetSkill",), "HeatUntil": ("FXGearCCNetSkill",), "QLock": ("FXGearCCNetSkill",), "SlowOwnEnd": ("FXGearCCNetSkill",),
              "StakeSlowClk": ("FXGearCCNetOwn", "FXGearCCNetState"), "StakeSlowPct": ("FXGearCCNetOwn", "FXGearCCNetState")}
    own_ok = 0
    for f in sorted(x for x in F if x.endswith(".h")):
        rng = None
        for i, l in enumerate(F[f].split("\n"), 1):
            m = re.search(r"UPROPERTY\([^)]*\)[^;]*\b(OdUntil|HeatUntil|QLock|SlowOwnEnd|StakeSlowClk|StakeSlowPct)\b", l)
            if not m:
                continue
            rng = rng if rng is not None else struct_ranges(F[f])
            inner = [r_ for r_ in rng if r_[1] <= i <= r_[2]]
            inner = min(inner, key=lambda r_: r_[2] - r_[1])[0] if inner else "（構造体の外）"
            if not (f == "XGearCCNet.h" and inner in own_at[m.group(1)]):
                bad.append("%s:%d（%s が %s の中 = 持ち主だけの器の外）" % (f, i, m.group(1), inner))
            else:
                own_ok += 1
    if own_ok != 8:   # 証人（空振りの合格を防ぐ）= NetSkill の 4 欄 + NetOwn・NetState の 2 欄ずつ
        bad.append("持ち主だけの器の中に見つけた宣言が %d 個（8 のはず = 見張りが空振りしている）" % own_ok)
    for nm in ("NetSkill", "NetOwn"):
        if not re.search(r"DOREPLIFETIME_CONDITION\(\s*AXGearCCPawn\s*,\s*%s\s*,\s*COND_OwnerOnly\s*\)" % nm, pawn_c):
            bad.append("XGearCCPawn.cpp: %s が持ち主だけ（COND_OwnerOnly）で配られていない" % nm)
    if "AXGearCCPawn::NetState" in reps:
        bad.append("NetState が配られている（配らない器）")
    rows.append({"key": "n10_ri_owner_only", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "オーバードライブの終わり・ロックの相手・自分の場の終わり・杭の減速が持ち主だけの器の中にしか無い", "where": bad[:6]})
    # 回復の弾（N-7）: 回復は規則の Heal の 1 か所（飛んでいる弾の一覧の中）・規則も手元も HP を直に書かない
    bad = []
    sri = F.get("XGearCCSkillsRi.cpp", "")
    calls = [i for i, l in enumerate(sri.split("\n"), 1) if re.search(r"(?<![\w:>.])Heal\s*\(", l)]
    if len(calls) != 1:
        bad.append("XGearCCSkillsRi.cpp: 回復の呼び出し Heal( が %d か所 %s（1 か所のはず）" % (len(calls), calls[:4]))
    elif not re.search(r"(?<![\w:>.])Heal\s*\(", body_of(sri, r"void\s+UXGearCCRules::TickHealShots\s*\(")):
        bad.append("XGearCCSkillsRi.cpp: 回復が飛んでいる弾の一覧（TickHealShots）の外")
    _n, _w = count(F, ["XGearCCSkillsRi.cpp"], r"(->|\.)HP\s*(=[^=]|\+=|-=)")
    bad += ["%s（規則が HP を直に書く = Heal を通らない）" % x for x in _w]
    _n, _w = count(F, sorted(f for f in F if f.startswith(("XGearCCCombatView", "XGearCCHUD", "XGearCCSound", "XGearCCVfx", "XGearCCFx2"))), r"(->|\.)HP\s*(=[^=]|\+=|-=)|(?<![\w:])Heal\s*\(")
    bad += ["%s（手元が HP を書く・回復を呼ぶ）" % x for x in _w]
    rows.append({"key": "n7_ri_heal_shot", "rule": "N-7", "n": len(bad), "limit": 0, "ok": not bad, "what": "回復の弾の回復が規則の Heal の 1 か所だけ・手元に HP を書く行が無い", "where": bad[:6]})
    # 分身への写しと比べ（監査 c N-10）: 杭の減速の残り・回復の弾の 5 欄・広げた StatusBits
    bad = []
    sk_c = F.get("XGearCCSkills.cpp", "")
    sd, cd = body_of(sk_c, r"AXGearCCPawn\s*\*\s*UXGearCCRules::SpawnDecoy\s*\("), body_of(sk_c, r"void\s+UXGearCCRules::CompareDecoyRep\s*\(")
    if not sd or not cd:
        bad.append("SpawnDecoy か CompareDecoyRep が見つからない")
    HEAL5 = ("HealTo", "HealT0", "HealDur", "HealSeq", "HealHitSeq")
    for nm, pat in [("StatusBits", r"\bD->StatusBits\s*=\s*Of->StatusBits\b"),
                    ("StakeSlowClk", r"\bD->Move->StakeSlowClk\s*=[^;]*\bOf->Move->StakeSlowClk\b"),
                    ("StakeSlowPct", r"\bD->Move->StakeSlowPct\s*=\s*Of->Move->StakeSlowPct\b")] + [(N, r"\bD->%s\s*=\s*Of->%s\b" % (N, N)) for N in HEAL5]:
        if sd and not re.search(pat, sd):
            bad.append("SpawnDecoy が %s を写していない" % nm)
    if cd and "GetLifetimeReplicatedProps" not in cd:
        bad.append("CompareDecoyRep が複製の欄を全部まわしていない（選んだ欄だけ）")
    for N in HEAL5:
        if cd and re.search(r"\b%s\b" % N, cd):
            bad.append("CompareDecoyRep が %s を名指しで扱う（比べから除いている恐れ）" % N)
        if reps.get("AXGearCCPawn::%s" % N, {}).get("cond") != "ALL":
            bad.append("AXGearCCPawn::%s が全員へ配られていない（比べの名札の欄に出ない）" % N)
    rows.append({"key": "n10_ri_decoy_copy", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "分身へ杭の減速の残り・回復の弾の 5 欄・StatusBits を写し、比べが 5 欄を名札の欄で比べる", "where": bad[:6]})
    n, w = count(F, sorted(f for f in F if f.startswith("XGearCCBot")), r"\bQLock\b|\bRiHealShots\b|\bFXGearCCRiHealShot\b|\bStakeBurstAt\b|\bStakeDmgPend\b|\bStakeDmgFrom\b|\bStakeMsgAt\b")
    row("n17_ri_bot_reads", "N-17", n, w, "bot の頭と目が、サーバーだけの技の欄（ロックの相手・飛んでいる弾・150 の控え・毎秒 40 のまとめ）を読む所")
    # 🔴 RI1 段 3（DESIGN_ri1.md §16.9）: エナジーシールド。量はサーバーだけ（ShieldL）・配る先 = 持ち主（NetSkill の中）・味方（器の FXGearCCTeamHP の中）・当てた本人（ClientFoeHP の詰めた値）
    bad = []
    sh_at = {"Shield": ("FXGearCCNetSkill",), "ShieldBreakSeq": ("FXGearCCNetSkill",), "Sh": ("FXGearCCTeamHP",), "TargetSh": ("FXGearCCMark",)}   # 🔴 RI1 段 4 の頭（Rb 2026-12-25）: スキャンの印のシールド = 味方だけの器の印の中
    sh_ok = 0
    sh_lines = {f: F[f].split("\n") for f in F if f.endswith(".h")}
    for f in sorted(x for x in F if x.endswith(".h")):
        rng = None
        for i, l in enumerate(F[f].split("\n"), 1):
            m = re.search(r"UPROPERTY\([^)]*\)[^;]*\b(Shield\w*|Sh|\w+Sh)\b\s*(=|;|\[)", l)
            if not m and i >= 2 and re.match(r"\s*UPROPERTY\([^)]*\)\s*(//.*)?$", sh_lines[f][i - 2]):   # 監査 1 巡目 気づき 4: UPROPERTY が前の行に在る宣言も見る
                m = re.search(r"^[^;/]*\b(Shield\w*|Sh|\w+Sh)\b\s*(=|;|\[)", l)
            if not m:
                continue
            rng = rng if rng is not None else struct_ranges(F[f])
            inner = [r_ for r_ in rng if r_[1] <= i <= r_[2]]
            inner = min(inner, key=lambda r_: r_[2] - r_[1])[0] if inner else "（構造体の外）"
            if inner in sh_at.get(m.group(1), ()):
                sh_ok += 1
            else:
                bad.append("%s:%d（%s が %s の中 = 持ち主だけ・味方だけの器の外）" % (f, i, m.group(1), inner))
    if sh_ok != 4:   # 証人 = NetSkill の 2 欄 + 器の 1 欄 + 器の印の 1 欄（RI1 段 4 の頭）
        bad.append("器の中に見つけたシールドの宣言が %d 個（4 のはず = 見張りが空振りしている）" % sh_ok)
    for nm in reps:
        if re.search(r"::Shield", nm):
            bad.append("%s が複製の一覧に在る（シールドの量は機体の欄で配らない）" % nm)
    sf = F.get("XGearCCSkills.cpp", "")
    m = re.search(r"void UXGearCCRules::SendFoeHP\([^)]*\)\s*\{\s*\n([^\n]*)\n", sf)
    if not (m and "Target->bIsDecoy" in m.group(1) and "From->Team == Target->Team" in m.group(1) and "return" in m.group(1)):
        bad.append("SendFoeHP の頭が、分身・味方で返っていない（当てた本人への送りが分身の見分けになる）")
    if not re.search(r"if \(\(RRi & 8\) != 0\)\s*\{[^}]*Pk \|= \(Sl\.SentSh << 16\)", sf):
        bad.append("SendFoeHP の詰めた値のシールドのビットが、口の 8 の枝の外に在る（口が切の時に前と違う値を送る）")
    ts = F.get("XGearCCTeamState.cpp", "")
    m = re.search(r"const bool bWantSh = ([^;]*);", ts)
    if not (m and re.fullmatch(r"\(MarkShMode == 2\) \|\| \(MarkShMode == 1 && \(MarkHpMode == 1 \|\| MarkHpMode == 2\) && Now < M\.HpEndTime\)", m.group(1).strip())):
        bad.append("印のシールドを載せる門（bWantSh）が「スキャンの印（HpEndTime の内）だけ」の形でない = %s" % (m.group(1).strip()[:90] if m else "式が無い"))
    if not re.search(r"\(bWantSh && M\.Target && !M\.Target->bDead\)[^;]*ShieldSum\(\)[^;]*: int16\(-1\);", ts):
        bad.append("印のシールドの値が、門（bWantSh）の外で −1 に戻っていない")
    if len(re.findall(r"\bTargetSh\s*(?:=[^=]|\+=|-=|\*=|\+\+|--)", "\n".join(F[f_] for f_ in F if f_.endswith(".cpp")))) != 1:
        bad.append("TargetSh へ書く所が 1 つでない（XGearCCTeamState.cpp の ServerSetHP だけのはず）")
    sk_ = F.get("XGearCCSkills.cpp", "")
    if not re.search(r"int32 UXGearCCRules::MarkShModeNow\(\) const \{ return \(\(RRi & 8\) != 0 && GXGearCCMarkSh != 0\) \? \(\(GXGearCCMarkShBug != 0\) \? 2 : 1\) : 0; \}", sk_):
        bad.append("印のシールドの載せ方（MarkShModeNow）が、口の 8 と xgear.CCMarkSh の門の形でない（口が切の時に −1 のままにならない恐れ）")
    if not re.search(r"#if UE_BUILD_SHIPPING\s*\nstatic const int32 GXGearCCMarkShBug = 0;", sk_):
        bad.append("漏らす口 xgear.CCMarkShBug が、出荷の版で定数 0 になっていない")
    rows.append({"key": "n10_ri_shield", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "エナジーシールドの量が、持ち主だけの器（NetSkill）・味方だけの器（AllyHP）・当てた本人への口の中にしか無い・分身には送らない", "where": bad[:6]})
    # 🔴 監査 2 巡目 h の 1・3: サーバーの量の読み手（ShieldL・ShieldSum(）と、当てた本人への口の呼び手の数に歯止め。増えたら、増えた所が全員向けの欄へ詰めていないかを監査役が読んでから数を上げる
    sh_rd = {"XGearCCRules.cpp": 12, "XGearCCSkills.cpp": 2, "XGearCCGameMode.cpp": 3, "XGearCCTestRi.cpp": 56, "XGearCCPawn.h": 2, "XGearCCTeamState.cpp": 1, "XGearCCRedeem.cpp": 3}   # 🔴 2026-12-26（RI1 段 4b）: TestRi 38 → 56 = 台本 80 のポーチの 3 手（シールドを削って条件を作る・サーバーの中の読みだけ）   # 🔴 2026-12-25 夜（RI1 段 4 の C）: Redeem 3 = コンデンサの条件（持ち主のシールド ≤ 線・結果は持ち主の欄だけ）+ 記録 2 行 / TestRi +19 = 台本 80（記録と比べ）  ｜ 前の注:   # 🔴 2026-12-25 夕（RI1 段 4 の頭）: TeamState +1 = スキャンの印のシールドを書く式（味方だけの器・HpEndTime の内）/ GameMode +1 = リグ mark: の記録 / TestRi +3 = 台本 79   # 2026-12-25 の数（規則 = 足す・引く・Kill・漏らす口 / Skills = SendFoeHP・器 / GameMode = リグ / TestRi = 台本 78 / Pawn.h = 宣言）
    bad = []
    seen_rd = 0
    for f in sorted(F):
        n_, w_ = count(F, [f], r"\bShieldL\b|\bShieldSum\(")
        seen_rd += n_
        if n_ > sh_rd.get(f, 0):
            bad.append("%s: サーバーの量の読み手 %d 行（線 %d）= %s" % (f, n_, sh_rd.get(f, 0), "・".join(x.split(":")[1] for x in w_[:8])))
    if seen_rd < 20:
        bad.append("サーバーの量の読み手が全部で %d 行（20 以上のはず = 見張りが空振りしている）" % seen_rd)
    n_, w_ = count(F, sorted(f for f in F if f.endswith(".cpp")), r"\bClientFoeHP\(")
    if n_ != 2:
        bad.append("ClientFoeHP( の呼び手が %d 行（2 のはず = SendFoeHP と、開発の版だけの漏らす口）= %s" % (n_, "・".join(w_[:6])))
    rows.append({"key": "n10_ri_shield_readers", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "エナジーシールドのサーバーの量の読み手がファイルごとの線の内・当てた本人への口の呼び手が 2 つ", "where": bad[:6]})
    # 🔴 RI1 段 4 の頭・網の監査 1 巡目（道具の抜け 1〜5）: 印のシールドの門の「入力」の見張り。門の式（bWantSh）は HpEndTime を読む = HpEndTime を立てる呼び手が増えると、HP とシールドの両方が黙って広がる
    #   数を上げる時 = 増えた呼び手が「スキャンと同じ扱いでよいか」を監査役が読んでから
    bad = []
    mk_true = {"XGearCCSkills.cpp": 2, "XGearCCRules.cpp": 8, "XGearCCTestRi.cpp": 1}   # 2026-12-25 夜の数: 製品 1（スキャン = Skills）+ 規則の台本（18 = Skills 1 / 31・38・45・46 = Rules 8 / 79 = TestRi 1）。RigMark は引数を渡すだけ
    for f in sorted(F):
        n_ = len(re.findall(r"\bMarkFor\([^;]*,\s*true\)", F[f]))
        if n_ != mk_true.get(f, 0):
            bad.append("%s: MarkFor(…, true) = HP を載せてよい印の呼び手が %d 個（決めた数 %d）" % (f, n_, mk_true.get(f, 0)))
    n_ = sum(len(re.findall(r"\bServerMark\([^;]*,\s*true\)", F[f])) for f in F)
    if n_ != 0:
        bad.append("ServerMark(…, true) を直に呼ぶ所が %d 個（0 のはず = HP を載せてよい印は MarkFor の道だけ）" % n_)
    he = {f: len(re.findall(r"\bHpEndTime\s*(?:=[^=]|\+=|-=|\*=|\+\+|--)", F[f])) for f in F}
    he = {f: n for f, n in he.items() if n}
    if he != {"XGearCCTeamState.cpp": 2, "XGearCCTeamState.h": 1}:
        bad.append("HpEndTime へ書く所が決めた形でない（器の ServerMark の 2 つ + 宣言の初めの値だけのはず）= %s" % he)
    if not re.search(r"if \(It->bDead \|\| It->bIsDecoy \|\| It->Team == P->Team\) \{ continue; \}\s*\n[^\n]*\n\s*MarkFor\(P->Team, \*It, Skill::ScanSec, true\);", sk_):
        bad.append("スキャンの印の手前の「倒れた機体・影分身・味方を飛ばす」行が無い（分身に HP とシールドつきの印が付く = 見分けになる）")
    if sum(len(re.findall(r"->ServerSetHP\(", F[f])) for f in F) != 1 or "Ts->ServerSetHP(L, GXGearCCMarkHP, MarkShModeNow(), Now());" not in sk_:
        bad.append("ServerSetHP の呼び手が 1 つでないか、印のシールドの載せ方に MarkShModeNow() を渡していない")
    m = re.search(r"struct FXGearCCMark\s*\{(.*?)\n\};", F.get("XGearCCTeamState.h", ""), re.S)
    body = m.group(1) if m else ""
    flds = [(a_.strip(), c_) for a_, b_, c_ in re.findall(r"UPROPERTY\(([^)]*)\)\s*([^;=]+?)\s+(\w+)\s*(?:=[^;]*)?;", body)]
    if flds != [("", "Target"), ("", "EndTime"), ("NotReplicated", "HpEndTime"), ("", "TargetHP"), ("", "TargetSh")] or body.count(";") != 5:
        bad.append("FXGearCCMark の欄の一覧が決めた 5 つでない（Target・EndTime・HpEndTime〔複製しない〕・TargetHP・TargetSh）= %s・「;」%d 個" % (["%s%s" % (c_, "〔%s〕" % a_ if a_ else "") for a_, c_ in flds], body.count(";")))
    mk_rd = {"XGearCCHUD.cpp": 1, "XGearCCPawn.cpp": 2, "XGearCCTeamState.cpp": 3, "XGearCCTeamState.h": 2, "XGearCCTestRi.cpp": 6}   # 2026-12-25 夜の数: HUD = 頭上の段 / Pawn = 計器 [CC-SHV] の 2 行 / 器 = 書く式と読み口 / TestRi = 台本 79
    for f in sorted(F):
        n_, w_ = count(F, [f], r"\bMarkSh\(|\bTargetSh\b")
        if n_ > mk_rd.get(f, 0):
            bad.append("%s: 印のシールドの読み手（MarkSh(・TargetSh）が %d 行（線 %d）= %s" % (f, n_, mk_rd.get(f, 0), "・".join(x.split(":")[1] for x in w_[:8])))
    if not re.search(r"void UXGearCCRules::RigMark\([^)]*\)\s*\{\s*\n#if !UE_BUILD_SHIPPING\s*\n[^\n]*MarkFor\([^\n]*\n#endif\s*\n\}", sk_):
        bad.append("試しの口 RigMark の中身が、出荷の版の囲い（#if !UE_BUILD_SHIPPING）の中に無い")
    gm_ = F.get("XGearCCGameMode.cpp", "")
    i_ = gm_.find('What.StartsWith(TEXT("mark:"))')
    st_ = []
    for l_ in (gm_[:i_].split("\n") if i_ >= 0 else []):
        t_ = l_.strip()
        if t_.startswith("#if"):
            st_.append(t_)
        elif t_.startswith("#else") or t_.startswith("#elif"):
            if st_:
                st_[-1] = "ELSE " + st_[-1]
        elif t_.startswith("#endif"):
            if st_:
                st_.pop()
    if i_ < 0 or not any(x.startswith("#if !UE_BUILD_SHIPPING") for x in st_):
        bad.append("リグ mark: が、出荷の版の囲い（#if !UE_BUILD_SHIPPING）の中に無い（%s）" % ("行が無い" if i_ < 0 else "囲いの外"))
    rows.append({"key": "n10_ri_mark_gate", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "印の HP とシールドの門の入力: HP を載せてよい印（HpEndTime）を立てる呼び手の数・スキャンの分身飛ばし・載せ方の引数・印の欄の一覧・読み手の数・試しの口の囲い", "where": bad[:6]})
    # 🔴 RI1 段 4（DESIGN_ri1.md §16.17 F・K の F-11）: ストア。残高・ポーチ・回数の欄は持ち主だけの器（NetSkill）の中だけ・規則の控え（RdmS）と買う道（RdmBuy）に触るファイルの数・試しの行と口が出荷の版の囲いの中
    #   数を上げる時 = 増えた読み手が「持ち主のほかへ届く欄に詰めていないか」を監査役が読んでから
    bad = []
    rd_fld = {"XGearCCNet.h": 7, "XGearCCRedeem.cpp": 8, "XGearCCTestRi.cpp": 9,   # 🔴 段 5b A-2: TestRi 8 → 9 = 台本 80 の「生きている間の砂時計 = 理由 10 が持ち主の欄に届く」の 1 行
               "XGearCCCombatView10.cpp": 2,   # 🔴 2026-12-29（VFX の本作成・1 回目 d16）= 自分の機体（if (bOwn) の中）だけ: 構えの間にもう 1 つ買った事を「使った回数・使った品」で見分けて、弧を開き直す（見えだけ・どこへも書かない。bOwn の囲いは下の n10_x6_look が見る）
               "XGearCCPawn.cpp": 16, "XGearCCHUDLook.cpp": 2}   # Pawn 16 = 入力の枝 11（段 4b = 長押しの取り消しが「買えたの答えが同じ回りに届いたか」を RdmSeq で見る 1 行を足した）+ 証人の行 [CC-STORE-NET] 5（開発の版だけ・ほかの機体の欄が手元に届いていない事を数える = 画面に出さない）    # 2026-12-25 夜の数: 宣言 / 規則が写す RdmNet / 台本 80 の比べ / ビルド 3 = 手元の自機の入力の枝（TickRdmInput = 自分の NetSkill の回数と残高とポーチ）・HUD の口 16 の道（Me->NetSkill の残高とポーチ = 自機だけ）
    rd_fld2 = {"XGearCCHUDLook.cpp": 2, "XGearCCNet.h": 2, "XGearCCPawn.cpp": 5, "XGearCCRedeem.cpp": 4, "XGearCCTestRi.cpp": 16}   # 🔴 段 5c A: Redeem 2 → 4 = 秒読みの間に見せた後の欄を読み返して数える 1 行 + ストアの最初の回りが、見せた枠と置いた枠を比べる証人の 1 行（どちらもサーバーの記録だけ・どこへも書かない）   # 🔴 段 5a: Pawn 4 → 5 = 手元の自機が自分の RdmFx のビット 4（ノイズの中）を読む 1 行 / TestRi 13 → 16 = 台本 81 のビット 4 の比べ 3 行    # 🔴 2026-12-26（RI1 段 4b）: 枠の中身と砂時計の効果 = 宣言 / 規則が写す RdmNet / 台本 80 の比べ / 手元の自機の入力の枝（自分の NetSkill の枠）・HUD の口 16 の道（Me->NetSkill の枠と効果）
    rd_st = {"XGearCCPawn.h": 1, "XGearCCRedeem.cpp": 19, "XGearCCTestRi.cpp": 3,   # 🔴 段 5b A-5: TestRi 2 → 3 = 台本 81 がジャマーの控えを読む 1 行（透明の間の V）
              "XGearCCBotEye.cpp": 2}   # 🔴 段 5a C: Redeem 15 → 17 = 記録 M11（倒した機体の控えの数え 1 行）+ 記録 [CC-RDM-I] の読む 1 行 / BotEye 1 → 2 = bot の目の「自分」の写し（FillSelf の Me だけ = 残高・ポーチ・枠。陰性対照 _T5A1）   # 🔴 段 5a: Redeem 14 → 15 = ノイズのビットを留める 1 行 / BotEye 0 → 1 = bot の目が「自分」の控えの bJam を読む 1 行（ほかの機体の控えは読まない = 陰性対照 _T5A1）   # 🔴 段 5a: TestRi 1 → 2 = 台本 81 の読むだけの参照（const &）1 行    # 🔴 段 4b: Redeem 12 → 14 = 枠を置く RdmSlotsStep ほか  # 規則の控え RdmS
    rd_buy = {"XGearCCRedeem.cpp": 4, "XGearCCRules.h": 1, "XGearCCTestRi.cpp": 6}   # 🔴 2026-12-29: TestRi 5 → 6 = 台本 82 の同じ 1 行（PlacePan）   # 🔴 段 5a C: Redeem 3 → 4 = bot の回す役の口 BotStore（旗 0 = 枠・5 秒・残高・ポーチを通る・人の機体と分身は通さない）   # 🔴 段 5a: TestRi 4 → 5 = 台本 81 の買う道 BuyR    # 🔴 段 4b: TestRi 3 → 4 = 枠を通る買い方 BuyS  # 買う道（定義・長押しが満ちた所・試しの口 / 宣言 / 台本 80）
    for nm_, pat_, lim_ in (("持ち主だけの欄（RdmPouch・RdmSeq・…・NetSkill.Hash）", r"\bRdmPouch\b|\bRdmSeq\b|\bRdmLast\b|\bRdmDeny\b|\bRdmDenyWhy\b|\bRdmUseSeq\b|\bRdmUseItem\b|NetSkill\.Hash\b|\bN\.Hash\b", rd_fld),
                            ("段 4b の持ち主だけの欄（RdmSlots・RdmFx）", r"\bRdmSlots\b|\bRdmFx\b", rd_fld2),
                            ("規則の控え（RdmS）", r"\bRdmS\b", rd_st), ("買う道（RdmBuy(）", r"\bRdmBuy\(", rd_buy)):
        seen_ = 0
        for f in sorted(F):
            n_, w_ = count(F, [f], pat_)
            seen_ += n_
            if n_ > lim_.get(f, 0):
                bad.append("%s: %s に触る所が %d 行（線 %d）= %s" % (f, nm_, n_, lim_.get(f, 0), "・".join(x.split(":")[1] for x in w_[:8])))
        if seen_ < 3:
            bad.append("%s が全部で %d 行（見張りが空振りしている）" % (nm_, seen_))
    m = re.search(r"struct FXGearCCNetSkill\s*\{(.*?)\n\};", F.get("XGearCCNet.h", ""), re.S)
    ns_ = m.group(1) if m else ""
    for fld_ in ("int32 Hash", "uint32 RdmPouch", "uint8 RdmSeq", "uint8 RdmLast", "uint8 RdmDeny", "uint8 RdmDenyWhy", "uint8 RdmUseSeq", "uint8 RdmUseItem", "uint32 RdmSlots", "uint8 RdmFx"):
        if ("UPROPERTY() %s = 0;" % fld_) not in ns_:
            bad.append("ストアの欄 %s が、持ち主だけの器 FXGearCCNetSkill の中に無い" % fld_.split()[-1])
    if not re.search(r"DOREPLIFETIME_CONDITION\(AXGearCCPawn, NetSkill, COND_OwnerOnly\);", F.get("XGearCCPawn.cpp", "")):
        bad.append("機体の NetSkill が「持ち主だけ」（COND_OwnerOnly）で配られていない")

    def _guard(text, pos):   # pos の位置が #if !UE_BUILD_SHIPPING の囲いの中か（#else の側は外）
        st = []
        for l_ in text[:pos].split("\n"):
            x_ = l_.strip()
            if x_.startswith("#if"):
                st.append(x_)
            elif x_.startswith("#else") or x_.startswith("#elif"):
                if st:
                    st[-1] = "ELSE " + st[-1]
            elif x_.startswith("#endif"):
                if st:
                    st.pop()
        return any(x.startswith("#if !UE_BUILD_SHIPPING") for x in st)
    for cv_ in ("CCRdmIncomeK", "CCRdmStart", "CCRdmOff", "CCRdmP", "CCRdmBug", "CCRdmHash", "CCRdmGive", "CCRdmRigHold", "CCRdmRigDrop", "CCStorePouch", "CCStoreSlots", "CCStoreRigKeys", "CCStoreEmpty", "CCStoreFx"):
        hit_ = [(f, m_.start()) for f in sorted(F) for m_ in re.finditer(r'TEXT\("xgear\.%s"\)\s*,' % cv_, F[f])]
        if len(hit_) != 1:
            bad.append("試しの口 xgear.%s を登録する所が %d つ（1 つのはず）" % (cv_, len(hit_)))
        elif not _guard(F[hit_[0][0]], hit_[0][1]):
            bad.append("試しの口 xgear.%s（%s）が、出荷の版の囲い（#if !UE_BUILD_SHIPPING）の中に無い" % (cv_, hit_[0][0]))
    tu_ = F.get("XGearCCTuning.h", "")
    trow_ = [m_.start() for m_ in re.finditer(r"\{\s*6[23]\s*,\s*TEXT\(", tu_)]
    # 🔴 RI1 段 5a D（Rb 2026-12-26）: 試しの品 2 つ（62・63）は行ごと消した = 行・旗・口・並びのビットが 1 つも残っていない事
    if trow_:
        bad.append("品の表に試しの行（62・63）が残っている（%d 行・段 5a D で行ごと消した）" % len(trow_))
    n_tr_ = sum(len(re.findall(r"\bFTestRow\b", F[f])) for f in F)
    if n_tr_:
        bad.append("旗 FTestRow が残っている（%d か所・段 5a D で消した）" % n_tr_)
    if any("CCRdmTest" in F[f] for f in F) or "Cfg |= 2" in F.get("XGearCCRedeem.cpp", ""):
        bad.append("試しの口 xgear.CCRdmTest か、並びのビット 2 を立てる行が残っている（段 5a D で消した）")
    if "constexpr int32 ItemN = 8;" not in tu_ or len(re.findall(r"\bItemN\s*=", tu_)) != 1:
        bad.append("品の表の行の数 ItemN が「8 の 1 行」でない（出荷の版と開発の版で行の数が違うと、行の番号で引く記録がずれる）")
    # 🔴 RI1 段 5a D: 数え直し（RdmReset）= 「離すまで数えない」を立てる + V は押していた事にする（離してから押し直すまで使わない）。壊す口の欄 RdmResetBug を書くのは規則の RdmSyncBug だけ・値は RdmBugNow（出荷の版で 0）
    mh_ = F.get("XGearCCMovement.h", "")
    shape_ = "bPrevRdmUse = (RdmResetBug & 2) == 0; bRdmNeedRel = (RdmResetBug & 1) == 0;" in mh_   # 後ろ（RdmRelItem = 0; bStepReal = false;）は下の 3-3 の行が見る = 1 つの破りに知らせ 1 つ
    if not shape_:
        bad.append("数え直し（RdmReset）が「V は押していた事にする + 離すまで数えない」の形でない（押したままの V が数え直しの後に 1 つ使われる）")
    wr_ = [f for f in sorted(F) for _ in re.finditer(r"\bRdmResetBug\s*(?:=[^=]|\|=|&=|\^=)", F[f])]
    if wr_ != ["XGearCCMovement.h", "XGearCCRedeem.cpp"] or (shape_ and sum(len(re.findall(r"\bRdmResetBug\b", F[f])) for f in F) != 5):
        bad.append("壊す口の欄 RdmResetBug に触る所が「宣言 1 + RdmReset の読み 2 + 規則の RdmSyncBug の書き 1 + 記録の行 [CC-RDM-IN] の読み 1」でない（書き = %s）" % "・".join(wr_))
    if "const uint8 Bg = uint8((RdmBugNow() == 22 ? 1 : 0) | (RdmBugNow() == 24 ? 2 : 0));" not in F.get("XGearCCRedeem.cpp", ""):
        bad.append("壊す口の欄へ写す値が RdmBugNow（出荷の版で 0）から来ていない")
    rd_ = F.get("XGearCCRedeem.cpp", "")
    if not re.search(r"void UXGearCCRules::RigRdm\([^)]*\)\s*\{\s*\n#if !UE_BUILD_SHIPPING\s*\n", rd_):
        bad.append("試しの口 RigRdm の中身が、出荷の版の囲いの中に無い")
    gm2_ = F.get("XGearCCGameMode.cpp", "")
    i2_ = gm2_.find('What.StartsWith(TEXT("rdm:"))')
    if i2_ < 0 or not _guard(gm2_, i2_):
        bad.append("リグ rdm: が、出荷の版の囲いの中に無い（%s）" % ("行が無い" if i2_ < 0 else "囲いの外"))
    if not re.search(r"void AXGearCCGameMode::RigRdmCmd\([^)]*\)\s*\{\s*\n#if !UE_BUILD_SHIPPING\s*\n", gm2_):
        bad.append("試しの命令 RigRdmCmd の中身が、出荷の版の囲いの中に無い")
    if "if ((RRi & 16) != 0) { TickRedeem(Dt); }" not in F.get("XGearCCRules.cpp", "") or "if ((RRi & 16) != 0 && !bRdmWasDead) { RdmOnKill(Target, From); }" not in F.get("XGearCCRules.cpp", ""):
        bad.append("ストアの回りと倒された時の見張りが、口の 16 の門の中に無い（口が切の時に同じ種の試合がずれる）")
    if "else if ((RRi & 16) == 0 || !InPlay() || P->bIsDecoy) { Why = 2; }" not in rd_:
        bad.append("買う道 RdmBuy に、口の 16・試合の相・分身の確かめが無い")
    # 🔴 網の監査 段 4 の 2 巡目（気づき 10 の b・c・d・e と 破り 1 の歯止め）
    #   d・e 長押しの数えの欄に触る行 = ファイルごとに「ちょうど」の数（増えても減っても落ちる）。数を変える時 = 2 回決まる道・満ちたのに決まらない道が無いかを監査役が読んでから
    rd_hold = {"XGearCCMovement.cpp": 18, "XGearCCMovement.h": 8, "XGearCCRedeem.cpp": 12, "XGearCCTestRi.cpp": 16}   # TestRi 12 → 16 = 台本 80 の「押したまま倒れる」の手 = 数えの関数に本物の刻みを入れるラムダ 1 行 + 数えの途中と「離すまで数えない」を読む 3 行  #   # 🔴 段 5b A-2（設計の監査 F11 b）: Redeem 10 → 12 = 状態が替わる前に数えていた品を読む 1 行 + 「離すまで数えない」を立てる 1 行（枠 2 の品だけ）/ TestRi 9 → 12 = 台本 80 がキー 2 の数えの途中を置く 2 行 + 数えが 0 に戻ったのを読む 1 行  #   # 🔴 2026-12-27（RI1 段 5b A-1）: Redeem 9 → 10 = 刻みが受けた V の加速パネルを確かめた回りに RdmUseEdge を 0 に戻す 1 行（同じ押しを V の道でもう一度使わない）/ 規則の控え rd_st の Redeem 17 → 19 = RdmPanFromStep の控え 1 行 + 刻みが受けた数 PanVSeen を今の値に合わせる 1 行   # 🔴 2026-12-26（RI1 段 4b）: Movement.cpp 15 → 17・TestRi 8 → 9 = §16.18 H の F-3（品の番号の替わりで解く枝）と台本 80 の手   # TestRi = 台本 80（4 巡目の測り A = 留めが在る回りに倒される 1 手を足した）
    rd_reset = {"RdmReset": {"XGearCCMovement.cpp": 1, "XGearCCMovement.h": 1, "XGearCCPawn.cpp": 1, "XGearCCRedeem.cpp": 2, "XGearCCRules.cpp": 1},   # 🔴 段 5a D: Redeem 1 → 2 = 試しの口 reset（RigRdm の中 = 開発の版だけ）・Movement.cpp の数えの欄 17 → 18 = 計器（読むだけ）   # 4 巡目: 名前ごとに数える（合計だと、名前を取り替えても通る）
                "RdmDropFull": {"XGearCCMovement.h": 1, "XGearCCRedeem.cpp": 1}, "RdmMeterZero": {"XGearCCMovement.h": 1, "XGearCCRedeem.cpp": 1, "XGearCCRules.cpp": 1}}   # 3 巡目 気づき 4: 留めを消す呼び手（RdmReset・RdmDropFull）と計器を 0 にする呼び手（RdmMeterZero）= ファイルごとにちょうど
    for f in sorted(F):
        n_, w_ = count(F, [f], r"\bRdmHoldN\b|\bRdmHoldItem\b|\bRdmFullItem\b|\bRdmFullN\b|\bbRdmNeedRel\b|\bbStepReal\b|\bRdmUseEdge\b")
        if n_ != rd_hold.get(f, 0):
            bad.append("%s: 長押しの数えの欄に触る行が %d 行（ちょうど %d のはず）= %s" % (f, n_, rd_hold.get(f, 0), "・".join(x.split(":")[1] for x in w_[:8])))
    rs_bad_ = []
    for nm_, lim_ in rd_reset.items():
        for f in sorted(F):
            n_ = len(re.findall(r"\b%s\(\)" % nm_, F[f]))
            if n_ != lim_.get(f, 0):
                rs_bad_.append("%s の %s が %d つ（ちょうど %d）" % (f, nm_, n_, lim_.get(f, 0)))
    if rs_bad_:
        bad.append("留めを消す・計器を 0 にする呼び手（RdmReset・RdmDropFull・RdmMeterZero）の数が違う: %s" % " / ".join(rs_bad_[:4]))
    mv_ = F.get("XGearCCMovement.cpp", "")
    #   3 巡目 気づき 4: 本物の刻みの印への代入は、字で true 3 つ（運動の部品 2 + RI1 段 5b の台本 XGearCCTestRi.cpp の 1 行 = 開発の版だけ）・false 5 つ（宣言と RdmReset を含む）だけ = 式を代入する形（bStepReal = <式>）は落ちる
    sr_ = sorted(m_.group(1).strip() for f in F for m_ in re.finditer(r"\bbStepReal\s*=([^=;][^;]*);", F[f]))
    if any(re.search(r"\bbStepReal\s*(?:\|=|&=|\^=)", F[f]) for f in F):   # 4 巡目: |= &= の形
        sr_.append("|= か &= の代入")
    if sr_ != ["false"] * 5 + ["true"] * 3 or mv_.count("bStepReal = true") != 2 or F.get("XGearCCTestRi.cpp", "").count("A->Move->bStepReal = true; A->Move->RdmCountStep();") != 1:   # 🔴 段 5b A-2: true 2 → 3 = 規則の台本 80 の 1 行（数えの関数に本物の刻みを直に入れる・ファイルごと出荷の版では空）
        bad.append("本物の入力の刻みの印（bStepReal）への代入が「運動の部品の true 2 つ + 台本の 1 行（開発の版だけ）+ false 5 つ」でない（%s）" % "・".join(sr_))
    if mv_.count("bRdmNeedRel = false") != 2 or sum(F[f].count("bRdmNeedRel = false") for f in F) != 4:
        bad.append("「離すまで数えない」を解く所（bRdmNeedRel = false）が、運動の部品の 2 か所（離した本物の刻み・品の番号が替わった本物の刻み）+ 宣言 + 留めを捨てる口（RdmDropFull）の 4 つでない")
    # 🔴 RI1 段 4b（§16.18 H の F-3）: 押したまま別の枠のキー = 「離すまで数えない」を、本物の刻みで品の番号が替わった時にだけ解く（同じ番号を送り続ける間・推しの刻みでは解かない）
    if "else if (bRdmNeedRel && !(bReal && RdmRelItem != 0 && RdmItem != RdmRelItem)) { }" not in mv_ or "else if (bRdmNeedRel) { bRdmNeedRel = false; ++RdmRelItemN; RdmHoldItem = RdmItem; RdmHoldN = 1; RdmHoldGuessN = 0; }" not in mv_:
        bad.append("「離すまで数えない」を品の番号の替わりで解く形（本物の刻み + 決めた時の番号と違う時だけ）が無い（§16.18 H の F-3）")
    if "\t\t\tRdmRelItem = RdmHoldItem;" not in mv_ or sum(len(re.findall(r"\bRdmRelItem\s*=[^=]", F[f])) for f in F) != 4 or "M->bRdmNeedRel = true; M->RdmRelItem = 0; ++RdmStateRelN;" not in F.get("XGearCCRedeem.cpp", ""):   # 🔴 段 5b A-2: 3 → 4 = 状態が替わった回りに 0 を置く 1 行（0 = 離すまで解かない）
        bad.append("決めた時の品の番号（RdmRelItem）を留める所が、満ちた刻みの 1 か所 + 宣言 + 留めを消す口（RdmReset = 0 に戻す）でない")
    elif "bRdmNeedRel = (RdmResetBug & 1) == 0; RdmRelItem = 0; bStepReal = false; }" not in F.get("XGearCCMovement.h", ""):
        bad.append("留めを消す口（RdmReset）が、決めた時の品の番号（RdmRelItem）を 0 に戻していない（実装の監査 1 巡目 3-3: 出撃・口の入の後、離さなくても品の番号の替わりで解ける）")
    # 🔴 RI1 段 4b（§16.18 B・H の F-2・F-5）: 枠はサーバーが持つ
    if "else if (!bNoSlot && SlotK < 0 && Bug != 8) { Why = 9; }" not in rd_ or "RdmBuy(P, Item, 0);" not in rd_:
        bad.append("買う道が「枠に出ていない品を退ける（理由 9）」・人の長押しが旗 0 で通る形でない")
    if not re.search(r"#if !UE_BUILD_SHIPPING\s*\n\tconst bool bNoSlot = \(Flags & Rdm::BuyNoSlot\) != 0;\s*\n#else\s*\n\tconst bool bNoSlot = false;\s*\n#endif", rd_):
        bad.append("枠を見ない旗（BuyNoSlot）が、出荷の版でコンパイルで偽になっていない")
    for f in sorted(F):
        for m_ in re.finditer(r"\bBuyNoSlot\b", F[f]):
            if f == "XGearCCTuning.h" or f == "XGearCCTestRi.cpp":   # 定義 / 規則の台本（ファイルごと出荷の版では空 = n10 の別の行が見る）
                continue
            if not _guard(F[f], m_.start()):
                bad.append("%s: 枠を見ない旗（BuyNoSlot）が、出荷の版の囲い（#if !UE_BUILD_SHIPPING）の外に在る" % f)
    if not re.search(r"#if UE_BUILD_SHIPPING\s*\n\s*\nbool XGearCCTestRi::DecoyNoCopy\(\)", F.get("XGearCCTestRi.cpp", "")):
        bad.append("規則の台本（XGearCCTestRi.cpp）の頭が、出荷の版で空になる形でない（台本の BuyNoSlot が出荷の版に入る）")
    tr_ = F.get("XGearCCTestRi.cpp", "")
    dep_, cl_ = 0, []
    for m_ in re.finditer(r"^[ \t]*#[ \t]*(if|ifdef|ifndef|endif)\b", tr_, re.M):
        dep_ += -1 if m_.group(1) == "endif" else 1
        if dep_ == 0:
            cl_.append(m_.end())
    if len(cl_) != 1 or tr_[cl_[0]:].split("\n", 1)[-1].strip() != "" if cl_ else True:
        bad.append("規則の台本（XGearCCTestRi.cpp）の頭の囲いが、ファイルの最後まで続いていない（途中で閉じた後ろの行が出荷の版に入る・閉じた所 %d つ）" % len(cl_))
    if len(re.findall(r"\bBuyNoSlot\b", F.get("XGearCCTuning.h", ""))) != 1:
        bad.append("枠を見ない旗（BuyNoSlot）の定義が XGearCCTuning.h に 1 つでない")
    wr_ = {nm_: sum(len(re.findall(r"NetSkill\.%s\s*(?:=[^=]|\|=|&=|\+=|-=)" % nm_, F[f])) for f in F) for nm_ in ("RdmSlots", "RdmFx")}
    if wr_ != {"RdmSlots": 1, "RdmFx": 1} or "if (P->NetSkill.RdmSlots != Sl) { P->NetSkill.RdmSlots = Sl; }" not in rd_:
        bad.append("枠と砂時計の効果の欄（NetSkill.RdmSlots・RdmFx）へ書く所が、規則の RdmNet の 1 か所ずつでない（%s）" % wr_)
    if "S.SlotWas[k] != 0 ? Rdm::SlotWait : uint8(0)" not in rd_ or len(re.findall(r"\bSlotAt\b", "\n".join(F[f] for f in F if f not in ("XGearCCRedeem.cpp", "XGearCCNet.h", "XGearCCTestRi.cpp")))) != 0:
        bad.append("枠の空の値（待っている = 255）の詰め方が無いか、空の 5 秒の時刻（SlotAt）を規則のファイルの外が読んでいる（残りの秒は配らない）")
    if any(re.search(r"\bRdmPre\b", F[f]) for f in F):
        bad.append("秒読みの間に規則の控えへ枠を置く枝（RdmPre）が残っている（枠を置くのは試合の最初の回りだけ。🔴 段 5c A: 秒読みの間は持ち主だけの欄へ見せるだけ = RdmPreShow・下の n10_pre_deal が見る）")
    if "In.bRdmBuy = (N.Bits2 & 4) != 0 && N.Rdm != 0;" not in F.get("XGearCCPawn.cpp", ""):
        bad.append("包みを読む所の「買うビット + 品の番号 0 は押していない事にする」（F-7）が無い")
    if "if (RdmFullItem == 0) { ++RdmReachN; RdmFullItem = RdmHoldItem;" not in mv_ or "if (M->RdmFullItem != 0" not in rd_:
        bad.append("「満ちた」を刻みの中で留め、規則が留めを読む形が無い（2 巡目 破り 1）")
    if "bRdmNeedRel = true; RdmHoldN = 0; RdmHoldGuessN = 0;" not in mv_:
        bad.append("満ちた刻みで「離すまで数えない」を立てていない（押しっぱなしで 2 回決まる）")
    if re.search(r"RdmHoldN\s*>=\s*Rdm::HoldSteps", rd_):
        bad.append("規則が回りごとに RdmHoldN を 96 と比べている（前の形 = 96 に届いた刻みと離した刻みが同じ回りに入ると、読む前に消える）")
    #   b ストアの規則のファイルが全員向けの GameState の欄へ書くのは RdmCfg だけ
    gw_ = sorted(set(m_.group(1) for m_ in re.finditer(r"\bGS->(\w+)(?:\.\w+|\[[^\]]*\])*\s*(?:=[^=]|\+=|-=|\|=|&=|\^=|\+\+|--|\.(?:Add|Emplace|Push|Reset|Empty|SetNum|Init|Remove\w*|Insert|Append)\()", rd_)) | set(m_.group(1) for m_ in re.finditer(r"(?:\+\+|--)\s*GS->(\w+)", rd_)))   # 3 巡目 気づき 4・4 巡目: 欄の中の欄・添字・配列の足しと抜き・|= &=・前置きの ++ も拾う
    if re.search(r"AXGearCCGameState\s*[*&]\s*\w+\s*[=),]|\bauto\s*[*&]?\s*\w+\s*=\s*GS\b", rd_):   # 4 巡目: 関数の引数と auto の別名も
        bad.append("XGearCCRedeem.cpp が GameState を別の名前の指し手に取っている（GS-> の書きの見張りをすり抜ける）")
    if gw_ != ["RdmCfg"]:
        bad.append("XGearCCRedeem.cpp が GameState（全員に届く）へ書く欄 = %s（RdmCfg だけのはず）" % "・".join(gw_))
    #   c ストアの口の名前（xgear.CCRdm*・xgear.CCStore*）は、知っている一覧の中だけ（新しい口は一覧に足して、囲いを決めてから）
    dev_ = {"CCRdmIncomeK", "CCRdmStart", "CCRdmOff", "CCRdmP", "CCRdmBug", "CCRdmHash", "CCRdmGive", "CCRdmRigHold", "CCRdmRigDrop", "CCStorePouch", "CCStoreSlots", "CCStoreRigKeys", "CCStoreEmpty", "CCStoreFx"}
    ship_ = {"CCRdmPrice"}   # 製品の版にも在る口（サーバーだけが読む）
    oldlook_ = {"CCStoreBal", "CCStoreBought", "CCStoreFlySlow", "CCStoreFund", "CCStoreHold", "CCStoreHoldKind", "CCStoreKeysPractice", "CCStoreOpen", "CCStoreRate", "CCStoreRig", "CCStoreRsv", "CCStoreRsvNow", "CCStoreSel"}   # HUD4 の時からの手元の見えの口（自分の画面だけ）
    for nm_ in sorted(set(m_.group(1) for f in F for m_ in re.finditer(r'TEXT\("xgear\.(CC(?:Rdm|Store)\w+)"\)\s*,', F[f]))):
        if nm_ not in dev_ and nm_ not in ship_ and nm_ not in oldlook_:
            bad.append("知らないストアの口 xgear.%s（一覧に足して、出荷の版の囲いを決める）" % nm_)
    #   🔴 段 5a C: V の道（RdmUseV(）の呼び手 = 定義・宣言・運動の留めを読む規則の 1 か所・台本・bot の回す役の 1 行。bot の買う道は旗 0 だけ（払わない・枠を見ない旗を渡さない）
    uv_ = {f: len(re.findall(r"\bRdmUseV\(", F[f])) for f in F if re.search(r"\bRdmUseV\(", F[f])}
    if uv_ != RD_USEV:
        bad.append("V の道 RdmUseV( の呼び手がファイルごとの数と違う（今 %s・線 %s）" % (uv_, RD_USEV))
    if "\tif (!P || P->bIsDecoy || P->IsPlayerControlled() || (RRi & 32) == 0) { return; }\n\tif (BuyItem >= 0) { RdmBuy(P, BuyItem, 0); }\n\tif (bUseV) { RdmUseV(P); }\n" not in rd_.replace("\r\n", "\n"):
        bad.append("bot の回す役の口 BotStore が、口 32・分身と人の機体の門 + 旗 0 の買う道 + V の道 の形でない（払わない・枠を見ない旗 = 人と違う道）")
    brain_ = ("XGearCCBotBrain.cpp", "XGearCCBotEye.cpp", "XGearCCBotNav.cpp")   # 頭・目・道の網が呼ぶ形は下の行が名指す = ここでは数えない（1 つの破りに知らせ 1 つ）
    if len(re.findall(r"\bBotStore\(", "\n".join(F[f] for f in F if f not in brain_))) != 3 or len(re.findall(r"\bBotStore\(", F.get("XGearCCBots.cpp", ""))) != 1:
        bad.append("bot の回す役の口 BotStore( の呼び手が、回す役（XGearCCBots.cpp）の 1 行でない")
    if re.search(r"\bRdm(?:Buy|UseV|Apply|AddHash|Net|PlaceField|PlacePanel|KitApply|BreakBuff)\(|\bBotStore\(", F.get("XGearCCBotBrain.cpp", "") + F.get("XGearCCBotEye.cpp", "") + F.get("XGearCCBotNav.cpp", "")):
        bad.append("bot の頭・目・道の網が、ストアの規則の道を直に呼んでいる（呼ぶのは回す役の 2 行だけ）")
    rows.append({"key": "n10_rdm_store", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "ストア（RI1 段 4・4b）: 残高・ポーチ・回数・枠・砂時計の効果は持ち主だけの器の中だけ・規則の控えと買う道に触る所が線の内・試しの行と口と「枠を見ない旗」が出荷の版の囲いの中・口の 16 の門・枠はサーバーが持つ・キーを重ねた時の解き方", "where": bad[:6]})
    # 🔴 Rb 2026-12-28 23:27: 敵も味方も踏める加速パネル（口 xgear.CCPanelAll・docs/86 T4a-3・監査 net_audit_vfxr1_panel.md §6・§7）
    bad = []
    sk7_, mv7_, pw7_, lk7_ = F.get("XGearCCSkills.cpp", ""), F.get("XGearCCMovement.cpp", ""), F.get("XGearCCPawn.cpp", ""), F.get("XGearCCCombatView10.cpp", "")
    pa_ = {f: len(re.findall(r"\bPanelAll\(\)", F[f])) for f in F if re.search(r"\bPanelAll\(\)", F[f])}
    if pa_ != PAN_ALL:
        bad.append("規則の口 PanelAll( の読み手がファイルごとの数と違う（今 %s・線 %s）= 手元や運動が口を読むと、配られた値とずれる" % (pa_, PAN_ALL))
    pf7_ = {f: len(re.findall(r"\bPanFoe\[", F[f])) for f in F if re.search(r"\bPanFoe\[", F[f])}
    if pf7_ != {"XGearCCMovement.h": 1, "XGearCCMovement.cpp": 1, "XGearCCPawn.cpp": 1} or "PanFoe[" not in (body_of(mv7_, r"void UXGearCCMovement::PanNoteFoe\(") or ""):
        bad.append("「敵の物」の印 PanFoe[ を読む所が、数えるだけの PanNoteFoe の 1 か所でない（今 %s）= 踏む式がだれの板かで分かれる" % pf7_)
    if pw7_.count("if (!bPanMine && Fd.FoePct <= 100) { continue; }") != 1:
        bad.append("敵の板を運動へ入れる門（配られた FoePct が 100 を越える時だけ）が 1 か所でない")
    sd7_ = body_of(sk7_, r"AXGearCCPawn\* UXGearCCRules::SpawnDecoy\(") or ""
    if sd7_.count("D->Move->PanT = Of->Move->PanT;") != 1 or sd7_.count("D->Move->ExtT = Of->Move->ExtT;") != 1 or sd7_.count("!XGearCCTestRi::DecoyNoCopy()") < 1:
        bad.append("影分身の生まれ SpawnDecoy が、加速の残り（PanT）と入りの蹴り（ExtT）の両方を写す形でない = 踏んだ直後の分身だけが止まる")
    if sd7_.count("D->Move->bPanTune = Of->Move->bPanTune;") != 1 or sd7_.count("D->Move->PanKIn = Of->Move->PanKIn;") != 1 or sd7_.count("D->Move->EnvMps = Of->Move->EnvMps;") != 1:
        bad.append("影分身の生まれ SpawnDecoy が、加速パネルの設定（bPanTune・倍率 ほか）と頭打ち（EnvMps）を写す形でない = 加速中に生まれた分身だけが、最初の刻みで素の最高速に切られる")
    cd7_ = body_of(sk7_, r"void UXGearCCRules::PanelCapDrop\(") or ""
    if cd7_.count("GS->Fields[Oldest].EndTime = Now() + Tune::PanelArmSec;") != 1 or mv7_.count("Tc >= double(PanEndS[i])") != 2 or pw7_.count("Move->PanEndS[i] = Fd.EndTime;") != 1 or sk7_.count("if (Fd.Kind == 7 && Fd.FoePct > 100 && Now() < Fd.EndTime + Ri::SlowRemoveLagSec) { continue; }") != 1:
        bad.append("4 枚目で消える板が、終わりの時刻を先に配って両側の刻みの時計で終える形でない = 消える瞬間に踏んだ手元が 5〜6 m 引き戻される（形 A pc1）")
    if lk7_.count("const bool bSee = !bTwin && !P->IsLookGone() && ((!bUnkX && P->Team == Lt) || (G->SeenNext > 0.f && G->bSeen));") != 1 or "Rn.bLit = Rn.bBorn = Tw - G->InitT < 0.001f;" not in lk7_ or lk7_.count("const bool bTwin = Pd.On.ContainsByPredicate(") != 1:
        bad.append("踏んだ時の光が、見通しと透明の門・「初めて見た回りに板の上に居た機体は光らせない」・「この板の上で分身が生まれた組はだれも光らせない」の形でない（N-10）")
    if lk7_.count("return R.bBorn && C && C != P && C->Team == P->Team && C->RoleIdx == P->RoleIdx && C->NameTag == P->NameTag; });") != 1:
        bad.append("「この板の上で生まれた組」の見分け bTwin の中身が違う")
    if lk7_.count("Hs->P = P; Hs->T = Tw; Hs->At = Hp;") != 1 or lk7_.count("Hs->At") != 1 or re.search(r"\bQ\.P\b", lk7_):
        bad.append("踏んだ光が、踏んだ所に残る形でない（機体を追うと、踏んだ直後に透明になった敵の居場所と、分身との違いを教える = 監査 look 破り 2）")
    if "bIsDecoy" in lk7_ or len(re.findall(r"->Move\b", lk7_)) != 2 or "return (bOwn && P->Move) ? P->Move->PanT > 0.f : (P->StatusBits & 32) != 0;" not in lk7_:
        bad.append("本作成 1 回目の見えが、ほかの機体の運動の中身か「分身かどうか」を読んでいる（読んでよいのは、自分の機体の加速の残りだけ）")
    rows.append({"key": "n10_panel_all", "rule": "N-3・N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "敵も踏める加速パネル: 規則の口はサーバーが置く時だけ・踏む式はだれの板かを読まない・分身へ加速と蹴りの両方を写す・踏んだ光は見通しの門の内で、分身かどうかを読まない", "where": bad[:6]})
    # 🔴 VFX の本作成・1 回目（docs/86 §6・監査 tools/look/cc_final/net_audit_vfxr1_look.md「足す行」）: 機体に付く見え（構え・破甲・加速の尾・制圧 2 倍）の門と、読んでよい値
    bad = []
    c6_, c1_, c2_ = F.get("XGearCCCombatView6.cpp", ""), F.get("XGearCCCombatView.cpp", ""), F.get("XGearCCCombatView2.cpp", "")
    allc_ = "\n".join(F[f] for f in F if f.endswith(".cpp"))
    pt6_ = body_of(lk7_, r"void AXGearCCCombatView::X6PawnTick\(") or ""
    lt6_ = body_of(lk7_, r"void AXGearCCCombatView::X6Late\(") or ""
    gf6_ = body_of(c6_, r"void AXGearCCCombatView::GapFirst\(") or ""
    g6_ = "if (!bVis || !(bDrSt || bDrBk || bDrBo || bDrRe)) { X.bFz = false; return; }"
    if pt6_.count(g6_) != 1 or re.search(r"\bX6(?:Draw|Film|Lamp)\(", pt6_[:max(pt6_.find(g6_), 0)]):
        bad.append("構え・破甲・尾が、見通しの門（!bVis で返る）の後だけで描く形でない（X6PawnTick）")
    if lt6_.count("const bool bV = L.bVis && !P->bDead && !P->IsLookGone() && (L.bOwn || FVector::DistSquared(P->GetActorLocation(), L.At) < FMath::Square(600.f));") != 1 or lt6_.count("if (!L.bCap) { X6PawnTick(P, *G, bV, L.bOwn, Tw, CamP, CamR, Lt); }") != 1 or lt6_.count("else if (bV) { X6CapDraw(P, *G, L.bOwn, Tw, L.Age, L.Rem, L.Bl, L.Tc, CamP); }") != 1:
        bad.append("後で置く道 X6Late の門（見えた・倒れていない・透明でない・6 m より跳んでいない）の形でない")
    if "if (P->bDead || P->IsLookGone()) { C->SetVisibility(false); Glows.RemoveAtSwap(i); continue; }" not in lt6_:
        bad.append("後で置き直す「機体の光」の写しが、透明になった・倒れた機体の分を隠して行も外す形でない（X6Late）")
    if lt6_.count("\tX6Hide();") != 1 or not (0 < lt6_.find("X6LateQ.Reset();") < lt6_.find("\tX6Hide();")):
        bad.append("後で置く道 X6Late の終わりで、このコマに置かれなかった部品と灯を隠す形でない = 透明になった・倒れた機体の、前のコマの見えが 1 コマ残る（監査 look2 気づき 2）")
    xf6_ = body_of(lk7_, r"void AXGearCCCombatView::X6First\(") or ""
    if xf6_.count("if (Src) { X = *Src;") != 1:
        bad.append("初めて見た機体へ、本物の控えを丸ごと写す形（X = *Src）でない（X6First）")
    if len(re.findall(r"\bX6LateAdd\(", allc_)) != 3:
        bad.append("後で置く列 X6LateAdd の呼び手が、XGearCCCombatView6.cpp の 2 か所のほかにも在る")
    if pt6_.count("const float Tg = X.bBk ? FMath::Min((KCloseSec - Rem) / KCloseSec, bOwn ? 1.f : 0.80f) : 1.f;") != 1:
        bad.append("ほかの機体の割れ目が、旗が在る間は閉じ切らない形でない = 見えない所で当て直された破甲を「終わった」と見せる（監査 look2 気づき 1）")
    if len(re.findall(r"\bX6PawnTick\(", allc_)) != 2 or len(re.findall(r"\bX6CapDraw\(", allc_)) != 2:
        bad.append("機体に付く見えを描く X6PawnTick・X6CapDraw の呼び手が、門の在る X6Late の 1 か所ずつでない")
    cg6_ = re.search(r"if \(!P \|\| P->Team != t \|\| P->bDead \|\| P->IsLookGone\(\)\) \{ continue; \}\s*\n\s*FGapPawn\* GpP = GapP\.Find\(P\);\s*\n\s*if \(!GpP \|\| !Seen\(P, \*GpP\)\) \{ continue; \}", c6_)
    cc6_ = c6_.find("X6LateAdd(P, true, P == Me, true,")
    if not cg6_ or not (cg6_.end() < cc6_ < cg6_.end() + 1600) or len(re.findall(r"\bX6LateAdd\(", c6_)) != 2 or c6_.count("X6LateAdd(P, bVis, bOwn);") != 1 or c6_.count("const bool bVis = !bGone && Seen(P, G);") != 1:
        bad.append("後で置く列 X6LateAdd へ入れる 2 か所（機体の回り = bVis を渡す ／ 制圧 2 倍 = 倒れ・透明・見通しの門 2 つの後）の形でない")
    if gf6_.count("X6First(P, G.X6, &S.X6, Tw);") != 1 or gf6_.count("else { X6First(P, G.X6, nullptr, Tw); }") != 1 or len(re.findall(r"\bX6First\(", allc_)) != 3:
        bad.append("初めて見た機体（影分身）へ、本物の始まりの時刻を写す X6First の呼び手が、GapFirst の両方の枝でない")
    if gf6_.count("if (X6BornCopy()) { G.X6.BornVel = S.Vel; G.X6.BornT = Tw; G.X6.BornSrc = X; }") != 1 or pt6_.count("const FVector Vm = (BornK >= 1.f || Tw < X.BornT) ? G.Vel : FMath::Lerp(X.BornVel, G.Vel, double(BornK));") != 1:
        bad.append("生まれた影分身へ、元の機体の速さを写す形でない = 加速中に出した分身の尾だけが遅れて短い（監査 look 破り 1）")
    if pt6_.count("const FGapPawn* Gs = (Bs && !Bs->bDead && !Bs->IsLookGone()) ? GapP.Find(Bs) : nullptr;") != 1 or pt6_.count("const bool bBs = Gs && ((!XGearCCCfg::LocalUnknown(GetWorld()) && Bs->Team == LocalTeam) || (Gs->SeenNext > 0.f && Gs->bSeen));") != 1 or pt6_.count("if (bBs || (Gs && ((GX6Skip >> 18) & 1) != 0)) { X.BornVel = Gs->Vel; }") != 1 or len(re.findall(r"\bBornSrc\b", lk7_)) != 2 or len(re.findall(r"\bX\.BornVel\s*=(?!=)", lk7_)) != 2:
        bad.append("影分身の尾が、元の機体の「いまの速さ」を読む所の門（倒れ・透明・見通し）の形でない = 物陰の本物の動きを、見えている分身の尾が教える（監査 look3 破り 1）")
    if pt6_.count("if (bTw11) { ++NX6Ctr[5]; }\n\t\t\telse { X6Lamp(K6(Id, 11),") != 1 or pt6_.count("if (C && C != P && !C->bDead && !C->IsLookGone() && C->Team == P->Team && C->RoleIdx == P->RoleIdx && C->NameTag == P->NameTag && (bAl11 || (It.Value.SeenNext > 0.f && It.Value.bSeen))) { bTw11 = true; break; }") != 1:
        bad.append("破甲の灯（11）を、同じ名札の機体がほかにも見えている組にはだれにも付けない形でない = 席 4 つが足りない時、影分身の分だけ欠ける（監査 look3 残り 2）")
    hb6_ = re.search(r"if \(bShow\)\s*\n\s*\{\s*\n\s*static const float Wf\[3\]", c1_)
    hs6_ = body_of(c1_[hb6_.start():], r"if \(bShow\)") if hb6_ else ""
    if hs6_.count("bX6Bk = X6HitNote(") != 1 or len(re.findall(r"\bX6HitNote\(", allc_)) != 2 or c1_.count("bShow = !P->bDead && !P->IsLookGone() && XGearCCVfx::HitFlashGate(W, P, Ltv);") != 1:
        bad.append("見えた弾が当たった所の控え X6HitNote の呼び手が、見通しの門 bShow の中の 1 か所でない")
    if lk7_.count("if (bOwn) { X6Lamp(K6(Id, 5),") != 1 or len(re.findall(r"if \(bOwn\) \{ const float To = Tw - X\.BoAt; X6Lamp\(K6\(Id, 17\),", lk7_)) != 1 or len(re.findall(r"\bX6Lamp\(K6\(Id,", lk7_)) != 3:
        bad.append("構え（5）と尾（17）の灯が、自分の機体だけの形でない（破甲 11 だけは全部の機体・灯の席は 4 つ = 早い者勝ち → 影分身の居る組にはだれにも付けない）")
    if len(re.findall(r"\bNetSkill\.", lk7_)) != 4 or lk7_.count("if (bOwn && P->NetSkill.BreakUntil > 0.f) {") != 1 or not re.search(r"if \(bOwn\)\s*\n\s*\{\s*\n\s*constexpr uint8 KBrkUse = 4;\s*\n\s*const uint8 Us = P->NetSkill\.RdmUseSeq;", lk7_):
        bad.append("持ち主だけに届く欄（NetSkill）を、自分の機体のほかでも読んでいる")
    if re.findall(r"\bShooter->(\w+)", lk7_) != ["bDead", "StatusBits"] or c2_.count("const bool bBrk = Weight < 2 && Shooter && !Shooter->bDead && (Shooter->StatusBits & 16) != 0 && X6On(1);") != 1 or len(re.findall(r"\bShooter->", c2_)) != 2:
        bad.append("構えの弾の見分けが、撃った機体の配られた旗 16 のほかを読んでいる")
    rows.append({"key": "n10_x6_look", "rule": "N-10・N-14", "n": len(bad), "limit": 0, "ok": not bad, "what": "本作成 1 回目の見え: 機体に付く物は見通しと透明の門の後だけで描く・後で置く時にもう一度 門を見る・分身へ始まりと速さを写す・構えと尾の灯は自分の機体だけ・持ち主だけの欄は自分だけ・撃った機体は配られた旗だけ", "where": bad[:6]})
    # 🔴 RI1 段 5b（DESIGN_ri1.md §16.20 K）: 先読みの刻みの見分け・枠 2 の状態の旗・補修キット 1 つまで・透明の間は置けない・ロールの道・値段の口の固定
    bad = []
    mv5_, rd5_, gm5_ = F.get("XGearCCMovement.cpp", ""), F.get("XGearCCRedeem.cpp", ""), F.get("XGearCCGameMode.cpp", "")
    pv_ = body_of(mv5_, r"void UXGearCCMovement::PanVStep\(\)") or ""
    if not pv_.lstrip("{ \t\r\n").startswith("if (bStepFill) { return; }") or "NetMode" in pv_ or "PlaceTableOk(" not in pv_:
        bad.append("加速パネルの先読みの刻み PanVStep が、埋め・当て推量の刻みを頭で返す形でない / 網の役（NetMode）を読んでいる / 置ける場所の式 PlaceTableOk を通らない")
    if len(re.findall(r"\bbStepFill = true\b", mv5_)) != 2 or len(re.findall(r"\bbStepFill = false\b", mv5_)) != 1:
        bad.append("刻みの見分け bStepFill を立てる所が 2 つ（埋め・当て推量）・消す所が 1 つ（数えの頭）でない")
    if "if (bSkipPan && Item == 5) { continue; }" not in rd5_ or "RdmUseV(P, M->bPanVOn)" not in rd5_:
        bad.append("V の留めの道が、先読みが入の時に加速パネルを飛ばす形でない（同じ押しで 2 回 置く）")
    if "(bNoState || !P || Rdm::SlotStateOk(It, P->bDead))" not in rd5_ or "const uint8 SkipC = 0;" not in rd5_:
        bad.append("枠の並び RdmLineOf が、状態の旗（生きている間だけ / 倒れている間だけ）を見る形でない・または砂時計を飛ばす形が残っている")
    if "else if ((It->Flags & Rdm::FDeadSlot) != 0 && !P->bDead && Bug != 14) { Why = 10; }" not in rd5_:
        bad.append("買う道に「倒れている間だけ買える（理由 10）」が無い")
    if "else if (Item == 4 && bToPouch && bKitHave && Bug != 28) { Why = 11; }" not in rd5_:
        bad.append("買う道に「補修キットはポーチに 1 つまで（理由 11）」が無い")
    if "return (RdmCanPlace(P) && (!P->IsCloaked() || RdmBugNow() == 29)) || RdmBugNow() == 16;" not in rd5_:
        bad.append("V の品の条件に「透明の間はビーコンとセンサーを置けない」が無い")
    if "if (Iw && (Iw->Flags & (Rdm::FAliveSlot | Rdm::FDeadSlot)) != 0 && !bWasIn) { S.SlotWas[k] = 0; S.SlotStuck[k] = 0; ++S.SlotStateDropN; bMoved = true; }" not in rd5_:
        bad.append("状態が替わった時に、枠 2 の空の 5 秒を捨てる枝が無い（買った直後に倒れると、砂時計の窓を空が食う）")
    if not re.search(r"#if UE_BUILD_SHIPPING\s*\nstatic const int32 GXGearCCRdmPrice = 0;\s*\n#else", rd5_):
        bad.append("値段の組の口（xgear.CCRdmPrice）が、出荷の版で 10 倍の組に固定されていない")
    tr5_ = body_of(gm5_, r"void AXGearCCGameMode::TickRoleRequests\(\)") or ""
    if "if (bLive)" not in tr5_ or "++RoleReqClosedN;" not in tr5_ or tr5_.find("if (bLive)") > tr5_.find("AssignRole("):
        bad.append("人のロールの依頼の口 TickRoleRequests が、試合中の依頼を退ける形でない")
    for m_ in re.finditer(r"\bGXGearCCRoleOpen\b", gm5_):
        if not _guard(gm5_, m_.start()):
            bad.append("陰性対照の口 xgear.CCRoleOpen が、出荷の版の囲い（#if !UE_BUILD_SHIPPING）の外に在る")
            break
    if "if (It->IsPlayerControlled() && GXGearCCRole >= 0 && !bRoleLock)" not in gm5_ or not re.search(r"#if UE_BUILD_SHIPPING\s*\n\t\tconst AXGearCCGameState\* Gq = AXGearCCGameState::Get\(GetWorld\(\)\);\s*\n\t\tconst bool bRoleLock = Gq && Gq->MatchStartTime >= 0\.f && Gq->Phase != EXGearCCPhase::PreMatch;", gm5_):
        bad.append("口 xgear.CCRole の配り直しが、出荷の版で試合の前だけに限られていない")
    if "if (B.Cmd.WantRole >= 0 && (GS->RuleRi & 32) != 0) { ++RoleSwapClosed; B.Cmd.WantRole = -1; }" not in F.get("XGearCCBots.cpp", "") or "if ((W.BitsRi & 32) == 0 && W.bInPlay && M.SwapDeaths > 0" not in F.get("XGearCCBotBrain.cpp", ""):
        bad.append("bot の乗り換えが、口 32 が入の間 閉じる形でない（頭の条件と回す役の歯止めの 2 か所）")
    for f_, nm_ in (("XGearCCRedeem.cpp", "サーバーの記録の字"), ("XGearCCHUDLook.cpp", "手元の字")):
        for w_ in ('case 10: return TEXT("倒れている間だけ買える");', 'case 11: return TEXT("もう 1 つ持っている");', 'case 12: return TEXT("透明の間は置けない");'):
            if w_ not in F.get(f_, ""):
                bad.append("退けた理由の字 10〜12 が %s（%s）に無い: %s" % (f_, nm_, w_[:8]))
    if "const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100 && !bNoTgt && !bNoSig);" not in F.get("XGearCCHUDLook.cpp", ""):
        bad.append("ノイズの中の衛星攻撃の枠が「使える」の見えから外れていない")
    # 🔴 実装の監査 1 巡目（net_audit_ri1_s5b_impl1.md）の受け: 退けた後の歯止め・状態の欄の見張り・正解の器・呼び手の数
    if 'if (RdmBugNow() != 31) { S.PanRejUntil = Now() + Tune::PanelRejectCdSec; }' not in rd5_ or "if (M->bPanVOn && Now() >= S.PanRejUntil) {" not in rd5_:
        bad.append("加速パネルの先読みに、規則が退けた後の歯止め（1 秒の間 PanStock を 0 のまま）が無い（置けない所で V を押し直すたびに入りの蹴りだけ貰える = 破り 1）")
    pf_ = body_of(rd5_, r"void UXGearCCRules::RdmPanFromStep\(AXGearCCPawn\* P\)") or ""
    for w_ in ("else if (!InPlay())", "else if (P->bDead)", "else if (At < 0)", "Why = PlaceWhy(P, L);", "RdmPanelStepCancel(P);"):
        if w_ not in pf_:
            bad.append("規則の確かめ RdmPanFromStep に「%s」が無い（相・倒れている・ポーチ・置ける場所・取り消し）" % w_)
    mh5_, nh5_, pw5_ = F.get("XGearCCMovement.h", ""), F.get("XGearCCNet.h", ""), F.get("XGearCCPawn.cpp", "")
    mm5_ = re.search(r"#define\s+XGEAR_CC_MOVE_FIELDS\(X\)((?:[^\n]*\\\n)*[^\n]*)", mh5_)
    mac5_ = mm5_.group(1) if mm5_ else ""
    for n_ in ("PanStock", "bPrevPanV"):
        if not re.search(r"X\(\s*\w+\s*,\s*%s\s*\)" % n_, mac5_):
            bad.append("運動の状態の欄 %s が状態の一覧 XGEAR_CC_MOVE_FIELDS に無い（踏み直しで戻らない）" % n_)
    for nm_, st_ in (("NetState", body_of(nh5_, r"struct\s+FXGearCCNetState\b")), ("NetOwn", body_of(nh5_, r"struct\s+FXGearCCNetOwn\b"))):
        if not re.search(r"UPROPERTY\([^)]*\)[^;\n]*\bPanV\b", st_ or ""):
            bad.append("先読みの照合の値 PanV が %s に無い" % nm_)
    if not (body_of(nh5_, r"struct\s+FXGearCCNetPose\b") or "").strip():
        bad.append("全員に配る姿の器 NetPose の本体が読めない（PanV が入っていない事を確かめられない）")
    if len(re.findall(r"->Move->PanStock != 0\) \{ \w+->Move->PanStock = 0; \}", rd5_)) != 2:
        bad.append("試合の始め（RdmBegin）と口 16 を切った時（RdmOff）に、先読みの数 PanStock を 0 にする行が 2 つでない")
    if len(re.findall(r"\bPanRejUntil\b", rd5_)) != 2 or sum(len(re.findall(r"\bPanRejUntil\b", F[f])) for f in F) != 3:
        bad.append("歯止めの控え PanRejUntil の出る所が、宣言 1 + 規則の 2 行（立てる・読む）でない（歯止めの外で戻す書き手）")
    if re.search(r"\bPanV\b", body_of(nh5_, r"struct\s+FXGearCCNetPose\b") or ""):
        bad.append("先読みの照合の値 PanV が、全員に配る姿の器 NetPose に在る（ポーチの中身の一部 = 持ち主だけ）")
    for nm_, w_ in (("写し NetOwn → NetState", "NetState.PanV = NetOwn.PanV;"), ("写し 運動 → NetState", "NetState.PanV = Move->bPanVOn ? uint8(FMath::Clamp(Move->PanStock, 0, 3) | (Move->bPrevPanV ? 4 : 0)) : uint8(0);"), ("写し NetState → NetOwn", "NetOwn.PanV = NetState.PanV;")):
        if w_ not in pw5_:
            bad.append("先読みの照合の値 PanV の %s が無い" % nm_)
    if "B.PanStock = int32(S.PanV & 3); B.bPrevPanV = (S.PanV & 4) != 0;" not in mv5_ or "(!bPanVOn || Mine.PanStock == int32(S.PanV & 3))" not in mv5_:
        bad.append("先読みの照合の値 PanV を、正解の当て込み（CCApplyNet）か照合の比べが読んでいない")
    if "(XGearCCCfg::RiOf(GetWorld()) & 48) == 48 && UXGearCCMovement::PanVBug == 0;" not in pw5_:
        bad.append("先読みの入の条件 bPanVOn が、口 16（ストア）と口 32 の両方を見ていない（口 16 を切ると規則の確かめの無い先読みが残る）")
    sf_all = sum(len(re.findall(r"\bbStepFill\s*=\s*true\b", F[f])) for f in F)
    if sf_all != 2:
        bad.append("刻みの見分け bStepFill を立てる所が、全部のファイルで 2 つでない（今 %d）" % sf_all)
    ar_ = {f: len(re.findall(r"\bAssignRole\(", F[f])) for f in F if re.search(r"\bAssignRole\(", F[f])}
    if ar_ != {"XGearCCBots.cpp": 1, "XGearCCGameMode.cpp": 4, "XGearCCGameMode.h": 1}:
        bad.append("ロールを当てる口 AssignRole( の呼び手がファイルごとの数と違う（今 %s・線 = 回す役 1・GameMode 4〔定義 1 + 依頼 1 + 開発の台本 2〕・宣言 1）" % ar_)
    for nm_ in ("GXGearCCRoleSwapTest", "GXGearCCRoleYieldAny", "GXGearCCRoleHumanHold", "GXGearCCRigJoinFoe"):
        if not re.search(r"#if UE_BUILD_SHIPPING\s*\n(?:static const int32 \w+ = 0;\s*\n)*static const int32 %s = 0;" % nm_, gm5_) and not all(_guard(gm5_, m_.start()) for m_ in re.finditer(r"\b%s\b" % nm_, gm5_)):
            bad.append("ロールの試しの口・測りのリグ %s が、出荷の版で 0 に固定されていない（閉じた道を試しの口から開けられる）" % nm_)
    if "xgear.CCRiLite" not in F.get("XGearCCCombatView9.cpp", "") or re.search(r"\bGX5Lite\b", "\n".join(F[f] for f in F if f != "XGearCCCombatView9.cpp")):
        bad.append("軽い床の口 xgear.CCRiLite が、見えのファイル（XGearCCCombatView9.cpp）の外で読まれている（見えだけの口）")
    rows.append({"key": "n10_rdm_s5b", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "RI1 段 5b: 加速パネルの先読みの刻み（埋めと当て推量を見ない・網の役を読まない）・枠 2 の状態の旗と空の 5 秒を捨てる枝・理由 10〜12・透明の間は置けない・ロールの道（人・bot・口）・値段の口の固定・NO SIGNAL", "where": bad})
    # 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21・台帳 C-477）: 出撃の前の秒読みの間の配り方（書く所 1 つ・口 0 = 何も書かない・規則の控えに触らない）と、買えない門・スコープの門・口の既定
    bad = []
    ru6_, sk6_, rd6_, pw6_, cf6_ = (F.get(n_, "") for n_ in ("XGearCCRules.cpp", "XGearCCSkills.cpp", "XGearCCRedeem.cpp", "XGearCCPawn.cpp", "XGearCCCfg.cpp"))
    db6_ = body_of(sk6_, r"void UXGearCCRules::DealBits\(int32 B5, int32 BTune, int32 Ri\)") or ""
    dp6_ = body_of(sk6_, r"void UXGearCCRules::DealPre\(\)") or ""
    ps6_ = body_of(rd6_, r"int32 UXGearCCRules::RdmPreShow\(int32 Ri\)") or ""
    for nm_ in ("Rule5t", "RuleRi"):
        ws_ = [f for f in sorted(F) for _ in re.finditer(r"(?:->|\.)%s\s*(?:=[^=]|\|=|&=|\^=|\+=|-=)" % nm_, F[f])]
        if ws_ != ["XGearCCSkills.cpp"] or ("GS->%s = " % nm_) not in db6_:
            bad.append("口の写し %s へ書く所が、DealBits の中の 1 か所でない（今 %s）" % (nm_, "・".join(ws_) or "0 か所"))
    dc_ = {f: len(re.findall(r"\bDealBits\(", F[f])) for f in F if re.search(r"\bDealBits\(", F[f])}
    if dc_ != {"XGearCCRules.h": 1, "XGearCCSkills.cpp": 4}:   # 宣言 1 / 定義 1 + 技の回り 1 + 秒読みの枝 2（配る・0 へ戻す）
        bad.append("口の写しを配る口 DealBits( の呼び手がファイルごとの数と違う（今 %s）" % dc_)
    pc_ = {f: len(re.findall(r"\bDealPre\(", F[f])) for f in F if re.search(r"\bDealPre\(", F[f])}
    if pc_ != {"XGearCCRules.h": 1, "XGearCCSkills.cpp": 1, "XGearCCRules.cpp": 1} or not re.search(r"void UXGearCCRules::Tick\(float Dt\)\s*\{\s*if \(!bOn \|\| !GS\) \{ return; \}\s*if \(GS->Phase == EXGearCCPhase::Ended\) \{ return; \}\s*if \(GS->Phase == EXGearCCPhase::PreMatch\)\s*\{\s*AdoptLateJoiners\(\);\s*DealPre\(\);\s*if \(Now\(\) >= PreEndTime\) \{ StartPlaying\(\); \}\s*return;\s*\}", ru6_):
        bad.append("秒読みの枝が「途中で入った機体を載せる → DealPre → 出撃の判定 → 返る」の順でない・DealPre の呼び手が 1 か所でない")
    i0_, i1_, i2_ = dp6_.find("if (Ri == 0)"), dp6_.find("return;"), dp6_.find("DealBits(B5, BT, Ri);")
    z0_ = re.sub(r"if \(PreRi != 0\)\s*\{[^{}]*\}", "", dp6_[max(i0_, 0):max(i1_, 0)])   # 口 0 の枝から「もう配った後だけ 0 へ戻す」を除いた残り
    # 🔴 実装の監査 2 巡目の「後でよい」2-a・2-b: 枠を見せる口 RdmPreShow( の呼び手（宣言 1 / 定義 1 / 秒読みの枝 2 = 配る・0 へ戻す）・口を見る前に書かない・0 へ戻す枝は 覚え・写し・枠 の 3 つとも
    rp_ = {f: len(re.findall(r"\bRdmPreShow\(", F[f])) for f in F if re.search(r"\bRdmPreShow\(", F[f])}
    if ("const int32 Ri = (GXGearCCPreDeal != 0) ? XGearCCCfg::Ri() : 0;" not in dp6_ or not (0 <= i0_ < i1_ < i2_) or re.search(r"\bDealBits\(|\bRdmPreShow\(|\bRdmNet\(|\bNetSkill\b|\bHomes\b|GS->", z0_)
            or re.search(r"\bDealBits\(|\bRdmPreShow\(|\bRdmNet\(|\bNetSkill\b|\bHomes\b|GS->", dp6_[:max(i0_, 0)]) or rp_.get("XGearCCSkills.cpp", 0) > 2
            or {f: n_ for f, n_ in rp_.items() if f != "XGearCCSkills.cpp"} != {"XGearCCRules.h": 1, "XGearCCRedeem.cpp": 1}
            or not re.search(r"if \(PreRi != 0\)\s*\{\s*PreRi = 0;\s*DealBits\(0, 0, 0\);\s*const int32 N0 = RdmPreShow\(0\);", dp6_)):
        bad.append("DealPre が「口 0 = 何も書かずに返る（もう配った後だけ、覚え・写し・枠を 0 へ戻す）」の形でない・または枠を見せる口 RdmPreShow の呼び手が増えた（今 %s）= 口 0 の試合が前と違う" % rp_)
    ts6_ = body_of(sk6_, r"void UXGearCCRules::TickSkills\(float Dt\)") or ""
    if "const int32 B5 = XGearCCCfg::Skill5t() & 255, BT = TuneNow();" not in dp6_ or "R5t = XGearCCCfg::Skill5t() & 255;" not in ts6_ or "RTune = TuneNow();" not in ts6_ or "\tRRi = XGearCCCfg::Ri();" not in ts6_ or "DealBits(R5t, RTune, RRi);" not in ts6_:
        bad.append("秒読みの間に配る口の値が、出撃の後の最初の回り（TickSkills）と同じ式でない = 出撃の瞬間に技や値が替わる")
    cw6_ = body_of(rd6_, r"int32 UXGearCCRules::RdmCfgWant\(\) const") or ""
    for nm_, b_ in (("DealBits", db6_), ("DealPre", dp6_), ("RdmPreShow", ps6_), ("RdmCfgWant", cw6_)):
        if not b_:
            bad.append("%s の本体が読めない（見張りが空振りしている）" % nm_)
        elif re.search(r"\b(?:RRi|R5t|RTune|RdmS|bRdmCfgRead|bRdmWasOn|bRdmStartGiven|RdmCfgV|RdmLastSec)\b", b_):
            bad.append("%s が規則の控え（RRi・R5t・RTune・RdmS・ストアの回りの旗）に触っている = 出撃の後の順・枠の置き方・入りの始まりが動く" % nm_)
    if "const uint32 Sl = (PreSlots != 0) ? PreSlots : SlotPack(S);" not in rd6_ or {f: len(re.findall(r"\bRdmNet\(", F[f])) for f in F if re.search(r"\bRdmNet\(", F[f])} != {"XGearCCRules.h": 1, "XGearCCRedeem.cpp": 5} or "RdmNet(P, !bShow, V);" not in ps6_:   # 定義 1 + 始め 1 + 口が切られた 1 + 秒読みの間に見せる 1 + 毎回り 1
        bad.append("秒読みの間に見せる枠が、持ち主だけの欄へ書くただ 1 つの口 RdmNet を通る形でない（呼び手 = 始め・切られた・見せる・毎回り）")
    if ("const bool bPre = (Gs->Phase == EXGearCCPhase::PreMatch) && (GXGearCCPreGate & 1) != 0;" not in pw6_ or "if (U.Slot[k] != 0 && !bPre)" not in pw6_ or "if (U.Slot[U.HovSlot] != 0 && !bPre)" not in pw6_
            or not re.search(r"if \(bPre\) \{ bUse = false; bBuy = false; Item = 0; \}\s*\n\s*Move->bRdmUse = bUse;", pw6_)):
        bad.append("買う入力の秒読みの門（数字キー・R の画面の左・上りの 3 欄）が抜けている = 出撃の前に長押しが始まる")
    if "const bool bPreSc = (GXGearCCPreGate & 2) != 0 && GSa && GSa->RuleRi != 0 && GSa->Phase == EXGearCCPhase::PreMatch;" not in pw6_ or "&& !bPreSc && !IsFrozenByShell();" not in pw6_:
        bad.append("スコープの秒読みの門が無い・または口 0（RuleRi 0）でも効く形になっている")
    for nm_, v_, t_ in (("GXGearCCPreDeal", 1, sk6_), ("GXGearCCPreGate", 7, pw6_)):
        if not re.search(r"#if !UE_BUILD_SHIPPING\s*\nstatic int32 %s = %d;\s*\n[^#]*#else\s*\nstatic const int32 %s = %d;\s*\n#endif" % (nm_, v_, nm_, v_), t_):
            bad.append("陰性対照の口 %s が、出荷の版で %d（入）に固定されていない・または既定が入でない" % (nm_, v_))
    ri6_ = [m_.start() for m_ in re.finditer(r"\bGXGearCCRi\s*=[^=]", cf6_)]
    if len(ri6_) != 1 or "static int32 GXGearCCRi = 63;" not in cf6_ or "int32 Ri() { return GXGearCCRi & 63; }" not in cf6_ or _guard(cf6_, ri6_[0]):   # 🔴 C-479 の宿題
        bad.append("口 xgear.CCRi の既定が「63 の 1 か所（出荷の版でも同じ）」でない")
    rc_ = sorted(f for f in F if re.search(r"\bXGearCCCfg::Ri\(\)", F[f]))
    if rc_ != ["XGearCCGameMode.cpp", "XGearCCSkills.cpp"]:   # サーバーの規則と、開発の版のリグの記録だけ。手元は配られた写し（RiOf）を読む
        bad.append("口 xgear.CCRi の値 Ri() を直に読むファイルが、サーバーの 2 つでない（今 %s）= 手元は配られた写しを読む" % "・".join(rc_))
    # 🔴 実装の監査 1 巡目（net_audit_ri1_s5c_impl1.md）の「後でよい」1 の受け: 消しても・足しても素通りした字 = 口 16 の門・見せる行・配った口の覚え・控えの書き手の数・枠を置く口の呼び手・HUD の門・出撃で閉じる枝
    hu6_, hl6_ = F.get("XGearCCHUD.cpp", ""), F.get("XGearCCHUDLook.cpp", "")
    if ("const bool bShow = (Ri & 16) != 0;" not in ps6_ or "bShow && k < 3" not in ps6_
            or not re.search(r"const uint8 Cfg = bShow \? uint8\(RdmCfgWant\(\)\) : uint8\(0\);\s*if \(GS->RdmCfg != Cfg\) \{ GS->RdmCfg = Cfg; \}", ps6_)):   # 2 巡目の軽い物: 値段の組も同じ門で書く
        bad.append("RdmPreShow の口 16 の門（bShow）が無い・または値段の組を書いていない = 口 16 が切の組（8・15・47）でも枠を見せる / 出撃の前と後で値段が替わる")
    if (not re.search(r"DealBits\(B5, BT, Ri\);\s*const int32 N = RdmPreShow\(Ri\);", dp6_) or "\tPreRi = Ri;\n" not in dp6_ or "const int32 Cfg = RdmCfgWant();" not in rd6_
            or "RdmLineOf(P, k, Line, Ri)" not in ps6_ or len(re.findall(r"\breturn\b", ps6_)) != 2):   # 3 巡目 3・4: 毎回り見せる・早く返らない・並びと値段の組が出撃の後と同じ式
        bad.append("DealPre が初めの枠を毎回り見せていない・配った口を覚えていない・または見せる枠と値段の組が、出撃の後と同じ式でない")
    w3_ = {"XGearCCRules.h": 1, "XGearCCRules.cpp": 1, "XGearCCSkills.cpp": 1}
    for nm_, want_ in (("RRi", {"XGearCCRules.h": 1, "XGearCCSkills.cpp": 1}), ("R5t", w3_), ("RTune", w3_)):
        g_ = {f: len(re.findall(r"\b%s\s*(?:=[^=]|\|=|&=|\^=|\+=|-=)" % nm_, F[f])) for f in F}
        g_ = {f: n_ for f, n_ in g_.items() if n_}
        if g_ != want_:
            bad.append("規則の控え %s の書き手がファイルごとの数と違う（今 %s・線 %s）= 出撃の後の順がずれる" % (nm_, g_, want_))
    ss_ = {f: len(re.findall(r"\bRdmSlotsStep\(", F[f])) for f in F if re.search(r"\bRdmSlotsStep\(", F[f])}
    if ss_ != {"XGearCCRules.h": 1, "XGearCCRedeem.cpp": 2}:   # 宣言 1 / 定義 1 + ストアの毎回り 1
        bad.append("枠を置く口 RdmSlotsStep( の呼び手がファイルごとの数と違う（今 %s）= 秒読みの間に規則の控えへ枠を置く道" % ss_)
    if ("GsTune->Phase != EXGearCCPhase::PreMatch" not in hu6_ or "U.WaitKind = bPre ? 3 :" not in pw6_
            or any(s_ not in hl6_ for s_ in ("const bool bPreS = G->Phase == EXGearCCPhase::PreMatch;", "if (bPreS && !bOpen) {", "if (!bPreS) {", "S.WaitKind != 3)",   # 2 巡目 2-d: 1 つ目 = 門の定義
                                             "&& !bKitNo && !bPreS;", "&& !bOpen && !bPreS)", "if (bPreS) { H4Text(Canvas, Tx,", "bPreS ? TEXT(", "(bPreS && bFresh && S.WaitKind == 3 && S.WaitSlot == k)"))):
        bad.append("秒読みの間の HUD の門（門の定義・サポートの Q の合図・理由の字・枠の暗さ・+N/s・出撃をまたぐ字・画面の字・横揺れ）が抜けている = 出撃の前後に嘘の字や音が出る")
    if (not re.search(r"const bool bPreNow = Gs->Phase == EXGearCCPhase::PreMatch;\s*const bool bDeployClose = U\.bWasPre && !bPreNow && U\.bOpen && \(GXGearCCPreGate & 4\) != 0;\s*U\.bWasPre = bPreNow;\s*if \(bDeployClose\) \{ U\.bOpen = false;", pw6_)
            or "if (Pr[3] && !bDeployClose)" not in pw6_):   # 2 巡目 2-c（定義と順）・2-e（同じ回りの R）
        bad.append("秒読みの間に開いた R の画面を出撃の瞬間に閉じる枝が無い・順が違う・同じ回りの R で開き直す = 暗い画面・止まった照準で試合が始まる")
    # 2 巡目の軽い物: 負の秒で動くリグ 2 つ = 1 つは出荷の版に無い・1 つは出荷の版で使えない旗（ECVF_Cheat）+ スタンドアロンの撮る口 17 だけ
    so6_, gm6_ = F.get("XGearCCSoundRole.cpp", ""), F.get("XGearCCGameMode.cpp", "")
    i6_ = so6_.find('TEXT("xgear.CCRoleScriptFile")')
    if (i6_ < 0 or not _guard(so6_, i6_) or not re.search(r'TEXT\("xgear\.CCShotStartSec"\), GXGearCCShotStartSec, TEXT\("[^"]*"\), ECVF_Cheat\);', gm6_)
            or not re.search(r"GXGearCCShotPair == 17 && GXGearCCShotStartSec < 0\.f && [^;{]*GetNetMode\(\) == NM_Standalone", gm6_)):
        bad.append("負の秒のリグ（xgear.CCRoleScriptFile・xgear.CCShotStartSec）が、出荷の版で使えない形でない")
    rows.append({"key": "n10_pre_deal", "rule": "N-1・N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "RI1 段 5c A: 出撃の前の秒読みの間の配り方（書く所 1 つ・順・口 0 = 何も書かない・規則の控えに触らない・持ち主だけの欄の口 1 つ）・買えない門・スコープの門・陰性対照の口の固定・口 xgear.CCRi の既定と読み手", "where": bad[:6]})
    # 🔴 RI1 段 5a（DESIGN_ri1.md §16.19 K・L）: ノイズビーコン = 手元が「読めなくする」だけ（規則は変えない・嘘の数を出さない）
    bad = []
    jam_ = {f: len(re.findall(r"XGearCCJam::", F[f])) for f in F if "XGearCCJam::" in F[f]}
    srvj_ = sorted(f for f in jam_ if re.match(r"XGearCC(Rules|Skills\w*|Redeem|Movement|Bot\w*|GameMode|GameState|Net|Tuning)\.", f))
    if {f: n_ for f, n_ in jam_.items() if f not in srvj_} != RD_JAM:
        bad.append("ノイズの口 XGearCCJam:: を呼ぶ所がファイルごとの数と違う（今 %s・線 %s）" % (jam_, RD_JAM))
    if srvj_:
        bad.append("規則・bot・運動のファイルがノイズの口を読んでいる = %s（ノイズは手元の見えだけ = サーバーの決めを変えない）" % "・".join(srvj_))
    raw4_ = sorted(f for f in F if not f.startswith("XGearCCTest") and re.search(r"RdmFx\s*&\s*4", F[f]))
    if raw4_ != ["XGearCCPawn.cpp"]:
        bad.append("ノイズのビット（RdmFx & 4）を直に読む所 = %s（機体が口へ写す 1 か所だけのはず）" % "・".join(raw4_))
    if "if (IsLocallyControlled() && IsPlayerControlled() && GetNetMode() != NM_DedicatedServer) { XGearCCJam::SetLocal((NetSkill.RdmFx & 4) != 0 && !bDead); }" not in F.get("XGearCCPawn.cpp", ""):
        bad.append("ノイズの口へ写す行が「手元で操る人の機体・描くプロセス・生きている間」の形でない（bot の機体・ほかの人の機体のビットで自分の画面が止まる）")
    sp_ = {f: len(re.findall(r"(?:->|\.)Spotted\b", F[f])) for f in F if re.search(r"(?:->|\.)Spotted\b", F[f])}
    mk_ = {f: len(re.findall(r"(?:->|\.)Marks\b", F[f])) for f in F if re.search(r"(?:->|\.)Marks\b", F[f])}
    if sp_ != RD_SPOT or mk_ != RD_MARK:
        bad.append("味方だけの器の「見えている敵・印」を口を通さずに直に読む所が線と違う（見えている敵 今 %s・線 %s ｜ 印 今 %s・線 %s）= 手元の読み手は XGearCCJam::Seen / Marks を通る" % (sp_, RD_SPOT, mk_, RD_MARK))
    rows.append({"key": "n10_rdm_jam", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "ノイズビーコン（RI1 段 5a）: 手元の読み手は口 XGearCCJam:: を通る（ファイルごとの数）・規則と bot と運動は口を読まない・ビットを口へ写すのは機体の 1 行（手元で操る人・生きている間）・器を直に読む手元のファイル 0", "where": bad[:6]})
    # 🔴 RI1 段 5a（§16.19 K）: 置く物の区画（種類 9・10）= 全員に届くのは 位置・半径・終わり・チーム。センサーが映した敵は「味方だけの器」へ（規則の見えの回りの 1 行）
    bad = []
    kw_ = {f: sorted(set(m_.group(1).strip() for m_ in re.finditer(r"\bFd\.Kind\s*=\s*([\w()]+);", F[f]))) for f in F if re.search(r"\bFd\.Kind\s*=\s*[\w()]+;", F[f])}
    if kw_ != {"XGearCCSkills.cpp": ["1", "2", "3", "4", "5", "6", "7"], "XGearCCSkillsRi.cpp": ["8", "uint8(Kind)"]}:
        bad.append("区画の種類を書く所が線と違う（今 %s）= 新しい種類は docs/86 §6 と台帳に足してから" % kw_)
    pl_ = {f: len(re.findall(r"\bRdmPlaceField\(", F[f])) for f in F if re.search(r"\bRdmPlaceField\(", F[f])}
    if pl_ != RD_PLACE:
        bad.append("置く道 RdmPlaceField( の呼び手がファイルごとの数と違う（今 %s・線 %s）" % (pl_, RD_PLACE))
    if sorted(set(re.findall(r"\bRdmPlaceField\(\s*\w+\s*,\s*(\w+)", F.get("XGearCCRedeem.cpp", "")))) != ["10", "9"]:
        bad.append("置く道へ渡す種類が 9・10 でない（今 %s）" % sorted(set(re.findall(r"\bRdmPlaceField\(\s*\w+\s*,\s*(\w+)", F.get("XGearCCRedeem.cpp", "")))))
    se_ = {f: len(re.findall(r"\bRdmSensorSees\(", F[f])) for f in F if re.search(r"\bRdmSensorSees\(", F[f])}
    if se_ != RD_SEES:
        bad.append("センサーが映す道 RdmSensorSees( の呼び手がファイルごとの数と違う（今 %s・線 %s）= 呼ぶのは規則の見えの回り（味方だけの器へ書く所）だけ" % (se_, RD_SEES))
    if "if (!bSeen && (RRi & 32) != 0) { bSeen = RdmSensorSees(t, *E); }" not in F.get("XGearCCRules.cpp", ""):
        bad.append("センサーが映す行が「見通しで見えなかった敵・口 32」の形でない")
    if "if (E->IsCloaked() && RdmBugNow() != 19) { return false; }" not in F.get("XGearCCRedeem.cpp", ""):
        bad.append("センサーが透明の機体を映さない行が無い")
    if "if (F.Kind == 10 && int32(F.Team) != Team) { continue; }" not in F.get("XGearCCBotEye.cpp", ""):
        bad.append("bot の目が敵の監視センサーの範囲を写さない行が無い（bot だけが敵のセンサーの範囲を知る）")
    rows.append({"key": "n10_field_kinds", "rule": "N-10", "n": len(bad), "limit": 0, "ok": not bad, "what": "置く物の区画（RI1 段 5a・種類 9・10）: 種類を書く所・置く道の呼び手と渡す種類・センサーが映す道の呼び手（規則の見えの回りの 1 行 = 味方だけの器へ）・透明は映さない・bot の目は敵のセンサーの範囲を写さない", "where": bad[:6]})
    n, w = count(F, sorted(f for f in F if f.startswith("XGearCCBot")), r"\bShield\w*|\bShieldL\b|\bShieldSum\b|\bHitSeenSh\b|\bSentSh\b|\bFindSh\b|\bShieldBreak\w*\b|NetSkill\.Shield\b|\bShieldBrokeFoe\w*\b|\bBrokeAt\b|\bShieldSec\b|\bShieldAbsorbed\b|\bShieldAliveSec\b|(\.|->)Sh\b|\bMarkSh\w*\b|\bTargetSh\b")   # 監査 1 巡目 気づき 4: 割れた時刻・記録の欄・器の Sh も
    #   🔴 段 5a C: 名指しの 1 行だけは数えない = bot の目の「自分」の写し（FillSelf の Me）が、自分の持ち主だけの欄からシールドの余地を作る行（人の HUD の棒と同じ量）。
    #      その行が 1 つでない・ほかの形の読みが在る = 数える（陰性対照 _T5A2 = ほかの機体の欄を読む）
    own_ = "\t\tOut.ShRoom = FMath::Max(0.f, Ri::ShieldMax - float(Me->NetSkill.Shield));"
    eye_ = F.get("XGearCCBotEye.cpp", "")
    ln_ = [i for i, l in enumerate(eye_.split("\n"), 1) if l.startswith(own_)]
    if len(ln_) == 1:
        w = [x for x in w if x != "XGearCCBotEye.cpp:%d" % ln_[0]]
        n = len(w) if n <= 6 else n - 1
    row("n17_ri_shield_bot", "N-17", n, w, "bot の頭と目が、エナジーシールドの欄（サーバーの量・持ち主の欄・味方の器・当てた記録）を読む所（自分の余地の名指しの 1 行は除く）")
    return rows, {"rpcs": rpcs, "replicated": reps, "files": len(F)}


def show(rows, info, title):
    print("[NET-AUDIT] %s ｜ CC のファイル %d・口 %d・複製の変数 %d" % (title, info["files"], len(info["rpcs"]), len(info["replicated"])))
    ok = True
    for r in rows:
        ok = ok and r["ok"]
        print("  %s %-9s %-26s %3d（線 ≤ %d）%s%s" % ("✅" if r["ok"] else "🔴", r["rule"], r["key"], r["n"], r["limit"], r["what"],
                                              ("  ← " + " / ".join(r.get("where") or ["（理由の欄が無い = 道具の誤り）"])) if (not r["ok"] and r.get("where", True)) else ""))
    print("[NET-AUDIT] %s" % ("✅ 全部の行が線の内" if ok else "🔴 線を越えた行がある"))
    return ok


def _selftest_one(arg):
    """陰性対照 1 例: 写しに 1 つの破りを入れて見る。返り = (番号, 鍵, 数, 線の内か, 錨の誤りの字)"""
    ci, case, reg, tmp = arg
    key, fname, inject = case[0], case[1], case[2]
    after = case[3] if len(case) > 3 else None   # 🔴 段 5: 錨の後ろへ差し込む例（印の中の読み）
    mode = case[4] if len(case) > 4 else "after"   # 🔴 RI1 段 2: "replace" = 錨を inject に置き換える（行を抜く陰性対照）
    d = os.path.join(tmp, "%03d_%s" % (ci, key))   # 同じ鍵の例が 2 つ在ってよい（段 4 波 1）
    shutil.copytree(SRC, d, ignore=lambda _d, names: [n for n in names if not n.startswith("XGearCC")])
    try:
        if after is None:
            with io.open(os.path.join(d, fname), "a", encoding="utf-8") as fh:
                fh.write(inject)
        else:
            txt = io.open(os.path.join(d, fname), encoding="utf-8").read().replace("\r\n", "\n")
            if txt.count(after) != 1:
                return ci, key, -1, False, "錨が %d 個（%s）" % (txt.count(after), after.strip())
            io.open(os.path.join(d, fname), "w", encoding="utf-8", newline="\n").write(txt.replace(after, inject) if mode == "replace" else txt.replace(after, after + inject))
        rows, _i = audit(d, reg)
        r = next(x for x in rows if x["key"] == key)
        return ci, key, r["n"], r["ok"], ""
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest(reg, jobs=1):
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
            # 🔴 RI1 段 2（DESIGN_ri1.md §14.9・§14.14 a〜c）: 技 3 つの網の行
            ("n3_move_cvar_reads", "XGearCCStake.cpp", "\nstatic int32 GCCStakeTestKnob = 1;\n"),   # 監査 a: 杭の判定のファイルも運動の一覧で数える
            ("n3_ri_move_reads", "XGearCCStake.cpp", "\nstatic int32 _T46() { return XGearCCCfg::RiOf(nullptr); }\n"),   # 運動の側が技の口を読む
            ("n4_ri_stake_state", "XGearCCMovement.cpp", "", "Mine.StakeSlowPct == int32(S.StakeSlowPct) && ", "replace"),   # 照合から 1 欄を抜く
            ("n10_ri_owner_only", "XGearCCPawn.h", "\n\tUPROPERTY(Replicated) float OdUntil = 0.f;\n"),   # 全員向けの欄に書く
            ("n7_ri_heal_shot", "XGearCCCombatView8.cpp", "\nstatic void _T50(AXGearCCPawn* P) { P->HP += 250.f; }\n"),   # 手元で HP を書く
            ("n10_ri_decoy_copy", "XGearCCSkills.cpp", "", "D->HealSeq = Of->HealSeq; ", "replace"),   # 写しから 1 欄を抜く
            ("n17_ri_bot_reads", "XGearCCBotEye.cpp", "\nstatic bool _T49(const AXGearCCPawn* P) { return P->Sk.QLock.IsValid(); }\n"),   # bot がサーバーだけのロックを読む
            # 🔴 RI1 段 3: エナジーシールドの網の行
            ("n10_ri_shield", "XGearCCPawn.h", "\n\tUPROPERTY(Replicated) uint16 ShieldAll = 0;\n"),   # 全員向けの欄にシールドを書く
            ("n10_ri_shield", "XGearCCSkills.cpp", "if (!From || !Target || From->Team == Target->Team) { return; }", "if (!From || !Target || From->Team == Target->Team || Target->bIsDecoy) { return; }", "replace"),   # 分身にも送る
            ("n17_ri_shield_bot", "XGearCCBotEye.cpp", "\nstatic float _T51(const AXGearCCPawn* P) { return P->ShieldSum(); }\n"),   # bot の目がサーバーのシールドを読む
            ("n10_ri_shield_readers", "XGearCCPawn.cpp", "\nstatic uint16 _T54(const AXGearCCPawn* P) { return uint16(P->StatusBits | (P->ShieldSum() > 0.f ? 0x4000 : 0)); }\n"),   # 監査 2 巡目 h-1: 量を全員向けの欄へ詰める読み手
            ("n10_ri_shield_readers", "XGearCCSkills.cpp", "\nstatic void _T55(AXGearCCPawn* A, AXGearCCPawn* B) { A->ClientFoeHP(B, 0); }\n"),   # 監査 2 巡目 h-3: 3 つ目の呼び手
            ("n17_ri_shield_bot", "XGearCCBotBrain.cpp", "\nstatic int32 _T56(const AXGearCCPawn* P) { const auto& N = P->NetSkill; return int32(N.Shield); }\n"),   # 監査 2 巡目 h-4: 別名で読む
            ("n10_ri_shield", "XGearCCPawn.h", "\n\tUPROPERTY(Replicated)\n\tuint16 ShieldSeen = 0;\n"),   # 監査 1 巡目 気づき 4: UPROPERTY が前の行に在る宣言
            ("n17_ri_shield_bot", "XGearCCBotEye.cpp", "\nstatic float _T53(const FXGearCCSkillState::FFoeHpSlot& S) { return S.BrokeAt; }\n"),   # 監査 1 巡目 気づき 4: bot の目が割れた時刻を読む
            ("n10_ri_shield", "XGearCCTeamState.cpp", "(MarkShMode == 1 && (MarkHpMode == 1 || MarkHpMode == 2))", "(MarkShMode == 1 && (MarkHpMode == 1 || MarkHpMode == 2) && Now < M.HpEndTime)", "replace"),   # RI1 段 4 の頭: スキャンの印が切れた後も載せる
            ("n10_ri_shield", "XGearCCPawn.h", "\n\tUPROPERTY(Replicated) int16 SeenSh = -1;\n"),   # 全員向けの欄に印のシールド
            ("n10_ri_shield", "XGearCCSkills.cpp", "\nstatic void _T57(FXGearCCMark& M) { M.TargetSh = 5; }\n"),   # 器の外から書く
            ("n17_ri_shield_bot", "XGearCCBotEye.cpp", "\nstatic int32 _T58(const AXGearCCTeamState* T, const AXGearCCPawn* P) { return T->MarkSh(P, 0.f); }\n"),   # bot の目が印のシールドを読む
            ("n17_ri_shield_bot", "XGearCCBotBrain.cpp", "\nstatic int32 _T52(const AXGearCCPawn* Me, AXGearCCPawn* O) { const FVector2f* H = Me->HitSeenSh.Find(O); return H ? int32(H->X) : 0; }\n"),   # bot の頭が当てた記録のシールドを読む
            # 🔴 RI1 段 4 の頭・網の監査 1 巡目（道具の抜け 1〜5）の陰性対照
            ("n10_ri_shield", "XGearCCTeamState.cpp", "(MarkShMode == 1 && MarkHpMode != 0 && Now < M.HpEndTime)", "(MarkShMode == 1 && (MarkHpMode == 1 || MarkHpMode == 2) && Now < M.HpEndTime)", "replace"),   # 直し 3 の前の式（xgear.CCMarkHP 3 で HP は −1 のままシールドだけ載る）
            ("n10_ri_shield", "XGearCCSkills.cpp", "\nstatic void _T61(FXGearCCMark& M) { M.TargetSh += 5; }\n"),   # 器の外から += で書く
            ("n10_ri_mark_gate", "XGearCCSkills.cpp", "Ts->ServerMark(Tg, Now() + 0.5f, true);", "Ts->ServerMark(Tg, Now() + 0.5f, false);", "replace"),   # ドローンの張り付きの印を HP つきにする
            ("n10_ri_mark_gate", "XGearCCSkills.cpp", "\nstatic void _T59(UXGearCCRules* R, AXGearCCPawn* P) { R->MarkFor(0, P, 3.f, true); }\n"),   # HP を載せてよい印の呼び手が 1 つ増える
            ("n10_ri_mark_gate", "XGearCCSkills.cpp", "Ts->ServerSetHP(L, GXGearCCMarkHP, 1, Now());", "Ts->ServerSetHP(L, GXGearCCMarkHP, MarkShModeNow(), Now());", "replace"),   # 載せ方に定数を渡す（口が切でも載る）
            ("n10_ri_mark_gate", "XGearCCSkills.cpp", "if (It->bDead || It->Team == P->Team) { continue; }", "if (It->bDead || It->bIsDecoy || It->Team == P->Team) { continue; }", "replace"),   # スキャンが分身を飛ばさない
            ("n10_ri_mark_gate", "XGearCCTeamState.h", "UPROPERTY() int16 TargetSh = -1; UPROPERTY() uint16 ShLeft = 0;", "UPROPERTY() int16 TargetSh = -1;", "replace"),   # 印に別名の欄を足す（名前の型に当たらない名前）
            ("n10_ri_mark_gate", "XGearCCPawn.cpp", "\nstatic int32 _T60(const AXGearCCTeamState* T, const AXGearCCPawn* P) { return T->MarkSh(P, 0.f); }\n"),   # 印のシールドの読み手が増える
            ("n10_ri_mark_gate", "XGearCCSkills.cpp", "#if 1\n\tif (Target) { MarkFor(1 - FMath::Clamp(int32(Target->Team), 0, 1), Target, Sec, bWithHP); }", "#if !UE_BUILD_SHIPPING\n\tif (Target) { MarkFor(1 - FMath::Clamp(int32(Target->Team), 0, 1), Target, Sec, bWithHP); }", "replace"),   # RigMark の囲いを外す
            ("n10_ri_mark_gate", "XGearCCGameMode.cpp", "#if 1   // 網の監査 RI1 段 1d 直し 3: 撮るリグ wall:", "#if !UE_BUILD_SHIPPING   // 網の監査 RI1 段 1d 直し 3: 撮るリグ wall:", "replace"),   # リグ mark: の囲いを外す
            # 🔴 RI1 段 4（ストア）
            ("n10_rdm_store", "XGearCCBotEye.cpp", "\nstatic int32 _T5A1(const AXGearCCPawn* O) { return O->RdmS.Hash; }\n"),   # 段 5a C: bot の目がほかの機体の控え（残高）を読む
            ("n17_ri_shield_bot", "XGearCCBotEye.cpp", "\nstatic float _T5A2(const AXGearCCPawn* O) { return float(O->NetSkill.Shield); }\n"),   # 段 5a C: bot の目がほかの機体の持ち主だけの欄（シールド）を読む
            ("n10_rdm_store", "XGearCCBotBrain.cpp", "\nstatic void _T5A3(UXGearCCRules* R, AXGearCCPawn* P) { R->BotStore(P, 0, false); }\n"),   # 段 5a C: bot の頭が回す役の口を直に呼ぶ
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\tif (BuyItem >= 0) { RdmBuy(P, BuyItem, 1); }", "\tif (BuyItem >= 0) { RdmBuy(P, BuyItem, 0); }", "replace"),   # 段 5a C: bot が払わない旗で買う
            ("n10_rdm_store", "XGearCCHUD.cpp", "\nstatic int32 _T61(const AXGearCCPawn* P) { return P->RdmS.Hash; }\n"),   # 手元のファイルが規則の控え（サーバーの残高）を読む
            ("n10_rdm_store", "XGearCCTeamState.cpp", "\nstatic uint32 _T62(const AXGearCCPawn* P) { return P->NetSkill.RdmPouch; }\n"),   # 味方だけの器のファイルがポーチの欄を読む
            ("n10_rdm_store", "XGearCCSkills.cpp", "\nstatic void _T63(UXGearCCRules* R, AXGearCCPawn* P) { R->RdmBuy(P, 0, 0); }\n"),   # 買う道の呼び手が増える
            ("n10_rdm_store", "XGearCCTuning.h", "\nstatic const TCHAR* _T5D1() { struct FX { int32 A; const TCHAR* B; }; static const FX X = { 62, TEXT(\"t_now\") }; return X.B; }\n"),   # 段 5a D: 試しの行が戻る
            ("n10_rdm_store", "XGearCCMovement.h", "bPrevRdmUse = false; bRdmNeedRel = (RdmResetBug & 1) == 0;", "bPrevRdmUse = (RdmResetBug & 2) == 0; bRdmNeedRel = (RdmResetBug & 1) == 0;", "replace"),   # 段 5a D: 数え直しが V の「押している」を忘れる（前の形）
            ("n10_rdm_store", "XGearCCSkills.cpp", "\nstatic void _T5D2(UXGearCCMovement* M) { M->RdmResetBug = 3; }\n"),   # 段 5a D: 壊す口の欄を規則の外から書く
            # 🔴 RI1 段 5b（§16.20 K）の陰性対照
            ("n10_rdm_s5b", "XGearCCMovement.cpp", "\tif (bStepFill && false) { return; }\n\tconst bool bDown = bRdmUse && !bPrevPanV;", "\tif (bStepFill) { return; }\n\tconst bool bDown = bRdmUse && !bPrevPanV;", "replace"),   # A-1: 埋め・当て推量の刻みでも置く
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "if (RdmBugNow() == 31) { S.PanRejUntil = Now() + Tune::PanelRejectCdSec; }", "if (RdmBugNow() != 31) { S.PanRejUntil = Now() + Tune::PanelRejectCdSec; }", "replace"),   # 破り 1: 退けた後の歯止めが立たない
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "if (M->bPanVOn || Now() >= S.PanRejUntil) {", "if (M->bPanVOn && Now() >= S.PanRejUntil) {", "replace"),   # 破り 1: 歯止めの間も PanStock を戻す（🔴 段 5b の締め: 前の例は PanRejUntil の字を 1 つ消して「出る数」の条件にも当たっていた = 0 → 2 = 字の数を変えない形へ）
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "\nstatic void _T90(FXGearCCRdmState& S) { S.PanRejUntil = 0.f; }\n"),   # 段 5b の締め（監査 3 巡目の道具の穴）: 歯止めの控えの 3 つ目の書き手（出る数の条件だけに当たる）
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "\telse if (RdmBugNow() != 16) { Why = nullptr; }\n\tif (Why)\n\t{\n\t\tRdmPanelStepCancel(P);", "\telse if (RdmBugNow() != 16) { Why = PlaceWhy(P, L); }\n\tif (Why)\n\t{\n\t\tRdmPanelStepCancel(P);", "replace"),   # 規則が置ける場所を確かめない
            ("n10_rdm_s5b", "XGearCCMovement.h", "X(int32, PanStockGone)", "X(int32, PanStock)", "replace"),   # 状態の欄が一覧から漏れる（踏み直しで戻らない）
            ("n10_rdm_s5b", "XGearCCMovement.cpp", "(!bPanVOn || true)", "(!bPanVOn || Mine.PanStock == int32(S.PanV & 3))", "replace"),   # 照合が PanStock を比べない
            ("n10_rdm_s5b", "XGearCCPawn.cpp", "(XGearCCCfg::RiOf(GetWorld()) & 32) != 0 && UXGearCCMovement::PanVBug == 0;", "(XGearCCCfg::RiOf(GetWorld()) & 48) == 48 && UXGearCCMovement::PanVBug == 0;", "replace"),   # 口 16 を見ない
            ("n10_rdm_s5b", "XGearCCMovement.cpp", "\tif (bStepFill) { return; }\n\tconst bool bDown = bRdmUse && !bPrevPanV;\n\tbPrevPanV = bRdmUse;\n\tif (GetNetMode() == NM_Client) { return; }", "\tif (bStepFill) { return; }\n\tconst bool bDown = bRdmUse && !bPrevPanV;\n\tbPrevPanV = bRdmUse;", "replace"),   # 刻みが網の役を読む
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "if (bSkipPan && Item == 99) { continue; }", "if (bSkipPan && Item == 5) { continue; }", "replace"),   # 留めの道が加速パネルを飛ばさない（2 回 置く）
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "const uint8 SkipC = 3;", "const uint8 SkipC = 0;", "replace"),   # 砂時計を飛ばす形が残る
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "if (Iw && false) { S.SlotWas[k] = 0; S.SlotStuck[k] = 0; ++S.SlotStateDropN; bMoved = true; }", "if (Iw && (Iw->Flags & (Rdm::FAliveSlot | Rdm::FDeadSlot)) != 0 && !bWasIn) { S.SlotWas[k] = 0; S.SlotStuck[k] = 0; ++S.SlotStateDropN; bMoved = true; }", "replace"),   # 空の 5 秒を捨てない
            ("n10_rdm_s5b", "XGearCCGameMode.cpp", "if (It->IsPlayerControlled() && GXGearCCRole >= 0 && !false)", "if (It->IsPlayerControlled() && GXGearCCRole >= 0 && !bRoleLock)", "replace"),   # 出荷の版の配り直しの錠を見ない
            ("n10_rdm_s5b", "XGearCCBotBrain.cpp", "if ((W.BitsRi & 64) == 0 && W.bInPlay && M.SwapDeaths > 0", "if ((W.BitsRi & 32) == 0 && W.bInPlay && M.SwapDeaths > 0", "replace"),   # bot の頭が乗り換えを頼む
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", 'case 12: return TEXT("置けない");', 'case 12: return TEXT("透明の間は置けない");', "replace"),   # 理由の字
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "(bNoState || !P || true)", "(bNoState || !P || Rdm::SlotStateOk(It, P->bDead))", "replace"),   # A-2: 枠 2 が状態の旗を見ない（交互へ戻る）
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "else if ((It->Flags & Rdm::FDeadSlot) != 0 && !P->bDead && Bug != 0) { Why = 10; }", "else if ((It->Flags & Rdm::FDeadSlot) != 0 && !P->bDead && Bug != 14) { Why = 10; }", "replace"),   # A-2: 壊す口の番号がずれる（出荷の版 = 口 0 = 生きていても買える）
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "else if (Item == 4 && bToPouch && bKitHave && Bug == 28) { Why = 11; }", "else if (Item == 4 && bToPouch && bKitHave && Bug != 28) { Why = 11; }", "replace"),   # A-3: キットを何個でも持てる
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "return (RdmCanPlace(P)) || RdmBugNow() == 16;\n\tdefault:", "return (RdmCanPlace(P) && (!P->IsCloaked() || RdmBugNow() == 29)) || RdmBugNow() == 16;\n\tdefault:", "replace"),   # A-5: 透明の間でも置ける
            ("n10_rdm_s5b", "XGearCCGameMode.cpp", "\t\tif (bLive && false)\n", "\t\tif (bLive)\n", "replace"),   # A-7: 人のロールの依頼が試合中に通る
            ("n10_rdm_s5b", "XGearCCBots.cpp", "if (B.Cmd.WantRole >= 0 && (GS->RuleRi & 64) != 0) { ++RoleSwapClosed; B.Cmd.WantRole = -1; }", "if (B.Cmd.WantRole >= 0 && (GS->RuleRi & 32) != 0) { ++RoleSwapClosed; B.Cmd.WantRole = -1; }", "replace"),   # A-7: bot の乗り換えの歯止めが外れる
            ("n10_rdm_s5b", "XGearCCRedeem.cpp", "#if 0\nstatic const int32 GXGearCCRdmPrice = 0;", "#if UE_BUILD_SHIPPING\nstatic const int32 GXGearCCRdmPrice = 0;", "replace"),   # A-8: 出荷の版で値段の口が開く
            ("n10_rdm_s5b", "XGearCCHUDLook.cpp", "const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100 && !bNoTgt);", "const bool bUltReady = (k == 2 && Me->NetSkill.Ult >= 100 && !bNoTgt && !bNoSig);", "replace"),   # A-4: ノイズの中で「使える」に見せる
            ("n10_rdm_store", "XGearCCRedeem.cpp", "M->bRdmNeedRel = true; M->RdmRelItem = M->RdmHoldItem; ++RdmStateRelN;", "M->bRdmNeedRel = true; M->RdmRelItem = 0; ++RdmStateRelN;", "replace"),   # A-2（F11 b）: 状態の替わりの「離すまで数えない」が、品の番号の替わりで解ける形になる
            ("n10_rdm_jam", "XGearCCRules.cpp", "\nstatic bool _T5J1() { return XGearCCJam::Local(); }\n"),   # 段 5a: 規則がノイズの口を読む（サーバーの決めが手元のノイズで変わる）
            ("n10_rdm_jam", "XGearCCHUD.cpp", "\nstatic bool _T5J2(const AXGearCCPawn* P) { return (P->NetSkill.RdmFx & 4) != 0; }\n"),   # 段 5a: 手元のファイルがビットを直に読む
            ("n10_rdm_jam", "XGearCCHUDLook.cpp", "\nstatic int32 _T5J3(const AXGearCCTeamState* Ts) { return Ts->Spotted.Num(); }\n"),   # 段 5a: 手元の見えが器を直に読む（ノイズで止まらない読み手）
            ("n10_rdm_jam", "XGearCCPawn.cpp", "if (IsLocallyControlled() && GetNetMode() != NM_DedicatedServer) { XGearCCJam::SetLocal((NetSkill.RdmFx & 4) != 0 && !bDead); }", "if (IsLocallyControlled() && IsPlayerControlled() && GetNetMode() != NM_DedicatedServer) { XGearCCJam::SetLocal((NetSkill.RdmFx & 4) != 0 && !bDead); }", "replace"),   # 段 5a: bot の機体のビットで口が立つ
            ("n10_field_kinds", "XGearCCSkills.cpp", "\nstatic void _T5K1(FXGearCCField& Fd) { Fd.Kind = 10; }\n"),   # 段 5a: 置く道の外で種類 10 を書く
            ("n10_field_kinds", "XGearCCGameState.cpp", "\nstatic bool _T5K2(UXGearCCRules* R, const AXGearCCPawn* E) { return R->RdmSensorSees(0, E); }\n"),   # 段 5a: センサーが映す道の呼び手が増える（全員に届く器の側）
            ("n10_field_kinds", "XGearCCBotEye.cpp", "if (F.Kind == 10) { }", "if (F.Kind == 10 && int32(F.Team) != Team) { continue; }", "replace"),   # 段 5a: bot の目が敵のセンサーの範囲を写す
            ("n10_field_kinds", "XGearCCRedeem.cpp", "if (E->IsCloaked() && RdmBugNow() != 99) { }", "if (E->IsCloaked() && RdmBugNow() != 19) { return false; }", "replace"),   # 段 5a: センサーが透明を映す
            ("n10_rdm_store", "XGearCCRedeem.cpp", "const uint8 Bg = uint8(3);", "const uint8 Bg = uint8((RdmBugNow() == 22 ? 1 : 0) | (RdmBugNow() == 24 ? 2 : 0));", "replace"),   # 段 5a D: 壊す口の欄に定数（出荷の版でも壊れる）
            ("n10_rdm_store", "XGearCCRedeem.cpp", "#endif\nstatic int32 GXGearCCRdmBug = 0;", "static int32 GXGearCCRdmBug = 0;", "replace"),   # 試しの口の 1 つ（xgear.CCRdmBug）が出荷の版の囲いの外に出る
            ("n10_rdm_store", "XGearCCNet.h", "\tint32 Hash = 0; UPROPERTY() uint8 Spare9 = 0;\n\tUPROPERTY() uint32 RdmPouch = 0;", "\tUPROPERTY() int32 Hash = 0;\n\tUPROPERTY() uint32 RdmPouch = 0;", "replace"),   # 残高の欄が器から外れる
            ("n10_rdm_store", "XGearCCRules.cpp", "\tif (true) { TickRedeem(Dt); }", "\tif ((RRi & 16) != 0) { TickRedeem(Dt); }", "replace"),   # 口の門を外す
            ("n10_rdm_store", "XGearCCSkills.cpp", "\nstatic void _T64(UXGearCCMovement* M) { M->RdmHoldN = 0; }\n"),   # 2 巡目 気づき 10 d: 長押しの数えを別のファイルが書く
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\t\tif (M->RdmFullItem != 0 || M->RdmHoldN >= Rdm::HoldSteps)\n", "\t\tif (M->RdmFullItem != 0)\n", "replace"),   # 2 巡目 破り 1: 規則が回りごとに数を 96 と比べる形に戻る
            ("n10_rdm_store", "XGearCCMovement.cpp", "\t\t\telse { ++RdmFullBusyN; }\n\t\t\tRdmHoldN = 0; RdmHoldGuessN = 0;\n", "\t\t\telse { ++RdmFullBusyN; }\n\t\t\tbRdmNeedRel = true; RdmHoldN = 0; RdmHoldGuessN = 0;\n", "replace"),   # 留めた後に「離すまで数えない」を立てない = 押しっぱなしで 2 回決まる
            ("n10_rdm_store", "XGearCCSkills.cpp", "\nstatic void _T67(UXGearCCMovement* M) { M->RdmReset(); }\n"),   # 3 巡目 気づき 4: 留めを消す新しい呼び手
            ("n10_rdm_store", "XGearCCRedeem.cpp", "M->RdmHoldGuessN = 0; M->RdmMeterZero();\n", "M->RdmHoldGuessN = 0; M->RdmDropFull();\n", "replace"),   # 4 巡目: 変わり目の回りの「留めを捨てる」を別の名前の呼びに取り替える（合計の数は同じ）
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\nstatic void _T69(UXGearCCRules* R) { AXGearCCGameState* G2 = nullptr; (void)G2; (void)R; }\n"),   # 4 巡目: GameState を別の名前の指し手に取る
            ("n10_rdm_store", "XGearCCMovement.cpp", "\tbStepReal = false; bStepReal |= false;   // 次の刻みは、入力を置く所が立て直す\n", "\tbStepReal = false;   // 次の刻みは、入力を置く所が立て直す\n", "replace"),   # 4 巡目: |= の代入
            ("n10_rdm_store", "XGearCCMovement.cpp", "\tbStepReal = bRdmBuy;   // 次の刻みは、入力を置く所が立て直す\n", "\tbStepReal = false;   // 次の刻みは、入力を置く所が立て直す\n", "replace"),   # 3 巡目 気づき 4: 本物の刻みの印に式を代入する
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\nstatic void _T68(UXGearCCRules* R, int32 i) { R->GS->Points[i] = 0; }\n"),   # 3 巡目 気づき 4: 全員向けの欄の添字への書き
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\nstatic void _T65(UXGearCCRules* R) { R->GS->RuleRi = 0; }\n"),   # 2 巡目 気づき 10 b: ストアの規則のファイルが全員向けの別の欄へ書く
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\nstatic int32 _T66 = 0;\nstatic FAutoConsoleVariableRef _T66c(TEXT(\"xgear.CCRdmNew\"), _T66, TEXT(\"x\"));\n"),   # 2 巡目 気づき 10 c: 一覧に無いストアの口
            # 🔴 RI1 段 4b（§16.18 B・H）
            ("n10_rdm_store", "XGearCCTeamState.cpp", "\nstatic uint32 _T70(const AXGearCCPawn* P) { return P->NetSkill.RdmSlots; }\n"),   # 味方だけの器のファイルが枠の欄を読む
            ("n10_rdm_store", "XGearCCGameState.cpp", "\nstatic uint8 _T71(const AXGearCCPawn* P) { return P->NetSkill.RdmFx; }\n"),   # 全員向けの器のファイルが砂時計の効果の欄を読む
            ("n10_rdm_store", "XGearCCSkills.cpp", "\nstatic int32 _T72() { return XGearCC::Rdm::BuyNoSlot; }\n"),   # 枠を見ない旗が出荷の版の囲いの外に出る
            ("n10_rdm_store", "XGearCCRedeem.cpp", "#else\n\tconst bool bNoSlot = (Flags & 2) != 0;\n", "#else\n\tconst bool bNoSlot = false;\n", "replace"),   # 枠を見ない旗が出荷の版でも読まれる
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\telse if (false) { Why = 9; }\n", "\telse if (!bNoSlot && SlotK < 0 && Bug != 8) { Why = 9; }\n", "replace"),   # 枠に出ていない品を退けない（枠が見えの近道に戻る）
            ("n10_rdm_store", "XGearCCMovement.cpp", "\telse if (bRdmNeedRel && !(RdmRelItem != 0 && RdmItem != RdmRelItem)) { }   //", "\telse if (bRdmNeedRel && !(bReal && RdmRelItem != 0 && RdmItem != RdmRelItem)) { }   //", "replace"),   # F-3: 推しの刻みでも解く（決まりの外の刻みで数え直す）
            ("n10_rdm_store", "XGearCCMovement.cpp", "\t\t\tRdmRelItem = uint8(RdmHoldItem * 0);   //", "\t\t\tRdmRelItem = RdmHoldItem;   //", "replace"),   # F-3: 決めた時の品の番号を留めない（同じ品を押し続けて 2 回決まる）
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\tif (P->NetSkill.RdmSlots != Sl) { P->NetSkill.RdmSlots = Sl; P->NetSkill.RdmSlots |= 0; }\n", "\tif (P->NetSkill.RdmSlots != Sl) { P->NetSkill.RdmSlots = Sl; }\n", "replace"),   # 枠の欄へ書く所が 2 つになる
            ("n10_rdm_store", "XGearCCRules.cpp", "\t\tRdmPre();\n\t\tif (Now() >= PreEndTime) { StartPlaying(); }", "\t\tif (Now() >= PreEndTime) { StartPlaying(); }", "replace"),   # 秒読みの枝に、規則の控えへの枠の置きが戻る
            # 🔴 実装の監査 1 巡目（3-3・3-5）
            ("n10_rdm_store", "XGearCCMovement.h", "bRdmNeedRel = (RdmResetBug & 1) == 0; bStepReal = false; RdmRelItem = RdmRelItem; }", "bRdmNeedRel = (RdmResetBug & 1) == 0; RdmRelItem = 0; bStepReal = false; }", "replace"),   # 3-3: 留めを消す口が決めた品の番号を戻さない
            ("n10_rdm_store", "XGearCCMovement.cpp", "(bReal && RdmItem != RdmRelItem)) { }   //", "(bReal && RdmRelItem != 0 && RdmItem != RdmRelItem)) { }   //", "replace"),   # 3-3: 決めた品が無くても（0）品の番号の替わりで解く
            ("n10_rdm_store", "XGearCCRedeem.cpp", "\tif (P->NetSkill.RdmFx != Fx) { P->NetSkill.RdmFx = Fx; P->NetSkill.RdmFx |= 0; }\n", "\tif (P->NetSkill.RdmFx != Fx) { P->NetSkill.RdmFx = Fx; }\n", "replace"),   # 3-5: 砂時計の効果の欄へ書く所が 2 つになる
            ("n10_rdm_store", "XGearCCRedeem.cpp", "RdmBuy(P, Item, 2);", "RdmBuy(P, Item, 0);", "replace"),   # 3-5: 人の長押しに「枠を見ない旗」が付く
            ("n10_rdm_store", "XGearCCTestRi.cpp", "\nstatic int32 _T75() { return XGearCC::Rdm::BuyNoSlot; }\n"),   # 3-5: 規則の台本の、出荷の版で空になる囲いの後ろに書く
            ("n10_rdm_store", "XGearCCHUD.cpp", "\nstatic float _T76(const FXGearCCRdmState& S) { return S.SlotAt[0]; }\n"),   # 2 巡目 W-1: 手元のファイルが空の 5 秒の時刻（SlotAt）を読む
            ("n10_rdm_store", "XGearCCTuning.h", "\nnamespace XGearCC { namespace Rdm { constexpr int32 BuyNoSlotB = BuyNoSlot; } }\n"),   # 2 巡目 W-1: 枠を見ない旗の定義のファイルに 2 つ目の読み
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T64(AXGearCCGameState* G) { G->RdmCfg = 1; }\n"),   # 手元が値段の組を書く
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T65(AXGearCCPawn* P) { P->RdmS.Hash += 100; }\n"),   # 手元が残高を書く
            ("n1_server_only_writes", "XGearCCSkills.cpp", "\nstatic void _T66(AXGearCCPawn* P) { FXGearCCRdmState& S = P->RdmS; (void)S; }\n"),   # 購入のファイルの外が、控えを書ける形で取る
            ("n1_server_only_writes", "XGearCCHUD.cpp", "\nstatic void _T67(AXGearCCPawn* P) { P->NetSkill.Hash = 99999; }\n"),   # 手元が持ち主の欄を書く
            # 🔴 RI1 段 5c A（DESIGN_ri1.md §16.21 H）: 出撃の前の秒読みの間の配り方と門
            ("n10_pre_deal", "XGearCCRules.cpp", "\nstatic void _T5C1(AXGearCCGameState* G) { G->RuleRi = 63; }\n"),   # 写しへ書く所が 2 つになる
            ("n10_pre_deal", "XGearCCRules.cpp", "\t\t(void)0;", "\t\tDealPre();", "replace"),   # 秒読みの枝が配らない（前の形に戻る）
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tconst int32 Ri = XGearCCCfg::Ri() | 16;\n", "\tconst int32 Ri = (GXGearCCPreDeal != 0) ? XGearCCCfg::Ri() : 0;\n", "replace"),   # 口 0 でも配る
            ("n10_pre_deal", "XGearCCSkills.cpp", "\t\tif (!bPreSaid) { RdmPreShow(16); bPreSaid = true;", "\t\tif (!bPreSaid) { bPreSaid = true;", "replace"),   # 口 0 の枝が枠を見せる
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tbRdmWasOn = true;\n\tDealBits(B5, BT, Ri);\n", "\tDealBits(B5, BT, Ri);\n", "replace"),   # 規則の控えに触る（ストアの最初の回りの始め直しが飛ぶ。RRi へ書く形は下の d1 = 書き手の数）
            ("n10_pre_deal", "XGearCCRedeem.cpp", "\t\tP->RdmS.Slot[0] = uint8(V);\n\t\tRdmNet(P, !bShow, V);\n", "\t\tRdmNet(P, !bShow, V);\n", "replace"),   # 見せるだけでなく規則の枠を置く
            ("n10_pre_deal", "XGearCCRedeem.cpp", "\tconst uint32 Sl = SlotPack(S);   //", "\tconst uint32 Sl = (PreSlots != 0) ? PreSlots : SlotPack(S);   //", "replace"),   # 見せる枠が欄へ届かない
            ("n10_pre_deal", "XGearCCPawn.cpp", "if (false) { bUse = false; bBuy = false; Item = 0; }", "if (bPre) { bUse = false; bBuy = false; Item = 0; }", "replace"),   # 上りの 3 欄の門が抜ける
            ("n10_pre_deal", "XGearCCPawn.cpp", "if (U.Slot[k] != 0)\n", "if (U.Slot[k] != 0 && !bPre)\n", "replace"),   # 数字キーの長押しが出撃の前に始まる
            ("n10_pre_deal", "XGearCCPawn.cpp", "const bool bPreSc = (GXGearCCPreGate & 2) != 0 && GSa && GSa->Phase == EXGearCCPhase::PreMatch;", "const bool bPreSc = (GXGearCCPreGate & 2) != 0 && GSa && GSa->RuleRi != 0 && GSa->Phase == EXGearCCPhase::PreMatch;", "replace"),   # スコープの門が口 0 でも効く
            ("n10_pre_deal", "XGearCCSkills.cpp", "#else\nstatic int32 GXGearCCPreDeal = 1;\n#endif", "#else\nstatic const int32 GXGearCCPreDeal = 1;\n#endif", "replace"),   # 陰性対照の口が出荷の版に残る
            ("n10_pre_deal", "XGearCCCfg.cpp", "static int32 GXGearCCRi = 0;", "static int32 GXGearCCRi = 63;", "replace"),   # 口の既定が 0 に戻る（C-479）
            ("n10_pre_deal", "XGearCCHUD.cpp", "\nstatic int32 _T5C13() { return XGearCCCfg::Ri(); }\n"),   # 手元のファイルがサーバーの口を直に読む
            # 実装の監査 1 巡目の「後でよい」1 の a〜f（条件 1 つに 1 例ずつ・HUD の門は 5 つの字を 1 つずつ）
            ("n10_pre_deal", "XGearCCRedeem.cpp", "for (int32 k = 0; k < 3; ++k)\n\t\t{\n\t\t\tuint8 Line[Rdm::ItemN];\n\t\t\tconst int32 Ln = RdmLineOf(P, k, Line, Ri);", "for (int32 k = 0; bShow && k < 3; ++k)\n\t\t{\n\t\t\tuint8 Line[Rdm::ItemN];\n\t\t\tconst int32 Ln = RdmLineOf(P, k, Line, Ri);", "replace"),   # a: 口 16 が切でも枠を見せる
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tconst int32 N = 0;\n", "\tconst int32 N = RdmPreShow(Ri);\n", "replace"),   # b: 枠が 1 度も見えない
            ("n10_pre_deal", "XGearCCSkills.cpp", "口が替わった（63 → 15 など）\n", "口が替わった（63 → 15 など）\n\tPreRi = Ri;\n", "replace"),   # c: 配った口を覚えない
            ("n10_pre_deal", "XGearCCRules.cpp", "\nvoid UXGearCCRules::_T5C17() { RRi = PreRi; }\n"),   # d1: 規則の控えへ書く所が増える（ストアが 1 回り早く始まる）
            ("n10_pre_deal", "XGearCCRules.cpp", "\nvoid UXGearCCRules::_T5C18(AXGearCCPawn* P) { RdmSlotsStep(P); }\n"),   # d2: 枠を置く口の呼び手が増える
            ("n10_pre_deal", "XGearCCHUD.cpp", "GsTune && (GsTune->TuneBits() & 128) != 0", "GsTune && GsTune->Phase != EXGearCCPhase::PreMatch /* 🔴 RI1 段 5c A: 写しが秒読みの間から届く = 出撃の前は前と同じ（合図を出さない）*/ && (GsTune->TuneBits() & 128) != 0", "replace"),   # e: 秒読みに「置けない」の合図が鳴る
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "\tif (false && !bOpen) {", "\tif (bPreS && !bOpen) {", "replace"),   # f1: 理由の字が出ない
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "\t\t{ H4Text(Canvas, Xc0 + 340.f * Sc,", "\t\tif (!bPreS) { H4Text(Canvas, Xc0 + 340.f * Sc,", "replace"),   # f2: まだ入っていない +N/s が出る
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "(WaitAge >= 0.f && WaitAge < 1.6f) ?", "(WaitAge >= 0.f && WaitAge < 1.6f && S.WaitKind != 3) ?", "replace"),   # f3: 出撃の後に「次の品を待っている」
            ("n10_pre_deal", "XGearCCPawn.cpp", "U.WaitKind = ((U.Raw[k] == Rdm::SlotWait) ? 1 : 2);", "U.WaitKind = bPre ? 3 : ((U.Raw[k] == Rdm::SlotWait) ? 1 : 2);", "replace"),   # f4: 出撃の後に「この枠に品は無い」
            ("n10_pre_deal", "XGearCCPawn.cpp", "\tif (bDeployClose) { ++U.LogN[0];", "\tif (bDeployClose) { U.bOpen = false; ++U.LogN[0];", "replace"),   # 出撃で R の画面を閉じない
            # 実装の監査 2 巡目の「後でよい」2（壊しても通っていた書き換え a〜e と軽い物）
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tconst int32 Ri = (GXGearCCPreDeal != 0) ? XGearCCCfg::Ri() : 0;\n\tRdmPreShow(63);\n", "\tconst int32 Ri = (GXGearCCPreDeal != 0) ? XGearCCCfg::Ri() : 0;\n", "replace"),   # 2-a: 口を見る前に枠を見せる（口 0 の試合でも持ち主の欄へ書く）
            ("n10_pre_deal", "XGearCCRules.cpp", "\nvoid UXGearCCRules::_T5C31() { RdmPreShow(63); }\n"),   # 2-a: ほかのファイルが見せる口を呼ぶ
            ("n10_pre_deal", "XGearCCSkills.cpp", "const int32 N0 = 0;", "const int32 N0 = RdmPreShow(0);", "replace"),   # 2-b: 口を 0 へ戻しても枠が残る
            ("n10_pre_deal", "XGearCCSkills.cpp", "\t\t\tDealBits(0, 0, 0);\n", "\t\t\tPreRi = 0;\n\t\t\tDealBits(0, 0, 0);\n", "replace"),   # 軽: 配った口の覚えを消さない（毎回り 0 へ戻し続ける）
            ("n10_pre_deal", "XGearCCSkills.cpp", "const int32 B5 = XGearCCCfg::Skill5t() & 255, BT = XGearCCCfg::Tune() & 255;", "const int32 B5 = XGearCCCfg::Skill5t() & 255, BT = TuneNow();", "replace"),   # 軽: 配る値の式が違う
            ("n10_pre_deal", "XGearCCRedeem.cpp", "\tconst uint8 Cfg = bShow ? uint8(RdmCfgWant()) : uint8(0);\n", "\tconst uint8 Cfg = bShow ? uint8(RdmCfgWant()) : uint8(0);\n\tif (GS->RdmCfg != Cfg) { GS->RdmCfg = Cfg; }\n", "replace"),   # 軽: 値段の組を書かない
            ("n10_pre_deal", "XGearCCPawn.cpp", "\tconst bool bPreNow = false;\n", "\tconst bool bPreNow = Gs->Phase == EXGearCCPhase::PreMatch;\n", "replace"),   # 2-c: 門の定義が偽 = 出撃で閉じない
            ("n10_pre_deal", "XGearCCPawn.cpp", "\tU.bWasPre = bPreNow;\n\tconst bool bDeployClose = U.bWasPre && !bPreNow && U.bOpen && (GXGearCCPreGate & 4) != 0;\n", "\tconst bool bDeployClose = U.bWasPre && !bPreNow && U.bOpen && (GXGearCCPreGate & 4) != 0;\n\tU.bWasPre = bPreNow;\n", "replace"),   # 2-c: 順が逆 = 境目を 1 度も見ない
            ("n10_pre_deal", "XGearCCPawn.cpp", "\tif (Pr[3])\n", "\tif (Pr[3] && !bDeployClose)\n", "replace"),   # 2-e: 同じ回りの R で開き直す
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "\tconst bool bPreS = false;", "\tconst bool bPreS = G->Phase == EXGearCCPhase::PreMatch;", "replace"),   # 2-d: 門の定義が偽 = 秒読みの字も暗さも効かない
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "&& !bKitNo;", "&& !bKitNo && !bPreS;", "replace"),   # 2-d: 出撃の前も枠が「買える」の明るさ
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "if (WaitA > 0.01f && !bOpen) {", "if (WaitA > 0.01f && !bOpen && !bPreS) {", "replace"),   # 2-d: 理由の字が 2 つ重なる
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "if (false) { H4Text(Canvas, Tx, Py + 516.f * Sp, PreTx,", "if (bPreS) { H4Text(Canvas, Tx, Py + 516.f * Sp, PreTx,", "replace"),   # 2-d: R の画面に理由の字が無い
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "false ? TEXT(\"出撃の前", "bPreS ? TEXT(\"出撃の前", "replace"),   # 2-d: 秒読みの間に「照準と射撃は止まる」と書く
            ("n10_pre_deal", "XGearCCHUDLook.cpp", "(false && bFresh && S.WaitKind == 3 && S.WaitSlot == k)", "(bPreS && bFresh && S.WaitKind == 3 && S.WaitSlot == k)", "replace"),   # 2-d: 押しても横揺れしない
            # 3 巡目（道具だけの監査）の「後でよい」1〜4（条件 1 つに 1 例ずつ）
            ("n10_pre_deal", "XGearCCRules.cpp", "\t\tTickRedeem(Dt);\n\t\tAdoptLateJoiners();\n\t\tDealPre();", "\t\tAdoptLateJoiners();\n\t\tDealPre();", "replace"),   # 1: 秒読みの枝の頭でストアの回りを回す
            ("n10_pre_deal", "XGearCCSkills.cpp", "\t\tif (!bPreSaid) { for (FHome& Hx : Homes) { if (AXGearCCPawn* Px = Hx.P.Get()) { Px->NetSkill.ReadyE = 5.f; } } bPreSaid = true;", "\t\tif (!bPreSaid) { bPreSaid = true;", "replace"),   # 2: 口 0 の枝が機体の欄を書く
            ("n10_pre_deal", "XGearCCRules.cpp", "\nvoid UXGearCCRules::_T5C50(AXGearCCPawn* P) { RdmNet(P, false, 0x00040201u); }\n"),   # 2: ほかのファイルが枠の欄へ書く口を呼ぶ
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tRRi = XGearCCCfg::Ri() & 31;", "\tRRi = XGearCCCfg::Ri();", "replace"),   # 3: 出撃の後の規則の口が、配った口と違う
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tDealBits(R5t, RTune, 0);", "\tDealBits(R5t, RTune, RRi);", "replace"),   # 3: 出撃の瞬間に前の技へ戻る
            ("n10_pre_deal", "XGearCCRedeem.cpp", "\t\tconst int32 Cfg = 1 - RdmCfgWant();\n", "\t\tconst int32 Cfg = RdmCfgWant();\n", "replace"),   # 3: 出撃の瞬間に値段が替わる
            ("n10_pre_deal", "XGearCCRedeem.cpp", "const int32 Ln = RdmLineOf(P, k, Line, 63);", "const int32 Ln = RdmLineOf(P, k, Line, Ri);", "replace"),   # 4: 見せる枠の並びが、配る口で決まらない
            ("n10_pre_deal", "XGearCCRedeem.cpp", "\tconst bool bShow = (Ri & 16) != 0;\n\tif (!bShow) { return 0; }\n", "\tconst bool bShow = (Ri & 16) != 0;\n", "replace"),   # 4: 口 16 が切で早く返る（0 へ戻さない）
            ("n10_pre_deal", "XGearCCSkills.cpp", "\tif (PreRi == Ri) { return; }\n\tconst int32 N = RdmPreShow(Ri);\n", "\tconst int32 N = RdmPreShow(Ri);\n", "replace"),   # 4: 1 回だけ見せる（途中で入る人・選び直しに届かない）
            ("n10_pre_deal", "XGearCCSoundRole.cpp", "#if 1\n\t// 🔴 試し（録音の確かめ・出荷の版に無い）", "#if !UE_BUILD_SHIPPING\n\t// 🔴 試し（録音の確かめ・出荷の版に無い）", "replace"),   # 軽: 命令のファイルを打つリグが出荷の版に残る
            ("n10_pre_deal", "XGearCCGameMode.cpp", "capture port 17 only (s_0_pre, RI1 5c A).\"), ECVF_Default);", "capture port 17 only (s_0_pre, RI1 5c A).\"), ECVF_Cheat);", "replace"),   # 軽: 撮る秒の口が出荷の版でも使える
            # 🔴 Rb 2026-12-28 23:27: 敵も踏める加速パネル（条件 1 つに 1 例ずつ）
            ("n10_panel_all", "XGearCCHUD.cpp", "\nstatic int32 _T5D1() { return XGearCCCfg::PanelAll(); }\n"),   # 手元が規則の口を読む
            ("n10_panel_all", "XGearCCMovement.cpp", "\nstatic bool _T5D2(const UXGearCCMovement* M) { return M->PanFoe[0]; }\n"),   # 運動が「敵の物」の印で分かれる
            ("n10_panel_all", "XGearCCPawn.cpp", "", "if (!bPanMine && Fd.FoePct <= 100) { continue; }", "replace"),   # 配られた値の門が無い
            ("n10_panel_all", "XGearCCSkills.cpp", "", "D->Move->ExtT = Of->Move->ExtT;", "replace"),   # 分身へ入りの蹴りを写さない（監査 §1 の破り）
            ("n10_panel_all", "XGearCCSkills.cpp", "", "D->Move->EnvMps = Of->Move->EnvMps;", "replace"),   # 分身へ頭打ちを写さない（台本 82 ④a2 で見つけた）
            ("n10_panel_all", "XGearCCSkills.cpp", "RemoveField(Oldest);", "GS->Fields[Oldest].EndTime = Now() + Tune::PanelArmSec;", "replace"),   # 4 枚目 = その場で消す（形 A pc1 の戻し）
            ("n10_panel_all", "XGearCCSkills.cpp", "", "if (Fd.Kind == 7 && Fd.FoePct > 100 && Now() < Fd.EndTime + Ri::SlowRemoveLagSec) { continue; }", "replace"),   # 終わりと同時に並びから外す = 先を踏む手元の刻みが終わりを跨げない
            ("n10_panel_all", "XGearCCCombatView10.cpp", "const bool bSee = !bTwin && ", "const bool bSee = !bTwin && !P->IsLookGone() && ", "replace"),   # 透明の機体が踏んだ事を光で教える
            ("n10_panel_all", "XGearCCCombatView10.cpp", "", "Rn.bLit = Rn.bBorn = Tw - G->InitT < 0.001f;", "replace"),   # 生まれた分身だけが光る
            ("n10_panel_all", "XGearCCCombatView10.cpp", "\nstatic bool _T5D3(const AXGearCCPawn* P) { return P->bIsDecoy; }\n"),   # 見えが分身かどうかを読む
            # 🔴 監査 look「足す行」3: 例の無かった条件
            ("n10_panel_all", "XGearCCSkills.cpp", "", "D->Move->PanT = Of->Move->PanT;", "replace"),   # 分身へ加速の残りを写さない
            ("n10_panel_all", "XGearCCSkills.cpp", "", "D->Move->bPanTune = Of->Move->bPanTune; ", "replace"),   # 分身へ加速の設定（短い形の旗）を写さない
            ("n10_panel_all", "XGearCCSkills.cpp", "", "D->Move->PanKIn = Of->Move->PanKIn; ", "replace"),   # 分身へ加速の設定（倍率）を写さない
            ("n10_panel_all", "XGearCCMovement.cpp", " || FMath::Abs(float(L0.Z)", " || Tc >= double(PanEndS[i]) || FMath::Abs(float(L0.Z)", "replace"),   # 終わりの時刻を、2 か所のうち片方だけが見る
            ("n10_panel_all", "XGearCCPawn.cpp", "", " Move->PanEndS[i] = Fd.EndTime;", "replace"),   # 配られた終わりの時刻を運動へ入れない
            ("n10_panel_all", "XGearCCCombatView10.cpp", "return P->Move && P->Move->PanT > 0.f;", "return (bOwn && P->Move) ? P->Move->PanT > 0.f : (P->StatusBits & 32) != 0;", "replace"),   # ほかの機体の運動の中身を読む
            ("n10_panel_all", "XGearCCCombatView10.cpp", "const bool bSee = !P->IsLookGone() && ((!bUnkX", "const bool bSee = !bTwin && !P->IsLookGone() && ((!bUnkX", "replace"),   # 板の上で分身が生まれた組の、本物だけが後から光る（監査 look 破り 2 の c）
            ("n10_panel_all", "XGearCCCombatView10.cpp", "if (const AXGearCCPawn* Cp = Q.P.Get()) { LmP += FVector2D(Cp->GetActorLocation()); }\n\t\t\t\tHitK = FMath::Max(HitK, ", "HitK = FMath::Max(HitK, ", "replace"),   # 踏んだ光が機体を追う（監査 look 破り 2）
            # 🔴 監査 look「足す行」2: 本作成 1 回目の見えの門（条件 1 つに 1 例ずつ）
            ("n10_x6_look", "XGearCCCombatView10.cpp", "if (!(bDrSt || bDrBk || bDrBo || bDrRe)) {", "if (!bVis || !(bDrSt || bDrBk || bDrBo || bDrRe)) {", "replace"),   # 見えない機体の構え・破甲・尾を描く
            ("n10_x6_look", "XGearCCCombatView10.cpp", "const bool bV = L.bVis && !P->bDead && (L.bOwn", "const bool bV = L.bVis && !P->bDead && !P->IsLookGone() && (L.bOwn", "replace"),   # 後で置く時に透明の門を見ない
            ("n10_x6_look", "XGearCCCombatView10.cpp", "", "if (P->bDead || P->IsLookGone()) { C->SetVisibility(false); Glows.RemoveAtSwap(i); continue; }", "replace"),   # 透明になった機体の光の写しが 1 コマ残る
            ("n10_x6_look", "XGearCCCombatView10.cpp", "\t}\n}\nstatic void X6Plane(", "\t}\n\tX6Hide();   // このコマに置かれなかった部品と灯を隠す = この後の刻みで透明になった・倒れた機体の、前のコマの見えを残さない\n}\nstatic void X6Plane(", "replace"),   # 前のコマの見えが 1 コマ残る
            ("n10_x6_look", "XGearCCCombatView10.cpp", "if (Src) { X.LastT = -9.f;", "if (Src) { X = *Src; X.LastT = -9.f;", "replace"),   # 分身へ控えを写さない
            ("n10_x6_look", "XGearCCHUD.cpp", "\nstatic void _T5E2(AXGearCCCombatView* V, const AXGearCCPawn* P) { V->X6LateAdd(P, true, false); }\n"),   # 門の無い所から後で置く列へ入れる
            ("n10_x6_look", "XGearCCCombatView10.cpp", "const float Tg = X.bBk ? (KCloseSec - Rem) / KCloseSec : 1.f;", "const float Tg = X.bBk ? FMath::Min((KCloseSec - Rem) / KCloseSec, bOwn ? 1.f : 0.80f) : 1.f;", "replace"),   # 見えない所の当て直しを「終わった」と見せる
            ("n10_panel_all", "XGearCCCombatView10.cpp", "return false; });", "return R.bBorn && C && C != P && C->Team == P->Team && C->RoleIdx == P->RoleIdx && C->NameTag == P->NameTag; });", "replace"),   # 踏んですぐ出した分身と本物を、光が見分ける
            ("n10_x6_look", "XGearCCHUD.cpp", "\nstatic void _T5E1(AXGearCCCombatView* V, const AXGearCCPawn* P, AXGearCCCombatView::FGapPawn& G) { V->X6PawnTick(P, G, true, false, 0.f, FVector::ZeroVector, FRotator::ZeroRotator, 0); }\n"),   # 門の無い所から描く
            ("n10_x6_look", "XGearCCCombatView6.cpp", "if (!GpP) { continue; }\n\t\t\t\tFGapPawn& Gp = *GpP;\n\t\t\t\tconst FVector Ft(", "if (!GpP || !Seen(P, *GpP)) { continue; }\n\t\t\t\tFGapPawn& Gp = *GpP;\n\t\t\t\tconst FVector Ft(", "replace"),   # 制圧 2 倍の弧で、見えない敵の居場所を教える
            ("n10_x6_look", "XGearCCCombatView6.cpp", "", "else { X6First(P, G.X6, nullptr, Tw); }", "replace"),   # 途中で初めて見た機体だけ 0 から始まり直す
            ("n10_x6_look", "XGearCCCombatView6.cpp", "", "if (X6BornCopy()) { G.X6.BornVel = S.Vel; G.X6.BornT = Tw; G.X6.BornSrc = X; }", "replace"),   # 加速中の分身の尾だけが短い（監査 look 破り 1）
            ("n10_x6_look", "XGearCCCombatView10.cpp", "const FGapPawn* Gs = (Bs && !Bs->bDead) ? GapP.Find(Bs) : nullptr;", "const FGapPawn* Gs = (Bs && !Bs->bDead && !Bs->IsLookGone()) ? GapP.Find(Bs) : nullptr;", "replace"),   # 透明になった本物の速さを、分身の尾が読み続ける
            ("n10_x6_look", "XGearCCCombatView10.cpp", "const bool bBs = Gs != nullptr;", "const bool bBs = Gs && ((!XGearCCCfg::LocalUnknown(GetWorld()) && Bs->Team == LocalTeam) || (Gs->SeenNext > 0.f && Gs->bSeen));", "replace"),   # 物陰の本物の速さを、分身の尾が読む（監査 look3 破り 1）
            ("n10_x6_look", "XGearCCCombatView10.cpp", "{ X6Lamp(K6(Id, 11),", "if (bTw11) { ++NX6Ctr[5]; }\n\t\t\telse { X6Lamp(K6(Id, 11),", "replace"),   # 破甲の灯を、影分身の居る組にも付ける（監査 look3 残り 2）
            ("n10_x6_look", "XGearCCCombatView.cpp", "X6HitNote(P, FVector(Hit.ImpactPoint), nullptr);\n\t\t\t\t\tif (bShow && (P->AltBits & 2) != 0)", "if (bShow && (P->AltBits & 2) != 0)", "replace"),   # 門の外で当たった所を控える
            ("n10_x6_look", "XGearCCCombatView10.cpp", "{ X6Lamp(K6(Id, 5),", "if (bOwn) { X6Lamp(K6(Id, 5),", "replace"),   # 構えの灯をほかの機体にも置く
            ("n10_x6_look", "XGearCCCombatView10.cpp", "{ const float To = Tw - X.BoAt; X6Lamp(K6(Id, 17),", "if (bOwn) { const float To = Tw - X.BoAt; X6Lamp(K6(Id, 17),", "replace"),   # 尾の灯をほかの機体にも置く
            ("n10_x6_look", "XGearCCCombatView10.cpp", "if (P->NetSkill.BreakUntil > 0.f) {", "if (bOwn && P->NetSkill.BreakUntil > 0.f) {", "replace"),   # 持ち主だけの欄を、ほかの機体でも読む
            ("n10_x6_look", "XGearCCCombatView10.cpp", "Shooter->Sk.BreakBuffUntil > 0.f;\n\tif (bBrk)", "(Shooter->StatusBits & 16) != 0;\n\tif (bBrk)", "replace"),   # 撃った機体の、配られていない値を読む
        ]
        base_rows, _ = audit(SRC, reg)
        base = {r["key"]: r["n"] for r in base_rows}
        allok = True
        # 🔴 2026-12-29（監査 look「足す行」1）: 行の欄の名前の間違い（"detail"）で、行が赤くなった時だけ道具が落ちて理由が出なかった = 緑の間は気づけない
        def _short(rs):
            return [r.get("key", "?") for r in rs if not all(k in r for k in ("key", "rule", "n", "limit", "ok", "what", "where"))]
        neg = [dict(r) for r in base_rows]
        neg[0]["detail"] = neg[0].pop("where")
        hit = not _short(base_rows) and _short(neg) == [neg[0]["key"]]
        allok = allok and hit
        print("  %s 全部の行（%d）に、出す時に読む欄が在る%s ・ 陰性対照（1 行の欄の名前を替える）= %s" % ("✅" if hit else "🔴", len(base_rows), "" if not _short(base_rows) else " ← 足りない: " + "・".join(_short(base_rows)), "名指しした" if _short(neg) == [neg[0]["key"]] else "見逃した"))
        _only = os.environ.get("XGEAR_NET_SELFTEST_ONLY", "").strip()   # 🔴 段 5b の締め: 鍵で絞る（--selftest-only）= 全部の代わりにならない
        todo = [(ci, case, reg, tmp) for ci, case in enumerate(cases) if not _only or case[0] == _only]
        if jobs > 1 and len(todo) > 1:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=jobs) as ex:
                got = list(ex.map(_selftest_one, todo))
        else:
            got = [_selftest_one(t) for t in todo]
        for ci, key, n_, ok_, er_ in got:   # 順 = 例の並びのまま
            if er_:
                print("  🔴 陰性対照 %s: %s" % (key, er_))
                allok = False
                continue
            hit = (not ok_) and n_ == base[key] + 1
            allok = allok and hit
            print("  %s 陰性対照 %-26s: %d → %d（%s）" % ("✅" if hit else "🔴", key, base[key], n_, "名指しした" if hit else "見逃した"))
        # 🔴 tune4 監査 g 軽-g3: 台帳の文字の化けの陰性対照（読んだ台帳の写しの型に後退の字を 1 つ足す）
        import copy
        reg2 = copy.deepcopy(reg)
        reg2["server_only_writes"][0]["pattern"] += chr(8)
        rows, _i = audit(SRC, reg2)
        r = next(x for x in rows if x["key"] == "n12_registry_garbled")
        hit = (not r["ok"]) and r["n"] == base["n12_registry_garbled"] + 1
        allok = allok and hit
        print("  %s 陰性対照 %-26s: %d → %d（%s）" % ("✅" if hit else "🔴", "n12_registry_garbled", base["n12_registry_garbled"], r["n"], "名指しした" if hit else "見逃した"))
        if _only:
            _n = sum(1 for c in cases if c[0] == _only)
            print("[NET-AUDIT] 🔸 絞った陰性対照（鍵 %s の例 %d 個 + 台帳の化け 1 個）%s = 全部の代わりにならない（全部 = --selftest）" % (_only, _n, "✅ 全部 名指しした" if allok else "🔴 見逃しがある"))
            return allok
        print("[NET-AUDIT] 陰性対照 %s" % (("✅ %d / %d を名指しした" % (len(cases) + 1, len(cases) + 1)) if allok else "🔴 見逃しがある = 道具を信じない"))
        return allok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--selftest-only", default="", help="陰性対照をこの鍵の例だけ回す（全部の代わりにならない = rc 3）")
    ap.add_argument("--json", default="")
    ap.add_argument("--jobs", type=int, default=6, help="自己試験の並列の数（1 = 前の順番どおりの 1 本。既定 6 = 結果は同じで約 5 倍 速い）")
    a = ap.parse_args()
    reg = json.load(io.open(REG, encoding="utf-8"))
    rows, info = audit(a.src, reg)
    ok = show(rows, info, os.path.relpath(a.src, REPO).replace(os.sep, "/"))
    if a.json:
        json.dump({"rows": rows, "info": info}, io.open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.selftest_only:
        os.environ["XGEAR_NET_SELFTEST_ONLY"] = a.selftest_only
        ok = selftest(reg, max(1, a.jobs)) and ok
        return 3 if ok else 1   # 🔴 絞った回は 0 を返さない（全部の代わりにならない）
    if a.selftest:
        os.environ.pop("XGEAR_NET_SELFTEST_ONLY", None)
        ok = selftest(reg, max(1, a.jobs)) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
