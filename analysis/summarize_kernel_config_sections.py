#!/usr/bin/env python3
"""Summarize stock-to-candidate Kconfig deltas by menu section."""

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path


def read_config(path: Path):
	values = {}
	sections = {}
	section = "(preamble)"
	for line in path.read_text(errors="replace").splitlines():
		match = re.fullmatch(r"# ([^#].*)", line)
		if match and not match.group(1).startswith("CONFIG_"):
			label = match.group(1).strip()
			if label not in {"Automatically generated file; DO NOT EDIT.",
					 "Linux/arm64 4.19.191 Kernel Configuration"} and not label.startswith("Compiler:"):
				section = label
		match = re.fullmatch(r"(?:# )?(CONFIG_[A-Za-z0-9_]+)(?:=(.*)| is not set)", line.strip())
		if match:
			name = match.group(1)
			values[name] = match.group(2) if match.group(2) is not None else "n"
			sections[name] = section
	return values, sections


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("stock", type=Path)
	parser.add_argument("candidate", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	stock, stock_sections = read_config(args.stock)
	candidate, candidate_sections = read_config(args.candidate)
	counts = defaultdict(lambda: [0, 0, 0, 0, 0])
	for symbol in stock.keys() | candidate.keys():
		sv, cv = stock.get(symbol, "<missing>"), candidate.get(symbol, "<missing>")
		section = stock_sections.get(symbol, candidate_sections.get(symbol, "(missing)"))
		entry = counts[section]
		entry[0] += sv == "y"
		entry[1] += cv == "y"
		entry[2] += sv == "y" and cv != "y"
		entry[3] += cv == "y" and sv != "y"
		entry[4] += sv != cv
	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("stock_section", "stock_y", "candidate_y", "stock_only_y",
			"candidate_only_y", "value_or_presence_differences"))
		for section, row in sorted(counts.items(), key=lambda item: (-item[1][2], item[0])):
			writer.writerow((section, *row))
	print(f"sections={len(counts)}; stock_y={sum(r[0] for r in counts.values())}; "
	      f"candidate_y={sum(r[1] for r in counts.values())}; "
	      f"stock_only_y={sum(r[2] for r in counts.values())}; "
	      f"candidate_only_y={sum(r[3] for r in counts.values())}; "
	      f"value_or_presence_differences={sum(r[4] for r in counts.values())}")


if __name__ == "__main__":
	main()
