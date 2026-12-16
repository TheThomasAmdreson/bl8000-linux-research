#!/usr/bin/env python3
"""Compare DT property values for nodes active in a candidate DTB."""

import argparse
import csv
import json
from pathlib import Path

import libfdt

from audit_dt_provider_phandles import is_active


def tree(path):
	with open(path, "rb") as stream:
		fdt = libfdt.Fdt(stream.read())
	nodes = {}
	offset, depth = fdt.path_offset("/"), 0
	while offset >= 0:
		name = fdt.get_path(offset)
		props = {}
		try:
			po = fdt.first_property_offset(offset)
		except libfdt.FdtException:
			po = -1
		while po >= 0:
			prop = fdt.get_property_by_offset(po)
			props[prop.name] = bytes(prop)
			try:
				po = fdt.next_property_offset(po)
			except libfdt.FdtException:
				break
		try:
			compatible = fdt.getprop(offset, "compatible").decode().rstrip("\0")
		except libfdt.FdtException:
			compatible = ""
		nodes[name] = (is_active(fdt, offset), compatible, props)
		try:
			offset, depth = fdt.next_node(offset, depth)
		except libfdt.FdtException:
			break
		if offset < 0 or depth < 0:
			break
	return nodes


def render(value):
	if value is None:
		return "<absent>"
	if value == b"":
		return "<empty>"
	parts = value.split(b"\0")
	if parts[-1] == b"":
		parts.pop()
	try:
		strings = [part.decode("utf-8") for part in parts]
		if strings and all(parts) and all(all(ch.isprintable() for ch in item) for item in strings):
			return json.dumps(strings, ensure_ascii=False)
	except UnicodeDecodeError:
		pass
	if len(value) % 4 == 0:
		cells = [int.from_bytes(value[i:i + 4], "big")
			 for i in range(0, len(value), 4)]
		return "<" + " ".join(f"0x{x:x}" for x in cells) + ">"
	return "hex:" + value.hex()


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("reference", type=Path)
	parser.add_argument("candidate", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	ref, cand = tree(args.reference), tree(args.candidate)
	rows = []
	for path, (active, compatible, cprops) in cand.items():
		if not active:
			continue
		rprops = ref.get(path, (False, "", {}))[2]
		for prop in sorted(rprops.keys() | cprops.keys()):
			rv, cv = rprops.get(prop), cprops.get(prop)
			if rv != cv:
				kind = "added" if rv is None else "removed" if cv is None else "changed"
				rows.append((path, compatible, prop, kind, render(rv), render(cv)))
	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("path", "compatible", "property", "change", "reference", "candidate"))
		writer.writerows(rows)
	print(f"active candidate nodes={sum(node[0] for node in cand.values())}; changed property rows={len(rows)}; output={args.output}")


if __name__ == "__main__":
	main()
