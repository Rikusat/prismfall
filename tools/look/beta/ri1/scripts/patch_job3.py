# -*- coding: utf-8 -*-
"""RI1 段 1: 守りの道具の直し 3 つ（見直しの指摘）
  ① 前のジョブがまだ走っていれば起こさない（UE のビルドは dotnet.exe・cl.exe の名前で走る = 名前の門では見えない）= 走らせ役の pid と起動の時刻を控え、生きていれば rc 7
  ② Ric が端末から手で起こした時（Claude Code の外・端末に繋がっている）は、--by-hand を付けなくても通す = いつもの `py -3 tools/xgear_ready.py` がそのまま動く
  ③ 前のゲートの台本 gate_p3a.sh の頭に門 = この台本 1 つが 1 ジョブ（中で UE の道具を 2 回呼ぶ段が在る = チームの撃破）"""
import io

R = r"C:\Users\佐藤　陸\prismfall\prismfall"


def patch(rel, pairs):
    p = R + "\\" + rel
    raw = io.open(p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (rel, a[:50], s.count(a))
        s = s.replace(a, b)
    io.open(p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("✅", rel, len(pairs))


patch(r"tools\xgear_job.py", [
    # ① 走っているジョブ
    ('''    if os.environ.get("XGEAR_JOB_TEST_GATE") and _is_test():''',
     '''    try:   # 前のジョブの走らせ役がまだ生きている = 起こさない（ビルドは dotnet.exe・cl.exe・link.exe の名前で走る = 上の名前の行では見えない）
        run = json.load(open(os.path.join(STATE_DIR, "running.json"), encoding="utf-8"))
        if alive(int(run.get("pid", 0)), int(run.get("t", 0))):
            rows.append(("前のジョブが終わっている", False, "札 %s がまだ走っている（%s から）" % (run.get("tag"), run.get("when"))))
    except Exception:   # noqa: BLE001
        pass
    if os.environ.get("XGEAR_JOB_TEST_GATE") and _is_test():'''),
    ('''    env = dict(os.environ)
    env[ENV_TICKET] = ticket
    with open(os.path.join(d, "jobs.txt"), "a", encoding="utf-8") as f:
        f.write("gj_%s %s\\n" % (tag, now_s()))''',
     '''    env = dict(os.environ)
    env[ENV_TICKET] = ticket
    runf = os.path.join(STATE_DIR, "running.json")
    json.dump({"pid": os.getpid(), "t": ctime_of(os.getpid()), "tag": tag, "when": now_s()}, open(runf, "w", encoding="utf-8"), ensure_ascii=False)
    with open(os.path.join(d, "jobs.txt"), "a", encoding="utf-8") as f:
        f.write("gj_%s %s\\n" % (tag, now_s()))'''),
    ('''    open(done, "w", encoding="utf-8").write("rc=%d %s\\n" % (rc, now_s()))
    return rc''',
     '''    open(done, "w", encoding="utf-8").write("rc=%d %s\\n" % (rc, now_s()))
    try:
        os.remove(runf)
    except Exception:   # noqa: BLE001
        pass
    return rc'''),
    # ② 端末から手で起こした時
    ('''    ticket = os.environ.get(ENV_TICKET, "")
    if not ticket or not os.path.exists(ticket):
        return bye(6,''',
     '''    ticket = os.environ.get(ENV_TICKET, "")
    if not ticket or not os.path.exists(ticket):
        # 端末から人が手で起こした時（入力が端末に繋がっていて、親に Claude Code が居ない）= --by-hand と同じに通す = Ric のいつもの 1 行がそのまま動く。
        #   CC の呼び出しは、入力が端末でない（管）か、親に claude.exe が居る = ここを通らない
        try:
            tty = bool(sys.stdin) and sys.stdin.isatty()
        except Exception:   # noqa: BLE001
            tty = False
        if tty and not any(n == "claude.exe" for _p, _t, n in chain()) and not os.environ.get("XGEAR_JOB_NO_AUTOHAND"):
            os.environ[ENV_HAND] = "1"
            print("[JOB] 門: 端末から手で起こした（Claude Code の外）= 包みの印を見ない ｜ %s" % what, flush=True)
            return 0
        return bye(6,'''),
])
patch(r"tools\look\beta\board\gate_p3a.sh", [
    ('''K="$1"; T="${2:-p3a}"
''',
     '''K="$1"; T="${2:-p3a}"
# 🔴 RI1 段 1（DESIGN_ri1 §11）: この台本 1 つ = 1 ジョブ（中で UE の道具を 2 回呼ぶ段 = チームの撃破 が在る = 台本を札の使い手にする）。包みの印が無ければ起こさない
py -3 -X utf8 tools/xgear_job.py gate "gate_p3a $K $T" || exit $?
'''),
])
