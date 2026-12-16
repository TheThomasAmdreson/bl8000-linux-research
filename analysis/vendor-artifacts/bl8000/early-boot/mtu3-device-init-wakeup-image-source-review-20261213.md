# MTU3 wakeup setup after IRQ request — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Function: exact factory KALLSYMS `device_init_wakeup`, VA
`0xffffff800889d688`, Image offset `0x81d688`; body ends at
`0xffffff800889d777`.  
Caller: `ssusb_gadget_init`, VA `0xffffff8008ca67dc`; calls at
`0xffffff8008ca6d38` (`val=1`) and `0xffffff8008ca6d68` (`val=0`).

## Evidence and export

The saved Ghidra 12.2 project was used read-only with analysis disabled. The
single-function export contains 60 instructions, pseudocode and 24 recorded
incoming references. JSON SHA-256:
`a7a0ccc76e2c7592610781c198e35fefc6ed105c7bd2562186f3e8c782a4b5b3`.
Readable derivatives are `device-init-wakeup-image-evidence-20261213.s`,
`.c`, and `-xrefs.tsv`; the exact compressed-KALLSYMS resolution and helper
targets are in `device-init-wakeup-kallsyms-lookup-20261213.txt` and
`device-init-wakeup-call-targets-kallsyms-20261213.txt`.

## Factory caller branches

At `ssusb_gadget_init+0x55c` the request-IRQ success path calls
`device_init_wakeup(dev, true)` after `devm_request_irq()` returns zero and
before `mtu3_gadget_setup()`. Its return value is ignored. If gadget setup
fails, the caller logs the error, calls `device_init_wakeup(dev, false)` and
then enters `mtu3_hw_exit()` cleanup; the false-call return is also ignored.
This agrees with active `drivers/usb/mtu3/mtu3_core.c:949–974`.

The factory helper itself matches active `drivers/base/power/wakeup.c:452–466`
at bounded control-flow scope:

- NULL `dev` returns `-EINVAL` (not the MTU3 call's input).
- `enable=true` sets `power.can_wakeup` when it changes, conditionally adds
  wakeup sysfs attributes when the device is registered and its PM entry is
  linked, then calls `device_wakeup_enable()` and returns that result.
- `enable=false` conditionally detaches/unregisters an existing wakeup source,
  clears `power.can_wakeup`, conditionally removes the wakeup sysfs group, and
  returns zero. This corresponds to `device_wakeup_disable()` followed by
  `device_set_wakeup_capable(dev, false)`; the helper targets resolve through
  factory KALLSYMS. The audited active source hashes are recorded in the
  address index.

The bitfield read/write at `dev+0x12c` corresponds to the initial packed
`dev_pm_info` capability/state word; active `include/linux/pm.h` declares the
`can_wakeup` and adjacent PM flags at the start of `struct dev_pm_info`.
Existing layout evidence places the PM structure so this word begins at that
device offset. This is a field-level anchor, not a claim that the captured
config is cryptographically bound to the Image or that every member offset is
fully compiler-validated. Compared active-source SHA-256 values:

| Source | Lines | SHA-256 |
|---|---:|---|
| `drivers/base/power/wakeup.c` | 452–466 (called helper semantics at 275–296, 422–439) | `83e135b97c8286f53fa68a39c1d2215fd25c8bf5e77c422f31f570348c8ebf88` |
| `drivers/usb/mtu3/mtu3_core.c` | 949–974 | `6cab94282cf13456593e9997fb8e3f80a41000deac8294a4f073a0adfc0d337d` |
| `include/linux/pm.h` | 585–615 | `da4f57b8558a566e2c13b810b3ea00245099e1dd04a2ffabd25b42ccd209658c` |

## Finding and limits

No Image/source discrepancy was found in the selected true/false calls or
helper control flow, so no kernel patch was indicated. The Image proves the
calls occur in this order on the corresponding successful/error branches; it
does not establish the runtime `power.can_wakeup`/PM-list state, sysfs
operation result, wakeup-source allocation result, IRQ registration success,
or that the gadget-setup error branch occurred. Since MTU3 ignores the helper
return, even a wakeup-enable error does not itself become the probe return in
this caller. This is one bounded startup slice; the overall MTU3 and boot
audit remains open. Static only; no build, test, config generation, device
operation, boot or flash.

## 2026-12-13 correction — wakeup-source creation and teardown parity

The preceding conclusion that the helper chain had no discrepancy covered
`device_init_wakeup()`'s control flow, but not the body of its delegated
`device_wakeup_enable()` path. Focused saved-project Ghidra exports now cover
that missing chain, all in read-only/no-analysis mode:

| Factory KALLSYMS function | VA | Instructions / recorded refs |
|---|---:|---:|
| `device_wakeup_enable` | `0xffffff800889d384` | 64 / 5 |
| `wakeup_source_register` | `0xffffff800889d1a0` | 85 / 61 |
| `wakeup_source_unregister` | `0xffffff800889d2f4` | 36 / 30 |
| `wakeup_source_sysfs_add` | `0xffffff800889e394` | 59 / 3 |
| `wakeup_source_create` | `0xffffff800889cd88` | 38 / 2 |
| `wakeup_source_add` | `0xffffff800889cfd8` | 47 / 3 |
| `wakeup_source_destroy` | `0xffffff800889cec8` | 68 / 3 |

Consolidated exports and hashes: `device-wakeup-enable-image-evidence-20261213.json`
(`f349f888227ab77d0094c1bdd407ecc63b7ab53e92e42001676547654dd93f2c`),
`wakeup-source-register-image-evidence-20261213.json`
(`8fff3b3bd5fe6908e55f0434a9bbd62186211fa70631a6288239dfa8e8a8f190`),
`wakeup-source-register-closures-image-evidence-20261213.json`
(`c18d3d088ad2b514671cee905a18ff3df2353582f6e9605801f7af11633773eb`), and
`wakeup-source-primitives-image-evidence-20261213.json`
(`57118444b8ad6887bc80a68418f19a533833bf1c8e34cc3943df410e36e88648`).
Each has adjacent `.s`, `.c`, and `-xrefs.tsv` derivatives. Exact compressed
KALLSYMS identities for `ida_alloc_range`, `ida_free`, the sysfs helper and
`device_unregister` are in
`wakeup-source-register-helper-targets-kallsyms-20261213.txt`.

The Image's `device_wakeup_enable()` passes the device and its name to
`wakeup_source_register()`; the active source previously passed NULL and the
factory source does not. More substantially, factory creation allocates the
source, duplicates its name, assigns a `wakeup_ida` ID, and retains that ID at
`ws+0x08`. Registration adds a wakeup-source sysfs device when `dev` is NULL
or `dev->power.wakeup_path` is set; otherwise it skips that sysfs object. A
sysfs-add failure frees the ID, name and object. Successful registration
initializes the lock/timer and links the source. Unregister removes the source
from the list and timer, unregisters `ws->dev` when present, then destruction
frees the ID and object. This matches the corresponding active helper order
after the source correction below.

The exact factory field anchors are `id +0x08`, list head `+0x10`, lock `+0x20`,
timer `+0x30`, sysfs device pointer `+0xc0`, and active flag byte `+0xc8`; the
factory allocation size is `0xd0`. They agree with the restored declaration:
`id` follows `name`, `dev` precedes the state bits, and the active `timer_list`
has its two Android KABI reserves (base size `0x28`, total `0x38`). This is a
manual AArch64 field-layout derivation anchored by factory accesses, not
compiler-emitted layout evidence. The archived config's `CONFIG_LOCKDEP`
setting is not cryptographically bound to this Image.

Confirmed source reconstruction in the active tree:

- `include/linux/pm_wakeup.h`: add `wakeup_source.id` and `wakeup_source.dev`
  at Image-supported positions.
- `drivers/base/power/wakeup.c`: add the static IDA, allocate/free IDs in
  create/destroy, mirror the conditional sysfs add and rollback in register,
  remove the sysfs device in unregister, and pass `dev` from
  `device_wakeup_enable()`.

Current source SHA-256 values are `wakeup.c`
`8c48b4455d90f2acbd6772fa2b8595d78e00975b2b680306bffb45f912f3b254` and
`pm_wakeup.h`
`c55d65cdf5a309c98335b9cccd9b976c134a4751984be230964f698e6e4b53bb`.
Supporting active-source identities used for the sysfs helper and layout are
`drivers/base/power/wakeup_stats.c`
`288fedcc6cefbc51ad22f65ae2f136f8143d3e0f2e46f5f7ae98241c88d99811` and
`include/linux/timer.h`
`ccaef2cc8430c9a8c9a5e66322226a3f63e36bc46e02c83406facf0335bf4cbc`.
The earlier no-discrepancy statement is superseded for the delegated helper
chain by this addendum. The MTU3 caller's returns remain ignored; actual IDA,
sysfs, `wakeup_path`, and wakeup-source outcomes remain runtime state and are
not inferred. No build, test, config generation, device operation, boot or
flash was performed.
