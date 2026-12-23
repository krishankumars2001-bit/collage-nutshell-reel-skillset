---
name: collage-nutshell-reel
description: Build a 7 to 12 second split-screen collage montage reel that packs a trip, wedding journey or event day into an "in a nutshell" recap, from the user's own clips and photos. Use when the user asks for a collage reel, nutshell reel, or a short recap reel from many clips or photos.
---

# Collage Nutshell Reel

## What this style is

- Recreate the "in a nutshell" collage montage format. Pack 15 to 25 shots into a 7 to 12 second vertical reel using split-screen collage layouts and fast cuts on the beat.

- Base the structure on the reference analysis in [references/style-analysis.md](references/style-analysis.md). Copy the format and pacing only. Never reuse another creator's footage, audio, caption or on-screen text.

- Use this skill for trip recaps, wedding journeys, event days and city visits where the user has many short clips or photos and wants one short, rewatchable reel instead of a long vlog.

## Collect the inputs

- Ask for the clips and photos first, plus the story facts that decide the order. For a wedding journey that means where the user travelled from and to, how they went, who was with them and which moment was the best.

- Ask for 15 to 25 shots. Mix video clips and photos freely. Warn that fewer than 10 shots makes the collage feel empty and more than 30 makes it unreadable.

- Sort the shots into story order before editing. Name files with number prefixes such as 01_packing, 02_airport and 03_arrival so the edit script keeps that order.

- Pick the opening shot for a face or the single best moment. Pick the closing shot for the group photo, the couple or the happiest frame. Both get full-screen bookends.

## Build the reel

- Run the helper script at scripts/make_collage_reel.py (in this skill's folder) with the input folder, the output path and a short title.

- Keep the default pacing unless the user asks otherwise. Bookends run about 1.1 seconds and collage segments about 0.9 seconds, which lands a 16 shot reel near 7 seconds.

- Let the script cycle the layouts in the order 2-up, 4-grid, 3-up, 4-grid. The layout change on every cut is what makes the format feel energetic.

- Keep photo motion and segment transitions on. A slow push-in on photos plus short slide or fade transitions stops the reel feeling like a static slideshow, which is the most common reason a draft looks average.

- Pad a small media set to 15 or more shots before editing. Split longer clips into two moments and add tight detail crops, such as henna, outfit or decor close-ups, instead of holding fewer shots for longer.

- Add the title as on-screen text on the opening shot, in the form "[Place or event] in a nutshell". Keep it under six words so it reads before the first cut.

- Lay audio under the reel only when the user supplies a track they may use. Otherwise render the silent track and tell the user to add trending audio inside Instagram, which also helps discovery.

- Follow [references/wedding-journey-preset.md](references/wedding-journey-preset.md) when the reel is about travelling to a wedding. It gives the shot order, text lines and caption formula for that case.

## Check the draft before presenting it

- Extract frames at one frame per second and inspect them. Confirm every collage cell is filled, no face is cut in half by a cell border and the title is readable.

- Confirm the output is 1080 by 1920, H.264 with an AAC track, and the duration matches the plan.

- Watch for shots that repeat the same scene in neighbouring cells. Swap in a different angle or move one shot later in the order.

- Present the draft with the exact caption, hashtags and cover frame choice, and get the user's approval before posting or scheduling anything.

- Label generated or AI-edited clips as AI-generated on Instagram when any shot was generated rather than filmed.

## Caption and posting

- Write the caption in the user's own voice with one personal line first. Use the templates in [examples/caption-and-shotlist.md](examples/caption-and-shotlist.md) as starting points, not as copy to paste unchanged.

- Keep hashtags to 5 to 8 and mix place, event and format tags. Tag the people in the reel only with their handles confirmed.

- Suggest a cover frame from the opening shot or the brightest collage segment. The grid thumbnail decides many taps.

## Available connectors

- [Instagram](/opt/hatch/connectors/instagram/CONNECTOR.md) for reading reference reels, checking the target account and publishing or scheduling the approved reel.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Switch to a full-screen story edit when the shots are mostly faces, such as wedding guests. Collage cells make faces small and busy and lose the emotion, however many shots are packed in. One full-screen shot at a time with short chapter text, such as "Haldi", "Jaggo night" and "The shaadi", reads far better for people-led stories.

- Cut on the music beat. Measure the track tempo, cut every two beats and hold opening, ceremony and ending shots for four beats. Music from the user's own event clips works as an original-audio bed; a commercial trending song can only be attached inside the Instagram app, so render a silent cut for that route.

- Stretch to 12 to 15 seconds with slower segments when the story needs emotion, such as a surprise arrival or a speech moment. Keep the collage for the journey and give the emotional beat a full-screen segment.

- Open on the payoff moment and then rewind into the collage when the trip has a clear climax. The first two seconds decide whether viewers stay.

- Rebuild with fewer, larger cells when the source clips are low resolution. A 2-up layout hides soft footage better than a 4-grid.
