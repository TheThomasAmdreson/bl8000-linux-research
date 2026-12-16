#!/usr/bin/env python3
"""Split the saved focused Ghidra log into per-function evidence facets."""

import re
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "vendor-artifacts/bl8000/early-boot"
application_log = Path.home() / ".config/ghidra/ghidra_12.2_DEV/application.log"
source = root / "usb-hcd-sec-event-callbacks-readonly-export-20261214.log"
names = {
    "0xffffff8008c89c98": "usb-hcd-sec-event-ring-setup",
    "0xffffff8008c89d1c": "usb-hcd-sec-event-ring-cleanup",
    "0xffffff8008c89da0": "usb-hcd-get-sec-event-ring-phys-addr",
    "0xffffff8008c7de8c": "usb-sec-event-ring-cleanup",
    "0xffffff8008c7dea0": "usb-get-sec-event-ring-phys-addr",
}
prefix = re.compile(r"^.*?ExportUsbHcdSecEventCallbacks\.java> ?")
active = None
facet = None
collected = {}
all_lines = application_log.read_text().splitlines()
program_starts = [i for i, line in enumerate(all_lines)
                  if "ExportUsbHcdSecEventCallbacks.java> PROGRAM=" in line]
if not program_starts:
    raise SystemExit("Ghidra export not found in application log")
start = program_starts[-1]
last_entry = "FUNCTION_BEGIN=0xffffff8008c7dea0"
last_function = next(i for i in range(start, len(all_lines)) if last_entry in all_lines[i])
end = next(i for i in range(last_function + 1, len(all_lines))
           if "ExportUsbHcdSecEventCallbacks.java> FUNCTION_END" in all_lines[i])
source.write_text("\n".join(all_lines[start:end + 1]) + "\n")

for original in all_lines[start:end + 1]:
    line = prefix.sub("", original).rstrip()
    if line.startswith("FUNCTION_BEGIN="):
        active = line.split("=", 1)[1].strip()
        collected[active] = {"raw": [], "xrefs-in": [], "xrefs-out": [], "pseudocode": []}
        facet = None
        continue
    if active is None:
        continue
    if line in ("RAW_BEGIN", "XREFS_IN_BEGIN", "XREFS_OUT_BEGIN", "PSEUDOCODE_BEGIN"):
        facet = line.removesuffix("_BEGIN").lower().replace("_", "-")
        continue
    if line in ("RAW_END", "XREFS_IN_END", "XREFS_OUT_END", "PSEUDOCODE_END"):
        facet = None
        continue
    if line == "FUNCTION_END":
        active = None
        facet = None
        continue
    if facet:
        collected[active][facet].append(line)

for address, facets in collected.items():
    stem = names[address]
    for facet, lines in facets.items():
        suffix = {"raw": "stock-disassembly", "xrefs-in": "xrefs-in",
                  "xrefs-out": "xrefs-out", "pseudocode": "ghidra-pseudocode"}[facet]
        path = root / f"{stem}-{suffix}-20261214.{ 's' if facet == 'raw' else 'c' if facet == 'pseudocode' else 'txt' }"
        path.write_text("\n".join(lines).rstrip() + "\n")
        print(f"{address} {facet} {len(lines)} lines -> {path.name}")
