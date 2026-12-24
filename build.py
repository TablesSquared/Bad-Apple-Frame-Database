"""Makes every file in data/ from a video. Needs ffmpeg and numpy.

    python build.py badapple.mp4
"""
import argparse
import gzip
import json
import subprocess
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data"
FPS = 30
BITS = [(480, 360), (160, 120), (128, 64), (64, 48)]
GRAY = [(160, 120)]
# [cheesecake] a character is twice as tall as wide, so 80x30 characters fill 4:3
ASCII = [(80, 30), (160, 60)]
BRAILLE = [(80, 30)]
RAMP = np.frombuffer(b" .:-=+*#%@", dtype=np.uint8)
# the dot numbers of a braille cell, by row and column
DOTS = np.array([[0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]])


def read(video, width, height):
    command = [
        "ffmpeg", "-v", "error", "-i", video, "-an",
        "-vf", f"fps={FPS},scale={width}:{height}:flags=area,format=gray",
        "-f", "rawvideo", "-",
    ]
    raw = subprocess.run(command, check=True, stdout=subprocess.PIPE).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width)


def save(name, body, sets, **info):
    file = DATA / f"{name}.{'txt' if info['kind'] == 'text' else 'bin'}.gz"
    # [cheesecake] mtime 0, so the same video gives the same file
    file.write_bytes(gzip.compress(body, 9, mtime=0))
    sets[name] = info
    print(f"{file.name}: {file.stat().st_size / 1e6:.2f} MB")


def as_text(rows):
    return "\f".join("\n".join("".join(line) for line in frame) for frame in rows).encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("video")
    video = parser.parse_args().video
    DATA.mkdir(exist_ok=True)
    sets, count = {}, 0
    for width, height in BITS:
        frames = read(video, width, height)
        count = len(frames)
        body = np.packbits(frames > 127, axis=2).tobytes()
        save(f"bits-{width}x{height}", body, sets, kind="pixels", width=width, height=height,
             bits_per_pixel=1, frame_bytes=width * height // 8)
    for width, height in GRAY:
        frames = (read(video, width, height).astype(np.uint16) * 15 + 127) // 255
        body = (frames[:, :, ::2] << 4 | frames[:, :, 1::2]).astype(np.uint8).tobytes()
        save(f"gray-{width}x{height}", body, sets, kind="pixels", width=width, height=height,
             bits_per_pixel=4, frame_bytes=width * height // 2)
    for width, height in ASCII:
        frames = read(video, width, height).astype(np.uint16)
        letters = RAMP[(frames * (len(RAMP) - 1) + 127) // 255]
        breaks = np.full((*letters.shape[:2], 1), ord("\n"), dtype=np.uint8)
        breaks[:, -1] = ord("\f")
        body = np.concatenate([letters, breaks], axis=2).tobytes()[:-1]
        save(f"ascii-{width}x{height}", body, sets, kind="text", width=width, height=height)
    for width, height in BRAILLE:
        lit = read(video, width * 2, height * 4) > 127
        cells = np.einsum("fyrxc,rc->fyx", lit.reshape(-1, height, 4, width, 2), DOTS)
        body = as_text([[map(chr, line) for line in frame] for frame in cells + 0x2800])
        save(f"braille-{width}x{height}", body, sets, kind="text", width=width, height=height)
    info = {"title": "Bad Apple!!", "fps": FPS, "frames": count,
            "seconds": round(count / FPS, 3), "sets": sets}
    (DATA / "meta.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
