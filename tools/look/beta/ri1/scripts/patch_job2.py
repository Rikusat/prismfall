# -*- coding: utf-8 -*-
"""RI1 段 1: UE を起こす道具の入口 3 つ（xgear_ready.py・xgear_net_run.py・前の包み h4_gj.sh）に、包みの門（tools/xgear_job.py の gate）を差す。"""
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


patch(r"tools\xgear_ready.py", [
    ('''    a = ap.parse_args()
''',
     '''    ap.add_argument("--by-hand", action="store_true",
                    help="🔴 RI1: 包み（tools/xgear_job.py）を通さずに手で起こす時（Ric）。CC は付けない = 包みから起こす")
    a = ap.parse_args()
    # 🔴 RI1 段 1（DESIGN_ri1 §11）: UE のジョブは包み tools/xgear_job.py から 1 回の呼び出しに 1 本。印の無い直の起動は断る（rc 6）・同じ札の 2 つ目も断る（rc 5）
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import xgear_job as _xjob
    _xjob.gate("ready " + " ".join(sys.argv[1:])[:80], by_hand=a.by_hand)
'''),
])
patch(r"tools\net\xgear_net_run.py", [
    ('''    a = ap.parse_args()
''',
     '''    ap.add_argument("--by-hand", action="store_true", help="RI1: 包み（tools/xgear_job.py）を通さずに手で起こす時（Ric）")
    a = ap.parse_args()
    # 🔴 RI1 段 1（DESIGN_ri1 §11）: 包みの門（印の無い直の起動 = rc 6・同じ札の 2 つ目 = rc 5）
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import xgear_job as _xjob
    _xjob.gate("net_run %s" % os.path.basename(a.map), by_hand=a.by_hand)
'''),
])
patch(r"tools\look\beta\hud4\scripts\h4_gj.sh", [
    ('''if [ -e "$D/gj_$N.txt" ] || [ -e "$D/gj_$N.done" ]; then''',
     '''# 🔴 RI1 段 1（DESIGN_ri1 §11）: この前の包みも、新しい包み tools/xgear_job.py の門を通る = 印の無い直の起動は断る（rc 6）・同じ札の 2 つ目の道具は断る（rc 5）
#    前の版の台本（g*.sh）を使う時 = py -3 -X utf8 tools/xgear_job.py start <札> --dir <置き場> -- bash <台本> <引数…>
py -3 -X utf8 tools/xgear_job.py gate "h4_gj $N" > "$D/gj_${N}_gate.txt" 2>&1; GRC=$?
if [ $GRC -ne 0 ]; then echo "rc=$GRC 包みの門で断られた $(date +%H:%M:%S)" > "$D/gj_${N}_gate.done"; cat "$D/gj_${N}_gate.txt"; exit $GRC; fi
if [ -e "$D/gj_$N.txt" ] || [ -e "$D/gj_$N.done" ]; then'''),
])
