# Factory `device_pm_check_callbacks()` — Image/source review

Date: 2026-12-14  
Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS symbol: `device_pm_check_callbacks`, VA `0xffffff8008896bd0`, Image offset `0x816bd0`; body ends at `0xffffff8008896dcf`.  
Active source: `drivers/base/power/main.c`, SHA-256 `3938fdf07312bdc5739400878abf0764ef5db77df6bc48fc350572f86fa6f6fa`.

## Evidence and missing facets

Before this pass, the address index had no body entry for the direct helper
called by factory `device_pm_add()`. Saved `device_pm_add()` evidence already
showed the call at `0xffffff8008896b00`; its KALLSYMS identity was present in
`driver-bound-kallsyms-targets-20261213.txt`. One focused read-only/no-analysis
Ghidra 12.2 export from the saved project filled all body facets: 128 raw
instructions, decompiler pseudocode, and six ReferenceManager entry refs.
No table export is needed for this function. The split evidence is:

- `device-pm-check-callbacks-image-evidence-20261214.json`
- `device-pm-check-callbacks-image-evidence-20261214.s`
- `device-pm-check-callbacks-image-evidence-20261214.c`
- `device-pm-check-callbacks-image-evidence-20261214-xrefs.tsv`

The six recorded refs include the known call from `device_pm_add()`; other
callers and a data ref are retained without assigning semantics not established
by their callers. ReferenceManager coverage does not exclude computed or
unrecorded references.

## Checked factory branch and source comparison

The Image takes `struct device *dev` in `x0`. It calls `spin_lock_irq()` on
`dev + 0x134` at `0xffffff8008896be4–0xffffff8008896be8`, then determines
whether any system-sleep callback is present
across the device's bus, class, type, PM domain, or bound driver. The inlined
empty-ops test checks the same eight members as active `pm_ops_is_empty()`:
`prepare`, `suspend`, `suspend_late`, `suspend_noirq`, `resume_noirq`,
`resume_early`, `resume`, and `complete`. A missing `dev_pm_ops *` is treated
as empty. For the bus and driver, the Image also checks their legacy `suspend`
and `resume` callbacks. Class, type, and PM-domain checks use only their
`dev_pm_ops` table.

The checked short-circuit ranges are bus `0xffffff8008896bec–0xffffff8008896c48`,
class `0xffffff8008896c4c–0xffffff8008896c98`, type
`0xffffff8008896c9c–0xffffff8008896ce8`, PM domain
`0xffffff8008896cec–0xffffff8008896d30`, and driver
`0xffffff8008896d34–0xffffff8008896d88`. Any non-NULL relevant callback
selects false. If all five sources are absent or empty, the Image selects
true. It updates only bit 2 of the byte at `dev + 0x170` at
`0xffffff8008896d8c–0xffffff8008896da4`, preserving the other bits, then
calls `spin_unlock_irq()`.
The active implementation at `drivers/base/power/main.c:2138–2165` computes
the same conjunction under `spin_lock_irq(&dev->power.lock)` and assigns the
`dev->power.no_pm_callbacks` bitfield. The callback order and short-circuit
conditions match the Image. The source `dev_pm_ops` member order at
`include/linux/pm.h:290–313` maps the Image's tested offsets to the eight
members above. The captured same-build stock config has `CONFIG_PM_SLEEP=y`,
consistent with this compiled field and routine.

No Image/source discrepancy was found; no source patch is indicated.

## Limits

This closes the helper's callback-presence control flow at bounded
Image/source-semantic scope. It does not identify which class/domain/driver
callback pointers were live for a particular runtime `device_add()` call, nor
the resulting flag value for MTU3. The captured config is provenance support
for the same-build path, not a cryptographic Image-to-config binding. No
compiled-object parity, suspend/resume runtime behavior, or #103 attribution
is claimed. No build, test, config generation, device access, boot, or flash
was performed.
