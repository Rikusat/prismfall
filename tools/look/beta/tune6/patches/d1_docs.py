# -*- coding: utf-8 -*-
# tune6 段 1〜3 の記録: GATES.md（同じ種の基準 z3・暗闇に固定した盤面 B・材を作る 1 本・点滅の数え）/ RUNBOOK（確認部屋 BP55〜BP63）/ HANDOFF（現在地）/ STATE（批評の流れが未了）
import io
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))


def rd(p):
    return io.open(os.path.join(ROOT, p), encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(os.path.join(ROOT, p), "w", encoding="utf-8", newline="").write(s)


# ---- GATES ----
p = "tools/look/beta/board/GATES.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
assert "z3_det_" not in s
add = [
    "",
    "🔴 2026-12-11（tune6 = docs/78 §5z-31・docs/80 §13.24・報告 `tools/look/beta/tune6/REPORT_tune6.md`）:",
    "- 🔴 **同じ種の基準が替わった**（段 1 = 石積みの低い壁〔遮蔽〕16 基の撤去 + それに伴う経路の引き直し = 盤面の当たりと bot の道が変わった）: 新しい基準 = `z3_det_g`・`j`・`l`・`m`・`n`・`o`・`p`・`q`（命令は z2 の時と同じ）。前の基準 `z2_det_*` は、壁の在る盤面（`design_c2p.LOWWALLS = True` + 前の配置ファイル `tools/look/beta/tune6/walls/cc_halo_b_before.txt` + content 17・18）でだけ一致する = 今の盤面で z2 と比べると 1 行目から違う（退行ではない）。回し方 = `bash tools/look/beta/tune5/scripts/det1.sh <名前> <種> \"<命令>\" z3_det_<k>`。",
    "- 閉じのゲート（最後のビルド t6_s3f・content t6_s2c）: 導線 44 / 44・形 A 3 / 3（クライアントのログに [CC-DARK]・[CC-THUNDER] の行・サーバー 0）・入口 16 / 16・チームの撃破 15 / 15・出荷のコンパイル 成功・同じ種 8 本（t6c_*）とも z3_det_* と文字まで同じ・盤面 B 既定 12 / 12（最小 87.0 fps）・**盤面 B 暗闇に固定 12 / 12（最小 86.0 fps・線 75）**・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅。",
    "- **盤面 B を暗闇に固定して 1 回**（空・光・暗闇の値に触った時に足す）: `XGEAR_RUN_BY=cc bash tools/look/beta/board/sf_fix.sh 400 <札>`（= `xgear.CCSkyT 400`・390 以上 = 暗闇・約 22 分）→ `C:/xgear_tools/board/gate_runs_cck_<札>.txt` の性能の行 ≥ 75。証人 = 最後のランのログに `[CC-DARK] 終盤の暗闇 真っ暗`。",
    "- **空の材（電光の輪 M_CC_NeonRing・稲光 M_CC_Lightning・MPC_XGearCCDark）は普通の content の工程に入っていない** = `bash tools/look/beta/tune6/scripts/dark_assets.sh <札>`（tools/ue/27_build_cc_dark.py・約 40 秒・done の行 = made 2・end 1・err 0）。無い時: 輪 = 盤面に焼いた材（M_CCK_<盤面>_NEON_*）で出る + ログ `[CC-RING] 🔴` / 稲光 = 出ない（暗闇だけ）+ ログ `[CC-DARK] 🔴`。🔴 content 18 を回した後は、輪が出ているかを 1 枚撮って確かめる（材は 18 が作り直す材の表 MPC_XGearCCKit を読む）。配る版 = `py -3 -X utf8 tools/ue/pkg_config.py --cook-sky`（必ず Cook する置き場に /Game/XGear/CC/Sky・足した）。",
    "- **稲光の点滅の数え**（稲光の予定・明るさ・埋めの光に触った時）: bot の試合 `bash tools/look/beta/tune6/scripts/t6_match_shot.sh <札> 0 \"xgear.CCDarkNow 1, xgear.LBParam DkLogEnv=1\" 125 80 50 1.0` → `py -3 -X utf8 tools/look/beta/tune6/scripts/t6_flash_check.py C:/xgear_tools/tune6/match_<札>/ue.log [--peak <稲光の山の枚> --base <稲光なしの枚>]`（F1 1 秒の窓に山 ≤ 3・F2 山の間 ≥ 0.38 秒と稲光の間 ≥ 2 秒・F3 上がり ≤ 30 / 秒と下がり ≤ 8 / 秒・F4 埋めの光の倍率 ≤ 4.5・F5 山の枚の白い画素 ≤ 3%）。陰性対照 = 命令に `xgear.CCDarkRigFast 1` を足したランが `--expect-bad` で落ちる事。",
    "- **框のリグの「A に戻す」に足す口**（`tools/look/beta/tune6/scripts/t6_cap.sh` は入れてある）: `xgear.CCSkyT -1|xgear.CCDark 1|xgear.CCDarkNow 0|xgear.CCDarkLevel 1|xgear.CCDarkLamp 1|xgear.CCDarkBolt 1|xgear.CCDarkRigFast 0|xgear.CCCoreRing 1|xgear.CCRingRed 0|xgear.CCRingSplit 0|xgear.CCGlowHold -1`。稲光を決まった瞬間で撮る = `xgear.LBParam DkHoldEnv=<0〜1>:DkHoldAz=<方角>`。暗闇だけ（稲光なし）= `xgear.CCDarkNow 2|xgear.CCDarkBolt 0`。",
    "- 壁の撤去のような盤面の当たりを変える回: 射線は目の並びが変わる（経路の上の目が動く）= `tools/c2n/kit/ue_sight_diff.py` は比べられない → `tools/look/beta/tune6/scripts/t6_sight_cmp.py <前> <後>`（位置が同じ目どうしの線で 新しく通る / 後だけ遮られた）。置いた物の差 = `scripts/t6_inst_diff.py <前の build.json> <後>`。🔴 「前」の射線の書き出しと框は content の前にしか取れない。",
    "- 🔴 置き場の PNG を名前の型で消す・動かす台本（`board/cap.sh`・`run_night_read.py`・`ui/run_glass.sh`・`ui/run_flow_shot.sh`）は、Ric 2026-12-08 の決まりに当たる = この回は写し（`tune6/scripts/t6_cap.sh`・`t6_match_shot.sh` = 始まりの印より新しい物だけ写す）を使った。",
    "",
]
s = s.rstrip("\r\n") + nl + nl.join(add)
wr(p, s)

# ---- RUNBOOK ----
p = "RUNBOOK_Ric.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
assert "BP55" not in s
L = s.split(nl)
i = [k for k, l in enumerate(L) if l.startswith("| BP54 |")]
assert len(i) == 1
rows = [
    "| BP55 | 🔴 tune6 段 1（Ric 2026-12-11・報告 `tools/look/beta/tune6/REPORT_tune6.md` §1）: 盤面を走る（中央レーン・側面の道・サブ拠点の前・中州）| 石積みの低い壁（遮蔽）が**無い**か（16 基を外した）。空いた床に継ぎ目・浮いた影・見えない当たりが無いか。画 = `tools/look/beta/tune6/walls/walls_before_after.jpg`・上からの印 = `walls_top_marked.jpg`。戻す = 設計の口 `design_c2p.LOWWALLS = True` + content（CC に頼む）|",
    "| BP56 | 同: コアの内部へ入る | 内部の遮蔽 4 基が**残っている**か（Ric 03:24 の例外）|",
    "| BP57 | 🔴 段 2: コアを取る・取られる・取り合う（bot の試合か、確認部屋で `xgear.CCMarkState 1`〔青〕/ `2`〔赤〕/ `3`〔取り合い〕）| コアの**結晶は白いまま**で、**輪 2 本**（頂の上・外を巻く輪）が色を出すか。光り方 = ネオン管（細い白い芯 + 色のにじみ）に見えるか。昼・夜・暗闇で読めるか。画 = `tune6/ring/ring_sky_states.jpg`。前へ = `xgear.CCCoreRing 0` |",
    "| BP58 | 同: 赤の値を決める（確認部屋で `xgear.CCMarkState 2` のまま）| `xgear.CCRingRed 0`（#ff4a6a = 案）/ `1`（#ff3046）/ `2`（#ff5a36）。🔴 CC の目では、0 は昼の空で桃に寄る・1 がいちばん赤い・2 は芯が橙に寄る。画 = `ring/ring_red_candidates.jpg` |",
    "| BP59 | 同（案）: `xgear.CCRingSplit 1` + `xgear.CCMarkState 3` | 取り合いの間、頂の輪は元の色・外の輪だけ揺れる形（参照の画の 2 色の輪に近い）が良いか。既定は 2 本とも揺れる。画 = `ring/ring_split.jpg` |",
    "| BP60 | 🔴 段 3: 確認部屋で **`xgear.CCDarkNow 1`**（4 秒後に入りの稲光 → 10 秒で真っ暗）。すぐ真っ暗 = `xgear.CCDarkNow 2`。戻す = `xgear.CCDarkNow 0` | 「今までのポップな世界から一変」に見えるか。入りの 10 秒は長い・短い。月と星が無いか。地平線で**青と赤の稲妻が交わる**か（6 秒前後おき・向きは順に回る・マウスを上げなくても見えるか）。前の夜へ = `xgear.CCDark 0` |",
    "| BP61 | 同: 暗さを決める | `xgear.CCDarkLevel 0`（もっと暗い）/ `1`（既定）/ `2`（少し明るい）。床と壁の輪郭が、稲光の無い間も**かろうじて**読めるのはどれか。細かく = `xgear.LBParam DkKeyLux=<lx>`（既定 0.2）。画 = `tune6/dark/dark_levels.jpg` |",
    "| BP62 | 同: ランタンを決める | `xgear.CCDarkLamp 1`（弱めて灯す = 既定）/ `0`（消す）/ `2`（夜のまま）。結晶の明るさ = `xgear.LBParam DkGemK=<倍率>`（既定 0.12）|",
    "| BP63 | 同: bot の試合を終盤まで（8:00 の試合の残り 1:40 から。短く見る = 確認部屋の口のまま試合へ）・自チーム青と赤（`xgear.CCTeamColor 1` / `2`）| 暗闇の中で**敵・味方・弾・スキル・コアの輪**が読めるか。稲光で画面がまぶしくないか・ちらつきが気にならないか。コアの中の床が持ち主の色に染まりすぎないか。稲光を切る = `xgear.CCDarkBolt 0`。🔴 雷の音はまだ無い（渡す口だけ）。画 = `dark/dark_teams.jpg`・`dark/dark_entry_seq.jpg` |",
]
L[i[0] + 1:i[0] + 1] = rows
wr(p, nl.join(L))

# ---- HANDOFF ----
p = "HANDOFF.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
a = "> 🔴 **現在地（2026-12-11 未明 / 色の決まりの改め = 実際のチームの色"
assert s.count(a) == 1
new = ("> 🔴 **現在地（2026-12-11 朝 / tune6 = 盤面の物の撤去・コアの輪・終盤の暗闇・Fable 5.2・枝 main・最後のビルド t6_s3f・content t6_s2c）**: Ric 2026-12-11 03:04 の指示（docs/78 §5z-31・docs/80 §13.24）の段 1〜3 = ゲートまで済み。"
       "① 石積みの低い壁（遮蔽）16 基を外した（コアの内部 4 基は残す・`design_c2p.LOWWALLS`）= 🔴 同じ種の基準は `z3_det_*` へ ② コアの結晶は既定の色のまま・持ち主と取り合いの揺れは輪 2 本（電光の輪・`xgear.CCCoreRing`・赤の候補 `xgear.CCRingRed`）"
       "③ 残り 1:40 から 10 秒で真っ暗 + 地平線の青と赤の稲光（`xgear.CCDark`・`CCDarkLevel`・`CCDarkNow`・音へ渡す口だけ）。空の材 = `dark_assets.sh`（普通の content の工程の外）。"
       "続き = 追記の段 4（HUD の刷新・docs/94 §2.14）→ 段 5（5 対 5 の調査 RESEARCH_5v5.md・DESIGN_redeem.md の改め・実装なし）→ 報告と RUNBOOK を書いて止まる。記録 = `tools/look/beta/tune6/STATE.md`・報告 = `tools/look/beta/tune6/REPORT_tune6.md`・ゲート = `tools/look/beta/board/GATES.md` の末尾。" + nl + nl)
s = s.replace(a, new + a.replace("🔴 **現在地", "前の現在地").replace("> 前の現在地", "> 前の現在地", 1), 1)
wr(p, s)

# ---- STATE: 批評の流れが未了 ----
p = "tools/look/beta/tune6/STATE.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
a = "## 次の 1 手"
assert s.count(a) == 1
s = s.replace(a, "🔴 未了（段 2〜4 をまとめて 1 回）: 批評の流れ（docs/93 §3 = 基準を先に書く → 記憶の無い批評役が目隠しで採点 → 陰性対照と陽性対照 → 敵役 1 人）。UE のジョブが走っていない時に回す。回さなかった時は報告に「回していない」と書く。" + nl + nl + a)
wr(p, s)
print("d1_docs ok")
