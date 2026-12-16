#!/usr/bin/env python3
"""Compare MT6360 TCPC register-map entries against the factory Image.

This is a static audit helper, not a kernel build or runtime test. It compares
the Image's pointer array / descriptors with the active C declaration order,
register address, size and type. Mask targets point outside the file-backed
Image range, so mask bytes are deliberately not asserted here.
"""

import re
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/typec/tcpc"
IMAGE = ROOT / "analysis/vendor-artifacts/bl8000/vendor-4.19.Image"
OUTPUT = ROOT / "analysis/vendor-artifacts/bl8000/early-boot/mt6360-regmap-table-parity-20261210.tsv"

# VA/file-offset relation follows the preserved factory caller artifact.
IMAGE_VA_BASE = 0xFFFFFF8008080000
TABLE_VA = 0xFFFFFF8009E84FD8
ENTRY_COUNT = 91  # mt6360_i2c_probe writes props->register_num at +0x18.
DESCRIPTOR_SIZE = 24

TYPE_VALUES = {
    "RT_NORMAL": 0,
    "RT_WBITS": 1,
    "RT_VOLATILE": 2,
    "RT_RESERVE": 3,
    "RT_NORMAL_WR_ONCE": 8,
    "RT_WBITS_WR_ONCE": 9,
}


def read_va(image, va, size):
    image.seek(va - IMAGE_VA_BASE)
    data = image.read(size)
    if len(data) != size:
        raise ValueError(f"short Image read at {va:#x}: {len(data)} of {size}")
    return data


def main():
    source = (SOURCE / "tcpc_mt6360.c").read_text()
    headers = "\n".join(
        (SOURCE / "inc" / name).read_text()
        for name in ("std_tcpci_v10.h", "mt6360.h")
    )
    addresses = {
        match.group(1): int(match.group(2), 16)
        for match in re.finditer(
            r"^\s*#define\s+(\w+)\s+\(\s*(0x[0-9a-fA-F]+)\s*\)",
            headers,
            re.MULTILINE,
        )
    }
    declarations = {}
    for match in re.finditer(
        r"^RT_REG_DECL\((\w+),\s*(\d+),\s*(\w+),\s*\{[^}]*\}\);",
        source,
        re.MULTILINE,
    ):
        name, size, type_name = match.groups()
        declarations[name] = (
            addresses.get(name),
            int(size),
            TYPE_VALUES.get(type_name),
        )

    table_start = source.index("static const rt_register_map_t mt6360_chip_regmap[]")
    table_end = source.index("};", table_start)
    names = re.findall(r"RT_REG\((\w+)\)", source[table_start:table_end])
    if len(names) != ENTRY_COUNT:
        raise ValueError(f"active map has {len(names)} entries, expected {ENTRY_COUNT}")

    mismatches = []
    rows = []
    with IMAGE.open("rb") as image:
        for index, name in enumerate(names):
            pointer = struct.unpack("<Q", read_va(image, TABLE_VA + index * 8, 8))[0]
            descriptor = read_va(image, pointer, DESCRIPTOR_SIZE)
            address, size = struct.unpack_from("<Ii", descriptor, 0)
            reg_type = descriptor[8]
            mask_pointer = struct.unpack_from("<Q", descriptor, 16)[0]
            expected = declarations.get(name)
            actual = (address, size, reg_type)
            if expected != actual or not mask_pointer:
                mismatches.append((index, name, actual, expected, mask_pointer))
            rows.append(
                (index, name, pointer, address, size, reg_type, mask_pointer,
                 *(expected or ("?", "?", "?")))
            )

    header = (
        "# Factory Image MT6360 map; Image VA base=0xffffff8008080000; "
        "table=0xffffff8009e84fd8; count=91.\n"
        "# Compared: pointer order, address, size, type, non-NULL mask pointer. "
        "Mask bytes not compared: targets are outside file-backed Image.\n"
        "index\tsource_name\tImage_descriptor_ptr\tImage_addr\tImage_size"
        "\tImage_type\tImage_mask_ptr\tsource_addr\tsource_size\tsource_type\n"
    )
    OUTPUT.write_text(
        header
        + "".join(
            f"{i}\t{name}\t0x{ptr:016x}\t0x{addr:02x}\t{size}\t{typ}"
            f"\t0x{mask:016x}\t{src_addr if isinstance(src_addr, str) else f'0x{src_addr:02x}'}"
            f"\t{src_size}\t{src_type}\n"
            for i, name, ptr, addr, size, typ, mask, src_addr, src_size, src_type in rows
        )
    )
    print(f"Image entries: {ENTRY_COUNT}; active source entries: {len(names)}")
    print(f"Address/size/type/order mismatches or NULL mask pointers: {len(mismatches)}")
    print(f"Wrote {OUTPUT}")
    if mismatches:
        for mismatch in mismatches:
            print(mismatch)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
