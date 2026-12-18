# -*- coding: utf-8 -*-
"""PKG1: 梱包を起こす台本の全部に、出す所の守り（tools/ue/pkg_guard.py）を足す。2 度当てない（印の字で確かめる）。"""
import io

MARK = "pkg_guard.py"


def load(p):
    return io.open(p, encoding="utf-8", newline="").read()


def save(p, s):
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def rep(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:70])
    return s.replace(a, b)


# 1 PKG1 の台本（計器の旗を UBT の引数で渡す形へ）
p = r"C:\xgear_tools\pkg1\scripts\pkg_ship.sh"
s = load(p)
if "pkg_probe_flag.py\" --set" in s:
    s = rep(s, 'py -3 -X utf8 "$REPO/tools/ue/pkg_probe_flag.py" --set "${XGEAR_PROBE:-0}" >> "$LOG" 2>&1 || { echo "rc=5 計器の旗を書けない" >> "$LOG"; exit 5; }\n',
            'UBTA=""; if [ "${XGEAR_PROBE:-0}" = "1" ]; then UBTA=" -ubtargs=-ProjectDefine:XGEAR_WITH_PROBE=1"; fi\n')
    s = rep(s, '-nocompileeditor -utf8output -unattended" >> ', '-nocompileeditor -utf8output -unattended$UBTA" >> ')
    s = rep(s, "→ tools/ue/pkg_probe_flag.py が DefaultGame.ini に書く",
            "→ UBT へ -ProjectDefine:XGEAR_WITH_PROBE=1 を渡す（引数が変わると UBT は作り直す・XGearCCProbe.h）")
    save(p, s)
    print("1 pkg1/pkg_ship.sh 旗を UBT の引数へ")

# 2 LOAD1 の台本（出す所 = 消さない置き場 = これからは必ず断る。台本は記録として残す）
p = r"C:\xgear_tools\load1\scripts\pkg_ship.sh"
s = load(p)
if MARK not in s:
    a = 'if tasklist 2>/dev/null | grep -qi "UnrealEditor"; then'
    s = rep(s, a,
            "# 🔴 PKG1（2026-12-18）: この台本の出す所は「消さない置き場」になった = 守りが必ず断る（台本は記録として残す・起こさない）\n"
            "STAGE='C:\\xgear_tools\\load1\\stage'\n"
            'py -3 -X utf8 "/c/Users/佐藤　陸/prismfall/prismfall/tools/ue/pkg_guard.py" "$STAGE" > "$LOG.guard" 2>&1 || { cat "$LOG.guard"; exit 6; }\n'
            + a)
    s = rep(s, r"-stagingdirectory=C:\xgear_tools\load1\stage -nocompileeditor -utf8output -unattended' >", r"""-stagingdirectory='"$STAGE"' -nocompileeditor -utf8output -unattended' >""")
    save(p, s)
    print("2 load1/pkg_ship.sh 守り")

R = "C:/Users/佐藤　陸/prismfall/prismfall/tools/look/beta/pkg/"
# 3 配る版（Development）を測る台本
p = R + "run_pkg.sh"
s = load(p)
if MARK not in s:
    a = 'rm -f "$O/$T.done"\n'
    s = rep(s, a,
            "# 🔴 PKG1（2026-12-18）: 出す所の守り = 既定の置き場と、足した引数の -stagingdirectory= を、起こす前に消さない置き場と比べる（tools/ue/pkg_guard.py）\n"
            "SD='C:\\UE\\XGear5\\Saved\\StagedBuilds'\n"
            'for A in "$@"; do case "$A" in -stagingdirectory=*) SD="${A#-stagingdirectory=}";; esac; done\n'
            'py -3 -X utf8 tools/ue/pkg_guard.py "$SD" > "$O/$T.guard.txt" 2>&1 || { cat "$O/$T.guard.txt"; exit 6; }\n'
            '[ "${PKG_GUARD_ONLY:-0}" = "1" ] && { cat "$O/$T.guard.txt"; echo "rc=0 PKG_GUARD_ONLY = 守りだけ（UAT は起こしていない）"; exit 0; }\n'
            + a)
    save(p, s)
    print("3 run_pkg.sh 守り")

# 4 出荷の版の証人の台本
p = R + "run_ship_witness.sh"
s = load(p)
if MARK not in s:
    a = "  pkg)\n    P=/c/UE/XGear5/Saved; STAMP=$(date +%m%d_%H%M)\n"
    s = rep(s, a,
            "  pkg)\n"
            "    # 🔴 PKG1（2026-12-18）: 出す所の守り（UAT に渡す字そのものを、起こす前に消さない置き場と比べる = tools/ue/pkg_guard.py）\n"
            "    SD=\"${PKG_STAGE:-C:\\\\xgear_tools\\\\pkg_ship}\"\n"
            '    py -3 -X utf8 tools/ue/pkg_guard.py "$SD" > "$O/ship_pkg.guard.txt" 2>&1 || { cat "$O/ship_pkg.guard.txt"; exit 6; }\n'
            '    [ "${PKG_GUARD_ONLY:-0}" = "1" ] && { cat "$O/ship_pkg.guard.txt"; echo "rc=0 PKG_GUARD_ONLY = 守りだけ（UAT は起こしていない）"; exit 0; }\n'
            "    P=/c/UE/XGear5/Saved; STAMP=$(date +%m%d_%H%M)\n")
    s = rep(s, '"-stagingdirectory=C:\\\\xgear_tools\\\\pkg_ship" > "$O/ship_pkg.txt" 2>&1', '"-stagingdirectory=$SD" > "$O/ship_pkg.txt" 2>&1')
    # 🔴 守りは「rm -f .done」より後ろに在る = 断っても前の .done は消えるが、UAT と退避（mv）より前
    save(p, s)
    print("4 run_ship_witness.sh 守り")
print("ok")
