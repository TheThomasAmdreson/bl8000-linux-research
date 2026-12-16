#!/usr/bin/env python3
"""Model Linux 4.19 early dynamic reserved-memory placement against a DTB.

This mirrors the target tree's OF path: all fixed ``reg`` reservations are
reserved during the first FDT scan, then size-based nodes are allocated in DT
order. Only the standard ``alloc-ranges`` property constrains that allocation;
unknown vendor properties such as ``alloc-range`` are intentionally ignored.
The model uses top-down memblock placement and reports the modeled bases.
"""

import argparse
import struct
from pathlib import Path

import libfdt


def raw_prop(fdt, node, name):
	try:
		return bytes(fdt.getprop(node, name))
	except libfdt.FdtException:
		return None


def u32s(raw, path, prop):
	if raw is None or len(raw) % 4:
		raise ValueError(f"{path}: invalid {prop} cell data")
	return struct.unpack(">" + "I" * (len(raw) // 4), raw)


def cells_to_int(cells):
	value = 0
	for cell in cells:
		value = (value << 32) | cell
	return value


def tuples(raw, address_cells, size_cells, path, prop):
	cells = u32s(raw, path, prop)
	stride = address_cells + size_cells
	if not cells or len(cells) % stride:
		raise ValueError(f"{path}: malformed {prop} tuple width")
	return [
		(cells_to_int(cells[i:i + address_cells]),
		 cells_to_int(cells[i + address_cells:i + stride]))
		for i in range(0, len(cells), stride)
	]


def active(fdt, node):
	path = fdt.get_path(node)
	if path.startswith("/__"):
		return False
	while True:
		status = raw_prop(fdt, fdt.path_offset(path), "status")
		if status is not None and status.split(b"\0", 1)[0] not in (b"okay", b"ok"):
			return False
		if path == "/":
			return True
		path = path.rsplit("/", 1)[0] or "/"


def subtract(intervals, start, end):
	result = []
	for left, right in intervals:
		if end <= left or start >= right:
			result.append((left, right))
		else:
			if left < start:
				result.append((left, start))
			if end < right:
				result.append((end, right))
	return result


def top_down_base(free, size, alignment, max_address):
	choices = []
	for start, end in free:
		hi = min(end, max_address)
		base = hi - size
		if alignment:
			base -= base % alignment
		if base >= start and base + size <= hi:
			choices.append(base)
	return max(choices) if choices else None


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("dtb", type=Path)
	args = parser.parse_args()
	fdt = libfdt.Fdt(args.dtb.read_bytes())
	root = fdt.path_offset("/")
	address_cells = u32s(raw_prop(fdt, root, "#address-cells"), "/", "#address-cells")[0]
	size_cells = u32s(raw_prop(fdt, root, "#size-cells"), "/", "#size-cells")[0]

	ram = []
	child = fdt.first_subnode(root)
	while child >= 0:
		if raw_prop(fdt, child, "device_type") == b"memory\0":
			ram.extend(tuples(raw_prop(fdt, child, "reg"), address_cells,
					  size_cells, fdt.get_path(child), "reg"))
		try:
			child = fdt.next_subnode(child)
		except libfdt.FdtException:
			break
	if not ram:
		raise ValueError("DTB contains no active memory node")

	reserved = fdt.path_offset("/reserved-memory")
	rmem_address_cells = u32s(raw_prop(fdt, reserved, "#address-cells"),
				  "/reserved-memory", "#address-cells")[0]
	rmem_size_cells = u32s(raw_prop(fdt, reserved, "#size-cells"),
				"/reserved-memory", "#size-cells")[0]
	fixed = []
	dynamic = []
	child = fdt.first_subnode(reserved)
	while child >= 0:
		if active(fdt, child):
			path = fdt.get_path(child)
			reg = raw_prop(fdt, child, "reg")
			size_prop = raw_prop(fdt, child, "size")
			if reg is not None:
				fixed.extend((base, base + size, path) for base, size in
					     tuples(reg, rmem_address_cells, rmem_size_cells,
						    path, "reg"))
			elif size_prop is not None:
				size = cells_to_int(u32s(size_prop, path, "size"))
				alignment_prop = raw_prop(fdt, child, "alignment")
				alignment = (cells_to_int(u32s(alignment_prop, path,
									 "alignment"))
					     if alignment_prop is not None else 0)
				if not size or (alignment and alignment & (alignment - 1)):
					raise ValueError(f"{path}: invalid size/alignment")
				alloc_ranges = raw_prop(fdt, child, "alloc-ranges")
				ranges = (tuples(alloc_ranges, rmem_address_cells,
						 rmem_size_cells, path, "alloc-ranges")
					  if alloc_ranges is not None else [(0, 0)])
				dynamic.append((path, size, alignment, ranges))
		try:
			child = fdt.next_subnode(child)
		except libfdt.FdtException:
			break

	free = [(base, base + size) for base, size in ram]
	for start, end, _path in fixed:
		free = subtract(free, start, end)

	print(f"RAM banks: {len(ram)}; fixed reservations: {len(fixed)}; "
	      f"active size allocations: {len(dynamic)}")
	for path, size, alignment, ranges in dynamic:
		base = None
		selected = None
		for start, span in ranges:
			end = start + span if span else max(right for _, right in ram)
			candidate = top_down_base(free, size, alignment, end)
			# Linux 4.19 allocates below end first, then frees/rejects if the
			# result is below start; mirror that ordering rather than treating
			# alloc-ranges as a constrained interval search.
			if candidate is not None and candidate >= start:
				base, selected = candidate, (start, end)
				break
		if base is None:
			raise SystemExit(f"NO MEMBLOCK PLACEMENT: {path} size={size:#x} "
					f"alignment={alignment:#x} ranges={ranges}")
		print(f"{path}: {base:#x}-{base + size:#x}; "
		      f"allowed={selected[0]:#x}-{selected[1]:#x}; "
		      f"size={size:#x}; alignment={alignment:#x}")
		free = subtract(free, base, base + size)


if __name__ == "__main__":
	main()
