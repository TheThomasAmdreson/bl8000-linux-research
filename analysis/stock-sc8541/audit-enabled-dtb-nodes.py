#!/usr/bin/env python3
"""List compatible nodes from dtc's DTS output with effective status."""

import re
import sys


def main(path):
    stack = []
    rows = []
    for line in open(path, encoding="utf-8"):
        node = re.match(r"\s*(?:[\w-]+:\s*)?([^\s{};]+)\s*\{\s*$", line)
        if node:
            name = node.group(1)
            if name != "/":
                stack.append({"name": name, "compatible": "", "status": "okay"})
            else:
                stack.append({"name": "", "compatible": "", "status": "okay"})
            continue
        if re.match(r"\s*};", line):
            if stack:
                cur = stack.pop()
                if cur["compatible"]:
                    path = "/" + "/".join(x["name"] for x in stack + [cur] if x["name"])
                    rows.append((path, cur["status"], cur["compatible"]))
            continue
        if not stack:
            continue
        if "compatible =" in line:
            stack[-1]["compatible"] = "|".join(re.findall(r'"([^\"]+)"', line))
        status = re.search(r'status\s*=\s*"([^\"]+)"', line)
        if status:
            stack[-1]["status"] = status.group(1)

    print("path\tstatus\tcompatible")
    for row in sorted(rows):
        print("\t".join(row))
    print(f"# compatible nodes={len(rows)} enabled={sum(r[1] != 'disabled' for r in rows)} disabled={sum(r[1] == 'disabled' for r in rows)}", file=sys.stderr)


if __name__ == "__main__":
    main(sys.argv[1])
