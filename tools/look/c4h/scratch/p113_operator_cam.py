# -*- coding: utf-8 -*-
"""C-4H 段 9（Ric 2026-11-19 AE 群の判定 =「オペレーターもそろえる: 画面の面積をアサルト〔0.84 倍〕と同じにする〔部屋で比べた 0.787 の向き〕」）:
   RoleCamK の OPERATOR 1.00 → 0.787（掃引 sweep1 の内挿 = 框 rb・rc の平均）。+ 道具 3 か所（run_ride9.sh の OP のブースト分の ArmK・cam_top9.py の OP の行・ride9_sheet.py の札）。"""
import os
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))


def fix(rel, pairs):
    p = os.path.join(REPO, rel)
    raw = open(p, "rb").read()
    crlf = b"\r\n" in raw
    s = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        c = s.count(old)
        if c != 1:
            raise SystemExit("PATCH FAIL %s expected 1 found %d :: %r" % (rel, c, old[:90]))
        s = s.replace(old, new)
    if crlf:
        s = s.replace("\n", "\r\n")
    open(p, "wb").write(s.encode("utf-8"))
    print("ok", rel)


fix("tools/ue/cpp_src/XGear/XGearCCTuning.h", [
    ("	//    🔴 C-4H 段 9 の値: JAMMER **0.748**（アーム 4.56 → 3.41 m・面積がアサルトと同じ = 掃引の内挿）。戻す = 1.00\n"
     "	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 1.00f, 0.748f };    // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n",
     "	//    🔴 C-4H 段 9 の値: JAMMER **0.748**（アーム 4.56 → 3.41 m・面積がアサルトと同じ = 掃引の内挿）。戻す = 1.00\n"
     "	//    🔴 C-4H 段 9（Ric 2026-11-19 AE の判定「オペレーターもそろえる・部屋で比べた 0.787 の向き」）: OPERATOR **0.787**（アーム 4.80 → 3.78 m・同じ掃引の内挿）。戻す = 1.00\n"
     "	inline const float RoleCamK[] = { 1.00f, 1.00f, 1.00f, 0.787f, 0.748f };   // ASSAULT / DEFENDER / SUPPORT / OPERATOR / JAMMER\n"),
])

fix("tools/look/c4h/c4h9/run_ride9.sh", [
    ("#        引数: 出力 dir table CJ（ジャマーの表のアームの倍率 = ブーストの分の ArmK を出すため）\n",
     "#        引数: 出力 dir table CJ CO（ジャマー・オペレーターの表のアームの倍率 = ブーストの分の ArmK を出すため）\n"),
    ("  CJ=\"${3:-1.0}\"\n",
     "  CJ=\"${3:-1.0}\"; CO=\"${4:-1.0}\"\n"),
    ("  B=\"$B||$(C 0 \"$(ak 1.0 2.04)\")||$(C 1 \"$(ak 1.0 3.20)\")||$(C 2 \"$(ak 1.0 2.42)\")||$(C 3 \"$(ak 1.0 3.20)\")||$(C 4 \"$(ak \"$CJ\" 3.04)\")\"\n",
     "  B=\"$B||$(C 0 \"$(ak 1.0 2.04)\")||$(C 1 \"$(ak 1.0 3.20)\")||$(C 2 \"$(ak 1.0 2.42)\")||$(C 3 \"$(ak \"$CO\" 3.20)\")||$(C 4 \"$(ak \"$CJ\" 3.04)\")\"\n"),
    ("  --lookdev-sec 360 --shots 1 --force-attack 0 \\\n",
     "  --lookdev-sec \"${LOOKDEV_SEC:-360}\" --shots 1 --force-attack 0 \\\n"),
])

fix("tools/look/c4h/c4h9/cam_top9.py", [
    ("   py -3 -X utf8 cam_top9.py <table のランの dir> <ジャマーのアームの倍率>\"\"\"",
     "   py -3 -X utf8 cam_top9.py <table のランの dir> <ジャマーのアームの倍率> [オペレーターのアームの倍率 = 1.0]\"\"\""),
    ("CJ = float(sys.argv[2])\n",
     "CJ = float(sys.argv[2])\nCO = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0\n"),
    ("    \"OP\": (0.63, 1.0, 1.26, 3.20, 1.0), ",
     "    \"OP\": (0.63, 1.0, 1.26, 3.20, CO), "),
])

fix("tools/look/c4h/c4h9/ride9_sheet.py", [
    ("\"OP\": \"OPERATOR ×1.00（変えていない）\"",
     "\"OP\": \"OPERATOR ×1.00・アーム ×%s\" % os.environ.get(\"RIDE9_CO\", \"1.00\")"),
])
print("ok p113")
