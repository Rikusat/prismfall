# -*- coding: utf-8 -*-
"""xgear_rep_script.py — tune5 旧の音の差し替え 1 回目（docs/78 §5z-28）の録音の確かめの台本を書く。UE なし。

  py -3 -I -X utf8 tools/audio/xgear_rep_script.py <出力の台本> --test     試しの口（xgear.CCSfxRepTest = 当て先 31 個 × 口 0 → 2 → 1・本物の Play の道）
  py -3 -I -X utf8 tools/audio/xgear_rep_script.py <出力の台本> --real     本物の場面 × 口 2（無音）→ 1（新）:
      敵（撮るリグの的）が 5 ロールで自機を撃つ（foefire = 規則の道の本物の主射撃）→ 自機がコアを取る → 敵がこちらのコアを取る（19・取られた）→ （口 1 だけ）自機がコアの中で橋を倒す（17 = コアの中の聞こえ方）

台本の行 = 「<試合の秒> <命令>」（C++ の xgear.CCRoleScriptFile が試合の時計で打つ・出荷の版に無い）。
  1 行目 = 当て先でない名前の表の音を全部 0 にする（xgear.CCSfxP <名前>.vol=0,…）= 口 2 の区間が録音で本当に無音かを見られる。
自機 = ディフェンダー（HP 1,600 = 5 ロールに撃たれても倒れない）・自機の置き場 = 盤面の中ほど（拠点の安全地帯の外 = ロール別の音の確かめと同じ点）。
"""
import argparse
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCSoundGen.h")
# 当て先（名前の表の名前）= 0 にしない
TARGET = ["respawn", "cap_lost", "cap_taken", "cap_neutral", "cap_tick", "hit_taken", "hit_surface", "boost", "killed", "ui_deny", "ult_ready",
          "endgame_warn", "overtime", "bridge", "bridge_fall", "bridge_land", "bridge_creak", "scope_out", "barrier_off", "tracked", "fly_shift_down", "fly_shift_up"]
ME = "me:-57.36:-81.92:55"
CORE_IN = "me:0:0:0:-5.9"      # コアの真ん中（コアの内部の床 = z −5.9）
CORE_OUT = "me:-45:0:0"        # コアの外（半径 31 m の外・真ん中を向く）
FOE_IN = "xy:foe:-20:0:-5.9"   # 敵をコアの中へ
FOE_AWAY = "xy:foe:-60:60"     # 敵をコアと自機から離す


def names():
    t = open(GEN, encoding="utf-8").read()
    m = re.search(r"#define XGEAR_CC_SOUND_LIST\(X\)(.*?)\n\n", t, re.S)
    body = m.group(1) if m else t
    return [s for _e, s in re.findall(r"X\((\w+),\s*\"([a-z0-9_]+)\"", body)]


def block(t, mode, bridge):
    L = ["%.1f xgear.CCSfxRep1 %d" % (t, mode), "%.1f xgear.CCVfxDo %s" % (t + 0.2, ME), "%.1f xgear.CCVfxDo foe:16:0" % (t + 1.0)]
    # 5 ロールで撃つ（役 = 0 アサルト / 1 ディフェンダー / 2 サポート / 3 オペレーター / 4 ジャマー）。ディフェンダー = 1.0 秒 = 散弾 2 発（0.9 秒おき）
    for dt, r, sec in ((2.0, 0, 0.4), (5.0, 1, 1.0), (9.0, 2, 0.5), (12.0, 3, 0.6), (16.0, 4, 0.6)):
        L.append("%.1f xgear.CCVfxDo foefire:%d:me:%.1f" % (t + dt, r, sec))
    L += ["%.1f xgear.CCVfxDo %s" % (t + 19.0, FOE_AWAY),
          "%.1f xgear.CCVfxDo %s" % (t + 20.0, CORE_IN),      # 自機がコアを取る（中立 = 6 秒・相手の = 中立化 4 秒 + 6 秒）
          "%.1f xgear.CCVfxDo %s" % (t + 32.0, CORE_OUT),
          "%.1f xgear.CCVfxDo %s" % (t + 32.5, FOE_IN),       # 敵がこちらのコアを取る（中立化 4 秒 + 制圧 6 秒 = 19 の段 1〜9・取られた 2 回）
          "%.1f xgear.CCVfxDo %s" % (t + 45.0, FOE_AWAY)]
    if bridge:
        L += ["%.1f xgear.CCVfxDo %s" % (t + 46.0, CORE_IN),  # 聞く人の機体 = コアの中
              "%.1f xgear.CCRigBridge 1" % (t + 47.5)]         # 可動橋を倒す（本物の道 = 倒れ始めた時刻を書く）→ 知らせ = コアの中の 1 本
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--real", action="store_true")
    a = ap.parse_args()
    nm = names()
    miss = [t for t in TARGET if t not in nm]
    if miss:
        print("🔴 名前の表に無い当て先:", miss)
        return 1
    mute = ",".join("%s.vol=0" % s for s in nm if s not in TARGET)
    L = ["# 旧の音の差し替え 1 回目の確かめ（docs/78 §5z-28）= tools/audio/xgear_rep_script.py が書いた", "0.3 xgear.CCSfxP %s" % mute,
         "0.5 xgear.CCVfxDo skill:q:1:0", "0.8 xgear.CCVfxDo %s" % ME]
    if a.test:
        L.append("4.0 xgear.CCSfxRepTest 1")
    elif a.real:
        L += block(2.0, 2, False)
        L += block(52.0, 1, True)
    else:
        print("--test か --real")
        return 2
    open(a.out, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("書いた: %s（%d 行・0 にした名前 %d・当て先 %d）" % (a.out, len(L), len([s for s in nm if s not in TARGET]), len(TARGET)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
