#!/usr/bin/env python3
"""Emit the exact literal DSI writes recovered from the stock BL8000 Image."""

import argparse
import csv
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("table", type=Path, help="panel-stock-dsi-writes TSV")
    ap.add_argument("output", type=Path)
    args = ap.parse_args()

    variants = {
        "0xffffff80080c7a6c": ("primary", "stock_ili7807s_primary"),
        "0xffffff80080ce6b4": ("dj", "stock_ili7807s_dj"),
    }
    rows = []
    with args.table.open(newline="") as f:
        lines = f.readlines()
        header = next(i for i, line in enumerate(lines) if line.startswith("function\t"))
        for row in csv.DictReader(lines[header:], delimiter="\t"):
            if row["function"] in variants:
                variant, _ = variants[row["function"]]
                payload = bytes.fromhex(row["bytes_hex"])
                if len(payload) != int(row["length"], 0):
                    raise ValueError(f"bad payload length at {row['linked_address']}")
                rows.append((variant, row["transport"], row["linked_address"], payload))

    expected = {"primary": 306, "dj": 465}
    for variant, count in expected.items():
        actual = sum(r[0] == variant for r in rows)
        if actual != count:
            raise ValueError(f"{variant}: expected {count} writes, got {actual}")

    out = [
        "/*",
        " * Recovered literal MIPI-DSI writes from the stock BL8000 vendor Image.",
        " * Source TSV includes exact image addresses, transport, lengths and bytes.",
        " * This is data only: it does not yet restore board power/pinmux helpers.",
        " */",
        "#ifndef __BL8000_ILI7807S_STOCK_TABLES_H__",
        "#define __BL8000_ILI7807S_STOCK_TABLES_H__",
        "",
        "#include <linux/types.h>",
        "",
        "enum ili7807s_stock_transport { ILI7807S_STOCK_GENERIC, ILI7807S_STOCK_DCS };",
        "struct ili7807s_stock_write { const u8 *data; u8 len; u8 transport; };",
        "",
    ]
    for variant in ("primary", "dj"):
        selected = [r for r in rows if r[0] == variant]
        for i, (_, transport, addr, payload) in enumerate(selected):
            values = ", ".join(f"0x{b:02x}" for b in payload)
            out.append(f"static const u8 ili7807s_{variant}_{i:03d}[] = {{ {values} }}; /* {addr} */")
        out.append("")
        _, prefix = next(v for v in variants.values() if v[0] == variant)
        out.append(f"static const struct ili7807s_stock_write {prefix}[] = {{")
        for i, (_, transport, _, payload) in enumerate(selected):
            kind = "ILI7807S_STOCK_GENERIC" if transport == "generic_write" else "ILI7807S_STOCK_DCS"
            out.append(f"\t{{ ili7807s_{variant}_{i:03d}, {len(payload)}, {kind} }},")
        out.extend(["};", ""])
    out.extend(["#endif", ""])
    args.output.write_text("\n".join(out))
    print(f"emitted {len(rows)} exact writes to {args.output}")


if __name__ == "__main__":
    main()
