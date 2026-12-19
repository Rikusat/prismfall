#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""xgear_probe_allow.py — 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-52）: 計器の命令の口（-XGearExec）の許可表と、撮りの台本の命令を突き合わせる。UE を起こさない。

  py -3 -X utf8 tools/net/xgear_probe_allow.py --list                 許可表を出す（名前・所・何をするか = XGearCCProbe.cpp の GAllow を読む）
  py -3 -X utf8 tools/net/xgear_probe_allow.py --recipes [名前 ...]   撮りの台本（下の RECIPES）の命令を全部 表に当てる（--gate で rc）
  py -3 -X utf8 tools/net/xgear_probe_allow.py --print <名前>         台本 1 本の命令の字を出す（rig.ps1 に渡す）
  py -3 -X utf8 tools/net/xgear_probe_allow.py --check "<命令の字>"   手で渡した命令の字を表に当てる
  py -3 -X utf8 tools/net/xgear_probe_allow.py --selftest             陰性対照 = 表の外の命令・項目を混ぜた字が ❌ になる事

見る事（XGearCCProbe.cpp の振る舞いと同じ決まり）:
  ・-XGearExec の命令（カンマ区切り）の名前 = 表の所が exec（1）か両方（3）
  ・xgear.CCShotList の項目（/ 区切り・名前@口=値+口=値）の口 = 表の所が shot（2）か両方（3）。🔴 製品の版だけ確かめる（開発の版は表を通さない）
  ・表に入れてはいけない名前（DENY = 網の監査 破-1 が名指しした見通しの門・規則・配る物の口）が表に無い事
ビルドの前に回す = 表は exe に焼かれる（足りない名前はビルド・監査・梱包のやり直しになる）。
"""
import io
import os
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCProbe.cpp")
# 網の監査 破-1（tools/look/cc_final/net_audit_pkg1.md）が名指しした口 = 表に入れない
DENY = ["xgear.CCVfxFoeLos", "xgear.CCVfxKillLos", "xgear.CCVfxHitLos", "xgear.CCHudKillMarkLos", "xgear.CCHudLosHi", "xgear.CCHudKillMarkAny", "xgear.CCSfxFoeGateOff",
        "xgear.CCAllySilFoeLos", "xgear.CC5tP", "xgear.CCProto", "xgear.CCTuneB", "xgear.CCSideSwap", "xgear.CCSeenBits", "xgear.CCDecoyTell", "xgear.CCTeamStateAll",
        "xgear.CCNetWaitAllow", "xgear.CCNetFirstHold",
        "xgear.CCVfxOldHitGate"]   # 監査 pkg1c 気づき 4: 前の VFX の道の門を外す口（PKG1 で足した・Cheat の印）
# 撮りの土台（tools/look/beta/hud4/scripts/h4_shot.sh と tools/xgear_ready.py --lookdev が置く物と同じ・秒だけ台本ごと）
BASE = "xgear.AutoPilot 1, xgear.SmokeSec %d, xgear.ShotSec 90, xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCBotPlayer 1, xgear.CCMatchSec 400, xgear.CCShotEvent 0, xgear.CCShotEvery 6, DisableAllScreenMessages"
STATIC = "xgear.CCBots 0, xgear.CCBotPlayer 0, xgear.CCIdleFwd 0, xgear.CCFxSet 0"
ROLE_BANNER_T = 1.0143
ROLE_JITTER = (3, 1)   # 🔴 HUD4l（Ric 2026-12-19・docs/78 §5z-59「登録し直す」）: ロールの組も撮るコマのずらしの番号をそろえる（tools/xgear_cc_hudfreeze.py の JITTER と同じ）。
#    基準 = この撮り方で登録し直した（xgear_pkg_shot.py set --keep-mask = 覆いと床は PKG1 のまま・前の枚 = C:\xgear_tools\hud4l\baseline_prev・REPORT_hud4l.md §4）。
#    そろえると待つコマが増え（項目ごとに 64 コマ）、色を赤へ替える場面（role<N>_red）は「替えて 3 コマ後 = TSR の前のコマの記憶が新しい色へ移る途中」から
#    「替えて 67 コマ後 = 落ち着いた色」に変わった（4 場面 = 塊の和 235〜375・床の遠い縁の細い線）。None に戻す = 前の撮り方（基準も前の枚へ戻すこと）
NOT_SHIPPED_PKG = "/Game/XGear/AI/FOX_01/skel/SKEL_FOX_01"   # 陽性対照: 開発の版には在る・製品の版の梱包には無い小さな資産（PRISMFALL の狐の骨組み 6.6 KB・CC は使わない = 梱包の一覧に 0 行）


def hudfreeze(group, bob=None):
    cmd = [sys.executable, "-X", "utf8", os.path.join(REPO, "tools", "xgear_cc_hudfreeze.py"), "--exec", group]
    if bob is not None:
        cmd += ["--bob", str(bob)]
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8").stdout.strip().splitlines()[-1]


def role(n, bob):
    b = (", xgear.CCShotBobT %s" % bob) if bob is not None else ""
    # 🔴 HUD4i: ロールの組も、試合開始の合図の歳をそろえる（基準 = 開発の版 4 本ずつ・輪の半径 83.63〜84.41 px = 覆いの内。4 組の重なりの真ん中 83.88 px = 1.0143 秒）。
    #    そろえないと、輪が覆いの外へ出たランで ❌（製品の版 build_i5 で 3 組 = 182〜1,018 画素・REPORT_hud4i.md §7）
    b += ", xgear.CCShotBannerAge %s" % ROLE_BANNER_T
    # 🔴 HUD4k: ロールの組も、撮るコマのずらしの番号をそろえる（基準の道具と同じ値 = tools/xgear_cc_hudfreeze.py の JITTER）
    if ROLE_JITTER is not None:
        b += ", xgear.CCShotJitter %d, xgear.CCShotJitterDF %d" % ROLE_JITTER
    return "%s, xgear.CCRole %d, %s, xgear.CCSkyT 90, xgear.CCHudMock 1%s, xgear.CCShotList role%d@/role%d_b@/role%d_red@xgear.CCTeamColor=2, xgear.CCShotPair 17" % (BASE % 50, n, STATIC, b, n, n, n)


def recipes(bob=None):
    r = {}
    for g in ("day", "night", "resp"):
        r[g] = "%s, %s" % (BASE % 50, hudfreeze(g, bob))
    for n in (1, 2, 3, 4):
        r["role%d" % n] = role(n, bob if bob is not None else 4.17)   # 🔴 HUD4i: ロールの組の基準は揺れの時計 4.17 秒で登録した（PKG1）= 既定で入れる（入れ忘れると 12 場面が 1.8〜4.3 万画素 外れた）
    # 導線（タイトル → 設定 → 確認部屋 → 試合の用意 → ロール選択 → 試合 → リザルト → タイトル）= ゲートの導線（gate_p3a.sh flow）と同じ命令
    r["flow"] = "xgear.AutoPilot 1, xgear.SmokeSec 170, xgear.ShotSec 2, xgear.CCFlowRig 2, xgear.CCFlowRigBot 1, xgear.CCFlowRigSet 1, xgear.CCFlowRigPrac 1, xgear.CCMatchSec 40, xgear.CCEndgameSec 25"
    # Ric が打つ行（試合を直に始める）
    r["match"] = "xgear.Shell 0, xgear.CCMatch 1, xgear.CCBots 1"
    # 陽性対照（読めなかったパッケージ）: 在る物 1 つ + 梱包に入れていない物 1 つを読んでみる
    r["ctl_load"] = "%s, xgear.ProbeLoad /Game/XGear/UI/CC/T_CC_H4S_store_hold_ring_fill, xgear.ProbeLoad %s" % (r["day"], NOT_SHIPPED_PKG)
    # 陰性対照 2（許可表の外・撮りの土台つき = 撮る口 17 が実際に回る）: 望み = -XGearExec の退け 5 個 + 項目の退け 2 個。--recipes の表では「表の外」と出るのが正しい
    r["neg2"] = ("%s, xgear.CCRole 0, %s, xgear.CCSkyT 90, xgear.CCHudMock 1, xgear.CCVfxFoeLos 0, xgear.CCAllySilFoeLos 0, xgear.CCTeamStateAll 1, xgear.CC5tP PanelSec=2.0, stat fps, "
                 "xgear.CCShotList a@xgear.CCHudLosHi=2/b@xgear.CCSfxFoeGateOff=1/c@xgear.CCHudMock=2, xgear.CCShotPair 17" % (BASE % 45, STATIC))
    # 陰性対照（輪の先読みを切る = 前の作り）
    r["day_nowarm"] = "%s, xgear.CCH4RadialWarm 0" % r["day"]
    return r


# 陰性対照（許可表の外）: 直す前の k1 で全部通った字（C:\xgear_tools\pkg1\rg_ship_k1_neg_before）。望み = -XGearExec 5 個 + 項目 2 個が退けられる
NEG = ("xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCVfxFoeLos 0, xgear.CCAllySilFoeLos 0, xgear.CCTeamStateAll 1, xgear.CC5tP PanelSec=2.0, stat fps, xgear.CCHudMock 1, "
       "xgear.CCShotList a@xgear.CCHudLosHi=2/b@xgear.CCSfxFoeGateOff=1/c@xgear.CCHudMock=2, xgear.CCShotPair 17, xgear.SmokeSec 35")


def table():
    s = io.open(SRC, encoding="utf-8").read()
    rows = re.findall(r'\{\s*TEXT\("([^"]+)"\),\s*(\d),\s*TEXT\("([^"]*)"\)\s*\}', s)
    return [(n, int(w), what) for n, w, what in rows]


def check(exec_str, tab):
    """戻り = (退けられる命令, 退けられる項目の口, 命令の数, 項目の口の数)"""
    ex = {n.lower() for n, w, _ in tab if w & 1}
    sh = {n.lower() for n, w, _ in tab if w & 2}
    bad_x, bad_s, nx, ns = [], [], 0, 0
    for c in [c.strip() for c in exec_str.split(",") if c.strip()]:
        name, _, arg = c.partition(" ")
        nx += 1
        if name.lower() not in ex:
            bad_x.append(name)
        if name.lower() == "xgear.ccshotlist":
            for it in [i for i in arg.strip().split("/") if i]:
                _nm, _, kv = it.partition("@")
                for q in [q for q in kv.split("+") if q]:
                    cv = q.split("=")[0]
                    ns += 1
                    if cv.lower() not in sh and cv not in bad_s:
                        bad_s.append(cv)
    return bad_x, bad_s, nx, ns


def main():
    a = sys.argv[1:]
    tab = table()
    if not tab:
        print("[PROBE-ALLOW] 🔴 許可表が読めない: %s" % SRC)
        return 1
    bob = a[a.index("--bob") + 1] if "--bob" in a else None
    if "--print" in a:
        print(recipes(bob)[a[a.index("--print") + 1]] if a[a.index("--print") + 1] != "neg" else NEG)
        return 0
    if "--list" in a:
        print("[PROBE-ALLOW] 許可表 %d 行（%s）" % (len(tab), os.path.relpath(SRC, REPO)))
        for n, w, what in tab:
            print("| `%s` | %s | %s |" % (n, {1: "命令の口", 2: "撮る口 17 の項目", 3: "両方"}[w], what))
        return 0
    rc = 0
    deny = [n for n, _, _ in tab if n.lower() in {d.lower() for d in DENY}]
    print("%s 表に入れてはいけない名前（監査 破-1 の名指し %d 個）: 表に在る = %d 個 %s" % ("✅" if not deny else "❌", len(DENY), len(deny), " ・ ".join(deny)))
    rc |= 1 if deny else 0
    if "--selftest" in a:
        bx, bs, nx, ns = check(NEG, tab)
        good = sorted(bx) == sorted(["xgear.CCVfxFoeLos", "xgear.CCAllySilFoeLos", "xgear.CCTeamStateAll", "xgear.CC5tP", "stat"]) and sorted(bs) == sorted(["xgear.CCHudLosHi", "xgear.CCSfxFoeGateOff"])
        print("%s 陰性対照（表の外を混ぜた字）: 命令 %d 個のうち退ける %d 個（%s）・項目の口 %d 個のうち退ける %d 個（%s）" % ("✅" if good else "❌", nx, len(bx), " ・ ".join(bx), ns, len(bs), " ・ ".join(bs)))
        return 0 if (good and not deny) else 1
    if "--check" in a:
        items = [("手で渡した字", a[a.index("--check") + 1])]
    else:
        rs = recipes(bob)
        names = [x for x in a[a.index("--recipes") + 1:] if not x.startswith("--") and x != bob] if "--recipes" in a else []
        # 陰性対照の台本（neg2 = わざと表の外を混ぜた字）は、名前で頼んだ時だけ当てる（既定の一覧に入れると道具がいつも ❌ になる）
        items = [(k, v) for k, v in rs.items() if (k in names) or (not names and k not in ("neg2",))]
    for k, v in items:
        bx, bs, nx, ns = check(v, tab)
        good = not bx and not bs
        rc |= 0 if good else 1
        print("%s %-11s 命令 %2d 個・項目の口 %2d 個 ｜ 表の外 = 命令 %d（%s）・項目の口 %d（%s）" % ("✅" if good else "❌", k, nx, ns, len(bx), " ・ ".join(bx), len(bs), " ・ ".join(bs)))
    print("[PROBE-ALLOW] %s ｜ 許可表 %d 行" % ("✅ 台本の命令は全部 表の内" if rc == 0 else "❌ 表の外の命令が在る", len(tab)))
    return rc if "--gate" in a else 0


if __name__ == "__main__":
    sys.exit(main())
