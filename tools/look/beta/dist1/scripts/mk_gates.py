# DIST1: HUD4l のゲートの台本（gdet・ggate・gcck・gshot・gshotx）を、ジョブの控えの置き場だけ dist1 へ替えて写す（中身の命令は同じ）
import io, os
SRC = r"C:\xgear_tools\hud4l\scripts"
DST = r"C:\xgear_tools\dist1\scripts"
for f in ("gdet.sh", "ggate.sh", "gcck.sh", "gshot.sh", "gshotx.sh"):
    s = io.open(os.path.join(SRC, f), encoding="utf-8").read()
    n = s.count("xgear_tools/hud4l")
    s2 = s.replace("C:/xgear_tools/hud4l", "C:/xgear_tools/dist1").replace("/c/xgear_tools/hud4l", "/c/xgear_tools/dist1")
    s2 = s2.replace("# HUD4l", "# DIST1（HUD4l の写し・控えの置き場だけ dist1）", 1)
    io.open(os.path.join(DST, f.replace(".sh", "_d.sh")), "w", encoding="utf-8", newline="").write(s2)
    print(f, "置き換え", n, "→", f.replace(".sh", "_d.sh"))
