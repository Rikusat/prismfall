# -*- coding: utf-8 -*-
# docs/78 §5z-29 の閉じの文（ゲートの後・確かめた数だけ）: docs/86（被弾の向きの行は前回・今回は衛星攻撃 v2 の行と §10 の注）・docs/59 C-381 の閉じ・GATES・HANDOFF・STATE [T5-7]・docs/97 の口の行
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = {}


def load(rel):
    if rel not in OUT:
        t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
        OUT[rel] = [t.replace("\r\n", "\n"), "\r\n" in t]
    return OUT[rel][0]


def idx(rel, start):
    L = load(rel).split("\n")
    hits = [i for i, l in enumerate(L) if l.startswith(start)]
    assert len(hits) == 1, (rel, start[:40], len(hits))
    return L, hits[0]


def after_line(rel, start, new_lines):
    L, i = idx(rel, start)
    L[i + 1:i + 1] = new_lines
    OUT[rel][0] = "\n".join(L)


def line_append(rel, start, add, table=False):
    L, i = idx(rel, start)
    if table:
        assert L[i].endswith("|")
        L[i] = L[i][:-1].rstrip() + add + " |"
    else:
        L[i] = L[i] + add
    OUT[rel][0] = "\n".join(L)


def rep(rel, a, b):
    s = load(rel)
    assert s.count(a) == 1, (rel, a[:50], s.count(a))
    OUT[rel][0] = s.replace(a, b)


GATES_LINE = ("閉じのゲート（最後のビルド t5_f3c = コード da59482f）: 入口 16 / 16 + 陰性対照 2・導線 44 / 44（新しい行 = 試合の外の fps の上限）・形 A 3 / 3（役の道具 ①④⑤ ✅・クライアントに fps の上限の行 0・分身の名札の違い 0）・"
              "チームの撃破 15 / 15・同じ種 = 新しい基準 8 本（z2_det_g・j・l・m・n・o・p・q）がどれも 2 回目と文字まで同じ・出荷のコンパイル 成功（注意 14 行 = 全部 2026-11-24 以前）・"
              "盤面 B 12 / 12（最小 85.0 fps・前 87.0）・盤面 A 14 / 14（最小 131.0 fps）・網の道具 ✅（陰性対照 43 / 43）")

# ---------------- docs/86 ----------------
line_append("docs/86_CC_Network_Design.md", "| 🔴 衛星攻撃 v2（§5z-17",
            "。🔴 §5z-29（2026-12-10・C-381 の直し・網の監査 f1 L-f2）: 対象の並びと散らす角の番号は、UE の通し番号でなく試合の中で決まる番号 `AXGearCCPawn::DetSerial`（機体 = 試合の始めに並べた順 1〜・分身 = 1000 + 作った順・サーバーだけ・複製しない）。帰結 = 対象の並びは本物が先・分身が必ず後 / 散らす角の余り（番号 % 7）は、本物の機体では出撃の並びで決まる（先に分かる値）。効くのはドローンが分身を追っている間の輪だけ = 今は記録だけ（直すなら番号を混ぜる = 同じ種の基準を取り直す = Ric の判定）", table=True)
after_line("docs/86_CC_Network_Design.md", "🔴 **tune4（2026-12-09・docs/78 §5z-24・監査 tune4_a 直-1）で上", [
    "",
    "🔴 **§5z-29（2026-12-10・C-381 の直し）**: 上の「USTRUCT などを足すと同じ種がずれる」は、既定では起きなくなった。試合の計算の余りと並び（影分身の狙いの揺れ % 97・衛星攻撃 v2 の散らす点の角 % 7・衛星攻撃の対象の並び・味方の HP の表の並び・台本 19）を、試合の中で決まる番号 `AXGearCCPawn::DetSerial`（機体 = `Begin` と途中参加で並べた順 1〜・分身 = 1000 + 作った順・サーバーだけの普通のメンバー・複製しない）へ替えた（口 `xgear.CCDetSerial` 1 既定 / 0 = 前の作り = 前の基準 z_det_* と突き合わせる用）。"
    "証拠 = 使わない USTRUCT を 1 つ足したビルド（実験 t5_f3x）で、既定は新しい基準 z2_det_p と文字まで同じ・口 0 は前の基準と t=50 秒でずれた（陽性対照）。基準は z2_det_g・j・l・m・n・o・p・q（前の z_det_* は残してある）。網の監査 = `tools/look/cc_final/net_audit_tune5_f1.md`。",
    "🔴 **試合の外の画面の fps の上限（§5z-29 段 2・`xgear.CCMenuFps` 既定 60）**: 手元の HUD だけ（描かないサーバーは触らない）・網と規則に触れない。形 A のクライアント（直にサーバーへ繋ぐ）は画面の段が動かない = 上限は付かない（gate_forma_t5f_fin = クライアントの行 0）。タイトルから繋ぐ導線（P5）を作る時は、クライアントの段を誰が「試合」へ動かすかを決める（決めないと試合の中に上限が残る）。",
])

# ---------------- docs/59 C-381 ----------------
line_append("docs/59_Candidate_Ledger.md", "### C-381 [網・同じ種・持ち越し = tune4・2026-12-09]",
            " → ✅ **閉じた（2026-12-10・docs/78 §5z-29 段 3・Fable の回）**: 余りの 2 か所と並べる 3 か所と衛星攻撃の発数の鍵を、試合の中で決まる番号 `DetSerial`（機体 = 並べた順 1〜・分身 = 1000 + 作った順・サーバーだけ・複製しない）へ（`XGearCCSkills.cpp` の `XGearCCDetNum`・`XGearCCDetLess`・口 `xgear.CCDetSerial` 1 既定 / 0 = 前の作り）。"
            "証拠 = 口 0 は前の基準 z_det_p と文字まで同じ / 既定は t=50 秒から別の試合（狙いどおり）/ 使わない USTRUCT を 1 つ足したビルド（t5_f3x・コミット 2e6684e4 → 戻し d4ac303b）で、既定は新しい基準と文字まで同じ・口 0 は前の基準とずれた（機体 0 の HP 508.13 → 464.15 = tune4 の実験と同じ値 = 陽性対照）。"
            "新しい基準 = z2_det_g・j・l・m・n・o・p・q（どれも 2 回目が文字まで同じ・前の z_det_* は消していない = 前の仕様との鎖は口 0 で突き合わせられる）。番号の証人の行 `[CC-DET]`（同じ起動の 1 試合目と 2 試合目で並びが同じ = gate_entry_t5f_fin）。"
            "残り（網の監査 f1）= ① 衛星攻撃の対象の並びが「本物が先・分身が後」・散らす角の余りが本物では出撃の並びで決まる（docs/86 §6・記録だけ・直すなら番号を混ぜる）/ ② bot の写しの Id・手元の見えと音は通し番号のまま（同じかどうかと鍵にだけ使う = 試合の計算の値に入らない）/ ③ 前のゲートの台本 `gate_p3a.sh det`・`detn` は前の基準の名前のまま（閉じでは使っていない = `det_seed.sh … z2_det_<k>` を使う）。")

# ---------------- GATES ----------------
after_line("tools/look/beta/board/GATES.md", "- **網に値を足した時に足す**（N-13）", [
    "",
    "🔴 2026-12-10（docs/78 §5z-29 = フリーズの調べ・試合の外の fps の上限・C-381 の直し・報告 `tools/look/beta/tune5/REPORT_tune5_freeze.md`）:",
    "- 🔴 **同じ種の基準が替わった**（C-381 の直し = 試合の計算に UE の通し番号を使わない）: 新しい基準 = `z2_det_g`（種 1・`xgear.CCTune 0`）・`z2_det_j`（種 1・`xgear.CCTune 127`）・`z2_det_l` / `z2_det_m`（種 1 / 2・`xgear.CCTuneB 3, xgear.CC5tP PanelShape=0`）・`z2_det_n` / `z2_det_o`（種 1 / 2・`xgear.CCTuneB 7, xgear.CC5tP PanelShape=0`）・`z2_det_p` / `z2_det_q`（種 1 / 2・既定）。回し方 = `bash tools/look/beta/tune2/det_seed.sh <名前> <種> \"<命令>\" z2_det_<k>`。"
    "前の基準 `z_det_*` は残してある = 前の作りと突き合わせる時は命令に `xgear.CCDetSerial 0` を足す（t5_f3c で `z_det_p` と文字まで同じ）。🔴 これからは USTRUCT・UCLASS などを足しても、既定の同じ種はずれない（ずれたら型の数でなく、本当の変更を疑う）。",
    "- " + GATES_LINE + "。",
    "- **導線のゲートは 44 行**（足した 1 行 = 試合の外の画面だけ fps の上限: 付けた → 試合へ入った回数 = 試合へ戻した回数・戻した時に効いている `t.MaxFPS` = 付ける前の値。陰性対照 = 「試合 へ 戻した」の行を 1 つ消した写しで ❌）。🔴 「タイトルの間の重さ frame_ms」の行は、上限が付いている間は上限の長さ（60 = 16.67 ms）を写す = 描く重さは game_ms・render_ms・gpu_ms で読む。",
    "- **PC ごと止まった・電源が落ちた時**: 裏の記録 `py -3 -X utf8 tools/diag/xgear_freeze_mon.py`（1 秒 1 行・行ごとに fsync・重さ 0.2〜0.4%・止める = 出力のフォルダに `stop`）を、CC のゲートの間も回しておく → 読む = `py -3 -X utf8 tools/diag/xgear_freeze_read.py <フォルダ> --win \"名前=HH:MM:SS-HH:MM:SS\"`（docs/59 C-386）。",
    "- **自機の主射撃の音が出口に出ているかを測る**: 台本 `tools/look/beta/tune5/scripts/t5_shot.txt`（5 ロールで順に撃つ）→ `bash tools/look/beta/tune5/scripts/rep_rec.sh <札> <台本> 85` → `py -3 -I -X utf8 tools/audio/xgear_shot_rec.py C:/xgear_tools/tune5/rep_<札>`。製品の導線の本物の試合 = `scripts/rep_flow.sh`（`xgear.CCFlowRig 1` = ロール選択で 5 = ジャマー）。🔴 拠点の区画の中からは撃てない = 台本で自機を外へ置く。",
])

# ---------------- docs/97 の口の行 ----------------
after_line("docs/97_SFX_Record.md", "| `xgear.CCSfxRepTest` | 0 | — |", [
    "| `xgear.CCMenuFps`（音の口ではない・docs/78 §5z-29）| 60 | 0 | 試合の外の画面（タイトル・試合の用意・設定・ロール選択・リザルト）の fps の上限。0 = 付けない（前の作り）|",
])

# ---------------- HANDOFF ----------------
rep("HANDOFF.md", "> Last updated: **2026-12-10 昼（tune5 の続き",
    "> Last updated: **2026-12-10 夕方（docs/78 §5z-29 = フリーズの調べ・試合の外の fps の上限・C-381 の直し = 済んで止まった・`tools/look/beta/tune5/REPORT_tune5_freeze.md`）** / 前: **2026-12-10 昼（tune5 の続き")
rep("HANDOFF.md", "> 🔴 **現在地（2026-12-10 昼 / tune5 の続き",
    "> 🔴 **現在地（2026-12-10 夕方 / docs/78 §5z-29・Fable 5.2・枝 main・最後のビルド t5_f3c = コード da59482f）**: "
    "① ジャマーの射撃の音が Ric の実走で聞こえない = **CC のランでは再現せず・直していない**（録音 4 本で出口に出ている = docs/59 C-387・次の手 = Ric が `C:/xgear_tools/tune5/listen/jammer_assault_jammer_ricvol.wav` を聴く → 実走に録音と音のログを足す）/ "
    "② 試合の外の画面に fps の上限 60（`xgear.CCMenuFps`・タイトルの GPU 35 → 20 W）/ ③ **C-381 を直した**（試合の計算に UE の通し番号を使わない = `DetSerial`・同じ種の基準は `z2_det_*` へ・前の `z_det_*` は `xgear.CCDetSerial 0` で突き合わせる）/ "
    "④ フリーズ（14:04）= 原因は未確定（docs/59 C-386・裏の記録 `tools/diag/xgear_freeze_mon.py` を CC のゲートの間も回す）・朝の 2 回の電源断 = 家のブレーカー（暖房と同じ回路）。"
    "報告 = `tools/look/beta/tune5/REPORT_tune5_freeze.md`・記録 = `tools/look/beta/tune5/STATE.md`（[T5-7]）・閉じのゲート全部 ✅。"
    "🔴 この回の教え: (1) 聞こえない・見えないの報告は、推理の前に出口を録音で測る（消した読み 2 つ = 下げに埋もれる・低い帯に寄っている）。(2) 型を足しても同じ種がずれない事の証拠は「型を足したビルドで一致」+「前の作りに戻すとずれる」の対で取る。(3) heredoc で書いた台本は逆斜線が半分になる（今回も 1 度踏んだ = Write で書く）。"
    "**次の 1 手**: Ric の答え（WAV が聞こえるか）→ ジャマーの音の続き。持ち越し = docs/59 C-385・C-386・C-387。\n>\n"
    "> 前の現在地（2026-12-10 昼 / tune5 の続き")

# ---------------- STATE ----------------
t = load("tools/look/beta/tune5/STATE.md")
OUT["tools/look/beta/tune5/STATE.md"][0] = t.rstrip("\n") + "\n\n" + "\n".join([
    "## [T5-7] docs/78 §5z-29（Ric 2026-12-10 14:10〜）= フリーズの調べ・ジャマーの射撃の音・試合の外の fps の上限・C-381（ビルド t5_f2a → t5_f3a → t5_f3c）",
    "",
    "- 🔴 3 回目 = 実走中の PC ごとのフリーズ（14:04）: 段 0 = 壊れた物なし。跡と読み = `freeze/STAGE1_traces.md`・`STAGE3_read.md`。記録の台本 `tools/diag/xgear_freeze_mon.py`（1 秒 1 行・fsync・重さ 0.2〜0.4%）= Ric の 2 回目の実走（14:33〜14:44）は再現せず・メモリは試合をまたいで増え続けない。原因は未確定 = docs/59 C-386。朝の 2 回 = 家のブレーカー（暖房と同じ回路 = Ric の答え）。",
    "- 段 1（ジャマーの射撃の音）: **CC のランでは再現せず・直していない**。録音 4 本（`rec/shot_shot1.md`・`shot_flow2.md`・`roletest1.md`）= ジャマーの射撃は出口に出ている（1 発の頭 −14.5〜−18.5 dBFS・差し替え 1 回目の口の前後で同じ・分身を出した時も・透明を押したままも）。倍率を掛けた後の 150 Hz から上 = −30.7 dB（アサルト −31.3・サポート −30.5）。Ric のログ = 58 回が鳴らす枝を通った。次の手 = docs/59 C-387。🔴 消した読み 2 つ（下げに埋もれる・低い帯に寄っている）。",
    "- 段 2（試合の外の fps の上限・t5_f2a）: `xgear.CCMenuFps` 既定 60（0 = 前の作り）。タイトルで待つ時（画面の外のラン・28 秒ずつ）= GPU 35.1 → 19.9 W・使用率 32 → 21%・UE の CPU 16.1 → 2.7%。導線のゲートに 1 行（44 行・陰性対照つき）。前の基準 z_det_p と文字まで同じ（t5f_p）。「読み込み」は止まっている間なので上限は掛けていない。",
    "- 段 3（C-381・t5_f3a → t5_f3c）: `DetSerial`（機体 = 並べた順・分身 = 1000 + 作った順・サーバーだけ）を余りの 2 か所・並べる 3 か所・衛星攻撃の発数の鍵へ。口 `xgear.CCDetSerial`。証拠 = 口 0 ↔ z_det_p 一致 / 既定は t=50 秒から別 / 型を足したビルド t5_f3x で 既定 ↔ z2_det_p 一致・口 0 ↔ z_det_p ずれ（陽性対照）→ 実験を戻した（d4ac303b）。新しい基準 8 本 z2_det_*（各 2 回目が一致）。",
    "- 網の監査 f1（`tools/look/cc_final/net_audit_tune5_f1.md`）= 破り 0・直してから 0・軽い 6・判断できない 2 → 直し r3b（[CC-DET] の証人・発数の鍵・上限の戻しの守り・陰性対照 _T42 = 43 / 43・導線の行の対）。判断できない 1（形 A）= gate_forma_t5f_fin で埋めた / 2（並べた順が 2 試合目でも同じか）= gate_entry_t5f_fin の [CC-DET] 2 行が同じ。r3b の直しは監査役へ戻した（返り = `net_audit_tune5_f1b.md`・🔴 順が逆 = 閉じのゲートの後に戻した = CC の手順の誤り）。",
    "- " + GATES_LINE + "。",
    "- 🔴 CC の誤り: 起動の 3 行に引数なしの行を書いた（Ric が 1 回 間違いの起動をした）/ 録音の表を作り直す時に、同じ名前の新しい表を消した（すぐ作り直した）/ r3b の台本を heredoc で書いて逆斜線が化けた（当てる前に落ちた = 書いた物は無かった）。",
    "- 報告 = `tools/look/beta/tune5/REPORT_tune5_freeze.md`。この後 = Ric の答えを待って止まる。裏の記録は回したまま（`C:/xgear_tools/monitor/20261210_1502_bg/`）。",
    "",
])

for rel, (txt, crlf) in OUT.items():
    io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(txt.replace("\n", "\r\n") if crlf else txt)
print("written", sorted(OUT))
