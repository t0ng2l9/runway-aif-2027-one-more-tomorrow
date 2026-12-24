# Shot list — One More Tomorrow (1920×1080, 24 fps, 4:00)

All shots are procedural 2D animation generated frame-by-frame in
`src/build_film.py` (Pillow/numpy). Camera language is simulated with
parallax drift, panel rises, push-ins via scale, and dip-to-black cuts.

| # | Time | Shot | Visual / motion | Sound |
|---|------|------|-----------------|-------|
| 1 | 0:00–0:16 | Wide, street dawn | Title card over rainy Saltmere; Mei crosses with red umbrella; Jun with amber umbrella; wet cobble glints | Rain bed, sparse piano, Am pad |
| 2 | 0:16–0:40 | Interior wide | Umbrella wall, lamp, window rain, ticking clock; Mei stitches red canopy, gold thread trails needle | Needle ticks, rain, melody |
| 3 | 0:40–1:04 | Three panels | Wedding / school / fishing-boat vignettes rise in sequence, rain inside each panel | Chord change per panel |
| 4 | 1:04–1:32 | Interior two-shot | Jun enters; transparent umbrella with upward droplets; tear glints | Shop bell, rising droplet chimes |
| 5 | 1:32–1:58 | Extreme close-up canopy | Reflected flooded town inside clear umbrella, water line rises, rooftop figures; needle hovers then withdraws | Chimes thin out, low sea swell |
| 6 | 1:58–2:22 | Bell tower wide | Bell swings, sound rings, Mei on rope, neighbours look up, gulls flee | Flood bell tolls ×4 |
| 7 | 2:22–2:48 | Hill path wide | Procession of 16+ umbrellas climbs; Mei last with elder; Jun carries red umbrella | Rain heavier, melody doubles |
| 8 | 2:48–3:16 | Flooded street wide | Surge rises over shop street, debris drifts, evacuee canopy on hill top-right | Thunder, sea noise, surge |
| 9 | 3:16–3:40 | Hill dawn | Crowd under umbrellas; droplets turn downward; gold stitches appear one by one | Rain eases, major lift, dawn chirps |
| 10 | 3:40–4:00 | Street, puddle | Shop reopened, sky reflected in puddle, ripples, Mei + Jun, title/credit, fade | Resolution chord, rain almost gone |

Subtitle cues (27) are timed in `src/cues.json` and burned in; no cue
overlaps another and every cue is ≥6.5 s (validated in `tests/validate.py`).
