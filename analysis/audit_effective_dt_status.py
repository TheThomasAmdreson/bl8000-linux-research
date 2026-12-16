#!/usr/bin/env python3
"""Export DT nodes with their effective enabled state (including ancestors)."""

import argparse
import csv
import json
from pathlib import Path

import libfdt


def props_for(fdt, node):
	result = []
	try:
		offset = fdt.first_property_offset(node)
	except libfdt.FdtException:
		return result
	while offset >= 0:
		try:
			prop = fdt.get_property_by_offset(offset)
			result.append(prop.name)
			offset = fdt.next_property_offset(offset)
		except libfdt.FdtException:
			break
	return result


def value(fdt, node, name):
	try:
		return fdt.getprop(node, name).split(b"\0", 1)[0].decode()
	except libfdt.FdtException:
		return ""


def compatibles_for(fdt, node):
	try:
		return [item.decode() for item in fdt.getprop(node, "compatible").split(b"\0") if item]
	except libfdt.FdtException:
		return []


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("dtb", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	fdt = libfdt.Fdt(args.dtb.read_bytes())
	nodes = []
	offset, depth = fdt.path_offset("/"), 0
	while offset >= 0:
		path = fdt.get_path(offset)
		nodes.append({
			"path": path,
			"status": value(fdt, offset, "status"),
			"compatibles": compatibles_for(fdt, offset),
			# JSON preserves commas in vendor DT property names such as
			# `arm,psci-suspend-param` and `pd,vid` inside the TSV cell.
			"properties": json.dumps(props_for(fdt, offset), separators=(",", ":")),
		})
		try:
			offset, depth = fdt.next_node(offset, depth)
		except libfdt.FdtException:
			break
		if offset < 0 or depth < 0:
			break

	by_path = {node["path"]: node for node in nodes}
	for node in nodes:
		parts = node["path"].strip("/").split("/") if node["path"] != "/" else []
		ancestors = ["/"]
		ancestors.extend("/" + "/".join(parts[:i]) for i in range(1, len(parts)))
		ancestors.append(node["path"])
		blocked = next((path for path in ancestors
				if by_path[path]["status"] not in ("", "okay", "ok")), "")
		node["effective_status"] = "okay" if not blocked else "disabled"
		node["disabled_ancestor"] = blocked

	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.DictWriter(stream, fieldnames=(
			"path", "status", "effective_status", "disabled_ancestor",
			"compatible", "properties"), delimiter="\t", lineterminator="\n")
		writer.writeheader()
		for node in sorted(nodes, key=lambda row: row["path"]):
			for compatible in node["compatibles"] or [""]:
				writer.writerow({
					"path": node["path"],
					"status": node["status"],
					"effective_status": node["effective_status"],
					"disabled_ancestor": node["disabled_ancestor"],
					"compatible": compatible,
					"properties": node["properties"],
				})
	enabled = [node for node in nodes if node["effective_status"] == "okay"]
	print(f"nodes={len(nodes)}; effectively enabled={len(enabled)}; "
	      f"effectively enabled compatible rows="
	      f"{sum(len(node['compatibles']) for node in enabled)}")


if __name__ == "__main__":
	main()
