# Factory `device_add()` class-list reference callbacks — Image/source review

## Artifact identity and evidence

- Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Saved Ghidra 12.2 project was opened `-readOnly -noanalysis`; no Image re-analysis.
- Callback-body export: `class-klist-callback-image-evidence-20261213.json`, SHA-256 `54e0e1eb02449b0c3c229696b28af5b46298aa81aac38ffccd9ae520eb5e4a9a`. It contains instructions, pseudocode and exact-entry references for both callback bodies.
- CFI-thunk instruction exports: `class-klist-get-cfi-thunk-20261213.s` (SHA-256 `3a2234f29246484f5796463b220d85c69454b285def785d25412d4c2ae3aa0d0`) and `class-klist-put-cfi-thunk-20261213.s` (SHA-256 `a8a8c411946f8fa330a2628e58b1694aecc385ae4961460f39b01ab3f3a96aa8`). Each thunk is a direct unconditional branch to its callback body.
- Factory KALLSYMS resolution: `class-klist-callback-kallsyms-targets-20261213.txt` and `class-klist-callback-call-targets-20261213.txt` identify callback bodies, CFI thunks, and their `get_device`/`put_device` targets.
- Active `drivers/base/class.c` SHA-256: `b23f95aeeded8417740fbc5c6caff8cd7c649ca3c2a273c7bf23e4ec875b1eab`.
- Factory caller context is in `device-add-image-evidence-20261213.json`; class-private list initialization is in `wakeup-class-registration-chain-full-image-evidence-20261213.json` and the class registration report.

## Factory caller and callback mapping

After `bus_probe_device()` (`0xffffff8008880360`), factory `device_add()`
checks `dev->class`. In its non-NULL branch it locks the class-private mutex
at `class->p + 0xb8`, calls `klist_add_tail()` at
`0xffffff800888039c` with the device's `knode_class` and
`class->p->klist_devices` (`class->p + 0xe0`), walks class interfaces and
then unlocks. This matches active `drivers/base/core.c:2627–2639`. The
MTU3 OF construction path separately leaves `dev->class` zero, so this
conditional is skipped for MTU3; this review also covers the built-in wakeup
class registration path, without claiming a particular runtime device-add
occurred.

Factory `__class_register()` at `0xffffff8008888120` calls `klist_init()` at
`0xffffff8008888178` on `class->p + 0xe0`, passing callback CFI entries
`0xffffff800925f170` and `0xffffff800925f184`. KALLSYMS names these entries
`klist_class_dev_get$…cfi_jt` and `klist_class_dev_put$…cfi_jt`; the saved
Ghidra range exports show each thunk branches directly to its body:

- `klist_class_dev_get`, body `0xffffff8008888278`, has six instructions and
  two entry references. It subtracts `0x328` from the incoming node pointer
  to recover `struct device`, then calls exact KALLSYMS `get_device()` at
  `0xffffff800887e1b8`.
- `klist_class_dev_put`, body `0xffffff8008888290`, has six instructions and
  two entry references. It applies the same `-0x328` container offset and
  calls exact KALLSYMS `put_device()` at `0xffffff800887efd8`.

The callback wrapper instructions and calls match active
`drivers/base/class.c:120–132`: `container_of(n, struct device, knode_class)`
followed by get/put of the device reference. The surrounding class list
initialization at `class.c:153–159` and `device_add()` insertion at
`core.c:2627–2639` match at bounded control-flow scope. Together with the
separate `klist_add_tail()` review, this establishes the static reference
ownership semantics for the class list.

## Result and limits

No source discrepancy or patch was found. Callback bodies, factory callback
pointer/thunk mapping, class-list insertion arguments and reference calls are
source-closed at bounded scope. Runtime class-interface membership, callback
execution, successful insertion, and compiled object/layout parity are not
inferred. The broader PM `device_add()` error/unwind row remains Partial.
Static only; no build, test, generated config, device action, boot or flash.
