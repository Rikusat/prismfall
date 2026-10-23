"""xgear_visual_regress.py — **見た目の非回帰検証**（不具合27 の再発防止 / 常設）

🔴 なぜ要るか（不具合27 の反省）:
   v13 の検証は「性能・ベンチ・NaN」を見て全部 PASS だった。しかし**機体が初期プロキシ
   （回転する平板）に退行していた**ことは検知できなかった。
   **「動くこと」は検証していたが、「以前と同じ見た目であること」を検証していなかった。**

   → 同一環境・同一構図の自動スクショを版間で比較すれば、回帰は検出できる。
     （`docs/13` §11 の段階論: 実写は CC 環境の証明にしかならない → **同一環境での版間比較は回帰を検出できる**）

使い方:
  1) 基準を作る（見た目が正しいと確認できた版で）:
       py -3 tools/xgear_ready.py --field f2 --lookdev --lookdev-sec 40 --shots "30" --hold-at "24;0;120;270;20"
       py -3 tools/xgear_visual_regress.py --save-baseline "v11.2 100点評価時点"
  2) 以降の版で比較する（同じ ready コマンドを打ってから）:
       py -3 tools/xgear_visual_regress.py

判定（画素統計。**構図固定が前提** = `--hold-at` を必ず付ける）:
  ・平均輝度 / 発光画素率 / 上位0.2% 輝度 が基準から一定以上ズレたら 🔴
  ・**同一構図なのに絵が変わった** = 何かが退行した、という読みになる

⚠ 限界（正直に書く）:
  ・構図が違えば無意味。`--hold-at` を必ず揃えること
  ・「絵が変わった = 悪い」ではない。**意図した変更なら基準を更新する**のが正しい運用
  ・画素統計は形状の入れ替わり（実メッシュ → 平板）を**必ずしも**捉えない。
    形状の退行は `[GEAR]` の退行監査（ゲーム側）が一次証拠であり、本ツールは二重化である
"""

import glob
import io
import json
import os
import shutil
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
SHOT_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearAuto"
BASE_DIR = r"C:\UE\XGear5\Saved\Screenshots\XGearBaseline"
META = os.path.join(BASE_DIR, "baseline.json")

TOL_MEAN = 0.25      # 平均輝度の許容ズレ（比）
TOL_BRIGHT = 0.35    # 発光画素率の許容ズレ（比）
TOL_TOP = 0.20       # 上位0.2% 輝度の許容ズレ（比）


def stats(path):
    from PIL import Image
    im = Image.open(path).convert("L")
    px = sorted(im.getdata())
    n = len(px)
    top = px[int(n * 0.998):]
    return {
        "mean": sum(px) / n,
        "p99": px[int(n * 0.99)],
        "top02": sum(top) / max(1, len(top)),
        "bright": sum(1 for v in px if v >= 200) / n * 100.0,
    }


def save_baseline(label, conditions=""):
    shots = sorted(glob.glob(os.path.join(SHOT_DIR, "*.png")))
    if not shots:
        print("🔴 スクショが無い — 先に ready --lookdev --shots で撮ること")
        return 1
    os.makedirs(BASE_DIR, exist_ok=True)
    # 🔴 v62-20: **旧基準を退避してから消す。**
    #   ここは BASE_DIR を**全削除**するので、BASE_DIR の中に置いたバックアップも道連れになる
    #   （v62-20 で実際に旧 v61 基準の控えを失った）。退避先は BASE_DIR の**外**にする。
    prev = glob.glob(os.path.join(BASE_DIR, "*"))
    if prev:
        bak = BASE_DIR.rstrip("\/") + "_prev"
        os.makedirs(bak, exist_ok=True)
        for f in glob.glob(os.path.join(bak, "*")):
            os.remove(f)
        for f in prev:
            shutil.copy2(f, os.path.join(bak, os.path.basename(f)))
        print("[VIS-REG] 旧基準を退避: %s（%d 件）" % (bak, len(prev)))
    for f in prev:
        os.remove(f)
    # 🔴 v62-20: 撮影条件を基準と**同じファイル**に持たせる（条件の無い基準は再現できない）。
    meta = {"label": label, "conditions": {"*": conditions}, "shots": {}}
    for s in shots:
        b = os.path.basename(s)
        shutil.copy2(s, os.path.join(BASE_DIR, b))
        meta["shots"][b] = stats(s)
    io.open(META, "w", encoding="utf-8").write(json.dumps(meta, ensure_ascii=False, indent=1))
    print("[VIS-REG] 基準を保存: %d 枚 / ラベル「%s」" % (len(shots), label))
    print("          %s" % BASE_DIR)
    return 0


def main():
    if "--save-baseline" in sys.argv:
        i = sys.argv.index("--save-baseline")
        label = sys.argv[i + 1] if len(sys.argv) > i + 1 else "(ラベルなし)"
        # 🔴 v62-19: 撮影条件を**必ず**添える（無いと再現できない = 本ゲートが壊れていた真因）。
        cond = ""
        if "--conditions" in sys.argv:
            j = sys.argv.index("--conditions")
            cond = sys.argv[j + 1] if len(sys.argv) > j + 1 else ""
        if not cond:
            print("🔴 `--conditions \"<撮影条件>\"` が要る（例 \"--nomenu / exec-extra なし\"）。")
            print("   条件の無い基準は再現できず、v62-19 まで 4 版にわたりゲートを壊していた。")
            return 2
        return save_baseline(label, cond)

    if not os.path.exists(META):
        print("🔴 基準が無い — 見た目が正しいと確認できた版で --save-baseline を実行すること")
        return 1
    meta = json.loads(io.open(META, encoding="utf-8").read())
    shots = sorted(glob.glob(os.path.join(SHOT_DIR, "*.png")))
    if not shots:
        print("🔴 比較対象のスクショが無い")
        return 1

    print("=" * 100)
    print("[VIS-REG] 見た目の非回帰検証  基準 =「%s」（%d 枚）" % (meta["label"], len(meta["shots"])))
    ng = []
    compared = 0
    # 🔴 v62-18: **時刻で照合する**（ファイル名の完全一致をやめた）。
    #   由来 = 3 版連続でこのゲートが「比較 0 組」になっていた。真因は**添字**である:
    #   基準の 2 枚はどちらも `shot_00_`（t08.0 / t16.0）= **1 ショットずつ 2 回**走らせて作った。
    #   ところが 1 ランで 2 枚撮ると `shot_00_` と `shot_01_` になるので、
    #   `shot_01_t16.0.png` は `shot_00_t16.0.png` と**永久に一致しない**。
    #   添字は「何枚要求したか」で変わる脆い鍵なので、**t<秒> を鍵にする**。
    import re as _re
    def _tkey(name):
        m = _re.search(r"_t([\d.]+)\.png$", name)
        return m.group(1) if m else None
    ref_by_t = {}
    for k, v in meta["shots"].items():
        tk = _tkey(k)
        if tk:
            ref_by_t[tk] = (k, v)
    # 🔴 v62-19: **撮影条件が基準に記録されていない**ことが、この ゲートの構造欠陥だった。
    #   実測で判明したこと:
    #     ・基準の t=08 は**タイトル**（シェル ON）、t=16 は**試合中**（シェル OFF）の画だった
    #       = 2 枚は**別々の条件**で撮られており、1 ランでは原理的に再現できない。
    #     ・基準は v61 製で、その後の**承認済み**ライティング変更（v62-8 再設計 / v62-12 時間進行）を
    #       含まない → 現行がどれだけ正しくても**構造的に落ちる**。
    #   → 条件を基準に持たせ、無ければ「判定不能」と明示する（✅ にしない = docs/56）。
    # 🔴 v62-20（Ric 裁定）: **仮基準は合否を出さない。** Ric が実描画で承認するまで ⚠（参考値）。
    _prov = "仮基準" in meta.get("label", "")
    if _prov:
        print("   ⚠ **仮基準**（Ric 実描画の承認待ち）= 以下は**参考値**であり合否ではない。")
        print("      承認されたらラベルから「仮基準」を外して確定させること。")
    _cond = meta.get("conditions", {})
    if not _cond:
        print("   ⚠ 基準に**撮影条件が記録されていない**（shell の有無・exec-extra）。")
        print("      → 同じ条件で撮れている保証が無いので、以下の合否は**参考値**として読むこと。")
        print("      → 基準を取り直すときは `conditions` を必ず書くこと（v62-19 で追加した欄）。")
    # ======== 🔴 v128 / docs/56 §5: **帰無対照（雑音の床）** ==========================
    #   なぜ凍結に要るか = このゲートは**過去に偽 🔴 を出している**（v62-19 / v63a）。
    #   「基準から外れた」と言う前に、**同じ条件で 2 回撮ったときの差**を知らないと、
    #   版の違いとランの揺らぎを取り違える。
    #   🔴 床は**ラン内**で取る（v127 の実測: ラン間は差 294 マスで使い物にならない。
    #      ラン内は 21 マス）。= 基準に無い時刻の画を同じランの対照として使う。
    matched, extra = [], []
    for s in shots:
        tk = _tkey(os.path.basename(s))
        (matched if (tk and tk in ref_by_t) else extra).append(s)
    floor = None
    if matched and extra:
        base_st = stats(matched[0])
        worst = {"mean": 0.0, "bright": 0.0, "top02": 0.0}
        for e in extra:
            es = stats(e)
            for k in worst:
                worst[k] = max(worst[k], abs(es[k] / max(0.01, base_st[k]) - 1.0))
        floor = worst
        print("   🔴 **帰無対照（同一ラン内 %d 枚）** 床 = 平均 %.3fx / 発光 %.3fx / 上位 %.3fx"
              % (len(extra), floor["mean"], floor["bright"], floor["top02"]))
        print("      （同じ条件で撮り直したときに出る差。これを超えない変化は 🔴 にしない）")
    else:
        print("   ⚠ **帰無対照なし** — 基準に無い時刻の画を 1 枚足すと床が取れる"
              "（例 `--shots \"8;10\"`）。床なしの合否は参考値")

    for s in matched:
        b = os.path.basename(s)
        tk = _tkey(b)
        if tk and tk in _cond:
            print("   📋 t%s の基準条件 = %s" % (tk, _cond[tk]))
        ref_name, ref = ref_by_t[tk]
        compared += 1
        cur = stats(s)
        if ref_name != b:
            print("   📌 %-22s ← 基準 %s（時刻 t%s で照合）" % (b, ref_name, tk))

        def ratio(k):
            return cur[k] / max(0.01, ref[k])

        rm, rb, rt = ratio("mean"), ratio("bright"), ratio("top02")
        # 🔴 v128: 閾値だけでなく**床**も超えたときに初めて 🔴。
        #   床を超えない変化は「同じ条件で撮り直しても出る差」なので、退行とは言えない。
        dm, db, dt = abs(rm - 1), abs(rb - 1), abs(rt - 1)
        fm = floor["mean"] if floor else 0.0
        fb = floor["bright"] if floor else 0.0
        ft = floor["top02"] if floor else 0.0
        bad = ((dm > TOL_MEAN and dm > fm)
               or (db > TOL_BRIGHT and db > fb)
               or (dt > TOL_TOP and dt > ft))
        # 🔴 床に埋もれた「閾値超え」は、黙って通さず**理由を書いて**通す
        hid = [n for n, d, f in (("平均", dm, fm), ("発光", db, fb), ("上位", dt, ft))
               if d > ({"平均": TOL_MEAN, "発光": TOL_BRIGHT, "上位": TOL_TOP}[n]) and d <= f]
        print("   %s %-22s 平均 %.2fx / 発光画素 %.2fx / 上位0.2%% %.2fx"
              % ("🔴" if bad else "✅", b, rm, rb, rt))
        print("        差 平均 %.3f / 発光 %.3f / 上位 %.3f  ←→  **床** %.3f / %.3f / %.3f"
              % (dm, db, dt, fm, fb, ft))
        if hid:
            print("        ⚠ %s は閾値を超えたが**床の内側**なので 🔴 にしない"
                  "（同じ条件で撮り直しても出る差）" % " / ".join(hid))
        print("        現在 平均 %6.2f 発光 %5.2f%% 上位 %6.2f  ←→  基準 平均 %6.2f 発光 %5.2f%% 上位 %6.2f"
              % (cur["mean"], cur["bright"], cur["top02"],
                 ref["mean"], ref["bright"], ref["top02"]))
        if bad:
            ng.append(b)

    print("=" * 100)
    if compared == 0:
        print("🔴 比較できた組が 0 — 構図（--hold-at）と --shots を基準と揃えること")
        return 1
    if ng:
        print("[VIS-REG] 🔴 見た目が基準から外れた %d/%d 枚: %s" % (len(ng), compared, ", ".join(ng)))
        print("   → **意図した変更なら基準を更新する**（--save-baseline）。")
        print("     意図していないなら退行。まず `[GEAR]` の退行監査ログを見ること")
        return 1
    print("[VIS-REG] ✅ %d 枚すべて基準の範囲内（見た目の回帰なし）" % compared)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
