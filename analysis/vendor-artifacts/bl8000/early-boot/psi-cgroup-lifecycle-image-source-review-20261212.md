# Factory PSI cgroup lifecycle review

Date: 2026-12-12  
Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Function evidence

The saved Ghidra 12.2 project was queried once using `-readOnly -noanalysis`.
Only the two cgroup lifecycle functions and their incoming refs were exported
in that pass:

| Factory symbol/address | Body and retained evidence |
|---|---|
| `psi_cgroup_alloc` `0xffffff800829945c` (offset `0x21945c`) | `psi-cgroup-lifecycle-stock-exports-20261212.txt`, raw listing and pseudocode; `psi-cgroup-alloc-xrefs-20261212.tsv` |
| `psi_cgroup_free` `0xffffff80082994c0` (offset `0x2194c0`) | Same function export; `psi-cgroup-free-xrefs-20261212.tsv` |

Factory KALLSYMS maps the direct allocation caller at `0xffffff80082fda2c`
to `cgroup_mkdir` and the free caller at `0xffffff8008301910` to
`css_free_rwork_fn$ed0adcde2c7f8e155093417be97c0fa7`. A combined
callsite-range export records the three direct call sites and adjacent
branches at `0xffffff80082fdcc8`, `0xffffff80082fdce8`, and
`0xffffff8008301b54`: `psi-cgroup-lifecycle-callsites-20261212.log`.
The decoded KALLSYMS lookup is
`psi-cgroup-lifecycle-kallsyms-20261212.txt`.

Hashes:

- Function pseudocode/raw export: `a50638c12c04d3094f7890360dc53d4bc402d3ca2dbfd286243b1e0719577c74`.
- Alloc xrefs: `e078ab2d5770872c5abed71873d196d67de1a5ce19ef9bbad7ceb8a459ad2a6e`.
- Free xrefs: `b90d74d2cb92e887c507a5ab936ce9d7c4536ae8e3aced1a0146f63bcce20ed7`.
- Callsite ranges: `ca9ee955d48395cc76c754f6e038eb92d5c5216a77e499a4a85fd765bab9aa5f`.
- KALLSYMS lookup: `6538934ef60fc62b921dbeaa19a84730a56e794de96fb0ef2eb46942cae2c892`.

## Image behavior and source correspondence

`psi_cgroup_alloc(cgrp)` checks the factory `psi_disabled` selector. On the
disabled branch it returns 0 without allocating. Otherwise it requests a
per-CPU object of size `0x80`, alignment `0x40`, flags `0x6000c0`. A null
allocation returns `-ENOMEM`; success stores the pointer at
`cgroup + 0x3a8` and calls `group_init(cgroup + 0x388)`.

`psi_cgroup_free(cgrp)` has the same disabled-selector bypass. Its enabled
branch synchronously cancels the group averaging work, frees the per-CPU
allocation at `cgroup + 0x3a8`, then checks `nr_triggers` at `cgroup + 0x5ec`.
A nonzero trigger count takes a one-time warning/break path. These are static
branches and offsets from the factory Image; no runtime PSI selector state or
trigger state is inferred.

The `cgroup_mkdir` callsite at `0xffffff80082fdcc8` tests the allocator's
return immediately. Nonzero skips the later BPF-inherit call. If
`cgroup_bpf_inherit()` fails, the callsite at `0xffffff80082fdce8` frees the
initialized PSI group before returning through the cgroup-create unwind. The
other direct free call at `0xffffff8008301b54` is in the asynchronous
`css_free_rwork_fn` child-cgroup release path, before the later rstat exit and
`kfree` operations.

This behavior agrees at bounded scope with
`sources/bl8000-linux-4.19/kernel/sched/psi.c`'s lifecycle helpers and
`kernel/cgroup/cgroup.c`'s create/failure/free sequence. That source is used
for source names and call-shape comparison only; the listed branches, values,
and call order come from the BL8000 Image and KALLSYMS.

## Confirmed active-tree gap and correction

The active reconstruction's `include/linux/psi.h` lacked the
`psi_cgroup_alloc()` and `psi_cgroup_free()` API. Their declarations and
CONFIG_PSI-disabled stubs are now restored. The active `kernel/cgroup/cgroup.c`
still lacks the three factory call sites in `cgroup_create()` and
`css_free_rwork_fn()`.

The active `include/linux/cgroup-defs.h` also has no `struct psi_group` member
in `struct cgroup`; unlike the comparison definition, it does not include
`linux/psi_types.h`. The Image initializes a PSI group at `cgroup + 0x388`,
with its per-CPU pointer at `+0x3a8`. The existing active cgroup structure has
other factory-layout gaps (including the freezer state and Android KABI
reserves found in the comparison structure), so adding calls or a guessed
member offset now would not establish correct compiled layout. This report
therefore records the confirmed gap and restores only the API surface; the
structure/callsite patch awaits a bounded cgroup-layout reconstruction from
factory use sites.

## Limits

Ghidra's incoming-reference inventory contains two refs for `psi_cgroup_alloc`
(one direct call and one data ref) and three for `psi_cgroup_free` (two direct
calls and one data ref). Computed/unrecorded refs remain possible. This closes
the two helper behaviors and their observed lifecycle callsite ordering only;
it does not restore `psi_group` types, field layout, the cgroup callsites,
PSI core implementation or Kbuild. No build, test, generated config, device
access, boot, or flash was performed.


## 2026-12-13 source recovery

The active PSI core now contains `psi_cgroup_alloc()` and
`psi_cgroup_free()` using the already restored cgroup `psi` member and
`group_init()`: disabled-key bypass, per-CPU allocation/failure return, group
initialization, synchronous delayed-work cancellation, per-CPU free, and
trigger-leak warning. The earlier statement that the active cgroup source lacked
these functions is superseded. Detailed follow-up report and active source hash
are recorded in `psi-cgroup-lifecycle-image-source-recovery-20261213.md`.
