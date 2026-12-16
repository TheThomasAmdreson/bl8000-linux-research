#!/usr/bin/env python3
"""Decode MT6877 SCPSYS domain/ops tables from the exact BL8000 Image."""

from __future__ import annotations

import argparse
import hashlib
import struct
from pathlib import Path


IMAGE_SHA256 = "d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35"
IMAGE_BASE = 0xFFFFFF8008080000
SYSS_VA = 0xFFFFFF8009E06B98
SYSS_COUNT = 21
SYSS_STRIDE = 0x28
OPS_COUNT = 5
ALLOW_VA = 0xFFFFFF8009E05AD0


def sign_extend(value: int, bits: int) -> int:
    sign = 1 << (bits - 1)
    return (value & (sign - 1)) - (value & sign)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    image = args.image.read_bytes()
    digest = hashlib.sha256(image).hexdigest()
    if digest != IMAGE_SHA256:
        raise SystemExit(f"Image SHA-256 mismatch: {digest}")

    def offset(va: int, size: int) -> int:
        result = va - IMAGE_BASE
        if result < 0 or result + size > len(image):
            raise SystemExit(f"VA out of Image bounds: {va:#x}+{size:#x}")
        return result

    print(f"# Image SHA-256: {digest}")
    print(f"# syss VA: {SYSS_VA:#018x}; count: {SYSS_COUNT}; stride: {SYSS_STRIDE:#x}")
    allow_table_off = offset(ALLOW_VA, SYSS_COUNT * 4)
    allow_values = struct.unpack_from("<" + "I" * SYSS_COUNT, image, allow_table_off)
    print(f"# allow[] VA: {ALLOW_VA:#018x}; values: {','.join(map(str, allow_values))}")
    print("domain_index\tname\tallowed\tstatus_mask\tstatus_ofs\tstatus2_ofs\tsram_pdn\tsram_ack\tbus_mask\tops_va\top_index\tcfi_va\tbody_va")
    for index in range(SYSS_COUNT):
        va = SYSS_VA + index * SYSS_STRIDE
        off = offset(va, SYSS_STRIDE)
        name_va = struct.unpack_from("<Q", image, off)[0]
        mask = struct.unpack_from("<I", image, off + 8)[0]
        status, status2, sram, ack, bus = struct.unpack_from("<iiiii", image, off + 0x0C)
        ops_va = struct.unpack_from("<Q", image, off + 0x20)[0]
        name_off = offset(name_va, 1)
        end = image.find(b"\0", name_off)
        if end < 0:
            raise SystemExit(f"unterminated domain name at {name_va:#x}")
        name = image[name_off:end].decode("ascii")
        ops_off = offset(ops_va, OPS_COUNT * 8)
        for slot_index, (slot,) in enumerate(
            struct.iter_unpack("<Q", image[ops_off:ops_off + OPS_COUNT * 8])
        ):
            cfi_off = offset(slot, 4)
            instruction = struct.unpack_from("<I", image, cfi_off)[0]
            if instruction & 0xFC000000 != 0x14000000:
                raise SystemExit(f"ops slot {slot:#x} is not an AArch64 B thunk")
            body_va = slot + (sign_extend(instruction & 0x03FFFFFF, 26) << 2)
            print(
                f"{index}\t{name}\t{allow_values[index]}\t{mask:#010x}\t{status:#x}\t{status2:#x}\t"
                f"{sram}\t{ack}\t{bus:#x}\t{ops_va:#018x}\t{slot_index}\t"
                f"{slot:#018x}\t{body_va:#018x}"
            )


if __name__ == "__main__":
    main()
