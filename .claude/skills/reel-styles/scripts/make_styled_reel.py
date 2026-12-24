#!/usr/bin/env python3
"""Render a reel in one of several styles from a JSON plan.

    python3 make_styled_reel.py plan.json --output reel.mp4

Styles: montage, vlog, thennow, camcorder, zoom, velocity. The plan format
is documented in ../SKILL.md. Needs ffmpeg and Pillow.
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

W, H, FPS = 1080, 1920, 30
IMAGES = {".jpg", ".jpeg", ".png", ".webp"}
VIDEOS = {".mp4", ".mov", ".m4v", ".webm"}
SANS = ["/usr/share/fonts/opentype/inter/Inter-Bold.otf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
MONO = ["/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        "/System/Library/Fonts/Menlo.ttc"]
SECONDS = {"montage": 1.0, "vlog": 1.6, "thennow": 3.0, "camcorder": 3.0}


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        sys.exit(f"ffmpeg failed:\n{p.stderr[-2000:]}")


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)], capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"cannot read {path}: {out.stderr.strip()}")
    data = json.loads(out.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        sys.exit(f"{path} has no video")
    num, den = (int(x) for x in video["avg_frame_rate"].split("/"))
    return {
        "duration": float(data["format"].get("duration", 0)),
        "fps": num / den if den else 30,
        "audio": any(s["codec_type"] == "audio" for s in data["streams"]),
        "hdr": video.get("color_transfer") in ("arib-std-b67", "smpte2084"),
    }


def check_span(shot, info, end):
    if end > info["duration"] + 0.05:
        sys.exit(f"{shot['path'].name} is {info['duration']:.2f}s long but the "
                 f"plan uses it up to {end:.2f}s")


def tonemap(info):
    # iPhone HDR clips look grey if they are squeezed to 8-bit untouched.
    if not info["hdr"]:
        return ""
    return ("zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,"
            "tonemap=mobius:param=0.7:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def font(paths, size):
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def text_png(text, look, path):
    """Transparent overlay, clear of Instagram's own buttons and caption."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    size, paths = {"montage": (76, SANS), "vlog": (62, SANS),
                   "thennow": (170, SANS), "camcorder": (44, MONO)}[look]
    width = 860
    while True:
        f = font(paths, size)
        lines = []
        for para in text.split("\n"):
            line = ""
            for word in para.split():
                trial = f"{line} {word}".strip()
                if line and d.textlength(trial, font=f) > width:
                    lines.append(line)
                    line = word
                else:
                    line = trial
            lines.append(line)
        if size <= 30 or (len(lines) <= 4 and
                          max(d.textlength(x, font=f) for x in lines) <= width):
            break
        size -= 4
    body = "\n".join(lines)
    kw = dict(font=f, spacing=int(size * 0.25))
    x0, y0, x1, y1 = d.multiline_textbbox((0, 0), body, **kw)
    tw, th = x1 - x0, y1 - y0
    if look == "vlog":
        x, y = 80, 1300 - th
        d.rounded_rectangle((x - 28, y - 24, x + tw + 28, y + th + 24), 26,
                            fill=(255, 255, 255, 238))
        d.multiline_text((x - x0, y - y0), body, fill=(20, 20, 20, 255), **kw)
    elif look == "camcorder":
        d.multiline_text((80 - x0, 1300 - th - y0), body,
                         fill=(245, 240, 225, 255), stroke_width=2,
                         stroke_fill=(0, 0, 0, 200), **kw)
    else:
        y = {"montage": 900 - th // 2, "thennow": 1380 - th}[look]
        d.multiline_text(((W - tw) // 2 - x0, y - y0), body, align="center",
                         fill=(255, 255, 255, 255), stroke_width=max(3, size // 20),
                         stroke_fill=(0, 0, 0, 170), **kw)
    img.save(path)


ENC = ["-r", str(FPS), "-c:v", "libx264", "-crf", "17", "-preset", "veryfast",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "44100", "-ac", "2"]
SILENCE = ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]


def render_shot(shot, style, out, tmp):
    """One full-screen shot: montage, vlog, thennow or camcorder."""
    path = shot["path"]
    secs = float(shot.get("seconds", SECONDS[style]))
    start = float(shot.get("start", 0))
    keep = shot.get("sound", style == "camcorder")
    if path.suffix.lower() in IMAGES:
        if style == "camcorder":
            sys.exit(f"camcorder needs video clips, {path.name} is a photo")
        frames = round(secs * FPS)
        still = tmp / f"{out.stem}.png"
        ImageOps.exif_transpose(Image.open(path)).convert("RGB").save(still)
        # Then-and-now stays still, so the two frames can be compared.
        zoom = "1" if style == "thennow" else f"1+0.08*on/{frames}"
        cmd = ["-i", str(still)]
        chain = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,"
                 f"crop={W*2}:{H*2},zoompan=z='{zoom}':x='iw/2-iw/zoom/2':"
                 f"y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS}")
        audio = None
    else:
        info = probe(path)
        check_span(shot, info, start + secs)
        cmd = ["-ss", str(start), "-t", str(secs), "-i", str(path)]
        audio = "[0:a]" if keep and info["audio"] else None
        chain = tonemap(info) + f"fps={FPS},"
        if style == "camcorder":
            chain += ("scale=1080:810:force_original_aspect_ratio=increase,"
                      "crop=1080:810,scale=400:300,gblur=sigma=0.6,"
                      "scale=1080:810:flags=bilinear,"
                      "eq=saturation=0.78:contrast=0.92:brightness=0.03,"
                      "colorbalance=rm=0.05:bm=-0.04,chromashift=cbh=5:crh=-5,"
                      f"noise=alls=14:allf=t,pad={W}:{H}:0:(oh-ih)/2:black")
        else:
            chain += (f"scale={W}:{H}:force_original_aspect_ratio=increase,"
                      f"crop={W}:{H}")
    cmd += SILENCE
    chain = f"[0:v]{chain},setsar=1[v]"
    label = "[v]"
    if shot.get("text"):
        png = tmp / f"{out.stem}_text.png"
        text_png(shot["text"], style, png)
        cmd += ["-i", str(png)]
        chain += ";[v][2:v]overlay=0:0[t]"
        label = "[t]"
    if audio:
        chain += f";{audio}aresample=44100,apad,atrim=0:{secs}[a]"
        audio = "[a]"
    run(["ffmpeg", "-y", "-v", "error", *cmd, "-filter_complex", chain,
         "-map", label, "-map", audio or "1:a", "-t", str(secs), *ENC, str(out)])


def render_velocity(shot, out):
    """Full speed into `hit`, slow motion after it, then full speed again."""
    path = shot["path"]
    if path.suffix.lower() in IMAGES:
        sys.exit(f"velocity needs video clips, {path.name} is a photo")
    if "hit" not in shot:
        sys.exit(f"velocity needs a 'hit' time for {path.name}")
    info = probe(path)
    hit, speed = float(shot["hit"]), float(shot.get("speed", 0.4))
    before, after = float(shot.get("before", 0.8)), float(shot.get("after", 0.6))
    slow = float(shot.get("slow_seconds", 1.4)) * speed
    start = hit - before
    if start < 0:
        sys.exit(f"{path.name}: 'hit' must be at least 'before' seconds in")
    check_span(shot, info, hit + slow + after)
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    # Clips below 50 fps lack the frames for slow motion, so blend new ones.
    smooth = f"minterpolate=fps={FPS}:mi_mode=blend," if info["fps"] < 50 else ""
    a, b = before, before + slow
    chain = (f"[0:v]{tonemap(info)}{fit},setsar=1,split=3[x][y][z];"
             f"[x]trim=0:{a},setpts=PTS-STARTPTS,fps={FPS}[p];"
             f"[y]trim={a}:{b},setpts=(PTS-STARTPTS)/{speed},{smooth}fps={FPS},"
             f"scale={W*1.1:.0f}:-2,crop={W}:{H},setsar=1[q];"
             f"[z]trim={b}:{b + after},setpts=PTS-STARTPTS,fps={FPS}[r];"
             f"[p][q][r]concat=n=3[v]")
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(start),
         "-t", str(b + after + 0.1), "-i", str(path), *SILENCE,
         "-filter_complex", chain, "-map", "[v]", "-map", "1:a",
         "-t", f"{before + slow / speed + after:.3f}", *ENC, str(out)])


def render_zoom(shots, plan, out, tmp):
    """Endless pull-back. Each photo sits in the `slot` of the next one."""
    if len(shots) < 3:
        sys.exit("zoom needs at least 3 photos")
    BW, BH = W * 2, H * 2
    photos, slots = [], []
    loop = bool(plan.get("loop", True))
    for i, s in enumerate(shots):
        if s["path"].suffix.lower() not in IMAGES:
            sys.exit(f"zoom needs photos, {s['path'].name} is a video")
        img = ImageOps.exif_transpose(Image.open(s["path"])).convert("RGB")
        photos.append(ImageOps.fit(img, (BW, BH), Image.Resampling.LANCZOS))
        slot = s.get("slot")
        if slot is None and (i or loop):
            sys.exit(f"{s['path'].name} needs a slot [left, top, width]")
        if slot:
            x, y, w = slot
            if not (0.08 <= w <= 0.7 and x >= 0 and y >= 0
                    and x + w <= 1 and y + w <= 1):
                sys.exit(f"{s['path'].name}: slot must fit in the photo and be "
                         "0.08 to 0.7 wide")
        slots.append(slot)
    n = len(shots)
    order = list(range(n)) + ([0] if loop else [])

    def nest(outer, inner):
        x, y, w = slots[outer]
        base = photos[outer].copy()
        base.paste(inner.resize((round(BW * w), round(BH * w)),
                                Image.Resampling.LANCZOS),
                   (round(BW * x), round(BH * y)))
        return base

    # Looping: the opening photo already holds the last one, so ends match.
    full = nest(0, photos[-1]) if loop else photos[0]
    step = float(plan.get("seconds_per_photo", 1.0))
    hold = float(plan.get("hold", 0.6))
    overlay = None
    if plan.get("title"):
        text_png(plan["title"], "montage", tmp / "title.png")
        overlay = Image.open(tmp / "title.png")
    frames = round(step * FPS)
    title_frames = round((hold + step * 0.4) * FPS)
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *SILENCE, "-shortest",
         "-map", "0:v", "-map", "1:a", *ENC, str(out)], stdin=subprocess.PIPE)
    count = 0

    def emit(img):
        nonlocal count
        if overlay is not None and count < title_frames:
            img = img.copy()
            img.paste(overlay, (0, 0), overlay)
        enc.stdin.write(img.tobytes())
        count += 1

    first = full.resize((W, H), Image.Resampling.LANCZOS)
    for _ in range(round(hold * FPS)):
        emit(first)
    for outer in order[1:]:
        x, y, w = slots[outer]
        inner, half = full, full.resize((W, H), Image.Resampling.LANCZOS)
        for k in range(1, frames + 1):
            s = math.exp(math.log(w) * (1 - k / frames))  # constant-feeling speed
            t = (1 - s) / (1 - w)
            left, top = x * t, y * t
            box = (left * BW, top * BH, (left + s) * BW, (top + s) * BH)
            frame = photos[outer].resize((W, H), Image.Resampling.BICUBIC, box=box)
            size = w / s  # inner photo's width on screen, 1 to w
            px, py = (x - left) / s * W, (y - top) / s * H
            # Whole-pixel paste box, sampled from the exact fractional position.
            ix0, iy0 = max(0, math.ceil(px)), max(0, math.ceil(py))
            ix1 = min(W, math.floor(px + size * W))
            iy1 = min(H, math.floor(py + size * H))
            src = inner if size > 0.5 else half
            sx, sy = src.width / (size * W), src.height / (size * H)
            sbox = (max(0, (ix0 - px) * sx), max(0, (iy0 - py) * sy),
                    min(src.width, (ix1 - px) * sx), min(src.height, (iy1 - py) * sy))
            frame.paste(src.resize((ix1 - ix0, iy1 - iy0),
                                   Image.Resampling.BICUBIC, box=sbox), (ix0, iy0))
            emit(frame)
        full = nest(outer, full)
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg failed while encoding the zoom")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("plan")
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    plan_path = Path(args.plan).resolve()
    plan = json.loads(plan_path.read_text())
    style = plan.get("style")
    if style not in (*SECONDS, "zoom", "velocity"):
        sys.exit(f"unknown style {style!r}")
    shots = plan.get("shots") or sys.exit("the plan has no shots")
    for s in shots:
        s["path"] = (plan_path.parent / s["file"]).resolve()
        if not s["path"].is_file():
            sys.exit(f"missing file {s['path']}")
        if s["path"].suffix.lower() not in IMAGES | VIDEOS:
            sys.exit(f"{s['path'].name}: convert to JPG or MP4 first")

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = []
        if style == "zoom":
            parts.append(tmp / "zoom.mp4")
            render_zoom(shots, plan, parts[0], tmp)
        else:
            for i, s in enumerate(shots):
                parts.append(tmp / f"s{i:03d}.mp4")
                if style == "velocity":
                    render_velocity(s, parts[-1])
                else:
                    render_shot(s, style, parts[-1], tmp)
        if style == "camcorder":
            parts.append(tmp / "end.mp4")
            run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                 f"color=c=0x1a2fc4:s=1080x810:r={FPS}:d=0.7", *SILENCE,
                 "-vf", f"noise=alls=30:allf=t,pad={W}:{H}:0:(oh-ih)/2:black",
                 "-t", "0.7", *ENC, str(parts[-1])])
        cmd = ["ffmpeg", "-y", "-v", "error"]
        for p in parts:
            cmd += ["-i", str(p)]
        n = len(parts)
        chain = ("".join(f"[{i}:v][{i}:a]" for i in range(n))
                 + f"concat=n={n}:v=1:a=1[v][a]")
        amap = "[a]"
        if plan.get("audio"):
            # Lies under any original sound the shots kept.
            cmd += ["-i", str((plan_path.parent / plan["audio"]).resolve())]
            vol = float(plan.get("audio_volume", 1.0))
            chain += (f";[{n}:a]aresample=44100,volume={vol}[m];"
                      "[a][m]amix=inputs=2:duration=first:normalize=0,"
                      "alimiter=limit=0.95[mix]")
            amap = "[mix]"
        run([*cmd, "-filter_complex", chain, "-map", "[v]", "-map", amap,
             *ENC, "-movflags", "+faststart", str(args.output)])
    print(json.dumps({"output": args.output, "style": style, "shots": len(shots),
                      "seconds": round(probe(args.output)["duration"], 2)}))


if __name__ == "__main__":
    main()
