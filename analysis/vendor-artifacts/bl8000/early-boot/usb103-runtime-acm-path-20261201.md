# Attempt #103: runtime ACM route attribution

This note isolates the already captured #103 run from factory Image findings. It does not treat #103 as another development target; it is runtime evidence for the single reconstructed-kernel goal.

## Observed route

The preserved #103 initramfs script `tools/alpine-acm-rndis-init-usb103-force-vbus` mounts configfs, creates `/sys/kernel/config/usb_gadget/bl8000`, sets VID:PID `1d6b:0105`, creates `functions/acm.usb0` and `functions/rndis.usb0`, links them into `configs/c.1`, then binds the gadget to the discovered UDC. The captured serial transcript reports the script's `ACM+RNDIS` and delayed-bind messages; the kernel reports `configfs-gadget gadget: high-speed config #1: c` at 2.201799 s. `/dev/ttyGS0` appeared, an interactive ACM shell started, and heartbeats continued through 28.92 s in the retained #103 pstore.

The #103 build `.config` enables `CONFIG_USB_F_ACM`, `CONFIG_USB_CONFIGFS_ACM`, and `CONFIG_USB_CONFIGFS_RNDIS`; no `CONFIG_USB_CONFIGFS_MTK_FASTMETA`, `CONFIG_USB_F_MTK_FASTMETA`, or `CONFIG_USB_CONFIGFS_UEVENT` setting is present. Together with the initramfs script and runtime `configfs-gadget` line, the evidence attributes this ACM session to the ordinary configfs ACM function (`f_acm`), not FASTMETA's separate Android composite gadget. The tested flashed image SHA recorded by the run note is `ec21899ae9b148ab6a5f365d941ba94d8353db0f90f1f43354d12a419696e4bb`; its build was later regenerated, so the current build directory is not claimed to be byte-identical to the flashed artifact.

## What this proves and does not prove

Attempt #103 demonstrates that its reconstructed kernel reached the USB controller/device path, bound an ordinary configfs ACM+RNDIS composite, completed high-speed configuration, and kept the ACM shell alive during the recorded window. It provides runtime evidence for the candidate kernel's `f_acm` path and the MTU3/PHY changes in that build.

It does not establish that the factory Image selected this same userspace composition, that the factory FASTMETA mode was enabled in #103, or that the factory kernel and candidate `f_acm.c` are instruction-equivalent. Factory Image KALLSYMS/config instead prove built-in ACM configfs registration and the separate conditional FASTMETA route; those static facts are indexed in `acmmod-init-stock-function-review-20261201.md`, `acm-function-reconstruction-20261201.md`, and `gadget-cfs-init-vendor-delta-20261201.md`. The factory Image remains the source of truth for reconstruction.

Evidence used:

- `diagnostics/usb103-success-20261126.md` — flashed image attribution and run result.
- `diagnostics/usb103-acm-live-capture.txt` / `.raw.txt` — #103 live capture and host-configured composite message.
- `diagnostics/pstore-after-independent-boot.txt` — retained #103 console/heartbeat evidence.
- `build/independent-kernel103-force-vbus/.config` — candidate build configuration; not claimed as a cryptographic digest of the flashed image.
- `tools/alpine-acm-rndis-init-usb103-force-vbus` — userspace configfs composition script.

No new device operation, build, test, or flash was performed.

### Stock Image callback wiring cross-check (2026-12-05)

The static factory path is now closed one step beyond the earlier bounded
`acm_bind()` body: exact `acm_alloc_func()` instructions store CFI thunk
`0xffffff800925b0e8` at embedded `usb_function.bind` offset `+0x50`; this
thunk is accepted by stock `usb_add_function()` and branches to factory
`acm_bind` at `0xffffff8008121c04`. The current source assignment is
`acm->port.func.bind = acm_bind` at `f_acm.c:790`. This links factory ACM
allocation to factory CFI dispatch. It does not prove that the exact flashed
#103 candidate stored the same thunk bytes; runtime #103 route evidence in
this note remains the userspace ConfigFS script, captured composite bind and
high-speed enumeration.

### Joined ConfigFS bind chain (2026-12-05)

The runtime and Image evidence now join through the actual callback field:

1. The #103 init script creates `functions/acm.usb0`, links it into
   `configs/c.1/acm.usb0`, then binds the gadget; the retained console reports
   the ConfigFS gadget reaching high-speed configuration.
2. In the active source, `config_usb_cfg_link()` calls `usb_get_function(fi)`
   and appends the returned `usb_function` to `cfg->func_list`. The stock
   Image's `configfs_composite_bind()` walks that list and calls
   `usb_add_function(c, f)` at VA `0xffffff8008cd7540`.
3. Factory `acm_alloc_func()` stores CFI thunk `0xffffff800925b0e8` in
   `f_acm->port.func.bind` (the `usb_function.bind` field at object offset
   `+0x50`). The `usb_add_function()` CFI range accepts
   this thunk; it branches to factory `acm_bind` at
   `0xffffff8008121c04`.
4. The `acm_bind()` body is independently source-flow compared, including
   interface IDs, endpoint autoconfiguration, notification request and
   descriptor assignment.

This closes the semantic factory source path from ConfigFS function-list
binding through the admitted ACM callback, while #103 supplies observed
candidate runtime evidence for ordinary ConfigFS ACM enumeration. It remains
a cross-evidence join: the exact #103 flashed kernel bytes are not retained,
and factory userspace route selection cannot be inferred from #103. The
factory Image also contains a separate conditional FASTMETA route. No build,
test, boot, flash or device operation was performed.
