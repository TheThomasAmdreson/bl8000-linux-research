# Factory extcon ordered workqueue creation — exact argument closure

## Factory callsite

Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
The exact `mtk_usb_extcon_probe` listing is
`extcon-probe.s` (SHA-256
`0946056a5283d3bd6b227843bbba53fb11151f8d9822655eb64589fc97144115`). At
Image offset `0xb275bc..0xb275d0`, immediately before the role workqueue is
stored at `extcon+0x20`, the call setup is:

| Register | Factory value | Meaning from the called API/source expansion |
|---|---:|---|
| `x0` | Image string offset `0x172b348`, bytes `"%s\0"` | format string |
| `w1` | `0x000e000a` | `WQ_UNBOUND | __WQ_ORDERED | __WQ_ORDERED_EXPLICIT | __WQ_LEGACY | WQ_MEM_RECLAIM` |
| `w2` | `1` | `max_active` |
| `x3`, `x4` | `0` | NULL lockdep key and lock name on the no-LOCKDEP call path |
| `x5` | Image string offset `0x18ef367`, bytes `"extcon_usb\0"` | variadic queue name |

The call target is Image offset `0x1cffa0`; its result is stored at
`extcon+0x20`. The callsite arguments exactly match the active 4.19 macro
expansion:

```c
create_singlethread_workqueue("extcon_usb")
  -> alloc_ordered_workqueue("%s", __WQ_LEGACY | WQ_MEM_RECLAIM, "extcon_usb")
  -> alloc_workqueue("%s", WQ_UNBOUND | __WQ_ORDERED |
      __WQ_ORDERED_EXPLICIT | __WQ_LEGACY | WQ_MEM_RECLAIM, 1, ...)
```

Active declarations are in
`sources/linux-4.19.191-stock-reconstruction/include/linux/workqueue.h`;
its ordered-workqueue contract says at most one work item runs at a time and
items execute in queued order. This independently confirms the queue property
already inferred from the source macro. The exact runtime call's direct target
name is not required for this argument/ABI match and is not asserted here.

## Role submissions and concurrency boundary

The factory probe, ID-detect callback, power-supply callback and TCPC callback
all pass CPU 8, this `extcon_usb` queue, the per-request delayed-work member,
and zero delay to the queue helper. Their request records are separate
0x98-byte allocations, so ordered execution preserves queue submission order
for accepted requests. This agrees with active `mtk_usb_extcon_set_role()` and
the callsites documented in `extcon-notifier-callback-source-closure-20261204.md`.

The serialization is not a lock around role decisions. The power-supply and
TCPC callbacks inspect `extcon->c_role` before queueing, while the worker
updates that field only when its item runs. Notifications from separate
producers can therefore make decisions using the last completed role while
other role requests are pending; their final transition order is the order in
which those requests reach this shared queue. The factory Image and active
source use this same asynchronous structure. No specific concurrent event
interleaving or role outcome is claimed for stock runtime.

This closes the exact ordered-queue creation arguments and the resulting
single-active-work serialization property. It does not prove notifier timing,
the actual role state during #103, provider probe success, or full USB/compiler
parity. Static only; no build, test, boot, reboot, flash or device operation.
