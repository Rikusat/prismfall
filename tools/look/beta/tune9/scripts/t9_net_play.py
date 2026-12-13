# -*- coding: utf-8 -*-
"""tune9 段 1: 確認部屋で網の試合を 2 つの窓で起こす（Ric が手で試す・道具のランではない = 保存した設定を読む・走行の型は口で決める）。

  py -3 tools/look/beta/tune9/scripts/t9_net_play.py [--lag 100] [--jitter 10] [--loss 0] [--kind 1] [--role 0] [--bots 1] [--res 1600x900]

  窓 1 = サーバー（描かない・ログの窓）/ 窓 2 = クライアント（遊ぶ窓・自機は予測と照合で動く = 網の試合の手触り）。
  遅れ = 往復 ms（両側に半分ずつ = UE の網の模擬 NetEmulation.PktLag）・揺れ = 各側 ms・欠け = 各側 %。
  型 = 1 新しい走行（既定）/ 0 前の走行。🔴 型は試合の始めにサーバーが決める = 替える時は窓を閉じて --kind を替えて起こし直す。
  役 = 0 アサルト / 1 ディフェンダー / 2 サポート / 3 オペレーター / 4 ジャマー（入る人のロール）。bot = 1 で bot の試合（他機の浮き・跳ね返りの見えも見られる）。
  終わり方 = クライアントの窓を閉じる → サーバーも閉じる（この台本が待っている間）。Ctrl+C でも両方を閉じる。
"""
import argparse
import os
import subprocess
import sys
import time

ENGINE = os.environ.get("XGEAR_ENGINE_DIR", r"C:\Program Files\Epic Games\UE_5.7\Engine")
ED = os.path.join(ENGINE, "Binaries", "Win64", "UnrealEditor.exe")
UPROJECT = os.environ.get("XGEAR_UPROJECT", r"C:\UE\XGear5\XGear5.uproject")
MAP = "/Game/XGear/Maps/XGear_CCK_HaloB"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lag", type=float, default=0.0, help="往復の遅れ ms（各側に半分ずつ）")
    ap.add_argument("--jitter", type=float, default=0.0, help="揺れ ms（各側）")
    ap.add_argument("--loss", type=float, default=0.0, help="欠け %（各側）")
    ap.add_argument("--kind", type=int, default=1, choices=[0, 1], help="走行の型 1 = 新しい走行（既定）/ 0 = 前の走行")
    ap.add_argument("--role", type=int, default=0, choices=[0, 1, 2, 3, 4])
    ap.add_argument("--bots", type=int, default=1, choices=[0, 1])
    ap.add_argument("--res", default="1600x900")
    ap.add_argument("--port", type=int, default=7787)
    ap.add_argument("--dry", action="store_true", help="起こさずに命令だけ出す")
    a = ap.parse_args()
    emu = []
    if a.lag > 0:
        emu.append("NetEmulation.PktLag %d" % round(a.lag / 2.0))
    if a.jitter > 0:
        emu.append("NetEmulation.PktLagVariance %d" % round(a.jitter))
    if a.loss > 0:
        emu.append("NetEmulation.PktLoss %g" % a.loss)
    sx = ["xgear.CCMatch 1", "xgear.CCPreSec 3", "xgear.CCMoveKind %d" % a.kind, "xgear.CCRole %d" % a.role, "xgear.CCJoinNoFree 1", "xgear.CCBots %d" % a.bots] + emu
    srv = [ED, UPROJECT, MAP, "-server", "-nullrhi", "-log", "-nosplash", "-port=%d" % a.port, "-ExecCmds=" + ", ".join(sx)]
    rx, ry = a.res.lower().split("x")
    cli = [ED, UPROJECT, "127.0.0.1:%d" % a.port, "-game", "-windowed", "-ResX=%s" % rx, "-ResY=%s" % ry, "-nosplash"]
    if emu:
        cli.append("-ExecCmds=" + ", ".join(emu))
    print("[T9-NET-PLAY] 型 %d（%s）・役 %d・bot %d ｜ 遅れ 往復 %d ms・揺れ %d・欠け %g%%" % (a.kind, "新しい走行" if a.kind == 1 else "前の走行", a.role, a.bots, a.lag, a.jitter, a.loss))
    print("  サーバー: " + " ".join('"%s"' % x if " " in x else x for x in srv))
    print("  クライアント: " + " ".join('"%s"' % x if " " in x else x for x in cli))
    if a.dry:
        return 0
    ps = subprocess.Popen(srv)
    time.sleep(8.0)   # サーバーが聞き始めるまで（形 A の道具の実測 = 8 秒）
    pc = subprocess.Popen(cli)
    print("[T9-NET-PLAY] 起こした（サーバー pid %d・クライアント pid %d）。クライアントの窓を閉じると終わる" % (ps.pid, pc.pid))
    try:
        pc.wait()
    except KeyboardInterrupt:
        pc.terminate()
    finally:
        if ps.poll() is None:
            ps.terminate()
            try:
                ps.wait(timeout=10)
            except Exception:  # noqa: BLE001
                ps.kill()
    print("[T9-NET-PLAY] 閉じた")
    return 0


if __name__ == "__main__":
    sys.exit(main())
