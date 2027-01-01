# CarePal New Year 2027 poster, with device (v2)

Kadro: Care Pal/New Year Poster 2027.kdro, page "v2 with device" (page v1 left untouched). 1080x1350, exported at 2x.

**Design read:** same concept as v1 (the overnight breathing line, a firework going up at midnight), now with the CarePal device standing in the scene, and with the AI tells from v1 taken out (taste-skill).

**How the device belongs in the dark scene** (`relight.py`, run on `design/reference/carepal-device-cutout.png`):
- Night grade: the white studio shot is remapped into the poster's greens, darker at the base and on the left.
- Rim light from the firework on its upper-right edges, warm low and mint high.
- The light bar is redrawn in CarePal's spectrum (#FF7A4D > #FFC23D > #7ED68A > #2BC3AE > #3BB5E6) and glows, with colour spilling onto the lid.
- The daytime phone UI on the screen is replaced with a night screen: 00:00, Fri 1 January, the breathing trace ending in the coral midnight dot, "15 breaths a minute". The screen casts a little light on the chin below it.
- Contact shadow and a faint reflection on a floor plane.
- The chart's breathing line starts at the device and sits at exactly the same height as the trace on its screen.

**AI tells removed from v1:** the mono "instrument" labels, the coral square used as a full stop, the dotted radar rings, the perfectly even radial burst (now uneven arcs that droop like a real firework), and the clever parallel copy ("The city counted down... CarePal counted breaths..."). The copy is now a plain greeting.

**Palette:** unchanged from v1, all from CarePal's files (night green #093830, white, mint #2BC3AE, coral #FF7A4D, light-bar spectrum, greys #A9C8C1 / #6F9C94).
**Type:** Nimbus Sans only.
**Sample values:** 15 breaths a minute is the CarePal site's sample value, not patient data.

Files: `burst.py` draws the firework layer (`burst.png`), `relight.py` makes `device-night.png`.
