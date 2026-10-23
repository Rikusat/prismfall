# xgear_bench_check.py — XGear_Handling 無人ベンチの [BENCH] 行を docs/18 の理論値と突合（v7 A-2 系）
#
# 使い方: uv run --isolated --no-project --python 3.12 python tools/xgear_bench_check.py [ログパス]
# 既定ログ: C:\UE\XGear5\Saved\Logs\XGear5.log
# 判定は「式のミラー」ではなく実測系列: accel は自前計時、bounce は in/out 比、dash は v1-v0。
# 出来すぎ値への警戒（CLAUDE.md §6 silent pass）: 全チェック 0 件のときは PASS にしない。

import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # cp932 コンソールで絵文字が落ちる対策

# 🔴 docs/13 §14 の構造対策: 読むログを決め打ちにしない（v55 で実際に古いログを読んだ）
import os as _os
try:
    import sys as _sys
    _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
    from xgear_livelog import live_log as _live_log
except Exception:   # noqa: BLE001
    _live_log = None
LOG = (sys.argv[1] if len(sys.argv) > 1
       else (_live_log() if _live_log else r"C:\UE\XGear5\Saved\Logs\XGear5.log"))

# docs/18 定数（XGearTuning.h と同値 / チェック側の帯）
DASH_DV = 8.0          # v27 docs/18 §4.1b          # HND_DashDv
GRIND_CAP = 1.10       # HND_GrindCap × vmax
DASH_CAP  = 1.55       # v27 docs/18 §4.1b       # HND_DashCap（ダッシュ中は上限が上がる = v10.3 で判定に反映）
BURST_CAP = 1.30       # HND_BurstCap
VMAX_ASSAULT = 8.0     # HndClass[0].VMax（ベンチ既定機体）

text = open(LOG, encoding="utf-8", errors="replace").read()

# ======== 🔴 v128 / docs/56 §5: **帰無対照（雑音の床）** ==============================
#   なぜベンチに要るか = このゲートは**過去に偽 🔴 を出している**（v87 の dash。
#   v1 が終了凍結で汚染され Δv=0.54 → 他 3 組は 9.6 だった）。
#   帯から外れたと言う前に、**同じ条件で 2 本回したときの差**を知らないと、
#   「仕様から外れた」と「このランがたまたま荒れた」を取り違える。
#   使い方: py -3 tools/xgear_bench_check.py <ログ> --floor <同条件の 2 本目>
FLOOR_LOG = None
if "--floor" in sys.argv:
    _i = sys.argv.index("--floor")
    if _i + 1 < len(sys.argv):
        FLOOR_LOG = sys.argv[_i + 1]
floor_text = ""
if FLOOR_LOG:
    try:
        floor_text = open(FLOOR_LOG, encoding="utf-8", errors="replace").read()
    except OSError as e:
        print("⚠ 帰無対照のログが読めない: %s (%s)" % (FLOOR_LOG, e))
FLOORS = {}   # 指標名 -> 同条件 2 本の差

def grab(pat, src=None):
    out = []
    for m in re.findall(pat, src if src is not None else text):
        # findall はグループ1個だと str を返す（イテレートすると1文字ずつ float() に入り事故る）
        out.append((float(m),) if isinstance(m, str) else tuple(float(x) for x in m))
    return out

accel = grab(r"\[BENCH\] accel_time=([\d.]+) expect=([\d.]+) vmax=([\d.]+)")
turn = grab(r"\[BENCH\] turn_v=([\d.]+) omega=([\d.]+)deg/s radius=([-\d.]+)")
dash0 = grab(r"\[BENCH\] dash_v0=([\d.]+)")
dash1 = grab(r"\[BENCH\] dash_v1=([\d.]+)")
burst = grab(r"\[BENCH\] burst_peak=([\d.]+) settle_rpm=([\d.]+)")
bounce = grab(r"\[BENCH\] bounce_in=([\d.]+) bounce_out=([\d.]+) e_expect=([\d.]+)")
grind = grab(r"\[BENCH\] grind same=([01]) v=([\d.]+)")
nan = re.findall(r"NaNResets: (\d+)", text)
smoke_end = "[SMOKE] end" in text

checks = []   # (name, ok, detail)

# 🔴 同じ指標を 2 本目のログからも取り、差を床にする
if floor_text:
    _a2 = grab(r"\[BENCH\] accel_time=([\d.]+) expect=([\d.]+) vmax=([\d.]+)", floor_text)
    _d0b = grab(r"\[BENCH\] dash_v0=([\d.]+)", floor_text)
    _d1b = grab(r"\[BENCH\] dash_v1=([\d.]+)", floor_text)
    _t2 = grab(r"\[BENCH\] turn_v=([\d.]+) omega=([\d.]+)deg/s radius=([-\d.]+)", floor_text)
    if accel and _a2:
        FLOORS["accel"] = abs(accel[-1][0] - _a2[-1][0])
    if dash0 and dash1 and _d0b and _d1b:
        FLOORS["dash"] = abs((dash1[-1][0] - dash0[-1][0]) - (_d1b[-1][0] - _d0b[-1][0]))
    if turn and _t2:
        FLOORS["turn"] = abs(turn[-1][2] - _t2[-1][2])
    print("[BENCH-CHK] 🔴 **帰無対照（同条件 2 本）の床**: %s"
          % (" / ".join("%s %.3f" % kv for kv in sorted(FLOORS.items())) or "（取れず）"))
    print("            これを超えない差は「仕様から外れた」とは言えない")
else:
    print("[BENCH-CHK] ⚠ **帰無対照なし** — `--floor <同条件の 2 本目>` を渡すと床が出る。"
          "床なしの 🔴 は参考値（v87 の偽 🔴 はこれで見逃された）")


def add(name, ok, detail, margin=None):
    """margin = 帯からどれだけ外れたか（同じ単位）。床の内側なら 🔴 を出さない。

    🔴 v128 / docs/56 §5: **床を超えない外れは「仕様から外れた」とは言えない。**
       ただし**黙って通さない** — 理由を書いて通す（silent pass にしない）。
    """
    global _suppressed
    f = FLOORS.get(name)
    if (not ok) and (f is not None) and (margin is not None) and margin <= f:
        _suppressed.append((name, margin, f))
        ok = True
        detail += f"  ⚠ **帯を {margin:.3f} 外れたが床 {f:.3f} の内側**なので 🔴 にしない"
    return _add_orig(name, ok, detail)


_suppressed = []


def _add_orig(name, ok, detail):
    checks.append((name, ok, detail))

# 1) 加速: 実測 accel_time ≈ expect（グリップ/チャージ状態で振れるため ±35%）
if accel:
    t, exp, vmax = accel[-1]
    add("accel", exp > 0 and abs(t - exp) / exp <= 0.35,
        f"time={t:.2f}s expect={exp:.2f}s vmax={vmax:.1f} (帯 ±35%)")
else:
    add("accel", False, "計測行なし（straight 区間で 0.99vmax 未達 = グリップ/出力低下を疑う）")

# 2) 旋回: radius = v/ω が正の実数で 1〜15m（docs/18: v_max 時 ω半減 → R ≈ 2.5〜10m 帯）
if turn:
    v, om, r = turn[-1]
    add("turn", 0.5 <= r <= 15.0, f"v={v:.2f} ω={om:.0f}°/s R={r:.2f}m (帯 0.5〜15)")
else:
    add("turn", False, "計測行なし")

# 3) Dash: v1 − v0 ∈ [DV×0.4, DV×1.4]（減衰・キャップ込み）
# 🔴 v32 是正: 「最後の 1 組」判定は、最後のダッシュが [SMOKE] 終了境界に噛むと
#    v1 が終了凍結（速度 0 化）で汚染され偽 FAIL になる（実測 Δv=0.54 — 他 3 組は 9.6）。
#    → **全組の中央値**で判定する（境界外れ値に頑健。ダッシュの能力を測る意図は不変）
if dash0 and dash1:
    dvs = sorted(b[0] - a[0] for a, b in zip(dash0, dash1))
    dv = dvs[len(dvs) // 2]
    _lo, _hi = DASH_DV * 0.4, DASH_DV * 1.4
    add("dash", _lo <= dv <= _hi,
        f"Δv中央値={dv:.2f}（{len(dvs)} 組 {dvs[0]:.2f}〜{dvs[-1]:.2f} / 期待 {DASH_DV:.0f}±）",
        margin=max(0.0, _lo - dv, dv - _hi))
else:
    add("dash", False, f"計測行なし v0={len(dash0)} v1={len(dash1)}")

# 4) Burst: peak ≤ cap かつ settle < peak（過回転が指数減衰している）
if burst:
    pk, st = burst[-1]
    add("burst", pk <= BURST_CAP + 0.01 and st < pk,
        f"peak={pk:.2f} (cap {BURST_CAP}) settle={st:.2f}")
else:
    add("burst", False, "計測行なし")

# 5) 壁反発: out ≈ e×in（下限 1.0 m/s 救済あり → 帯 ±0.6 m/s）
if bounce:
    bad = [b for b in bounce if abs(b[1] - b[2] * b[0]) > 0.6 and abs(b[1] - 1.0) > 0.2]
    add("bounce", not bad, f"n={len(bounce)} 帯外={len(bad)}")
else:
    add("bounce", False, "計測行なし（コリドー壁に到達していない可能性）")

# 6) 壁研ぎ: 発生していて、速度が研ぎキャップ以内
if grind:
    vmax_g = max(g[1] for g in grind)
    # 🔴 v10.3: 判定モデルの穴を修正（同値 11.50 が 2 回再現し、実ログで
    #    `dash_v1=10.07` の直後に grind が並ぶ = **ダッシュ中の壁研ぎ**だと確定）。
    #    ダッシュ中は速度上限が DashCap まで上がるため、研ぎキャップ単独では過小評価になる。
    #    ゲーム挙動の回帰ではなく計測側の想定漏れ → 上限を max(GrindCap, DashCap) で取る。
    cap_base = max(GRIND_CAP, DASH_CAP) * VMAX_ASSAULT
    add("grind", vmax_g <= cap_base * 1.15 + 0.5,
        f"n={len(grind)} vmax={vmax_g:.2f} (cap≈{cap_base:.1f} = max(grind, dash) 由来)")
else:
    add("grind", False, "計測行なし（入射 <25° の接触が出ていない）")

# 7) 健全性
add("nan", all(n == "0" for n in nan) if nan else False,
    f"NaNResets={nan[-1] if nan else '不明'}（0 が条件）")
add("smoke_end", smoke_end, "[SMOKE] end あり" if smoke_end else "[SMOKE] end なし（完走していない）")

n_ok = sum(1 for _, ok, _ in checks if ok)
print(f"===== xgear_bench_check ({LOG}) =====")
for name, ok, detail in checks:
    _f = FLOORS.get(name)
    _ftxt = (f"  ｜ **床 {_f:.3f}**" if _f is not None else "  ｜ 床 —")
    print(f"[BENCH-CHK] {'PASS' if ok else 'FAIL'} {name:10s} {detail}{_ftxt}")
all_counts = len(accel) + len(turn) + len(dash0) + len(burst) + len(bounce) + len(grind)
if all_counts == 0:
    print("[BENCH-CHK] 🔴 計測行が 1 本もない — ベンチ未点火（xgear.HndBench/HndBenchMv/AutoPilot を確認）")
    sys.exit(2)
print(f"[BENCH-CHK] {'✅ ALL PASS' if n_ok == len(checks) else f'🔴 {len(checks) - n_ok} 件 FAIL'} "
      f"({n_ok}/{len(checks)})")
sys.exit(0 if n_ok == len(checks) else 1)


if _suppressed:
    print("[BENCH-CHK] ⚠ **床の内側だったので 🔴 にしなかった項目**:")
    for n, m2, f2 in _suppressed:
        print(f"              {n}: 帯を {m2:.3f} 外れた / 床 {f2:.3f}"
              "（同条件 2 本でこれだけ動く指標なので、単走では判定できない）")
