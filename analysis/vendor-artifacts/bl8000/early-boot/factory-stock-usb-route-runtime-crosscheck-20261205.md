# Factory stock USB route runtime cross-check — 2026-12-05

## Evidence identity

This cross-check uses only the same retained factory-stock capture directory
`diagnostics/android-stock-boot-20261130/`, plus exact Image-bounded source
reviews. Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.

## Observed stock runtime route

The captured stock kernel command line in `cmdline.txt` contains no
`androidboot.usbconfig=` token. It contains ordinary Android boot arguments
and `bootopt=64S3,32N2,64N2`. The captured Android properties in `getprop.txt`
include `sys.usb.config=adb` and `sys.usb.configfs=1`.

The same capture's `dmesg.txt` records, at about 60.58 seconds:

- `configfs-gadget gadget: high-speed config #1: b`;
- `configfs-gadget gadget: USB_REQ_SET_CONFIGURATION: value=0`;
- `android_work: sent uevent USB_STATE=CONFIGURED`.

Its `bootprof.txt` records `USB ready`. The saved `usb.txt` has Android USB
HAL uevents for `/devices/virtual/android_usb/android0`, including
CONNECTED, DISCONNECTED and CONFIGURED; `logcat-all.txt` shows the HAL
processing the same `android0` path. These records are from the same stock
capture, not attempt #103.

## Image gate and route interpretation

Exact Image review of `meta_dt_get_mboot_params()` establishes that it returns
1 or 2 only when `/chosen` (or `/chosen@0`) has `atag,boot` and the saved
command line contains `androidboot.usbconfig=1` or `=2`. It returns 0 when
that token is absent, when its mode byte is another value, or when the boot
mode tag is unavailable. The captured stock command line therefore selects
the zero/non-FASTMETA branch regardless of whether that FDT tag was present.

Two exact Image init paths consume this result:

- `gadget_cfs_init()` at `0xffffff8009c7a9e4` registers the configfs
  subsystem; for result zero it creates the `android_usb` class used by the
  ConfigFS Android state bridge. The exact control flow and active-source
  comparison are documented in
  `gadget-cfs-init-vendor-delta-20261201.md`.
- FASTMETA `meta_usb_init()` at `0xffffff8009c7aa50` returns immediately for
  result zero. It does not allocate its private `android_dev`, create its
  separate class/device, or call `usb_composite_probe()` for the legacy
  `android_usb_driver`. Its exact level-7 path is documented in
  `meta-usb-init-source-review-20261202.md`.

The stock dmesg function label `configfs-gadget`, `sys.usb.configfs=1`, and
successful `USB ready`/SET_CONFIGURATION records independently agree with the
ordinary ConfigFS route. The `android0` uevents do not imply FASTMETA here:
normal ConfigFS mode also creates the Android class/state bridge. Therefore
the captured factory stock boot is evidence for ordinary ConfigFS Android USB,
not the separate FASTMETA composite driver.

## Consequence for ACM reconstruction and limits

The factory kernel config enables ordinary ConfigFS ACM and also compiles the
conditional FASTMETA code. The stock runtime capture resolves which route was
active in this boot: ordinary ConfigFS with Android state reporting. Attempt
#103 separately proves its own ConfigFS ACM+RNDIS route and ACM shell response.
The static ACM chain from ConfigFS function-list linkage through
`usb_add_function()` CFI admission to the stock `acm_bind` is documented in
`usb103-runtime-acm-path-20261201.md` and
`usb-add-function-cfi-bind-targets-20261205.txt`.

This cross-check does not prove that the stock capture and #103 used the same
function composition, exact UDC/DT state, or byte-identical candidate kernel;
it also does not establish exact ACM behavior in the stock runtime because
that capture records `sys.usb.config=adb`, not an ACM function list. It does
close the former uncertainty over ordinary ConfigFS versus FASTMETA route
selection for the retained factory-stock boot. No build, test, boot, flash, or
device operation was performed.

## FunctionFS / ADB evidence boundary (2026-12-05)

The same factory capture records `CONFIG_USB_F_FS=y` and
`CONFIG_USB_CONFIGFS_F_FS=y` in `kernel-config.txt`. `mounts.txt` shows three
FunctionFS mounts: `adb`, `mtp`, and `ptp` at `/dev/usb-ffs/{adb,mtp,ptp}`;
`getprop.txt` reports `sys.usb.config=adb`. This proves that the factory kernel
supports FunctionFS and that the Android userspace had these FunctionFS
instances mounted in the captured boot. It does not by itself prove which
FunctionFS function symlinks were active in the ConfigFS gadget at the exact
SET_CONFIGURATION event; the capture does not retain a ConfigFS tree dump.

In active reconstruction source `drivers/usb/gadget/function/f_fs.c`, the
relevant callback path is represented by `ffs_func_bind()` (line 3142),
`ffs_func_set_alt()` (line 3169), and endpoint activation
`ffs_func_eps_enable()` (line 1873); the filesystem mount path begins at the
`functionfs_init()` registration and its mount handler. Exact Image KALLSYMS
and raw disassembly now close the `ffs_alloc()` callback table and each CFI
thunk-to-body branch against these active-source assignments; see
`functionfs-callback-pointer-closure-20261205.md`. A direct raw-Image
set-alt/endpoint flow review also matches the active source at the high-level
branch/exit layer; see `functionfs-set-alt-source-reconciliation-20261205.md`.
The FunctionFS bind path has since been reviewed in the exact Image: its
first-use prologue, descriptor callbacks and their CFI targets, mount/data
lifecycle, and descriptor parser error/unwind flow have source/Image reports
under `early-boot/`. The prior REA/Ghidra `procedure_info` request for the bind
body timed out at its 450-second deadline; those later conclusions use the
retained bounded Image listings instead, and do not depend on the timed-out
request. The remaining capture limitation is unchanged: no ConfigFS link-tree
snapshot proves the exact FunctionFS function composition at the recorded
SET_CONFIGURATION event.

## Init-source composition closure (2026-12-05)

The exact factory `system_a` and `vendor_a` init scripts and their same-boot
properties have since been reconciled in
`stock-usb-configfs-runtime-source-reconciliation-20261205.md`. For the
captured `sys.usb.config=adb` and `vendor.usb.acm_enable=0` state, both matching
ADB rules link only `functions/ffs.adb` to `b.1/f1`; the vendor ACM-enabled
mass-storage/ACM rule is excluded. This upgrades the capture from merely
showing FunctionFS availability to a source-plus-state reconstruction of the
selected function set. It still is not a direct ConfigFS tree snapshot, and
the final UDC writer/order of the duplicate system/vendor rules is unknown.
