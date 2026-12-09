# -*- coding: utf-8 -*-
# tune4 の閉じ（最後のビルド t4_3d = コード ae5819c1）: STATE [T4-18]・GATES.md の tune4 の節・docs/59 C-383 ⑧（形 A の D-i1 の証拠）・docs/97 §8h（同）・HANDOFF の現在地。
# 1 回だけ当てる台本（最後に書けたかを数える）
import io


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def rep1(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


FORMA = ("閉じの形 A のゲート（`C:/xgear_tools/board/gate_forma_t4_fin4`・t4_3d）で起きた = サーバーの bot のジャマーが F（試合 56.90）→ 6.01 秒後に右クリックの透明へ続いた"
         "（壁の時計 18:07:13.439 → 19.450）→ クライアントが 0.39 秒後（19.842）に右クリックへ倒した（倒した数 1 = 続いた数 1・F は F と見分けた）。F だけの回はこの試合に無い = 形 A での F だけの終わりは未確認")

# ---- docs/59 C-383 ⑧ ----
p = "docs/59_Candidate_Ledger.md"
s = rd(p)
s = rep1(s, "組は試合の秒・チーム・ロールで作る（監査 j の判断できない 1）/ ",
         "組は試合の秒・チーム・ロールで作る（監査 j の判断できない 1）→ " + FORMA + " / ")
wr(p, s)

# ---- docs/97 §8h ----
p = "docs/97_SFX_Record.md"
s = rd(p)
s = rep1(s, "録音の表の写し = `tools/look/beta/tune4/rec_tables_rmb.md`。",
         "録音の表の写し = `tools/look/beta/tune4/rec_tables_rmb.md`。形 A（D-i1）: " + FORMA + "。")
wr(p, s)

# ---- STATE [T4-18] ----
p = "tools/look/beta/tune4/STATE.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
assert "## [T4-18]" not in s
L = [
    "",
    "## [T4-18] 閉じのゲート（最後のビルド t4_3d = コード ae5819c1・監査 k を通した網のまま）",
    "",
    "- 入口 `gate_entry_t4_fin4` = ✅ 16 / 16 + 陰性対照 2 つ。世界の始めの証人の行 = 試合 1 の後に「下げの窓の終わり 126.8・バリアの記録 16」・試合 2 の後に「101.6・16」を消した（前の作りなら試合 2 は最初の大事な音から 126.8 秒まで下げたまま）・世界の出来事の 30 秒の行はどの世界も 0 秒から。",
    "- 導線 `gate_flow_t4_fin4` = ✅ 43 / 43。",
    "- 形 A `gate_forma_t4_fin4` = ✅ 3 / 3。役の道具（`--build-after \"2026-12-10 02:13\"`）= ① ランはビルドより後 ✅・④ サーバーの音の側の行 0（クライアントの証人 10）✅。②（分身を撃った音）・③（ドローンに狙われた本人）は 🔴 = この試合に場面が無い（分身を割った知らせ 2 は間隔の内 1・手元の音のログの口なし）= 形 A のゲートの構成どおり。",
    "  - 🔴 監査 j の判断できない 1（形 A の D-i1）がこのランで起きた: サーバーの bot のジャマーが F（試合 56.90）→ 6.01 秒後に右クリックの透明へ続いた → クライアントが壁の時計で 0.39 秒後に右クリックへ倒した（倒した数 1）→ docs/59 C-383 ⑧・docs/97 §8h。",
    "- チームの撃破 `gate_teamkill_t4_fin4` = ✅ 15 / 15。",
    "- 同じ種（最後のビルド）: g・j・l・m・n・o・p・q の 8 本とも基準と文字まで同じ（`det_t4w_*`）。",
    "- 出荷のコンパイル `gate_ship_t4_fin4` = 成功。注意 23 行 = 前の 10 行（XGearCCCfg 6・XGearCCGameMode 3〔行が 24 ずれただけ〕・XGearCCHUD 1）+ 今回作り直されたファイルの前からの 13 行（網のヘッダを変えた = 読むファイルが全部作り直された）。23 行とも tune4 より前の行（git blame のいちばん新しい日付 2026-11-24）= tune4 が足した注意 0。",
    "- 盤面 B `t4_cck_fin4` = ✅ 12 / 12・最小 87.0 fps（tune3 の最後 86.0・t4_1i 87.0）/ 盤面 A `t4_cc_fin4` = ✅ 14 / 14・最小 131.0 fps。",
    "- 網の道具 ✅ 全部の行が線の内・陰性対照 42 / 42。",
    "- 重さ（手元のゲームスレッド・ロール別と右クリックの音）: B3c（t4_3c）平均 0.0677 ms・最大 1.37 ms（0.5 ms を越えたフレーム 1 = 音の部品 1 とループの枠 1 を作ったフレーム）/ Di1d（t4_3d）平均 0.0648 ms。",
    "- 形 A の台本 `go.sh`・録音の台本 `role_rec.sh`（リポジトリの外 `C:/xgear_tools/tune4/`）を記録として `tools/look/beta/tune4/scripts/` へ写した。",
    "- 報告 = `tools/look/beta/tune4/REPORT_tune4.md`。この後 = Ric の判定を待って止まる。",
]
if not s.endswith(nl):
    s += nl
s += nl.join(L) + nl
wr(p, s)

# ---- GATES.md ----
p = "tools/look/beta/board/GATES.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
assert "2026-12-10（tune4" not in s
G = [
    "",
    "🔴 2026-12-10（tune4 + 追記 3 つ・docs/78 §5z-24〜27 予定・報告 `tools/look/beta/tune4/REPORT_tune4.md` §12）:",
    "- 既定 = tune3 と同じ（`xgear.CCTune 255`・`xgear.CCTuneB 15`）+ `xgear.CCVoKillTeam 1`（撃破のアナウンスをチームで共有）・`xgear.CCMatchCue 1`（試合の合図）・`xgear.CCRoleSfx 1`（ロール別と右クリックの音）。同じ種は tune3 の 8 組（`z_det_g`・`j`・`l`・`m`・`n`・`o`・`p`・`q`）のまま = tune4 は試合を変えない。"
    "🔴 C-381: UE の型（USTRUCT・UCLASS・UENUM・UFUNCTION）を 1 つ足すと同じ種がずれる = 網の器は平たい UPROPERTY で（docs/59 C-381）。",
    "- 最後のビルド t4_3d（コード ae5819c1）: 入口 16 / 16 + 陰性対照 2・導線 43 / 43・形 A 3 / 3・チームの撃破 15 / 15・同じ種 8 本 ✅・出荷のコンパイル 成功（注意 23 行 = 全部 tune4 より前の行）・盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 42 / 42）。",
    "- **入口のゲート（tune4 段 2）**: `bash tools/look/beta/board/gate_p3a.sh entry <札>` = 世界を 5 回読む（タイトル → 確認部屋 → タイトル → 設定 → 試合 1 → リザルト → タイトル → 試合 2 → リザルト → タイトル）→ `tools/net/xgear_entry_check.py`（16 行 + 陰性対照 2）。",
    "- **チームの撃破（形 A）**: `bash tools/look/beta/board/gate_p3a.sh teamkill <札>` → `tools/net/xgear_teamkill_check.py`（15 行・前の形 `--old`・知らせの順 `--lag-rig=+` / `-`）。",
    "- **ロール別・右クリックの音を触った時に足す**: 台本 `py -3 -I -X utf8 tools/audio/xgear_role_script.py <台本> --roles <役 0〜4> [--foe]` → 録音 `bash tools/look/beta/tune4/scripts/role_rec.sh <札> <台本> <秒>`（写し = `C:/xgear_tools/tune4/role_rec.sh`）→ `py -3 -I -X utf8 tools/audio/xgear_role_rec.py C:/xgear_tools/tune4/role_<札>`"
    "（口 0 → 2 → 1 を同じランの中で・口 2 の区間が録音で完全に 0・口 1 に前の当て先の音 0）/ 形 A = `py -3 -X utf8 tools/net/xgear_role_net_check.py <形 A のラン> --build-after \"<ビルドの時刻>\" --want misfire|warn`（④ = サーバーの音の側の行 0）。",
    "- 🔴 **世界をまたぐ音の静的な値を触った時に足す**: 同じ地図を `open` で開き直す台本（`tools/look/beta/tune4/scripts/role_Li1.txt`・`role_Lj3.txt`）をログだけの `bash tools/look/beta/tune4/scripts/role_log.sh <札> <台本> <秒> \"xgear.CCPreSec 60\"` で回し、"
    "世界 2 の音の行と証人の行 `世界の始めに前の世界の時刻を消した` を見る（CC の音の確かめは 1 プロセス 1 世界 = 世界の時刻の残りが出ない・入口のゲートは音を見ない）。",
]
s = s.rstrip("\r\n") + nl + nl.join(G) + nl
wr(p, s)

# ---- HANDOFF ----
p = "HANDOFF.md"
s = rd(p)
s = rep1(s, "> Last updated: **2026-12-08 夜（", "> Last updated: **2026-12-10 未明（tune4 + 追記 3 つ = 全部済んで止まった・`tools/look/beta/tune4/REPORT_tune4.md`）** / 前: **2026-12-08 夜（")
H = ("> 🔴 **現在地（2026-12-10 未明 / tune4〔docs/78 §5z-24〕+ 追記 3 つ〔§5z-25 試合の合図・§5z-26 ロール別の銃声とスキルの音 32 本・§5z-27 右クリックの音 9 本 = Ric が後で docs に置く〕= 全部済んで止まった = Ric の実走と判定待ち・Opus 5.5・枝 main・最後のビルド t4_3d）**: "
     "報告 = `tools/look/beta/tune4/REPORT_tune4.md`（Ric が決めること = §3 の 7 件・どれも口で戻せる）。記録 = `tools/look/beta/tune4/STATE.md`（[T4-0]〜[T4-18]）。聴く順 = RUNBOOK BP8〜BP27。網の監査 = a〜k（最後 = k 通す）。"
     "閉じのゲート（t4_3d）= 入口 16/16・導線 43/43・形 A 3/3・チームの撃破 15/15・同じ種 8 本 同じ・出荷 成功・盤面 B 12/12（87.0 fps）・盤面 A 14/14（131.0 fps）・網の道具 ✅ 42/42。")
T = ("> 🔴 **この回の教え（次の人へ）**: ① 世界の時刻を静的な値に持つと、世界が替わった後に前の値で判断する（2 試合目に大事な音の下げが戻らない・被弾の音が鳴らない = 前から在った）= 世界の始めに消して証人の行を出す。確かめは同じ地図を `open` で開き直す台本（`tools/look/beta/tune4/scripts/`）。"
     "② UE の型を 1 つ足すと同じ種の試合がずれる（C-381）= 網の器は平たい欄で。③ 直しの台本は名前が空いているかを見てから書く（前の回の p4r.py を上書きした）。④ 網の道具をパイプでつないで && で進まない（🔴 を見落とす）。")
N = ("> **次の 1 手**: Ric の判定（REPORT §3 の 7 件）→ Ric が docs/78 §5z-25〜27 を置いたらコミットする → 答えの範囲で次の回。持ち越し = docs/59 C-380（tune4 段 1・2）・C-381（同じ種が通し番号に依る = 直すと基準を全部作り直す）・C-382（ロール別の音）・C-383（右クリックの音）。")
anchor = "> 🔴 **現在地（2026-12-09 昼 / tune3"
assert s.count(anchor) == 1
nl2 = "\r\n" if "\r\n" in s else "\n"
s = s.replace(anchor, H + nl2 + T + nl2 + N + nl2 + ">" + nl2 + anchor)
wr(p, s)

# ---- 書いた後に数える ----
c59 = io.open("docs/59_Candidate_Ledger.md", encoding="utf-8").read()
c97 = io.open("docs/97_SFX_Record.md", encoding="utf-8").read()
cst = io.open("tools/look/beta/tune4/STATE.md", encoding="utf-8").read()
cga = io.open("tools/look/beta/board/GATES.md", encoding="utf-8").read()
cho = io.open("HANDOFF.md", encoding="utf-8").read()
checks = [("docs/59 ⑧ 形 A", "gate_forma_t4_fin4" in c59), ("docs/97 形 A", "gate_forma_t4_fin4" in c97), ("STATE [T4-18]", cst.count("## [T4-18]") == 1),
          ("GATES tune4", "2026-12-10（tune4" in cga), ("HANDOFF 現在地", "現在地（2026-12-10 未明 / tune4" in cho and "Last updated: **2026-12-10 未明" in cho)]
for nm, ok in checks:
    print(("✅ " if ok else "🔴 ") + nm)
assert all(ok for _n, ok in checks)
