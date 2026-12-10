# -*- coding: utf-8 -*-
# tune5 旧の音の差し替え 1 回目の閉じの文（閉じのゲート t5_r1d の後・確かめた数だけ）:
#   STATE [T5-6] / docs/97 §8j の閉じの行 / GATES の節 / HANDOFF の現在地 / docs/59 C-384 の訂正と C-385
import io
import os

REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", ".."))
OUT = {}


def load(rel):
    if rel in OUT:
        return OUT[rel][0]
    t = io.open(os.path.join(REPO, rel), encoding="utf-8", newline="").read()
    OUT[rel] = [t.replace("\r\n", "\n"), "\r\n" in t]
    return OUT[rel][0]


def put(rel, s):
    OUT[rel][0] = s


def after_line(rel, frag, new_lines, startswith=False):
    s = load(rel)
    L = s.split("\n")
    hits = [i for i, l in enumerate(L) if (l.startswith(frag) if startswith else frag in l)]
    assert len(hits) == 1, (rel, frag[:60], len(hits))
    L[hits[0] + 1:hits[0] + 1] = new_lines
    put(rel, "\n".join(L))


def rep(rel, a, b):
    s = load(rel)
    assert s.count(a) == 1, (rel, a[:60], s.count(a))
    put(rel, s.replace(a, b))


GATES_LINE = ("閉じのゲート（最後のビルド t5_r1d = コード a779344d）: 形 A 3 / 3（役の道具 ①④⑤ ✅・②③ = この試合に場面とクライアントの音のログが無い）・入口 16 / 16 + 陰性対照 2（世界 5 つ = 口の行 5・前の世界の時刻を消した証人 4）・"
              "導線 43 / 43・チームの撃破 15 / 15・同じ種 8 本（t5x_g〜q）とも基準と文字まで同じ・出荷のコンパイル 成功（注意 10・最初のヘッダの知らせ 6 = 全部 2026-12-04 以前の行 = この回が足した 0）・"
              "盤面 B 12 / 12（最小 87.0 fps）・盤面 A 14 / 14（最小 132.0 fps）・網の道具 ✅（陰性対照 42 / 42）")

# ---------------- STATE ----------------
t = load("tools/look/beta/tune5/STATE.md")
put("tools/look/beta/tune5/STATE.md", t.rstrip("\n") + "\n\n" + "\n".join([
    "## [T5-6] 網の監査 r1・r1b → 直し（ビルド t5_r1c → t5_r1d）→ 閉じのゲート",
    "",
    "- 監査 r1（`tools/look/cc_final/net_audit_tune5_r1.md`）= 破り 0・直してから 0・軽い 6・判断できない 1（N-13 = 形 A のランが新しいビルドで 0 本）。直し r1c（3f248fae）= L-r1 分身の弾の理由の文（弾の持ち主は本物）・L-r2 docs/86 §6 の 2 行・L-r3 (a) 前の役で鳴る 3 つの場面を文に・(c) 使った役を戻す・L-r5 道具の型・L-r6 口の覚えを世界ごとに戻す。L-r3 (b)（サーバーで役を譲る）と L-r4（19 の間隔から相手の数が読める）は Ric の判定へ。",
    "- 監査 r1b（`net_audit_tune5_r1b.md`）= 直しの確かめ = 破り 0・直してから 0・新しい軽い物 4 → 直した（a779344d = L-s1 文・L-s2 注釈・L-s3 録音の道具は 1 つ目の世界だけを読む・L-s4 文）→ ビルド t5_r1d（DLL 12:01:19）。",
    "- N-13 の形 A のラン `fa_rep1`（`rec/fa_rep1_n13.md`）= クライアントの [CC-REP*] 行あり・サーバー 0・被弾の役 2 種（サポート 13・ジャマー 2 = 敵の顔ぶれの内）・役が分からない 0・19 = 8 回 + 見送り 1・下りの量 2,855 B/s（同じ帯）。🔴 1 発ずつの突き合わせは、サーバーの [CC-HIT] が全部の機体で 1 秒 1 行 = 自機の行 0 でできなかった（記録）。",
    "- " + GATES_LINE + "。",
    "- 重さ（`rec/cost_rep1.md` = 本試合・bot 8 機・5 分・28,470 フレーム）: 手元のゲームスレッドの音の全部 平均 0.241 ms（99% 0.421・最大 4.29）・描き 0.153 ms・足した TickRep 平均 0.75 µs / 最大 83 µs。名前の表の差し替え（Play の入口・波の差し替え）は表を 1 つ引くだけ = 別に測っていない（前からの内訳に入る）。",
    "- 報告 = `tools/look/beta/tune5/REPORT_tune5_rep1.md`。この後 = Ric の判定を待って止まる。",
    "",
]))

# ---------------- docs/97 §8j ----------------
after_line("docs/97_SFX_Record.md", "- **資産の読み** = 世界の最初のフレームで 28 本を読む", [
    "- **網の監査** r1・r1b（`tools/look/cc_final/net_audit_tune5_r1.md`・`_r1b.md`）= 破り 0・直してから 0・軽い 6 + 4（直した・L-r3 (b) と L-r4 は Ric の判定へ）。形 A のラン `fa_rep1` = サーバーの [CC-REP*] 0・クライアントの被弾の役 2 種・役が分からない 0（`tools/look/beta/tune5/rec/fa_rep1_n13.md`）。",
    "- **" + GATES_LINE + "**。",
    "- **重さ**（本試合・bot 8 機・5 分・`tools/look/beta/tune5/rec/cost_rep1.md`）: 手元のゲームスレッドの音の全部 平均 0.241 ms / フレーム・描き 0.153 ms。足したコード自身（TickRep = 口・19 の棒・試し）= 平均 0.75 µs・最大 83 µs。名前の表の差し替えは表を 1 つ引くだけ = 別には未測定。",
])

# ---------------- GATES ----------------
after_line("tools/look/beta/board/GATES.md", "- **コアの中の空気・ドームの膜を触った時に足す**", [
    "",
    "🔴 2026-12-10（tune5 の続き = 旧の音の差し替え 1 回目・docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5_rep1.md`）:",
    "- 既定 = tune5 と同じ + `xgear.CCSfxRep1 1`（22 場面の波を Ric の 28 本へ・19 = 相手がこちらのコアを制圧している）。同じ種は前と同じ 8 組（UE の型を足していない = 試合を変えていない）。",
    "- " + GATES_LINE + "。",
    "- **旧の音を差し替えた時に足す**（Ric の手順 = 先に無音 → 録音で無音 → 当てる → 同時に鳴らない → 口で戻す）: 台本 `py -3 -I -X utf8 tools/audio/xgear_rep_script.py <台本> --test`（試しの口 = 当て先を本物の Play の道で × 口 0 → 2 → 1）/ `--real`（本物の場面 = 敵が 5 ロールで撃つ・コアを取る / 取られる・コアの中で橋を倒す × 口 2 → 1）→ 録音 `bash tools/look/beta/tune5/scripts/rep_rec.sh <札> <台本> <秒>`（写し = `C:/xgear_tools/tune5/rep_rec.sh`・`xgear.CCIdleFwd 0` 入り）→ `py -3 -I -X utf8 tools/audio/xgear_rep_rec.py C:/xgear_tools/tune5/rep_<札>`（1 つ目の世界だけを読む）。🔴 似ているかは包絡 + オクターブの帯で見る（波形そのままの相関は標本の細かいずれで落ちる）。",
    "- **網に値を足した時に足す**（N-13）: 形 A の 1 本 `bash tools/look/beta/tune5/scripts/fa.sh <名前> \"<サーバー>\" \"xgear.CCSoundLog 1\" <秒>` → クライアントの行・サーバー 0 を `tools/net/xgear_role_net_check.py <dir> --build-after \"<DLL の時刻>\"` の ④ で。`xgear.CCSoundTest` は入れない（被弾の役が置かれない道）。",
])

# ---------------- HANDOFF ----------------
rep("HANDOFF.md", "> Last updated: **2026-12-10 朝（tune5",
    "> Last updated: **2026-12-10 昼（tune5 の続き = 旧の音の差し替え 1 回目 = 全部済んで止まった・`tools/look/beta/tune5/REPORT_tune5_rep1.md`）** / 前: **2026-12-10 朝（tune5")
rep("HANDOFF.md", "> 🔴 **現在地（2026-12-10 朝 / tune5〔docs/78 §5z-28〕",
    "> 🔴 **現在地（2026-12-10 昼 / tune5 の続き = 旧の音の差し替え 1 回目〔docs/78 §5z-28 の Ric 09:58〜10:12〕= 全部済んで止まった = Ric の判定待ち・Opus 5.5・枝 main・最後のビルド t5_r1d = コード a779344d）**: "
    "22 場面の旧の音（Lumina）を Ric の 28 本へ（`xgear.CCSfxRep1` 1 新 / 0 前 / 2 無音）+ 19「相手がこちらのコアを制圧している」を新しく足した・被弾は撃ってきた相手のロールで 5 本（網 = 持ち主だけの HitFrom に役 1 バイト）・可動橋の知らせはコアの中で別の 1 本。"
    "報告 = `tools/look/beta/tune5/REPORT_tune5_rep1.md`（Ric が決めること §3）。記録 = `tools/look/beta/tune5/STATE.md`（[T5-5]・[T5-6]）・docs/97 §8j・聴く順 = RUNBOOK BP30〜BP34。閉じのゲート全部 ✅。"
    "🔴 この回の教え: ① 録音で「どの音が鳴ったか」を波形そのままの相関で見ると、高い音の多い物ほど 0.1〜0.4 まで落ちる（同じ音でも）= 包絡 + オクターブの帯で見る。② 停電の後、会話の記録に要約の行だけがあって Ric の文が無い = 文は届いていない = 貼り直してもらう。③ サーバーの [CC-HIT] は全部の機体で 1 秒 1 行 = 1 発ずつの突き合わせには使えない。"
    "**次の 1 手**: Ric の判定 → 残りの旧の音 19 行（1〜5・13〜15・29・30・43〜45・52・53・55・58・63・64）。🔴 C-381 は Fable の回で。持ち越し = docs/59 C-385。\n>\n"
    "> 前の現在地（2026-12-10 朝 / tune5〔docs/78 §5z-28〕")

# ---------------- docs/59 ----------------
rep("docs/59_Candidate_Ledger.md", "### C-384 [音・持ち越し = tune5・2026-12-10] 旧の音の差し替えと音の重さの残り（docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5.md`）: ",
    "### C-384 [音・持ち越し = tune5・2026-12-10] 旧の音の差し替えと音の重さの残り（docs/78 §5z-28・報告 `tools/look/beta/tune5/REPORT_tune5.md`）: 🔴 2026-12-10 昼 = ① のうち 22 場面を 1 回目で差し替えた・19 は新しく足した（C-385・docs/97 §8j）= 「未」は 19 行。")
after_line("docs/59_Candidate_Ledger.md", "### C-384 [音・持ち越し = tune5・2026-12-10]", [
    "",
    "### C-385 [音・網・持ち越し = tune5 の続き・2026-12-10] 旧の音の差し替え 1 回目の残り（docs/78 §5z-28 の Ric 09:58〜10:12・報告 `tools/look/beta/tune5/REPORT_tune5_rep1.md`）: "
    "① 被弾の役が前の相手の役で鳴る場面（網の監査 r1 L-r3 = 2 つの源が 0.1 秒の内・張り付いたドローンの 4 秒はほぼオペレーター・撃った機体が消えた後の弾・まだ当たりが無い時はアサルト）= 今は記録だけ。直す道 = サーバーで続けて当たる物が役を譲る（弧の向きの意味も変わる = 形 A と台帳の注を取り直す）= Ric の耳で決める / "
    "② 19 の鳴る間隔から相手の内部の本物の数の段が耳で読める（L-r4・前から HUD の棒の速さで読めた）= 今のまま（推し A）か、間隔を一定にするか（B）・規則の R-2 で直すか（C）= Ric の判定 / "
    "③ 倍率の頭打ちで前より小さい 4 本（取られた −3.9 dB・延長 −5.7 dB・倒された −0.7 dB・橋が倒れる −0.5 dB）= Ric の耳（上げる = `xgear.CCSfxP <名前>.vol=`）/ "
    "④ 13〜15 勝ち・負け・引き分けの効果音 = Ric が無音で聴いてから決める（RUNBOOK BP34）/ ⑤ 残りの旧の音 19 行（1〜5 ボタン・29 封印・30 破甲・43〜45 壁・52・53 分身・55 F の発令・58 EN 切れ・63・64 灯）/ "
    "⑥ 確かめていない = 耳・延長の本物の場面・分身の弾での被弾の音（読みだけ）・1 発ずつの網の突き合わせ（サーバーの [CC-HIT] が 1 秒 1 行で使えなかった）・名前の表の差し替えの重さを別に（表を 1 つ引くだけ = 未測定）。",
], startswith=True)

for rel, (txt, crlf) in OUT.items():
    io.open(os.path.join(REPO, rel), "w", encoding="utf-8", newline="").write(txt.replace("\n", "\r\n") if crlf else txt)
print("written", sorted(OUT))
