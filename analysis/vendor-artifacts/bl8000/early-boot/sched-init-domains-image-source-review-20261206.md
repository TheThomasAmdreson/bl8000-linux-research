# Factory `sched_init_domains` entry path — 2026-12-06

## Evidence identity

- Authority: `vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Factory symbol: `sched_init_domains`, entry `0xffffff800828df3c` (Image offset `0x20df3c`).
- Bounded body: `0xffffff800828df3c..0xffffff800828dfe7`; the next address `0xffffff800828dfe8` is the separate `build_sched_domains` entry.
- Raw instructions: `sched-init-domains-image-disassembly-20261206.s`, SHA-256 `e8294628fa4a5df3bb2e6766218a054bfe7f3f0c625370140c649a98dd3e444f`.
- Read-only Ghidra export: `sched-init-domains-pseudocode-20261206.c`, SHA-256 `7e4e9919c7ad595c1d4d0c62df17e4664fc6d3d5cfd96bac20c5a7eece4fde02`.
- Exact symbol lookups: `sched-init-domains-kallsyms-20261206.txt`, SHA-256 `545630ff0efe51a57e6fae80557ce6bc76e642680be13d2523bc5c621a91732f`.

The saved project was opened through Ghidra headless `-readOnly -noanalysis`; no Image import or automatic whole-program analysis was run. The pseudocode exporter does not retain KALLSYMS names in the function body, so register-level instructions and the exact symbol/address files are used together below.

## Recovered function and ABI

| Item | Recovery | Evidence grade |
|---|---|---|
| Function | `sched_init_domains` | Exact factory KALLSYMS entry at `0xffffff800828df3c` |
| Input | `x0 = const struct cpumask *cpu_map` | Entry stores incoming `x0`; later reads first mask word; matches active 4.19 declaration |
| Return | `w0 = build_sched_domains(...)` result | Exact call result saved and returned after sysctl registration |
| Initial temporary-mask state | Stores zero to `0xffffff800a0e55c8`, `...55d0`, and `...55d8` | Exact instructions and exact KALLSYMS: `sched_domains_tmpmask`, `sched_domains_tmpmask2`, and `fallback_doms` |
| Current partition count | Stores `1` at `0xffffff800a0e55e0` | Exact instruction and exact KALLSYMS symbol `ndoms_cur` |
| Current partition pointer | Stores allocation or fallback address at `0xffffff800a0e55e8` | Exact instructions and exact KALLSYMS symbol `doms_cur` |

## Call and data flow

1. The function clears `sched_domains_tmpmask`, `sched_domains_tmpmask2`, and
   `fallback_doms`, then calls the exact KALLSYMS function
   `topology_update_cpu_topology` at `0xffffff80088b1cd4`. This is the factory
   name; the active source wrapper `arch_update_cpu_topology()` resolves to
   this platform operation in the current reconstruction.
2. It allocates an 8-byte pointer array through exact KALLSYMS
   `kmem_cache_alloc_trace` at `0xffffff80083ecddc` (arguments include size
   `8`). On a null result it uses `fallback_doms`; otherwise it stores the
   returned array pointer in `doms_cur`. With `ndoms_cur=1`, this matches the
   active `alloc_sched_domains(1)` success/fallback behavior. The factory
   emits the underlying allocator call directly rather than a separate
   `alloc_sched_domains` symbol at this site.
3. It calls exact KALLSYMS `housekeeping_cpumask(0x20)` at
   `0xffffff8008298b28`. The argument exactly equals the active
   `HK_FLAG_DOMAIN` enum value. The returned mask is ANDed with input
   `cpu_map`; the resulting mask is stored in the one current partition slot.
4. It calls exact KALLSYMS `build_sched_domains(mask, NULL)` at
   `0xffffff800828dfe8`, the start of the bounded body in
   `build-sched-domains-image-disassembly-20261206.s`.
5. It saves that return value, calls exact KALLSYMS
   `register_sched_domain_sysctl` at `0xffffff8008291084`, restores the saved
   value to `w0`, and returns.

## Source comparison and limits

The active `kernel/sched/topology.c::sched_init_domains()` has the same
semantic sequence: initialize temporary/fallback masks, update CPU topology,
create one current domain (or use fallback storage), intersect `cpu_map` with
`housekeeping_cpumask(HK_FLAG_DOMAIN)`, build scheduler domains, register the
sysctl, and return the build result. This confirms the Image's boot-time entry
into scheduler-domain setup and the `HK_FLAG_DOMAIN` value used at that point.

This closes the exact callee identities and temporary-global names for this
function. The active `struct cpumask`/`doms_cur` compiler-produced offsets have
not been checked against the Image. This is a bounded function review; it does
not close the larger EAS performance-domain builder, UCLAMP consumer parity,
scheduler initialization as a whole, or the boot audit. No source was changed,
and no build, test, device, reboot, or flash was performed.
