#!/usr/bin/env python3
"""Disassemble the factory USB boost callbacks from a flat ARM64 Image."""

import argparse
import hashlib
import subprocess
from pathlib import Path


IMAGE_BASE = 0xFFFFFF8008080000
EXPECTED_IMAGE_SHA256 = "d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35"
CALLBACKS = (
    ("freq_hold", 0xFFFFFF8008BA6FF0, 0x64),
    ("freq_release", 0xFFFFFF8008BA7054, 0x54),
    ("core_hold", 0xFFFFFF8008BA70A8, 0x24),
    ("core_release", 0xFFFFFF8008BA70CC, 0x24),
    ("vcorefs_hold", 0xFFFFFF8008BA70F0, 0x24),
    ("vcorefs_release", 0xFFFFFF8008BA7114, 0x24),
)
CFI_TRAMPOLINES = (
    ("freq_hold", 0xFFFFFF800925E5E4, 0xFFFFFF8008BA6FF0),
    ("freq_release", 0xFFFFFF800925E5EC, 0xFFFFFF8008BA7054),
    ("core_hold", 0xFFFFFF800925E5F0, 0xFFFFFF8008BA70A8),
    ("core_release", 0xFFFFFF800925E5F8, 0xFFFFFF8008BA70CC),
    ("vcorefs_hold", 0xFFFFFF800925E5F4, 0xFFFFFF8008BA70F0),
    ("vcorefs_release", 0xFFFFFF800925E5E8, 0xFFFFFF8008BA7114),
)


def branch_target(address: int, code: bytes) -> int:
    instruction = int.from_bytes(code, "little")
    if instruction >> 26 != 0b000101:
        raise RuntimeError(f"0x{address:x}: expected an AArch64 unconditional B instruction")
    immediate = instruction & 0x03FFFFFF
    if immediate & 0x02000000:
        immediate -= 0x04000000
    return address + (immediate << 2)


def disassemble(name: str, address: int, code: bytes) -> list[str]:
    byte_input = "\n".join(
        " ".join(f"0x{byte:02x}" for byte in code[i:i + 4])
        for i in range(0, len(code), 4)
    )
    result = subprocess.run(
        ["llvm-mc", "--disassemble", "--triple=aarch64"],
        input=byte_input + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    instructions = [line.strip() for line in result.stdout.splitlines() if line.strip()]
    if len(instructions) != len(code) // 4:
        raise RuntimeError(f"{name}: decoded {len(instructions)} instructions for {len(code)} bytes")
    rows = [f"{name}: VA=0x{address:016x} size=0x{len(code):x}"]
    for index, instruction in enumerate(instructions):
        pc = address + index * 4
        word = code[index * 4:index * 4 + 4]
        rows.append(f"  0x{pc:016x}: {word.hex(' ')}  {instruction}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    image = args.image.read_bytes()
    image_sha256 = hashlib.sha256(image).hexdigest()
    if image_sha256 != EXPECTED_IMAGE_SHA256:
        raise SystemExit(f"unexpected Image SHA-256: {image_sha256}")

    rows = [
        "# Exact factory Image callback disassembly; decoded from source bytes with llvm-mc.",
        f"# Image: {args.image}",
        f"# SHA-256: {image_sha256}",
        f"# Flat ARM64 mapping base: 0x{IMAGE_BASE:016x}; byte order: little-endian.",
        "",
    ]
    rows.append("# Factory CFI jump-table entries installed as callback pointers:")
    for name, address, expected_target in CFI_TRAMPOLINES:
        offset = address - IMAGE_BASE
        code = image[offset:offset + 4]
        target = branch_target(address, code)
        if target != expected_target:
            raise SystemExit(f"{name}: CFI branch target is 0x{target:x}, expected 0x{expected_target:x}")
        rows.append(
            f"# {name}: cfi_jt=0x{address:016x} bytes={code.hex(' ')} "
            f"-> body=0x{target:016x}"
        )
    rows.append("")
    for name, address, size in CALLBACKS:
        offset = address - IMAGE_BASE
        if offset < 0 or offset + size > len(image):
            raise SystemExit(f"{name}: source-byte range is outside the Image")
        rows.append(f"# Source file range: 0x{offset:x}..0x{offset + size:x} (end exclusive)")
        rows.extend(disassemble(name, address, image[offset:offset + size]))
        rows.append("")

    output = "\n".join(rows)
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")


if __name__ == "__main__":
    main()
