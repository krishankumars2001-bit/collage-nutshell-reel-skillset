# Photo inside a photo zoom

Status: ready (`zoom`)
Trend state: rising, seasonal (first recorded 2026-12-24)

Also known as: "2026 in pictures", zoom-out photo reel.

## What it looks like
- 0 to 1 s: one photo fills the screen.
- Then, on each beat, the camera pulls back and that photo turns out to be
  sitting inside the next one: on a phone screen, window, frame or poster.
- Repeats through 8 to 12 photos as one unbroken move.
- Ends on the photo it started with, so it loops.

Why people watch: each pull-back is a small surprise, and the loop hides the end.

## Needs
- Shots: 8 to 12 sharp photos, no video. Each needs a calm area where the
  previous photo can sit (screen, window, frame, sign, blank wall).
- Length: 8 to 14 s, about 1 s per photo (our estimate).
- Text: one short title on the first photo only.
- Audio: a steady beat. No specific track verified.

## How to edit
No special filming, cut-out or in-app effect. Mark a 9:16 slot in each photo,
place the previous photo there, and render one continuous scale move.
The renderer draws the frames in Python and encodes with
ffmpeg, since ffmpeg's own zoom filter can judder on long moves. Slots at an
angle need a perspective warp, so prefer flat, front-on ones. Use exponential
scaling so the speed looks constant.

## Evidence
Confidence: medium. Two recent sources; only search summaries were read.
- New Engen, updated 18 Dec 2026, calls it the trick behind a wave of
  year-in-review Reels and suggests 8 to 12 photos: https://newengen.com/insights/instagram-trends/
- ReelKit guide, about 10 Dec 2026, advises posting from late December to the
  first week of January: https://reelkitapp.com/guides/2026-in-pictures-zoom-out-trend

Stale after: about 7 January as a year recap. The edit itself can be reused.
