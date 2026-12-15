#!/usr/bin/env python3
"""Find transient candidates and inspect local spectral peaks. Times are absolute seconds."""
import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np

RATE, WINDOW, HOP = 16000, 512, 128
FORMATS = "wav,mp3,flac,aac,mov,mp4,m4a,3gp,3g2,mj2,ogg,aiff,wavpack,ape,matroska,webm,asf,caf"


def peaks(samples):
    """Strongest local maxima in Hz, including possible overtones."""
    if len(samples) < 128 or np.max(np.abs(samples)) < 1e-5:
        return []
    spectrum = np.abs(np.fft.rfft(samples * np.hanning(len(samples)), RATE))
    idx = np.flatnonzero((spectrum[1:-1] > spectrum[:-2]) &
                         (spectrum[1:-1] >= spectrum[2:])) + 1
    idx = idx[(idx >= 25) & (spectrum[idx] > spectrum.max() * 0.08)]
    return idx[np.argsort(-spectrum[idx])[:5]].tolist()


def transients(flux, start):
    """Spread strong attacks over the interval, excluding adjacent peaks of one hit."""
    if len(flux) < 3:
        return []
    threshold = max(1e-5, np.median(flux) * 1.5)
    maxima = np.flatnonzero((flux[1:-1] > flux[:-2]) &
                            (flux[1:-1] >= flux[2:]) & (flux[1:-1] > threshold)) + 1
    found = []
    for group in np.array_split(np.arange(len(flux)), min(16, len(flux))):
        local = maxima[(maxima >= group[0]) & (maxima <= group[-1])]
        selected = []
        for i in local[np.argsort(-flux[local])]:
            if all(abs(i - j) * HOP >= 0.055 * RATE for j in found[-8:] + selected):
                selected.append(int(i))
                if len(selected) == 8:
                    break
        found.extend(sorted(selected))
    return [round(start + (i * HOP + WINDOW / 2) / RATE, 4) for i in found]


def analyze(stream, start, duration):
    count, cursor = 0, 0
    frames, changes = [], []
    tail = np.empty((0, 2), dtype=np.float32)
    while data := stream.read(RATE * 8 * 8):
        chunk = np.frombuffer(data, dtype="<f4").reshape(-1, 2)
        if not np.isfinite(chunk).all():
            raise ValueError("Invalid sample values")
        if duration:
            stride = min(3200, len(chunk))
            while cursor < count + len(chunk) and len(frames) < 24:
                i = cursor - count
                left, right = chunk[i:i + stride].T
                frames.append(dict(at_s=round(start + (cursor + len(left) / 2) / RATE, 4),
                                   mid_hz=peaks((left + right) / 2), side_hz=peaks((left - right) / 2)))
                cursor += max(3200, math.ceil(duration * RATE / 24))
        count += len(chunk)
        x = np.concatenate((tail, chunk))
        if len(x) < WINDOW:
            continue
        windows = np.lib.stride_tricks.sliding_window_view(x, WINDOW, axis=0)[::HOP]
        magnitude = np.abs(np.fft.rfft(windows * np.hanning(WINDOW))).mean(axis=1)
        flux = np.diff(np.log1p(magnitude), axis=0)
        changes.extend(np.maximum(0, flux).sum(axis=1))
        tail = x[(len(windows) - 1) * HOP:].copy()
    if not count:
        raise ValueError("No samples decoded. Check the file and time range.")
    return dict(start_s=start, duration_s=round(count / RATE, 5),
                onset_candidates_s=transients(np.array([0, *changes]), start), spectra=frames)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--start", type=float, help="Start in seconds (default 0)")
    parser.add_argument("--duration", type=float, help="Seconds to inspect (default 3 with --start)")
    args = parser.parse_args()
    if not args.file.is_file():
        parser.error("Expected a local audio file")
    start = args.start or 0.0
    duration = args.duration if args.duration is not None else (3.0 if args.start is not None else None)
    if not math.isfinite(start) or start < 0 or (duration is not None and not 0 < duration < math.inf):
        parser.error("Use a finite nonnegative start and positive duration")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
           "-format_whitelist", FORMATS, "-ss", str(start), "-i", str(args.file.resolve())]
    if duration:
        cmd += ["-t", str(duration)]
    cmd += ["-map", "0:a:0", "-ar", str(RATE), "-ac", "2", "-f", "f32le", "pipe:1"]
    try:
        with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
            result = analyze(proc.stdout, start, duration)
            if proc.wait():
                parser.error("ffmpeg could not decode the audio")
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
