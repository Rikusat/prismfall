# -*- coding: utf-8 -*-
"""p140 — 段 5 を閉じる証拠（docs/90）: 盤面 B の周回のゲートに「被らない編成・ジャマー」の行を足す。
   ① 規則の側が、機体を置き終えた所で編成を 1 行出す: [CC-COMP]（チームごとのロール・重なり・ジャマーの数 = 置いた機体から数える）
   ② 新盤面のゲートの表に行を足す（cck_comp）: 8 機・重なり A 0 / B 0・ジャマー ≥ 1。
   py -3 -X utf8 tools/look/cc_final/p140_gate_comp.py"""
import io
import os
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))


def patch(path, reps):
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for a, b in reps:
        if s.count(a) != 1:
            raise SystemExit("🔴 %s: 錨が %d 個: %s" % (os.path.basename(path), s.count(a), a[:70]))
        s = s.replace(a, b)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(path, "wb").write(s.encode("utf-8"))
    print("ok", os.path.basename(path))


def main():
    gm = os.path.join(REPO, "tools", "ue", "cpp_src", "XGear", "XGearCCGameMode.cpp")
    if "[CC-COMP]" in io.open(gm, encoding="utf-8").read():
        print("もう当たっている")
        return 0
    patch(gm, [
        ("\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n\t{\n\t\tIt->FallZM = Brd().FallZM;   // 落下の下限（param fall_z）\n\t}\n",
         "\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It)\n\t{\n\t\tIt->FallZM = Brd().FallZM;   // 落下の下限（param fall_z）\n\t}\n"
         "\t{\n"
         "\t\t// 🔴 段 5（docs/90 の閉じる証拠）: 置いた機体から編成を数えて 1 行（ロールは 1 チームで被らない・どこかにジャマー = docs/89 §13.1）\n"
         "\t\tint32 Cnt[2][8] = { { 0 }, { 0 } };\n"
         "\t\tint32 N[2] = { 0, 0 };\n"
         "\t\tfor (TActorIterator<AXGearCCPawn> It(GetWorld()); It; ++It) { if (!It->bIsDecoy) { const int32 t = FMath::Clamp(It->Team, 0, 1); ++Cnt[t][FMath::Clamp(It->RoleIdx, 0, 7)]; ++N[t]; } }\n"
         "\t\tFString Txt[2];\n"
         "\t\tint32 Dup[2] = { 0, 0 };\n"
         "\t\tfor (int32 t = 0; t < 2; ++t) { for (int32 r = 0; r < RoleCount(); ++r) { for (int32 k = 0; k < Cnt[t][r]; ++k) { Txt[t] += (Txt[t].IsEmpty() ? TEXT(\"\") : TEXT(\"・\")); Txt[t] += Roles[r].Name; } if (Cnt[t][r] > 1) { Dup[t] += Cnt[t][r] - 1; } } }\n"
         "\t\tUE_LOG(LogTemp, Warning, TEXT(\"[CC-COMP] 編成: 機体 %d（A %d・B %d）｜ A = %s（重なり %d）｜ B = %s（重なり %d）｜ ジャマー %d 機\"),\n"
         "\t\t       N[0] + N[1], N[0], N[1], *Txt[0], Dup[0], *Txt[1], Dup[1], Cnt[0][4] + Cnt[1][4]);\n"
         "\t}\n"),
    ])
    gt = os.path.join(REPO, "tools", "xgear_gate_table.py")
    patch(gt, [
        ("def v_cck_slope(lines):\n",
         "def v_cck_comp(lines):\n"
         "    # 🔴 段 5（docs/90）: 新盤面の全段の編成 = 置いた機体から数えた行（[CC-COMP]）。8 機・1 チームでロールが被らない・どこかにジャマー（docs/89 §13.1）\n"
         "    r = re.compile(r'\\[CC-COMP\\] 編成: 機体 (\\d+)（A (\\d+)・B (\\d+)）｜ A = (.*?)（重なり (\\d+)）｜ B = (.*?)（重なり (\\d+)）｜ ジャマー (\\d+) 機')\n"
         "    m = [r.search(l) for l in lines]\n"
         "    m = [x for x in m if x]\n"
         "    if not m:\n"
         "        return None, '[CC-COMP] 編成 の行が無い'\n"
         "    g = m[-1].groups()\n"
         "    n, na, nb, dup_a, dup_b, nj = int(g[0]), int(g[1]), int(g[2]), int(g[4]), int(g[6]), int(g[7])\n"
         "    ok = (n == 8 and na == 4 and nb == 4 and dup_a == 0 and dup_b == 0 and nj >= 1)\n"
         "    return ok, '機体 %d（A %d・B %d）｜ A = %s（重なり %d）｜ B = %s（重なり %d）｜ ジャマー %d 機（8 機・重なり 0・ジャマー 1 機以上が条件）' % (n, na, nb, g[3], dup_a, g[5], dup_b, nj)\n"
         "\n\n"
         "def v_cck_slope(lines):\n"),
        ("    dict(key='cck_core', title='コアの内部（8 機 = 4 対 4・",
         "    dict(key='cck_comp', title='編成（8 機・ロールは 1 チームで被らない・ジャマーが居る）', find=r'\\[CC-COMP\\]', verdict=v_cck_comp),\n"
         "    dict(key='cck_core', title='コアの内部（8 機 = 4 対 4・"),
        ("'cck_slope': '決定論的', 'cck_core': '決定論的',", "'cck_slope': '決定論的', 'cck_comp': '決定論的', 'cck_core': '決定論的',"),
    ])
    return 0


if __name__ == "__main__":
    sys.exit(main())
