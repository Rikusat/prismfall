# -*- coding: utf-8 -*-
"""β P3a の閉じ: 最後のビルド（p247）のゲートの数を REPORT・STATE・HANDOFF・docs/59 へ。
   py -3 -X utf8 tools/look/beta/board/docs_p3a_gates.py "<盤面 B の結果の文>" """
import os
import re
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
CCK = sys.argv[1]


def load(rel):
    raw = open(os.path.join(REPO, rel), "rb").read()
    return raw.decode("utf-8").replace("\r\n", "\n"), b"\r\n" in raw


def save(rel, s, crlf):
    open(os.path.join(REPO, rel), "wb").write((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ---------------- REPORT
rel = "tools/look/beta/REPORT_beta_P3a.md"
s, crlf = load(rel)
a = s.index("| ゲート | 結果 | ビルド |")
b = s.index("GATES_FINAL_PLACEHOLDER")
table = """| ゲート | 結果（最後のビルド p247）| 途中のビルドでの結果 |
|---|---|---|
| 導線（実キー）| 18 / 18 | p243・p244 = 18 / 18 |
| 盤面 A | 14 / 14・最小 131 fps（前 128〜138）| p243 = 14 / 14・130 fps |
| 盤面 B | %s | p243 = 12 / 12・89 fps / p244 = 12 / 12・90 fps |
| PRISMFALL | 前と同じ形（EVO の既知の 1 行だけ ❌）・94 fps（標本 1）| p243 = 同じ形・89 fps |
| 出荷の構成のコンパイル | 通過 | p243・p244 = 通過 |
| 同じ種の 1 試合 | 前（z_det_a）と 50 / 50 同じ | p243・p244 = 50 / 50 |
| 形 A（サーバー + クライアント・往復 100 ms）| 遅れて捨てた入力 30・持ち戻し 4 回 | p244 = 30・9 回 / 🔴 p243 の 1 本目だけ 5,127・147 回（docs/59 C-352）|
| 形 A（クライアントに素材つきの版 `xgear.CCFxP1 23`）| 82・10 回・残骸 13 回・見えない敵の撃破の効果 = 出した 0 | — |
| 監査の道具 | 全 21 行が線の内・陰性対照 33 / 33 | — |

描かないサーバーの server.log（同じ種・形 A）= 味方の影・効果の明るさの倍率・機体の部品・先読み・材の配り・制圧の見え は 0 行。
""" % CCK
s = s[:a] + table + s[b + len("GATES_FINAL_PLACEHOLDER"):]
s = s.replace("3 巡目 = AUDIT3_PLACEHOLDER",
              "3 巡目（p240〜p246）= 破っている 0・判断できない 4（最後のビルドの形 A と出荷のコンパイル = この表で取った / 残り = 方式 2 の端・出荷で試しの口が閉じる証人・敵の画面で分身と本物が同じである枚・樹の大きい段の当たり）・後で 9（1 つ直した = p247）。")
s = s.replace("悪かったのは content を建て直した後の最初の 1 本だけで、引き金は分かっていない。",
              "悪かったのは 1 本だけで、引き金は分かっていない（content の工程 22 を建て直した直後の 1 本目〔p247〕は良かった = 「建て直した後の最初の 1 本だから」とも言えない）。")
if "PLACEHOLDER" in s:
    raise SystemExit("残った PLACEHOLDER")
save(rel, s, crlf)

# ---------------- docs/59 C-352 の候補の行
rel = "docs/59_Candidate_Ledger.md"
s, crlf = load(rel)
old = "- 候補（未測定）: content を建て直した後の最初の起動で、クライアントの頭が重い（最初の 15 秒 75 fps・ほかは 83〜96）→ 列が空で始まる。"
if s.count(old) != 1:
    raise SystemExit("C-352 の候補の行 %d" % s.count(old))
s = s.replace(old,
              "- 候補（どれも弱い）: content を建て直した後の最初の起動でクライアントの頭が重い（最初の 15 秒 75 fps・ほかは 83〜96）→ 列が空で始まる。🔴 ただし、工程 22 を建て直した直後の 1 本目（`fa_p247`）は良かった（30 個・4 回）・監査役の読み（3 巡目 L-9）では起動の行は良い 1 本と同じ（先読み 1,595 / 1,674 ms）で、捨てた数は「数回の止まり」でなく最初から一定に伸びて 22:59:25 頃から傾きが増える形。")
save(rel, s, crlf)

# ---------------- STATE
line = ("[B3A-2] 🔴 β P3a（盤面の見えの直し + 名札の見え方）を閉じた（2026-11-23 10 時台・最後のコード p247）。記録 = tools/look/beta/REPORT_beta_P3a.md。"
        "ゲート（最後のビルド）= 導線 18 / 18・盤面 A 14 / 14（131 fps）・盤面 B " + CCK + "・PRISMFALL 前と同じ形（94 fps）・Shipping 通過・同じ種 50 / 50・形 A 30 個 / 4 回（素材つきの版 23 = 82 / 10）。"
        "監査役 3 巡 = 1 巡目 破っている 1（味方の影が見えていない敵の方位を教える = p238 で直した・同じランで 直す前 255 → 後 0）→ 2・3 巡目 0。"
        "見つけて直した物 = 味方の影の重なりを箱の矩形で（p239・3 → 471 画素）/ 状態の材の配りを状態を読む類だけ（p244・約 10 ms → 2.4 ms）/ content 22 = 在る部品と絵は中身が同じなら触らない（p241・p242）。"
        "宿題 = 効果の明るさを露出に合わせる（p235・p245・p247 = 盤面 A 0.297・盤面 B 1.000）・持ち戻しの原因の札（p229 = 接触のラン 77 / 101・押し合いを切る 0）= 済み。"
        "🔴 私の誤り 2 つ = p240 の対象の側の ConfigSerial（bot は版 0 = 影が全部消えた → p243 で戻した）・形 A の悪い 1 本の原因の名指し（外れ = docs/59 C-352 を書き直し）。"
        "C（VFX）= 途中: 素材 3 つは作れた（p236〜p246・xgear.CCFxP1 の 16 の位・既定は切 = 今の既定より良いと言えない）・批評のラウンド 0 回・スキル 15 個 未着手。"
        "次の 1 手 = 爆発の芯を濃いチームの色 + 細い明るい縁へ（絵を変える = content 22 の「古い絵を消してから」の道を初めて通る）→ 弾の尾を枚で → 批評役 → スキル 15 個（ビット 8）。")
subprocess.check_call(["py", "-3", "-X", "utf8", os.path.join(REPO, "tools", "look", "cc_final", "state_add.py"), line])

# ---------------- HANDOFF（現在地の先頭へ）
rel = "HANDOFF.md"
s, crlf = load(rel)
key = "> 🔴 **現在地（2026-11-23 未明 / β までのロードマップ docs/93 = P1（VFX）の 1〜3 番"
if s.count(key) != 1:
    raise SystemExit("HANDOFF の錨 %d" % s.count(key))
new = ("> 🔴 **現在地（2026-11-23 朝 / β: 盤面の見えの直し + 名札の見え方〔docs/78 §5o・§5p〕= 閉じた。宿題 2 つ = 済み。C〔VFX の続き〕= 途中 = Fable 5.2）** → **読む 1 枚 = `tools/look/beta/REPORT_beta_P3a.md`**・細部 = STATE の [B3A-1]・[B3A-2]・部屋 = RUNBOOK の AL 群。\n"
       "> **済んだ物**: 盤面の見え 7 つ（雲海・山の影絵・渓谷・結晶の内側の光・試合の状態の色・樹 44 m・PV 用の水の口）= `xgear.CCBoardV2`（既定 31）/ 名札（味方の表示の撤廃・壁越しの影・Light 15 px）= `xgear.CCHudAllyLook`・`xgear.CCAllySil` / 効果の明るさを露出に合わせる = `xgear.CCFxExpAuto` / 持ち戻しの原因の札 = `[CC-NETCAUSE]`・`tools/net/xgear_corr_cause.py`。\n"
       "> **最後のビルド（p247）のゲート**: 導線 18 / 18・盤面 A 14 / 14・盤面 B " + CCK + "・PRISMFALL 前と同じ形・Shipping 通過・同じ種 50 / 50・形 A 30 個 / 4 回・監査役 3 巡（`tools/look/cc_final/net_audit_beta_p3a*.md`・最後は破っている 0）。\n"
       "> 🔴 **オンライン（P5）の前に直す物** = docs/59 C-352: 形 A の 1 本で、サーバーの入力の列が最初から最後まで空のまま（遅れた入力を 5,127 個捨てる・持ち戻し 147 回）。引き金は名指しできていない・再現の手順も無い。\n"
       "> 🔴 **C（VFX の続き）の途中**: 素材 3 つ（爆発のコマ送りの絵・弾の尾の絵・機体を割った部品 35 個）は content 22（v26）が UE の中で作る。使う口 = `xgear.CCFxP1` の 16 の位（**既定は切** = 枚で見て今の既定より良いと言えない・画 = `assets/preview/CC/P3A_9_vfx_assets.jpg`）。批評のラウンド 0 回・スキル 15 個（ビット 8）未着手・線 7 未達。\n"
       "> **次の 1 手**: 爆発の芯を「濃いチームの色 + 細い明るい縁」へ（白い盤面では白い芯が沈む。絵を変えると content 22 が「古い絵を消してから作り直す」道を初めて通る = 落ちたらそこから）→ 弾の尾を枚で確かめる → 批評役（記憶の無い役・同じ役の中で 既定 7 / 素材つき 23）→ スキル 15 個。撮るリグ = `tools/look/beta/vfx/run_vfx.py --looks p7,p23`（`MSYS_NO_PATHCONV=1` を付ける）。\n"
       "> 🔴 **content 22 の決まり（今回 4 回落ちた）**: 在る資産（メッシュ・絵）を同じ名前で建て直して保存すると UE が落ちる = 中身が同じなら触らない・違えば先に消す。材の表（MPC）は消さずに欄を足す。\n"
       ">\n")
s = s.replace(key, new + key.replace("**現在地（", "**前の現在地（"), 1)
save(rel, s, crlf)
print("docs ok")
