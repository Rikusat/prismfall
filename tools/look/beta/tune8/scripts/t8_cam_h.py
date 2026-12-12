# -*- coding: utf-8 -*-
"""tune8 追記 1: カメラの上げ幅を焼いた版の確かめ（cam_h.txt のランを読む・読むだけ）。

  py -3 -X utf8 tools/look/beta/tune8/scripts/t8_cam_h.py <ue.log> [<ue.log> …]   = ランごとに 1 行

  getall SpringArmComponent RelativeLocation の 4 回（① 既定 ② H の後 ③ もう一度 H の後 ④ 外した口 xgear.CCCamUpAll 0.4 の後）から、
  H で高さが変わった機体（= 自機）のアームの根の z を並べる。上げ幅 = ① − ②（cm）。③ = ① に戻るか。④ = ③ と同じか（陰性対照）。
  [CC-CAM] の行の「ロールの持ち上げ」の値の並び・[CC-KEY] H の行の数・外した口を打った時に「認識されない」の行が出たかも出す。
"""
import io
import re
import sys

RG = re.compile(r"(XGearCCPawn_\d+)\.(\w+)\.RelativeLocation = \(X=([-\d.]+),Y=([-\d.]+),Z=([-\d.]+)\)")
RS = re.compile(r"\[CC-ROLE-SCRIPT\] t=[0-9.]+ 試合 [0-9.]+ 打つ: (.*)")
RC = re.compile(r"\[CC-CAM\].*ロールの持ち上げ \+([-0-9.]+)m")
RK = re.compile(r"\[CC-KEY\] H")
RROLE = re.compile(r"\[CC-PROTO-SET\] ロール (\d+)|自機の役 = (\d+)|\[CC-ROLE\] .*?役 (\d+)")
ROLES = ["アサルト", "ディフェンダー", "サポート", "オペレーター", "ジャマー"]
BAKED = [15.0, 35.0, 30.0, 40.0, 20.0]


def read(p):
    snaps, cur, cams, keys, unk, cmd = [], None, [], 0, 0, ""
    for l in io.open(p, encoding="utf-8", errors="replace"):
        m = RS.search(l)
        if m:
            cmd = m.group(1).strip()
            if cmd.startswith("getall "):
                cur = {}
                snaps.append(cur)
            else:
                cur = None
            continue
        m = RG.search(l)
        if m and cur is not None:
            cur[m.group(1)] = float(m.group(5))
            continue
        m = RC.search(l)
        if m:
            cams.append(float(m.group(1)))
        if RK.search(l):
            keys += 1
        if "CCCamUpAll" in l and ("not recognized" in l.lower() or "認識" in l or "Command not" in l):
            unk += 1
    return snaps, cams, keys, unk


def main():
    print("| ラン | 自機 | ① 既定 z cm | ② H の後 | ③ もう一度 H | ④ 外した口の後 | 上げ幅 ① − ② cm | ③ = ① | ④ = ③（陰性対照）| [CC-CAM] の持ち上げ m の並び | H の行 |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for p in sys.argv[1:]:
        snaps, cams, keys, unk = read(p)
        if len(snaps) < 4:
            print("| %s | getall が %d 回（4 回の筈）|" % (p, len(snaps)))
            continue
        own = None
        for k in snaps[0]:
            if k in snaps[1] and abs(snaps[0][k] - snaps[1][k]) > 0.5:
                own = k
        if own is None:
            print("| %s | H で高さが変わった機体が無い（① と ② が同じ）|" % p)
            continue
        z = [s.get(own) for s in snaps[:4]]
        up = z[0] - z[1]
        print("| %s | %s | %.1f | %.1f | %.1f | %.1f | %.1f | %s | %s | %s | %d |" % (
            p.replace("\\", "/").split("/")[-2], own, z[0], z[1], z[2], z[3], up,
            "はい" if abs(z[2] - z[0]) < 0.05 else "いいえ", "はい" if abs(z[3] - z[2]) < 0.05 else "いいえ",
            " → ".join("%.2f" % c for c in cams), keys))


if __name__ == "__main__":
    main()
