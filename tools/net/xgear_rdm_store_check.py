# -*- coding: utf-8 -*-
"""RI1 段 4: ストア（口 16）の実キーのリグ（xgear.CCStoreRigKeys）の記録を突き合わせる。UE なし。
  py -3 -X utf8 tools/net/xgear_rdm_store_check.py <ue.log> [--selftest]
  読む行 = [CC-STORE-RIG]（リグが入れたキー）・[CC-STORE] 口 16:（手元）・[CC-RDM]（規則）。スタンドアロンの 1 本の記録（3 つが同じログに並ぶ）。
  行:
    1 リグが手を読んだ・並びの式の確かめ（エンジンの中）が ✅ で 🔴 が 0
    2 枠の送り（タップ・買った後）: 記録の「A → B = [枠]」を、この道具の並びの式（表の順・ほかの 2 枠に出ている品を飛ばす）でなぞって同じ
    3 タップ送りは「その枠の数字キーを離した」直後だけ（押した時に送らない）
    4 買えた: 規則の行と手元の行が、品・行き先（その場 / ポーチへ）・残高まで同じ順で同じ
    5 退けた: 規則の理由と手元の理由が同じ順で同じ
    6 使われた: 規則の「使った」と手元の「使われた」が同じ順で同じ品
    7 長押し: 規則の「満ちた」は 96〜99 刻み・数えなかった刻み 0 ／ 手元の「押してから」は 800〜950 ms（リグの長押し = −1 は数えない）
    8 「満ちた」の時刻に、リグの数字キーか左が 0.78 秒より前から押されている（押していない時に買わない）
    9 0.8 秒に届かない押し（0.30〜0.75 秒）の間に「満ちた」が無い（証人 = そういう押しが 1 つ以上）
   10 予約の字が口 16 の行に 0・右長押しの予約の行が口 16 が入った後に 0
  --selftest = 陰性対照: 行ごとに記録を 1 か所書き換えた写しで、その行が 🔴 になるか（10 本）
"""
import io
import re
import sys

ORDER = ["cond", "mega", "t_now", "hglass", "t_v"]   # 品の表の順（XGearCC::Rdm::Items）


def next_in_line(line, cur, a, b):
    if cur not in line:
        return cur
    i = line.index(cur)
    for k in range(1, len(line) + 1):
        c = line[(i + k) % len(line)]
        if c == cur:
            return cur
        if c != a and c != b:
            return c
    return cur


def body(ln, tag):
    return ln[ln.index(tag):].rstrip()


def check(text):
    L = text.splitlines()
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
            ev.append(("rd", body(ln, "[CC-RDM]")))
    bad = {i: [] for i in range(1, 11)}
    wit = {i: 0 for i in range(1, 11)}

    # 1
    rig_n = [int(m.group(1)) for k in ev if k[0] == "rig" for m in [re.search(r"(\d+) 手を読んだ", k[1])] if m]
    chk = [k[1] for k in ev if k[0] == "st" and "並びの式の確かめ" in k[1]]
    wit[1] = len(chk)
    if not rig_n or rig_n[0] <= 0:
        bad[1].append("リグが手を読んだ行が無い")
    if not chk or any("✅ 同じ" not in c for c in chk):
        bad[1].append("並びの式の確かめの行が無いか 🔴（%d 行）" % len(chk))

    # 2・3
    slots, line, last_up = None, None, None
    for k in ev:
        if k[0] == "up":
            last_up = k
        elif k[0] == "down":
            last_up = None
        if k[0] != "st":
            continue
        s = k[1]
        m = re.search(r"枠を並びの頭から置いた = \[(.+?)\]（並び (\d+) 品・値段の組 \d+・試しの行 (\d)・シールドの口 (\d)", s)
        if m:
            slots = m.group(1).split("・")
            line = [x for x in ORDER if (m.group(3) == "1" or not x.startswith("t_")) and (m.group(4) == "1" or x not in ("cond", "mega"))]
            if len(line) != int(m.group(2)) or slots != line[:3]:
                bad[2].append("並びの頭が違う: 記録 %s（%s 品）｜ 道具 %s" % (slots, m.group(2), line[:3]))
            continue
        m = re.search(r"(\d) 番の枠を次の品へ（(タップ|買った)）(\w+) → (\w+) = \[(.+?)\]", s)
        if m and slots is not None:
            i = int(m.group(1)) - 1
            wit[2] += 1
            want = next_in_line(line, slots[i], slots[(i + 1) % 3], slots[(i + 2) % 3])
            if slots[i] != m.group(3) or want != m.group(4):
                bad[2].append("%d 番: 記録 %s → %s ｜ 道具 %s → %s" % (i + 1, m.group(3), m.group(4), slots[i], want))
            slots[i] = m.group(4)
            if slots != m.group(5).split("・"):
                bad[2].append("枠の並び: 記録 [%s] ｜ 道具 %s" % (m.group(5), slots))
                slots = m.group(5).split("・")
            if m.group(2) == "タップ":
                wit[3] += 1
                if not last_up or last_up[2] != m.group(1):
                    bad[3].append("%d 番のタップ送りの直前が「%s を離した」でない（%s）" % (i + 1, m.group(1), last_up[1:] if last_up else "押している間"))
    if wit[2] == 0:
        bad[2].append("送りの行が 0 = 空振り")
    if wit[3] == 0:
        bad[3].append("タップ送りの行が 0 = 空振り")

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


NAMES = {1: "リグが手を読んだ・並びの式の確かめ ✅", 2: "枠の送りを道具の式でなぞって同じ", 3: "タップ送りはキーを離した直後だけ", 4: "買えた: 規則 = 手元（品・行き先・残高）", 5: "退けた: 規則 = 手元（理由）",
         6: "使われた: 規則 = 手元（品）", 7: "長押し 96〜99 刻み・800〜950 ms", 8: "満ちた時にキーが押されている", 9: "0.8 秒に届かない押しで買わない", 10: "予約の字が 0"}


def report(text, quiet=False):
    bad, wit = check(text)
    ok = not any(bad.values())
    if not quiet:
        for i in range(1, 11):
            print("  %s %2d %s（証人 %d）%s" % ("✅" if not bad[i] else "🔴", i, NAMES[i], wit[i], "" if not bad[i] else " ← " + " / ".join(bad[i][:2])))
        print("[RDM-STORE] %s" % ("✅ 10 / 10" if ok else "🔴 %d / 10" % sum(1 for i in bad if not bad[i])))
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
        (2, sub(r"（タップ）(\w+) → (\w+) = \[", r"（タップ）\1 → cond = [")),
        (3, sub(r"(\[CC-STORE-RIG\] t=[\d.]+ )(\d)( を離した[^\n]*\n(?:[^\n]*\n)?[^\n]*番の枠を次の品へ（タップ）)", lambda m: m.group(1) + ("1" if m.group(2) != "1" else "2") + m.group(3))),
        (4, sub(r"(口 16: 買えた（[^）]*）品 \w+ = (?:その場で使った|ポーチへ) ｜ 残高 )(-?\d+)", lambda m: m.group(1) + str(int(m.group(2)) + 50))),
        (5, sub(r"(口 16: 退けられた（[^）]*）理由 )(\d)", lambda m: m.group(1) + ("5" if m.group(2) != "5" else "4"))),
        (6, sub(r"[^\n]*口 16: 使われた（[^\n]*\n", "")),
        (7, sub(r"押してから (\d+) ms", "押してから 640 ms")),
        (8, sub(r"(長押しが満ちた)", r"\1", 0)),   # 下で作り直す
        (9, None),
        (10, sub(r"(口 16: R = 画面を開いた)", r"\1（予約 1）")),
    ]
    # 8: 「満ちた」の時刻を、どのキーも押されていない時刻へずらす
    m = re.search(r"(\[CC-RDM\] t=)([\d.]+)( [^\n]*長押しが満ちた)", text)
    cases[7] = (8, text.replace(m.group(0), m.group(1) + "1.00" + m.group(3), 1) if m else text)
    # 9: 0.30〜0.75 秒の押しの間に「満ちた」の行を足す
    m = re.search(r"\[CC-STORE-RIG\] t=([\d.]+) ([123l]) を押した（(0\.[3-7]\d) 秒）[^\n]*\n", text)
    cases[8] = (9, text.replace(m.group(0), m.group(0) + "[CC-RDM] t=%.2f PILOT: 長押しが満ちた（品の番号 0・96 刻み・数えなかった刻み 0・倒れている 0・入力の番号 0）\n" % (float(m.group(1)) + 0.2), 1) if m else text)
    hit = 0
    for i, t2 in cases:
        if t2 == text:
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
