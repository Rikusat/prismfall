# DIST1 3f: net_hand.ps1（HUD4k・開発の版のクライアント）の写しに、製品の版のクライアント（-ClientExe = …-Win64-Shipping.exe を直に起こす）を足す。
#   クライアント = <ClientExe> <ClientExtra>（製品の版は URL の引数を使わない = ClientExtra に -XGearJoin= を入れる）/ -Solo と -ClientExe = <ClientExe> <Solo>（1 人の起動）
#   ログ: 製品の版は UE_LOG を持たない = 計器の probe.txt と OS の枚で読む（ログの写しは開発の版の時だけ）
import io
src = r"C:\xgear_tools\hud4l\scripts\net_hand.ps1"
dst = r"C:\xgear_tools\dist1\scripts\net_ship.ps1"
s = io.open(src, encoding="utf-8-sig").read()
def rep(a, b):
    global s
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b, 1)
rep('[string]$ClientExtra = "", [string]$Solo = "", [string]$Keys = "", [string]$Tag = "XGearNet")',
    '[string]$ClientExtra = "", [string]$Solo = "", [string]$Keys = "", [string]$Tag = "XGearNet", [string]$ClientExe = "")')
rep('  $ca = "`"$UP`" 127.0.0.1:7787 -game -nosplash -log=${Tag}_client.log"\n',
    '  $ca = "`"$UP`" 127.0.0.1:7787 -game -nosplash -log=${Tag}_client.log"\n  if ($ClientExe -ne "") { $ca = "" }   # DIST1: 製品の版 = URL を使わない（-XGearJoin= を ClientExtra に）\n')
rep('  $ca = "`"$UP`" $Solo"\n', '  $ca = "`"$UP`" $Solo"\n  if ($ClientExe -ne "") { $ca = "$Solo" }\n')
rep('$cl = Start-Process -FilePath $ED -ArgumentList $ca -PassThru\n',
    '$cl = if ($ClientExe -ne "") { Start-Process -FilePath $ClientExe -ArgumentList $ca -PassThru } else { Start-Process -FilePath $ED -ArgumentList $ca -PassThru }\n')
s = "# DIST1: tools/look/beta/dist1/scripts/mk_net_ship.py が net_hand.ps1 から作った写し（-ClientExe = 製品の版のクライアントを直に起こす）\n" + s
io.open(dst, "w", encoding="utf-8-sig", newline="").write(s)
print("✅", dst)
