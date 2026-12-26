#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_role_check.py — ネット越しに参加した人のロール選択（段 6 ②・docs/89 §5・§13.1 = 被らない・人が優先・bot が譲る）を形 A で確かめる。
   回し方（形 A・往復 100 ms・出撃の秒読みを長く = 依頼が試合の前に届く）:
     MSYS_NO_PATHCONV=1 py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 25 --lag 100 --jitter 10 \
         --client-exec "xgear.CCRoleReq 3" --server-exec "xgear.CCMatch 1, xgear.CCPreSec 90" --out C:/xgear_tools/t4/role_pos
     陰性対照: --server-exec に xgear.CCRoleHumanHold 4（オペレーターの味方の bot を人と見なす）→ --out C:/xgear_tools/t4/role_neg
     監査 段 6 b: --b1 <倒れた人が戦っている bot のロールを頼む = 退ける> --b1neg <xgear.CCRoleYieldAny 1 = 前の作り = 名指し> --same <同じロール = 変えない>
       b1: --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCHitTest 6, xgear.CCHitTestDmg 5000" --client-exec "xgear.CCRoleReq 3, xgear.CCRoleReqAt 4"
     py -3 -X utf8 tools/net/xgear_role_check.py C:/xgear_tools/t4/role_pos --neg C:/xgear_tools/t4/role_neg --b1 C:/xgear_tools/t4/role_b1_def --b1neg C:/xgear_tools/t4/role_b1_neg --same C:/xgear_tools/t4/role_same"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def rd(d, f):
    p = os.path.join(d, f)
    return io.open(p, encoding="utf-8", errors="replace").read().splitlines() if os.path.exists(p) else []


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    d = sys.argv[1]
    S, C = rd(d, "server.log"), rd(d, "client.log")
    asked = [l for l in C if "[CC-ROLE] 手元: ロールを頼んだ → オペレーター" in l]
    arrived = [l for l in S if "[CC-ROLE] 依頼が届いた" in l and "オペレーター" in l]
    ok = [l for l in S if re.search(r"\[CC-ROLE\] 依頼（ServerRequestRole）: 認めた .*→ オペレーター", l)]
    yld = [re.search(r"譲った bot = (\S+?)（オペレーター → ([^・）]+)", l) for l in ok]   # 監査 段 6 b: 行に HP の前後が足された
    yld = [m for m in yld if m]
    dup = [re.search(r"重なり (\d+)", l) for l in S if "[CC-ROLE]" in l and "認めた" in l]
    dup = [int(m.group(1)) for m in dup if m]
    seen = [l for l in C if "[CC-ROLE] 手元: 自機のロール = オペレーター" in l]
    names = [l for l in S if "[CC-ROLE] 入ってきた: " in l]   # 監査 段 6 b C-2: 入ってきた人は空いているロールを先に決める（行の形が変わった）
    R = [
        (len(asked) == 1, "手元（クライアント）が口 ServerRequestRole でオペレーターを頼んだ", "%d 行" % len(asked)),
        (len(arrived) == 1, "サーバーに依頼が届いた（往復 100 ms の網を越えて）", "%d 行" % len(arrived)),
        (len(ok) == 1, "サーバー（GameMode）が認めた", "%d 行" % len(ok)),
        (len(yld) == 1, "人が優先 = オペレーターの味方の bot が依頼した人の前のロールへ譲った", ("%s → %s" % (yld[0].group(1), yld[0].group(2))) if yld else "未測定"),
        (bool(dup) and max(dup) == 0, "自分のチームのロールの重なり = 0（入ってきた時も依頼の後も）", "%s" % dup),
        (len(seen) >= 1, "手元に新しいロールが届いた（自機のロール = オペレーター）", "%d 行" % len(seen)),
        (bool(names) and all("PLAYER " in l for l in names), "入ってきた人の名札 = PLAYER n（PC の名前を配らない）", "%d 行" % len(names)),
        (any("手元の PlayerState の名前 = PLAYER " in l for l in C), "手元に届いた PlayerState の名前 = PLAYER n（エンジンの名前の欄も = 監査 段 6 b C-1）", "%d 行" % sum(1 for l in C if "手元の PlayerState の名前 = PLAYER " in l)),
    ]
    if "--neg" in sys.argv:
        nd = sys.argv[sys.argv.index("--neg") + 1]
        NS, NC = rd(nd, "server.log"), rd(nd, "client.log")
        rej = [l for l in NS if re.search(r"\[CC-ROLE\] 依頼（ServerRequestRole）: 退けた .*→ オペレーター（同じチームの人", l)]
        stay = [l for l in NC if "[CC-ROLE] 手元: 自機のロール = オペレーター" in l]
        R += [
            (len(rej) == 1, "陰性対照（xgear.CCRoleHumanHold 4 = その bot を人と見なす）: 依頼を退けた", "%d 行" % len(rej)),
            (len(stay) == 0, "陰性対照: 手元のロールは変わらない", "オペレーターの行 %d" % len(stay)),
        ]
    def arg(n):
        return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None
    if arg("--b1"):
        BS = rd(arg("--b1"), "server.log")
        dead = [l for l in BS if "被弾の向きの台本: PLAYER" in l]
        rj = [l for l in BS if re.search(r"\[CC-ROLE\] 依頼（ServerRequestRole）: 退けた .*→ オペレーター（そのロールの bot .* が戦っている", l)]
        R.append((len(dead) == 1 and len(rj) == 1, "監査 段 6 b B-1: 倒れた人が、戦っている bot のロールを頼む → 退けた（bot を満タンにしない・状態を消さない）", "倒した %d・退けた %d" % (len(dead), len(rj))))
    if arg("--b1neg"):
        NS2 = rd(arg("--b1neg"), "server.log")
        bad = [l for l in NS2 if "生きて戦っている bot を試合の途中で替えた" in l]
        R.append((len(bad) == 1, "B-1 の陰性対照（xgear.CCRoleYieldAny 1 = 前の作り）: 戦っている bot が試合の途中で替わった事を名指し", "%d 行" % len(bad)))
    # 🔴 RI1 段 5b A-7（docs/100 §20 の ⑤）: 試合中にロールを替える人の道は閉じた = 倒れている間の依頼も退ける。
    #   --closed <倒れている間に頼む・既定> / --open <陰性対照 = サーバーに xgear.CCRoleOpen 1（前の形）・空いているロールを頼む = 認める>
    #   回し方: --server-exec "xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 0, xgear.CCHitTest 6, xgear.CCHitTestDmg 5000[, xgear.CCRoleOpen 1]" --client-exec "xgear.CCRoleReq 4, xgear.CCRoleReqAt 4"
    #   🔴 この回から、上の --b1（その bot が戦っている）の枝へ届くのは xgear.CCRoleOpen 1 の時だけ（既定は手前の門で退く）
    if arg("--closed"):
        CS = rd(arg("--closed"), "server.log"); CC = rd(arg("--closed"), "client.log")
        dead = [l for l in CS if "被弾の向きの台本: PLAYER" in l]
        rj = [l for l in CS if re.search(r"\[CC-ROLE\] 依頼（ServerRequestRole）: 退けた .*（試合中は替えられない・倒れている 1）", l)]
        okc = [l for l in CS if re.search(r"\[CC-ROLE\] 依頼（ServerRequestRole）: 認めた", l)]
        roles = sorted(set(m.group(1) for m in (re.search(r"手元: 自機のロール = (\S+?)（", l) for l in CC) if m))
        R.append((len(dead) == 1 and len(rj) == 1 and len(okc) == 0 and len(roles) == 1, "段 5b A-7: 試合中・倒れている間のロールの依頼 = 退けた（手元のロールは変わらない）", "倒した %d・退けた %d・認めた %d・手元のロール %s" % (len(dead), len(rj), len(okc), roles)))
    if arg("--open"):
        OS = rd(arg("--open"), "server.log")
        oko = [l for l in OS if re.search(r"\[CC-ROLE\] 依頼（ServerRequestRole）: 認めた", l)]
        R.append((len(oko) == 1, "A-7 の陰性対照（xgear.CCRoleOpen 1 = 前の形）: 倒れている間の依頼が通った", "認めた %d 行" % len(oko)))
    if arg("--same"):
        SS = rd(arg("--same"), "server.log")
        sm = [l for l in SS if "同じロール = 変えない" in l]
        R.append((len(sm) == 1, "監査 段 6 b B-2: 同じロールの依頼 = 何もしない（再使用と壁を満に戻さない）", "%d 行" % len(sm)))
    for ok_, name, got in R:
        print("  %s %s ｜ %s" % ("✅" if ok_ else "❌", name, got))
    ng = sum(1 for r in R if not r[0])
    print("[ROLE-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
