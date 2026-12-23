#!/usr/bin/env python3
"""Build an "in a nutshell" collage montage reel from a folder of clips/photos.

Style reference: a 7-second split-screen travel montage that packs 15-25
shots into collage layouts (2-up, 3-up, 4-grid) with fast beat cuts, a
full-screen opening face shot and a full-screen ending. This script
recreates that structure with your own media. It does not copy any
creator's footage, audio or caption.

Usage:
    python3 make_collage_reel.py --input-dir ./clips --output reel.mp4 \
        --title "Shaadi in a nutshell" --audio ./song.mp3

Name files in story order (01_packing.jpg, 02_airport.mp4, ...) so the
montage tells the journey in sequence. Images and videos can be mixed.
Without --audio the reel gets a silent track; add trending audio in the
Instagram app before posting.
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm"}
W, H, FPS = 1080, 1920, 30


def collect_media(input_dir):
    files = []
    for name in sorted(os.listdir(input_dir)):
        path = os.path.join(input_dir, name)
        ext = os.path.splitext(name)[1].lower()
        if os.path.isfile(path) and ext in IMAGE_EXTS | VIDEO_EXTS:
            files.append(path)
    return files


def plan_segments(media):
    """Return list of (layout, [files]) segments.

    Layouts: 'full' (1 shot), '2' (top/bottom), '3' (1 top + 2 bottom),
    '4' (2x2 grid). First and last shots get full-screen bookends when
    there are enough shots to spare.
    """
    if len(media) < 4:
        return [("full", [f]) for f in media]
    segments = [("full", [media[0]])]
    middle = media[1:-1]
    cycle = [2, 4, 3, 4]
    i = 0
    step = 0
    while i < len(middle):
        take = cycle[step % len(cycle)]
        step += 1
        chunk = middle[i:i + take]
        if len(chunk) < take and segments and len(chunk) == 1:
            # Avoid a lone leftover shot: merge it into the previous collage
            # by rebuilding that segment as a 4-grid if possible.
            prev_layout, prev_files = segments[-1]
            if prev_layout != "full" and len(prev_files) < 4:
                segments[-1] = (str(len(prev_files) + 1), prev_files + chunk)
                i += len(chunk)
                continue
        segments.append((str(len(chunk)) if len(chunk) > 1 else "full", chunk))
        i += len(chunk)
    segments.append(("full", [media[-1]]))
    return segments


def cell_size(layout, index):
    if layout == "full":
        return W, H
    if layout == "2":
        return W, H // 2
    if layout == "3":
        return (W, H // 2) if index == 0 else (W // 2, H // 2)
    if layout == "4":
        return W // 2, H // 2
    raise ValueError(f"unknown layout {layout}")


def escape_drawtext(text):
    return (text.replace("\\", "\\\\").replace(":", "\\:")
            .replace("'", "\\'").replace("%", "\\%"))


def find_font():
    for candidate in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ):
        if os.path.exists(candidate):
            return candidate
    return None


def render_segment(files, layout, duration, out_path, title=None):
    inputs = []
    filters = []
    for idx, path in enumerate(files):
        ext = os.path.splitext(path)[1].lower()
        cw, ch = cell_size(layout, idx)
        if ext in IMAGE_EXTS:
            # Slow push-in so photos move like clips instead of sitting
            # still. Upscale first so the zoom stays smooth.
            inputs += ["-i", path]
            frames = max(int(duration * FPS), 1)
            filters.append(
                f"[{idx}:v]scale={cw * 2}:{ch * 2}:force_original_aspect_ratio=increase,"
                f"crop={cw * 2}:{ch * 2},"
                f"zoompan=z='1+0.14*on/{frames}':x='iw/2-(iw/zoom/2)':"
                f"y='ih/2-(ih/zoom/2)':d={frames}:s={cw}x{ch}:fps={FPS},"
                f"eq=saturation=1.12:contrast=1.05,setsar=1,setpts=PTS-STARTPTS[v{idx}]"
            )
        else:
            inputs += ["-t", str(duration), "-i", path]
            filters.append(
                f"[{idx}:v]fps={FPS},scale={cw}:{ch}:force_original_aspect_ratio=increase,"
                f"crop={cw}:{ch},eq=saturation=1.12:contrast=1.05,setsar=1,"
                f"trim=duration={duration},setpts=PTS-STARTPTS[v{idx}]"
            )
    if layout == "full":
        filters.append("[v0]null[out]")
    elif layout == "2":
        filters.append("[v0][v1]vstack=inputs=2[out]")
    elif layout == "3":
        filters.append("[v1][v2]hstack=inputs=2[bottom]")
        filters.append("[v0][bottom]vstack=inputs=2[out]")
    elif layout == "4":
        filters.append("[v0][v1]hstack=inputs=2[top]")
        filters.append("[v2][v3]hstack=inputs=2[bottom]")
        filters.append("[top][bottom]vstack=inputs=2[out]")
    if title:
        font = find_font()
        if font:
            filters[-1] = filters[-1].replace("[out]", "[base]")
            filters.append(
                f"[base]drawtext=fontfile='{font}':text='{escape_drawtext(title)}':"
                f"fontsize=72:fontcolor=white:borderw=3:bordercolor=black@0.6:"
                f"box=1:boxcolor=black@0.35:boxborderw=18:"
                f"x=(w-text_w)/2:y=h*0.07[out]"
            )
    cmd = ["ffmpeg", "-y", "-v", "error", *inputs,
           "-filter_complex", ";".join(filters),
           "-map", "[out]", "-an", "-r", str(FPS),
           "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
           "-t", str(duration), out_path]
    subprocess.run(cmd, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True,
                        help="Folder of clips/photos named in story order")
    parser.add_argument("--output", required=True, help="Output .mp4 path")
    parser.add_argument("--title", default=None,
                        help="On-screen title for the opening shot")
    parser.add_argument("--end-title", default=None,
                        help="On-screen title for the final shot")
    parser.add_argument("--segment-seconds", type=float, default=0.9,
                        help="Seconds per collage segment (default 0.9)")
    parser.add_argument("--bookend-seconds", type=float, default=1.1,
                        help="Seconds for opening/ending full shots")
    parser.add_argument("--audio", default=None,
                        help="Optional audio file to lay under the reel")
    parser.add_argument("--transition-seconds", type=float, default=0.2,
                        help="Slide/fade transition between segments, "
                             "0 for hard cuts (default 0.2)")
    args = parser.parse_args()

    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is required but was not found on PATH")
    media = collect_media(args.input_dir)
    if not media:
        sys.exit(f"No images or videos found in {args.input_dir}")

    segments = plan_segments(media)
    durations = []
    with tempfile.TemporaryDirectory() as tmp:
        seg_paths = []
        for n, (layout, files) in enumerate(segments):
            is_bookend = layout == "full" and n in (0, len(segments) - 1)
            duration = args.bookend_seconds if is_bookend else args.segment_seconds
            durations.append(duration)
            title = None
            if n == 0:
                title = args.title
            elif n == len(segments) - 1:
                title = args.end_title
            seg_path = os.path.join(tmp, f"seg_{n:03d}.mp4")
            render_segment(files, layout, duration, seg_path, title=title)
            seg_paths.append(seg_path)

        transition = args.transition_seconds
        if transition > 0 and len(seg_paths) > 1:
            transition = min(transition, min(durations) - 0.05)
            total = sum(durations) - transition * (len(seg_paths) - 1)
            inputs = []
            for seg_path in seg_paths:
                inputs += ["-i", seg_path]
            filters = []
            label = "0:v"
            offset = durations[0] - transition
            styles = ["slideleft", "slideup", "fade", "slideright"]
            for n in range(1, len(seg_paths)):
                out_label = "vout" if n == len(seg_paths) - 1 else f"x{n}"
                filters.append(
                    f"[{label}][{n}:v]xfade=transition={styles[(n - 1) % len(styles)]}:"
                    f"duration={transition}:offset={offset:.3f}[{out_label}]"
                )
                label = out_label
                offset += durations[n] - transition
            cmd = ["ffmpeg", "-y", "-v", "error", *inputs]
            audio_index = len(seg_paths)
            if args.audio:
                cmd += ["-i", args.audio]
                filters.append(
                    f"[{audio_index}:a]atrim=0:{total:.2f},"
                    f"afade=t=out:st={max(total - 0.6, 0):.2f}:d=0.6[aout]"
                )
            else:
                cmd += ["-f", "lavfi", "-t", f"{total:.2f}",
                        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100"]
                filters.append(f"[{audio_index}:a]anull[aout]")
            cmd += ["-filter_complex", ";".join(filters),
                    "-map", "[vout]", "-map", "[aout]"]
        else:
            total = sum(durations)
            list_path = os.path.join(tmp, "concat.txt")
            with open(list_path, "w") as fh:
                for seg_path in seg_paths:
                    fh.write(f"file '{seg_path}'\n")
            cmd = ["ffmpeg", "-y", "-v", "error",
                   "-f", "concat", "-safe", "0", "-i", list_path]
            if args.audio:
                cmd += ["-i", args.audio]
                audio_filter = (f"[1:a]atrim=0:{total:.2f},"
                                f"afade=t=out:st={max(total - 0.6, 0):.2f}:d=0.6[aout]")
                cmd += ["-filter_complex", audio_filter,
                        "-map", "0:v", "-map", "[aout]"]
            else:
                cmd += ["-f", "lavfi", "-t", f"{total:.2f}",
                        "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                        "-map", "0:v", "-map", "1:a"]
        cmd += ["-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-c:a", "aac", "-shortest", args.output]
        subprocess.run(cmd, check=True)

    print(json.dumps({
        "output": args.output,
        "shots_used": len(media),
        "segments": [{"layout": layout, "files": [os.path.basename(f) for f in files]}
                     for layout, files in segments],
        "duration_seconds": round(total, 2),
        "size": f"{W}x{H}",
        "audio": args.audio or "silent (add trending audio in Instagram)",
    }, indent=2))


if __name__ == "__main__":
    main()
