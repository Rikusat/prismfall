# -*- coding: utf-8 -*-
"""β: 名札と壁越しの味方の影の枚を撮る（Ric 2026-11-23・docs/78 §5p-3・§5p-4・1 本 = 1 ジョブ・同じランの中で切り替える）。
   撮るリグ（xgear.CCVfxDo の ally: / foe: / wall: = p230）で機体と結晶の壁を置き、名札の 5 つの口を状態ごとに全部書く（口は残る）。
   框 = 乗っているカメラ 1 つ（ra = コアの白い結晶へ向く）。HUD を描く（名札は HUD）。
   py -3 -X utf8 tools/look/beta/board/run_np.py <出力 dir> [--ready "--skip-content --skip-build"] [--sec N]
   出力: frame_*.png・states.txt（B<k> = 札）・XGear5.log・done.txt"""
import argparse
import glob
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
SHOTS = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
FR = "ra/chase/-57.36/-81.92/0.07/55/-8/88"


def look(ally, sil, px, op=0.55, glow=5.0, foelos=1, rect=1):
    return "xgear.CCHudAllyLook %d|xgear.CCAllySil %d|xgear.CCHudNamePx %s|xgear.CCAllySilOp %s|xgear.CCAllySilGlow %s|xgear.CCAllySilWhy 1|xgear.CCAllySilFoeLos %d|xgear.CCAllySilRect %d" % (ally, sil, px, op, glow, foelos, rect)


P = look(0, 0, 0)
N = look(1, 1, 15)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--ready", default="--skip-content --skip-build")
    ap.add_argument("--sec", type=int, default=0)
    a = ap.parse_args()
    A = "xgear.CCFxLook 2|xgear.CCFxP1 7|xgear.CCRole 0|xgear.CCHud 1|%s|xgear.CCVfxDo ally:12:-3.5|xgear.CCVfxDo foe:12:3.5" % N
    S = []   # (札, 命令, 待つ秒)
    # 🔴 框のリグは状態ごとに「A の命令 → その状態の命令」を回す（np4 = 状態に置き方を書かないと、機体が A の置き方へ戻った）= どの状態も置き方と 5 つの口を全部書く
    OPEN = "xgear.CCVfxDo ally:12:-3.5|xgear.CCVfxDo foe:12:3.5|"
    HIDE_A = "xgear.CCVfxDo hide:ally|xgear.CCVfxDo foe:10:6|"
    MIX = "xgear.CCVfxDo hide:ally|xgear.CCVfxDo infront:foe:9|"
    HIDE_F = "xgear.CCVfxDo ally:10:-6|xgear.CCVfxDo hide:foe|"
    # ---- 1. 字の大きさ（味方と敵を開けた所に）
    for px in (12, 14, 15, 16, 18, 0):
        S.append(("font%d" % px, OPEN + look(1, 1, px), 1.6))
    # ---- 2. 味方が見えている: 前 ↔ 今（菱形・囲い・棒が消え、役の字と名前だけ）
    S.append(("open_P", OPEN + P, 1.6))
    S.append(("open_N", OPEN + N, 1.6))
    # ---- 3. 味方が不透明な物の向こう（hide:ally）・敵は開けた所: 前 → 今 → 影なし → 強い影 → 前
    S.append(("wall_P", HIDE_A + P, 2.2))
    S.append(("wall_N", HIDE_A + N, 2.2))
    S.append(("wall_Nnosil", HIDE_A + look(1, 0, 15), 2.2))
    S.append(("wall_Nstrong", HIDE_A + look(1, 1, 15, 1.0, 8.0), 2.2))
    S.append(("wall_P2", HIDE_A + P, 2.2))
    # ---- 4. 隠れた味方の手前に敵（自機 → 味方の線の上・9 m）: 影が敵を塗らないか（濃さ 0.55 / 1.0 / 影なし）
    S.append(("mix_N", MIX + N, 2.2))
    S.append(("mix_Nstrong", MIX + look(1, 1, 15, 1.0, 8.0), 2.2))
    S.append(("mix_Nnosil", MIX + look(1, 0, 15), 2.2))
    # p233: 方式 2（画素ごとに手前の機体を除く = CustomDepth）= 手前の敵の外側に影が残る
    S.append(("mix_N2", MIX + look(1, 2, 15), 2.2))
    S.append(("mix_N2strong", MIX + look(1, 2, 15, 1.0, 8.0), 2.2))
    S.append(("wall_N2", HIDE_A + look(1, 2, 15), 2.2))
    # ---- 5. 陰性対照: 敵が不透明な物の向こう・味方が開けた所（影の入 / 切 / 強いで差 0 画素）
    S.append(("neg_N", HIDE_F + N, 2.2))
    S.append(("neg_Nnosil", HIDE_F + look(1, 0, 15), 2.2))
    S.append(("neg_Nstrong", HIDE_F + look(1, 1, 15, 1.0, 8.0), 2.2))
    # ---- 6. 監査 β P3a B-1: 遮蔽の裏の味方の手前（同じ遮蔽の裏 = 見通しの無い所）に敵。直す前（FoeLos 0）= 影が消える / 直した後 = 影は出たまま / 影なし / 見えている敵（9 m）= 影を出さない（証人）
    # 置き方: 敵 = 不透明な物の裏でいちばん近い所（hide:foe = カメラからの 3 本が全部 塞がれる）・味方 = 同じ線の 6 m 奥（敵より 1 m 以上 奥が要る）
    B1 = "xgear.CCVfxDo hide:foe|xgear.CCVfxDo ally:46:0|"
    S.append(("b1_before", B1 + look(1, 1, 15, 1.0, 8.0, 0), 2.4))
    S.append(("b1_after", B1 + look(1, 1, 15, 1.0, 8.0, 1), 2.4))
    S.append(("b1_nosil", B1 + look(1, 0, 15, 1.0, 8.0, 1), 2.4))
    S.append(("b1_seen", MIX + look(1, 1, 15, 1.0, 8.0, 1), 2.4))
    # ---- 7. p239: 重なりの比べ方（球だけ = 前 ↔ 箱の角の矩形 = 今）。正面の遮蔽の裏の味方
    S.append(("wall_Nsphere", HIDE_A + look(1, 1, 15, 1.0, 8.0, 1, 0), 2.2))
    S.append(("wall_Nrect", HIDE_A + look(1, 1, 15, 1.0, 8.0, 1, 1), 2.2))
    B = ["%s|xgear.CCFrameABSettleOnce %.1f" % (cmd, t) for _n, cmd, t in S]
    states = ["A:x"] + ["%s:%s" % ("np", n) for n, _c, _t in S]
    os.makedirs(a.out, exist_ok=True)
    if os.path.exists(os.path.join(a.out, "done.txt")):
        os.remove(os.path.join(a.out, "done.txt"))
    open(os.path.join(a.out, "states.txt"), "w", encoding="utf-8").write(",".join(states))
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        os.remove(f)
    sec = a.sec or int(70 + 2 * (sum(t for _n, _c, t in S) + len(S) * 1.2 + 12))
    extra = ("xgear.CCMatch 1, xgear.CCPreSec 1, xgear.CCMatchSec 900, xgear.CCEndgameSec 800, xgear.CCBots 0, xgear.CCHud 1, xgear.CCFrameABSettle 1.0, "
             "xgear.CCFrameUi 1, xgear.CCFrameExtra %s, xgear.CCFrameOnly ra:d1, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8" % (FR, A, "||".join(B)))
    env = dict(os.environ, MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    cmd = ["py", "-3", os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", "/Game/XGear/Maps/XGear_CCK_HaloB"] + a.ready.split() + \
          ["--lookdev", "--kill", "--skip-pull", "--lookdev-sec", str(sec), "--shots", "1", "--force-attack", "0", "--exec-extra", extra]
    with open(os.path.join(a.out, "ready.txt"), "wb") as fh:
        rc = subprocess.call(cmd, stdout=fh, stderr=subprocess.STDOUT, env=env, cwd=REPO)
    n = 0
    for f in glob.glob(os.path.join(SHOTS, "frame_*.png")):
        shutil.copy(f, a.out); n += 1
    shutil.copy(r"C:\UE\XGear5\Saved\Logs\XGear5.log", os.path.join(a.out, "XGear5.log"))
    want = 2 * (len(B) + 2)
    open(os.path.join(a.out, "done.txt"), "w", encoding="utf-8").write("rc=%d 枚 %d / %d（状態 %d）秒の枠 %d" % (rc, n, want, len(B), sec))
    print(open(os.path.join(a.out, "done.txt"), encoding="utf-8").read())
    return 0 if n == want else 1


if __name__ == "__main__":
    sys.exit(main())
