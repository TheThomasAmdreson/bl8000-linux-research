# Stock FDT handoff address cross-check — 2026-12-05

## Question and evidence scope

Can the numeric FDT address in the ordinary stock boot be connected to the
static LK `r8` → BL31 Linux `x0` handoff? This is a cross-capture synthesis
for the retained 2026-11-30 stock run, not a register trace, and it does not
identify the final FDT address in experiment #103.

## Same-run observations

`diagnostics/android-stock-boot-20261130/pl_lk.txt` records:

- LK receives the boot tags at `0x49000000`, with tag size `0x5da4`
  (lines 785–820).
- The selected DTB overlay index is 0, and LK loads `lk_main_dtb`, applies
  the overlay, and logs `dtb_overlay`/`lk_dtb_init` completion (lines
  1281–1306).
- LK reserves `dtb_kernel_addr_mb` at `0x47c80000`, size `0x80000`, then
  later logs creation of the same named mblock at the same base and size
  (lines 2430, 3061).
- LK completes its ordinary boot path and logs `jump to linux kernel 64Bit`
  and `jump to K64 0x40080000` (lines 3162–3165).

The same-capture Linux `/proc/iomem` inventory places a reserved range at
`0x47c80000` (`analysis/vendor-artifacts/bl8000/early-boot/stock-lk-linux-memory-crosscheck-20261201.md`).
This supports the lifetime of that LK allocation into Linux, but `/proc/iomem`
does not disclose the FDT pointer register or the bytes of the FDT.

## Static dataflow join

The exact LK Thumb dataflow in
`early-boot/lk-fdt-output-slot-writer-audit-20261201.md` establishes, on the
guarded candidate route:

1. `FUN_4602804c` validates that the `dtb_kernel_addr_mb` reservation result
   equals the expected workspace pointer in local record `+0x20`.
2. The vendor_boot parser writes that same pointer to shared context `+0x3c`
   and to the FDT destination slot used by the merge helper.
3. The coordinator reads context `+0x3c` into `r8`; loader mblock fixups modify
   the tree in place.
4. The K64 loader calls exact shipped BL31 FID `0x82000115` with
   `(x1=kernel_pc, x2=r8, x3=0, x4=1)`. The exact BL31 maps x2 into the prepared
   Linux x0 register.

Joining this static pointer identity with the ordinary stock LK log's
successful reservation and K64 jump strongly supports `r8/x0 = 0x47c80000`
for that stock run, **conditional on that guarded candidate route**. It is a
derived address attribution, not a captured CPU register value. The LK log
does not print `r8`, the SMC argument tuple, or the final FDT bytes, so the
route's exact dynamic execution remains short of direct observation.

## Consequences for #103 and remaining work

Do not transfer `0x47c80000` to #103. The #103 PLLK artifact says `lk log size
0x0`; the flashed image hash is not present among the retained image artifacts,
and its rebuilt candidate DTB is not provably the flashed input. The static
chain proves what a successful route would pass, but cannot determine the
#103 numeric pointer, final fixups, selected overlay/parser state, or the
watchdog reload timing.

For the stock path, the working model is now address-consistent across the
LK reservation log, static LK/BL31 dataflow, and same-capture Linux resource
map. Remaining source-audit work is to reconcile each conditional guard and
FDT mutation against the exact selected stock inputs, and to close the primary
kernel source/config/DT path through the observed USB ACM startup. No source,
Ghidra database, device state or boot image was modified; no build, test,
reboot or flash was performed.
