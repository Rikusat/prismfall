# -*- coding: utf-8 -*-
"""p185 — HANDOFF の現在地（段 7 を閉じた・次 = 段 8）。 py -3 -X utf8 tools/look/cc_final/p185_handoff_stage7_close.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "HANDOFF.md")
NEW = """> 🔴 **現在地（2026-11-21 夜 / 完成フェーズ 段 7（磨き）を閉じた = Fable 5.2。次 = 段 8（仕上げ）→ 完成の報告）** → **詳細は `tools/look/c4h/STATE.md` の [S7-5]〜[S7-12]・記録 = `tools/look/cc_final/REPORT_stage7.md`（§5 = 赤の有利の名指し・§6 = 最後のビルドの証拠）**
> **段 7 で済んだ物**: Ric の判定（docs/78 §5m）4 つを入れた（争奪の候補・数の候補は既定にしない / 600 P は今のまま / 撃破の光の筋と撃破の印は見通しのある時だけ = `XGearCCVfx::FoeSeen`）/ 🔴 **bot の束の「赤（北）が勝ちやすい」の原因 = bot の個性の乱数の種の作り**（足し算の種を線形合同法へ入れると並びの番号ごとに等差で並ぶ = チームの間で個性が系統的にずれる）→ 種を混ぜる直し `xgear.CCBotRngMix 1` = 総当たり 青 13 対 赤 27 → 22 対 18・同じ強さ 20 試合 10 対 10（盤面でも色でも巡回の向きでもなかった = 名指しの口 `xgear.CCSideSwap`・`CCBotSlotFlip`・`CCBotPatrolDir`）/ 世界の側の 3 つの手（チームの縁の光・撃破の印・相の色）+ コアの方向の印・時計を大きく / ロールごとの区間の記録 `[CC-BOT-SEG]` / 道具 = `tools/net/xgear_bot_heat.py`（白熱と側）・`xgear_bot_sidecmp.py`・`xgear_bot_segs.py` / 監査 段 7 b（`net_audit_stage7b.md` = 破っている 0）。
> **最後のビルド（コミット e25f68f）のゲート**: 盤面 A 14 / 14（138 fps）・盤面 B 12 / 12（86 fps）・PRISMFALL 前と同じ（既知の EVO の 1 行）・導線 16 / 16・形 A 2 本（下り 16.0 / 22.3 KB/s）・K2・K4 の線 8 / 8・同じ種 50 / 50 行。
> 🔴 **届いていない線（完成の報告の「遊んでから決める物」へ）**: K10（批評役 = 6 ラウンド目 6.0・7 ラウンド目 5.5・線 7 = 未達で止めた・残り = 倒れる絵・弾の筋・スキルごとの効果・役の紋章・機体の色分け）/ K2 の「600 P の決着が 1 回以上」（強い 対 弱いの最大 579 P）/ 役の偏り（オペレーターの居る側が 20 戦 20 勝・ジャマーを抜くと 94% 勝つ）/ 盤面のコアの周りの周回が鏡でなく 180° 回転の対（南の道が 12 m 短い・束の数では差は見えない）。
> **段 8 の残り**: K5（T2〜T4 を最後のビルドで）・K7（T6）・K9（画素の基準の登録し直し）・K11（仮の物の一覧）・出荷の版で閉じる口（監査 L-4）・取れていない証人 2 つ（形 A で本物が倒れた刻みに消した分身・巻き戻しの箱の枝 = 場面を作る台本）。
> **罠（この段で踏んだ）**: 描く試合（`-game`）は毎回展開が違う = 枚の比べは同じランの同じ瞬間で（別のランの枚で批評役の点が 1 動いた）/ 撮る役の bot は狙いとカメラが別 = 撃破の 6 割が画面の外 / 倒れた機体は当たりが切れて位置が動く = 倒れた瞬間の位置を控える / 釣り合わせた編成の 20 試合は側の偏りの証拠にならない（鏡の編成で読む）/ `crit_sets.py` の引数は `MSYS_NO_PATHCONV=1` を付ける。

"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    a = "> 🔴 **現在地（2026-11-21 午後 / 完成フェーズ 段 7 の途中で区切った"
    if s.count(a) != 1:
        raise SystemExit("anchor %d" % s.count(a))
    if "完成フェーズ 段 7（磨き）を閉じた" in s:
        print("もう在る")
        return 0
    s = s.replace(a, NEW + a)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(P, "wb").write(s.encode("utf-8"))
    print("ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
