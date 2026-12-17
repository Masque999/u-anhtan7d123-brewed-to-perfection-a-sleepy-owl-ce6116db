# Brewed to Perfection: A Sleepy Owl Barista's First Latte Art

A tiny, sleepy owl barista in a teal cafe apron and droopy nightcap, one eye
half-shut and feathers ruffled, carefully pours steamed milk from a steel
pitcher into an oversized ceramic mug — revealing a hilariously crooked
heart, one lobe fat and proud, the other shrivelled, tilted, with a dribble
escaping toward the rim.

`main.py` is a pure-stdlib deterministic raster illustration: it draws the
scene at 2x supersampling with scanline span fills (ellipses, polygons,
capsule strokes, beziers, a parametric lopsided heart and a tiny bitmap
font), downsamples, and encodes a 1024x1024 PNG by hand. It writes
`entry.png` to `MAKEFUN_OUTPUT_DIR` (default `/output`), reads it back and
verifies it. Two runs are byte-identical.

Run it:

```sh
python3 -P -s main.py
```
