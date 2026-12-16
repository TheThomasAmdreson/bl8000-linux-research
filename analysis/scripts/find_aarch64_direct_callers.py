#!/usr/bin/env python3
"""Find direct AArch64 BL instructions to a KALLSYMS-named Image address.

This is a bounded byte-level census, not a substitute for control-flow analysis:
the caller candidates must be checked as instructions and assigned to function
bodies before being reported as confirmed references.
"""

import argparse
import hashlib
import struct
from pathlib import Path


IMAGE_BASE = 0xFFFFFF8008080000
KALLSYMS_ADDRESSES_OFFSET = 0x1202400
KALLSYMS_COUNT = 168096


def align(value: int, alignment: int) -> int:
    return (value + alignment - 1) & ~(alignment - 1)


def decode_symbols(data: bytes):
    count = KALLSYMS_COUNT
    addr_off = KALLSYMS_ADDRESSES_OFFSET
    observed = struct.unpack_from("<I", data, addr_off + count * 8)[0]
    if observed != count:
        raise ValueError(f"KALLSYMS count mismatch: {observed}")
    names_off = align(addr_off + count * 8 + 4, 256)
    cursor = names_off
    compressed = []
    for _ in range(count):
        length = data[cursor]
        cursor += 1
        compressed.append(data[cursor:cursor + length])
        cursor += length
    markers_off = align(cursor, 256)
    marker_count = (count + 255) // 256
    markers = struct.unpack_from("<" + "Q" * marker_count, data, markers_off)
    offsets = []
    cursor = names_off
    for i in range(count):
        if i % 256 == 0:
            offsets.append(cursor - names_off)
        cursor += data[cursor] + 1
    if tuple(offsets) != markers:
        raise ValueError("KALLSYMS marker table mismatch")
    tokens_off = align(markers_off + marker_count * 8, 256)
    tokens = []
    cursor = tokens_off
    for _ in range(256):
        end = data.index(0, cursor)
        tokens.append(data[cursor:end])
        cursor = end + 1
    symbols = []
    for i, codes in enumerate(compressed):
        expanded = b"".join(tokens[code] for code in codes)
        symbol_type = expanded[:1].decode("ascii", "replace")
        name = expanded[1:].decode("ascii", "replace")
        address = struct.unpack_from("<Q", data, addr_off + i * 8)[0]
        symbols.append((address - IMAGE_BASE, address, symbol_type, name))
    return sorted(symbols)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("target", help="KALLSYMS name or virtual address")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = args.image.read_bytes()
    symbols = decode_symbols(data)
    try:
        target_address = int(args.target, 0)
    except ValueError:
        target_address = None
    matches = [s for s in symbols
               if s[3] == args.target or (target_address is not None and s[1] == target_address)]
    if len(matches) != 1:
        raise SystemExit(f"expected one target symbol, found {len(matches)}")
    target_off, target_va, _, target_name = matches[0]
    hits = []
    # Image instruction words are little-endian and 4-byte aligned. Keep the
    # scan before the KALLSYMS address table; this still includes rodata/data,
    # so candidates are explicitly labelled pending instruction validation.
    scan_end = KALLSYMS_ADDRESSES_OFFSET
    for off in range(0, scan_end - 3, 4):
        word = struct.unpack_from("<I", data, off)[0]
        if word & 0xFC000000 != 0x94000000:
            continue
        imm26 = word & 0x03FFFFFF
        if imm26 & 0x02000000:
            imm26 -= 0x04000000
        if off + (imm26 << 2) == target_off:
            hits.append((off, word))

    starts = [s for s in symbols if s[0] < scan_end]
    rows = [
        f"image={args.image}",
        f"image_sha256={hashlib.sha256(data).hexdigest()}",
        f"target={target_name}",
        f"target_va=0x{target_va:016x}",
        f"target_file_offset=0x{target_off:x}",
        f"scan_file_range=0x0..0x{scan_end:x}",
        f"direct_bl_candidates={len(hits)}",
        "coverage=all aligned words before kallsyms address table; data bytes can produce false positives",
        "",
    ]
    for off, word in hits:
        owner = None
        next_symbol = None
        for i, symbol in enumerate(starts):
            if symbol[0] <= off:
                owner = symbol
            else:
                next_symbol = symbol
                break
        owner_txt = (f"0x{owner[1]:016x} {owner[2]} {owner[3]}" if owner else "unknown")
        next_txt = (f"0x{next_symbol[1]:016x} {next_symbol[2]} {next_symbol[3]}" if next_symbol else "unknown")
        rows.append(f"file_offset=0x{off:08x} instruction=0x{word:08x} owner_candidate={owner_txt} next_symbol={next_txt}")
    output = "\n".join(rows) + "\n"
    if args.output:
        args.output.write_text(output)
    print(output, end="")


if __name__ == "__main__":
    main()
