# Factory USB composite CFI target source coverage

## Scope and evidence

- Factory Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
- Exact target identities and branch bytes: `usb-add-function-cfi-bind-targets-20261205.txt`.
- Consumer: `usb_add_function()` at `0xffffff8008cd05fc`; the indirect callback is taken from `struct usb_function.bind` (`+0x50`) after the 13-entry CFI guard.
- Candidate source tree: `sources/linux-4.19.191-stock-reconstruction/`.

## Factory targets versus visible source

The 13-entry table is closed as an identity set. It contains generic/composite callbacks (`usb_interface_id`, `usb_add_function`) and function bind callbacks for ACM, serial, MIDI, audio, MTP, mass storage, accessory, FunctionFS, HID, rawbulk, and RNDIS. The existing active tree has apparent implementations for the standard callbacks in its USB gadget sources, including `f_acm.c`, `f_midi.c`, `f_audio_source.c`, `f_mass_storage.c`, `f_accessory.c`, `f_fs.c`, `f_hid.c`, and `f_rndis.c`.

Two exact factory targets have no matching function implementation visible in the active reconstruction tree:

| Factory symbol | Image VA / offset | Search result in active tree |
|---|---:|---|
| `mtp_function_bind$58af90fc0c3594fa313504a44e53f55e` | `0xffffff8008cf7b94` / `0x00c77b94` | No `f_mtp` source or matching bind symbol found |
| `rawbulk_function_bind` | `0xffffff8008ba950c` / `0x00b2950c` | No USB gadget rawbulk function source or matching bind symbol found |

The same symbol/source-name search across the inspected local 4.19 source trees (`stock-reconstruction`, `kernel110-platform-base`, and `kernel103-baseline`) found no implementation of either factory callback. The active tree does contain unrelated MediaTek CCCI transport APIs named `rawbulk_push_upstream_buffer`; these are not evidence for the USB gadget `rawbulk_function_bind` implementation. A search over local `sources/**/drivers/usb/**` likewise found no `mtp_function_bind`, `rawbulk_function_bind`, `f_mtp`, or `usb_rawbulk` implementation.

## Interpretation and next static work

This establishes a source-coverage gap for two functions admitted by the factory `usb_add_function()` CFI guard. It does **not** establish that either callback is installed on the normal Android USB route, or that either is needed for the ACM recovery path. The table is a compiler-generated indirect-call allowlist and may include callbacks from configurations or runtime routes not used by #103.

## Runtime route boundary from the retained factory boot

The newer same-boot ConfigFS/init reconciliation in
`factory-stock-usb-route-runtime-crosscheck-20261205.md` and
`stock-usb-configfs-runtime-source-reconciliation-20261205.md` closes an
important route question for the captured factory boot: `sys.usb.config=adb`
and `vendor.usb.acm_enable=0` select only `functions/ffs.adb` in the matching
system/vendor init rules. The capture separately shows `mtp` and `ptp`
FunctionFS mounts, but those mounts alone do not add MTP/PTP functions to the
gadget. The available capture has no ConfigFS tree dump, and the final UDC
writer/order of duplicate init rules is not directly observed, so this is a
source-plus-state reconstruction rather than a captured symlink listing.

This gives no positive route evidence for either `mtp_function_bind` or
`rawbulk_function_bind` in that captured stock SET_CONFIGURATION path. It
does not show those implementations are unused in every stock USB mode, nor
that they are irrelevant to the full factory-source reconstruction. Attempt
#103 is a separate candidate boot whose successful ACM+RNDIS composition is
documented in `usb103-runtime-acm-path-20261201.md`; do not merge its route
with the stock ADB capture. The 13-entry CFI table remains evidence that the
factory Image admits these callbacks somewhere in its compiled image, not
runtime evidence that the captured gadget installed them.

Follow-up has now recovered MTP/PTP allocation, bind, unbind, set-alt, disable, request, completion, and control-request pseudocode, plus factory descriptor bytes; see `mtp-function-source-recovery-review-20261205.md` and the retained KALLSYMS/pseudocode files. This is substantial function-level recovery, not a compilable full-driver reconstruction: MTP workqueue and char/misc-device paths, exact type declarations, and Kconfig/Kbuild closure remain open. `rawbulk_function_bind`, `rawbulk_bind_function`, `rawbulk_unbind_function`, and `rawbulk_stop_transactions` now have bounded pseudocode; endpoint descriptors, exact private layouts, table ownership, helper-source mapping, and Kconfig/Kbuild wiring remain open. The captured factory ADB route and separate #103 ACM+RNDIS route are now documented, but no runtime ConfigFS tree dump was retained. Any donor source found later is comparison material only; the factory Image remains the behavioral authority.

No source implementation was added because the callback semantics and runtime ownership have not yet been recovered. No build, test, boot, flash, or device operation was performed.
