#!/usr/bin/env python3
"""Count property-name coverage on nodes enabled through the full DT ancestry."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("inventory", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	counts = Counter()
	samples = defaultdict(list)
	nodes_by_path = {}
	with args.inventory.open(newline="") as stream:
		for row in csv.DictReader(stream, delimiter="\t"):
			if row["effective_status"] != "okay":
				continue
			entry = nodes_by_path.setdefault(row["path"], {
				"properties": row["properties"], "compatible": False})
			if entry["properties"] != row["properties"]:
				raise ValueError(f"inconsistent properties for {row['path']}")
			entry["compatible"] |= bool(row["compatible"])
	property_edges = 0
	metadata_edges = 0
	runtime_nodes = {path: node for path, node in nodes_by_path.items()
		if not path.startswith("/__")}
	for path, node in runtime_nodes.items():
		for prop in json.loads(node["properties"]):
			counts[prop] += 1
			property_edges += 1
			if len(samples[prop]) < 4:
				samples[prop].append(path)
	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("property", "effective_node_count", "sample_paths"))
		for prop, count in sorted(counts.items(), key=lambda pair: (-pair[1], pair[0])):
			writer.writerow((prop, count, ",".join(samples[prop])))
	metadata_edges = sum(len(json.loads(node["properties"]))
		for path, node in nodes_by_path.items() if path.startswith("/__"))
	print(f"effectively_enabled_nodes={len(nodes_by_path)}; runtime_nodes={len(runtime_nodes)}; "
		f"runtime_compatible_nodes={sum(node['compatible'] for path, node in runtime_nodes.items())}; "
		f"runtime_property_edges={property_edges}; unique_runtime_properties={len(counts)}; "
		f"metadata_property_edges={metadata_edges}")


if __name__ == "__main__":
	main()
