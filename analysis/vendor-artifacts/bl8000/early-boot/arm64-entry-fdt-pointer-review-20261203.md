# ARM64 entry preservation of the boot FDT pointer

## Artifact and method

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`
- SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`
- Image physical/load base used for symbol VAs: `0xffffff8008080000`.
- The Image header at file offset `0` branches to `stext` at file offset `0x01ba0000` (KALLSYMS VA `0xffffff8009c20000`). The bounded raw instruction stream was independently decoded from the exact Image bytes with LLVM MC, target `aarch64`; KALLSYMS addresses were checked against `vendor-kallsyms-arm64-entry-20261130.txt` and `vendor-kallsyms-entry-internals-20261130.txt`.
- Active source: `sources/linux-4.19.191-stock-reconstruction/arch/arm64/kernel/head.S` and `arch/arm64/kernel/setup.c`.

## Entry argument and preserved registers

At `stext` (`0xffffff8009c20000`, Image offset `0x01ba0000`), the exact call sequence is:

| Offset | VA | Instruction/target | Effect |
|---:|---|---|---|
| `0x01ba0000` | `0xffffff8009c20000` | `bl 0xffffff8009c20020` (`preserve_boot_args`) | Saves firmware/LK arguments before later setup calls. |
| `0x01ba0004` | `0xffffff8009c20004` | `bl 0xffffff8009246008` (`el2_setup`) | EL2-to-EL1 setup. |
| `0x01ba0008` | `0xffffff8009c20008` | `adrp x23, __PHYS_OFFSET`; `and x23, x23, #0x1fffff` | Calculates the image-alignment/KASLR offset. |
| `0x01ba0010` | `0xffffff8009c20010` | `bl 0xffffff8009246184` (`set_cpu_boot_mode_flag`) | Stores CPU boot-mode state. |
| `0x01ba0014` | `0xffffff8009c20014` | `bl 0xffffff8009c20040` (`__create_page_tables`) | Builds the early mappings. |
| `0x01ba0018` | `0xffffff8009c20018` | `bl 0xffffff8009246648` (`__cpu_setup`) | Configures the CPU before MMU enable. |
| `0x01ba001c` | `0xffffff8009c2001c` | `b 0xffffff800924636c` (`__primary_switch`) | Continues through the primary MMU switch. |

At `preserve_boot_args` (`0xffffff8009c20020`), the Image begins with `mov x21, x0`, then addresses `boot_args` at VA `0xffffff8009d65000` and stores `x21,x1` and `x2,x3` as two pairs. It executes `dmb sy`, sets the invalidation length to `0x20`, and tail-branches to `__inval_dcache_area`. Thus original entry `x0` is retained in `x21` across the page-table and CPU-setup calls; `x1-x3` are saved as boot arguments, not treated as the FDT pointer.

This matches `head.S`: its entry contract says `x0` is the physical FDT address; `preserve_boot_args` copies `x0` into `x21`, stores all four boot registers, then invalidates the cache lines covering `boot_args`.

## Transfer into `setup_arch()` state

The exact Image KALLSYMS identifies `__primary_switched` at VA `0xffffff8009c20280` (offset `0x01ba0280`). Its bounded instructions set the initial stack and vectors, then execute the equivalent of `str x21, [__fdt_pointer]`. The global is independently identified by KALLSYMS at VA `0xffffff8009d29398` (offset `0x01ca9398`). The compiled `ADRP` page plus `#0x398` store offset resolve to that symbol. The source declares `phys_addr_t __fdt_pointer __initdata` in `arch/arm64/kernel/setup.c`; `__initdata` is outside the BSS interval that `__primary_switched` clears immediately after this store. The function later branches to `start_kernel`.

`setup_arch()` subsequently loads that same `__fdt_pointer` and passes it as `x0` to `setup_machine_fdt()`, as already recorded in `setup-arch-fdt-source-review-20261202.md`. The entry-to-setup chain is therefore statically closed for this Image:

`LK entry x0 (FDT physical address)` → `x21` → `__fdt_pointer` → `setup_machine_fdt(dt_phys)`.

## Limits

This proves the factory Image's static register/data flow and its correspondence with active `head.S`/`setup.c`. It does not recover the numeric `x0` value, the exact FDT bytes handed to historical attempt #103, or prove that #103 followed the normal LK route. The #103 final handoff FDT remains an open runtime artifact gap. No build, test, boot, flash, reboot, or device operation was performed.

## Same-stock-capture placement confirmation (2026-12-05)

The exact Image header's `text_offset=0x80000`, `image_size=0x027fb000`, and
flags `0x0a` have now been joined to the same-capture factory config and LK
placement log. The 2 MiB aligned base `0x40000000` plus text offset equals
LK's reserved/jump address `0x40080000`; the `0x7c00000` kernel workspace ends
exactly where LK begins the `0x80000` DTB workspace at `0x47c80000`. The
factory config's 4 KiB page selection agrees with the header flags. Details:
`stock-image-header-lk-address-crosscheck-20261205.md`. This strengthens the
ordinary stock address/layout cross-check only; it does not provide #103's
register values or FDT bytes.
