# Stock initcall table reconstruction

Date: 2026-12-01  
Exact artifact: `../vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`

## Method and limits

`analysis/scripts/extract_bl8000_initcalls.py` validates the 168,096 KALLSYMS names/markers, selects `__initcall_*` descriptor symbols, reads the first 64-bit callback pointer at each symbol's Image offset, and resolves the greatest KALLSYMS symbol at or below that pointer. The linked Image contains 1,030 such descriptor records. ELF wrapper `.data` starts at file offset `0x40`, has exactly Image size, and is byte-identical to the Image. Stock config says `CONFIG_KALLSYMS_BASE_RELATIVE=n`, so the recorded KALLSYMS values are absolute kernel VAs for this mapping.

These records show callbacks linked into initcall descriptor storage. They do not prove that a callback actually ran, that its probe succeeded, or that Linux reached its level in any particular run. The `__initcall_*` labels contain generated numeric identifiers; those are not initcall levels. Levels were decoded from valid suffixes (`early`, `0`–`7`, sync suffixes, `rootfs`, `con`, `security`) and cross-checked against `include/linux/init.h` macros and `include/asm-generic/vmlinux.lds.h:INIT_CALLS`. The observed descriptor-level sequence is consistent with the linker script. Within-level order is the descriptor address order, matching the linker script's retained input-section order.

Most targets resolve exactly to named `.cfi_jt` entries; for other records the closest symbol may be a shared/packed CFI jump-table symbol, so its offset is retained and is not renamed as the callback. Callback identity is independently carried by the descriptor's `__initcall_*` symbol name. The generated full table is `initcall-descriptor-callbacks-20261201.md`.

## Confirmed source-level dispatch model

- `early` entries occupy the range `[__initcall_start, __initcall0_start)` and are iterated by `do_pre_smp_initcalls()` before SMP startup; source `init/main.c` emits `trace_initcall_level("early")`, then calls `do_one_initcall(initcall_from_entry(fn))` for every entry.
- `do_basic_setup()` calls `do_initcalls()`. That iterates initcall levels in array order; `do_initcall_level(level)` parses level-specific boot options, emits `trace_initcall_level`, and invokes entries from `initcall_levels[level]` to `initcall_levels[level+1]`.
- The linker script concatenates the standard input sections in the order early, 0, 1/1s, 2/2s, 3/3s, 4/4s, 5/5s, rootfs, 6/6s, 7/7s, then console and security initcalls. The linked descriptor sequence reproduces that order (sync levels with no entries do not appear in the sequence).

The function-entry decode concern documented in the first draft of `reconstruction-notes.md` is resolved: the earlier disassembly used Image offsets `0x01ba2f00..0x01ba3350`, which are `0x8000` before the intended area. The correct mapping is `VA - 0xffffff8008080000`; for example `do_pre_smp_initcalls` at `0xffffff8009c2b078` is Image offset `0x01bab078`. The corrected listing shows conventional prologues at `do_pre_smp_initcalls` (`0x01bab078`), `do_basic_setup` (`0x01bab1b0`), and `do_initcall_level` (`0x01bab1f8`), and direct BL callsites from `kernel_init_freeable` at `0x01baafe8` and `0x01baaff8`; `do_basic_setup` calls `do_initcall_level` at `0x01bab1dc`. This matches the source dispatch structure. The erroneous preliminary observation has been superseded; no dispatcher alias or binary mismatch is implied.

## Boot-critical USB observations

The factory Image has built-in initcall descriptors for:

| Callback | Level | Descriptor Image offset | Static consequence |
|---|---:|---:|---|
| `usb_init` | 4 (`subsys`) | `0x01cb8568` | USB core init callback is linked before device level. |
| `usb_phy_generic_init` | 4 (`subsys`) | `0x01cb8570` | Generic USB PHY init callback is linked at level 4. |
| `usb_roles_init` | 4 (`subsys`) | `0x01cb8588` | USB role framework callback is linked at level 4. |
| `mtk_tphy_driver_init` | 6 (`device`) | `0x01cb8ca8` | MediaTek T-PHY platform driver registration callback is linked at device level. |
| `mtu3_driver_init` | 6 (`device`) | `0x01cb93e0` | MTU3 peripheral-controller driver registration callback is linked at device level. |
| `gadget_cfs_init` | 6 (`device`) | `0x01cb9458` | ConfigFS gadget callback is linked at device level. |
| `acmmod_init` | 6 (`device`) | `0x01cb9460` | ACM function callback is linked at device level. |

This ordering supports the expected dependency chain from USB core/role infrastructure to PHY and the peripheral/gadget functions. A focused CFI-stub/data decode now resolves `acmmod_init` all the way to `usb_function_register(&acmusb_func)`; the `"acm"` object, its allocator callbacks, and the exact stock `CONFIG_USB_CONFIGFS_ACM=y` / `CONFIG_USB_F_ACM=y` values are documented in `acmmod-init-stock-function-review-20261201.md`. Thus built-in stock ACM configfs function registration is statically established. Runtime configfs composition, successful MTU3/PHY probe, VBUS/role state, and the exact ACM endpoint that produced the observed #103 host response remain separate runtime and DT/config closure items.

## Dispatcher call graph

KALLSYMS locates `do_pre_smp_initcalls` at VA `0xffffff8009c2b078` (Image offset `0x01bab078`), `do_basic_setup` at VA `0xffffff8009c2b1b0` (`0x01bab1b0`), and `do_initcall_level` at VA `0xffffff8009c2b1f8` (`0x01bab1f8`). The corrected listing confirms function entries and direct caller/loop edges. `kernel_init_freeable` calls `do_pre_smp_initcalls`, later calls `do_basic_setup`; `do_basic_setup` invokes the per-level loop with integer level values 0 through 7; that loop calls `do_initcall_level(level)`. In `do_pre_smp_initcalls`, the descriptor bounds are loaded from Image data at `0x01cb7f20` and `0x01cb7fe8`, and 8-byte callback pointers are walked until the end before calling `do_one_initcall`. Listing: `initcall-entry-boundary-investigation-20261201.s`.

## Files

- Reproducible extractor: `analysis/scripts/extract_bl8000_initcalls.py`
- All descriptors/callback pointers: `early-boot/initcall-descriptor-callbacks-20261201.md`
- Dispatcher-area disassembly: `early-boot/initcall-entry-boundary-investigation-20261201.s`
- KALLSYMS names/addresses around dispatchers: `early-boot/initcall-entry-kallsyms-20261201.txt`
- C reference: `sources/linux-4.19.191-stock-reconstruction/init/main.c` and `include/asm-generic/vmlinux.lds.h`
