# DIST1: HUD4l の grig.sh（測る版のリグで撮る）を、置き場だけ dist1 へ替えて写す（rig.ps1 と命令のファイルは HUD4l の物をそのまま使う）
import io
s = io.open(r"C:\xgear_tools\hud4l\scripts\grig.sh", encoding="utf-8").read()
n1 = s.count("xgear_tools\\\\hud4l\\\\stage\\\\Windows")
s = s.replace("xgear_tools\\\\hud4l\\\\stage\\\\Windows", "xgear_tools\\\\dist1\\\\stage\\\\Windows")
n2 = s.count("D=/c/xgear_tools/hud4l")
s = s.replace("D=/c/xgear_tools/hud4l", "D=/c/xgear_tools/dist1")
n3 = s.count("-Out \"C:\\\\xgear_tools\\\\hud4l\\\\$N\"")
s = s.replace("-Out \"C:\\\\xgear_tools\\\\hud4l\\\\$N\"", "-Out \"C:\\\\xgear_tools\\\\dist1\\\\$N\"")
n4 = s.count("C:/xgear_tools/hud4l/gj_rig_")
s = s.replace("C:/xgear_tools/hud4l/gj_rig_", "C:/xgear_tools/dist1/gj_rig_")
s = s.replace("# HUD4l:", "# DIST1（HUD4l の grig.sh の写し・置き場だけ dist1）:", 1)
io.open(r"C:\xgear_tools\dist1\scripts\grig_d.sh", "w", encoding="utf-8", newline="").write(s)
print("置き換え", n1, n2, n3, n4)
