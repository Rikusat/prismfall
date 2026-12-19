# -*- coding: utf-8 -*-
"""RI1 段 1: 守りの確かめに 3 行足す（6 行は「切れない形の呼び方」だけを試していた = 実際に踏んだ形を足す）
  ⑦ 台本のファイルの中からの直の起動（Git Bash の fork と exec をまたぐ形）= 断る（rc 6）
  ⑧ 人が手で起こした（Claude Code の環境の値が無い）= 通る
  ⑨ 包みの中の台本が札の使い手（--owner）= その台本の中の道具は 2 つとも通る（前のゲートの「チームの撃破」の形）"""
import io

P = r"C:\Users\佐藤　陸\prismfall\prismfall\tools\xgear_job.py"
s = io.open(P, encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (a[:60], s.count(a))
    s = s.replace(a, b)


rep('''    time.sleep(1.5)
    print("[JOB-SELFTEST] %s %d / 6 行 ｜ 置き場 %s" % ("✅" if n_ok == 6 else "❌", n_ok, tmp))
    return 0 if n_ok == 6 else 1''',
    '''    time.sleep(1.5)
    # ⑦ 台本のファイルの中からの直の起動 = 断る（Git Bash は台本を起こす時に fork と exec でプロセスを作り直す = Windows の親の並びが切れる形・2026-12-20 に踏んだ）
    scr = os.path.join(tmp, "direct.sh")
    open(scr, "w", encoding="utf-8", newline="\\n").write("#!/usr/bin/env bash\\n%s gate in-script --owner \\"$(cat /proc/$$/winpid)\\" || exit $?\\necho passed\\n" % _q(me))
    e7 = dict(env)
    e7["CLAUDECODE"] = "1"
    r = subprocess.run([_bash(), "-c", "bash %s; echo rc1=$?" % _q([scr])], env=e7, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = tuple(int(m) for m in __import__("re").findall(r"^rc[123]=(\\d+)$", r.stdout, flags=8))
    row(7, "台本のファイルの中からの直の起動 = 断る", ((6,), False), (got, "passed" in r.stdout))
    # ⑧ 人が手で起こした（Claude Code の環境の値が無い）= 通る
    e8 = dict(env)
    for k in ("CLAUDECODE", "CLAUDE_PID", "XGEAR_JOB_TEST_ROOT"):
        e8.pop(k, None)
    r = subprocess.run([_bash(), "-c", "bash %s; echo rc1=$?" % _q([scr])], env=e8, capture_output=True, text=True, encoding="utf-8", errors="replace")
    got = tuple(int(m) for m in __import__("re").findall(r"^rc[123]=(\\d+)$", r.stdout, flags=8))
    row(8, "人が手で起こした（Claude Code の環境の値が無い）= 通る", ((0,), True), (got, "passed" in r.stdout))
    # ⑨ 包みの中の台本が札の使い手（--owner）= その台本の中の道具は 2 つとも通る
    scr9 = os.path.join(tmp, "owner.sh")
    open(scr9, "w", encoding="utf-8", newline="\\n").write(
        "#!/usr/bin/env bash\\n%s gate owner-script --owner \\"$(cat /proc/$$/winpid)\\" || exit $?\\n%s gate tool1; echo h1=$? > %s/h_gate.txt\\n%s gate tool2; echo h2=$? >> %s/h_gate.txt\\n"
        % (_q(me), _q(me), _q([d]), _q(me), _q([d])))
    time.sleep(1.2)
    r9 = start("h1", extra_env={"CLAUDECODE": "1"}, tail=[_bash(), scr9.replace("\\\\", "/")])
    time.sleep(5.0)
    try:
        hg = open(os.path.join(d, "h_gate.txt"), encoding="utf-8").read().split()
    except Exception:   # noqa: BLE001
        hg = []
    row(9, "包みの中の台本が札の使い手 = 中の道具は 2 つとも通る", (0, ["h1=0", "h2=0"]), (r9, hg))
    print("[JOB-SELFTEST] %s %d / 9 行 ｜ 置き場 %s" % ("✅" if n_ok == 9 else "❌", n_ok, tmp))
    return 0 if n_ok == 9 else 1''')
rep('''  確かめ   : py -3 -X utf8 tools/xgear_job.py --selftest      （UE は起こさない・偽の命令 6 行）''',
    '''  確かめ   : py -3 -X utf8 tools/xgear_job.py --selftest      （UE は起こさない・偽の命令 9 行）''')
io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
