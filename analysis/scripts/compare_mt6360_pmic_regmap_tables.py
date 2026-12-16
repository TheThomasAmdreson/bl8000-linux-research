#!/usr/bin/env python3
"""Compare factory MT6360 PMU/PMIC/LDO RT Regmap tables with active v1 C."""

import re
import struct
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "sources/linux-4.19.191-stock-reconstruction/drivers/misc/mediatek/pmic/mt6360/v1"
IMAGE = ROOT / "analysis/vendor-artifacts/bl8000/vendor-4.19.Image"
OUTPUT = ROOT / "analysis/vendor-artifacts/bl8000/early-boot/mt6360-pmic-regmap-table-parity-20261210.tsv"
VA_BASE = 0xFFFFFF8008080000
ENTRY_SIZE = 24
TYPE_VALUES = {
    "RT_NORMAL": 0,
    "RT_WBITS": 1,
    "RT_VOLATILE": 2,
    "RT_RESERVE": 3,
    "RT_NORMAL_WR_ONCE": 8,
    "RT_WBITS_WR_ONCE": 9,
}
SPECS = {
    "pmu": ("pmu/mt6360_pmu_regmap.c", "inc/mt6360_pmu.h",
            "mt6360_pmu_regmap", 0xFFFFFF8009E37F78),
    "pmic": ("pmic/mt6360_pmic_regmap.c", "inc/mt6360_pmic.h",
             "mt6360_pmic_regmap", 0xFFFFFF8009E3AA60),
    "ldo": ("ldo/mt6360_ldo_regmap.c", "inc/mt6360_ldo.h",
            "mt6360_ldo_regmap", 0xFFFFFF8009E3B1B0),
}


def read_at(image, va, size):
    image.seek(va - VA_BASE)
    data = image.read(size)
    if len(data) != size:
        raise ValueError(f"short Image read at {va:#x}")
    return data


def compare_one(image, family, spec):
    source_rel, header_rel, array_name, props_va = spec
    source = (SRC / source_rel).read_text()
    header = (SRC / header_rel).read_text()
    addresses = {
        match.group(1): int(match.group(2), 16)
        for match in re.finditer(
            r"^\s*#define\s+(\w+)\s+\(?\s*(0x[0-9a-fA-F]+)",
            header, re.MULTILINE)
    }
    declarations = {
        match.group(1): (addresses.get(match.group(1)), int(match.group(2)),
                         TYPE_VALUES.get(match.group(3)))
        for match in re.finditer(
            r"^RT_REG_DECL\((\w+),\s*(\d+),\s*(\w+),\s*\{[^}]*\}\);",
            source, re.MULTILINE)
    }
    array_start = source.index(f"static const rt_register_map_t {array_name}[]")
    array_end = source.index("};", array_start)
    names = re.findall(r"RT_REG\((\w+)\)", source[array_start:array_end])
    props = read_at(image, props_va, 48)
    table_va = struct.unpack_from("<Q", props, 16)[0]
    count = struct.unpack_from("<I", props, 24)[0]
    mode, io_log = props[44], props[45]
    if count != len(names):
        raise ValueError(f"{family}: factory count {count} != source entries {len(names)}")

    rows = []
    mismatches = []
    for index, name in enumerate(names):
        descriptor_va = struct.unpack("<Q", read_at(image, table_va + index * 8, 8))[0]
        descriptor = read_at(image, descriptor_va, ENTRY_SIZE)
        address, size = struct.unpack_from("<Ii", descriptor, 0)
        reg_type = descriptor[8]
        mask_va = struct.unpack_from("<Q", descriptor, 16)[0]
        expected = declarations.get(name)
        actual = (address, size, reg_type)
        mismatch = expected != actual or not mask_va
        if mismatch:
            mismatches.append((index, name, actual, expected, mask_va))
        rows.append((family, index, name, descriptor_va, address, size, reg_type,
                     mask_va, *(expected or ("?", "?", "?")), mode, io_log))
    return rows, mismatches, table_va, count, mode, io_log


def main():
    rows = []
    failures = []
    summaries = []
    with IMAGE.open("rb") as image:
        for family, spec in SPECS.items():
            family_rows, mismatches, table_va, count, mode, io_log = compare_one(
                image, family, spec)
            rows.extend(family_rows)
            failures.extend((family, *item) for item in mismatches)
            summaries.append((family, count, table_va, mode, io_log, len(mismatches)))

    header = (
        "# Factory Image RT Regmap maps; PMU/PMIC/LDO active MT6877 v1 sources.\n"
        "# Compared order, address, size, type and non-NULL mask pointer; mask bytes not compared.\n"
        "family\tindex\tsource_name\tImage_descriptor_va\tImage_addr\tImage_size"
        "\tImage_type\tImage_mask_va\tsource_addr\tsource_size\tsource_type\tmode\tio_log\n"
    )
    body = "".join(
        f"{family}\t{i}\t{name}\t0x{ptr:016x}\t0x{addr:02x}\t{size}\t{typ}"
        f"\t0x{mask:016x}\t{src_addr if isinstance(src_addr, str) else f'0x{src_addr:02x}'}"
        f"\t{src_size}\t{src_type}\t0x{mode:02x}\t0x{io_log:02x}\n"
        for family, i, name, ptr, addr, size, typ, mask, src_addr, src_size,
            src_type, mode, io_log in rows
    )
    OUTPUT.write_text(header + body)
    for family, count, table_va, mode, io_log, mismatch_count in summaries:
        print(f"{family}: entries={count} table=0x{table_va:x} mode=0x{mode:02x} "
              f"io_log=0x{io_log:02x} mismatches={mismatch_count}")
    print(f"wrote {OUTPUT}")
    if failures:
        for failure in failures:
            print(failure)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
