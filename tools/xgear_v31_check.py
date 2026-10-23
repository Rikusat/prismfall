# xgear_v31_check.py — v31「展開の高速化と退屈の殺害」の 8 分無人ラン機械検収（docs/26 §10）
#
# 検収ゲート（タスク5）:
#   ① 時間割の宣言 + 衝突監査 OK（[SESSION]）
#   ② 固定イベントが予定時刻 ±3s で発火（消灯1/扉/弦1/柱/視線/弦2/取り込み/管轄拡大）
#   ③ [EVENT] 予定 → 発火（全件）→ 種別 4/4 → 参加計測（誰も来ない事件の検出）
#   ④ [PRESSURE] サマリ（無圧時間率。目標 = 前半 ≤30%。--a/--b で v30/v31 の A/B 差分）
#   ⑤ オーブ供給の非枯渇（[ORB] 取得が発生し、湧きが尽きていない）
#   ⑥ 停電 合計 3〜4 回 / ⑦ 遊撃 出発≥3・帰還あり・被覆監査 判定 ✅ / ⑧ NaN 0 + [SMOKE] 完走
#
# 使い方:
#   py -3 tools/xgear_v31_check.py                        # 既定ログ（最新ラン）を判定
#   py -3 tools/xgear_v31_check.py <log>                  # 指定ログ
#   py -3 tools/xgear_v31_check.py --a <v30log> --b <v31log>   # 無圧時間率の A/B 差分
#
# 🔴 XGear5_2.log 罠（docs/13 §14）: UE を並行実行するとログが _2 に逃げる。既定は XGear5.log。

import io
import re
import sys

# cp932 コンソールでも ✅/🔴 を落とさない（xgear_log.py と同じ流儀）
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_LOG = r"C:\UE\XGear5\Saved\Logs\XGear5.log"

# 🔴 v133a / docs/56 §4: **時刻はランから読む**（書き写さない）。
#   由来 = この表は **v31 preset の値**（柱 150s）を持ったまま、
#   製品が走る **v43 preset**（柱 110s）を測って FAIL し続けていた。
#   しかも本検査は常用ゲートに入っていなかったので、**誰も見ていなかった**（v132 で発見）。
#   → `[XGDATA] schedule` を優先して読み、無い旧ログでのみ下の表へ落ちる。
#   🔴 これは「時刻表の更新」ではない。**写しを捨てて源を読む**措置なので、
#      docs/67 §3.1 で時間構造が変わっても検査は自動的に追従する。
import os as _o
import sys as _s
_s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
try:
    from xgear_data import read as _xgread
except ImportError:
    _xgread = None


def schedule_from_log(path):
    """ランが名乗った時刻表を返す（無ければ None）。"""
    if _xgread is None:
        return None, None
    recs = _xgread(path, "schedule")
    if not recs:
        return None, None
    d = {r["name"]: r["at"] for r in recs if "name" in r and "at" in r}
    preset = recs[-1].get("preset")
    return (d or None), preset


# ⚠ 下は**旧ログ用の控え**（v31 preset）。新しいランでは使われない。
FIXED_FALLBACK = {
    "消灯1": 60.0,
    "扉出現": 60.0,
    "弦1封鎖": 120.0,
    "柱": 150.0,
    "視線": 180.0,
    "弦2封鎖": 210.0,
    "取り込み": 240.0,
    "管轄拡大": 246.0,
}
FIXED = dict(FIXED_FALLBACK)   # ランから読めたら main() で差し替える
FIRED_XG = {}       # v133: [XGDATA] event から読んだ発火時刻
TOL = 3.0


def read(path):
    return io.open(path, encoding="utf-8", errors="replace").read()


def num(pat, text, cast=float):
    m = re.search(pat, text)
    return cast(m.group(1)) if m else None


def pressure_front(text):
    m = re.search(r"\[PRESSURE\] サマリ（(v3[01][^）]*)）: 無圧時間率 前半\(0-\d+s\) \*\*(\d+)%\*\* / 後半 (\d+)% / 全体 (\d+)%", text)
    if not m:
        return None
    return {"who": m.group(1), "front": int(m.group(2)), "back": int(m.group(3)),
            "all": int(m.group(4))}


def check(log_text):
    ok = []

    def add(name, passed, detail):
        ok.append((name, passed, detail))

    t = log_text

    # ① 時間割 + 衝突監査
    add("timetable", "[SESSION] v31 時間割:" in t, "v31 時間割の宣言行")
    add("collision", "[SESSION] 衝突監査 OK" in t and "衝突監査 NG" not in t,
        "離散事象の最小間隔 ≥5s")

    # ② 固定イベントの実発火時刻（ログの t=NNNs を突合）
    # 柱は開始時刻の専用ログを持たない（5s 周期の状況ログのみ）→ 初出の t を採り許容 +12s
    fires = {
        "消灯1": num(r"\[BLACKOUT\] 第1回 開始 t=(\d+)s", t),
        "弦1封鎖": num(r"\[SESSION\] 弦1 封鎖（[^）]*）t=(\d+)s", t),
        "柱": num(r"\[KING\] t=(\d+)s 柱 ", t),
        "視線": num(r"\[KING\] 視線 開始（t=(\d+)s）", t),
        "弦2封鎖": num(r"\[SESSION\] 弦2 封鎖（[^）]*）t=(\d+)s", t),
        "取り込み": num(r"\[KING\] 🔴 取り込み 発動（t=(\d+)s）", t),
        "管轄拡大": num(r"\[SESSION\] 管轄拡大 開始（t=(\d+)s", t),
    }
    # 扉は独自ログ形式（t を持たない）→ 消灯1 と同時仕様なので出現行の有無 + 消灯1 の時刻で代表
    fires["扉出現"] = fires["消灯1"] if "[KING] 扉 出現" in t else None
    for name, want in FIXED.items():
        # 🔴 v133 §1: [XGDATA] event を**一次情報**とする（文の綴りに依存しない）。
        got = FIRED_XG.get(name, fires.get(name))
        # 🔴 v133 §1 / docs/56 §5.9: **撤廃済みの機能を「出ているか」で測らない**。
        #   弦1/弦2 封鎖は **v62-8 §3 で撤廃**されている（`xgear.ChordWall 0` が既定）。
        #   壁を出さずに封鎖フラグだけ立てると「見えない壁」になるので系列ごと止めた、が裁定。
        #   → 既定では**出ないのが正しい**ので、合否に使わない（参考値として残す）。
        if name in ("弦1封鎖", "弦2封鎖"):
            add(f"[参考] fixed:{name}", None,
                (f"実発火 {got:.0f}s" if got is not None else "発火なし")
                + f"（予定 {want:.0f}s） ｜ 🔴 **v62-8 §3 で撤廃**（xgear.ChordWall 0 が既定）"
                  "＝ 出ないのが正しい。`xgear.ChordWall 1` で復活")
            continue
        tol = 12.0 if name == "柱" else TOL
        if got is None:
            add(f"fixed:{name}", False, f"発火ログなし（予定 {want:.0f}s）")
        else:
            add(f"fixed:{name}", -TOL <= got - want <= tol, f"実発火 {got:.0f}s（予定 {want:.0f}s）")

    # ③ [EVENT]
    sched = num(r"\[EVENT\] 予定 (\d+) 件", t, int)
    m = re.search(r"\[EVENT\] サマリ: 発火 (\d+)/(\d+) 件 / 種別 (\d+)/4（GOLD (\d+) / RAIN (\d+) / "
                  r"BLACKOUT (\d+) / ALL_SORTIE (\d+)）/ 参加計測 (\d+) 件 平均接近 ([\d.]+) 機 "
                  r"/ 誰も来ない事件 (\d+)", t)
    if m:
        fired, total, types, zero = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(10))
        add("evt_fired", fired == total and total >= 7, f"発火 {fired}/{total}")
        add("evt_types", types == 4, f"種別 {types}/4")
        # ゲートはタスク文言どおり「参加率を計測し、誰も来ない事件を**検出できる**こと」:
        # 計測 ≥3 件 + 交差点の成立（接近 ≥3 機の事件が 1 件以上）。収束期の事件に誰も来ないのは
        # 設計どおり（生存優先 = 壺が閉じる局面。プレイヤーには無競争の ×5 = 逆転の贈り物）で、
        # 件数は情報として出す（多発したら設計不良のシグナル）。
        n_meas = int(m.group(8))
        best = [int(x) for x in re.findall(r"\[EVENT\] 参加 \w+: 接近 (\d+)/\d+ 機", t)]
        crossroads = max(best) if best else 0
        add("evt_participation", n_meas >= 3 and crossroads >= 3,
            f"計測 {n_meas} 件 / 最大接近 {crossroads} 機（交差点成立）/ 誰も来ない事件 {zero} 件"
            f"（収束期は設計どおり）")
    else:
        add("evt_fired", False, f"[EVENT] サマリなし（予定 {sched} 件）")
        add("evt_types", False, "-")
        add("evt_participation", False, "-")

    # ④ [PRESSURE]
    prs = pressure_front(t)
    if prs:
        add("pressure_front", prs["front"] <= 30,
            f"前半 無圧時間率 {prs['front']}%（目標 ≤30% / 後半 {prs['back']}% / 全体 {prs['all']}%）")
    else:
        add("pressure_front", False, "[PRESSURE] サマリなし")

    # ⑤ オーブ供給（取得が発生し、雨/ドロップが出ている = 枯れていない）
    n_get = len(re.findall(r"\[ORB\] .*取得", t))
    n_supply = len(re.findall(r"\[ORB\] 🔴 執行ドロップ|\[EVENT\] 発火 ORB_RAIN", t))
    add("orb_supply", n_get >= 3 and n_supply >= 1,
        f"取得 {n_get} / 供給イベント {n_supply}（枯渇 = 取得ゼロ or 供給ゼロ）")

    # ⑥ 停電回数
    n_blk = len(re.findall(r"\[BLACKOUT\] 第\d+回 開始", t))
    add("blackout_count", 3 <= n_blk <= 4, f"停電 {n_blk} 回（3〜4）")

    # ⑦ 遊撃 + 被覆監査
    # 🔴 「遊撃 出発」を裸で数えない — [GRD追跡] の毎秒行が 理由=遊撃 出発（予告明け）を
    #    繰り返すため 200+ に化ける（初版で実測）。出発の実ログはコロン付き 1 回/出発
    n_dep = len(re.findall(r"遊撃 出発:", t))
    n_ret = len(re.findall(r"遊撃 帰還（", t))
    add("sortie", n_dep >= 3 and n_ret >= 1, f"出発 {n_dep} / 帰還 {n_ret}")
    add("coverage", "被覆監査 判定: 管轄に一切触れずに 1 周できる安全線 = **存在しない**" in t,
        "安全線なし ✅" if "安全線 = **存在しない**" in t else "監査ログなし/🔴")

    # ⑧ NaN + 完走
    nan = re.findall(r"NaNResets[:=] ?(\d+)", t)
    add("nan", bool(nan) and all(v == "0" for v in nan), f"NaNResets={nan[-1] if nan else '不明'}")
    add("smoke_end", "[SMOKE] end" in t or "セッション終了" in t or "[SESSION] end" in t,
        "完走マーカー")

    return ok


def report(ok, title):
    print(f"==== xgear_v31_check: {title} ====")
    # 🔴 v133: passed=None は**参考値**（撤廃済みの機能）。分母に入れない。
    judged = [x for x in ok if x[1] is not None]
    npass = 0
    for name, passed, detail in ok:
        mark = "----" if passed is None else ("✅" if passed else "🔴")
        print(f"  {mark} {name:22s} {detail}")
        npass += 1 if passed else 0
    if len(judged) != len(ok):
        print(f"  🔴 **分母 = 判定した {len(judged)} 項目 / 全 {len(ok)} 項目**"
              f"（[参考] は撤廃済み = 合否に使わない）")
    print(f"  → {npass}/{len(judged)} PASS")
    return npass == len(judged)


def main():
    args = sys.argv[1:]
    if "--a" in args and "--b" in args:
        a = read(args[args.index("--a") + 1])
        b = read(args[args.index("--b") + 1])
        pa, pb = pressure_front(a), pressure_front(b)
        print("==== 無圧時間率 A/B（タスク5）====")
        if pa and pb:
            print(f"  A（{pa['who']}）: 前半 {pa['front']}% / 後半 {pa['back']}% / 全体 {pa['all']}%")
            print(f"  B（{pb['who']}）: 前半 {pb['front']}% / 後半 {pb['back']}% / 全体 {pb['all']}%")
            d = pa["front"] - pb["front"]
            goal = pb["front"] <= 30
            print(f"  → 前半の無圧時間率 {pa['front']}% → {pb['front']}%（Δ{d:+d}pt）"
                  f" 目標 ≤30%: {'✅' if goal else '🔴'}")
            sys.exit(0 if goal else 1)
        print("  🔴 どちらかのログに [PRESSURE] サマリが無い")
        sys.exit(1)
    log = args[0] if args else DEFAULT_LOG
    # 🔴 v133a: ランが名乗った時刻表を優先する（写しを使わない）
    global FIXED
    sch, preset = schedule_from_log(log)
    if sch:
        # 名前の綴りがログ側と表側で違うものを寄せる（扉出現 = シーム / 柱 はそのまま）
        ALIAS = {"消灯1": "消灯1+扉", "扉出現": "シーム", "弦1封鎖": "弦1封鎖",
                 "柱": "柱", "視線": "視線", "弦2封鎖": "弦2封鎖",
                 "取り込み": "取り込み", "管轄拡大": "管轄拡大"}
        got = {}
        for k in FIXED_FALLBACK:
            src = ALIAS.get(k, k)
            if src in sch:
                got[k] = sch[src]
        if got:
            FIXED = got
            print("[V31-CHK] 🔴 **時刻表はランから読んだ**（MatchPreset=%s / %d 事象）"
                  "  ← 検査に書き写さない（docs/56 §4）" % (preset, len(got)))
    else:
        print("[V31-CHK] ⚠ `[XGDATA] schedule` が無い旧ログ。**v31 preset の控え**で判定する"
              "（製品が別 preset なら合否は意味を持たない）")
    # 🔴 v133 §1: **発火もランから読む**（文を探さない）。
    #   [XGDATA] event があればそれを一次情報とし、無い事象だけ従来の文探索に落ちる。
    global FIRED_XG
    if _xgread is not None:
        FIRED_XG = {r["name"]: r["at"] for r in (_xgread(log, "event") or [])
                    if "name" in r and "at" in r}
        if FIRED_XG:
            print("[V31-CHK] 🔴 **発火もランから読んだ**（%d 事象）"
                  "  ← 文の綴りに依存しない（docs/56 §4）" % len(FIRED_XG))
    ok = check(read(log))
    sys.exit(0 if report(ok, log) else 1)


if __name__ == "__main__":
    main()
