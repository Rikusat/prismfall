# -*- coding: utf-8 -*-
# tune8 4 回目 + Ric の追記（2026-12-12 15:07）の締めの記録: STATE・HANDOFF・GATES。行を足すだけ（HANDOFF は頭の 2 か所を書き換え）。
#   使い方: py -3 -X utf8 d20_records_r45.py "<ゲートの 1 行のまとめ（t8_4c）>"
import io
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
GATES4C = sys.argv[1]


def rd(rel):
    s = io.open(os.path.join(ROOT, rel), encoding="utf-8", newline="").read()
    return s.replace("\r\n", "\n"), "\r\n" in s


def wr(rel, s, crlf):
    io.open(os.path.join(ROOT, rel), "w", encoding="utf-8", newline="").write(s.replace("\n", "\r\n") if crlf else s)


def rep(s, a, b, cnt=1):
    assert s.count(a) == cnt, (a[:70], s.count(a))
    return s.replace(a, b)


# 1. STATE
rel = "tools/look/beta/tune8/STATE.md"
s, c = rd(rel)
s = s.rstrip("\n") + """

## [T8-R4] 2026-12-12 午後（操作の試作の 4 回目・Opus 5.5・ビルド t8_4a）

- Ric の判定の追記 = ロールごとの組（A・D・O = 80% / S = 100% / J = 90%）・巡航 1.0・周期の加速は不要・Space で 2.0 秒で最高速。
- C++ = `patches/r9_round4.py`（組 9〜11・xgear.CCProtoSet の既定 −1 = ロールごと・xgear.CCProtoRampSec・xgear.CCProtoPulse・見えの出し方 2 = 加速している間だけ・入の行を形ごとに・[CC-PROTO-SET]）。docs/86 N-14 = `d14`・`d17`。
- 測り（t8_4a・5 ロール）: `proto_4s_r0〜r4`（速さ）・`proto_4w_*`・`proto_4w3_*`・`proto_4wd_r1`（跳ね返り）・`proto_4e_*`・`proto_4ef_*`（縁）・`proto_4fx_r0`（画角）。表 = `proto/r4_series_table.md`・`proto/hits_r4.txt`・グラフ `proto/r4_series.jpg`。
- 監査（Opus・`net_audit_tune8_r4.md`）= 破っている 0・判断できない 1（N-13）→ ゲートで埋めた。網の世界の陰性対照 = `C:/xgear_tools/tune8/net_wit_4a`。
- ゲート（t8_4a）= 同じ種 8 本一致・入口 16/16・導線 44/44・形 A 3/3・チームの撃破 15/15・出荷・盤面 B 87・暗闇固定 85・盤面 A 131 fps。報告 §R4。

## [T8-R5] 2026-12-12 夕方〜夜（Ric の追記 15:07 = カメラの上げ幅を焼く・画素の基準・最後のビルド t8_4c）

- C++ = `patches/r10_cambake.py`（上げ幅を焼いた・H だけ）+ `r11_light_fixes.py`（4 回目の監査の軽い 4〜6）→ ビルド t8_4b → 監査（Opus・`net_audit_tune8_r4b.md`）= 破っている 0・判断できない 1・軽い 7 → `r12_text_fixes.py`（文だけ）→ ビルド t8_4c → 同じ役の読み直し = 通す。
- 確かめ: 焼いたカメラ = `proto_4cam_r0〜r4`（自機のアームの根が H で 15・35・30・40・20 cm）・版の札の証人 = `C:/xgear_tools/tune8/script_zn4c`（Dec 12 2026 18:08:20・t8_r6 とビット 80 刻みで違い 0）。
- 画素の基準: 道具の状態 A を直した（`d15`・`d15b`・`--skyt`）→ 昼 90 秒で撮り直した = 白飛びの芯 1.90%（線 1.5%）= **登録していない**（Ric の線の判定待ち = 報告 §R5 の P1）。夕焼け 180 秒 = 6.68%（ほかの 2 つの線も外れる）。枚 = `C:/xgear_tools/tune8/freeze_4c_t90`・`freeze_4c_t180`・数 = `proto/freeze_4c.md`。
- ゲート（t8_4c）= """ + GATES4C + """。報告 §R5。
- **Ric の判定待ち**（§R4 = Q1〜Q3・§R5 = P1・RUNBOOK BP105〜BP108）。
"""
wr(rel, s + "\n", c)

# 2. HANDOFF
rel = "HANDOFF.md"
s, c = rd(rel)
a = "> Last updated: **2026-12-12 昼（tune8 の続き = 操作の試作の 3 回目 = 済んで止まった・`tools/look/beta/tune8/REPORT_tune8.md` §R3）** / 前: **"
s = rep(s, a, "> Last updated: **2026-12-12 夜（tune8 の続き = 操作の試作の 4 回目 + Ric の追記〔カメラの上げ幅を焼く・画素の基準〕= 済んで止まった・`tools/look/beta/tune8/REPORT_tune8.md` §R4・§R5）** / 前: **2026-12-12 昼（3 回目・§R3）** / 前の前: **")
b = "> 🔴 **現在地（2026-12-12 昼 / tune8 の続き = 操作の試作の 3 回目"
assert s.count(b) == 1, s.count(b)
now = ("> 🔴 **現在地（2026-12-12 夜 / tune8 の続き = 操作の試作の 4 回目 + Ric の追記・Opus 5.5〔Fable の枠切れの後〕・枝 main・最後のビルド t8_4c）**: "
       "試作の 4 回目 = `xgear.CCProto 1` だけでロールごとの組（アサルト・ディフェンダー・オペレーター = 組 11〔最高速 = 組 4 の 80%〕/ サポート = 組 9〔100%〕/ ジャマー = 組 10〔90%〕）・"
       "Space = 止まった所から 2.0 秒で上限・着いたらその速さのまま・周期の加速なし（戻す = `xgear.CCProtoPulse 1`）・跳ね返り・W・無操作は 3 回目のまま。"
       "Ric の追記（15:07）= tune8 前半の決めることは全部 OK・カメラの上げ幅は既定に焼いた（切り替えは H だけ・`xgear.CCCamUpSet`・`xgear.CCRoleCamUp`・`xgear.CCCamUpAll` は外した）・"
       "画素の基準 = 撮る道具を直して撮り直した = 白飛びの芯 昼 1.90%（線 1.5%）= 登録していない（**Ric の線の判定待ち** = 報告 §R5 の P1・推し 2.0%）。ゲートまで済み。"
       "**Ric の判定待ち**（報告 §R4 = 決めること Q1〜Q3・§R5 = P1・確認部屋 = RUNBOOK BP105〜BP108）。🔴 エージェントは model opus を明示（Fable の枠切れ・リセット 2026-12-17 14:00）。"
       "途中の状態 = `tools/look/beta/tune8/STATE.md` の [T8-R4]・[T8-R5]。")
s = s.replace(b, now + "\n>\n" + b, 1)
a = "`xgear.CCCamUpSet 1`"
if s.count(a) == 1:
    s = s.replace(a, "`xgear.CCCamUpSet 1`（🔴 2026-12-12 15:07 に既定へ焼いた = この口は外した・H だけ）")
wr(rel, s, c)

# 3. GATES
rel = "tools/look/beta/board/GATES.md"
s, c = rd(rel)
s = s.rstrip("\n") + """

🔴 2026-12-12 夜（tune8 の続き = 操作の試作の 4 回目 + Ric の追記・報告 `tools/look/beta/tune8/REPORT_tune8.md` §R4・§R5・最後のビルド t8_4c）:
- 同じ種の基準は替わっていない（z3_det_*）。t8_4a = t84_*・t8_4c = t84c_* = 8 本とも同じ・8 本のログに `[CC-PROTO` 0。
- **運動の試作の速さの流れ（4 回目）** = `bash tools/look/beta/tune8/scripts/t8_proto_shot.sh <札> <役> <絶対パス>/tools/look/beta/tune8/scripts/r4_series.txt 70 "xgear.CCProto 1" 30` → `py -3 -X utf8 tools/look/beta/tune8/scripts/t8_r4_series.py <ue.log> …`（(a) 止まった所から Space だけ・(b) W で走っている所から・(c) W だけ・(d) 10 秒の揺れ・(e) W + Space・陰性対照 = 上限 + 1 m/s の写しで「着いた」が出ない）・グラフ `t8_r4_graph.py`。跳ね返りの表 = `walls.txt`・`walls3.txt`（+ ディフェンダーは `walls_d.txt` = 柵から 35 m）→ `t8_hits_roles.py 4w 4w3`。🔴 撮る間隔がランより長いと画 0 枚 = 撮る道具が rc 6（FAIL）を返す（測りの数には関わらない）。
- **画角の見え（xgear.CCProtoBoostFx）の確かめ** = 台本の中で UE の標準の命令 `getall CameraComponent FieldOfView` を打つ（台本は `GEngine->Exec` = どの命令でも打てる）= 描くのに使う値そのもの。自機 = XGearCCPawn_0。台本 `fx2.txt`。
- 🔴 **カメラの上げ幅は焼いた**（`RoleCamUpM` = A 0.15・D 0.35・S 0.30・O 0.40・J 0.20 m・H = `xgear.CCCamViewLow 1` で 0）。上げ幅を変える時は表の値を変えてビルドする。🔴 `scripts/cam_meas.txt`・`cam_settle.txt`・`t8_cam_gap.py` は外した口 `xgear.CCCamUpAll` を使う = 焼いた後は 5 つの段がどれも同じ値で撮れて「測れていない表」になる（監査 r4b 軽い 2）= そのままでは使わない。確かめ = `cam_h.txt`（getall SpringArmComponent RelativeLocation を H の前後と外した口の後に）→ `t8_cam_h.py`（自機 = XGearCCPawn_0・🔴 H の口は全部の機体のカメラに掛かる = 「H で動いた機体」で自機を決めない）。`[CC-CAM]` の行は「人が操る機体」の時だけ = 形 A のクライアントでは出ない（前から）。
- **証人のランの版の札** = サーバーの台本の始めの `[CC-SCRIPT-BUILD]`（運動のファイルをコンパイルした日時・出荷の版に無い）。`t8_zbits.py` = 2 つのログの札が同じなら赤・札が無ければ赤（札の無い t8_4b より前のログと比べる時だけ `--allow-nostamp`）。陰性対照 = 同じログを 2 回 → 「NG 同じ札」・返り 1。
- **画素の基準（`tools/xgear_cc_freeze.py`）**: 撮る状態 A に今の口を足した（空の時刻 90 = 昼・`xgear.CCNight 1`・`xgear.CCNightT -1`・`xgear.CCMorning 0`・終盤の暗闇・コアの輪・`xgear.CCCamViewLow 0`）+ 起動の命令にも空の時刻 90・`--skyt <秒>` で替える。2026-12-12 の昼の撮り = 白飛びの芯 1.90%（線 1.5%）= 登録していない（Ric の線の判定待ち）。夕焼け 180 秒は 3 つの線を外れる（決まりの線は昼の見えに合わせて作られている）。撮りは `Saved/Screenshots/XGearAuto/frame_*` を上書きする = 残す枚は撮った後すぐ別のフォルダへ写す。框の数の計算（類の地図）は 1 回 2 分を越える = 前景で待つか、裏へ回った時は終わってからゲートを始める（fps のゲートに重ねない）。
- 形 A の自機の戻しのうち「接触」（bot とぶつかった所）はランごとに 0〜23 回（過去 24 本）= 揺れの帯。見る所は「その他」と「入力の欠け」が 0 である事。
"""
wr(rel, s + "\n", c)
print("d20 ok")
