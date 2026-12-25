#!/usr/bin/env python3
"""Voice-led creator reel: shots cut to speech, one caption word at a time.

    python3 make_talking_reel.py plan.json --output reel.mp4

The plan format is documented in ../SKILL.md. Needs ffmpeg and Pillow.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
WHITE, YELLOW, BACK = (255, 255, 255, 255), (255, 226, 0, 255), (11, 9, 13)
SANS = ["/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf",
        "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
MONO = ["/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/System/Library/Fonts/Menlo.ttc"]
INDIC = ["/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
         "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
         "/System/Library/Fonts/Kohinoor.ttc"]
LOOKS = ("full", "card", "pair", "rec")
CAPTIONS = ("stack", "middle", "low", "mono", "none")
ENC = ["-r", str(FPS), "-c:v", "libx264", "-crf", "17", "-preset", "veryfast",
       "-pix_fmt", "yuv420p"]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"ffmpeg failed:\n{p.stderr[-2000:]}")


def probe(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                        "-of", "json", str(path)], capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"cannot read {path}")
    d = json.loads(p.stdout)
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), {})
    return float(d["format"]["duration"]), v.get("color_transfer")


def font(word, paths, size):
    if any(ord(c) > 0x24F and c.isalpha() for c in word):
        paths = INDIC
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def tight(word, size, fill, paths=SANS, tracking=-0.045):
    """One word, letters set close together, trimmed to its ink."""
    f = font(word, paths, size)
    img = Image.new("RGBA", (size * (len(word) + 3), size * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if word.isascii():
        x = size
        for c in word:
            d.text((x, size * 2), c, font=f, fill=fill, anchor="ls")
            x += d.textlength(c, font=f) + size * tracking
    else:  # joined scripts must be shaped as whole words
        d.text((size, size * 2), word, font=f, fill=fill, anchor="ls")
    l, _, r, _ = img.getbbox() or (0, 0, 1, 1)
    img = img.crop((l, 0, r, img.height))
    if img.width > 940:
        k = 940 / img.width
        img = img.resize((940, round(img.height * k)), Image.Resampling.LANCZOS)
    return img


def shadowed(canvas, word, x, baseline):
    """Baseline sits at two thirds of the word image."""
    y = round(baseline - word.height * 2 / 3)
    dark = Image.new("RGBA", word.size, (0, 0, 0, 0))
    dark.putalpha(word.getchannel("A").point(lambda v: v * 90 // 255))
    canvas.alpha_composite(dark, (max(0, round(x) + 3), max(0, y + 5)))
    canvas.alpha_composite(word, (max(0, round(x)), max(0, y)))


def clean(word):
    return re.sub(r"^[^\w@#₹$]+|[^\w%]+$", "", word)


def frame_png(look, path):
    """Drawn over the video: card surround or camera viewfinder."""
    big = 2
    img = Image.new("RGBA", (W * big, H * big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if look == "rec":
        l, t, r, b, n, w = (v * big for v in (120, 240, 960, 1500, 210, 4))
        for x, y, sx, sy in ((l, t, 1, 1), (r, t, -1, 1), (l, b, 1, -1), (r, b, -1, -1)):
            d.line((x, y, x + sx * n, y), fill=(255, 255, 255, 210), width=w)
            d.line((x, y, x, y + sy * n), fill=(255, 255, 255, 210), width=w)
        d.ellipse((880 * big - 60, 282 * big, 880 * big - 24, 282 * big + 36),
                  fill=(235, 40, 40, 255))
        d.text((880 * big - 10, 282 * big - 6), "REC", fill=WHITE,
               font=font("REC", MONO, 26 * big))
    else:
        w, h = CARD
        mask = Image.new("L", (w * big, h * big), 255)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * big - 1, h * big - 1),
                                               36 * big, fill=0)
        img = Image.new("RGBA", mask.size, (*BACK, 255))
        img.putalpha(mask)
    img.resize((img.width // big, img.height // big), Image.Resampling.LANCZOS).save(path)


CARD = (740, 1316)
HDR = ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,"
       "tonemap=mobius:param=0.7:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def source(path, start, secs, size, move, focus, tmp, tag, index):
    """ffmpeg input plus the filter that fits one photo or clip to `size`."""
    w, h = size
    if path.suffix.lower() in IMAGES:
        n = max(2, round(secs * FPS))
        still = tmp / f"{tag}.png"
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        ImageOps.fit(img, (w * 2, h * 2), Image.Resampling.LANCZOS).save(still)
        fx, fy = focus
        if move == "superzoom":  # fast, easing into the close framing
            z = f"exp(1-pow(1-on/{n - 1},4))"
        elif move == "still":
            z = "1"
        else:
            z = f"1+0.07*on/{n - 1}"
        return (["-i", str(still)],
                f"[{index}:v]zoompan=z='{z}':x='(iw-iw/zoom)*{fx}':"
                f"y='(ih-ih/zoom)*{fy}':d={n}:s={w}x{h}:fps={FPS},setsar=1")
    length, transfer = probe(path)
    if start + secs > length + 0.08:
        sys.exit(f"{path.name} is {length:.2f}s long but the plan uses it up to "
                 f"{start + secs:.2f}s")
    hdr = HDR if transfer in ("arib-std-b67", "smpte2084") else ""
    return (["-ss", f"{start:.3f}", "-t", f"{secs + 0.1:.3f}", "-i", str(path)],
            f"[{index}:v]{hdr}fps={FPS},scale={w}:{h}:force_original_aspect_ratio="
            f"increase,crop={w}:{h},setsar=1,tpad=stop_mode=clone:stop_duration=0.2")


def render_shot(shot, secs, frames, out, tmp):
    look, tag = shot["look"], out.stem
    move, focus = shot.get("move", "push"), shot.get("focus", [0.5, 0.5])
    size = (W, H) if look in ("full", "rec") else CARD
    cmd, chain = source(shot["path"], shot["start"], secs, size, move, focus,
                        tmp, tag, 0)
    chain += "[a]"
    last = "[a]"
    bg = f"color=c=0x{BACK[0]:02x}{BACK[1]:02x}{BACK[2]:02x}:s={W}x{H}:r={FPS}"
    cx, cy = (W - CARD[0]) // 2, 260
    if look == "rec":
        frame_png("rec", tmp / "rec.png")
        cmd += ["-i", str(tmp / "rec.png")]
        chain += ";[a][1:v]overlay=0:0[o]"
        last = "[o]"
    elif look in ("card", "pair"):
        frame_png("card", tmp / "card.png")
        two = []
        if look == "pair":
            two, extra = source(shot["path2"], shot.get("start2", 0), secs, CARD,
                                move, focus, tmp, tag + "b", 1)
            chain += ";" + extra + "[b]"
        k = 2 if two else 1
        cmd += two + ["-i", str(tmp / "card.png"), "-f", "lavfi", "-i", bg]
        if two:
            # Hold the first card, slide to the second, hold it.
            mid, d = secs / 2, 0.45
            p = f"clip((t-{mid - d / 2:.3f})/{d},0,1)"
            shift = f"{CARD[0] + 70}*({p}*{p}*(3-2*{p}))"
            chain += (f";[{k}:v]split[m1][m2];[a][m1]overlay[c1];[b][m2]overlay[c2];"
                      f"[{k + 1}:v][c1]overlay=x='{cx}-{shift}':y={cy}[s];"
                      f"[s][c2]overlay=x='{cx + CARD[0] + 70}-{shift}':y={cy}[o]")
        else:
            chain += (f";[a][{k}:v]overlay[c];[{k + 1}:v][c]overlay={cx}:{cy}[o]")
        last = "[o]"
    if shot.get("flash"):
        chain += f";{last}fade=t=in:st=0:d=0.2:color=0xFFC46B[f]"
        last = "[f]"
    run(["ffmpeg", "-y", "-v", "error", *cmd, "-filter_complex", chain,
         "-map", last, "-an", "-frames:v", str(frames), *ENC, str(out)])


def captions(words, shots, plan, total, tmp):
    """A list of (png, first frame) covering the whole reel."""
    loud = {clean(w).lower() for w in plan.get("highlight", [])}
    blank = tmp / "blank.png"
    Image.new("RGBA", (W, H), (0, 0, 0, 0)).save(blank)
    events, stack, stack_shot = [(blank, 0)], [], None
    hold = float(plan.get("hold", 0.7))
    for i, w in enumerate(words):
        t = w["at"]
        if t >= total:
            break
        # A word heard just before a cut belongs to the new shot.
        shot = [s for s in shots if s["at"] <= t + 0.08][-1]
        cap = shot.get("caption", "middle")
        text = clean(w["word"])
        if cap == "none" or not text:
            events.append((blank, round(t * FPS)))
            continue
        key = text.lower() in loud
        colour = YELLOW if key else WHITE
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if cap == "stack":
            if stack_shot is not shot:
                stack, stack_shot = [], shot
            stack.append((text, colour))
            size = 150 if len(stack) <= 5 else 110
            for n, (word, c) in enumerate(stack):
                shadowed(img, tight(word, size, c), 90 if shot.get("side", "left") == "left"
                         else 560, 700 + n * size * 0.92)
        elif cap == "mono":
            word = tight(text, 62, colour, MONO, 0)
            shadowed(img, word, (W - word.width) / 2, 1060)
        else:
            word = tight(text, 210 if key else 165, colour)
            shadowed(img, word, (W - word.width) / 2,
                     shot.get("y", 1240 if cap == "low" else 620))
        png = tmp / f"w{i:04d}.png"
        img.save(png)
        events.append((png, round(t * FPS)))
        after = words[i + 1]["at"] if i + 1 < len(words) else total
        cut = min([s["at"] for s in shots if s["at"] > shot["at"]], default=total)
        last = i + 1 == len(words)  # the call to action stays to the end
        end = cut if cap == "stack" or last else min(t + hold, cut)
        if round(end * FPS) < round(after * FPS):
            events.append((blank, round(end * FPS)))
    return events


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    base = Path(args.plan).resolve().parent
    plan = json.loads(Path(args.plan).read_text())
    voice = base / plan["voice"]
    total = float(plan.get("seconds") or probe(voice)[0])
    words = json.loads((base / plan["words"]).read_text())
    shots = plan["shots"]
    if not shots or shots[0]["at"] != 0:
        sys.exit("the first shot must have \"at\": 0")
    if any(b["at"] - a["at"] < 0.2 for a, b in zip(shots, shots[1:])):
        sys.exit("shots must be in time order and at least 0.2s long")
    if shots[-1]["at"] >= total:
        sys.exit(f"the last shot starts after the voice ends ({total:.2f}s)")
    for s in shots:
        s["look"] = s.get("look", "full")
        if s["look"] not in LOOKS or s.get("caption", "middle") not in CAPTIONS:
            sys.exit(f"unknown look or caption in the shot at {s['at']}")
        s["path"] = base / s["file"]
        # The recording that carries the voice stays in lip sync by default.
        synced = s["path"].resolve() == voice.resolve()
        s["start"] = float(s.get("start", s["at"] if synced else 0))
        need = [s["path"]]
        if s["look"] == "pair":
            if "file2" not in s:
                sys.exit(f"the pair at {s['at']} needs file2")
            s["path2"] = base / s["file2"]
            need.append(s["path2"])
        for p in need:
            if not p.is_file():
                sys.exit(f"missing file {p}")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        marks = [round(s["at"] * FPS) for s in shots] + [round(total * FPS)]
        parts = []
        for i, s in enumerate(shots):
            n = marks[i + 1] - marks[i]
            parts.append(tmp / f"s{i:03d}.mp4")
            render_shot(s, n / FPS, n, parts[-1], tmp)
        (tmp / "parts.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        ev = captions(words, shots, plan, total, tmp)
        lines = ["ffconcat version 1.0"]
        for (png, a), (_, b) in zip(ev, ev[1:] + [(None, marks[-1] + 1)]):
            if b > a:
                lines += [f"file '{png}'", f"duration {(b - a) / FPS:.6f}"]
        (tmp / "caps.txt").write_text("\n".join(lines) + "\n")
        cmd = ["ffmpeg", "-y", "-v", "error",
               "-f", "concat", "-safe", "0", "-i", str(tmp / "parts.txt"),
               "-f", "concat", "-safe", "0", "-i", str(tmp / "caps.txt"),
               "-i", str(voice)]
        chain = (f"[1:v]fps={FPS},format=rgba[c];[0:v][c]overlay=eof_action=repeat[v];"
                 "[2:a]loudnorm=I=-15:TP=-1.5,aresample=44100,apad[a]")
        amap = "[a]"
        if plan.get("music"):
            cmd += ["-stream_loop", "-1", "-i", str(base / plan["music"])]
            chain += (f";[3:a]aresample=44100,volume={float(plan.get('music_volume', 0.12))}"
                      "[m];[a][m]amix=inputs=2:duration=first:normalize=0,"
                      "alimiter=limit=0.95[mix]")
            amap = "[mix]"
        run([*cmd, "-filter_complex", chain, "-map", "[v]", "-map", amap,
             "-t", f"{marks[-1] / FPS:.3f}", *ENC, "-c:a", "aac", "-ar", "44100",
             "-movflags", "+faststart", args.output])
    print(json.dumps({"output": args.output, "shots": len(shots),
                      "words": len(words), "seconds": round(probe(args.output)[0], 2)}))


if __name__ == "__main__":
    main()
