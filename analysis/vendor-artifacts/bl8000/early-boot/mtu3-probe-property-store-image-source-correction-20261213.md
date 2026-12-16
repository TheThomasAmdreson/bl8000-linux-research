# MTU3 probe property stores — factory Image/source correction

Date: 2026-12-13  
Factory Image SHA-256:
`d3e99b245c0bf891e009d77b1ff56816b5f0f5f2abb33f5432ab4df801059c35`.  
Factory KALLSYMS `mtu3_probe`: VA `0xffffff8008ca2b8c`, Image offset
`0x00c22b8c`.  
Active source: `drivers/usb/mtu3/mtu3_plat.c`, corrected SHA-256
`abac69288916e15ac206dcea05d79d06d0b79ddcfbf9175145e36e90e063c489`.

## Evidence used

The saved Ghidra project already had the complete raw listing
`mtu3-probe.s` (SHA-256
`f993ea37dc75de5623361ac4fb948022a6acc7f039c2eea7e15b1dc6b43df07d`). Its
missing-facet export `mtu3-probe-image-refs-pseudo-20261213.json` contains
full pseudocode and two recorded entry references (one call and one data
reference), SHA-256
`a48cf974f0ab773b9444c2a8b0e4f92256efd227dcdc3fbca3e0570107b5581b`. The
read-only Ghidra export was repeated from the retained project during this
review; its output was byte-identical to that already indexed JSON. Searchable
derivatives are `mtu3-probe-image-pseudocode-20261213.c` (SHA-256
`700c165e36078e5dbaf9ac9610ea2897a257d4dcefcece853105cf94be0375df`) and
`mtu3-probe-image-xrefs-20261213.tsv` (SHA-256
`34606ee79332585d31aba74730aec9533bb14025cca821486f1c90aa0d6d681a`). The
Image raw listing, rather than pseudocode alone, establishes the immediate
values and stores below.

## Factory stores and field consumers

In the inlined resource/property block, `x20` is the `ssusb` allocation and
`x24` is its OF node. After reading each named boolean, the Image stores:

| Factory property | Image string offset | Store instruction / VA | Immediate field offset | Reconstructed member |
|---|---:|---|---:|---|
| `mediatek,clk-mgr` | `0x019166d4` | `strb` at Image `0x00c231c4` / VA `0xffffff8008ca31c4` | `353` = `0x161` | `ssusb->clk_mgr` |
| `mediatek,spm-mgr` | `0x017e3a17` | `strb` at Image `0x00c231e4` / VA `0xffffff8008ca31e4` | `354` = `0x162` | `ssusb->spm_mgr` |
| `mediatek,noise-still-tr` | `0x01784876` | `strb` at Image `0x00c231f8` / VA `0xffffff8008ca31f8` | `329` = `0x149` | `ssusb->noise_still_tr` |

This association is independently anchored by the consumer bodies: factory
`ssusb_set_noise_still_tr` at Image offset `0x00c22544` tests byte `+0x149`;
factory `ssusb_role_sw_set` tests `+0x161` as `clk_mgr` and `+0x162` as
`spm_mgr`. The argument order and property addresses are visible in
`mtu3-probe.s` at `0x00c231a8..0x00c231fc`; the pseudocode and exact consumer
offset reviews are listed in the checklist.

## Confirmed source discrepancy and correction

The active source previously assigned these three properties cyclically:
`clk-mgr` to `noise_still_tr`, `spm-mgr` to `clk_mgr`, and `noise-still-tr` to
`spm_mgr`. That behavior came from an erroneous earlier field-offset reading.
The old note `mtu3-probe-property-field-mapping-20261201.md` paired the store
at `0x00c231c4` with `ssusb+0x149`; raw instruction `strb w8,[x20,#353]`
shows the store is to `+0x161`, so that pairing was wrong.

Corrected only the three assignments in active `get_ssusb_rscs()` to map each
property to the factory-observed field above. The source now follows the Image
stores and the independent field consumers. This is a confirmed static
Image/source mismatch and a minimal source correction; it does not assert
which optional property values were present on a particular boot or what
runtime hardware action followed. No config generation, build, test, device
operation, boot or flash was performed.
