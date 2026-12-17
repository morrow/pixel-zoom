# Prototypes: where we left off (2026-12-16)

Work in progress, kept on the `wip/sound-lab` branch. Nothing here is part of the site: each file is a standalone page you open directly in a browser.

## Files

- **sweep-lab.html:** the current sound prototype, a ground-up rebuild of how the read head turns visible pixels into notes. Latest.
- **layers-playground.html:** the layers prototype: panel, solo/build up, inspector, explode (with zoom), parallax, tilt. Shipped in 1.7.0–1.8.0.
- **sound-sketch.html:** the earlier Ompan sound sketch (Music box read head, moods, drone, color hums). Its image is the placeholder `'IMG_DATA'`, swapped for a base64 PNG to run it. The gallery's experimental Sound (1.6.0) came from this.

## Sweep lab: what's settled

- **Pixel = note.** Every visible row has its own pitch, top = highest. The scale gets finer as more rows show: five-note scale up to 25 rows, semitones up to 60, fractions of a semitone beyond. Zooming in turns detail into harmony.
- **Read head:** one art column per step, looping across what's on screen. A row starts a note when it lights, holds while it stays lit, and stops when it goes dark. It restrikes when its pixels or color change.
- **Strum:** a column's new notes play top to bottom, then bottom to top on the next column, timed by row position. "Strum every pixel" re-strums the whole column.
- **Color = instrument, not pitch.** Hue snaps to one of 12 instruments, 30° apart. Saturation sets richness (gray = pure tone). Brightness sets loudness and sparkle. When rows merge into bands, a band blends its top three instruments by share.
- **Ambient voice set** (default): warm pad, music-box bell, shimmer, kalimba, breathy reed, glass harmonica, crystal bell, soft e-piano, flute pad, string pad, chime, choir. Quick soft starts (20–50 ms) keep notes distinct. "Instruments" is the earlier, more literal set.
- **Atmosphere:** undertone drone that steps with zoom (C2, C3, D3), hums for the two main hues, 2.6 s reverb louder than the dry sound, echo, stereo by head position.
- **Shimmer:** each note sends quiet octave-up and two-octave-up sines into a separate 4.5 s reverb, leaving a halo about 4 s long.
- **Debug view:** note names down the left, highlighted head column and strum marker, a "heard" roll, a log line, and Step to read one column at a time.

## Open problem: performance in dense, colorful areas

The multi-color zones (a color per row, random colors, smooth gradient) are still choppy and laggy on iPad. Every pixel changes color every column, so each step strikes about 48 notes.

Already done:
- one waveform per note for its whole-number overtones
- dense steps (more than 10 strikes) skip chorus, waver, bell overtones and shimmer, and share one filter and panner
- incremental roll drawing

That cut audio nodes by about 60% (4,136 to 1,646 in 3 s at 7 col/s), but it isn't enough on the iPad.

Ideas to try next:
1. **Cap strikes per step** (for example 12), chosen evenly across the column, with the strum spread over them. Or merge adjacent rows that play the same instrument into one note.
2. **Voice pool:** reuse a fixed set of long-running oscillators and just retune and re-envelope them, instead of creating nodes for every note. This is likely the biggest win.
3. **AudioWorklet synth:** render all notes in one worklet, with no per-note nodes at all.
4. **Restrike less in noisy areas:** only restrike on a color change if the instrument changes, not just the exact shade.
5. Test on the iPad itself. The desktop test browser held 60 fps, so the bottleneck is iPad audio, not drawing.

## Not done yet

- **Layers + sound:** the read head should play only the layers that are showing, perhaps one voice per layer.
- **The gallery's Sound feature** still runs the older 1.6.0 Music box. The fuller tall-line chords from the sketch never shipped, since PR #10 merged before them. Once the sweep lab feels right, port it to the gallery as an experimental feature, off by default.
