# -*- coding: utf-8 -*-
"""RI1 段 2b: スローフィールドの「場の外と中の速さ」を、台本 76 のログから数で出す（UE は起こさない・読むだけ）。

入力 = 台本 76 を走らせたログ（1 台 = ue.log 1 つ / 形 A = server.log と client.log）。
  [CC-RITEST] 台本 76 回 N: 種類 K … サーバーの時刻 S      回の始め（種類 0 W / 1 W + Space / 2 無操作・場 0 / 1）
  [CC-RITEST] 台本 76 回 N: 場が置かれた 中心 X, Y・半径 R・始め T0・終わり T1
  [CC-SPD] <側> <名> … v= … x= y= … stk= in= fd= left= clk=   刻みごと（xgear.CCSpdLog 1）。側 H = 1 台の人 / S = サーバーの遠くの人 / C = クライアントの自機の予測
出す物（回ごと・側ごと）:
  外 = 縁の手前 4 m の間でいちばん速い速さ（場なし = 同じ位置）
  中 = 縁から入った後、いちばん遅かった 0.25 秒の平均（場の内）と、縁から 5 m・10 m・真ん中（14 m）を通った時の速さ
  0.62 倍に着いた秒と距離（縁から）・倍率が立った最初の位置・出た後 1.0 秒と 2.5 秒の速さ
使い方: py -3 -X utf8 tools/net/xgear_ri_field_speed.py <ログ> [<ログ2>] [--json 出力]
        py -3 -X utf8 tools/net/xgear_ri_field_speed.py --selftest      作り物の行で、合う・合わない（倍率だけ立って速さが落ちない = 段 2 の形）を見分けるか
"""
import argparse
import io
import json
import math
import re
import sys

SPD = re.compile(r"\[CC-SPD\] (\S) (\S+) step=(-?\d+) seq=(\d+) v=([\d.\-]+) .* x=([\d.\-]+) y=([\d.\-]+) yaw=([\d.\-]+) k=(\d+) fly=(\d) dash=(\d) stk=([\d.]+) in=(\d+) fd=([\d.\-]+) left=([\d.\-]+) clk=(-?\d+)")
HEAD = re.compile(r"\[CC-RITEST\] t=([\d.]+) 台本 76（口 (\d+)・型 (\d+)）: .*世界 (-?[\d.]+), (-?[\d.]+)）・向き (-?\d+)°")
CYC = re.compile(r"\[CC-RITEST\] t=([\d.]+) 台本 76 回 (\d+): 種類 (\d)（([^）]*)）・場 (\d)・始め ([\d.]+) m 手前・サーバーの時刻 ([\d.]+)")
PUT = re.compile(r"\[CC-RITEST\] t=([\d.]+) 台本 76 回 (\d+): 場が置かれた 中心 (-?[\d.]+), (-?[\d.]+)・半径 ([\d.]+) m・始め ([\d.]+)・終わり ([\d.]+)")
HZ = 120.0   # 刻みの速さ（xgear.CCSimHz）= ログの時刻と刻みの時計の差から決め直す（hz_of）
STAMP = re.compile(r"^\[\d+\.\d+\.\d+-(\d+)\.(\d+)\.(\d+):(\d+)\]")
KN = {0: "W", 1: "W + Space", 2: "無操作（牛歩）"}


def hz_of(lines):
    """[CC-SPD] の最初と最後の行の、ログの時刻の差と刻みの時計の差から 刻み/秒（60 か 120 の近い方）。読めなければ None"""
    a = b = None
    for ln in lines:
        if "[CC-SPD]" not in ln:
            continue
        m, k = STAMP.match(ln), re.search(r"clk=(-?\d+)", ln)
        if m and k:
            q = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000.0, int(k.group(1)))
            a = a or q
            b = q
    if not a or b[0] - a[0] < 1.0:
        return None
    r = (b[1] - a[1]) / (b[0] - a[0])
    return 60.0 if abs(r - 60) < abs(r - 120) else 120.0


def read(fn):
    with io.open(fn, "r", encoding="utf-8", errors="replace") as f:
        return f.read().splitlines()


def parse(lines):
    head = None
    cyc = {}
    rows = {}
    for ln in lines:
        if "[CC-RITEST]" in ln:
            m = HEAD.search(ln)
            if m:
                head = dict(ri=int(m.group(2)), kind=int(m.group(3)), cx=float(m.group(4)) / 100.0, cy=-float(m.group(5)) / 100.0, yaw=float(m.group(6)))
            m = CYC.search(ln)
            if m:
                cyc[int(m.group(2))] = dict(kd=int(m.group(3)), cast=int(m.group(5)), back=float(m.group(6)), s=float(m.group(7)))
            m = PUT.search(ln)
            if m and int(m.group(2)) in cyc:
                cyc[int(m.group(2))].update(r=float(m.group(5)), t0=float(m.group(6)), t1=float(m.group(7)))
        elif "[CC-SPD]" in ln:
            m = SPD.search(ln)
            if m:
                rows.setdefault(m.group(1), []).append(dict(v=float(m.group(5)), x=float(m.group(6)), y=float(m.group(7)), k=int(m.group(9)), fly=int(m.group(10)), stk=float(m.group(12)), inn=int(m.group(13)), fd=float(m.group(14)), left=float(m.group(15)), clk=int(m.group(16)), name=m.group(2)))
    return head, cyc, rows


def one(head, c, rows, rm=14.0, hz=None):
    """回 1 つ・側 1 つ。線の上の位置 s = 中心からの前向きの m（−14 = 縁に入る・+14 = 縁を出る）"""
    hz = hz or HZ
    yr = math.radians(head["yaw"])
    dx, dy = math.cos(yr), -math.sin(yr)   # 盤面の y = 世界の −y
    t0, t1 = c["s"] + 0.3, c["s"] + 9.1   # 9.2 秒 = ブレーキのキー（ここまでを読む）
    p = []
    for r in rows:
        t = r["clk"] / hz
        if t < t0 or t > t1:
            continue
        s = (r["x"] - head["cx"]) * dx + (r["y"] - head["cy"]) * dy
        p.append((t, s, r["v"], r["stk"], r["inn"], r["left"]))
    if not p:
        return None
    out = dict(n=len(p))
    pre = [q for q in p if -rm - 4.0 <= q[1] < -rm]
    if not pre:
        return dict(n=len(p), err="縁の手前 4 m を通っていない")
    out["v_out"] = max(q[2] for q in pre)
    ins = [q for q in p if -rm <= q[1] <= rm and q[0] >= pre[-1][0]]
    if not ins:
        return dict(out, err="場の内の刻みが無い")
    tin = ins[0][0]

    def at(sv):
        for q in ins:
            if q[1] >= -rm + sv:
                return q[2]
        return None
    out["v_5m"], out["v_10m"], out["v_mid"] = at(5.0), at(10.0), at(14.0)
    k = int(0.25 * hz)
    vs = [q[2] for q in ins]
    if len(vs) >= k:
        out["v_in"] = min(sum(vs[i:i + k]) / k for i in range(0, len(vs) - k + 1))
    else:
        out["v_in"] = sum(vs) / len(vs)
    out["ratio"] = out["v_in"] / out["v_out"] if out["v_out"] > 0 else None
    out["sec_in"] = ins[-1][0] - tin
    out["reach_sec"] = out["reach_m"] = None
    for q in p:
        if q[0] >= tin and q[2] <= 0.62 * out["v_out"]:
            out["reach_sec"], out["reach_m"] = q[0] - tin, q[1] + rm
            break
    out["k_first_m"] = None
    for q in p:
        if q[3] < 0.999 and q[0] >= t0 + 1.5:
            out["k_first_m"] = q[1] + rm
            break
    out["stk_min"] = min(q[3] for q in p)
    ex = [q for q in p if q[1] > rm and q[0] > ins[-1][0]]
    out["left_ok"] = None
    if ex:
        te = ex[0][0]
        for nm, d in (("v_out1", 1.0), ("v_out25", 2.5)):
            z = [q[2] for q in ex if abs(q[0] - te - d) <= 0.6 / hz]
            out[nm] = z[0] if z else None
        off = [q[0] - te for q in ex if q[3] >= 0.999]
        out["slow_after_sec"] = off[0] if off else None
    return out


def f(v, w=5, d=2):
    return ("%*.*f" % (w, d, v)) if isinstance(v, (int, float)) else ("%*s" % (w, "—"))


def report(name, head, cyc, rows, hz=None):
    if not head:
        print("🔴 %s: 台本 76 の頭の行が無い = 未測定" % name)
        return {}
    res = {}
    for side in sorted(rows):
        kinds = sorted(set(r["k"] for r in rows[side]))
        print("%s ｜ 側 %s（%s）・型 %s・口 %d・刻み %d（%.0f /秒）" % (name, side, {"H": "1 台の人", "S": "サーバーの遠くの人", "C": "クライアントの自機の予測"}.get(side, side), kinds, head["ri"], len(rows[side]), hz or HZ))
        print("  回 種類            場 | 外 m/s | 中 m/s（比）    | 縁から 5 m・10 m・真ん中 | 0.62 倍まで 秒・m | 倍率が立った m | 出て 1.0 秒・2.5 秒 | 出た後の遅さ 秒")
        for i in sorted(cyc):
            o = one(head, cyc[i], rows[side], hz=hz)
            res["%s_%d" % (side, i)] = o
            if not o:
                print("  %d  %-14s %d | 刻みの行が無い = 未測定" % (i, KN.get(cyc[i]["kd"], "?"), cyc[i]["cast"]))
                continue
            if o.get("err"):
                print("  %d  %-14s %d | %s（刻み %d）= 未測定" % (i, KN.get(cyc[i]["kd"], "?"), cyc[i]["cast"], o["err"], o["n"]))
                continue
            print("  %d  %-14s %d | %s | %s (× %s) | %s %s %s | %s %s | %s | %s %s | %s" % (
                i, KN.get(cyc[i]["kd"], "?"), cyc[i]["cast"], f(o["v_out"]), f(o["v_in"]), f(o["ratio"], 4), f(o["v_5m"]), f(o["v_10m"]), f(o["v_mid"]),
                f(o["reach_sec"], 4), f(o["reach_m"], 5, 1), f(o["k_first_m"], 5, 1), f(o.get("v_out1")), f(o.get("v_out25")), f(o.get("slow_after_sec"), 4)))
    return res


def selftest():
    bad = 0
    for bite, want in ((40.0, True), (0.5, False)):
        ls = ["[CC-RITEST] t=8.00 台本 76（口 7・型 1）: 人 A・敵のディフェンダー B・中心 盤面 0.0, -104.0（世界 0, 10400）・向き 0°（走る線",
              "[CC-RITEST] t=8.00 台本 76 回 0: 種類 0（W）・場 1・始め 34.5 m 手前・サーバーの時刻 10.000",
              "[CC-RITEST] t=8.40 台本 76 回 0: 場が置かれた 中心 0, 10400・半径 14.0 m・始め 10.400・終わり 18.400"]
        x, v = -34.5, 0.0
        for n in range(600, 600 + 760):
            t = n / 60.0
            if t >= 12.2:
                ins = abs(x) <= 14.0 and t < 18.4
                cap = 18.75 * (0.6 if ins else 1.0)
                v = min(cap, v + 15.0 / 60) if v < cap else max(cap, v - bite / 60)
                x += v / 60
            else:
                ins = False
            ls.append("[CC-SPD] H X step=%d seq=0 v=%.4f vf=0.0 vr=0.0 thr=1.0 str=0.0 bst=0 brk=0 lock=0 boosting=0 up=0 bn=0 rn=0 bnc=0 hit=0 cap=0.0 x=%.3f y=-104.000 yaw=0.000 k=1 fly=0 dash=0 stk=%.2f in=%d fd=%.2f left=0.00 clk=%d" % (n, v, x, 0.6 if ins else 1.0, 1 if ins else 0, abs(x), n))
        h, c, r = parse(ls)
        o = one(h, c[0], r["H"], hz=60.0)
        ok = bool(o and o.get("ratio") and o["ratio"] <= 0.62)
        if ok != want:
            bad += 1
        print("%s 作り物（食いつき %.1f m/s²）: 比 %.2f → %s（想定 %s）" % ("✅" if ok == want else "❌", bite, o["ratio"], "落ちた" if ok else "落ちていない", "落ちた" if want else "落ちていない"))
    print("selftest: %s" % ("✅" if bad == 0 else "❌ %d" % bad))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("logs", nargs="*")
    ap.add_argument("--json")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.logs:
        ap.error("ログが要る")
    allr = {}
    head = cyc = None
    parsed = []
    for fn in a.logs:
        ls = read(fn)
        parsed.append((fn, parse(ls), hz_of(ls)))
    for fn, (h, c, r), hz in parsed:
        if h:
            head, cyc = h, c   # 台本の行はサーバーのログにだけ出る = クライアントの行もそれで読む（刻みの時計は両側で同じ）
    for fn, (h, c, r), hz in parsed:
        allr[fn] = report(fn.replace("\\", "/").split("/")[-2] + "/" + fn.replace("\\", "/").split("/")[-1], head, cyc or {}, r, hz)
    if a.json:
        with io.open(a.json, "w", encoding="utf-8") as fo:
            json.dump(allr, fo, ensure_ascii=False, indent=1)
    # 🔴 網の監査 段 2b 1 巡目 気づき 6: 「未測定」でも終わりの値 0 だった → 測れていない回・場のダメージ 0 は 1 で終わる
    bad = []
    for fn, r in allr.items():
        if not r:
            bad.append("%s: 刻みの行が無い" % fn.replace("\\", "/").split("/")[-1])
        for k, o in r.items():
            if not o or o.get("err"):
                bad.append("%s 回 %s: %s" % (fn.replace("\\", "/").split("/")[-1], k, (o or {}).get("err", "刻みの行が無い")))
    # 🔴 監査 2 巡目 気づき 4: ✅ は「測れた」だけだった → 場ありの回の比（中 ÷ 外）= 0.60 ± 0.02（ブーストが場の途中で切れた回 = 外の速さがブースト・中が素の速さ = 比が合わない →
    #   「その時の上限の 0.60 倍」は倍率 stk の最小で見る）・サーバーとクライアントの中の速さの差 ≤ 0.10 m/s・場ありの回が 1 つも無ければ 🔴
    casts = [i for i, c in (cyc or {}).items() if c["cast"]]
    if not casts:
        bad.append("場ありの回が 1 つも無い（ランが途中で切れた）= 遅さを確かめていない")
    vin = {}
    for fn, r in allr.items():
        for k, o in r.items():
            i = int(k.split("_")[1])
            if i in casts and o and not o.get("err"):
                if abs(o["stk_min"] - 0.60) > 0.005:
                    bad.append("%s 回 %s: 場ありなのに速さの倍率の最小が %.2f（線 0.60）" % (fn.replace("\\", "/").split("/")[-1], k, o["stk_min"]))
                if o["ratio"] is None or o["ratio"] > 0.67:
                    bad.append("%s 回 %s: 場の中の速さ ÷ 外 = %s（線 ≤ 0.67 = 0.60 + 食いつきの途中の余り）" % (fn.replace("\\", "/").split("/")[-1], k, "—" if o["ratio"] is None else "%.2f" % o["ratio"]))
                vin.setdefault(i, {})[k.split("_")[0]] = o["v_in"]
            elif i not in casts and o and not o.get("err") and o["stk_min"] < 0.999:
                bad.append("%s 回 %s: 場なしなのに倍率 %.2f" % (fn.replace("\\", "/").split("/")[-1], k, o["stk_min"]))
    for i, d in sorted(vin.items()):
        if "S" in d and "C" in d and abs(d["S"] - d["C"]) > 0.10:
            bad.append("回 %d: 場の中の速さが サーバー %.2f と クライアントの予測 %.2f で違う（線 0.10 m/s）" % (i, d["S"], d["C"]))
    if any(c["cast"] for c in (cyc or {}).values()):
        dot = None
        for fn in a.logs:
            for l in read(fn):
                m = re.search(r"\[CC-RI\] 台本 76 の終わり .*?突き出し (\d+) 回（(\d+)）・毎秒 40 の回り (\d+)（(\d+)）", l)
                dot = m or dot
        print("場のダメージ（サーバー・台本 76 の終わり）: %s" % ("突き出し %s 回（%s）・毎秒 40 の回り %s（%s）" % dot.groups() if dot else "行が無い"))
        if not dot or int(dot.group(3)) < 1:
            bad.append("場ありの回なのに毎秒 40 が 1 度も入っていない（持ち主が拠点の内・場を通っていない）")
    for b in bad:
        print("🔴 " + b)
    print("%s 場の外と中の速さ" % ("✅ 全部の回が測れて、場の中は 0.60 倍・両側が同じ" if not bad else "🔴 測れていないか、線を外れた物が在る ="))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
