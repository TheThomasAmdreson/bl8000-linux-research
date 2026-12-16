#!/usr/bin/env python3
"""List aligned AArch64 ADRP instructions resolving to one virtual page."""

import argparse
import hashlib
import struct
from pathlib import Path


def sign_extend(value, bits):
    sign = 1 << (bits - 1)
    return (value ^ sign) - sign


def decode_adrp(word, pc):
    if word & 0x9F000000 != 0x90000000:
        return None
    immlo = (word >> 29) & 0x3
    immhi = (word >> 5) & 0x7FFFF
    imm21 = sign_extend((immhi << 2) | immlo, 21)
    return (pc & ~0xFFF) + (imm21 << 12), word & 0x1F


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--base-va", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--end-offset", type=lambda value: int(value, 0), required=True)
    parser.add_argument("--target-page", type=lambda value: int(value, 0), required=True)
    parser.add_argument(
        "--target-offset", type=lambda value: int(value, 0), action="append", default=[]
    )
    args = parser.parse_args()

    data = args.image.read_bytes()
    limit = min(args.end_offset, len(data)) & ~3
    print(f"image={args.image}")
    print(f"sha256={hashlib.sha256(data).hexdigest()}")
    print(f"base_va=0x{args.base_va:x} scanned_offsets=[0,0x{limit:x})")
    print(f"target_page=0x{args.target_page:x}")
    hits = []
    for offset in range(0, limit, 4):
        word = struct.unpack_from("<I", data, offset)[0]
        pc = args.base_va + offset
        decoded = decode_adrp(word, pc)
        if decoded and decoded[0] == args.target_page:
            hits.append((offset, pc, word, decoded[1]))
    print(f"adrp_page_hits={len(hits)}")
    target_offsets = set(args.target_offset)
    refs = []
    address_refs = []
    for offset, pc, word, reg in hits:
        base_reg = reg
        base_off = 0
        for delta in range(4, 24, 4):
            next_offset = offset + delta
            if next_offset >= limit:
                break
            next_word = struct.unpack_from("<I", data, next_offset)[0]
            # ADD (immediate), 32- or 64-bit, using the current page base.
            if next_word & 0x7F000000 == 0x11000000:
                rn = (next_word >> 5) & 0x1F
                if rn == base_reg:
                    imm = (next_word >> 10) & 0xFFF
                    if next_word & (1 << 22):
                        imm <<= 12
                    base_reg = next_word & 0x1F
                    base_off += imm
                    if base_off in target_offsets:
                        address_refs.append((pc, offset, delta, next_word, base_off, base_reg))
                    continue
            # Load/store unsigned immediate; account for its access-size scale.
            if next_word & 0x3B000000 == 0x39000000:
                rn = (next_word >> 5) & 0x1F
                if rn == base_reg:
                    size = (next_word >> 30) & 0x3
                    displacement = ((next_word >> 10) & 0xFFF) << size
                    effective = base_off + displacement
                    if effective in target_offsets:
                        refs.append((pc, offset, delta, next_word, effective, rn))
                    break
    print(f"target_offsets={','.join(f'0x{x:x}' for x in sorted(target_offsets))}")
    print(f"matched_page_relative_address_materializations={len(address_refs)}")
    for pc, offset, delta, word, effective, reg in address_refs:
        print(
            f"adrp_va=0x{pc:x} file=0x{offset:x} add_va=0x{pc + delta:x} "
            f"word=0x{word:08x} result=x{reg} effective_offset=0x{effective:x}"
        )
    print(f"matched_page_relative_memory_refs={len(refs)}")
    for pc, offset, delta, word, effective, rn in refs:
        opc = (word >> 22) & 0x3
        access = "store" if opc == 0 else "load" if opc == 1 else f"opc{opc}"
        print(
            f"adrp_va=0x{pc:x} file=0x{offset:x} access_va=0x{pc + delta:x} "
            f"word=0x{word:08x} {access} base=x{rn} effective_offset=0x{effective:x}"
        )


if __name__ == "__main__":
    main()
