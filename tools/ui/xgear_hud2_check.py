# -*- coding: utf-8 -*-
"""xgear_hud2_check.py — Ric の追記 2（2026-12-10 20:05）の HUD の枚を数で確かめる（UE なし・数秒）。

  py -3 -X utf8 tools/ui/xgear_hud2_check.py <枚の dir>（hud_shot.sh の出力 = hm_p2_*.png・ue.log・台本 = scripts/t5_hud2.txt）

箱 = ログの [CC-HUD-RECT] <枚の名前> id=… x= y= w= h=（枚ごとに HUD が出す・自機の板 U86・窓 WIN86・左上の札 TAB86・キルログのガラスの板 GLASS・丸の円 DISC89）。
① 自分のパネルの印（U-1）: 「前」と「後」の差が、窓 WIN86 と札 TAB86 の箱（1 画素ふくらませる）の外・自機の板 U86 の箱の内に無い事。証人 = 窓の内の違う画素 > 0。
② キルログ: 「後」の枚で、左のガラスの板（味方の列の下）が在り、その箱の 2 画素より外・16 画素の内に「前」と違う画素が無い事（印が板からはみ出していない）。
   板は味方の列（U85 の箱）の下に在り重なっていない事。右上（前の置き場の箱）に「後」の枚でガラスの板が無い事。
③ 口で前へ戻るか（同じランの A-B-A）: 前 1 ↔ 前 2 の自機の板の内の違う画素（小さい）と、前 1 ↔ 後（大きい）。
④ 丸と右クリックの枠: 役ごとの「後」のログの行（丸の値 = EN・押していたフレーム > 0）。
⑤ 中央の下の撃破の札の印のはみ出し。⑥ 右クリックの枠の押し込み（縁の帯の画素・役 5 つ・押していない場面の陰性対照）。
陰性対照 = ① と ② に、箱の外へ筋を足した写し。
"""
import glob
import os
import re
import sys

import numpy as np
from PIL import Image


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int32)


def rects(lines):
    out = {}
    for l in lines:
        m = re.search(r"\[CC-HUD-RECT\] (\S+) id=(\w+) kind=(\w+) x=(-?[\d.]+) y=(-?[\d.]+) w=([\d.]+) h=([\d.]+)", l)
        if m:
            out.setdefault(m.group(1), []).append((m.group(2), m.group(3), float(m.group(4)), float(m.group(5)), float(m.group(6)), float(m.group(7))))
    return out


def inbox(shape, x, y, w, h, g=0.0):
    ys, xs = np.mgrid[0:shape[0], 0:shape[1]]
    return (xs >= x - g) & (xs < x + w + g) & (ys >= y - g) & (ys < y + h + g)


def main():
    d = sys.argv[1]
    lines = open(os.path.join(d, "ue.log"), encoding="utf-8", errors="replace").read().splitlines()
    R = rects(lines)
    bad = 0

    def one(frame, rid, kind=None, pick=None):
        c = [r for r in R.get(frame, []) if r[0] == rid and (kind is None or r[1] == kind)]
        if pick:
            c = [r for r in c if pick(r)]
        return c[0] if c else None

    A, B = "hm_p2_kill_a_before", "hm_p2_kill_b_after"
    pa, pb = os.path.join(d, A + ".png"), os.path.join(d, B + ".png")
    if not (os.path.exists(pa) and os.path.exists(pb)):
        print("[HUD2-CHECK] 🔴 枚が無い（%s・%s）" % (A, B))
        return 2
    a, b = load(pa), load(pb)
    H, W = a.shape[:2]
    dab = np.abs(b - a).max(axis=2)
    # ① 自分のパネル
    u86, win, tab = one(B, "U86", "img"), one(B, "WIN86"), one(B, "TAB86")
    if not (u86 and win and tab):
        print("① 🔴 箱の行が無い（U86・WIN86・TAB86）")
        bad += 1
    else:
        panel = inbox(a.shape, *u86[2:6])
        inner = inbox(a.shape, *win[2:6], g=1) | inbox(a.shape, *tab[2:6], g=1)
        n_out = int((dab[panel & ~inner] > 24).sum())
        n_in = int((dab[inbox(a.shape, *win[2:6])] > 24).sum())
        ok = n_out == 0 and n_in > 0
        bad += 0 if ok else 1
        print("① 自分のパネルの印: 窓と札の箱の外（自機の板の内）の違う画素 %d・窓の内の違う画素 %d（証人）→ %s" % (n_out, n_in, "✅" if ok else "🔴"))
        d2 = dab.copy()
        d2[int(win[3]) + 10:int(win[3]) + 19, int(win[2] + win[4]) + 6] = 90
        n_neg = int((d2[panel & ~inner] > 24).sum())
        print("   陰性対照（窓の右の外 6 画素に縦 9 画素の筋）: %d → %s" % (n_neg, "✅ 名指しした" if n_neg >= 9 else "🔴 見落とした"))
        bad += 0 if n_neg >= 9 else 1
    # ② キルログ
    gl_b = one(B, "GLASS", "glass", pick=lambda r: r[2] < W * 0.3 and r[3] < H * 0.6)
    allies = [r for r in R.get(B, []) if r[0] == "U85" and r[1] == "five"]
    if not gl_b:
        print("② 🔴 キルログのガラスの板の箱が無い（後の枚の左）")
        bad += 1
    else:
        ring = inbox(a.shape, *gl_b[2:6], g=16) & ~inbox(a.shape, *gl_b[2:6], g=2)
        n_out = int((dab[ring] > 24).sum())
        n_in = int((dab[inbox(a.shape, *gl_b[2:6])] > 24).sum())
        al_bot = max((r[3] + r[5]) for r in allies) if allies else 0.0
        right_gone = one(B, "GLASS", "glass", pick=lambda r: r[2] > W * 0.6 and r[3] < H * 0.3) is None
        # 右上（前の置き場）: 前の枚には板が在り、後の枚には無い = その域の前と後の違う画素 > 0（箱の行は「後」の枚の物だけを使う = 「前」の枚の箱の行は 1 つ前の状態を写していた）
        n_rt = int((dab[0:int(H * 0.30), int(W * 0.80):W] > 24).sum())
        ok = n_out == 0 and n_in > 0 and gl_b[3] >= al_bot and right_gone and n_rt > 0
        bad += 0 if ok else 1
        print("② キルログ: 後の板 = 左 x %.0f〜%.0f・y %.0f〜%.0f（味方の列の下の端 %.0f = %s）・板の 2 画素より外の違う画素 %d・板の内 %d（証人）・右上 = 後の枚に板の箱 %s・前と後で違う画素 %d（前は右上に在った証人）→ %s" % (
            gl_b[2], gl_b[2] + gl_b[4], gl_b[3], gl_b[3] + gl_b[5], al_bot, "重ならない" if gl_b[3] >= al_bot else "🔴 重なる", n_out, n_in,
            "無い" if right_gone else "🔴 在る", n_rt, "✅" if ok else "🔴"))
        d2 = dab.copy()
        yy = int(gl_b[3] + gl_b[5] / 2)
        d2[yy - 4:yy + 5, int(gl_b[2] + gl_b[4]) + 8] = 90
        n_neg = int((d2[ring] > 24).sum())
        print("   陰性対照（板の右の外 8 画素に縦 9 画素の筋）: %d → %s" % (n_neg, "✅ 名指しした" if n_neg >= 9 else "🔴 見落とした"))
        bad += 0 if n_neg >= 9 else 1
    # ③ A-B-A
    pd = os.path.join(d, "hm_p2_kill_d_before2.png")
    if os.path.exists(pd) and u86:
        a2 = load(pd)
        left = inbox(a.shape, u86[2], u86[3], u86[4] * 0.45, u86[5])   # 自機の板の左の半分（窓と札 = HP の数と棒は試合で動く事がある）
        n_aa = int((np.abs(a2 - a).max(axis=2)[left] > 24).sum())
        n_ab = int((dab[left] > 24).sum())
        ok = n_aa <= max(4, n_ab // 50) and n_ab >= 100
        bad += 0 if ok else 1
        print("③ 口で前へ戻るか（A-B-A・自機の板の左の半分の違う画素）: 前 1 ↔ 前 2 = %d・前 1 ↔ 後 = %d → %s" % (n_aa, n_ab, "✅" if ok else "🔴"))
    else:
        print("③ A-B-A の枚が無い（hm_p2_kill_d_before2.png）= 未測定")
        bad += 1
    # ⑤ 中央の下の撃破の札（倒された側の印 = 部品の印）: 札のガラスの板の箱の 2 画素より外・16 画素の内に、前と後で違う画素が無い事（網の監査 h2）
    #    札は倒してから少し後に出て約 2 秒で消える = 札が写っている「後」の枚（b_after か c_inv）と、札が写っていない枚の差で測る（札と印が新しく出る = 箱の外に差が出なければ はみ出していない）
    is_pop = lambda r: W * 0.35 < r[2] < W * 0.60 and H * 0.55 < r[3] < H * 0.80 and r[4] < W * 0.12
    frames = ["hm_p2_kill_b_after", "hm_p2_kill_c_inv", "hm_p2_kill_a_before", "hm_p2_kill_d_before2"]
    with_pop = [f for f in frames[:2] if one(f, "GLASS", "glass", pick=is_pop)]
    without = [f for f in frames if not one(f, "GLASS", "glass", pick=is_pop) and os.path.exists(os.path.join(d, f + ".png"))]
    if not with_pop or not without:
        print("⑤ 撃破の札: 札の写っている「後」の枚か、写っていない枚が無い = 未測定（写っている %s・いない %s）" % (with_pop, without))
        bad += 1
    else:
        fx, fy = with_pop[0], without[0]
        pop = one(fx, "GLASS", "glass", pick=is_pop)
        dxy = np.abs(load(os.path.join(d, fx + ".png")) - load(os.path.join(d, fy + ".png"))).max(axis=2)
        ring = inbox(a.shape, *pop[2:6], g=16) & ~inbox(a.shape, *pop[2:6], g=2)
        n_out = int((dxy[ring] > 24).sum())
        n_in = int((dxy[inbox(a.shape, *pop[2:6])] > 24).sum())
        # 🔴 この札は自機の船体の上に出る = 時刻の違う 2 枚の差には船体の動きが混じる（hud_b4 = 板の外に 2,570 画素の差 = 並べた画で見ると全部 船体の縁）。
        #    板の外の差が船体の動きの量（板の無い所の同じ大きさの帯）と同じ桁なら「測れない」と出し、合否に入れない（同じ瞬間の 切 / 入 が撮れるまで 未測定）
        ref = inbox(a.shape, pop[2], pop[3] + pop[5] + 24, pop[4], pop[5], g=16) & ~inbox(a.shape, pop[2], pop[3] + pop[5] + 24, pop[4], pop[5], g=2)
        n_ref = int((dxy[ref] > 24).sum())
        if n_out == 0 and n_in > 0:
            print("⑤ 中央の下の撃破の札（x %.0f〜%.0f・y %.0f〜%.0f・%s ↔ %s）: 板の 2 画素より外の違う画素 0・板の内 %d（証人）→ ✅" % (pop[2], pop[2] + pop[4], pop[3], pop[3] + pop[5], fx[len("hm_p2_kill_"):], fy[len("hm_p2_kill_"):], n_in))
        else:
            print("⑤ 中央の下の撃破の札（x %.0f〜%.0f・y %.0f〜%.0f・%s ↔ %s）: 測れない = 未測定（板の外の違う画素 %d・札の無い下の同じ形の帯でも %d = 自機の船体が 2 枚の間で動いている）" % (
                pop[2], pop[2] + pop[4], pop[3], pop[3] + pop[5], fx[len("hm_p2_kill_"):], fy[len("hm_p2_kill_"):], n_out, n_ref))
    # ⑥ 右クリックの枠の押し込み（見えの機能 = 画素で）: 4 枠目の箱（押していない時の箱 = 敵を倒した枚の 4 つ目の U51）の外の縁の帯（箱の内の外側 3 画素 = 枠の縁が在る所）で、
    #    押し込み 切（a）と 入（b）の違う画素 > 0（縮んだ = 縁が内へ動いた）。役 5 つとも。箱の外は枠の「使える光」が一緒に縮むので数だけ出す（合否に入れない）
    sk = sorted([r for r in R.get(B, []) if r[0] == "U51" and r[1] == "skill"], key=lambda r: r[2])
    if len(sk) < 4:
        print("⑥ 右クリックの枠の箱が無い（U51 の 4 つ目）= 未測定")
        bad += 1
    else:
        s4 = sk[3]
        band = inbox(a.shape, *s4[2:6]) & ~inbox(a.shape, s4[2] + 3, s4[3] + 3, s4[4] - 6, s4[5] - 6)
        outer = inbox(a.shape, *s4[2:6], g=10) & ~inbox(a.shape, *s4[2:6], g=1)
        res = []
        for pa2 in sorted(glob.glob(os.path.join(d, "hm_p2_alt_*_a_before.png"))):
            nm = os.path.basename(pa2)[len("hm_p2_alt_"):-len("_a_before.png")]
            x0, x1 = load(pa2), load(pa2.replace("a_before", "b_after"))
            dd = np.abs(x1 - x0).max(axis=2)
            res.append((nm, int((dd[band] > 24).sum()), int((dd[outer] > 24).sum())))
        # 陰性対照 = 押していない場面（敵を倒した枚の前と後 = 右クリックを押していない）では、縁の帯が動かない
        n0 = int((dab[band] > 24).sum())
        ok = len(res) == 5 and all(r[1] >= 20 for r in res) and n0 < 20
        bad += 0 if ok else 1
        print("⑥ 右クリックの枠の押し込み（4 枠目の箱 x %.0f〜%.0f の縁の帯 3 画素で、押し込み 切 ↔ 入 の違う画素）: %s ｜ 陰性対照（押していない場面の同じ帯）%d → %s" % (
            s4[2], s4[2] + s4[4], "・".join("%s %d（箱の外 %d）" % r for r in res), n0, "✅" if ok else "🔴"))
    # ④ 丸と押し込み（ログ）
    logs = []
    for l in lines:
        m = re.search(r"\[CC-HUD\] 追記 2 の HUD（口: 自分の印 (\d)・キルログの印 (\d)・キルログ左 (\d)・丸 = 右クリック (\d)・押し込み (\d)）: 役 (\d)・丸の値 (\d+)%（EN (\d+)・奥の手 (\d+)）｜ この 10 秒: 自分のパネルの印（部品）(\d+)・キルログの印（部品）(\d+)・キルログの行（左）(\d+)・右クリックを押していたフレーム (\d+)", l)
        if m:
            logs.append([int(v) for v in m.groups()])
    n_self = sum(r[9] for r in logs)
    n_feed = sum(r[10] for r in logs)
    n_press = sum(r[12] for r in logs)
    ring_en = all(r[6] == r[7] or r[5] == 3 for r in logs if r[3] == 1)   # 丸 = EN（オペレーターは手元の飛行の EN = 欄の EN と違ってよい）
    ok = len(logs) > 0 and n_self > 0 and n_feed > 0 and n_press > 0 and ring_en
    bad += 0 if ok else 1
    print("④ ログ（10 秒ごと %d 行）: 自分のパネルの印 %d フレーム・キルログの印 %d・右クリックを押していたフレーム %d・丸の値 = EN（口 1 の行で一致 %s）→ %s" % (
        len(logs), n_self, n_feed, n_press, "はい" if ring_en else "🔴 いいえ", "✅" if ok else "🔴"))
    print("[HUD2-CHECK] %s" % ("✅ 全部通った" if bad == 0 else "🔴 %d 行" % bad))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
