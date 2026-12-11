XGEAR_HUD_chibi_v6 (2026-12-12) - same as v5, but the ASSAULT and JAMMER pictures are swapped back to the right roles.
Ric 2026-12-12 00:34: "the jammer and assault chibi icons are swapped."  (The director had mapped them wrong in v1-v5.)
  jammer  = the blue-violet spiky mech (faces left, nose to the lower left)
  assault = the magenta-silver mech with the blue crystal core (mirrored, faces right, nose to the lower right)
  defender / support / operator = unchanged from v5.
Everything else is as v5: two layers per role, 384 x 384, XGEAR_HUD_chibi_<role>_base.png (whole mech + dark diamond background) and _front.png (nose half).
Draw order: base -> team-colour diamond frame line -> front. Diamond = the centred 256 (corners (192,64) (320,192) (192,320) (64,192)); diamond size = canvas x 2/3.
