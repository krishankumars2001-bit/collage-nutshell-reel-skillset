---
name: talking-creator-reel
description: Build a 15 to 40 second voice-led creator reel - shots cut to the speaker's words, one big caption word at a time, yellow key words, floating photo cards, a camera viewfinder look, crash zooms and optional AI camera moves (orbit, super zoom) made from two photos. Use when the user talks to camera, records a voiceover, teaches or explains something, wants tips or tutorial content, or asks for word-by-word captions or AI camera movement.
---

# Talking creator reel

The voice drives everything: write it first, cut to it, caption every word.
See [references/style-analysis.md](references/style-analysis.md) for the reel
this is based on. Copy the format only, never that creator's words, face,
prompts or footage.

## 1. Script (40 to 110 words)

1. **Hook, under 1.5 s:** "If you [viewer's situation]..."
2. **Problem, then promise:** "...you're stuck with [pain]. But we can change that."
3. **Two or three steps**, each: name it, show the ingredients, show the result.
4. **Call to action:** one word to comment. Only promise what the user will
   really send, and agree with them who sends it.

Use the user's real experience, in their language. They record it on a phone,
in a quiet room, at a natural pace; a voiceover with no face also works. Never
clone or synthesise the user's voice unless they ask for it.

## 2. Material to ask for

- The voice recording, or the talking-to-camera video.
- One shot for every 1.5 to 2.5 seconds of speech: about 8 for 15 seconds, 18
  for 38 seconds. A shot can return later.
- For each AI move, two photos of the same person, clothes, light and place:
  one wide or medium, one close.

## 3. AI camera moves (optional)

The start photo becomes the end photo in one continuous move.

- Use a model that takes a first and a last frame, vertical, 5 seconds: for
  example Higgsfield `generate_video` (`auto`, mode `omni_reference`, roles
  `start_image` and `end_image`, 9:16, sound off), or Kling `image_to_video` with
  `first_image` and `tail_image`. Check the live model list first.
- **It costs credits. Get the price, tell the user, and wait for a yes** for
  that number of clips. Generate one at a time and check it before the next.
- Starting prompts, to rewrite for the actual photos:
  - *Orbit:* "One continuous shot. The camera travels in a smooth curve around
    the person while moving closer, ending over the shoulder on what they are
    holding. The person stays still and natural. Steady speed, no cuts, same
    light and clothes throughout."
  - *Super zoom:* "One continuous shot. The camera rushes straight forward
    from the wide view and settles gently on the close view as the person looks
    up. Motion blur at the edges while moving fast, no cuts."
- Look at frames for changed faces, extra fingers and warped text. Reject bad
  ones. Tell the user to turn on Instagram's AI label.
- **Free alternative:** `"move": "superzoom"` below does a crash zoom inside
  one sharp photo. There is no free orbit; a slow walk around the subject on a
  phone does the same job.

`reel-maker` cannot generate clips. It returns the photos and prompts it
needs, and the main session prices, asks and generates.

## 4. Word times

`python3 scripts/word_times.py voice.mp4 --output words.json --script script.txt`

It needs `pip install sherpa-onnx numpy` and downloads its model once. English
is recognised. For Hindi or Hinglish add `--no-recognise`: timing is then
estimated, so check it and correct `at` values in `words.json` by hand.

## 5. Build

`python3 scripts/make_talking_reel.py plan.json --output reel.mp4`

```json
{"voice": "voice.mp4", "words": "words.json",
 "highlight": ["trip", "zoom", "travel"],
 "shots": [
  {"at": 0,    "file": "voice.mp4", "caption": "stack", "side": "left"},
  {"at": 1.75, "file": "wide.jpg"},
  {"at": 4.5,  "file": "wide.jpg", "move": "superzoom", "focus": [0.5, 0.4]},
  {"at": 8.3,  "file": "orbit.mp4", "flash": true},
  {"at": 9.5,  "look": "pair", "file": "wide.jpg", "file2": "close.jpg"},
  {"at": 12,   "look": "rec", "file": "clip.mp4", "start": 2, "caption": "low"},
  {"at": 13,   "look": "card", "file": "screen.mp4", "caption": "mono"}]}
```

- `at`: when the shot begins in the reel. Set it to the time of the word that
  names what is shown, from `words.json`. Each shot runs until the next.
- `look`: `full`, `card` (floating on black), `pair` (slides from `file` to
  `file2`), `rec` (viewfinder).
- `caption`: `stack` (words pile up; hook only), `middle`, `low`, `mono`
  (small, for screen recordings), `none`. `y` moves a middle or low caption.
- `move` for photos: `push`, `superzoom`, `still`; `focus` is where it heads,
  as fractions from the left and top.
- `start`: where a clip begins. The voice video stays in lip sync by itself.
- `flash`: a warm flash into the shot. At most two in a reel.
- Optional: `music` (only a track the user may use), `music_volume`,
  `seconds` to run on after the voice ends.

Highlight one word per sentence at most, and always the comment word.

## 6. Check

View frames at two per second. Move captions off faces with `y`, `side` or
`low`. Check spelling of names, that each word matches the voice, that lips
match, and that no shot stays longer than about 3 seconds.
