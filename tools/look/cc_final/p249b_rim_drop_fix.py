import io
def edit(p, pairs):
    raw=open(p,"rb").read(); crlf=b"\r\n" in raw; s=raw.decode("utf-8").replace("\r\n","\n")
    for a,b in pairs:
        assert s.count(a)==1,(p,a[:60],s.count(a)); s=s.replace(a,b)
    open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode("utf-8"))
edit("tools/c2n/kit/cc_slots.py",[
 ("                bury = zb + max(hs) * sz - ruin[\"z\"]\n                if bury > 3.5:\n                    continue\n                score = (width, bury)\n",
  "                bury = zb + max(hs) * sz - ruin[\"z\"]\n                if bury > 3.5:\n                    continue\n                peak = zb + g[\"hmax\"] * sz - ruin[\"z\"]      # p249b: the rock's highest point above the ruin base (keep the base low and narrow)\n                score = (peak + 0.25 * width, bury)\n"),
 ("\"sx\": s, \"sy\": s, \"sz\": sz, \"role\": \"ruin_base\"}, 0.3, bury, width)\n        if best is not None:\n            break\n",
  "\"sx\": s, \"sy\": s, \"sz\": sz, \"role\": \"ruin_base\", \"peak\": peak}, 0.3, bury, width)\n"),
 ("    for width in (14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 27.0, 30.0, 34.0, 38.0):\n", "    for width in (14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 27.0, 30.0):\n"),
 ("\"top\": ruin_o[\"z\"] + rb_[2], \"v\"", "\"top\": ruin_o[\"z\"] + rb_[0][\"peak\"], \"v\""),
])
edit("tools/c2n/kit/cc_stage2.py",[
 ("        if rc.get(\"kind\") not in ROCK_KINDS or float(rc[\"z\"]) < ROCK_MIN_Z:\n",
  "        # p249: rim clusters are lowered by the design's rim_drop together with their cliffs -> judge them at their original height (keep the rocks around their roots)\n        z_judge = float(rc[\"z\"]) + (float((getattr(B, \"rim_meta\", None) or {}).get(\"rim_drop\", 0.0)) if rc.get(\"kind\") == \"rim\" else 0.0)\n        if rc.get(\"kind\") not in ROCK_KINDS or z_judge < ROCK_MIN_Z:\n"),
])
print("ok")
