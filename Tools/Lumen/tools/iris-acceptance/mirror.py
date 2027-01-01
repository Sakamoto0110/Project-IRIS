"""Package existing Pixie framebuffer PNGs as one lossless, tick-timed APNG."""
import argparse
import json
from pathlib import Path
import re
import struct
import zlib

from routes import HZ

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def chunk(tag, payload=b""):
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(payload, zlib.crc32(tag)))


def blocks(data):
    if not data.startswith(SIGNATURE):
        raise ValueError("Invalid PNG signature")
    position = len(SIGNATURE)
    while position < len(data):
        count, tag = struct.unpack_from(">I4s", data, position)
        end = position + 8 + count
        payload = data[position + 8:end]
        checksum = struct.unpack_from(">I", data, end)[0]
        if zlib.crc32(payload, zlib.crc32(tag)) != checksum:
            raise ValueError(f"Corrupt {tag!r} chunk")
        position = end + 4
        yield tag, payload


def framebuffer(data):
    # Pixie's EncodePng emits exactly these chunks, one RGBA8 frame each.
    parts = list(blocks(data))
    if [tag for tag, _ in parts] != [b"IHDR", b"IDAT", b"IEND"]:
        raise ValueError("Expected a Pixie framebuffer PNG")
    header, compressed = parts[0][1], parts[1][1]
    w, h = struct.unpack_from(">II", header)
    if header[8:] != bytes([8, 6, 0, 0, 0]) or not 0 < w <= 16384 or not 0 < h <= 16384:
        raise ValueError("Expected a non-interlaced RGBA8 framebuffer")
    # The engine uses stored deflate blocks. Recompress the exact scanlines
    # without changing a pixel, resampling time or requiring an external codec.
    size = h * (4 * w + 1)
    codec = zlib.decompressobj()
    scanlines = codec.decompress(compressed, size + 1)
    if len(scanlines) != size or not codec.eof or codec.unused_data:
        raise ValueError("Truncated or oversized PNG data")
    return header, zlib.compress(scanlines, level=3)


def encode(output, frames, load):
    if len(frames) < 2:
        raise ValueError("A mirror sequence needs at least two frames")
    delays = [b["tick"] - a["tick"] for a, b in zip(frames, frames[1:])]
    if not all(isinstance(t, int) and 1 <= t <= 65535 for t in delays):
        raise ValueError("Capture ticks must increase")
    delays.append(delays[-1])
    sequence = 0
    for i, (frame, delay) in enumerate(zip(frames, delays)):
        header, data = framebuffer(load(frame["file"]))
        if i == 0:
            expected = header
            output.write(SIGNATURE)
            output.write(chunk(b"IHDR", expected))
            output.write(chunk(b"acTL", struct.pack(">II", len(frames), 0)))
        elif header != expected:
            raise ValueError("The framebuffer changed during the mirror sequence")
        # Full frame, top left, source replacement. Retain the final frame for
        # the last observed interval before looping to the start.
        output.write(chunk(b"fcTL", struct.pack(">I", sequence) + header[:8]
                           + struct.pack(">IIHHBB", 0, 0, delay, HZ, 0, 0)))
        sequence += 1
        if i == 0:
            output.write(chunk(b"IDAT", data))
        else:
            output.write(chunk(b"fdAT", struct.pack(">I", sequence) + data))
            sequence += 1
    output.write(chunk(b"IEND"))


def package(captures, frames, destination):
    def load(name):
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.png", name):
            raise ValueError("Expected a plain capture filename")
        return (captures / name).read_bytes()

    with destination.open("xb") as output:
        encode(output, frames, load)
    return {"file": destination.name, "frames": len(frames), "bytes": destination.stat().st_size,
            "firstTick": frames[0]["tick"], "lastTick": frames[-1]["tick"], "ticksPerSecond": HZ}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, required=True, help="Evidence directory containing run.json")
    args = parser.parse_args()
    summary = json.loads((args.run / "run.json").read_text(encoding="utf-8"))
    case = next((case for case in summary["cases"] if case["case"] == "07-reflection"), None)
    if not case:
        parser.error("This run contains no mirror case")
    if "burst" in case:
        captures = args.run / case["case"] / "captures"
        frames = case["burst"]
    else:
        captures = args.run / "captures"
        frames = [f for f in case["captures"] if "-seq-" in f["file"]]
    if len(frames) < 2:
        parser.error("This run contains stills only")
    destination = args.run / "mirror.apng"
    print(json.dumps(package(captures, frames, destination), indent=2))


if __name__ == "__main__":
    main()
