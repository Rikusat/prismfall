# -*- coding: utf-8 -*-
"""xgear_oldsfx_gain.py — tune5 旧の音の差し替え 1 回目（docs/78 §5z-28・Ric 2026-12-10 09:58〜10:12）の初めの倍率を出す。UE なし・数秒。

  py -3 -I -X utf8 tools/audio/xgear_oldsfx_gain.py          表を出す
  py -3 -I -X utf8 tools/audio/xgear_oldsfx_gain.py --cpp    C++ の表（XGearCCSoundRep.cpp の GQT）の倍率の列を出す

物差し = いちばん大きい 0.3 秒の力（tools/audio/xgear_role_gain.py と同じ）。前の音 = 口 3 で鳴っていた第 3 段の原本（assets/audio/cc/new3・版 a/b/c は平均）。
  置き換え = 前の音と同じ力になる倍率。2.0 で頭打ち。
  組（同じ当て先に 2 本以上）= 組で 1 つの倍率（Ric が zip で聴いた本どうしの大きさの差を残す）:
    被弾 5 本 = 5 本の平均の力を前の被弾に / 可動橋の知らせ 2 本 = 基本（N17-4）を前の知らせに・コアの中の 1 本も同じ倍率。
  新しい出来事（19 = 相手がこちらのコアを制圧している）= 前の音が無い = 近い前の音（制圧の刻み cap_tick）の力に「差 dB」を足した力（初めの値 0 dB = Ric の耳で決める）。
新しい音は取り込む形（1 本）で測る: M = 左右を足して 2 で割る / L = 左の ch だけ / S = ステレオのまま（左右の平均の力）。
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xgear_role_gain import read_mono, p03_db, old_db  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NEW = os.path.join(REPO, "assets", "audio", "cc", "voice")

# (鍵, 新しい音, 1 本の作り, 前の音〔new3/名前〕, 差 dB, 組)
ROWS = [
    ("Respawn", "XGEAR_sfx_respawn_N27_4", "M", "new3/respawn", 0.0, ""),
    ("CapWarn", "XGEAR_sfx_core_capture_warn_N19_2", "M", "new3/cap_tick", 0.0, "new"),
    ("CapLost", "XGEAR_sfx_core_lost_N21_1", "M", "new3/cap_lost", 0.0, ""),
    ("CapTaken", "XGEAR_sfx_core_taken_N20_2", "L", "new3/cap_taken", 0.0, ""),
    ("CapNeutral", "XGEAR_sfx_core_neutral_D22b", "L", "new3/cap_neutral", 0.0, ""),
    ("CapTick", "XGEAR_sfx_cap_tick_N18_4", "M", "new3/cap_tick", 0.0, ""),
    ("HitAs", "XGEAR_sfx_hit_taken_from_assault_N23_1", "L", "new3/hit_taken", 0.0, "hit"),
    ("HitDe", "XGEAR_sfx_hit_taken_from_defender_N23_2", "M", "new3/hit_taken", 0.0, "hit"),
    ("HitSu", "XGEAR_sfx_hit_taken_from_support_N23_3", "M", "new3/hit_taken", 0.0, "hit"),
    ("HitJa", "XGEAR_sfx_hit_taken_from_jammer_N23_4", "M", "new3/hit_taken", 0.0, "hit"),
    ("HitOp", "XGEAR_sfx_hit_taken_from_operator_N23op_2", "M", "new3/hit_taken", 0.0, "hit"),
    ("HitSurface", "XGEAR_sfx_hit_surface_N37_4", "M", "new3/hit_surface", 0.0, ""),
    ("Boost", "XGEAR_sfx_boost_N35_1", "M", "new3/boost", 0.0, ""),
    ("Killed", "XGEAR_sfx_killed_N26_2", "M", "new3/killed", 0.0, ""),
    ("UiDeny", "XGEAR_sfx_deny_N36_4", "M", "new3/ui_deny", 0.0, ""),
    ("UltReady", "XGEAR_sfx_ult_ready_N34_3", "M", "new3/ult_ready", 0.0, ""),
    ("EndgameWarn", "XGEAR_sfx_endgame_warn_N09_1", "M", "new3/endgame_warn", 0.0, ""),
    ("Overtime", "XGEAR_sfx_overtime_N11_3", "M", "new3/overtime", 0.0, ""),
    ("Bridge", "XGEAR_sfx_bridge_warn_N17_4", "M", "new3/bridge", 0.0, "bridge0"),
    ("BridgeCore", "XGEAR_sfx_bridge_warn_in_core_N17_1", "M", "new3/bridge", 0.0, "bridge1"),
    ("BridgeFall", "XGEAR_sfx_bridge_fall_N60_2", "L", "new3/bridge_fall", 0.0, ""),
    ("BridgeLand", "XGEAR_sfx_bridge_land_D61a", "M", "new3/bridge_land", 0.0, ""),
    ("BridgeCreak", "XGEAR_sfx_bridge_creak_D62_1", "L", "new3/bridge_creak", 0.0, ""),
    ("ScopeOut", "XGEAR_sfx_assault_RMB_scope_close_D40a", "S", "new3/scope_out", 0.0, ""),
    ("BarrierOff", "XGEAR_sfx_defender_RMB_barrier_off_D47a", "M", "new3/barrier_off", 0.0, ""),
    ("Tracked", "XGEAR_sfx_tracked_D31a", "M", "new3/tracked", 0.0, ""),
    ("FlyShiftDown", "XGEAR_sfx_fly_shift_down_D59", "M", "new3/fly_shift_down", 0.0, ""),
    ("FlyShiftUp", "XGEAR_sfx_fly_shift_up_D59", "M", "new3/fly_shift_up", 0.0, ""),
]
CAP = 2.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpp", action="store_true")
    a = ap.parse_args()
    meas = {}
    for key, nm, how, rel, diff, grp in ROWS:
        nd = p03_db(*read_mono(os.path.join(NEW, nm + ".wav"), how))
        od, nv = old_db(rel, 1.0)
        meas[key] = (nd, od, nv)
    hit = [k for k, _n, _h, _r, _d, g in ROWS if g == "hit"]
    hit_new = sum(meas[k][0] for k in hit) / len(hit)
    out = []
    for key, nm, how, rel, diff, grp in ROWS:
        nd, od, nv = meas[key]
        if grp == "hit":
            ref_new = hit_new
        elif grp == "bridge1":
            ref_new = meas["Bridge"][0]
        else:
            ref_new = nd
        g = 10 ** ((od + diff - ref_new) / 20.0)
        gc = min(g, CAP)
        out.append((key, nm, how, rel, nv, od, nd, diff, g, gc, grp))
    if a.cpp:
        for key, nm, how, rel, nv, od, nd, diff, g, gc, grp in out:
            print('%s %s_%s %.3f   // 前 %s（%.1f dB）%+.0f dB・新 %.1f dB%s%s' % (key, nm, how, gc, rel, od, diff, nd, ("・組 " + grp) if grp else "", "・頭打ち %.3f → %.1f" % (g, CAP) if g > CAP else ""))
        return 0
    print("| 鍵 | 新しい音（1 本の作り）| 前の音（版の数）| 前 dB | 差 dB | 新 dB | 倍率 | 組 |")
    print("|---|---|---|---|---|---|---|---|")
    for key, nm, how, rel, nv, od, nd, diff, g, gc, grp in out:
        print("| %s | %s（%s）| %s（%d）| %.1f | %+.0f | %.1f | %.3f%s | %s |" % (key, nm.replace("XGEAR_sfx_", ""), how, rel, nv, od, diff, nd, gc, "（頭打ち・%.3f）" % g if g > CAP else "", grp))
    return 0


if __name__ == "__main__":
    sys.exit(main())
