# -*- coding: utf-8 -*-
"""RI1 段 4・4b: ストア（口 16）の実キーのリグ（xgear.CCStoreRigKeys）の記録を突き合わせる。UE なし。
  py -3 -X utf8 tools/net/xgear_rdm_store_check.py <ue.log> [--selftest] [--role brk|kit|pan|sen|bea]
  --role = 人の機体のロールの専用アイテム（口 32 が入のランで枠 3 に出る品。🔴 段 5a D: 試しの品 t_now・t_v は行ごと消した = 枠 3 は本物の専用アイテムで見る）
  読む行 = [CC-STORE-RIG]（リグが入れたキー）・[CC-STORE] 口 16:（手元）・[CC-RDM]（規則）。スタンドアロンの 1 本の記録（3 つが同じログに並ぶ）。
  行:
    1 リグが手を読んだ・並びの式の確かめ（エンジンの中）が ✅ で 🔴 が 0
    2 枠の動き（段 4b = サーバーの欄・🔴 段 5a = 枠ごとの並び）: 「N 番の枠が替わった」を、この道具の式でなぞって同じ（初めて = その枠の並びの頭・買う = 空になる + 買えたの行と同じ品・
      5 秒の後 = その枠の並びの次の品〔並びが 1 品 = 同じ品・砂時計の効果を持っている間は砂時計を飛ばす = 規則の「効果を持った」「持っていた効果から」の行で追う〕・空が届いてから 4.90〜5.25 秒）。
      品 → 品（空を通らない替わり）は 🔴。証人 = 5 秒の後に品が出た回数（うち砂時計を飛ばした回数を行の後ろに出す）
    3 タップ（0.75 秒以下の押し）と空の枠の押しで、枠が替わらない・買わない（「満ちる前に離した」の行の枠 = 押した時の枠・空の枠の押しの間にその品の「満ちた」が無い）
    4 買えた: 規則の行と手元の行が、品・行き先（その場 / ポーチへ）・残高まで同じ順で同じ
    5 退けた: 規則の理由と手元の理由が同じ順で同じ
    6 使われた: 規則の「使った」と手元の「使われた」が同じ順で同じ品
    7 長押し: 規則の「満ちた」は 96〜99 刻み・数えなかった刻み 0 ／ 手元の「押してから」は 800〜950 ms（リグの長押し = −1 は数えない）
    8 「満ちた」の時刻に、リグの数字キーか左が 0.78 秒より前から押されている（押していない時に買わない）
    9 0.8 秒に届かない押し（0.30〜0.75 秒）の間に「満ちた」が無い（証人 = そういう押しが 1 つ以上）
   10 予約の字が口 16 の行に 0・右長押しの予約の行が口 16 が入った後に 0
   11 0.9 秒以上の数字キーの押し（押した時に枠に品が在る）は、0.78〜1.00 秒の後に必ず「満ちた」（証人 = ほかの数字キーを押したままの押しが 1 つ以上 = §16.18 H の F-3。🔸 出撃の直後 0.5 秒より前に押し始めた手には成り立たない = 留めを消す口の後は離すまで数えない・実装の監査 2 巡目 W-2 = リグは 0.5 秒より後から押す）
  --selftest = 陰性対照: 行ごとに記録を 1 か所書き換えた写しで、その行が 🔴 になるか（14 本）
"""
import io
import re
import sys

ORDER = ["cond", "mega", "hglass"]   # 品の表の順（XGearCC::Rdm::Items）。--role が在れば、その専用アイテムを後ろに足す（main）
ROLE_ITEMS = ("brk", "kit", "pan", "sen", "bea")
NUM = {"cond": 0, "mega": 1, "hglass": 2, "brk": 3, "kit": 4, "pan": 5, "sen": 6, "bea": 7}   # 品の番号（規則の「満ちた」の行）
NROW = 11
OTHER = [0]   # 🔴 段 5a D: 直前の check() が捨てた「人でない機体の規則の行」の数
SKIPS = [0]   # 🔴 段 5a: 直前の check() が数えた「砂時計を飛ばした」回数（行 2 の後ろに出す）


SLOT = {"cond": 1, "mega": 2, "hglass": 2, "brk": 3, "kit": 3, "pan": 3, "sen": 3, "bea": 3}   # 🔴 段 5a（docs/100 §19 の 1）: 品の表の列 Slot = その品が出る枠（1〜3）


def next_in_slot(line, cur, skip):
    """枠の並び line を cur の次から 1 周 見て、skip でない最初の品（XGearCC::Rdm::NextInSlot と同じ式）。無ければ None。cur が None = 頭から"""
    if not line:
        return None
    i = line.index(cur) if cur in line else -1
    for k in range(1, len(line) + 1):
        c = line[(i + k) % len(line)]
        if c != skip:
            return c
    return None


def body(ln, tag):
    return ln[ln.index(tag):].rstrip()


def check(text):
    L = text.splitlines()
    OTHER[0] = 0
    ev = []     # (種類, 中身…) を記録の順に
    for ln in L:
        if "[CC-STORE-RIG]" in ln:
            s = body(ln, "[CC-STORE-RIG]")
            m = re.search(r"t=([\d.]+) (\w+) を押した（([\d.]+) 秒）", s)
            if m:
                ev.append(("down", float(m.group(1)), m.group(2), float(m.group(3))))
                continue
            m = re.search(r"t=([\d.]+) (\w+) を離した", s)
            if m:
                ev.append(("up", float(m.group(1)), m.group(2)))
                continue
            ev.append(("rig", s))
        elif "[CC-STORE]" in ln:
            ev.append(("st", body(ln, "[CC-STORE]")))
        elif "[CC-RDM]" in ln:
            _b = body(ln, "[CC-RDM]")
            _m = re.match(r"\[CC-RDM\] t=[\d.]+ ([A-Z][A-Z0-9_ ]*?): ", _b)
            if _m and _m.group(1) != "PILOT":
                OTHER[0] += 1   # 🔴 段 5a D: 口 32 が入 = bot も買う（規則の口 BotStore）= 人の機体（PILOT）の行だけを比べる。捨てた行の数は行 1 の後ろに出す
                continue
            ev.append(("rd", _b))
    bad = {i: [] for i in range(1, NROW + 1)}
    wit = {i: 0 for i in range(1, NROW + 1)}

    # 1
    rig_n = [int(m.group(1)) for k in ev if k[0] == "rig" for m in [re.search(r"(\d+) 手を読んだ", k[1])] if m]
    chk = [k[1] for k in ev if k[0] == "st" and "並びの式の確かめ" in k[1]]
    wit[1] = len(chk)
    if not rig_n or rig_n[0] <= 0:
        bad[1].append("リグが手を読んだ行が無い")
    if not chk or any("✅ 同じ" not in c for c in chk):
        bad[1].append("並びの式の確かめの行が無いか 🔴（%d 行）" % len(chk))

    # 2・3・11（段 4b）: 記録の順になぞる
    full_all = [(float(m.group(1)), int(m.group(2))) for k in ev if k[0] == "rd" for m in [re.search(r"t=([\d.]+) .*?長押しが満ちた（品の番号 (\d+)・", k[1])] if m]
    slots, held, line = None, [None, None, None], None
    emp_buy, taps, empties, longs, n_ref = [], 0, 0, [], 0
    n_skip, eff = 0, False
    open_dn = {}          # 押されている数字キー → (押した時刻, 秒)
    stops = []            # 長押しを止めた・画面の出入りの時刻（行 11 が飛ばす）
    tnow = 0.0
    for k in ev:
        if k[0] == "down":
            tnow = k[1]
            for kk in [x for x in open_dn if open_dn[x][0] + open_dn[x][1] < tnow - 0.05]:
                del open_dn[kk]
            if k[2] in ("r", "esc"):
                stops.append(tnow)
            if k[2] in ("1", "2", "3") and slots is not None:
                i = int(k[2]) - 1
                if slots[i] == "-":
                    empties += 1
                    it = held[i]
                    hit = [t for t, n in full_all if it is not None and n == NUM.get(it, -9) and k[1] <= t <= k[1] + k[3] + 0.25]
                    if hit:
                        bad[3].append("t=%.2f: 空の %d 番の枠を押している間に、その品（%s）の「満ちた」（t=%.2f）" % (k[1], i + 1, it, hit[0]))
                else:
                    if k[3] <= 0.75:
                        taps += 1
                    if k[3] >= 0.9:
                        longs.append((k[1], k[3], slots[i], bool([x for x in open_dn if x != k[2]])))
                open_dn[k[2]] = (k[1], k[3])
            continue
        if k[0] == "up":
            tnow = k[1]
            open_dn.pop(k[2], None)
            continue
        if k[0] == "rd":
            # 並びを決めるのは規則の行（手元の「初めて」の行は、値段の組と試しの行が届く前に出る事が在る = 試しの行 0 と書く）
            m = re.search(r"ストアが入（口 (\d+)）.*?試しの行 (\d)", k[1])
            if m:
                line = [x for x in ORDER if (x not in ROLE_ITEMS or (int(m.group(1)) & 32) != 0) and ((int(m.group(1)) & 8) != 0 or x not in ("cond", "mega"))]
            # 🔴 段 5a: 砂時計の効果を持っているか（人の機体 = PILOT の規則の行で追う）
            if " PILOT: hglass の効果を持った" in k[1]:
                eff = True
            elif " PILOT: 使った hglass（倒された刻みに、持っていた効果から）" in k[1]:
                eff = False
            continue
        if k[0] != "st":
            continue
        s = k[1]
        if "長押しを止めた" in s:
            stops.append(tnow)
            continue
        m = re.search(r"枠 = サーバーの欄を読む（初めて）= \[(.+?)\]（値段の組 \d+・試しの行 (\d)・シールドの口 (\d)", s)
        if not m:
            m = re.search(r"枠を並びの頭から置いた = \[(.+?)\]（並び \d+ 品・値段の組 \d+・試しの行 (\d)・シールドの口 (\d)", s)   # 前の段の記録（行 11 の陽性対照に使う）
        if m:
            slots = m.group(1).split("・")
            held = [None, None, None]
            if line is None:
                line = [x for x in ORDER if (m.group(3) == "1" or x not in ("cond", "mega"))]
            continue
        m = re.search(r"(\d) キーを離した（(\d+) ms・満ちる前）= 何も起きない（枠 \[(.+?)\] のまま）", s)
        if m and slots is not None:
            wit[3] += 1
            if m.group(3).split("・") != slots:
                bad[3].append("%s キーを短く離した後の枠 [%s] ｜ 道具 %s" % (m.group(1), m.group(3), slots))
            continue
        m = re.search(r"(\d) 番の枠が替わった（サーバーの欄）(.+?) → (.+?) = \[(.+?)\](?:（(.*?)）)?$", s)
        if m and slots is not None:
            i = int(m.group(1)) - 1
            a, b, note = m.group(2), m.group(3), m.group(5) or ""
            sl = [x for x in line if SLOT[x] == i + 1]
            skip = "hglass" if eff else None
            if a == "品が無い" and b in ORDER:
                want = next_in_slot(sl, None, skip)
                if b != want:
                    bad[2].append("%d 番（初めて）: 記録 %s ｜ 道具 %s" % (i + 1, b, want))
                slots[i], held[i] = b, None
            elif a in ORDER and b.startswith("空（次の品を待っている"):
                if slots[i] != a:
                    bad[2].append("%d 番が空に: 記録の前の品 %s ｜ 道具 %s" % (i + 1, a, slots[i]))
                emp_buy.append(a)
                slots[i], held[i] = "-", a
            elif a.startswith("空（待っている") and b in ORDER:
                n_ref += 1
                want = next_in_slot(sl, held[i], skip) if held[i] else None
                if b != want:
                    bad[2].append("%d 番（5 秒の後）: 記録 %s → %s ｜ 道具 %s → %s（枠の並び %s・効果 %d）" % (i + 1, held[i], b, held[i], want, sl, int(eff)))
                if eff and held[i] and next_in_slot(sl, held[i], None) == "hglass" and want != "hglass":   # 効果が無ければ砂時計が出た所だけ数える
                    n_skip += 1
                ms_ = re.search(r"空が届いてから ([\d.]+) 秒", note)
                if not ms_ or not (4.90 <= float(ms_.group(1)) <= 5.25):
                    bad[2].append("%d 番: 空が届いてから %s 秒（4.90〜5.25 のはず）" % (i + 1, ms_.group(1) if ms_ else "分からない"))
                slots[i], held[i] = b, None
            else:
                bad[2].append("%d 番: 思わぬ替わり方 %s → %s（品 → 品 = 空を通らない替わり・並びの変化）" % (i + 1, a, b))
                slots[i], held[i] = (b if b in ORDER else "-"), None
            if slots != m.group(4).split("・"):
                bad[2].append("枠の並び: 記録 [%s] ｜ 道具 %s" % (m.group(4), slots))
                slots = m.group(4).split("・")
    wit[2] = n_ref
    SKIPS[0] = n_skip
    st_buy_items = [m.group(1) for k in ev if k[0] == "st" for m in [re.search(r"口 16: 買えた（.*?）品 (\w+) = ", k[1])] if m]
    if slots is None:
        bad[2].append("「枠 = サーバーの欄を読む」の行が無い")
    if n_ref == 0:
        bad[2].append("5 秒の後に品が出た行が 0 = 空振り")
    if emp_buy != st_buy_items:
        bad[2].append("空になった枠の品 %s ｜ 手元の「買えた」 %s" % (emp_buy[:8], st_buy_items[:8]))
    wit[3] += empties
    if taps == 0 or wit[3] - empties == 0:
        bad[3].append("品の在る枠のタップ %d・「満ちる前に離した」の行 %d = 空振り" % (taps, wit[3] - empties))
    if empties == 0:
        bad[3].append("空の枠を押した手が 0 = 空振り")
    n_over = 0
    for t, dur, it, over in longs:
        if any(t <= x <= t + 1.0 for x in stops):
            continue
        wit[11] += 1
        n_over += 1 if over else 0
        if not [1 for tf, n in full_all if n == NUM.get(it, -9) and t + 0.78 <= tf <= t + 1.0]:
            bad[11].append("t=%.2f から %.2f 秒の押し（品 %s%s）に「満ちた」が無い" % (t, dur, it, "・ほかの数字キーを押したまま" if over else ""))
    if wit[11] == 0:
        bad[11].append("0.9 秒以上の押しが 0 = 空振り")
    if n_over == 0:
        bad[11].append("ほかの数字キーを押したままの押しが 0 = キーを重ねた手の証人が無い")

    # 4〜6
    rd_buy = [(m.group(1), "その場" if "その場" in m.group(3) else "ポーチ", int(m.group(4))) for k in ev if k[0] == "rd" for m in [re.search(r"買えた (\w+)（(\d+)）→ (その場で使う|ポーチへ) ｜ 残高 (-?\d+)", k[1])] if m]
    st_buy = [(m.group(1), "その場" if "その場" in m.group(2) else "ポーチ", int(m.group(3))) for k in ev if k[0] == "st" for m in [re.search(r"口 16: 買えた（.*?）品 (\w+) = (その場で使った|ポーチへ) ｜ 残高 (-?\d+)", k[1])] if m]
    wit[4] = len(st_buy)
    if not st_buy or rd_buy != st_buy:
        bad[4].append("規則 %d 行・手元 %d 行 ｜ 最初の違い = %s" % (len(rd_buy), len(st_buy), next(((a, b) for a, b in zip(rd_buy + [None] * 99, st_buy + [None] * 99) if a != b), "数だけ")))
    rd_deny = [(m.group(1), int(m.group(2))) for k in ev if k[0] == "rd" for m in [re.search(r"退けた 品の番号 \d+（(\w+)）= (\d)", k[1])] if m]
    st_deny = [(m.group(2), int(m.group(1))) for k in ev if k[0] == "st" for m in [re.search(r"口 16: 退けられた（.*?）理由 (\d) ｜ 品 (\S+)", k[1])] if m]
    wit[5] = len(st_deny)
    # 🔸 この道具は実キーのリグ（スタンドアロン 1 台・xgear.CCStoreRigKeys）の記録が前提。形 A の xgear.CCRdmRigHold の記録に当てると、手元が品を知らない「-」が理由 3・4 にも出て偽の赤になる（3 巡目 気づき 9）
    # 網の監査 2 巡目 気づき 11: 手元の品が「-」（手元が品を知らない）の時に比べを飛ばしてよいのは、理由 1（表に無い品）と 6（V で使える品が無い）だけ。品まで比べた数が 0 なら空振り
    skip_ = [(x, y) for x, y in zip(rd_deny, st_deny) if y[0] == "-"]
    cmp_ = [(x, y) for x, y in zip(rd_deny, st_deny) if y[0] != "-"]
    if not st_deny or [r for _, r in rd_deny] != [r for _, r in st_deny] or any(x[0] != y[0] for x, y in cmp_):
        bad[5].append("規則 %s ｜ 手元 %s" % (rd_deny[:6], st_deny[:6]))
    elif any(x[1] not in (1, 6) for x, _ in skip_):
        bad[5].append("手元の品が「-」なのに理由が 1・6 でない: %s" % [x for x, _ in skip_ if x[1] not in (1, 6)][:4])
    elif not cmp_:
        bad[5].append("品まで比べた退けが 0（全部「-」= 空振り）")
    rd_use = [m.group(1) for k in ev if k[0] == "rd" for m in [re.search(r": 使った (\w+)（", k[1])] if m]
    st_use = [m.group(1) for k in ev if k[0] == "st" for m in [re.search(r"口 16: 使われた（.*?）品 (\w+) =", k[1])] if m]
    wit[6] = len(st_use)
    if not st_use or rd_use != st_use:
        bad[6].append("規則 %s ｜ 手元 %s" % (rd_use[:8], st_use[:8]))

    # 7〜9
    full = [(float(m.group(1)), int(m.group(2)), int(m.group(3))) for k in ev if k[0] == "rd" for m in [re.search(r"t=([\d.]+) .*?長押しが満ちた（品の番号 \d+・(\d+) 刻み・数えなかった刻み (\d+)", k[1])] if m]
    ms = [int(m.group(1)) for k in ev if k[0] == "st" for m in [re.search(r"押してから (-?\d+) ms", k[1])] if m]
    wit[7] = len([x for x in ms if x >= 0])
    for t, st_, skip in full:
        if not (96 <= st_ <= 99) or skip != 0:
            bad[7].append("t=%.2f: %d 刻み・数えなかった %d" % (t, st_, skip))
    for x in ms:
        if x >= 0 and not (800 <= x <= 950):
            bad[7].append("押してから %d ms" % x)
    if wit[7] == 0 or not full:
        bad[7].append("実キーの長押しの行が 0 = 空振り")
    downs = [k for k in ev if k[0] == "down" and k[2] in ("1", "2", "3", "l")]
    for t, _, _ in full:
        wit[8] += 1
        if not any(d[1] <= t - 0.78 and t <= d[1] + d[3] + 0.15 for d in downs):
            bad[8].append("t=%.2f の「満ちた」の時に押されているキーが無い" % t)
    if wit[8] == 0:
        bad[8].append("「満ちた」の行が 0 = 空振り")
    for d in downs:
        if 0.30 <= d[3] <= 0.75:
            wit[9] += 1
            hit = [t for t, _, _ in full if d[1] <= t <= d[1] + d[3] + 0.25]
            if hit:
                bad[9].append("t=%.2f から %.2f 秒の押しの間に「満ちた」（t=%.2f）" % (d[1], d[3], hit[0]))
    if wit[9] == 0:
        bad[9].append("0.30〜0.75 秒の押しがリグに無い = 空振り")

    # 10
    on = next((i for i, k in enumerate(ev) if k[0] == "rd" and "ストアが入" in k[1]), None)
    wit[10] = len([1 for k in ev if k[0] == "st" and "口 16:" in k[1]])
    n1 = [k[1][:70] for k in ev if k[0] == "st" and "口 16" in k[1] and "予約" in k[1]]
    n2 = [k[1][:70] for i, k in enumerate(ev) if on is not None and i > on and k[0] == "st" and re.search(r"右長押し = .*予約", k[1])]
    if on is None:
        bad[10].append("「ストアが入」の行が無い = 口 16 が入っていない")
    if n1 or n2:
        bad[10].append("予約の字 %d 行・右長押しの予約 %d 行: %s" % (len(n1), len(n2), (n1 + n2)[0]))
    return bad, wit


NAMES = {1: "リグが手を読んだ・並びの式の確かめ ✅", 2: "枠の動き（サーバーの欄）を道具の式でなぞって同じ・5 秒", 3: "タップと空の枠の押しで、枠が替わらない・買わない", 11: "0.9 秒以上の押しは必ず満ちる（キーを重ねても）", 4: "買えた: 規則 = 手元（品・行き先・残高）", 5: "退けた: 規則 = 手元（理由）",
         6: "使われた: 規則 = 手元（品）", 7: "長押し 96〜99 刻み・800〜950 ms", 8: "満ちた時にキーが押されている", 9: "0.8 秒に届かない押しで買わない", 10: "予約の字が 0"}


def report(text, quiet=False):
    bad, wit = check(text)
    ok = not any(bad.values())
    if not quiet:
        for i in range(1, NROW + 1):
            print("  %s %2d %s（証人 %d%s）%s" % ("✅" if not bad[i] else "🔴", i, NAMES[i], wit[i], ("・うち砂時計を飛ばした %d" % SKIPS[0]) if i == 2 else (("・人でない機体の規則の行を捨てた %d" % OTHER[0]) if i == 1 else ""), "" if not bad[i] else " ← " + " / ".join(bad[i][:2])))
        print("[RDM-STORE] %s" % ("✅ %d / %d" % (NROW, NROW) if ok else "🔴 %d / %d" % (sum(1 for i in bad if not bad[i]), NROW)))
    return ok, bad


def selftest(text):
    ok, _ = report(text, quiet=True)
    if not ok:
        print("[RDM-STORE] 🔴 自己試験の元の記録が ✅ でない = 陰性対照にならない")
        return 1

    def sub(pat, rep, flags=0):
        return re.sub(pat, rep, text, count=1, flags=flags)
    cases = [
        (1, sub(r"並びの式の確かめ（(.+?)）: ✅ 同じ", r"並びの式の確かめ（\1）: 🔴 違う")),
        (2, sub(r"（空が届いてから [\d.]+ 秒）", "（空が届いてから 3.10 秒）")),                                   # 5 秒より早く品が出た
        (2, sub(r"(番の枠が替わった（サーバーの欄）空（待っている） → )(\w+)( = \[)", lambda m: m.group(1) + ("hglass" if m.group(2) != "hglass" else "cond") + m.group(3))),   # 次の品が式と違う
        (2, sub(r"(番の枠が替わった（サーバーの欄）)(\w+) → 空（次の品を待っている）", lambda m: m.group(1) + m.group(2) + " → " + ("mega" if m.group(2) != "mega" else "cond"))),   # 買った枠が空にならず、別の品に替わった
        (2, re.sub(r"[^\n]* PILOT: hglass の効果を持った[^\n]*\n", "", text)),   # 🔴 段 5a: 効果を持った行を消す = 道具は「砂時計が出るはず」と読む = 飛ばした所が 🔴（記録に飛ばした所が無ければ当たらない = 手が足りない）
        (3, sub(r"(キーを離した（\d+ ms・満ちる前）= 何も起きない（枠 \[)(\w+|-)", lambda m: m.group(1) + ("hglass" if m.group(2) != "hglass" else "cond"))),   # タップで品が替わった
        (3, None),
        (11, None),
        (4, sub(r"(口 16: 買えた（[^）]*）品 \w+ = (?:その場で使った|ポーチへ) ｜ 残高 )(-?\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 50))),
        (5, sub(r"(口 16: 退けられた（[^）]*）理由 )(\d)", lambda m: m.group(1) + ("5" if m.group(2) != "5" else "4"))),
        (6, sub(r"[^\n]*口 16: 使われた（[^\n]*\n", "")),
        (7, sub(r"押してから (\d+) ms", "押してから 640 ms")),
        (8, sub(r"(長押しが満ちた)", r"\1", 0)),   # 下で作り直す
        (9, None),
        (10, sub(r"(口 16: R = 画面を開いた)", r"\1（予約 1）")),
    ]
    IX = {r: max(i for i, c in enumerate(cases) if c[0] == r) for r in (3, 8, 9, 11)}
    # 3（2 本目）: 空の枠を押している間に、その枠が控えている品の「満ちた」を足す
    m = re.search(r"\[CC-STORE-RIG\] t=([\d.]+) (\d) を押した（[\d.]+ 秒）[^\n]*\n[^\n]*口 16: 数字キー = \d 番の枠は空[^\n]*\n", text)
    if m:
        k_ = int(m.group(2))
        mm = [x for x in re.finditer(r"(\d) 番の枠が替わった（サーバーの欄）(\w+) → 空（次の品を待っている）", text[:m.start()]) if int(x.group(1)) == k_]
        if mm:
            cases[IX[3]] = (3, text.replace(m.group(0), m.group(0) + "[CC-RDM] t=%.2f PILOT: 長押しが満ちた（品の番号 %d・96 刻み・数えなかった刻み 0・倒れている 0・入力の番号 0）\n" % (float(m.group(1)) + 0.05, NUM[mm[-1].group(2)]), 1))
    # 11: ほかの数字キーを押したままの押しの「満ちた」を消す（= 直す前の作り）
    bad0, _ = check(text)
    downs_ = [(float(x.group(1)), x.group(2), float(x.group(3))) for x in re.finditer(r"\[CC-STORE-RIG\] t=([\d.]+) (\d) を押した（([\d.]+) 秒）", text)]
    over_ = [d for d in downs_ if d[2] >= 0.9 and any(o[1] != d[1] and o[0] < d[0] < o[0] + o[2] for o in downs_)]
    for d in over_:
        mm = [x for x in re.finditer(r"[^\n]*\[CC-RDM\] t=([\d.]+) [^\n]*長押しが満ちた[^\n]*\n", text) if d[0] + 0.78 <= float(x.group(1)) <= d[0] + 1.0]
        if mm:
            cases[IX[11]] = (11, text.replace(mm[0].group(0), "", 1))
            break
    # 8: 「満ちた」の時刻を、どのキーも押されていない時刻へずらす
    m = re.search(r"(\[CC-RDM\] t=)([\d.]+)( [^\n]*長押しが満ちた)", text)
    cases[IX[8]] = (8, text.replace(m.group(0), m.group(1) + "1.00" + m.group(3), 1) if m else text)
    # 9: 0.30〜0.75 秒の押しの間に「満ちた」の行を足す
    m = re.search(r"\[CC-STORE-RIG\] t=([\d.]+) ([123l]) を押した（(0\.[3-7]\d) 秒）[^\n]*\n", text)
    cases[IX[9]] = (9, text.replace(m.group(0), m.group(0) + "[CC-RDM] t=%.2f PILOT: 長押しが満ちた（品の番号 0・96 刻み・数えなかった刻み 0・倒れている 0・入力の番号 0）\n" % (float(m.group(1)) + 0.2), 1) if m else text)
    hit = 0
    for i, t2 in cases:
        if t2 is None or t2 == text:
            print("  🔴 陰性対照 %d: 写しが元と同じ（書き換えが当たっていない）" % i)
            continue
        _, bad = report(t2, quiet=True)
        red = [k for k in bad if bad[k]]
        good = i in red
        hit += 1 if good else 0
        print("  %s 陰性対照 %2d（%s）: 🔴 になった行 = %s" % ("✅" if good else "🔴", i, NAMES[i], "・".join(str(x) for x in red) or "無し"))
    print("[RDM-STORE] 自己試験 %d / %d" % (hit, len(cases)))
    return 0 if hit == len(cases) else 1


def main():
    a = sys.argv[1:]
    st = "--selftest" in a
    a = [x for x in a if x != "--selftest"]
    if "--role" in a:
        i = a.index("--role")
        if i + 1 >= len(a) or a[i + 1] not in ROLE_ITEMS:
            print("🔴 --role は %s のどれか" % "・".join(ROLE_ITEMS))
            return 2
        ORDER.append(a[i + 1])
        del a[i:i + 2]
    if len(a) != 1:
        print(__doc__)
        return 2
    text = io.open(a[0], encoding="utf-8", errors="replace").read()
    if st:
        return selftest(text)
    ok, _ = report(text)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
