# -*- coding: utf-8 -*-
"""RI1 段 1 の締めの記録: 台帳 docs/59（C-420〜C-423）・ゲート表・RUNBOOK（BP205〜BP207）・HANDOFF の現在地・STATE_s1"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/"


def rd(p):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    return raw, ("\r\n" if "\r\n" in raw else "\n")


def wr(p, s, nl):
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\r\n", "\n").replace("\n", nl))


# ---- 台帳
raw, nl = rd("docs/59_Candidate_Ledger.md")
assert "C-420" not in raw
add = """

### C-420 [道具・決まり = RI1 段 1 2026-12-20] **UE のジョブの包み `tools/xgear_job.py` を入れた（1 回の呼び出しに 1 本）・最初の作りは素通しだった**
同じ呼び出しの 2 本目 rc 5・印の無い直の起動 rc 6・門 rc 7〜9・自己試験 9 行。🔴 最初の作りは「先祖に claude.exe が居るか」で CC の起動を見分けていたが、Git Bash（MSYS）が fork / exec で Windows の親の鎖を切る = 素通しになり、断るはずの試し（`bash gate_p3a.sh flow x`）が本物の導線のゲートを包みの外で 1 本起こした。直した形 = 環境変数 `CLAUDECODE` / `CLAUDE_PID`・Claude の直の子の shell・台本は `--owner "$(cat /proc/$$/winpid)"`。Python から素の `bash` は WSL に当たる = Git Bash の絶対パス。人が手で起こす時（環境変数なし）は印なしで通る（推しで進めた = Ric が違えば `--by-hand` 必須へ）。報告 = `tools/look/beta/ri1/REPORT_ri1_s1.md` §6・§7。

### C-421 [見え = RI1 段 1 2026-12-20・未根治] **スローフィールドの漂う光の粒（Niagara・材 GlintI）が画素で見えない**
1 試しで もや 60・かけら 34・昇る粒 332・砕け 25 回 出している（`[CC-X3] 見えの計器`）が、粒だけ抜いた版（`xgear.CCRiDemoNeg 2`）との画素の差が、同じ口どうしの揺れの床と分けられなかった（昼も夜も・粒を 18〜32 cm に大きくし、色を水色へ寄せ、高く昇らせた後も）。白いもや（FbDust）と砕ける欠片（CrystalI）は枚に写る。元は名指ししていない（候補 = 光の粒の材の明るさ・大きさ・近くの薄れ）。当面 = 地の層は氷の板の材の中の瞬きと継ぎ目を走る光で足した。次 = 段 2 の頭の見えの直しで、粒 1 種を自機の 5 m 前に大きく出して元を名指す。

### C-422 [見え・道具 = RI1 段 1 2026-12-20・未調査] **Niagara のリボンの描き手の試し（`NS_X2_Gp_X3Ribbon_N`・材 Ribbon3）が何も描かなかった**
系は組めて読めた（`[CC-X3] リボンの試し: 系 読めた・部品 出した`）が、実時間の撮り 1 本（c1）で帯が写らなかった。設計の決め（1 本の撮りまで）で打ち切り = クラゲの糸は塗りの帯（材 Thread・網 Ribbon）で描いた。口 `xgear.CCRiDemo 3` は残してある。

### C-423 [見え・重さ = RI1 段 1 2026-12-20・持ち越し] **見本 2 つの見えは批評の線 4.5 に届いていない（3.86・4.10）・続く間の場が + 0.37 ms（線 0.15）**
批評 3 ラウンド（`tools/look/beta/ri1/CRIT_s1_r1.md`〜`r3.md`）。写していないか = 9 人とも合格。残った指摘 = 続く 8 秒に動く層が見えない・0.10 秒の溜めが薄い・昼の板が灰紫の敷石に寄る・杭が同じ形の楔（濃いと機体に被り、薄いと背景に溶ける）・消え方が「薄れる」・傘が面取りした球・当たりの余韻が輪 1 本。重さ = 止めた姿で 場の出 + 0.08・**場の続く姿 + 0.37**・弾 − 0.02 ms（各 n = 4・順を逆にした 2 本つき・`tools/look/beta/ri1/data/weight_s1.txt`）。止めた理由 = C: の空き 20 GB（線 15）。Ric が決める = 段 2 の頭で作りの足しをまとめて直すか（杭 58 → 40 本前後で重さも測り直す）。
"""
wr("docs/59_Candidate_Ledger.md", raw.rstrip("\r\n") + add, nl)

# ---- ゲート表
raw, nl = rd("tools/look/beta/board/GATES.md")
assert "RI1 段 1（ゲートを包みで回す）" not in raw
add = """

🔴 2026-12-20（RI1 段 1（ゲートを包みで回す）・`tools/look/beta/ri1/REPORT_ri1_s1.md` §4）: ゲートの 1 段は `bash tools/look/beta/ri1/scripts/g1.sh <札> <種類>`（包み `tools/xgear_job.py` で起こして前景で待つ・1 回の呼び出しに 1 本・終わっていなければ同じ行をもう一度 = 待つだけ）。
- 種類 = `det <字 g|j|l|m|n|o|p|q>`（基準 `z3_det_<字>`）/ `deta <字> "<足す命令>"`（命令を足しても同じ = その口が試合に触らない証拠）/ `entry`・`flow`・`forma`・`teamkill`・`ship` / `cck` / `shot <day|night|resp> <秒>` → `py -3 -X utf8 tools/xgear_cc_hudfreeze.py --check --day … --night … --resp …`。
- 見え（X3）に触った時の行: ① 止めた姿の 切 / 入 の画素の差 = `s1_shot.sh <札> 255 "… xgear.CCShotList $(py -3 -X utf8 tools/look/beta/ri1/scripts/mk_list.py full), xgear.CCShotPair 17" 4` → `px_stat.py diffm <A> <B> <off> <off2>`（揺れの床 = `off` ↔ `offm`）② 描かないサーバーで見えの行 0 = 形 A の両方に `xgear.CCRiDemoLoop 3` を置き、`[CC-X3]` がサーバー 0・クライアント > 0（口を置いた証人 `xgear.CCRiDemoLoop = "3"` が両方に 1 行）③ 二重の前の粒 = `[CC-X3] 見えの計器` の「前の道の区画の粒 = 出した N・出さなかった M」（口 0 = N > 0・M 0 / 口 1 = N 0・M > 0）④ 重さ = `xgear.CCHudSeqVar xgear.CCRiDemoPin+xgear.CCRiDemoT`（止めた姿）か `xgear.CCRiDemoLoop`（実時間）を `xgear.CCHudSeq` で切り替え → `seq_w.py <ue.log> <順を逆にした ue.log>`。
- 🔴 撮りは 1 本で UE の `_archive` に同じだけ写しが増える（実時間 0.2 秒ごと = 0.8 GB）= 段の境で `df -h /c`。包みは C: 15 GB を割ると起こさない。
"""
wr("tools/look/beta/board/GATES.md", raw.rstrip("\r\n") + add + "\n", nl)

# ---- RUNBOOK
raw, nl = rd("RUNBOOK_Ric.md")
s = raw.replace("\r\n", "\n")
assert "| BP205 |" not in s
lines = s.split("\n")
i = max(k for k, ln in enumerate(lines) if ln.startswith("| BP204 |"))
CMD = '`"C:\\Program Files\\Epic Games\\UE_5.7\\Engine\\Binaries\\Win64\\UnrealEditor.exe" "C:\\UE\\XGear5\\XGear5.uproject" /Game/XGear/Maps/XGear_CCK_HaloB -game -windowed -ResX=1600 -ResY=900 -log -ExecCmds="xgear.Shell 0, xgear.CCMatch 1, xgear.CCPreSec 3, xgear.CCBots 1, xgear.CCRole 1, xgear.CCIdleFwd 0, xgear.CCRiDemoLoop %s"`'
new = [
    "| BP205 | 🔴 RI1 段 1（Ric 2026-12-20・報告 `tools/look/beta/ri1/REPORT_ri1_s1.md` §3）: **スローフィールドの見え（出から消えるまで）**（cmd に貼る・何も押さずに見る・9.5 秒ごとに自機の足元に出る）: " + (CMD % "1") + " | 溜めの輪 → 凍結が走る → 杭が突き出す → 8 秒 → 砕けて消える、が安く見えないか。見たい時だけ足す口 = 相手チームの色の縁 `xgear.CCRiDemoFoe 1`・場を 16 m 前に `xgear.CCRiDemoFwd 16`・夜 `xgear.CCSkyT 330, xgear.CCNightT 300` |",
    "| BP206 | 🔴 RI1 段 1（報告 §3）: **回復の弾の見え（飛んで当たるまで）**（cmd に貼る・3.5 秒ごとにいちばん近い味方へ）: " + (CMD % "2") + " | ロックの 4 つの角 → クラゲが拍動で飛ぶ → 当たって輪が上がる、が安く見えないか |",
    "| BP207 | RI1 段 1（報告 §3・**見たい時だけ**）: 見本と並べた画（同じ秒・上 = ディレクターの見本 / 下 = UE）= `C:\\xgear_tools\\ri1s1\\cmp\\final_field_1.jpg`・`final_field_2.jpg`・`final_heal_1.jpg`・`final_heal_2.jpg` | 順と層が見本と合っているか |",
]
lines[i + 1:i + 1] = new
wr("RUNBOOK_Ric.md", "\n".join(lines), nl)

# ---- HANDOFF
raw, nl = rd("HANDOFF.md")
s = raw.replace("\r\n", "\n")
a = "> Last updated: **2026-12-19 深夜（RI1 = 設計の版）"
assert s.count(a) == 1
s = s.replace(a, "> Last updated: **2026-12-20 朝（RI1 段 1 = VFX の土台と見本 2 つ）・前 = 2026-12-19 深夜（RI1 = 設計の版）")
b = "> 🔴 **現在地（2026-12-19 深夜 / RI1 = 設計の版"
assert s.count(b) == 1
now = ("> 🔴 **現在地（2026-12-20 朝 / RI1 段 1 = 済んで Ric の判定待ち・Fable 5.2・枝 main・開発の版のビルド s1n・content s1j・梱包はしていない = 配る exe は DIST1 のまま）**: "
       "報告 = `tools/look/beta/ri1/REPORT_ri1_s1.md`（Ric が決めること 5 つ・確認部屋 = RUNBOOK BP205〜BP207）。"
       "入れた物 = UE のジョブの包み `tools/xgear_job.py`（1 回の呼び出しに 1 本・ゲートは `tools/look/beta/ri1/scripts/g1.sh`）・記号の一覧を控えへ + ゲート (a) の行 G・"
       "VFX の土台 X3（`XGearCCCombatView8.cpp`・材 IcePlate / IceSpike / Jelly / Thread / ThreadFlat・Niagara 7）・口 `xgear.CCFxRi`（既定 0 = 今の見え）と開発の版だけの `xgear.CCRiDemo*`。"
       "規則と網は触っていない（同じ種 8 / 8・画素の基準 20 / 20・盤面 B 88.0 fps）。"
       "🔴 届いていない = 批評の線 4.5（3.86・4.10）・続く間の場 + 0.37 ms（線 0.15）・光の粒が画素で見えない（台帳 C-421〜C-423）。"
       "次 = Ric の判定（見えを先に直すか・重さ・置くキー・ロールの乗り換え・`_archive` 12 GB）→ 段 2（技 3 つ）。段 2 に入る前に設計 §7 を監査役に読ませる。C: の空き 26 GB。\n>\n")
s = s.replace(b, now + b)
wr("HANDOFF.md", s, nl)

# ---- STATE
p = "tools/look/beta/ri1/STATE_s1.md"
raw, nl = rd(p)
s = raw.replace("\r\n", "\n")
a = "## まだ"
assert s.count(a) == 1
s = s[:s.index(a)] + """## 済んだ（2026-12-20 朝・最後の版 = ビルド s1n・content s1j）

- 見えの直し 3 ラウンド + 批評（`CRIT_s1_r1.md`〜`r3.md`）・重さ 4 本（`data/weight_s1.txt`）・最後のビルドでのゲート一式（札 s2・盤面 B の札 ri1s1）・報告 `REPORT_ri1_s1.md`。
- 止まって Ric の判定を待つ。次の段へ入る前に: 報告 §2 の 5 つ。
"""
wr(p, s, nl)
print("ok")
