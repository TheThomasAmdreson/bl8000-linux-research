#!/usr/bin/env python3
"""Write an exact stock-versus-resolved-candidate Kconfig delta TSV."""

import argparse
import csv
import re
from pathlib import Path


def read_config(path: Path):
	values = {}
	for line in path.read_text(errors="replace").splitlines():
		match = re.fullmatch(r"(?:# )?(CONFIG_[A-Za-z0-9_]+)(?:=(.*)| is not set)",
			line.strip())
		if match:
			values[match.group(1)[7:]] = match.group(2) if match.group(2) is not None else "n"
	return values


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("stock", type=Path)
	parser.add_argument("candidate", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	stock, candidate = read_config(args.stock), read_config(args.candidate)
	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("symbol", "stock", "candidate"))
		for symbol in sorted(stock.keys() | candidate.keys()):
			writer.writerow((symbol, stock.get(symbol, "<missing>"),
				candidate.get(symbol, "<missing>")))
	with args.output.open(newline="") as stream:
		rows = list(csv.DictReader(stream, delimiter="\t"))
	print(f"symbols={len(rows)}; stock_y_missing="
		f"{sum(r['stock'] == 'y' and r['candidate'] != 'y' for r in rows)}; "
		f"candidate_y_extra={sum(r['candidate'] == 'y' and r['stock'] != 'y' for r in rows)}; "
		f"value_or_presence_differences={sum(r['stock'] != r['candidate'] for r in rows)}")


if __name__ == "__main__":
	main()
