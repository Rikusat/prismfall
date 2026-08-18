"""ab_blackout_stats.py — C-1 停電の A/B 画素統計（v14 タスク2 の機械証明）

「暗くなった」を主観で言わない。**対照ラン（停電なし）と停電ランを、同じ時刻・同じ構図で**
突き合わせ、場の光が消えて機体の光だけが残り、そして**元に戻った**ことを数値で示す。

  1) 対照を撮る:  ready ... --lookdev --shots "78;88;100;112;122" --hold-at "74;0;120;270;50"
                  py -3 tools/ab_blackout_stats.py --save-control
  2) 停電を撮る:  ready ... 同じ引数 + --blackout-test 82
                  py -3 tools/ab_blackout_stats.py

🔴 **なぜ時系列の前後比較ではダメか**（v14 で実際に踏んだ罠 / docs/27 §C-1）:
   停電前 t=78 と復帰後 t=100 を比べると **0.16x** となり「戻っていない」ように見えた。
   しかし**停電を一度も起こさない対照ラン**でも t=78→88 で 90.5→15.9 と同じ落ち方をした。
   = その低下は停電と無関係（露出適応と場面の時間変化）。
   **前後ではなく、対照との同時刻比較でなければ停電の効果は測れない。**
   復帰の可否そのものは `[BLACKOUT] 復帰完了 … 読み戻し ×N` を一次証拠とする（画素は補助）。
"""

import glob
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
CTRL_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearCtrl"

DIM_AT = 0.60      # 停電中はこの比率より暗くなること（対照比）
BACK_LO = 0.70     # 復帰後は対照比でこの範囲に戻ること
BACK_HI = 1.45
KEEP_AT = 0.35     # 停電中も上位 0.2% の帯はこの比率より残ること（= 機体の光）


def stats(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    px = sorted(im.getdata())
    n = len(px)
    top = px[int(n * 0.998):]
    return {"mean": sum(px) / n, "p99": px[int(n * 0.99)],
            "top02": sum(top) / max(1, len(top))}


def save_control():
    os.makedirs(CTRL_DIR, exist_ok=True)
    for f in glob.glob(os.path.join(CTRL_DIR, "*.png")):
        os.remove(f)
    n = 0
    for f in sorted(glob.glob(os.path.join(SHOT_DIR, "*.png"))):
        shutil.copy2(f, os.path.join(CTRL_DIR, os.path.basename(f)))
        n += 1
    print("[BLK-AB] 対照ラン %d 枚を %s に保存した" % (n, CTRL_DIR))
    return 0 if n >= 3 else 1


def main():
    if "--save-control" in sys.argv:
        return save_control()
    test = sorted(glob.glob(os.path.join(SHOT_DIR, "*.png")))
    ctrl = sorted(glob.glob(os.path.join(CTRL_DIR, "*.png")))
    if len(test) < 3 or len(ctrl) < 3:
        print("🔴 停電ラン %d 枚 / 対照ラン %d 枚 — 先に --save-control で対照を保存すること"
              % (len(test), len(ctrl)))
        return 1
    # ファイル名（shot_NN_tSS.png）で突き合わせる = 同時刻・同構図の対応が名前で担保される
    cmap = {os.path.basename(p): p for p in ctrl}
    pairs = [(os.path.basename(p), p, cmap[os.path.basename(p)])
             for p in test if os.path.basename(p) in cmap]
    if len(pairs) < 3:
        print("🔴 同名で対応する組が %d 組しかない（--shots を対照と揃えること）" % len(pairs))
        return 1

    print("=" * 100)
    print("[BLK-AB] C-1 停電 — **対照ラン（停電なし）との同時刻比較**")
    rows = []
    for name, tp, cp in pairs:
        T, C = stats(tp), stats(cp)
        r = T["mean"] / max(0.01, C["mean"])
        rk = T["top02"] / max(0.01, C["top02"])
        rows.append((name, T, C, r, rk))
        print("  %-22s 停電 %6.2f / 対照 %6.2f = **%.2fx**   上位0.2%%: %6.2f / %6.2f = %.2fx"
              % (name, T["mean"], C["mean"], r, T["top02"], C["top02"], rk))

    ng = []
    print("-" * 100)
    # 停電中 = 最も暗い組 / 復帰後 = それより後の組
    dark_i = min(range(len(rows)), key=lambda i: rows[i][3])
    print("[BLK-AB] ① 停電中（%s）: 対照比 **%.2fx**（場の光が消えたか / 基準 <%.2f）"
          % (rows[dark_i][0], rows[dark_i][3], DIM_AT))
    if rows[dark_i][3] >= DIM_AT:
        ng.append("停電中でも対照比 %.2fx = 場の光が残っている" % rows[dark_i][3])
    print("[BLK-AB] ② 停電中の上位0.2%%: 対照比 **%.2fx**（機体の光が残ったか / 基準 >%.2f）"
          % (rows[dark_i][4], KEEP_AT))
    if rows[dark_i][4] <= KEEP_AT:
        ng.append("停電中に最も明るい帯まで %.2fx = 機体の光まで消えている疑い" % rows[dark_i][4])
    after = rows[dark_i + 1:]
    if not after:
        ng.append("停電中より後のスクショが無い（復帰を検査できない）")
    for name, _T, _C, r, _rk in after:
        ok = BACK_LO <= r <= BACK_HI
        print("[BLK-AB] ③ 復帰後（%s）: 対照比 **%.2fx** %s" % (name, r, "OK" if ok else "🔴"))
        if not ok:
            ng.append("復帰後 %s が対照比 %.2fx（基準 %.2f〜%.2f）" % (name, r, BACK_LO, BACK_HI))

    print("=" * 100)
    if ng:
        print("[BLK-AB] 🔴 要確認 %d 件" % len(ng))
        for x in ng:
            print("   - " + x)
        return 1
    print("[BLK-AB] ✅ 場の光は消え、機体の光は残り、対照と同水準まで復帰した")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
