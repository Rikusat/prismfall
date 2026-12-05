# -*- coding: utf-8 -*-
"""β 夜（Ric 2026-11-26・docs/80 §13.21）: 読みやすさの枚を撮る（1 本 = 1 ジョブ・同じランの中で 時刻 と 場面 を切り替える）。
   「敵と味方の機体・チームの色・弾・拠点の輪・名前の札と、背景の明るさの差を、夕暮れと夜の同じ場面で画素で測る」ための枚。読む道具 = night_read.py。
   框 = 乗っているカメラ（ra = コアの白い結晶の前 / rb = 西の外環 = 影のある床と空 / rd = 青の拠点から北 = 拠点の床の線）。
   時刻 = D（夕暮れ = xgear.CCNightT 0）/ N（夜 = 300）/ X（わざと暗くしすぎた版 = 夜の光を 0.12 倍 = 陰性対照）[/ M（中ほど = 230）]。
   場面（時刻ごと・この順）:
     bg   = 機体なし（敵と味方を自機の後ろへ）・HUD なし            → 背景の板
     pl   = 敵（左）と味方（右）を前 18 m に・HUD なし              → 機体の窓（夕暮れの pl − bg から作り、同じ窓を全部の時刻に使う）
     hud  = pl と同じ置き方・HUD あり                               → 名前の札・HUD の板（hud − pl）
     vo   = 自機が撃つ（0.06 秒後）・HUD なし                       → 味方の弾（vo − pl）
     vf   = 敵が撃つ（0.08 秒後）・HUD なし                         → 敵の弾（vf − pl）
   夕暮れだけ: mk_<類> = 印の材（xgear.CCKitMark <類>）で 拠点の輪・床の線・高い印 の窓を作る。
   py -3 -X utf8 tools/look/beta/board/run_night_read.py <出力 dir> [--times D,N,X] [--frames ra:rb:rd] [--ready "--skip-content --skip-build"] [--dark "<LBParam>"]
   出力: frame_*.png・states.txt（B<k> = 時刻:場面）・XGear5.log・done.txt"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SHOTS = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
FR = "ra/chase/-57.36/-81.92/0.07/55/-8/88~rb/chase/-215/0/0.07/90/-8/88~rd/chase/0/-196/0.07/90/-8/88~rl/chase/0/-104/0.07/90/-8/88"
# わざと暗くしすぎた版（陰性対照）: 夜の鍵の光と空の光を 0.12 倍・空の色の尺 0.25・雲海 0.3
DARK = "NgSunLux=0.25:NgSkyInt=0.45:NgGradK=0.25:NgCSeaLitK=0.12:NgCSeaShadeK=0.12"
TIME = {"D": "xgear.CCNight 1|xgear.CCNightT 0|xgear.LBParam -", "E": "xgear.CCNight 1|xgear.CCNightT 0|xgear.LBParam -", "N": "xgear.CCNight 1|xgear.CCNightT 300|xgear.LBParam -",
        "M": "xgear.CCNight 1|xgear.CCNightT 230|xgear.LBParam -"}
MARKS = ["ZONE", "MARK", "GLOW_A", "GLOW_B", "GLOW_W"]
LOOK = "xgear.CCFxLook 2|xgear.CCFxP1 7|xgear.CCTeamRim 1|xgear.CCTeamRimK 1.2|xgear.CCFxExpAuto 1|xgear.CCFxShard 1"
# 素材の回: 効果の版を足して測る（XG_READ_LOOK_ADD="xgear.CCFxSet 6" = 新しい弾で朝の読みやすさを測る・空 = 既定のまま）
if os.environ.get("XG_READ_LOOK_ADD"):
    LOOK += "|" + os.environ["XG_READ_LOOK_ADD"]
AWAY = "xgear.CCVfxDo foe:-40:-8|xgear.CCVfxDo ally:-40:8"
HERE = "xgear.CCVfxDo foe:18:-3.5|xgear.CCVfxDo ally:18:5"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--times", default="D,N,X,E")      # E = 夕暮れをもう 1 回（揺れの床）
    ap.add_argument("--frames", default="ra:rb:rd")
    ap.add_argument("--ready", default="--skip-content --skip-build")
    ap.add_argument("--dark", default=DARK)
    ap.add_argument("--night", default="")       # 夜（N）に足す LBParam（値を振るとき）
    ap.add_argument("--sec", type=int, default=0)
    ap.add_argument("--marks", default=",".join(MARKS))
    # 🔴 空の流れ（docs/80 §13.23）: 流れの時刻（xgear.CCSkyT）を名前つきで足す。例 --sky "m=0,a=45,s=180,b=135,c=240,n=300"（D・N・X・E = 前の仕組み = xgear.CCNightT のまま）
    ap.add_argument("--sky", default="")
    a = ap.parse_args()
    TIME["X"] = "xgear.CCNight 1|xgear.CCNightT 300|xgear.LBParam %s" % a.dark
    for k in list(TIME):
        TIME[k] += "|xgear.CCSkyT -1"
    for kv in [x for x in a.sky.split(";" if ";" in a.sky else ",") if x]:
        k, v = kv.split("=", 1)
        tv, lb = (v.split("+", 1) + ["-"])[:2]      # 時刻 + 足す LBParam（値を振る・例 p=0+SfMornSkyLumB=0.95:FloorGain=0.85）
        TIME[k] = "xgear.CCNight 1|xgear.CCNightT -1|xgear.CCSkyT %s|xgear.LBParam %s" % (tv, lb)
    if a.night:
        TIME["N"] = "xgear.CCNight 1|xgear.CCNightT 300|xgear.LBParam %s" % a.night
    A = "%s|xgear.CCRole 0|xgear.CCHud 0|xgear.CCKitMark -|xgear.CCNight 1|xgear.CCNightT 0|xgear.CCSkyT -1|xgear.LBParam -|%s" % (LOOK, AWAY)
    B, states = [], ["A:x"]

    def add(tag, cmd, wait):
        B.append("%s|%s|xgear.CCFrameABSettleOnce %.2f" % (LOOK, cmd, wait))
        states.append(tag)
    for t in a.times.split(","):
        tc = TIME[t]
        # 🔴 框のリグは状態ごとに「A の命令 → その状態の命令」を回す = どの状態も 時刻・HUD・印・置き方 を全部書く
        add("%s:bg" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s" % (tc, AWAY), 3.4)      # 時刻を替えた直後 = 空の光の写しが落ち着くまで待つ
        add("%s:pl" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s" % (tc, HERE), 1.8)
        add("%s:hud" % t, "%s|xgear.CCHud 1|xgear.CCKitMark -|%s" % (tc, HERE), 1.8)
        add("%s:pl2" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s" % (tc, HERE), 1.8)     # 揺れの床（pl ↔ pl2）+ 撃つ前の板
        add("%s:vo" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s|xgear.CCVfxDo volley" % (tc, HERE), 0.06)
        add("%s:w" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s" % (tc, HERE), 3.2)
        add("%s:vf" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s|xgear.CCVfxDo volleyfoe" % (tc, HERE), 0.08)
        add("%s:w2" % t, "%s|xgear.CCHud 0|xgear.CCKitMark -|%s" % (tc, AWAY), 3.2)
        if t == "D":
            for mk in [m for m in a.marks.split(",") if m]:
                add("D:mk_%s" % mk, "%s|xgear.CCHud 0|xgear.CCKitMark %s|%s" % (tc, mk, AWAY), 1.6)
            add("D:bg2", "%s|xgear.CCHud 0|xgear.CCKitMark -|%s" % (tc, AWAY), 1.6)       # 印を外した板（揺れの床 bg ↔ bg2）
    os.makedirs(a.out, exist_ok=True)
    for f in ("done.txt",):
        if os.path.exists(os.path.join(a.out, f)):
            os.remove(os.path.join(a.out, f))
    open(os.path.join(a.out, "states.txt"), "w", encoding="utf-8").write(",".join(states))
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        os.remove(f)
    nfr = len(a.frames.split(":"))
    sec = a.sec or int(70 + nfr * (sum(float(b.rsplit(" ", 1)[1]) + 1.4 for b in B) + 10))
    extra = ("xgear.CCMatch 1, xgear.CCPreSec 1, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCHud 0, xgear.CCFrameABSettle 1.0, "
             "xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8" % (FR, a.frames, A, "||".join(B)))
    env = dict(os.environ, MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    cmd = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", "/Game/XGear/Maps/XGear_CCK_HaloB"] + a.ready.split() + \
          ["--lookdev", "--kill", "--skip-pull", "--lookdev-sec", str(sec), "--shots", "1", "--force-attack", "0", "--exec-extra", extra]
    with open(os.path.join(a.out, "ready.txt"), "wb") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=REPO)
    n = 0
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        shutil.copy(f, a.out)
        n += 1
    shutil.copy(r"C:\UE\XGear5\Saved\Logs\XGear5.log", os.path.join(a.out, "XGear5.log"))
    want = nfr * (len(B) + 2)
    open(os.path.join(a.out, "done.txt"), "w", encoding="utf-8").write("rc=%d 枚 %d / %d（状態 %d × 框 %d）秒の枠 %d" % (rc, n, want, len(B), nfr, sec))
    print(open(os.path.join(a.out, "done.txt"), encoding="utf-8").read())
    return 0 if n == want else 1


if __name__ == "__main__":
    sys.exit(main())
