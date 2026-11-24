# -*- coding: utf-8 -*-
"""ジャマーの原因の切り分け: 束のサーバーログ（C:/xgear_tools/s5/batch/<束>/sXXX_cYY/server.log）を読み、
   1 試合 1 行の JSON を out/<束>.jsonl へ書く（読むだけ・ログは変えない）。
   py -3 -X utf8 parse_jam.py k5t_b272 k5t_on2 k5t_on3 k5t_on4"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = "C:/xgear_tools/s5/batch"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
RN = {"ASSAULT": 0, "DEFENDER": 1, "SUPPORT": 2, "OPERATOR": 3, "JAMMER": 4}
BOT_KEYS = ("name", "team", "role", "k", "a", "d", "dmg", "heal", "cap", "stuck", "idle", "alive", "dist", "visit", "nopath", "obj", "useq", "usee", "usef", "fly", "blocked")

P = r"XGearCCPawn_(\d+)"
re_gear = re.compile(r"\[CC-GEAR\] " + P + r" 役割=([A-Z]+)")
re_q = re.compile(r"\[CC-SKILL\] t=([\d.]+) 影分身 " + P + r"（(\d+) 体")
re_e = re.compile(r"\[CC-SKILL\] t=([\d.]+) ジャミングパルス " + P + r"（r \d+ m・敵 (\d+) 機に")
re_fn = re.compile(r"\[CC-SKILL\] t=([\d.]+) ミラージュ " + P + r"（本体の分身 (\d+) 体・([\d.]+) 秒")
re_fo = re.compile(r"\[CC-SKILL\] t=([\d.]+) ミラージュ " + P + r"（味方 (\d+) 機に分身")
re_pop = re.compile(r"\[CC-SKILL\] t=([\d.]+) 影分身が割れた（(?:XGearCCPawn_(\d+)|\?) の分身 ← (?:XGearCCPawn_(\d+)|—)）")
re_exp = re.compile(r"\[CC-SKILL\] t=([\d.]+) 影分身が消えた（(時間|本体が倒れた)")
re_cin = re.compile(r"\[CC-ALT\] t=([\d.]+) " + P + r" 透明 入")
re_cout = re.compile(r"\[CC-ALT\] t=([\d.]+) " + P + r" 透明 切（(離した|EN 切れ|麻痺・撃破・動けない|透明になれない|撃った|攻撃を受けた)")
re_cno = re.compile(r"\[CC-ALT\] t=([\d.]+) " + P + r" 透明 → なれない")
re_kill = re.compile(r"\[CC-RULE\] t=([\d.]+) 撃破 " + P + r"（チーム (A|B)）← (?:XGearCCPawn_(\d+)|[^（]*)（([^）]*)）")
re_resp = re.compile(r"\[CC-RULE\] t=([\d.]+) 復帰 " + P + r"（チーム (A|B)）")
re_dig = re.compile(r"\[CC-DIGEST\] t=([\d.]+) .*?｜(.*)$")
re_5t = re.compile(r"\[CC-5T\] 試合の終わり: .*?透明 入 (\d+) 回・(\d+) 秒・被弾で解けた (\d+)・撃って解けた (\d+) ｜ 分身の弾 (\d+) 粒・当たった (\d+)・ダメージ (\d+) ｜ ミラージュ (\d+)")
re_jobs = re.compile(r"\[CC-JOBS\] 試合の終わり: .*?割れた分身 (\d+) / 出した (\d+) ｜ 付けた印 (\d+)")
re_eye = re.compile(r"\[CC-BOT-EYE\] 公平の計器: 分身が見えていた機会 (\d+)・分身を狙って撃った (\d+)（本物 = 機会 (\d+)・撃った (\d+)）")
re_res = re.compile(r"\[CC-MATCH\] 結果 (.*?) ｜(.*)$")
re_hit = re.compile(r"\[CC-HIT\] t=([\d.]+) 被弾の向き (\S+) ← (\S+)（")   # 1 秒に 1 行まで（全体で）= 当たりの標本
OTHER = [
    ("A", "E", re.compile(r"\[CC-SKILL\] t=([\d.]+) アーマーブレイク " + P + r"（")),
    ("A", "F", re.compile(r"\[CC-SKILL\] t=([\d.]+) ゲートインパクト " + P + r"（")),
    ("D", "Q", re.compile(r"\[CC-SKILL\] t=([\d.]+) 結晶の壁 " + P + r" → (?:進む壁を出した|置いた)")),
    ("D", "E", re.compile(r"\[CC-SKILL\] t=([\d.]+) 結晶の天蓋 " + P + r"（")),
    ("D", "F", re.compile(r"\[CC-SKILL\] t=([\d.]+) アンカーフィールド " + P + r"（")),
    ("S", "Q", re.compile(r"\[CC-SKILL\] t=([\d.]+) リペアビーム " + P + r" → XGearCCPawn_")),
    ("S", "E", re.compile(r"\[CC-SKILL\] t=([\d.]+) スタンビーム " + P + r" → XGearCCPawn_")),
    ("S", "F", re.compile(r"\[CC-SKILL\] t=([\d.]+) リカバリーフィールド " + P + r"（")),
    ("O", "Q", re.compile(r"\[CC-SKILL\] t=([\d.]+) リコンスキャン " + P + r"（")),
    ("O", "E", re.compile(r"\[CC-SKILL\] t=([\d.]+) 追尾ドローン " + P + r" → XGearCCPawn_")),
    ("O", "F", re.compile(r"\[CC-SKILL\] t=([\d.]+) サテライトレイ " + P + r"（機体から(?!.*2 発目)")),
]


def num(v):
    try:
        return float(v) if "." in v else int(v)
    except ValueError:
        return v


def parse(path):
    m = {"gear": {}, "q": [], "e": [], "f": [], "fold": [], "pop": [], "exp": [], "cin": [], "cout": [], "cno": [],
         "kill": [], "resp": [], "dig": [], "other": [], "hit": [], "alt_n": 0, "alt_cap_t": None, "x5t": None, "jobs": None, "eye": None, "res": None}
    for l in io.open(path, encoding="utf-8", errors="replace"):
        if "[CC-" not in l:
            continue
        if "[CC-ALT]" in l:
            m["alt_n"] += 1
            if m["alt_n"] == 600:
                mt = re.search(r"t=([\d.]+)", l)
                m["alt_cap_t"] = float(mt.group(1)) if mt else None
            x = re_cin.search(l)
            if x:
                m["cin"].append((float(x.group(1)), int(x.group(2))))
                continue
            x = re_cout.search(l)
            if x:
                m["cout"].append((float(x.group(1)), int(x.group(2)), x.group(3)))
                continue
            x = re_cno.search(l)
            if x:
                m["cno"].append((float(x.group(1)), int(x.group(2))))
            continue
        if "[CC-GEAR]" in l:
            x = re_gear.search(l)
            if x and int(x.group(1)) not in m["gear"]:
                m["gear"][int(x.group(1))] = RN.get(x.group(2), -1)
            continue
        if "[CC-SKILL]" in l:
            for key, rx, cv in (("q", re_q, (float, int, int)), ("e", re_e, (float, int, int)), ("f", re_fn, (float, int, int, float)), ("fold", re_fo, (float, int, int))):
                x = rx.search(l)
                if x:
                    m[key].append(tuple(c(g) for c, g in zip(cv, x.groups())))
                    break
            else:
                x = re_pop.search(l)
                if x:
                    m["pop"].append((float(x.group(1)), int(x.group(2)) if x.group(2) else -1, int(x.group(3)) if x.group(3) else -1))
                    continue
                x = re_exp.search(l)
                if x:
                    m["exp"].append((float(x.group(1)), x.group(2)))
                    continue
                for rl, sk, rx in OTHER:
                    x = rx.search(l)
                    if x:
                        m["other"].append((rl, sk, float(x.group(1)), int(x.group(2))))
                        break
            continue
        if "[CC-RULE]" in l:
            x = re_kill.search(l)
            if x:
                m["kill"].append((float(x.group(1)), int(x.group(2)), x.group(3), int(x.group(4)) if x.group(4) else -1, x.group(5)))
                continue
            x = re_resp.search(l)
            if x:
                m["resp"].append((float(x.group(1)), int(x.group(2)), x.group(3)))
            continue
        if "[CC-HIT] t=" in l:
            x = re_hit.search(l)
            if x:
                m["hit"].append((float(x.group(1)), x.group(2), x.group(3)))
            continue
        if "[CC-DIGEST]" in l:
            x = re_dig.search(l)
            if x:
                row = {}
                for tok in x.group(2).split():
                    if ":" in tok:
                        i, v = tok.split(":", 1)
                        f = v.split(",")
                        if len(f) >= 6:
                            row[int(i)] = (float(f[0]) / 100.0, float(f[1]) / 100.0, float(f[2]) / 100.0, float(f[4]), int(f[5]))
                m["dig"].append((float(x.group(1)), row))
            continue
        if "[CC-5T] 試合の終わり" in l:
            x = re_5t.search(l)
            if x:
                m["x5t"] = [int(g) for g in x.groups()]
            continue
        if "[CC-JOBS] 試合の終わり" in l:
            x = re_jobs.search(l)
            if x:
                m["jobs"] = [int(g) for g in x.groups()]
            continue
        if "[CC-BOT-EYE] 公平の計器" in l:
            x = re_eye.search(l)
            if x:
                m["eye"] = [int(g) for g in x.groups()]
            continue
        if "[CC-MATCH] 結果" in l:
            x = re_res.search(l)
            if x:
                rec = {}
                for tok in x.group(1).split():
                    if "=" in tok:
                        k, v = tok.split("=", 1)
                        rec[k] = num(v)
                bots = []
                for tok in x.group(2).split():
                    if tok.startswith("bot="):
                        f = tok[4:].split(",")
                        b = {}
                        for i, key in enumerate(BOT_KEYS):
                            if i >= len(f):
                                break
                            if key == "name":
                                b[key] = f[i]
                            elif key == "obj":
                                b[key] = [float(z) for z in f[i].split("/")]
                            else:
                                b[key] = num(f[i])
                        bots.append(b)
                rec["bots"] = bots
                m["res"] = rec
    return m


def main():
    for name in sys.argv[1:]:
        d0 = os.path.join(ROOT, name)
        out = os.path.join(OUT, name + ".jsonl")
        n = 0
        with io.open(out, "w", encoding="utf-8", newline="\n") as fh:
            for sub in sorted(os.listdir(d0)):
                p = os.path.join(d0, sub, "server.log")
                if not os.path.exists(p):
                    continue
                m = parse(p)
                mm = re.match(r"s(\d+)_c(\d+)", sub)
                m["seed"] = int(mm.group(1))
                m["comp"] = int(mm.group(2))
                m["path"] = p.replace("\\", "/")
                m["gear"] = {str(k): v for k, v in m["gear"].items()}
                fh.write(json.dumps(m, ensure_ascii=False) + "\n")
                n += 1
        print("%s: %d 試合 → %s" % (name, n, out))


if __name__ == "__main__":
    main()
