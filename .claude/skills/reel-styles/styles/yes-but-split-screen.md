# Yes, but split screen

Status: candidate
Trend state: from October 2026, may be fading (first recorded 2026-12-25)

## What it looks like
The source describes the layout only: two stacked halves, "YES" above and "BUT"
below. The timings are our adaptation for a Reel.

- 0 to 1 s: the top half shows something appealing, labelled "YES". The bottom
  half is dark or blurred, with "BUT" already showing.
- 1 to 3 s: the bottom half cuts in and shows the catch.
- 3 to 12 s: two or three more pairs, about 3 s each, hard cuts, labels fixed.
- Last 1 to 2 s: one full-screen shot with the fix or the punchline.

Why people watch (our reading): the waiting "BUT" makes them stay for the
catch, and each pair is a small joke they recognise.

## Needs
- Shots: 3 or 4 pairs plus 1 closing shot. Clips or photos both work. Keep the
  subject central, because each half is almost square (1080 x 960).
- Length: 10 to 14 s (our estimate).
- Text: "YES" and "BUT", plus up to four words per half if the picture does not
  explain itself.
- Audio: not tied to a sound in the source. None verified.

## How to edit
ffmpeg should do it from ordinary clips (not yet tested): crop each to
1080 x 960, stack with vstack, drawtext labels near the join, concat the pairs.
Blur or darken the lower half for the first second. No special filming, cut-out
or in-app effect.

## Evidence
Confidence: low to medium. One dated source, outside the 14-day window; only
search summaries were read.
- SocialBee trend log, entry dated 7 Oct 2026: split screen showing the appeal
  of something above and its downside below; suggests brands compare customers,
  products or aesthetics. https://socialbee.com/blog/instagram-trends/
  (also returned as https://socialbee.com/blog/latest-instagram-trends/)
- PostNitro, undated, says format-led trends in general last 3 to 4 weeks, so
  this one may be past its peak: https://postnitro.ai/blog/post/instagram-trends

Stale after: as a trend, possibly already. The comparison itself is evergreen.
