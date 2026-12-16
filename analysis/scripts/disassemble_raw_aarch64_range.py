#!/usr/bin/env python3
"""Disassemble an address-bounded range from a raw ARM64 Linux Image.

Wraps only the requested Image bytes in a minimal temporary ELF64/AArch64
object so LLVM objdump can decode them. It does not modify the source Image.
The default virtual base is the one used by the BL8000 Image/KALLSYMS map:
0xffffff8008080000 maps to file offset zero.
"""

import argparse
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path


ELF_HEADER = struct.Struct("<16sHHIQQQIHHHHHH")
SECTION_HEADER = struct.Struct("<IIQQQQIIQQ")
DEFAULT_BASE = 0xFFFFFF8008080000


def make_elf(code: bytes, address: int) -> bytes:
    ident = b"\x7fELF\x02\x01\x01" + b"\0" * 9
    shstrtab = b"\0.shstrtab\0.text\0"
    shstrtab_offset = 64 + len(code)
    shoff = (shstrtab_offset + len(shstrtab) + 7) & ~7
    header = ELF_HEADER.pack(
        ident,       # e_ident
        2,           # ET_EXEC
        183,         # EM_AARCH64
        1,           # EV_CURRENT
        address,     # entry
        0,            # program-header offset
        shoff,        # section-header offset
        0,            # processor flags
        64,           # ELF header size
        56,           # program-header entry size
        0,            # program-header count
        64,           # section-header entry size
        3,            # section-header count
        1,            # section-name string-table index
    )
    null_section = b"\0" * 64
    string_section = SECTION_HEADER.pack(
        1, 3, 0, 0, shstrtab_offset, len(shstrtab), 0, 0, 1, 0
    )
    text_section = SECTION_HEADER.pack(
        11, 1, 0x6, address, 64, len(code), 0, 0, 4, 0
    )
    padding = b"\0" * (shoff - shstrtab_offset - len(shstrtab))
    return (header + code + shstrtab + padding + null_section +
            string_section + text_section)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("start", type=lambda value: int(value, 0))
    parser.add_argument("end", type=lambda value: int(value, 0),
                        help="exclusive virtual end address")
    parser.add_argument("--base", type=lambda value: int(value, 0),
                        default=DEFAULT_BASE,
                        help="virtual address mapped to Image file offset 0")
    parser.add_argument("--llvm-objdump", default="llvm-objdump")
    parser.add_argument("--output", type=Path,
                        help="also save the disassembly to this path")
    args = parser.parse_args()

    if args.end <= args.start or args.start < args.base:
        parser.error("require base <= start < end")
    objdump = shutil.which(args.llvm_objdump)
    if not objdump:
        parser.error(f"cannot find LLVM objdump: {args.llvm_objdump}")

    offset = args.start - args.base
    size = args.end - args.start
    with args.image.open("rb") as image_file:
        image_file.seek(offset)
        code = image_file.read(size)
    if len(code) != size:
        parser.error("requested range extends beyond the Image")

    with tempfile.NamedTemporaryFile(prefix="bl8000-a64-", suffix=".elf",
                                     delete=False) as elf_file:
        elf_file.write(make_elf(code, args.start))
        elf_path = elf_file.name
    try:
        result = subprocess.run(
            [objdump, "-d", "--triple=aarch64-linux-gnu", elf_path],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True,
        )
    finally:
        os.unlink(elf_path)

    text = (f"image={args.image}\n"
            f"image_sha256_range_not_recomputed=true\n"
            f"file_offset=0x{offset:x}\n"
            f"range=0x{args.start:016x}..0x{args.end:016x}\n" +
            result.stdout)
    if args.output:
        args.output.write_text(text)
    print(text, end="")


if __name__ == "__main__":
    main()
