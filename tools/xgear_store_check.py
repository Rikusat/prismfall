#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_store_check.py — 🔴 ストアの重なり・画像比・増加耐性の常設ゲート（v113 / docs/65 §1.3）。

🔴 本ツールが測るのは「**壊れていないこと**」だけである。
   見やすさ・美しさの合否は Ric 実走にしか出せない（docs/56 §3-J）。

検査（すべて分母つき = C-44）:
  S-1 ストア内の重なり 0        （文字と画像の外形を総当たりで交差判定）
  S-2 常設 HUD との重なり 0     （ストアは全画面だが**最前面ではない**。後から HP/レーダー等が重なる）
  S-3 機体画像が潰れていない    （原画の比 = 描画の比 / 欠落 0）
  S-4 増加耐性                  （🔴 **合成 N=16・N=32** を流して壊れないこと。
                                 実件数 8 での合格は、増えたときの保証にならない）
  S-5 コストが**中身**に紐づく  （[KSCOST] 価格表。同じ中身は段が変わっても同じ定価）

🔴 陰性対照 = `xgear.StoreLapProbe 1`（帯を旧位置へ戻すと S-2 が必ず 1 件以上を報告する）。
   その検出を確認したログを混ぜて渡すと、S-2 に「検出器は生きている」と出る。

使い方:
  py -3 tools/xgear_store_check.py <log1> [log2 ...]
  （省略時は現行ログ 1 本。増加耐性は N=16/32 のランを含むログを渡すこと）
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from xgear_livelog import live_log as _live
except Exception:   # noqa: BLE001
    _live = None

LOGS = sys.argv[1:] or [(_live() if _live else r"C:\UE\XGear5\Saved\Logs\XGear5.log")]
T = ""
for p in LOGS:
    try:
        T += io.open(p, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print("⚠ 読めないログ: %s (%s)" % (p, e))

checks = []


def add(name, ok, detail, judged=True):
    checks.append((name, ok, detail, judged))


# ── 解析 ─────────────────────────────────────────────────────────
lay = re.findall(r"\[STORE-LAYOUT\] 画面 (\d+)x(\d+) ｜ 合成N=(\d+) ｜ 要素 \*\*(\d+)\*\* 件"
                 r" ｜ 分母 \*\*(\d+)\*\* 対 ｜ 重なり \*\*(\d+)\*\* 件(.*)", T)
hud = re.findall(r"\[STORE-HUDLAP\] 常設 HUD \*\*(\d+)\*\* ブロック ｜ 分母 \*\*(\d+)\*\* 対"
                 r" ｜ 重なり \*\*(\d+)\*\* 件 ｜ 陰性対照=(\d+)(.*)", T)
grid = re.findall(r"\[STORE-GRID\] 上段 N=(\d+) → (\d+)列x(\d+)行 (\d+)ページ.*?"
                  r"下段 N=(\d+) → (\d+)列x(\d+)行 (\d+)ページ.*?"
                  r"機体 N=(\d+) → (\d+)列x(\d+)行 (\d+)ページ", T)
# 🔴 v116: ログに「原寸不明」列を足したとき、**この正規表現を直し忘れて**
#   S-3 が「[STORE-PORTRAIT] が 0 行」= **判定不能**に落ちた（合格でも不合格でもなくなった）。
#   → 末尾を緩く取り、原寸不明は**任意の追加列**として読む。
por = re.findall(r"\[STORE-PORTRAIT\] 描いた枠 \*\*(\d+)\*\* 件（実画像 \*\*(\d+)\*\* /"
                 r" 欠落 \*\*(\d+)\*\*(?: / 🔴 原寸不明 \*\*(\d+)\*\*)?）"
                 r"\s*｜\s*比の誤差 最大 \*\*([\d\.]+)\*\*", T)
# 🔴 v116 追記: 真因は**空白 1 個**だった（C++ 側の書式が `） ｜` → `）｜` に変わっていた）。
#   部分ごとには全部一致するのに全体が一致しない、という形で出る。
#   → 区切りの空白は `\s*` で受ける。**検査が書式の微差で「判定不能」へ落ちない**ようにする。
cost = re.findall(r"\[KSCOST\] (.+?) 段(\d+) ｜ 中身 \*\*(.+?)\*\*（種別 (\d+)）"
                  r"｜ 定価 \*\*([\d\.]+)pt\*\* ｜ 実効 \*\*([\d\.]+)pt\*\*.*?陰性対照=(\d+)", T)
probe_on = any(c[6] != "0" for c in cost)

# ── S-1 ストア内の重なり ──────────────────────────────────────────
if lay:
    tot_pairs = sum(int(x[4]) for x in lay)
    tot_hits = sum(int(x[5]) for x in lay)
    worst = next((x[6].strip() for x in lay if int(x[5]) > 0), "")
    add("S-1 ストア内の重なり", tot_hits == 0,
        "標本 **%d** 行 / 要素 %s 件 / **分母 %d 対** → 重なり **%d** 件%s"
        % (len(lay), "〜".join(sorted({x[3] for x in lay}, key=int)), tot_pairs, tot_hits,
           ("  例: " + worst) if worst else ""))
else:
    add("S-1 ストア内の重なり", True, "⚠ **判定不能** — [STORE-LAYOUT] が 0 行"
        "（ストアを開いていない = `xgear.StoreTest N` を渡すこと）", judged=False)

# ── S-2 常設 HUD との重なり ───────────────────────────────────────
if hud:
    # 🔴 **標本を分けて数える**（docs/56 §3-C = 種別の合算をしない）。
    #   通常の標本は 0 件でなければならない。陰性対照の標本は 1 件以上出なければならない
    #   （出なければ「重なり 0」は検出器の故障と区別がつかない）。
    norm = [x for x in hud if x[3] == "0"]
    ctrl = [x for x in hud if x[3] != "0"]
    hp = sum(int(x[1]) for x in norm)
    hh = sum(int(x[2]) for x in norm)
    hworst = next((x[4].strip() for x in norm if int(x[2]) > 0), "")
    ctrl_hit = sum(1 for x in ctrl if int(x[2]) > 0)
    if not norm:
        add("S-2 常設 HUD との重なり", True,
            "⚠ **判定不能** — 通常の標本が 0 行（陰性対照のランしか無い）", judged=False)
    else:
        add("S-2 常設 HUD との重なり", hh == 0,
            "通常 **%d** 行 / ブロック %s / **分母 %d 対** → 重なり **%d** 件%s"
            " ｜ 陰性対照 %d 行中 **%d 行で検出**%s"
            % (len(norm), "〜".join(sorted({x[0] for x in norm}, key=int)), hp, hh,
               ("  例: " + hworst) if hworst else "", len(ctrl), ctrl_hit,
               "（検出器は生きている ✅）" if ctrl_hit else
               ("（🔴 **対照が発火していない** = 検出器を疑う）" if ctrl else
                "（⚪ 対照ラン無し — `xgear.StoreLapProbe 1` で確認できる）")))
else:
    add("S-2 常設 HUD との重なり", True, "⚠ **判定不能** — [STORE-HUDLAP] が 0 行", judged=False)

# ── S-3 画像のアスペクト比 ────────────────────────────────────────
if por:
    frames = sum(int(x[0]) for x in por)
    real = sum(int(x[1]) for x in por)
    miss = sum(int(x[2]) for x in por)
    nosize = sum(int(x[3] or 0) for x in por)
    arerr = max(float(x[4]) for x in por)
    # 🔴 v116: **原寸不明が 1 件でもあれば ✅ を出さない。**
    #   原寸が取れないとき既定値 1 で埋めると比 1.000 になり、
    #   「原寸の比 == 描画の比」が**構造的に必ず成立**して合格してしまう（docs/56 §3-X）。
    # 🔴 v117 §3-Y の自己適用: **この 0.0000 は何を証明しているのか。**
    #   描画寸法 DW/DH は原寸比 AR から計算している。したがって
    #   「DW/DH == AR」は**アスペクト保持の経路を通っている限り恒等式**であり、
    #   0.0000 は実装の精度ではない。**ここは誇張してはいけない。**
    #   🔴 では何を守っているか = **枠いっぱいに伸ばす実装へ戻ったときに鳴る**こと。
    #     その場合 DW/DH は枠の比になり、AR と食い違って誤差が出る。
    #   🔴 そして v116 の真因（AR 自体が既定値 1.000 に化ける）は
    #     **原寸不明の件数**でしか捕まえられない。だから nosize == 0 を条件に入れてある。
    add("S-3 画像が潰れていない", miss == 0 and nosize == 0 and arerr < 0.01,
        "**分母 %d 枠**（実画像 %d / 欠落 **%d** / 🔴 原寸不明 **%d**）→ "
        "原画と描画の比の差 最大 **%.4f**"
        "（⚠ **保持経路を通る限り 0 は恒等式**。実質は『枠いっぱいに伸ばす実装へ戻っていない』"
        "＋『原寸不明 0』の 2 点を見ている = docs/56 §3-Y）"
        % (frames, real, miss, nosize, arerr))
else:
    add("S-3 画像が潰れていない", True, "⚠ **判定不能** — [STORE-PORTRAIT] が 0 行", judged=False)

# ── S-4 増加耐性（🔴 合成データで測る）───────────────────────────
WANT = {16, 32}
seen = {int(x[2]) for x in lay}
got = WANT & seen
if grid and got == WANT:
    # 合成ランで重なりが出ていないこと + ページが実際に増えていること
    bad = [x for x in lay if int(x[2]) in WANT and int(x[5]) > 0]
    paged = [g for g in grid if int(g[3]) > 1 or int(g[7]) > 1 or int(g[11]) > 1]
    shape = "; ".join("N=%s → 上段%s列x%s行/%sP・下段%s列x%s行/%sP・機体%s列x%s行/%sP"
                      % (g[0], g[1], g[2], g[3], g[5], g[6], g[7], g[9], g[10], g[11])
                      for g in sorted({tuple(g) for g in grid}, key=lambda g: int(g[0])))
    add("S-4 増加耐性（合成 16/32）", not bad and bool(paged),
        "**分母 = 流した件数 %s**（要求 16・32）/ 合成ランの重なり **%d** 件 /"
        " ページが増えた標本 **%d** 件 ｜ %s"
        % (sorted(seen), sum(int(x[5]) for x in bad), len(paged), shape))
else:
    add("S-4 増加耐性（合成 16/32）", True,
        "⚠ **判定不能** — 流した件数 %s（**16 と 32 の両方が要る**。"
        "`--exec-extra \"xgear.StoreTest 6, xgear.StoreSynthN 16\"` 等で別ランを足すこと）"
        % sorted(seen), judged=False)

# ── S-5 コストが中身に紐づく ─────────────────────────────────────
if cost:
    # 🔴 価格表は**陰性対照の状態ごとに別の表**。混ぜると「同じ中身に 2 つの定価」に見える
    #   （v113 で実際に踏んだ。実装ではなく**検査の欠陥**だった = v100/v101 と同型）。
    #   🔴 ただし「**段を移動したか**」は中身だけで見る。対照の状態は段とは無関係であり、
    #   ここまで (対照,中身) で割ると**移動が見えなくなる**（v113 で踏んだ 2 つ目の検査欠陥）。
    bykind = {}
    tiers_of = {}
    for why, ti, kind, kid, base, eff, pr in cost:
        bykind.setdefault((pr, kind), set()).add(float(base))
        tiers_of.setdefault(kind, set()).add(int(ti))
    uniq = all(len(v) == 1 for v in bykind.values())
    moved = [k for k, v in tiers_of.items() if len(v) > 1]       # 段をまたいだ中身
    distinct = len({next(iter(v)) for v in bykind.values()})
    # 🔴 空振りの合格を作らない: 全部同額 かつ 段の移動なし では**区別がつかない**
    if not moved and distinct < 2:
        add("S-5 コストは中身に紐づく", True,
            "⚠ **判定不能** — 価格表 %d 行 / 中身 %d 種はすべて同額（%.0fpt）で、"
            "段の移動も観測なし → 「段に紐づく」旧実装と**区別がつかない**。"
            "`xgear.KsCostProbe 1` + `xgear.StoreSwap 17` を流すこと"
            % (len(cost), len(bykind), next(iter(next(iter(bykind.values()))))), judged=False)
    else:
        add("S-5 コストは中身に紐づく", uniq and bool(moved),
            "**分母 %d 行 / (対照,中身) %d 組**（定価の種類 %d）→ 組ごとに定価が一意 %s /"
            " 🔴 **段をまたいだ中身 %d 件**%s（またいでも定価が変わらない = 中身に紐づく）"
            % (len(cost), len(bykind), distinct, "✅" if uniq else "🔴", len(moved),
               "（%s）" % ", ".join(sorted(set(moved))[:3]) if moved else ""))
else:
    add("S-5 コストは中身に紐づく", True, "⚠ **判定不能** — [KSCOST] が 0 行", judged=False)

# ── 出力 ───────────────────────────────────────────────────────
print("=" * 100)
print("[STORE-CHK] ストア（docs/65 §1.3・§2）  ログ %d 本 = %s"
      % (len(LOGS), ", ".join(os.path.basename(p) for p in LOGS)))
print("=" * 100)
n_j = sum(1 for _, _, _, j in checks if j)
n_ok = sum(1 for _, ok, _, j in checks if j and ok)
for name, ok, detail, j in checks:
    print("  [%s] %-26s %s" % (("PASS" if ok else "FAIL") if j else "----", name, detail))
print("-" * 100)
print("  🔴 **分母 = 判定できた %d 項目 / 全 %d 項目**（判定不能は合否に数えない）"
      % (n_j, len(checks)))
print("  ⚪ 見やすさ・美しさは本ツールの対象外 — Ric 実走（docs/56 §3-J）")
if n_j == 0:
    print("[STORE-CHK] ⚠ **判定不能**（分母 0）")
    sys.exit(2)
print("[STORE-CHK] %s (%d/%d)" % ("✅ ALL PASS" if n_ok == n_j
                                  else "🔴 %d 件 FAIL" % (n_j - n_ok), n_ok, n_j))
print("=" * 100)
sys.exit(0 if n_ok == n_j else 1)
