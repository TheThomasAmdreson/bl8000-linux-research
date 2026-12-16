# BL8000 FASTMETA `meta_usb_init()` source review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `meta_usb_init`, VA `0xffffff8009c7aa50`, Image offset `0x01bfaa50`  
Initcall descriptor: `0xffffff8009d39e68`, level 7 (`__initcall_110_1390_meta_usb_init7`)  
Raw instructions: `meta-usb-init-stock-disassembly-20261202.s`  
Reconstruction: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/meta.c`

## Control flow and data contract

The function first calls `meta_dt_get_mboot_params()` with no arguments. A zero
result returns zero immediately; modes 1/2 are saved in `w20` and continue.
The function then creates the FASTMETA `android_usb` class in the separate
global `android_class` at VA `0xffffff800a60cc38` (Image offset `0x0258cc38`),
allocates a zeroed `struct android_dev` of `0x190` bytes, initializes its mode
and function-list/work/mutex fields, creates `android0`, installs the state
attribute, and starts the deferrable USB-state monitor work.

| Image callsite | Exact target (Image offset) | Source-level operation / ABI evidence |
|---:|---|---|
| `0x01bfaa64` | `meta_dt_get_mboot_params` (`0x00c5866c`) | No inputs; zero exits before class/device allocation, nonzero mode is preserved in `w20` |
| `0x01bfaab8` | `__class_create` (`0x00808304`) | `owner=NULL` for built-in code; name is `android_usb`; result stored at `android_class` (`+0x0258cc38`); error pointer is returned directly |
| `0x01bfaae8` | `kmem_cache_alloc_trace` (`0x0036cddc`) | `x2=0x190`, `gfp` includes `__GFP_ZERO`; zero result takes `-ENOMEM` class-cleanup path, consistent with `kzalloc(sizeof(*dev), GFP_KERNEL)` |
| `0x01bfab60` | `device_create` (`0x00801740`) | Creates `android0` under the FASTMETA class with device number 0; returned device pointer is stored in `dev->dev` |
| `0x01bfaba0` | `device_create_file` (`0x007ff830`) | Iterates the NULL-terminated state-attribute vector; failure destroys `android0`, logs, frees `dev`, destroys class, and returns the error |
| `0x01bfac30` | `init_timer_key` (`0x0024b6b0`) | Initializes the delayed-work timer once; callback pointer is passed through CFI entry |
| `0x01bfac54` | `queue_delayed_work_on` (`0x001ce814`) | Queues the state monitor after 750 jiffies; the captured factory config has `HZ=250`, so this is 3000 ms, matching `msecs_to_jiffies(USB_STATE_MONITOR_DELAY)` with source constant `3000` |
| `0x01bfac68` | `usb_composite_probe` (`0x00c53fdc`) | `_android_dev` global at `0xffffff800a60cdd0` is set before probe; successful probe swaps the gadget setup callback and calls `enable_meta_vcom(mode)` |
| `0x01bfacc4` | `device_destroy` (`0x00801828`) | Composite-probe failure path; resets `_android_dev`, destroys `android0`, frees `dev`, destroys class, and returns the probe error |

The raw epilogue at `0x01bfaa70` returns the saved status. The early no-mode
path returns zero. The error paths preserve class-create, device-create,
attribute, or composite-probe errors, except for allocation failure which
returns `-ENOMEM`. The class cleanup is performed on each post-class failure.

## Source comparison result

The active `meta_usb_init()` follows the same sequence: mode gate, class
creation, zeroed `android_dev`, field/list/work initialization,
`android_create_device()`, `_android_dev` assignment, composite probe, setup
callback exchange, `enable_meta_vcom(config)`, and matching unwind labels.
`android_create_device()` contains the Image-inlined `device_create`, driver
data assignment, state-attribute loop, and monitor-work scheduling. Error
returns and class/device cleanup correspond to the Image branches.

No mismatch was found in this bounded init function and its inlined
`android_create_device()` path. This does not close whole-object parity for
`meta.c`, the four-port ACM wrapper, function bind/unbind operations, or exact
runtime mode/endpoint attribution for attempt #103. The Image proves compiled
routes, not which FASTMETA mode ran in #103.

## Delayed USB state monitor

The worker `do_android_usb_state_monitor_work()` is bounded at
`0xffffff8008cd7f08..0xffffff8008cd7f78` in
`meta-usb-state-monitor-stock-disassembly-20261202.s`. It selects `NO-DEV`
when `_android_dev` or `dev->cdev` is NULL, `DISCONNECTED` when the composite
device exists without an active configuration, and `CONFIGURED` when
`cdev->config` is non-NULL. It logs the selected string and requeues itself
after 750 jiffies. The tests, output strings, config pointer offset (`cdev+
0x18`), and delay match active `meta.c` with factory `HZ=250` (3 seconds).
This diagnostic poll reports gadget/composite state; it does not prove the
host enumerated a specific ACM interface.

The Image's selected string pointers resolve directly to `NO-DEV` at
`0xffffff8009851040`, `DISCONNECTED` at `0xffffff80098c5330`, and `CONFIGURED`
at `0xffffff8009937b6c`; the format string `usb_state<%s>` is at
`0xffffff80099248b2`. The logger target is `printk` (`0xffffff80082a7870`),
and the requeue target is `queue_delayed_work_on`
(`0xffffff800824e814`) with delay `750` and work item at
`0xffffff800a60cd48`.

The separate `trigger_android_usb_state_monitor_work()` helper at
`0xffffff8008cd7e80..0xffffff8008cd7f04` is saved in
`trigger-meta-usb-state-monitor-stock-disassembly-20261202.s`. It checks the
one-time `inited` byte at `0xffffff800a60cd40`, initializes the deferrable
work/timer once with the worker callback, sets that byte, then queues the same
work item with delay 750. This matches `trigger_android_usb_state_monitor_work()`;
the factory `CONFIG_FPGA_EARLY_PORTING` option is disabled, so the compiled
early-return branch is not selected. No duplicate timer init occurs on later
triggers.

No build, test, phone operation, boot, or flash was performed.
