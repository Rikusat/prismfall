#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_flow_check.py — CORE CONQUEST の導線を実キーの経路で 1 巡したか（docs/90 K1 の機械の分のうち bot に依らない所・docs/89 §5・§8）。
   タイトル → START（実クリック）→ モード選択 → CORE CONQUEST（実クリック）→ 盤面 B へ着く → ロール選択（実キー）→ bot が譲る・重なり 0 → 秒読み → 試合
   → 終わり → リザルト → 3（実キー）→ 正典のマップへ読み直し → タイトル。各段の行が順に出ているかを数える（台本の HUD 込みの枚 4 つも在るか）。

   回し方:
     MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --skip-content --skip-build --skip-pull --lookdev --kill --shell --lookdev-sec 125 --shots 2 --force-attack 0 \
         --exec-extra "xgear.ShellCCTest 5, xgear.CCFlowRig 2, xgear.CCMatchSec 40, xgear.CCEndgameSec 25"
     cp /c/UE/XGear5/Saved/Logs/XGear5.log C:/xgear_tools/meas/flow.log
     py -3 -X utf8 tools/net/xgear_flow_check.py C:/xgear_tools/meas/flow.log [--shots C:/UE/XGear5/Saved/Screenshots/XGearAuto]
   🔴 枠は 125 秒（bot が入ると試合が延長〔最長 +60 秒〕に入る事がある = 70 秒の枠では段 11〜13 が切れて ❌ になった = 2026-11-21）。
   陰性対照（道具）: --neg = 段の順を 1 つ入れ替えたログの写しで ❌ になる事を確かめる。
   🔴 docs/93 P0-3（bot の強さを試合前に選ぶ）: 行「画面の選び = bot の側の行」は毎回数える。--bot-rig = 台本 xgear.CCFlowRigBot 1 を足したラン
     （X 1 回・Z 2 回 = 味方 弱い・相手 強い）の行も数える。--neg-bot = bot の側の強さを書き換えた写しで ❌ になる事を確かめる。"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

STEPS = [
    ("タイトル（起動）", r"\[SHELL\] Boot → TITLE"),
    ("TITLE の START を実クリック", r"\[SHELL-RIG\] 段 6: TITLE の START"),
    ("モード選択へ", r"\[SHELL\] TITLE → MODE_SELECT"),
    ("CORE CONQUEST のカードを実クリック", r"\[SHELL-RIG\] 段 6: MODE_SELECT の CORE CONQUEST"),
    ("盤面 B を CC の GameMode で読む", r"\[SHELL\] CORE CONQUEST の試合へ"),
    ("着いた = ロール選択", r"\[CC-FLOW\] 導線の外 → ロール選択"),
    ("シェルは MATCH（CC の画面）", r"\[SHELL\] Boot → MATCH（CORE CONQUEST"),
    ("ロール選択で実キー", r"\[CC-FLOW-RIG\] ロール選択 で "),
    ("ロールを選んだ → 試合", r"\[CC-FLOW\] ロール選択 → 試合"),
    ("試合が終わった → リザルト", r"\[CC-FLOW\] 試合 → リザルト"),
    ("リザルトで実キー（タイトルへ）", r"\[CC-FLOW-RIG\] リザルト で 3"),
    ("正典のマップへ読み直し", r"\[SHELL\] リザルトの タイトルへ → レベル再読込（/Game/XGear/Maps/XGear_F2）"),
    ("タイトルへ戻った", r"\[SHELL\] Boot → TITLE"),
]
RE_ROLE = re.compile(r"\[CC-FLOW\] ロール = (\S+) ｜ 譲った味方の bot = (.*?) ｜ 自分のチームのロールの重なり (\d+)")
# docs/93 P0-3: bot の強さ = ロール選択の画面の選び（導線の行）と、bot の側の行（証人）
RE_BOTSEL = re.compile(r"\[CC-FLOW\] bot の強さ = 味方 (\d)・相手 (\d)（ロール選択の画面）→ チーム A (\d) / B (\d)（手元のチーム (\d)")
RE_BOTBEG = re.compile(r"\[CC-BOT\] 始め: .*?・強さ A (\d) / B (\d)・")
RE_BOTPICK = re.compile(r"\[CC-FLOW\] bot の強さを選んだ: 味方 (\d)（.*?）・相手 (\d)（")


def bot_rows(lines, rig):
    """bot の強さの行。返り = [(ok, 名前, 中身)]。証人は bot を回す役の「始め」の行（画面の行だけで ✅ にしない）"""
    out = []
    ks = [(i, RE_BOTSEL.search(l)) for i, l in enumerate(lines)]
    ks = [(i, m) for i, m in ks if m]
    if not ks:
        return [(False, "bot の強さ: ロール選択の画面の選びが bot の側の行と合う", "導線の行が無い")]
    i0, m = ks[0]
    ally, foe, la, lb, team = (int(x) for x in m.groups())
    kb = next((RE_BOTBEG.search(l) for l in lines[i0:] if RE_BOTBEG.search(l)), None)
    want = (ally, foe) if team == 0 else (foe, ally)
    ok = kb is not None and (int(kb.group(1)), int(kb.group(2))) == want
    out.append((ok, "bot の強さ: ロール選択の画面の選びが bot の側の行と合う",
                "画面 味方 %d・相手 %d（手元のチーム %d）→ bot の側 A %s / B %s" % (ally, foe, team, kb.group(1) if kb else "?", kb.group(2) if kb else "?")))
    if rig:
        picks = [RE_BOTPICK.search(l) for l in lines[:i0]]
        picks = [(int(x.group(1)), int(x.group(2))) for x in picks if x]
        ok2 = picks == [(1, 2), (2, 2), (0, 2)] and (ally, foe) == (0, 2) and kb is not None and (int(kb.group(1)), int(kb.group(2))) == want
        out.append((ok2, "台本: X 1 回・Z 2 回の実キーで 味方 弱い・相手 強い を選び、bot がその強さで始まった", "選んだ順 %s → bot の側 A %s / B %s" % (picks, kb.group(1) if kb else "?", kb.group(2) if kb else "?")))
    return out


RE_RES = re.compile(r"\[CC-FLOW\] リザルト: 勝ち (-?\d+)（.*?）・点 A (\d+) / B (\d+)・点の推移 (\d+) 点")


def walk(lines):
    """段を順に探す。返り = (見つかった段の数, 各段の行番号)"""
    pos, got = 0, []
    for name, pat in STEPS:
        rx = re.compile(pat)
        k = next((i for i in range(pos, len(lines)) if rx.search(lines[i])), None)
        if k is None:
            break
        got.append((name, k))
        pos = k + 1
    return got


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    lines = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
    if "--neg" in sys.argv:
        # 段の順を入れ替えた写し（リザルトの行を、ロール選択より前へ動かす）= 順の検査が名指しするか
        bad = list(lines)
        ir = next((i for i, l in enumerate(bad) if re.search(STEPS[9][1], l)), None)
        ia = next((i for i, l in enumerate(bad) if re.search(STEPS[5][1], l)), None)
        if ir is None or ia is None:
            print("[FLOW-CHECK] 陰性対照 🔴 元のログに入れ替える行が無い")
            return 1
        row = bad.pop(ir)
        bad.insert(ia, row)
        g = walk(bad)
        ok = len(g) < len(STEPS)
        print("[FLOW-CHECK] 陰性対照（リザルトの行をロール選択の前へ）%s 順に見つかった段 %d / %d" % ("✅ 名指しした" if ok else "🔴 見逃した", len(g), len(STEPS)))
        return 0 if ok else 1
    if "--neg-bot" in sys.argv:
        # docs/93 P0-3 の陰性対照: bot の側の行の強さを書き換えた写し（画面の選びと違う強さで始まった）= 名指しするか
        bad = [re.sub(r"・強さ A (\d) / B (\d)・", lambda mm: "・強さ A %d / B %d・" % ((int(mm.group(1)) + 1) % 3, int(mm.group(2))), l) if "[CC-BOT] 始め:" in l else l for l in lines]
        rows = bot_rows(bad, "--bot-rig" in sys.argv)
        ok = not all(r[0] for r in rows) and all(r[0] for r in bot_rows(lines, "--bot-rig" in sys.argv))
        print("[FLOW-CHECK] 陰性対照（bot の側の強さを書き換えた写し）%s ｜ %s" % ("✅ 名指しした" if ok else "🔴 見逃した", " / ".join("%s %s" % ("✅" if r[0] else "❌", r[2]) for r in rows)))
        return 0 if ok else 1
    got = walk(lines)
    print("[FLOW-CHECK] %s ｜ 順に見つかった段 %d / %d" % (sys.argv[1], len(got), len(STEPS)))
    R = []
    for i, (name, _pat) in enumerate(STEPS):
        R.append((i < len(got), "段 %d: %s" % (i + 1, name), ("行 %d" % (got[i][1] + 1)) if i < len(got) else "無い（順の外）"))
    rl = [RE_ROLE.search(l) for l in lines]
    rl = [m for m in rl if m]
    R.append((bool(rl) and all(int(m.group(3)) == 0 for m in rl), "ロールを選んだ時の自分のチームのロールの重なり = 0（被らない）", ", ".join("%s・譲った %s・重なり %s" % (m.group(1), m.group(2), m.group(3)) for m in rl) or "未測定"))
    rs = [RE_RES.search(l) for l in lines]
    rs = [m for m in rs if m]
    R.append((bool(rs) and int(rs[-1].group(4)) >= 2, "リザルトに点の推移（10 秒ごと）≥ 2 点", ("%s 点" % rs[-1].group(4)) if rs else "未測定"))
    R.extend(bot_rows(lines, "--bot-rig" in sys.argv))   # docs/93 P0-3
    if "--click" in sys.argv:
        # 🔴 段 6 ①: ロール選択とリザルトをクリックで通した（キーでなく）= クリックの行が枠に当たり、その動きで段が進んだ
        cr = [l for l in lines if re.search(r"\[CC-FLOW\] クリック \(", l)]
        R.append((any("カード 4（オペレーター）" in l for l in cr), "クリックでロール（カード 4 = オペレーター）を選んだ", "%d 行" % sum(1 for l in cr if "カード" in l)))
        R.append((any("リザルトの 3" in l for l in cr), "クリックでリザルトの 3（タイトルへ）を選んだ", "%d 行" % sum(1 for l in cr if "リザルトの" in l)))
        R.append((any("カーソルを出した" in l for l in lines), "ロール選択・リザルトの間はカーソルが出た", "%d 行" % sum(1 for l in lines if "カーソルを出した" in l)))
    if "--shots" in sys.argv:
        d = sys.argv[sys.argv.index("--shots") + 1]
        need = ["flow_1_role.png", "flow_2_count.png", "flow_3_match.png", "flow_4_result.png", "flow_5_tab.png"]   # 5 = Tab の得点表（§5k-3）
        have = [n for n in need if os.path.exists(os.path.join(d, n))]
        R.append((len(have) == len(need), "台本の枚（ロール選択・秒読み・試合・リザルト・Tab の得点表・HUD 込み）", "%d / %d" % (len(have), len(need))))
    for ok, name, got_s in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got_s))
    ng = sum(1 for r in R if not r[0])
    print("[FLOW-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
