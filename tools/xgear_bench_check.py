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

def grab(pat):
    out = []
    for m in re.findall(pat, text):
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

def add(name, ok, detail):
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
    add("dash", DASH_DV * 0.4 <= dv <= DASH_DV * 1.4,
        f"Δv中央値={dv:.2f}（{len(dvs)} 組 {dvs[0]:.2f}〜{dvs[-1]:.2f} / 期待 {DASH_DV:.0f}±）")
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
    print(f"[BENCH-CHK] {'PASS' if ok else 'FAIL'} {name:10s} {detail}")
all_counts = len(accel) + len(turn) + len(dash0) + len(burst) + len(bounce) + len(grind)
if all_counts == 0:
    print("[BENCH-CHK] 🔴 計測行が 1 本もない — ベンチ未点火（xgear.HndBench/HndBenchMv/AutoPilot を確認）")
    sys.exit(2)
print(f"[BENCH-CHK] {'✅ ALL PASS' if n_ok == len(checks) else f'🔴 {len(checks) - n_ok} 件 FAIL'} "
      f"({n_ok}/{len(checks)})")
sys.exit(0 if n_ok == len(checks) else 1)
