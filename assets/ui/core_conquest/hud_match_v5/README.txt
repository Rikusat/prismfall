XGEAR_HUD_match_parts_v5 (2026-12-11)
parts/
- crosshair 10 = NEW design (Ric: "make the target easier to see"). 256 x 256, transparent, the aim point is the exact canvas centre (128,128).
  Rules: open centre (nothing crosses the aim point except a 4 px dot on assault / defender / operator; support and jammer have no dot),
  dark edge around every line so it reads on bright pink floors and crystals, tight glow, deep team colour body + thin bright core.
  Role motifs kept: assault = long ticks + diagonal arcs / defender = heavy spread arcs + short ticks / support = broken plus + ring + outer spikes /
  jammer = 4 inward triangles + the radial lines from their bases only (Ric 2026-12-10) / operator = side brackets + top marker + ranging ladder below the centre + bottom scale.
  Suggested on-screen size: about 0.35 of the canvas (about 90 px on a 1600 px wide screen). The outer elements then sit a little wider than the old ones. Final size by Ric's eye.
- enemymark 10 + hpbar 2 = the v4 recolour (approved by Ric 2026-12-11 03:48). Same as v4.
- Colours = v4 rule (score-plate red-black / blue-black): blue body hue 213 / core 207, red body hue 351 / core 348.
ref/
- hud3_crosshair_v5_sheet_20261211.png = the 10 new crosshairs on dark.
- hud3_crosshair_v5_ingame_compare_20261211.jpg = old (v4 colours) vs NEW on game backgrounds at on-screen size (x2 nearest). In the "enemy (bright)" tiles the old crosshair is baked into the screenshot.
- crosshair_draw.py = the script that draws the crosshairs (cairo), for redraws at another size.
v2 crosshairs are not used. v3 / v4 are replaced by v5.
