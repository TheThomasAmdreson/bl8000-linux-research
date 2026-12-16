# Stock ACM configfs registration path

Date: 2026-12-01  
Image SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Image base: `0xffffff8008080000`

## Exact Image path

The level-6 descriptor is at Image offset `0x01cb9460` (`__initcall_85_872_acmmod_init6`). Its first u64 callback pointer is `0xffffff80092714d0` (Image offset `0x011f14d0`). This is a CFI jump stub, not the body: its sole instruction is `B 0x01ba6f38`, the KALLSYMS entry `acmmod_init` (`0xffffff8009c26f38`).

At `acmmod_init` entry, x0 is set to Image address `0x01d22310`, then it calls exact KALLSYMS `usb_function_register` (`0xffffff8008cd4a10`, Image offset `0x00c54a10`) and returns its int result in w0. Relevant instructions:

```asm
0x01ba6f38  stp x29, x30, [sp, #-0x10]!
0x01ba6f3c  mov x29, sp
0x01ba6f40  adrp x0, 0x01d22000
0x01ba6f44  add x0, x0, #0x310       // x0 = &acm usb_function_driver at 0x01d22310
0x01ba6f48  bl  0x00c54a10           // usb_function_register(newf)
0x01ba6f4c  ldp x29, x30, [sp], #0x10
0x01ba6f50  ret
```

`acmmod_exit` at `0xffffff8009c9ddb4` passes the same x0 pointer and calls `usb_function_unregister` at `0xffffff8008cd4ad8`, then returns. This matches the `module_exit` half of `DECLARE_USB_FUNCTION_INIT`.

## Registered object layout and callback pointers

The `struct usb_function_driver` at Image offset `0x01d22310` has the 4.19 layout from `include/linux/usb/composite.h:581`:

| Offset | Raw value / target | Interpretation |
|---:|---|---|
| `+0x00` | `0xffffff800999c591` → Image offset `0x0191c591`, bytes `acm\0` | `.name = "acm"` |
| `+0x08` | `0` | `.mod = NULL` (built into the Image) |
| `+0x10` | `0` | Initially empty list link |
| `+0x18` | `0` | Initially empty list link |
| `+0x20` | `0xffffff80092560d4` → Image offset `0x011d60d4` | `.alloc_inst` CFI stub; unconditional branch to `acm_alloc_instance` at Image offset `0x000a1a38` / VA `0xffffff8008121a38` |
| `+0x28` | `0xffffff8009263484` → Image offset `0x011e3484` | `.alloc_func` CFI stub; unconditional branch to `acm_alloc_func` at Image offset `0x000a1ad8` / VA `0xffffff8008121ad8` |

The indirect-callback prototypes are exact from the struct declaration: `alloc_inst(void) -> struct usb_function_instance *`; `alloc_func(struct usb_function_instance *inst) -> struct usb_function *`. The CFI stubs each contain one unconditional AArch64 `B` to the corresponding body. KALLSYMS names at the stub addresses are typeid/global aliases; the branch targets establish the real callback bodies.

## Source/config reconciliation

The reconstructed source in `drivers/usb/gadget/function/f_acm.c` declares:

```c
DECLARE_USB_FUNCTION_INIT(acm, acm_alloc_instance, acm_alloc_func);
```

`include/linux/usb/composite.h:620` expands this to `DECLARE_USB_FUNCTION(acm, ...)`, creates `acmusb_func`, defines `acmmod_init()` as `usb_function_register(&acmusb_func)`, and defines `acmmod_exit()` as `usb_function_unregister(&acmusb_func)`. The exact stock Image instruction flow and the object fields above match that macro expansion and callback ABI.

The live factory config capture `diagnostics/android-stock-boot-20261130/kernel-config.txt` has `CONFIG_USB_CONFIGFS_ACM=y` and `CONFIG_USB_F_ACM=y`. Thus the configfs ACM function is built into stock and registered by the level-6 initcall. The separate legacy `USB_G_SERIAL` gadget and runtime configfs composition are not established by these facts. This is static registration/config evidence; it does not by itself prove any particular boot reached the initcall or that Android/userspace created and bound an ACM function instance.

The same live factory Android capture reports `sys.usb.config=adb`, `sys.usb.state=adb`, `vendor.usb.acm_enable=0`, and `vendor.usb.acm_cnt=0`; Android's USB manager reports its current ADB USB connection configured. This is consistent with the ACM function being registered in the kernel but not selected for the captured Android gadget composition. It does not contradict the separate #103 ACM response on a reconstructed-kernel/initramfs path. Do not use retained pstore records such as the #110 banner in `acm-after-usb121-recovery-20261129/pstore.txt` as runtime evidence for the exact factory Image; the current-stock capture README explicitly warns that pstore retains earlier boots.

## Evidence files/source locations

- Descriptor and callback record: `early-boot/initcall-descriptor-callbacks-20261201.md`, row at `0x01cb9460`.
- Dispatcher ordering: `early-boot/initcall-reconstruction-review-20261201.md`.
- Stock `f_acm.c`: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/function/f_acm.c:726,801,819`.
- Function-driver layout/macro: `sources/linux-4.19.191-stock-reconstruction/include/linux/usb/composite.h:581-625`.
- Registration implementation: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/gadget/functions.c:91-125`.
- Exact Kconfig evidence: `diagnostics/android-stock-boot-20261130/kernel-config.txt:4065,4080`.
