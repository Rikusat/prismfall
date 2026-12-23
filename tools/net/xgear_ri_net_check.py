#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_ri_net_check.py — RI1 段 2 の形 A の 3 行（DESIGN_ri1.md §14.14）を、台本 74 の形 A のランのログから読む。
  回し方（1 本 = 1 ジョブ・g2.sh の netl）:
    bash tools/look/beta/ri1/scripts/g2.sh <札> netl ri74a 100 \
      "xgear.CCMatch 1, xgear.CCBots 1, xgear.CCBotPlayer 0, xgear.CCRuleTest 74, xgear.CCRi 7, xgear.CCRole 0, xgear.CCJoinNoFree 1" \
      "xgear.CCRiCliLog 1, xgear.CCSkillProbe 1, xgear.CCIdleFwd 0, xgear.CCProtoKeysAt 3:w|8:b|9.5:|11:lmb|13:lmb+e|13.3:lmb|22:"
    py -3 -X utf8 tools/net/xgear_ri_net_check.py C:/xgear_tools/ri1s2/gates/net_<札>_ri74a [--role 0|1|2|4] [--neg] [--negcopy] [--negown] [--moving]
  🔴 監査 4 巡目（2026-12-22・CC が見つけた前提の崩れ）: クライアントには xgear.CCIdleFwd 0 を置く。型 0 の人の機体は、W も S もブレーキも無い時に
    最高速 × 0.37 で前へ進む（アイドリング前進・XGearCCPawn.cpp の手元の入力の読み）= 台本 74 の「止まって F」（役 1）・「惰性が止まった後に A を置く」（役 2）が崩れる。
    クライアントの起動の命令の行に xgear.CCIdleFwd 0 が無ければ 🔴。
  --moving = 役 1 の「動きながら F」（74dm）: サーバーの「人の場・動きながら押した」の行を要る。--moving が無い役 1 は「人の場・止まって押した」の行を要る（経路の証人・監査 4 巡目 気づき 2）。
  読む物:
    ① ロックの印の遅れ = クライアントの [CC-RICLI]「ロックの相手が届いた … Q を押してから X 秒」（手元の時計どうしの差 = 時計のずれが入らない）
    ② 杭の出入りの戻し = クライアントの [CC-NETCAUSE] の sw（札）に 256（杭の減速）を含む行の数（線は決めない = §14.14 問い 3 ③）
    ③ オーバードライブの窓 = 手元の見せ弾（[CC-RICLI]）とサーバーの弾（[CC-RITEST] 台本 74）の数の差
    ④ 通信量（N-11）= クライアントの [CC-SKILLV] の上り・下り B/s（最大・平均・窓の平均）= 口 7 と口 0 の 2 本で比べる
    ⑤ 役 4（ジャマー）= 人の Q で出た分身 2 体の旗 128 が本物と同じか（サーバーの [CC-RITEST] 台本 74 ジャマーのまとめ・実装の監査 判断できない ④）
       🔴 線（走らせる前に決めた・2026-12-22）= 分身 2 体とも 旗 128 の食い違い ≤ 0.05 秒ぶんのフレーム（サーバーの fps = 比べたフレーム ÷ 3 秒・最小 2）かつ 旗が消えた時刻の差 |d| ≤ 0.05 秒
       --negcopy = 陰性対照（サーバーに xgear.CCRiDecoyNoCopy 1）: どちらかの分身の食い違いが 10 フレーム以上 = 写しを止めると計器が拾う
  証人 = 時刻のキーが入った行（[CC-PROTO] 時刻のキー）・台本 74 のまとめの行。
  --neg = 陰性対照（xgear.CCRi 0）: キーは入ったのに、杭の減速・オーバードライブの知らせ・ロックが 0 件であること。
    🔸 役 0 の陰性は E がサーバーに届いた証人（口 0 の E = 前の技 =「[CC-SKILL] … アーマーブレイク <H>」）を要る（f1j の 74n の後に足した）。
    🔴 監査 3 巡目 気づき 2: ロック 0 の確かめが意味を持つのは役 2 で Q を押した陰性のランだけ = 役 2 の --neg は手元の「Q を押した」が 1 行以上を要る。ほかの役の --neg ではロックを「対象外」と出す。
  --air = 74f（役 3・サーバーとクライアントに xgear.CCSpdLog 6・場は 5.0 秒遅らせる = xgear.CCRi74Late）: 飛んで効いている場の上に居る間（突き出しの瞬間も）は両側とも 遅さ 0・HP の減り 0・150 なし →
    🔴 監査 段 2b 3 巡目 気づき 1: 数えるのは「場の始め + 1.40 秒」（効き始め）より後の刻みだけ = 予告の間の宙は証拠に入れない（前は入れていた = 3.05 / 2.85 秒は約 1.65 秒が正しい）。
    右クリックで降りて床に着いた後は両側とも × 0.60・ダメージが一致・札 256 の戻し 0（🔴 監査 段 2b 2 巡目 判断できない 2）。宙に 1.0 秒・床で遅い 0.5 秒に足りなければ 🔴（空振り）。
  --negown = 役 1 の陰性対照（サーバーに xgear.CCRiOwnExclOff 1 = 本人の除外をサーバーだけ切る）: サーバーで遅くなる・札 256 の戻しが 1 行以上・触れていた秒 > 0（監査 3 巡目 気づき 4）。
  🔴 実装の監査 2 巡目 破-1: 陽性も陰性も「H が場の円の内に居た秒」> 0.5 を要る（台本 74 のまとめ・区画の種類に依らない = 経路が通った 1 行）。--neg ではロックの行 0 も確かめる。
  役 1（人のディフェンダー）= 自分の杭を通る: 遅くならない・札 256 の戻し 0・証人 = フレームで触れていた秒 > 0（気づき ④ = 本人の除外）。
  役 2 の見えの証人 = 手元の [CC-X3] のロックの印を描いたフレーム > 0（気づき ① = 在る ≠ 見える）。
  🔴 監査 7 巡目 気づき 3: 役 2 は陽性も陰性も、サーバーの「味方 A … を H の前 20 m へ置いた」の行を要る（無い = 🔴）。
    A の見込みの場所（H の止まった所の前の座標 + 20 m）が走る線の前の端より先 = 🔴（確かめた床の外 = 陰性のロック 0 が空振りになりうる）。
  🔴 監査 7 巡目 気づき 2: 陽性（--negsnap でない）は W だけの最初の区間（T > 0.5・B 0・壁の数が増えていない・最初の 3 行まで）の
    曲がりが ≤ 10°（台本 74 が置いた盤面の向きから）。
  ④ の予算（docs/86 §9）= 上り ≤ 6 KB/s（6,000 B/s）・下り ≤ 20 KB/s（20,000 B/s）を**最大**で見る（監査 3 巡目 破-a = xgear_skillv.py の上りの線と同じ・平均は出すだけ）。
    入った直後の最初の複製の山を除くため、手元の時刻のキーの基準の行（自機を見つけた行）より**ログの順で前**の行は除く（監査 4 巡目 気づき 3 = t で比べると手元の時計の跳びに弱い）。
    基準の行が無ければ t < 1.0 の行を除く（xgear_skillv.py と同じ）。除いた行の数・除いた行の上りと下りの最大・除いた行のうち t > 1.0 の数を出す。
  合否は「測れたか」だけ（線の無い数は数を出すだけ）。🔴 の行 = 測れていない・食い違った。
  🔴 RI1 段 2（f1i の 74a の 🔴・2026-12-22）: 台本 74 はサーバーが H を線の始めへ置き直す。持ち主のクライアントは置き直しを受けたら
    照準を船首へ戻す（xgear.CCSnapAim 既定 1 = ホストの PlaceAt と同じ）。戻らないと照準へ舵（組 3）で W の間に前の向きへ曲がり、線を外れる
    （f1i = 出撃の向き 90° へ 91° 曲がって 8 m 先の壁 → 円の内 0 秒・砲口が壁の中で弾 0）。
    証人 = クライアントの、W で動き出した最初の [CC-PAWN] の行より**前**の最後の「[CC-NETSNAP] … 照準を船首へ戻した」の行（無い・戻していない = 🔴）。
    🔸 境は「最初のキー」でなく「動き出し」（f1j の 74a2 = 手元が 2.7 秒止まり、キー 1 が予測の始めより先にログに出た・予測の前の入力は効かない）。
    W の間の曲がり（W で動いている [CC-PAWN] の向き − 台本 74 が置いた盤面の向き〔サーバーの「向き θ°」の −θ〕の最大）は数を出すだけ（陽性では合否に入れない）。
  🔴 ③ は手元とサーバーの効き目の窓の弾がどちらも 1 発以上を要る（f1j の 74a = 両方 0 で「差 0」の ✅ だった = 空振り）。
  --negsnap = 陰性対照（クライアントに xgear.CCSnapAim 0 = 前の形）: [CC-NETSNAP] が「戻さない」だけ・W の間に 45° 以上曲がる・
    H が場を通らない（円の内 ≤ 0.5 秒）= f1i の 🔴 が同じ道具で戻ること。ほかの 3 行は見ない（場を通らないので測れない）。
"""
import argparse
import io
import os
import math
import re
import statistics
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass


def lines(path):
    if not os.path.exists(path):
        return []
    return io.open(path, encoding="utf-8", errors="replace").read().splitlines()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--role", type=int, default=-1, help="人の機体の役（0 = オーバードライブを見る・2 = ロックを見る・-1 = 行から読む）")
    ap.add_argument("--neg", action="store_true")
    ap.add_argument("--negcopy", action="store_true", help="役 4 の陰性対照（サーバーに xgear.CCRiDecoyNoCopy 1）")
    ap.add_argument("--negown", action="store_true", help="役 1 の陰性対照（サーバーに xgear.CCRiOwnExclOff 1）")
    ap.add_argument("--moving", action="store_true", help="役 1 の動きながら F（74dm）= 「人の場・動きながら押した」の行を要る")
    ap.add_argument("--negsnap", action="store_true", help="陰性対照（クライアントに xgear.CCSnapAim 0）= 置き直しで照準を戻さない前の形で、H が曲がって場を通らないこと")
    ap.add_argument("--burst", action="store_true", help="74p（サーバーに xgear.CCRi74Late 3.2）= 人が床に乗っている所で突き出す = 150 を 1 回受ける事")
    ap.add_argument("--air", action="store_true", help="74f（役 3・サーバーとクライアントに xgear.CCSpdLog N）= 飛んで効いている場の上に居る間は両側とも 遅さ 0・HP の減り 0・150 を受けない / 降りて床に着いた後は両側とも遅い・ダメージが一致")
    a = ap.parse_args()
    S = lines(os.path.join(a.dir, "server.log"))
    C = lines(os.path.join(a.dir, "client.log"))
    bad = []
    print("== %s ｜ サーバー %d 行・クライアント %d 行%s" % (a.dir, len(S), len(C), "（陰性対照）" if a.neg else ""))
    if not S or not C:
        print("🔴 ログが無い"); return 1

    # 証人
    keys = [l for l in C if "[CC-PROTO] 時刻のキー " in l and "番目" in l]
    base = [l for l in C if "[CC-PROTO] 時刻のキーの基準" in l]
    found = [l for l in S if "台本 74" in l and "人の機体" in l and "見つけた" in l]
    summ = [l for l in S if "台本 74 まとめ" in l]
    fails = [l for l in S if "[CC-RITEST] 🔴" in l]
    role = a.role
    if role < 0:
        m = re.search(r"役 (\d+)）", base[0]) if base else None
        role = int(m.group(1)) if m else -1
    print("証人: 時刻のキーの基準 %d 行・キーが入った %d 行 ｜ サーバー: 人の機体を見つけた %d 行・まとめ %d 行・🔴 %d 行 ｜ 役 %d" % (len(base), len(keys), len(found), len(summ), len(fails), role))
    for l in fails:
        print("  " + l[l.find("[CC-RITEST]"):][:260])
    if not keys:
        bad.append("キーが 1 つも入っていない（xgear.CCProtoKeysAt が効いていない = 何も測れていない）")
    if not summ:
        bad.append("台本 74 のまとめの行が無い（終わる前にランが切れた？）")
    if fails:
        bad.append("台本 74 の 🔴 の行")
        if any("人の場が置かれない" in l for l in fails):
            print("  注: 「人の場が置かれない」は、F が届かない時のほか、場が測る所から 6 m の外に置かれた時にも出る（台本は 6 m の内の場だけを見る・監査 4 巡目 気づき 2 (c)）")
    # 🔴 監査 4 巡目（CC）: アイドリング前進を切ったか（台本 74 の道筋の前提）
    cmd = [l for l in C if "LogInit: Command Line:" in l]
    idle0 = bool(cmd) and bool(re.search(r"xgear\.CCIdleFwd 0(?![0-9.])", cmd[0]))
    print("クライアントの起動の命令: xgear.CCIdleFwd 0 %s" % ("あり" if idle0 else ("無し" if cmd else "（命令の行が無い）")))
    if not idle0:
        bad.append("クライアントの命令に xgear.CCIdleFwd 0 が無い = アイドリング前進で台本 74 の道筋（止まって F・惰性が止まった後）が崩れる")
    # 🔴 監査 6 巡目 気づき 1: 命令の行は最初の 1 つしか読めない = UE が置いた写しの行（[時刻][フレーム]xgear.CCIdleFwd = "0"）の最後の 1 つが効いた値
    ie = [m.group(1) for m in (re.match(r'^\[[^\]]*\]\[[^\]]*\]xgear\.CCIdleFwd = "([^"]*)"', l) for l in C) if m]
    print("クライアントで UE が置いた xgear.CCIdleFwd（写しの行・最後が効く）: %s" % (" → ".join(ie) or "（行なし）"))
    if not ie or ie[-1] != "0":
        bad.append("クライアントの xgear.CCIdleFwd の写しの行の最後が 0 でない（%s）= アイドリング前進が切れていない" % (ie[-1] if ie else "行なし"))
    # 🔴 監査 5 巡目 気づき 1（docs/56 A = ほかの駆動源）: 「キーを離すと止まる」は走行の型 0 の時だけ（型 1 は IdleFwd を見ない・運動の中に牛歩 ≈ 2.00 m/s）
    #   = サーバーの「[CC-MOVEKIND] 走行の型 = N」（試合の始め・規則が決めて全員に配る）が全部 0 でなければ 🔴（型 1 の牛歩は「止まって F」の線 2 m/s のちょうど上 = 証人では拾いきれない）
    mk = [m.group(1) for m in (re.search(r"\[CC-MOVEKIND\] 走行の型 = (\d+)", l) for l in S) if m]
    print("サーバーの走行の型: %s" % (", ".join(mk) if mk else "（行が無い）"))
    if not mk:
        bad.append("サーバーの走行の型の行（[CC-MOVEKIND]）が無い = 型 0 で回ったかを確かめられない")
    elif any(x != "0" for x in mk):
        bad.append("走行の型 %s が混じる（型 0 でない = キーを離しても牛歩で進む = 台本 74 の道筋が崩れる）" % ", ".join(mk))
    if a.negown and role != 1:
        bad.append("--negown は役 1 の陰性対照だけ（この役 %d では本人の除外の確かめを通らない）" % role)
    if a.moving and role != 1:
        bad.append("--moving は役 1 だけ（この役 %d）" % role)
    # 🔴 RI1 段 2（f1i の 74a の 🔴）: W で動き出す前の最後の置き直しで、手元が照準を船首へ戻したか（xgear.CCSnapAim）
    #   境 = 最初のキーの後で [CC-PAWN] が「入力 T > 0.5 かつ速さ > 0.5」になった最初の行（1 秒ごとの行 = 動き出しから 1 秒以内に遅れうる）。
    #   🔸 f1j の 74a2 で直した: 前の境は「最初のキーより前」= 手元が 2.7 秒止まった時、キー 1 が予測の始め（= 置き直しを吸って照準を戻す所）より先に
    #   ログに出た。予測の始めより前の入力はサーバーへ行かない（機体は動かない = 曲がり 0.0°）= 見るべき境は「動き出し」
    k1 = next((i for i, l in enumerate(C) if "[CC-PROTO] 時刻のキー 1 番目" in l), len(C))
    RE_PW = re.compile(r"\[CC-PAWN\] t=([0-9.]+) 位置 \(([-0-9.]+), ([-0-9.]+)\) 向き ([-0-9.]+)° 速さ ([0-9.]+) m/s.*?入力 T=([-0-9.]+)")
    i_mv = len(C)
    for i in range(k1, len(C)):
        m = RE_PW.search(C[i])
        if m and float(m.group(6)) > 0.5 and float(m.group(5)) > 0.5:
            i_mv = i
            break
    ns_all = [l for l in C if "[CC-NETSNAP]" in l]
    ns_pre = [l for l in C[:i_mv] if "[CC-NETSNAP]" in l]
    print("W で動き出した最初の行: %s" % (C[i_mv][C[i_mv].find("[CC-PAWN]"):][:90] if i_mv < len(C) else "—（無い）"))
    ns_on = [l for l in ns_all if "照準を船首へ戻した" in l]
    ns_off = [l for l in ns_all if "戻さない = 前の形" in l]
    print("置き直しの照準（[CC-NETSNAP]）: 行 %d（動き出す前 %d）・戻した %d・戻さない（口 0）%d" % (len(ns_all), len(ns_pre), len(ns_on), len(ns_off)))
    for l in ns_all[:4]:
        print("   " + l[l.find("[CC-NETSNAP]"):][:230])
    if a.negsnap:
        if ns_on or not ns_off:
            bad.append("--negsnap（クライアントに xgear.CCSnapAim 0）なのに照準を戻した行が在るか、戻さない行が無い = 口が効いていない（戻した %d・戻さない %d）" % (len(ns_on), len(ns_off)))
    elif not ns_pre or "照準を船首へ戻した" not in ns_pre[-1]:
        bad.append("W で動き出す前の最後の置き直しで照準を船首へ戻した行が無い = 照準へ舵で W の間に前の向きへ曲がる（f1i の 74a・%s）" % ("行が無い" if not ns_pre else ns_pre[-1][ns_pre[-1].find("｜"):][:60]))
    # W の間の曲がり = 手元の [CC-PAWN]（1 秒ごと・盤面の向き = − 世界のヨー）の、W で動いている行の向き − 台本 74 が置いた向き の最大（陽性は数を出すだけ）
    #   🔸 f1j の 74sn で直した: 前の基準は「最初に W が入った行の向き」= 1 秒ごとの行の最初の動いた行がもう 90° 曲がっていて、曲がり 0.0° と読んだ。
    #   基準 = サーバーの「台本 74: 場所 …・向き θ°」（θ = 世界のヨー・XGearCCTestRi.cpp の Put = 盤面の向き −θ）。行が無ければ前の基準（注つき）
    pw_w = [m for m in (RE_PW.search(l) for l in C[i_mv:]) if m and float(m.group(6)) > 0.5 and float(m.group(5)) > 0.5]
    yp = [m for m in (re.search(r"台本 74: 場所 .*?・向き ([-0-9.]+)°", l) for l in S) if m]
    yaw_place = ((-float(yp[-1].group(1))) + 180.0) % 360.0 - 180.0 if yp else None
    yawdev = -1.0
    if pw_w:
        y0 = yaw_place if yaw_place is not None else float(pw_w[0].group(4))
        yawdev = max(abs(((float(m.group(4)) - y0) + 180.0) % 360.0 - 180.0) for m in pw_w)
        print("W の間の曲がり: 最大 %.1f°（基準 = %s %.1f° ｜ W で動いている行 %d・最初 t=%s 位置 (%s, %s) 向き %s°）" % (
            yawdev, "台本 74 が置いた盤面の向き" if yaw_place is not None else "🔸 置いた向きの行が無い = 最初に動いた行の向き", y0, len(pw_w),
            pw_w[0].group(1), pw_w[0].group(2), pw_w[0].group(3), pw_w[0].group(4)))
    else:
        print("W の間の曲がり: —（W で動いている [CC-PAWN] の行が無い）")
    # 🔴 監査 7 巡目 気づき 2: 陽性でも曲がりに線を引く（≤ 10°）。動き出しの境は 1 秒ごとの行 = 最大 1 秒遅れうる = 遅れて戻した照準は
    #   「円の内」の秒では 20° 台より小さい曲がりを拾えない。数えるのは W だけの最初の区間 = 動き出しの行から続く T > 0.5・B 0・
    #   壁の数が増えていない行の最初の 3 行まで（74d の ≈ 9.2 秒の壁・74j の Q の分身・役 2 の A の置きより前）
    RE_PWB = re.compile(r"\[CC-PAWN\] t=([0-9.]+) 位置 \(([-0-9.]+), ([-0-9.]+)\) 向き ([-0-9.]+)° 速さ ([0-9.]+) m/s.*?入力 T=([-0-9.]+) S=([-0-9.]+) B=(\d).*?壁 (\d+) 回")
    seg = []
    wall0 = None
    for l in C[i_mv:]:
        m = RE_PWB.search(l)
        if not m:
            continue
        if wall0 is None:
            wall0 = int(m.group(9))
        if float(m.group(6)) <= 0.5 or m.group(8) != "0" or int(m.group(9)) != wall0 or len(seg) >= 3:
            break
        seg.append(m)
    if seg and not a.negsnap:
        y0s = yaw_place if yaw_place is not None else float(seg[0].group(4))
        dev_seg = max(abs(((float(m.group(4)) - y0s) + 180.0) % 360.0 - 180.0) for m in seg)
        print("   W だけの最初の区間（%d 行・t=%s〜%s・壁 %d 回のまま）の曲がり: 最大 %.1f°（線 ≤ 10°）" % (len(seg), seg[0].group(1), seg[-1].group(1), wall0, dev_seg))
        if dev_seg > 10.0:
            bad.append("W だけの最初の区間の曲がりが %.1f° > 10° = 置き直しの照準が遅れて戻ったか、前の向きへ曲がった（監査 7 巡目 気づき 2）" % dev_seg)
    elif not a.negsnap:
        # 🔴 監査 8 巡目 気づき 4: 台本 74 はどの役も W で走る = 行が 0 は計器の空振り（前は「—」で通っていた）
        print("   W だけの最初の区間: 行が無い")
        bad.append("W だけの最初の区間の行が無い = 曲がりの線を確かめられない（監査 8 巡目 気づき 4）")
    # 監査 6 巡目 気づき 4: 走る線の長さ（場所を探す時の候補 = 前 55 / 45 / 30 m）。74dm の 2 回目の W の後の惰行は ≈ 43 m
    pl74 = [m for m in (re.search(r"台本 74: 場所 .*?（走る線 後ろ ([0-9.]+) m・前 ([0-9.]+) m", l) for l in S) if m]
    if role == 1 and pl74:
        fwd = float(pl74[-1].group(2))
        print("走る線: 後ろ %s m・前 %s m%s" % (pl74[-1].group(1), pl74[-1].group(2),
              ("（注: 前 %.0f m < 45 = 2 回目の W の後の惰行 ≈ 43 m が確かめた線の外へ出うる・8 秒の後は判定に入らない）" % fwd) if (a.moving and fwd < 45.0) else ""))
    if role == 1:
        pl = [l for l in S if "台本 74: 場が置かれた" in l]
        want = "人の場・動きながら押した" if a.moving else "人の場・止まって押した"
        got_pl = [l for l in pl if want in l]
        print("役 1 の経路の証人: 「%s」%d 行（場が置かれた行 %d）" % (want, len(got_pl), len(pl)))
        if not got_pl:
            bad.append("役 1 の経路の証人が無い = 「%s」の行が無い（%s）" % (want, ("別の枝を通った: " + pl[0][pl[0].find("｜"):][:60]) if pl else "場が置かれた行が無い"))
    sm = None
    for l in summ:
        sm = re.search(r"台本 74 まとめ（口 (\d+)）: H .*? ｜ 場の円の内に居た ([0-9.]+) 秒（場の種類 (\d+)・持ち主 (\S+?)）｜ 杭: フレームで触れていた ([0-9.]+) 秒", l) or sm
    incircle = float(sm.group(2)) if sm else -1.0
    touch = float(sm.group(5)) if sm else -1.0
    print("経路の証人: H が場の円の内に居た %s 秒（場の種類 %s・持ち主 %s）・フレームで触れていた %s 秒" % (
        sm.group(2) if sm else "—", sm.group(3) if sm else "—", sm.group(4) if sm else "—", sm.group(5) if sm else "—"))
    if a.negsnap:
        if incircle > 0.5:
            bad.append("--negsnap なのに H が場を通った（円の内 %.2f 秒）= 照準を戻さない形でも線を走れた = 陰性対照が効いていない" % incircle)
        if yawdev < 45.0:
            bad.append("--negsnap なのに W の間の曲がりが %.1f° < 45 = 前の向きへ曲がっていない（行が無い = -1）" % yawdev)
        for l in summ:
            print("まとめ: " + l[l.find("台本 74 まとめ"):][:400])
        for b in bad:
            print("🔴 " + b)
        print("%s 形 A の陰性対照（台本 74・役 %d・クライアントに xgear.CCSnapAim 0 = 置き直しで照準を戻さない前の形 = 曲がって場を通らない）" % ("✅" if not bad else "🔴", role))
        return 0 if not bad else 1
    if incircle <= 0.5:
        bad.append("H が場の円を通っていない（経路の証人 = 円の内に居た秒 ≤ 0.5）= 陽性も陰性も何も確かめていない")

    def rx(pat, src):
        return [m for m in (re.search(pat, l) for l in src) if m]

    # 🔴 監査 7 巡目 気づき 3: 役 2 の味方 A の証人（陽性も陰性も）。陰性（口 0）の「ロック 0」は A がロックの届く所（60 m・15°）に
    #   居る時だけ意味を持つ = A を置いた行が無い・A が走る線の前の端（確かめた床）より先 = 🔴（空振りになりうる = docs/56 D）。
    #   🔸 名前の後に〔役 N・チーム N〕が付く（Nm()）= 名前は (.+?) で取る（f1j の 74b で前の形が当たらず 🔴 = 作り物を書式の文字列から作っていた）
    #   A の見込みの場所 = H の止まった所（手元の [CC-PAWN] で動き出した後の最初の速さ < 0.1 の行）の前の座標 + 20 m（A は H の向きの前 20 m）
    if role == 2:
        ap = rx(r"台本 74: 味方 A (.+?) を H の前 20 m へ置いた（Tr ([0-9.]+)・HP ([0-9]+) / ([0-9]+)・H との間 ([0-9.]+) m）", S)
        site = rx(r"台本 74: 場所 盤面 ([-0-9.]+), ([-0-9.]+)・向き ([-0-9.]+)°（走る線 後ろ ([0-9.]+) m・前 ([0-9.]+) m", S)
        stop = None
        for l in C[i_mv:]:
            m = RE_PW.search(l)
            if m and float(m.group(5)) < 0.1:
                stop = m
                break
        if not ap:
            bad.append("役 2 なのに味方 A を置いた行が無い = ロックの相手が居ない（陰性のロック 0 も陽性も空振り）")
        else:
            print("   味方 A の証人: %s を置いた（Tr %s・HP %s / %s・H との間 %s m）" % ap[-1].groups())
        if site and stop:
            cx, cy, th, back, front = (float(site[-1].group(k)) for k in range(1, 6))
            psi = math.radians(-th)
            h_fwd = (float(stop.group(2)) - cx) * math.cos(psi) + (float(stop.group(3)) - cy) * math.sin(psi)
            a_fwd = h_fwd + 20.0
            print("   味方 A の見込みの場所: H の止まった所 前 %.1f m（[CC-PAWN] t=%s 位置 (%s, %s)）+ 20 m = 前 %.1f m ｜ 走る線の前の端 %.0f m" % (
                h_fwd, stop.group(1), stop.group(2), stop.group(3), a_fwd, front))
            if a_fwd > front:
                bad.append("味方 A の見込みの場所 前 %.1f m > 走る線の前の端 %.0f m = 確かめた床の外（壁の所・上）= ロックの確かめが空振りになりうる（監査 7 巡目 気づき 3）" % (a_fwd, front))
        else:
            bad.append("役 2 なのに A の場所が読めない（%s）" % ("場所の行が無い" if not site else "H が止まった [CC-PAWN] の行が無い"))

    # ① ロックの印の遅れ
    lk = rx(r"\[CC-RICLI\] 試合 ([0-9.]+) ロックの相手が届いた (\d+) 回目: (\S+) → (\S+) ｜ Q を押してから ([-0-9.]+) 秒", C)
    dl = [float(m.group(5)) for m in lk if m.group(4) != "無し" and float(m.group(5)) >= 0.0]
    srv_lock = rx(r"台本 74: サーバーのロック (\d+) 回目: (\S+)", S)
    heal_hit = rx(r"台本 74: 回復の弾が届いた (\d+) 回目", S)
    print("① ロックの印の遅れ: Q を押してから手元にロックの相手が届くまで %s（%d 回）｜ サーバーのロックの変わり目 %d・回復の弾が届いた %d" % (
        ", ".join("%.3f 秒" % d for d in dl) if dl else "—", len(dl), len(srv_lock), len(heal_hit)))
    if role == 2 and not a.neg and not dl:
        bad.append("役 2 なのにロックの遅れが 1 つも測れていない")
    lk_on = [m for m in lk if m.group(4) != "無し"]
    if a.neg and (lk_on or srv_lock):
        bad.append("陰性対照なのにロックが起きた（手元 %d・サーバー %d）" % (len(lk_on), len(srv_lock)))
    qd = rx(r"\[CC-RICLI\] 試合 ([0-9.]+) Q を押した", C)
    if a.neg:
        if role == 2:
            print("   陰性対照のロックの確かめ: 手元で Q を押した %d 行（役 2 = 意味がある）" % len(qd))
            if not qd:
                bad.append("陰性対照（役 2）なのに Q を押した行が無い = ロック 0 の確かめが空振り")
            # 🔴 監査 8 巡目 気づき 2: 手元の「Q を押した」だけでは、Q がサーバーへ届かなくても通る = 口 0 の Q（前の技 = 加速パネル）がサーバーに届いた行を要る
            #   （役 0 の E の証人「アーマーブレイク <H>」と同じ形・置いた / 使えない / 置けない のどれでも届いた証人。「加速パネルを踏んだ」は数えない）
            hn2 = [m.group(1) for m in (re.search(r"台本 74（口 \d+）: 人の機体 (\S+)〔", l) for l in S) if m]
            #   🔴 監査 9 巡目 気づき 2: 名前の後ろに数字が続く行（XGearCCPawn_7 で XGearCCPawn_70）を数えない
            apn = [l for l in S if "[CC-SKILL]" in l and hn2 and re.search("加速パネル " + re.escape(hn2[-1]) + r"(?![0-9])", l)]
            print("   陰性対照の Q の証人（サーバーの [CC-SKILL] 加速パネル %s = 口 0 の Q が届いた）: %d 行" % (hn2[-1] if hn2 else "—", len(apn)))
            if not apn:
                bad.append("陰性対照（役 2）なのに Q がサーバーに届いた行（[CC-SKILL] 加速パネル <H>）が無い = ロック 0 の確かめが空振り（監査 8 巡目 気づき 2）")
        else:
            print("   陰性対照のロックの確かめ = 対象外（Q でロックを作るのは役 2 だけ・この役 %d では空振りになる）" % role)
    x3 = rx(r"\[CC-X3\] 本物の技の見え（口 (\d+)）: .*?ロックの印のフレーム (\d+) ｜ (?:杭に触れた|場で遅い)機体の霜のフレーム (\d+)", C)
    lockf = int(x3[-1].group(2)) if x3 else -1
    frostf = int(x3[-1].group(3)) if x3 else -1
    print("   見えの証人（手元の [CC-X3]・最後の行 = 累計）: ロックの印を描いたフレーム %s・場で遅い機体の霜を描いたフレーム %s" % (lockf if x3 else "—", frostf if x3 else "—"))
    if role == 2 and not a.neg and lockf <= 0:
        bad.append("役 2 なのにロックの印を描いたフレームが 0（在る ≠ 見える）")

    # ② 杭の出入りの戻し（札 256）
    nc = rx(r"\[CC-NETCAUSE\] 戻し t=([0-9.]+) .*? cm=([0-9.]+) .*? sw=(\d+)", C)
    n256 = [m for m in nc if int(m.group(3)) & 256]
    son = rx(r"\[CC-RICLI\] 試合 ([0-9.]+) 杭の減速が始まった", C)
    soff = rx(r"\[CC-RICLI\] 試合 ([0-9.]+) 杭の減速が切れた（手元の予測・遅かった計 ([0-9.]+) 秒）", C)
    sson = rx(r"台本 74: H の杭の減速が始まった", S)
    print("② 杭の出入りの戻し: 戻しの行 全 %d・札 256（杭の減速）を含む %d%s ｜ 手元の減速の入り %d 回・遅かった計 %s 秒 ｜ サーバーの減速の入り %d 回" % (
        len(nc), len(n256), ("（%s cm）" % ", ".join(m.group(2) for m in n256[:8])) if n256 else "",
        len(son), soff[-1].group(2) if soff else "0", len(sson)))
    if role == 1 and a.negown:
        # 役 1 の陰性対照（サーバーだけ本人の除外を切る）= サーバーは遅くなり、手元は除外したまま = 札 256 の戻しが出るはず
        if not sson:
            bad.append("陰性対照（本人の除外をサーバーだけ切った）なのにサーバーで遅くならない = 口が効いていないか杭を通っていない")
        if not n256:
            bad.append("陰性対照なのに札 256 の戻しが 0 = 計器が手元とサーバーの食い違いを拾えていない")
        if touch <= 0:
            bad.append("陰性対照の証人が無い = 自分の杭に 1 度も触れていない")
    elif role == 1 and not a.neg:
        # 役 1（人のディフェンダー）= 自分の杭を通る = 本人の除外（気づき ④）: 遅くならない・札 256 の戻し 0・証人 = 触れた秒 > 0
        if son or sson:
            bad.append("役 1 なのに自分の杭で遅くなった（手元 %d・サーバー %d）= 本人の除外が効いていない" % (len(son), len(sson)))
        if n256:
            bad.append("役 1 なのに札 256（杭の減速）の戻しが %d 行 = 手元の予測とサーバーが食い違った" % len(n256))
        if touch <= 0:
            bad.append("役 1 の証人が無い = 自分の杭に 1 度も触れていない（本人の除外を通っていない）")
    elif not a.neg and (not son or not sson):
        bad.append("杭の減速が手元かサーバーで 1 回も起きていない（杭を通っていない）")
    if a.neg and (son or sson):
        bad.append("陰性対照なのに杭の減速が起きた")

    # ②b 場のダメージ（🔴 網の監査 段 2b 1 巡目「判断できない N-13」: 人の機体に 150・毎秒 40 が 1 度も入っていなかったのに ✅ が出ていた = 減速だけ見ていた）
    #   サーバー = 台本の終わりの [CC-RI] の行の累計（場に乗る敵は H だけ）/ 手元 = [CC-HPV] の自機の HP（0.5 秒ごと）の最初 − 最小。サポートの自己修復は被弾の 5 秒後から = 最小には効かない
    if not a.neg:
        en = rx(r"\[CC-RI\] 台本 74 の終わり .*?突き出し (\d+) 回（(\d+)）・毎秒 40 の回り (\d+)（(\d+)）", S)
        hpv = [int(m.group(2)) for m in rx(r"\[CC-HPV\] t=([0-9.]+) 自機 HP (\d+) / (\d+)", C)]
        nb, db, nd, dd = (int(x) for x in en[-1].groups()) if en else (-1, 0, -1, 0)
        drop = (hpv[0] - min(hpv)) if hpv else -1
        print("②b 場のダメージ: サーバー 突き出し %d 回（%d）・毎秒 40 の回り %d（%d）= 計 %d ｜ 手元の自機の HP の減り %s（行 %d・最初 %s → 最小 %s）" % (
            nb, db, nd, dd, db + dd, drop if hpv else "—", len(hpv), hpv[0] if hpv else "—", min(hpv) if hpv else "—"))
        if not en or not hpv:
            bad.append("場のダメージが読めない（終わりの行 %d・手元の HP の行 %d）" % (len(en), len(hpv)))
        elif role == 1:
            if nb or nd or drop:
                bad.append("役 1（自分の場）なのに場のダメージが入った（突き出し %d・毎秒 40 の回り %d・手元の減り %d）" % (nb, nd, drop))
        else:
            if nd < 1 or dd < 1:
                bad.append("毎秒 40 が 1 度も人の機体に入っていない（回り %d・計 %d）= 場のダメージを確かめていない（持ち主が拠点の内・場を通っていない）" % (nd, dd))
            if a.burst and (nb != 1 or db != 150):
                bad.append("--burst（74p）なのに突き出しが %d 回（%d）（線 1 回・150）" % (nb, db))
            if not a.burst and nb != 0:
                bad.append("突き出しの後に着いた回なのに 150 を受けた（%d 回・%d）= 後から入った敵は受けない決まり（docs/100 §12.3）" % (nb, db))
            if abs(drop - (db + dd)) > 3:
                bad.append("手元の自機の HP の減り %d がサーバーの計 %d と合わない（線 ±3）" % (drop, db + dd))

    # ②c 飛んでいる機体（🔴 網の監査 段 2b 2 巡目「判断できない 2」: 証拠が 1 台・型 0 だけだった）
    #   両側の刻みの行 [CC-SPD]（fly = 運動の状態の欄 bFlying・in = 効いている場の円の内・stk = この刻みの速さの倍率・left = 遅さの残り）を読む = 宙と床を同じ行で分ける
    if a.air:
        RS = re.compile(r"\[CC-SPD\] (\S) (\S+) step=(-?\d+) .* fly=(\d) dash=\d stk=([\d.]+) in=(\d+) fd=([\d.\-]+) left=([\d.\-]+) clk=(-?\d+)")
        hum = [m.group(1) for m in (re.search(r"台本 74（口 \d+）: 人の機体 (\S+)〔", l) for l in S) if m]
        put0 = [m for m in (re.search(r"台本 74: 場が置かれた（Tr [\d.]+）= 種類 8・半径 [\d.]+ m・始め ([\d.]+)", l) for l in S) if m]
        c_on = (float(put0[-1].group(1)) + 1.40) * 120.0 if put0 else 1.0e12   # 効き始めの刻み（場の始め + 1.40 秒）= これより前は予告 = 数えない
        for nm, src, side in (("サーバー", S, "S"), ("クライアントの予測", C, "C")):
            r = [m for m in (RS.search(l) for l in src) if m and m.group(1) == side and (side == "C" or (hum and m.group(2) == hum[-1]))]
            ck = sorted(set(int(m.group(9)) for m in r))
            gap = sorted(b - q for q, b in zip(ck, ck[1:]))
            dt = (gap[len(gap) // 2] if gap else 1) / 120.0
            air = [m for m in r if m.group(4) == "1" and int(m.group(6)) and int(m.group(9)) >= c_on]
            gnd = [m for m in r if m.group(4) == "0" and int(m.group(6)) and int(m.group(9)) >= c_on]
            badair = [m for m in air if float(m.group(5)) < 0.999 or float(m.group(8)) > 0.0]
            slowg = [m for m in gnd if abs(float(m.group(5)) - 0.60) < 0.005]
            print("②c %s: 効いている場の円の内で 宙 %.2f 秒（遅い・遅さが残る 刻み %d）｜ 床 %.2f 秒（うち × 0.60 の 刻み %.2f 秒）｜ 行 %d（1 行 = %.3f 秒）" % (nm, len(air) * dt, len(badair), len(gnd) * dt, len(slowg) * dt, len(r), dt))
            if len(air) * dt < 1.0:
                bad.append("%s: 効いている場の上の宙に 1.0 秒以上 居た行が無い（%.2f 秒）= 飛行の確かめが空振り" % (nm, len(air) * dt))
            if badair:
                bad.append("%s: 宙なのに遅い刻みが %d 行" % (nm, len(badair)))
            if len(slowg) * dt < 0.5:
                bad.append("%s: 床に着いた後の遅い刻みが 0.5 秒に足りない（%.2f 秒）= 着いた後の対照が無い" % (nm, len(slowg) * dt))
        # 突き出しの瞬間に宙に居たか（サーバーの規則 = 150 は 1 回も入らない）・宙の間の手元の HP
        put = [m for m in (re.search(r"台本 74: 場が置かれた（Tr [\d.]+）= 種類 8・半径 [\d.]+ m・始め ([\d.]+)", l) for l in S) if m]
        if put:
            c_b = (float(put[-1].group(1)) + 1.40) * 120.0
            at = [m for m in (RS.search(l) for l in S) if m and m.group(1) == "S" and hum and m.group(2) == hum[-1] and abs(int(m.group(9)) - c_b) <= 12]
            on = [m for m in at if m.group(4) == "1" and int(m.group(6))]
            print("②c 突き出しの瞬間（始め + 1.40 秒・前後 0.1 秒）: 行 %d・うち宙で円の内 %d" % (len(at), len(on)))
            if not at or len(on) != len(at):
                bad.append("突き出しの瞬間に、宙で円の内に居なかった（%d / %d）= 「飛んでいれば 150 を受けない」を確かめていない" % (len(on), len(at)))
        else:
            bad.append("場が置かれた行が読めない = 突き出しの時刻が決められない")
        ia = [i for i, l in enumerate(C) if (RS.search(l) and RS.search(l).group(4) == "1" and int(RS.search(l).group(6)))]
        hp = [(i, int(m.group(1))) for i, m in ((i, re.search(r"\[CC-HPV\] t=[0-9.]+ 自機 HP (\d+) / ", l)) for i, l in enumerate(C)) if m]
        inair = [h for i, h in hp if ia and ia[0] <= i <= ia[-1]]
        print("②c 宙の間の手元の HP の行 %d: %s" % (len(inair), " ".join(str(x) for x in inair[:10])))
        if not inair or len(set(inair)) != 1 or (hp and inair[0] != hp[0][1]):
            bad.append("宙の間に手元の HP が減った（か行が無い）: %s" % inair[:10])
        if n256:
            bad.append("札 256（場の減速）の戻しが %d 行 = 手元の予測とサーバーが食い違った" % len(n256))

    # ③ オーバードライブの窓
    od_arr = rx(r"\[CC-RICLI\] 試合 ([0-9.]+) オーバードライブの知らせ (\d+) 回目が届いた: .*? 届いたのは始めの ([-0-9.]+) 秒後", C)
    od_cli = rx(r"\[CC-RICLI\] 試合 ([0-9.]+) オーバードライブ (\d+) 回目の手元の見せ弾: 前の 2 秒 (\d+) ｜ 効き目の 4 秒 (\d+)（うち知らせが届く前 (\d+)）｜ 過熱の 1.5 秒 (\d+)", C)
    od_srv = rx(r"台本 74: オーバードライブ (\d+) 回目のサーバーの弾: 効き目の 4 秒 (\d+).*?過熱の 1.5 秒 (\d+)", S)
    for i in range(max(len(od_cli), len(od_srv), len(od_arr))):
        ar = od_arr[i] if i < len(od_arr) else None
        c = od_cli[i] if i < len(od_cli) else None
        s = od_srv[i] if i < len(od_srv) else None
        print("③ オーバードライブ %d 回目: 知らせが届いたのは始めの %s 秒後 ｜ 手元の見せ弾 %s（届く前 %s）・サーバーの弾 %s ｜ 差 %s ｜ 過熱 手元 %s・サーバー %s ｜ 前の 2 秒 手元 %s" % (
            i + 1, ar.group(3) if ar else "—", c.group(4) if c else "—", c.group(5) if c else "—", s.group(2) if s else "—",
            (str(int(c.group(4)) - int(s.group(2)))) if (c and s) else "—", c.group(6) if c else "—", s.group(3) if s else "—", c.group(3) if c else "—"))
    if role == 0 and not a.neg and (not od_cli or not od_srv):
        bad.append("役 0 なのにオーバードライブの窓が手元かサーバーで測れていない")
    # 🔴 RI1 段 2（f1j の 74a で見つけた空振り = docs/56 D）: 手元もサーバーも 0 発なら「差 0」は何も比べていない
    #   （74a = 走る線の先の壁に機体が押し付けられ、砲口が壁の中 = XGearCCCombat.cpp:25 で全部の発が出なかった。押しの数 = 48 は出ていた）
    if role == 0 and not a.neg and od_cli and od_srv:
        z = [i + 1 for i in range(min(len(od_cli), len(od_srv))) if int(od_cli[i].group(4)) <= 0 or int(od_srv[i].group(2)) <= 0]
        if z:
            bad.append("オーバードライブ %s 回目の効き目の 4 秒の窓の弾が 0 発（手元かサーバー）= 差を比べる物が無い（空振り）" % "・".join(str(x) for x in z))
    if a.neg and (od_arr or od_srv):
        bad.append("陰性対照なのにオーバードライブの知らせかサーバーの窓が出た")
    # 🔸 RI1 段 2（f1j の 74n の後に足した = 厳しくする向きだけ）: 役 0 の陰性の「オーバードライブ 0」は E がサーバーに届いた時だけ意味を持つ
    #   （役 2 の Q と同じ形）。口 0 の E = 前の技 = サーバーの「[CC-SKILL] … アーマーブレイク <H>」の行が証人（無い = 🔴 = 空振り）
    if a.neg and role == 0:
        hn = [m.group(1) for m in (re.search(r"台本 74（口 \d+）: 人の機体 (\S+)〔", l) for l in S) if m]
        #   🔴 監査 9 巡目 気づき 2: 名前の後ろに数字が続く行（XGearCCPawn_7 で XGearCCPawn_70）を数えない
        ab = [l for l in S if "[CC-SKILL]" in l and hn and re.search("アーマーブレイク " + re.escape(hn[-1]) + r"(?![0-9])", l)]
        print("   陰性対照の E の証人（サーバーの [CC-SKILL] アーマーブレイク %s）: %d 行" % (hn[-1] if hn else "—", len(ab)))
        if not ab:
            bad.append("陰性対照（役 0）なのに E がサーバーに届いた行（[CC-SKILL] アーマーブレイク <H>）が無い = オーバードライブ 0 の確かめが空振り")

    # ④ 通信量（クライアントの上り・下り B/s）
    # 🔴 監査 3 巡目 破-a: 入った直後の山を除く。🔴 4 巡目 気づき 3: 除くのはログの順で基準の行（自機を見つけた行）より前の行（t で比べると時計の跳びに弱い）
    RE_BW = re.compile(r"\[CC-SKILLV\] t=([0-9.]+) .*?上り (-?\d+) B/s・下り (-?\d+) B/s")
    i_base = next((i for i, l in enumerate(C) if "[CC-PROTO] 時刻のキーの基準" in l), -1)
    bw_all = []
    for i, l in enumerate(C):
        m = RE_BW.search(l)
        if m and int(m.group(2)) >= 0:
            bw_all.append((i, float(m.group(1)), int(m.group(2)), int(m.group(3))))
    if i_base >= 0:
        pre = [b for b in bw_all if b[0] < i_base]; bw = [(b[1], b[2], b[3]) for b in bw_all if b[0] > i_base]; how = "基準の行より前の"
    else:
        pre = [b for b in bw_all if b[1] < 1.0]; bw = [(b[1], b[2], b[3]) for b in bw_all if b[1] >= 1.0]; how = "（基準の行が無い = t < 1.0 の）"
    n_pre = len(pre)
    pre_txt = ("・除いた行の最大 上り %d・下り %d B/s・除いた行のうち t > 1.0 = %d 行" % (max(b[2] for b in pre), max(b[3] for b in pre), len([b for b in pre if b[1] > 1.0]))) if pre else ""
    if bw:
        up = [b[1] for b in bw]; dn = [b[2] for b in bw]
        print("④ 通信量: [CC-SKILLV] %d 行（除いた = %s%d 行%s）｜ 上り 最大 %d B/s（平均 %.0f）・下り 最大 %d B/s（平均 %.0f）｜ 予算 上り ≤ 6,000・下り ≤ 20,000 B/s（docs/86 §9・最大で見る = xgear_skillv.py と同じ）" % (
            len(bw), how, n_pre, pre_txt, max(up), statistics.mean(up), max(dn), statistics.mean(dn)))
        if max(up) > 6000:
            bad.append("上りの最大 %d B/s が予算 6,000 を越えた" % max(up))
        if max(dn) > 20000:
            bad.append("下りの最大 %d B/s が予算 20,000 を越えた" % max(dn))
        # 窓（オーバードライブの 4 秒 + 過熱・杭の間）
        wins = []
        for m in od_arr:
            t = float(m.group(1)); wins.append(("オーバードライブ", t - float(m.group(3)), t - float(m.group(3)) + 5.5))
        if son and soff:
            wins.append(("杭の間", float(son[0].group(1)), float(soff[-1].group(1))))
        for nm, t0, t1 in wins:
            w = [b for b in bw if t0 <= b[0] <= t1]
            if w:
                print("   窓 %s %.1f〜%.1f 秒: 上り 平均 %.0f B/s・下り 平均 %.0f B/s（%d 行）" % (nm, t0, t1, statistics.mean(b[1] for b in w), statistics.mean(b[2] for b in w), len(w)))
    else:
        print("④ 通信量: [CC-SKILLV] の行が無い（クライアントに xgear.CCSkillProbe 1 が要る）")
        bad.append("通信量の行が無い")

    # ⑤ 役 4（ジャマー）: 人の Q で出た分身の旗 128（線 = 食い違い ≤ 0.05 秒ぶんのフレーム〔最小 2〕・消えた時刻の差 ≤ 0.05 秒）
    jm = rx(r"台本 74 ジャマーのまとめ（口 (\d+)・写さない口 (\d+)）: 分身 (\d+) 体 .*?比べたフレーム (\d+)・旗 128 の食い違い 分身 1 (\d+)・分身 2 (\d+)・遅さの食い違い (\d+)・(\d+) ｜ 旗が消えた時刻 本物 ([-0-9.]+)・分身 ([-0-9.]+)・([-0-9.]+)（差 ([-+0-9.]+)・([-+0-9.]+) 秒）", S)
    jq = [l for l in C if "[CC-PROTO] 時刻のキー " in l and "w q" in l]
    if role == 4 or a.negcopy:
        if not jm:
            print("⑤ ジャマーの分身: まとめの行が無い（Q が入ったか = 手元の q のキーの行 %d）" % len(jq))
            bad.append("役 4 なのにジャマーの分身のまとめが無い")
        for m in jm:
            nd, fr, b1, b2, s1, s2 = int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7)), int(m.group(8))
            d1, d2 = float(m.group(12)), float(m.group(13))
            print("⑤ ジャマーの分身（写さない口 %s）: 分身 %d 体・比べたフレーム %d ｜ 旗 128 の食い違い %d・%d・遅さの食い違い %d・%d ｜ 旗が消えた時刻の差 %+.3f・%+.3f 秒（本物 %s）｜ 手元の q のキーの行 %d" % (
                m.group(2), nd, fr, b1, b2, s1, s2, d1, d2, m.group(9), len(jq)))
            if a.negcopy:
                if max(b1, b2) < 10:
                    bad.append("陰性対照（写さない）なのに分身の旗が本物と食い違わない = 計器が写しの有無を拾えていない")
            else:
                if nd < 2 or fr <= 0:
                    bad.append("分身が 2 体そろわないか、比べたフレームが 0")
                # 監査 2 巡目 気づき ②: フレームの数はサーバーの fps で幅が変わる = 0.05 秒ぶんのフレーム（最小 2）を線にする（fps = 比べたフレーム ÷ 3 秒）
                fps = fr / 3.0
                lim = max(2, int(0.05 * fps))
                print("   線 = 食い違い ≤ %d フレーム（サーバー %.0f fps の 0.05 秒・最小 2）・|d| ≤ 0.05 秒" % (lim, fps))
                if max(b1, b2) > lim or abs(d1) > 0.05 or abs(d2) > 0.05 or d1 <= -99 or d2 <= -99:
                    bad.append("分身の旗 128 が本物と食い違う（線 = ≤ %d フレーム・|d| ≤ 0.05 秒）" % lim)

    for l in summ:
        print("まとめ: " + l[l.find("台本 74 まとめ"):][:400])
    for b in bad:
        print("🔴 " + b)
    print("%s 形 A の 3 行（台本 74・役 %d%s）" % ("✅" if not bad else "🔴", role, "・陰性対照" if a.neg else ("・本人の除外を切った陰性対照" if a.negown else ("・写さない陰性対照" if a.negcopy else ("・動きながら F" if a.moving else "")))))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
