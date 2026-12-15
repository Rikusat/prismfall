# -*- coding: utf-8 -*-
"""HUD4b 段 G: 批評役に渡す組の画（左 = ゲーム / 右 = 見本の動画の同じ時刻）と、REPORT の比べの画を、最後のビルドの枚から作る。
  py -3 -X utf8 h4_pairsG.py <出力 dir>（shot_G1v・G2v・G3v・G4v・G2n = C:/xgear_tools/hud4b）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h4_cmpG as g  # noqa: E402
from PIL import Image  # noqa: E402

B = "C:/xgear_tools/hud4b"
INC = "C:/xgear_tools/incoming"
MP = {"band": INC + "/hud4_motion_banner_v1_20261215.mp4", "resp": INC + "/hud4_motion_respawn_countdown_v4_20261215.mp4",
      "vic": INC + "/hud4_motion_victory_v1_20261215.mp4", "small": INC + "/hud4_motion_small_v1_20261215.mp4"}


def at(d, pat, slow, m0, want, lab, step=None):
    """want = 動きの時刻の候補（いちばん近い枚を選ぶ）→ (見出し, UE の枚, 見本の時刻)。step = 口を変えた段（枚の刻みが在れば刻みで時刻を読む）"""
    sh, t0, how = g.frame_times(d, pat, step)
    print("  %s: 時刻 = %s" % (os.path.basename(d), how))
    out = []
    for w, l in zip(want, lab):
        n = min(sh, key=lambda k: abs((sh[k] - t0) / slow - w))
        tau = (sh[n] - t0) / slow
        out.append((l, n, tau, m0 + tau))
    return out


def rows_of(d, sel, key, tmap=None):
    rows = []
    for l, n, tau, tm in sel:
        tm2 = tmap(tau) if tmap else tm
        rows.append(("%s（%s）｜ 見本 %.2f 秒" % (l, n, tm2), Image.open("%s/%s.png" % (d, n)).convert("RGB"), g.mock_frame(MP[key], tm2, key)))
    return rows


def main():
    out = sys.argv[1]
    sfx = sys.argv[2] if len(sys.argv) > 2 else "v"   # 撮影の札の末尾（v = build_g6 / w = build_g7）。カンマ区切り 4 つ = 帯・秒読み・勝利・小さな 4 つ
    S4 = sfx.split(",") if "," in sfx else [sfx] * 4
    off = float(sys.argv[3]) if len(sys.argv) > 3 else 0.55   # 秒読みの表示とログの差（枚の小数で読む）
    os.makedirs(out, exist_ok=True)
    # 帯（遅く 10・保つ 0.5 秒 / 見本は 0.51 秒から・字が消え始め 3.85 秒）
    d = B + "/shot_G1" + S4[0]
    sel = at(d, "[CC-H4BAND] 出した", 10, 0.51, [0.19, 0.39, 0.55, 0.88, 1.17, 1.27], ["線が伸びる", "板が出る", "字が開く", "保つ", "字が消える", "線と板が縮む"], step=1)
    tm = lambda tau: 0.51 + (tau if tau < 1.12 else 0.62 + 2.72 + (tau - 1.12))
    g.strip(rows_of(d, sel, "band", tm), (470, 236, 1450, 362), out + "/Gp1_band.jpg")
    # 秒読み v4（遅く 4・枚の数で合わせた = 見本の残り 5.00 秒は 1.79 秒）
    d = B + "/shot_G2" + S4[1]
    # ログの時刻 τ = 10 −（表示の残り + 0.55）: 残り 4.69 → 4.76 / 0.44 → 9.01 / 0 の 0.30 秒後 → 9.75 / 0.85 秒後 → 10.30 / 1.45 秒後 → 10.90
    want = [10 - (4.69 + off), 10 - (0.44 + off), 10 - (-0.30 + off), 10 - (-0.85 + off), 10 - (-1.45 + off)]
    labs = ["残り 4.69（小数が入った後）", "残り 0.44", "0.00 で止まる（0 の 0.3 秒後）", "輪が溶けて出撃の帯の線（0.85 秒後）", "試合の画の上に出撃の帯（1.45 秒後）"]
    sel = at(d, "倒れから 0.0 秒", 4, 1.79 + 5 + off - 10, want, labs)
    g.strip(rows_of(d, sel, "resp"), (560, 380, 1360, 830), out + "/Gp2_resp.jpg")
    # 陰性対照 = 前の秒読み（xgear.CCResp4V4 0）を同じ時刻で
    d = B + "/shot_G2n"
    sel = at(d, "倒れから 0.0 秒", 4, 1.79 + 5 + off - 10, want, labs)
    g.strip(rows_of(d, sel, "resp"), (560, 380, 1360, 830), out + "/Gp9_resp_neg.jpg")
    # 勝利（見本は 0.585 秒から・遅く = x の撮影は 10 / 前は 5）
    d = B + "/shot_G3" + S4[2]
    vs = 10 if S4[2] in ("x", "y", "k", "p", "r") else 5
    sel = at(d, "見本の口で流す", vs, 0.585, [0.17, 0.36, 0.72, 1.96, 3.18, 3.56], ["光の帯", "題字が入る", "画面を横切る線", "自分の機体のカメラ", "畳む（題字が縮んで下りる途中）", "小さな札"], step=1)
    g.strip(rows_of(d, sel, "vic"), (0, 0, 1920, 1080), out + "/Gp3_victory.jpg", 0.5)
    # 小さな 4 つ（遅くなし）: 出来事の始まり = 口を変えた段の行の時刻から数える（見本の始まり = 2 つ目の行 3.2 秒・妨害 6.15 秒・危険の縁 9.4 秒 = 画素で測った）
    d = B + "/shot_G4" + S4[3]
    s4 = 4.0 if S4[3] in ("y", "k", "p", "r") else 1.0   # y = 4 倍遅く撮った（段の長さ 4 秒 = 行 12・妨害 20・危険の縁 32 秒）
    st = {"rows": 12.0, "jam": 20.0, "danger": 32.0} if S4[3] in ("y", "k", "p", "r") else {"rows": 6.0, "jam": 8.0, "danger": 11.0}
    sti = {12.0: 3, 20.0: 5, 32.0: 8, 6.0: 3, 8.0: 4, 11.0: 5}
    def at4(step, dt):
        sh, t0, how = g.frame_times(d, "[CC-HUD-SEQ] 実秒 %.1f" % step, sti.get(step) if S4[3] in ("k", "p", "r") else None)
        n = min(sh, key=lambda k: abs((sh[k] - t0) / s4 - dt))
        return n, (sh[n] - t0) / s4
    def r(step, dt, lab, m0):
        n, e = at4(step, dt)
        return ("%s（%s・始まりから %.2f 秒）｜ 見本 %.2f 秒" % (lab, n, e, m0 + e), Image.open("%s/%s.png" % (d, n)).convert("RGB"), g.mock_frame(MP["small"], m0 + e, "small"))
    g.strip([r(st["rows"], 0.6, "ダメージの合計 + シールドを割った行（2 つ目の行の 0.6 秒後）", 3.2)], (1300, 200, 1920, 560), out + "/Gp4_damage_rows.jpg")
    g.strip([r(st["jam"], 0.4, "妨害の乱れ（0.4 秒）", 6.15), r(st["jam"], 1.2, "妨害の乱れ（1.2 秒）", 6.15)], (0, 0, 1920, 1080), out + "/Gp5_jam.jpg", 0.5)
    g.strip([r(st["danger"], 0.6, "危険の縁（0.6 秒）", 9.31), r(st["danger"], 0.94, "危険の縁（0.94 秒 = 短い光の山）", 9.31)], (0, 0, 1920, 1080), out + "/Gp6_danger.jpg", 0.5)
    print("組の画 7 枚 →", out)


if __name__ == "__main__":
    main()
