# FASTMETA composite `android_bind()` review

Factory Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`  
Function: `android_bind`, VA `0xffffff8008cd9c64`, Image offset `0x00c59c64`  
Next symbol: `android_usb_unbind`, VA `0xffffff8008cd9f50`  
Listing: `fastmeta-android-bind-stock-disassembly-20261202.s`
Adjacent `android_usb_unbind()` listing:
`fastmeta-android-unbind-stock-disassembly-20261202.s`.

## Recovered flow and callback ABI

The Image body begins by saving `cdev->req->complete` in the FASTMETA
`android_dev`, then disconnects the gadget before registering the per-function
devices. The loop reads the NULL-terminated `dev->functions` table in order,
creates each `f_<name>` device with its slot index as the device number, invokes
the function's optional `.init` callback, and creates every entry in its
NULL-terminated `.attributes` vector. The source table currently contains
`acm`, then `mass_storage`, then NULL.

Direct Image reads confirm `supported_functions[]` at
`0xffffff8009e9ea48`: it contains objects at `0xffffff8009e9ea60` (`acm`) and
`0xffffff8009e9ead0` (`mass_storage`), then NULL. Their exact callback fields
are:

| Function object | `.init` (`+0x38`) | `.cleanup` (`+0x40`) | `.bind_config` (`+0x58`) | `.unbind_config` (`+0x60`) |
|---|---:|---:|---:|---:|
| `acm` | `0xffffff800925c844` | `0xffffff80092578ac` | `0xffffff800925c908` | `0xffffff80092555bc` |
| `mass_storage` | `0xffffff800925c840` | `0xffffff80092578a8` | `0xffffff800925c904` | NULL |

Each non-NULL callback pointer resolves to its correspondingly named `.cfi_jt`
entry in stock KALLSYMS. This confirms the actual Image callback targets, not
only candidates from the reconstructed C initializers.

At the indirect `.init` call, the callback pointer is loaded from the function
object at `+0x38`. Before `blr`, the Image checks it against the CFI type range
for `int (*)(struct android_usb_function *, struct usb_composite_dev *)`;
the call ABI is `x0=f`, `x1=cdev`, and `w0` is the callback's error return.
The guard and callback arguments match `android_init_functions()` in active
`meta.c`. The guard validates the type family; it does not by itself identify
which target was selected for a particular table entry.

On device creation, callback, or attribute failure, the current function device
is destroyed and its allocated `dev_name` is freed; the error is returned.
There is no direct `.cleanup` callback at these local error labels. After all
functions initialize, the body allocates the manufacturer/product/serial
string IDs, installs default strings, marks the gadget self-powered, stores
`cdev`, and returns zero. A negative string-ID result returns immediately.
The normal `android_usb_unbind()` is a separate function and calls
`android_cleanup_functions()` after synchronously cancelling the work item.

## Source comparison and remaining boundary

The active `android_bind()` and inlined `android_init_functions()` follow the
same ordering, field usage, CFI-checked callback signature, failure cleanup,
string setup, self-powered transition, and `cdev` assignment. No mismatch was
found in this bounded path. Whole `meta.c` parity, caller-level composite
failure/unbind behavior, runtime function selection for attempt #103, and its
mode/endpoint are still open. This is static Image evidence; it
does not establish that a given callback ran in #103.

The adjacent unbind callback also matches the source: it synchronously cancels
`dev->work`, iterates the function table, destroys each created function
device and frees `dev_name`, then conditionally invokes `.cleanup(f)` through a
CFI-checked pointer at function-object offset `+0x40`. The call takes `f` in
`x0`; the callback returns void. This confirms cleanup on the normal
composite-unbind route, whereas the local `android_bind()` error path does not
itself call cleanup.

No build, test, boot, flash, or device operation was performed.
