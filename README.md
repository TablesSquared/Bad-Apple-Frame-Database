# Bad Apple Database

Every frame of the Bad Apple!! film as ready-made data: bitmaps, gray levels, ASCII and braille. 6572 frames at 30 per second, 219 seconds.

| File in `data/` | Size | One frame |
|---|---|---|
| `bits-480x360.bin.gz` | 6.2 MB | 21600 bytes |
| `bits-160x120.bin.gz` | 1.4 MB | 2400 bytes |
| `bits-128x64.bin.gz` | 0.7 MB | 1024 bytes, stretched to fill a 128x64 OLED |
| `bits-64x48.bin.gz` | 0.4 MB | 384 bytes |
| `gray-160x120.bin.gz` | 5.5 MB | 9600 bytes |
| `ascii-80x30.txt.gz` | 1.2 MB | 30 lines of 80 |
| `ascii-160x60.txt.gz` | 3.0 MB | 60 lines of 160 |
| `braille-80x30.txt.gz` | 1.5 MB | 30 lines of 80, 160x120 dots |

`data/meta.json` lists the same in a form programs can read.

## Formats

- All files are gzip. Unpacked, the frames follow each other without a header.
- `bits`: 1 bit for each pixel, 1 is white. Rows go from top to bottom, and the highest bit of a byte is the leftmost pixel.
- `gray`: 4 bits for each pixel, 0 is black and 15 is white. The high half of a byte is the left pixel.
- `ascii` and `braille`: UTF-8 text. Lines end with `\n`, and frames are separated by a form feed (`\f`). The ASCII letters from dark to bright are ` .:-=+*#%@`.
- Frame `n` belongs at `n / 30` seconds.

## Use

Python 3.9 or newer, no packages:

```
python badapple.py info
python badapple.py play
python badapple.py play --as braille-80x30
python badapple.py export bits-160x120 out/ --every 30
```

`export` writes one PNG or TXT file for each frame. In code:

```python
import badapple

frames = badapple.text_frames("ascii-80x30")  # list of strings
for rows in badapple.pixels("bits-160x120"):  # rows of 0 or 255
    ...
```

In a browser:

```js
const packed = await fetch("data/bits-160x120.bin.gz");
const stream = packed.body.pipeThrough(new DecompressionStream("gzip"));
const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
const frame = (n) => bytes.subarray(n * 2400, (n + 1) * 2400);
```

## Other sizes

Add a size to the lists at the top of `build.py` and run `python build.py badapple.mp4`. It needs ffmpeg, numpy and your own copy of the video. Widths must divide by 8.

## Credits

The film is a fan work by Anira. The song is Masayoshi Minoshima's arrangement for Alstroemeria Records, sung by nomico, of a theme by ZUN from Touhou Project. This repository holds neither the video nor the song. The frames belong to their creators, so check with them before you publish or sell something made with this data.
