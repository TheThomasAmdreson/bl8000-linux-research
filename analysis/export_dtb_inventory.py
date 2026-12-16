#!/usr/bin/env python3
"""Export every compatible string and availability state from a DTB."""

import argparse
import csv

import libfdt

from audit_dt_provider_phandles import is_active


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb")
    parser.add_argument("output")
    parser.add_argument(
        "--include-no-compatible", action="store_true",
        help="emit one empty-compatible row for nodes without a compatible property",
    )
    parser.add_argument(
        "--include-properties", action="store_true",
        help="add a comma-separated list of immediate property names",
    )
    args = parser.parse_args()

    with open(args.dtb, "rb") as source:
        fdt = libfdt.Fdt(source.read())

    rows = []
    offset, depth = fdt.path_offset("/"), 0
    while True:
        path = fdt.get_path(offset)
        # Availability is inherited: descendants of a disabled bus/node are
        # unavailable even if they have no local `status` property.
        state = "okay" if is_active(fdt, offset) else "disabled"
        try:
            compatible = bytes(fdt.getprop(offset, "compatible"))
        except libfdt.FdtException:
            compatible = b""
        node_items = [item for item in compatible.split(b"\0") if item]
        properties = []
        if args.include_properties:
            try:
                prop_offset = fdt.first_property_offset(offset)
            except libfdt.FdtException:
                prop_offset = -1
            while prop_offset >= 0:
                properties.append(fdt.get_property_by_offset(prop_offset).name)
                try:
                    prop_offset = fdt.next_property_offset(prop_offset)
                except libfdt.FdtException:
                    break
        suffix = (",".join(properties),) if args.include_properties else ()
        if not node_items and args.include_no_compatible:
            rows.append((path, state, "") + suffix)
        for item in node_items:
            rows.append((path, state, item.decode(errors="replace")) + suffix)
        next_offset, next_depth = fdt.next_node(offset, depth)
        if next_offset < 0 or next_depth < 0:
            break
        offset, depth = next_offset, next_depth

    rows.sort()
    with open(args.output, "w", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        headers = ["path", "status", "compatible"]
        if args.include_properties:
            headers.append("properties")
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows ({len(set(r[0] for r in rows))} nodes)")


if __name__ == "__main__":
    main()
