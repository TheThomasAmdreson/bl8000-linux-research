#!/usr/bin/env python3
"""Audit active DT provider phandle arrays used by early/platform drivers."""

import argparse
import re
import struct
import sys

import libfdt


SPEC_PROPS = {
    "clocks": "#clock-cells",
    "gpios": "#gpio-cells",
    "resets": "#reset-cells",
    "power-domains": "#power-domain-cells",
    "phys": "#phy-cells",
    "pwms": "#pwm-cells",
    "iommus": "#iommu-cells",
    "dmas": "#dma-cells",
    "mboxes": "#mbox-cells",
    "interconnects": "#interconnect-cells",
    "interrupts-extended": "#interrupt-cells",
    "io-channels": "#io-channel-cells",
    "gpio": "#gpio-cells",
    "enable-gpio": "#gpio-cells",
    "mt6360,intr_gpio": "#gpio-cells",
    "mt6360pd,intr_gpio": "#gpio-cells",
    "sc8541,intr_gpio": "#gpio-cells",
}
PHANDLE_LIST_PROPS = {
    "memory-region", "operating-points-v2", "cpu-idle-states", "cpu",
    "mediatek,emi-reg", "mediatek,larbs", "dev-conn", "charger",
    "irq-remain", "resource-ctrl", "constraints", "target",
    "bootmode",
    "reg_bases", "reg_base_eint", "mediatek,pwrap-regmap",
    "pwr-regmap", "mmsys_config", "ppi-interrupt-parent", "cpus",
    "scp_clk_ctrl", "ulposc_clksys",
}
NVMEM_PROPS = {"nvmem", "nvmem-cells"}


def raw_prop(fdt, node, name):
    try:
        return bytes(fdt.getprop(node, name))
    except libfdt.FdtException:
        return None


def u32s(raw):
    if raw is None or len(raw) % 4:
        return None
    return struct.unpack(">" + "I" * (len(raw) // 4), raw)


def is_active(fdt, node):
    current = fdt.get_path(node)
    if current.startswith("/__"):
        return False
    while True:
        try:
            offset = fdt.path_offset(current)
        except libfdt.FdtException:
            return False
        status = raw_prop(fdt, offset, "status")
        if status is not None and status.split(b"\0", 1)[0] not in (b"okay", b"ok"):
            return False
        if current == "/":
            return True
        current = current.rsplit("/", 1)[0] or "/"


def node_properties(fdt, node):
    result = {}
    try:
        offset = fdt.first_property_offset(node)
    except libfdt.FdtException:
        return result
    while offset >= 0:
        try:
            prop = fdt.get_property_by_offset(offset)
            result[prop.name] = bytes(prop)
            offset = fdt.next_property_offset(offset)
        except libfdt.FdtException:
            break
    return result


def inherited_phandle(fdt, path, property_name):
    current = path
    while True:
        try:
            node = fdt.path_offset(current)
        except libfdt.FdtException:
            return None
        values = u32s(raw_prop(fdt, node, property_name))
        if values:
            return values[0]
        if current == "/":
            return None
        current = current.rsplit("/", 1)[0] or "/"


def check_gic_specifier(fdt, path, provider, cells):
    """Validate the architectural interrupt ID fields for GICv3."""
    compatible = raw_prop(fdt, provider["offset"], "compatible") or b""
    if b"arm,gic-v3\0" not in compatible or len(cells) != 3:
        return []
    irq_type, number, _flags = cells
    if irq_type == 0 and number > 987:
        return [(path, "interrupts", f"GICv3 SPI index {number} exceeds 987")]
    if irq_type == 1 and number > 15:
        return [(path, "interrupts", f"GICv3 PPI index {number} exceeds 15")]
    if irq_type not in (0, 1):
        return [(path, "interrupts", f"invalid GICv3 interrupt type {irq_type}")]
    return []


def check_reset_specifier(fdt, path, provider, cells):
    compatible = raw_prop(fdt, provider["offset"], "compatible") or b""
    if b"ti,syscon-reset\0" not in compatible or len(cells) != 1:
        return []
    raw = raw_prop(fdt, provider["offset"], "ti,reset-bits")
    values = u32s(raw)
    if values is None or len(values) % 7:
        return [(path, "resets", "malformed ti,reset-bits table")]
    reset_count = len(values) // 7
    if cells[0] >= reset_count:
        return [(path, "resets",
                 f"reset ID {cells[0]} exceeds provider count {reset_count}")]
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb")
    args = parser.parse_args()
    try:
        with open(args.dtb, "rb") as stream:
            fdt = libfdt.Fdt(stream.read())
    except (OSError, libfdt.FdtException) as exc:
        parser.error(str(exc))

    nodes = []
    offset, depth = fdt.path_offset("/"), 0
    while True:
        nodes.append({
            "offset": offset,
            "path": fdt.get_path(offset),
            "active": is_active(fdt, offset),
            "phandle": fdt.get_phandle(offset),
        })
        try:
            offset, depth = fdt.next_node(offset, depth)
        except libfdt.FdtException:
            break
        if offset < 0 or depth < 0:
            break

    by_phandle = {n["phandle"]: n for n in nodes if n["phandle"]}
    errors = []
    counts = {p: 0 for p in (*SPEC_PROPS, *PHANDLE_LIST_PROPS, *NVMEM_PROPS,
                             "interrupts", "interrupt-parent", "*-supply")}
    for node in nodes:
        if not node["active"]:
            continue
        properties = node_properties(fdt, node["offset"])
        for prop, raw in properties.items():
            cell_prop = SPEC_PROPS.get(prop)
            if cell_prop is None and prop.endswith("-gpios"):
                cell_prop = "#gpio-cells"
            if cell_prop is None:
                continue
            values = u32s(raw)
            if values is None:
                raw = raw_prop(fdt, node["offset"], prop)
                if raw is not None:
                    errors.append((node["path"], prop, "not 32-bit aligned"))
                continue
            index = 0
            while index < len(values):
                phandle = values[index]
                index += 1
                provider = by_phandle.get(phandle)
                if provider is None:
                    errors.append((node["path"], prop,
                                   f"unresolved phandle 0x{phandle:x}"))
                    break
                if not provider["active"]:
                    errors.append((node["path"], prop,
                                   f"provider disabled: {provider['path']}"))
                    break
                cells = u32s(raw_prop(fdt, provider["offset"], cell_prop))
                if not cells:
                    errors.append((node["path"], prop,
                                   f"{provider['path']} lacks {cell_prop}"))
                    break
                count = cells[0]
                if prop == "interrupts-extended":
                    errors.extend(check_gic_specifier(fdt,
                        f"{node['path']} [{prop}]", provider,
                        values[index:index + count]))
                if prop == "resets":
                    errors.extend(check_reset_specifier(fdt,
                        f"{node['path']} [{prop}]", provider,
                        values[index:index + count]))
                counts[prop] = counts.get(prop, 0) + 1
                index += count
                if index > len(values):
                    errors.append((node["path"], prop,
                                   f"truncated specifier for {provider['path']}"))
                    break
        for prop in PHANDLE_LIST_PROPS:
            values = u32s(raw_prop(fdt, node["offset"], prop))
            if values is None:
                raw = raw_prop(fdt, node["offset"], prop)
                if raw is not None:
                    errors.append((node["path"], prop, "not 32-bit aligned"))
                continue
            for phandle in values:
                provider = by_phandle.get(phandle)
                if provider is None:
                    errors.append((node["path"], prop,
                                   f"unresolved phandle 0x{phandle:x}"))
                elif not provider["active"]:
                    errors.append((node["path"], prop,
                                   f"provider disabled: {provider['path']}"))
                else:
                    counts[prop] += 1

        # NVMEM references are plain phandles, but nvmem-cells points to a
        # child cell node rather than to the provider itself. Validate both
        # the cell's parent provider and its offset/length tuple.
        for prop in NVMEM_PROPS:
            values = u32s(raw_prop(fdt, node["offset"], prop))
            if values is None:
                raw = raw_prop(fdt, node["offset"], prop)
                if raw is not None:
                    errors.append((node["path"], prop, "not 32-bit aligned"))
                continue
            for phandle in values:
                target = by_phandle.get(phandle)
                if target is None:
                    errors.append((node["path"], prop,
                                   f"unresolved phandle 0x{phandle:x}"))
                    continue
                if not target["active"]:
                    errors.append((node["path"], prop,
                                   f"target disabled: {target['path']}"))
                    continue
                if prop == "nvmem-cells":
                    parent_path = target["path"].rsplit("/", 1)[0] or "/"
                    parent = next((item for item in nodes
                                   if item["path"] == parent_path), None)
                    reg = u32s(raw_prop(fdt, target["offset"], "reg"))
                    if parent is None or not parent["active"]:
                        errors.append((node["path"], prop,
                                       f"cell parent is missing or disabled: {parent_path}"))
                    elif reg is None or len(reg) != 2:
                        errors.append((node["path"], prop,
                                       f"cell {target['path']} has invalid reg tuple"))
                counts[prop] += 1

        for prop, raw in properties.items():
            if (prop == "interrupt-parent"
                    or re.fullmatch(r"pinctrl-\d+", prop)
                    or prop.endswith("-supply")):
                values = u32s(raw)
                if values is None:
                    errors.append((node["path"], prop, "not 32-bit aligned"))
                    continue
                for phandle in values:
                    provider = by_phandle.get(phandle)
                    if provider is None:
                        errors.append((node["path"], prop,
                                       f"unresolved phandle 0x{phandle:x}"))
                    elif not provider["active"]:
                        errors.append((node["path"], prop,
                                       f"provider disabled: {provider['path']}"))
                    else:
                        key = "*-supply" if prop.endswith("-supply") else prop
                        counts[key] = counts.get(key, 0) + 1

        irq_raw = properties.get("interrupts")
        irq_values = u32s(irq_raw)
        if irq_values is not None:
            irq_phandle = inherited_phandle(fdt, node["path"], "interrupt-parent")
            provider = by_phandle.get(irq_phandle)
            if provider is None:
                errors.append((node["path"], "interrupts",
                               "no valid inherited interrupt-parent"))
            elif not provider["active"]:
                errors.append((node["path"], "interrupts",
                               f"interrupt controller disabled: {provider['path']}"))
            else:
                irq_cells = u32s(raw_prop(fdt, provider["offset"], "#interrupt-cells"))
                if not irq_cells or not irq_cells[0] or len(irq_values) % irq_cells[0]:
                    errors.append((node["path"], "interrupts",
                                   f"bad specifier length for {provider['path']}"))
                else:
                    for start in range(0, len(irq_values), irq_cells[0]):
                        errors.extend(check_gic_specifier(fdt,
                            node["path"], provider,
                            irq_values[start:start + irq_cells[0]]))
                    counts["interrupts"] += len(irq_values) // irq_cells[0]

    print("active provider references: " + ", ".join(
        f"{name}={count}" for name, count in sorted(counts.items())
        if count or name == "target"))
    print(f"provider reference errors: {len(errors)}")
    for path, prop, reason in errors:
        print(f"{path} [{prop}]: {reason}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
