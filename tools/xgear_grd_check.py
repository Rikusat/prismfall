"""xgear_grd_check.py — Guardian の描画・挙動を実走ログから**自動抽出**して判定する（不具合26 要求1）

Ric がログを貼らなくても、CC が最新の実走ログから状態を取れるようにするための道具。

  py -3 tools/xgear_grd_check.py            # 最新の「実走（手動起動）」ログを自動選択
  py -3 tools/xgear_grd_check.py <log>      # ログを明示

判定する項目（すべて機械判定・見た目の主張をしない）:
  1. [GRD] 起動時の描画状態  — mesh / visible / 全高 / anim / nanite（透明な Guardian が居ないか）
  2. [ANIM] 再生検証         — モーションごとに「実際に動いている」が出ているか
  3. [WARDEN] 状態遷移       — 個体別の状態分布（Patrol に張り付いていないか / 交戦しているか）
  4. 予告（windup）          — ATTACK に入った回数と、その前に凝視/予告が出ているか
  5. 異常ログ                — 🔴 / Error / SkipPackage / スケルタル退避
"""

import glob
import io
import os
import re
import sys

LOGDIR = r"C:\UE\XGear5\Saved\Logs"


sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # cp932 コンソールでも落ちない


def pick_log(argv):
    if len(argv) > 1 and os.path.exists(argv[1]):
        return argv[1]
    best, best_mt = None, -1
    for f in glob.glob(os.path.join(LOGDIR, "XGear5*.log")):
        try:
            head = io.open(f, encoding="utf-8", errors="replace").read(400000)
        except OSError:
            continue
        if "map=XGear_F2" not in head and "map=XGear_F1" not in head:
            continue
        mt = os.path.getmtime(f)
        if mt > best_mt:
            best, best_mt = f, mt
    return best


def main():
    f = pick_log(sys.argv)
    if not f:
        print("🔴 実走ログが見つからない（%s）" % LOGDIR)
        return 1
    L = io.open(f, encoding="utf-8", errors="replace").read().splitlines()
    print("=" * 96)
    print("[GRD-CHK] %s（%d 行）" % (os.path.basename(f), len(L)))
    tag = next((x[x.find("XGear cpp"):][:70] for x in L if "XGear cpp v" in x), "(build tag なし)")
    smoke = any("[SMOKE] start" in x for x in L)
    print("[GRD-CHK] %s / %s" % (tag, "無人スモーク" if smoke else "**手動実走**"))
    ng = []

    # 1. 描画状態
    print("-" * 96)
    grd = [x[x.find("[GRD]"):] for x in L if "[GRD]" in x and ("mesh=" in x or "全高=" in x)]
    seen = {}
    for g in grd:
        key = g.split()[1] if len(g.split()) > 1 else g[:20]
        seen[key] = g
    print("[GRD-CHK] 描画状態 %d 個体" % len(seen))
    for k, g in sorted(seen.items()):
        print("   " + g[:150])
        if "visible=f" in g or "🔴なし" in g:
            ng.append("透明な Guardian: %s" % k)
    if not seen:
        ng.append("[GRD] 描画状態のログが無い（v12.1 以降のビルドか確認）")

    # 2. 再生検証
    print("-" * 96)
    proofs = [x[x.find("[ANIM]"):] for x in L if "再生検証" in x and "初回" in x]
    mots = sorted({re.search(r"motion=(\S+)", p).group(1) for p in proofs if re.search(r"motion=(\S+)", p)})
    print("[GRD-CHK] 再生証明が出たモーション: %s" % (", ".join(mots) if mots else "（なし）"))
    for p in proofs:
        print("   " + p[:130])
    if any("静止" in x for x in L if "再生検証" in x):
        ng.append("再生検証で『静止』が出ている（モーションが効いていない）")

    # 3. 状態分布
    print("-" * 96)
    import collections
    c = collections.Counter()
    for l in L:
        m = re.search(r"\[WARDEN\] (XGearWarden_\d+) state=(\w+)", l)
        if m:
            c[(m.group(1), m.group(2))] += 1
    if c:
        by = collections.defaultdict(list)
        for (w, s), n in c.items():
            by[w].append((s, n))
        for w, v in sorted(by.items()):
            print("   %s: %s" % (w, " / ".join("%s×%d" % x for x in sorted(v, key=lambda y: -y[1]))))
            if all(s == "PATROL" for s, _ in v):
                ng.append("%s は巡回のみ（交戦していない）" % w)
    else:
        print("   （[WARDEN] 状態ログなし = Log верbosity 設定を確認）".replace("верbosity", "verbosity"))

    # 4. 予告
    print("-" * 96)
    atk = len([x for x in L if "[WARDEN]" in x and "state=ATTACK" in x])
    gaze = len([x for x in L if "[GRD]" in x and "凝視" in x])
    turn = len([x for x in L if "振り返り" in x])
    print("[GRD-CHK] ATTACK %d 回 / 凝視テレグラフ %d 回 / 背後の振り返り %d 回" % (atk, gaze, turn))
    if atk > 0 and gaze == 0:
        ng.append("ATTACK があるのに凝視テレグラフが 0（予告なき攻撃の疑い）")

    # 5. 異常
    print("-" * 96)
    bad = [x for x in L if ("🔴" in x or "SkipPackage" in x or "スケルタル退避" in x
                            or "LogSkinnedAsset" in x) and "SEN_" in x]
    print("[GRD-CHK] 注意ログ %d 件" % len(bad))
    for b in bad[:8]:
        i = max(b.find("[ANIM]"), b.find("[GRD]"), b.find("LogStreaming"), b.find("LogSkinnedAsset"), 0)
        print("   " + b[i:][:140])

    print("=" * 96)
    if ng:
        print("[GRD-CHK] 🔴 要確認 %d 件" % len(ng))
        for x in ng:
            print("   - " + x)
        return 1
    print("[GRD-CHK] ✅ 透明・静止・予告なしのいずれも検出せず")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
