#!/usr/bin/env python3
"""Screen effective DT property names for selected-tree C/header parser literals.

This is a lexical coverage aid only. A literal match does not prove that the
active node reaches the code; a miss may still be handled through a generic OF
API, binding macro, or a parent driver.
"""

import argparse
import csv
import json
import re
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path


GENERIC_EXACT = {
	"#address-cells", "#clock-cells", "#dma-cells", "#interrupt-cells",
	"#io-channel-cells", "#iommu-cells", "#mbox-cells", "#phy-cells",
	"#power-domain-cells", "#reset-cells", "#size-cells", "#sound-dai-cells",
	"#thermal-sensor-cells", "#gpio-cells", "#pinctrl-cells", "compatible",
	"status", "phandle", "linux,phandle", "name", "device_type", "model",
	"reg", "reg-names", "ranges", "dma-ranges", "interrupt-parent",
	"interrupts", "interrupts-extended", "interrupt-names", "clocks",
	"clock-names", "resets", "reset-names", "dmas", "dma-names",
	"iommus", "power-domains", "power-domain-names", "memory-region",
	"memory-region-names", "nvmem-cells", "nvmem-cell-names", "io-channels",
	"io-channel-names", "gpios", "gpio", "pinctrl-names", "pinctrl-0",
	"pinctrl-1", "pinctrl-2", "pinctrl-3", "status", "#interrupt-cells",
	"#address-cells", "#size-cells", "no-map", "reusable", "size",
	"alignment", "alloc-ranges", "bootargs", "stdout-path", "linux,cma",
	"cpu", "operating-points-v2", "opp-hz", "opp-microvolt", "opp-supported-hw",
	"phys",
	"regulator-name", "regulator-min-microvolt", "regulator-max-microvolt",
	"regulator-boot-on", "regulator-always-on", "regulator-enable-ramp-delay",
	"regulator-active-discharge", "regulator-allow-bypass", "regulator-ramp-delay",
	"regulator-settling-time-up-us", "regulator-settling-time-down-us",
	"regulator-min-microamp", "regulator-max-microamp", "regulator-initial-mode",
	"regulator-state-mem", "regulator-state-standby", "regulator-state-disk",
	"regulator-mode", "regulator-suspend-microvolt", "regulator-off-in-suspend",
	"#cooling-cells", "cooling-device", "thermal-sensors", "trips",
	"interrupt-controller", "dma-coherent", "dma-ranges", "enable-method",
	"clock-frequency", "assigned-clocks", "assigned-clock-parents",
	"assigned-clock-rates", "cpu-idle-states", "phandle", "linux,phandle",
}
GENERIC_PREFIXES = (
	"pinctrl-", "bias-", "drive-", "input-", "output-", "slew-",
	"regulator-state-", "opp-", "cooling-",
)


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("inventory", type=Path)
	parser.add_argument("source_root", type=Path)
	parser.add_argument("output", type=Path)
	args = parser.parse_args()
	node_properties = defaultdict(set)
	with args.inventory.open(newline="") as stream:
		for row in csv.DictReader(stream, delimiter="\t"):
			if row["effective_status"] != "okay" or row["path"].startswith("/__"):
				continue
			node_properties[row["path"]].update(json.loads(row["properties"]))
	property_nodes = defaultdict(list)
	for path, properties in node_properties.items():
		for prop in properties:
			property_nodes[prop].append(path)
	search_properties = [prop for prop in property_nodes
		if prop not in GENERIC_EXACT and not prop.startswith(GENERIC_PREFIXES)
		and len(prop) > 4]
	# A multi-pattern `rg --only-matching` emits only the leftmost match on a
	# source line. Short literals can therefore hide longer DT keys on the same
	# line (for example `ti` hid `nvmem-cell-masks`). Let ripgrep select matching
	# lines, then identify all property literals on each selected line.
	hit_files = defaultdict(list)
	needles = sorted((prop.encode("utf-8") for prop in search_properties),
		key=len, reverse=True)
	matcher = re.compile(b"|".join(re.escape(item) for item in needles))
	with tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False) as patterns:
		patterns.write("\n".join(search_properties) + "\n")
		pattern_path = patterns.name
	try:
		proc = subprocess.Popen(("rg", "--no-ignore", "--no-heading", "--line-number", "--with-filename",
			"--fixed-strings", "--file", pattern_path, "--glob", "*.c",
			"--glob", "*.h", "--glob", "Kconfig", "--glob", "Makefile",
			str(args.source_root)), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
		for raw_line in proc.stdout:
			filename, _, contents = raw_line.partition(b":")
			relpath = Path(filename.decode("utf-8", errors="replace")).relative_to(
				args.source_root).as_posix()
			found = {match.group().decode("utf-8") for match in matcher.finditer(contents)}
			for prop in found:
				if relpath not in hit_files[prop] and len(hit_files[prop]) < 4:
					hit_files[prop].append(relpath)
		stderr = proc.stderr.read().decode("utf-8", errors="replace")
		status = proc.wait()
		if status not in (0, 1):
			raise RuntimeError(stderr)
	finally:
		Path(pattern_path).unlink(missing_ok=True)
	no_literal = [prop for prop in search_properties if prop not in hit_files]
	args.output.parent.mkdir(parents=True, exist_ok=True)
	with args.output.open("w", newline="") as stream:
		writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
		writer.writerow(("property", "active_node_count", "classification",
			"selected_tree_literal_hit", "sample_paths", "sample_source_files"))
		for prop, paths in sorted(property_nodes.items(),
				key=lambda pair: (-len(pair[1]), pair[0])):
			alias_metadata = all(path == "/aliases" for path in paths)
			generic = (alias_metadata or prop in GENERIC_EXACT or
				prop.startswith(GENERIC_PREFIXES))
			short = len(prop) <= 4 and not generic and prop not in hit_files
			writer.writerow((prop, len(paths), "generic-convention" if generic else
				("short-token-review" if short else "driver-literal-screen"),
				"yes" if prop in hit_files else
				("n/a" if generic or short else "no"), ",".join(paths[:4]),
				",".join(hit_files.get(prop, [])[:4])))
	short_count = sum(1 for prop, paths in property_nodes.items()
		if len(prop) <= 4 and prop not in GENERIC_EXACT and
		all(path != "/aliases" for path in paths))
	print(f"runtime_nodes={len(node_properties)}; unique_properties={len(property_nodes)}; "
		f"generic_convention={len(property_nodes)-len(search_properties)-short_count}; "
		f"short_token_review={short_count}; "
		f"literal_screened={len(search_properties)}; literal_hits={len(hit_files)}; "
		f"no_literal={len(no_literal)}; output={args.output}")
	for prop in sorted(no_literal):
		print(f"NO_LITERAL\t{prop}\t{len(property_nodes[prop])}\t"
			+ ",".join(property_nodes[prop][:3]))


if __name__ == "__main__":
	main()
