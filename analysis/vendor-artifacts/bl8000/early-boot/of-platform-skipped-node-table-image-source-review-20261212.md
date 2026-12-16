# `of_platform_bus_create` skip gates and table — Image/source review

Date: 2026-12-12  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Function: `of_platform_bus_create`, VA `0xffffff8008e72dcc`.  
Active source: `sources/linux-4.19.191-stock-reconstruction/drivers/of/platform.c`, SHA-256 `78e63c77a82b3f95e2ae5e39dc92273416282490a6ce559c8854b178c9b72d9e`.

## Evidence and address coverage

Reused the retained raw listing `of-platform-bus-create-stock-disassembly-20261211.s` (SHA-256 `078f9265bd838ba032a1656144a7d03e9d685de48390b44638b63019c8426108`), pseudocode `of-platform-bus-create-ghidra-pseudocode-20261212.c` (SHA-256 `2d7b2404dc82803d2d47c410c6cbb976cce21f1a5c29beb497b3ec2adb0c944a`), and its xref export. These already contain the instruction branches, `of_match_node()` argument and table VA; no function re-export was needed.

The saved Ghidra profile identifies the same Image SHA and raw-binary mapping with file offset 0 at entry `0xffffff8008080000`. The table pointer assembled in the saved listing is VA `0xffffff8009b2d618`; under that explicit raw mapping its file offset is `0x1aad618`. Read only 400 bytes from the original Image at that offset. The retained text extraction is `of-platform-skipped-node-table-image-bytes-20261212.hex`, SHA-256 `d4152e01f0560a2de9d533aaee2d263230cab879145a67e1b0395c8904abb301`.

The first 200-byte `struct of_device_id` record has zeroed `name[32]` and `type[32]`, `compatible[128]` equal to `"operating-points-v2"` followed by NUL/zero padding, and a null `data` pointer. The following 200 bytes are zero, providing the terminating empty record. This is the exact table declared by active source at `drivers/of/platform.c:36-38`.

## Checked branches

At `0xffffff8008e72e0c`, `TBZ w4,#0` bypasses the compatible-property check when `strict` is false. When set, the path calls the property helper at `0xffffff8008e72e20`; a missing property takes the skip/log/return path. This matches active source lines 373-377.

At `0xffffff8008e72e28..0xffffff8008e72e30`, `ADRP/ADD` constructs table VA `0xffffff8009b2d618` and passes it with the bus node to `of_match_node()`. A non-null result branches to the skip/log/return path at `0xffffff8008e72e38`. The recovered Image record therefore confirms the exact `operating-points-v2` skip compatible from source lines 379-381.

If the node is not in the skip table, Image loads `device_node.flags` at bus+`0xe0` and tests bit 4 at `0xffffff8008e72e3c..0xffffff8008e72e44`; an already-set `OF_POPULATED_BUS` flag also skips creation. This matches source lines 383-386. These checks occur before auxdata lookup and device creation.

The generic platform-device tail also matches the active source: Image calls `of_platform_device_create_pdata(bus, bus_id, platform_data, parent)` at `0xffffff8008e730c8` and exits if it returns null (`0xffffff8008e730cc`). It then calls `of_match_node(matches, bus)` at `0xffffff8008e730dc`; a miss exits without child recursion. A match starts `of_get_next_child(bus, NULL)` at `0xffffff8008e730ec`, recursively visits each child at `0xffffff8008e73130`, ignores the recursive return, and advances to the next child. After traversal it sets flag `0x10` on the bus node via `of_node_set_flag` at `0xffffff8008e73160..0xffffff8008e73168`, matching `OF_POPULATED_BUS` at source lines 388-403 and the previously reviewed ignored-child-error behavior.

## Result and limits

The strict-compatible gate, one-entry skip table, populated-bus gate, generic create/match/child-recursion tail, and populated-flag write match active source. No source edit is indicated. Remaining work is the lower device/supplier/resource behavior and the exact factory DT resources that feed it.

The installed REA/Ghidra skill supports `list_documents`, `open_binary`, and address-scoped `read_bytes`, but `list_documents` found no active program. Opening this Image as raw ARM64 with the retained profile succeeded. Both narrow `read_bytes` attempts then timed out during whole-Image import/auto-analysis (390,000 ms and, after the documented setting update, 410,000 ms); neither returned partial bytes. `binary_session` reported `cleanup_pending=false` after the first timeout. The table bytes above were consequently read directly from the authenticated Image at the raw-binary file offset derived from the explicit entry-point mapping, not from an incomplete Ghidra response. No new function listing, pseudocode, or xrefs were requested.

These static gates do not establish which runtime DT nodes reached this function, whether any node was already populated at runtime, or a cause for the first defer observed in attempt #103. Exact #103 LK/FDT identity is not a closure requirement.

No source patch, build, config generation, test, device operation, boot, or flash was performed.
