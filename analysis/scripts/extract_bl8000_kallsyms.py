#!/usr/bin/env python3
"""Decode the CONFIG_KALLSYMS data from the saved ARM64 Image."""

import argparse
import hashlib
import struct
from pathlib import Path


def align(value: int, alignment: int) -> int:
    return (value + alignment - 1) & ~(alignment - 1)


def u16s(data: bytes, offset: int, count: int) -> list[int]:
    return list(struct.unpack_from("<" + "H" * count, data, offset))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--address-table-offset", type=lambda x: int(x, 0), default=0x1202400)
    parser.add_argument("--symbol-count", type=int, default=168096)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--lookup", type=lambda x: int(x, 0), action="append", default=[])
    parser.add_argument("--match", action="append", default=[])
    parser.add_argument("--range", nargs=2, type=lambda x: int(x, 0), action="append", default=[])
    args = parser.parse_args()

    data = args.image.read_bytes()
    addresses_offset = args.address_table_offset
    count = args.symbol_count
    count_offset = addresses_offset + count * 8
    observed_count = struct.unpack_from("<I", data, count_offset)[0]
    if observed_count != count:
        raise SystemExit(f"symbol-count mismatch: expected {count}, saw {observed_count}")

    # scripts/kallsyms.c emits each generated table into the aligned rodata
    # area. The observed arm64 tables use 256-byte boundaries.
    names_offset = align(count_offset + 4, 256)
    cursor = names_offset
    name_offsets = []
    for _ in range(count):
        name_offsets.append(cursor)
        length = data[cursor]
        cursor += length + 1
        if cursor > len(data):
            raise SystemExit("compressed name table runs past Image")
    names_end = cursor
    marker_count = (count + 255) // 256
    markers_offset = align(names_end, 256)
    marker_values = struct.unpack_from("<" + "Q" * marker_count,
                                       data, markers_offset)
    expected_markers = []
    cursor = names_offset
    for i in range(count):
        if i % 256 == 0:
            expected_markers.append(cursor - names_offset)
        cursor += data[cursor] + 1
    if tuple(expected_markers) != marker_values:
        raise SystemExit("kallsyms marker table does not match decoded name offsets")

    token_table_offset = align(markers_offset + marker_count * 8, 256)
    tokens = []
    cursor = token_table_offset
    for _ in range(256):
        end = data.find(b"\0", cursor)
        if end < 0:
            raise SystemExit("unterminated kallsyms token table")
        tokens.append(data[cursor:end])
        cursor = end + 1
    index_offset = cursor
    token_index = u16s(data, index_offset, 256)
    if not all(left <= right for left, right in zip(token_index, token_index[1:])):
        raise SystemExit("kallsyms token index is not monotonic")
    if any(offset >= cursor - token_table_offset for offset in token_index):
        raise SystemExit("kallsyms token index points outside token table")

    symbols = []
    for i, name_offset in enumerate(name_offsets):
        cursor = name_offset
        length = data[cursor]
        cursor += 1
        codes = data[cursor:cursor + length]
        expanded = b"".join(tokens[code] for code in codes)
        name = expanded[1:].decode("ascii", errors="replace")
        address = struct.unpack_from("<Q", data, addresses_offset + i * 8)[0]
        symbols.append((address, name))

    selected = [(address, name) for address, name in symbols
                if "pwm" in name.lower() and any(token in name.lower()
                                                  for token in ("disp", "mtk", "src"))]
    for term in args.match:
        selected.extend((address, name) for address, name in symbols
                        if term.lower() in name.lower())
    selected = sorted(set(selected))
    lines = [
        f"image={args.image}",
        f"sha256={hashlib.sha256(data).hexdigest()}",
        f"symbols={count}",
        f"addresses_offset=0x{addresses_offset:x}",
        f"names_offset=0x{names_offset:x}",
        f"names_end=0x{names_end:x}",
        f"markers_offset=0x{markers_offset:x}",
        f"markers_match_recomputed_offsets={marker_values == tuple(expected_markers)}",
        f"token_table_offset=0x{token_table_offset:x}",
        f"token_index_offset=0x{index_offset:x}",
        f"token_table_bytes={index_offset - token_table_offset}",
        "",
    ]
    lines.extend(f"0x{address:016x} 0x{address - 0xffffff8008080000:08x} {name}"
                 for address, name in selected)
    if args.lookup:
        by_address = sorted(symbols)
        lines.append("\nnearest_symbols:")
        for target in args.lookup:
            exact = [item for item in by_address if item[0] == target]
            prior = [item for item in by_address if item[0] < target]
            later = [item for item in by_address if item[0] > target]
            lines.append(f"target=0x{target:016x}")
            if exact:
                lines.append("  exact_symbols:")
                lines.extend(f"    0x{address:016x} {name}"
                             for address, name in exact)
            if prior:
                address, name = prior[-1]
                lines.append(f"  prior=0x{address:016x} {name}")
            if later:
                address, name = later[0]
                lines.append(f"  next=0x{address:016x} {name}")
    if args.range:
        lines.append("\nsymbol_ranges:")
        for start, stop in args.range:
            lines.append(f"range=0x{start:016x}..0x{stop:016x}")
            lines.extend(f"  0x{address:016x} {name}" for address, name in sorted(symbols)
                         if start <= address < stop)
    result = "\n".join(lines) + "\n"
    if args.output:
        args.output.write_text(result)
    print(result, end="")


if __name__ == "__main__":
    main()
