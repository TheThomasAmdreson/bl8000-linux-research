# Factory `sched_asym_cpucapacity` key lifetime

Date: 2026-12-06

## Evidence identity

- Authority: exact shipped BL8000 factory Image
- Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Exact KALLSYMS: `sched_asym_cpucapacity` at `0xffffff800a0e55c0`; `static_key_initialized` at `0xffffff8009d73160`
- Exact helper identities: `__ll_sc_atomic_add` at `0xffffff800864dfb8`; `__ll_sc_atomic_sub` at `0xffffff800864e0d8`
- Raw function listings: `build-sched-domains-image-disassembly-20261206.s`, `partition-sched-domains-image-disassembly-20261206.s`

## Build-side increment

`build_sched_domains` is `0xffffff800828dfe8..0xffffff800828efc4`. It initializes a local aggregate flag at `[fp-0xc]` to zero (`0x828e528`). While processing built domains it ORs a per-domain boolean into that flag (`0x828e844..0x828e850`). At function tail it tests bit 0 (`0x828eeec`) and, if set, checks that `static_key_initialized == 1` (`0x828eef0..0x828eefc`). The guarded call passes `w0=1`, `x1=0xffffff800a0e55c0`, and calls `__ll_sc_atomic_add` (`0x828ef00..0x828ef0c`). Thus the factory Image directly proves that successful builds containing the relevant asym-capacity domain increment this global key after domain attachment. The local flag's precise source-level producer is still to be compared with the inner domain-building logic before claiming exact source member/variable names.

## Partition-side decrement

`partition_sched_domains` is `0xffffff800828efc4..0xffffff800828f960`. In its old-domain processing loop, it reaches `0x828f188..0x828f1b0`: a domain-related pointer is tested for non-null, `static_key_initialized` is checked for value 1, then the code calls `__ll_sc_atomic_sub` with `w0=1` and `x1` still pointing at `sched_asym_cpucapacity`. The Image therefore proves a matching decrement on the old-domain removal path. The exact pointer's source-level identity and loop condition should be verified against the complete recovered `detach_destroy_domains` semantics; it must not be generalized to every partition rebuild without that check.

The earlier direct-xref scan missed both operations because the key address is formed with `ADRP+ADD` and passed to an atomic helper, rather than directly loaded/stored by those instructions. Its conclusion that no factory writer was found is superseded. The saved Ghidra BSS mapping limitation still applies to querying the key's initial byte; the producer and consumer evidence comes from raw Image instructions plus exact KALLSYMS.

## Reconstruction consequence

The active `sources/linux-4.19.191-stock-reconstruction/kernel/sched/topology.c` already had `sd_asym_cpucapacity` per-CPU domain tracking, but lacked the global key and lifetime management. Restored the BL8000 comparison implementation into the active source: `DEFINE_STATIC_KEY_FALSE`, `asym_cpu_capacity_level()` and the `SD_ASYM_CPUCAPACITY` domain flag, increment after successful domain attachment, and decrement when the detached CPU's asym-domain pointer is present. The exact Image establishes the add/sub call sites and key address; the BL8000 tree supplies source-level structure for the level selection and pointer predicate. This is now an uncompiled reconstruction candidate. File SHA-256 after edit: `c85eae13c4e9cfa0a103e9558e2a86c186b7e4fdd376757fb78c094e1527af64`; `sched.h` SHA-256: `b53dc98148cc630da76ac995e1a40a78bc7db901b986034665d2a2cec1975961`. No build, test, device, or flash operation was performed.
