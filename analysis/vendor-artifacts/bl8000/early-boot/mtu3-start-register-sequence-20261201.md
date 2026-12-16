# Stock `mtu3_start` sequence

Image: `analysis/vendor-artifacts/bl8000/vendor-4.19.Image`  
SHA-256: `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`  
Symbol: `mtu3_start`, Image offset `0x00c25a14`, end `0x00c25b68`  
Next symbol: `mtu3_regs_init`, Image offset `0x00c25b68`.

## Arguments, object fields and order

- `x0 = struct mtu3 *mtu`.
- `mac_base = *(mtu + 0x18)`; `ippc_base = *(mtu + 0x20)`.
- `max_speed` is the 32-bit field at `mtu+0x5a8`.
- Packed 16-bit flags start at `mtu+0x5ac`: `is_active` bit 0, `softconnect` bit 4, and `is_u3_ip` bit 7. These positions agree with the reconstruction `struct mtu3` bitfield sequence.
- A dynamic-debug key at Image data address `0x1f1c0712`, bit 2, gates the entry message only. If enabled, the string at `0x178488e` is `"%s devctl 0x%x"`, and the function string at `0x181d560` is `"mtu3_start"`; this branch does not gate the hardware sequence.

The stock body performs:

1. Clear `IP_PW_CTRL2[0]` via `ippc_base+0x8`.
2. Call `mtu3_regs_init(mtu)` at `0xc25a60`.
3. If `max_speed == 2` (`USB_SPEED_FULL`), clear `mac_base+0x2404[5]` (`HS_ENABLE`).
4. Enable MAC interrupt groups: write `0x37` to `mac_base+0x8` (`U3D_LV1IESR`) and `0x207` to `mac_base+0x2418` (`U3D_COMMON_USB_INTR_ENABLE`).
5. If `is_u3_ip` bit 7 is set, write `0x2430` to `mac_base+0x153c` (`U3D_LTSSM_INTR_ENABLE`).
6. Write `0x01600006` to `mac_base+0x718` (`U3D_QIESR1`) and `1` to `mac_base+0x850` (`U3D_DEV_LINK_INTR_ENABLE`).
7. Set `is_active` bit 0 at `mtu+0x5ac`.
8. If `softconnect` bit 4 is set, call `mtu3_dev_on_off(mtu, 1)` at `0xc257e4`.
9. Return void.

The source's `mtu3_start()` previously omitted the stock `mtu3_regs_init()` call; the call is restored in `drivers/usb/mtu3/mtu3_core.c`. This turn also replaced the previous generic helper body with an offset-and-mask reconstruction from the Image. The exact binary listing is saved as `mtu3-regs-init.s`; unresolved silicon register names and remaining parity checks are called out below.

## `mtu3_regs_init()` direct binary evidence

Entry: `x0=mtu`; `x19` retains `mtu`; `x21=*(mtu+0x18)=mac_base`. Current structure layout independently identifies `ippc_base=*(mtu+0x20)`. Function bounds are `0xc25b68..0xc25e90`.

Before any mode-specific work, stock writes `0xffffffff` to MAC offsets `+0x0c`, `+0x8c`, `+0x80`, `+0x241c`, `+0x1540`, and `+0x854`, with `dsb st` barriers between writes. The first three correspond to level-1, endpoint interrupt enable-clear/status-clear registers by the checked MTU3 register map; later three are USB2/common, LTSSM and device-link interrupt clear registers. The reconstructed source now emits these six writes in the same order through `mtu3_writel()`.

The base pointer in `x21` is loaded from `*(mtu+0x18)`, the `mac_base` field (not `ippc_base`, which is at `mtu+0x20`). This means all offsets listed for this helper are relative to the MAC window unless explicitly stated otherwise. Earlier notes that classified the `0x14xx/0x24xx` accesses as IPPC were incorrect and are superseded by this pointer proof.

When packed flag `mtu+0x5ac` bit 7 (`is_u3_ip`) is set:

1. Read MAC `+0x1610` (`U3D_LINK_POWER_CONTROL` in the common MTU3 map), clear `SW_U1_REQUEST_ENABLE|SW_U2_REQUEST_ENABLE` (bits `[1:0]`), write back.
2. Call opaque function `0xdf0524` as `(NULL, NULL, "mediatek,MT6893")`; if it returns null, call it again with `"mediatek,MT6853"`.
3. If both return null, emit `enable accept_lgo` (string `0x19035bb`), OR `SW_U1_ACCEPT_ENABLE|SW_U2_ACCEPT_ENABLE` (`0x300`) into MAC `+0x1610`, and OR `0x00100000` into MAC `+0x30` and `+0x34` (`U3D_MAC_U1_EN_CTRL`/`U3D_MAC_U2_EN_CTRL` in the common map).
4. Otherwise emit `disable accept_lgo` (string `0x19035ce`), clear `SOFT_U3_EXIT_EN` at `U3D_LTSSM_CTRL` (`+0x1410`), set `U2U3_AUTO_SWITCH` at `U3D_USB2_TEST_MODE` (`+0x2414`), and set bit 0 at MAC `+0x1570`.

The compatible strings are confirmed at Image data offsets `0x1737cc2` and `0x1929bb9`. Exact factory KALLSYMS lookup now resolves call target VA `0xffffff8008e70524` to `of_find_compatible_node`; see `mtu3-of-compatible-lookup-symbol-image-source-review-20261213.md`. This replaces the earlier ABI-only symbol inference. Common MTU3 names identify `+0x1410` (`U3D_LTSSM_CTRL`), `+0x1610` (`U3D_LINK_POWER_CONTROL`), `+0x2414` (`U3D_USB2_TEST_MODE`), and `+0x30/+0x34` (U1/U2 control registers), matching the observed bit operations. MAC `+0x1570`, `+0x828`, and `+0x860` remain unnamed and need SoC-level identification. Do not substitute Xiaomi's different SoC programming here. The stock code tests the returned pointer and does not visibly call `of_node_put()` on either path; the reconstruction mirrors that behavior.

Common mode handling confirmed from instructions:

- For `!is_u3_ip && max_speed >= 4`, stock caps `max_speed` to 3.
- Speed 5 clears MAC `+0x30` bit 9. FULL (2) clears MAC `+0x141c` bit 0 and MAC `+0x2404` bit 5. HIGH (3) clears MAC `+0x141c` bit 0 and sets MAC `+0x2404` bit 5. The stock speed log uses `usb_speed_string(max_speed)`.
- Clear MAC `+0x2424` (`U3D_LINK_RESET_INFO`) `WTCHRP_MSK` bits 16–19; write zero to MAC `+0x800` (`U3D_DEVICE_CONF`); clear MAC `+0xc84` (`U3D_MISC_CTRL`) bits 0–1; set MAC `+0x828` bit 0; clear MAC `+0x860` bit 0.
- Call `ssusb_set_force_vbus(*(mtu+0x08), true)` at `0xc25e68`. If byte `mtu+0x5ad` bit 1 is set, write `0xffffffff` to MAC `+0x428`.

The reconstruction now mirrors the observed register offsets, masks, speed branches, compatibility lookup, logs, and forced-VBUS call using explicitly unnamed BL8000 MAC offsets where register semantics are unknown. This is source recovery from direct binary evidence plus common MTU3 register names where offsets/masks align. Remaining work: verify the full generated source-to-instruction behavior including compiler/MMIO barriers and helper side effects, establish the exact `0xdf0524` symbol if possible, resolve the remaining custom MAC register identities, and review adjacent probe/role/gadget paths before declaring ACM parity.

## Correction — compatible-lookup cold branch and shared tail (2026-12-13)

The earlier linear-range review did not include the cold branch target at Image
offset `0xc25ec0`. A read-only raw export through the next KALLSYMS boundary
(`mtu3_stop` at `0xc25f40`) shows the no-match block at `0xc25ec0..0xc25f3c`
logs `enable accept_lgo`, sets `+0x1610[9:8]` and `+0x30/+0x34[20]`, then
branches back to the shared block at `0xc25c48`. The matched path logs
`disable accept_lgo` and reaches that same block. Thus clearing `+0x1410[2]`,
setting `+0x2414[10]`, and setting `+0x1570[0]` happen after either branch.
Active C previously kept those three operations inside the matched `else`;
they have been moved after the `if/else` to match both Image edges. Full raw,
KALLSYMS/FDT evidence and source hashes are in
`mtu3-regs-init-compatible-cold-branch-image-source-review-20261213.md`.

The authenticated package base-plus-DTBO FDT has root compatible
`mediatek,MT6877` and contains no `mediatek,MT6893` or `mediatek,MT6853`
compatible property in its full DTC decode. Therefore this captured input
selects the no-match branch and then the shared tail. This does not assert
that LK performs no later FDT fixups. Custom register semantic names remain
unknown; no donor-specific names were imported. No build/test/device/boot/flash
was performed.

## Relevant symbols and exact callsites

| Image offset | Symbol / operation | Arguments or effect |
|---:|---|---|
| `0xc25a60` | `mtu3_regs_init` | `x0=mtu` |
| `0xc257e4` | `mtu3_dev_on_off` | `x0=mtu`, `w1=1`; conditional on `softconnect` |
| `0x5f405c` | `__dynamic_dev_dbg` | Optional entry diagnostic: `x0=dynamic-debug key`, `x1=dev`, `x2="%s devctl 0x%x"`, `x3="mtu3_start"`, `w4=current U3D_DEVICE_CONTROL` |

The source implementation has not been built or run. This is a static source-to-instruction observation, not runtime evidence.
