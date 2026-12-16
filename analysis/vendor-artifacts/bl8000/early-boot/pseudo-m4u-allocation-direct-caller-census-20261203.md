# Factory pseudo-M4U allocation direct-caller census — 2026-12-03

## Method and scope

Scanned the complete factory `vendor-4.19.Image` in aligned 4-byte words for
AArch64 `BL` encodings whose sign-extended `imm26 * 4` target equals the
KALLSYMS addresses of `__pseudo_alloc_mva` (`Image+0xb0f56c`) or
`pseudo_alloc_mva_sg` (`Image+0xb1069c`). The source Image is SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Every reported PC falls in a factory KALLSYMS function range. This is a
direct-call census only: it does not include indirect calls, prove that a
conditional call executes, or attribute any allocation to a particular boot.

## Calls to the common allocator

| Caller address | Factory caller symbol/range | Use category |
| --- | --- | --- |
| `0xffffff8008b9076c` | `pseudo_alloc_mva_sg` (`0xffffff8008b9069c..0xffffff8008b9088c`) | Normal allocation wrapper; aligns inputs, supplies flags/table, returns MVA with original VA offset |
| `0xffffff8008b96da4` | `pseudo_test_alloc_dealloc` (`0xffffff8008b96d08..0xffffff8008b96fd4`) | M4U self-test |
| `0xffffff8008b97418`, `0xffffff8008b97438` | `m4u_test_fake_engine` (`0xffffff8008b97308..0xffffff8008b979a8`) | M4U fake-engine test |
| `0xffffff8008b97a3c`, `0xffffff8008b97a5c` | `m4u_test_ddp` (`0xffffff8008b979a8..0xffffff8008b97ddc`) | Display-pipeline test |
| `0xffffff8008b97ea0`, `0xffffff8008b97ec0` | `m4u_test_tf` (`0xffffff8008b97ddc..0xffffff8008b98154`) | Translation-fault test |
| `0xffffff8008b99f88`, `0xffffff8008b9a0c4` | `m4u_debug_set` (`0xffffff8008b993e4..0xffffff8008b9ab18`) | Debug command dispatcher; actual command is runtime input |

There are ten direct call instructions to `__pseudo_alloc_mva` in the whole
Image. Seven are in named test functions, two are in the debug command
dispatcher, and one is the normal wrapper. This makes the test/debug call
sites separable from production consumers; it does not show whether the
debug command or any test was invoked.

## Calls to the allocation wrapper

| Caller address | Factory caller symbol/range | Use category |
| --- | --- | --- |
| `0xffffff8008b92190` | `m4u_alloc_mva_sg` (`0xffffff8008b92188..0xffffff8008b9219c`) | The wrapper itself forwards to `pseudo_alloc_mva_sg` |
| `0xffffff8008e936ec` | `ion_mm_heap_phys` (`0xffffff8008e93518..0xffffff8008e93b48`) | ION multimedia heap physical-address operation |
| `0xffffff8008e95480` | `ion_fb_heap_phys` (`0xffffff8008e953c8..0xffffff8008e95548`) | ION framebuffer heap physical-address operation |

The two ION functions establish a real production consumer path in the
factory Image. Their execution still depends on allocator callers, heap type,
and runtime allocation requests; this census does not show an allocation
during early boot or before the #103 ACM response.

## ION call-target source delta

The exact Image slices for `ion_mm_heap_phys` and `ion_fb_heap_phys` have
been saved separately. Both call `pseudo_alloc_mva_sg` directly and consume
its integer result. The factory MM-heap call is at `0xffffff8008e936ec`:
`x0=sp+0x20` is the local `port_info`, and `x1` is the per-domain cloned SG
table selected from `buffer_info->table[domain_idx]`. With factory
`CONFIG_MTK_IOMMU_PGTABLE_EXT=34`, the bounded path allocates/clones that table
and stores it in `buffer->sg_table` before mapping. The framebuffer call is at
`0xffffff8008e95480`: `x0=sp` is its local `port_info`, while `x1` is loaded
from `buffer->sg_table` at `buffer+0x90`. Both targets resolve to KALLSYMS
`pseudo_alloc_mva_sg` at `0xffffff8008b9069c`.

This differs from both active reconstruction and BL8000 donor
`ion_mm_heap.c`/`ion_fb_heap.c`, which call `m4u_alloc_mva_sg`. The Image does
contain `m4u_alloc_mva_sg` (`0xffffff8008b92188`), and that body forwards to
`pseudo_alloc_mva_sg` (`BL` at `0xffffff8008b92190`), but a whole-Image direct
`BL` scan found no direct callers of `m4u_alloc_mva_sg`. The saved factory
`.config` enables `MTK_PSEUDO_M4U`, `MTK_IOMMU_V2`, and
`MTK_IOMMU_PGTABLE_EXT=34`; `MTK_M4U` is unset.
Therefore the PSEUDO_M4U ION branch in reconstructed source should call the
factory target directly, while a legacy-M4U branch may retain its own API.
This is a confirmed call-graph/source-shape delta, even though the two-layer
candidate wrapper currently has the same nominal argument/return contract.

The active tree has no factory `mach/pseudo_m4u.h` or pseudo-M4U source
directory yet, so the direct-call declaration and include/build wiring must be
restored with that subsystem. The call target alone does not establish all
surrounding ION branch semantics or runtime invocation. Exact bounded listings:
`ion-mm-heap-phys-stock-disassembly-20261203.s` (SHA-256
`9780d43a303cb49343faa2a63f3b54629ffb1badb439101e26ac1be0923b10ff`) and
`ion-fb-heap-phys-stock-disassembly-20261203.s` (SHA-256
`b58be68553b3d79d1b225812afcc2d091b19c2daf4584310d67f4ad6ff9080c7`).

## ABI field offsets and reconstruction gate

The factory `pseudo_alloc_mva_sg` listing at `0xffffff8008b9069c` reads
`port_info` at byte offsets `+0` (32-bit module ID), `+8` (64-bit VA),
`+16` (64-bit buffer size), `+32` (32-bit flags), and `+48` (64-bit MVA).
On successful allocation it adds the original VA page offset to the returned
base and writes the 64-bit result back at `+48`. The flag reads test
`M4U_FLAGS_FIX_MVA` (`1<<1`) and `M4U_FLAGS_SG_READY` (`1<<4`). This agrees
with the MT6877 comparison header's `int emoduleid; unsigned long va;
unsigned long buf_size; ... unsigned int flags; ... unsigned long mva;`
layout on arm64. It does **not** prove that the MT6877 header's full
port-table/constants or its platform include directory belong to BL8000.

The active reconstruction defconfig selects `CONFIG_MTK_PLATFORM="mt6853"`,
`CONFIG_MACH_MT6877=y`, `CONFIG_MTK_IOMMU_V2=y`, and
`CONFIG_MTK_IOMMU_PGTABLE_EXT=34`, but does not select
`CONFIG_MTK_PSEUDO_M4U`; the active PSEUDO_M4U Kconfig/provider remain absent.
Factory config does enable PSEUDO_M4U. The donor
has an important explicit split: the MT6853 `mach/pseudo_m4u.h` redirects to
the MT6877 header under `CONFIG_MACH_MT6877`, and its MT6853
`pseudo_m4u_plat.h` does the same. The factory Image's 21 primary LARB slots,
six fake entries, 0x98-byte stride, and `[9:5]/[4:0]` port split agree with
that MT6877-backed layout. Thus the platform choice is not an unresolved
guess; it is Image-supported and matches the donor's explicit selector path.
The unresolved work is factory parity for the selected port constants and
driver build/dependency closure, not choosing between the two donor headers.
The two active ION allocation sites have now been changed to call
`pseudo_alloc_mva_sg` under `CONFIG_MTK_PSEUDO_M4U`, retaining
`m4u_alloc_mva_sg` under `CONFIG_MTK_M4U`. This directly reflects the factory
call targets. The selected MT6853→MT6877 pseudo-M4U header route, MT6877 port
binding header, and IOMMU ext declarations are now present in the active tree;
the `pseudo_alloc_mva_sg` declaration was added from the Image-observed ABI.
Header content beyond the audited ABI/table shape remains donor candidate
material. Provider implementation, Kconfig/Kbuild, selected pseudo platform
tables and SMI-ext dependencies are still incomplete. This source restoration
has not been built. Continue parity checks before treating the copied table
content as factory-equivalent.

The ION-visible port constants have an additional direct Image check. The MM
heap Image compares against `0x2e1` at `0xffffff8008e935c4` and
`0xffffff8008e93620`, and against `0x3ff` at `0xffffff8008e9362c`; framebuffer
heap also compares against `0x3ff` at `0xffffff8008e953f8`. These equal the
selected binding's `M4U_PORT_UNKNOWN = M4U_PORT_L23_CCU1 + 1 = 0x2e1` and
`M4U_PORT_GPU = MTK_M4U_ID(31,31) = 0x3ff`. The Image's previously audited
`[9:5]` larb / `[4:0]` local-port extraction also matches
`MTK_M4U_ID(larb,port) = (larb << 5) | port`. This verifies the port encoding
and the two constants consumed by these ION functions; it does not verify all
193 names/IDs in the copied binding table.

Active files restored from the BL8000 candidate tree are:

| Active file | Candidate source SHA-256 | Scope/limit |
| --- | --- | --- |
| `drivers/misc/mediatek/include/mt-plat/mt6853/include/mach/pseudo_m4u.h` | `7fed18e1ee26282cb896156d06dab001e7ceef29b5f0a3c77a0bbb5230ae425d` | Platform redirect; selects MT6877 with `MACH_MT6877` |
| `drivers/misc/mediatek/include/mt-plat/mt6877/include/mach/pseudo_m4u.h` | `1b52d6ac28c6789ab951b47d751b4ccb88242ca950af48481c1eef65ad526169` before adding the Image-derived direct prototype | `port_mva_info_t`, public flags/APIs; observed ABI offsets/flags checked against Image |
| `include/dt-bindings/memory/mt6877-larb-port.h` | `870e657629397c6b4685b457aaa8aebcc2cbe87325f3c318fc71911fa106a69f` | Encoding, UNKNOWN and GPU checked against Image; remaining entries are candidate |
| `drivers/iommu/mtk_iommu_ext.h` | `dad1178e66e2352455b4a02b2ed528d620e0c73c6ed323015a7e8e52915c516b` | ION API declarations/domain constants; function-body and full header parity not claimed |

The direct `pseudo_alloc_mva_sg` prototype was added after importing the
selected header; its call ABI is observed in the Image.
ABI offsets above are Image-backed; nonobserved struct members and table
contents remain open.

The wrapper's helper ABI is also bounded by the Image call at
`0xffffff8008b9076c`: `x0=ion_m4u_client`, `w1=emoduleid`, `x2=page-aligned
VA`, `x3=page-aligned size`, `x4=sg_table`,
`w5=flags` reduced to FIX_MVA and SG_READY, and `x6=&aligned_mva`; the helper's
integer return is propagated. Before this call, missing client returns `-1`,
and absent SG_READY zeroes `port_info->va`. On success the wrapper restores
the VA's within-page offset to the returned MVA. The donor
`pseudo_alloc_mva_sg` has the same ordering and argument contract.
`security` and `cache_coherent` are not read in this wrapper; any downstream
use belongs to other APIs.

## Boot-audit consequence

The factory pseudo-M4U driver is registered at device-initcall level 6 and
the saved stock-control pstore separately records successful probe. The
call-site census adds that ION MM and framebuffer heap operations can reach
the pseudo-M4U allocation wrapper after probe. It does not make the mapping
allocator a proven prerequisite for kernel boot, USB ACM, or watchdog service.
For source restoration, preserve the public ION path and its factory flags;
test/debug branches can be audited separately unless boot logs show them
active. The two ION call targets were updated as described above. No build
configuration, device state, or boot image was changed; no build/test was run.
