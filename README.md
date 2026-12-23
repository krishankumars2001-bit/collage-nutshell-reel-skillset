# Collage Nutshell Reel

A reusable skill for building short "in a nutshell" collage montage
reels: 15 to 25 shots packed into 7 to 12 seconds of split-screen
layouts (2-up, 3-up, 4-grid) with fast beat cuts, a full-screen opening
bookend and a full-screen ending.

Built from a reference reel the account owner liked. The skill copies
the format and pacing only. All footage, audio and captions are the
owner's own.

## Contents

- `SKILL.md` — the method an AI assistant follows to plan, build, check
  and present the reel.
- `skill.yaml` — skill metadata.
- `scripts/make_collage_reel.py` — renders the reel from a folder of
  clips and photos using ffmpeg.
- `references/style-analysis.md` — what the reference format does and
  what to change for a personal account.
- `references/wedding-journey-preset.md` — shot order, text lines and
  facts to confirm for a travelling-to-a-wedding reel.
- `examples/caption-and-shotlist.md` — caption templates and the
  checklist to send whoever is supplying clips.

## Quick start

Name clips in story order, then run:

```sh
python3 scripts/make_collage_reel.py \
  --input-dir ./clips \
  --output reel.mp4 \
  --title "Shaadi in a nutshell"
```

Output is 1080x1920 H.264 with an AAC track. Without `--audio` the
track is silent, so add trending audio inside Instagram before posting.

Requires Python 3 and ffmpeg.
