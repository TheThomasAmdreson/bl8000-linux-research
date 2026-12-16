# Static source-to-instruction review: `mtu3_start`

Date: 2026-12-01  
Authority: factory `vendor-4.19.Image`, SHA-256
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Source under review: `sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_core.c`.

## Exact behavior observed in the Image

`mtu3_start` is at Image offset `0x00c25a14`; its body ends at `0x00c25b68`,
the entry of `mtu3_regs_init`. The bounded disassembly is in
`mtu3-start-register-sequence.s`.

| Image offset | Binary effect | Reconstructed source | Result |
|---:|---|---|---|
| `0xc25a20`–`0xc25a30` | Optional dynamic-debug gate; `mac_base=*(mtu+0x18)` | `dev_dbg(..., "%s devctl 0x%x", ...)` | Same source-level dynamic-debug intent and fields; exact compiler expansion not claimed. |
| `0xc25a34`–`0xc25a5c` | Read/clear `*(mtu+0x20)+8`, bit 0 | `mtu3_clrbits(ippc_base, U3D_SSUSB_IP_PW_CTRL2, SSUSB_IP_DEV_PDN)` | Same target, mask, and order. Barrier implementation is not compared here. |
| `0xc25a60` | Call `mtu3_regs_init(mtu)` | Direct call from `mtu3_start` | Exact callee and argument. |
| `0xc25a64`–`0xc25a94` | If `max_speed==2`, clear `mac_base+0x2404` bit 5 | FULL-speed branch clears `U3D_POWER_MANAGEMENT / HS_ENABLE` | Same condition, offset, and mask. |
| `0xc25a98`–`0xc25abc` | Writes `0x37` to MAC `+8`, `0x207` to MAC `+0x2418` | `mtu3_intr_enable()` forms and writes the same masks | Exact values: `BMU|QMU|MAC3|MAC2|EP_CTRL = 0x37`; `SUSPEND|RESUME|RESET|LPM_RESUME = 0x207`. |
| `0xc25ac0`–`0xc25ad8` | If `*(u8 *)(mtu+0x5ac)` bit 7, write `0x2430` to MAC `+0x153c` | `mtu3_intr_enable()` tests `is_u3_ip`, writes LTSSM mask | Exact value: `HOT_RST|WARM_RST|ENTER_U3|EXIT_U3 = 0x2430`. |
| `0xc25adc`–`0xc25afc` | Write `0x01600006` to MAC `+0x718`, then `1` to `+0x850` | `mtu3_intr_enable()` writes the QMU-error mask and speed-change interrupt | Exact value: `TXQ_CSERR|TXQ_LENERR|RXQ_CSERR|RXQ_LENERR|RXQ_ZLPERR = 0x01600006`; speed-change mask is `1`. |
| `0xc25b00`–`0xc25b08` | Set `*(u16 *)(mtu+0x5ac)` bit 0 | `mtu->is_active = 1` | Same packed flag bit. |
| `0xc25b0c`–`0xc25b18` | If original packed flags bit 4, call `mtu3_dev_on_off(mtu,1)` | `if (mtu->softconnect) mtu3_dev_on_off(mtu, 1)` | Same condition and call ABI. |

The C helper expression values above were evaluated from the definitions in
`drivers/usb/mtu3/mtu3_hw_regs.h`; they are not inferred from Xiaomi sources.
`mtu3_start` therefore has no identified semantic mismatch in its ordered
register operations, conditions, or helper calls against this bounded Image
body.

The nested speed helper was also checked against `mtu3_regs_init` at Image
`0xc25cc4..0xc25dbc` and the current `mtu3_set_speed()` implementation:

- With `is_u3_ip` clear and `max_speed >= 4`, stock stores speed `3` (HIGH)
  back to `mtu+0x5a8` before continuing.
- Speed `5` clears bit 9 at `mac_base+0x30`; speed `3` clears bit 0 at
  `mac_base+0x141c` and sets bit 5 at `mac_base+0x2404`; speed `2` clears the
  same bit 0 and clears bit 5. Other speed values, including speed `4`, pass
  through without these mode-specific writes.
- The stock `usb_speed_string(max_speed)` value is then passed to `_dev_info`
  with `"max_speed: %s\n"`.

The reconstruction has the same clamp, speed cases, MAC-relative addresses,
masks, and log call. No semantic mismatch was found in this helper slice.

## Newly found `mtu3_regs_init` source omission

The same source-to-instruction pass continued through the tail of
`mtu3_regs_init` (`0xc25dc0..0xc25e80`) and found one missing write in the
reconstruction. After clearing `U3D_MISC_CTRL[1:0]` at MAC `+0xc84`, stock:

1. reads `U3D_POWER_MANAGEMENT` at MAC `+0x2404`;
2. ORs `0x400` (bit 10) into the value;
3. writes it back;
4. writes `1` to MAC `+0x828`, clears bit 0 at MAC `+0x860`;
5. calls `ssusb_set_force_vbus(ssusb, true)` and conditionally writes
   `0xffffffff` to MAC `+0x428` when packed field bit 9 is set.

Before this review, the active C reconstruction omitted step 1–3. It now calls
`mtu3_setbits(mbase, U3D_POWER_MANAGEMENT, BIT(10))` in the observed order.
`U3D_POWER_MANAGEMENT` is the stock MAC-relative register at `+0x2404`; the
meaning of bit 10 is not assigned a vendor-specific name without evidence.
This is a binary-derived source correction, not a build/runtime result.

The rest of this tail agrees at the source-operation level with current C:
`U3D_LINK_RESET_INFO` clears mask `0x000f0000`, `U3D_DEVICE_CONF` receives 0,
`U3D_MISC_CTRL` clears mask 3, the custom `+0x828` register receives 1, custom
`+0x860` bit 0 is cleared, force-VBUS is enabled, and the packed bit-9 guard
controls the `+0x428` all-ones write.

## `ssusb_set_force_vbus` call side effects

The direct callee at Image `0xc226e8` was compared with the reconstruction in
`drivers/usb/mtu3/mtu3_plat.c` (`ssusb-force-vbus.s`):

- `ssusb+0x148` is the early gate; zero returns without MMIO.
- `ssusb+0x18` supplies IPPC base and `ssusb+0x10` supplies MAC base.
- The helper reads IPPC `U2_CTRL(0)` at `+0x50` and MAC `MISC_CTRL` at
  `+0xc84`.
- For true/on, it clears U2 `OTG_SEL` bit 7 and sets MISC bits 0–1. For
  false/off, it sets bit 7 and clears MISC bits 0–1.
- It writes IPPC U2 control first and MAC MISC second.

These offsets, masks, branch polarity, and write order match the current C.
Only compiler/MMIO barrier expansion remains outside this helper's semantic
comparison; no independent runtime trace for this call was gathered.

## Limits and remaining obligations

- This verifies the source-level operation sequence and constants, not a
  compiler-generated instruction-by-instruction match. No build was run.
- The reconstruction tree's arm64 `arch/arm64/include/asm/io.h` defines
  `readl()` via `readl_relaxed()` plus `__iormb()`, and `writel()` via
  `__iowmb()` plus `writel_relaxed()`. `__iormb()` calls `rmb()` and emits the
  dummy `eor`/`cbnz` control dependency; `rmb()` is `dsb(ld)` in
  `arch/arm64/include/asm/barrier.h`. `__iowmb()` calls `wmb()`, which is
  `dsb(st)`. This accounts for the barrier and dependency instruction classes
  observed around the stock MMIO operations. The exact emitted instruction
  bytes from the selected compiler/configuration remain unverified because no
  build was run.
- `mtu3_regs_init` is called both during `mtu3_hw_init` and from
  `mtu3_start`; that repeated initialization behavior is present in source and
  in the observed call edge but its whole-probe lifecycle is not closed here.
- This closes only the `mtu3_start` source-to-instruction slice. It does not
  establish stock USB ACM parity, device-tree identity for #103, or complete
  MTU3/T-PHY/clock/gadget/Kconfig closure.

