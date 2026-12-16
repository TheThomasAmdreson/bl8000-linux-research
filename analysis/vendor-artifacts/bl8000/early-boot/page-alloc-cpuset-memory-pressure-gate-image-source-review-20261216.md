# Factory cpuset memory-pressure gate before direct reclaim

Date: 2026-12-16. Static audit only.

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Caller: `__alloc_pages_nodemask` at `0xffffff800839815c`. The checked bytes
are at `0xffffff800839888c–0xffffff8008398898`, immediately before the
`__cpuset_memory_pressure_bump` call.

## Factory evidence and branch

The saved full-function Ghidra export is
`page-alloc-nodemask-image-export-20261212.json` (SHA-256
`f17b5934ce24bdb2c60652ba9c7cbd0593ee65e07d5b0f8acbbb5aa1052efe78`); its
raw listing is also retained in
`page-alloc-nodemask-stock-disassembly-20261212.s`. At `0x839888c` the
instruction bytes are `c8 ce 00 f0` (`ADRP x8`); at `0x8398890` they are
`08 09 43 b9` (`LDR w8,[x8,#0x308]`). Decoding the ADRP immediate from these
bytes gives page `0xffffff8009d73000`; the load therefore reads
`0xffffff8009d73308`. Exact factory KALLSYMS identifies that address as
`cpuset_memory_pressure_enabled` (`cpu-prefer-cpuset-kallsyms-20261206.txt`).
The `CBZ w8` at `0x8398894` skips the call when this global is zero; when
nonzero, `0x8398898` calls `__cpuset_memory_pressure_bump` at
`0xffffff80083096ac`. Its following PSI/reclaim setup is covered by
`page-alloc-direct-reclaim-psi-image-source-review-20261212.md`.

The Ghidra JSON's rendered ADRP operand is inconsistent with decoding its
retained instruction bytes and is deliberately not used to resolve the
target. The decoded address is independently tied to the exact KALLSYMS name.

## Active-source comparison

The exact embedded factory config has `CONFIG_CPUSETS=y` (config SHA-256
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`). Active
`include/linux/cpuset.h:94–100` defines `cpuset_memory_pressure_bump()` as a
test of `cpuset_memory_pressure_enabled` followed by
`__cpuset_memory_pressure_bump()` only when nonzero. Active
`kernel/cgroup/cpuset.c:2762–2790` defines the global and its accounting body.
The factory load/test/call sequence therefore matches the active inline macro
and helper call at bounded branch scope. No source discrepancy or patch was
found.

## Limits

This verifies only the optional cpuset pressure-accounting gate before direct
reclaim. It does not show the runtime global value, whether the helper runs,
whether PSI/reclaim is entered, or whether any allocation succeeds. The source
report's manual ADRP decoding applies only to these recorded bytes; no broad
claim is made about other Ghidra operand renderings. No build, test, config
generation, device access, boot, or flash was performed.
