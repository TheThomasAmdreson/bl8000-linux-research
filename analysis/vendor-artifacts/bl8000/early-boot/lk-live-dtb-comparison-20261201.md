# LK offline DTB merge versus stock live DTB

Date: 2026-12-01  
Scope: static comparison only. No device interaction, build, or flash.

## Inputs

| Input | Project path | Meaning / limitation |
|---|---|---|
| Offline LK main-DTB + DTBO merge | `analysis/vendor-artifacts/bl8000/lk-main-dtb-overlay0-20261130.fdt` | Saved offline merge of the extracted embedded main DTB and overlay entry 0. It is not proven to be LK's final in-memory DTB. |
| Stock live DTB | `diagnostics/hardware/device-tree-live.dtb` | Captured from a separate stock Android boot. Runtime fixups and per-boot values are present; it is not the #103 handoff capture. |

Both inputs were converted with `dtc -I dtb -O dts` to temporary `/tmp` files and compared by node. This is a structural DTS comparison; it does not assert source provenance or identical FDT binary encoding.

## Results

### SSUSB node matches

The full DTS node `ssusb: usb0@11201000` is identical in both conversions. Confirmed properties include:

- `compatible = "mediatek,mtu3"`
- `reg = <0x00 0x11201000 0x00 0x2e00 0x00 0x11203e00 0x00 0x100>`
- `phys = <0xcb 0x03 0xd0 0x04>`
- `dr_mode = "otg"`
- `maximum-speed = "super-speed"`
- `status = "okay"`

The nested XHCI node was included in the extracted balanced node comparison. This match strengthens reconstruction of the board's static USB DT description, while providing no evidence that the same USB state was used in #103.

### `/reserved-memory` is materially different

The offline merge has five child nodes and no `mblock-*` child or `reg` property there. The live stock DTB has 32 `mblock-*` children with 32 `reg` properties and 40 total child nodes. The remaining nodes include the static reserve-memory descriptions found in the offline merge.

This is consistent with a later dynamic LK/mblock population/fixup, but the comparison alone cannot identify the exact LK routine, when it runs, or whether #103 passed this same live-style result. It does demonstrate that the saved offline merge must not be treated as the finished Linux FDT.

### `/chosen` is runtime-populated

The offline merge has base bootargs and `kaslr-seed = <0x00 0x00>`. The live DTB also has initrd start/end and an extended bootargs string containing boot-time values, including `bootopt=64S3,32N2,64N2`, Android slot/verified-boot information, and ramoops parameters. These values are not static reconstruction constants; some are run-specific or device-specific.

## Relevance to LK `r8` / Linux `x0`

The exact BL31/LK ABI audit establishes that the K64 path prepares Linux `x0` from LK `r8`. This comparison does **not** reveal the numeric `r8` value in #103 and does not prove which of these DTB states (or another buffer) it referenced. The stock live capture is from another run, and the offline merged file lacks the dynamic `mblock-*` set and runtime `/chosen` values. The #103 Linux pstore indicates the kernel started, but no raw LK register/FDT-address trace was saved.

## Reconstruction consequences

1. Keep the static USB node as corroborated board data.
2. Do not inject stock live `mblock-*` addresses or `/chosen` runtime values as hard-coded values into the reconstructed kernel or its base DTS.
3. Reconstruct and audit the LK fixup path that creates/updates the final reserved-memory and chosen data, and identify the buffer transferred through context `+0x3c`.
4. Mark the #103 final FDT pointer, bytes, ownership/lifetime, and LK producer as unresolved until static LK dataflow or a saved same-run trace provides that link.

## Status

This comparison reduces uncertainty about the content difference but does not close FDT handoff. It is not runtime validation and no test/build/flash was performed.

## Official firmware package provenance cross-check (2026-12-03)

The official `BL8000_S1_20240108V10.zip` `boot.img` has header v2 and one
embedded DTB-table entry. Decompressing its kernel yields the exact factory
Image SHA `d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.
Its extracted base FDT entry byte-matches `lk-main-dtb-embedded-20261130.fdt`
(SHA `f98edb3ae5b5d973550e7736da13ade7b8dbbaa841d84e51dbd89c49f3b85882`).
The official package DTBO entry byte-matches the extracted entry in
`backups/firmware/dtbo_a.img` (SHA `046273401cb1e9b3fc7a824dd154149bdfda290ad359f198b1cf8c1da2ffb26c`).
Applying it to the official base reproduces `lk-main-dtb-overlay0-20261130.fdt`
byte-for-byte (SHA `16ab4074d67fedcce846b9b0b282aaf47bc137dd2b604ee74d61b76caa691ac5`).
This proves the saved offline base+overlay source pair against the official
factory package; it does not prove runtime route selection or the final
post-mblock FDT handed to Linux.

The same firmware overlay applied to the retained #103 rebuild base DTB yields
candidate `lk-kernel103-base-plus-factory-dtbo0-candidate-20261203.fdt` (SHA
`f2b49f548f5e9bc904424f0378d08cd54cee071f5fd80e0079468d321d3eaeb1`). It
restores the keypad keymap/power fields and preserves the #103 USB2/force-VBUS
node. Since the rebuilt boot image/config differ from the exact flashed #103
hash and LK applies later runtime fixups, this remains a candidate only. Full
inputs, hashes and caveats: `early-boot/boot-dtb-dtbo-provenance-review-20261203.md`.
