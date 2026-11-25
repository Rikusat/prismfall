#!/usr/bin/env bash
# β F3（Ric 2026-11-26 = 置かれた部品の組んだ下書き）の框を撮る = cap.sh に足す框と状態（1 本 = 1 ジョブ・HUD なし・同じランの中で 前 / 後 を切り替える）。
#   引数 1 = 組（f3 = 前後の並べ）/ 2 = 名前（C:/xgear_tools/board/<名前>）
#   A = 今の既定（組んだ下書きは切 = 今のゲームの見え）/ B = 組んだ下書きを全部入（xgear.CCKitAsset 1606381815 = 既定 + 2^26 + 2^27 + 2^28）
#   框 = 名前/aerial/x/y/z（絶対 m）/向き°（+X から反時計・+90 = 北）/俯角°（+ = 見上げ）/画角°
set -u
GRP="$1"; NAME="$2"
HERE="$(cd "$(dirname "$0")" && pwd)"
TTL='ttl/aerial/-120/-260/45/65/-9/72'                       # タイトルの背景（f1_cap.sh と同じ）
TOP='topC/aerial/0/0/150/90/-89/75'                           # 上から = コアとハローの真上
# 試合の目の高さ: 南の道（270° の途切れ目 30 m）の繋ぎを下から / 南の道からハロー / 南西の外環から北東 / 東の広場から支柱と北東の繋ぎ（55°）
EYE='hS/aerial/0/-112/3/90/6/80~arcS/aerial/0/-130/14/90/-4/70~eyNE/aerial/-150/-150/5/45/0/80~hP/aerial/100/40/6/156/2/75'
# 可動橋: 北東の閂（台の側から軸を見る）/ 北東の落とし口の襟（コアの床から葉の頭を見上げる）/ 南東の橋（f1 と同じ brE）
BRG='bar/aerial/168/118/2.5/215/-8/70~hatch/aerial/18/-2/-3/83/52/70~brE/aerial/230/-10/18/200/-8/75'
# 台座: 南西の中州（近く / f1 と同じ isl）
PLN='plin/aerial/-110/-118/4/135/-10/70~isl/aerial/-100/-140/8/124/-12/70'
# 前の版（f2_bits_after = 2026-11-25 の既定）と同じ框 = 既定（A）の画素が前と同じかを比べる（brC・brN・brTop・pdT は f1_cap.sh と同じ）
OLD='brC/aerial/215/-40/25/233/-12/65~brN/aerial/60/40/20/36/-5/70~brTop/aerial/120/-55/140/90/-89/75~pdT/aerial/-50/-150/6/124/-10/70'
# 🔴 2026-11-26 06:xx 足した（末尾 = 前の框の番号と撮る順を変えない = 既定の画素の比べを崩さない）: 受けの石を近くで = 南の道から途切れ目（270°）の両端の支柱の頂を見上げる
#    cbS = 東の端の柱（282.2° = 16.48, −76.24）/ cbS2 = 西の端の柱（257.8°）・狙い z 9.5（受けの石 7.81〜9.71・梁の下 9.70）
CB='cbS/aerial/2/-96/3/53.8/14.9/50~cbS2/aerial/-2/-96/3/126.2/14.9/50'
export XF_MORE="$TTL~$TOP~$EYE~$BRG~$PLN~$OLD~$CB"
export AX='xgear.CCRidgeHide 1|xgear.CCMesaFar 1'
ON='xgear.CCKitAsset 1606381815'
case "$GRP" in
  f3)
    bash "$HERE/cap.sh" "$NAME" 540 "ttl:topC:hS:arcS:eyNE:hP:bar:hatch:brE:plin:isl:brC:brN:brTop:pdT:cbS:cbS2" "$ON" "--skip-build --skip-content" ;;
  f3h)
    # 落とし口の襟は葉の頭の下面 = 葉が倒れた姿のときだけ框に入る → 葉の角を 0（倒れた姿）に置いた別の 1 本（前の版と比べる本体の框の条件は変えない）
    export AX="$AX|xgear.CCBridgeAngle 0"
    bash "$HERE/cap.sh" "$NAME" 240 "hatch:bar" "$ON" "--skip-build --skip-content" ;;
  *) echo "組 = f3 / f3h"; exit 9 ;;
esac
