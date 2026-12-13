#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""xgear_runlock.py — 🔴 ready / 検証リグ / 冷ラン の**同時実行を禁止する**（v55.1 制定）

## なぜ要るか（実際に起きた事故 / 2026-09-01）

CC が背景で経済シムを回している最中に、Ric が手元で `ready` を叩いた。
UE が**同時に 2 つ**走り、Content のアセットが掴まれた状態になった結果:

  1. `eal.delete_asset()` が効かず `at.create_asset()` が **None** を返し、
     `AttributeError: 'NoneType' object has no attribute 'set_editor_property'`
  2. `XGear_F2.umap` の保存が「Error moving file … to .tmp」で失敗

どちらも**「v55 の新コードが壊れた」ようにしか見えない**が、真因は衝突である。
実際 line 449 は v50 から在る `M_XG_Traffic` で、v55 で足した材には**到達すらしていなかった**。

🔴 この事故の質が悪いのは、**壊れ方が原因を指さないこと**。
   スタックトレースはマテリアル生成を指すので、そこを何時間でも調べられてしまう。

## 規約
- UE に触る工程（ready 本体 / 検証リグ / 冷ラン）は**必ずこのロックを取る**。
- 既に誰かが走っていれば **開始せず即座に拒否**し、
  **「何が・いつから・PID」** を表示する（黙って待たない / 黙って壊れない）。
- ロックの持ち主が既に死んでいれば **stale と判定して奪う**（表示はする）。
  ロックファイルが残って永久に始められない、を作らない。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

# 🔴 ロック機構が**呼び手を巻き込んで落ちない**ようにする。
#   cp932 コンソールで 🔴 を print すると UnicodeEncodeError になり、
#   「ロックを取ろうとしただけ」で親プロセスが死ぬ（実測で踏んだ）。
#   ロックは安全装置なので、安全装置自身が事故を起こしてはいけない。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:   # noqa: BLE001
        pass

LOCK_PATH = r"C:\UE\XGear5\Saved\xgear_run.lock"


def _alive(pid: int) -> bool:
    """PID が生きているか（Windows / tasklist で確認）。"""
    if pid <= 0:
        return False
    try:
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                           capture_output=True, text=True, errors="replace", timeout=20)   # 🔴 tune9 段 2 監査 s2b O-2: 居ない時の日本語の文で読む糸が落ちていた（結果は偶然正しかった）
        return str(pid) in (r.stdout or "")
    except Exception:   # noqa: BLE001
        return True   # 判定できないときは「生きている」= 安全側（勝手に奪わない）


def read_lock():
    try:
        with open(LOCK_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:   # noqa: BLE001
        return None


def ue_running() -> str:
    """UE が生きていればその名前を返す（空文字 = 居ない）。

    🔴 ロックの持ち主（ready の PID）が死んでいても、**その子の UE は生き残る**。
      実測: シェルの timeout で ready を殺したら UnrealEditor-Cmd がインポートを
      続行し、ロックだけが stale になった。この状態で次の ready を通すと、
      **まさに禁じたはずの二重起動**が起きる（ロックが嘘をつく）。
      → 持ち主の生死だけでなく、**UE 実体の有無**も見る。
    """
    for name in ("UnrealEditor-Cmd.exe", "UnrealEditor.exe"):
        try:
            r = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}", "/NH"],
                               capture_output=True, text=True, errors="replace", timeout=20)   # 🔴 監査 s2b O-2
            if name in (r.stdout or ""):
                return name
        except Exception:   # noqa: BLE001
            pass
    return ""


def acquire(what: str, quiet: bool = False) -> bool:
    """取れたら True。既に走っていれば False（呼び手が終了する）。"""
    cur = read_lock()
    if cur:
        pid = int(cur.get("pid", 0))
        if _alive(pid):
            if not quiet:
                el = time.time() - float(cur.get("t", 0))
                # 🔴 v145 §4: **誰が握っているか**を名指しする。
                #   「CC が回している」と分かれば、Ric は待てばよいと即断できる。
                #   分からないと、毎回ゼロから診断することになる
                #   （v141 の `Condition failed` ×8 と同じ型 = 原因を指さない表示）。
                _by_cc = str(cur.get("by", "")) == "cc"
                if _by_cc:
                    print("🔴 [LOCK] **CC 実行中です。終了を待ってください。**", flush=True)
                    print("       （content には触れていません = 中断しても壊れていません）",
                          flush=True)
                else:
                    print("🔴 [LOCK] 既に UE 工程が実行中です — 開始しません", flush=True)
                print(f"       実行中 : {cur.get('what', '?')}", flush=True)
                print(f"       PID    : {pid}", flush=True)
                print(f"       開始   : {cur.get('when', '?')}（経過 {el / 60.0:.1f} 分）", flush=True)
                print("       → 終わるまで待つか、そちらを止めてから再実行してください", flush=True)
                print("       （UE を 2 つ同時に走らせるとアセットが壊れます = v55.1 の事故）",
                      flush=True)
                # 🔴 v145 §4: **印が残って永久に起動できない事故を防ぐ**。
                #   解除の手順を**毎回その場に出す**（どこかの docs を探させない）。
                print("", flush=True)
                print("       🔴 もし誰も走っていないのに出続ける場合（印の残骸）:", flush=True)
                print("          py -3 tools/xgear_runlock.py --status   # 誰が握っているか",
                      flush=True)
                print("          py -3 tools/xgear_runlock.py --force-unlock   # 印を外す",
                      flush=True)
                print("          ⚠ UE が実際に動いていないことを確認してから外すこと", flush=True)
            return False
        # 🔴 持ち主が死んでいても、**孤児の UE が作業を続けていることがある**。
        #   その最中に奪うと二重起動になるので、UE 実体が居る間は奪わない。
        orphan = ue_running()
        if orphan:
            if not quiet:
                print("🔴 [LOCK] ロックの持ち主は居ませんが、**UE がまだ動いています** — 開始しません",
                      flush=True)
                print(f"       残っている UE : {orphan}", flush=True)
                print(f"       元の工程       : {cur.get('what', '?')}（{cur.get('when', '?')} 開始）",
                      flush=True)
                print("       → その UE が終わるまで待つか、明示的に終了させてください", flush=True)
                print("       （作業中の UE を殺すとアセットが半端に書かれて壊れます）", flush=True)
            return False
        if not quiet:
            print(f"[LOCK] 前回のロックは持ち主（PID {pid}）が居ないので奪います（stale）", flush=True)
    os.makedirs(os.path.dirname(LOCK_PATH), exist_ok=True)
    with open(LOCK_PATH, "w", encoding="utf-8") as f:
        json.dump({"pid": os.getpid(), "what": what, "by": os.environ.get("XGEAR_RUN_BY", "ric"), "t": time.time(),
                   "when": time.strftime("%Y-%m-%d %H:%M:%S")}, f, ensure_ascii=False)
    return True


def release() -> None:
    """自分が持っているときだけ外す（他人のロックを消さない）。"""
    cur = read_lock()
    if cur and int(cur.get("pid", 0)) == os.getpid():
        try:
            os.remove(LOCK_PATH)
        except OSError:
            pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # 🔴 v145 §4: 印が残ったときの**解除手段**（これが無いと永久に起動できない）
    if "--force-unlock" in sys.argv:
        _p = LOCK_PATH
        if os.path.exists(_p):
            _c = read_lock() or {}
            try:
                os.remove(_p)
                print(f"[LOCK] 🔴 印を外しました（元の持ち主: {_c.get('what', '?')} / "
                      f"PID {_c.get('pid', '?')}）")
            except OSError as _e:
                print(f"[LOCK] 🔴 外せません: {_e}")
                sys.exit(1)
        else:
            print("[LOCK] 空き（外すものがありません）")
        sys.exit(0)
    cur = read_lock()
    if not cur:
        print("[LOCK] 空き")
    else:
        print(f"[LOCK] {cur.get('what')} / PID {cur.get('pid')} / {cur.get('when')} / "
              f"生存={_alive(int(cur.get('pid', 0)))}")
