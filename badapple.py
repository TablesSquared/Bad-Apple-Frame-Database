"""Read, play and export the Bad Apple!! data. Needs Python 3.9 or newer and nothing else.

    python badapple.py info
    python badapple.py play [--as ascii-80x30]
    python badapple.py export bits-160x120 out/ [--every 30]
"""
import argparse
import gzip
import json
import struct
import sys
import time
import zlib
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def meta():
    return json.loads((DATA / "meta.json").read_text(encoding="utf-8"))


def text_frames(name):
    """Every frame of an `ascii-` or `braille-` set as one string with line breaks."""
    text = gzip.decompress((DATA / f"{name}.txt.gz").read_bytes()).decode("utf-8")
    return text.split("\f")


def raw_frames(name):
    """Yields every frame of a `bits-` or `gray-` set as the bytes the README describes."""
    size = meta()["sets"][name]["frame_bytes"]
    with gzip.open(DATA / f"{name}.bin.gz") as file:
        while frame := file.read(size):
            yield frame


def pixels(name):
    """Yields every frame of a `bits-` or `gray-` set as rows of 0 to 255."""
    info = meta()["sets"][name]
    depth = info["bits_per_pixel"]
    per_byte, top = 8 // depth, (1 << depth) - 1
    # [cheesecake] one lookup per byte instead of one shift per pixel
    table = [
        bytes(((byte >> (8 - depth * (i + 1))) & top) * 255 // top for i in range(per_byte))
        for byte in range(256)
    ]
    stride = info["width"] // per_byte
    for frame in raw_frames(name):
        yield [
            b"".join(table[byte] for byte in frame[at : at + stride])
            for at in range(0, len(frame), stride)
        ]


def png(rows):
    """A gray PNG of rows of 0 to 255."""

    def chunk(kind, body):
        return (
            struct.pack(">I", len(body)) + kind + body
            + struct.pack(">I", zlib.crc32(kind + body))
        )

    head = struct.pack(">IIBBBBB", len(rows[0]), len(rows), 8, 0, 0, 0, 0)
    body = zlib.compress(b"".join(b"\0" + row for row in rows))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", body) + chunk(b"IEND", b"")


def play(name):
    fps, frames = meta()["fps"], text_frames(name)
    sys.stdout.reconfigure(encoding="utf-8")
    start = time.perf_counter()
    sys.stdout.write("\x1b[2J\x1b[?25l")
    try:
        while (at := int((time.perf_counter() - start) * fps)) < len(frames):
            sys.stdout.write("\x1b[H" + frames[at])
            sys.stdout.flush()
            time.sleep(max(0, start + (at + 1) / fps - time.perf_counter()))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h\n")


def export(name, folder, every):
    folder.mkdir(parents=True, exist_ok=True)
    is_text = meta()["sets"][name]["kind"] == "text"
    count = 0
    for i, frame in enumerate(text_frames(name) if is_text else pixels(name)):
        if i % every:
            continue
        file = folder / f"frame_{i:04d}.{'txt' if is_text else 'png'}"
        if is_text:
            file.write_text(frame, encoding="utf-8", newline="\n")
        else:
            file.write_bytes(png(frame))
        count += 1
    print(f"{count} files in {folder}")


def main():
    sets = meta()["sets"]
    texts = [name for name, info in sets.items() if info["kind"] == "text"]
    parser = argparse.ArgumentParser(description="Read, play and export the Bad Apple!! data.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("info", help="list the sets")
    show = commands.add_parser("play", help="play in the terminal, without sound")
    show.add_argument("--as", dest="name", choices=texts, default="ascii-80x30")
    out = commands.add_parser("export", help="one PNG or TXT file for each frame")
    out.add_argument("name", choices=sets)
    out.add_argument("folder", type=Path)
    out.add_argument("--every", type=int, default=1, help="take every n-th frame only")
    args = parser.parse_args()
    if args.command == "play":
        play(args.name)
    elif args.command == "export":
        export(args.name, args.folder, max(1, args.every))
    else:
        for name, info in sets.items():
            print(f"{name:16} {info['width']}x{info['height']} {info['kind']}")


if __name__ == "__main__":
    main()
