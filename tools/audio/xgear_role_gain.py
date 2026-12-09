# -*- coding: utf-8 -*-
"""xgear_role_gain.py — ロール別の銃声とスキルの音（Ric 2026-12-09 18:43〜19:28・docs/78 §5z-26 予定）の初めの倍率を出す。UE なし・数秒。

  py -3 -I -X utf8 tools/audio/xgear_role_gain.py            表を出す（C++ の GRoleT に写す倍率）
  py -3 -I -X utf8 tools/audio/xgear_role_gain.py --cpp      C++ の表の行の形で出す

物差し = いちばん大きい 0.3 秒の力（10 ms ずつずらした窓の平均の二乗 → dB）。ElevenLabs の効果音を入れた時（2026-12-08）と同じ。
  置き換え（鳴らす所が同じ = 名前の表の波だけ替える）= 前の音（口 3 で実際に鳴る段の資産の原本・版 a/b/c は平均）と同じ力になる倍率。
  新しい瞬間・ループ（前の音が無い）= 近い前の音の力から「差 dB」だけ下げた力になる倍率（差は表に書く = Ric の耳で決める初めの値）。
新しい音は取り込む形（1 本）で測る: M = 左右を足して 2 で割る / L = 左の ch だけ / D = 左の ch を左右に（2 ch・ドローンの飛ぶ音 = 向きの音の部品へ）。
"""
import argparse
import math
import os
import struct
import sys
import wave

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OLD = os.path.join(REPO, "assets", "audio", "cc")
NEW = os.path.join(REPO, "assets", "audio", "cc", "voice")

# (鍵, 新しい音の名前, 1 本の作り, 前の音〔段のフォルダ/名前〕, 前の音の倍率〔ElevenLabs の表の倍率〕, 差 dB, 種類)
#   種類 = swap（鳴らす所が同じ・波だけ替える）/ new（新しい瞬間・新しいループ）
ROWS = [
    ("AsFire", "XGEAR_sfx_assault_fire_1", "M", "new3/shot_assault", 1.0, 0.0, "swap"),
    ("AsQIgnite", "XGEAR_sfx_assault_Q_turbo_ignite_3", "M", "new2/rush", 1.0, 0.0, "swap"),
    ("AsQFriction", "XGEAR_sfx_assault_Q_ground_friction_loop_3", "L", "new2/rush", 1.0, -6.0, "new"),
    ("AsECharge", "XGEAR_sfx_assault_E_charge_2", "M", "new2/armor_break", 1.0, 0.0, "swap"),
    ("AsEBurn", "XGEAR_sfx_assault_E_burn_loop_1", "M", "new2/armor_break", 1.0, -8.0, "new"),
    ("AsFRoar", "XGEAR_sfx_assault_F_roar_glass_4", "M", "new3/impact", 1.0, 0.0, "swap"),
    ("SuFire", "XGEAR_sfx_support_fire_4", "M", "new3/shot_support", 1.0, 0.0, "swap"),
    ("SuQSet", "XGEAR_sfx_support_Q_panel_set_3", "L", "voice/XGEAR_sfx_support_speedpad_deploy_1", 0.92, 0.0, "swap"),
    ("SuQBoost", "XGEAR_sfx_support_Q_panel_boost_2", "M", "voice/XGEAR_sfx_support_speedpad_boost_2", 0.45, 0.0, "swap"),
    ("SuEStatic", "XGEAR_sfx_support_E_static_loop_1", "M", "new3/beam_stun", 1.0, -6.0, "new"),
    ("SuETarget", "XGEAR_sfx_support_E_target_short_3", "M", "new3/stunned", 1.0, 0.0, "new"),
    ("SuFOpen", "XGEAR_sfx_support_F_field_open_4", "M", "new2/recovery_field", 1.0, 0.0, "swap"),
    ("SuFCalm", "XGEAR_sfx_support_F_field_calm_loop_2", "M", "new2/recovery_field", 1.0, -10.0, "new"),
    ("JaFire", "XGEAR_sfx_jammer_fire_1", "M", "new3/shot_jammer", 1.0, 0.0, "swap"),
    ("JaDecoyShot", "XGEAR_sfx_jammer_fire_1", "M", "new2/decoy_shot", 1.0, 0.0, "swap"),
    ("JaPulse", "XGEAR_sfx_jammer_Q_error_1", "M", "new2/jam_pulse", 1.0, 0.0, "swap"),
    ("JaDecoy", "XGEAR_sfx_jammer_E_robot_boot_3", "L", "new2/decoy_out", 1.0, 0.0, "swap"),
    ("JaMirage", "XGEAR_sfx_jammer_F_robots_boot_3", "M", "new2/mirage", 1.0, 0.0, "swap"),
    ("JaCloak", "XGEAR_sfx_jammer_cloak_loop_2", "M", "new2/cloak_on", 1.0, -8.0, "new"),
    ("JaMisfire", "XGEAR_sfx_jammer_clone_misfire_enemy_boot4_x2", "L", "voice/XGEAR_sfx_hit_confirm_2", 0.79, 0.0, "new"),
    ("OpFire", "XGEAR_sfx_operator_fire_mortar_2", "M", "new3/shot_operator", 1.0, 0.0, "swap"),
    ("OpQScan", "XGEAR_sfx_operator_Q_scan_ping_1", "M", "new3/scan", 1.0, 0.0, "swap"),
    ("OpQFound", "XGEAR_sfx_operator_Q_target_found_ping_2", "M", "new3/scan", 1.0, -2.0, "new"),
    ("OpEDeploy", "XGEAR_sfx_operator_E_drone_deploy_4", "M", "new3/drone", 1.0, 0.0, "swap"),
    ("OpEFly", "XGEAR_sfx_operator_E_drone_fly_loop_1", "D", "new3/drone", 1.0, -8.0, "new"),
    ("OpELaser", "XGEAR_sfx_operator_E_drone_laser_loop_1", "L", "new3/drone", 1.0, -6.0, "new"),
    ("OpEWarn", "XGEAR_sfx_operator_E_drone_warn_enemy_2", "M", "new3/tracked", 1.0, -6.0, "new"),
    ("DeQWall", "XGEAR_sfx_defender_Q_rockwall_4", "M", "new2/wall_push", 1.0, 0.0, "new"),
    ("DeEDeploy", "XGEAR_sfx_defender_E_dome_deploy_1", "M", "new2/canopy", 1.0, 0.0, "swap"),
    ("DeEHum", "XGEAR_sfx_defender_E_dome_hum_loop_3", "M", "new2/canopy", 1.0, -12.0, "new"),
    ("DeEEnter", "XGEAR_sfx_defender_E_dome_enter_4", "M", "new2/canopy", 1.0, -6.0, "new"),
    ("DeFSlam", "XGEAR_sfx_defender_F_ground_slam_4", "M", "new3/anchor_field", 1.0, 0.0, "swap"),
    ("DeFHit", "XGEAR_sfx_defender_F_heavy_damage_2", "M", "new3/slowed", 1.0, 0.0, "new"),
    # 🔴 3 つ目の追記（docs/78 §5z-27）: 右クリック 9 本
    ("AsScope", "XGEAR_sfx_assault_RMB_scope_deploy_4", "S", "new2/scope_in", 1.0, 0.0, "swap"),
    ("DeBarrier", "XGEAR_sfx_defender_RMB_barrier_deploy_4", "M", "new3/barrier_on", 1.0, 0.0, "swap"),
    ("DeBlock", "XGEAR_sfx_defender_RMB_barrier_block_4", "M", "new3/hit_surface", 1.0, 0.0, "new"),
    ("OpLift", "XGEAR_sfx_operator_RMB_lift_4", "M", "new2/fly_up", 1.0, 0.0, "swap"),
    ("OpFlight", "XGEAR_sfx_operator_RMB_flight_loop_3", "M", "new3/fly_loop", 1.0, 0.0, "new"),
    ("OpMark", "XGEAR_sfx_operator_RMB_point_mark_2", "M", "new3/fly_low", 1.0, 0.0, "new"),
    ("OpLand", "XGEAR_sfx_operator_RMB_land_1", "M", "new3/fly_down", 1.0, 0.0, "swap"),
    ("JaInvis", "XGEAR_sfx_jammer_RMB_invisible_loop_4", "M", "new2/cloak_on", 1.0, -10.0, "new"),
    ("SuHeal", "XGEAR_sfx_support_RMB_heal_spring_loop_3", "S", "new2/beam_repair", 1.0, -6.0, "new"),
]


def read_mono(path, how):
    w = wave.open(path, "rb")
    ch, sw, fr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
    raw = w.readframes(n)
    w.close()
    if sw != 2:
        raise SystemExit("🔴 16 bit でない: %s" % path)
    a = struct.unpack("<%dh" % (n * ch), raw)
    if ch == 1:
        x = [v / 32768.0 for v in a]
    elif how == "S":
        x = [((a[i] * a[i] + a[i + 1] * a[i + 1]) / 2.0) ** 0.5 / 32768.0 for i in range(0, len(a), 2)]   # ステレオのまま = 左右の平均の力
    elif how in ("L", "D"):
        x = [a[i] / 32768.0 for i in range(0, len(a), 2)]
    else:
        x = [(a[i] + a[i + 1]) / 65536.0 for i in range(0, len(a), 2)]
    return x, fr


def p03_db(x, fr):
    """いちばん大きい 0.3 秒の力（dB）。"""
    w = int(0.3 * fr)
    hop = int(0.01 * fr)
    if len(x) <= w:
        s = sum(v * v for v in x) / max(1, w)
        return 10 * math.log10(max(s, 1e-12))
    c = [0.0]
    for v in x:
        c.append(c[-1] + v * v)
    best = 0.0
    for i in range(0, len(x) - w + 1, hop):
        best = max(best, c[i + w] - c[i])
    return 10 * math.log10(max(best / w, 1e-12))


def old_db(rel, gain):
    base = os.path.join(OLD, rel)
    vs = [base + ".wav"] + [base + s + ".wav" for s in ("_b", "_c")]
    vs = [p for p in vs if os.path.isfile(p)]
    if not vs:
        raise SystemExit("🔴 前の音の原本が無い: %s" % rel)
    ds = [p03_db(*read_mono(p, "M")) for p in vs]
    return sum(ds) / len(ds) + 20 * math.log10(gain), len(vs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpp", action="store_true")
    a = ap.parse_args()
    out = []
    for key, nm, how, rel, og, diff, kind in ROWS:
        nd = p03_db(*read_mono(os.path.join(NEW, nm + ".wav"), how))
        od, nv = old_db(rel, og)
        g = 10 ** ((od + diff - nd) / 20.0)
        out.append((key, nm, how, rel, nv, od, nd, diff, g, kind))
    if a.cpp:
        for key, nm, how, rel, nv, od, nd, diff, g, kind in out:
            print('\t\t{ ERole::%s, TEXT("%s_%s"), %.3ff },   // %s・前 %s（%.1f dB）%+.0f dB・新 %.1f dB' % (key, nm, how, g, kind, rel, od, diff, nd))
        return 0
    print("| 鍵 | 新しい音（1 本の作り）| 前の音（版の数）| 前 dB | 差 dB | 新 dB | 倍率 | 種類 |")
    print("|---|---|---|---|---|---|---|---|")
    for key, nm, how, rel, nv, od, nd, diff, g, kind in out:
        print("| %s | %s（%s）| %s（%d）| %.1f | %+.0f | %.1f | %.3f | %s |" % (key, nm.replace("XGEAR_sfx_", ""), how, rel, nv, od, diff, nd, g, kind))
    return 0


if __name__ == "__main__":
    sys.exit(main())
