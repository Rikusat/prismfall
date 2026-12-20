# -*- coding: utf-8 -*-
"""RI1 段 1c: 結果の置き場を渡す形へ（board/gate_dir.sh）。当てる先 = board/run_ready.sh・board/gate_p3a.sh・tune2/det_seed.sh・ri1/scripts/g1c.sh・room_test.ps1。2 回当てると落ちる。"""
import io

R = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/"


def patch(p, pairs):
    raw = io.open(R + p, encoding="utf-8", newline="").read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    s = raw.replace("\r\n", "\n")
    for a, b, n in pairs:
        assert s.count(a) == n, (p, a[:70], s.count(a), n)
        s = s.replace(a, b)
    io.open(R + p, "w", encoding="utf-8", newline="").write(s.replace("\n", nl))
    print("ok", p, len(pairs), "｜ 残った board の道 =", s.count("xgear_tools/board"))


patch("board/run_ready.sh", [
    ("（C:/xgear_tools/board/<名前>.txt）", "（<置き場>/<名前>.txt・置き場 = 環境の値 XGEAR_GATE_DIR = gate_dir.sh）", 1),
    ('S="/c/xgear_tools/board"; mkdir -p "$S"\n', 'S="$(bash tools/look/beta/board/gate_dir.sh)" || exit $?\n', 1),
])
patch("board/gate_p3a.sh", [
    ("# 出力: C:/xgear_tools/board/gate_<段>_<札>.txt・終わりの印 = .done\n", "# 出力: <置き場>/gate_<段>_<札>.txt・終わりの印 = .done（置き場 = 環境の値 XGEAR_GATE_DIR = gate_dir.sh。渡さなければ動かない）\n", 1),
    ('K="$1"; T="${2:-p3a}"\n', 'K="$1"; T="${2:-p3a}"\nGD="$(bash tools/look/beta/board/gate_dir.sh)" || exit $?\n', 1),
    ('O="/c/xgear_tools/board/gate_${K}_${T}"\n', 'O="$GD/gate_${K}_${T}"; OW="$(cygpath -m "$O")"   # OW = 同じ道を Windows の道具に渡す形\n', 1),
])
raw = io.open(R + "board/gate_p3a.sh", encoding="utf-8", newline="").read()
n = raw.count("C:/xgear_tools/board/gate_${K}_${T}")
raw = raw.replace("C:/xgear_tools/board/gate_${K}_${T}", "${OW}")
io.open(R + "board/gate_p3a.sh", "w", encoding="utf-8", newline="").write(raw)
print("gate_p3a.sh: Windows の道の形を置き換えた", n, "か所 ｜ 残った board の道 =", raw.count("xgear_tools/board"))
patch("tune2/det_seed.sh", [
    ("#   出力 = C:/xgear_tools/board/det_<名前>.txt・終わりの印 = .done\n", "#   出力 = <置き場>/det_<名前>.txt・終わりの印 = .done（置き場 = 環境の値 XGEAR_GATE_DIR = board/gate_dir.sh。渡さなければ動かない）\n", 1),
    ('O="/c/xgear_tools/board/det_${N}"\n', 'GD="$(bash tools/look/beta/board/gate_dir.sh)" || exit $?\nO="$GD/det_${N}"\n', 1),
])
patch("ri1/scripts/g1c.sh", [
    ("# RI1 段 1b（段 1 の g1.sh の写し・置き場だけ ri1s1c）:", "# RI1 段 1c（段 1b の g1b.sh の写し・結果の置き場 = C:/xgear_tools/ri1s1c/gates）:", 1),
    ('T=$1; G=$2; D=C:/xgear_tools/ri1s1c; J="py -3 -X utf8 tools/xgear_job.py"\n',
     'T=$1; G=$2; D=C:/xgear_tools/ri1s1c; J="py -3 -X utf8 tools/xgear_job.py"\n'
     'export XGEAR_GATE_DIR=C:/xgear_tools/ri1s1c/gates; GD=/c/xgear_tools/ri1s1c/gates   # 🔴 C:/xgear_tools/board は使わない（Ric 2026-12-20 23:26）\n', 1),
    ("#   shot <day|night|resp> <秒> [足す命令]   HUD の画素の基準の 1 組\n",
     "#   shot <day|night|resp> <秒> [足す命令]   HUD の画素の基準の 1 組\n"
     '#   net <名> "<サーバーの命令>" "<クライアントの命令>"   サーバー + クライアント 70 秒（結果 = gates/net_<札>_<名>/）\n', 1),
    ("/c/xgear_tools/board/", "$GD/", 4),
    ("bash /c/xgear_tools/gate_job.sh cck 1 ${T}_cck", "bash /c/xgear_tools/gate_job.sh cck 1 ri1s1c/gates/cck_${T}", 1),
    ("tail -2 /c/xgear_tools/${T}_cck.out", "tail -2 $GD/cck_${T}.out", 1),
    ('  *) echo "種類が違う: $G"; exit 9;;\n',
     '  net)  NM=$3; N=net_${T}_$NM\n'
     '        [ -e /c/xgear_tools/ri1s1c/gj_$N.txt ] || MSYS_NO_PATHCONV=1 $J start $N --dir $D -- py -3 -X utf8 tools/net/xgear_net_run.py --map /Game/XGear/Maps/XGear_CCK_HaloB --sec 70 --lag 100 --jitter 10 --res 1920x1080 --server-exec "$4" --client-exec "$5" --out C:/xgear_tools/ri1s1c/gates/$N | tail -1 | cut -c1-60\n'
     '        $J wait $N --dir $D 400 | tail -1 | cut -c1-50\n'
     '        cat /c/xgear_tools/ri1s1c/gj_$N.done 2>/dev/null;;\n'
     '  *) echo "種類が違う: $G"; exit 9;;\n', 1),
])
patch("ri1/scripts/room_test.ps1", [
    ('param([string]$Tag, [string]$Cmds, [string]$At = "14,20,26")', 'param([string]$Tag, [string]$Cmds, [string]$At = "14,20,26", [string]$Keys = "", [string]$Root = "C:\\xgear_tools\\ri1s1c")', 1),
    ('$out = "C:\\xgear_tools\\ri1s1b\\room_" + $Tag', '$out = $Root + "\\room_" + $Tag', 1),
    ("-Exe $exe -Out $out -At $At -ExeArgs $xa", "-Exe $exe -Out $out -At $At -ExeArgs $xa -Keys $Keys", 1),
])
