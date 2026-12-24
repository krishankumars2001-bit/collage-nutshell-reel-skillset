# Velocity dance edit

Status: ready (`velocity`)
Trend state: evergreen, no December evidence (first recorded 2026-12-24)

## What it looks like
- 0 to 1 s: fast movement towards the camera, already under way.
- On the beat drop: the same movement falls into slow motion for under 2 s,
  with a small zoom punch or a single flash frame.
- Snaps back to full speed. Repeat for one to three best moments; plain beat
  cuts between them.

Why people watch: the slow-down lands exactly where the ear expects it.

## Needs
- Shots: 2 to 4 clips of real movement: dance steps, a spin, a jump, confetti.
- Length: 8 to 12 s (our estimate).
- Text: none, or one line in the opening second.
- Audio: essential. The cut is built around one track's drop, so choose the
  track first and line it up again when adding it in the app.

## How to edit
ffmpeg: split at the hits, change speed per piece with setpts, then rejoin.
Clips shot at 60 fps or more slow down cleanly; 30 fps needs minterpolate,
which can smear around arms and fast hands. Not suitable for photos.
Avoid repeated flashes, which can harm photosensitive viewers.

## Evidence
Confidence: low as a current trend. Sources are tool and template vendors, and
only search summaries were read.
- Vidova, undated: https://vidova.ai/blog/how-to-make-a-velocity-edit
- CapCut, undated, lists velocity edits among popular 2026 styles: https://www.capcut.com/help/capcut-transitions

Stale after: no hard stop.
