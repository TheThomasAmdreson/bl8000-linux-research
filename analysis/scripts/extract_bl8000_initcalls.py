#!/usr/bin/env python3
"""Extract stock BL8000 initcall descriptors from the exact ARM64 Image."""

import argparse
from collections import Counter
import hashlib
import re
import struct
from pathlib import Path


BASE = 0xFFFFFF8008080000
ADDRS = 0x1202400
COUNT = 168096


def align(value, amount):
    return (value + amount - 1) & ~(amount - 1)


def parse_symbols(image):
    data = image.read_bytes()
    count_offset = ADDRS + COUNT * 8
    if struct.unpack_from("<I", data, count_offset)[0] != COUNT:
        raise ValueError("KALLSYMS symbol count mismatch")
    names_offset = align(count_offset + 4, 256)
    # Find the compressed names end by walking exactly COUNT length-prefixed names.
    cursor = names_offset
    name_offsets = []
    for _ in range(COUNT):
        name_offsets.append(cursor)
        cursor += data[cursor] + 1
    names_end = cursor
    marker_offset = align(names_end, 256)
    marker_count = (COUNT + 255) // 256
    expected = []
    cursor = names_offset
    for i in range(COUNT):
        if i % 256 == 0:
            expected.append(cursor - names_offset)
        cursor += data[cursor] + 1
    markers = struct.unpack_from("<" + "Q" * marker_count, data, marker_offset)
    if tuple(expected) != markers:
        raise ValueError("KALLSYMS marker validation failed")
    token_table_offset = align(marker_offset + marker_count * 8, 256)
    tokens = []
    cursor = token_table_offset
    for _ in range(256):
        end = data.find(b"\0", cursor)
        if end < 0:
            raise ValueError("unterminated KALLSYMS token")
        tokens.append(data[cursor:end])
        cursor = end + 1
    symbols = []
    for i, name_offset in enumerate(name_offsets):
        size = data[name_offset]
        encoded = data[name_offset + 1:name_offset + 1 + size]
        name = b"".join(tokens[b] for b in encoded)[1:].decode("ascii", "replace")
        address = struct.unpack_from("<Q", data, ADDRS + 8 * i)[0]
        symbols.append((address, name))
    return data, sorted(symbols)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data, symbols = parse_symbols(args.image)
    names = re.compile(r"^__initcall_(\d+)_(\d+)_(.+)$")
    levels = ("early", "rootfs", "0", "1s", "1", "2s", "2", "3s", "3",
              "4s", "4", "5s", "5", "6s", "6", "7s", "7", "con",
              "security")
    entries = []
    for address, name in symbols:
        match = names.match(name)
        if not match:
            continue
        offset = address - BASE
        if offset < 0 or offset + 8 > len(data):
            continue
        callback = struct.unpack_from("<Q", data, offset)[0]
        if callback < BASE or callback >= BASE + len(data):
            continue
        prior = [item for item in symbols if item[0] <= callback]
        nearest_address, nearest_name = prior[-1] if prior else (0, "?")
        unique_id, duplicate_id, tail = match.groups()
        level = next((candidate for candidate in levels
                      if tail.endswith(candidate)), "unresolved")
        function = tail[:-len(level)] if level != "unresolved" else tail
        entries.append((address, level, unique_id, duplicate_id, function,
                        callback, callback - nearest_address, nearest_name))
    entries.sort()
    level_counts = Counter(row[1] for row in entries)
    level_order = ("early", "0", "1", "1s", "2", "2s", "3", "3s",
                   "4", "4s", "5", "5s", "rootfs", "6", "6s", "7",
                   "7s", "con", "security", "unresolved")
    lines = [
        "# Stock BL8000 initcall descriptor extraction",
        "",
        f"Image: `{args.image}`",
        f"SHA-256: `{hashlib.sha256(data).hexdigest()}`",
        f"KALLSYMS symbols validated: `{len(symbols)}`; records decoded: `{len(entries)}`",
        "",
        "The descriptor symbols encode a generated unique id, a duplicate id, callback name and initcall-level suffix (e.g. `early`, `1`, `2s`, `6`, `7s`, `con`, `security`). The script infers level from the recognized suffix; rows marked `unresolved` require manual review. The first u64 at each descriptor is recorded as its callback pointer. `nearest KALLSYMS` is only the greatest symbol address not above that pointer; the `+offset` is retained and must not be silently treated as a function-entry match. Address order is the observed linked descriptor order, but level boundaries still need explicit validation against linker section layout. CFI jump-table symbols are kept as targets when present.",
        "",
        "| descriptor Image offset | level | generated id / duplicate id | callback name | callback VA | nearest KALLSYMS + delta |",
        "|---:|---:|---|---:|---|",
    ]
    lines[lines.index("|---:|---:|---|---:|---|")] = "|---:|---:|---|---|---:|---|"
    lines.insert(8, "Observed descriptor counts by linker level: " + ", ".join(
        f"`{level}`={level_counts[level]}" for level in level_order if level_counts[level]))
    lines.insert(9, "")
    for addr, level, unique_id, duplicate_id, function, callback, delta, target in entries:
        lines.append(f"| `0x{addr - BASE:08x}` | `{level}` | `{unique_id}` / `{duplicate_id}` | `{function}` | `0x{callback:016x}` | `{target} + 0x{delta:x}` |")
    output = "\n".join(lines) + "\n"
    if args.output:
        args.output.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
