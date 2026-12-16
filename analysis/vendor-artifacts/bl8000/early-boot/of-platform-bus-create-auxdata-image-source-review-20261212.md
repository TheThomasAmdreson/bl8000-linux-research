# `of_platform_bus_create` auxdata selection — factory Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
KALLSYMS function: `of_platform_bus_create`, VA `0xffffff8008e72dcc`.  
Reviewed Image branch: `of_dev_lookup(lookup, bus)` is inlined in this function; relevant Image spans `0xffffff8008e72e48..0xffffff8008e72fcc`.  
Raw listing: `of-platform-bus-create-stock-disassembly-20261211.s`, SHA-256 `078f9265bd838ba032a1656144a7d03e9d685de48390b44638b63019c8426108`.  
Active `drivers/of/platform.c` SHA-256 at review: `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.

## Evidence available

The complete retained function listing covers raw instructions and is sufficient to follow this branch. Existing entry/caller evidence is in prior platform-population reports; no standalone Ghidra reference export or pseudocode is retained for this function. The selected auxdata logic consumes the caller-supplied lookup table and node properties rather than an Image-global data table; the exact table contents passed by each population caller remain caller-specific. No new Ghidra query was made because the decisive instructions were already saved.

## Checked branch

At function entry the arguments are `bus=x0`, `matches=x1`, `lookup=x2`, `parent=x3`, `strict=w4`. The saved Image first preserves the lookup pointer, then the inlined lookup branch:

1. If `lookup` is null, it skips the table search and retains null `bus_id` and `platform_data`.
2. Otherwise it walks the auxdata array in `0x20`-byte entries. For each non-null `compatible`, it calls the compatible matcher with the bus node and that string. A matching compatible increments the “compatible seen” count.
3. For a compatible entry, it calls `of_address_to_resource(bus, 0, &res)`. If conversion succeeds, it compares `res.start` with that entry's `phys_addr`; a mismatch continues the first scan. If address conversion fails, or the start matches, the entry is accepted. This matches source's nested `if (!of_address_to_resource(...)) if (res.start != auxdata->phys_addr) continue; return auxdata;` logic.
4. If the first scan finds no compatible entries, it returns no auxdata. If compatible entries existed but none matched the physical address, a second scan accepts only a compatible entry with both `phys_addr == 0` and `name == NULL` (the source's compatible-only fallback).
5. A selected record contributes its `name` and `platform_data`; otherwise both remain null. The later Image call passes these values to `of_platform_device_create_pdata` along with `bus` and `parent`.

The Image spans around first scan, resource comparison and second scan are visible at `0xffffff8008e72e48..0xffffff8008e72f3c` and `0xffffff8008e72f3c..0xffffff8008e72fcc`; the creation call at `0xffffff8008e730c8` passes `bus_id`, `platform_data`, and `parent`. These cases match active `drivers/of/platform.c` lines 304–337 and `of_platform_bus_create()` lines 384–390. No source discrepancy was found for this branch.

## Limits

This closes only auxdata selection and fallback behavior. It does not identify which table a particular BL8000 population caller supplied, prove any #103 node matched an entry, or close the subsequent device creation, supplier-link, child recursion, resource translation, or driver probe paths. Exact #103 final LK FDT and runtime supplier state remain unavailable. No build, test, config generation, device action, boot or flash was performed.
