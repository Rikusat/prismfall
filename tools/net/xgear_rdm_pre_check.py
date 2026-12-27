#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_rdm_pre_check.py — 出撃の前の秒読みの間の配り方と「買えない」の確かめ（RI1 段 5c A・DESIGN_ri1.md §16.21 G の 3〜9）。UE は走らせない = ログを読むだけ。

  使い方:
    py -3 -X utf8 tools/net/xgear_rdm_pre_check.py <手元のログ> --role <0|1|2|3|4> [--server <サーバーのログ>] [--want deal|none|off|late] [--rig hold|holdoff|cross|crossbug|open|openoff] [--scope gate|off] [--rere <前のロール>] [--back 0|15]
      手元のログ = スタンドアロンなら ue.log 1 本（サーバーと手元が同じ）・形 A なら client.log（--server に server.log）
      --want deal = 配る（既定）/ none = 口 0（xgear.CCRi 0）/ off = 陰性対照 xgear.CCPreDeal 0（出撃の後は口 63 のまま）/ late = 試合が始まってから入った人（形 A）
      --rere R    = 秒読みの間に、ロール R から --role へ選び直した（形 A・xgear.CCRoleReq）
      --back N    = 秒読みの途中で xgear.CCRi を 63 → N（0 か 15）へ替えた（xgear.CCRoleScriptFile の負の秒）
      --rig hold  = 秒読みの間に実キーで押した（xgear.CCStoreRigKeys に負の秒）= 長押しが始まらない・買えた 0・出撃の後の押し直しは満ちる
      --rig holdoff = 同じ手で、買う方の門だけ外す（xgear.CCPreGate 6・ビルド s5c_a1 では 2）= 手元の長押しは秒読みの間に始まる・それでもサーバーは買わせない（陰性対照 + サーバーの守り）
      --rig cross = 形 A・手元の門を外し、出撃の 1 秒前から出撃の後まで買う印を送り続ける（サーバーに xgear.CCRdmStart 10000）= 印は届いている・全部「離すまで数えない」・満ちた 0・買えた 0（金は在る）
      --rig crossbug = 同じ形 + サーバーに xgear.CCRdmBug 22（1 度離すまで数えない を立てない）= 満ちた・買えた が 1 行以上（陽性対照 = cross の 0 が空振りでない事）
      --rig open  = 秒読みの間に R で画面を開いたまま出撃し、出撃の後にもう 1 度 R で開く = 出撃の瞬間に閉じる・後から自分で開いた画面は開いたまま
      --rig openoff = 陰性対照 xgear.CCPreGate 3（出撃で閉じる枝だけ外す）= 出撃の後も開いたまま
      --scope gate = 秒読みの間に右クリックを押した = 「スコープ 入」が出撃の前に 0 行・後に 1 行以上（口 0 でも同じ = 前から入らない）
      --scope off  = 陰性対照 xgear.CCPreGate 5（スコープの門だけ外す・ビルド s5c_a1 では 1）= 出撃の前に 1 行以上 入る
    py -3 -X utf8 tools/net/xgear_rdm_pre_check.py <手元のログ> --role N --selftest   # 陰性対照 = ログの写しを 1 つずつ壊して、それぞれ ❌ になるか
  終了コード 0 = 全部 ✅
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

BUY_RE = re.compile(r"\[CC-RDM\] t=\S+ .+?: (?:買えた|退けた|長押しが満ちた|使った|V = )")
OTH_RE = re.compile(r"ほかの機体 ([1-9]\d*) 機 = 枠が 0 でない 0 機・効果が 0 でない 0 機")   # 🔴 監査 3 巡目 5: 見る相手が 1 機以上 居る事も
OWN_RE = re.compile(r"自分 = 枠 ([0-9A-Fa-f]{6})・")   # [CC-STORE-NET4B] の行の、自分の枠
T_RE = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\]\[[ 0-9]*\]")
DEPLOY = "[CC-RULE] t=0.00 相 = 試合（出撃）"
NEW = {0: ("E", "U56", "オーバードライブ"), 1: ("F", "U58", "スローフィールド"), 2: ("Q", "U57", "リペアショット")}   # 口 63 で名前と絵が替わる 3 つ
OLD = {0: ("E", "U22", "アーマーブレイク"), 1: ("F", "U26", "アンカーフィールド"), 2: ("Q", "U27", "リペアビーム")}
ITEM = {0: "brk", 1: "kit", 2: "pan", 3: "sen", 4: "bea"}   # 3 番の枠 = ロール専用アイテム


def human(sv):
    """サーバーの記録の「人」の名前（[CC-RDM-M] の行）"""
    for _t, l in sv:
        m = re.search(r"\[CC-RDM-M\] .*?｜ (.+?)（チーム \d・役 \d・人）", l)
        if m:
            return m.group(1)
    return ""


def rows(path):
    out = []
    for l in io.open(path, encoding="utf-8", errors="replace"):
        m = T_RE.match(l)
        if m:
            out.append((dt.datetime.strptime(m.group(1) + "000", "%Y.%m.%d-%H.%M.%S:%f"), re.sub(r"^\[[^\]]*\]\[[ 0-9]*\]LogTemp: (?:Warning|Error|Display): ", "", l.rstrip("\n"))))
    return out


def check(cl, sv, a, say=True):
    """cl = 手元の行・sv = サーバーの行。返り = (全部 ✅ か, 行の一覧)"""
    res = []

    def row(ok, what):
        res.append((bool(ok), what))
    ds = [t for t, l in sv if l.startswith(DEPLOY)]
    if len(ds) != 1:
        row(False, "サーバーの出撃の行が %d 行（1 のはず）= 読めない" % len(ds))
        return False, res
    d = ds[0]
    pre_s, post_s = [l for t, l in sv if t < d], [l for t, l in sv if t >= d]
    # 手元の時計 = 同じ PC の壁の時計（形 A も）。手元の「出撃の前」は、サーバーの出撃の行の時刻より前
    pre_c, post_c = [(t, l) for t, l in cl if t < d], [(t, l) for t, l in cl if t >= d]
    # 0 手元のログが、出撃の後も続いている（🔴 監査 3 巡目 5: 途中で切れたログでは「出撃の後に替わらない = 0 行」が空振りで通る）
    tail = (cl[-1][0] - d).total_seconds() if cl else -1.0
    row(tail >= 3.0, "手元のログは出撃の %.1f 秒後まで続いている（3 秒以上のはず）" % tail)
    if a.want == "deal" and a.back is None:
        # 値段の組 = 出撃の前の手元・後の手元・規則の 3 つが同じ / 出撃の後の HUD の枠 = 前と同じ（買うと枠が空になるのは正しい = 買う前の行だけ）
        pc = [set(m.group(1) for m in (re.search(r"\[CC-STORE\] 口 16.*値段の組 (\d)", l) for _t, l in x) if m) for x in (pre_c, post_c)]
        ps = set(m.group(1) for m in (re.search(r"ストアが入（口 \d+）: 値段の組 (\d)", l) for l in post_s) if m)
        row(pc[0] and ps and len(pc[0] | pc[1] | ps) == 1, "値段の組 = 出撃の前の手元 %s・後の手元 %s・規則 %s（同じはず）" % tuple("/".join(sorted(x)) or "—" for x in (pc[0], pc[1], ps)))
        h1 = [l for _t, l in post_c if l.startswith("[CC-STORE] 口 16 の HUD:")]
        h0 = [l for l in h1 if "・買えた 0・" in l]
        if h0 or not h1:
            row(h0 and all("枠 [cond・mega・%s]" % ITEM[a.role] in l for l in h0), "出撃の後の HUD の枠 = 前と同じ [cond・mega・%s]（買う前の行 %d）" % (ITEM[a.role], len(h0)))
        elif say:
            print("  🔸 出撃の後の HUD の枠 = 見ていない（買った後の行しか無い・%d 行）" % len(h1))
    # 1 配った行
    dealt = [l for l in pre_s if "出撃の前: 口の写しを配った" in l]
    zero = [l for l in pre_s if "出撃の前: 口 0 = 何も配らない" in l]
    if a.back is not None:
        row(len(dealt) == (2 if a.back else 1) and "xgear.CCRi 63" in dealt[0], "秒読みの間に、まず 63 を配った（配った行 %d）" % len(dealt))
        if a.back:
            m = re.search(r"xgear\.CCRi (\d+)・.*初めの枠を見せた機体 (\d+) / (\d+)", dealt[-1]) if dealt else None
            row(m and int(m.group(1)) == a.back and m.group(2) == "0", "途中で %d へ替わった = 枠の欄が 0 でない機体 %s（0 のはず）" % (a.back, m.group(2) if m else "—"))
        else:
            bk = [l for l in pre_s if "出撃の前: 口が 0 になった = 写しと枠を 0 へ戻した" in l]
            row(len(bk) == 1 and "（写し 0・0・枠の欄が 0 でない機体 0 / " in bk[0], "途中で 0 へ替わった = 写しも枠も 0 へ戻した（%s）" % (bk[0].split("戻した")[-1] if bk else "行が無い"))
    elif a.want == "late":
        row(len(dealt) == 1, "サーバーは秒読みの間に配っている（行 %d）" % len(dealt))
        seen = [l for _t, l in pre_c if l.startswith(("[CC-HUD-PARTS]", "[CC-STORE]"))]
        row(not seen, "この人は、出撃の後に入った（出撃の前の手元の HUD とストアの行 %d = 0 のはず）" % len(seen))
    elif a.want == "deal":
        m = re.search(r"xgear\.CCRi (\d+)・xgear\.CC5t (\d+)・xgear\.CCTune (\d+)）・初めの枠を見せた機体 (\d+) / (\d+)", dealt[0]) if dealt else None
        row(len(dealt) == 1 and not zero and m and m.group(1) == "63", "秒読みの間に配った行 1・何も配らない行 0（今 %d・%d）%s" % (len(dealt), len(zero), "・" + dealt[0].split("配った")[-1][:90] if dealt else ""))
    else:
        row(len(zero) == 1 and not dealt, "秒読みの間に「何も配らない」の行 1・配った行 0（今 %d・%d）" % (len(zero), len(dealt)))
    # 2 技の絵（手元の HUD の証人の行）
    if a.role in NEW and a.want == "late":
        k, u, nm = NEW[a.role]
        art = [l for _t, l in post_c if "[CC-HUD-PARTS] 技の絵 役 %d の %s = " % (a.role, k) in l]
        row(art and all("= %s ｜ 名前 %s" % (u, nm) in l for l in art[-1:]), "入った後の技の絵 = 役 %d の %s = %s %s（行 %d）" % (a.role, k, u, nm, len(art)))
    elif a.role in NEW and a.back is not None:
        now = a.back
        k, u, nm = NEW[a.role] if (now and a.role != 2) or (now & 2 and a.role == 2) else OLD[a.role]
        art = [l for _t, l in pre_c if "[CC-HUD-PARTS] 技の絵 役 %d の %s = " % (a.role, k) in l]
        # 証人の行は絵が替わった時だけ出る = 63 → 15 では絵が同じ = 新しい行は出ない（最後の行の絵だけを見る）。63 → 0 では替わる = その時の口の数も見る
        row(art and ("= %s ｜ " % u) in art[-1] and (u == NEW[a.role][1] or art[-1].endswith("口 xgear.CCRi %d" % now)),
            "出撃の前の最後の技の絵 = %s（%s・今 %s）" % (u, "口 %d の数も同じ行で見た" % now if u != NEW[a.role][1] else "🔸 %d では絵が替わらない = 行が出ない = この行は口の数を見ていない。替わった事は上のサーバーの行で見た" % now, art[-1].split("技の絵 ")[-1] if art else "行が無い"))
        row(any(("= %s ｜ " % NEW[a.role][1]) in l and l.endswith("口 xgear.CCRi 63") for l in art), "替える前は、今の技の絵が出ていた（%s・口 63）" % NEW[a.role][1])
    elif a.role in NEW:
        k, u, nm = NEW[a.role] if a.want == "deal" else OLD[a.role]
        art = [l for _t, l in pre_c if "[CC-HUD-PARTS] 技の絵 役 %d の %s = " % (a.role, k) in l]
        want = "[CC-HUD-PARTS] 技の絵 役 %d の %s = %s ｜ 名前 %s・口 xgear.CCRi %d" % (a.role, k, u, nm, 63 if a.want == "deal" else 0)
        row(art and art[-1].startswith(want), "出撃の前の最後の技の絵 = 役 %d の %s = %s %s（今 %s）" % (a.role, k, u, nm, art[-1].split("技の絵 ")[-1] if art else "行が無い"))
        late = [l for _t, l in post_c if "[CC-HUD-PARTS] 技の絵 役 %d の" % a.role in l]
        if a.want == "deal":
            row(not late, "出撃の後に技の絵が替わらない（替わった行 %d）" % len(late))
        elif a.want == "off":
            row(any(NEW[a.role][1] in l for l in late), "陰性対照: 出撃の後に今の技へ替わる行が在る（%d 行）" % len(late))
        else:
            # 🔸 サポートの Q は、口 2 が切なら前の版から 1 回だけ替わる（xgear.CC5t の写しが出撃の瞬間に届く = U27 → U49。名前はリペアビームのまま）。s5a の 5 本（shot_d5a〜e・口 56）と同じ
            okl = ["[CC-HUD-PARTS] 技の絵 役 2 の Q = U49 ｜ 名前 リペアビーム・口 xgear.CCRi 0"] if a.role == 2 else []
            row(late == okl, "口 0: 出撃の後の技の絵 = 前の版と同じ（替わった行 %d・前の版 %d）%s" % (len(late), len(okl), "" if late == okl else " " + " / ".join(l.split("技の絵 ")[-1] for l in late)[:160]))
    # 3 枠（手元に届いた欄 = 「N 番の枠が替わった」の行・規則の側の比べ）
    slot_pre = [l for _t, l in pre_c if re.search(r"\[CC-STORE\] 口 16: \d 番の枠が替わった（サーバーの欄）", l) or "[CC-STORE] 口 16: 枠 = サーバーの欄を読む（初めて）" in l]
    last = re.search(r"= \[([^・\]]*)・([^・\]]*)・([^・\]]*)\]", slot_pre[-1]) if slot_pre else None
    got = [x for x in (last.groups() if last else ()) if x not in ("-", "")]
    wit = [l for l in post_s if "出撃の前に見せた枠と、規則が置いた枠" in l]
    if a.back is not None:
        want3 = "[CC-RDM] " if a.back & 16 else ""
        row(not want3 and not [l for l in post_s if "[CC-RDM] " in l and "ストアが入" in l], "出撃の後、ストアの回りは走らない（口 %d）" % a.back)
    elif a.want == "late":
        sl = [l for _t, l in post_c if "[CC-STORE] 口 16: 枠 = サーバーの欄を読む（初めて）" in l or "番の枠が替わった（サーバーの欄）" in l]
        row(sl and ("= [cond・mega・%s]" % ITEM[a.role]) in " ".join(sl), "入った後に手元の枠が 3 つ = [cond・mega・%s]（枠の行 %d・初めの行 %s）" % (ITEM[a.role], len(sl), sl[0].split("口 16: ")[-1][:80] if sl else "無い"))
        net = [l for _t, l in post_c if l.startswith("[CC-STORE-NET4B]")]
        own = [m.group(1) for m in (OWN_RE.search(l) for l in net) if m]
        row(net and all(OTH_RE.search(l) for l in net) and len(own) == len(net) and all(o != "000000" for o in own),
            "ほかの機体の枠が手元に届いていない（行 %d）・自分の枠は届いている（%s）" % (len(net), "・".join(own[:4]) or "読めない"))
    elif a.want == "deal":
        row(got == ["cond", "mega", ITEM[a.role]], "出撃の前に手元の枠が 3 つ = [cond・mega・%s]（今 [%s]）" % (ITEM[a.role], "・".join(last.groups()) if last else "行が無い"))
        if a.rere is not None:
            rq = [l for _t, l in pre_c if "[CC-ROLE] 手元: ロールを頼んだ" in l]
            old = [l for l in slot_pre if ITEM[a.rere] + "]" in l]
            row(rq and old, "秒読みの間にロールを頼んだ（行 %d）・頼む前の枠 3 = %s（行 %d）→ 今の枠 3 = %s" % (len(rq), ITEM[a.rere], len(old), ITEM[a.role]))
        row(len(wit) == 1 and re.search(r"同じ (\d+) 機・違う 0 機・見せていない 0 機 ✅", wit[0]) and int(re.search(r"同じ (\d+) 機", wit[0]).group(1)) > 0, "規則が置いた枠と同じ: %s" % (wit[0].split("規則が置いた枠: ")[-1] if wit else "行が無い"))
        chg = [l for _t, l in post_c if re.search(r"\[CC-STORE\] 口 16: \d 番の枠が替わった（サーバーの欄）品が無い →", l)]
        row(not chg, "出撃の後に、空から品へ替わる枠が無い（%d 行）" % len(chg))
        hud = [l for _t, l in pre_c if l.startswith("[CC-STORE] 口 16 の HUD:")]
        row(hud and "残高 0・" in hud[-1], "出撃の前にストアの HUD が描かれている・残高 0（行 %d%s）" % (len(hud), "・" + hud[-1].split("HUD: ")[-1][:60] if hud else ""))
    else:
        row(not slot_pre, "出撃の前に手元の枠の行が無い（%d 行）" % len(slot_pre))
        if a.want == "off":
            row(len(wit) == 1 and "🔸 秒読みの間は配っていない" in wit[0], "規則の行が「配っていない」（%s）" % (wit[0].split("規則が置いた枠: ")[-1] if wit else "行が無い"))
        else:
            row(not wit and not [l for l in post_s if "[CC-RDM] " in l and "ストアが入" in l], "口 0: ストアの回りが 1 度も走らない（証人の行 %d）" % len(wit))
    # 3b ほかの機体の持ち主だけの欄が手元に届いていない（形 A の時だけ意味がある = サーバーは持っている）
    if not a.server and a.want == "deal":
        net = [re.search(r"ほかの機体 (\d+) 機 = 枠が 0 でない (\d+) 機", l) for _t, l in pre_c if l.startswith("[CC-STORE-NET4B]")]
        net = [m for m in net if m]
        row(net and all(m.group(1) == m.group(2) != "0" for m in net), "計器の対照: スタンドアロンでは、ほかの機体の枠も見える（%s）= 形 A の 0 機が空振りでない事" % ("・".join("%s / %s 機" % (m.group(2), m.group(1)) for m in net[:3]) if net else "行が無い"))
    if a.server and a.want == "deal":
        net = [l for _t, l in pre_c if l.startswith("[CC-STORE-NET4B]")]
        own = [m.group(1) for m in (OWN_RE.search(l) for l in net) if m]
        # 🔸 自分の枠は、秒読みの間の最後の行で見る（入った直後の 1 行目は、まだ届いていない事が在りうる）
        row(net and all(OTH_RE.search(l) for l in net) and len(own) == len(net) and own[-1] != "000000",
            "出撃の前、ほかの機体の枠が手元に届いていない（行 %d）・自分の枠は届いている（%s）" % (len(net), "・".join(own[:4]) or "読めない"))
    # 4 買えない
    # 🔴 実装の監査 2 巡目 1: 名札には空白が在る（形 A の人 = 「PLAYER 1」）= \S+ では当たらない。V（使った・V = 退けた）も見る
    buy_pre = [l for l in pre_s if BUY_RE.search(l)]
    inc = [l for l in pre_s if re.search(r"残高 [1-9]", l) and "[CC-RDM" in l]
    row(not buy_pre and not inc, "サーバーの記録: 出撃の前に 満ちた・買えた・退けた・使った 0・残高が 0 でない行 0（今 %d・%d）🔸 秒読みの間は規則がストアを回さない = この 0 だけでは手元の門の証拠にならない（門 = --rig hold / holdoff・V の門の字 = 網の道具）" % (len(buy_pre), len(inc)))
    if a.rig in ("hold", "holdoff"):
        no = [l for _t, l in pre_c if "= 出撃の前は買えない = 長押しは始まらない" in l]
        press = [l for _t, l in pre_c if re.match(r"\[CC-STORE-RIG\] t=-[\d.]+ (?:[123]|l) を押した", l)]
        rel = [l for _t, l in pre_c if re.search(r"キーを離した（[\d.]+ ms・満ちる前）", l)]
        if a.rig == "hold":
            row(press and len(no) == len(press), "秒読みの間に押した手 %d = 「出撃の前は買えない」の行 %d" % (len(press), len(no)))
            row(not rel, "秒読みの間に手元の長押しが 1 度も始まっていない（離した行 %d）" % len(rel))
        else:
            row(press and not no and rel, "陰性対照: 門を外すと、秒読みの間に手元の長押しが始まる（押した手 %d・「買えない」の行 %d・離した行 %d）" % (len(press), len(no), len(rel)))
        full = [l for l in post_s if "長押しが満ちた（品の番号" in l]
        row(len(full) >= 1, "陽性: 出撃の後に押し直した長押しは満ちる（%d 行）" % len(full))
        first = [re.search(r"t=([\d.]+)", l) for l in post_s if "長押しが満ちた（品の番号" in l]
        row(first and first[0] and float(first[0].group(1)) >= a.first, "最初に満ちた時刻 = %s 秒（出撃をまたいだ長押しで満ちていない = %.1f 秒より後）" % (first[0].group(1) if first and first[0] else "—", a.first))
    if a.rig in ("open", "openoff"):
        opn = [t for t, l in pre_c if "[CC-STORE] 口 16: R = 画面を開いた" in l]
        cls = [t for t, l in pre_c if "[CC-STORE] 口 16: " in l and "閉じた" in l]
        row(len(opn) == 1 and not cls, "秒読みの間に R の画面を開いたまま出撃した（開いた行 %d・閉じた行 %d）" % (len(opn), len(cls)))
        dep = [t for t, l in cl if "[CC-STORE] 口 16: 出撃 = 秒読みの間に開いた画面を閉じた" in l]
        hud = [(t, int(m.group(1))) for t, m in ((t, re.match(r"\[CC-STORE\] 口 16 の HUD: 画面 (\d)", l)) for t, l in post_c) if m]
        again = [t for t, l in post_c if "[CC-STORE] 口 16: R = 画面を開いた" in l]
        if a.rig == "open":
            row(len(dep) == 1 and 0.0 <= (dep[0] - d).total_seconds() < 0.5, "出撃の瞬間に閉じた（行 %d・出撃から %s 秒）" % (len(dep), "%.3f" % (dep[0] - d).total_seconds() if dep else "—"))
            h0 = [v for t, v in hud if not again or t < again[0]]
            row(h0 and not any(h0), "出撃の後・押し直す前の HUD の行 = 画面 %s（0 のはず）" % ("・".join(map(str, h0)) if h0 else "行が無い"))
            h1 = [v for t, v in hud if again and t > again[0]]
            row(again and h1 and all(h1), "出撃の後に自分で開いた画面は開いたまま（開いた行 %d・その後の HUD の行 = 画面 %s）" % (len(again), "・".join(map(str, h1)) if h1 else "行が無い"))
        else:
            row(not dep, "陰性対照: 閉じる枝を外した（閉じた行 %d）" % len(dep))
            row(hud and hud[0][1] == 1, "陰性対照: 出撃の後も開いたまま（初めの HUD の行 = 画面 %s）" % (hud[0][1] if hud else "行が無い"))
    if a.rig in ("cross", "crossbug"):
        me = human(sv)
        inn = [re.search(r"買うビットが届いた刻み (\d+)・そのうち「離すまで数えない」で数えなかった (\d+)", l) for l in post_s if l.startswith("[CC-RDM-IN]") and me and ("｜ %s ｜" % me) in l]
        inn = [(int(m.group(1)), int(m.group(2))) for m in inn if m]
        full = [l for l in post_s if me and re.search(r"\[CC-RDM\] t=\S+ %s: 長押しが満ちた" % re.escape(me), l)]
        buy = [l for l in post_s if me and re.search(r"\[CC-RDM\] t=\S+ %s: 買えた" % re.escape(me), l)]
        left = [int(m.group(1)) for m in (re.search(r"残り (\d+)（試しの口で足した", l) for l in post_s if me and "[CC-RDM-M]" in l and ("｜ %s（" % me) in l) if m]
        row(me and inn and inn[0][0] >= 100, "買う印は、出撃をまたいでサーバーへ届いている（人 = %s・届いた刻み %s = 100 以上のはず）" % (me or "見つからない", inn[0][0] if inn else "行が無い"))
        if a.rig == "cross":
            row(inn and inn[0][0] == inn[0][1], "届いた刻みは全部「1 度離すまで数えない」（%s / %s）" % (inn[0][1] if inn else "—", inn[0][0] if inn else "—"))
            row(me and not full and not buy, "満ちた 0・買えた 0（今 %d・%d）" % (len(full), len(buy)))
            row(left and left[0] >= 10000, "金は在った（60 秒の残り %s = 10,000 以上のはず = 残高が無いから買えないのではない）" % (left[0] if left else "行が無い"))
        else:
            row(full and buy, "陽性対照: 守りの 1 つ（1 度離すまで数えない）を壊すと、満ちて買える（満ちた %d・買えた %d%s）" % (len(full), len(buy), "・" + buy[0].split(": ")[-1][:40] if buy else ""))
    # 5 スコープ
    if a.scope:
        def on(ls):
            return [l for l in ls if l.startswith("[CC-ALT] スコープ 入")]
        p0, p1 = on([l for _t, l in pre_c]), on([l for _t, l in post_c])
        prs = [l for _t, l in pre_c if re.match(r"\[CC-STORE-RIG\] t=-[\d.]+ a を押した", l)]
        row(prs, "秒読みの間に右クリックを押している（押した手 %d%s）" % (len(prs), "・" + prs[0].split("[CC-STORE-RIG] ")[-1][:40] if prs else ""))
        if a.scope == "off":
            row(len(p0) >= 1, "陰性対照: 門を外すと、秒読みの間に右クリックでスコープが入る（%d 行）" % len(p0))
        else:
            row(not p0 and len(p1) >= 1, "スコープ 入 = 出撃の前 %d 行（0 のはず）・後 %d 行（1 以上 = 陽性）" % (len(p0), len(p1)))
    ok = all(o for o, _w in res)
    if say:
        for o, w in res:
            print("  %s %s" % ("✅" if o else "❌", w))
        print("[RDM-PRE] %s ｜ 役 %d・%s%s%s ｜ 出撃 = %s" % ("✅ 全部" if ok else "❌ %d 行" % sum(1 for o, _w in res if not o), a.role, a.want, "・" + a.rig if a.rig else "", "・スコープ " + a.scope if a.scope else "", d.strftime("%H:%M:%S.%f")[:-3]))
    return ok, res


def selftest(cl, sv, a):
    """陰性対照: 行を 1 つずつ壊した写しで、それぞれ ❌ が 1 行以上 増えるか"""
    base_ok, base = check(cl, sv, a, say=False)
    if not base_ok:
        print("🔴 元のログが全部 ✅ でない = 陰性対照にならない")
        return False
    same = sv is cl

    def sub(rs, f):
        return [(t, f(l)) for t, l in rs]

    def drop(rs, pat):
        return [(t, l) for t, l in rs if not re.search(pat, l)]
    d = [t for t, l in sv if l.startswith(DEPLOY)][0]
    late = d + dt.timedelta(seconds=1)
    cases = [
        ("配った行が無い", lambda r: drop(r, "出撃の前: 口の写しを配った"), "s"),
        ("枠の証人が「違う 1 機」", lambda r: sub(r, lambda l: re.sub(r"違う 0 機", "違う 1 機", l)), "s"),
        ("出撃の前の枠の行が無い", lambda r: [(t, l) for t, l in r if not (t < d and ("番の枠が替わった" in l or "枠 = サーバーの欄を読む（初めて）" in l))], "c"),   # 1 人の時は「初めて」の 1 行に 3 つ揃って届く
        ("出撃の前の買えた行（名札に空白）", lambda r: r[:1] + [(r[0][0], "[CC-RDM] t=-1.00 PLAYER 1: 買えた cond（1000）→ 0 番の口 ｜ 残高 0・")] + r[1:], "s"),
        ("出撃の前の満ちた行（名札に空白）", lambda r: r[:1] + [(r[0][0], "[CC-RDM] t=-1.00 PLAYER 1: 長押しが満ちた（品の番号 0・96 刻み・数えなかった刻み 0・倒れている 0・入力の番号 9）｜ 通し 1 回・倒れている間 0 回")] + r[1:], "s"),
        ("出撃の前の V の行（名札に空白）", lambda r: r[:1] + [(r[0][0], "[CC-RDM] t=-1.00 PLAYER 1: V = 退けた（1 品が無い）｜ ポーチ [-・-・-]・倒れている 0・透明 0")] + r[1:], "s"),
        ("ストアの HUD の行が無い", lambda r: drop(r, r"^\[CC-STORE\] 口 16 の HUD:"), "c"),
        ("手元のログが出撃の行で終わる", lambda r: [(t, l) for t, l in r if t <= d], "c"),
        ("値段の組が規則と違う", lambda r: sub(r, lambda l: re.sub(r"(ストアが入（口 \d+）: 値段の組) 0", r"\1 1", l)), "s"),
        ("出撃の後の HUD の 3 番の枠が違う", lambda r: [(t, l.replace("・%s]・残高" % ITEM[a.role], "・-]・残高") if (t > d and "口 16 の HUD:" in l) else l) for t, l in r], "c"),
    ]
    if a.want == "none":   # 口 0: 配った・枠が見えた・今の技へ替わった
        cases = [("口 0 なのに配った行が在る", lambda r: r[:1] + [(r[0][0], "[CC-RULE] t=-7.90 出撃の前: 口の写しを配った（xgear.CCRi 0・xgear.CC5t 175・xgear.CCTune 255）・初めの枠を見せた機体 0 / 8")] + r[1:], "s"),
                 ("口 0 なのに出撃の前の枠の行が在る", lambda r: r[:1] + [(r[0][0], "[CC-STORE] 口 16: 枠 = サーバーの欄を読む（初めて）= [cond・mega・brk]")] + r[1:], "c")]
        if a.role in NEW:
            cases.append(("口 0 なのに今の技へ替わる", lambda r: r + [(late, "[CC-HUD-PARTS] 技の絵 役 %d の %s = %s ｜ 名前 %s・口 xgear.CCRi 0" % ((a.role,) + NEW[a.role]))], "c"))
    if a.server and a.want in ("deal", "late"):
        cases.append(("見る相手が 0 機（形 A）", lambda r: sub(r, lambda l: re.sub(r"ほかの機体 \d+ 機 = 枠が 0 でない 0 機", "ほかの機体 0 機 = 枠が 0 でない 0 機", l)), "c"))
    if a.server and a.want == "deal":
        cases.append(("自分の枠が届いていない（形 A）", lambda r: sub(r, lambda l: OWN_RE.sub("自分 = 枠 000000・", l)), "c"))
    if a.role in NEW and a.want == "deal":
        cases.append(("技の絵が出撃の後に替わる", lambda r: [((late if (t < d and "技の絵 役 %d の %s = %s" % (a.role, NEW[a.role][0], NEW[a.role][1]) in l) else t), l) for t, l in r], "c"))
    if a.rig == "hold":
        cases.append(("秒読みの間に長押しが始まる", lambda r: sub(r, lambda l: l.replace("= 出撃の前は買えない = 長押しは始まらない", "= 長押し")), "c"))
        cases.append(("出撃の後も満ちない", lambda r: drop(r, "長押しが満ちた"), "s"))
    if a.rig == "open":
        cases = [("出撃で閉じた行が無い", lambda r: drop(r, "出撃 = 秒読みの間に開いた画面を閉じた"), "c"),
                 ("出撃の後の HUD が開いたまま", lambda r: [(t, l.replace("口 16 の HUD: 画面 0", "口 16 の HUD: 画面 1") if t >= d else l) for t, l in r], "c"),
                 ("後から開いた画面まで閉じた", lambda r: [(t, l.replace("口 16 の HUD: 画面 1", "口 16 の HUD: 画面 0") if t >= d else l) for t, l in r], "c"),
                 ("秒読みの間に開いていない", lambda r: [(t, l) for t, l in r if not (t < d and "R = 画面を開いた" in l)], "c")]
    if a.rig == "cross":
        cases = [("満ちた行が在る", lambda r: r + [(r[-1][0], "[CC-RDM] t=1.80 %s: 長押しが満ちた（品の番号 0・96 刻み）" % human(sv))], "s"),
                 ("印が届いていない", lambda r: sub(r, lambda l: re.sub(r"買うビットが届いた刻み \d+・そのうち「離すまで数えない」で数えなかった \d+", "買うビットが届いた刻み 0・そのうち「離すまで数えない」で数えなかった 0", l)), "s"),
                 ("金が無い", lambda r: sub(r, lambda l: re.sub(r"残り \d+（試しの口で足した", "残り 1200（試しの口で足した", l)), "s")]
    if a.want == "late":
        cases = [("入った後の枠の行が無い", lambda r: drop(r, "サーバーの欄"), "c"), ("自分の枠が届いていない", lambda r: sub(r, lambda l: OWN_RE.sub("自分 = 枠 000000・", l)), "c"), ("技の絵が前の形", lambda r: sub(r, lambda l: l.replace("= U5", "= U2")), "c") if a.role in NEW else ("枠の行が無い", lambda r: drop(r, "サーバーの欄"), "c")]
    if a.back is not None:
        cases = [("戻した・替わった行が無い", lambda r: [x for i, x in enumerate(r) if "出撃の前: 口が 0 になった" not in x[1] and not ("口の写しを配った（xgear.CCRi 15" in x[1])], "s"),
                 ("枠が残った", lambda r: sub(r, lambda l: re.sub(r"(枠の欄が 0 でない機体|初めの枠を見せた機体) 0 / ", r"\1 3 / ", l)), "s")]
    if a.rere is not None:
        cases.append(("ロールを頼んだ行が無い", lambda r: drop(r, "手元: ロールを頼んだ"), "c"))
    if a.scope == "gate":
        cases.append(("秒読みの間に右クリックを押していない", lambda r: drop(r, r"^\[CC-STORE-RIG\] t=-[\d.]+ a を押した"), "c"))
        cases.append(("出撃の前にスコープが入る", lambda r: r[:1] + [(r[0][0], "[CC-ALT] スコープ 入（EN 100）")] + r[1:], "c"))
    allok = True
    for nm, f, side in cases:
        c2 = f(cl) if (side == "c" or same) else cl
        s2 = c2 if same else (f(sv) if side == "s" else sv)
        ok, res = check(c2, s2, a, say=False)
        n = sum(1 for (o, _w) in res if not o)
        allok = allok and not ok
        print("  %s 陰性対照「%s」= ❌ %d 行" % ("✅" if not ok else "🔴 見逃し", nm, n))
    print("[RDM-PRE] 陰性対照 %s（%d 例）" % ("✅ 全部 名指しした" if allok else "🔴 見逃しがある", len(cases)))
    return allok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--server", default="")
    ap.add_argument("--role", type=int, required=True)
    ap.add_argument("--want", default="deal", choices=("deal", "none", "off", "late"))
    ap.add_argument("--rig", default="", choices=("", "hold", "holdoff", "cross", "crossbug", "open", "openoff"))
    ap.add_argument("--first", type=float, default=1.0, help="--rig hold: 最初に満ちてよい時刻（秒）= 出撃の後に押し直した手の時刻 + 0.7")
    ap.add_argument("--scope", default="", choices=("", "gate", "off"))
    ap.add_argument("--rere", type=int, default=None, help="秒読みの間に、このロールから --role へ選び直した（形 A）")
    ap.add_argument("--back", type=int, default=None, choices=(0, 15), help="秒読みの途中で xgear.CCRi を 63 からこの値へ替えた")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    cl = rows(a.log)
    sv = rows(a.server) if a.server else cl
    ok, _r = check(cl, sv, a)
    if a.selftest:
        ok = selftest(cl, sv, a) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
