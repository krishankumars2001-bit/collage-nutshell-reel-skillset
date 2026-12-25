#!/usr/bin/env python3
"""Find when each word is spoken, for word-by-word captions.

    python3 word_times.py voice.mp4 --output words.json [--script script.txt]

English is recognised with an offline model (about 460 MB, downloaded once
from the sherpa-onnx GitHub releases; pip install sherpa-onnx numpy).
Pass --script with the exact words spoken: it fixes misheard names and is
what ends up on screen. For Hindi, Hinglish or any other language use
--script with --no-recognise; words are then spread over the parts where
someone is speaking, so check the timing by eye.
"""
import argparse
import difflib
import json
import re
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

import numpy as np

RATE = 16000
MODEL = "sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
URL = ("https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
       f"{MODEL}.tar.bz2")
CACHE = Path.home() / ".cache" / "talking-creator-reel"


def load(path):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1",
                        "-ar", str(RATE), "-f", "f32le", "-"], capture_output=True)
    if p.returncode or not p.stdout:
        sys.exit(f"cannot read sound from {path}: {p.stderr.decode().strip()}")
    return np.frombuffer(p.stdout, np.float32)


def recognise(audio):
    import sherpa_onnx
    d = CACHE / MODEL
    if not (d / "tokens.txt").exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print("downloading the speech model (about 460 MB)", file=sys.stderr)
        with urllib.request.urlopen(URL) as r, tarfile.open(fileobj=r, mode="r|bz2") as t:
            t.extractall(CACHE, filter="data")
    rec = sherpa_onnx.OfflineRecognizer.from_transducer(
        str(d / "encoder.int8.onnx"), str(d / "decoder.int8.onnx"),
        str(d / "joiner.int8.onnx"), str(d / "tokens.txt"),
        model_type="nemo_transducer", num_threads=4)
    s = rec.create_stream()
    s.accept_waveform(RATE, audio)
    rec.decode_stream(s)
    words = []
    for tok, t in zip(s.result.tokens, s.result.timestamps):
        if tok.startswith((" ", "\u2581")) or not words:
            words.append([tok.strip(" \u2581"), float(t)])
        else:
            words[-1][0] += tok
    return [w for w in words if w[0]]


def speech_clock(audio):
    """Map 0..1 of the speech to seconds, skipping the pauses."""
    n = RATE // 50
    level = np.sqrt((audio[:len(audio) // n * n].reshape(-1, n) ** 2).mean(1))
    loud = np.convolve(level, np.ones(5) / 5, "same") > max(level.max() * 0.06, 1e-4)
    times = np.flatnonzero(loud) * n / RATE
    if not len(times):
        sys.exit("no speech found in the recording")
    return times


def spread(words, audio):
    times = speech_clock(audio)
    size = np.array([len(w) + 1.5 for w in words])
    at = np.concatenate([[0], np.cumsum(size)[:-1]]) / size.sum()
    return [[w, float(times[int(a * (len(times) - 1))])] for w, a in zip(words, at)]


def align(script, heard, total):
    """Script spelling with heard timing; unheard words fill the gaps."""
    key = lambda w: re.sub(r"\W", "", w.lower())
    m = difflib.SequenceMatcher(None, [key(w) for w in script],
                                [key(w) for w, _ in heard], autojunk=False)
    times = [None] * len(script)
    for a, b, size in m.get_matching_blocks():
        for k in range(size):
            times[a + k] = heard[b + k][1]
    if sum(t is not None for t in times) < len(script) / 2:
        sys.exit("less than half the script matches the recording: check that "
                 "it is the right script, or use --no-recognise")
    known = [(-1, 0.0)] + [(i, t) for i, t in enumerate(times) if t is not None]
    known.append((len(script), total))
    for (i, a), (j, b) in zip(known, known[1:]):
        for k in range(i + 1, j):
            times[k] = a + (b - a) * (k - i) / (j - i)
    return [[w, t] for w, t in zip(script, times)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("voice")
    ap.add_argument("--output", required=True)
    ap.add_argument("--script")
    ap.add_argument("--no-recognise", action="store_true")
    a = ap.parse_args()
    audio = load(a.voice)
    script = Path(a.script).read_text().split() if a.script else None
    if a.no_recognise:
        if not script:
            sys.exit("--no-recognise needs --script")
        words = spread(script, audio)
    else:
        words = recognise(audio)
        if not words:
            sys.exit("no English speech recognised; use --script --no-recognise")
        if script:
            words = align(script, words, len(audio) / RATE)
    out = [{"word": w, "at": round(t, 2)} for w, t in words]
    Path(a.output).write_text(json.dumps(out, ensure_ascii=False, indent=0))
    print(" ".join(f"{w['at']:.1f}:{w['word']}" for w in out))


if __name__ == "__main__":
    main()
