#!/usr/bin/env python3
"""Recover literal DSI writes from Ghidra C pseudocode and the stock Image."""

import argparse
import bisect
import re
from pathlib import Path

BASE = 0xFFFFFF8008080000
CALL_RE = re.compile(r"FUN_(ffffff8008788c88|ffffff8008788e7c)\((.*?);", re.S)
ADDR_RE = re.compile(r"&(?:DAT|LAB)_([0-9a-fA-F]{16})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", type=Path)
    ap.add_argument("decomp", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()

    image = args.image.read_bytes()
    text = args.decomp.read_text(errors="replace")
    markers = list(re.finditer(r"^// ===== (.*?) =====$", text, re.M))
    marker_starts = [marker.start() for marker in markers]
    rows = []
    misses = []
    for match in CALL_RE.finditer(text):
        body = match.group(2)
        address_match = ADDR_RE.search(body)
        length_match = re.search(r",\s*(0x[0-9a-fA-F]+|\d+)\s*\)", body)
        if not address_match or not length_match:
            misses.append(body.replace("\n", " ")[:180])
            continue
        address = int(address_match.group(1), 16)
        offset = address - BASE
        length = int(length_match.group(1), 0)
        if offset < 0 or offset + length > len(image):
            misses.append(f"out of file range address=0x{address:x} len={length}")
            continue
        marker_index = bisect.bisect_right(marker_starts, match.start()) - 1
        func = markers[marker_index].group(1) if marker_index >= 0 else "unknown"
        kind = "generic_write" if match.group(1).endswith("c88") else "dcs_write_buffer"
        payload = image[offset:offset + length]
        rows.append((func, kind, address, offset, length, payload.hex()))

    out = [
        f"image={args.image}",
        f"image_sha256={__import__('hashlib').sha256(image).hexdigest()}",
        f"decompilation={args.decomp}",
        f"address_base=0x{BASE:016x}",
        f"decoded_writes={len(rows)}",
        f"unresolved_write_calls={len(misses)}",
        "function\ttransport\tlinked_address\timage_offset\tlength\tbytes_hex",
    ]
    out.extend(f"{func}\t{kind}\t0x{address:016x}\t0x{offset:x}\t{length}\t{payload}"
               for func, kind, address, offset, length, payload in rows)
    if misses:
        out.extend(("", "unresolved:"))
        out.extend(misses)
    args.output.write_text("\n".join(out) + "\n")
    print(f"decoded {len(rows)} writes; unresolved {len(misses)}; saved {args.output}")


if __name__ == "__main__":
    main()
