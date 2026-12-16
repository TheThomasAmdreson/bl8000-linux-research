#!/usr/bin/env python3
"""Compare LK's boot-time mblock dump with the captured runtime DT."""

import argparse
import re
import subprocess
from pathlib import Path


ENTRY = re.compile(
    r"mblock_reserve-R\[(\d+)\]\.start: 0x([0-9a-fA-F]+), "
    r"sz: 0x([0-9a-fA-F]+) map:(\d+) name:([^\r\n]+)"
)


def fdtget(dtb: Path, node: str, prop: str, kind: str = "x") -> str:
    return subprocess.check_output(
        ["fdtget", "-t", kind, str(dtb), node, prop], text=True
    ).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expdb_capture", type=Path)
    parser.add_argument("runtime_dtb", type=Path)
    args = parser.parse_args()
    text = args.expdb_capture.read_text(errors="replace")
    found = {}
    for match in ENTRY.finditer(text):
        idx = int(match.group(1))
        entry = (
            int(match.group(2), 16),
            int(match.group(3), 16),
            int(match.group(4)),
            match.group(5).strip(),
        )
        if idx in found and found[idx] != entry:
            raise SystemExit(f"conflicting LK record for {idx}: {found[idx]} != {entry}")
        found[idx] = entry
    if set(found) != set(range(32)):
        raise SystemExit(f"expected 32 LK mblocks, found {sorted(found)}")

    for idx, (base, size, mapped, name) in sorted(found.items()):
        node = f"/reserved-memory/mblock-{idx + 1}-{name}"
        cells = [int(cell, 16) for cell in fdtget(args.runtime_dtb, node, "reg").split()]
        dt_base = cells[0] << 32 | cells[1]
        dt_size = cells[2] << 32 | cells[3]
        if (dt_base, dt_size) != (base, size):
            raise SystemExit(
                f"{node}: LK {base:#x}+{size:#x}, DT {dt_base:#x}+{dt_size:#x}"
            )
        props = subprocess.check_output(
            ["fdtget", "-p", str(args.runtime_dtb), node], text=True
        ).splitlines()
        if ("no-map" in props) != (mapped == 0):
            raise SystemExit(f"{node}: LK map={mapped}, DT no-map={'no-map' in props}")
    print("LK-to-runtime-DT mblocks: 32/32 address, size and map flags match")


if __name__ == "__main__":
    main()
