# AI / technique disclosure — One More Tomorrow

For the Runway AI Festival 2027 Film track entry form. This statement is
deliberately exact; nothing below is overstated.

- **Story & script:** developed with AI assistance (large language model),
  then structured, timed and edited by the entrant's pipeline. The story,
  characters (Mei, Jun, Saltmere) and all subtitle lines are original to
  this entry; no existing work was adapted.
- **Images / video:** every frame is **procedurally generated locally** by
  original Python code (`src/build_film.py`, Pillow + numpy): flat-silhouette
  2D animation drawn shape-by-shape (umbrellas, figures, rain, sea, town),
  rendered at 1920×1080 / 24 fps and encoded with ffmpeg (H.264).
  **Runway Gen was NOT used. No hosted generative-video or image model was
  used. No stock footage, stock images, or copyrighted assets of any kind
  appear in the film.**
- **Sound:** 100% synthesized locally in the same script (numpy): rain/sea
  noise beds, piano-like tones, chord pads, shop bell, flood bell, thunder,
  droplet chimes and dawn chirps. No samples, no library music, no voice
  actors (the film is silent with burned-in English subtitles by design).
- **Tools:** Python, Pillow, numpy, ffmpeg — all free/open-source. No paid
  APIs or paid tools were used.
- **Human contribution:** concept selection, narrative structure, visual
  design system (palette, silhouette language, recurring umbrella motif),
  timing, subtitle writing/editing, sound design parameters, quality review
  of rendered frames, and final approval.

If the festival's form asks which AI tools were used, the honest answer is:
"AI-assisted writing; visuals and sound procedurally generated with original
local code; no generative-video model used."
