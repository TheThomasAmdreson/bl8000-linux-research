# MTU3 property-to-field mapping in the factory Image

## What the probe writes

In `mtu3_probe` / inlined `get_ssusb_rscs`, Image offsets `0xc23178..0xc231fc`
perform four `of_find_property(node, name, NULL)` calls. Their result is
converted to bool and stored into `ssusb` bytes:

| DT property read | Result store in exact Image | Field meaning from downstream consumers |
|---|---:|---|
| `mediatek,force-vbus` | `ssusb+0x148` (`0xc231a4`) | `force_vbus`; role switch uses it to call `ssusb_set_force_vbus` |
| `mediatek,clk-mgr` | `ssusb+0x161` (`0xc231c4`) | `clk_mgr`; `ssusb_role_sw_set` tests this byte before `ssusb_clks_enable` |
| `mediatek,spm-mgr` | `ssusb+0x162` (`0xc231e4`) | `spm_mgr`; `ssusb_role_sw_set` tests this byte before `ssusb_set_power_resource` |
| `mediatek,noise-still-tr` | `ssusb+0x149` (`0xc231f8`) | `noise_still_tr`; `ssusb_set_noise_still_tr` at `0xc22544` tests this byte before setting MAC `USB20_MISC_CONTROL[21]` |

The property-name pointers resolve directly from ADRP/add pairs in the listing:
`0x174abf7`, `0x19166d4`, `0x17e3a17`, `0x1784876`. The helper target
`0xdef444` resolves to `of_find_property`; x0=node, x1=property name, x2=NULL.
Each preceding result is stored while the next property lookup is prepared,
which explains the one-lookup delay between `cmp/cset` and `strb`.

The exact factory Image assigns each property to the matching field. The
reconstruction previously had a cyclic assignment due to the store-offset
transcription error described below; the active source is now corrected:

```c
ssusb->clk_mgr = of_property_read_bool(node, "mediatek,clk-mgr");
ssusb->spm_mgr = of_property_read_bool(node, "mediatek,spm-mgr");
ssusb->noise_still_tr = of_property_read_bool(node, "mediatek,noise-still-tr");
```

The original source text is unavailable, but the factory Image stores and
independent downstream field tests agree on these member mappings. Do not use
the superseded cyclic mapping.

## Consequence

For the factory binary, `mediatek,clk-mgr` gates clock-manager actions,
`mediatek,spm-mgr` gates SPM-resource actions, and
`mediatek,noise-still-tr` gates the noise-still-transfer bit. This assignment
is mirrored in
`sources/linux-4.19.191-stock-reconstruction/drivers/usb/mtu3/mtu3_plat.c`.
The saved `/usb0@11201000` active-DT inventory lists all four properties, so
all four booleans evaluate true for that snapshot. That inventory is not proof
that the same tree was passed on attempt #103; do not attribute its optional
paths to #103 without a matching input capture.

## Correction — property-store offsets (2026-12-13)

An earlier version of this table contained an offset transcription error: it
paired the store instruction at Image offset `0xc231c4` with field `+0x149`.
The raw instruction there is `strb w8, [x20, #353]`, so the actual destination
is `ssusb+0x161`. Reinspection of the retained `mtu3_probe` Ghidra pseudocode
and raw listing gives the correct stores: `mediatek,clk-mgr` → `ssusb+0x161`
(`clk_mgr`), `mediatek,spm-mgr` → `ssusb+0x162` (`spm_mgr`), and
`mediatek,noise-still-tr` → `ssusb+0x149` (`noise_still_tr`). These destinations
also agree with the independent factory role/noise consumers. The earlier
cyclic active-source assignment was therefore incorrect and has been
corrected in the table and code snippet above. The full evidence, hashes and source patch are recorded in
`mtu3-probe-property-store-image-source-correction-20261213.md`; that report
supersedes the property-to-offset mapping in this note. The captured FDT
property inventory remains a separate input observation and is not changed by
this correction.
