#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_vis_check.py — 🔴 見えの三検査（docs/65 §3.3）の常設ゲート（v114）。

  V-1 ポップ検出器が**生きている**   陽性（遷移なし → ポップ）と陰性（遷移あり → ポップでない）が
                                     **同じ要素**で切り替わること
  V-2 静止検出器が**生きている**     陽性（定数で描く要素 → 静止）と陰性（イージングする要素 → 非静止）
  V-3 反応検出器が**生きている**     陽性（B → ストアが出る）と陰性（無関係な静止要素 → 無反応）
  V-4 棚卸しが**空振りでない**       要素数・総フレームが下限を超えていること

🔴 **本ツールは「検出器が働いているか」を見る。**
   「ポップが何件あるか」は**合否ではなく台帳**（docs/65 §3.4 = 一度に直さない）。
   検出器が死んでいれば件数 0 も意味を持たないので、**まず検出器の健全性を証明する**。

🔴 分母を必ず併記する（C-44）。下限に満たなければ ✅ を出さない。

使い方:
  py -3 tools/xgear_vis_check.py <対照0のログ> <対照1のログ>
  （対照 = `xgear.VisProbeCtl 0 / 1`。両方が要る = 片側だけでは検出器を証明できない）
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MIN_ELEMS = 10        # 棚卸しの要素数の下限（これ未満は「測れていない」）
MIN_FRAMES = 1500     # 総フレームの下限（≒ 実 RHI で 25s 以上）

ROW = re.compile(
    r"\[VIS-INV\] (\S+)\s+生存 \*\*(\d+)\*\* 回（判定可 \*\*(\d+)\*\*）/ フレーム (\d+) ｜ "
    r"\*\*ポップ (\d+)\*\*\(うち試合中 \*\*(\d+)\*\*\) / 遷移あり (\d+) ｜ \*\*静止 (\d+)\*\* ｜ "
    r"動いたフレーム率 \*\*([\d\.]+)\*\*（最良 ([\d\.]+)）｜ "
    r"変化 最大 dA ([\d\.]+) dS ([\d\.]+) dPos ([\d\.]+)px dC (\d+) ｜ 遮蔽 (\d+)")
SUM = re.compile(
    r"\[VIS-SUM\] ポップ \*\*(\d+) / 分母 (\d+)\*\*（うち\*\*試合中の出現\*\* \*\*(\d+)\*\*）｜ "
    r"静止 \*\*(\d+) / 分母 (\d+)\*\* ｜ 反応 \*\*(\d+) / 分母 (\d+)\*\* ｜ "
    r"遮蔽された要素 \*\*(\d+) / (\d+)\*\* ｜ 対照=(\d+)")
HEAD = re.compile(r"\[VIS-INV\] ===== 見えの棚卸し.*?要素 \*\*(\d+)\*\* 件 / 総フレーム \*\*(\d+)\*\* "
                  r"｜ 対照=(\d+)")
REACT_OK = re.compile(r"\[VIS-REACT\] \*\*応えた\*\* 入力 (\S+) → 要素 \*\*(\S+)\*\* が \*\*(\d+) フレーム後")
REACT_NG = re.compile(r"\[VIS-REACT\] 🔴 \*\*無反応\*\* 入力 (\S+) → 要素 \*\*(\S+)\*\*")


# 🔴 v124 / docs/56 §4: **名前で引く**経路。従来の「文を正規表現で読む」は残す
#   （一度に全部を移すと、移行自体が新しい欠陥の源になる = §4.3）。
#   P 群（v123 で列番号を取り違えた箇所）だけを先に移す。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from xgear_data import read as xgdata_read
except ImportError:
    xgdata_read = None


def load_data(path):
    """[XGDATA] vis.inv を key -> dict で返す（位置に依存しない）。"""
    if xgdata_read is None:
        return {}
    return {r["key"]: r for r in xgdata_read(path, "vis.inv") if "key" in r}


def load(path):
    try:
        T = io.open(path, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print("⚠ 読めないログ: %s (%s)" % (path, e))
        return None
    h = HEAD.search(T)
    if not h:
        return None
    rows = {m[0]: m for m in ROW.findall(T)}
    s = SUM.search(T)
    return {
        "path": path, "elems": int(h.group(1)), "frames": int(h.group(2)),
        "ctl": int(h.group(3)), "rows": rows,
        "sum": s.groups() if s else None,
        "react_ok": REACT_OK.findall(T), "react_ng": REACT_NG.findall(T),
        "data": load_data(path),
    }


checks = []


def add(name, ok, detail, judged=True):
    checks.append((name, ok, detail, judged))


runs = [r for r in (load(p) for p in sys.argv[1:]) if r]
by_ctl = {}
for r in runs:
    by_ctl.setdefault(r["ctl"], []).append(r)
# 🔴 v115: V-c の是正で**既定にフェードが入った**ので、対照の役割が反転した。
#   対照 0（製品そのまま）= 遷移**あり** → ポップ 0 が期待（陰性）
#   対照 2（フェードを切る）= 遷移**なし** → ポップ 1 以上が期待（陽性）
A = by_ctl.get(0, [None])[-1]    # 製品そのまま（= フェードあり）
B = by_ctl.get(2, [None])[-1]    # 対照（フェードを切る）

# ── V-4 棚卸しが空振りでない（先に見る = 分母の確認）────────────────
if A:
    ok4 = A["elems"] >= MIN_ELEMS and A["frames"] >= MIN_FRAMES
    add("V-4 棚卸しが空振りでない", ok4,
        "要素 **%d 件**（下限 %d）/ 総フレーム **%d**（下限 %d）｜ ログ %s"
        % (A["elems"], MIN_ELEMS, A["frames"], MIN_FRAMES, os.path.basename(A["path"])))
else:
    add("V-4 棚卸しが空振りでない", True,
        "⚠ **判定不能** — 対照 0 のランが無い（🔴 `--lookdev` が要る。"
        "`--smoke` は -nullrhi で **DrawHUD が走らない** = 総フレーム 0 になる）", judged=False)

# ── V-1 ポップ検出器（同じ要素で陽性・陰性が切り替わる）────────────────
KEY = "store:root"
if A and B and KEY in A["rows"] and KEY in B["rows"]:
    a, b = A["rows"][KEY], B["rows"][KEY]
    a_pop, a_soft, a_dA = int(a[4]), int(a[6]), float(a[10])
    b_pop, b_soft, b_dA = int(b[4]), int(b[6]), float(b[10])
    # 🔴 v115: 製品はポップ **0**（V-c で是正）/ 対照はポップ **1 以上**（遷移を切った）
    ok1 = (a_pop == 0 and a_soft >= 1) and (b_pop >= 1 and b_soft == 0)
    add("V-1 ポップ検出器", ok1,
        "**同じ要素 %s** ｜ **製品**（対照0 = V-c 是正後 = 0.25s フェード）= ポップ **%d** / "
        "遷移あり %d / dA %.4f → **陰性（ポップでない = 是正できている）** ｜ "
        "**対照2**（フェードを切る）= ポップ **%d** / 遷移あり %d / dA %.4f → **陽性** ｜ "
        "分母 = 判定できた生存 %s/%s 回"
        % (KEY, a_pop, a_soft, a_dA, b_pop, b_soft, b_dA, a[2], b[2]))
else:
    add("V-1 ポップ検出器", True,
        "⚠ **判定不能** — 対照 0 と **2** の**両方**で `%s` の行が要る"
        "（`xgear.StoreTest N` でストアを開くこと）" % KEY, judged=False)

# ── V-2 静止検出器（定数の要素 = 静止 / イージングする要素 = 非静止）──────
if A:
    pos = A["rows"].get("ctl:allkeys_head")     # 文字列・位置・色がすべて定数
    # 🔴 v195 §1: hud:gauge は撤廃された（docs/70 §5.11）。陰性は**時計**（毎秒変わる）で取る。
    neg_key = "hud:gauge" if "hud:gauge" in A["rows"] else "hud:clock"
    neg = A["rows"].get(neg_key)                # 針が 12/s でイージング / 時計が毎秒変わる
    if pos and neg:
        p_still, p_rate = int(pos[7]), float(pos[8])
        n_still, n_rate, n_dS = int(neg[7]), float(neg[8]), float(neg[11])
        ok2 = (p_still >= 1 and p_rate == 0.0) and (n_still == 0 and n_rate > 0.0)
        add("V-2 静止検出器", ok2,
            "**陽性** ctl:allkeys_head（定数で描く）= 静止 **%d** / 動いたフレーム率 **%.3f** ｜ "
            "**陰性** %s（%s）= 静止 **%d** / 率 **%.3f** / dS %.4f ｜ "
            "分母 = 判定できた生存 %s・%s 回"
            % (p_still, p_rate, neg_key,
               "針が 12/s でイージング" if neg_key == "hud:gauge" else "時計が毎秒変わる",
               n_still, n_rate, n_dS, pos[2], neg[2]))
    else:
        add("V-2 静止検出器", True,
            "⚠ **判定不能** — 陽性(ctl:allkeys_head) と 陰性(hud:gauge か hud:clock) の両方が要る", judged=False)
else:
    add("V-2 静止検出器", True, "⚠ **判定不能** — 対照 0 のランが無い", judged=False)

# ── V-3 反応検出器（応える入力 / 無関係な静止要素）──────────────────
if A:
    ok_hits = [x for x in A["react_ok"]]
    ng_hits = [x for x in A["react_ng"]]
    has_pos = any(e == "store:root" for _, e, _ in ok_hits)
    has_neg = any(e == "ctl:allkeys_head" for _, e in ng_hits)
    lat = [int(f) for _, e, f in ok_hits if e == "store:root"]
    ok3 = has_pos and has_neg
    # 🔴 v123: 入力が **0 件**のランで FAIL にしない。
    #   「対象が無い」と「対象が応えなかった」は別物で、前者は**判定不能**。
    #   v123 の確認部屋ランはストアを開かないので、ここは常に 0 件だった
    #   （docs/56 §3-D の裏返し = 0 件で ❌ も、0 件で ✅ と同じくらい嘘）。
    if not ok_hits and not ng_hits:
        add("V-3 反応検出器", True,
            "⚠ **判定不能** — 入力が **0 件**（ストアを開くランでのみ測れる）", judged=False)
    else:
        add("V-3 反応検出器", ok3,
            "**陽性** B → store:root が **%s フレーム後**に応えた（%d 件）｜ "
            "**陰性** 下段クリック → ctl:allkeys_head（無関係な静止要素）= **無反応 %d 件** ｜ "
            "分母 = 入力 %d 件（応えた %d / 無反応 %d）"
            % (lat[0] if lat else "-", len(lat),
               sum(1 for _, e in ng_hits if e == "ctl:allkeys_head"),
               len(ok_hits) + len(ng_hits), len(ok_hits), len(ng_hits)))
else:
    add("V-3 反応検出器", True, "⚠ **判定不能** — 対照 0 のランが無い", judged=False)

# ── V-4〜V-6 確認部屋のボタン列（v123 / docs/66 §4）────────────────────
#   🔴 ストアと**同じ 3 つの問い**をボタン列にも当てる。
#      ポップ = 入室で 1 フレームで出ていないか / 静止 = 発動中に状態行が動くか /
#      反応 = 触れば見た目が変わるか。
if A and B and "prac:bar" in A.get("data", {}) and "prac:bar" in B.get("data", {}):
    # 🔴 v124 / docs/56 §4: **名前で引く**（列番号で引かない）。
    #   v123 はここで [5]（= うち試合中）を [4]（= ポップ）と取り違え、
    #   実ログに出ていた陽性を FAIL と報告しかけた。列番号は文の体裁に依存する。
    a, b = A["data"]["prac:bar"], B["data"]["prac:bar"]
    a_pop, a_soft = a["pop"], a["soft"]
    b_pop, b_soft = b["pop"], b["soft"]
    ok4 = (a_pop == 0 and a_soft >= 1) and (b_pop >= 1 and b_soft == 0)
    add("P-1 部屋の帯 ポップ", ok4,
        "**製品**(対照0 = 漸増) ポップ **%d** / 遷移あり %d → 陰性 ｜ "
        "**対照2**(遷移を切る) ポップ **%d** / 遷移あり %d → 陽性 ｜ "
        "🔴 陽性で出て陰性で出ない = 検出器が生きている" % (a_pop, a_soft, b_pop, b_soft))
else:
    add("P-1 部屋の帯 ポップ", True,
        "⚠ **判定不能** — 対照 0 と 2 の両方で `prac:bar` の行が要る", judged=False)

if A and "prac:status" in A.get("data", {}):
    still = A["data"]["prac:status"]["still"]
    ok5 = (still == 0)
    add("P-2 状態行 非静止", ok5,
        "発動中の状態行（残り時間・対象）が **静止 %d 回**（0 が条件）"
        " ｜ 🔴 一度も変わらない状態行は**止まった計器**" % still)
else:
    add("P-2 状態行 非静止", True,
        "⚠ **判定不能** — `prac:status` の行が要る（確認部屋のランで測ること）", judged=False)

if A and "prac:cell0" in A.get("data", {}):
    still = A["data"]["prac:cell0"]["still"]
    ok6 = (still == 0)
    add("P-3 ボタン 反応", ok6,
        "ホバーでボタンの見た目が変わる = **静止 %d 回**（0 が条件）"
        " ｜ 🔴 押せるのに触っても変わらないのが最悪（docs/65 §3.2）" % still)
else:
    add("P-3 ボタン 反応", True,
        "⚠ **判定不能** — `prac:cell0` の行が要る", judged=False)

# ── P-4 舵 → 傾き の応答（v125 / docs/66 §5.2）────────────────────────
#   🔴 陽性 = 既定（GearBank 12）で傾きが動く / 陰性 = GearBank 0 で一度も動かない。
#      載せているのは**舵の寄与だけ**なので、薙ぎ払いの傾きは混ざらない。
if A and "gear:bank" in A.get("data", {}):
    a = A["data"]["gear:bank"]
    b = B["data"].get("gear:bank") if (B and B.get("data")) else None
    still_a = a["still"]
    # 🔴 v126: **舵を切っていないラン**では判定しない（分母 0）。
    #   傾きが動かない理由が「欠陥」なのか「入力が無い」なのかは、
    #   舵そのものを見ないと区別できない。
    # 🔴 v131 / docs/67 §1: **旋回の傾きは撤廃された**（既定 0）。
    #   よってこの検査は**向きが逆になる** — 舵を切っても傾かないことが正。
    #   撤廃した機能を「出ているか」で測り続けると、正しい実装が永久に FAIL する。
    steer = A["data"].get("gear:steer")
    if steer is not None and steer["still"] != 0:
        add("P-4 旋回では傾かない", True,
            "⚠ **判定不能** — このランは**舵を一度も切っていない**（gear:steer が静止）。"
            "`xgear.AutoPilot 1` などで走るランで測ること", judged=False)
        ok7 = None
    else:
        ok7 = (still_a != 0)   # 🔴 静止している = 傾いていない = 撤廃できている
    det = ("**製品**(GearBank **0** = 撤廃) 静止 **%d** 回 / 動いたフレーム率 **%.3f**"
           % (still_a, a.get("alivefrac", -1)))
    if b is not None:
        det += " ｜ **陰性**(対照ラン) 静止 %d 回 / 率 %.3f" % (b["still"], b.get("alivefrac", -1))
    if ok7 is not None:
        add("P-4 旋回では傾かない", ok7,
            det + " ｜ 🔴 **静止している**のが条件（docs/67 §1 で撤廃）。"
                  "`xgear.GearBank 12` で v125〜v130 の挙動へ戻せる")
else:
    add("P-4 舵→傾きの応答", True,
        "⚠ **判定不能** — `gear:bank` の行が要る（確認部屋で走るランで測ること）", judged=False)

# ── P-5 被弾 → 揺れ の応答（v131 / docs/67 §2.3）──────────────────────
#   🔴 陽性 = 被弾リグを回したランで揺れが動く / 陰性 = 被弾していないランで**一度も動かない**。
#      後者がそのまま「喰らっていなければ揺れない」の機械版（種別ごとの陰性対照の総和）。
if A and "gear:impact" in A.get("data", {}):
    a = A["data"]["gear:impact"]
    b = B["data"].get("gear:impact") if (B and B.get("data")) else None
    # 🔴 陰性対照の取り方を是正（v131）:
    #   確認部屋では自機がダミーや壁に**自然に当たる**ので、「被弾の無いラン」は作れない。
    #   → 対照は **被弾の合間**に取る。`alivefrac`（動いたフレーム率）が 1.0 未満なら、
    #     **揺れていない時間が確かに在る** = 「喰らっていなければ揺れない」の機械版。
    # 🔴 v132: **一度も喰らっていないラン**では判定しない（分母 0）。
    #   P-4 の gear:steer と同じ型 — 入力が無いことを欠陥と読まない。
    hits = A["data"].get("gear:impactn")
    if hits is not None and hits["still"] != 0:
        add("P-5 被弾→揺れの応答", True,
            "⚠ **判定不能** — このランは**一度も被弾していない**（gear:impactn が静止）。"
            "`xgear.ImpactTest` を回すか、被弾が起きるランで測ること", judged=False)
        ok8 = None
    else:
        af = a.get("alivefrac", -1)
        ok8 = (a["still"] == 0) and (0.0 < af < 0.95)
    af = a.get("alivefrac", -1)
    det = ("**被弾あり** 静止 **%d** 回 / 動いたフレーム率 **%.3f**"
           "（= 残り **%.0f%%** のフレームは揺れていない = 合間の対照）"
           % (a["still"], af, 100.0 * (1.0 - af)))
    if b is not None:
        det += " ｜ 別ラン 率 %.3f" % b.get("alivefrac", -1)
    if ok8 is not None:
        add("P-5 被弾→揺れの応答", ok8,
            det + " ｜ 🔴 条件 = 静止 0（喰らえば揺れる）**かつ** 率 < 0.95（喰らわなければ揺れない）")
else:
    add("P-5 被弾→揺れの応答", True,
        "⚠ **判定不能** — `gear:impact` の行が要る（`xgear.ImpactTest` を回すこと）", judged=False)

# ── P-6 PE が棒立ちでない（v132 / docs/67 §4.3）─────────────────────
#   🔴 陽性 = 既定で動いている / 陰性 = `xgear.MobMotion 0` で**静止と判定される**。
#      「棒立ちを廃す」が効いているかは、静止検出器が落とすかどうかで決まる。
if A and "mob:motion" in A.get("data", {}):
    a = A["data"]["mob:motion"]
    b = B["data"].get("mob:motion") if (B and B.get("data")) else None
    ok9 = (a["still"] == 0)
    det = ("**製品** 静止 **%d** 回 / 動いたフレーム率 **%.3f** → 棒立ちではない"
           % (a["still"], a.get("alivefrac", -1)))
    if b is not None:
        det += " ｜ **陰性**(MobMotion 0) 静止 %d 回 / 率 %.3f" % (b["still"], b.get("alivefrac", -1))
    add("P-6 PE が棒立ちでない", ok9,
        det + " ｜ 🔴 静止 0 が条件（動かなければ棒立ちのまま）")
else:
    add("P-6 PE が棒立ちでない", True,
        "⚠ **判定不能** — `mob:motion` の行が要る（PE が居るランで測ること）", judged=False)

# ── P-7 亜空間の裂け目（v135 / docs/67 §3.2）───────────────────────
if A and "rift:tear" in A.get("data", {}):
    a = A["data"]["rift:tear"]
    b = B["data"].get("rift:tear") if (B and B.get("data")) else None
    pop = a["pop"]
    still = a["still"]
    ok10 = (still == 0) and (pop == 0)
    det = ("**製品** ポップ **%d**（0 が条件 = 1 フレームで全開しない）/ "
           "静止 **%d**（0 が条件 = 開閉と縁のゆらぎで動き続ける）/ 率 %.3f"
           % (pop, still, a.get("alivefrac", -1)))
    if b is not None:
        det += " ｜ **陰性**(RiftLook 0) 静止 %d / 率 %.3f" % (b["still"], b.get("alivefrac", -1))
    add("P-7 亜空間の裂け目", ok10, det)
else:
    add("P-7 亜空間の裂け目", True,
        "⚠ **判定不能** — `rift:tear` の行が要る（王の刻まで走るランで測ること）", judged=False)

# ── 棚卸し（🔴 合否ではない = docs/65 §3.4「一度に直さない」）───────────
print("=" * 104)
print("[VIS-CHK] 見えの三検査（docs/65 §3.3）  ログ %d 本" % len(runs))
print("=" * 104)
n_j = sum(1 for _, _, _, j in checks if j)
n_ok = sum(1 for _, ok, _, j in checks if j and ok)
for name, ok, detail, j in checks:
    print("  [%s] %-20s %s" % (("PASS" if ok else "FAIL") if j else "----", name, detail))

if A:
    rows = sorted(A["rows"].values(), key=lambda r: (-int(r[5]), -int(r[7]), r[0]))
    popm = [r for r in rows if int(r[5]) > 0]
    still = [r for r in rows if int(r[7]) > 0]
    print("-" * 104)
    print("  ── 棚卸し（🔴 **合否ではない**。台帳へ積んで v115 以降で順に処置する）──")
    print("  **試合中にポップした要素 %d / %d**:" % (len(popm), len(rows)))
    for r in popm:
        print("     %-22s 試合中の出現 %s 回 / 生存 %s 回 / dA %s"
              % (r[0], r[5], r[1], r[10]))
    print("  **一度も変わらなかった要素 %d / %d**:" % (len(still), len(rows)))
    for r in still:
        print("     %-22s 静止 %s 回 / フレーム %s / 動いたフレーム率 %s"
              % (r[0], r[7], r[3], r[8]))
    # 🔴 「変化量の下限」を**実測の分布**として出す（決め打ちしない）
    rates = sorted(set(float(r[8]) for r in rows))
    nz = [x for x in rates if x > 0.0]
    print("  **動いたフレーム率の実測分布**（= 下限を決め打ちせず、ここから読む）:")
    print("     0 のもの %d 件 ｜ 0 超のもの %d 件 → 最小 **%.4f** / 最大 **%.4f**"
          % (len(rows) - sum(1 for r in rows if float(r[8]) > 0),
             sum(1 for r in rows if float(r[8]) > 0),
             nz[0] if nz else -1, nz[-1] if nz else -1))

print("-" * 104)
print("  🔴 **分母 = 判定できた %d 項目 / 全 %d 項目**（判定不能は合否に数えない）"
      % (n_j, len(checks)))
print("  ⚪ 「安っぽいか」は本ツールの対象外 — Ric 実走（docs/65 §3.5 / docs/56 §3-J）")
if n_j == 0:
    print("[VIS-CHK] ⚠ **判定不能**（分母 0）")
    sys.exit(2)
print("[VIS-CHK] %s (%d/%d)" % ("✅ ALL PASS" if n_ok == n_j
                                else "🔴 %d 件 FAIL" % (n_j - n_ok), n_ok, n_j))
print("=" * 104)
sys.exit(0 if n_ok == n_j else 1)
