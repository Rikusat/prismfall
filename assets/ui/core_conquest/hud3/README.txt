XGEAR_HUD3_parts_v1 (2026-12-11) - parts for the full HUD renewal (docs/94 section 2.14)
Made from the parts sheet generated with ChatGPT (chat "Hover Mech HUD Redesign", Ric approved the direction).
Goal screens: concept/ref/CORE_CONQUEST/XGEAR_HUD3_goal_match_20261211.png and XGEAR_HUD3_goal_respawn_20261211.png.

parts/  (29, transparent PNG, cut from the sheet: alpha recovered against the sheet background #00020f, so lines and glows are additive-looking light; 12 px margin)
  Top centre (score area - replaces the current "pop" frames):
    score_plate            empty plate: blue left wing / clock middle / red right wing. Own team stays LEFT (docs/100 7.1); the game recolours or mirrors when own team is red.
    coremark_blue / _red / _neutral   small diamond core-status marks (actual team colours; neutral = nobody holds it)
    capture_bar            track with SAMPLE blue and red fills baked in. Use the frame look; draw the real fills in the game.
  Left:
    ally_row               one ally row (empty diamond socket on the left for the role mark)
    killlog_row            kill-log row background (two hairlines)
    destroyed_glyph        small white burst used between the two names of a kill-log row
  Bottom left (player panel: HP and shield only - the turbo bar is removed):
    player_panel           panel frame with the large empty diamond socket for the own role mark
    bar_track              empty bar track
    bar_hp / bar_shield    SAMPLES with fills baked in (green HP, cyan shield). Draw the real fills in the game over bar_track.
  Top right (Redeem - fixed position; used when the Redeem system is built):
    currency_plate, hsh_coin, item_slot, item_slot_selected,
    item_icon_shield_plus / item_icon_shield / item_icon_clock  (placeholder icons: the item list is not decided yet - DESIGN_redeem 10),
    relic_icon (amber)
  Above the skill row (Redeem cart and Gather):
    cart_strip, cart_icon, keycap, keycap_selected, gather_strip (gather_strip has a SAMPLE progress fill baked in)
  Respawn wait (centre):
    respawn_ring_track     dim full ring (the unfilled part)
    respawn_ring_blue / _red   full neon ring in the own team colour; show the progress with a radial wipe (clockwise from the top)
    respawn_socket         empty diamond for the top of the ring (own role mark goes inside)
backs/  (11) dark glass backings for the closed frames: same size and position as the part, colour #05060e, full alpha.
  Draw the backing UNDER the part at about 60 % opacity (the game sets it) so the frames stay readable on bright floors and crystals.
ref/  the source sheet, a check image (each part over a bright and a dark game scene, backings at 62 %), the cut script.

Notes
- No text is baked in. All text is drawn by the game in Chakra Petch (XGEAR_HUD_font_candidates_v1.zip / ChakraPetch).
- Resolution = the sheet's own (about 1/1 at a 1600-1900 px wide screen). Scaling up past about 1.5x will soften the lines.
- Stretchable frames (rows, strips, plates, panel) need 9-slice margins that keep the cut corners; the game decides the margins.
- Crosshairs and role diamond marks are NOT in this pack: use XGEAR_HUD_match_parts_v5.zip.
