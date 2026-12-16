#!/usr/bin/env python3
"""List active DT compatible strings absent literally from the driver tree.

This is a triage aid only: fallback match tables, macros and property-parsed
bindings require source review before treating a string as unresolved.
"""

import argparse
import csv
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("driver_tree", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    with args.inventory.open(newline="") as source:
        rows = list(csv.DictReader(source, delimiter="\t"))

    active = {}
    for row in rows:
        compatible = row["compatible"]
        if row["status"] == "okay" and compatible:
            active.setdefault(compatible, set()).add(row["path"])

    blobs = []
    for path in args.driver_tree.rglob("*"):
        if path.is_file() and path.suffix in {".c", ".h", ".S"}:
            try:
                blobs.append(path.read_bytes())
            except OSError:
                continue

    unmatched = sorted(
        (compatible, paths)
        for compatible, paths in active.items()
        if not any(compatible.encode() in blob for blob in blobs)
    )
    with args.output.open("w", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(("path", "compatible"))
        for compatible, paths in unmatched:
            for path in sorted(paths):
                writer.writerow((path, compatible))
    print(f"wrote {len(unmatched)} unmatched strings across "
          f"{sum(len(paths) for _, paths in unmatched)} active paths")


if __name__ == "__main__":
    main()
