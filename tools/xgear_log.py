# xgear_log.py — セッションログの自動抽出・判定（タスクA-2 / Ric のコピペを不要にする）
# 使い方: uv run --isolated --no-project --python 3.12 python tools/xgear_log.py [ログパス]
# 既定 = C:\UE\XGear5\Saved\Logs\XGear5.log（直近セッション）。
# 抽出: [F1] サマリ / [HND] / [MOB] / [B3] / [LOOP] / NaNResets / frame / [WARDEN] / ビルドタグ
# 出力: 判定表（帯との突合まで）。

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

text = open(LOG, encoding="utf-8", errors="replace").read()
lines = text.splitlines()


def grab(tag, limit=None):
    out = [l.split("LogTemp:")[-1].strip() for l in lines if tag in l]
    return out[-limit:] if limit else out


def last_num(pattern, default=None):
    vals = re.findall(pattern, text)
    return vals[-1] if vals else default


print("=" * 72)
print("XGear ログ自動判定（tools/xgear_log.py）")
print("=" * 72)
tag = last_num(r"=== (XGear cpp v[^=]+) ===")
print(f"ビルドタグ : {tag or '🔴 不検出（古いバイナリ or 起動失敗）'}")
print(f"マップ     : {last_num(r'map=([A-Za-z0-9_/.]+)') or '?'}")
gm = [l for l in lines if "GameMode ACTIVE" in l]
print(f"GameMode   : {gm[-1].split(':')[-1].strip() if gm else '🔴 不検出'}")

nan = last_num(r"NaNResets[:=] ?(\d+)", "0")
print(f"NaNResets  : {nan} {'✅' if nan == '0' else '🔴 0 以外 — 該当行を確認'}")
frames = [float(v) for v in re.findall(r"frame=([\d.]+)ms", text)[-60:]]
if frames:
    avg = sum(frames) / len(frames)
    print(f"frame      : 平均 {avg:.1f}ms / 最大 {max(frames):.1f}ms "
          f"{'✅ ≤16.7' if avg <= 16.7 else '⚠ 60fps 未達（nullrhi スモークなら参考値）'}")
# v7 A-3: 無人スモークの完走判定
smoke_s = [l for l in lines if "[SMOKE] start" in l]
smoke_e = [l for l in lines if "[SMOKE] end" in l]
if smoke_s or smoke_e:
    print(f"SMOKE      : start={len(smoke_s)} end={len(smoke_e)} "
          f"{'✅ 完走' if smoke_e else '🔴 end なし（クラッシュ/ハング疑い — ログ末尾を確認）'}")
perf = [l for l in lines if "[PERF]" in l]
if perf:
    _p = perf[-1].split("LogTemp:")[-1].replace("Warning:", "").strip()
    # 🔴 v26: ゲーム側の [PERF] 行は末尾に「✅ 60fps」等の判定を**自分で書く**が、
    #    `-nullrhi` のランでは描画していないのでその判定は意味を持たない（偽陽性）。
    #    ここで打ち消す。**測れないときは合否を出さない**（docs/13 §12.1 ②）。
    #    ⚠ 大元は XGearGameMode.cpp の [PERF] 文字列。cpp を触る回に併せて是正すること。
    if "nullrhi" in text.lower():
        _p = re.sub(r"[✅⚠🔴]\s*60fps[^\s]*", "", _p).strip()
        _p += "  🔴 判定なし（-nullrhi = 描画していない。性能は実 RHI ランでのみ判る）"
    print("PERF       : " + _p)

print("\n--- [F1] 最終サマリ ---")
# F1-1..F1-8 の本文行は「[F1]」を含まない → ヘッダ行からブロックで切り出す（v7 修正）
hdr = [i for i, l in enumerate(lines) if "[F1] 中間サマリ" in l]
if hdr:
    for l in lines[hdr[-1]:hdr[-1] + 18]:
        body = l.split("LogTemp:")[-1].replace("Warning:", "").strip()
        print(" ", body)
        if "このサマリを丸ごと" in l:
            break
else:
    for l in grab("[F1]", 12):
        print(" ", l)

print("\n--- [HND] 直近（ハンドリング計測） ---")
for l in grab("[HND]", 20):
    print(" ", l)

print("\n--- [MOB] 直近（AI 挙動） ---")
for l in grab("[MOB]", 20):
    print(" ", l)

print("\n--- [B3] 執行演出（要素①〜⑤の発火証明） ---")
b3 = grab("[B3]")
need = ["要素①", "要素②", "要素③", "要素⑤"]
for l in b3[-12:]:
    print(" ", l)
if b3:
    missing = [n for n in need if not any(n in l for l in b3)]
    print(f"  判定: {'✅ 全要素発火' if not missing else '🔴 未発火 = ' + '/'.join(missing)}"
          f"（執行が発生したセッションの場合）")

print("\n--- [WARDEN] 直近 ---")
for l in grab("[WARDEN]", 10):
    print(" ", l)

shots = grab("[SHOT]")
if shots:
    print("\n--- [SHOT] 自動スクリーンショット（lookdev / 不具合14） ---")
    for l in shots:
        print(" ", l)

sess = grab("[SESSION]")
if sess:
    print("\n--- [SESSION] 終了処理（不具合16） ---")
    for l in sess:
        print(" ", l)

csv = grab("[BENCH]")
if csv:
    print("\n--- [BENCH] ハンドリング自走計測（docs/18 §10 突合は xgear_bench_check.py） ---")
    for l in csv:
        print(" ", l)
print("=" * 72)
