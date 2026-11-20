# -*- coding: utf-8 -*-
"""p135 — 監査の道具に bot の公平の行（N-6・N-17）と陰性対照を足す・台帳に bot の目の許可表を足す。
   py -3 -X utf8 tools/look/cc_final/p135_audit_n17.py"""
import io
import json
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def main():
    p = os.path.join(REPO, "tools", "net", "xgear_net_audit.py")
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    if "n17_brain_knows_pawn" in s:
        print("もう当たっている")
        return 0

    def rep(a, b):
        nonlocal s
        if s.count(a) != 1:
            raise SystemExit("🔴 錨が %d 個: %s" % (s.count(a), a[:70]))
        s = s.replace(a, b)

    rep('    return rows, {"rpcs": rpcs, "replicated": reps, "files": len(F)}\n',
        '    # ---- 🔴 段 5（N-6・N-17）: bot の公平 = 頭は機体を知らない・敵を読むのは目の印の間だけ・読む欄は台帳の許可表（bot_eye_foe_fields）\n'
        '    n, w = count(F, ["XGearCCBotBrain.cpp"], r"XGearCCPawn\\.h|AXGearCCPawn|\\bUWorld\\b|TActorIterator|GetWorld\\(|XGearCCRules\\.h|XGearCCGameState\\.h|XGearCCTeamState\\.h|bIsDecoy|DecoyOf")\n'
        '    row("n17_brain_knows_pawn", "N-17", n, w, "bot の頭が機体・世界・規則のクラスに触る所（写しだけを読む決まり）")\n'
        '    bots = sorted(f for f in F if f.startswith("XGearCCBot"))\n'
        '    n, w = count(F, bots, r"GetTimeSeconds\\(|GetRealTimeSeconds\\(|FPlatformTime::|FDateTime::|FMath::(F?Rand|RandRange|VRand|SRand)")\n'
        '    row("n17_bot_clock_random", "N-3・N-17", n, w, "bot のファイルで手元の時刻・種の無い乱数を読む所")\n'
        '    allow = set(reg.get("bot_eye_foe_fields", []))\n'
        '    bad, inside, blocks = [], False, 0\n'
        '    for i, l in enumerate(F.get("XGearCCBotEye.cpp", "").split("\\n"), 1):\n'
        '        if l.strip() == "// [BOT-EYE-FOE-BEGIN]":\n'
        '            inside, blocks = True, blocks + 1\n'
        '            continue\n'
        '        if l.strip() == "// [BOT-EYE-FOE-END]":\n'
        '            inside = False\n'
        '            continue\n'
        '        code = l.split("//")[0]\n'
        '        if inside:\n'
        '            for m in re.finditer(r"\\bFoe->(\\w+)", code):\n'
        '                if m.group(1) not in allow:\n'
        '                    bad.append("XGearCCBotEye.cpp:%d（Foe->%s は許可表に無い）" % (i, m.group(1)))\n'
        '            if re.search(r"bIsDecoy|DecoyOf", code) and "[BOT-EYE-NEG]" not in l:\n'
        '                bad.append("XGearCCBotEye.cpp:%d（分身の真偽を、陰性対照の印なしで読む）" % i)\n'
        '        elif re.search(r"\\bFoe(->|\\.)", code):\n'
        '            bad.append("XGearCCBotEye.cpp:%d（印の外で敵を読む）" % i)\n'
        '    if "XGearCCBotEye.cpp" in F and blocks != 1:\n'
        '        bad.append("XGearCCBotEye.cpp: 敵を読む印の組が %d 個（1 個のはず）" % blocks)\n'
        '    rows.append({"key": "n17_eye_foe_fields", "rule": "N-17", "n": len(bad), "limit": 0, "ok": not bad, "what": "bot の目が、許可表に無い敵の欄を読む・印の外で敵を読む", "where": bad[:6]})\n'
        '    bad = []\n'
        '    for f in bots:\n'
        '        inside = False\n'
        '        for i, l in enumerate(F[f].split("\\n"), 1):\n'
        '            if l.strip() == "// [BOT-EYE-FOE-BEGIN]":\n'
        '                inside = True\n'
        '            elif l.strip() == "// [BOT-EYE-FOE-END]":\n'
        '                inside = False\n'
        '            if not inside and re.search(r"bIsDecoy|DecoyOf", l.split("//")[0]) and not re.search(r"\\[BOT-EYE-(OWN|INSTR)\\]", l):\n'
        '                bad.append("%s:%d" % (f, i))\n'
        '    rows.append({"key": "n17_decoy_read_untagged", "rule": "N-17", "n": len(bad), "limit": 0, "ok": not bad, "what": "bot のファイルで分身の真偽を、印（味方の分身を除く・計器）なしで読む", "where": bad[:6]})\n'
        '    n, w = count(F, [f for f in F if not f.startswith(("XGearCCGameMode", "XGearCCBot"))], r"NewObject<\\s*UXGearCCBots\\s*>|\\bbBotIn\\s*=\\s*true|\\bBotIn\\s*=[^=]")\n'
        '    row("n6_bot_outside_server", "N-6", n, w, "bot を回す役を作る・bot の入力を置く所が、規則の側と bot のファイルの外に在る")\n'
        '    return rows, {"rpcs": rpcs, "replicated": reps, "files": len(F)}\n')
    rep('            ("n2_gm_reads", "XGearCCGameState.cpp", "\\nstatic void _T6(UWorld* W) { auto* G = Cast<AXGearCCGameMode>(W->GetAuthGameMode()); (void)G; }\\n"),\n',
        '            ("n2_gm_reads", "XGearCCGameState.cpp", "\\nstatic void _T6(UWorld* W) { auto* G = Cast<AXGearCCGameMode>(W->GetAuthGameMode()); (void)G; }\\n"),\n'
        '            # 🔴 段 5（N-6・N-17）: bot の公平\n'
        '            ("n17_brain_knows_pawn", "XGearCCBotBrain.cpp", "\\n#include \\"XGearCCPawn.h\\"\\n"),\n'
        '            ("n17_bot_clock_random", "XGearCCBotBrain.cpp", "\\nstatic double _T23() { return FPlatformTime::Seconds(); }\\n"),\n'
        '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\nstatic float _T24(const AXGearCCPawn* Foe) { return Foe->Sk.EN; }\\n"),   # 印の外で敵を読む\n'
        '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tF.HPKnown = Foe->Sk.EN;\\n", "\\t\\tFFoe F;\\n"),   # 印の中で、許可表に無い欄（敵の EN）を読む\n'
        '            ("n17_eye_foe_fields", "XGearCCBotEye.cpp", "\\t\\tif (Foe->bIsDecoy) { continue; }\\n", "\\t\\tFFoe F;\\n"),   # 印の中で、分身の真偽を陰性対照の印なしで読む\n'
        '            ("n17_decoy_read_untagged", "XGearCCBots.cpp", "\\nstatic bool _T25(const AXGearCCPawn* P) { return P->bIsDecoy; }\\n"),\n'
        '            ("n6_bot_outside_server", "XGearCCHUD.cpp", "\\nstatic void _T26(UObject* O) { NewObject<UXGearCCBots>(O); }\\n"),\n')
    rep('        for ci, (key, fname, inject) in enumerate(cases):\n',
        '        for ci, case in enumerate(cases):\n'
        '            key, fname, inject = case[0], case[1], case[2]\n'
        '            after = case[3] if len(case) > 3 else None   # 🔴 段 5: 錨の後ろへ差し込む例（印の中の読み）\n')
    rep('            with io.open(os.path.join(d, fname), "a", encoding="utf-8") as fh:\n                fh.write(inject)\n',
        '            if after is None:\n'
        '                with io.open(os.path.join(d, fname), "a", encoding="utf-8") as fh:\n'
        '                    fh.write(inject)\n'
        '            else:\n'
        '                txt = io.open(os.path.join(d, fname), encoding="utf-8").read().replace("\\r\\n", "\\n")\n'
        '                if txt.count(after) != 1:\n'
        '                    print("  🔴 陰性対照 %s: 錨が %d 個（%s）" % (key, txt.count(after), after.strip()))\n'
        '                    allok = False\n'
        '                    continue\n'
        '                io.open(os.path.join(d, fname), "w", encoding="utf-8", newline="\\n").write(txt.replace(after, after + inject))\n')
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok xgear_net_audit.py")
    # ---- 台帳 ----
    rp = os.path.join(REPO, "data", "cc_net_registry.json")
    reg = json.load(io.open(rp, encoding="utf-8"))
    reg["bot_eye_foe_fields"] = ["Team", "bDead", "MaxHP", "GetUniqueID", "GetActorLocation", "GetActorRotation", "GetVelocity", "RoleIdx", "StatusBits",
                                 "BeamAlly", "BeamFoe", "LastFireT", "HP", "bIsDecoy"]
    reg["_bot_eye_note"] = ("段 5（docs/89 §10.1-2・N-17）: bot の目が敵の機体から読んでよい欄 = 敵のクライアントに届く欄（チーム・撃破・HP の上限・ロール・状態の旗・帯の相手・姿 = 位置 / 向き / 速度）"
                            "+ 見える出来事（LastFireT = 弾を出した）。HP = 自分が当てた直後 2 秒の枝だけ（当てた本人に届く数）。bIsDecoy = 陰性対照の印（[BOT-EYE-NEG]）の行だけ。"
                            "道具（xgear_net_audit.py の n17_eye_foe_fields）が、印の間の Foe-> の欄をこの表と突き合わせる")
    b = reg.setdefault("budgets", {})
    for k in ("n17_brain_knows_pawn", "n17_bot_clock_random", "n6_bot_outside_server"):
        b.setdefault(k, 0)
    json.dump(reg, io.open(rp, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("ok cc_net_registry.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
