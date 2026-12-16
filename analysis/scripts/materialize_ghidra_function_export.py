#!/usr/bin/env python3
"""Write grep-friendly text views from ExportFunctionEvidence JSON."""

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("symbol", help="authoritative symbol name from Image KALLSYMS")
    args = parser.parse_args()

    source = args.input
    data = json.loads(source.read_text(encoding="utf-8"))
    function = data["function"]
    entry = function["entry"].lower().removeprefix("0x")
    if not entry or any(len(inst["address"].lower().removeprefix("0x")) < 8
                        for inst in function["instructions"]):
        raise SystemExit("invalid function entry or instruction address")

    prefix = source.with_suffix("")
    asm = []
    for inst in function["instructions"]:
        operands = ", ".join(inst["operands"])
        byte_text = inst["bytes"]
        asm.append(f'{inst["address"]}  {byte_text:<16} {inst["mnemonic"]:<9} {operands}'.rstrip())
    asm_path = prefix.with_suffix(".s")
    c_path = prefix.with_suffix(".c")
    xref_path = prefix.with_name(prefix.name + "-xrefs.tsv")
    asm_path.write_text("\n".join(asm) + "\n", encoding="utf-8")
    c_text = f"/* KALLSYMS symbol: {args.symbol}; Ghidra function object: {function['name']} */\n"
    c_text += function["pseudocode"] or "/* pseudocode unavailable */\n"
    c_path.write_text(c_text, encoding="utf-8")
    rows = ["from\ttype\tsource\toperand_index\tprimary"]
    for ref in function["incoming_references_to_entry"]:
        rows.append("\t".join(str(ref[key]) for key in
                               ("from", "type", "source", "operand_index", "primary")))
    xref_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"wrote {asm_path}, {c_path}, {xref_path}")
    print(f"symbol={args.symbol} entry=0x{entry} instructions={len(asm)} "
          f"incoming_refs={len(rows) - 1}")


if __name__ == "__main__":
    main()
