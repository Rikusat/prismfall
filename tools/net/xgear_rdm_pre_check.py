#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_rdm_pre_check.py — 出撃の前の秒読みの間の配り方と「買えない」の確かめ（RI1 段 5c A・DESIGN_ri1.md §16.21 G の 3〜9）。UE は走らせない = ログを読むだけ。

  使い方:
    py -3 -X utf8 tools/net/xgear_rdm_pre_check.py <手元のログ> --role <0|1|2|3|4> [--server <サーバーのログ>] [--want deal|none|off] [--rig hold|gate] [--scope gate|off]
      手元のログ = スタンドアロンなら ue.log 1 本（サーバーと手元が同じ）・形 A なら client.log（--server に server.log）
      --want deal = 配る（既定）/ none = 口 0（xgear.CCRi 0）/ off = 陰性対照 xgear.CCPreDeal 0（出撃の後は口 63 のまま）
      --rig hold  = 秒読みの間に実キーで押した（xgear.CCStoreRigKeys に負の秒）= 長押しが始まらない・買えた 0・出撃の後の押し直しは満ちる
      --rig gate  = 陰性対照 xgear.CCPreGate 0（形 A・xgear.CCRdmRigHold に負の秒）= 手元の門を外しても、サーバーの記録に 満ちた・買えた が秒読みの間 0
      --scope gate = 秒読みの間に右クリックを押した = 「スコープ 入」が出撃の前に 0 行・後に 1 行以上（口 0 でも同じ = 前から入らない）
      --scope off  = 陰性対照 xgear.CCPreGate 1（スコープの門だけ外す）= 出撃の前に 1 行以上 入る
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

T_RE = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d:\d{3})\]\[[ 0-9]*\]")
DEPLOY = "[CC-RULE] t=0.00 相 = 試合（出撃）"
NEW = {0: ("E", "U56", "オーバードライブ"), 1: ("F", "U58", "スローフィールド"), 2: ("Q", "U57", "リペアショット")}   # 口 63 で名前と絵が替わる 3 つ
OLD = {0: ("E", "U22", "アーマーブレイク"), 1: ("F", "U26", "アンカーフィールド"), 2: ("Q", "U27", "リペアビーム")}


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
    # 1 配った行
    dealt = [l for l in pre_s if "出撃の前: 口の写しを配った" in l]
    zero = [l for l in pre_s if "出撃の前: 口 0 = 何も配らない" in l]
    if a.want == "deal":
        m = re.search(r"xgear\.CCRi (\d+)・xgear\.CC5t (\d+)・xgear\.CCTune (\d+)）・初めの枠を見せた機体 (\d+) / (\d+)", dealt[0]) if dealt else None
        row(len(dealt) == 1 and not zero and m and m.group(1) == "63", "秒読みの間に配った行 1・何も配らない行 0（今 %d・%d）%s" % (len(dealt), len(zero), "・" + dealt[0].split("配った")[-1][:90] if dealt else ""))
    else:
        row(len(zero) == 1 and not dealt, "秒読みの間に「何も配らない」の行 1・配った行 0（今 %d・%d）" % (len(zero), len(dealt)))
    # 2 技の絵（手元の HUD の証人の行）
    if a.role in NEW:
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
            row(not late, "口 0: 出撃の後も前の技のまま（替わった行 %d）" % len(late))
    # 3 枠（手元に届いた欄 = 「N 番の枠が替わった」の行・規則の側の比べ）
    slot_pre = [l for _t, l in pre_c if re.search(r"\[CC-STORE\] 口 16: \d 番の枠が替わった（サーバーの欄）", l) or "[CC-STORE] 口 16: 枠 = サーバーの欄を読む（初めて）" in l]
    last = re.search(r"= \[([^・\]]*)・([^・\]]*)・([^・\]]*)\]", slot_pre[-1]) if slot_pre else None
    got = [x for x in (last.groups() if last else ()) if x not in ("-", "")]
    wit = [l for l in post_s if "出撃の前に見せた枠と、規則が置いた枠" in l]
    if a.want == "deal":
        row(len(got) == 3, "出撃の前に手元の枠が 3 つ（今 [%s]）" % ("・".join(last.groups()) if last else "行が無い"))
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
    if a.server:
        net = [l for _t, l in pre_c if l.startswith("[CC-STORE-NET4B]")]
        row(net and all("枠が 0 でない 0 機・効果が 0 でない 0 機" in l for l in net), "出撃の前、ほかの機体の枠が手元に届いていない（行 %d）" % len(net))
    # 4 買えない
    buy_pre = [l for l in pre_s if re.search(r"\[CC-RDM\] t=\S+ \S+: (買えた|退けた|長押しが満ちた)", l)]
    inc = [l for l in pre_s if re.search(r"残高 [1-9]", l) and "[CC-RDM" in l]
    row(not buy_pre and not inc, "サーバーの記録: 出撃の前に 満ちた・買えた・退けた 0・残高が 0 でない行 0（今 %d・%d）" % (len(buy_pre), len(inc)))
    if a.rig == "hold":
        no = [l for _t, l in pre_c if "= 出撃の前は買えない = 長押しは始まらない" in l]
        press = [l for _t, l in pre_c if re.match(r"\[CC-STORE-RIG\] t=-[\d.]+ (?:[123]|l) を押した", l)]
        row(press and len(no) == len(press), "秒読みの間に押した手 %d = 「出撃の前は買えない」の行 %d" % (len(press), len(no)))
        rel = [l for _t, l in pre_c if re.search(r"キーを離した（[\d.]+ ms・満ちる前）", l)]
        row(not rel, "秒読みの間に手元の長押しが 1 度も始まっていない（離した行 %d）" % len(rel))
        full = [l for l in post_s if "長押しが満ちた（品の番号" in l]
        row(len(full) >= 1, "陽性: 出撃の後に押し直した長押しは満ちる（%d 行）" % len(full))
        first = [re.search(r"t=([\d.]+)", l) for l in post_s if "長押しが満ちた（品の番号" in l]
        row(first and first[0] and float(first[0].group(1)) >= a.first, "最初に満ちた時刻 = %s 秒（出撃をまたいだ長押しで満ちていない = %.1f 秒より後）" % (first[0].group(1) if first and first[0] else "—", a.first))
    if a.rig == "gate":
        rig = [l for _t, l in pre_c if "xgear.CCRdmRigHold" in l or "[CC-RDM-RIG]" in l]
        inn = [l for l in post_s if l.startswith("[CC-RDM-IN]")]
        n = [int(m.group(1)) for m in (re.search(r"買うビットが届いた刻み (\d+)", l) for l in inn) if m]
        row(True, "（読むだけ）買うビットが届いた刻みの記録 = 最大 %s・リグの行 %d" % (max(n) if n else "行が無い", len(rig)))
    # 5 スコープ
    if a.scope:
        def on(ls):
            return [l for l in ls if l.startswith("[CC-ALT] スコープ 入")]
        p0, p1 = on([l for _t, l in pre_c]), on([l for _t, l in post_c])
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
        ("出撃の前の買えた行", lambda r: r[:1] + [(r[0][0], "[CC-RDM] t=-1.00 XGearCCPawn_0: 買えた cond（1000）→ 0 番の口 ｜ 残高 0・")] + r[1:], "s"),
        ("ストアの HUD の行が無い", lambda r: drop(r, r"^\[CC-STORE\] 口 16 の HUD:"), "c"),
    ]
    if a.role in NEW:
        cases.append(("技の絵が出撃の後に替わる", lambda r: [((late if (t < d and "技の絵 役 %d の %s = %s" % (a.role, NEW[a.role][0], NEW[a.role][1]) in l) else t), l) for t, l in r], "c"))
    if a.rig == "hold":
        cases.append(("秒読みの間に長押しが始まる", lambda r: sub(r, lambda l: l.replace("= 出撃の前は買えない = 長押しは始まらない", "= 長押し")), "c"))
        cases.append(("出撃の後も満ちない", lambda r: drop(r, "長押しが満ちた"), "s"))
    if a.scope == "gate":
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
    ap.add_argument("--want", default="deal", choices=("deal", "none", "off"))
    ap.add_argument("--rig", default="", choices=("", "hold", "gate"))
    ap.add_argument("--first", type=float, default=1.0, help="--rig hold: 最初に満ちてよい時刻（秒）= 出撃の後に押し直した手の時刻 + 0.7")
    ap.add_argument("--scope", default="", choices=("", "gate", "off"))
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
