---
name: reel-styles
description: A growing library of trending reel editing styles beyond the collage (month montage, labelled mini vlog, then-and-now match cut, photo-in-photo zoom, camcorder tape, speed ramp), with one renderer that builds them from ordinary clips and photos. Use when making a reel that should not look like the last one, or when choosing a style for given footage.
---

# Reel styles

Each file in `styles/` describes one style. `Status: ready` means the
renderer below can make it. `Status: candidate` means it is researched but
not buildable yet.

## Choose

Read the cards, `workspace/post-log.md` and the raw material. Do not use the
style of the last two posted reels. Let the footage decide:

| Footage | Card | `style` |
|---|---|---|
| A year or season of mixed photos and clips | `quiet-hook-month-montage` | `montage` |
| Detail clips with a joke or story | `labelled-mini-vlog` | `vlog` |
| An old photo and a matching new shot | `then-and-now-match-cut` | `thennow` |
| 8 to 12 sharp photos | `photo-inside-photo-zoom` | `zoom` |
| Candid clips with good real sound | `camcorder-home-video` | `camcorder` |
| Dancing, jumping, confetti | `velocity-dance-edit` | `velocity` |
| The user talking, teaching or narrating | `talking-creator` | use the `talking-creator-reel` skill |

Candidates, not buildable yet: `wrong-sound-object-gag`, `stop-motion-making-of`, `window-to-my-world`, `three-panel-recap`,
`zoom-out-place-reveal`, `yes-but-split-screen`,
`tiny-text-zoom`, `word-by-word-beat-montage`, `typed-command-match-cut`,
`freeze-frame-question`, `one-take-walkthrough`, `live-word-ladder`,
`cartoon-intro-to-real`, `ins-and-outs-list`, `confetti-pop-on-beat`,
`cropped-photo-reveal`, `bad-day-walk`, `percentage-loading`.

## Build

Write a plan and run
`python3 scripts/make_styled_reel.py plan.json --output reel.mp4`.
File paths are relative to the plan.

```json
{"style": "vlog",
 "shots": [
   {"file": "clips/01.mp4", "start": 2.0, "seconds": 1.6, "text": "Setting: Manali, 6 am"},
   {"file": "clips/02.jpg", "text": "Fuel: chai"}
 ]}
```

- Every style: `file`; optional top-level `audio` (only with permission to
  use the track) and `audio_volume`.
- `montage`, `vlog`, `thennow`, `camcorder`: `start`, `seconds`, `text`
  (`\n` breaks a line), `sound: true` to keep the clip's own sound. Camcorder
  keeps it by default, takes video only, and shows the middle of a vertical
  clip in a 4:3 frame, so check that heads are inside it. Use the real date.
- `zoom`: photos only, innermost first. Each needs `"slot": [left, top,
  width]` as fractions of the photo after its centre is cropped to 9:16: the
  calm, front-on area where the previous photo sits. Top-level `title`,
  `seconds_per_photo`, `hold`, and `loop` (default true; the first photo then
  needs a slot too).
- `velocity`: video only. `hit` is the second in the clip where slow motion
  begins; optional `before`, `after`, `slow_seconds`, `speed`. Film at 60 fps:
  30 fps clips show ghosting in the slow part.

Text is placed clear of Instagram's buttons, but can still cover a face.
Check frames and shorten, move or drop it.

## Add a style

When a candidate is worth making, add it to the script as a new `style`,
render a test, look at the frames, then set the card to `ready` and add a
table row. If it needs special filming or an effect in the Instagram app, say
so on the card and leave it a candidate.
