# -*- coding: utf-8 -*-
"""p188 — HANDOFF の現在地（段 8 を閉じた・次 = Ric の実走）。 py -3 -X utf8 tools/look/cc_final/p188_handoff_stage8_close.py"""
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
P = os.path.join(REPO, "HANDOFF.md")
NEW = """> 🔴 **現在地（2026-11-22 未明 / 完成フェーズ 段 7・段 8 を閉じた = Fable 5.2。次 = Ric の実走と判定）** → **Ric が読む 1 枚 = `tools/look/cc_final/REPORT_completion.md`**・細部 = `REPORT_stage7.md`・`REPORT_stage8.md`・STATE の [S7-5]〜[S8-3]・実走の表 = RUNBOOK の AI 群（AI1〜AI8）
> **最後のコード = コミット 919775e（p187 のビルド）**。そのゲート = 盤面 A 14 / 14（138 fps）・盤面 B 12 / 12（90 fps）・PRISMFALL 前と同じ（既知の EVO の 1 行）・導線 16 / 16・形 A（`C:/xgear_tools/s8/formA1`）・道具の監査 ✅・監査役 段 8 = 破っている 0・画素の基準 = 登録済みのまま ✅。
> **bot の束の「側の偏り」は bot の作りが原因だった（2 つ）**: ① 個性の乱数の種（足し算の種 = 番号ごとに等差）→ `xgear.CCBotRngMix 1` ② 巡回の向き（チームごとに全機同じ向き）→ `xgear.CCBotPatrolDir 1`。直した後 = 同じ強さ 20 試合 青 10 対 赤 10・総当たり 40 試合 18 対 22。証拠の束 = `s5/z_*`。
> **Ric の追記（2026-11-22）への答え**: 強さの段を均した（`xgear.CCBotLevelGapK 0.33` = 1 段の差で強い側 8 勝 / 10・点差の中央値 74〜82）/ ジャマーの損 = 主に数（分身が 1 発で割れる・主射撃が最下位）= bot は直していない / 接戦にならない = 前半は競り後半に開く・先に 30 点 先行した側がほぼ勝つ / 候補の口（どれも既定は前と同じ）= `xgear.CCDecoyPopHits`・`CCTrailRespawnK`・`CCEndgameScoreK`。
> 🔴 **届いていない線**: K10（批評役 5.5〜6.0・線 7 = 資産と効果の作り込みが残り）/ 役の偏り（オペレーターの居る側が 20 戦 20 勝・ジャマーを抜くと 94%）/ 600 P の決着。🔴 **出荷の前にやる事**: Shipping で口が閉じる証人・閉じる口の残り（自動照準の試しの口・カメラの口・描かない口）・T2〜T4 の取り直し・下りの最大 22〜24 KB/s。
> **道具（段 7・8 で足した）**: `tools/net/xgear_bot_heat.py`（白熱と側）・`xgear_bot_sidecmp.py`（束の対の比べ）・`xgear_bot_segs.py`（ロールごとの区間）・`xgear_bot_jammer.py`（役の使い方）・`xgear_bot_close.py`（接戦の材料）。束の回し方 = `C:/xgear_tools/bb_run.sh <名前> <種> <編成> "<cvar>" <番号>`（裏で起こして同じターンの前景で `wait_job.py`）。
> **罠（段 8 で踏んだ）**: 乱数の偏りが大きいと、ほかの原因（巡回の向き）が隠れる = 1 つ直したら同じ計器でもう一度見る / 陰性対照は「点が動く類」と「記録の行だけ動く類」を分けて書く / 文字列の置き換えで閉じ括弧を数え間違えた（`"));` → `"), ECVF_Cheat);`）。

"""


def main():
    raw = open(P, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    a = "> 🔴 **現在地（2026-11-21 夜 / 完成フェーズ 段 7（磨き）を閉じた"
    if s.count(a) != 1:
        raise SystemExit("anchor %d" % s.count(a))
    if "段 7・段 8 を閉じた" in s:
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
