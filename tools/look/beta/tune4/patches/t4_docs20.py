# -*- coding: utf-8 -*-
# 監査 k（tools/look/cc_final/net_audit_tune4_k.md・通す）の文と道具: L-k1（F の秒の口は手元の口）・L-k2（下げの数と戻り方の言い方）・L-k3（1 プロセス 1 世界の言い過ぎ）・
# L-k4（ミラージュの音 0 回の証拠の行）・L-k5（記録 = GHitTakenT ほか）・L-k6（④ の型に [CC-SOUND-EV]）・判断できない 1 の確かめ（role_Dk1）・STATE [T4-17]。1 回だけ当てる台本
import io
import re


def rd(p):
    return io.open(p, encoding="utf-8", newline="").read()


def wr(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def rep1(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:60])
    return s.replace(a, b)


# ---- docs/86 §6（L-k1）----
p = "docs/86_CC_Network_Design.md"
s = rd(p)
s = rep1(s, "F の秒 = 表の 6 秒とサーバーの数の口の短い方 = 監査 i D-i1・j L-j1）。",
         "F の秒 = 表の 6 秒と手元の数の口〔`xgear.CC5tP MirageSec=`〕の短い方 = 1 台とリッスンの親ではサーバーと同じ口・離れたクライアントは口を入れていなければ表の 6 秒 = サーバーで F を短くした分だけ大きい側が長い = 監査 i D-i1・j L-j1・k L-k1）。")
wr(p, s)

# ---- docs/97（L-k1・L-k2・L-k3）----
p = "docs/97_SFX_Record.md"
s = rd(p)
s = rep1(s, "F の秒 = 表の 6 秒とサーバーの数の口（`xgear.CC5tP MirageSec=`）の短い方",
         "F の秒 = 表の 6 秒と手元の数の口（`xgear.CC5tP MirageSec=`）の短い方")
s = rep1(s, "下げ 3 回〔2 回目の F は下げたまま〕", "下げ 3 回〔プロセスの通しの数・世界 2 だけなら 1 回 = 2 回目の F は 1 回目の下げが戻らず数えない〕")
s = rep1(s, "下げ 5 回〔毎回 0.5 秒で戻した〕", "下げ 5 回〔世界 2 だけなら 3 回・どれも最後の大事な音の 0.5 秒後に戻した〕")
s = rep1(s, "（世界の時計は世界ごとに 0 から・CC のランは 1 プロセス 1 世界なので出ない）",
         "（世界の時計は世界ごとに 0 から。CC の音の確かめのランは 1 プロセス 1 世界なので出ない。🔴 導線・入口のゲートと Ric の実走〔もう一度・タイトルへ・確認部屋〕は世界を替える = 入口のゲートの世界 4・5 には世界の出来事の 30 秒の行が無かった = 同じ症状で、ゲートは音を見ていないので通っていた = 監査 k L-k3）")
wr(p, s)

# ---- docs/59 C-383（L-k4・L-k5・判断できない 1）----
p = "docs/59_Candidate_Ledger.md"
s = rd(p)
s = rep1(s, "本物の導線のゲートではミラージュの音 0 回 = `C:/xgear_tools/board/gate_entry_t4_fin3/flow.log` の `[CC-SOUND-WORLD] t=… 鳴らした … ミラージュ 0`・5 つの世界）/ ",
         "本物の導線のゲートではミラージュの音 0 回 = `C:/xgear_tools/board/gate_entry_t4_fin3/flow.log`: 世界 1・3 は `[CC-SOUND-WORLD] t=… 鳴らした … ミラージュ 0`・"
         "世界 4（bot のミラージュ 2 回）は `[CC-SOUND] 試合の終わり: 新しい音ごと`（mirage の欄なし = 0 回）・世界 5 はどちらの行も無い〔ミラージュ 0 回〕= 監査 k L-k4）/ ")
s = rep1(s, "⑨ 監査 j L-j3（音の本体の世界をまたぐ時刻 = 2 試合目の被弾の音・大事な音の下げ）は直した（t4_3d・docs/97 §8h）。",
         "⑨ 監査 j L-j3（音の本体の世界をまたぐ時刻 = 2 試合目の被弾の音・大事な音の下げ）は直した（t4_3d・docs/97 §8h）/ "
         "⑩ 監査 k L-k5: 音の本体で世界の時刻のまま残る静的な値は `GHitTakenT`（XGearCCSound.cpp）の 1 つだけ = 対の部品が前の世界の物なので音は変わらない（読み）= 次に音の本体を触る回に `SetSink` で `GHitTakenT`・`GHitTakenComp`・`GTailComp`・`GTailCompId` を消す / "
         "⑪ 下げ（大事な音の SoundMix）が押されたまま世界が替わる時（前から・監査 k の判断できない 1）= 1 台のリグで下げの窓（0.5 秒）の内に地図を開き直した（台本 `tools/look/beta/tune4/scripts/role_Dk1.txt`・ラン `role_Dk1`・t4_3d）= "
         "落ちない・LogLoad の片付けの警告 0 件・世界 2 の下げは普通に押して戻した。前の受け口の下げが世界 2 の音に効くか = 未測定（読み = 波の組は受け口ごとに付け直す = 効かない）・この構成で片付けの検査が働くか = 未確認（陽性対照なし）・陰性対照（`role_Dk0.txt` = 2 秒後に開き直す）は、陽性で何も出なかったので回していない。")
wr(p, s)

# ---- 道具（L-k6）----
p = "tools/net/xgear_role_net_check.py"
s = rd(p)
a = '|\\[CC-ROLE\\] 世界の始めに|\\[CC-SOUND\\] 世界の始めに")   # 監査 j L-j2: 世界の始めの証人の行 2 つ（監査 i L-i1・j L-j3）'
b = '|\\[CC-ROLE\\] 世界の始めに|\\[CC-SOUND\\] 世界の始めに|\\[CC-SOUND-EV\\]")   # 監査 j L-j2: 世界の始めの証人の行 2 つ（監査 i L-i1・j L-j3）/ 監査 k L-k6: 音の出来事の行（下げた・戻した を含む）'
s = rep1(s, a, b)
wr(p, s)
line = [l for l in rd(p).replace("\r\n", "\n").split("\n") if l.startswith("SND = re.compile(")][0]
ns = {}
exec("import re\n" + line.split("#")[0], ns)
S = ns["SND"]
tests = [("[CC-SOUND-EV] t=29.662 大事な音（hit_taken）でほか全部を下げた（窓の終わり 30.16）", True), ("[CC-SOUND-EV] t=1.0 hit_taken 音量=0.5", True),
         ("[CC-ROLE] 世界の始めに前の世界の時刻を消した", True), ("[CC-SOUND] 世界の始めに前の世界の時刻を消した", True),
         ("[CC-ROLE] 乗り換えの台本", False), ("[CC-SOUND] 試合の終わり: 大事な音", False), ("[CC-SOUND-WORLD] t=0 鳴らした", False)]
bad = [(t, w) for t, w in tests if bool(S.search(t)) != w]
print(("✅ " if not bad else "🔴 ") + "SND の型 %d / %d" % (len(tests) - len(bad), len(tests)), bad)
assert not bad

# ---- STATE [T4-17] ----
p = "tools/look/beta/tune4/STATE.md"
s = rd(p)
nl = "\r\n" if "\r\n" in s else "\n"
assert "## [T4-17]" not in s
L = [
    "",
    "## [T4-17] 監査 k（Opus）= 通す → 文と道具の軽い物・判断できない 1 の確かめ（コードは t4_3d のまま）",
    "",
    "- 返り = `tools/look/cc_final/net_audit_tune4_k.md`（破り 0・直してから 0・軽い 6・判断できない 2）。L-j3 の 6 か所のうち 4 か所はログで・2 か所はコードの読みで直っている。L-j1 は N-10 の向き（手元の口では表の 6 秒より長くできない）。",
    "- 文: L-k1 = F の秒の口は**手元**の数の口（離れたクライアントは自分の口を読む）= docs/86 §6・docs/97 §8h / L-k2 = [T4-16] の「下げた数 3 → 5」はプロセスの通しの数（世界 2 だけなら 1 → 3）・「毎回 0.5 秒で戻した」は「どれも最後の大事な音の 0.5 秒後に戻した」（被弾 10 発の時は 29.662 → 31.258）= docs/97 を直した /"
    " L-k3 = 「CC のランは 1 プロセス 1 世界なので出ない」は言い過ぎ = 入口のゲートは 1 プロセスで 5 つの世界を通り、世界 4・5 には世界の出来事の 30 秒の行が無かった（同じ症状・ゲートは音を見ていないので通っていた）= docs/97 §8 の 15 / L-k4 = docs/59 C-383 ③ の証拠の行を世界ごとに。",
    "- L-k5（コード・任意）= 直さず記録（docs/59 C-383 ⑩ = `GHitTakenT` ほか = 音は変わらない読み・次に音の本体を触る回に）。",
    "- L-k6（道具）= ④ の型に `[CC-SOUND-EV]`（型の試し 7 / 7）。前の証拠 fa_role_mis・fa_role_warn2 で偽の赤にならない事を閉じの前に確かめる。",
    "- 判断できない 1（下げが押されたまま世界が替わる・前から）= 1 台のリグ `role_Dk1`（t4_3d・台本 `scripts/role_Dk1.txt`）: 自分の F の下げ（窓の終わり 8.08）の内の 7.64 に地図を開き直した → 落ちない（rc=0・普通の終了）・LogLoad の片付けの警告 0 件・世界 2 の下げは普通に押して戻した。"
    "前の受け口の下げが世界 2 の音に効くか = 未測定・片付けの検査がこの構成で働くか = 未確認（陽性対照なし）→ docs/59 C-383 ⑪。陰性対照 `role_Dk0.txt` は陽性で何も出なかったので回していない。",
    "- 判断できない 2（t4_3d の形 A）= 閉じの形 A のゲートのログで見る。",
    "- 次 = 閉じのゲートを t4_3d で全部（入口・導線・形 A・チームの撃破・同じ種 8 本・出荷・盤面 B・盤面 A・網の道具）。",
]
if not s.endswith(nl):
    s += nl
s += nl.join(L) + nl
wr(p, s)

# ---- 書いた後に数える ----
c86 = io.open("docs/86_CC_Network_Design.md", encoding="utf-8").read()
c97 = io.open("docs/97_SFX_Record.md", encoding="utf-8").read()
c59 = io.open("docs/59_Candidate_Ledger.md", encoding="utf-8").read()
cst = io.open("tools/look/beta/tune4/STATE.md", encoding="utf-8").read()
checks = [("docs/86 L-k1", "k L-k1" in c86 and "サーバーの数の口の短い方" not in c86), ("docs/97 L-k1", "手元の数の口（`xgear.CC5tP MirageSec=`）の短い方" in c97),
          ("docs/97 L-k2", "世界 2 だけなら 3 回・どれも最後の大事な音の 0.5 秒後に戻した" in c97), ("docs/97 L-k3", "監査 k L-k3" in c97),
          ("docs/59 L-k4", "監査 k L-k4" in c59), ("docs/59 ⑩⑪", "⑩ 監査 k L-k5" in c59 and "⑪ 下げ（大事な音の SoundMix）" in c59), ("STATE [T4-17]", cst.count("## [T4-17]") == 1)]
for nm, ok in checks:
    print(("✅ " if ok else "🔴 ") + nm)
assert all(ok for _n, ok in checks)
