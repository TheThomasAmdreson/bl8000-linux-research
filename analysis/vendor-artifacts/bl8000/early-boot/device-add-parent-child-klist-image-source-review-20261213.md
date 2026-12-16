# Factory `device_add()` parent-child klist insertion — Image/source review

## Artifact identity and retained evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Ghidra 12.2 project: `analysis/vendor-artifacts/bl8000/ghidra-project/bl8000-vendor-4.19-corrected`, opened with `-readOnly -noanalysis`; no Image re-analysis.
- Batch JSON for `klist_add_tail` and `__list_add_valid`, including raw instructions, entry xrefs and pseudocode: `klist-add-tail-image-evidence-20261213.json`, SHA-256 `05e03d2e17f0d3738a22d3ff6c2bb81421b39710ebec5e7223c4cc325fdac698`.
- Exact factory symbol/callback/lock target mapping: `klist-add-tail-kallsyms-targets-20261213.txt`, SHA-256 `d315ef09ba51d2d48090c067ff8807387f50685585a0dcedc5bbae9e798f9f69`.
- The active `device_add()` export is `device-add-image-evidence-20261213.json` (651 instructions, pseudocode and entry xrefs); its callsite listing is also retained in `device-add-stock-disassembly-20261201.s`.
- Captured stock config: `diagnostics/android-stock-boot-20261130/kernel-config.txt`, SHA-256 `4c767b981a6e8a4ec212a66ada3045b72b15e020f9d8f4c5ba43952783e3851d`; it explicitly has `CONFIG_DEBUG_LIST=y` and `CONFIG_BUG_ON_DATA_CORRUPTION` unset.

## Caller and parameter mapping

Factory `device_add()` (`0xffffff800887fad0`) calls `bus_probe_device()` at
`0xffffff8008880360`, then tests the parent at `0xffffff8008880364`. Its
non-null branch passes `&dev->p->knode_parent` as argument 1 and
`&parent->p->klist_children` as argument 2 to exact KALLSYMS
`klist_add_tail` at `0xffffff800922b948` (`0xffffff8008880374`). This is the
same order as active `drivers/base/core.c:2622–2625`.

The helper has a 54-instruction body ending at `0xffffff800922ba2b` and ten
Ghidra entry references (nine call references and one data reference). The
export records the full list; this review only assigns the relevant
`device_add()` caller. The function's AArch64 argument registers are x0 = node,
x1 = destination klist.

Factory node/list behavior maps to active source as follows:

1. `klist_node_init()` initializes the embedded list pointers to the node,
   sets the `kref` count to 1, stores the owning klist pointer, and checks its
   low deleted-node bit. A nonzero low bit takes the warning/trap path. These
   operations match `lib/klist.c:109–116`, `include/linux/kref.h:31–34`, and
   `knode_set_klist()` immediately above.
2. The helper loads `k->get` at `k+0x18`; if non-NULL, it performs the CFI
   check (type ID `0x72cf35dfeaa525a8`) and calls `get(node)` before taking the
   list lock. The factory private initializer calls `klist_init` at
   `0xffffff800887fb9c` with callback thunks `0xffffff800925f188` and
   `0xffffff800925f168`. Factory KALLSYMS names these
   `klist_children_get$…cfi_jt` and `klist_children_put$…cfi_jt`. Active
   `drivers/base/core.c:2081–2095,2479–2488` defines and installs the matching
   get/put callbacks; the get callback retains the child device via
   `get_device()`.
3. It calls exact `_raw_spin_lock` (`0xffffff8009242b58`), reads the list
   tail, and calls `__list_add_valid` (`0xffffff8008663b9c`) with
   `(new=node->n_node, prev=head->prev, next=head)`. When validation succeeds,
   factory stores `head->prev=new`, `new->next=head`, `new->prev=prev`, and
   `prev->next=new`, then calls exact `_raw_spin_unlock`
   (`0xffffff8009242cac`). This matches `add_tail()` and `list_add_tail()` in
   `lib/klist.c:102–107` and `include/linux/list.h:56–67,91–94`.

## DEBUG_LIST validation and source correction

Factory `__list_add_valid` has 45 instructions at
`0xffffff8008663b9c..0xffffff8008663c5f` and 2,009 incoming Ghidra references.
Exact KALLSYMS identifies it as `__list_add_valid`. The checked conditions
are `next->prev == prev`, `prev->next == next`, and `new` distinct from both
neighbors; it returns true for a valid insertion. Each corruption branch calls
the warning routine and contains the factory `brk #0x800` warning trap. This
matches active `lib/list_debug.c:20–36` and the `CHECK_DATA_CORRUPTION` gate.
For the captured config, `BUG_ON_DATA_CORRUPTION` is unset, so the active
source selects its warning path. No corruption or warning at runtime is
inferred.

This check is compiled only with `CONFIG_DEBUG_LIST`; active
`lib/Kconfig.debug:1335–1340` permits it under `DEBUG_KERNEL` or
`BUG_ON_DATA_CORRUPTION`. The factory captured config has it enabled, while
the active BL8000 initramfs defconfig did not request it (the previously
resolved candidate config likewise had it unset). Added the single explicit
`CONFIG_DEBUG_LIST=y` line to
`arch/arm64/configs/bl8000_initramfs_defconfig:352` to preserve the factory
list-validation path. No Kconfig resolution, build, or test was run.

## Result and limits

The factory helper's node initialization, parent-list callback dispatch,
spinlock bracket, debug validation, successful tail-link stores and caller
arguments match the active source at bounded semantic scope. The checklist's
parent-child klist row is now closed for both caller and helper-body behavior.
The only source change is the config selector above; no C-source discrepancy
was found.

This does not prove runtime parent presence, callback execution, insertion
success, or the absence of a warning. The internal implementation of the raw
spinlock primitives, object-layout parity from compiled code, and other
`klist_add_tail()` callers are outside this review. A data reference among
the helper's xrefs is not behaviorally attributed.
