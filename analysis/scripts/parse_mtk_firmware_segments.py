#!/usr/bin/env python3
"""Inventory MTK 0x200-byte partition wrappers and nested tinysys segments."""

import argparse
import csv
import hashlib
import struct
from pathlib import Path


OUTER_MAGIC = 0x58881688
OUTER_TAIL_MAGIC = 0x58891689
SEGMENT_MAGIC = 0x58901690
OUTER_HEADER_SIZE = 0x200


def parse(path: Path):
	data = path.read_bytes()
	if len(data) < OUTER_HEADER_SIZE or struct.unpack_from("<I", data)[0] != OUTER_MAGIC:
		raise ValueError(f"{path}: not an MTK 0x58881688 image")
	name = data[8:40].split(b"\0", 1)[0].decode("ascii", "replace")
	declared = struct.unpack_from("<I", data, 4)[0]
	if struct.unpack_from("<I", data, 0x30)[0] != OUTER_TAIL_MAGIC:
		raise ValueError(f"{path}: missing 0x58891689 secondary header")
	if struct.unpack_from("<I", data, 0x34)[0] != OUTER_HEADER_SIZE:
		raise ValueError(f"{path}: unexpected outer payload offset")
	end = OUTER_HEADER_SIZE + declared
	if end > len(data):
		raise ValueError(f"{path}: declared outer payload exceeds partition image")
	payload = data[OUTER_HEADER_SIZE:end]
	rows = []
	pos = 0
	index = 0
	while pos + 0x18 <= len(payload) and struct.unpack_from("<I", payload, pos)[0] == SEGMENT_MAGIC:
		magic, header_size, payload_size, field_c, segment_type, segment_flags = struct.unpack_from("<6I", payload, pos)
		if header_size != 0x18:
			break
		payload_start = pos + header_size
		payload_end = payload_start + payload_size
		if payload_end > len(payload):
			break
		rows.append({
			"image": path.name,
			"outer_name": name,
			"outer_sha256": hashlib.sha256(data).hexdigest(),
			"partition_size": len(data),
			"outer_payload_declared": declared,
			"segment_index": index,
			"segment_header_offset": pos,
			"segment_header_size": header_size,
			"segment_payload_offset": payload_start,
			"segment_payload_size": payload_size,
			"segment_field_c_hex": f"0x{field_c:x}",
			"segment_type": segment_type,
			"segment_flags_hex": f"0x{segment_flags:x}",
			"segment_end_offset": payload_end,
			"trailing_outer_payload_bytes": len(payload) - payload_end,
			"unparsed_payload_bytes": "",
			"segment_magic_hex": f"0x{magic:08x}",
		})
		pos = payload_end
		index += 1
	return rows, len(payload), pos, name, declared


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("output", type=Path)
	parser.add_argument("images", nargs="+", type=Path)
	args = parser.parse_args()
	columns = ["image", "outer_name", "outer_sha256", "partition_size",
		"outer_payload_declared", "segment_index", "segment_header_offset",
		"segment_header_size", "segment_payload_offset", "segment_payload_size",
		"segment_field_c_hex", "segment_type", "segment_flags_hex",
		"segment_end_offset", "trailing_outer_payload_bytes",
		"unparsed_payload_bytes", "segment_magic_hex"]
	parsed_images = [(image, parse(image)) for image in args.images]
	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.DictWriter(stream, fieldnames=columns, delimiter="\t", lineterminator="\n")
		writer.writeheader()
		for image, parsed in parsed_images:
			rows, outer_size, parsed_end, name, declared = parsed
			if rows:
				writer.writerows(rows)
			else:
				writer.writerow({"image": image.name, "outer_name": name,
					"outer_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
					"partition_size": image.stat().st_size,
					"outer_payload_declared": declared,
					"unparsed_payload_bytes": outer_size,
					"segment_end_offset": parsed_end})
	print(f"wrote {args.output}; parsed {len(args.images)} MTK images")


if __name__ == "__main__":
	main()
