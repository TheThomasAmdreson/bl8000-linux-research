#!/usr/bin/env python3
"""Locate ARM64 relative __bug_table entries for exact Image BRK addresses."""

import argparse
import hashlib
import struct
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--base", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--target", type=lambda value: int(value, 0), action="append", required=True)
    args = parser.parse_args()

    data = args.image.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    print(f"image={args.image}")
    print(f"sha256={digest}")
    print("entry_format=relative-s32 address displacement; optional verbose fields absent; u16 flags")
    for target in args.target:
        hits = []
        for offset in range(0, len(data) - 5, 4):
            displacement = struct.unpack_from("<i", data, offset)[0]
            if (args.base + offset + displacement) & 0xFFFFFFFFFFFFFFFF == target:
                flags = struct.unpack_from("<H", data, offset + 4)[0]
                hits.append((offset, flags, data[offset:offset + 6].hex()))
        print(f"target=0x{target:016x}")
        if not hits:
            print("  matches=none")
        for offset, flags, raw in hits:
            print(f"  file_offset=0x{offset:x} flags=0x{flags:04x} raw={raw}")


if __name__ == "__main__":
    main()
