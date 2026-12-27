#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_cc_hudfreeze.py — 🔴 HUD4g（Ric 2026-12-17 12:14・docs/78 §5z-46・docs/94 §2.25）: CORE CONQUEST の **HUD の画素の基準**。

世界の見えの基準（tools/xgear_cc_freeze.py = HUD を描かない・xgear.CCHud 0）と対。Ric が確認部屋で合格した HUD の場面を、
時間を止めた同じ瞬間の枚（撮る口 17 = xgear.CCShotPair 17 + xgear.CCShotList）で基準にし、HUD を触る版で意図しない変化を止める。

場面（SCENES）= 見本の場面の口で出す HUD の画面。2 つの組（昼 / 夜 = 空の時刻は 1 本のランの中で替えない）= UE を 1 本ずつ（1 ジョブ）。
  🔴 リスポーンの画面（xgear.CCHudMock 3）は HUD4g の直しの後の確認部屋で Ric が合格してから足す（PENDING）。

比べ方（場面ごと・1920 × 1080）:
  変わった画素 = どれかの色の差 > 24 / 塊 = 8 近傍でつながった 16 画素以上 → 塊の面積の和と、いちばん大きい塊。
  🔴 世界の揺れの覆い（マスク）: 時間を止めても、ランごとに止めた瞬間の世界の時刻が少し違う = 自機の材の光（時刻で動く）・コアの光の輪・
     全体の地図の小さな印がランごとに違う（HUD4g の 1・2 本目 = 自機の所 約 2.2 万画素・夜は 3 本目だけ違う所もあった）。→ 同じ撮り方の 1〜3 本目のどの 2 本の間で
     変わった画素も 6 画素ふくらませた所を覆いにして、比べから除く（覆いの面積と箱は登録の行に出す = HUD の部品の上にかかる覆いはその場面の HUD を見ていない所）。
     🔴 世界の見える場面は組の和（同じ組の場面の揺れを全部足す）。揺れの元（自機・床の光）は場面に依らず同じなのに、暗くする画面（R のストア）は差が閾値を
     越えにくく、場面ごとの覆いでは揺れの広さを小さく見た（HUD4g の最後のビルドの 1 本目 = ストアと赤チームの場面で覆いの 1〜3.6 画素外に塊）。全画面の UI（地図・作戦会議）は自分の覆い。
  床 = 4 本目のランと 1 本目の差（覆いの外）。許容 = 和 ≤ max(64, 床の和 × 2 + 32)・最大の塊 ≤ max(32, 床の最大 × 2 + 16)。
  陰性対照 = --tamper（1 場面の枚に 40 × 20 の白い箱を描いた事にして ❌ が出る事）。
  🔴 自チームの色を替える場面（hud_red・kill_red）は組の最後（撮る口 17 の戻しの後も床のチームの光が赤のまま = 後の場面を汚した）。

使い方:
  # 撮る（1 本 = 1 ジョブ。UE を回すのは h4_gj.sh + h4_shot.sh = 下の --exec の命令を渡す）
  py -3 tools/xgear_cc_hudfreeze.py --exec day      # 足す命令（昼の組）を出す
  py -3 tools/xgear_cc_hudfreeze.py --exec night    # 夜の組
  # 登録（🔴 登録は Ric のもの = 合格の後に 1 回）。同じ撮り方を組ごとに 4 本（1 本目 = 基準・2・3 本目 = 覆い・4 本目 = 床）
  py -3 tools/xgear_cc_hudfreeze.py --register --day <1> --mask-day <2> <3> --floor-day <4> [--night …]
  # 検査
  py -3 tools/xgear_cc_hudfreeze.py --check --day <dir> --night <dir> [--tamper]
"""
import argparse
import datetime
import io
import json
import os
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

REPO = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
BASE_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearCCHudBaseline"
META = os.path.join(BASE_DIR, "cc_hud_freeze.json")
META_REPO = os.path.join(REPO, "data", "cc_hud_freeze.json")   # 基準の数と場面の一覧（画は Saved の下 = git に入れない）
DIFF_TH, COMP_MIN, MASK_GROW = 24, 16, 6
OWN_MASK = {"map", "meet"}   # 全画面の UI（世界が見えない）= 自分の覆い。ほかの場面 = 組の和（HUD4g: 場面ごとの覆いでは暗くする画面の揺れの広さを小さく見た）
STATIC = "xgear.CCRole 0, xgear.CCBots 0, xgear.CCBotPlayer 0, xgear.CCIdleFwd 0, xgear.CCFxSet 0"
# 組 → (足す命令, [(場面, 口)])。口 = 撮る口 17 の 1 項目（cvar=値 を + でつなぐ・空 = 組の既定のまま）
GROUPS = {
    "day": ("%s, xgear.CCSkyT 90, xgear.CCHudMock 1" % STATIC, [
        ("hud_blue", ""),                                   # 試合中の HUD（見本の数・自チーム青）
        ("lowhp", "xgear.CCHudMockAllyHp=0.2"),             # 味方の低い HP = 琥珀（HUD4f）
        ("rows3", "xgear.CCHudMockAllyN=3"),                # 味方 3 人 = 1 行ずつ（刻み 78）と撃破の札の位置（HUD4e）
        ("store", "xgear.CCStoreOpen=1"),                   # R のストア = 本物の画面を開く口（🔴 2026-12-28・VFX の外しの回 A: 前 = xgear.CCHudMock=2 = 仮のストアの見え。既定 xgear.CCRi 63 では開かず、ふつうの HUD が写っていた）
        ("map", "xgear.CCH4MapMock=1"),                     # M の全体の地図
        ("meet", "xgear.CCHudMock=5"),                      # 試合の前の会議（ロビー → 出撃の前）
        ("hud_blue_b", ""),                                 # 同じ場面の 2 枚目（1 本のランの中の揺れ = 計器の証人）
        ("hud_red", "xgear.CCTeamColor=2"),                 # 自チーム赤（部品の赤の版）= 🔴 最後（戻しの後も床のチームの光が赤のまま = 後の場面を汚す）
    ]),
    "night": ("%s, xgear.CCSkyT 330, xgear.CCHudMock 1, xgear.CCH4KillMock 1, xgear.CCH4KillAt 1" % STATIC, [
        ("kill", ""),                                       # 撃破の知らせ（留まる間・HUD4f）
        ("hud_night", "xgear.CCH4KillNotice=0"),            # 夜の HUD（知らせなし）
        ("kill_b", ""),                                     # 2 枚目
        ("kill_red", "xgear.CCTeamColor=2"),                # 自チーム赤（敵の名前 = 青）= 🔴 最後
    ]),
    # 🔴 HUD4h（Ric が HUD4g の直しを確認部屋で合格・docs/78 §5z-47 の後）: リスポーンの画面 = 残り 6.0 / 5.0 / 0.74 / 0.00・倒された時の札あり（SABLE）・青と赤のチーム。
    #    xgear.CCResp4MockAt = 10 − 残り。瞬間ごとに待ちの項目 2 つ（数が替わる時の 0.16 秒の膨らみを捨てる = WARM）。赤は組の最後
    "resp": ("%s, xgear.CCSkyT 330, xgear.CCHudMock 3, xgear.CCResp4MockRun 1, xgear.CCResp4MockAt 8.85, xgear.CCResp4BlinkAt 1, xgear.CCH4KillMock 1" % STATIC, [
        ("r600", "xgear.CCResp4MockAt=4"),
        ("r500", "xgear.CCResp4MockAt=5"),
        ("r074", "xgear.CCResp4MockAt=9.26"),
        ("r000", "xgear.CCResp4MockAt=10"),
        ("r600_red", "xgear.CCResp4MockAt=4,xgear.CCTeamColor=2"),
        ("r500_red", "xgear.CCResp4MockAt=5,xgear.CCTeamColor=2"),
        ("r074_red", "xgear.CCResp4MockAt=9.26,xgear.CCTeamColor=2"),
        ("r000_red", "xgear.CCResp4MockAt=10,xgear.CCTeamColor=2"),
    ]),
}
# 🔴 HUD4h（依頼の 1 = ディレクターの指摘）: 陰性対照 = 場面ごとに、その場面に映る HUD の部品を 1 つ横へ 2 px ずらす（xgear.CCHudAuditShiftPx・四角の中にまるごと入る部品だけ）。
#    揺れを除く範囲（覆い）に近い部品（スキルの枠・照準）をわざと選ぶ = 覆いが HUD の変化を隠していない事を示す。場面 → (部品の名前, 四角 x0, y0, x1, y1)
NEG = {
    "day/hud_blue": ("下のスキルの枠と札", 560, 880, 1360, 1080), "day/lowhp": ("左上の味方の列", 0, 0, 400, 330), "day/rows3": ("上の得点と制圧の棒", 480, 0, 1440, 200),
    "day/store": ("ストアの説明の欄", 1400, 225, 1920, 620), "day/map": ("全体の地図", 400, 130, 1520, 1020), "day/meet": ("作戦会議の右の列", 1650, 150, 1920, 1000),
    "day/hud_blue_b": ("コアの印の下の距離の字（照準のすぐ上）", 840, 420, 1080, 590), "day/hud_red": ("右下の地図", 1540, 720, 1920, 1080),
    "night/kill": ("撃破の知らせ", 700, 570, 1220, 660), "night/hud_night": ("コアの印の下の距離の字（照準のすぐ上）", 840, 420, 1080, 590), "night/kill_b": ("下のスキルの枠と札", 560, 880, 1360, 1080), "night/kill_red": ("撃破の知らせ", 700, 570, 1220, 660),
    "resp/r600": ("倒された時の札", 700, 185, 1220, 240), "resp/r500": ("下段「リスポーンします」", 760, 830, 1160, 900), "resp/r074": ("秒読みの数", 880, 640, 1040, 760), "resp/r000": ("ロール名", 730, 440, 900, 485),
    "resp/r600_red": ("案内「ストアで出撃の準備ができます」", 770, 895, 1150, 950), "resp/r500_red": ("倒された時の札", 700, 185, 1220, 240), "resp/r074_red": ("下段「リスポーンします」", 760, 830, 1160, 900), "resp/r000_red": ("秒読みの数", 880, 640, 1040, 760),
}
NEG_PX = 2
# 🔴 PKG1（Ric 2026-12-18・docs/78 §5z-53・REPORT_pkg1.md §10）: 撮る口 17 が時間を止めた瞬間に、機体の浮きの上下の揺れの時計をそろえる値（秒・xgear.CCShotBobT）。
#    揺れの時計は機体の最初のフレームから進む・止める瞬間は試合の時計 = 起動の速さで位相がずれて、機体が違う高さに写った（開発の版の遅いラン・製品の版）。
#    値 = 開発の版のいつものランで測った「止めた瞬間の時計」（= 登録済みの基準の枚の位相）。None = そろえない（前と同じ）。--bob <秒> で上書き（測る時は --bob -1）
#    測った値（2026-12-18・build_k3・1 本のランで 0.01 秒きざみに振って基準の枚と比べた = C:/xgear_tools/pkg1/rg3_bobscan*）: 昼の基準 = 4.17 秒（揺れの頂点・全画面の差 861 画素）・
#    夜の基準 = 4.094 秒（0.001 秒きざみ・3736 画素）・リスポーンの基準 = 4.05〜4.29 秒のどこでも差 0（機体が暗い画面の下）= 昼と同じ値
BOB_T = {"day": 4.17, "night": 4.094, "resp": 4.17}
BOB_OVERRIDE = []
# 🔴 HUD4i（Ric 2026-12-18・docs/78 §5z-55・REPORT_hud4i.md §1）: 撮る口 17 が時間を止めた瞬間の「試合開始の合図（印 + 広がる輪）の歳」をそろえる値（秒・xgear.CCShotBannerAge）。
#    合図の歳は 1.000 秒 + ランごとのフレームの切れ目のずれ（0〜1 フレーム分）= 輪が 10 ms で 0.83 px 動く（製品の版の昼の 5 場面が 47〜150 画素 ずれた元）。
#    値 = 登録済みの基準の枚の輪の半径から逆算し、1 本のランで値を振って基準の枚と比べて決めた（C:/xgear_tools/hud4i/i1_banscan*）。None = そろえない。--banner <秒> で上書き（-1 = そろえない）
#    測った値（2026-12-18・build_i1・輪の帯〔半径 78〜91・129〜142 px〕で基準の枚と比べた）: 昼 = 1.0196〜1.0222 秒が谷（差 > 8 の画素 2〜8 個）→ 1.0206 / 夜 = 1.0130〜1.0150 秒が谷 → 1.0140 /
#    リスポーン = 輪は画面のぼかしと暗い板の下 = 昼と同じ値。（枚の半径から逆算した値は 約 3 ms 小さく出た = 逆算の偏り）
BANNER_T = {"day": 1.0206, "night": 1.0140, "resp": 1.0206}
BANNER_OVERRIDE = []
# 🔴 HUD4k（Ric 2026-12-19・docs/78 §5z-57・REPORT_hud4k.md §3）: 撮る口 17 が撮るコマの「ずらしの番号」をそろえる値（xgear.CCShotJitter = 輪郭の処理 TSR の番号・xgear.CCShotJitterDF = 距離場の陰の番号）。
#    時間を止めた同じ瞬間でも、TSR は 17 コマ・距離場の陰は 4 コマで一巡する「画素の中のずらし」を持つ = 68 コマで一巡する 68 通りの枚が出る。そのうちの一部で、遠くの縁の細い線が暗い帯になる
#    （昼の場面 = 画面の (928〜1018, 416〜427)・最大 −25 階調・600 画素 = 画素の基準が時々 ❌ になった元）。項目は 4 コマおき = 1 本のランの陰の番号は 1 つ・TSR の番号は項目ごとに 4 ずつ進む。
#    値 = build_k2 で TSR 1〜10 × 陰 0〜3 の 40 通りを 2 本のランで撮り、帯のへこみが無い行（陰 1）の、40 通りの真ん中の枚にいちばん近い組（TSR 3）。None = そろえない（前の作り）。--jitter "K,M" で上書き（-1 = そろえない）
JITTER = (3, 1)
JITTER_OVERRIDE = []
EXTRA = []   # --extra "<命令>" = 足す命令（組の前置きの後ろ・例: xgear.CCH4ArcClose 0 = 直しの前の見えで撮る）
WARM = {"resp": 2}
# 🔴 PKG1（docs/78 §5z-53・REPORT_pkg1.md §11）: 開発の版は、ストアの長押しの輪の満ち（材 M_CC_UI_Radial）を「その試合で初めて出した回」だけ描けない
#    （同じランの 2 回目から描ける・製品の版は 1 回目から描ける）= ストアの場面の前に待ちの項目を置いて、2 回目より後を撮る。組/場面 → 待ちの項目の数
#    🔴 HUD4i（REPORT_hud4i.md §2）: 仕組み = エディタは材の影（シェーダー）を初めて描く時に頼んで裏で作る。開発の版だけ先に揃える直し（xgear.CCH4RadialEnsure 1 = 既定）を入れた
#       = 開発の版も 1 回目から輪が写る（製品の版と輪の四角の中 0 画素差）→ 待ちの項目は要らなくなった（前 = {"day/store": 2}）
WARM_SCENE = {}   # 組 → 場面ごとの待ちの項目の数（名前 w<k>_<場面>・登録しない）
PENDING = []


def exec_line(group, neg=False):
    pre, items = GROUPS[group]
    it = []
    for n, kv in items:
        k2 = kv.replace(",", "+")
        if neg:
            _nm, x0, y0, x1, y1 = NEG["%s/%s" % (group, n)]
            k2 = (k2 + "+" if k2 else "") + "xgear.CCHudAuditShiftX0=%d+xgear.CCHudAuditShiftY0=%d+xgear.CCHudAuditShiftX1=%d+xgear.CCHudAuditShiftY1=%d+xgear.CCHudAuditShiftPx=%d" % (x0, y0, x1, y1, NEG_PX)
        it += ["w%d_%s@%s" % (w + 1, n, k2) for w in range(WARM.get(group, 0) + WARM_SCENE.get("%s/%s" % (group, n), 0))]
        it.append("%s@%s" % (n, k2))
    lst = "/".join(it)
    bob = BOB_OVERRIDE[0] if BOB_OVERRIDE else BOB_T.get(group)
    bobs = (", xgear.CCShotBobT %s" % bob) if bob is not None else ""
    ban = BANNER_OVERRIDE[0] if BANNER_OVERRIDE else BANNER_T.get(group)
    if ban is not None and float(ban) >= 0.0:
        bobs += ", xgear.CCShotBannerAge %s" % ban
    jit = JITTER_OVERRIDE[0] if JITTER_OVERRIDE else JITTER
    if jit is not None:
        bobs += ", xgear.CCShotJitter %d, xgear.CCShotJitterDF %d" % (jit[0], jit[1])
    if EXTRA:
        bobs += ", " + ", ".join(EXTRA)
    return "%s%s, xgear.CCShotList %s, xgear.CCShotPair 17" % (pre, bobs, lst)


def shot(d, name):
    p = os.path.join(d, "%s_s_1_start.png" % name)
    return p if os.path.exists(p) else None


def load(p):
    return np.asarray(Image.open(p).convert("RGB")).astype(np.int16)


def changed(a, b):
    return np.abs(a - b).max(axis=2) > DIFF_TH


def compare(a, b, mask=None):
    """変わった画素の塊（≥ 16 画素）の面積の和・最大・数。a, b = (H, W, 3)・mask = 除く所（True）"""
    if a.shape != b.shape:
        return {"sum": -1, "max": -1, "n": -1, "px": -1, "note": "大きさが違う %s / %s" % (a.shape, b.shape)}
    ch = changed(a, b)
    if mask is not None:
        ch &= ~mask
    lab, n = ndimage.label(ch, structure=np.ones((3, 3), bool))
    if n == 0:
        return {"sum": 0, "max": 0, "n": 0, "px": 0}
    sz = ndimage.sum(ch, lab, range(1, n + 1))
    big = sz[sz >= COMP_MIN]
    return {"sum": int(big.sum()), "max": int(big.max()) if big.size else 0, "n": int(big.size), "px": int(ch.sum())}


def tamper(a):
    im = Image.fromarray(a.astype(np.uint8))
    ImageDraw.Draw(im).rectangle([900, 500, 939, 519], fill=(255, 255, 255))
    return np.asarray(im).astype(np.int16)


def git_head():
    try:
        return subprocess.check_output(["git", "-C", REPO, "log", "-1", "--format=%h %s"], encoding="utf-8").strip()[:120]
    except Exception:  # noqa: BLE001
        return "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exec", choices=sorted(GROUPS), help="撮る口 17 の足す命令を出す（h4_shot.sh の 3 番目の引数）")
    ap.add_argument("--exec-neg", choices=sorted(GROUPS), help="陰性対照（場面ごとに部品を 1 つ 2 px ずらす）の足す命令を出す")
    ap.add_argument("--expect-bad", action="store_true", help="--check と一緒に: 測った場面が全部 ❌ なら rc 0（陰性対照）。ずらした証人（[CC-HUD-AUDIT]）も dir の ue.log で数える")
    ap.add_argument("--bob", help="撮る口 17 の揺れの時計をそろえる値（秒）を上書き（-1 = そろえない = 測る時）")
    ap.add_argument("--banner", help="撮る口 17 の合図の歳をそろえる値（秒）を上書き（-1 = そろえない）")
    ap.add_argument("--jitter", help="撮る口 17 のずらしの番号（TSR,陰 = 例 3,1）を上書き（-1 = そろえない = HUD4k の前の作り）")
    ap.add_argument("--extra", action="append", default=[], help="足す命令（例: 'xgear.CCH4ArcClose 0'）")
    ap.add_argument("--register", action="store_true")
    ap.add_argument("--only", help="--register と一緒に: 組/場面 を 1 つだけ登録し直す（例 day/store）。枚と床だけ替える・覆いは前のまま・ほかの場面は触らない。要る物 = --<組> <枚の置き場> --floor-<組> <床の置き場>")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--day")
    ap.add_argument("--night")
    ap.add_argument("--resp")
    ap.add_argument("--mask-day", nargs="+")
    ap.add_argument("--mask-night", nargs="+")
    ap.add_argument("--mask-resp", nargs="+")
    ap.add_argument("--floor-day")
    ap.add_argument("--floor-night")
    ap.add_argument("--floor-resp")
    ap.add_argument("--tamper", action="store_true", help="陰性対照（1 場面に箱を描いた事にする）")
    ap.add_argument("--note", default="", help="登録の時: 撮ったビルドと合格の出どころ（meta の build に書く）")
    a = ap.parse_args()
    if a.bob is not None:
        BOB_OVERRIDE.append(a.bob)
    if a.banner is not None:
        BANNER_OVERRIDE.append(a.banner)
    if a.jitter is not None:
        JITTER_OVERRIDE.append(None if a.jitter.strip() == "-1" else tuple(int(v) for v in a.jitter.split(",")))
    EXTRA.extend(a.extra)
    if a.exec:
        print(exec_line(a.exec))
        return 0
    if a.exec_neg:
        print(exec_line(a.exec_neg, True))
        return 0
    dirs = {"day": a.day, "night": a.night, "resp": a.resp}
    if a.register and a.only:
        # 🔴 HUD4i（Ric 2026-12-18: 確認部屋で長押しの輪を見て合格）: 場面 1 つだけを登録し直す。覆い（世界の揺れを除く範囲）は前のまま = 新しく隠す所を作らない
        g, n = a.only.split("/")
        floors = {"day": a.floor_day, "night": a.floor_night, "resp": a.floor_resp}
        meta = json.load(io.open(META, encoding="utf-8"))
        key = "%s/%s" % (g, n)
        if key not in meta["scenes"] or not dirs.get(g) or not floors.get(g):
            print("🔴 --only %s: 登録済みの場面でない・または --%s / --floor-%s が無い" % (key, g, g))
            return 2
        p, q = shot(dirs[g], n), shot(floors[g], n)
        if not p or not q:
            print("🔴 %s の枚が無い（%s / %s）" % (key, p, q))
            return 1
        sc = meta["scenes"][key]
        M = np.asarray(Image.open(os.path.join(BASE_DIR, sc["mask"])).convert("L")) > 127
        old = load(os.path.join(BASE_DIR, sc["file"]))
        A = load(p)
        d_old = compare(old, A, M)
        f = compare(A, load(q), M)
        ch = changed(old, A) & ~M
        ys, xs = np.nonzero(ch)
        box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if xs.size else []
        shutil.copyfile(p, os.path.join(BASE_DIR, sc["file"]))
        now = datetime.datetime.now().isoformat(timespec="seconds")
        sc["floor"] = f
        sc["reregistered"] = {"at": now, "build": a.note, "git": git_head(), "vs_old": d_old, "vs_old_box": box}
        for pth in (META, META_REPO):
            io.open(pth, "w", encoding="utf-8", newline="\n").write(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
        print("[CC-HUDFREEZE] ✅ 登録し直し %s だけ（覆いは前のまま %.2f %%）｜ 前の基準との差（覆いの外）= 塊の和 %d・最大 %d・変わった画素 %d・箱 %s ｜ 床 = 塊の和 %d・最大 %d" % (key, sc.get("mask_pct", -1), d_old["sum"], d_old["max"], d_old["px"], box, f["sum"], f["max"]))
        return 0
    if a.register:
        floors = {"day": a.floor_day, "night": a.floor_night, "resp": a.floor_resp}
        masks = {"day": a.mask_day, "night": a.mask_night, "resp": a.mask_resp}
        groups = [g for g in GROUPS if dirs.get(g)]
        if not groups or any(not floors.get(g) or not masks.get(g) for g in groups):
            print("🔴 --register は組ごとに 4 本（--day <1> --mask-day <2> <3> --floor-day <4>）が要る（覆いと床を測らずに登録しない）")
            return 2
        os.makedirs(BASE_DIR, exist_ok=True)
        now = datetime.datetime.now().isoformat(timespec="seconds")
        # 🔴 HUD4h: 渡した組だけを登録し直す（ほかの組の場面は前のまま残す = リスポーンの組を後から足す）。組ごとに登録の時刻とビルドを書く
        meta = json.load(io.open(META, encoding="utf-8")) if os.path.exists(META) else {"scenes": {}, "groups": {}}
        meta.setdefault("group_info", {})
        for g0 in list(meta.get("groups", {})):
            meta["group_info"].setdefault(g0, {"registered": meta.get("registered", "?"), "build": meta.get("build", ""), "git": meta.get("git", "")})
        meta.update({"registered": now, "git": git_head(), "diff_th": DIFF_TH, "comp_min": COMP_MIN, "pending": [{"scene": s, "exec": e, "why": w} for s, e, w in PENDING]})
        bad = 0
        for g in groups:
            meta["groups"][g] = exec_line(g)
            meta["group_info"][g] = {"registered": now, "build": a.note, "git": git_head()}
            for k0 in [k for k in meta["scenes"] if k.startswith(g + "/")]:
                del meta["scenes"][k0]
        meta["mask_rule"] = "世界の見える場面 = 組の和（%s 以外）・全画面の UI = 自分の覆い・どれも + %d 画素" % ("・".join(sorted(OWN_MASK)), MASK_GROW)
        for g in groups:
            # 1 巡目 = 場面ごとの揺れ（覆いの元）。🔴 世界の見える場面は組の和を使う（揺れの元 = 自機と床の光は場面に依らず同じ。
            #   暗くする画面〔R のストア〕は差が閾値を越えにくい = 自分の 3 本だけでは揺れの広さを小さく見る = build_hg4 の 1 本目で覆いの 1〜3.6 画素外に塊が出た）
            raw, bad_g = {}, False
            for n, _kv in GROUPS[g][1]:
                p, q = shot(dirs[g], n), shot(floors[g], n)
                ms = [shot(d, n) for d in masks[g]]
                if not p or not q or not all(ms):
                    print("🔴 %s/%s の枚が無い（%s / %s / %s）" % (g, n, p, ms, q))
                    bad += 1
                    bad_g = True
                    continue
                ims = [load(p)] + [load(m) for m in ms]
                R = np.zeros(ims[0].shape[:2], bool)
                for i in range(len(ims)):
                    for j in range(i + 1, len(ims)):
                        R |= changed(ims[i], ims[j])
                raw[n] = (R, len(ims))
            if bad_g:
                continue
            U = np.zeros_like(next(iter(raw.values()))[0])
            for n, (R, _k) in raw.items():
                if n not in OWN_MASK:
                    U |= R
            for n, _kv in GROUPS[g][1]:
                p, q = shot(dirs[g], n), shot(floors[g], n)
                A = load(p)
                ims = [None] * raw[n][1]
                M = ndimage.binary_dilation(raw[n][0] if n in OWN_MASK else U, iterations=MASK_GROW)
                f = compare(A, load(q), M)
                dst = os.path.join(BASE_DIR, "%s_%s.png" % (g, n))
                shutil.copyfile(p, dst)
                Image.fromarray((M * 255).astype(np.uint8)).save(os.path.join(BASE_DIR, "mask_%s_%s.png" % (g, n)))
                ys, xs = np.nonzero(M)
                box = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if xs.size else []
                meta["scenes"]["%s/%s" % (g, n)] = {"file": os.path.basename(dst), "mask": "mask_%s_%s.png" % (g, n), "mask_pct": round(100.0 * M.mean(), 3), "mask_box": box, "floor": f}
                print("登録 %s/%s ｜ 覆い（%s・%d 本のどの 2 本の差も + %d 画素）= %.2f %%（箱 %s）｜ 床（1・4 本目・覆いの外）= 塊の和 %d・最大 %d・数 %d（変わった画素 %d）"
                      % (g, n, "自分" if n in OWN_MASK else "組の和", len(ims), MASK_GROW, 100.0 * M.mean(), box, f["sum"], f["max"], f["n"], f["px"]))
        if bad:
            print("🔴 登録しなかった（枚が足りない %d）" % bad)
            return 1
        for p in (META, META_REPO):
            io.open(p, "w", encoding="utf-8", newline="\n").write(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
        print("[CC-HUDFREEZE] ✅ 登録 組 %s → 今 全部で %d 場面 → %s（数と一覧 = %s）・保留 %s" % ("・".join(groups), len(meta["scenes"]), BASE_DIR, os.path.relpath(META_REPO, REPO), ", ".join(s for s, _e, _w in PENDING) or "無し"))
        return 0
    if a.check:
        if not os.path.exists(META):
            print("🔴 基準が無い（--register の前）")
            return 2
        meta = json.load(io.open(META, encoding="utf-8"))
        ok, rows, n_meas, n_skip, n_bad = True, [], 0, 0, 0
        for key, s in meta["scenes"].items():
            g, n = key.split("/")
            if not dirs.get(g):
                rows.append("  —  %s = 組 %s の dir を渡していない（未測定）" % (key, g))
                n_skip += 1
                continue
            n_meas += 1
            p = shot(dirs[g], n)
            if not p:
                rows.append("  ❌ %s = 枚が無い" % key)
                ok = False
                continue
            cur = load(p)
            if a.tamper and key == "day/hud_blue":
                cur = tamper(cur)
            M = np.asarray(Image.open(os.path.join(BASE_DIR, s["mask"])).convert("L")) > 127 if s.get("mask") else None
            r = compare(load(os.path.join(BASE_DIR, s["file"])), cur, M)
            fl = s["floor"]
            lim_sum, lim_max = max(64, fl["sum"] * 2 + 32), max(32, fl["max"] * 2 + 16)
            good = r["sum"] >= 0 and r["sum"] <= lim_sum and r["max"] <= lim_max
            ok &= good
            n_bad += 0 if good else 1
            rows.append("  %s %s = 塊の和 %d（許容 %d）・最大 %d（許容 %d）・数 %d ｜ 床 %d / %d" % ("✅" if good else "❌", key, r["sum"], lim_sum, r["max"], lim_max, r["n"], fl["sum"], fl["max"]))
        gi = meta.get("group_info", {})
        print("[CC-HUDFREEZE] 基準 = %s%s" % (" ｜ ".join("%s: %s（%s）" % (g, gi[g]["registered"], gi[g]["build"][:60]) for g in gi) if gi else "%s（%s）" % (meta["registered"], meta.get("build") or meta["git"]), "・🔴 陰性対照（day/hud_blue に箱）" if a.tamper else ""))
        print("\n".join(rows))
        # 🔴 HUD4h: 測った数と未測定の数を分けて出す（渡していない組を ✅ に数えない）
        print("[CC-HUDFREEZE] %s ｜ 測った %d 場面・未測定 %d 場面（登録 %d）" % ("✅ 基準どおり" if (ok and n_meas > 0) else ("❌ 基準から外れた" if not ok else "🔴 何も測っていない"), n_meas, n_skip, len(meta["scenes"])))
        if a.expect_bad:
            # 陰性対照: 測った場面が全部 ❌・ずらした証人の行が組ごとに場面の数だけ在る
            wit, miss = {}, []
            for g in dirs:
                lg = os.path.join(dirs[g], "ue.log") if dirs.get(g) else ""
                if lg and os.path.exists(lg):
                    ls = [l for l in io.open(lg, encoding="utf-8", errors="replace") if "[CC-HUD-AUDIT] ずらした" in l]
                    wit[g] = len(ls)
                    for key, (nm, x0, y0, x1, y1) in NEG.items():
                        if key.startswith(g + "/") and key in meta["scenes"] and not any("（四角 %d, %d 〜 %d, %d" % (x0, y0, x1, y1) in l for l in ls):
                            miss.append("%s（%s）" % (key, nm))
            if miss:
                print("[CC-HUDFREEZE] 🔴 空振り = ずらした証人の行が無い場面（四角に部品がまるごと入っていない）: %s" % "・".join(miss))
                n_bad = -1
            print("[CC-HUDFREEZE] 陰性対照（部品を 1 つ %d px ずらす）: ❌ %d / 測った %d 場面 ｜ ずらした証人の行（組ごと）%s → %s" % (NEG_PX, n_bad, n_meas, wit, "✅ 全部の場面で ❌（覆いは HUD の変化を隠していない）" if (n_bad == n_meas and n_meas > 0) else "🔴 ❌ にならない場面がある"))
            return 0 if (n_bad == n_meas and n_meas > 0) else 1
        return 0 if (ok and n_meas > 0) else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
