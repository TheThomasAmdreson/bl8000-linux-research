# Factory `__ll_sc_atomic64_add()` — Image/source review — 2026-12-12

## Identity and evidence

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
KALLSYMS resolves `__ll_sc_atomic64_add()` to
`0xffffff800864e4a8`; the body ends at `0xffffff800864e4bf` (six
instructions). One Ghidra 12.2 read-only/no-analysis pass saved the function
JSON, raw listing, pseudocode and 541 incoming references as
`ll-sc-atomic64-add-ghidra-export-20261212.{json,s,c}` and
`ll-sc-atomic64-add-ghidra-export-20261212-xrefs.tsv`. The selected
`__mod_zone_page_state()` caller sites are `0xffffff80083b81d0` and
`0xffffff80083b81e0`. There is no function-specific data table.

Active source:
`arch/arm64/include/asm/atomic_ll_sc.h` SHA-256
`6219480d094ef34a5653dde5700807fdf78eb8d2d4bc0006192ead11891efefa`;
`arch/arm64/include/asm/atomic_lse.h` SHA-256
`4ae92ac749722e321a070a7342e38b2227e34b8413d13130be40f06df918d80c`.
Captured factory config SHA-256 is
`4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d` and has
`CONFIG_ARM64_LSE_ATOMICS=y`.

## Checked operation

The function arguments match the generated `atomic64_add(long i,
atomic64_t *v)` helper: x0 is the signed addend and x1 is the counter address.
Factory instructions perform:

1. `prfm pstl1strm, [x1]`;
2. an exclusive load of the 64-bit counter;
3. 64-bit addition of x0;
4. an exclusive store, retrying from the load if the exclusive store fails;
5. return without a result value or an added memory barrier.

This matches the `ATOMIC64_OP(add, add, I)` template in
`arch/arm64/include/asm/atomic_ll_sc.h:134–151`, including its `prfm`,
`ldxr`/`add`/`stxr` retry loop and void return. It is the relaxed atomic add
primitive used by the inline `zone_page_state_add()` path when folding a
per-CPU vmstat differential into the zone and global counters.

Because the captured config enables LSE atomics, the tree also has the
`atomic_lse.h` alternatives that can use LSE instructions. This report verifies
the exact LL/SC helper body and the static call targets; it does not claim
which alternative is selected on a running CPU or audit alternatives patching.
No source discrepancy or patch was found. The allocator/boot audit remains
open. No build, test, generated config, device operation, boot or flash was
performed; attempt #103 runtime details are not a closure criterion.
