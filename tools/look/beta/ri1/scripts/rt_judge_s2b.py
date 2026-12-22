# RI1 段 2b（rt_judge_s2.py の写し・台本 72 = docs/100 §12.3「場の床の上に居る間」に合わせた。段 2 の記録は前の道具で読む）: 規則の台本 70〜73・77（s2b_ritest.sh の出力 rt_<札>/）を判定して 1 行を出す（judge.txt と標準出力・✅ = rc 0 / 🔴 = rc 1）
#   線の出どころ = DESIGN_ri1.md §14.10 の表（見る事・陰性対照）と §14.2〜§14.4 の数。台本の筋の数（71 の 撃った 3 など）は台本の作り（XGearCCTestRi.cpp）から。
#   🔸 前のランの値を線にしない（12.24 /秒・84 / 86 フレームなどは表に出すだけ）。
#   読む物 = rt_<札>/exec.txt（台本の番号・口・写さない口）・ritest.txt（[CC-RITEST]・[CC-RI]）・ue.log（口 0 の証人 = 前の技の [CC-SKILL]）
#   docs/56 の 4 問: 台本のまとめの行が無い = 🔴（空振り）/ 口 0 は前の技が出た証人を要る / 機体ごとに分けて見る / 陰性対照（口 0・写さない口 1）は別の線で 🔴 を出す
import io
import re
import sys

d = sys.argv[1].rstrip("/\\")
ex = io.open(d + "/exec.txt", encoding="utf-8", errors="replace").read()
rt = io.open(d + "/ritest.txt", encoding="utf-8", errors="replace").read().splitlines()
try:
    ue = io.open(d + "/ue.log", encoding="utf-8", errors="replace").read().splitlines()
except OSError:
    ue = []

def cv(name, dflt=None):
    m = re.findall(r"xgear\." + name + r" (-?\d+)", ex)
    return int(m[-1]) if m else dflt   # 写しの行の最後の 1 つが効く

N = cv("CCRuleTest")
RI = cv("CCRi", 0)
NOCOPY = cv("CCRiDecoyNoCopy", 0)
bad = []
info = []

def body(l):
    i = l.find("[CC-RITEST]")
    if i < 0:
        i = l.find("[CC-RI]")
    return l[i:] if i >= 0 else l

T = [body(l) for l in rt if "[CC-RITEST]" in l]
R = [body(l) for l in rt if "[CC-RI]" in l and "[CC-RITEST]" not in l]

def one(pat, src, what):
    for l in src:
        m = re.search(pat, l)
        if m:
            return m
    bad.append("行が無い: " + what)
    return None

def near(x, want, tol):
    return abs(float(x) - want) <= tol

def fnum(s):
    return float(s)

end = None
for l in R:
    if re.search(r"台本 %s の終わり" % N, l):
        end = l
if end is None:
    bad.append("[CC-RI] 台本 %s の終わりの行が無い = 台本が最後まで動いていない" % N)

if N == 70:
    m = one(r"台本 70 まとめ（口 (\d+)）: ふつう (\d+) 発 / ([\d.]+) 秒 = ([\d.]+) /秒 ｜ オーバードライブ 1 回目 (\d+) 発 / ([\d.]+) 秒 = ([\d.]+) /秒・2 回目 (\d+) 発 / ([\d.]+) 秒 = ([\d.]+) /秒 ｜ 過熱 1 回目 (\d+) 発 / ([\d.]+) 秒・2 回目 (\d+) 発 / ([\d.]+) 秒 ｜ 始まり (\d+) 回（1 回目 → 2 回目 ([-\d.]+) 秒）｜ 退けた: 封印中 (\d+)・1 回目 \+ 13 秒 ([-\d]+)", T, "台本 70 まとめ")
    if m:
        g = m.groups()
        rate = fnum(g[3]); od = [(int(g[4]), fnum(g[5])), (int(g[7]), fnum(g[8]))]; ht = [(int(g[10]), fnum(g[11])), (int(g[12]), fnum(g[13]))]
        starts = int(g[14]); gap = fnum(g[15]); rs = int(g[16]); r13 = int(g[17])
        info.append("ふつう %.2f /秒・オーバードライブ %d / %.2f 秒・%d / %.2f 秒・過熱 %d / %.2f・%d / %.2f・始まり %d（間 %.2f 秒）・退けた 封印中 %d・+13 秒 %d" % (rate, od[0][0], od[0][1], od[1][0], od[1][1], ht[0][0], ht[0][1], ht[1][0], ht[1][1], starts, gap, rs, r13))
        if not near(rate, 8.0, 0.25):
            bad.append("ふつうの連射 %.2f /秒（線 8 ± 0.25）" % rate)
        if RI & 1:
            for k, (n, s) in enumerate(od):
                if not (48 <= n <= 49 and near(s, 4.0, 0.05)):   # 12 /秒 × 4 秒 = 片側で 48・両端込みで 49（🔸 監査 8 巡目 気づき 6: 前の線 47〜49 は線の外の数まで通していた）
                    bad.append("オーバードライブ %d 回目 %d 発 / %.2f 秒（線 48〜49 発 / 4.00 ± 0.05 秒 = 連射 × 1.5）" % (k + 1, n, s))
            for k, (n, s) in enumerate(ht):
                if not (n == 0 and near(s, 1.5, 0.05)):
                    bad.append("過熱 %d 回目 %d 発 / %.2f 秒（線 0 発 / 1.50 ± 0.05 秒）" % (k + 1, n, s))
            if starts != 2 or not (14.0 <= gap <= 14.4):
                bad.append("始まり %d 回・間 %.2f 秒（線 2 回・14.0〜14.4 秒 = 再使用 14 秒・14.1 秒で通る）" % (starts, gap))
            if rs != 1 or r13 != 1:
                bad.append("退けた 封印中 %d・+13 秒 %d（線 1・1）" % (rs, r13))
        else:
            if starts != 0 or od[0][0] or od[1][0] or ht[0][0] or ht[1][0]:
                bad.append("口 0 なのにオーバードライブが動いた（始まり %d）" % starts)
            # 🔴 監査 8 巡目 気づき 3: 台本の機体の名前で絞る（前は bot の同じ技の行でも通りえた）
            hm = one(r"台本 70（口 \d+）: (\S+)〔役 0", T, "台本 70 の最初の行（台本の機体の名前）")
            #   🔴 監査 9 巡目 気づき 2: 名前の後ろに数字が続く行（XGearCCPawn_1 で XGearCCPawn_10）を数えない
            w = [l for l in ue if "[CC-SKILL]" in l and hm and re.search("アーマーブレイク " + re.escape(hm.group(1)) + r"(?![0-9])", l)]
            info.append("口 0 の E の証人（アーマーブレイク %s）%d 行" % (hm.group(1) if hm else "—", len(w)))
            if not w:
                bad.append("口 0 で E が出た証人（[CC-SKILL] アーマーブレイク）が無い = 陰性対照が空振り")

elif N == 71:
    m = one(r"台本 71 まとめ（口 (\d+)）: 撃った (\d+)・届いた (\d+)・ロック無しで離した (\d+)・押した時に退けた (\d+)・届く前に消えた (\d+) ｜ 1 回目: 見通し (\S+?)（[^）]*）・押していた (\d+) フレームのうち A1 にロック (\d+)・距離 ([\d.]+) m・飛ぶ ([\d.]+) 秒（÷ 22.5 = ([\d.]+)）・届いたフレーム − 撃った = ([-\d.]+) 秒・回復 \+(\d+)", T, "台本 71 まとめ")
    m2 = one(r"台本 71 まとめ（続き）: 2 回目（短い押し (\d+) フレーム）= 1 回目から ([-\d.]+) 秒・回復 \+(\d+) ｜ 注入（押した \+ 離したを同じ回り）= 撃った (\S+)・再使用が始まった (\S+) ｜ 3 回目（A2・([\d.]+) m・飛ぶ ([\d.]+) 秒）= 届く前に倒した → 届いた数 (\d+)（3 なら 🔴）・再使用の明けが変わった (\S+?)（", T, "台本 71 まとめ（続き）")
    if m and m2:
        g = m.groups(); h = m2.groups()
        fired, hit, nolock, rej, lost = int(g[1]), int(g[2]), int(g[3]), int(g[4]), int(g[5])
        los, pressed, locked, dist, fly, flycalc, arr, heal = g[6], int(g[7]), int(g[8]), fnum(g[9]), fnum(g[10]), fnum(g[11]), fnum(g[12]), int(g[13])
        tap, gap2, heal2, injf, injcd, d3, f3, hit3, cd3 = int(h[0]), fnum(h[1]), int(h[2]), h[3], h[4], fnum(h[5]), fnum(h[6]), int(h[7]), h[8]
        info.append("撃った %d・届いた %d・ロック無し %d・退けた %d・消えた %d ｜ 1 回目 見通し %s・ロック %d / %d フレーム・%.1f m・飛ぶ %.3f（÷ 22.5 = %.3f）・届いた − 撃った %.3f 秒・+%d ｜ 2 回目 +%.2f 秒・+%d ｜ 注入 撃った %s・再使用 %s ｜ 3 回目 %.1f m・届いた数 %d・明け %s" % (fired, hit, nolock, rej, lost, los, locked, pressed, dist, fly, flycalc, arr, heal, gap2, heal2, injf, injcd, d3, hit3, cd3))
        if RI & 2:
            if (fired, hit, lost) != (3, 2, 1):
                bad.append("撃った %d・届いた %d・消えた %d（線 3・2・1 = 台本の筋）" % (fired, hit, lost))
            if nolock < 1 or rej < 1:
                bad.append("ロック無し %d・退けた %d（線 各 1 以上 = その道を通った証人）" % (nolock, rej))
            if los != "塞がれている":
                bad.append("1 回目の見通し = %s（線 塞がれている = 壁越し）" % los)
            if pressed < 10 or locked < 0.8 * pressed:
                bad.append("1 回目のロック %d / %d フレーム（線 押した 8 割以上）" % (locked, pressed))
            if not near(fly, dist / 22.5, 0.01) or not (fly - 0.02 <= arr <= fly + 0.05):
                bad.append("1 回目 飛ぶ %.3f・距離 ÷ 22.5 = %.3f・届いた − 撃った %.3f（線 飛ぶ = 距離 ÷ 22.5 ± 0.01・届き −0.02〜+0.05 秒）" % (fly, dist / 22.5, arr))
            if heal != 250 or heal2 != 250:
                bad.append("回復 +%d・+%d（線 250）" % (heal, heal2))
            if not (12.0 <= gap2 <= 13.5):
                bad.append("2 回目が 1 回目から %.2f 秒（線 12.0〜13.5 = 再使用 12 秒）" % gap2)
            if injf != "いいえ" or injcd != "いいえ":
                bad.append("注入 = 撃った %s・再使用 %s（線 いいえ・いいえ = ロック無しの押しは出ない）" % (injf, injcd))
            if hit3 != 2 or cd3 != "いいえ":
                bad.append("3 回目 届いた数 %d・明けが変わった %s（線 2・いいえ = 届く前に倒れたら回復 0）" % (hit3, cd3))
        else:
            if fired or hit or heal or heal2:
                bad.append("口 0 なのに回復の弾が動いた（撃った %d・届いた %d）" % (fired, hit))
            if pressed < 10:
                bad.append("口 0 で Q を押した証人が無い（押していた %d フレーム）" % pressed)
            # 🔴 監査 8 巡目 気づき 3: 台本の機体（S）の名前で絞る（「加速パネルを踏んだ」は数えない = 名前の前の空白で分ける）
            hm = one(r"台本 71（口 \d+）: S (\S+)〔役 2", T, "台本 71 の最初の行（S の名前）")
            #   🔴 監査 9 巡目 気づき 2: 名前の後ろに数字が続く行を数えない
            w = [l for l in ue if "[CC-SKILL]" in l and hm and re.search("加速パネル " + re.escape(hm.group(1)) + r"(?![0-9])", l)]
            info.append("口 0 の Q の証人（加速パネル %s）%d 行" % (hm.group(1) if hm else "—", len(w)))
            if not w:
                bad.append("口 0 で Q が出た証人（[CC-SKILL] 加速パネル）が無い = 陰性対照が空振り")

elif N == 72:
    MN = {}
    for l in T:
        m = re.search(r"台本 72 まとめ (\S+) (.+?)（(XGearCCPawn_\d+〔[^〕]*〕)）: HP (\d+) → 最小 (\d+)（減り (\d+)・まとめの時 (\d+)）・突き出しを受けた (\S+) ｜ 触れていた ([\d.]+) 秒（× 40 = (\d+)）・遅かった ([\d.]+) 秒・倍率の最小 ([\d.]+) ｜ 刻みだけ触れた (\d+)・フレームだけ (\d+)・両方 (\d+) ｜ 速さ: 触れる前の最大 ([\d.]+)・遅い間の最後 ([\d.]+)（比 ([\d.]+)）・遅い間の最小 ([-\d.]+)・切れて 1 秒後 ([-\d.]+) m/s・表の最高速 ([\d.]+)", l)
        if m:
            g = m.groups()
            MN[g[0]] = dict(lost=int(g[5]), burst=g[7], touch=fnum(g[8]), t40=int(g[9]), slow=fnum(g[10]), k=fnum(g[11]), ratio=fnum(g[17]), vmax=fnum(g[20]), vafter=fnum(g[19]), vslow=fnum(g[16]))
    want = ["D", "F1", "F2", "F3", "F4", "A1"]
    miss = [w for w in want if w not in MN]
    if miss:
        bad.append("機体ごとのまとめが無い: " + "・".join(miss) + "（書式が変わったか台本が動いていない）")
    sm = one(r"台本 72 まとめ（口 (\d+)）: 拠点の中の F → 退けた (\d+)・奥の手 (\d+)・場 (\d+) ｜ 場の種類 (\d+) ｜ 本人: 床の上に居たフレーム (\d+) のうち遅かった (\d+) ｜ 表の外れ (-?\d+) 行 ｜ 終わり \+ 0.5 秒で配列から外れた (\S+)", T, "台本 72 まとめ（口）")
    if not miss and sm:
        s = sm.groups()
        info.append(" ｜ ".join("%s 減り %d・突き出し %s・床の上 %.2f 秒（× 40 = %d）・遅い %.2f 秒・k %.2f%s" % (w, MN[w]["lost"], MN[w]["burst"], MN[w]["touch"], MN[w]["t40"], MN[w]["slow"], MN[w]["k"], ("・遅い間の速さ %.1f m/s = 表の最高速 %.1f の %.3f（触れる前の最大との比 %.3f）" % (MN[w]["vslow"], MN[w]["vmax"], MN[w]["vslow"] / max(MN[w]["vmax"], 0.1), MN[w]["ratio"])) if w == "F3" else "") for w in want))
        info.append("拠点の中の F 退けた %s・場の種類 %s・本人 床の上 %s フレームのうち遅い %s・「床の上に居るか」の表の外れ %s 行・配列から外れた %s" % (s[1], s[4], s[5], s[6], s[7], s[8]))
        if RI & 4:
            if s[4] != "8" or s[1] != "1" or s[8] != "はい":
                bad.append("場の種類 %s・拠点の中の F 退けた %s・外れた %s（線 8・1・はい）" % (s[4], s[1], s[8]))
            if int(s[5]) < 100 or s[6] != "0":
                bad.append("本人 床の上 %s フレームのうち遅い %s（線 床の上 100 以上・遅い 0）" % (s[5], s[6]))
            if s[7] != "0":
                bad.append("「床の上に居るか」の表の外れ %s 行（線 0 = 縁 13.9 / 14.1 m・効き始め 1.40 秒・終わり・飛行・上の階・下の階）" % s[7])
            if MN["D"]["lost"] != 0 or MN["D"]["slow"] > 0.0 or MN["D"]["k"] < 1.0:
                bad.append("本人 D 減り %d・遅い %.2f・k %.2f（線 0・0・1.00）" % (MN["D"]["lost"], MN["D"]["slow"], MN["D"]["k"]))
            bursts = [w for w in want if MN[w]["burst"] == "はい"]
            if bursts != ["F1"]:
                bad.append("突き出しを受けた = %s（線 F1 だけ = 突き出しの瞬間に床の上に居た敵へ 1 回・後から入った F2 と走り抜けた F3 は受けない）" % ("・".join(bursts) or "無し"))
            for w in ("F1", "F2", "F3"):
                exp = (150 if w == "F1" else 0) + MN[w]["touch"] * 40.0
                if MN[w]["touch"] <= 0 or abs(MN[w]["lost"] - exp) > 10 or not near(MN[w]["k"], 0.60, 0.005):
                    bad.append("%s 減り %d（線 %s床の上 %.2f 秒 × 40 = %.0f ± 10）・k %.2f（線 0.60）" % (w, MN[w]["lost"], "150 + " if w == "F1" else "", MN[w]["touch"], exp, MN[w]["k"]))
            #   比 = 表の最高速で割る（助走の線に小さな引っ掛かりが在って、触れる前の最大は 14.5 m/s までしか上がらない = 72b2・72b3・72b3i で同じ）
            f3k = MN["F3"]["vslow"] / max(MN["F3"]["vmax"], 0.1)
            if not near(f3k, 0.60, 0.01) or MN["F3"]["vafter"] < 0.85 * MN["F3"]["vmax"]:
                bad.append("F3 遅い間の速さ ÷ 表の最高速 = %.3f（線 0.60 ± 0.01）・切れて 1 秒後 %.1f m/s（線 表の最高速 %.1f の 85 %% 以上 = 戻る）" % (f3k, MN["F3"]["vafter"], MN["F3"]["vmax"]))
            #   🔴 証人: F4 が縁のすぐ外から動いていない（72b2・72b3 では無操作の人の機体が F4 を場の中へ押した = 規則でなく台本の置き方の崩れ）
            f4r = [float(m.group(1)) for m in (re.search(r"｜ F4 [^｜]*? r([\d.]+)", l) for l in T if "台本 72 場 +" in l) if m]
            info.append("F4 の場の真ん中からの距離 %s" % ("%.2f〜%.2f m（%d 行）" % (min(f4r), max(f4r), len(f4r)) if f4r else "行が無い"))
            if len(f4r) < 15 or min(f4r) < 14.4 or max(f4r) > 14.6:
                bad.append("F4 が縁のすぐ外（14.5 m）に居続けていない = 台本の置き方が崩れた（押された）= F4 の行は証拠にならない")
            if MN["F4"]["touch"] > 0 or MN["F4"]["lost"] or MN["F4"]["slow"] > 0:
                bad.append("F4（縁のすぐ外 14.5 m）床の上 %.2f 秒・減り %d・遅い %.2f（線 0 = 場の外では効かない）" % (MN["F4"]["touch"], MN["F4"]["lost"], MN["F4"]["slow"]))
            if MN["A1"]["lost"] != 0 or MN["A1"]["slow"] <= 0 or not near(MN["A1"]["k"], 0.60, 0.005):
                bad.append("A1（味方）減り %d・遅い %.2f・k %.2f（線 0・> 0・0.60 = 味方は遅い・HP 不変）" % (MN["A1"]["lost"], MN["A1"]["slow"], MN["A1"]["k"]))
            offs = [re.search(r"遅さが切れた (\S+) .*?（(\d+) 刻み = [\d.]+ 秒）・触れた時の終わりの刻み − 触れた刻み = (\d+)", l) for l in T if "遅さが切れた" in l]
            offs = [o for o in offs if o]
            info.append("遅さが切れた行 %d（%s）" % (len(offs), "・".join("%s %s / %s 刻み" % (o.group(1), o.group(2), o.group(3)) for o in offs)))
            if len(offs) < 3 or any(o.group(3) != "240" or not (240 <= int(o.group(2)) <= 243) for o in offs):
                #   決めた終わり = ぴったり 240 刻み。実の切れはフレームごとに見る = 1 フレーム（40〜60 fps = 2〜3 刻み）まで遅れて見える
                bad.append("遅さが切れた行（線 3 行以上・決めた終わり 240 刻み = 2.000 秒・実の切れを見たフレーム 240〜243 刻み）")
            pm = one(r"場が置かれた = 種類 (\d+)・床 \([^)]*\)（予想との差 ([\d.]+) cm）・向き [-\d]+°（予想 [-\d]+°）・半径 ([\d.]+) m・始め [\d.]+・終わり [\d.]+（([\d.]+) 秒）・離れて ([\d.]+) 秒・味方 (\d+) %・敵 (\d+) %", T, "場が置かれた")
            if pm:
                p = pm.groups()
                if (p[0], p[2], p[3], p[4], p[5], p[6]) != ("8", "14.0", "8.00", "2.00", "60", "60") or fnum(p[1]) > 1.0:
                    bad.append("場の行 = 種類 %s・差 %s cm・半径 %s・%s 秒・離れて %s・味方 %s %%・敵 %s %%（線 8・≤ 1 cm・14.0・8.00・2.00・60・60）" % p)
            if end:
                e = re.search(r"突き出し (\d+) 回（(\d+)）", end)
                if not e or e.groups() != ("1", "150"):
                    bad.append("終わりの行の突き出し = %s（線 1 回（150））" % (e.group(0) if e else "無し"))
        else:
            if s[4] != "2":
                bad.append("口 0 の場の種類 %s（線 2 = アンカー）" % s[4])
            hurt = [w for w in want if MN[w]["lost"] or MN[w]["touch"] > 0 or MN[w]["burst"] == "はい"]
            if hurt:
                bad.append("口 0 なのに場が効いた: " + "・".join(hurt))

elif N == 73:
    m = one(r"台本 73 まとめ（口 (\d+)・写さない口 (\d+)）: 分身 (\d+) 体 ｜ 出た時の残り: 本物 (\d+) 刻み（([\d.]+) 秒）・分身 (\d+)・(\d+) 刻み ｜ 比べたフレーム (\d+)・遅さの食い違い 分身 1 = (\d+)・分身 2 = (\d+) ｜ 旗 128 の食い違い (\d+)・(\d+) ｜ 遅さが切れた時刻: 本物 ([-\d.]+)・分身 ([-\d.]+)・([-\d.]+)（差 ([-\d.]+)・([-\d.]+) 秒）", T, "台本 73 まとめ")
    if m:
        g = m.groups()
        nd, real, realS, r1, r2, fr, m1, m2, f1, f2, d1, d2 = int(g[2]), int(g[3]), fnum(g[4]), int(g[5]), int(g[6]), int(g[7]), int(g[8]), int(g[9]), int(g[10]), int(g[11]), fnum(g[15]), fnum(g[16])
        info.append("分身 %d 体・残り 本物 %d 刻み・分身 %d・%d ｜ 比べたフレーム %d・遅さの食い違い %d・%d・旗 128 %d・%d ｜ 切れた時刻の差 %+.3f・%+.3f 秒" % (nd, real, r1, r2, fr, m1, m2, f1, f2, d1, d2))
        sd = re.search(r"遅かった機体の秒 ([\d.]+)（分身 ([\d.]+) は別）", end or "")
        if sd:
            info.append("遅かった機体の秒 %s（分身 %s は別・分身の残りの和 %.2f 秒）" % (sd.group(1), sd.group(2), (r1 + r2) / 120.0))
        if nd != 2 or fr < 100:
            bad.append("分身 %d 体・比べたフレーム %d（線 2 体・100 以上）" % (nd, fr))
        elif NOCOPY:
            if min(m1, m2, f1, f2) < 10:
                bad.append("写さない口 1 なのに食い違い %d・%d・旗 %d・%d（線 各 10 以上 = 計器が写しの有無を拾う）" % (m1, m2, f1, f2))
        else:
            if max(m1, m2, f1, f2) > 2 or max(abs(d1), abs(d2)) > 0.05 or abs(r1 - real) > 1 or abs(r2 - real) > 1:
                bad.append("食い違い %d・%d・旗 %d・%d（線 ≤ 2 フレーム）・切れた時刻の差 %+.3f・%+.3f（線 |d| ≤ 0.05）・残り %d・%d / 本物 %d（線 ± 1 刻み）" % (m1, m2, f1, f2, d1, d2, r1, r2, real))
            if not sd or abs(fnum(sd.group(2)) - (r1 + r2) / 120.0) > 0.1:
                bad.append("分身の遅かった秒 %s（線 分身の残りの和 %.2f ± 0.1 秒 = 分身は残りを持って出て使い切る・本物と別に数える）" % (sd.group(2) if sd else "無し", (r1 + r2) / 120.0))
elif N == 77:   # 飛んでいる機体（網の監査 段 2b 1 巡目の後に足した）: 線 = 宙に 3 秒以上・高さの最大 11 m 以上で 減り 0・遅さ 0・150 なし / 着いた後は毎秒 40 と遅さ（同じ機体の陽性の対照）/ 地上の対照 = 150 + 毎秒 40
    m = one(r"台本 77 まとめ（口 (\d+)）: O (.+?) ｜ 飛び始めた (\d+)・降りた (\d+) ｜ 効いている間に円の内の宙に居た ([\d.]+) 秒（床からの高さ ([-\d.]+)〜([-\d.]+) m）・その間の HP の減り (-?\d+)・遅かったフレーム (\d+)・突き出しを受けた (\S+) ｜ 着いた後: 床の上に居た ([\d.]+) 秒（× 40 = (\d+)）・HP の減り (-?\d+)・遅かった ([\d.]+) 秒", T, "台本 77 まとめ")
    c = one(r"台本 77 まとめ（対照）: G (.+?) ｜ 突き出しを受けた (\S+)・床の上に居た ([\d.]+) 秒（× 40 = (\d+)）・HP の減り (-?\d+)・遅かった ([\d.]+) 秒 ｜ 場の種類 (\d+)", T, "台本 77 まとめ（対照）")
    if m and c:
        air, h0, h1, lossA, slowA, bA = fnum(m.group(5)), fnum(m.group(6)), fnum(m.group(7)), int(m.group(8)), int(m.group(9)), m.group(10)
        tG, w40, lossL, slL = fnum(m.group(11)), int(m.group(12)), int(m.group(13)), fnum(m.group(14))
        info.append("宙に %.2f 秒（床から %.1f〜%.1f m）= 減り %d・遅いフレーム %d・150 %s ｜ 着いた後 床の上 %.2f 秒 = 減り %d（× 40 = %d）・遅い %.2f 秒 ｜ 地上の対照: 150 %s・床の上 %s 秒・減り %s・遅い %s 秒" % (
            air, h0, h1, lossA, slowA, bA, tG, lossL, w40, slL, c.group(2), c.group(3), c.group(5), c.group(6)))
        if RI & 4:
            if air < 3.0 or h1 < 11.0:
                bad.append("宙に居た %.2f 秒・高さの最大 %.1f m（線 3 秒以上・11 m 以上）= 飛んでいる機体を確かめていない" % (air, h1))
            if lossA != 0 or slowA != 0 or bA != "いいえ":
                bad.append("飛んでいる間に場が効いた（減り %d・遅いフレーム %d・150 %s）" % (lossA, slowA, bA))
            if tG < 0.5 or abs(lossL - w40) > 5 or slL < tG:
                bad.append("着いた後の陽性の対照が無い（床の上 %.2f 秒・減り %d / %d・遅い %.2f 秒）= 計器が拾えるかを確かめていない" % (tG, lossL, w40, slL))
            if c.group(2) != "はい" or abs(int(c.group(5)) - 150 - int(c.group(4))) > 5 or fnum(c.group(6)) < fnum(c.group(3)):
                bad.append("地上の対照が効いていない（150 %s・減り %s・× 40 = %s・遅い %s 秒）" % (c.group(2), c.group(5), c.group(4), c.group(6)))
        else:
            if lossA or lossL or slowA or slL > 0 or c.group(7) == "8":
                bad.append("口 0 なのに場が効いた")
else:
    bad.append("台本の番号が読めない（exec.txt の xgear.CCRuleTest = %s）" % N)

tag = "台本 %s（口 %s%s）" % (N, RI, "・写さない口 1" if NOCOPY else "")
line = "%s 規則の%s: %s%s" % ("✅" if not bad else "🔴", tag, " ｜ ".join(info) or "—", "" if not bad else " ｜ 🔴 " + " / ".join(bad))
io.open(d + "/" + (sys.argv[2] if len(sys.argv) > 2 else "judge.txt"), "w", encoding="utf-8", newline="\n").write(line + "\n")   # 引数 2 = 書き出す名前（読み直す時は前の judge.txt を残す）
print(line)
sys.exit(0 if not bad else 1)
