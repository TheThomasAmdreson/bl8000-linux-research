# MTU3 deferred-probe devres unwind — factory Image/source review

Date: 2026-12-13  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Active sources: `drivers/base/dd.c`, SHA-256
`8947ab9fbc3c84e9816ef4c64cd6b827ba1873f949210be30320c5ff8f671134`, and
`drivers/base/devres.c`, SHA-256
`06edb67a655045dd2a958f621756c3a9f5994f86aa73b98e1734f311d782bbdb`.  
Scope: MTU3 `-EPROBE_DEFER` callback return → `really_probe()` cleanup →
reverse release of device-managed resources before deferred requeue.

## Factory evidence and identity limits

The saved `really_probe()` audit identifies the caller as factory KALLSYMS
`really_probe`, VA `0xffffff8008885f80`. Its failure block contains a direct
call at `0xffffff80088861e8` to `0xffffff800888b570`. The retained Ghidra
program does not have KALLSYMS names applied to that callee: its internal
name is `FUN_ffffff800888b570`. The mapping to active
`devres_release_all()` is supported by this exact failure-cleanup callsite,
the callee's `devres_head`/`devres_lock` accesses and list-release arguments,
and matching control flow in active `drivers/base/dd.c:555–569` and
`drivers/base/devres.c:519–529`. It is not presented as an independently
exported KALLSYMS name for the callee.

Read-only Ghidra 12.2 evidence is retained in:

- `devres-release-all-ghidra-evidence-20261213.json`, SHA-256
  `2ff565ceef1c0473a6b7b78f1455bfb530d4bbe4793bd62d5a8636657b07ff49`;
  internal function `FUN_ffffff800888b570`, body
  `0xffffff800888b570..0xffffff800888b5c3`, 21 instructions, four incoming
  references (three calls, one data; computed references are not excluded).
- `devres-release-nodes-ghidra-evidence-20261213.json`, SHA-256
  `3a9115c79687e2d3479135f194bd17a5e46e4e5a457f1ec239cd0620b201a56b`;
  internal function `FUN_ffffff800888b5cc`, body
  `0xffffff800888b5cc..0xffffff800888b87b`, 172 instructions, three incoming
  references (two calls, one data; computed references are not excluded).
- `devres-release-all-tail-raw-20261213.txt` preserves the factory bytes after
  the Ghidra body boundary. Ghidra stops at the WARN `brk`; decoding the next
  two factory words gives `mov w0, #-19` (`-ENODEV`) and a branch to the
  epilogue. This confirms the active source's `WARN_ON(...); return -ENODEV`
  path and is not a mismatch.

## Checked cleanup and source mapping

Factory `really_probe()` reaches the `devres_release_all(dev)` call before
`dma_deconfigure()`, driver-sysfs removal and clearing driver/PM state. After
that cleanup it distinguishes `-EPROBE_DEFER` and queues the device for a
later attempt. Active `drivers/base/dd.c:555–581` has the same order. The
factory MTU3 `mtu3_probe()` path returns the `get_ssusb_rscs()` error directly
at active `drivers/usb/mtu3/mtu3_plat.c:501–503`; the PHY-get error path itself
is at lines 404–409. `devm_of_phy_get_by_index()` frees its temporary devres
record when `_of_phy_get()` returns an error, as recorded in
`devm-of-phy-get-by-index-image-source-review-20261212.md`.

At `0xffffff800888b570`, the Image tests `dev->devres_head.next` at
`dev + 0x318`. The non-NULL branch takes `devres_lock` at `dev + 0x310` and
passes the first entry, list head, and saved flags to the helper at
`0xffffff800888b5cc`, matching `devres_release_all()` at
`devres.c:519–529` and `release_nodes()` at `488–510`.

The helper's Image body inlines the relevant `remove_nodes()` work from
`devres.c:419–486`: it scans the selected list range, stages ordinary devres
records on a local list, handles group markers/colors, then releases the
device spinlock. It walks the staged entries in reverse order, invokes each
record's release callback, frees the record and returns the count. The order
matches `list_for_each_entry_safe_reverse()` and callback/free sequence in
`devres.c:503–509`. Thus resources acquired earlier in the failed MTU3 probe
are unwound before the deferred retry reaches `bus_probe_device()` again.

## Result and limits

No confirmed Image/source discrepancy or source patch was found. This closes
the static failure-cleanup edge for the deferred probe: it explains that
device-managed acquisitions are released before requeue. It does not show
which factory supplier state caused a lookup to defer, prove that a later
retry succeeded, or attribute attempt #103 to its exact final LK FDT/provider
list. No build, test, config generation, device action, boot, or flash was
performed.
