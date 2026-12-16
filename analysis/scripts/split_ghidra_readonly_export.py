#!/usr/bin/env python3
"""Split tagged output from a focused Ghidra GhidraScript export."""

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path)
    parser.add_argument("output_prefix", type=Path)
    args = parser.parse_args()

    lines = args.log.read_text(encoding="utf-8").splitlines()
    marker = "> "

    def tagged(line: str) -> str:
        pos = line.find(marker) if line.startswith("INFO  ") else -1
        value = (line[pos + len(marker):] if pos >= 0 else line).rstrip()
        suffix = " (GhidraScript)"
        return value.removesuffix(suffix).rstrip() if value.endswith(suffix) else value

    sections = {}
    for section in ("RAW", "XREFS_IN", "PSEUDOCODE"):
        begin, end = f"{section}_BEGIN", f"{section}_END"
        active = False
        content = []
        for line in lines:
            value = tagged(line)
            if value.strip() == begin:
                active = True
                continue
            if active and value.strip() == end:
                break
            if active:
                content.append(value)
        if not content:
            raise SystemExit(f"missing or empty {section} section in {args.log}")
        sections[section] = content

    prefix = args.output_prefix
    prefix.with_suffix(".s").write_text("\n".join(sections["RAW"]) + "\n", encoding="utf-8")
    prefix.with_suffix(".c").write_text("\n".join(sections["PSEUDOCODE"]).strip() + "\n", encoding="utf-8")
    refs = ["from\tto\ttype"]
    for line in sections["XREFS_IN"]:
        parts = line.split()
        if len(parts) == 4 and parts[1] == "->":
            refs.append("\t".join((parts[0], parts[2], parts[3])))
    prefix.with_name(prefix.name + "-xrefs.tsv").write_text("\n".join(refs) + "\n", encoding="utf-8")
    print(f"wrote {prefix.with_suffix('.s')}, {prefix.with_suffix('.c')}, {prefix.name + '-xrefs.tsv'}")


if __name__ == "__main__":
    main()
