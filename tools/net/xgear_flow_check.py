#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔴 HUD4 段 D（Ric 2026-12-14・docs/94 §2.18）: ロール選択の段は作戦会議に置き換わった（段の名前 = 作戦会議・口 xgear.CCMeet 0 = 前のロール選択）。
   行の名前と手がかりを「作戦会議」へ（前の名前「ロール選択」も受ける = 口 0 の時）。台本 = 札のクリック + Space（準備完了 = 残り 5 秒）で出撃。
   画面の字の最小の行 = 名札（p228 = 字の下限の外・置いた人とポインターの名前）は数えない（記録の行に名札の数と最小を別に書く）
xgear_flow_check.py — CORE CONQUEST の導線を実キーの経路で 1 巡したか（docs/90 K1 の機械の分のうち bot に依らない所・docs/89 §5・§8）。
   🔴 Ric 2026-11-24（指示 7〜9 = CORE CONQUEST・ハローベイスンだけを配る）: 入口 = CC のタイトル（xgear.CCFront 1）
   起動（ハローベイスン）→ CC のタイトル → 設定（実キー 2 → 照準の感度 + を実クリック → Esc = 保存）→ タイトル → プレイ（実キー Enter）
   → 試合の用意（X 1 回・Z 2 回 = 味方 弱い・相手 強い → Enter）→ ロール選択（実キー 4）→ 秒読み → 試合 → リザルト → 3（実キー）
   → ハローベイスンを読み直して CC のタイトルへ戻る（PRISMFALL のタイトル・モード選択・XGear_F2 を一度も通らない）。各段の行が順に出ているかを数える。

   回し方（= tools/look/beta/board/gate_p3a.sh flow）:
     MSYS_NO_PATHCONV=1 XGEAR_RUN_BY=cc py -3 tools/xgear_ready.py --field cc --map /Game/XGear/Maps/XGear_CCK_HaloB --skip-content --skip-build --skip-pull          --lookdev --kill --shell --lookdev-sec 140 --shots 2 --force-attack 0          --exec-extra "xgear.CCFlowRig 2, xgear.CCFlowRigBot 1, xgear.CCFlowRigSet 1, xgear.CCMatchSec 40, xgear.CCEndgameSec 25"
     cp /c/UE/XGear5/Saved/Logs/XGear5.log C:/xgear_tools/meas/flow.log
     py -3 -X utf8 tools/net/xgear_flow_check.py C:/xgear_tools/meas/flow.log --bot-rig [--shots C:/UE/XGear5/Saved/Screenshots/XGearAuto]
   --old = 前の入口（PRISMFALL のタイトル → モード選択 → 盤面 B・xgear.CCFront 0 + xgear.ShellCCTest 5・既定の F2 から）の段で数える（戻すとき用）。
   陰性対照（道具）: --neg = 段の順を入れ替えた写し（リザルトの行をロール選択の前へ）で ❌ / --neg-bot = bot の側の強さを書き換えた写しで ❌。
   🔴 段は名前で引く（番号で引くと段を足し引きしたときに陰性対照がずれる = 2026-11-24 の棚卸しの指摘）。"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

STEPS = [
    ("起動 = CC のタイトル", r"\[CC-FLOW\] 導線の外 → タイトル（起動（CC の入口））"),
    ("シェルは MATCH（PRISMFALL のタイトルを出さない）", r"\[SHELL\] Boot → MATCH（CORE CONQUEST のタイトル"),
    # 🔴 2026-11-24（助言 = Ric が次に使う道）: 確認部屋の寄り道 = タイトルで 4 → 部屋 → Esc → CC のタイトル（PRISMFALL のステージ選択・TITLE を出さない）
    ("タイトルで 4（確認部屋）を実キー", r"\[CC-FLOW-RIG\] タイトル で 4（確認部屋）"),
    ("確認部屋へ（ハローベイスンを確認部屋の鍵で読み直す）", r"\[CC-FLOW\] タイトルの 確認部屋（開発の版） → レベル再読込（/Game/XGear/Maps/XGear_CCK_HaloB.*→ 到着 = 確認部屋"),
    ("確認部屋に入った", r"\[PRAC-STAGE\] 入室"),
    ("確認部屋で Esc を実キー", r"\[CC-FLOW-RIG\] 確認部屋 で Esc"),
    ("Esc で CC のタイトルへ（今の盤面を読み直す）", r"\[SHELL\] Esc（確認部屋を出る → CC のタイトルへ） → レベル再読込（XGear_CC"),
    ("確認部屋から戻った = CC のタイトル", r"\[CC-FLOW\] 導線の外 → タイトル（起動（CC の入口））"),
    ("台本を続ける", r"\[CC-FLOW-RIG\] 確認部屋から CC のタイトルへ戻った"),
    ("タイトルで 2（設定）を実キー", r"\[CC-FLOW-RIG\] タイトル で 2（設定）"),
    ("タイトル → 設定", r"\[CC-FLOW\] タイトル → 設定"),
    ("設定で 照準の感度 + を実クリック", r"\[CC-FLOW\] クリック .*設定の 照準の感度 \+"),
    ("設定の値が変わった", r"\[CC-FLOW\] 設定: 照準の感度 "),
    ("設定を出た = 保存", r"\[CC-FLOW\] 設定を出た = 保存した"),
    ("設定 → タイトル", r"\[CC-FLOW\] 設定 → タイトル"),
    ("タイトルで Enter（プレイ）を実キー", r"\[CC-FLOW-RIG\] タイトル で Enter（プレイ）"),
    ("タイトル → 試合の用意", r"\[CC-FLOW\] タイトル → 試合の用意"),
    ("試合の用意で Enter（次へ）を実キー", r"\[CC-FLOW-RIG\] 試合の用意 で Enter"),
    ("試合の用意 → 作戦会議", r"\[CC-FLOW\] 試合の用意 → (?:作戦会議|ロール選択)"),
    ("作戦会議で実キー（札のクリック・Space）", r"\[CC-FLOW-RIG\] (?:作戦会議|ロール選択) で "),
    ("作戦会議 → 試合（出撃）", r"\[CC-FLOW\] (?:作戦会議|ロール選択) → 試合"),
    ("試合が終わった → リザルト", r"\[CC-FLOW\] 試合 → リザルト"),
    ("リザルトで実キー（タイトルへ）", r"\[CC-FLOW-RIG\] リザルト で 3"),
    ("ハローベイスンを読み直す（XGear_F2 へ行かない）", r"\[CC-FLOW\] リザルトの タイトルへ → レベル再読込（/Game/XGear/Maps/XGear_CCK_HaloB"),
    ("戻った = CC のタイトル", r"\[CC-FLOW\] 導線の外 → タイトル（起動（CC の入口））"),
    ("台本は 1 巡で終わり", r"\[CC-FLOW-RIG\] タイトルへ戻った = 台本は 1 巡で終わり"),
]
OLD_STEPS = [
    ("タイトル（起動）", r"\[SHELL\] Boot → TITLE"),
    ("TITLE の START を実クリック", r"\[SHELL-RIG\] 段 6: TITLE の START"),
    ("モード選択へ", r"\[SHELL\] TITLE → MODE_SELECT"),
    ("CORE CONQUEST のカードを実クリック", r"\[SHELL-RIG\] 段 6: MODE_SELECT の CORE CONQUEST"),
    ("盤面 B を CC の GameMode で読む", r"\[SHELL\] CORE CONQUEST の試合へ"),
    ("着いた = 作戦会議", r"\[CC-FLOW\] 導線の外 → (?:作戦会議|ロール選択)"),
    ("シェルは MATCH（CC の画面）", r"\[SHELL\] Boot → MATCH（CORE CONQUEST"),
    ("作戦会議で実キー（札のクリック・Space）", r"\[CC-FLOW-RIG\] (?:作戦会議|ロール選択) で "),
    ("作戦会議 → 試合（出撃）", r"\[CC-FLOW\] (?:作戦会議|ロール選択) → 試合"),
    ("試合が終わった → リザルト", r"\[CC-FLOW\] 試合 → リザルト"),
    ("リザルトで実キー（タイトルへ）", r"\[CC-FLOW-RIG\] リザルト で 3"),
    ("正典のマップへ読み直し", r"\[SHELL\] リザルトの タイトルへ → レベル再読込（/Game/XGear/Maps/XGear_F2）"),
    ("タイトルへ戻った", r"\[SHELL\] Boot → TITLE"),
]
RE_ROLE = re.compile(r"\[CC-FLOW\] ロール = (\S+) ｜ 譲った味方の bot = (.*?) ｜ 自分のチームのロールの重なり (\d+)")
# docs/93 P0-3: bot の強さ = ロール選択の画面の選び（導線の行）と、bot の側の行（証人）
RE_BOTSEL = re.compile(r"\[CC-FLOW\] bot の強さ = 味方 (\d)・相手 (\d)（[^）]*画面）→ チーム A (\d) / B (\d)（手元のチーム (\d)")   # 画面 = 試合の用意（CC の入口）/ ロール選択（前の入口）
RE_BOTBEG = re.compile(r"\[CC-BOT\] 始め: .*?・強さ A (\d) / B (\d)・")
RE_BOTPICK = re.compile(r"\[CC-FLOW\] bot の強さを選んだ: 味方 (\d)（.*?）・相手 (\d)（")


def bot_rows(lines, rig):
    """bot の強さの行。返り = [(ok, 名前, 中身)]。証人は bot を回す役の「始め」の行（画面の行だけで ✅ にしない）"""
    out = []
    ks = [(i, RE_BOTSEL.search(l)) for i, l in enumerate(lines)]
    ks = [(i, m) for i, m in ks if m]
    if not ks:
        return [(False, "bot の強さ: 画面の選び（試合の用意 / 前の入口はロール選択）が bot の側の行と合う", "導線の行が無い")]
    i0, m = ks[0]
    ally, foe, la, lb, team = (int(x) for x in m.groups())
    kb = next((RE_BOTBEG.search(l) for l in lines[i0:] if RE_BOTBEG.search(l)), None)
    want = (ally, foe) if team == 0 else (foe, ally)
    ok = kb is not None and (int(kb.group(1)), int(kb.group(2))) == want
    out.append((ok, "bot の強さ: 画面の選び（試合の用意 / 前の入口はロール選択）が bot の側の行と合う",
                "画面 味方 %d・相手 %d（手元のチーム %d）→ bot の側 A %s / B %s" % (ally, foe, team, kb.group(1) if kb else "?", kb.group(2) if kb else "?")))
    if rig:
        picks = [RE_BOTPICK.search(l) for l in lines[:i0]]
        picks = [(int(x.group(1)), int(x.group(2))) for x in picks if x]
        ok2 = picks == [(1, 2), (2, 2), (0, 2)] and (ally, foe) == (0, 2) and kb is not None and (int(kb.group(1)), int(kb.group(2))) == want
        out.append((ok2, "台本: X 1 回・Z 2 回の実キーで 味方 弱い・相手 強い を選び、bot がその強さで始まった", "選んだ順 %s → bot の側 A %s / B %s" % (picks, kb.group(1) if kb else "?", kb.group(2) if kb else "?")))
    return out


RE_RES = re.compile(r"\[CC-FLOW\] リザルト: 勝ち (-?\d+)（.*?）・点 A (\d+) / B (\d+)・点の推移 (\d+) 点")


ACTIVE = STEPS   # main が --old で前の入口の段へ替える


def walk(lines):
    """段を順に探す。返り = (見つかった段の数, 各段の行番号)"""
    pos, got = 0, []
    for name, pat in ACTIVE:
        rx = re.compile(pat)
        k = next((i for i in range(pos, len(lines)) if rx.search(lines[i])), None)
        if k is None:
            break
        got.append((name, k))
        pos = k + 1
    return got


# 🔴 2026-11-24（助言）: PRISMFALL の画面 = シェルのどの状態からでも TITLE・STAGE_SELECT・MODE_SELECT へ移った行 / XGear_F2 の読み直し / モード選択からの CC（前は再生の道の 2 つだけを見ていた）
PF_RE = r"\[SHELL\] \S+ → (TITLE|STAGE_SELECT|MODE_SELECT)|レベル再読込（(/Game/XGear/Maps/)?XGear_F2|\[SHELL\] CORE CONQUEST の試合へ（モード選択）"
GLASS_CORR_MIN = 0.60
TITLE_BG = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "ui", "core_conquest", "_game", "T_CC_TitleBG.jpg")


def glass_corr(png):
    """タイトルの左のガラスの板の、札の下の帯（字も札も無い所）と、背景の絵の同じ所をぼかした物の明るさの相関。
    🔴 2026-11-24: 板のぼかしが背景の絵でなく起動の直後の世界の 1 コマを写していた（b_front4 まで）= 枚の画素で見る（ログでは分からない）。
    帯の位置 = XGearCCHUDLook.cpp の DrawFrontMenu の比（板 = 左 0.045W・上 0.13H・幅 0.285W・高さ 0.74H / 帯 = 板の上から 0.645H〜0.725H）"""
    try:
        from PIL import Image, ImageFilter
    except Exception:  # noqa: BLE001
        return None
    if not (os.path.exists(png) and os.path.exists(TITLE_BG)):
        return None
    im = Image.open(png).convert("L")
    W, H = im.size
    bg = Image.open(TITLE_BG).convert("L").resize((W, H)).filter(ImageFilter.GaussianBlur(max(2, round(H * 0.009))))
    px0, py0, pw = W * 0.045, H * 0.13, W * 0.285
    box = (int(px0 + W * 0.02), int(py0 + H * 0.645), int(px0 + pw - W * 0.02), int(py0 + H * 0.725))
    a = list(im.crop(box).tobytes())   # L = 1 画素 1 バイト
    b = list(bg.crop(box).tobytes())
    n = len(a)
    if n < 100:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sab = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    saa = sum((x - ma) ** 2 for x in a)
    sbb = sum((y - mb) ** 2 for y in b)
    return sab / ((saa * sbb) ** 0.5) if saa > 0 and sbb > 0 else 0.0


WORLD_LIT_MIN = 20.0


def world_lit(png):
    """確認部屋の枚が黒くないか = 画面の真ん中の帯（上の案内の字と下の棒を外した 35〜75%）の明るさの平均。
    🔴 2026-11-24: タイトルで止めた「世界を描かない」の旗がマップの読み直しをまたいで残り、部屋の世界が真っ黒だった（gate_flow_front7 = 平均 0.1）。
    陽性の目安 = 同じランの試合 162・ロール選択 73。線 20"""
    try:
        from PIL import Image, ImageStat
    except Exception:  # noqa: BLE001
        return None
    if not os.path.exists(png):
        return None
    im = Image.open(png).convert("L")
    W, H = im.size
    return ImageStat.Stat(im.crop((int(W * 0.05), int(H * 0.35), int(W * 0.95), int(H * 0.75)))).mean[0]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    lines = io.open(sys.argv[1], encoding="utf-8", errors="replace").read().splitlines()
    global ACTIVE
    old = "--old" in sys.argv
    ACTIVE = OLD_STEPS if old else STEPS
    by = dict(ACTIVE)
    if "--neg" in sys.argv:
        # 段の順を入れ替えた写し（リザルトの行を、ロール選択へ入る行より前へ動かす）= 順の検査が名指しするか。🔴 段は名前で引く
        bad = list(lines)
        ir = next((i for i, l in enumerate(bad) if re.search(by["試合が終わった → リザルト"], l)), None)
        ia = next((i for i, l in enumerate(bad) if re.search(by["着いた = 作戦会議" if old else "試合の用意 → 作戦会議"], l)), None)
        if ir is None or ia is None:
            print("[FLOW-CHECK] 陰性対照 🔴 元のログに入れ替える行が無い")
            return 1
        row = bad.pop(ir)
        bad.insert(ia, row)
        g = walk(bad)
        ok = len(g) < len(ACTIVE)
        print("[FLOW-CHECK] 陰性対照（リザルトの行をロール選択の前へ）%s 順に見つかった段 %d / %d" % ("✅ 名指しした" if ok else "🔴 見逃した", len(g), len(ACTIVE)))
        return 0 if ok else 1
    if "--neg-bot" in sys.argv:
        # docs/93 P0-3 の陰性対照: bot の側の行の強さを書き換えた写し（画面の選びと違う強さで始まった）= 名指しするか
        bad = [re.sub(r"・強さ A (\d) / B (\d)・", lambda mm: "・強さ A %d / B %d・" % ((int(mm.group(1)) + 1) % 3, int(mm.group(2))), l) if "[CC-BOT] 始め:" in l else l for l in lines]
        rows = bot_rows(bad, "--bot-rig" in sys.argv)
        ok = not all(r[0] for r in rows) and all(r[0] for r in bot_rows(lines, "--bot-rig" in sys.argv))
        print("[FLOW-CHECK] 陰性対照（bot の側の強さを書き換えた写し）%s ｜ %s" % ("✅ 名指しした" if ok else "🔴 見逃した", " / ".join("%s %s" % ("✅" if r[0] else "❌", r[2]) for r in rows)))
        return 0 if ok else 1
    got = walk(lines)
    print("[FLOW-CHECK] %s ｜ %s ｜ 順に見つかった段 %d / %d" % (sys.argv[1], "前の入口（PRISMFALL のタイトルから）" if old else "CC の入口（タイトル → 試合の用意 → ロール選択）", len(got), len(ACTIVE)))
    R = []
    for i, (name, _pat) in enumerate(ACTIVE):
        R.append((i < len(got), "段 %d: %s" % (i + 1, name), ("行 %d" % (got[i][1] + 1)) if i < len(got) else "無い（順の外）"))
    rl = [RE_ROLE.search(l) for l in lines]
    rl = [m for m in rl if m]
    R.append((bool(rl) and all(int(m.group(3)) == 0 for m in rl), "ロールを選んだ時の自分のチームのロールの重なり = 0（被らない）", ", ".join("%s・譲った %s・重なり %s" % (m.group(1), m.group(2), m.group(3)) for m in rl) or "未測定"))
    rs = [RE_RES.search(l) for l in lines]
    rs = [m for m in rs if m]
    R.append((bool(rs) and int(rs[-1].group(4)) >= 2, "リザルトに点の推移（10 秒ごと）≥ 2 点", ("%s 点" % rs[-1].group(4)) if rs else "未測定"))
    R.extend(bot_rows(lines, "--bot-rig" in sys.argv))   # docs/93 P0-3
    if not old:
        # 🔴 Ric 2026-11-24（指示 7・9）: PRISMFALL のタイトル・モード選択・正典のマップ（XGear_F2）を一度も通らない
        pf = [l for l in lines if re.search(PF_RE, l)]
        R.append((len(pf) == 0, "PRISMFALL のタイトル・ステージ選択・モード選択・XGear_F2 を通らない（シェルのどの状態からでも）", ("%d 行" % len(pf)) + ((" ｜ 最初 = " + pf[0].split("LogTemp: ")[-1][:90]) if pf else "")))
        wo = [l for l in lines if "[CC-FLOW] 世界の描画 = 止めた" in l]
        wb = [l for l in lines if "[CC-FLOW] 世界の描画 = 戻した" in l]
        R.append((len(wo) >= 1 and len(wb) >= 1, "入口の画面の間は世界を描かない（止めた → ロール選択で戻した）", "止めた %d・戻した %d 回" % (len(wo), len(wb))))
        ms = [re.search(r"タイトルの間の重さ: frame_ms ([0-9.]+)（(\d+) フレームの平均）・game_ms ([0-9.]+)・render_ms ([0-9.]+)・gpu_ms ([0-9.]+) ｜ 世界の描画 (\S+)", l) for l in lines]
        ms = [m for m in ms if m]
        # 🔴 docs/78 §5z-29 段 2: 試合の外の画面だけ fps の上限（付けたまま試合に入らない事 = 戻した時に効いている値が付ける前の値）
        fon = [re.search(r"\[CC-FLOW\] fps の上限: 付けた (\d+)（試合の外 = \S+・口 xgear\.CCMenuFps (\d+)・前の t\.MaxFPS (\d+)）→ 効いている t\.MaxFPS (\d+)", l) for l in lines]
        fon = [m for m in fon if m]
        fof = [re.search(r"\[CC-FLOW\] fps の上限: 戻した (\d+)（.*）→ 効いている t\.MaxFPS (\d+)", l) for l in lines]
        fof = [m for m in fof if m]
        # 監査 f1 L-f6: 試合へ入った回数（ロール選択 → 試合）= 「試合 へ」戻した回数（1 回でも戻し損ねたら落ちる）
        n_in = len([l for l in lines if re.search(r"\[CC-FLOW\] (?:作戦会議|ロール選択) → 試合（", l)])   # 監査 f1b L-b1: 括弧まで（「試合の用意」へ戻る行を拾わない）
        n_back = len([l for l in lines if re.search(r"\[CC-FLOW\] fps の上限: 戻した \d+（試合 へ", l)])
        fok = bool(fon) and bool(fof) and all(m.group(1) == m.group(4) for m in fon) and all(m.group(1) == m.group(2) for m in fof) and all(m.group(1) == fon[0].group(3) for m in fof) and n_in >= 1 and n_in == n_back
        R.append((fok, "試合の外の画面だけ fps の上限（付けた → 試合へ入る時に前の値へ戻した）", ("付けた %d 回（%s）・戻した %d 回（効いている t.MaxFPS %s）・試合へ入った %d 回 = 試合へ戻した %d 回" % (len(fon), fon[0].group(1), len(fof), fof[0].group(2), n_in, n_back)) if (fon and fof) else "行が無い（付けた %d・戻した %d）" % (len(fon), len(fof))))
        R.append((bool(ms), "タイトルの間の重さ（記録）", ("frame %s ms・game %s・render %s・gpu %s ms・世界の描画 %s" % (ms[0].group(1), ms[0].group(3), ms[0].group(4), ms[0].group(5), ms[0].group(6))) if ms else "未測定"))
        sv = [re.search(r"\[CC-FLOW\] 設定: 照準の感度 (\S+) → (\S+)", l) for l in lines]
        sv = [m for m in sv if m]
        R.append((bool(sv) and sv[0].group(1) != sv[0].group(2), "設定の画面で値が変わった（前 → 後）", ("%s → %s" % (sv[0].group(1), sv[0].group(2))) if sv else "未測定"))
        # 🔴 指示 9: 字は 1080p で 22 px 以上。描く一覧の字の最小（[CC-LOOK]）を画面ごとに読む。🔴 画面が 1 行も無い = ❌（数えていないのに通さない = docs/56 D）
        fm = {}
        for l in lines:
            m = re.search(r"\[CC-LOOK\] (\S+) の画面の字: 最小 em ([0-9.]+) px（画面の高さ (\d+)）= 1080p 換算 ([0-9.]+) px", l)
            if m:
                fm.setdefault(m.group(1), []).append(float(m.group(4)))
        for scr in ("タイトル", "試合の用意", "設定", "作戦会議", "リザルト"):
            v = fm.get(scr, []) or (fm.get("ロール選択", []) if scr == "作戦会議" else [])
            R.append((bool(v) and min(v) >= 22.0, "字の em の最小（%s の画面・1080p 換算 ≥ 22 px）= 下限 LookMinPx の確かめ（作りで保証・下限が下がれば落ちる。字の見た目の高さは枚で測る = REPORT）" % scr, ("%.1f px（%d 回）" % (min(v), len(v))) if v else "未測定（行が無い）"))
    if "--click" in sys.argv:
        # 🔴 段 6 ①: ロール選択とリザルトをクリックで通した（キーでなく）= クリックの行が枠に当たり、その動きで段が進んだ
        cr = [l for l in lines if re.search(r"\[CC-FLOW\] クリック \(", l)]
        R.append((any("カード 4（オペレーター）" in l for l in cr), "クリックでロール（カード 4 = オペレーター）を選んだ", "%d 行" % sum(1 for l in cr if "カード" in l)))
        R.append((any("リザルトの 3" in l for l in cr), "クリックでリザルトの 3（タイトルへ）を選んだ", "%d 行" % sum(1 for l in cr if "リザルトの" in l)))
        R.append((any("カーソルを出した" in l for l in lines), "ロール選択・リザルトの間はカーソルが出た", "%d 行" % sum(1 for l in lines if "カーソルを出した" in l)))
    if "--shots" in sys.argv:
        d = sys.argv[sys.argv.index("--shots") + 1]
        need = ["flow_1_role.png", "flow_2_count.png", "flow_3_match.png", "flow_4_result.png", "flow_5_tab.png"]   # 5 = Tab の得点表（§5k-3）
        if not old:   # 2026-11-24: CC の入口の画面（タイトル・試合の用意・設定・戻ったタイトル）
            need = ["flow_0_title.png", "flow_0p_practice.png", "flow_0b_setup.png", "flow_0c_settings.png"] + need + ["flow_6_title_back.png"]
        have = [n for n in need if os.path.exists(os.path.join(d, n))]
        R.append((len(have) == len(need), "台本の枚（%s・HUD 込み）" % "・".join(n[:-4] for n in need), "%d / %d" % (len(have), len(need))))
        if not old:
            wl = world_lit(os.path.join(d, "flow_0p_practice.png"))
            R.append((wl is not None and wl >= WORLD_LIT_MIN, "確認部屋の世界が描かれている（枚の真ん中の帯の明るさ ≥ %.0f・タイトルで止めた旗が残らない）" % WORLD_LIT_MIN,
                      ("平均 %.1f" % wl) if wl is not None else "未測定（枚が無い）"))
            for n in ("flow_0_title.png", "flow_6_title_back.png"):
                c = glass_corr(os.path.join(d, n))
                R.append((c is not None and c >= GLASS_CORR_MIN, "タイトルのガラスの板が背景の絵をぼかしている（%s・板の下の帯と背景の明るさの相関 ≥ %.2f）" % (n[:-4], GLASS_CORR_MIN),
                          ("相関 %.2f" % c) if c is not None else "未測定（枚か背景の絵が無い）"))
    for ok, name, got_s in R:
        print("  %s %s ｜ %s" % ("✅" if ok else "❌", name, got_s))
    ng = sum(1 for r in R if not r[0])
    print("[FLOW-CHECK] %s %d / %d 行" % ("✅" if ng == 0 else "❌", len(R) - ng, len(R)))
    return 0 if ng == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
