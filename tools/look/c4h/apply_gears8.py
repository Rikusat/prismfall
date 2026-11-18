# -*- coding: utf-8 -*-
"""C-4H 段 8（資産の役）: 機体 3 体の付け替えを 1 回で当てる / 戻す（前の版 = apply_kit3.py の作り）。

  当てる物（Ric 2026-11-19・docs/78 §5f）:
    ① 原本の名前の付け替え（assets/ai_models/core_conquest/gears/・os.rename だけ = 中身を 1 バイトも書かない・先が在れば止める）
         1) DEFENDER_01.glb  → JAMMER_01.glb    （前のディフェンダー = ジャマーの機体・sha b17f03cf…）
         2) DEFENDER_NEW.glb → DEFENDER_01.glb  （新しいディフェンダー・sha f41ca943…）
       🔴 原本はハードリンク（前の影の写しが同じ実体を指す）。rename はリンクの数も中身も変えない = JAMMER_01 のリンクの数は前の DEFENDER_01 と同じ（証人）。
    ② tools/cc_gear_intake.py の FRONT_BY_EYE（目印の表）に DEFENDER_01・SUPPORT_01・JAMMER_01 = +X を足す（17 も同じ表を読む）
    ③ 鍵 CC_DEFENDER_01 に前の機体を残さない:
         - 本物の conform 済み assets/ai_processed/CC_DEFENDER_01_ai.glb（前の機体）を <UE>/Saved/cc_gear_before8/ai_processed/ へ写す
           （消さない・intake が新しい機体で上書きする。🔴 10 MB の glb を tools/look/ の下に置かない = .gitignore の外 = git add で入る）
         - UE の Content の前の機体（XGear/AI/CC_DEFENDER_01/ と XGear/Materials/MI_GearCore4_CC_DEFENDER_01_ai.uasset）を Content の外
           （<UE>/Saved/cc_gear_before8/）へ退避する。02 は /Game/XGear/AI/<鍵> に StaticMesh が在れば取り込まない
           = 退避しないと、原本を替えても CC_DEFENDER_01 は前の網のまま・17 も前の網を測る（黙って通る）。
       中の機体は テクスチャの名の Tripo の材の番号 で見分ける（5b59c91b = 前の DEFENDER = JAMMER / bc9d3ace = 新しい DEFENDER / 13eec03c = SUPPORT）。
    🔴 本物の木（--root 既定）では UnrealEditor が動いている間は何もしない（Content を動かすので）。

  py -3 -X utf8 tools/look/c4h/apply_gears8.py --check        # 何も書かない: 今の状態（前 / 途中 / 当て済み）と、当てたら何が起きるか
  py -3 -X utf8 tools/look/c4h/apply_gears8.py                # 当てる（コードの前の写し = tools/look/c4h/gears_before8/・glb と UE の控え = <UE>/Saved/cc_gear_before8/）
  py -3 -X utf8 tools/look/c4h/apply_gears8.py --revert       # 戻す（名前を戻す・コードを写しから戻す・conform と UE の Content を控えから戻す）
  py -3 -X utf8 tools/look/c4h/apply_gears8.py --verify-ue    # 書かない: content の後に UE の Content と cc_gears.gen.txt が新しい機体か
  py -3 -X utf8 tools/look/c4h/apply_gears8.py --root <影の木> --ue <影の UE>   # 影の写しへ（資産の役の試し）
"""
import argparse
import glob
import hashlib
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
UE_REAL = r"C:\UE\XGear5"
TAG = "[C4H8-GEAR]"

SHA = {"OLD_DEF": "b17f03cf191600041769656de30a3ca8dea3e8ef849362e57697513a8ceaa70d",   # 前の DEFENDER_01 = 後の JAMMER_01
       "NEW_DEF": "f41ca943c4d68a9593de335ec6ddc438382c50177dc44d3c243ad9a15ce755da",   # DEFENDER_NEW = 後の DEFENDER_01
       "SUPPORT": "91a2ac5897a1d37487f0f3a8f34ef5e9b1e8637a0f7396979a2070333dce52ff",
       "OLD_DEF_CONFORM": "d10002698a5e89b8164cde653bf26f350fec5bf1c222f53ff646175a33aca425"}   # 本物の CC_DEFENDER_01_ai.glb（前の機体の conform）
MAT_ID = {"5b59c91b": "前の DEFENDER（= JAMMER_01）", "bc9d3ace": "新しい DEFENDER", "13eec03c": "SUPPORT", "cf80091e": "ASSAULT", "7e003a9a": "OPERATOR"}
# UE の中の寸法の期待（cm・UE のローカル = 受け入れの出力の外接の箱 × 100・影の写しで測った）。17 が書く cc_gears.gen.txt の行と照らす
GEN_WANT = {"CC_DEFENDER_01": (97.94, 87.55, 52.91), "CC_JAMMER_01": (93.13, 98.13, 23.43), "CC_SUPPORT_01": (90.98, 120.41, 45.95)}   # 🔴 C-4H 段 8（実装役）: サポートは Ric の答え「水平に起こす」= PITCH_FIX +33° の後の外形（前 = 90.98, 97.68, 70.87）
GEN_OLD_DEF = (93.1, 98.1, 23.4)

# ---------------------------------------------------------------- ② コードの置き換え（前の形が 1 か所だけ在ることを確かめてから）
PATCH = [("tools/cc_gear_intake.py", [
    ("（ASSAULT = glTF の +Z / DEFENDER = +X）。",
     "（ASSAULT = glTF の +Z / DEFENDER = +X ※この DEFENDER は C-4H 段 8 で JAMMER_01 へ改名）。"),
    ("両端の差が小さい機体（DEFENDER は 2 倍）は取り違えうる",
     "両端の差が小さい機体（前の DEFENDER = 今の JAMMER_01 は 2.35 倍・新しい DEFENDER_01 は 1.76 倍 = どちらも下の FRONT_BY_EYE で決める）は取り違えうる"),
    ('FRONT_BY_EYE = {"OPERATOR_01": "+X"}\n',
     '# 🔴 C-4H 段 8（Ric 2026-11-19・docs/78 §5f）: 目印（Ric の言葉）で前を決めた機体を足す。測り = tools/look/c4h/gears8/front8_raw.txt・gears_report8.md §2\n'
     '#    DEFENDER_01（新しい・原本の名 DEFENDER_NEW.glb・sha f41ca943…）=「大きな結晶の盾が左右に開き、中央に尖った結晶がある側」= +X。\n'
     '#      中心線（左右 ±5%）に乗る結晶の塊の面積 = +X の側 15.1% ・ −X の側 3.4%（結晶の全面積に対して）・中央の尖った結晶の塊は X +0.095〜+0.372。\n'
     '#      形の推定は −X（両端の断面の比 1.76 = 差が小さい）= この表が無いと逆向き（Y +90°）に受け入れる。\n'
     '#    SUPPORT_01（sha 91a2ac58…）=「尖った銀の刃の先が向く側」= +X。銀の刃 13 枚の先の向き（面積の重み）= +X の側 87%・−X 12%。形の推定も +X（比 13.5）。\n'
     '#      🔴 原本は機首下げ 約 33°（長手 × 高さの主軸 −32.9°）で来ている。受け入れはヨーだけ（傾きは直さない = Ric の判断を待つ・gears_report8.md）。\n'
     '#    JAMMER_01（前の DEFENDER_01・sha b17f03cf…・C-4H 段 8 で改名）= 前の受け入れの向き（REPORT_C1 §1.6 = 形の推定 +X・比 2.35）のまま。\n'
     '#      比が 4 未満（差が小さい）なので表に入れて固定する（推定のやり直しで前後が入れ替わらない）。\n'
     'FRONT_BY_EYE = {"OPERATOR_01": "+X", "DEFENDER_01": "+X", "SUPPORT_01": "+X", "JAMMER_01": "+X"}\n'),
    ("でなく目の側（%s = FRONT_BY_EYE・C-4H 段 4）で決めた",
     "でなく目印の側（%s = FRONT_BY_EYE・C-4H 段 4 / 段 8）で決めた"),
])]


def _sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def _sha_txt(b):
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def _ue_running(prefix="unrealeditor"):
    """動いている UnrealEditor*.exe（UnrealEditor-Cmd も）の名前。prefix は陽性対照の試しのためだけに変える"""
    try:
        out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    except Exception as e:  # noqa: BLE001
        return ["?（tasklist が使えない: %r）" % e]
    return sorted({ln.split('","')[0].strip('"') for ln in out.splitlines() if ln.strip('"').lower().startswith(prefix)})


def _raw_state(gdir):
    """原本の置き場の状態 = before / partial / after / 🔴 その他（sha で決める）"""
    def s(n):
        p = os.path.join(gdir, n)
        return _sha_file(p) if os.path.exists(p) else None
    d, dn, j, sp = s("DEFENDER_01.glb"), s("DEFENDER_NEW.glb"), s("JAMMER_01.glb"), s("SUPPORT_01.glb")
    desc = "DEFENDER_01=%s DEFENDER_NEW=%s JAMMER_01=%s SUPPORT_01=%s" % tuple((x or "（無い）")[:8] for x in (d, dn, j, sp))
    if sp != SHA["SUPPORT"]:
        return "bad", desc + " ← 🔴 SUPPORT_01.glb が依頼の sha（91a2ac58…）でない"
    if d == SHA["OLD_DEF"] and dn == SHA["NEW_DEF"] and j is None:
        return "before", desc
    if d is None and dn == SHA["NEW_DEF"] and j == SHA["OLD_DEF"]:
        return "partial", desc
    if d == SHA["NEW_DEF"] and dn is None and j == SHA["OLD_DEF"]:
        return "after", desc
    return "bad", desc


def _ue_which(ue, key):
    """UE の Content の /Game/XGear/AI/<key> の中の機体 = テクスチャの名の材の番号"""
    d = os.path.join(ue, "Content", "XGear", "AI", key)
    if not os.path.isdir(d):
        return None, "（無い）"
    ids = sorted({os.path.basename(p).split("_", 1)[1][:8] for p in glob.glob(os.path.join(d, "*", "Textures", "Color_*.uasset"))})
    return ids, "・".join("%s = %s" % (i, MAT_ID.get(i, "？")) for i in ids) or "（テクスチャが無い）"


def _gen_rows(ue):
    p = os.path.join(ue, "Content", "XGear", "Data", "cc_gears.gen.txt")
    rows = {}
    if os.path.exists(p):
        for ln in open(p, encoding="utf-8", errors="replace"):
            if ln.strip() and not ln.startswith("#"):
                f = [x.strip() for x in ln.split("|")]
                if len(f) >= 5:
                    rows[f[0]] = (float(f[1]), tuple(float(x) for x in f[2:5]), f[5] if len(f) > 5 else "")
    return p, rows


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=REPO)
    ap.add_argument("--ue", default=UE_REAL)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--verify-ue", action="store_true")
    a = ap.parse_args()
    root, ue = os.path.abspath(a.root), os.path.abspath(a.ue)
    real = os.path.normcase(root) == os.path.normcase(REPO)
    ue_real = os.path.normcase(ue) == os.path.normcase(os.path.abspath(UE_REAL))
    bdir = os.path.join(HERE, "gears_before8") if real else os.path.join(root, "_gears_before8")
    ue_bak = os.path.join(ue, "Saved", "cc_gear_before8")
    ue_aft = os.path.join(ue, "Saved", "cc_gear_after8")
    gdir = os.path.join(root, "assets", "ai_models", "core_conquest", "gears")
    pdir = os.path.join(root, "assets", "ai_processed")
    print("%s 木 = %s%s ｜ UE = %s%s" % (TAG, root, "（本物）" if real else "（影）", ue, "（本物）" if ue_real else "（影）"))

    if a.verify_ue:
        return verify_ue(ue)

    run = _ue_running() if ue_real else []
    if run:
        print("%s 🔴 UnrealEditor が動いている（%s）= 何もしない（UE の Content を動かすので、UE を閉じてから回す）" % (TAG, ", ".join(run)))
        if not a.check:
            return 2
    st, desc = _raw_state(gdir)
    print("%s 原本の状態 = %s ｜ %s" % (TAG, {"before": "前", "partial": "途中（① だけ済み）", "after": "当て済み", "bad": "🔴 知らない形"}[st], desc))
    if st == "bad":
        print("%s 🔴 原本が依頼の sha の組（前 / 途中 / 当て済み）のどれでもない = 何もしない" % TAG)
        return 1
    if a.revert:
        return revert(root, ue, gdir, pdir, bdir, ue_bak, ue_aft, st, run)
    return apply(a.check, root, ue, gdir, pdir, bdir, ue_bak, st)


def apply(check, root, ue, gdir, pdir, bdir, ue_bak, st):
    rc = 0
    # ---- ② コード（先に全部を確かめる = 1 つでも土台が違えばどれも書かない）
    outs = []
    for rel, subs in PATCH:
        path = os.path.join(root, rel)
        raw = open(path, "rb").read()
        crlf = b"\r\n" in raw
        txt = raw.decode("utf-8").replace("\r\n", "\n")
        if all(new in txt for _old, new in subs):
            print("%s ② %s: もう当たっている（%d か所とも後の形）" % (TAG, rel, len(subs)))
            continue
        for k, (old, new) in enumerate(subs):
            if new in txt:
                continue
            n = txt.count(old)
            if n != 1:
                print("%s 🔴 ② %s: 置き換え %d の前の形が %d か所（1 か所のはず）= 土台が違う → 当てない" % (TAG, rel, k + 1, n))
                return 1
            txt = txt.replace(old, new)
        new_raw = (txt.replace("\n", "\r\n") if crlf else txt).encode("utf-8")
        outs.append((rel, path, raw, new_raw, len(subs)))
    # ---- ③ conform 済み（前の機体）の控え
    cpath = os.path.join(pdir, "CC_DEFENDER_01_ai.glb")
    cbak = os.path.join(ue_bak, "ai_processed", "CC_DEFENDER_01_ai.glb")     # 🔴 tools/look/ の下に置かない（git の外）
    c_sha = _sha_file(cpath) if os.path.exists(cpath) else None
    if os.path.exists(cbak):
        print("%s ③ conform の控え: もう在る（%s… = %s）" % (TAG, _sha_file(cbak)[:16], cbak))
    elif c_sha == SHA["OLD_DEF_CONFORM"]:
        print("%s ③ conform の控え: %s（前の機体の conform・sha %s…）を %s へ写す%s" % (TAG, cpath, c_sha[:16], cbak, "（書かない = --check）" if check else ""))
    else:
        print("%s ③ conform の控え: 本物の CC_DEFENDER_01_ai.glb = %s（前の機体の conform d10002698a5e… でない）= 控えない" % (TAG, (c_sha or "（無い）")[:16]))
    # ---- ③ UE の Content
    ue_moves = []
    ids, txtid = _ue_which(ue, "CC_DEFENDER_01")
    print("%s ③ UE の Content XGear/AI/CC_DEFENDER_01 = %s" % (TAG, txtid))
    if ids == ["5b59c91b"]:
        ue_moves.append(os.path.join("XGear", "AI", "CC_DEFENDER_01"))
        mi = os.path.join("XGear", "Materials", "MI_GearCore4_CC_DEFENDER_01_ai.uasset")
        if os.path.exists(os.path.join(ue, "Content", mi)):
            ue_moves.append(mi)
    elif ids and ids != ["bc9d3ace"]:
        print("%s 🔴 ③ UE の CC_DEFENDER_01 が前の機体でも新しい機体でもない = 何もしない" % TAG)
        return 1
    for rel in ue_moves:
        dst = os.path.join(ue_bak, "Content", rel)
        if os.path.exists(dst):
            print("%s 🔴 ③ 退避先がもう在る: %s = 何もしない（前の退避を確かめる）" % (TAG, dst))
            return 1
        print("%s ③ UE: Content/%s → %s（Content の外へ退避）%s" % (TAG, rel, dst, "（動かさない = --check）" if check else ""))
    for k in ("CC_JAMMER_01", "CC_SUPPORT_01"):
        print("%s    UE の Content XGear/AI/%s = %s（無ければ次の content の 02 が新しく取り込む）" % (TAG, k, _ue_which(ue, k)[1]))
    # ---- ① 原本の名前
    steps = []
    if st == "before":
        steps = [("DEFENDER_01.glb", "JAMMER_01.glb", SHA["OLD_DEF"]), ("DEFENDER_NEW.glb", "DEFENDER_01.glb", SHA["NEW_DEF"])]
    elif st == "partial":
        steps = [("DEFENDER_NEW.glb", "DEFENDER_01.glb", SHA["NEW_DEF"])]
    nl = {f: os.stat(os.path.join(gdir, f)).st_nlink for f in os.listdir(gdir) if f.lower().endswith(".glb")}
    for src, dst, _s in steps:
        print("%s ① 原本: %s（リンク %d）→ %s %s" % (TAG, src, nl.get(src, 0), dst, "（名前を変えない = --check）" if check else ""))
    for rel, path, raw, new_raw, n in outs:
        print("%s ② %s: 置き換え %d か所 ｜ sha256（改行をそろえて）%s… → %s…%s" % (TAG, rel, n, _sha_txt(raw)[:12], _sha_txt(new_raw)[:12], "（書かない = --check）" if check else ""))
    if check:
        print("%s --check: 何も書いていない" % TAG)
        return rc
    # ---- ここから書く（② → ③ → ①）
    os.makedirs(bdir, exist_ok=True)
    for rel, path, raw, new_raw, n in outs:
        bk = os.path.join(bdir, rel.replace("/", "__"))
        if not os.path.exists(bk):
            with open(bk, "wb") as fh:
                fh.write(raw)
        with open(path, "wb") as fh:
            fh.write(new_raw)
    if c_sha == SHA["OLD_DEF_CONFORM"] and not os.path.exists(cbak):
        os.makedirs(os.path.dirname(cbak), exist_ok=True)
        shutil.copyfile(cpath, cbak)
        assert _sha_file(cbak) == SHA["OLD_DEF_CONFORM"], "🔴 conform の控えの sha が合わない"
    for rel in ue_moves:
        dst = os.path.join(ue_bak, "Content", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.rename(os.path.join(ue, "Content", rel), dst)
    for src, dst, want in steps:
        ps, pd = os.path.join(gdir, src), os.path.join(gdir, dst)
        if os.path.exists(pd):
            print("%s 🔴 ① %s がもう在る = 名前を変えない" % (TAG, pd))
            return 1
        n0 = os.stat(ps).st_nlink
        os.rename(ps, pd)                     # 🔴 rename だけ（中身もリンクの数も変えない）
        got = _sha_file(pd)
        n1 = os.stat(pd).st_nlink
        ok = got == want and n1 == n0
        print("%s ① %s → %s ｜ sha %s…（%s）・リンク %d → %d %s" % (TAG, src, dst, got[:16], "依頼の証人と一致" if got == want else "🔴 違う", n0, n1, "✅" if ok else "🔴"))
        if not ok:
            rc = 1
    st2, desc2 = _raw_state(gdir)
    print("%s 当てた後の原本 = %s ｜ %s" % (TAG, "当て済み ✅" if st2 == "after" else "🔴 " + st2, desc2))
    print("%s 次（実装役）: py -3 tools/cc_gear_intake.py → py -3 tools/asset_ledger.py --update → ready --field cc（content）→ apply_gears8.py --verify-ue。戻す = --revert" % TAG)
    return rc if st2 == "after" else 1


def revert(root, ue, gdir, pdir, bdir, ue_bak, ue_aft, st, run):
    if run:
        return 2
    rc = 0
    # ① 名前（逆の順）
    if st in ("after", "partial"):
        steps = ([("DEFENDER_01.glb", "DEFENDER_NEW.glb", SHA["NEW_DEF"])] if st == "after" else []) + [("JAMMER_01.glb", "DEFENDER_01.glb", SHA["OLD_DEF"])]
        for src, dst, want in steps:
            ps, pd = os.path.join(gdir, src), os.path.join(gdir, dst)
            if os.path.exists(pd):
                print("%s 🔴 戻す先 %s がもう在る = 止める" % (TAG, pd))
                return 1
            os.rename(ps, pd)
            print("%s ① 戻した %s → %s（sha %s… %s）" % (TAG, src, dst, _sha_file(pd)[:16], "✅" if _sha_file(pd) == want else "🔴"))
    # ② コード
    for rel, _subs in PATCH:
        bk = os.path.join(bdir, rel.replace("/", "__"))
        if os.path.exists(bk):
            shutil.copyfile(bk, os.path.join(root, rel))
            print("%s ② %s を写しから戻した（%s）" % (TAG, rel, bk))
        else:
            print("%s ② %s: 写しが無い = 触らない" % (TAG, rel))
    # ③ conform: 前の機体の conform を戻し、JAMMER の conform は控えへ
    cbak = os.path.join(ue_bak, "ai_processed", "CC_DEFENDER_01_ai.glb")
    if os.path.exists(cbak) and _sha_file(cbak) == SHA["OLD_DEF_CONFORM"]:
        dst0 = os.path.join(pdir, "CC_DEFENDER_01_ai.glb")
        if os.path.exists(dst0):
            os.remove(dst0)                    # 先を消してから写す（先がハードリンクでも別の実体を書き換えない）
        shutil.copyfile(cbak, dst0)
        print("%s ③ conform: CC_DEFENDER_01_ai.glb を控え（d10002698a5e…）から戻した" % TAG)
    jp = os.path.join(pdir, "CC_JAMMER_01_ai.glb")
    if os.path.exists(jp):
        dst = os.path.join(ue_aft, "ai_processed", "CC_JAMMER_01_ai.glb")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.exists(dst):
            os.remove(dst)
        os.rename(jp, dst)
        print("%s ③ conform: CC_JAMMER_01_ai.glb を %s へ（原本 JAMMER_01.glb が無くなったので）" % (TAG, dst))
    # ③ UE の Content: 今の（新しい）物を cc_gear_after8 へ・控えを戻す
    for rel in (os.path.join("XGear", "AI", "CC_DEFENDER_01"), os.path.join("XGear", "Materials", "MI_GearCore4_CC_DEFENDER_01_ai.uasset"),
                os.path.join("XGear", "AI", "CC_JAMMER_01"), os.path.join("XGear", "Materials", "MI_GearCore4_CC_JAMMER_01_ai.uasset")):
        cur, bak = os.path.join(ue, "Content", rel), os.path.join(ue_bak, "Content", rel)
        if os.path.exists(cur) and (os.path.exists(bak) or "JAMMER" in rel):
            aft = os.path.join(ue_aft, "Content", rel)
            if os.path.exists(aft):
                print("%s 🔴 ③ UE: %s がもう在る = 止める" % (TAG, aft))
                return 1
            os.makedirs(os.path.dirname(aft), exist_ok=True)
            os.rename(cur, aft)
            print("%s ③ UE: Content/%s → %s" % (TAG, rel, aft))
        if os.path.exists(bak):
            os.makedirs(os.path.dirname(cur), exist_ok=True)
            os.rename(bak, cur)
            print("%s ③ UE: 控え %s → Content/%s" % (TAG, bak, rel))
    st2, desc2 = _raw_state(gdir)
    print("%s 戻した後の原本 = %s ｜ %s" % (TAG, "前 ✅" if st2 == "before" else "🔴 " + st2, desc2))
    print("%s 次（実装役）: py -3 tools/asset_ledger.py --update（--allow-removals が要る = JAMMER_01・CC_JAMMER_01 の行が消える）→ ready --field cc" % TAG)
    return rc if st2 == "before" else 1


def verify_ue(ue):
    """書かない。content の後に: UE の Content の 3 鍵の中身（材の番号）と cc_gears.gen.txt の行（寸法・補正）"""
    rc = 0
    want = {"CC_DEFENDER_01": "bc9d3ace", "CC_JAMMER_01": "5b59c91b", "CC_SUPPORT_01": "13eec03c"}
    for k, w in want.items():
        ids, txt = _ue_which(ue, k)
        ok = ids == [w]
        print("%s UE の Content %s = %s → %s" % (TAG, k, txt, "✅" if ok else "🔴（期待 %s = %s）" % (w, MAT_ID[w])))
        rc |= 0 if ok else 1
    p, rows = _gen_rows(ue)
    for k, dims in GEN_WANT.items():
        r = rows.get(k)
        if not r:
            print("%s 🔴 %s に %s の行が無い" % (TAG, p, k))
            rc = 1
            continue
        fix, got, nose = r
        ok = fix == -90.0 and all(abs(g - d) <= 0.6 for g, d in zip(got, dims))
        stale = k == "CC_DEFENDER_01" and all(abs(g - d) <= 0.6 for g, d in zip(got, GEN_OLD_DEF))
        print("%s gen.txt %s: 補正 %+.0f°・寸法 %s cm（期待 −90°・%s）・機首 %s → %s" % (
            TAG, k, fix, "|".join("%.1f" % g for g in got), "|".join("%.1f" % d for d in dims), nose,
            "✅" if ok else ("🔴 前の機体の寸法のまま = UE に前の網が残っている（02 が取り込んでいない）" if stale else "🔴")))
        rc |= 0 if ok else 1
    fixes = sorted({r[0] for r in rows.values()})
    print("%s gen.txt の補正の種類 %s %s" % (TAG, fixes, "✅（全機 −90°）" if fixes == [-90.0] else "🔴（機体ごとに違う）"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
