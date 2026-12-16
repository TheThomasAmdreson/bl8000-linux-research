#!/usr/bin/env python3
"""Export exact path/property and compatible inventories from a candidate DTB."""

import csv
import sys
from pathlib import Path

import libfdt


def properties(fdt, node):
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


def main(dtb_path):
	root = Path(__file__).resolve().parent
	with open(dtb_path, "rb") as stream:
		fdt = libfdt.Fdt(stream.read())
	nodes = []
	offset, depth = fdt.path_offset("/"), 0
	while offset >= 0:
		path = fdt.get_path(offset)
		props = properties(fdt, offset)
		try:
			status = fdt.getprop(offset, "status").split(b"\0", 1)[0].decode()
		except libfdt.FdtException:
			status = "okay"
		try:
			compatible = fdt.getprop(offset, "compatible").decode().rstrip("\0")
		except libfdt.FdtException:
			compatible = ""
		nodes.append((path, status, compatible, ",".join(props)))
		try:
			offset, depth = fdt.next_node(offset, depth)
		except libfdt.FdtException:
			break
		if offset < 0 or depth < 0:
			break

	nodes.sort(key=lambda row: row[0])
	all_path = root / "kernel110-candidate-dtb-all-nodes-20261128.tsv"
	compat_path = root / "kernel110-candidate-dtb-nodes-20261128.tsv"
	all_rows = []
	for path, status, compatible, props in nodes:
		if compatible:
			all_rows.extend((path, status, item, props)
					for item in compatible.split("\0"))
		else:
			all_rows.append((path, status, "", props))
	with all_path.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("path", "status", "compatible", "properties"))
		writer.writerows(all_rows)
	with compat_path.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("path", "status", "compatible"))
		for path, status, compatible, _props in nodes:
			for item in compatible.split("\0") if compatible else ():
				writer.writerow((path, status, item))
	print(f"inventory rows: {len(all_rows)}; unique paths={len(nodes)}; paths={all_path}")
	print(f"compatible rows: {sum(len(row[2].split(chr(0))) for row in nodes if row[2])}; paths={compat_path}")


if __name__ == "__main__":
	if len(sys.argv) != 2:
		raise SystemExit(f"usage: {sys.argv[0]} DTB")
	main(sys.argv[1])
