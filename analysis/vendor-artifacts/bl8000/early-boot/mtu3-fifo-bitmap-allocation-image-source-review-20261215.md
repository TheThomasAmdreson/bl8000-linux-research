# MTU3 FIFO bitmap allocation and release — factory Image/source review

Date: 2026-12-15  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816f5f0f5f2abb33f5432ab4df801059c35`

## Selected USB edge and evidence

The saved `mtu3_config_ep()` raw listing calls the bitmap allocator at
`0xffffff8008650d30` (`0xffffff8008ca60dc`) and then the bitmap range setter
at `0xffffff8008650c24` (`0xffffff8008ca60fc`). The call arguments in the
factory listing are `(bitmap, limit, 0, requested_bits, 0, 0)` for the
allocator and `(bitmap, start_bit, requested_bits)` for the setter.

The prior saved export had these addresses only as call targets. One bounded
Ghidra 12.2 DEV `-readOnly -noanalysis` pass on existing project
`bl8000-vendor-4.19-corrected` exported both functions' pseudocode and raw
instructions and their ReferenceManager edges:

- `mtu3-fifo-bitmap-helpers-ghidra-export-20261215.txt`, SHA-256
  `f2b199fc8fe96ea974d0f78d02da6c13e35704fe587aa67e4d529987d6e3f08a`;
- `mtu3-fifo-bitmap-helpers-ghidra-readonly-20261215.log`, SHA-256
  `7d03a91f35cd0c8e1b18ccd3e9eff4b242d73688e8cb1ad176b6eced8d88d34b`.

The first entry's behavior maps to `bitmap_find_next_zero_area_off()` at
active `lib/bitmap.c:310–334`; the second maps to `__bitmap_set()` at
`lib/bitmap.c:255–274`. The two additional entries at
`0xffffff800865977c` and `0xffffff800865971c` implement zero-bit and set-bit
searches respectively and match `find_next_zero_bit()` / `find_next_bit()`
in active `lib/find_bit.c:34–85`. These four Image entries have Ghidra names
`FUN_<address>` and no exact-address KALLSYMS name in the retained census;
the Linux names above are behavior/source mappings, not recovered Image
symbols.

## Checked branch behavior

`bitmap_find_next_zero_area_off()` searches from the requested start, applies
the alignment mask/offset, rejects an end beyond the bitmap size, searches
the candidate interval for an occupied bit, and retries after that bit. The
factory MTU3 caller supplies zero alignment mask and offset, so the first
zero run of `requested_bits` is selected. If the returned start is at or
beyond `fifo->limit`, active `ep_fifo_alloc()` returns `-EOVERFLOW`; the
enclosing `mtu3_config_ep()` normalizes any negative allocator result to
`-ENOMEM` before endpoint CSR programming.

The factory `__bitmap_set()` body sets the initial partial word, any complete
intervening 64-bit words, and the final partial word. This matches the active
word-mask loop. On success the active source then stores FIFO size/address;
the same fields are used in the reviewed `mtu3_config_ep()` CSR path.

## Release path

The saved `mtu3_deconfig_ep()` pseudocode calls Image entry
`0xffffff8008650cac` at caller VA `0xffffff8008ca66a4`. This entry has Ghidra
body `0xffffff8008650cac..0xffffff8008650d2f`; its read-only export is
`mtu3-fifo-bitmap-clear-ghidra-export-20261215.txt`, SHA-256
`c939e4a7f4e48988281fe4110aa4fa1f14cb10a2fd1b63087890783091f63315`, with
incoming/outgoing ReferenceManager edges in
`mtu3-fifo-bitmap-clear-ghidra-readonly-20261215.log`, SHA-256
`de5a66703c11e77985da68604f534e9604c39b6962b73f41a805a1dce04001e2`.
Its body matches active `__bitmap_clear()` at `lib/bitmap.c:276–295`: preserve
bits before/after the target interval, clear the initial partial word,
intervening complete words, and final partial word.

Before that call, the factory deconfiguration body checks
`fifo->base <= fifo_addr` and `fifo_size / 512 <= fifo->limit`; the active
`ep_fifo_free()` guard is `addr < fifo->base || bits > fifo->limit`, with the
same early-return condition. When admitted, both compute the start bit from
`(fifo_addr - fifo->base) / 512`, clear `fifo_size / 512` bits, then zero
`fifo_size` and `fifo_seg_size`. Neither reviewed guard checks the sum of
start bit and length against the limit; this report records the Image/source
match and does not infer a runtime out-of-range case.

The two bit-search helpers match active `_find_next_bit()` semantics: apply
the start-bit mask in the first 64-bit word, scan later words, use inverted
bits for the zero search and ordinary bits for the set search, then return
the first bit clipped to `size`. Active arm64 `bitops.h` includes the generic
find declarations without overriding these functions, and `lib/Makefile`
selects `find_bit.o` and `bitmap.o`.

## Bounded conclusion and limits

No Image/source discrepancy was found in the selected FIFO first-fit
allocation, reservation, and release paths; no source patch was made. This
closes these helper bodies at bounded static source-semantic scope only. It does not
prove FIFO capability values at runtime, allocation success on any boot,
specific ACM endpoint descriptors, or compiled-object parity. No build, test,
config generation, device access, boot, or flash was performed.
