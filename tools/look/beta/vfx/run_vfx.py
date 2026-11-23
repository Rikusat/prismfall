# -*- coding: utf-8 -*-
"""docs/93 P1: VFX の枚を撮る（1 本 = 1 ジョブ・同じランの中で見えを切り替える）。
   框のリグ（xgear.CCRig 8）の状態の命令から、製品の道（xgear.CCVfxDo = 倒す・撃つ）を起こし、起こしてから決めた秒の後に撮る。
   状態の前に「待つだけ」の状態（3.2 秒）を挟む = 前の状態の余韻を次の枚に混ぜない（その枚は何も起きていない板 = 差を取る相手）。

   py -3 -X utf8 tools/look/beta/vfx/run_vfx.py <出力 dir> --looks neg,before[,now] [--frames ra:rb] [--ready "--skip-content --skip-build"] [--p1 15]
   出力: frame_*.png・states.txt（B<k> = 見え:場面）・XGear5.log・done.txt"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SHOTS = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
FR = "ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rc/chase/-15.5/-165.3/0.05/113.8/-8/88"
# 場面 = (名前, 起こす命令, 起こしてから撮るまでの秒)
SCENES = [("kf006", "xgear.CCVfxDo killfoe", 0.06), ("kf030", "xgear.CCVfxDo killfoe", 0.30), ("kf080", "xgear.CCVfxDo killfoe", 0.80),
          ("kf160", "xgear.CCVfxDo killfoe", 1.60), ("ka030", "xgear.CCVfxDo killally", 0.30),
          ("vo003", "xgear.CCVfxDo volley", 0.03), ("vo006", "xgear.CCVfxDo volley", 0.06), ("vo012", "xgear.CCVfxDo volley", 0.12),
          ("vf004", "xgear.CCVfxDo volleyfoe", 0.04), ("vf008", "xgear.CCVfxDo volleyfoe", 0.08)]
# 名前で頼んだときだけ入る場面（--scenes idle,…）: 何も起きていない板（機体の色分けを見る = docs/93 P1 3 つ目）
SCENES_EXTRA = [("idle", "xgear.CCVfxDo place", 0.60)]
# p252: skill scenes (asked by name with --scenes). The rig command skill:<key>:<role>[:<hold s>] presses the local pawn's skill key through the product input path.
#   name = <role letter a/d/s/o/j><key q/e/f/a><time>. After a long-lived skill (wall 8 s, fields 5-8 s, drone, clones) the next wait is 9.5 s.
SCENES_EXTRA += [("aq025", "xgear.CCVfxDo skill:q:0", 0.25), ("aq050", "xgear.CCVfxDo skill:q:0", 0.50), ("ae040", "xgear.CCVfxDo skill:e:0", 0.40), ("af020", "xgear.CCVfxDo skill:f:0", 0.20),
                 ("dq150", "xgear.CCVfxDo skill:q:1:0.3", 1.50), ("de080", "xgear.CCVfxDo skill:e:1", 0.80), ("df080", "xgear.CCVfxDo skill:f:1", 0.80),
                 ("sq100", "xgear.CCVfxDo ally:14:2|xgear.CCVfxDo skill:q:2:2.0", 1.00), ("se120", "xgear.CCVfxDo foe:14:0|xgear.CCVfxDo skill:e:2:2.0", 1.20), ("sf080", "xgear.CCVfxDo skill:f:2", 0.80),
                 ("oa150", "xgear.CCVfxDo skill:alt:3", 1.50), ("oq035", "xgear.CCVfxDo skill:q:3", 0.35), ("oe100", "xgear.CCVfxDo skill:e:3", 1.00),
                 ("of120", "xgear.CCVfxDo skill:f:3", 1.20), ("of165", "xgear.CCVfxDo skill:f:3", 1.65), ("of185", "xgear.CCVfxDo skill:f:3", 1.85),
                 ("jq050", "xgear.CCVfxDo skill:q:4", 0.50), ("je020", "xgear.CCVfxDo skill:e:4", 0.20), ("jf050", "xgear.CCVfxDo skill:f:4", 0.50)]
# 🔴 docs/78 §5t: 右クリックのアビリティ・ミラージュ・進む壁（名前で頼む）。xc = 敵のジャマーが透明（自機 = 敵の画面）/ xb = 敵のディフェンダーのバリア /
#    xr = 自機のサポートの道 / xw = 自機のディフェンダーの進む壁（敵を 16 m 前に置いて押す）/ xs = 自機のアサルトのスコープ（主観視点）/ xm = 自機のジャマーのミラージュ / xj = 自機のジャマーの透明（自分の画面 = 半透明）
SCENES_EXTRA += [("xc100", "xgear.CCVfxDo foe:14:0|xgear.CCVfxDo foeskill:alt:4:2.5", 1.00), ("xb080", "xgear.CCVfxDo foe:14:0|xgear.CCVfxDo foeskill:alt:1:2.5", 0.80),
                 ("xr080", "xgear.CCVfxDo skill:alt:2", 0.80), ("xw060", "xgear.CCVfxDo foe:16:0|xgear.CCVfxDo skill:q:1:0.2", 0.60), ("xw180", "xgear.CCVfxDo foe:16:0|xgear.CCVfxDo skill:q:1:0.2", 1.80),
                 ("xs100", "xgear.CCVfxDo skill:alt:0:2.5", 1.00), ("xm080", "xgear.CCVfxDo skill:f:4", 0.80), ("xj100", "xgear.CCVfxDo skill:alt:4:2.5", 1.00)]
LONG_AFTER = ("dq", "de", "df", "sf", "oe", "oa", "jq", "jf", "of", "xw", "xm", "xr")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--looks", default="neg,before")
    ap.add_argument("--frames", default="ra:rb")
    ap.add_argument("--ready", default="--skip-content --skip-build")
    ap.add_argument("--p1", default="15")
    ap.add_argument("--scenes", default="")
    ap.add_argument("--sec", type=int, default=0)
    ap.add_argument("--dist", default="18")
    ap.add_argument("--map", default="/Game/XGear/Maps/XGear_CCK_HaloB")   # 盤面 A = /Game/XGear/Maps/XGear_CC_BasinA
    ap.add_argument("--fr", default="")   # 框の定義を替える（盤面 A = sa/chase/-206/0/0.07/0/-8/88）
    a = ap.parse_args()
    look_cmd = {"neg": "xgear.CCFxLook 0|xgear.CCFxP1 0", "before": "xgear.CCFxLook 2|xgear.CCFxP1 0", "now": "xgear.CCFxLook 2|xgear.CCFxP1 %s" % a.p1,
                "p3": "xgear.CCFxLook 2|xgear.CCFxP1 3|xgear.CCTeamRim 1|xgear.CCTeamRimK 1.2", "p7": "xgear.CCFxLook 2|xgear.CCFxP1 7|xgear.CCTeamRim 1|xgear.CCTeamRimK 1.2",   # 🔴 t4 = rim0 の後の p7 が縁の光 切のまま撮れた（cvar は残る）
                # 重ね描きが描かれているかの確かめ（陰性対照 = 切・陽性対照 = 強さ 2.5）。cvar は残るので、どの見えも CCTeamRim と強さを書く
                "rim0": "xgear.CCFxLook 2|xgear.CCFxP1 3|xgear.CCTeamRim 0|xgear.CCTeamRimK 1.2", "rim1": "xgear.CCFxLook 2|xgear.CCFxP1 3|xgear.CCTeamRim 1|xgear.CCTeamRimK 1.2",
                "rimK": "xgear.CCFxLook 2|xgear.CCFxP1 3|xgear.CCTeamRim 1|xgear.CCTeamRimK 2.5", "tintK": "xgear.CCFxLook 2|xgear.CCFxP1 7|xgear.CCTeamRim 1|xgear.CCTeamRimK 2.5"}   # 🔴 now の既定は 15 = ビット 4・8 も入る。版を比べるときは p3・p7 を名指しする
    # 機体の色の膜（p223）の候補: 口は残るので、色の膜の見えは 5 つの口を全部書く
    def tint(wash, mine, glow, rpow, rop):
        return ("xgear.CCFxLook 2|xgear.CCFxP1 7|xgear.CCTeamRim 1|xgear.CCTeamRimK 1.2|xgear.CCTeamTintWash %s|xgear.CCTeamTintWashMine %s|xgear.CCTeamTintGlow %s|xgear.CCTeamTintRimPow %s|xgear.CCTeamTintRimOp %s"
                % (wash, mine, glow, rpow, rop))
    look_cmd.update({"p7": tint(0.06, 0.0, 5.0, 5.0, 0.8), "tA": tint(0.10, 0.04, 5.0, 2.6, 1.0), "tB": tint(0.18, 0.08, 4.0, 2.2, 1.0), "tC": tint(0.05, 0.0, 6.0, 2.0, 0.9), "tD": tint(0.14, 0.0, 4.5, 3.2, 1.0),
                     # t6 = 4 つとも機体が単色に近い（面が角ばっている = 縁の項が面の大半に掛かる）→ 縁を細く
                     "tE": tint(0.06, 0.0, 5.0, 5.0, 0.8), "tF": tint(0.10, 0.03, 4.0, 4.0, 0.6), "tG": tint(0.12, 0.05, 3.0, 6.0, 1.0), "tH": tint(0.20, 0.08, 3.5, 8.0, 0.5)})
    # p237: 素材つきの版（爆発のコマ送り・弾の尾の絵・機体の部品の残骸 = ビット 16）。p7 と同じ色の膜・P1 の口だけ 23
    look_cmd["p23"] = look_cmd["p7"].replace("xgear.CCFxP1 7", "xgear.CCFxP1 23")
    # p245: 効果の明るさを露出に合わせる口（p235）。口は残る = どの見えも書く。e1 / e0 = 既定の見え（p7）で 入 / 切
    look_cmd = {k: v + "|xgear.CCFxExpAuto 1" for k, v in look_cmd.items()}
    look_cmd["e1"] = look_cmd["p7"]
    look_cmd["e0"] = look_cmd["p7"].replace("xgear.CCFxExpAuto 1", "xgear.CCFxExpAuto 0")
    # p251: the shard shape switch (xgear.CCFxShard) stays set, so every look writes it. p7o / p23o = the previous opaque hex shards
    look_cmd = {k: v + "|xgear.CCFxShard 1" for k, v in look_cmd.items()}
    look_cmd["p7o"] = look_cmd["p7"].replace("xgear.CCFxShard 1", "xgear.CCFxShard 0")
    look_cmd["p15"] = look_cmd["p7"].replace("xgear.CCFxP1 7", "xgear.CCFxP1 15")   # p252: + skill effects (bit 8)
    look_cmd["p23o"] = look_cmd["p23"].replace("xgear.CCFxShard 1", "xgear.CCFxShard 0")
    scenes = [s for s in SCENES_EXTRA + SCENES if (not a.scenes and s not in SCENES_EXTRA) or s[0] in a.scenes.split(",")]
    A = "xgear.CCFxLook 2|xgear.CCFxP1 0|xgear.CCRole 0|xgear.CCVfxRigDistM %s|xgear.CCVfxDo place" % a.dist
    B, states = [], ["A:x"]
    prev_kill = True   # ランの始め・見えの切り替えの直後も長く待つ
    prev_long = False
    for lk in a.looks.split(","):
        for name, cmd, t in scenes:
            # 待つだけの状態: 撃破の後は残骸が 5.5 秒まで残る = 6.5 秒待つ（r2 = 前の場面の残骸が次の枚に写った = 批評役が「誰も倒れていないのに残骸」と書いた）
            wait = 9.5 if prev_long else (6.5 if prev_kill else 3.2)
            B.append("%s|xgear.CCFrameABSettleOnce %.1f" % (look_cmd[lk], wait)); states.append("%s:wait_%s" % (lk, name))
            prev_kill = "kill" in cmd
            prev_long = name[:2] in LONG_AFTER
            B.append("%s|%s|xgear.CCFrameABSettleOnce %.2f" % (look_cmd[lk], cmd, t)); states.append("%s:%s" % (lk, name))
    os.makedirs(a.out, exist_ok=True)
    for f in ("done.txt",):
        if os.path.exists(os.path.join(a.out, f)):
            os.remove(os.path.join(a.out, f))
    open(os.path.join(a.out, "states.txt"), "w", encoding="utf-8").write(",".join(states))
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        os.remove(f)
    nfr = len(a.frames.split(":"))
    sec = a.sec or int(60 + nfr * (len(B) * 3.6 + 8))
    extra = "xgear.CCMatch 1, xgear.CCPreSec 1, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCHud 0, xgear.CCFrameABSettle 1.0, xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8" % (a.fr or FR, a.frames, A, "||".join(B))
    env = dict(os.environ, MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    cmd = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", a.map] + a.ready.split() + \
          ["--lookdev", "--kill", "--skip-pull", "--lookdev-sec", str(sec), "--shots", "1", "--force-attack", "0", "--exec-extra", extra]
    with open(os.path.join(a.out, "ready.txt"), "wb") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=REPO)
    n = 0
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        shutil.copy(f, a.out); n += 1
    shutil.copy(r"C:\UE\XGear5\Saved\Logs\XGear5.log", os.path.join(a.out, "XGear5.log"))
    want = nfr * (len(B) + 2)
    open(os.path.join(a.out, "done.txt"), "w", encoding="utf-8").write("rc=%d 枚 %d / %d（状態 %d × 框 %d）秒の枠 %d" % (rc, n, want, len(B), nfr, sec))
    print(open(os.path.join(a.out, "done.txt"), encoding="utf-8").read())
    return 0 if n == want else 1


if __name__ == "__main__":
    sys.exit(main())
