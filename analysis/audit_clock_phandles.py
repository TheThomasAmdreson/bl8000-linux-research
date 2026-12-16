#!/usr/bin/env python3
"""Check active DT clock references for missing/disabled providers and bad arity."""

import argparse
from collections import defaultdict
from pathlib import Path
import re
import struct
import sys

import libfdt

from audit_dt_provider_phandles import is_active


def prop(fdt, offset, name):
    try:
        return bytes(fdt.getprop(offset, name))
    except libfdt.FdtException:
        return None


def cells(raw):
    if raw is None or len(raw) % 4:
        return None
    return struct.unpack(">" + "I" * (len(raw) // 4), raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb", help="flattened device tree to inspect")
    parser.add_argument("--show-ids", action="store_true",
                        help="print referenced IDs for one-cell providers")
    args = parser.parse_args()

    try:
        with open(args.dtb, "rb") as source:
            fdt = libfdt.Fdt(source.read())
    except (OSError, libfdt.FdtException) as exc:
        parser.error(str(exc))

    nodes = []
    offset, depth = fdt.path_offset("/"), 0
    while True:
        path = fdt.get_path(offset)
        phandle = fdt.get_phandle(offset)
        clock_cells_raw = prop(fdt, offset, "#clock-cells")
        clock_cells = cells(clock_cells_raw)
        compatible = prop(fdt, offset, "compatible")
        nodes.append({
            "offset": offset,
            "path": path,
            "active": is_active(fdt, offset),
            "phandle": phandle,
            "clock_cells": clock_cells[0] if clock_cells else None,
            "compatible": compatible.decode(errors="replace").rstrip("\0")
            if compatible else "",
        })
        try:
            next_offset, next_depth = fdt.next_node(offset, depth)
        except libfdt.FdtException:
            break
        if next_offset < 0 or next_depth < 0:
            break
        offset, depth = next_offset, next_depth

    providers = {node["phandle"]: node for node in nodes if node["phandle"]}
    consumers = 0
    refs = 0
    unresolved = []
    disabled = []
    malformed = []
    used_ids = defaultdict(set)
    id_errors = []

    for node in nodes:
        if not node["active"]:
            continue
        raw = prop(fdt, node["offset"], "clocks")
        if raw is None:
            continue
        values = cells(raw)
        if values is None:
            malformed.append((node["path"], "clocks property is not 32-bit aligned"))
            continue
        consumers += 1
        index = 0
        while index < len(values):
            phandle = values[index]
            index += 1
            provider = providers.get(phandle)
            if provider is None:
                unresolved.append((node["path"], hex(phandle)))
                break
            if not provider["active"]:
                disabled.append((node["path"], provider["path"]))
                break
            count = provider["clock_cells"]
            if count is None:
                malformed.append((node["path"],
                                   f"{provider['path']} lacks #clock-cells"))
                break
            refs += 1
            if count == 1 and index < len(values):
                used_ids[provider["path"]].add(values[index])
            index += count
            if index > len(values):
                malformed.append((node["path"],
                                   f"truncated specifier for {provider['path']}"))
                break

    print(f"active nodes with clocks: {consumers}; clock references: {refs}")
    print(f"unresolved providers: {len(unresolved)}; disabled providers: "
          f"{len(disabled)}; malformed entries: {len(malformed)}")
    for label, entries in (("unresolved", unresolved),
                           ("disabled", disabled),
                           ("malformed", malformed)):
        for entry in entries:
            print(f"{label}: {entry[0]} -> {entry[1]}")

    active_providers = {}
    for node in nodes:
        if node["active"] and node["phandle"] and node["clock_cells"] is not None:
            active_providers[node["path"]] = node["compatible"].replace("\0", ",")
    print(f"active clock-capable DT providers: {len(active_providers)}")

    limits = {
        "mediatek,mt6877-topckgen": "CLK_TOP_NR_CLK",
        "mediatek,mt6877-infracfg_ao": "CLK_IFRAO_NR_CLK",
        "mediatek,mt6877-apmixedsys": "CLK_APMIXED_NR_CLK",
        "mediatek,mt6877-scpsys": "SCP_NR_SYSS",
        "mediatek,mt6877-scp_adsp": "CLK_SCP_PAR_NR_CLK",
        "mediatek,mt6877-audiosys": "CLK_AUDSYS_NR_CLK",
        "mediatek,mt6877-imp_iic_wrap_c": "CLK_IMPC_NR_CLK",
        "mediatek,mt6877-imp_iic_wrap_e": "CLK_IMPE_NR_CLK",
        "mediatek,mt6877-imp_iic_wrap_s": "CLK_IMPS_NR_CLK",
        "mediatek,mt6877-imp_iic_wrap_ws": "CLK_IMPWS_NR_CLK",
        "mediatek,mt6877-imp_iic_wrap_w": "CLK_IMPW_NR_CLK",
        "mediatek,mt6877-imp_iic_wrap_n": "CLK_IMPN_NR_CLK",
        "mediatek,mt6877-mfgcfg": "CLK_MFGCFG_NR_CLK",
        "mediatek,mt6877-dispsys": "CLK_MM_NR_CLK",
        "mediatek,mt6877-imgsys1": "CLK_IMGSYS1_NR_CLK",
        "mediatek,mt6877-imgsys2": "CLK_IMGSYS2_NR_CLK",
        "mediatek,mt6877-vdecsys": "CLK_VDE2_NR_CLK",
        "mediatek,mt6877-vencsys": "CLK_VEN1_NR_CLK",
        "mediatek,mt6877-camsys_main": "CLK_CAM_M_NR_CLK",
        "mediatek,mt6877-camsys_rawa": "CLK_CAM_RA_NR_CLK",
        "mediatek,mt6877-camsys_rawb": "CLK_CAM_RB_NR_CLK",
        "mediatek,mt6877-ipesys": "CLK_IPE_NR_CLK",
        "mediatek,mt6877-mdpsys": "CLK_MDP_NR_CLK",
    }
    binding = (Path(__file__).resolve().parents[1] /
               "sources/linux-4.19.191-kernel110-platform-base/include/dt-bindings/clock/mt6877-clk.h")
    try:
        binding_text = binding.read_text()
    except OSError as exc:
        parser.error(f"cannot read MT6877 clock bindings: {exc}")
    clock_limits = {
        name: int(value)
        for name, value in re.findall(
            r"^#define\s+(\w+)\s+(\d+)\s*$", binding_text, re.M)
    }
    for path, ids in used_ids.items():
        provider = next(node for node in nodes if node["path"] == path)
        limit_name = next((limit for compatible, limit in limits.items()
                           if compatible in provider["compatible"]), None)
        if limit_name is None:
            id_errors.append((path, "no MT6877 clock-binding map"))
            continue
        limit = clock_limits.get(limit_name)
        if limit is None:
            id_errors.append((path, f"missing binding constant {limit_name}"))
        elif any(clock_id >= limit for clock_id in ids):
            id_errors.append((path, f"ID {max(ids)} outside 0..{limit - 1}"))
    print(f"out-of-range clock IDs: {len(id_errors)}")
    for path, reason in id_errors:
        print(f"clock ID error: {path}: {reason}")
    if args.show_ids:
        for path, compatible in sorted(active_providers.items()):
            print(f"provider {path}: {compatible}")
        for path in sorted(used_ids):
            ids = sorted(used_ids[path])
            print(f"IDs {path}: {len(ids)} used, range {ids[0]}..{ids[-1]}")
    if unresolved or disabled or malformed or id_errors:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
