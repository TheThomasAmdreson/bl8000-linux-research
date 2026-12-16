# `of_platform_bus_create` PrimeCell/AMBA creation branch — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS function: `of_platform_bus_create`, Image VA `0xffffff8008e72dcc`.  
Raw Image listing SHA-256: `078f9265bd838ba032a1656144a7d03e9d685de48390b44638b63019c8426108`.  
Ghidra 12.2 read-only/no-analysis missing-evidence export SHA-256: `d54570bcdca9bcb064eb816821ab775e64748ec6ec69ee6d78f7b8f21c6f25c3`.  
Active `drivers/of/platform.c` SHA-256: `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.  
Stock config evidence: `CONFIG_ARM_AMBA=y` in `stock-config-olddefconfig-20261205.config` and active resolved config artifact.

## Address evidence inventory

Saved Image listing provides raw function instructions. The address-keyed index points to it and now also to the focused Ghidra export. The export requested only missing items: pseudocode and entry references, not a second raw disassembly. It contains 5 references to the entry (4 unconditional calls, 1 data reference); computed or otherwise unrecorded references are not excluded. Text derivatives are `of-platform-bus-create-ghidra-pseudocode-20261212.c` and `of-platform-bus-create-ghidra-xrefs-20261212.tsv`. No separate data table was exported; the selected `matches` and `lookup` tables are function arguments supplied by callers.

## Checked PrimeCell route

Image tests whether the node is compatible with `arm,primecell` at the branch represented in the retained pseudocode. For this match, it takes the AMBA path and does not create a platform device through `of_platform_device_create_pdata`; thus the new reserved-memory call in that platform-device helper does not apply to this branch.

The Image inlines the selected `of_amba_device_create` behavior. It checks node availability and `OF_POPULATED`, allocates an AMBA device, sets a 32-bit coherent DMA mask and points the streaming DMA mask at it, then assigns OF node/fwnode, parent and platform data. It uses the supplied bus ID or the common OF bus-ID helper; reads optional `arm,primecell-periphid`; fills all nine IRQ slots (`AMBA_NR_IRQS=9`) via `irq_of_parse_and_map`; translates resource 0; and calls `amba_device_add` with `iomem_resource`. Address-resource or registration failure releases the AMBA device and clears `OF_POPULATED`; success returns through the caller's no-error path. These operations/order correspond to active `drivers/of/platform.c:226–299` and `include/linux/amba/bus.h`.

The alternative branch creates a platform device using `of_platform_device_create_pdata`, requires a non-NULL device and a match in the supplied bus-match table before recursing, and then marks the bus populated. The recursive child return remains ignored as already reviewed. No source discrepancy was found in the selected PrimeCell/AMBA branch, and no new source edit was made.

## Limits

This closes the Image/source semantic path for the PrimeCell/AMBA branch at the function-body level, not byte-for-byte compiler parity. It does not show that a BL8000 node entered this branch, that `amba_device_add` succeeded at runtime, or what final #103 FDT supplied. The remaining platform population supplier/resource path, exact #103 handoff and wider boot audit remain open. No build, test, config generation, device action, boot or flash was performed.
