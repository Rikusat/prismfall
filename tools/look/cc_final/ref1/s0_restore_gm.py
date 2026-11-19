# 2 段目のやり直し用: GameMode.cpp を HEAD の中身へ戻す（git の状態は変えない = git show で読んでファイルへ書くだけ）。
#   この後 s1_cfg.py → s2_board.py の順に回し直す。
import subprocess
from common import wr
blob = subprocess.run(["git", "show", "HEAD:tools/ue/cpp_src/XGear/XGearCCGameMode.cpp"], capture_output=True, check=True).stdout
wr("XGearCCGameMode.cpp", blob.decode("utf-8"))
print("GameMode.cpp を HEAD の中身へ戻した（%d バイト）" % len(blob))
