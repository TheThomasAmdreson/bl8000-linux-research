# MTU3 `mtu3_deconfig_ep()` reset and endpoint-mask teardown — Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `mtu3_deconfig_ep`, VA `0xffffff8008ca6518`, Image
offset `0x00c26518`.  
Ghidra body: `0xffffff8008ca6518..0xffffff8008ca6733`, 135 instructions.  
Active source: `drivers/usb/mtu3/mtu3_core.c`, `mtu3.h`, `mtu3_hw_regs.h`.

## Evidence

The saved raw listing `mtu3-deconfig-ep-stock-disassembly-20261202.s` has
SHA-256 `3913183cfc16a1a4bb3640ee4a0aed492d9d9a38fbadaf23faa86c71b66886ca`.
The missing pseudocode/xrefs were exported in one function-only Ghidra 12.2
pass against `bl8000-vendor-4.19-corrected` with `-readOnly -noanalysis`;
no Image import, analysis or project write was requested. Export
`mtu3-deconfig-ep-image-evidence-20261213.json`, SHA-256
`93ea784cd4cb65870956c2162058a7e88746189fb3f4a61f6c61a707f75dcd72`, has
all 135 instructions and three recorded entry refs: calls from
`0xffffff8008caa67c` and `0xffffff8008caa9fc`, plus data ref
`0xffffff80092cdef0`. Factory KALLSYMS independently confirms the function
identity.

## Reset path and comparison

Factory pseudocode uses `mep->epnum` at `mep+0x68` and `mep->is_in` at
`mep+0x6a`. It first zeros the matching TX CSR triplet at MAC
`+0x100/+0x104/+0x108 + 0x10*epnum`, or RX triplet at
`+0x200/+0x204/+0x208 + 0x10*epnum`, then writes the corresponding endpoint
mask to MAC `+0x70c` (QMU done-interrupt clear). It then reads the controller
base through `mep->mtu` and toggles the endpoint reset bit at MAC `+0x804`:

- IN: set then clear `0x10000 << epnum`.
- OUT: set then clear `1 << epnum`.

This is the Image's `U3D_EP_RST` register: active header defines
`SSUSB_EPCTL_CSR_BASE=0x800`, `U3D_EP_RST=base+4`, and
`EP_RST(is_in, epnum)=((is_in ? BIT(16) : BIT(0)) << epnum)`. Active
`mtu3_deconfig_ep()` calls `mtu3_ep_reset(mep)` after the matching CSR and
QMU-interrupt writes; that helper performs the same ordered set/clear using
`mtu3_setbits()` / `mtu3_clrbits()`. It then calls `ep_fifo_free()`, matching
the Image's validated bitmap release and clearing of `fifo_size` and
`fifo_seg_size`.

The Image's deconfiguration body has no accesses to MAC `+0x828` or `+0x860`.
Therefore the recently restored `mtu3_config_ep()` endpoint masks are also
left latched by factory teardown. Active teardown has the same behavior; no
source change is indicated. This is a factory-observed behavior, not an
assertion that retaining those masks is desirable or harmless.

## Limits

This closes the exact reset/deconfiguration sequence and confirms teardown
does not clear the two custom masks. It does not identify those register
functions, prove hardware response, endpoint runtime values, indirect callers
beyond the recorded refs, or compiled-object parity. No configuration
generation, build, test, device operation, boot or flash was performed.
