# Exact factory `gadget_cfs_init` and Android USB class delta

Factory Image: `vendor-4.19.Image`, SHA-256 `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Image VA base: `0xffffff8008080000`.

## Exact initcall and function

The level-6 initcall descriptor is at Image offset `0x01cb9458` and points to the CFI thunk `0xffffff8009271ddc` (`0x011f1ddc`). The thunk branches to the exact `gadget_cfs_init` body at `0xffffff8009c7a9e4` (Image offset `0x01bfa9e4`), whose next KALLSYMS function starts at `0xffffff8009c7aa50`.

The body decodes to this control-flow outline:

```c
config_group_init(&gadget_subsys.su_group);        // x0 = 0xffffff8009e9e0f0
ret = configfs_register_subsystem(&gadget_subsys);
meta = meta_dt_get_mboot_params();                 // stale x0 is ret; helper ignores it
if (!meta) {
        cls = class_create(NULL, "android_usb", &class_key);
        android_class = cls;                       // global at Image offset 0x0258cc30
        if (IS_ERR(cls))
                ret = PTR_ERR(cls);
}
return ret;
```

The decompiled-looking outline is an analyst reconstruction from instructions, not recovered original C. The helper is called regardless of the `configfs_register_subsystem` return; if helper returns zero, class creation is attempted even when that earlier return was an error, and a class-creation error replaces `ret`. Exact calls and arguments at the body are:

| VA / Image offset | Target | Argument evidence / effect |
|---|---|---|
| `0xffffff8009c7a9fc` / `0x01bfa9fc` | `config_group_init` (`0xffffff80084b83e4`) | `x0 = 0xffffff8009e9e0f0`, the subsystem group |
| `0xffffff8009c7aa04` / `0x01bfaa04` | `configfs_register_subsystem` (`0xffffff80084b6bd0`) | `x0` is the same subsystem object |
| `0xffffff8009c7aa0c` / `0x01bfaa0c` | `meta_dt_get_mboot_params` (`0xffffff8008cd866c`) | no source argument; stale `x0` contains prior `w0`, which helper does not read |
| `0xffffff8009c7aa28` / `0x01bfaa28` | `__class_create` (`0xffffff8008888304`) | `x0 = NULL`, `x1` points to string `android_usb` at Image offset `0x017380c9`, `x2` points to class-key storage |

At the time of the initial delta review, the reconstruction lacked the helper gate and Android USB class creation. The current active tree now has candidate code in `drivers/usb/gadget/configfs.c`: `gadget_cfs_init()` calls `meta_dt_get_mboot_params()` after configfs registration and creates/stores `android_class` only for a zero result. Its C control flow preserves the configfs registration return unless class creation fails, in which case it returns the class error, matching the instruction-derived outline above. This closes the previously missing init delta at source-logic level; compiler/instruction parity is still not established.

## Helper behavior and limit of interpretation

The exact helper body occupies `[0xffffff8008cd866c, 0xffffff8008cd8768)` and has KALLSYMS name `meta_dt_get_mboot_params`. It looks for `/chosen`, falling back to `/chosen@0`, then requests the `atag,boot` property. If that property exists, it scans the global `saved_command_line` for `androidboot.usbconfig=` and inspects the following byte. It returns `1` for value `'1'`, `2` for `'2'`, and `0` when the tag/key is absent or another mode is present. The parsed value is used by `gadget_cfs_init` only as a zero/nonzero gate. In particular, return values 1 and 2 suppress creation of the `android_usb` class; a zero result attempts class creation. The helper does not use its incoming argument.

### Helper source-to-instruction cross-check (2026-12-02)

The bounded raw listing is now saved as
`meta-dt-get-mboot-params-stock-disassembly-20261202.s`. Exact KALLSYMS
resolves its call targets as follows:

| Image callsite | Target | Reconstructed expression / observed contract |
|---:|---|---|
| `0x00c58684`, then fallback `0x00c58698` | `of_find_node_opts_by_path` (`0x00df0320`) | Inline `of_find_node_by_path()` call for `/chosen`, then `/chosen@0` only if the first lookup returns NULL |
| `0x00c586a8` | `of_get_property` (`0x00def594`) | Reads `atag,boot` from the selected node; `x2=NULL` means no property-length output |
| `0x00c586d8` | `printk` (`0x00227870`) | Logs the two 32-bit tag fields at offsets `+8` and `+0xc` (`bootmode`, `boottype`) |
| `0x00c586ec` | `strstr` CFI entry (`0x011b600c`) | Searches `saved_command_line` (`0xffffff800a0e11b0`) for `androidboot.usbconfig=` |
| `0x00c58708` | inline byte load | Reads the mode byte at match `+0x16`, exactly the 22-byte key length |
| `0x00c58728..0x00c58758` | inline branches | Returns 1 for ASCII `'1'`, 2 for ASCII `'2'`, and zero otherwise; missing tag/key also returns zero |

This matches the active `meta.c` helper's path fallback, tag access, command-line
search, mode byte, and return mapping. Notably, the machine code logs
`Mediatek FASTMETA mode` only for modes 1/2, then returns immediately; other
bytes take the `not FASTMETA mode` diagnostic and return zero. No source
mismatch was found in this bounded helper. The listing establishes static
behavior only; it does not establish the #103 command line or whether this
route ran in that attempt.

The Xiaomi Ruby source has a structurally matching `drivers/usb/gadget/meta.c::meta_dt_get_mboot_params()` and FASTMETA configfs scaffolding. This is only a donor cross-check: the exact Image establishes the BL8000 path above. Its instruction-level behavior agrees on the `/chosen` fallback, `atag,boot` gate, `saved_command_line` token search, and mode 1/2 returns. Do not transfer other Xiaomi field layouts or peripheral logic without BL8000 evidence.

The configfs UDC store at `0xffffff8008cd5d7c..0xffffff8008cd5eff` now has a
bounded Image/source comparison. Input length/newline handling, `udc_name`
state, `none`/empty unregister, active-name `-EBUSY`, registration and
unregistration calls, lock/error unwind, and the successful byte-count return
match the active `gadget_dev_desc_UDC_store()`. Evidence:
`configfs-udc-store-source-review-20261202.md` and
`configfs-udc-store-stock-disassembly-20261202.s`. The shared bootprof one-shot
byte is observed at `0xffffff800a60cc44`; KALLSYMS names that address
`gadgets_make.__key`, so its alias/name mapping remains explicitly unresolved.

This helper is a vendor-specific addition to upstream 4.19, and the active reconstruction now implements it in `drivers/usb/gadget/meta.c`. Read-only Ghidra xrefs and pseudocode further establish use of the class globals:

| Image VA | KALLSYMS name | Observed consumers |
|---|---|---|
| `0xffffff800a60cc30` | `android_class` | `gadget_cfs_init` writes it; `gadgets_make` (`0xffffff8008cd53d0`) and `create_function_device` (`0xffffff8008cd4b34`) read it; `gadget_cfs_exit` (`0xffffff8009ca3114`) destroys it when it is not an error pointer. |
| `0xffffff800a60cc28` | `android_device` | Android config/function helpers read/write it, including `gadgets_make`, `android_bind_config`, `android_work`, and `gadget_cfs_exit`. |
| `0xffffff800a60cc38` | `android_class` (separate instance) | `meta_usb_init` (`0xffffff8009c7aa50`) writes it; cleanup at `0xffffff8009ca3144` destroys it. |

`gadgets_make` has the vendor extension described above, and the active `configfs.c` now contains candidate logic to create `android0`, attach the `gadget_info` as driver data, and install `android_usb_attributes`. Direct Image bytes at table `0xffffff8009b159c0` contain exactly one pointer (`0xffffff8009d9f3b0`, `dev_attr_state`) followed by NULL; the reconstruction's array likewise contains only `dev_attr_state` and NULL. The active tree also contains `meta.c`, the `CONFIG_USB_CONFIGFS_MTK_FASTMETA` Kconfig option, and the Makefile rule that adds `meta.o` to `libcomposite`; this corrects the earlier statement that those pieces were absent. The remaining gap is instruction-level parity for the full configfs/meta objects and their error/unwind paths, not absence of the scaffolding. The Xiaomi donor remains structural cross-check only. The captured Android system reports `sys.usb.config=adb`, but that is runtime state from its stock boot and is not proof of the #103 composition.

The consumer map comes from read-only analysis of the already analyzed Ghidra project. Full source reconstruction of these functions, their attributes, and all error paths remains open. Do not infer that the class or an Android gadget instance exists in a given boot from compiled code alone.

## ACM-chain implications

The level ordering remains `configfs_init` (level 1), `usb_udc_init` (level 4), then at level 6 `mtu3_driver_init`, `gadget_cfs_init`, and `acmmod_init`, as listed in `initcall-descriptor-callbacks-20261201.md`. These are registered callbacks, not proof that a specific run reached or successfully completed them. The Android configfs/FASTMETA source scaffolding is present in the active reconstruction, but full Image-to-C parity and the runtime configfs composition or identity of the ACM session seen in #103 remain unproven.

## Reproduction addresses

The function and helper were inspected from the exact Image using AArch64 disassembly of the raw Image after mapping section `.data` at `0xffffff8008080000`. Key spans:

- `gadget_cfs_init`: Image offsets `0x01bfa9e4..0x01bfaa50`.
- `meta_dt_get_mboot_params`: Image offsets `0x00c5866c..0x00c58768`.
- `__class_create`: `0xffffff8008888304`.
- `configfs_register_subsystem`: `0xffffff80084b6bd0`.
- callback descriptor/thunk: `0x01cb9458` / `0x011f1ddc`.

## Argument parity correction (2026-12-02)

Rechecking the active `drivers/usb/gadget/configfs.c` against the argument
table above found that the reconstruction used
`class_create(THIS_MODULE, "android_usb")`, while the exact Image calls
`__class_create` with `x0 = NULL`. Since `class_create(owner, name)` forwards
`owner` unchanged, this is a real ABI/semantics mismatch. The primary source
now uses `class_create(NULL, "android_usb")`. The target reconstruction
defconfig enables `CONFIG_USB_CONFIGFS_UEVENT=y`; the retained #103 config does
not, so this correction concerns the factory-enabled path and does not
retroactively attribute the class path to #103. Source-only, unbuilt.

The same check found `CONFIG_USB_CONFIGFS_UEVENT=y` in the target defconfig but
no matching symbol declaration in the active `drivers/usb/gadget/Kconfig`.
Without that declaration the defconfig entry cannot enable the guarded source
branches. Restored the ordinary configfs uevent option (`bool`, depends on
`USB_CONFIGFS`) next to `USB_CONFIGFS`, matching the locally retained BL8000
and Xiaomi Kconfig structures. This makes the declared target setting
selectable in principle; Kconfig resolution was not run, so effective
`.config` parity is still unverified.


### Factory stock runtime route resolution (2026-12-05)

The previously open question about which compiled USB route ran in the
retained factory Android boot is now resolved by a same-capture join.
`diagnostics/android-stock-boot-20261130/cmdline.txt` has no
`androidboot.usbconfig=` token; the exact helper returns zero for that input,
with or without the `atag,boot` node. Exact Image callers then make
`gadget_cfs_init()` create the ConfigFS `android_usb` state bridge, while
FASTMETA `meta_usb_init()` returns before its legacy composite probe. The same
capture reports `sys.usb.configfs=1`, logs `configfs-gadget gadget` at
high-speed configuration, records `USB ready`, and captures `android0`
CONNECTED/CONFIGURED uevents. The latter are the normal ConfigFS Android
state bridge and are not sufficient alone to identify FASTMETA.

This closes route attribution for the retained factory-stock capture as
ordinary ConfigFS, not the separate FASTMETA composite driver. It does not
identify stock function composition as ACM: `getprop.txt` reports
`sys.usb.config=adb`. Full same-capture evidence and limits are in
`factory-stock-usb-route-runtime-crosscheck-20261205.md`. This correction
supersedes prior notes saying factory userspace route was wholly unresolved.
