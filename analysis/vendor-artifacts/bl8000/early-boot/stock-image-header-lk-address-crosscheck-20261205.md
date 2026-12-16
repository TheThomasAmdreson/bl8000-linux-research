# Factory ARM64 Image header and LK placement cross-check — 2026-12-05

## Evidence identity

Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Header values below were decoded little-endian from the exact first 64 bytes.
Runtime values are from the same retained factory boot capture,
`diagnostics/android-stock-boot-20261130/pl_lk.txt`; configuration is from
that capture's `kernel-config.txt`.

Capture artifact hashes: `pl_lk.txt`
`c107290c702557da73778609480a4cf3ed74af09737b997330fd702960e10ee2`;
`kernel-config.txt`
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`.

## Header fields

| Field | File offset | Exact value | Meaning relevant here |
|---|---:|---:|---|
| `code0` | `0x00` | `0x146e8000` | First ARM64 instruction; branches to `stext` at Image offset `0x01ba0000`. |
| `code1` | `0x04` | `0` | Reserved/second code word. |
| `text_offset` | `0x08` | `0x80000` | Image start offset from a 2 MiB-aligned physical base. |
| `image_size` | `0x10` | `0x027fb000` | Effective in-memory Image size declared by the header. |
| `flags` | `0x18` | `0x0a` | Little-endian, 4 KiB page size, physical placement flag set. |
| `magic` | `0x38` | bytes `41 52 4d 64` (`ARM\x64`) | ARM64 Image signature. |

The definitions and placement rule are present in this tree's
`sources/linux-4.19.191-stock-reconstruction/Documentation/arm64/booting.txt`.
The same captured factory config selects `CONFIG_ARM64_4K_PAGES=y` and disables
16 KiB/64 KiB pages, agreeing with header flags `0x0a`.

## Same-boot LK placement

The factory LK capture records:

- `kernel_addr_mb` reserved at `0x40080000`, size `0x07c00000`;
- `dtb_kernel_addr_mb` reserved at `0x47c80000`, size `0x00080000`;
- Linux boot and K64 jump at `0x40080000`.

The same LK capture also records the paired normal-boot selector messages,
`avb_ret = 0`, `ret = 0`, successful boot-image loading, and the final K64
jump. Exact state-writer/dispatch reconciliation in
`lk-mt-boot-state-gate-review-20261201.md` assigns the paired normal-boot
messages to coordinator state 0; state 0's TBB block calls AVB parent
`0x460611b0`. The same-capture AVB and boot-image result therefore corroborate
that the ordinary state-0 parent path reached successful kernel preparation.
This does not reveal the parent function's every guarded child branch or
directly record its final FDT registers/bytes.

## AVB-success gate into the DTB preparer

The saved Thumb parent listing at
`lk-prepare-kernel-dtb-hidden-thumb-path-20261130.s` resolves the conditional
branch before `prepare_kernel_dtb` (`0x46060e88`): AVB returns in `r0`, is
copied to `r4`, and `r9&1` selects one of two paths. If the bit is clear, the
parent calls the DTB preparer when `r4==0`. If the bit is set, it calls
`FUN_4605d1d0(r0)`, whose exact body returns 1 for result 0; that nonzero
result also branches to the DTB preparer. Thus either value of the Boolean
flag reaches `prepare_kernel_dtb` for an AVB success result of zero. The
same-capture LK log records `avb_ret=0`, `ret=0`, then successful boot-image
loading and the K64 jump. The paired normal-boot messages map the same run to
coordinator state 0, whose dispatch block calls this AVB parent.

This closes the parent AVB-result gate for the retained ordinary stock boot
at static-plus-runtime correlation level. On the DTB success path, the parser
copies its validated workspace address through context `+0x3c` and the shared
FDT output slot; the coordinator/loader carries that same pointer as `r8`,
and exact BL31 handling exposes it as Linux `x0`. The parser's
`FUN_4602804c` validation requires this expected pointer to equal the
`dtb_kernel_addr_mb` reservation result. The same capture reserves that
workspace at `0x47c80000`; therefore `r8`/Linux `x0 = 0x47c80000` is now the
derived ordinary-stock address for the successful route, rather than only a
route-conditional guess.

No CPU-register trace or final FDT memory dump was retained. The value is
derived by joining the exact LK/BL31 pointer chain, same-capture selector and
AVB result, successful kernel handoff, and reservation log; it is not a
direct register observation. It is not the #103 value. The nested parser's
internal sub-branches and exact final FDT bytes remain unobserved.

The address arithmetic is exact:

```text
2 MiB aligned base + text_offset
= 0x40000000 + 0x00080000
= 0x40080000 (LK's kernel reservation start and jump address)
```

The reserved kernel workspace ends exactly at the reserved DTB workspace:

```text
0x40080000 + 0x07c00000 = 0x47c80000
```

The Image header's effective size (`0x027fb000`) is smaller than the LK
kernel workspace (`0x07c00000`), so the workspace covers the declared Image
extent with room remaining. This does not claim that every reserved byte is
occupied by the Image. Linux's same-capture `/proc/iomem` independently
retains a reserved region starting at `0x47c80000`; its smaller reported end
is discussed in `stock-lk-linux-memory-crosscheck-20261201.md`.

## Conclusion and limits

The exact factory Image header, captured factory config, and same-boot LK log
agree on the ARM64 entry placement, page granule, and adjacent kernel/DTB
reservation addresses. Together with `arm64-entry-fdt-pointer-review-20261203.md`,
this closes the address/layout consistency check for the retained ordinary
stock boot: LK's logged K64 entry is the beginning of the Image at its declared
`text_offset` placement, and the static entry code consumes Linux x0 as the
physical FDT pointer.

The same-capture selector/AVB join above supports that the ordinary stock
boot used the state-0 AVB→DTB-preparation route and derives its Linux FDT x0 as
`0x47c80000`; this remains a static/runtime dataflow derivation. No
CPU-register capture or final FDT bytes were retained. It does not establish
the numeric #103 kernel/FDT addresses. The #103 exact flashed image and
matching LK log were not retained; do not transfer the stock values to #103.
No build, test, boot, reboot, device operation, or flash was performed.
