XGEAR_HUD_chibi_v1 (2026-12-11) - chibi (super-deformed) mech portraits for the HUD role icons. docs/94 section 2.14 (end).
Files: XGEAR_HUD_chibi_assault.png / _defender / _support / _operator / _jammer
- 256 x 256, RGBA. Already cut to a diamond (corners at the middle of each side). Outside the diamond = fully transparent. Inside = the mech on the sheet's dark navy (#03040f), not transparent.
- One file per role. No team colour in the picture: the team is shown by the diamond frame the game draws around it (own team / enemy team colour).
- Scale = the mech's longer side is 1.25 x the icon width (Ric 2026-12-11: "the mech may be cut off, enlarge it more"). Wing tips are cut by the diamond on purpose.
- Where to show (Ric 2026-12-11): ally list, own player panel, kill log, the name plates above allies. Keep the v5 diamond role marks for: enemy head marks, the mark on the respawn ring.
- The frame line should sit on (or just outside) the diamond edge of the picture. Small sizes: the check image shows 44 px and 32 px on a bright pink floor.
- Made with ChatGPT image generation from Ric's own mech pictures (chat "Hover Mech HUD Redesign"). ref/XGEAR_HUD_chibi_sheet_src.png = the sheet. ref/chibi_cut.py = the cut (isolate each mech, scale 1.25, diamond mask).
