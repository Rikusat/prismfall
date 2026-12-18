# -*- coding: utf-8 -*-
"""PKG1: 計器の記録を読む道具の直し 3
  4  機体の組: 開発の版は、メッシュの用意が間に合わない最初の瞬間に「仮の箱」の行が残る（0.5 秒おきに探し直して本物に替わる）= 比べる時は開発の版の仮の箱の行を除く（製品の版の仮の箱は今までどおり ❌）
  5b 読んだパッケージの比べ: 開発の版だけが読んだ名前を、梱包の一覧（--pak-csv）で「梱包に在る = この回 製品の版が頼まなかっただけ」と「梱包に無い = 欠け」に分ける"""
import io

P = "C:/Users/佐藤　陸/prismfall/prismfall/tools/net/xgear_pkg_probe.py"
s = io.open(P, encoding="utf-8", newline="").read()
crlf = "\r\n" in s
if crlf:
    s = s.replace("\r\n", "\n")


def R(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:60])
    s = s.replace(a, b)


R('    vals = [opt(n) for n in ("--dev", "--kind", "--expect-rejected", "--expect-miss")]\n',
  '    vals = [opt(n) for n in ("--dev", "--kind", "--expect-rejected", "--expect-miss", "--pak-csv")]\n')
R('    dev_p, want_kind, exp_rej, exp_miss = vals\n',
  '    dev_p, want_kind, exp_rej, exp_miss, pak_csv = vals\n'
  '    in_pak = None\n'
  '    if pak_csv:\n'
  '        in_pak = set()\n'
  '        for ln in io.open(pak_csv, encoding="utf-8", errors="replace"):\n'
  '            i = ln.find("/Content/")\n'
  '            if i >= 0:\n'
  '                in_pak.add("/game/" + ln[i + 9:].split(",")[0].rsplit(".", 1)[0].lower())\n')
R('        dg = sorted(set(v for k, v in dev["F"].items() if k.startswith("gear ")))\n',
  '        dg_all = sorted(set(v for k, v in dev["F"].items() if k.startswith("gear ")))\n'
  '        dg = [g for g in dg_all if "仮の箱" not in g]   # 開発の版の最初の瞬間の仮の箱（メッシュの用意が間に合わない間・後で本物に替わる）は除く\n')
R('        row(gears == dg, "4 機体の組が開発の版と同じ集合（開発の版 %d 種）%s" % (len(dg), "" if gears == dg else " ｜ 違い: %s" % " ／ ".join(sorted(set(gears) ^ set(dg)))[:300]))\n',
  '        row(gears == dg, "4 機体の組が開発の版と同じ集合（開発の版 %d 種%s）%s" % (len(dg), ("・ほかに最初の瞬間の仮の箱 %d 行 = 除いた" % (len(dg_all) - len(dg))) if len(dg_all) != len(dg) else "", "" if gears == dg else " ｜ 違い: %s" % " ／ ".join(sorted(set(gears) ^ set(dg)))[:300]))\n')
R('''            row(not only_d and len(ls) > 500, "5b 開発の版が読んで製品の版が読んでいないパッケージ = %d 個%s ｜ 一覧 開発 %d・製品 %d（製品の版だけ %d）" % (
                len(only_d), ("（%s）" % " ・ ".join(only_d[:6])) if only_d else "", len(ld), len(ls), len(ls - ld)))
''', '''            if in_pak is not None:
                gap = [n for n in only_d if n.lower() not in in_pak]
                lazy = [n for n in only_d if n.lower() in in_pak]
                row(not gap and len(ls) > 500, "5b 開発の版が読んで製品の版が読んでいないパッケージ = %d 個 → 梱包に無い（欠け）= %d 個%s ｜ 梱包に在る（この回は製品の版が頼まなかった）= %d 個%s ｜ 一覧 開発 %d・製品 %d" % (
                    len(only_d), len(gap), ("（%s）" % " ・ ".join(gap[:6])) if gap else "", len(lazy), ("（%s）" % " ・ ".join(x.rsplit("/", 1)[-1] for x in lazy[:6])) if lazy else "", len(ld), len(ls)))
            else:
                row(not only_d and len(ls) > 500, "5b 開発の版が読んで製品の版が読んでいないパッケージ = %d 個%s ｜ 一覧 開発 %d・製品 %d（製品の版だけ %d）" % (
                    len(only_d), ("（%s）" % " ・ ".join(only_d[:6])) if only_d else "", len(ld), len(ls), len(ls - ld)))
''')
if crlf:
    s = s.replace("\n", "\r\n")
io.open(P, "w", encoding="utf-8", newline="").write(s)
print("ok")
