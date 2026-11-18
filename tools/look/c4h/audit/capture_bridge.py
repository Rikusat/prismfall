# -*- coding: utf-8 -*-
"""C-4H 段 4: 可動橋の見えの監査の枚を撮る（1 本 = 1 ジョブ・框のリグ xgear.CCRig 8・HUD なし・置いたカメラ）。
框ごとに 6 状態 = A（組み込み後・立った姿）/ B1（組み込み前・立った）/ B2（後・倒れた）/ B3（前・倒れた）/ B4（後・途中 41°）/ B5（前・途中）。
組み込み前 = xgear.CCKitAsset 29323511（資産の報告 §7）。途中 = xgear.CCBridgeAngle 41（立った姿 82.5° の半分）。
既定へ戻す一覧は tools/xgear_cc_freeze.py の CMD_A（画素の基準と同じ条件）を写し、橋の行だけを立った姿へ替える。
  py -3 -X utf8 capture_bridge.py <出力 dir> [--sec 900] [--polish] [--prev <マスク>]   → 撮った枚を出力 dir へ写す（Saved/Screenshots/XGearAuto）
  --prev = 「前」を xgear.CCKitAsset <マスク> にする（C-4H 段 6 = この版の資産の前の既定と比べる）
  --polish = 磨きの回（2 回目から）: 「前」= 磨く前（xgear.CCBridgeLook 0 = 腕と重りは倒れた姿の向きで固定・索なし）・「後」= 既定（7）。
    🔴 組み込み前（xgear.CCKitAsset 29323511）との比べは 1 回目（r1）で済んだ = 磨きの回は「磨く前 → 後」だけを測る
  🔴 r2 から 08・09（葉の上・葉の先）は置いたカメラ（a_leaf・a_head = 機体の目の高さ = 床板 + 2.0〜2.5m）。
    r1 の p_br_leaf・p_br_head（機体を置く框）は立った姿で機体が宙に置かれて落ち、倒れた姿の枚に葉が写らなかった（批評役 4 体とも指摘・A↔A2 = 50）"""
import glob
import os
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
sys.path.insert(0, os.path.join(REPO, "tools"))
import xgear_cc_freeze as FZ  # noqa: E402

PRE = 29323511
MID = 41
# 框 = 名前/類/x/y/z/向き°/俯角°/水平画角°（盤面の座標 m・向き = atan2(dy, dx)・+ = 上を見る）。北東 = y と向きを反転
SE = [
    ("a_side", 9.0, -189.4, 25.0, 55.0, 2.0, 70.0),     # 遠く: 外環の側の上空から倒れた葉の全体
    ("a_up", 9.0, -189.4, 25.0, 40.0, 22.0, 75.0),      # 遠く: 同じ所から立った葉（高さ 178m）と塔
    ("a_under", 10.0, -2.0, -4.5, -27.7, 55.8, 75.0),   # 近く: 結晶の内部の床から落とし口（SE#1）の下面を見上げる
    ("a_top", 195.0, -140.0, 34.0, 138.0, -15.0, 60.0),  # 近く: 塔の頂の天秤の腕と釣り合い重り
    ("x_cw", 185.0, -135.0, 26.0, 109.0, -9.0, 55.0),    # 敵対役だけ: 釣り合い重りの寄り
    ("x_winch", 190.0, -95.0, 5.0, 209.0, -7.0, 60.0),   # 敵対役だけ: 巻き上げ機の小屋の寄り
    ("x_saddle", 75.0, -60.0, 16.0, 126.0, -9.0, 60.0),  # 敵対役だけ: 水道橋の上の受け台の寄り
    # 🔴 r2: 葉の上・葉の先（倒れた姿の床板 + 2.0〜2.5m = 機体の目の高さ・葉の芯の上・中央を向く）。床板の高さ = design_c2p.deck_z（r 150 = 6.24m・r 40 = 18.24m）
    ("a_leaf", 122.9, -86.0, 8.2, 145.0, 0.0, 75.0),     # 近く: 倒れた葉の道の上（r 150）から先を見る
    ("a_head", 29.49, -20.65, 24.5, 145.0, -25.0, 75.0),  # 近く: 葉の先の部（r 36・床板 18.5m + 6m）から採取台と落とし口 2 つを見下ろす（目の高さ 2.5m では欄干に遮られて口が写らない = 試し撮り armtest）
]
MIRROR = {"a_side", "a_up", "a_under", "a_top", "a_leaf", "a_head"}   # 北東の鏡映を撮る框（陰性対照）
LAYOUT_FR = ["p_br_root", "p_br_rootR"]   # 配置ファイルの框（機体の目の高さ）


def frames():
    xf, names = [], []
    for n, x, y, z, yaw, pit, fov in SE:
        xf.append("%s/aerial/%.2f/%.2f/%.2f/%.1f/%.1f/%.1f" % (n, x, y, z, yaw, pit, fov))
        names.append(n)
        if n in MIRROR:
            xf.append("%sR/aerial/%.2f/%.2f/%.2f/%.1f/%.1f/%.1f" % (n, x, -y, z, -yaw, pit, fov))
            names.append(n + "R")
    xf.append("xbrE/aerial/300/-260/120/137.5/-17/70")
    xf.append("xbrER/aerial/300/260/120/-137.5/-17/70")
    names += ["xbrE", "xbrER"] + LAYOUT_FR
    return "~".join(xf), names


def cmd(sec, polish=False, only=None, prev=None):
    xf, names = frames()
    if only:
        names = [n for n in names if n in only]      # 🔴 C-4H 段 5: --only = 撮る框を絞る（足す框の一覧は全部のまま = 名前で選ぶ）
        assert names, "🔴 --only の框が一つも無い"
    cmd_a = FZ.CMD_A.replace("xgear.CCBridge -1", "xgear.CCBridge 0|xgear.CCBridgeAngle -1")
    assert cmd_a != FZ.CMD_A and "xgear.CCKitAsset -1" in cmd_a and "xgear.CCBridgeLook 15" in cmd_a
    # 🔴 C-4H 段 5: --floor = 葉の道の面の床の材の前後（前 = xgear.CCBridgeLook 7 = 段 4 の既定）
    before = ("xgear.CCBridgeLook 7" if polish == "floor" else "xgear.CCBridgeLook 0") if polish else "xgear.CCKitAsset %d" % PRE
    # 🔴 C-4H 段 6: --prev <マスク> = 「前」= この版の資産を入れる前の既定（段 5 の既定 129986807 = 段 4 の資産 + 段 5 の磨き）。r4 = 前の 28.5 点からの動き
    if prev is not None:
        before = "xgear.CCKitAsset %d" % prev
    states_b = "||".join([
        before,
        "xgear.CCBridge 1",
        "xgear.CCBridge 1|%s" % before,
        "xgear.CCBridgeAngle %d" % MID,
        "xgear.CCBridgeAngle %d|%s" % (MID, before),
    ])
    extra = ("xgear.CCHud 0, xgear.CCFrameABSettle 2.5, xgear.CCFrameExtra %s, xgear.CCFrameOnly %s, xgear.CCFrameABCmdA %s, xgear.CCFrameABCmdB %s, xgear.CCRig 8"
             % (xf, ":".join(names), cmd_a, states_b))
    return [sys.executable, os.path.join(REPO, "tools", "xgear_ready.py"), "--field", "cc", "--map", FZ.MAP, "--skip-content", "--skip-build",
            "--lookdev", "--kill", "--lookdev-sec", str(sec), "--shots", "2", "--force-attack", "0", "--exec-extra", extra], names


def main():
    out = sys.argv[1]
    sec = int(sys.argv[sys.argv.index("--sec") + 1]) if "--sec" in sys.argv else 900
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else None
    prev = int(sys.argv[sys.argv.index("--prev") + 1]) if "--prev" in sys.argv else None
    c, names = cmd(sec, polish=("floor" if "--floor" in sys.argv else ("--polish" in sys.argv)), only=only, prev=prev)
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, MSYS_NO_PATHCONV="1", XGEAR_RUN_BY="cc")
    r = subprocess.run(c, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    open(os.path.join(out, "ready.txt"), "w", encoding="utf-8").write((r.stdout or "") + (r.stderr or ""))
    shot = os.path.join(r"C:\UE\XGear5\Saved\Screenshots\XGearAuto")
    n = 0
    for p in glob.glob(os.path.join(shot, "frame_*.png")):
        shutil.copy2(p, out)
        n += 1
    shutil.copy2(r"C:\UE\XGear5\Saved\Logs\XGear5.log", os.path.join(out, "XGear5.log"))
    want = len(names) * 6
    print("rc=%d 枚 %d（期待 %d = 框 %d × 6 状態）→ %s" % (r.returncode, n, want, len(names), out))


if __name__ == "__main__":
    main()
