# Arm64 `setup_arch()` and FDT handoff review

## Artifact and bounds

- Factory `vendor-4.19.Image` SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Base: `0xffffff8008080000`.
- `setup_arch(char **cmdline_p)`: `0xffffff8009c2cf10..0xffffff8009c2d0e8`.
- `setup_machine_fdt(phys_addr_t dt_phys)`: `0xffffff8009c2d0e8..0xffffff8009c2d248`.
- Raw bodies: `setup-arch-core-stock-disassembly-20261202.s`, `setup-machine-fdt-stock-disassembly-20261202.s`.
- Candidate sources: `arch/arm64/kernel/setup.c`, `arch/arm64/mm/mmu.c`, `drivers/of/fdt.c`.
- Symbol names below were resolved by the validated Image KALLSYMS parser. The separate REA/Ghidra `analyze_function` request for EP0 timed out at the host's 450-second call deadline; this review relies on the retained exact Image listings and direct source/KALLSYMS correlation, not on that incomplete REA request.

## `setup_arch()` Image-to-source route

The first Image block initializes `init_mm` text/data/brk boundaries and stores
`boot_command_line` through the caller's `char **cmdline_p`. It then calls
exact KALLSYMS entries in this order:

1. `early_fixmap_init()` at `0xffffff8009c30f9c`.
2. `early_ioremap_setup()` at `0xffffff8009c47b00` (the compiled body for the
   source `early_ioremap_init()` wrapper).
3. `setup_machine_fdt(__fdt_pointer)` at `0xffffff8009c2d0e8`; x0 is loaded
   from the global `__fdt_pointer` immediately before the call.
4. `parse_early_param()` at `0xffffff8009c2a568`.
5. `cpu_do_switch_mm()` at `0xffffff8008087330`, matching the idmap teardown
   operation in this Image/source path.
6. `arm64_memblock_init`, `paging_init`, `unflatten_device_tree`,
   `bootmem_init`, `request_standard_resources`, `early_ioremap_reset`,
   `psci_dt_init`, `cpu_read_ops`, `smp_init_cpus`, and
   `smp_build_mpidr_hash`, all resolved by exact KALLSYMS to the addresses
   printed in `setup-arch-core-stock-disassembly-20261202.s`.

This ordering agrees with the active `setup_arch()` source through CPU
discovery. `early_ioremap_init()` is a wrapper whose body directly calls the
observed `early_ioremap_setup()` target. The `unflatten_device_tree()` call is
present directly in this Image; the stock config disables ACPI, which explains
the source's `if (acpi_disabled)` compile-time branch. The initial handoff
value is the Image's `__fdt_pointer`; the exact physical DTB supplied to the
historical #103 boot is not proven by this artifact.

## `setup_machine_fdt()` argument and failure path

The Image callsite passes three arguments to the body at
`0xffffff8009c31164`: `x0=dt_phys`, `x1=&stack_size`, `x2=page attributes`.
KALLSYMS labels this address `fixmap_remap_fdt`, but the observed ABI/body is
the source's internal `__fixmap_remap_fdt(dt_phys, size*, prot)` helper. The
one-argument source wrapper has been inlined into `setup_machine_fdt()` (the
callsite itself constructs the three arguments). The permission argument is
selected between the `PAGE_KERNEL_RO` base value and that value with bit
`0x800` (`PTE_NG`) set. This matches source `PROT_DEFAULT`/`PTE_MAYBE_NG`:
`arm64_kernel_unmapped_at_el0()` adds `PTE_NG` when factory
`CONFIG_UNMAP_KERNEL_AT_EL0=y` and the runtime constant CPU capability is
present. The helper rejects zero/misaligned physical addresses, maps the
initial 2-MiB block, checks the FDT magic and a maximum 2-MiB total size, and
maps the extra block range only when needed.

After the helper returns the virtual address, the Image calls exact KALLSYMS
`memblock_reserve` at `0xffffff80083e3de8` with `(dt_phys, size)` before
passing the virtual pointer to exact `early_init_dt_scan()` at
`0xffffff8009c82cf4`. A NULL mapping or false scan
result enters the non-returning error path: it formats the invalid-DTB
diagnostic with the physical pointer and returned virtual address, then
repeats `yield` indefinitely. A successful scan obtains the flat-tree machine
name using `of_flat_dt_get_machine_name()` at `0xffffff8009c821f4`; NULL skips
model logging, otherwise `dump_stack_set_arch_desc()` at
`0xffffff8009c9b1c8` receives the `"%s (DT)"` format and model name, then the
function returns.

The active 4.19.191 source wrapper uses `__fixmap_remap_fdt(dt_phys, &size,
PAGE_KERNEL_RO)`, rejects a missing/misaligned/bad-magic/oversized FDT, maps
additional required blocks, then reserves the physical FDT via
`memblock_reserve()`. It performs reservation before returning, which the
Image's inlined callsite preserves before `early_init_dt_scan()`. The mapping
helper's rejection and size/range checks align with source; the conditional
`PTE_NG` bit matches the active arm64 protection macros and factory selector.
`early_init_dt_scan()` verifies the FDT and scans chosen, memory and root
nodes. Full instruction parity for these helpers is not claimed by this
bounded caller review.

## Audit limits

This closes the direct Image/source handoff sequence for these two callers,
not the full boot: no runtime proof identifies the #103 DTB contents,
`__fdt_pointer` value, ACPI state, or successful completion of each early
memory helper. The workspace's regenerated/live Android DT is not substituted
for that missing historical handoff evidence. No build, test, boot, flash, or
device operation was performed.
